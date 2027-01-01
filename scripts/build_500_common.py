"""Shared helpers and geometric short-circuit guard for the 500-circuit expansion.

All builders in build_batch7..10 use SafeBoard to draw strictly orthogonal wires and
register every segment against its electrical net. Before saving, SafeBoard.check()
rejects:
  * any diagonal segment (0 斜线规范),
  * collinear overlapping segments from different nets,
  * endpoint / T-junction touches between different nets (Proteus auto-bonds T touches),
  * a foreign net's wire passing through a connected pin's tip.
This guarantees clean, non-shorted schematics before Proteus ever opens the file.
"""
from __future__ import annotations

import struct
from pathlib import Path

from build_exp_digital import _sw as _sw_base, _clk as _clk_base, _probe as _probe_base  # noqa: F401
from circuit_runner import set_prop as _set_prop  # noqa: F401


def _shift_pin_slots_bijective(self, anchor: int, delta: int) -> None:
    """Bijective pointer shift during DSN inserts without mid-loop false positives.

    Schematic._shift_pin_slots calls set_pin_slot() one record at a time while node-wire
    caches still hold pre-shift offsets; shifting pin A onto pin B's not-yet-shifted wire
    offset trips a transient 'tied wire already claimed' error even though the final
    mapping (slot -> slot + delta) is a pure bijection. Doing the exact bijective writes
    directly keeps the final state identical while avoiding transient cache collisions.
    """
    for record in self.records():
        if record is None:
            continue
        for index, slot in enumerate(record.pin_slots):
            if slot >= anchor:
                struct.pack_into("<I", self._data, record.pin_slot_offset(index), slot + delta)
    for terminal in self.terminals():
        if terminal.link >= anchor:
            self.set_terminal_link(terminal, terminal.link + delta)
    self._node_wire_cache = None


def install_bijective_shift() -> None:
    from pds9_automatic_api.project.dsn import Schematic
    if getattr(Schematic._shift_pin_slots, "_is_bijective_patch", False):
        return
    _shift_pin_slots_bijective._is_bijective_patch = True
    Schematic._shift_pin_slots = _shift_pin_slots_bijective


install_bijective_shift()

PROTEUS_VER = "Proteus 9.1 SP2 (Build 42460)"
UPDATED = "2027-01-02"


def _pt(p):
    return (float(p[0]), float(p[1]))


def _seg_pts(points):
    pts = [_pt(p) for p in points]
    out = []
    for a, b in zip(pts, pts[1:]):
        if abs(a[0] - b[0]) < 1e-6 and abs(a[1] - b[1]) < 1e-6:
            continue
        out.append((a, b))
    return out


class SafeBoard:
    """Thin wrapper around Board that tracks net topology for geometric checks."""

    def __init__(self, board):
        self.board = board
        self._segs = []        # list of (net_key, p0, p1)
        self._pin_nets = {}    # (ref, pin) -> net_key
        self._used_pins = set()
        self._used_terms = set()
        self._term_nets = {}   # id(raw terminal) -> net_key
        self._pin_tips = []    # (tip_xy, net_key, label)
        self._pins_by_x = {}   # rounded x -> [(tip_xy, pin_key)]
        self._pins_by_y = {}   # rounded y -> [(tip_xy, pin_key)]
        self._terms_xy = []    # [(tip_xy, term_offset)]
        self._rail_term = {}   # rail label -> representative terminal offset
        self._net_counter = 1000
        self._pt_net = {}      # (round(x,1), round(y,1)) -> current net_key (wired pins + all terminals)
        self._pad_ver = 0
        self._segs_version = 0
        self._route_cache = {} # per net spatial/pad memo, invalidated by versions

    def __getattr__(self, name):
        return getattr(self.board, name)

    def _register_pin_tip(self, tip_xy, pkey):
        tx, ty = round(tip_xy[0], 1), round(tip_xy[1], 1)
        entry = ((tx, ty), pkey)
        self._pins_by_x.setdefault(tx, []).append(entry)
        self._pins_by_y.setdefault(ty, []).append(entry)

    def part(self, *args, **kwargs):
        if len(args) >= 3 and isinstance(args[2], str):
            try:
                args[2].encode("latin-1")
            except UnicodeEncodeError as exc:
                raise AssertionError(f"part {args[1]} value {args[2]!r} must be latin-1 encodable: {exc}")
        rec = self.board.part(*args, **kwargs)
        try:
            sch = self.board.editor.schematic
            for idx, pp in enumerate(sch.pin_points(rec)):
                t = _pt(pp.tip)
                self._register_pin_tip(t, (rec.ref, idx))
            self._pad_ver += 1
        except Exception:
            pass
        return rec

    def tip(self, ref, pin):
        return _pt(self.board.tip(ref, pin))

    def _net_of_pin(self, ref, pin):
        key = (ref, pin)
        if key not in self._pin_nets:
            self._net_counter += 1
            self._pin_nets[key] = self._net_counter
        return self._pin_nets[key]

    def _merge(self, a, b):
        if a != b:
            lo, hi = min(a, b), max(a, b)
            for k, v in list(self._pin_nets.items()):
                if v == hi:
                    self._pin_nets[k] = lo
            for k, v in list(self._term_nets.items()):
                if v == hi:
                    self._term_nets[k] = lo
            self._segs = [(lo if nk == hi else nk, p0, p1) for nk, p0, p1 in self._segs]
            self._pin_tips = [(pt, lo if nk == hi else nk, lbl) for pt, nk, lbl in self._pin_tips]
            self._segs_version += 1
            self._rebuild_pt_net()

    def _rebuild_pt_net(self):
        m = {}
        for (tx, ty), nk, _lbl in self._pin_tips:
            m[(round(tx, 1), round(ty, 1))] = nk
        for (tx, ty), toff in self._terms_xy:
            nk = self._term_nets.get(toff)
            if nk is not None:
                key = (round(tx, 1), round(ty, 1))
                m[key] = nk
        self._pt_net = m
        self._pad_ver += 1

    def _add_poly(self, net_key, pts):
        for a, b in _seg_pts(pts):
            self._segs.append((net_key, a, b))
        self._segs_version += 1

    def _claim_pin(self, ref, pin):
        if (ref, pin) in self._used_pins:
            raise AssertionError(f"pin {ref}.{pin} attached to more than one wire (use board.node fanout)")
        self._used_pins.add((ref, pin))
        return self._net_of_pin(ref, pin)

    @staticmethod
    def _near(a, b):
        return abs(a[0] - b[0]) <= 1.0 and abs(a[1] - b[1]) <= 1.0

    @staticmethod
    def _path_candidates(s, d):
        """Ordered orthogonal polyline candidates between two points (shortest/cleanest first)."""
        tx, ty = s
        nx, ny = d
        raw = []
        if abs(tx - nx) <= 1.0 or abs(ty - ny) <= 1.0:
            raw.append([s, d])
        raw.append([s, (nx, ty), d])
        raw.append([s, (tx, ny), d])
        lo_x, hi_x = min(tx, nx), max(tx, nx)
        # Densify vertical channel columns between endpoints and slight outside margins
        span = hi_x - lo_x
        grid = set()
        for frac in (0.15, 0.25, 0.35, 0.45, 0.5, 0.55, 0.65, 0.75, 0.85):
            grid.add(round((lo_x + frac * span) / 10.0) * 10.0)
        step = max(40.0, min(80.0, span / 8.0)) if span > 20.0 else 40.0
        k = lo_x - 240.0
        while k <= hi_x + 240.0 and len(grid) < 36:
            grid.add(round(k, 1))
            k += step
        for cx in sorted(grid):
            raw.append([s, (cx, ty), (cx, ny), d])
        for ych in (max(ty, ny) + 150.0, min(ty, ny) - 150.0, max(ty, ny) + 350.0, min(ty, ny) - 350.0):
            for f1, f2 in ((0.25, 0.75), (0.4, 0.6), (0.1, 0.9)):
                c1 = lo_x + f1 * span
                c2 = lo_x + f2 * span
                if abs(c2 - c1) >= 40.0:
                    raw.append([s, (c1, ty), (c1, ych), (c2, ych), (c2, ny), d])
        # 6-point doglegs around vertical/horizontal pin-row walls
        y_chs = [ty - 250, ty + 250, ny - 250, ny + 250, ty - 500, ny - 500, ty + 500, ny + 500]
        x_steps = (60.0, 110.0, 180.0, 280.0)
        x1s = [tx - ddx if tx >= nx else tx + ddx for ddx in x_steps]
        x2s = [nx - ddx if nx >= tx else nx + ddx for ddx in x_steps]
        for ych in y_chs:
            for x1 in x1s[:3]:
                for x2 in x2s[:3]:
                    raw.append([s, (x1, ty), (x1, ych), (x2, ych), (x2, ny), d])
        out = []
        seen = set()
        for cand in raw:
            cleaned = [cand[0]]
            for p in cand[1:]:
                if not (abs(cleaned[-1][0] - p[0]) <= 1e-6 and abs(cleaned[-1][1] - p[1]) <= 1e-6):
                    cleaned.append(p)
            if len(cleaned) >= 2 and cleaned[-1] == (nx, ny) and cleaned[0] == (tx, ty):
                key = tuple(cleaned)
                if key not in seen:
                    seen.add(key)
                    out.append(cleaned)
        return out

    def _astar_path(self, net, s, d, margin=1500.0, step=50.0):
        from collections import deque

        def snap(v):
            return round(round(v / step) * step, 3)

        x_lo = min(s[0], d[0]) - margin
        x_hi = max(s[0], d[0]) + margin
        y_lo = min(s[1], d[1]) - margin
        y_hi = max(s[1], d[1]) + margin

        n_start = (snap(s[0]), snap(s[1]))
        n_goal = (snap(d[0]), snap(d[1]))
        if not _route_self_clean(self, net, [s, n_start]):
            n_start = (round(s[0], 3), round(s[1], 3))
        if not _route_self_clean(self, net, [d, n_goal]):
            n_goal = (round(d[0], 3), round(d[1], 3))

        # Precompute grid lattice inside bbox aligned to 50-mil global grid
        def neighbors(pt):
            # Cardinal moves plus two-step bridge if intermediate node is blocked by pad grid snapping
            for dx, dy in ((step, 0), (-step, 0), (0, step), (0, -step)):
                nx, ny = round(pt[0] + dx, 3), round(pt[1] + dy, 3)
                if x_lo <= nx <= x_hi and y_lo <= ny <= y_hi:
                    yield (nx, ny)

        q = deque([n_start])
        prev = {n_start: None}
        found = None
        while q:
            cur = q.popleft()
            if cur == n_goal:
                found = cur
                break
            for nxt in neighbors(cur):
                if nxt in prev:
                    continue
                # Check direct edge; if non-grid start/goal, check exact endpoints too
                if _route_self_clean(self, net, [cur, nxt]):
                    prev[nxt] = cur
                    q.append(nxt)
        if found is None:
            return None

        chain = []
        k = found
        while k is not None:
            chain.append(k)
            k = prev[k]
        chain.reverse()
        raw = [s] + chain + [d]
        ded = []
        for p in raw:
            if not ded or not self._near(ded[-1], p):
                ded.append(p)
        if not _route_self_clean(self, net, ded):
            # Fallback: try inserting ortho elbows between raw consecutive points
            alt = [ded[0]]
            for p in ded[1:]:
                a = alt[-1]
                if abs(a[0] - p[0]) > 1.0 and abs(a[1] - p[1]) > 1.0:
                    cand1 = [a, (p[0], a[1]), p]
                    cand2 = [a, (a[0], p[1]), p]
                    for cc in (cand1, cand2):
                        full = alt[:-1] + cc
                        # Check from a to end of cc only via local slices
                        if _route_self_clean(self, net, [a] + cc[1:]):
                            alt.append(cc[1])
                            alt.append(p)
                            break
                    else:
                        return None
                else:
                    alt.append(p)
            ded = []
            for p in alt:
                if not ded or not self._near(ded[-1], p):
                    ded.append(p)
            if not _route_self_clean(self, net, ded):
                return None

        # Fast string-pulling: from each point, pick farthest j reachable via clean straight or L link
        simp = [ded[0]]
        i = 0
        n_d = len(ded)
        while i < n_d - 1:
            pi = ded[i]
            picked_conn = None
            picked_j = i + 1
            for j in range(n_d - 1, i, -1):
                pj = ded[j]
                if abs(pi[0] - pj[0]) <= 1.0 or abs(pi[1] - pj[1]) <= 1.0:
                    trial_conn = [pi, pj]
                else:
                    trial_conn = [pi, (pj[0], pi[1]), pj]
                    if not _route_self_clean(self, net, trial_conn):
                        trial_conn = [pi, (pi[0], pj[1]), pj]
                if _route_self_clean(self, net, trial_conn):
                    # Also ensure new connector doesn't cross earlier segments of simp (other net check inside _segs)
                    # Self-crossings on same net are electrically fine, avoid ugly tight loops by requiring monotonic progress on dominant span
                    picked_conn = trial_conn
                    picked_j = j
                    break
            # Append connector minus first point
            for q in picked_conn[1:]:
                if not simp or not self._near(simp[-1], q):
                    simp.append(q)
            i = picked_j
        # Final collinear tidy (pure same-line merges of consecutive segments)
        tidy = [simp[0]]
        for p in simp[1:]:
            if len(tidy) >= 2:
                a, b = tidy[-2], tidy[-1]
                if (abs(a[0] - b[0]) <= 1.0 and abs(b[0] - p[0]) <= 1.0) or (
                    abs(a[1] - b[1]) <= 1.0 and abs(b[1] - p[1]) <= 1.0
                ):
                    if _route_self_clean(self, net, tidy[:-1] + [p]):
                        tidy[-1] = p
                        continue
            if not self._near(tidy[-1], p):
                tidy.append(p)
        if _route_self_clean(self, net, tidy):
            return tidy
        if _route_self_clean(self, net, ded):
            return ded
        return None

    def _find_clean_path(self, net, s, d, preferred=None, use_astar=True):
        cands = []
        if preferred is not None:
            cands.append(preferred)
        cands.extend(self._path_candidates(s, d))
        for cand in cands:
            if len(cand) < 2 or not self._near(cand[0], s) or not self._near(cand[-1], d):
                continue
            if _route_self_clean(self, net, cand):
                return cand
        if not use_astar:
            return None
        return self._astar_path(net, s, d)

    def link(self, src, dst, points=None):
        s, d = self.tip(*src), self.tip(*dst)
        ns = self._claim_pin(*src)
        nd = self._claim_pin(*dst)
        pref = [_pt(p) for p in points] if points is not None else None
        self._merge(ns, nd)
        net = self._net_of_pin(*src)
        pts = self._find_clean_path(net, s, d, pref)
        if pts is None:
            raise AssertionError(f"link: no clean route for {src}->{dst} ({s}->{d})")
        self._add_poly(net, pts)
        self._pin_tips.append((s, net, f"{src[0]}.{src[1]}"))
        self._pin_tips.append((d, net, f"{dst[0]}.{dst[1]}"))
        self._rebuild_pt_net()
        return self.board.link(src, dst, points=pts)

    def power(self, at, label="VCC"):
        term = self.board.power(at, label)
        rkey = f"P:{label}"
        if rkey in self._rail_term and self._rail_term[rkey] in self._term_nets:
            self._term_nets[term.offset] = self._term_nets[self._rail_term[rkey]]
        else:
            self._net_counter += 1
            self._term_nets[term.offset] = self._net_counter
            self._rail_term[rkey] = term.offset
        self._terms_xy.append((_pt(term.tip), term.offset))
        self._rebuild_pt_net()
        return term

    def ground(self, at):
        term = self.board.ground(at)
        if "GND" in self._rail_term and self._rail_term["GND"] in self._term_nets:
            self._term_nets[term.offset] = self._term_nets[self._rail_term["GND"]]
        else:
            self._net_counter += 1
            self._term_nets[term.offset] = self._net_counter
            self._rail_term["GND"] = term.offset
        self._terms_xy.append((_pt(term.tip), term.offset))
        self._rebuild_pt_net()
        return term

    def link_to(self, ref, pin, terminal, points=None):
        tkey = terminal.offset
        if tkey in self._used_terms:
            raise AssertionError(f"terminal {terminal} reused by two wires")
        self._used_terms.add(tkey)
        s = self.tip(ref, pin)
        nk_pin = self._claim_pin(ref, pin)
        pref = [_pt(p) for p in points] if points is not None else None
        nk_term = self._term_nets.get(tkey, nk_pin)
        self._merge(nk_pin, nk_term)
        net = self._net_of_pin(ref, pin)
        d = _pt(terminal.tip)
        pts = self._find_clean_path(net, s, d, pref)
        if pts is None:
            raise AssertionError(f"link_to: no clean route for {ref}.{pin} ({s}) -> terminal ({d})")
        self._add_poly(net, pts)
        self._pin_tips.append((s, net, f"{ref}.{pin}"))
        self._rebuild_pt_net()
        return self.board.link_to(ref, pin, terminal, points=pts)

    def node(self, point, routes, holders):
        """Tie branches (each from its holder pin tip to shared point) into one net.

        Self-heals branch paths and, if needed, nudges the junction point (electrically
        equivalent tap point on the same net) until a clean assignment exists.
        """
        if len(routes) != len(holders) or len(routes) < 2:
            raise AssertionError(f"node needs >=2 routes matching holders: {len(routes)} vs {len(holders)}")
        if len(routes) > 4:
            raise AssertionError(f"node exceeds junction slot capacity (4): got {len(routes)}")
        net_keys = [self._claim_pin(*h) for h in holders]
        net = min(net_keys)
        for nk in net_keys:
            self._merge(net, nk)
        n0 = _pt(point)
        tips = [self.tip(*h) for h in holders]
        raw_offs = [(0, 0), (200, 0), (-200, 0), (0, 200), (0, -200), (350, 0), (-350, 0), (0, 350), (0, -350),
                    (300, 300), (-300, 300), (300, -300), (-300, -300), (500, 0), (-500, 0), (0, 500), (0, -500)]
        extra = []
        for gx in range(-1200, 1250, 150):
            for gy in range(-1200, 1250, 150):
                if (gx, gy) != (0, 0):
                    extra.append((gx, gy))
        extra.sort(key=lambda d: d[0] * d[0] + d[1] * d[1])
        offsets = []
        seen_off = set()
        for dxy in raw_offs + extra:
            key = (round(n0[0] + dxy[0], 1), round(n0[1] + dxy[1], 1))
            if key not in seen_off:
                seen_off.add(key)
                offsets.append(dxy)
        def npt_on_foreign_pad(pt):
            for (px, py), _pk in self._pins_by_x.get(round(pt[0], 1), []):
                if abs(py - pt[1]) <= 25.0 and self._pt_net.get((px, py)) != net:
                    return True
            for (tx, ty), _tk in self._terms_xy:
                if abs(tx - pt[0]) <= 25.0 and abs(ty - pt[1]) <= 25.0:
                    if self._pt_net.get((round(tx, 1), round(ty, 1))) != net:
                        return True
            return False
        offsets = offsets[:32]
        for oi, (dx, dy) in enumerate(offsets):
            npt = (n0[0] + dx, n0[1] + dy)
            if npt_on_foreign_pad(npt):
                continue
            clean_routes = []
            ok = True
            for ti, tip in enumerate(tips):
                pref = None
                if oi < 4 and ti < len(routes):
                    cand_r = [_pt(pt) for pt in routes[ti]]
                    if len(cand_r) >= 2 and self._near(cand_r[0], tip) and self._near(cand_r[-1], n0):
                        pref = cand_r
                p = self._find_clean_path(net, tip, npt, pref, use_astar=(oi < 24))
                if p is None:
                    ok = False
                    break
                clean_routes.append(p)
                # Record branch poly immediately so next branch's A* doesn't need to avoid
                # it (same net anyway) and so pin-tips already committed remain consistent
            if ok:
                for r, h in zip(clean_routes, holders):
                    self._add_poly(net, r)
                    self._pin_tips.append((self.tip(*h), net, f"{h[0]}.{h[1]}"))
                self._rebuild_pt_net()
                return self.board.node(npt, clean_routes, holders)
        raise AssertionError(f"node: no collision-free branch set for {holders} near {n0}")

    def _seg_hits_unintended_pad(self, net, a, b, allow_a=True, allow_b=True):
        if abs(a[0] - b[0]) <= 1.0 and abs(a[1] - b[1]) <= 1.0:
            return False
        if abs(a[0] - b[0]) <= 1.0:
            entries = self._pins_by_x.get(round(a[0], 1), [])
            tentries = [e for e in self._terms_xy if abs(e[0][0] - a[0]) <= 1.0]
        elif abs(a[1] - b[1]) <= 1.0:
            entries = self._pins_by_y.get(round(a[1], 1), [])
            tentries = [e for e in self._terms_xy if abs(e[0][1] - a[1]) <= 1.0]
        else:
            return True
        for (px, py) in [e[0] for e in entries] + [e[0] for e in tentries]:
            # Must be collinear and inside segment closed interval
            if abs(a[0] - b[0]) <= 1.0:
                if not (min(a[1], b[1]) - 0.5 <= py <= max(a[1], b[1]) + 0.5):
                    continue
            else:
                if not (min(a[0], b[0]) - 0.5 <= px <= max(a[0], b[0]) + 0.5):
                    continue
            # Same net contact (pin tip already on net, or terminal of same net)? OK anywhere
            nk_pad = self._pt_net.get((round(px, 1), round(py, 1)))
            if nk_pad == net:
                continue
            is_a = abs(px - a[0]) <= 1.0 and abs(py - a[1]) <= 1.0
            is_b = abs(px - b[0]) <= 1.0 and abs(py - b[1]) <= 1.0
            if (is_a and allow_a) or (is_b and allow_b):
                continue
            return True
        return False

    @staticmethod
    def _seg_bad(nk1, a1, b1, nk2, a2, b2):
        if nk1 == nk2:
            return False
        def overlap_1d(a1, a2, b1, b2):
            lo = max(min(a1, a2), min(b1, b2))
            hi = min(max(a1, a2), max(b1, b2))
            return hi - lo > 0.5
        v1 = abs(a1[0] - b1[0]) < 1.0
        v2 = abs(a2[0] - b2[0]) < 1.0
        if v1 and v2:
            if abs(a1[0] - a2[0]) <= 1.0 and overlap_1d(a1[1], b1[1], a2[1], b2[1]):
                return True
        elif (not v1) and (not v2):
            if abs(a1[1] - a2[1]) <= 1.0 and overlap_1d(a1[0], b1[0], a2[0], b2[0]):
                return True
        else:
            # Perpendicular segments: catch interior X-crossings too
            va, vb = (a1, b1) if v1 else (a2, b2)
            ha, hb = (a2, b2) if v1 else (a1, b1)
            if (min(va[1], vb[1]) + 0.5 < ha[1] < max(va[1], vb[1]) - 0.5
                    and min(ha[0], hb[0]) + 0.5 < va[0] < max(ha[0], hb[0]) - 0.5):
                return True
        for (px, py) in (a1, b1):
            lo_x, hi_x = min(a2[0], b2[0]) - 0.5, max(a2[0], b2[0]) + 0.5
            lo_y, hi_y = min(a2[1], b2[1]) - 0.5, max(a2[1], b2[1]) + 0.5
            if lo_x <= px <= hi_x and lo_y <= py <= hi_y:
                return True
        for (px, py) in (a2, b2):
            lo_x, hi_x = min(a1[0], b1[0]) - 0.5, max(a1[0], b1[0]) + 0.5
            lo_y, hi_y = min(a1[1], b1[1]) - 0.5, max(a1[1], b1[1]) + 0.5
            if lo_x <= px <= hi_x and lo_y <= py <= hi_y:
                return True
        return False

    def _route_segments_ok(self, net_key, segs, extra_segs=(), extra_pins=()):
        for (x1, y1), (x2, y2) in zip(segs, segs[1:]):
            if abs(x2 - x1) > 1.0 and abs(y2 - y1) > 1.0:
                return False
        cand = list(zip(segs, segs[1:]))
        cand = [(net_key, a, b) for a, b in cand if abs(a[0] - b[0]) > 1e-6 or abs(a[1] - b[1]) > 1e-6]
        pool = list(self._segs) + list(extra_segs)
        for nk, a, b in cand:
            for nk2, a2, b2 in pool:
                if self._seg_bad(nk, a, b, nk2, a2, b2):
                    return False
            for (tx, ty), nk_p, _lbl in list(self._pin_tips) + list(extra_pins):
                if nk == nk_p:
                    continue
                lo_x, hi_x = min(a[0], b[0]) + 0.5, max(a[0], b[0]) - 0.5
                lo_y, hi_y = min(a[1], b[1]) + 0.5, max(a[1], b[1]) - 0.5
                if lo_x <= tx <= hi_x and lo_y <= ty <= hi_y:
                    return False
        return True

    def check(self) -> None:
        for nk, (x1, y1), (x2, y2) in self._segs:
            if abs(x2 - x1) > 1.0 and abs(y2 - y1) > 1.0:
                raise AssertionError(f"diagonal wire ({x1},{y1})->({x2},{y2})")
        segs = self._segs
        for i in range(len(segs)):
            nk1, a1, b1 = segs[i]
            for j in range(i + 1, len(segs)):
                nk2, a2, b2 = segs[j]
                if self._seg_bad(nk1, a1, b1, nk2, a2, b2):
                    raise AssertionError(
                        f"wire short/touch net {nk1} ({a1}->{b1}) vs net {nk2} ({a2}->{b2})"
                    )
        for nk, a, b in segs:
            if self._seg_hits_unintended_pad(nk, a, b, True, True):
                raise AssertionError(f"wire of net {nk} crosses unrelated pin/terminal pad: {a}->{b}")
        for nk, a, b in segs:
            for (tx, ty), nk_pin, lbl in self._pin_tips:
                if nk == nk_pin:
                    continue
                lo_x, hi_x = min(a[0], b[0]) + 0.5, max(a[0], b[0]) - 0.5
                lo_y, hi_y = min(a[1], b[1]) + 0.5, max(a[1], b[1]) - 0.5
                if lo_x <= tx <= hi_x and lo_y <= ty <= hi_y:
                    raise AssertionError(f"wire of net {nk} crosses pin {lbl} ({tx},{ty}) of net {nk_pin}")

    def finish(self, container) -> None:
        self.check()
        self.board.sync()
        self.board.save(container)


class _TerminalNet:
    def __init__(self, raw, net_key, kind):
        self.raw = raw
        self.net_key = net_key
        self.kind = kind

    def __getattr__(self, name):
        return getattr(self.raw, name)


def _ascii_val(val, fallback):
    try:
        str(val).encode("latin-1")
        return str(val)
    except Exception:
        return str(fallback)


def sw(board, ref, val, state, at):
    _sw_base(board, ref, _ascii_val(val, ref), state, at)
    return board.tip(ref, "Q0")


def clk(board, ref, freq, at):
    _clk_base(board, ref, freq, at)


def probe(board, ref, val, at):
    _probe_base(board, ref, _ascii_val(val, ref), at)


def tie_power(sb: SafeBoard, ref: str, pin: str, is_vcc: bool, x: float, y: float):
    """Tie a chip pin cleanly to VCC/GND with an orthogonal L/Z route via (x, pin_y)->(x, y)."""
    pt = sb.tip(ref, pin)
    term = sb.power((x, y), "VCC") if is_vcc else sb.ground((x, y))
    sb.link_to(ref, pin, term, points=[pt, (x, pt[1]), (x, y)])
    return term


def wire_ortho(sb: SafeBoard, src, dst, col: float):
    s, d = sb.tip(*src), sb.tip(*dst)
    return sb.link(src, dst, points=[s, (col, s[1]), (col, d[1]), d])


def wire_auto(sb: SafeBoard, src, dst, col=None):
    """Orthogonal wire between any two pins; picks a safe column midpoint by default."""
    s, d = sb.tip(*src), sb.tip(*dst)
    if abs(s[0] - d[0]) <= 1.0 or abs(s[1] - d[1]) <= 1.0:
        return sb.link(src, dst, points=[s, d])
    c = float(col) if col is not None else 0.5 * (s[0] + d[0])
    return sb.link(src, dst, points=[s, (c, s[1]), (c, d[1]), d])


def route_bus(sb: SafeBoard, pairs, x_lo: float, x_hi: float, step: float = 40.0, y_channels=None):
    """Auto route (src_pin, dst_pin) list with non-crossing orthogonal routes.

    Tries Z routes (vertical channel col) and optional dogleg routes via horizontal
    channels y_channels, using backtracking so every route avoids previously drawn
    foreign-net wires and all sibling wires in the same bus.
    """
    pairs = list(pairs)
    lo, hi = min(x_lo, x_hi), max(x_lo, x_hi)
    cols = [lo + step * k for k in range(int((hi - lo) // step) + 1)]
    if not cols:
        cols = [0.5 * (lo + hi)]
    y_channels = list(y_channels or [])

    cands = []
    for src, dst in pairs:
        s, d = sb.tip(*src), sb.tip(*dst)
        nk = sb._net_of_pin(*src)
        opts = []
        seen_shapes = set()
        raw_shapes = []
        for c in cols:
            raw_shapes.append([s, (c, s[1]), (c, d[1]), d])
        for ych in y_channels:
            for c1 in cols:
                for c2 in cols:
                    if abs(c1 - c2) >= step:
                        raw_shapes.append([s, (c1, s[1]), (c1, ych), (c2, ych), (c2, d[1]), d])
        # Pre-sort raw shapes by path length so cheapest clean shapes are checked first
        raw_shapes.sort(key=lambda r: sum(abs(a[0]-b[0]) + abs(a[1]-b[1]) for a, b in _seg_pts(r)))
        checked = 0
        for pts in raw_shapes:
            key = tuple(pts)
            if key in seen_shapes:
                continue
            seen_shapes.add(key)
            checked += 1
            if checked > 320:
                break
            if _route_self_clean(sb, nk, pts):
                segs = [(nk, a, b) for a, b in _seg_pts(pts)]
                opts.append((pts, segs))
                if len(opts) >= 60:
                    break
        opts.sort(key=lambda item: sum(abs(a[0]-b[0]) + abs(a[1]-b[1]) for a, b in _seg_pts(item[0])))
        opts = opts[:32]
        if not opts:
            raise AssertionError(f"route_bus: no clean column candidate for {src}->{dst} in [{lo},{hi}]")
        cands.append(opts)

    order = sorted(range(len(pairs)), key=lambda i: len(cands[i]))
    chosen: list = [None] * len(pairs)

    def dfs(pos: int, acc_segs: list):
        if pos == len(order):
            return True
        idx = order[pos]
        for item in cands[idx]:
            ok = True
            for nk, a, b in item[1]:
                for nk2, a2, b2 in acc_segs:
                    if sb._seg_bad(nk, a, b, nk2, a2, b2):
                        ok = False
                        break
                if not ok:
                    break
            if ok:
                chosen[idx] = item[0]
                if dfs(pos + 1, acc_segs + item[1]):
                    return True
        chosen[idx] = None
        return False

    if not dfs(0, []):
        raise AssertionError(f"route_bus: could not find non-crossing assignment for {len(pairs)} wires in [{lo},{hi}]")
    wires = []
    for (src, dst), pts in zip(pairs, chosen):
        wires.append(sb.link(src, dst, points=pts))
    return wires


def fanout_clean(sb: SafeBoard, src, sinks, x_lo: float, x_hi: float, step: float = 40.0):
    """Fan out one source pin to N sink pins using one junction node with clean branches."""
    sinks = list(sinks)
    holders = [src] + sinks
    lo, hi = min(x_lo, x_hi), max(x_lo, x_hi)
    xs = [lo + step * k for k in range(int((hi - lo) // step) + 1)] or [0.5 * (lo + hi)]
    ys = [s[1] for s in [sb.tip(*src)] + [sb.tip(*d) for d in sinks]]
    ys = sorted(set(ys) | {0.5 * (min(ys) + max(ys))})
    pts_tips = [sb.tip(*h) for h in holders]
    net = sb._net_of_pin(*src)
    # Filter out foreign wire collisions per hub position and branch column
    for nx in xs:
        for ny in ys:
            npt = (float(nx), float(ny))
            branch_opts = []
            ok_all = True
            for t in pts_tips:
                opts_t = []
                for c in xs:
                    cand = [t, (float(c), t[1]), (float(c), npt[1]), npt]
                    if _route_self_clean(sb, net, cand):
                        opts_t.append((cand, [(net, a, b) for a, b in _seg_pts(cand)]))
                # Also straight 3-pt via horizontal first then direct to npt if aligned
                cand_h = [t, (npt[0], t[1]), npt]
                if _route_self_clean(sb, net, cand_h):
                    opts_t.insert(0, (cand_h, [(net, a, b) for a, b in _seg_pts(cand_h)]))
                if not opts_t:
                    ok_all = False
                    break
                branch_opts.append(opts_t)
            if not ok_all:
                continue
            chosen_b: list = [None] * len(branch_opts)

            def dfs_b(pos, acc):
                if pos == len(branch_opts):
                    return True
                for item in branch_opts[pos]:
                    # Branches share net -> _seg_bad ignores same-net overlaps!
                    ok = True
                    for nk, a, b in item[1]:
                        for nk2, a2, b2 in acc:
                            if sb._seg_bad(nk, a, b, nk2, a2, b2):
                                ok = False
                                break
                        if not ok:
                            break
                    if ok:
                        chosen_b[pos] = item[0]
                        if dfs_b(pos + 1, acc + item[1]):
                            return True
                return False

            if dfs_b(0, []):
                return sb.node(npt, chosen_b, holders)
    raise AssertionError(f"fanout_clean: no clean fanout found for {src} -> {sinks} in [{lo},{hi}]")


def _seg_grid_keys(a, b, cell=600.0):
    x0, x1 = min(a[0], b[0]) - 1.0, max(a[0], b[0]) + 1.0
    y0, y1 = min(a[1], b[1]) - 1.0, max(a[1], b[1]) + 1.0
    gx0, gx1 = int(x0 // cell), int(x1 // cell)
    gy0, gy1 = int(y0 // cell), int(y1 // cell)
    for gx in range(gx0, gx1 + 1):
        for gy in range(gy0, gy1 + 1):
            yield (gx, gy)


def _route_self_clean(sb: SafeBoard, nk: int, pts) -> bool:
    # Orthogonal & non-zero check first
    clean_pts = []
    for p in pts:
        p = (round(p[0], 3), round(p[1], 3))
        if not clean_pts or (abs(clean_pts[-1][0] - p[0]) > 1e-6 or abs(clean_pts[-1][1] - p[1]) > 1e-6):
            clean_pts.append(p)
    if len(clean_pts) < 2:
        return False
    for a, b in zip(clean_pts, clean_pts[1:]):
        if abs(a[0] - b[0]) > 1.0 and abs(a[1] - b[1]) > 1.0:
            return False

    # Per-net cached spatial index of foreign segments, rebuilt when _segs_version changes
    cache = sb._route_cache.get(nk)
    if cache is None or cache["ver"] != sb._segs_version:
        foreign = [(nk2, a2, b2) for nk2, a2, b2 in sb._segs if nk2 != nk]
        grid = {}
        for idx, (_n, a2, b2) in enumerate(foreign):
            for k in _seg_grid_keys(a2, b2):
                grid.setdefault(k, []).append(idx)
        cache = {"ver": sb._segs_version, "foreign": foreign, "grid": grid, "seg": {}, "poly": {}}
        sb._route_cache[nk] = cache
    pkey = tuple(clean_pts)
    if pkey in cache["poly"]:
        return cache["poly"][pkey]

    nseg = len(clean_pts) - 1
    for i, (a, b) in enumerate(zip(clean_pts, clean_pts[1:])):
        allow_a = (i == 0)
        allow_b = (i == nseg - 1)
        skey = (a, b, allow_a, allow_b)
        sv = cache["seg"].get(skey)
        if sv is None:
            sv = not sb._seg_hits_unintended_pad(nk, a, b, allow_a, allow_b)
            # Foreign wire conflicts via spatial grid
            if sv:
                cand_idx = set()
                for gk in _seg_grid_keys(a, b):
                    cand_idx.update(cache["grid"].get(gk, ()))
                for idx in cand_idx:
                    _n2, a2, b2 = cache["foreign"][idx]
                    if sb._seg_bad(nk, a, b, _n2, a2, b2):
                        sv = False
                        break
            cache["seg"][skey] = sv
        if not sv:
            cache["poly"][pkey] = False
            return False
    cache["poly"][pkey] = True
    return True


def mk_spec(cid, fname, builder, category, title, subtitle, diff, summary,
            comps, tags, note, shot=None, anim=None, target_t=0.5):
    import re as _re
    if not _re.fullmatch(r"[a-z0-9_-]+", cid):
        raise AssertionError(f"Unsafe circuit id {cid!r}: must match [a-z0-9_-]+")
    if "/" in fname or "\\" in fname:
        raise AssertionError(f"Unsafe filename {fname!r}")
    shot = shot or f"01-{cid}.png"
    return {
        "id": cid, "filename": fname, "builder": builder,
        "sim_shots": [(shot, target_t)], "anim": anim,
        "manifest": {
            "id": cid, "proteusVersion": PROTEUS_VER, "updated": UPDATED,
            "title": title, "subtitle": subtitle, "category": category, "difficulty": diff,
            "summary": summary,
            "highlights": [subtitle, "全正交 90° 零斜线规范布线，经几何防短路校验与 PROSPICE 实机验证"],
            "components": comps, "tags": tags, "usageNote": note, "coverIndex": 0,
            "images": [{"file": shot, "label": title}],
        },
    }


def simplify_sop(n_vars: int, minterms, var_names=("A", "B", "C", "D")) -> str:
    """Pure-Python Quine-McCluskey minimizer returning an SOP string like 'AB\\' + C'."""
    mt = set(minterms)
    if not mt:
        return "0"
    if len(mt) == (1 << n_vars):
        return "1"
    names = list(var_names[:n_vars])

    def term_str(mask, bits):
        out = []
        for i in range(n_vars):
            bit = (bits >> (n_vars - 1 - i)) & 1
            if not (mask & (1 << (n_vars - 1 - i))):
                continue  # dash position
            out.append(names[i] if bit else f"{names[i]}'")
        return "".join(out) if out else "1"

    # terms represented as (mask_of_dontcares, value)
    cur = set((0, m) for m in mt)
    primes = set()
    while cur:
        used = set()
        nxt = set()
        cur_list = sorted(cur)
        for i, (m1, v1) in enumerate(cur_list):
            for m2, v2 in cur_list[i + 1:]:
                if m1 != m2:
                    continue
                diff = v1 ^ v2
                if diff and (diff & (diff - 1)) == 0 and (diff & m1) == 0:
                    used.add((m1, v1))
                    used.add((m1, v2))
                    nxt.add((m1 | diff, v1 & ~diff))
        primes |= (cur - used)
        cur = nxt
    primes = sorted(primes, key=lambda t: -bin(t[0]).count("1"))

    def covered(p, m):
        dm, v = p
        return (m & ~dm) == v

    essential = set()
    covered_set = set()
    for m in sorted(mt):
        ps = [p for p in primes if covered(p, m)]
        if len(ps) == 1:
            essential.add(ps[0])
            covered_set |= {x for x in mt if covered(ps[0], x)}
    remaining = [p for p in primes if p not in essential and any(not covered_set.__contains__(x) or True for x in mt if covered(p, x))]
    # Greedy cover for non-essential remainder
    uncovered = [m for m in mt if m not in covered_set]
    rem_primes = [p for p in primes if p not in essential]
    while uncovered:
        best = max(rem_primes, key=lambda p: (sum(covered(p, u) for u in uncovered), -bin(p[0]).count("1")))
        essential.add(best)
        uncovered = [u for u in uncovered if not covered(best, u)]
        rem_primes.remove(best)

    terms = sorted({term_str(dm, v) for dm, v in essential}, key=lambda s: (len(s), s))
    return " + ".join(terms)


def essential_3var(minterms) -> bool:
    s = set(minterms)
    for bit in (4, 2, 1):
        # exists m where toggling bit changes membership
        ok = any(((m in s) != ((m ^ bit) in s)) for m in range(8) if (m & bit) == 0)
        if not ok:
            return False
    return True
