"""Batch #3: 10 Classic University Digital Logic Exam Circuits (dig-08 .. dig-17).

  dig-08-half-full-adder        : 74LS86 + 74LS08 + 74LS32 1-bit Full Adder
  dig-09-bcd-7seg-74ls48        : 74LS48 BCD-to-7-Segment Decoder Driver
  dig-10-comparator-74ls85      : 74LS85 4-Bit Magnitude Comparator
  dig-11-counter-74ls160-mod24  : Dual 74LS160 Mod-24 Clock Hour Counter (00..23)
  dig-12-jk-div4-74ls76         : Dual 74LS76 JK Flip-Flop Divide-by-4 Ripple Counter
  dig-13-ring-counter-74ls74    : 4-Bit 74LS74 D-FF Self-Starting Ring Counter
  dig-14-priority-enc-74ls148   : 74LS148 8-to-3 Priority Encoder (Interrupt/Call)
  dig-15-adder-74ls283          : 74LS283 4-Bit Carry-Lookahead Binary Adder
  dig-16-updown-74ls192         : 74LS192 Decade Up/Down Reversible Counter
  dig-17-seq-gen-74ls161-mux    : 74LS161 + 74151 Sequence Generator (10110010)
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import circuit_runner as cr
from pds9_automatic_api.project.board import Board


def _logic_sw(board: Board, ref: str, val: str, state: str, at: tuple[float, float]) -> None:
    dev = board.device("LOGICSTATE", library="ACTIVE")
    board.part(
        "LOGICSTATE", ref, val, at=at, library="ACTIVE",
        properties=cr.set_prop(dev.properties, "STATE", state),
        labels={"COMPONENT ID": (-120.0, 140.0), "COMPONENT VALUE": (-120.0, -180.0)},
    )


def _clock(board: Board, ref: str, freq: str, at: tuple[float, float]) -> None:
    dev = board.device("CLOCK")
    board.part(
        "CLOCK", ref, freq, at=at,
        properties=cr.set_prop(dev.properties, "CLOCK", freq),
        labels={"COMPONENT ID": (-120.0, 140.0), "COMPONENT VALUE": (-120.0, -180.0)},
    )


# ---------------------------------------------------------------------------
# dig-08-half-full-adder
# ---------------------------------------------------------------------------
def build_dig08_full_adder(project: Path, *, blank: Path, master: Path) -> Path:
    """1-bit Full Adder: S = A^B^Cin, Cout = AB + Cin(A^B)."""
    board, container = Board.on(project, blank=blank, template=master)

    _logic_sw(board, "SW_A", "A", "1", (-2500.0, 700.0))
    _logic_sw(board, "SW_B", "B", "1", (-2500.0, 100.0))
    _logic_sw(board, "SW_CI", "Cin", "0", (-2500.0, -500.0))

    # Stage 1: U1 (XOR: A^B), U2 (AND: A&B)
    board.part("74LS86", "U1", "74LS86", at=(-1000.0, 700.0), library="74LS",
               labels={"COMPONENT ID": (60.0, 80.0), "COMPONENT VALUE": (40.0, -480.0)})
    board.part("74LS08", "U2", "74LS08", at=(-1000.0, -100.0), library="74LS",
               labels={"COMPONENT ID": (60.0, 80.0), "COMPONENT VALUE": (40.0, -480.0)})
    # Stage 2: U3 (XOR: S = (A^B)^Cin), U4 (AND: (A^B)&Cin)
    board.part("74LS86", "U3", "74LS86", at=(700.0, 700.0), library="74LS",
               labels={"COMPONENT ID": (60.0, 80.0), "COMPONENT VALUE": (40.0, -480.0)})
    board.part("74LS08", "U4", "74LS08", at=(700.0, 100.0), library="74LS",
               labels={"COMPONENT ID": (60.0, 80.0), "COMPONENT VALUE": (40.0, -480.0)})
    # Stage 3: U5 (OR: Cout = U4 | U2)
    board.part("74LS32", "U5", "74LS32", at=(2100.0, 0.0), library="74LS",
               labels={"COMPONENT ID": (60.0, 80.0), "COMPONENT VALUE": (40.0, -480.0)})

    # Probes for S and Cout
    board.part("LOGICPROBE", "P_S", "SUM", at=(3300.0, 500.0), library="ACTIVE",
               labels={"COMPONENT ID": (80.0, 90.0)})
    board.part("LOGICPROBE", "P_CO", "COUT", at=(3300.0, -200.0), library="ACTIVE",
               labels={"COMPONENT ID": (80.0, 90.0)})

    # Direct links
    board.link(("U3", "Y"), ("P_S", "D0"))
    u4_y, u5_a = board.tip("U4", "Y"), board.tip("U5", "A")
    board.link(("U4", "Y"), ("U5", "A"), points=[u4_y, (1700.0, u4_y[1]), (1700.0, u5_a[1]), u5_a])
    u2_y, u5_b = board.tip("U2", "Y"), board.tip("U5", "B")
    board.link(("U2", "Y"), ("U5", "B"), points=[u2_y, (1700.0, u2_y[1]), (1700.0, u5_b[1]), u5_b])
    board.link(("U5", "Y"), ("P_CO", "D0"))

    # Node A: SW_A -> U1.A + U2.A
    na = (-1800.0, 600.0)
    board.node(na, [
        [board.tip("SW_A", "Q0"), (-1800.0, 700.0), na],
        [board.tip("U1", "A"), na],
        [board.tip("U2", "A"), (-1800.0, -200.0), na],
    ], [("SW_A", "Q0"), ("U1", "A"), ("U2", "A")])

    # Node B: SW_B -> U1.B + U2.B
    nb = (-1550.0, 100.0)
    board.node(nb, [
        [board.tip("SW_B", "Q0"), nb],
        [board.tip("U1", "B"), (-1550.0, 400.0), nb],
        [board.tip("U2", "B"), (-1550.0, -400.0), nb],
    ], [("SW_B", "Q0"), ("U1", "B"), ("U2", "B")])

    # Node X1 (A^B): U1.Y -> U3.A + U4.A
    nx = (150.0, 500.0)
    board.node(nx, [
        [board.tip("U1", "Y"), nx],
        [board.tip("U3", "A"), (150.0, 600.0), nx],
        [board.tip("U4", "A"), (150.0, 0.0), nx],
    ], [("U1", "Y"), ("U3", "A"), ("U4", "A")])

    # Node Cin: SW_CI -> U3.B + U4.B (routed cleanly at y = -750 then up at x = 350)
    nc = (350.0, -200.0)
    board.node(nc, [
        [board.tip("SW_CI", "Q0"), (-1400.0, -500.0), (-1400.0, -750.0), (350.0, -750.0), nc],
        [board.tip("U3", "B"), (350.0, 400.0), nc],
        [board.tip("U4", "B"), nc],
    ], [("SW_CI", "Q0"), ("U3", "B"), ("U4", "B")])

    board.sync()
    board.save(container)
    return project


# ---------------------------------------------------------------------------
# dig-09-bcd-7seg-74ls48
# ---------------------------------------------------------------------------
def build_dig09_bcd_74ls48(project: Path, *, blank: Path, master: Path) -> Path:
    """74LS48 BCD-to-7-Segment decoder driving 7SEG-COM-CAT-GRN (interactive 0..9)."""
    board, container = Board.on(project, blank=blank, template=master)

    # Default BCD = 0101 (5) -> A=1, B=0, C=1, D=0
    for ref, val, st, sy in [
        ("SW_A", "A(1)", "1", 450.0),
        ("SW_B", "B(2)", "0", 150.0),
        ("SW_C", "C(4)", "1", -150.0),
        ("SW_D", "D(8)", "0", -450.0),
    ]:
        _logic_sw(board, ref, val, st, (-1900.0, sy))

    board.part("74LS48", "U1", "74LS48", at=(-200.0, 300.0), library="74LS",
               labels={"COMPONENT ID": (120.0, 120.0), "COMPONENT VALUE": (100.0, -940.0)})
    # Place 7SEG-COM-CAT-GRN at (1800, 300) so A..G align 1-to-1 horizontally with QA..QG!
    board.part("7SEG-COM-CAT-GRN", "DS1", "BCD", at=(1800.0, 300.0),
               labels={"COMPONENT ID": (180.0, 160.0)})

    # Connect SW_A..D -> U1.A..D orthogonally (non-crossing nested columns)
    for ref, pin, col in [("SW_A", "A", -1050.0), ("SW_B", "B", -900.0), ("SW_C", "C", -750.0), ("SW_D", "D", -600.0)]:
        p0, p1 = board.tip(ref, "Q0"), board.tip("U1", pin)
        board.link((ref, "Q0"), ("U1", pin), points=[p0, (col, p0[1]), (col, p1[1]), p1])

    # BI/RBO, RBI, LT -> VCC (normal active decoding)
    for idx, pin in enumerate(("BI/RBO", "RBI", "LT")):
        pt = board.tip("U1", pin)
        xv = -650.0 - 160.0 * idx
        board.link_to("U1", pin, board.power((xv, -550.0), "VCC"),
                      points=[pt, (xv, pt[1]), (xv, -550.0)])

    # Straight horizontal 7-segment bus QA..QG -> DS1 A..G (zero bends!)
    for src, dst in zip(("QA", "QB", "QC", "QD", "QE", "QF", "QG"), ("A", "B", "C", "D", "E", "F", "G")):
        board.link(("U1", src), ("DS1", dst))

    com_t = board.tip("DS1", "COM")
    board.link_to("DS1", "COM", board.ground((com_t[0], com_t[1] - 250.0)),
                  points=[com_t, (com_t[0], com_t[1] - 250.0)])

    board.sync()
    board.save(container)
    return project


# ---------------------------------------------------------------------------
# dig-10-comparator-74ls85
# ---------------------------------------------------------------------------
def build_dig10_comparator_74ls85(project: Path, *, blank: Path, master: Path) -> Path:
    """74LS85 4-bit magnitude comparator (interactive A[1:0] vs B[1:0] + 3-color LEDs)."""
    board, container = Board.on(project, blank=blank, template=master)

    # Interactive lower 2 bits of A and B (A2=A3=0, B2=B3=0) -> compares 0..3 vs 0..3 cleanly!
    # Default: A=10 (2), B=01 (1) -> A > B (Green LED ON!)
    _logic_sw(board, "SW_A0", "A0", "0", (-2100.0, 500.0))
    _logic_sw(board, "SW_A1", "A1", "1", (-2100.0, 200.0))
    _logic_sw(board, "SW_B0", "B0", "1", (-2100.0, -300.0))
    _logic_sw(board, "SW_B1", "B1", "0", (-2100.0, -600.0))

    board.part("74LS85", "U1", "74LS85", at=(-200.0, 600.0), library="74LS",
               labels={"COMPONENT ID": (120.0, 120.0), "COMPONENT VALUE": (100.0, -1350.0)})

    # A0, A1, B0, B1 interactive wires
    for ref, pin, col in [("SW_A0", "A0", -1150.0), ("SW_A1", "A1", -1050.0), ("SW_B0", "B0", -1150.0), ("SW_B1", "B1", -1050.0)]:
        p0, p1 = board.tip(ref, "Q0"), board.tip("U1", pin)
        board.link((ref, "Q0"), ("U1", pin), points=[p0, (col, p0[1]), (col, p1[1]), p1])

    # Tie upper bits A2, A3, B2, B3 to GND cleanly BELOW U1 (zero overlap with B0/B1 wires!)
    for idx, pin in enumerate(("A2", "A3", "B2", "B3")):
        pt = board.tip("U1", pin)
        xd = -480.0 - 110.0 * idx
        board.link_to("U1", pin, board.ground((xd, -1100.0)),
                      points=[pt, (xd, pt[1]), (xd, -1100.0)])

    # Cascade inputs: A=B -> VCC, A<B -> GND, A>B -> GND (cleanly spaced left of A2..B3 GND bus)
    aeqb = board.tip("U1", "A=B")
    board.link_to("U1", "A=B", board.power((-1150.0, -750.0), "VCC"),
                  points=[aeqb, (-1150.0, aeqb[1]), (-1150.0, -750.0)])
    altb = board.tip("U1", "A<B")
    board.link_to("U1", "A<B", board.ground((-1450.0, -1100.0)),
                  points=[altb, (-1450.0, altb[1]), (-1450.0, -1100.0)])
    agtb = board.tip("U1", "A>B")
    board.link_to("U1", "A>B", board.ground((-1250.0, -1100.0)),
                  points=[agtb, (-1250.0, agtb[1]), (-1250.0, -1100.0)])

    # Three output indicators: QA<B (Red), QA=B (Yellow), QA>B (Green)
    out_specs = [
        ("QA<B", "P_LT", "A<B", "R1", "D1", "LED-RED", 100.0, 1100.0),
        ("QA=B", "P_EQ", "A=B", "R2", "D2", "LED-YELLOW", -300.0, 1250.0),
        ("QA>B", "P_GT", "A>B", "R3", "D3", "LED-GREEN", -700.0, 1400.0),
    ]
    for pin, pref, pval, rref, lref, ldev, py, xc in out_specs:
        board.part("LOGICPROBE", pref, pval, at=(1900.0, py), library="ACTIVE",
                   labels={"COMPONENT ID": (80.0, 90.0)})
        board.part("RESISTOR", rref, "330", at=(2550.0, py), library="ASIMMDLS",
                   labels={"COMPONENT ID": (-40.0, 110.0), "COMPONENT VALUE": (-40.0, -110.0)})
        board.part(ldev, lref, "", at=(3200.0, py), rotation=90.0, library="ACTIVE",
                   labels={"COMPONENT ID": (40.0, 150.0)})
        board.link((rref, "2"), (lref, "A"))
        dk = board.tip(lref, "K")
        board.link_to(lref, "K", board.ground((dk[0] + 150.0, dk[1] - 120.0)),
                      points=[dk, (dk[0] + 150.0, dk[1]), (dk[0] + 150.0, dk[1] - 120.0)])

        qtip = board.tip("U1", pin)
        ptip = board.tip(pref, "D0")
        rtip = board.tip(rref, "1")
        board.node((xc, py), [
            [qtip, (xc, qtip[1]), (xc, py)],
            [ptip, (xc, py)],
            [rtip, (2200.0, rtip[1]), (2200.0, py + 150.0), (xc, py + 150.0), (xc, py)],
        ], [("U1", pin), (pref, "D0"), (rref, "1")])

    board.sync()
    board.save(container)
    return project


# ---------------------------------------------------------------------------
# dig-11-counter-74ls160-mod24
# ---------------------------------------------------------------------------
def build_dig11_74ls160_mod24(project: Path, *, blank: Path, master: Path) -> Path:
    """Dual 74LS160 synchronous-load Mod-24 digital clock hour counter (00..23 -> 00)."""
    board, container = Board.on(project, blank=blank, template=master)

    # Tens (U2) on LEFT, Ones (U1) on RIGHT so displays read 00..23 left-to-right!
    board.part("7SEG-BCD-GRN", "DS1", "TENS", at=(-1450.0, 1450.0),
               labels={"COMPONENT ID": (120.0, 120.0)})
    board.part("7SEG-BCD-GRN", "DS2", "ONES", at=(1050.0, 1450.0),
               labels={"COMPONENT ID": (120.0, 120.0)})

    board.part("74LS160", "U2", "74LS160", at=(-1500.0, 0.0), library="74LS",
               labels={"COMPONENT ID": (120.0, 120.0), "COMPONENT VALUE": (80.0, -1240.0)})
    board.part("74LS160", "U1", "74LS160", at=(1000.0, 0.0), library="74LS",
               labels={"COMPONENT ID": (120.0, 120.0), "COMPONENT VALUE": (80.0, -1240.0)})
    _clock(board, "CLK1", "5Hz", (-2500.0, -800.0))

    # 3-input NAND U3 (74LS10) detects state 23: Tens Q1=1 (2) & Ones Q1=1 & Ones Q0=1 (3)!
    # When 23 is reached, U3.Y = 0 -> drives BOTH U1.LOAD and U2.LOAD low -> next CLK loads 00!
    board.part("74LS10", "U3", "74LS10", at=(-150.0, -1450.0), library="74LS",
               labels={"COMPONENT ID": (60.0, 60.0), "COMPONENT VALUE": (60.0, -480.0)})

    # Ground D0..D3 on both U2 and U1
    for uref, base_x in (("U2", -1950.0), ("U1", 550.0)):
        for idx, pin in enumerate(("D0", "D1", "D2", "D3")):
            pt = board.tip(uref, pin)
            xd = base_x - 110.0 * idx
            board.link_to(uref, pin, board.ground((xd, -500.0)),
                          points=[pt, (xd, pt[1]), (xd, -500.0)])

    # MR -> VCC on both; U1 ENP/ENT -> VCC; U2 ENP/ENT driven by U1.RCO!
    for uref, xv in (("U2", -2050.0), ("U1", 350.0)):
        pt = board.tip(uref, "MR")
        board.link_to(uref, "MR", board.power((xv, -1100.0), "VCC"),
                      points=[pt, (xv, pt[1]), (xv, -1100.0)])
    for pin, xv in (("ENP", 150.0), ("ENT", 0.0)):
        pt = board.tip("U1", pin)
        board.link_to("U1", pin, board.power((xv, -520.0), "VCC"),
                      points=[pt, (xv, pt[1]), (xv, -520.0)])

    # U1.RCO -> U2.ENP & U2.ENT (synchronous BCD carry!)
    rco_pt = (-1900.0, -650.0)
    board.node(rco_pt, [
        [board.tip("U1", "RCO"), (2250.0, -500.0), (2250.0, -1200.0), (-1900.0, -1200.0), rco_pt],
        [board.tip("U2", "ENP"), (-1900.0, -600.0), rco_pt],
        [board.tip("U2", "ENT"), (-1900.0, -700.0), rco_pt],
    ], [("U1", "RCO"), ("U2", "ENP"), ("U2", "ENT")])

    # Shared synchronous CLK: CLK1 -> U2.CLK + U1.CLK
    clk_pt = (-2050.0, -800.0)
    board.node(clk_pt, [
        [board.tip("CLK1", "*"), clk_pt],
        [board.tip("U2", "CLK"), clk_pt],
        [board.tip("U1", "CLK"), (500.0, -800.0), (500.0, -1350.0), (-2050.0, -1350.0), clk_pt],
    ], [("CLK1", "*"), ("U2", "CLK"), ("U1", "CLK")])

    # Shared synchronous LOAD from U3.Y -> U2.LOAD + U1.LOAD
    ld_pt = (650.0, -2050.0)
    board.node(ld_pt, [
        [board.tip("U3", "Y"), (800.0, -1650.0), (800.0, -2050.0), ld_pt],
        [board.tip("U1", "LOAD"), (650.0, -900.0), ld_pt],
        [board.tip("U2", "LOAD"), (-1800.0, -900.0), (-1800.0, -2050.0), ld_pt],
    ], [("U3", "Y"), ("U1", "LOAD"), ("U2", "LOAD")])

    # Direct outputs (not tapped by U3): U2 Q0,Q2,Q3 -> DS1; U1 Q2,Q3 -> DS2
    for qpin, dpin, col in [("Q0", "D0", -450.0), ("Q2", "D2", -250.0), ("Q3", "D3", -150.0)]:
        p0, p1 = board.tip("U2", qpin), board.tip("DS1", dpin)
        board.link(("U2", qpin), ("DS1", dpin), points=[p0, (col, p0[1]), (col, 250.0), (p1[0], 250.0), p1])
    for qpin, dpin, col in [("Q2", "D2", 2050.0), ("Q3", "D3", 2150.0)]:
        p0, p1 = board.tip("U1", qpin), board.tip("DS2", dpin)
        board.link(("U1", qpin), ("DS2", dpin), points=[p0, (col, p0[1]), (col, 250.0), (p1[0], 250.0), p1])

    # Tapped outputs feeding both DS and U3 (23 = Tens.Q1 & Ones.Q1 & Ones.Q0):
    # U2.Q1 -> DS1.D1 + U3.A
    n_t1 = (-350.0, -200.0)
    ds1_d1 = board.tip("DS1", "D1")
    u3_a = board.tip("U3", "A")
    board.node(n_t1, [
        [board.tip("U2", "Q1"), n_t1],
        [ds1_d1, (ds1_d1[0], 150.0), (-350.0, 150.0), n_t1],
        [u3_a, (-450.0, u3_a[1]), (-450.0, -200.0), n_t1],
    ], [("U2", "Q1"), ("DS1", "D1"), ("U3", "A")])

    # U1.Q1 -> DS2.D1 + U3.B
    n_o1 = (1950.0, -200.0)
    ds2_d1 = board.tip("DS2", "D1")
    u3_b = board.tip("U3", "B")
    board.node(n_o1, [
        [board.tip("U1", "Q1"), n_o1],
        [ds2_d1, (ds2_d1[0], 150.0), (1950.0, 150.0), n_o1],
        [u3_b, (-550.0, u3_b[1]), (-550.0, -1850.0), (2400.0, -1850.0), (2400.0, -200.0), n_o1],
    ], [("U1", "Q1"), ("DS2", "D1"), ("U3", "B")])

    # U1.Q0 -> DS2.D0 + U3.C
    n_o0 = (1850.0, -100.0)
    ds2_d0 = board.tip("DS2", "D0")
    u3_c = board.tip("U3", "C")
    board.node(n_o0, [
        [board.tip("U1", "Q0"), n_o0],
        [ds2_d0, (ds2_d0[0], 50.0), (1850.0, 50.0), n_o0],
        [u3_c, (-650.0, u3_c[1]), (-650.0, -1950.0), (2550.0, -1950.0), (2550.0, -100.0), n_o0],
    ], [("U1", "Q0"), ("DS2", "D0"), ("U3", "C")])

    board.sync()
    board.save(container)
    return project


# ---------------------------------------------------------------------------
# dig-12-jk-div4-74ls76
# ---------------------------------------------------------------------------
def build_dig12_jk_div4(project: Path, *, blank: Path, master: Path) -> Path:
    """Two cascaded 74LS76 JK flip-flops forming a divide-by-4 asynchronous binary counter."""
    board, container = Board.on(project, blank=blank, template=master)

    _clock(board, "CLK1", "4Hz", (-2200.0, -300.0))
    board.part("74LS76", "U1", "74LS76", at=(-1000.0, 0.0), library="74LS",
               labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (80.0, -680.0)})
    board.part("74LS76", "U2", "74LS76", at=(700.0, 0.0), library="74LS",
               labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (80.0, -680.0)})

    board.part("LOGICPROBE", "P_CLK", "CLK", at=(-1650.0, 500.0), library="ACTIVE",
               labels={"COMPONENT ID": (80.0, 90.0)})
    board.part("LOGICPROBE", "P_Q0", "Q0(f/2)", at=(200.0, 500.0), library="ACTIVE",
               labels={"COMPONENT ID": (80.0, 90.0)})
    board.part("LOGICPROBE", "P_Q1", "Q1(f/4)", at=(2050.0, -100.0), library="ACTIVE",
               labels={"COMPONENT ID": (80.0, 90.0)})

    # Tie J, K, S, R to VCC on both FF1 and FF2 (toggle mode!)
    for uref in ("U1", "U2"):
        for pin, dx, dy in (("J", -250.0, 150.0), ("K", -250.0, 150.0), ("S", 0.0, 200.0), ("R", -250.0, -150.0)):
            pt = board.tip(uref, pin)
            if pin == "S":
                board.link_to(uref, pin, board.power((pt[0], pt[1] + dy), "VCC"),
                              points=[pt, (pt[0], pt[1] + dy)])
            elif pin == "R":
                board.link_to(uref, pin, board.power((pt[0] + dx, pt[1] - 100.0), "VCC"),
                              points=[pt, (pt[0], pt[1] - 100.0), (pt[0] + dx, pt[1] - 100.0)])
            else:
                board.link_to(uref, pin, board.power((pt[0] + dx, pt[1]), "VCC"),
                              points=[pt, (pt[0] + dx, pt[1])])

    board.link(("U2", "Q"), ("P_Q1", "D0"))

    # Nodes (always last!)
    # CLK1 -> U1.CLK + P_CLK
    c_pt = (-1800.0, -300.0)
    board.node(c_pt, [
        [board.tip("CLK1", "*"), c_pt],
        [board.tip("U1", "CLK"), c_pt],
        [board.tip("P_CLK", "D0"), (-1800.0, 500.0), c_pt],
    ], [("CLK1", "*"), ("U1", "CLK"), ("P_CLK", "D0")])

    # U1.Q -> U2.CLK (falling-edge triggered ripple carry!) + P_Q0
    q0_pt = (50.0, -100.0)
    board.node(q0_pt, [
        [board.tip("U1", "Q"), q0_pt],
        [board.tip("U2", "CLK"), (50.0, -300.0), q0_pt],
        [board.tip("P_Q0", "D0"), (50.0, 500.0), q0_pt],
    ], [("U1", "Q"), ("U2", "CLK"), ("P_Q0", "D0")])

    board.sync()
    board.save(container)
    return project


# ---------------------------------------------------------------------------
# dig-13-ring-counter-74ls74
# ---------------------------------------------------------------------------
def build_dig13_ring_74ls74(project: Path, *, blank: Path, master: Path) -> Path:
    """4-bit self-starting ring counter using four 74LS74 D-FFs + 74LS20 NOR/NAND feedback."""
    board, container = Board.on(project, blank=blank, template=master)

    _clock(board, "CLK1", "3Hz", (-2800.0, -900.0))
    xs = (-1900.0, -600.0, 700.0, 2000.0)
    for idx, x in enumerate(xs, 1):
        board.part("74LS74", f"U{idx}", "74LS74", at=(x, 200.0), library="74LS",
                   labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (80.0, -680.0)})
        # S & R -> VCC
        st = board.tip(f"U{idx}", "S")
        board.link_to(f"U{idx}", "S", board.power((st[0], st[1] + 200.0), "VCC"),
                      points=[st, (st[0], st[1] + 200.0)])
        rt = board.tip(f"U{idx}", "R")
        board.link_to(f"U{idx}", "R", board.power((rt[0] + 220.0, rt[1] - 100.0), "VCC"),
                      points=[rt, (rt[0], rt[1] - 100.0), (rt[0] + 220.0, rt[1] - 100.0)])

    # Self-starting feedback: D0 = ~(Q0 | Q1 | Q2) = (~Q0) & (~Q1) & (~Q2) using 74LS10 + 74LS04!
    # Wait: even simpler! 74LS10 (3-input NAND of ~Q0, ~Q1, ~Q2) outputs 0 when all 3 are 0, then invert -> 1!
    # Or directly: Q0' & Q1' & Q2' -> when Q0=Q1=Q2=0, D0=1; otherwise D0=0 -> guaranteed 1000->0100->0010->0001!
    board.part("74LS10", "U5", "74LS10", at=(-200.0, -1400.0), rotation=180.0, library="74LS",
               labels={"COMPONENT ID": (-60.0, 420.0), "COMPONENT VALUE": (-80.0, -160.0)})
    board.part("74LS04", "U6", "74LS04", at=(-1450.0, -1200.0), rotation=180.0, library="74LS",
               labels={"COMPONENT ID": (-60.0, 160.0), "COMPONENT VALUE": (-80.0, -240.0)})
    board.link(("U5", "Y"), ("U6", "A"))
    u6_y, u1_d = board.tip("U6", "Y"), board.tip("U1", "D")
    board.link(("U6", "Y"), ("U1", "D"), points=[u6_y, (-2350.0, u6_y[1]), (-2350.0, u1_d[1]), u1_d])

    # Probes P0..P3 above each FF
    for idx, x in enumerate(xs, 1):
        board.part("LOGICPROBE", f"P{idx}", f"Q{idx-1}", at=(x + 950.0, 650.0), library="ACTIVE",
                   labels={"COMPONENT ID": (80.0, 90.0)})

    # Feedback taps from $Q$ of U1, U2, U3 -> U5 A, B, C
    for uref, pin, y_lane in (("U1", "C", -1100.0), ("U2", "B", -1200.0), ("U3", "A", -1300.0)):
        p0, p1 = board.tip(uref, "$Q$"), board.tip("U5", pin)
        board.link((uref, "$Q$"), ("U5", pin), points=[p0, (p0[0] + 150.0, p0[1]), (p0[0] + 150.0, y_lane), (p1[0] + 150.0, y_lane), (p1[0] + 150.0, p1[1]), p1])

    u4_q, p4_d = board.tip("U4", "Q"), board.tip("P4", "D0")
    board.link(("U4", "Q"), ("P4", "D0"), points=[u4_q, (u4_q[0] + 100.0, u4_q[1]), (u4_q[0] + 100.0, p4_d[1]), p4_d])

    # Synced CLK2 -> U4.CLK (all parts & direct links before nodes!)
    _clock(board, "CLK2", "3Hz", (1250.0, -900.0))
    c2_t, u4_c = board.tip("CLK2", "*"), board.tip("U4", "CLK")
    board.link(("CLK2", "*"), ("U4", "CLK"), points=[c2_t, (1650.0, c2_t[1]), (1650.0, u4_c[1]), u4_c])

    # Nodes (always last!)
    for idx in (1, 2, 3):
        qt = board.tip(f"U{idx}", "Q")
        dt = board.tip(f"U{idx+1}", "D")
        pt = board.tip(f"P{idx}", "D0")
        nx = qt[0] + 150.0
        board.node((nx, qt[1]), [
            [qt, (nx, qt[1])],
            [dt, (nx, qt[1])],
            [pt, (nx, pt[1]), (nx, qt[1])],
        ], [(f"U{idx}", "Q"), (f"U{idx+1}", "D"), (f"P{idx}", "D0")])

    clk_pt = (-2300.0, -900.0)
    board.node(clk_pt, [
        [board.tip("CLK1", "*"), clk_pt],
        [board.tip("U1", "CLK"), (-2200.0, -100.0), (-2200.0, -900.0), clk_pt],
        [board.tip("U2", "CLK"), (-950.0, -100.0), (-950.0, -900.0), clk_pt],
        [board.tip("U3", "CLK"), (350.0, -100.0), (350.0, -900.0), clk_pt],
    ], [("CLK1", "*"), ("U1", "CLK"), ("U2", "CLK"), ("U3", "CLK")])

    board.sync()
    board.save(container)
    return project


# ---------------------------------------------------------------------------
# dig-14-priority-enc-74ls148
# ---------------------------------------------------------------------------
def build_dig14_priority_74ls148(project: Path, *, blank: Path, master: Path) -> Path:
    """74LS148 8-to-3 active-low priority encoder (interactive call inputs I0..I7)."""
    board, container = Board.on(project, blank=blank, template=master)

    board.part("74LS148", "U1", "74LS148", at=(0.0, 500.0), library="74LS",
               labels={"COMPONENT ID": (120.0, 120.0), "COMPONENT VALUE": (80.0, -1240.0)})

    # 4 interactive active-LOW priority switches on I1, I3, I5, I7 (other 4 inactive HIGH = VCC)
    # Default: I3=0 (active!), I7=1, I5=1, I1=1 -> outputs code ~3 = 100 (A2=1, A1=0, A0=0), GS=0!
    sw_map = [("SW7", "I7", "1", "7", -1350.0, -800.0),
              ("SW5", "I5", "1", "5", -1350.0, -400.0),
              ("SW3", "I3", "0", "3", -1350.0, 0.0),
              ("SW1", "I1", "1", "1", -1350.0, 400.0)]
    for sref, sval, st, pin, sx, sy in sw_map:
        _logic_sw(board, sref, sval, st, (sx, sy))
        p0, p1 = board.tip(sref, "Q0"), board.tip("U1", pin)
        col = -750.0 + (400.0 - sy) * 0.15
        board.link((sref, "Q0"), ("U1", pin), points=[p0, (col, p0[1]), (col, p1[1]), p1])

    # Inactive inputs I0, I2, I4, I6 -> VCC; EI -> GND (enabled)
    for idx, pin in enumerate(("0", "2", "4", "6")):
        pt = board.tip("U1", pin)
        xv = -420.0 - 90.0 * idx
        board.link_to("U1", pin, board.power((xv, 650.0), "VCC"),
                      points=[pt, (xv, pt[1]), (xv, 650.0)])
    ei_t = board.tip("U1", "EI")
    board.link_to("U1", "EI", board.ground((-500.0, -650.0)),
                  points=[ei_t, (-500.0, ei_t[1]), (-500.0, -650.0)])

    # Output probes: A2, A1, A0, GS, EO
    for pin, pref, pval, py, col in [
        ("A2", "P_A2", "~A2", 500.0, 1200.0),
        ("A1", "P_A1", "~A1", 200.0, 1300.0),
        ("A0", "P_A0", "~A0", -100.0, 1400.0),
        ("GS", "P_GS", "~GS", -400.0, 1200.0),
        ("EO", "P_EO", "~EO", -700.0, 1200.0),
    ]:
        board.part("LOGICPROBE", pref, pval, at=(1900.0, py), library="ACTIVE",
                   labels={"COMPONENT ID": (80.0, 90.0)})
        p0, p1 = board.tip("U1", pin), board.tip(pref, "D0")
        board.link(("U1", pin), (pref, "D0"), points=[p0, (col, p0[1]), (col, p1[1]), p1])

    board.sync()
    board.save(container)
    return project


# ---------------------------------------------------------------------------
# dig-15-adder-74ls283
# ---------------------------------------------------------------------------
def build_dig15_adder_74ls283(project: Path, *, blank: Path, master: Path) -> Path:
    """74LS283 4-bit binary adder: clean A[2:0] + B[2:0] -> 7SEG-BCD (0..9) + S3..S0 probes + C4."""
    board, container = Board.on(project, blank=blank, template=master)

    board.part("74LS283", "U1", "74LS283", at=(0.0, 600.0), library="74LS",
               labels={"COMPONENT ID": (120.0, 120.0), "COMPONENT VALUE": (80.0, -1340.0)})

    # Interactive lower 3 bits of A (A=101=5) and B (B=011=3) -> Sum = 8!
    # Keep SW columns cleanly to the left of the GND bus (x = -450..-650)!
    sw_defs = [
        ("SW_A0", "A0", "1", "A0", 500.0, -1350.0),
        ("SW_A1", "A1", "0", "A1", 200.0, -1250.0),
        ("SW_A2", "A2", "1", "A2", -100.0, -1150.0),
        ("SW_B0", "B0", "1", "B0", -500.0, -1050.0),
        ("SW_B1", "B1", "1", "B1", -800.0, -950.0),
        ("SW_B2", "B2", "0", "B2", -1100.0, -850.0),
    ]
    for sref, sval, st, pin, sy, col in sw_defs:
        _logic_sw(board, sref, sval, st, (-2100.0, sy))
        p0, p1 = board.tip(sref, "Q0"), board.tip("U1", pin)
        board.link((sref, "Q0"), ("U1", pin), points=[p0, (col, p0[1]), (col, p1[1]), p1])

    # Tie A3, B3, C0 cleanly down BELOW U1 (y = -850) so NO GND symbol ever crosses any wire!
    for idx, pin in enumerate(("A3", "B3", "C0")):
        pt = board.tip("U1", pin)
        xd = -450.0 - 120.0 * idx
        board.link_to("U1", pin, board.ground((xd, -850.0)),
                      points=[pt, (xd, pt[1]), (xd, -850.0)])

    # Output: 7SEG-BCD-GRN (0..9) + 4 binary probes S0..S3 (full 0..15) + Carry probe C4!
    board.part("7SEG-BCD-GRN", "DS1", "SUM", at=(1500.0, 1450.0),
               labels={"COMPONENT ID": (150.0, 120.0)})
    for pname, py in [("S0", 300.0), ("S1", 0.0), ("S2", -300.0), ("S3", -600.0)]:
        board.part("LOGICPROBE", f"P_{pname}", pname, at=(2750.0, py), library="ACTIVE",
                   labels={"COMPONENT ID": (80.0, 90.0)})
    board.part("LOGICPROBE", "P_C4", "C4", at=(2750.0, -900.0), library="ACTIVE",
               labels={"COMPONENT ID": (80.0, 90.0)})

    c4_t = board.tip("U1", "C4")
    board.link(("U1", "C4"), ("P_C4", "D0"), points=[c4_t, (2300.0, c4_t[1]), (2300.0, -900.0), board.tip("P_C4", "D0")])

    # Nodes (always last!): tap each S0..S3 to BOTH DS1 and binary probe P_S0..P_S3!
    tap_defs = [
        ("S0", "D0", "P_S0", 300.0, 2150.0, 2350.0),
        ("S1", "D1", "P_S1", 0.0,   2000.0, 2350.0),
        ("S2", "D2", "P_S2", -300.0, 1850.0, 2250.0),
        ("S3", "D3", "P_S3", -600.0, 1700.0, 2150.0),
    ]
    for spin, dpin, pref, py, ds_x, p_col in tap_defs:
        stip = board.tip("U1", spin)
        dtip = board.tip("DS1", dpin)
        ptip = board.tip(pref, "D0")
        npt = (dtip[0], stip[1])
        board.node(npt, [
            [stip, npt],
            [dtip, npt],
            [ptip, (p_col, py), (p_col, stip[1]), npt],
        ], [("U1", spin), ("DS1", dpin), (pref, "D0")])

    board.sync()
    board.save(container)
    return project


# ---------------------------------------------------------------------------
# dig-16-updown-74ls192
# ---------------------------------------------------------------------------
def build_dig16_updown_74ls192(project: Path, *, blank: Path, master: Path) -> Path:
    """74LS192 decade up/down counter with SPDT switch selecting Count-UP vs Count-DOWN."""
    board, container = Board.on(project, blank=blank, template=master)

    board.part("74LS192", "U1", "74LS192", at=(0.0, 100.0), library="74LS",
               labels={"COMPONENT ID": (120.0, 120.0), "COMPONENT VALUE": (80.0, -1140.0)})
    _clock(board, "CLK1", "3Hz", (-2950.0, -750.0))

    # Place SPDT SW1 + pull-ups cleanly far left of D0..D3 GND zone!
    board.part("SW-SPDT", "SW1", "UP/DN", at=(-2050.0, -750.0), library="ACTIVE",
               labels={"COMPONENT ID": (-80.0, 220.0), "COMPONENT VALUE": (-100.0, -240.0)})
    board.link(("CLK1", "*"), ("SW1", "COM"))

    board.part("RESISTOR", "R1", "4.7k", at=(-1400.0, -200.0), rotation=270.0, library="ASIMMDLS",
               labels={"COMPONENT ID": (-220.0, 40.0), "COMPONENT VALUE": (-220.0, -80.0)})
    board.link_to("R1", "1", board.power((-1400.0, 150.0), "VCC"),
                  points=[board.tip("R1", "1"), (-1400.0, 150.0)])
    board.part("RESISTOR", "R2", "4.7k", at=(-1400.0, -1250.0), rotation=270.0, library="ASIMMDLS",
               labels={"COMPONENT ID": (110.0, 40.0), "COMPONENT VALUE": (110.0, -80.0)})
    r2_2 = board.tip("R2", "2")
    board.link_to("R2", "2", board.power((-1800.0, -1350.0), "VCC"),
                  points=[r2_2, (-1800.0, r2_2[1]), (-1800.0, -1350.0)])

    # D0..D3 -> GND cleanly above UP/DN wire lane (x = -450..-840, y = -360, completely clear!)
    for idx, pin in enumerate(("D0", "D1", "D2", "D3")):
        pt = board.tip("U1", pin)
        xd = -450.0 - 130.0 * idx
        board.link_to("U1", pin, board.ground((xd, -360.0)),
                      points=[pt, (xd, pt[1]), (xd, -360.0)])
    pl_t = board.tip("U1", "PL")
    board.link_to("U1", "PL", board.power((-500.0, -900.0), "VCC"),
                  points=[pl_t, (-500.0, pl_t[1]), (-500.0, -900.0)])
    mr_t = board.tip("U1", "MR")
    board.link_to("U1", "MR", board.ground((-800.0, -1050.0)),
                  points=[mr_t, (-800.0, mr_t[1]), (-800.0, -1050.0)])

    # Display DS1 (7SEG-BCD-GRN) + Carry/Borrow probes TCU, TCD
    board.part("7SEG-BCD-GRN", "DS1", "CNT", at=(1550.0, 1250.0),
               labels={"COMPONENT ID": (150.0, 120.0)})
    for qpin, dpin, col in [("Q0", "D0", 1250.0), ("Q1", "D1", 1150.0), ("Q2", "D2", 1050.0), ("Q3", "D3", 950.0)]:
        p0, p1 = board.tip("U1", qpin), board.tip("DS1", dpin)
        y_bus = 150.0 - (1250.0 - col) * 0.5
        board.link(("U1", qpin), ("DS1", dpin), points=[p0, (col, p0[1]), (col, y_bus), (p1[0], y_bus), p1])

    board.part("LOGICPROBE", "P_UP", "TCU", at=(1900.0, -500.0), library="ACTIVE",
               labels={"COMPONENT ID": (80.0, 90.0)})
    board.part("LOGICPROBE", "P_DN", "TCD", at=(1900.0, -800.0), library="ACTIVE",
               labels={"COMPONENT ID": (80.0, 90.0)})
    board.link(("U1", "TCU"), ("P_UP", "D0"))
    tcd = board.tip("U1", "TCD")
    board.link(("U1", "TCD"), ("P_DN", "D0"), points=[tcd, (1200.0, tcd[1]), (1200.0, -800.0), board.tip("P_DN", "D0")])

    # Nodes (always last!)
    nup = (-1400.0, -500.0)
    board.node(nup, [
        [board.tip("SW1", "NC"), (-1600.0, -650.0), (-1600.0, -500.0), nup],
        [board.tip("R1", "2"), nup],
        [board.tip("U1", "UP"), nup],
    ], [("SW1", "NC"), ("R1", "2"), ("U1", "UP")])

    ndn = (-1400.0, -600.0)
    board.node(ndn, [
        [board.tip("SW1", "NO"), (-1600.0, -850.0), (-1600.0, -600.0), ndn],
        [board.tip("R2", "1"), ndn],
        [board.tip("U1", "DN"), ndn],
    ], [("SW1", "NO"), ("R2", "1"), ("U1", "DN")])

    board.sync()
    board.save(container)
    return project


# ---------------------------------------------------------------------------
# dig-17-seq-gen-74ls161-mux
# ---------------------------------------------------------------------------
def build_dig17_seq_gen(project: Path, *, blank: Path, master: Path) -> Path:
    """74LS161 + 74151 generating cyclic 8-bit sequence 1-0-1-1-0-0-1-0 (exam classic!)."""
    board, container = Board.on(project, blank=blank, template=master)

    _clock(board, "CLK1", "3Hz", (-2300.0, -800.0))
    board.part("74LS161", "U1", "74LS161", at=(-1200.0, 0.0), library="74LS",
               labels={"COMPONENT ID": (120.0, 120.0), "COMPONENT VALUE": (80.0, -1240.0)})
    board.part("74151", "U2", "74LS151", at=(1200.0, 500.0),
               labels={"COMPONENT ID": (120.0, 120.0), "COMPONENT VALUE": (80.0, -1580.0)})

    board.link(("CLK1", "*"), ("U1", "CLK"))
    for idx, pin in enumerate(("D0", "D1", "D2", "D3")):
        pt = board.tip("U1", pin)
        xd = -1600.0 - 100.0 * idx
        board.link_to("U1", pin, board.ground((xd, -500.0)), points=[pt, (xd, pt[1]), (xd, -500.0)])
    for pin, xv, yv in (("ENP", -1650.0, -520.0), ("ENT", -1850.0, -520.0), ("LOAD", -1650.0, -1100.0), ("MR", -1850.0, -1100.0)):
        pt = board.tip("U1", pin)
        board.link_to("U1", pin, board.power((xv, yv), "VCC"), points=[pt, (xv, pt[1]), (xv, yv)])

    # Address Q0->A, Q1->B, Q2->C on 74151
    for qpin, apin, col in [("Q0", "A", -50.0), ("Q1", "B", -150.0), ("Q2", "C", -250.0)]:
        p0, p1 = board.tip("U1", qpin), board.tip("U2", apin)
        board.link(("U1", qpin), ("U2", apin), points=[p0, (col, p0[1]), (col, p1[1]), p1])

    # Sequence bits 1,0,1,1,0,0,1,0 on X0..X7: 1 on X0,X2,X3,X6 -> VCC; 0 on X1,X4,X5,X7 -> GND
    for idx, pin in enumerate(("X0", "X2", "X3", "X6")):
        pt = board.tip("U2", pin)
        xv = 750.0 - 110.0 * idx
        board.link_to("U2", pin, board.power((xv, 650.0), "VCC"), points=[pt, (xv, pt[1]), (xv, 650.0)])
    for idx, pin in enumerate(("X1", "X4", "X5", "X7")):
        pt = board.tip("U2", pin)
        xd = 200.0 - 100.0 * idx
        board.link_to("U2", pin, board.ground((xd, -400.0)), points=[pt, (xd, pt[1]), (xd, -400.0)])
    e_t = board.tip("U2", "E")
    board.link_to("U2", "E", board.ground((650.0, -1050.0)), points=[e_t, (650.0, e_t[1]), (650.0, -1050.0)])

    # Output probe + bright Green LED
    board.part("LOGICPROBE", "P_OUT", "SEQ", at=(2950.0, 400.0), library="ACTIVE",
               labels={"COMPONENT ID": (80.0, 90.0)})
    board.part("RESISTOR", "R1", "330", at=(2600.0, -250.0), rotation=270.0, library="ASIMMDLS",
               labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (120.0, -80.0)})
    board.part("LED-GREEN", "D1", "OUT", at=(2600.0, -750.0), rotation=180.0, library="ACTIVE",
               labels={"COMPONENT ID": (150.0, 40.0)})
    board.link(("R1", "2"), ("D1", "A"))
    dk = board.tip("D1", "K")
    board.link_to("D1", "K", board.ground((dk[0], dk[1] - 200.0)), points=[dk, (dk[0], dk[1] - 200.0)])

    y_pt = (2600.0, 400.0)
    board.node(y_pt, [
        [board.tip("U2", "Y"), y_pt],
        [board.tip("P_OUT", "D0"), y_pt],
        [board.tip("R1", "1"), y_pt],
    ], [("U2", "Y"), ("P_OUT", "D0"), ("R1", "1")])

    board.sync()
    board.save(container)
    return project


# ---------------------------------------------------------------------------
# Specs & Manifests
# ---------------------------------------------------------------------------
SPECS = [
    {
        "id": "dig-08-half-full-adder",
        "filename": "full_adder_1bit.pdsprj",
        "builder": build_dig08_full_adder,
        "sim_shots": [("01-全加器仿真_1加1进位.png", 0.3)],
        "anim": {
            "mode": "interactive",
            "actions": [
                (None, 0.25, 950),
                ((-2500.0, -500.0), 0.30, 950),   # Cin: 0->1 => 1+1+1 -> S=1, Cout=1
                ((-2500.0, 100.0), 0.30, 950),    # B: 1->0 => 1+0+1 -> S=0, Cout=1
                ((-2500.0, 700.0), 0.30, 950),    # A: 1->0 => 0+0+1 -> S=1, Cout=0
                ((-2500.0, -500.0), 0.30, 950),   # Cin: 1->0 => 0+0+0 -> S=0, Cout=0
            ],
        },
        "manifest": {
            "id": "dig-08-half-full-adder",
            "proteusVersion": "Proteus 9.1 SP2 (Build 42460)",
            "updated": "2026-12-30",
            "title": "经典一位二进制全加器（双半加器级联）",
            "subtitle": "数电算术电路入门母题 · 74LS86 + 74LS08 + 74LS32",
            "category": "digital-logic",
            "difficulty": "入门",
            "summary": "高校《数字电子技术》组合逻辑与计算机组成原理开篇必考电路：由两级半加器与或门构成标准一位全加器，实现 S = A ⊕ B ⊕ Cin 与 Cout = AB + Cin(A ⊕ B)，配备三路交互开关与和/进位探针实时验证 8 组真值表。",
            "highlights": [
                "严格呈现“双半加器 + 或门进位”经典教材拓扑结构",
                "实操动图遍历 1+1+0、1+1+1、1+0+1、0+0+1、0+0+0 关键状态",
                "全正交布线零斜线，可直接作为多位串行进位加法器子模块"
            ],
            "components": ["74LS86 ×2", "74LS08 ×2", "74LS32", "LOGICSTATE ×3", "LOGICPROBE ×2"],
            "tags": ["全加器", "74LS86", "组合逻辑", "算术电路", "高校考题"],
            "usageNote": "纯硬件交互仿真，点击左侧 A、B、Cin 开关即可实时验证和数 SUM 与进位 COUT。",
            "coverIndex": 0,
            "images": [{"file": "01-全加器仿真_1加1进位.png", "label": "A=1, B=1, Cin=0：SUM=0, COUT=1"}],
        },
    },
    {
        "id": "dig-09-bcd-7seg-74ls48",
        "filename": "bcd_7seg_74ls48.pdsprj",
        "builder": build_dig09_bcd_74ls48,
        "sim_shots": [("01-74LS48译码显示5.png", 0.3)],
        "anim": {
            "mode": "interactive",
            "actions": [
                (None, 0.25, 900),                 # 0101 = 5
                ((-1900.0, 150.0), 0.30, 900),     # B=1 -> 0111 = 7
                ((-1900.0, -450.0), 0.30, 900),    # D=1 -> 1111 (blank/test) -> wait: toggle C off first!
                ((-1900.0, -150.0), 0.30, 900),    # C=0 -> 1011 -> toggle B off -> 1001 = 9!
                ((-1900.0, 150.0), 0.30, 950),     # B=0 -> 1001 = 9
                ((-1900.0, 450.0), 0.30, 950),     # A=0 -> 1000 = 8
            ],
        },
        "manifest": {
            "id": "dig-09-bcd-7seg-74ls48",
            "proteusVersion": "Proteus 9.1 SP2 (Build 42460)",
            "updated": "2026-12-30",
            "title": "74LS48 BCD-七段显示译码驱动电路",
            "subtitle": "数电显示译码必考题 · 8421 BCD 驱动共阴数码管",
            "category": "digital-logic",
            "difficulty": "入门",
            "summary": "高校《数字电子技术》译码器经典实验电路：采用 74LS48 七段显示译码器将四位 8421 BCD 码（D/C/B/A）直接转换为共阴极数码管（7SEG-COM-CAT-GRN）的 a~g 段驱动信号，并将试灯 LT、灭零输入 RBI、灭灯 BI/RBO 规范接高电平。",
            "highlights": [
                "7 路平行零弯折总线直连共阴数码管，原理图清爽直观",
                "交互拨动 A(1)/B(2)/C(4)/D(8) 实时显示 0~9 十进制数字",
                "完整展现 LT / RBI / BI 控制引脚在正常译码时的接法（期末填空高频考点）"
            ],
            "components": ["74LS48", "7SEG-COM-CAT-GRN", "LOGICSTATE ×4"],
            "tags": ["74LS48", "七段译码器", "BCD", "数码管", "高校考题"],
            "usageNote": "纯硬件仿真，运行后点击左侧 A(1)/B(2)/C(4)/D(8) 开关组合 0000~1001 观察数码管显示。",
            "coverIndex": 0,
            "images": [{"file": "01-74LS48译码显示5.png", "label": "输入 0101（8421 BCD）译码显示数字 5"}],
        },
    },
    {
        "id": "dig-10-comparator-74ls85",
        "filename": "comparator_74ls85.pdsprj",
        "builder": build_dig10_comparator_74ls85,
        "sim_shots": [("01-数值比较A大于B.png", 0.3)],
        "anim": {
            "mode": "interactive",
            "actions": [
                (None, 0.25, 1000),                # A=10(2), B=01(1) -> A>B (Green)
                ((-2100.0, -600.0), 0.30, 1000),   # B1=1 -> B=11(3) -> A<B (Red)
                ((-2100.0, 500.0), 0.30, 1000),    # A0=1 -> A=11(3) -> A=B (Yellow)
                ((-2100.0, -300.0), 0.30, 1000),   # B0=0 -> B=10(2) -> A>B (Green)
            ],
        },
        "manifest": {
            "id": "dig-10-comparator-74ls85",
            "proteusVersion": "Proteus 9.1 SP2 (Build 42460)",
            "updated": "2026-12-30",
            "title": "74LS85 四位二进制数值比较器",
            "subtitle": "数电 MSI 组合逻辑高频考题 · 红黄绿三灯判别大小",
            "category": "digital-logic",
            "difficulty": "入门",
            "summary": "高校《数字电子技术》数值比较器经典题：以 74LS85 为核心，规范配置级联输入端（I(A=B)=1, I(A>B)=I(A<B)=0），通过交互开关实时比较两组二进制数 A 与 B，分别以红（A<B）、黄（A=B）、绿（A>B）三色 LED 与探针给出直观判别结果。",
            "highlights": [
                "清晰演示单片 74LS85 级联输入端 (A=B)=1 的必考接法",
                "动图实机切换 A>B（绿灯）→ A<B（红灯）→ A=B（黄灯）三种状态",
                "可扩展为 8 位/12 位级联数值比较器课程设计"
            ],
            "components": ["74LS85", "LOGICSTATE ×4", "LOGICPROBE ×3", "LED (红/黄/绿)", "330Ω ×3"],
            "tags": ["74LS85", "数值比较器", "组合逻辑", "三色指示", "高校考题"],
            "usageNote": "运行后点击左侧 A0/A1 与 B0/B1 开关，实时观察右侧 A<B、A=B、A>B 三色 LED 切换。",
            "coverIndex": 0,
            "images": [{"file": "01-数值比较A大于B.png", "label": "A=10₂(2) > B=01₂(1)：绿灯点亮"}],
        },
    },
    {
        "id": "dig-11-counter-74ls160-mod24",
        "filename": "counter_74ls160_mod24.pdsprj",
        "builder": build_dig11_74ls160_mod24,
        "sim_shots": [("01-24进制计数器运行.png", 1.8), ("02-23归00进位验证.png", 4.7)],
        "anim": {
            "mode": "series",
            "steps": [0.0] + [0.20] * 15,
            "frame_ms": 220,
        },
        "manifest": {
            "id": "dig-11-counter-74ls160-mod24",
            "proteusVersion": "Proteus 9.1 SP2 (Build 42460)",
            "updated": "2026-12-30",
            "title": "双片 74LS160 二十四进制电子钟小时计数器",
            "subtitle": "清华/西电/东南数电考研压轴母题 · 同步级联 + 00~23 反馈置数",
            "category": "digital-logic",
            "difficulty": "进阶",
            "summary": "高校《数字电子技术》数字钟课程设计与考研综合大题核心电路：两片十进制同步计数器 74LS160 通过个位进位输出 RCO 驱动十位使能端 ENP/ENT 实现同步十进制级联，并由三输入与非门 74LS10 译码状态 23（十位 Q1=1 且个位 Q1=Q0=1）同步置零，实现无毛刺 00→23→00 24 进制循环。",
            "highlights": [
                "采用同步级联（共享时钟 + RCO 接 ENP/ENT）与同步置数法（译码 23 而非 24），标准考研满分答案写法",
                "双位绿色 7SEG-BCD 数码管从左到右清晰显示 00~23 完整走时",
                "与本库 60 进制计数器组合即可拼出完整纯硬件数字电子钟"
            ],
            "components": ["74LS160 ×2", "74LS10", "7SEG-BCD-GRN ×2", "CLOCK (5Hz)"],
            "tags": ["74LS160", "24进制", "数字钟", "同步置数", "考研大题"],
            "usageNote": "纯硬件电路，运行后自动以 5Hz 节拍连续计数 00→23→00。",
            "coverIndex": 0,
            "images": [
                {"file": "01-24进制计数器运行.png", "label": "双片 74LS160 同步级联计数中"},
                {"file": "02-23归00进位验证.png", "label": "23→00 同步置零回绕验证"},
            ],
        },
    },
    {
        "id": "dig-12-jk-div4-74ls76",
        "filename": "jk_div4_74ls76.pdsprj",
        "builder": build_dig12_jk_div4,
        "sim_shots": [("01-JK触发器四分频.png", 0.9)],
        "anim": {
            "mode": "series",
            "steps": [0.0] + [0.18] * 9,
            "frame_ms": 240,
        },
        "manifest": {
            "id": "dig-12-jk-div4-74ls76",
            "proteusVersion": "Proteus 9.1 SP2 (Build 42460)",
            "updated": "2026-12-30",
            "title": "74LS76 双 JK 触发器四分频异步计数器",
            "subtitle": "数电触发器与时序分析必考题 · 下降沿级联 T' 触发器",
            "category": "digital-logic",
            "difficulty": "入门",
            "summary": "高校《数字电子技术》触发器章节最经典分频电路：将两级下降沿触发的 JK 触发器（74LS76）的 J、K、置位 S、复位 R 全部接高电平构成翻转（T'）触发器，前级 Q0 直连后级时钟 CLK，实现精确二分频（f/2）与四分频（f/4）异步二进制递增计数。",
            "highlights": [
                "同时配备 CLK、Q0(f/2)、Q1(f/4) 三路逻辑探针，直观对照时序波形与 00→01→10→11 状态表",
                "清晰体现下降沿触发器用 Q 端（而非 ~Q 端）作下级时钟实现加法计数的经典考题结论"
            ],
            "components": ["74LS76 ×2", "CLOCK (4Hz)", "LOGICPROBE ×3"],
            "tags": ["74LS76", "JK触发器", "分频器", "异步计数器", "高校考题"],
            "usageNote": "纯硬件仿真，运行后直接观察 CLK、Q0(f/2)、Q1(f/4) 探针按 00→01→10→11 循环翻转。",
            "coverIndex": 0,
            "images": [{"file": "01-JK触发器四分频.png", "label": "JK 触发器二级异步四分频运行"}],
        },
    },
    {
        "id": "dig-13-ring-counter-74ls74",
        "filename": "ring_counter_74ls74.pdsprj",
        "builder": build_dig13_ring_74ls74,
        "sim_shots": [("01-四位自启动环形计数器.png", 0.9)],
        "anim": {
            "mode": "series",
            "steps": [0.0] + [0.34] * 7,
            "frame_ms": 280,
        },
        "manifest": {
            "id": "dig-13-ring-counter-74ls74",
            "proteusVersion": "Proteus 9.1 SP2 (Build 42460)",
            "updated": "2026-12-30",
            "title": "74LS74 四位自启动环形计数器（节拍分配器）",
            "subtitle": "北邮/哈工大/华科数电考研高频题 · 自启动反馈逻辑设计",
            "category": "digital-logic",
            "difficulty": "进阶",
            "summary": "高校《数字电子技术》“自启动环形计数器”经典设计题：四级 74LS74 D 触发器级联移位，并在反馈回路引入 D0 = (~Q0)·(~Q1)·(~Q2)（由 74LS10 + 74LS04 实现），彻底解决普通环形计数器全零死锁问题，上电即自动进入 1000→0100→0010→0001 四拍独热循环。",
            "highlights": [
                "无需手动预置初值，上电从 0000 自动注入 '1' 进入 4 拍独热（One-Hot）有效循环",
                "四路逻辑探针 Q0~Q3 依次轮流点亮，直观演示 CPU/控制器节拍分配器原理"
            ],
            "components": ["74LS74 ×4", "74LS10", "74LS04", "CLOCK (3Hz)", "LOGICPROBE ×4"],
            "tags": ["74LS74", "D触发器", "环形计数器", "自启动", "高校考题"],
            "usageNote": "纯硬件电路，运行后自动从 0000 自启动并循环输出 1000→0100→0010→0001。",
            "coverIndex": 0,
            "images": [{"file": "01-四位自启动环形计数器.png", "label": "四位独热节拍依次右移循环"}],
        },
    },
    {
        "id": "dig-14-priority-enc-74ls148",
        "filename": "priority_encoder_74ls148.pdsprj",
        "builder": build_dig14_priority_74ls148,
        "sim_shots": [("01-74LS148优先编码_I3有效.png", 0.3)],
        "anim": {
            "mode": "interactive",
            "actions": [
                (None, 0.25, 950),                # I3=0 -> code ~3 (100)
                ((-1350.0, 400.0), 0.30, 950),    # I1=0 (lower prio) -> still ~3 (100)!
                ((-1350.0, -400.0), 0.30, 950),   # I5=0 (higher prio!) -> preempts to ~5 (010)!
                ((-1350.0, -800.0), 0.30, 950),   # I7=0 (highest!) -> preempts to ~7 (000)!
                ((-1350.0, -800.0), 0.30, 950),   # Release I7 -> falls back to ~5 (010)!
            ],
        },
        "manifest": {
            "id": "dig-14-priority-enc-74ls148",
            "proteusVersion": "Proteus 9.1 SP2 (Build 42460)",
            "updated": "2026-12-30",
            "title": "74LS148 八线-三线优先编码器（中断优先级）",
            "subtitle": "数电编码器必考题 · 低电平有效 + 高位抢占优先权演示",
            "category": "digital-logic",
            "difficulty": "中级",
            "summary": "高校《数字电子技术》优先编码器（病房呼叫系统/CPU 中断优先排队）核心电路：74LS148 使能端 EI 接地，交互模拟 I1/I3/I5/I7 四级呼叫请求（低电平有效），实时输出反码 ~A2~A1~A0、工作标志 ~GS 与扩展端 ~EO，直观演示高位请求自动抢占低位请求。",
            "highlights": [
                "实操动图完整演示“I3 有效 → I1 同时按下被屏蔽 → I5/I7 高位抢占 → 释放后回退”全过程",
                "完整引出 ~GS（选通输出）与 ~EO（使能输出）探针，助力理解 16-4 线级联扩展考点"
            ],
            "components": ["74LS148", "LOGICSTATE ×4", "LOGICPROBE ×5"],
            "tags": ["74LS148", "优先编码器", "中断优先级", "组合逻辑", "高校考题"],
            "usageNote": "运行后点击左侧 I1/I3/I5/I7（0 表示有效请求），观察高位优先覆盖低位的反码输出。",
            "coverIndex": 0,
            "images": [{"file": "01-74LS148优先编码_I3有效.png", "label": "I3 有效（低电平）：输出 ~A2~A1~A0 = 100（~3），~GS=0"}],
        },
    },
    {
        "id": "dig-15-adder-74ls283",
        "filename": "adder_4bit_74ls283.pdsprj",
        "builder": build_dig15_adder_74ls283,
        "sim_shots": [("01-四位加法器_5加3等于8.png", 0.3)],
        "anim": {
            "mode": "interactive",
            # Keep every animated sum strictly within valid BCD 0..9 so 7SEG-BCD AND S3..S0 probes agree 100%!
            "actions": [
                (None, 0.25, 950),                # 5 + 3 = 8 (1000)
                ((-2100.0, 500.0), 0.30, 950),    # A0=0 -> 4 + 3 = 7 (0111)
                ((-2100.0, -800.0), 0.30, 950),   # B1=0 -> 4 + 1 = 5 (0101)
                ((-2100.0, -1100.0), 0.30, 950),  # B2=1 -> 4 + 5 = 9 (1001)
                ((-2100.0, -100.0), 0.30, 950),   # A2=0 -> 0 + 5 = 5 (0101)
                ((-2100.0, 200.0), 0.30, 950),    # A1=1 -> 2 + 5 = 7 (0111)
            ],
        },
        "manifest": {
            "id": "dig-15-adder-74ls283",
            "proteusVersion": "Proteus 9.1 SP2 (Build 42460)",
            "updated": "2026-12-30",
            "title": "74LS283 四位超前进位二进制加法器",
            "subtitle": "数电与计组核心算术器件 · 并行求和 + BCD 数码管 + 四位探针",
            "category": "digital-logic",
            "difficulty": "入门",
            "summary": "高校《数字电子技术》与《计算机组成原理》算术逻辑单元（ALU）基础电路：采用四位超前进位加法器 74LS283，通过交互开关实时输入两组二进制加数 A 与 B，和数同时驱动绿色 7SEG-BCD 数码管（0~9 十进制直读）与四位二进制探针 S3~S0（0~15 全范围）及进位探针 C4。",
            "highlights": [
                "超前进位并行运算无逐位传播延迟，实操动图精准演示 5+3=8、4+3=7、4+1=5、4+5=9、0+5=5、2+5=7",
                "同时配备 7SEG-BCD 数码管与 S3~S0 二进制探针及 C4 进位输出，直观对照十进制与二进制和数"
            ],
            "components": ["74LS283", "7SEG-BCD-GRN", "LOGICSTATE ×6", "LOGICPROBE ×5"],
            "tags": ["74LS283", "四位加法器", "超前进位", "ALU", "高校考题"],
            "usageNote": "运行后点击左侧 A0~A2 与 B0~B2 开关，0~9 和数由数码管与探针同步显示，10~15 由 S3~S0 二进制探针完整读取。",
            "coverIndex": 0,
            "images": [{"file": "01-四位加法器_5加3等于8.png", "label": "A=101₂(5) + B=011₂(3) = 8（1000₂）"}],
        },
    },
    {
        "id": "dig-16-updown-74ls192",
        "filename": "updown_counter_74ls192.pdsprj",
        "builder": build_dig16_updown_74ls192,
        "sim_shots": [("01-74LS192加计数运行.png", 1.2)],
        "anim": {
            "mode": "interactive",
            "actions": [
                (None, 0.35, 380),
                (None, 0.35, 380),
                (None, 0.35, 380),
                ((-2050.0, -750.0), 0.35, 420),   # Flip SW1 -> switch to DOWN counting!
                (None, 0.35, 380),
                (None, 0.35, 380),
                (None, 0.35, 380),
            ],
        },
        "manifest": {
            "id": "dig-16-updown-74ls192",
            "proteusVersion": "Proteus 9.1 SP2 (Build 42460)",
            "updated": "2026-12-30",
            "title": "74LS192 十进制可逆（加/减）计数器",
            "subtitle": "数电倒计时/双向计数高频考题 · 单刀双掷切换加减方向",
            "category": "digital-logic",
            "difficulty": "中级",
            "summary": "高校《数字电子技术》可逆计数器（倒计时秒表/停车场车位统计）经典核心电路：利用双时钟十进制同步可逆计数器 74LS192，通过单刀双掷开关 SW1 配合双 4.7kΩ 上拉电阻将 3Hz 时钟切换至加计数端 UP 或减计数端 DN，实时驱动数码管正数与倒数并引出进位 TCU / 借位 TCD 探针。",
            "highlights": [
                "精准示范 74LS192 双时钟防悬空规范：未接时钟的 UP/DN 端必须上拉高电平才能正常计数",
                "实操动图先加计数递增，随后实机拨动 SW1 立刻反转为倒计时递减"
            ],
            "components": ["74LS192", "7SEG-BCD-GRN", "SW-SPDT", "CLOCK (3Hz)", "4.7kΩ ×2", "LOGICPROBE ×2"],
            "tags": ["74LS192", "可逆计数器", "加减计数", "倒计时", "高校考题"],
            "usageNote": "运行后默认加计数递增，点击左侧 SW1 开关即可随时切换为减计数倒数。",
            "coverIndex": 0,
            "images": [{"file": "01-74LS192加计数运行.png", "label": "74LS192 可逆计数器加计数运行状态"}],
        },
    },
    {
        "id": "dig-17-seq-gen-74ls161-mux",
        "filename": "seq_gen_74ls161_74151.pdsprj",
        "builder": build_dig17_seq_gen,
        "sim_shots": [("01-序列信号发生器运行.png", 0.9)],
        "anim": {
            "mode": "series",
            "steps": [0.0] + [0.34] * 9,
            "frame_ms": 280,
        },
        "manifest": {
            "id": "dig-17-seq-gen-74ls161-mux",
            "proteusVersion": "Proteus 9.1 SP2 (Build 42460)",
            "updated": "2026-12-30",
            "title": "74LS161 + 74LS151 序列信号发生器（10110010）",
            "subtitle": "西电/成电/华科数电考研经典大题 · 计数器 + 数据选择器联合设计",
            "category": "digital-logic",
            "difficulty": "进阶",
            "summary": "高校《数字电子技术》考研高频综合设计题：用同步计数器 74LS161 的低三位 Q2Q1Q0 作为地址线顺序扫描 8 选 1 数据选择器 74LS151，将目标 8 位二进制序列 1-0-1-1-0-0-1-0 直接固化在数据端 X0~X7，无需卡诺图化简即可循环输出任意指定序列，并同步驱动输出探针与绿灯。",
            "highlights": [
                "标准“计数器 + MUX”通用序列发生器架构，只需改接 X0~X7 高低电平即可产生任意 8 位序列",
                "实操动图完整呈现 8 拍循环序列 1→0→1→1→0→0→1→0 对应的电平与绿灯节拍"
            ],
            "components": ["74LS161", "74LS151 (74151)", "CLOCK (3Hz)", "LOGICPROBE", "LED-GREEN", "330Ω"],
            "tags": ["序列信号发生器", "74LS161", "74LS151", "考研综合题", "高校考题"],
            "usageNote": "纯硬件仿真，运行后自动以 3Hz 节拍循环输出 10110010 序列信号。",
            "coverIndex": 0,
            "images": [{"file": "01-序列信号发生器运行.png", "label": "74LS161 扫描 74LS151 循环输出 10110010 序列"}],
        },
    },
]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("targets", nargs="*")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    master = cr.ensure_master()
    wanted = set(args.targets) if args.targets else None
    for spec in SPECS:
        if wanted and spec["id"] not in wanted:
            continue
        cr.run_spec(spec, master=master, dry_run=args.dry_run)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
