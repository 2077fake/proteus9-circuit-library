"""Automatically place component reference/value labels outside wires and symbols.

Proteus stores each visible label (COMPONENT ID / COMPONENT VALUE) as a text block
with a bottom-left anchor in mils.  The builders used generous hand-written label
offsets for some symbols, which left battery and op-amp values crossing wires or
each other.  This module computes a collision-free nearby slot for every visible
reference/value label and rewrites only those anchor coordinates in ROOT.DSN;
electrical data, wires, symbols and netlists stay untouched.

Usage:
    python scripts/arrange_labels.py --check            # audit overlaps only
    python scripts/arrange_labels.py --apply            # rewrite all circuits
    python scripts/arrange_labels.py --apply ana-05-opamp-adder ...
    python scripts/arrange_labels.py --check --json out/label_report.json
"""
from __future__ import annotations

import argparse
import json
import struct
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import repo_env

ENGINE = repo_env.ensure_engine(fetch=False)
if str(ENGINE) not in sys.path:
    sys.path.insert(0, str(ENGINE))

from pds9_automatic_api.project import ProjectContainer, Schematic
from pds9_automatic_api.project.geometry import MIL
from pds9_automatic_api.project.library import Library

CIRCUITS_DIR = ROOT / "circuits"
CHAR_W = 68.0
TEXT_H = 110.0
WIRE_PAD = 12.0
PIN_PAD = 6.0
BODY_PAD = 55.0
MIN_BODY_HALF = 110.0
LINE_GAP = 18.0
LABEL_ATTRS = ("COMPONENT ID", "COMPONENT VALUE")


@dataclass(frozen=True)
class Box:
    x0: float
    y0: float
    x1: float
    y1: float

    def overlaps(self, other: "Box", pad: float = 0.0) -> bool:
        return not (
            self.x1 + pad <= other.x0
            or other.x1 + pad <= self.x0
            or self.y1 + pad <= other.y0
            or other.y1 + pad <= self.y0
        )


def _box(a, b) -> Box:
    return Box(min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1]))


def _pad(box: Box, pad: float) -> Box:
    return Box(box.x0 - pad, box.y0 - pad, box.x1 + pad, box.y1 + pad)


def _seg_hits_box(a, b, box: Box, pad: float = 0.0) -> bool:
    """Liang-Barsky segment vs expanded axis-aligned rectangle."""
    x0, y0, x1, y1 = box.x0 - pad, box.y0 - pad, box.x1 + pad, box.y1 + pad
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    t0, t1 = 0.0, 1.0
    for p, q in ((-dx, ax - x0), (dx, x1 - ax), (-dy, ay - y0), (dy, y1 - ay)):
        if abs(p) < 1e-9:
            if q < 0:
                return False
        else:
            r = q / p
            if p < 0:
                if r > t1:
                    return False
                if r > t0:
                    t0 = r
            else:
                if r < t0:
                    return False
                if r < t1:
                    t1 = r
    return t0 <= t1


def _text_width(text: str) -> float:
    # Slightly wider than measured protection averages; keeps a safe right margin.
    return CHAR_W * max(1, len(text))


class LabelLayout:
    def __init__(self, schematic: Schematic):
        self.sch = schematic
        self.wires: list[tuple[tuple[float, float], tuple[float, float]]] = []
        for wire in schematic.wires():
            for a, b in zip(wire.points, wire.points[1:]):
                if abs(a[0] - b[0]) > 1e-6 or abs(a[1] - b[1]) > 1e-6:
                    self.wires.append((a, b))
        self.records = [r for r in schematic.records() if r is not None]
        self.bodies: list[Box] = []
        self.pin_segs: list[tuple[tuple[float, float], tuple[float, float]]] = []
        self.record_bodies: dict[int, Box] = {}
        for rec in self.records:
            box = self._record_body(rec)
            self.record_bodies[id(rec)] = box
            if box is not None:
                self.bodies.append(box)
        self.terminals: list[Box] = []
        for term in schematic.terminals():
            pts = []
            for name in ("origin", "tip", "pin"):
                p = getattr(term, name, None)
                if isinstance(p, tuple) and len(p) == 2:
                    pts.append(p)
            if not pts:
                continue
            xs = [p[0] for p in pts]
            ys = [p[1] for p in pts]
            self.terminals.append(Box(min(xs) - 55, min(ys) - 45, max(xs) + 55, max(ys) + 45))
        # Outer bounds of the drawing; labels must stay inside the sheet with margin.
        pts = [p for seg in self.wires for p in seg]
        for box in self.bodies + self.terminals:
            pts.extend([(box.x0, box.y0), (box.x1, box.y1)])
        if pts:
            xs = [p[0] for p in pts]
            ys = [p[1] for p in pts]
            self.bounds = Box(min(xs) - 1500, min(ys) - 1200, max(xs) + 1500, max(ys) + 1200)
        else:
            self.bounds = Box(-5000, -3500, 5000, 3500)

    def _record_body(self, rec) -> Box | None:
        try:
            pins = self.sch.pin_points(rec)
        except Exception:
            pins = []
        if pins:
            roots = [p.root for p in pins]
            xs = [p[0] for p in roots]
            ys = [p[1] for p in roots]
            box = Box(min(xs), min(ys), max(xs), max(ys))
            # A two-pin symbol's pin roots lie on one thin line, while its glyph
            # (capacitor plates, LED circle, crystal body, resistor box) reaches
            # sideways beyond the roots.  Give each symbol family a minimum visual
            # half-extent so labels never land on the drawing itself.
            dev = rec.device.upper()
            if "CAP" in dev:
                half = 175.0
            elif "LED" in dev:
                half = 140.0
            elif "RES" in dev:
                half = 100.0
            elif "CRYSTAL" in dev or "XTAL" in dev:
                half = 130.0
            else:
                half = MIN_BODY_HALF
            cx, cy = (box.x0 + box.x1) / 2, (box.y0 + box.y1) / 2
            if box.x1 - box.x0 < 2 * half:
                box = Box(cx - half, box.y0, cx + half, box.y1)
            if box.y1 - box.y0 < 2 * half:
                box = Box(box.x0, cy - half, box.x1, cy + half)
            # Large IC/gate symbols draw a frame that can overhang the pin-root
            # bounding box on a side with no pin (e.g. the top of a 7805 or the
            # bottom of a logic gate).  Extra breathing room there keeps text off
            # the outline.
            pad = BODY_PAD + (70.0 if max(box.x1 - box.x0, box.y1 - box.y0) > 480 else 0.0)
            box = _pad(box, pad)
            for p in pins:
                self.pin_segs.append((p.root, p.tip))
            return box
        ox, oy = rec.origin
        return Box(ox - 90, oy - 90, ox + 90, oy + 90)

    def visible_labels(self, rec) -> dict[str, str]:
        out: dict[str, str] = {}
        if not rec.ref.strip():
            # Interactive symbols (logic state/probe/clock) hide their value blocks
            # in the drawing; moving those hidden anchors has no visual effect.
            return out
        for block in rec.blocks:
            if block.attr in LABEL_ATTRS and block.text.strip() and block.fixed[-1]:
                out[block.attr] = block.text
        return out

    @staticmethod
    def _box(anchor: tuple[float, float], text: str) -> Box:
        """Proteus stores a label anchor at the left edge of its top line."""
        ax, ay = anchor
        return Box(ax, ay - TEXT_H, ax + _text_width(text), ay)

    def _static_collision(self, box: Box, *, strict: bool = True) -> bool:
        if not (self.bounds.x0 <= box.x0 and box.x1 <= self.bounds.x1
                and self.bounds.y0 <= box.y0 and box.y1 <= self.bounds.y1):
            return True
        for a, b in self.wires:
            if _seg_hits_box(a, b, box, WIRE_PAD):
                return True
        for a, b in self.pin_segs:
            if _seg_hits_box(a, b, box, PIN_PAD):
                return True
        for body in self.bodies:
            if box.overlaps(body, pad=4.0 if strict else 0.0):
                return True
        for term in self.terminals:
            if box.overlaps(term):
                return True
        return False

    def _candidates(self, body: Box, widths: tuple[float, float], heights: tuple[float, float]):
        """Yield (penalty_key, anchor_id, anchor_value, box_id, box_value)."""
        w_id, w_val = widths
        group_w = max(w_id, w_val)
        gap_levels = (18.0, 36.0, 58.0, 86.0, 122.0, 166.0, 220.0, 290.0,
                      370.0, 470.0, 590.0, 730.0, 900.0, 1100.0, 1350.0, 1650.0)
        bx0, by0, bx1, by1 = body.x0, body.y0, body.x1, body.y1
        cx = (bx0 + bx1) / 2
        cy = (by0 + by1) / 2
        for gap in gap_levels:
            # Top / bottom: stack reference over value, sharing the left edge.
            # Anchor is top-left; box spans [ay - h, ay] in sheet coordinates.
            xs_top = [
                bx0,
                bx1 - group_w,
                cx - group_w / 2,
                bx0 - 90,
                bx1 - group_w + 90,
                bx0 + 110,
                bx1 - group_w - 110,
            ]
            for xi, x in enumerate(xs_top):
                # Above: value bottom box sits gap above body top; reference above it.
                val_y0 = by1 + gap
                val_top = val_y0 + heights[1]
                id_y0 = val_top + LINE_GAP
                id_top = id_y0 + heights[0]
                score = (
                    gap * 1.0 + abs(x - bx0) * 0.05 + xi * 1.5,
                    gap,
                    0,
                    xi,
                )
                yield (
                    score,
                    {"COMPONENT ID": (x, id_top), "COMPONENT VALUE": (x, val_top)},
                    {"COMPONENT ID": Box(x, id_y0, x + w_id, id_top),
                     "COMPONENT VALUE": Box(x, val_y0, x + w_val, val_top)},
                )
                # Below: reference top box sits gap below body bottom; value below it.
                id_top2 = by0 - gap
                id_y02 = id_top2 - heights[0]
                val_top2 = id_y02 - LINE_GAP
                val_y02 = val_top2 - heights[1]
                yield (
                    (gap * 1.0 + abs(x - bx0) * 0.05 + xi * 1.5 + 14, gap, 1, xi),
                    {"COMPONENT ID": (x, id_top2), "COMPONENT VALUE": (x, val_top2)},
                    {"COMPONENT ID": Box(x, id_y02, x + w_id, id_top2),
                     "COMPONENT VALUE": Box(x, val_y02, x + w_val, val_top2)},
                )
            ys_side = [
                by1,
                cy + LINE_GAP / 2 + heights[0] / 2,
                by0 + heights[0] + LINE_GAP + heights[1],
                by1 + 100,
                by0 + heights[0] + LINE_GAP + heights[1] - 100,
            ]
            # Right / left: reference above value, aligned left edge.
            for yi, id_top0 in enumerate(ys_side):
                id_y00 = id_top0 - heights[0]
                val_top0 = id_y00 - LINE_GAP
                val_y00 = val_top0 - heights[1]
                xr = bx1 + gap
                yield (
                    (gap * 1.0 + 24 + abs(id_top0 - by1) * 0.04 + yi * 2.0, gap, 2, yi),
                    {"COMPONENT ID": (xr, id_top0), "COMPONENT VALUE": (xr, val_top0)},
                    {"COMPONENT ID": Box(xr, id_y00, xr + w_id, id_top0),
                     "COMPONENT VALUE": Box(xr, val_y00, xr + w_val, val_top0)},
                )
                xl = bx0 - gap - group_w
                yield (
                    (gap * 1.0 + 34 + abs(id_top0 - by1) * 0.04 + yi * 2.0, gap, 3, yi),
                    {"COMPONENT ID": (xl, id_top0), "COMPONENT VALUE": (xl, val_top0)},
                    {"COMPONENT ID": Box(xl, id_y00, xl + w_id, id_top0),
                     "COMPONENT VALUE": Box(xl, val_y00, xl + w_val, val_top0)},
                )

    def arrange(self) -> dict:
        stats = {"moved": 0, "labels": 0, "unplaced": 0}
        self.last_anchors: dict[int, dict[str, tuple[float, float]]] = {}
        occupancy: list[Box] = []
        # Place larger / multi-pin parts first so their wider labels get clean space.
        order = sorted(
            self.records,
            key=lambda r: (-len(self.visible_labels(r)), -len(r.pin_slots), r.ref, r.origin),
        )
        # Clear all labels before re-placing? Occupancy starts empty because old labels
        # are all moved; hidden/empty labels are not obstacles.
        for rec in order:
            labels = self.visible_labels(rec)
            if not labels:
                continue
            body = self.record_bodies.get(id(rec)) or Box(rec.origin[0] - 60, rec.origin[1] - 60,
                                                          rec.origin[0] + 60, rec.origin[1] + 60)
            attrs = [a for a in LABEL_ATTRS if a in labels]
            # Always model both slots when both exist; otherwise one slim line.
            attrs_use = [a for a in LABEL_ATTRS if a in labels]
            if len(attrs_use) == 1:
                only = attrs_use[0]
                # Treat the single visible label as a two-slot layout using a zero-width dummy.
                widths = (_text_width(labels[only]), 0.0) if only == "COMPONENT ID" else (0.0, _text_width(labels[only]))
                heights = (TEXT_H, 0.0) if only == "COMPONENT ID" else (0.0, TEXT_H)
                candidates = self._candidates_single(body, only, labels[only])
            else:
                widths = (_text_width(labels["COMPONENT ID"]), _text_width(labels["COMPONENT VALUE"]))
                heights = (TEXT_H, TEXT_H)
                candidates = self._candidates(body, widths, heights)
            chosen = None
            for score, anchors, boxes in candidates:
                bad = False
                for attr, box in boxes.items():
                    if attr not in labels:
                        continue
                    if self._static_collision(box):
                        bad = True
                        break
                    if any(box.overlaps(occ, pad=5.0) for occ in occupancy):
                        bad = True
                        break
                if not bad:
                    chosen = (score, anchors, boxes)
                    break
            if chosen is None:
                # Relax label-vs-body padding and allow slight overlap with terminals,
                # but still avoid wires and other text.
                for score, anchors, boxes in candidates:
                    bad = False
                    for attr, box in boxes.items():
                        if attr not in labels:
                            continue
                        if self._static_collision(box, strict=False):
                            bad = True
                            break
                        if any(box.overlaps(occ, pad=2.0) for occ in occupancy):
                            bad = True
                            break
                    if not bad:
                        chosen = (score, anchors, boxes)
                        break
            if chosen is None:
                stats["unplaced"] += 1
                continue
            _, anchors, boxes = chosen
            self.last_anchors[rec.offset] = {}
            for attr in attrs_use:
                rec_anchor = anchors[attr]
                self.last_anchors[rec.offset][attr] = rec_anchor
                block = next(b for b in rec.blocks if b.attr == attr)
                old = (block.anchor[0] / MIL, block.anchor[1] / MIL)
                if (round(rec_anchor[0], 1), round(rec_anchor[1], 1)) != (round(old[0], 1), round(old[1], 1)):
                    stats["moved"] += 1
                stats["labels"] += 1
                occupancy.append(boxes[attr])
        return stats

    def _candidates_single(self, body: Box, attr: str, text: str):
        w = _text_width(text)
        h = TEXT_H
        bx0, by0, bx1, by1 = body.x0, body.y0, body.x1, body.y1
        cx = (bx0 + bx1) / 2
        cy = (by0 + by1) / 2
        gap_levels = (18.0, 36.0, 58.0, 86.0, 122.0, 166.0, 220.0, 290.0,
                      370.0, 470.0, 590.0, 730.0, 900.0, 1100.0, 1350.0, 1650.0)
        for gap in gap_levels:
            for xi, x in enumerate((bx0, bx1 - w, cx - w / 2, bx0 - 90, bx1 - w + 90)):
                # above: bottom of box gap above body top
                top = by1 + gap + h
                y0 = by1 + gap
                yield ((gap, 0, xi), {attr: (x, top)}, {attr: Box(x, y0, x + w, top)})
                # below: top of box gap below body bottom
                top2 = by0 - gap
                y02 = top2 - h
                yield ((gap + 10, 1, xi), {attr: (x, top2)}, {attr: Box(x, y02, x + w, top2)})
            for yi, top in enumerate((by1, cy + h / 2, by0 + h)):
                xr = bx1 + gap
                yield ((gap + 22, 2, yi), {attr: (xr, top)}, {attr: Box(xr, top - h, xr + w, top)})
                xl = bx0 - gap - w
                yield ((gap + 32, 3, yi), {attr: (xl, top)}, {attr: Box(xl, top - h, xl + w, top)})


def _apply_anchors(data: bytearray, rec, anchors: dict[str, tuple[float, float]]) -> None:
    """Patch bottom-left label anchors in place inside ROOT.DSN (fixed width fields)."""
    cursor = rec.offset
    for block in rec.blocks:
        raw = block.text.encode("latin1")
        if block.attr in anchors:
            ax, ay = anchors[block.attr]
            struct.pack_into(
                "<ii",
                data,
                cursor + 5 + len(raw),
                int(round(ax * MIL)),
                int(round(ay * MIL)),
            )
        cursor += 1 + 4 + len(raw) + 8 + 26 + 13 + len(block.attr) + 1 + 4


def arrange_project(path: Path, *, apply: bool = False) -> dict:
    container = ProjectContainer(path)
    raw = container.members["ROOT.DSN"]
    schematic = Schematic(raw, catalogue=Library())
    layout = LabelLayout(schematic)
    stats = layout.arrange()
    if apply and stats["moved"]:
        data = bytearray(raw)
        # Re-run layout on the same immutable parse: placement used the original
        # record coordinates only as reference, so anchors can be patched directly.
        # Reconstruct chosen anchors by running deterministic arrange on a dry pass.
        # Store anchors during the dry pass so the rewrite is exact.
        anchors_by_ref = layout.last_anchors
        for rec in schematic.records():
            if rec is None:
                continue
            anchors = anchors_by_ref.get(rec.offset)
            if anchors:
                _apply_anchors(data, rec, anchors)
        container.members["ROOT.DSN"] = bytes(data)
        container.save(overwrite=True)
    return stats


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Arrange Proteus component labels cleanly.")
    parser.add_argument("ids", nargs="*", help="Circuit IDs (default: all)")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="audit/report only (default)")
    mode.add_argument("--apply", action="store_true", help="rewrite ROOT.DSN label anchors")
    parser.add_argument("--json", help="write per-circuit report JSON")
    args = parser.parse_args(argv)
    apply = bool(args.apply)
    if args.ids:
        folders = [CIRCUITS_DIR / cid for cid in args.ids]
    else:
        folders = sorted(p for p in CIRCUITS_DIR.iterdir() if p.is_dir())
    results = []
    totals = {"moved": 0, "labels": 0, "unplaced": 0}
    for folder in folders:
        pdsprj_files = sorted(folder.glob("*.pdsprj"))
        if len(pdsprj_files) != 1:
            print(f"[labels] SKIP {folder.name}: expected 1 .pdsprj", flush=True)
            continue
        stats = arrange_project(pdsprj_files[0], apply=apply)
        for k in totals:
            totals[k] += stats[k]
        results.append({"id": folder.name, **stats})
    if args.json:
        out = Path(args.json)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        f"[labels] {'applied' if apply else 'checked'} {len(results)} circuit(s): "
        f"visible={totals['labels']} moved={totals['moved']} unplaced={totals['unplaced']}",
        flush=True,
    )
    return 1 if totals["unplaced"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
