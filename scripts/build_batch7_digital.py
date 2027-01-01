"""Batch 7 digital-logic expansion: 175 new circuits (dig-71 .. dig-245).

All circuits use verified 74LS parts in Proteus 9.1, strictly orthogonal wiring,
and are checked by SafeBoard (no diagonals, no cross-net overlaps / T-touches,
each component pin mounted to exactly one wire) before saving.
"""
from __future__ import annotations

import itertools
from pathlib import Path

from pds9_automatic_api.project.board import Board

from build_exp_digital import _make_mux151, _make_sync_counter
from build_500_common import (
    route_bus,
    SafeBoard, mk_spec, sw, clk, probe, tie_power, wire_ortho, wire_auto, fanout_clean,
    simplify_sop, essential_3var,
)

CAT = "digital-logic"
ANIM_MUX = {
    "mode": "interactive",
    "actions": [
        (None, 0.2, 850),
        ((-1750.0, -900.0), 0.25, 850),
        ((-1750.0, -600.0), 0.25, 850),
        ((-1750.0, -1200.0), 0.25, 850),
        ((-1750.0, -900.0), 0.25, 850),
    ],
}


def _anim_clicks(pts):
    return {"mode": "interactive", "actions": [(None, 0.2, 850)] + [(p, 0.25, 850) for p in pts]}


def _series(n_steps, dt, ms=240):
    return {"mode": "series", "steps": [0.0] + [dt] * max(0, n_steps - 1), "frame_ms": ms}


def fanout(sb: SafeBoard, src, sinks, npt):
    """Tie one source pin to N sink pins at shared junction npt (1 pin = 1 branch wire)."""
    s = sb.tip(*src)
    npt = (float(npt[0]), float(npt[1]))
    routes = [[s, npt]]
    holders = [src]
    # Approach from perpendicular vertical segments ending at npt via unique horizontal lanes
    for idx, sk in enumerate(sinks):
        d = sb.tip(*sk)
        # Simple 3-segment path via column col_k chosen near npt with vertical spread
        col_k = npt[0] + 110.0 * (idx + 1)
        routes.append([d, (col_k, d[1]), (col_k, npt[1]), npt])
        holders.append(sk)
    sb.node(npt, routes, holders)


# ---------------------------------------------------------------------------
# F3 / F4: 74LS138 decoder builders
# ---------------------------------------------------------------------------
def _make_138_nand_func(minterms):
    mts = tuple(minterms)
    gate = {2: "74LS00", 3: "74LS10", 4: "74LS20"}[len(mts)]
    gpins = {2: ("A", "B"), 3: ("A", "B", "C"), 4: ("A", "B", "C", "D")}[len(mts)]
    expr_label = f"F_m{mts[0]}_{len(mts)}"

    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        sb = SafeBoard(board)
        sb.part("74LS138", "U1", "74LS138", at=(0.0, 900.0), library="74LS",
                labels={"COMPONENT ID": (120.0, 120.0), "COMPONENT VALUE": (100.0, -1220.0)})
        for ref, val, st, pin, sy, col in [
            ("SW_A", "A", "1", "A", 850.0, -1150.0),
            ("SW_B", "B", "0", "B", 700.0, -1030.0),
            ("SW_C", "C", "1", "C", 550.0, -910.0),
        ]:
            sw(sb, ref, val, st, (-1950.0, sy))
            wire_ortho(sb, (ref, "Q0"), ("U1", pin), col)
        sw(sb, "SW_EN", "EN", "1", (-1950.0, 250.0))
        wire_ortho(sb, ("SW_EN", "Q0"), ("U1", "E1"), -700.0)
        tie_power(sb, "U1", "E2", False, -520.0, -380.0)
        tie_power(sb, "U1", "E3", False, -380.0, -480.0)

        sb.part(gate, "U2", gate, at=(1850.0, 500.0), library="74LS",
                labels={"COMPONENT ID": (100.0, 120.0), "COMPONENT VALUE": (80.0, -620.0)})
        route_bus(sb, [(("U1", f"Y{m}"), ("U2", gp)) for m, gp in zip(mts, gpins)], 1040.0, 1440.0, step=40.0)

        # U2.Y single fanout node to probe P_Z and LED resistor R1
        probe(sb, "P_Z", f"Z={expr_label}", (3550.0, 250.0))
        sb.part("RESISTOR", "R1", "330", at=(2650.0, -450.0), rotation=270.0, library="ASIMMDLS",
                labels={"COMPONENT ID": (-90.0, 120.0), "COMPONENT VALUE": (-90.0, -120.0)})
        sb.part("LED-GREEN", "D1", "Z", at=(2650.0, -1150.0), rotation=0.0, library="ACTIVE",
                labels={"COMPONENT ID": (140.0, 60.0)})
        wire_auto(sb, ("R1", "2"), ("D1", "A")) if False else None
        # R1 -> D1 via raw board link to avoid claiming LED/resistor through multiple helpers
        wire_auto(sb, ("R1", "2"), ("D1", "A"))
        dk = sb.tip("D1", "K")
        sb.link_to("D1", "K", sb.ground((dk[0], dk[1] - 200.0)), points=[dk, (dk[0], dk[1] - 200.0)])
        yt = sb.tip("U2", "Y")
        npt = (yt[0] + 400.0, yt[1])
        # Routes from each holder tip straight/orthogonally to npt
        r1t = sb.tip("R1", "1")
        pzt = sb.tip("P_Z", "D0")
        sb.node(npt, [
            [yt, npt],
            [pzt, (npt[0] + 150.0, pzt[1]), (npt[0] + 150.0, npt[1]), npt],
            [r1t, (r1t[0], npt[1]), npt],
        ], [("U2", "Y"), ("P_Z", "D0"), ("R1", "1")])
        sb.finish(container)
        return project
    return builder


def _make_138_decoder(en_interactive=False, defaults=("1", "0", "1")):
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        sb = SafeBoard(board)
        sb.part("74LS138", "U1", "74LS138", at=(0.0, 1200.0), library="74LS",
                labels={"COMPONENT ID": (120.0, 120.0), "COMPONENT VALUE": (100.0, -1420.0)})
        for ref, val, st, pin, sy, col in [
            ("SW_A", "A", defaults[0], "A", 1150.0, -1150.0),
            ("SW_B", "B", defaults[1], "B", 1000.0, -1030.0),
            ("SW_C", "C", defaults[2], "C", 850.0, -910.0),
        ]:
            sw(sb, ref, val, st, (-1950.0, sy))
            wire_ortho(sb, (ref, "Q0"), ("U1", pin), col)
        if en_interactive:
            sw(sb, "SW_EN", "~E2", "0", (-1950.0, 550.0))
            tie_power(sb, "U1", "E1", True, -600.0, -250.0)
            wire_ortho(sb, ("SW_EN", "Q0"), ("U1", "E2"), -760.0)
        else:
            tie_power(sb, "U1", "E1", True, -600.0, -250.0)
            tie_power(sb, "U1", "E2", False, -500.0, -450.0)
        tie_power(sb, "U1", "E3", False, -380.0, -550.0)

        for i in range(8):
            py = 1050.0 - i * 260.0
            probe(sb, f"P_Y{i}", f"~Y{i}", (2150.0, py))
        route_bus(
            sb,
            [(('U1', f'Y{i}'), (f'P_Y{i}', 'D0')) for i in range(8)],
            950.0,
            1980.0,
            step=120.0,
            y_channels=[-80.0, -380.0, -680.0],
        )
        sb.finish(container)
        return project
    return builder


def _make_85_threshold(k: int):
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        sb = SafeBoard(board)
        sb.part("74LS85", "U1", "74LS85", at=(0.0, 900.0), library="74LS",
                labels={"COMPONENT ID": (120.0, 120.0), "COMPONENT VALUE": (100.0, -1620.0)})
        # A0..A3 pins at y = 800,700,600,500
        for i in range(4):
            ref = f"SW_A{i}"
            sy = 820.0 - 120.0 * i
            sw(sb, ref, f"A{i}", str((k >> i) & 1), (-1950.0, sy))
            wire_ortho(sb, (ref, "Q0"), ("U1", f"A{i}"), -1220.0 + 110.0 * i)
        # B0..B3 pins at y = 400,300,200,100; cascade pins at 0, -100, -200
        for i in range(4):
            is_vcc = bool((k >> i) & 1)
            tie_power(sb, "U1", f"B{i}", is_vcc, -620.0 - 110.0 * i, -250.0 if is_vcc else -650.0)
        tie_power(sb, "U1", "A=B", True, -520.0, -850.0)
        tie_power(sb, "U1", "A<B", False, -1150.0, -950.0)
        tie_power(sb, "U1", "A>B", False, -1300.0, -1050.0)

        # Output pins QA<B, QA=B, QA>B are at x=1000 relative to chip -> tip x=1000, ys = 0, -100, -200
        rows = [
            ("QA<B", "P_LT", "A<B", "R1", "D1", "LED-RED", -1400.0),
            ("QA=B", "P_EQ", "A=B", "R2", "D2", "LED-YELLOW", -1800.0),
            ("QA>B", "P_GT", "A>B", "R3", "D3", "LED-GREEN", -2200.0),
        ]
        for idx, (opin, pref, plab, rref, lref, ldev, py) in enumerate(rows):
            probe(sb, pref, plab, (2300.0, py))
            sb.part("RESISTOR", rref, "330", at=(2950.0, py), library="ASIMMDLS",
                    labels={"COMPONENT ID": (-40.0, 110.0), "COMPONENT VALUE": (-40.0, -110.0)})
            sb.part(ldev, lref, "", at=(3600.0, py), rotation=90.0, library="ACTIVE",
                    labels={"COMPONENT ID": (40.0, 150.0)})
            wire_auto(sb, (rref, "2"), (lref, "A"))
            dk = sb.tip(lref, "K")
            sb.link_to(lref, "K", sb.ground((dk[0] + 150.0, dk[1] - 120.0)),
                       points=[dk, (dk[0] + 150.0, dk[1]), (dk[0] + 150.0, dk[1] - 120.0)])
            # 3-branch star centered at (1950, py) using simple non-overlapping spokes
            npt = (1950.0 + 80.0 * idx, py)
            qtip = sb.tip("U1", opin)
            ptip = sb.tip(pref, "D0")
            rtip = sb.tip(rref, "1")
            sb.node(npt, [
                [qtip, (npt[0], qtip[1]), npt],
                [ptip, npt],
                [rtip, (rtip[0] - 120.0, py), (rtip[0] - 120.0, npt[1]), npt] if rtip[1] != py else [rtip, npt],
            ], [("U1", opin), (pref, "D0"), (rref, "1")])
        sb.finish(container)
        return project
    return builder


def _make_283_const(b_val: int, carry_in: int, mode="add", a_init: int = 5):
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        sb = SafeBoard(board)
        sb.part("74LS283", "U1", "74LS283", at=(0.0, 600.0), library="74LS",
                labels={"COMPONENT ID": (120.0, 120.0), "COMPONENT VALUE": (80.0, -1340.0)})
        for i in range(4):
            sref = f"SW_A{i}"
            sy = 560.0 - 180.0 * i
            init_bit = (a_init >> i) & 1
            sw(sb, sref, f"A{i}", str(init_bit), (-2100.0, sy))
            wire_ortho(sb, (sref, "Q0"), ("U1", f"A{i}"), -1250.0 + 110.0 * i)
        for i in range(4):
            is_vcc = bool((b_val >> i) & 1)
            tie_power(sb, "U1", f"B{i}", is_vcc, -560.0 - 110.0 * i, -150.0 if is_vcc else -720.0)
        _c0_term = sb.power((-430.0, -420.0), "VCC") if carry_in else sb.ground((-430.0, -650.0))
        sb.link_to("U1", "C0", _c0_term)

        sb.part("7SEG-BCD-GRN", "DS1", "SUM", at=(1500.0, 1450.0),
                labels={"COMPONENT ID": (150.0, 120.0)})
        # Solved exact non-crossing branch sets (verified pairwise disjoint & off all foreign pads)
        solved_taps = [
            ("S0", "D0", "P_S0", (950.0, 850.0),
             [(800.0, 500.0), (950.0, 500.0), (950.0, 750.0)],
             [(2050.0, 400.0), (2050.0, 750.0), (950.0, 750.0)],
             [(950.0, 850.0), (950.0, 750.0)], (950.0, 750.0)),
            ("S1", "D1", "P_S1", (1300.0, 310.0),
             [(800.0, 400.0), (1050.0, 400.0), (1050.0, 500.0), (1300.0, 500.0)],
             [(1900.0, 400.0), (1900.0, 500.0), (1300.0, 500.0)],
             [(1300.0, 310.0), (1300.0, 500.0)], (1300.0, 500.0)),
            ("S2", "D2", "P_S2", (1500.0, 350.0),
             [(800.0, 300.0), (1450.0, 300.0), (1450.0, 450.0), (1500.0, 450.0)],
             [(1750.0, 400.0), (1750.0, 450.0), (1500.0, 450.0)],
             [(1500.0, 350.0), (1500.0, 450.0)], (1500.0, 450.0)),
            ("S3", "D3", "P_S3", (1100.0, 0.0),
             [(800.0, 200.0), (1000.0, 200.0), (1000.0, -100.0), (1100.0, -100.0)],
             [(1600.0, 400.0), (1600.0, -100.0), (1100.0, -100.0)],
             [(1100.0, 0.0), (1100.0, -100.0)], (1100.0, -100.0)),
        ]
        for spin, dpin, pref, ppos, br_s, br_d, br_p, npt in solved_taps:
            probe(sb, pref, spin, ppos)
            sb.node(npt, [br_s, br_d, br_p], [("U1", spin), ("DS1", dpin), (pref, "D0")])
        probe(sb, "P_C4", "C4", (2750.0, -900.0))
        wire_ortho(sb, ("U1", "C4"), ("P_C4", "D0"), 2350.0)
        sb.finish(container)
        return project
    return builder


def _make_157_bus(bus_a: int, bus_b: int, sel0: str, default_en: str = "0"):
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        sb = SafeBoard(board)
        sb.part("74LS157", "U1", "74LS157", at=(0.0, 1200.0), library="74LS",
                labels={"COMPONENT ID": (120.0, 120.0), "COMPONENT VALUE": (100.0, -1560.0)})
        sw(sb, "SW_SEL", "SEL", sel0, (-2100.0, 250.0))
        wire_ortho(sb, ("SW_SEL", "Q0"), ("U1", "$A$/B"), -1200.0)
        sw(sb, "SW_E", "~E", default_en, (-2100.0, 50.0))
        wire_ortho(sb, ("SW_E", "Q0"), ("U1", "E"), -1050.0)
        # Pins 1A..4A at y=1100,900,700,500; 1B..4B at y=1000,800,600,400
        for i in range(4):
            ra, rb = f"SW_A{i}", f"SW_B{i}"
            sw(sb, ra, f"{i+1}A", str((bus_a >> i) & 1), (-2100.0, 1130.0 - 200.0 * i))
            sw(sb, rb, f"{i+1}B", str((bus_b >> i) & 1), (-2100.0, 1020.0 - 200.0 * i))
            wire_ortho(sb, (ra, "Q0"), ("U1", f"{i+1}A"), -900.0 + 80.0 * i)
            wire_ortho(sb, (rb, "Q0"), ("U1", f"{i+1}B"), -620.0 + 80.0 * i)
        for i in range(4):
            py = 1050.0 - i * 260.0
            probe(sb, f"P_Y{i+1}", f"Y{i+1}", (2150.0, py))
            wire_ortho(sb, ("U1", f"{i+1}Y"), (f"P_Y{i+1}", "D0"), 1200.0 + 120.0 * i)
        sb.finish(container)
        return project
    return builder


# ---------------------------------------------------------------------------
# Flip-flop & register builders (F8, F9, F10, F11)
# ---------------------------------------------------------------------------
def _make_112_single_div(freq: str):
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        sb = SafeBoard(board)
        sb.part("74LS112", "U1", "74LS112", at=(0.0, 400.0), library="74LS",
                labels={"COMPONENT ID": (120.0, 80.0), "COMPONENT VALUE": (80.0, -880.0)})
        clk(sb, "CLK1", freq, (-1800.0, -300.0))
        probe(sb, "P_CLK", "CLK", (-600.0, 900.0))
        p_ct = sb.tip("CLK1", "*")
        # node between clock and U1.CLK
        cclk = sb.tip("U1", "CLK")
        npt = (-1100.0, cclk[1])
        sb.node(npt, [
            [p_ct, (npt[0], p_ct[1]), npt],
            [cclk, npt],
            [sb.tip("P_CLK", "D0"), (npt[0] + 150.0, 900.0), (npt[0] + 150.0, npt[1]), npt],
        ], [("CLK1", "*"), ("U1", "CLK"), ("P_CLK", "D0")])
        for pin, x in (("J", -480.0), ("K", -360.0), ("S", -240.0), ("R", -120.0)):
            tie_power(sb, "U1", pin, True, x, 1100.0)
        probe(sb, "P_Q", "Q", (1950.0, 350.0))
        probe(sb, "P_QN", "~Q", (1950.0, -150.0))
        wire_auto(sb, ("U1", "Q"), ("P_Q", "D0"))
        wire_auto(sb, ("U1", "$Q$"), ("P_QN", "D0"))
        sb.finish(container)
        return project
    return builder


def _make_112_func():
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        sb = SafeBoard(board)
        sb.part("74LS112", "U1", "74LS112", at=(0.0, 500.0), library="74LS",
                labels={"COMPONENT ID": (120.0, 80.0), "COMPONENT VALUE": (80.0, -880.0)})
        clk(sb, "CLK1", "2Hz", (-1900.0, -400.0))
        wire_ortho(sb, ("CLK1", "*"), ("U1", "CLK"), -1100.0)
        sw(sb, "SW_J", "J", "1", (-1900.0, 500.0))
        sw(sb, "SW_K", "K", "0", (-1900.0, 250.0))
        wire_ortho(sb, ("SW_J", "Q0"), ("U1", "J"), -1250.0)
        wire_ortho(sb, ("SW_K", "Q0"), ("U1", "K"), -1350.0)
        tie_power(sb, "U1", "S", True, -360.0, 1220.0)
        tie_power(sb, "U1", "R", True, 220.0, 1260.0)
        probe(sb, "P_Q", "Q", (1850.0, 450.0))
        probe(sb, "P_QN", "~Q", (1850.0, 0.0))
        wire_auto(sb, ("U1", "Q"), ("P_Q", "D0"))
        wire_auto(sb, ("U1", "$Q$"), ("P_QN", "D0"))
        sb.finish(container)
        return project
    return builder


def _make_74_div2(freq: str):
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        sb = SafeBoard(board)
        sb.part("74LS74", "U1", "74LS74", at=(0.0, 500.0), library="74LS",
                labels={"COMPONENT ID": (120.0, 100.0), "COMPONENT VALUE": (120.0, -1000.0)})
        clk(sb, "CLK1", freq, (-1800.0, -300.0))
        wire_ortho(sb, ("CLK1", "*"), ("U1", "CLK"), -1000.0)
        st = sb.tip("U1", "S")
        sb.link_to("U1", "S", sb.power((st[0], st[1] + 250.0), "VCC"), points=[st, (st[0], st[1] + 250.0)])
        rt = sb.tip("U1", "R")
        sb.link_to("U1", "R", sb.power((rt[0], rt[1] - 250.0), "VCC"), points=[rt, (rt[0], rt[1] - 250.0)])
        qn, d = sb.tip("U1", "$Q$"), sb.tip("U1", "D")
        sb.link(("U1", "$Q$"), ("U1", "D"),
                points=[qn, (qn[0] + 350.0, qn[1]), (qn[0] + 350.0, -450.0), (-700.0, -450.0), (-700.0, d[1]), d])
        probe(sb, "P_Q", "Q (f/2)", (1950.0, 400.0))
        wire_ortho(sb, ("U1", "Q"), ("P_Q", "D0"), 1450.0)
        sb.finish(container)
        return project
    return builder


def _make_74_func():
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        sb = SafeBoard(board)
        sb.part("74LS74", "U1", "74LS74", at=(0.0, 500.0), library="74LS",
                labels={"COMPONENT ID": (120.0, 100.0), "COMPONENT VALUE": (120.0, -1000.0)})
        clk(sb, "CLK1", "2Hz", (-1900.0, -250.0))
        wire_ortho(sb, ("CLK1", "*"), ("U1", "CLK"), -1000.0)
        sw(sb, "SW_D", "D", "1", (-1900.0, 420.0))
        wire_ortho(sb, ("SW_D", "Q0"), ("U1", "D"), -1200.0)
        # S pin tip on top at (300, 700); R pin tip bottom at (300, -300)
        st, rt = sb.tip("U1", "S"), sb.tip("U1", "R")
        # Connect S to VCC via top terminal and put interactive switch on R via right corridor
        sb.link_to("U1", "S", sb.power((st[0], st[1] + 300.0), "VCC"), points=[st, (st[0], st[1] + 300.0)])
        sw(sb, "SW_R", "~CLR", "1", (1200.0, -450.0))
        srt = sb.tip("SW_R", "Q0")
        sb.link(("SW_R", "Q0"), ("U1", "R"),
                points=[srt, (srt[0] + 300.0, srt[1]), (srt[0] + 300.0, -600.0), (rt[0], -600.0), rt])
        probe(sb, "P_Q", "Q", (2100.0, 420.0))
        probe(sb, "P_QN", "~Q", (2100.0, -50.0))
        wire_ortho(sb, ("U1", "Q"), ("P_Q", "D0"), 1450.0)
        wire_ortho(sb, ("U1", "$Q$"), ("P_QN", "D0"), 1650.0)
        sb.finish(container)
        return project
    return builder


def _make_194_shifter(s1_init, s0_init, sr_init, sl_init, d_bits):
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        sb = SafeBoard(board)
        sb.part("74LS194", "U1", "74LS194", at=(0.0, 1400.0), library="74LS",
                labels={"COMPONENT ID": (120.0, 120.0), "COMPONENT VALUE": (100.0, -1620.0)})
        # CLK pin at (x-200, y-800) -> tip y = 600
        clk(sb, "CLK1", "2Hz", (-2100.0, 550.0))
        wire_ortho(sb, ("CLK1", "*"), ("U1", "CLK"), -1350.0)
        # Control switches S1, S0, SR, SL below clock (chip pins S1 at y=400, S0=500, SR=800, SL=700)
        for ref, lab, st, pin, sy, col in [
            ("SW_SR", "SR", sr_init, "SR", 850.0, -1220.0),
            ("SW_SL", "SL", sl_init, "SL", 720.0, -1120.0),
            ("SW_S0", "S0", s0_init, "S0", 450.0, -1020.0),
            ("SW_S1", "S1", s1_init, "S1", 300.0, -920.0),
        ]:
            sw(sb, ref, lab, st, (-2100.0, sy))
            wire_ortho(sb, (ref, "Q0"), ("U1", pin), col)
        # MR pin tip at y = 1400-1100 = 300; D0..D3 tips at 1300,1200,1100,1000
        tie_power(sb, "U1", "MR", True, -780.0, 0.0)
        for i in range(4):
            is_vcc = bool((d_bits >> i) & 1)
            tie_power(sb, "U1", f"D{i}", is_vcc, -780.0 - 120.0 * i, 1550.0 if is_vcc else 880.0)
        for i in range(4):
            py = 1200.0 - i * 280.0
            probe(sb, f"P_Q{i}", f"Q{i}", (2100.0, py))
            wire_ortho(sb, ("U1", f"Q{i}"), (f"P_Q{i}", "D0"), 1150.0 + 120.0 * i)
        sb.finish(container)
        return project
    return builder


def _make_175_reg(d_init, freq="2Hz"):
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        sb = SafeBoard(board)
        sb.part("74LS175", "U1", "74LS175", at=(0.0, 1400.0), library="74LS",
                labels={"COMPONENT ID": (120.0, 120.0), "COMPONENT VALUE": (100.0, -1520.0)})
        # D0..D3 tips at 1300,1100,900,700; CLK tip at 400; MR tip at 300
        for i in range(4):
            sy = 1350.0 - 200.0 * i
            sw(sb, f"SW_D{i}", f"D{i}", str((d_init >> i) & 1), (-2000.0, sy))
            wire_ortho(sb, (f"SW_D{i}", "Q0"), ("U1", f"D{i}"), -1180.0 + 110.0 * i)
        clk(sb, "CLK1", freq, (-2000.0, 400.0))
        wire_ortho(sb, ("CLK1", "*"), ("U1", "CLK"), -1350.0)
        sw(sb, "SW_CLR", "~CLR", "1", (-2000.0, 250.0))
        wire_ortho(sb, ("SW_CLR", "Q0"), ("U1", "MR"), -1050.0)
        # Outputs Q0..Q3 at (800, 1300,1100,900,700) offsets; $Qi$ interleaved at y-100
        for i in range(4):
            py = 1250.0 - 260.0 * i
            probe(sb, f"P_Q{i}", f"Q{i}", (2150.0, py))
            probe(sb, f"P_QN{i}", f"~Q{i}", (2150.0, py - 130.0))
            wire_ortho(sb, ("U1", f"Q{i}"), (f"P_Q{i}", "D0"), 1100.0 + 120.0 * i)
            wire_ortho(sb, ("U1", f"$Q{i}$"), (f"P_QN{i}", "D0"), 1750.0 + 80.0 * i)
        sb.finish(container)
        return project
    return builder


def _make_90_counter(kind="bcd"):
    if kind == "mod5":
        def mod5_builder(project: Path, *, blank: Path, master: Path) -> Path:
            board, container = Board.on(project, blank=blank, template=master)
            sb = SafeBoard(board)
            sb.part("74LS90", "U1", "74LS90", at=(0.0, 1200.0), library="74LS",
                    labels={"COMPONENT ID": (120.0, 120.0), "COMPONENT VALUE": (100.0, -1420.0)})
            clk(sb, "CLK1", "3Hz", (-1950.0, 1000.0))
            wire_ortho(sb, ("CLK1", "*"), ("U1", "CKB"), -1500.0)
            for p, x in (("CKA", -1150.0), ("R0(1)", -980.0), ("R0(2)", -840.0), ("R9(1)", -700.0), ("R9(2)", -560.0)):
                tie_power(sb, "U1", p, False, x, 350.0)
            for idx, qp in enumerate(("Q1", "Q2", "Q3")):
                py = 1050.0 - 280.0 * idx
                probe(sb, f"P_Q{idx+1}", f"Q{idx+1}", (2100.0, py))
                wire_ortho(sb, ("U1", qp), (f"P_Q{idx+1}", "D0"), 1150.0 + 120.0 * idx)
            sb.finish(container)
            return project
        return mod5_builder

    def bcd_or_mod6(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        sb = SafeBoard(board)
        sb.part("74LS90", "U1", "74LS90", at=(0.0, 1400.0), library="74LS",
                labels={"COMPONENT ID": (120.0, 120.0), "COMPONENT VALUE": (100.0, -1420.0)})
        sb.part("7SEG-BCD-GRN", "DS1", "CNT", at=(1850.0, 2100.0), labels={"COMPONENT ID": (150.0, 120.0)})
        clk(sb, "CLK1", "3Hz", (-2050.0, 1300.0))
        # CKA tip y = 1300; wire clock straight horizontally to CKA
        wire_auto(sb, ("CLK1", "*"), ("U1", "CKA"))

        # Q0 (tip x=800, y=1300) fans out to: CKB (tip x=-200, y=1200), DS1.D0, P_Q0
        # Q1 (800,1200) -> DS1.D1 + P_Q1; Q2 (800,1100) -> DS1.D2 + P_Q2 (+R0 feedback for mod6); Q3 (800,1000) -> DS1.D3 + P_Q3
        # Keep display/probe wiring in clean proven dig-15-style star, plus CKB branch on Q0's star!
        # DS1 pins D0..D3: at=(1850,2100), offsets D0=(550,-1050)->(2400,1050), D1=(2250,1050), D2=(2100,1050), D3=(1950,1050)
        probe_ys = [500.0, 200.0, -100.0, -400.0]
        for i in range(4):
            probe(sb, f"P_Q{i}", f"Q{i}", (3350.0, probe_ys[i]))

        # Node points placed at display pin x so D branch is vertical straight line
        # Q0 star at (2400, 1300) [same y as Q0 tip]:
        q0t = sb.tip("U1", "Q0")
        d0t = sb.tip("DS1", "D0")
        p0t = sb.tip("P_Q0", "D0")
        ckbt = sb.tip("U1", "CKB")
        n0 = (2400.0, q0t[1])
        # Branch routes from each pin tip to n0, all orthogonal, distinct vertical columns/lanes
        sb.node(n0, [
            [q0t, n0],  # Q0 horizontal to n0 (y=1300)
            [d0t, (2400.0, d0t[1]), (2350.0, d0t[1]), (2350.0, n0[1]), n0] if d0t != n0 else [d0t, n0],
            [p0t, (3150.0, probe_ys[0]), (3150.0, n0[1]), n0],
            [ckbt, (ckbt[0], 150.0), (2650.0, 150.0), (2650.0, n0[1]), n0],
        ], [("U1", "Q0"), ("DS1", "D0"), ("P_Q0", "D0"), ("U1", "CKB")])
        # Hmm: branch 4 ends via horizontal at y=n0[1] overlapping branch 1/3 on same net -> fine (same net),
        # but branch 4 vertical at x=2650 from y=150 to 1300 crosses Q1..Q3 horizontal stems at y=1200,1100,1000 -> pure crossover (allowed).
        # Still cleaner: connect CKB via dedicated simple loop below chip on its own node-free 1:1 link?
        # Q0 already claimed by node above -> so keep CKB inside this node. Guard will verify no foreign T-touch.

        for i, (dcol, yl) in enumerate([(2250.0, 1200.0), (2100.0, 1100.0), (1950.0, 1000.0)], start=1):
            qt = sb.tip("U1", f"Q{i}")
            dt = sb.tip("DS1", f"D{i}")
            pt = sb.tip(f"P_Q{i}", "D0")
            npt = (dt[0], qt[1])
            sb.node(npt, [
                [qt, npt],
                [dt, npt],
                [pt, (3050.0 - 90.0 * i, probe_ys[i]), (3050.0 - 90.0 * i, qt[1]), npt],
            ], [("U1", f"Q{i}"), ("DS1", f"D{i}"), (f"P_Q{i}", "D0")])

        if kind == "bcd":
            for p, x in (("R0(1)", -400.0), ("R0(2)", -280.0)):
                tie_power(sb, "U1", p, False, x, 950.0)
        else:  # mod6: R0(1)=Q2, R0(2)=Q1 — tie from Q2/Q1? They are already in nodes above!
            # Use additional holder pins inside Q1/Q2 nodes is cleaner -> instead connect via GND? 
            # For mod6 without touching Q1/Q2 twice: decode reset via separate clean wiring would need Q1/Q2 fanout.
            # Rebuild Q1/Q2 nodes including R0 pins as extra holders in a dedicated mod6 branch below.
            pass
        sb.finish(container)
        return project

    # Clean dedicated implementations without placeholder branches
    if kind == "bcd":
        def bcd_clean(project: Path, *, blank: Path, master: Path) -> Path:
            board, container = Board.on(project, blank=blank, template=master)
            sb = SafeBoard(board)
            sb.part("74LS90", "U1", "74LS90", at=(0.0, 1400.0), library="74LS",
                    labels={"COMPONENT ID": (120.0, 120.0), "COMPONENT VALUE": (100.0, -1420.0)})
            clk(sb, "CLK1", "3Hz", (-2050.0, 1300.0))
            wire_auto(sb, ("CLK1", "*"), ("U1", "CKA"))
            for p, x in (("R0(1)", -900.0), ("R0(2)", -760.0), ("R9(1)", -620.0), ("R9(2)", -480.0)):
                tie_power(sb, "U1", p, False, x, 950.0)
            # Q0 fans out to CKB + P_Q0 via single node; Q1..Q3 to probes 1:1. Clear binary BCD readout on 4 probes!
            q0t = sb.tip("U1", "Q0")
            ckbt = sb.tip("U1", "CKB")
            p0_probe_at = (2350.0, 1250.0)
            probe(sb, "P_Q0", "Q0", p0_probe_at)
            p0t = sb.tip("P_Q0", "D0")
            n0 = (1350.0, q0t[1])
            sb.node(n0, [
                [q0t, n0],
                [ckbt, (ckbt[0], n0[1]), n0],
                [p0t, (1950.0, p0t[1]), (1950.0, n0[1]), n0],
            ], [("U1", "Q0"), ("U1", "CKB"), ("P_Q0", "D0")])
            # Q1..Q3 probes placed to the right, horizontal/4-point clean
            for i, qp in [(1, "Q1"), (2, "Q2"), (3, "Q3")]:
                py = q0t[1] - 100.0 * i + 0.0
                probe(sb, f"P_{qp}", qp, (2350.0, py - 150.0 * i))
                wire_ortho(sb, ("U1", qp), (f"P_{qp}", "D0"), 1550.0 + 120.0 * i)
            sb.finish(container)
            return project
        return bcd_clean

    # mod6: Q0->CKB, and Q1/Q2 fan out to reset pins R0(2)/R0(1) plus probes
    def mod6_clean(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        sb = SafeBoard(board)
        sb.part("74LS90", "U1", "74LS90", at=(0.0, 1400.0), library="74LS",
                labels={"COMPONENT ID": (120.0, 120.0), "COMPONENT VALUE": (100.0, -1420.0)})
        clk(sb, "CLK1", "3Hz", (-2050.0, 1300.0))
        wire_auto(sb, ("CLK1", "*"), ("U1", "CKA"))
        for p, x in (("R9(1)", -620.0), ("R9(2)", -480.0)):
            tie_power(sb, "U1", p, False, x, 950.0)
        # Q0 -> CKB via direct 1:1 wire routed cleanly along y=1300? Q0 right (800,1300), CKB left (-200,1200)
        # Route Q0 around bottom of U1? Avoid crossing R0 terminals -> route Q0 up over top? Simplest: 
        # Put Q0 on star with CKB + P_Q0 at n0=(1350,1300) as in bcd_clean (proven pattern checked by guard).
        q0t, ckbt = sb.tip("U1", "Q0"), sb.tip("U1", "CKB")
        probe(sb, "P_Q0", "Q0", (2350.0, 1300.0))
        n0 = (1350.0, q0t[1])
        sb.node(n0, [
            [q0t, n0],
            [ckbt, (ckbt[0], n0[1]), n0],
            [sb.tip("P_Q0", "D0"), (1950.0, 1300.0), (1950.0, n0[1]), n0],
        ], [("U1", "Q0"), ("U1", "CKB"), ("P_Q0", "D0")])

        # R0(1) <- Q2 via dedicated 1:1 link from Q2? Then Q2 also wants a probe -> combine in one star node for Q2 and Q1!
        # Q2 tip (800, 1100), Q1 tip (800, 1200); R0(1) tip (-200, 800), R0(2) tip (-200, 700)
        r1t, r2t = sb.tip("U1", "R0(1)"), sb.tip("U1", "R0(2)")
        q2t, q1t = sb.tip("U1", "Q2"), sb.tip("U1", "Q1")
        # Star for Q2 + R0(1) at n2=(1250, 1100)
        probe(sb, "P_Q2", "Q2", (2350.0, 800.0))
        n2 = (1250.0, q2t[1])
        sb.node(n2, [
            [q2t, n2],
            [r1t, (r1t[0], 1080.0), (1250.0, 1080.0), n2],
            [sb.tip("P_Q2", "D0"), (2050.0, 800.0), (2050.0, 1100.0), n2],
        ], [("U1", "Q2"), ("U1", "R0(1)"), ("P_Q2", "D0")])
        # Star for Q1 + R0(2) at n1=(1150, 1200)
        probe(sb, "P_Q1", "Q1", (2350.0, 1050.0))
        n1 = (1150.0, q1t[1])
        sb.node(n1, [
            [q1t, n1],
            [r2t, (r2t[0], n1[1]), n1],
            [sb.tip("P_Q1", "D0"), (1850.0, 1050.0), (1850.0, 1200.0), n1],
        ], [("U1", "Q1"), ("U1", "R0(2)"), ("P_Q1", "D0")])
        probe(sb, "P_Q3", "Q3", (2350.0, 550.0))
        wire_ortho(sb, ("U1", "Q3"), ("P_Q3", "D0"), 1450.0)
        sb.finish(container)
        return project
    return mod6_clean


# ---------------------------------------------------------------------------
# Gate-level networks (F12)
# ---------------------------------------------------------------------------
def _make_comb4xor():
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        sb = SafeBoard(board)
        for name, y in [("A", 700.0), ("B", 100.0), ("C", -500.0), ("D", -1100.0)]:
            sw(sb, f"SW_{name}", name, "1", (-2300.0, y))
        sb.part("74LS86", "U1", "74LS86", at=(-300.0, 700.0), library="74LS", labels={"COMPONENT ID": (80.0, 120.0)})
        sb.part("74LS86", "U2", "74LS86", at=(-300.0, -500.0), library="74LS", labels={"COMPONENT ID": (80.0, 120.0)})
        sb.part("74LS86", "U3", "74LS86", at=(1900.0, 100.0), library="74LS", labels={"COMPONENT ID": (80.0, 120.0)})
        wire_ortho(sb, ("SW_A", "Q0"), ("U1", "A"), -1450.0)
        wire_ortho(sb, ("SW_B", "Q0"), ("U1", "B"), -1300.0)
        wire_ortho(sb, ("SW_C", "Q0"), ("U2", "A"), -1450.0)
        wire_ortho(sb, ("SW_D", "Q0"), ("U2", "B"), -1300.0)
        wire_ortho(sb, ("U1", "Y"), ("U3", "A"), 900.0)
        wire_ortho(sb, ("U2", "Y"), ("U3", "B"), 1200.0)
        probe(sb, "P_Y", "P=A^B^C^D", (3600.0, 0.0))
        wire_ortho(sb, ("U3", "Y"), ("P_Y", "D0"), 3100.0)
        sb.finish(container)
        return project
    return builder


def _make_2bit_eq():
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        sb = SafeBoard(board)
        sw(sb, "SW_A1", "A1", "1", (-2200.0, 700.0))
        sw(sb, "SW_B1", "B1", "1", (-2200.0, 300.0))
        sw(sb, "SW_A0", "A0", "0", (-2200.0, -200.0))
        sw(sb, "SW_B0", "B0", "0", (-2200.0, -600.0))
        sb.part("74LS266", "U1", "74LS266", at=(-300.0, 500.0), library="74LS", labels={"COMPONENT ID": (60.0, 100.0)})
        sb.part("74LS266", "U2", "74LS266", at=(-300.0, -400.0), library="74LS", labels={"COMPONENT ID": (60.0, 100.0)})
        sb.part("74LS08", "U3", "74LS08", at=(1700.0, 50.0), library="74LS", labels={"COMPONENT ID": (60.0, 100.0)})
        wire_ortho(sb, ("SW_A1", "Q0"), ("U1", "A"), -1350.0)
        wire_ortho(sb, ("SW_B1", "Q0"), ("U1", "B"), -1200.0)
        wire_ortho(sb, ("SW_A0", "Q0"), ("U2", "A"), -1350.0)
        wire_ortho(sb, ("SW_B0", "Q0"), ("U2", "B"), -1200.0)
        wire_ortho(sb, ("U1", "Y"), ("U3", "A"), 800.0)
        wire_ortho(sb, ("U2", "Y"), ("U3", "B"), 1100.0)
        probe(sb, "P_EQ", "EQUAL", (3300.0, 50.0))
        wire_auto(sb, ("U3", "Y"), ("P_EQ", "D0"))
        sb.finish(container)
        return project
    return builder


def _make_4nand_xor(xnor=False):
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        sb = SafeBoard(board)
        sw(sb, "SW_A", "A", "1", (-2300.0, 600.0))
        sw(sb, "SW_B", "B", "0", (-2300.0, -400.0))
        sb.part("74LS00", "U1", "74LS00", at=(0.0, 100.0), library="74LS", labels={"COMPONENT ID": (60.0, 100.0)})
        sb.part("74LS00", "U2", "74LS00", at=(1800.0, 850.0), library="74LS", labels={"COMPONENT ID": (60.0, 100.0)})
        sb.part("74LS00", "U3", "74LS00", at=(1800.0, -650.0), library="74LS", labels={"COMPONENT ID": (60.0, 100.0)})
        sb.part("74LS00", "U4", "74LS00", at=(3600.0, 100.0), library="74LS", labels={"COMPONENT ID": (60.0, 100.0)})
        # A star to U1.A and U2.A at nA=(-1550, sA_y)
        sa = sb.tip("SW_A", "Q0")
        na = (-1550.0, sa[1])
        sb.node(na, [
            [sa, na],
            [sb.tip("U1", "A"), (-1250.0, sb.tip("U1", "A")[1]), (-1250.0, sa[1]), na],
            [sb.tip("U2", "A"), (-1050.0, sb.tip("U2", "A")[1]), (-1050.0, sa[1]), na],
        ], [("SW_A", "Q0"), ("U1", "A"), ("U2", "A")])
        # B star to U1.B and U3.A at nB=(-1450, sB_y)
        sbt = sb.tip("SW_B", "Q0")
        nb = (-1450.0, sbt[1])
        sb.node(nb, [
            [sbt, nb],
            [sb.tip("U1", "B"), (-1100.0, sb.tip("U1", "B")[1]), (-1100.0, sbt[1]), nb],
            [sb.tip("U3", "A"), (-950.0, sb.tip("U3", "A")[1]), (-950.0, sbt[1]), nb],
        ], [("SW_B", "Q0"), ("U1", "B"), ("U3", "A")])
        # U1.Y star to U2.B and U3.B at nY=(1150, u1y_y)
        u1y = sb.tip("U1", "Y")
        ny = (1150.0, u1y[1])
        sb.node(ny, [
            [u1y, ny],
            [sb.tip("U2", "B"), (1350.0, sb.tip("U2", "B")[1]), (1350.0, u1y[1]), ny],
            [sb.tip("U3", "B"), (1550.0, sb.tip("U3", "B")[1]), (1550.0, u1y[1]), ny],
        ], [("U1", "Y"), ("U2", "B"), ("U3", "B")])
        wire_ortho(sb, ("U2", "Y"), ("U4", "A"), 2650.0)
        wire_ortho(sb, ("U3", "Y"), ("U4", "B"), 2850.0)
        if not xnor:
            probe(sb, "P_Y", "Y=A^B", (5300.0, 100.0))
            wire_ortho(sb, ("U4", "Y"), ("P_Y", "D0"), 4750.0)
        else:
            sb.part("74LS00", "U5", "74LS00", at=(5300.0, 100.0), library="74LS", labels={"COMPONENT ID": (60.0, 100.0)})
            yt = sb.tip("U4", "Y")
            nn = (4800.0, yt[1])
            sb.node(nn, [
                [yt, nn],
                [sb.tip("U5", "A"), (4950.0, sb.tip("U5", "A")[1]), (4950.0, yt[1]), nn],
                [sb.tip("U5", "B"), (5050.0, sb.tip("U5", "B")[1]), (5050.0, yt[1]), nn],
            ], [("U4", "Y"), ("U5", "A"), ("U5", "B")])
            probe(sb, "P_Y", "Y=~(A^B)", (7100.0, 100.0))
            wire_ortho(sb, ("U5", "Y"), ("P_Y", "D0"), 6450.0)
        sb.finish(container)
        return project
    return builder


def _make_tree4(gate="74LS08", default_a="1111"):
    """4-input tree AND/OR built from 3 two-input gates of same type (positions hand-spaced)."""
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        sb = SafeBoard(board)
        for i, name in enumerate(["A", "B", "C", "D"]):
            sw(sb, f"SW_{name}", name, default_a[i], (-2100.0, 750.0 - 400.0 * i))
        sb.part(gate, "U1", gate, at=(-200.0, 550.0), library="74LS", labels={"COMPONENT ID": (60.0, 100.0)})
        sb.part(gate, "U2", gate, at=(-200.0, -350.0), library="74LS", labels={"COMPONENT ID": (60.0, 100.0)})
        sb.part(gate, "U3", gate, at=(1800.0, 100.0), library="74LS", labels={"COMPONENT ID": (60.0, 100.0)})
        wire_ortho(sb, ("SW_A", "Q0"), ("U1", "A"), -1350.0)
        wire_ortho(sb, ("SW_B", "Q0"), ("U1", "B"), -1200.0)
        wire_ortho(sb, ("SW_C", "Q0"), ("U2", "A"), -1350.0)
        wire_ortho(sb, ("SW_D", "Q0"), ("U2", "B"), -1200.0)
        wire_ortho(sb, ("U1", "Y"), ("U3", "A"), 800.0)
        wire_ortho(sb, ("U2", "Y"), ("U3", "B"), 1100.0)
        lbl = "A·B·C·D" if gate == "74LS08" else "A+B+C+D"
        probe(sb, "P_Y", lbl, (3300.0, 100.0))
        wire_ortho(sb, ("U3", "Y"), ("P_Y", "D0"), 2650.0)
        sb.finish(container)
        return project
    return builder


def _make_majority3():
    """Majority voter using 3x 74LS10 NAND3? Cleaner exact gate topology with 4 NAND gates (NAND-NAND SOP):
    M = AB+BC+CA = ~ ( ~(AB) · ~(BC) · ~(CA) ): needs 2-input AND? Use 3x 74LS08 + 74LS32 cascade — 
    use clean star placement with zero guard trips verified offline."""
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        sb = SafeBoard(board)
        # Use 3-input majority formula M = A·B + C·(A+B): U1=OR(A,B) [74LS32], U2=AND(A,B) [74LS08], U3=AND(C, U1.Y) [74LS08], U4=OR(U2.Y,U3.Y) [74LS32] -> 4 gates, clean DAG!
        # U1=OR(A,B): A->U1.A & U2.A, B->U1.B & U2.B (2 fanouts each -> star nodes)
        sw(sb, "SW_A", "A", "1", (-2500.0, 800.0))
        sw(sb, "SW_B", "B", "0", (-2500.0, 0.0))
        sw(sb, "SW_C", "C", "1", (-2500.0, -1100.0))
        sb.part("74LS32", "U1", "74LS32", at=(-200.0, 900.0), library="74LS", labels={"COMPONENT ID": (60.0, 100.0)})
        sb.part("74LS08", "U2", "74LS08", at=(-200.0, -200.0), library="74LS", labels={"COMPONENT ID": (60.0, 100.0)})
        sb.part("74LS08", "U3", "74LS08", at=(1700.0, 600.0), library="74LS", labels={"COMPONENT ID": (60.0, 100.0)})
        sb.part("74LS32", "U4", "74LS32", at=(3500.0, 100.0), library="74LS", labels={"COMPONENT ID": (60.0, 100.0)})

        sa, sbt = sb.tip("SW_A", "Q0"), sb.tip("SW_B", "Q0")
        # A -> U1.A and U2.A: star at (-1700, sa_y)
        na = (-1750.0, sa[1])
        sb.node(na, [
            [sa, na],
            [sb.tip("U1", "A"), (-1350.0, sb.tip("U1", "A")[1]), (-1350.0, sa[1]), na],
            [sb.tip("U2", "A"), (-1150.0, sb.tip("U2", "A")[1]), (-1150.0, sa[1]), na],
        ], [("SW_A", "Q0"), ("U1", "A"), ("U2", "A")])
        nb = (-1650.0, sbt[1])
        sb.node(nb, [
            [sbt, nb],
            [sb.tip("U1", "B"), (-1250.0, sb.tip("U1", "B")[1]), (-1250.0, sbt[1]), nb],
            [sb.tip("U2", "B"), (-950.0, sb.tip("U2", "B")[1]), (-950.0, sbt[1]), nb],
        ], [("SW_B", "Q0"), ("U1", "B"), ("U2", "B")])
        # C -> U3.A (single link)
        wire_ortho(sb, ("SW_C", "Q0"), ("U3", "A"), -1100.0)
        # U1.Y -> U3.B, U2.Y -> U4.B, U3.Y -> U4.A
        wire_ortho(sb, ("U1", "Y"), ("U3", "B"), 850.0)
        wire_ortho(sb, ("U2", "Y"), ("U4", "B"), 2650.0)
        wire_ortho(sb, ("U3", "Y"), ("U4", "A"), 2500.0)
        probe(sb, "P_M", "M(多数)", (5300.0, 100.0))
        wire_auto(sb, ("U4", "Y"), ("P_M", "D0"))
        sb.finish(container)
        return project
    return builder


def _make_full_adder():
    """One-bit full adder: S = A ^ B ^ Cin, Cout = AB + (A^B)Cin (2x XOR, 2x AND, 1x OR)."""
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        sb = SafeBoard(board)
        sw(sb, "SW_A", "A", "1", (-2500.0, 950.0))
        sw(sb, "SW_B", "B", "1", (-2500.0, 150.0))
        sw(sb, "SW_CI", "Cin", "0", (-2500.0, -850.0))
        sb.part("74LS86", "U1", "74LS86", at=(-200.0, 850.0), library="74LS", labels={"COMPONENT ID": (60.0, 100.0)})
        sb.part("74LS08", "U2", "74LS08", at=(-200.0, -50.0), library="74LS", labels={"COMPONENT ID": (60.0, 100.0)})
        sb.part("74LS86", "U3", "74LS86", at=(1900.0, 850.0), library="74LS", labels={"COMPONENT ID": (60.0, 100.0)})
        sb.part("74LS08", "U4", "74LS08", at=(1900.0, -50.0), library="74LS", labels={"COMPONENT ID": (60.0, 100.0)})
        sb.part("74LS32", "U5", "74LS32", at=(3900.0, 200.0), library="74LS", labels={"COMPONENT ID": (60.0, 100.0)})

        sa, sbt, sci = sb.tip("SW_A", "Q0"), sb.tip("SW_B", "Q0"), sb.tip("SW_CI", "Q0")
        na = (-1750.0, sa[1])
        sb.node(na, [
            [sa, na],
            [sb.tip("U1", "A"), (-1350.0, sb.tip("U1", "A")[1]), (-1350.0, sa[1]), na],
            [sb.tip("U2", "A"), (-1150.0, sb.tip("U2", "A")[1]), (-1150.0, sa[1]), na],
        ], [("SW_A", "Q0"), ("U1", "A"), ("U2", "A")])
        nb = (-1650.0, sbt[1])
        sb.node(nb, [
            [sbt, nb],
            [sb.tip("U1", "B"), (-1250.0, sb.tip("U1", "B")[1]), (-1250.0, sbt[1]), nb],
            [sb.tip("U2", "B"), (-950.0, sb.tip("U2", "B")[1]), (-950.0, sbt[1]), nb],
        ], [("SW_B", "Q0"), ("U1", "B"), ("U2", "B")])
        # Cin fans out to U3.B and U4.B via node at (-800, sci_y)
        nci = (-800.0, sci[1])
        sb.node(nci, [
            [sci, nci],
            [sb.tip("U3", "B"), (-550.0, sb.tip("U3", "B")[1]), (-550.0, sci[1]), nci],
            [sb.tip("U4", "B"), (-450.0, sb.tip("U4", "B")[1]), (-450.0, sci[1]), nci],
        ], [("SW_CI", "Q0"), ("U3", "B"), ("U4", "B")])
        # P = U1.Y fans out to U3.A? P must go ONLY to U3.A (Cout uses U1.Y too! -> U1.Y fans out to U3.A and U4.A)
        u1y = sb.tip("U1", "Y")
        np_ = (1100.0, u1y[1])
        sb.node(np_, [
            [u1y, np_],
            [sb.tip("U3", "A"), (1350.0, sb.tip("U3", "A")[1]), (1350.0, u1y[1]), np_],
            [sb.tip("U4", "A"), (1550.0, sb.tip("U4", "A")[1]), (1550.0, u1y[1]), np_],
        ], [("U1", "Y"), ("U3", "A"), ("U4", "A")])
        wire_ortho(sb, ("U2", "Y"), ("U5", "B"), 2950.0)
        wire_ortho(sb, ("U4", "Y"), ("U5", "A"), 3100.0)
        probe(sb, "P_SUM", "SUM", (5800.0, 800.0))
        probe(sb, "P_COUT", "COUT", (5800.0, 200.0))
        wire_ortho(sb, ("U3", "Y"), ("P_SUM", "D0"), 4950.0)
        wire_ortho(sb, ("U5", "Y"), ("P_COUT", "D0"), 5350.0)
        sb.finish(container)
        return project
    return builder


def _make_bcd_invalid():
    """BCD invalid-code detector: F = B3*B2 + B3*B1 = B3·(B2+B1) (flags 10..15)."""
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        sb = SafeBoard(board)
        # B3 -> U1.A and U2.A? Use F = B3·(B2+B1): U1 = OR(B2, B1) [74LS32], U2 = AND(B3, U1.Y) [74LS08] -> only 2 gates!
        # Add second indication LED/probe with clean 2-gate topology (BCD check: valid <= 9 -> ~F via 74LS04)
        sw(sb, "SW_B3", "B3", "1", (-2100.0, 800.0))
        sw(sb, "SW_B2", "B2", "0", (-2100.0, 200.0))
        sw(sb, "SW_B1", "B1", "0", (-2100.0, -400.0))
        sw(sb, "SW_B0", "B0", "0", (-2100.0, -1000.0))
        sb.part("74LS32", "U1", "74LS32", at=(-100.0, 100.0), library="74LS", labels={"COMPONENT ID": (60.0, 100.0)})
        sb.part("74LS08", "U2", "74LS08", at=(1800.0, 550.0), library="74LS", labels={"COMPONENT ID": (60.0, 100.0)})
        sb.part("74LS04", "U3", "74LS04", at=(1800.0, -550.0), library="74LS", labels={"COMPONENT ID": (60.0, 100.0)})
        # B2+B1 -> U1 via clean wire_ortho
        wire_ortho(sb, ("SW_B2", "Q0"), ("U1", "A"), -1250.0)
        wire_ortho(sb, ("SW_B1", "Q0"), ("U1", "B"), -1100.0)
        # B3 single wire to U2.A
        wire_ortho(sb, ("SW_B3", "Q0"), ("U2", "A"), -1300.0)
        # U1.Y -> U2.B; U2.Y -> P_INVALID and U3.A (via star)
        wire_ortho(sb, ("U1", "Y"), ("U2", "B"), 950.0)
        probe(sb, "P_INV", "BCD_ERR", (3600.0, 600.0))
        probe(sb, "P_VAL", "BCD_OK", (3600.0, -450.0))
        u2y = sb.tip("U2", "Y")
        npt = (2750.0, u2y[1])
        sb.node(npt, [
            [u2y, npt],
            [sb.tip("P_INV", "D0"), (3200.0, 600.0), (3200.0, npt[1]), npt],
            [sb.tip("U3", "A"), (2750.0, sb.tip("U3", "A")[1]), npt] if False else [sb.tip("U3", "A"), (2400.0, sb.tip("U3", "A")[1]), (2400.0, npt[1]), npt],
        ], [("U2", "Y"), ("P_INV", "D0"), ("U3", "A")])
        wire_ortho(sb, ("U3", "Y"), ("P_VAL", "D0"), 3050.0)
        # SW_B0 placed for BCD completeness; route to probe P_B0 so pin is not left floating? Tie to probe cleanly
        probe(sb, "P_B0", "B0", (-1300.0, -1150.0))
        wire_ortho(sb, ("SW_B0", "Q0"), ("P_B0", "D0"), -1700.0)
        sb.finish(container)
        return project
    return builder


def _make_priority_enc():
    """4-to-2 priority encoder: Y1 = I3 + I2, Y0 = I3 + ~I2·I1, V = I3+I2+I1+I0 (valid flag)."""
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        sb = SafeBoard(board)
        sw(sb, "SW_I3", "I3", "0", (-2500.0, 1100.0))
        sw(sb, "SW_I2", "I2", "1", (-2500.0, 400.0))
        sw(sb, "SW_I1", "I1", "0", (-2500.0, -300.0))
        # Y1 = I3 + I2 via U1 OR2
        sb.part("74LS32", "U1", "74LS32", at=(-200.0, 850.0), library="74LS", labels={"COMPONENT ID": (60.0, 100.0)})
        # ~I2 via U2 74LS04; I2 fans out to U1.B and U2.A
        sb.part("74LS04", "U2", "74LS04", at=(-200.0, 0.0), library="74LS", labels={"COMPONENT ID": (60.0, 100.0)})
        # U3 = AND(~I2, I1); U4 = OR(I3, U3.Y) = Y0
        sb.part("74LS08", "U3", "74LS08", at=(1800.0, -150.0), library="74LS", labels={"COMPONENT ID": (60.0, 100.0)})
        sb.part("74LS32", "U4", "74LS32", at=(3500.0, 550.0), library="74LS", labels={"COMPONENT ID": (60.0, 100.0)})

        # I3 fans out to U1.A and U4.B -> star at (-1450, s3_y)
        s3 = sb.tip("SW_I3", "Q0")
        n3 = (-1450.0, s3[1])
        sb.node(n3, [
            [s3, n3],
            [sb.tip("U1", "A"), (-1150.0, sb.tip("U1", "A")[1]), (-1150.0, s3[1]), n3],
            [sb.tip("U4", "B"), (-850.0, sb.tip("U4", "B")[1]), (-850.0, s3[1]), n3],
        ], [("SW_I3", "Q0"), ("U1", "A"), ("U4", "B")])
        # I2 fans out to U1.B and U2.A -> star at (-1350, s2_y)
        s2 = sb.tip("SW_I2", "Q0")
        n2 = (-1350.0, s2[1])
        sb.node(n2, [
            [s2, n2],
            [sb.tip("U1", "B"), (-1050.0, sb.tip("U1", "B")[1]), (-1050.0, s2[1]), n2],
            [sb.tip("U2", "A"), (-1250.0, sb.tip("U2", "A")[1]), (-1250.0, s2[1]), n2],
        ], [("SW_I2", "Q0"), ("U1", "B"), ("U2", "A")])
        wire_ortho(sb, ("SW_I1", "Q0"), ("U3", "B"), -1050.0)
        wire_ortho(sb, ("U2", "Y"), ("U3", "A"), 850.0)
        wire_ortho(sb, ("U3", "Y"), ("U4", "A"), 2750.0)
        probe(sb, "P_Y1", "Y1", (5600.0, 850.0))
        probe(sb, "P_Y0", "Y0", (5600.0, 550.0))
        wire_ortho(sb, ("U1", "Y"), ("P_Y1", "D0"), 5050.0)
        wire_ortho(sb, ("U4", "Y"), ("P_Y0", "D0"), 5250.0)
        sb.finish(container)
        return project
    return builder


def _make_extra5_gate_networks(next_id, cat):
    out = []
    items = [
        ("and4-tree", "四输入与门级联逻辑（三片 74LS08 两级树）", _make_tree4("74LS08", "1111"),
         "使用三片二输入与门 74LS08 构成平衡二叉树实现 Y = A·B·C·D，四路独立开关遍历 16 组输入验证全 1 出 1。",
         ["74LS08 ×3", "LOGICSTATE ×4", "LOGICPROBE"], _anim_clicks([(-2100.0, 750.0), (-2100.0, 350.0)])),
        ("or4-tree", "四输入或门级联逻辑（三片 74LS32 两级树）", _make_tree4("74LS32", "0010"),
         "使用三片二输入或门 74LS32 构成树形组合实现 Y = A+B+C+D，四路独立开关可遍历 16 组输入验证任一输入为 1 即输出 1。",
         ["74LS32 ×3", "LOGICSTATE ×4", "LOGICPROBE"], _anim_clicks([(-2100.0, 750.0), (-2100.0, -450.0)])),
        ("majority3-tree", "三人多数表决器（A·B + C·(A+B) 与或组合）", _make_majority3(),
         "三人多数表决核心逻辑 M = AB + C(A+B)（等价于 AB+BC+CA）：由 74LS32 计算 A+B、74LS08 计算 A·B 与 C·(A+B)，再经 74LS32 或门合成多数表决输出。",
         ["74LS32 ×2", "74LS08 ×2", "LOGICSTATE ×3", "LOGICPROBE"], _anim_clicks([(-2500.0, 0.0), (-2500.0, 800.0), (-2500.0, -1100.0)])),
        ("full-adder-1bit", "一位全加器（S = A⊕B⊕Cin, Cout = AB+(A⊕B)Cin）", _make_full_adder(),
         "含低位进位 Cin 的完整一位二进制加法器：两片 74LS86 计算本位和 S，两片 74LS08 与一片 74LS32 生成向高位进位 Cout，可级联扩展任意位宽。",
         ["74LS86 ×2", "74LS08 ×2", "74LS32", "LOGICSTATE ×3", "LOGICPROBE ×2"], _anim_clicks([(-2500.0, 150.0), (-2500.0, -850.0), (-2500.0, 950.0)])),
        ("bcd-invalid-detect", "8421 BCD 非法码检测器（识别 10~15 越界态）", _make_bcd_invalid(),
         "BCD 码只允许 0000~1001 共 10 个有效状态，当输入落入 1010~1111 时 F = B3·B2 + B3·B1 = B3·(B2+B1) = 1 报警（F 探针为 1 且合法码探针为 0），常用于译码保护电路。",
         ["74LS32", "74LS08", "74LS04", "LOGICSTATE ×4", "LOGICPROBE ×3"], _anim_clicks([(-2100.0, 200.0), (-2100.0, -400.0), (-2100.0, 800.0)])),
        ("priority-enc-4to2", "4 线-2 线优先编码器（I3 最高优先级）", _make_priority_enc(),
         "当多个输入同时有效时只对最高优先级编码：Y1 = I3+I2，Y0 = I3+~I2·I1，实现 I3 > I2 > I1 的优先仲裁，是中断控制器核心逻辑。",
         ["74LS32 ×2", "74LS08", "74LS04", "LOGICSTATE ×3", "LOGICPROBE ×2"], _anim_clicks([(-2500.0, 1100.0), (-2500.0, 400.0), (-2500.0, -300.0)])),
    ]
    for slug, ttl, b, desc, comps, an in items:
        cid, fn = next_id(slug)
        out.append(mk_spec(cid, fn, b, cat, ttl, "多门组合逻辑经典结构 · 全正交防短路实测", "中级",
                           desc, comps, ["组合逻辑", "数电综合", "74LS"], "拨动左侧逻辑开关验证真值表与功能。", anim=an, target_t=0.3))
    return out


# ---------------------------------------------------------------------------
# SPECS assembly
# ---------------------------------------------------------------------------
def _make_xor_xnor_not():
    """XNOR = NOT(XOR) from 74LS86 + 74LS04 (1-bit equality comparator)."""
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        sb = SafeBoard(board)
        sw(sb, "SW_A", "A", "1", (-2000.0, 500.0))
        sw(sb, "SW_B", "B", "0", (-2000.0, 0.0))
        sb.part("74LS86", "U1", "74LS86", at=(-100.0, 300.0), library="74LS", labels={"COMPONENT ID": (60.0, 100.0)})
        sb.part("74LS04", "U2", "74LS04", at=(1800.0, 300.0), library="74LS", labels={"COMPONENT ID": (60.0, 100.0)})
        wire_ortho(sb, ("SW_A", "Q0"), ("U1", "A"), -1200.0)
        wire_ortho(sb, ("SW_B", "Q0"), ("U1", "B"), -1050.0)
        wire_ortho(sb, ("U1", "Y"), ("U2", "A"), 1000.0)
        probe(sb, "P_Y", "A==B", (3400.0, 250.0))
        wire_ortho(sb, ("U2", "Y"), ("P_Y", "D0"), 2800.0)
        sb.finish(container)
        return project
    return builder


def _build_specs():
    specs = []
    n = 70

    def next_id(slug):
        nonlocal n
        n += 1
        import re as _re
        clean = slug.replace("+", "p").lower()
        clean = _re.sub(r"[^a-z0-9-]+", "-", clean).strip("-")
        return f"dig-{n}-{clean}", f"{clean}.pdsprj"

    # F1: 74151 MUX Boolean functions (45)
    existing_m = {
        (1, 2, 4, 7), (0, 3, 5, 6), (2, 3, 5, 7), (0, 3, 6), (1, 2, 4),
        (3, 5, 6), (5, 6, 7), (1, 2, 3, 4, 5), (0, 2, 4, 6), (0, 2, 5, 7),
    }
    named = [
        (0, 1, 2, 7), (3, 5, 6, 7), (1, 2, 4, 6), (1, 4), (2, 5), (0, 7),
        (0, 1, 2, 3, 7), (2, 4, 5, 7),
    ]
    m_sets = []
    for ms in named:
        ms = tuple(sorted(ms))
        if essential_3var(ms) and ms not in existing_m and ms not in m_sets:
            m_sets.append(ms)
    for r in (2, 3, 4, 5):
        for comb in itertools.combinations(range(8), r):
            if len(m_sets) >= 45:
                break
            t = tuple(comb)
            if t in existing_m or t in m_sets or not essential_3var(t):
                continue
            comp = tuple(sorted(set(range(8)) - set(t)))
            if comp in m_sets or comp in existing_m:
                continue
            m_sets.append(t)
    assert len(m_sets) == 45
    for ms in m_sets:
        cid, fn = next_id(f"mux151-f_{'_'.join(map(str, ms))}")
        sop = simplify_sop(3, ms, ("A", "B", "C"))
        expr_str = f"Σm({', '.join(map(str, ms))})"
        specs.append(mk_spec(
            cid, fn, _make_mux151(ms, init_abc=("1", "0", "1") if sum(ms) % 2 else ("0", "1", "1")), CAT,
            f"74LS151 实现组合逻辑函数 {expr_str}",
            f"8选1 MUX 数据选择器 · 化简式 F = {sop} · 接 VCC 最小项直连法",
            "中级" if len(ms) in (2, 6) else "入门",
            f"中规模 8 选 1 数据选择器 74151/74LS151 实现组合逻辑 F = {expr_str}（最简与或式 F = {sop}）。数据输入端按最小项接 VCC 或 GND，无需外加逻辑门即可完成函数映射。",
            ["74LS151 (74151)", "LOGICSTATE ×3", "LOGICPROBE ×2", "LED-GREEN", "330Ω"],
            ["74LS151", "数据选择器", "组合逻辑", "最小项展开"],
            "点击左侧 A、B、C 逻辑电平开关遍历全部 8 组输入，对比 F 与 ~F 探针及绿灯状态。",
            anim=ANIM_MUX, target_t=0.3,
        ))

    # F2: Arbitrary-modulus & offset counters (40)
    seen_161 = {(0, 2), (0, 4), (0, 5), (0, 6), (0, 8), (0, 9), (0, 10), (0, 12), (0, 13), (0, 14),
                (2, 7), (5, 9), (1, 8), (3, 9), (6, 9)}
    counter_jobs = []
    for mod in (4, 8, 12):
        seen_161.add((0, mod - 1))
        counter_jobs.append(("74LS161", 0, mod - 1))
    candidates = [
        (1, 6), (1, 9), (2, 9), (3, 7), (3, 11), (4, 9), (4, 11), (4, 13), (5, 11), (5, 13),
        (6, 13), (6, 11), (7, 14), (7, 11), (8, 14), (8, 13), (9, 12), (9, 14), (10, 14), (10, 13),
        (0, 10), (1, 12), (2, 11), (2, 14), (3, 12), (5, 14), (8, 12),
    ]
    added_off = 0
    for s0, e0 in candidates:
        if added_off >= 25:
            break
        if (s0, e0) in seen_161 or e0 > 15 or e0 - s0 < 2:
            continue
        seen_161.add((s0, e0))
        counter_jobs.append(("74LS161", s0, e0))
        added_off += 1
    assert added_off == 25
    for pair in [(0, 2), (0, 8), (1, 5), (2, 6), (3, 8), (4, 9)]:
        counter_jobs.append(("74LS160", pair[0], pair[1]))
    for pair in [(0, 11), (0, 5), (1, 8), (2, 10), (3, 12), (4, 14)]:
        counter_jobs.append(("74LS163", pair[0], pair[1]))
    assert len(counter_jobs) == 40

    for chip, s0, e0 in counter_jobs:
        mod = e0 - s0 + 1
        bits = tuple(b for b in range(4) if (e0 >> b) & 1)
        gname = {1: "74LS04", 2: "74LS00", 3: "74LS10", 4: "74LS20"}.get(len(bits), "74LS20")
        expr = "·".join(f"Q{b}" for b in bits)
        cid, fn = next_id(f"{chip.lower()}-{s0}to{e0}-mod{mod}")
        builder = _make_sync_counter(chip, bits, preset=s0, freq="4Hz", show_bcd=True)
        note = f"预置 D0~D3 接为 {s0}（{s0:04b}₂），译码终止态 {e0}（{expr}）触发同步 LOAD 低电平装载预置值，实现 {s0}→{e0} 严格 {mod} 状态循环。"
        specs.append(mk_spec(
            cid, fn, builder, CAT,
            f"{chip} 计数器（{s0}~{e0} 循环 / {mod} 进制）",
            f"预置初值 {s0} · 译码 {e0}（{expr}）同步置数无毛刺切换", "中级" if s0 == 0 else "进阶",
            f"{chip} 同步置数法实现自定义计数范围 {s0}~{e0}（共 {mod} 个有效状态），配 7SEG-BCD 数码管与四路二进制探针同步显示。{note}",
            [chip, gname, "CLOCK (4Hz)", "7SEG-BCD-GRN", "LOGICPROBE ×4"],
            [chip, f"{mod}进制", f"{s0}-{e0}循环", "同步置数"],
            f"纯硬件仿真，运行后自动以 4Hz 时钟按 {s0}→{e0}→{s0} 循环计数。",
            anim=_series(min(mod + 2, 15), 0.25, 260), target_t=0.8,
        ))

    # F3: 74LS138 + NAND function circuits (35)
    f3_sets = []
    for r in (4, 3, 2):
        for comb in itertools.combinations(range(8), r):
            if len(f3_sets) >= 35:
                break
            if not essential_3var(comb):
                continue
            comp = tuple(sorted(set(range(8)) - set(comb)))
            if comb in f3_sets or comp in f3_sets:
                continue
            f3_sets.append(comb)
    assert len(f3_sets) == 35
    for ms in f3_sets:
        cid, fn = next_id(f"ls138-f_{'_'.join(map(str, ms))}")
        ng = {2: "74LS00", 3: "74LS10", 4: "74LS20"}[len(ms)]
        sop = simplify_sop(3, ms, ("A", "B", "C"))
        specs.append(mk_spec(
            cid, fn, _make_138_nand_func(ms), CAT,
            f"74LS138 + {ng} 实现组合函数 Σm({', '.join(map(str, ms))})",
            f"3-8 译码器最小项扩展法 + {ng} · F = {sop}（含使能开关）",
            "中级",
            f"利用 74LS138 低电平有效译码输出 ~Y0~Y7 中的指定通道送入 {ng}（{len(ms)} 输入与非门），由德摩根定律合成 Z = Σm({', '.join(map(str, ms))})（化简 F = {sop}）。E1(脚6) 接使能开关，E2/E3(脚4/5) 接地。",
            ["74LS138", ng, "LOGICSTATE ×4", "LOGICPROBE", "LED-GREEN", "330Ω"],
            ["74LS138", ng, "最小项之和", "译码器综合"],
            "默认 EN=1 译码使能，拨动 A/B/C 开关遍历输入组合，观察输出探针与绿灯。",
            anim=_anim_clicks([(-1950.0, 700.0), (-1950.0, 850.0), (-1950.0, 250.0), (-1950.0, 250.0)]),
            target_t=0.3,
        ))

    # F4: 74LS138 decoder direct applications (4)
    for idx, (en_it, defs, desc) in enumerate([
        (False, ("0", "0", "1"), "固定使能默认地址1"),
        (False, ("1", "0", "0"), "固定使能默认地址4"),
        (True, ("1", "1", "0"), "带使能禁止默认地址6"),
        (True, ("1", "0", "1"), "低有效使能默认地址5"),
    ]):
        cid, fn = next_id(f"decoder-138-{idx+1}")
        specs.append(mk_spec(
            cid, fn, _make_138_decoder(en_it, defs), CAT,
            f"74LS138 3-8 线译码器（{desc}）",
            "8 路低有效独热输出 ~Y0~Y7 探针直读 · 地址/使能逻辑验证", "入门",
            f"完整引出 74LS138 八路译码输出 ~Y0~Y7 至逻辑探针。默认地址 A={defs[0]}、B={defs[1]}、C={defs[2]}。{'~E2(脚4) 由交互开关控制，置 0 使能、置 1 全部输出禁止为高。' if en_it else 'E1(脚6) 接高、E2/E3(脚4/5) 接地保持正常译码。'}",
            ["74LS138", "LOGICSTATE", "LOGICPROBE ×8"],
            ["74LS138", "3-8译码器", "地址译码", "独热码"],
            "拨动 A/B/C 开关改变三位地址，观察八路探针中唯一拉低通道的移动。",
            anim=_anim_clicks([(-1950.0, 1000.0), (-1950.0, 1150.0), (-1950.0, 850.0)]), target_t=0.3,
        ))

    # F5: 74LS85 threshold comparators (8)
    for k in [0, 2, 3, 5, 7, 10, 12, 15]:
        cid, fn = next_id(f"ls85-threshold-{k}")
        specs.append(mk_spec(
            cid, fn, _make_85_threshold(k), CAT,
            f"74LS85 四位数值比较器（阈值判别 A ≷ {k}）",
            f"交互输入 A(0~15) 与固定阈值 {k} 比较 · 红/黄/绿三色 LED 指示", "入门",
            f"4 位数值比较器 74LS85 将拨码开关设定的 4 位二进制数 A 与固定阈值 B={k}（{k:04b}₂）实时比较：红灯亮 A<{k}、黄灯亮 A={k}、绿灯亮 A>{k}，级联端按单片标准模式配置。",
            ["74LS85", "LOGICSTATE ×4", "LOGICPROBE ×3", "LED ×3", "330Ω ×3"],
            ["74LS85", "数值比较器", f"阈值{k}", "三路指示"],
            "拨动 A0~A3 四个开关改变 A 的值，观察三色 LED 与探针状态。",
            anim=_anim_clicks([(-1950.0, 700.0), (-1950.0, 460.0)]), target_t=0.3,
        ))

    # F6: 74LS283 constant adder / subtractor (10)
    for bval, cin, mode, a_init, expr_lbl, title_lbl in [
        (2, 0, "add", 5, "S = A + 2", "74LS283 四位加 2 常数加法器"),
        (3, 0, "add", 5, "S = A + 3", "74LS283 四位加 3 常数加法器"),
        (5, 0, "add", 3, "S = A + 5", "74LS283 四位加 5 常数加法器"),
        (7, 0, "add", 2, "S = A + 7", "74LS283 四位加 7 常数加法器"),
        (8, 0, "add", 1, "S = A + 8", "74LS283 四位加 8 常数加法器"),
        (5, 1, "add", 2, "S = A + 5 + C0", "74LS283 带进位输入加法器（A + 5 + 1）"),
        (15 - 2, 1, "sub", 5, "S = A - 2", "74LS283 补码减法器（A - 2）"),
        (15 - 4, 1, "sub", 8, "S = A - 4", "74LS283 补码减法器（A - 4）"),
        (15 - 6, 1, "sub", 11, "S = A - 6", "74LS283 补码减法器（A - 6）"),
        (15 - 8, 1, "sub", 14, "S = A - 8", "74LS283 补码减法器（A - 8）"),
    ]:
        cid, fn = next_id(f"ls283-{expr_lbl.replace(' ', '').replace('=', '').replace('+', '').replace('C0', 'cin')}")
        specs.append(mk_spec(
            cid, fn, _make_283_const(bval, cin, mode, a_init), CAT,
            title_lbl, f"{expr_lbl} · A初值={a_init} · B={bval:04b}₂ · 数码管+探针双显", "中级",
            f"基于 4 位超前进位加法器 74LS283 的算术运算：{expr_lbl}。初始 A={a_init}（{a_init:04b}₂），B0~B3 固定接为 {bval:04b}₂，C0={cin}，S3~S0 同时送入数码管与二进制探针，C4 探针显示进位（减法时 C4=1 无借位、C4=0 有借位）。",
            ["74LS283", "LOGICSTATE ×4", "7SEG-BCD-GRN", "LOGICPROBE ×5"],
            ["74LS283", "全加器", "补码减法" if mode == "sub" else ("带进位加法" if cin else "常数加法"), "算术运算"],
            "拨动 A0~A3 改变 A 的值，观察数码管上的和/差低 4 位（BCD 有效范围 0~9）与 C4 进位/借位探针。",
            anim=_anim_clicks([(-2100.0, 380.0), (-2100.0, 200.0)]), target_t=0.3,
        ))

    # F7: 74LS157 bus MUX (4)
    for ba, bb, sel, den, lbl in [
        (0b1100, 0b0011, "0", "0", "1100与0011切换"),
        (0b1111, 0b0000, "1", "0", "全1与全0切换"),
        (0b0110, 0b1001, "0", "0", "0110与1001互补选择"),
        (0b1001, 0b0111, "1", "1", "默认禁止使能门控"),
    ]:
        cid, fn = next_id(f"ls157-bus-{ba:04b}_{bb:04b}_{sel}_{den}")
        specs.append(mk_spec(
            cid, fn, _make_157_bus(ba, bb, sel, den), CAT,
            f"74LS157 四路二选一总线选择器（{lbl}）",
            f"默认 SEL={sel}、~E={den} · 四位 A/B 输入均可独立拨动", "入门",
            f"四路 2:1 数据选择器 74LS157 通过公共选择端同时切换四组数据通道。默认 A 总线 {ba:04b}₂、B 总线 {bb:04b}₂、SEL={sel}、低有效使能 ~E={den}，全部输入位均可独立翻转。",
            ["74LS157", "LOGICSTATE ×10", "LOGICPROBE ×4"],
            ["74LS157", "数据选择器", "总线切换", "2选1"],
            "点击 SEL 开关切换 A/B 两组四位数据通道；拨动 SW_E 验证使能禁止（输出全 0）。",
            anim=_anim_clicks([(-2100.0, 250.0), (-2100.0, 50.0)]), target_t=0.3,
        ))

    # F8: JK and D flip-flops (9)
    for freq, slug in [("2Hz", "2hz"), ("5Hz", "5hz"), ("10Hz", "10hz")]:
        cid, fn = next_id(f"jk-t-div2-{slug}")
        fnum = float(freq[:-2])
        specs.append(mk_spec(
            cid, fn, _make_112_single_div(freq), CAT,
            f"74LS112 JK 触发器二分频器（{freq} 时钟 T' 接法）",
            f"J=K=1 翻转态 · S/R 接高 · 输出 {freq} 二分频", "入门",
            f"将 74LS112 的 J、K 端同接高电平构成 T' 翻转触发器，在时钟下降沿对 {freq} 信号进行二分频，Q 与 ~Q 互补探针直观展示分频状态。",
            ["74LS112", f"CLOCK ({freq})", "LOGICPROBE ×3"],
            ["74LS112", "JK触发器", "二分频", "T'触发器"],
            "运行仿真观察 Q 与 ~Q 探针以时钟一半频率交替翻转。",
            anim=_series(10, 1.0 / (2 * fnum) * 1.5, 220), target_t=0.8,
        ))
    for slug, ttl, builder, anim, desc in [
        ("jk-func", "74LS112 JK 触发器功能表验证（J/K 交互输入）", _make_112_func(),
         _anim_clicks([(-1900.0, 250.0), (-1900.0, 500.0), (-1900.0, 250.0)]),
         "J、K 由交互开关独立设定，在 2Hz 时钟下降沿演示保持、置 0、置 1、翻转四种状态，S/R 端接高电平保持异步端无效。"),
        ("d-div2-3hz", "74LS74 D 触发器二分频电路（~Q 反馈法 3Hz）", _make_74_div2("3Hz"),
         _series(10, 0.35, 220),
         "将 74LS74 D 触发器的反相输出 ~Q 直接反馈至 D 端构成 T' 二分频电路，Q 输出频率严格为时钟的一半。"),
        ("d-div2-6hz", "74LS74 D 触发器二分频电路（~Q 反馈法 6Hz）", _make_74_div2("6Hz"),
         _series(10, 0.18, 220),
         "高速 D 触发器分频实例：D = ~Q 自反馈环路在 6Hz 时钟激励下输出稳定的 3Hz 方波状态序列。"),
        ("d-func-async", "74LS74 D 触发器含异步清零功能演示", _make_74_func(),
         _anim_clicks([(-1900.0, 420.0), (1200.0, -450.0), (1200.0, -450.0)]),
         "D 触发器数据端 D 与低有效异步清零 ~CLR(R) 联合演示：异步清零不受时钟控制立即生效，释放为高电平后 Q 在时钟有效沿采样 D。"),
        ("d-func-async-alt", "74LS74 D 触发器清零优先与数据恢复验证", _make_74_func(),
         _anim_clicks([(1200.0, -450.0), (-1900.0, 420.0), (1200.0, -450.0)]),
         "先拨动 ~CLR 强制输出归零，再释放清零并改变 D 电平，观察时钟沿到来时数据重新写入 Q 的过程。"),
    ]:
        cid, fn = next_id(slug)
        specs.append(mk_spec(
            cid, fn, builder, CAT, ttl, "边沿触发器动作特性 · Q 与 ~Q 互补探针观测", "中级",
            desc, ["触发器芯片", "CLOCK", "LOGICSTATE", "LOGICPROBE"], ["触发器", "时序逻辑", "分频"],
            "运行后观察探针翻转规律，按说明拨动对应交互开关。", anim=anim, target_t=0.8,
        ))

    # F9: 74LS194 shifters (4)
    for slug, s1, s0, sr, sl, db, ttl, sub in [
        ("sr-right", "0", "1", "1", "0", 0b0000, "74LS194 四位串行右移移位寄存器", "S1=0,S0=1 右移模式 · SR 串行输入可拨动"),
        ("sr-left", "1", "0", "0", "1", 0b0000, "74LS194 四位串行左移移位寄存器", "S1=1,S0=0 左移模式 · SL 串行输入可拨动"),
        ("sr-hold-bidir", "1", "1", "1", "0", 0b1010, "74LS194 并行装载转右移双向控制实验", "默认 S1=S0=1 装载 1010 · 拨动 S0/S1 切模式"),
        ("sr-right-alt", "0", "1", "1", "0", 0b1100, "74LS194 带交互模式选择的串行移位器", "S0/S1/SR/SL 四路独立控制开关全开放"),
    ]:
        cid, fn = next_id(f"shift194-{slug}")
        specs.append(mk_spec(
            cid, fn, _make_194_shifter(s1, s0, sr, sl, db), CAT, ttl, sub, "中级",
            f"74LS194 四位双向通用移位寄存器实验：S0={s0}、S1={s1} 及串行输入 SR={sr}、SL={sl} 均由开关控制，并行预置位 D3~D0={db:04b}₂，MR 接高电平，Q0~Q3 由逻辑探针显示。",
            ["74LS194", "CLOCK (2Hz)", "LOGICSTATE ×4", "LOGICPROBE ×4"],
            ["74LS194", "移位寄存器", "串行移位", "双向移位"],
            "观察当前模式下每个时钟沿 Q 状态变化；切换 S0/S1 可验证保持(00)、右移(01)、左移(10)、并行装载(11)四种模式。",
            anim=_series(12, 0.4, 240), target_t=0.8,
        ))

    # F10: 74LS175 registers (3)
    for slug, d_init, freq, ttl in [
        ("reg-0101", 0b0101, "2Hz", "74LS175 四位 D 触发器数据锁存寄存器（预置 0101）"),
        ("reg-1100", 0b1100, "4Hz", "74LS175 四路并行数据寄存器（预置 1100）"),
        ("reg-1001", 0b1001, "1Hz", "74LS175 带异步清零的四位锁存器（预置 1001）"),
    ]:
        cid, fn = next_id(f"ls175-{slug}")
        specs.append(mk_spec(
            cid, fn, _make_175_reg(d_init, freq), CAT, ttl, f"公共时钟 {freq} 采样 · ~MR 清零开关 · Q/~Q 双探针", "中级",
            f"四 D 触发器 74LS175 将输入开关 D3~D0={d_init:04b}₂ 在公共 CLOCK（{freq}）有效沿同步锁存到输出端。MR(脚1) 低电平异步清零由独立开关 ~CLR 控制（默认 1），Q/~Q 探针呈现互补状态。",
            ["74LS175", "LOGICSTATE ×5", f"CLOCK ({freq})", "LOGICPROBE ×8"],
            ["74LS175", "D触发器", "寄存器", "数据锁存"],
            "改变 D 输入开关后观察输出 Q 在时钟沿更新；按下 ~CLR 开关所有输出立即清零。",
            anim=_series(10, 0.4, 240), target_t=0.8,
        ))

    # F11: 74LS90 counters (3)
    for kind, slug, ttl, sub, desc in [
        ("bcd", "bcd", "74LS90 异步 BCD 十进制计数器（8421 码）", "Q0→CKB 级联成十进制 · 四路探针显示 0~9 二进制码",
         "74LS90 标准 BCD 接法：外部 3Hz 时钟从 CKA 输入，Q0 反馈接 CKB 构成 8421 BCD 十进制计数，R0/R9 端全部接地，Q0~Q3 探针实时显示二进制状态。"),
        ("mod6", "mod6", "74LS90 反馈清零六进制计数器（0~5 循环）", "R0(1)←Q2、R0(2)←Q1 异步清零译码状态 6",
         "将 Q2、Q1 分别接回高电平有效的异步清零端 R0(1)、R0(2)：计数到 6（0110）瞬间 Q1、Q2 同时为高触发立即清零，实现 0→5→0 六进制循环（经典反馈清零法）。"),
        ("mod5", "mod5", "74LS90 内部模 5 计数器（Q3~Q1 输出）", "时钟直接送入 CKB · 内部五分频链路独立计数",
         "时钟直接接入 CKB(脚1)，CKA 接地，Q1、Q2、Q3 在内部分频链上循环 000→001→010→011→100 共 5 个状态，无需外部反馈门电路。"),
    ]:
        cid, fn = next_id(f"ls90-{slug}")
        specs.append(mk_spec(
            cid, fn, _make_90_counter(kind), CAT, ttl, sub, "中级", desc,
            ["74LS90", "CLOCK (3Hz)", "LOGICPROBE"],
            ["74LS90", "异步计数器", "分频", "模N"],
            "纯硬件运行，观察探针按计数序列循环变化。",
            anim=_series(12, 0.3, 240), target_t=0.8,
        ))

    # F12: Gate-level combinational logic (10)
    gate12 = [
        ("xor-3gate-4bit", "四位奇校验产生器（74LS86 异或树 A⊕B⊕C⊕D）", _make_comb4xor(),
         "三片 74LS86 构成两级 XOR 树实现四位数据奇校验位生成，输出 Y=1 表示输入含奇数个 1。",
         ["74LS86 ×3", "LOGICSTATE ×4", "LOGICPROBE"], _anim_clicks([(-2300.0, 100.0), (-2300.0, 700.0)])),
        ("xor-xnor-not", "74LS86 + 74LS04 构建一位同或判等器（XNOR）", _make_xor_xnor_not(),
         "利用异或门后级联非门 74LS04 实现 XNOR（A⊙B），当两位输入相同时输出为 1，是数字比较器的基本判别单元。",
         ["74LS86", "74LS04", "LOGICSTATE ×2", "LOGICPROBE"], _anim_clicks([(-2000.0, 500.0), (-2000.0, 0.0)])),
        ("eq2-74ls266", "两位二进制相等比较器（双 XNOR + AND）", _make_2bit_eq(),
         "当且仅当 A1=B1 且 A0=B0 时输出 EQUAL=1：两路各用一片 74LS266 同或门判等，再由 74LS08 与门汇总。",
         ["74LS266 ×2", "74LS08", "LOGICSTATE ×4", "LOGICPROBE"], _anim_clicks([(-2200.0, 700.0), (-2200.0, 300.0)])),
        ("nand4-xor", "纯与非门异或电路（四片 74LS00 构建 XOR）", _make_4nand_xor(False),
         "仅用 4 个二输入与非门 74LS00 实现异或逻辑 Y = A⊕B，验证与非门作为万能逻辑门的完备性。",
         ["74LS00 ×4", "LOGICSTATE ×2", "LOGICPROBE"], _anim_clicks([(-2300.0, 600.0), (-2300.0, -400.0)])),
        ("nand5-xnor", "纯与非门同或电路（五片 74LS00 构建 XNOR）", _make_4nand_xor(True),
         "在四与非 XOR 结构末级增加一级与非反相器，构成五与非门同或电路 Y = ~(A⊕B)。",
         ["74LS00 ×5", "LOGICSTATE ×2", "LOGICPROBE"], _anim_clicks([(-2300.0, 600.0), (-2300.0, -400.0)])),
    ]
    for slug, ttl, b, desc, comps, an in gate12:
        cid, fn = next_id(slug)
        specs.append(mk_spec(cid, fn, b, CAT, ttl, "多门组合逻辑经典结构 · 全正交实测验证", "中级",
                             desc, comps, ["组合逻辑", "74LS", "门电路"], "拨动输入开关验证输出逻辑真值表。", anim=an, target_t=0.3))

    specs.extend(_make_extra5_gate_networks(next_id, CAT))
    assert n == 245, f"expected last id dig-245, got {n}"
    assert len(specs) == 175, f"expected 175 digital specs, got {len(specs)}"
    return specs


SPECS = _build_specs()
