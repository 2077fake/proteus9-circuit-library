"""Batch Exp-Digital: 53 Classic University Digital Logic Exam Circuits (dig-18 .. dig-70).

Expands digital-logic category from 17 -> 70 circuits:
  dig-18..dig-27 (10): Basic & Universal Gate conversions (NAND/NOR/XNOR/AND3/NOR3)
  dig-28..dig-37 (10): 74LS161 Sync-Load Arbitrary-Modulus Counters (Mod-3,5,6,7,9,10,11,13,14,15)
  dig-38..dig-42  (5): 74LS160 Sync-Load BCD Counters (Mod-4,5,6,7,8)
  dig-43..dig-47  (5): 74LS161 Preset-Offset Counters (non-zero starting state D != 0)
  dig-48..dig-55  (8): 74LS163, 74LS193, 74LS112, 74LS139, 74LS157, 74LS280, 74LS283+1
  dig-56..dig-65 (10): 74151 8-to-1 MUX Combinational Logic Exam Functions
  dig-66..dig-70  (5): Half Adder, Half Subtractor, Binary<->Gray, Controlled Inverter
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import circuit_runner as cr
from pds9_automatic_api.project.board import Board


def _sw(board: Board, ref: str, val: str, state: str, at: tuple[float, float]) -> None:
    dev = board.device("LOGICSTATE", library="ACTIVE")
    board.part(
        "LOGICSTATE", ref, val, at=at, library="ACTIVE",
        properties=cr.set_prop(dev.properties, "STATE", state),
        labels={"COMPONENT ID": (-120.0, 140.0), "COMPONENT VALUE": (-120.0, -180.0)},
    )


def _clk(board: Board, ref: str, freq: str, at: tuple[float, float]) -> None:
    dev = board.device("CLOCK")
    board.part(
        "CLOCK", ref, freq, at=at,
        properties=cr.set_prop(dev.properties, "CLOCK", freq),
        labels={"COMPONENT ID": (-120.0, 140.0), "COMPONENT VALUE": (-120.0, -180.0)},
    )


def _probe(board: Board, ref: str, val: str, at: tuple[float, float]) -> None:
    board.part("LOGICPROBE", ref, val, at=at, library="ACTIVE", labels={"COMPONENT ID": (80.0, 90.0)})


def _nand_or_nor_not(gate: str, lib: str):
    """Single 2-input NAND (74LS00) or NOR (74LS02) wired as NOT gate."""
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        _sw(board, "SW_A", "A", "0", (-1500.0, 0.0))
        board.part(gate, "U1", gate, at=(0.0, 0.0), library=lib,
                   labels={"COMPONENT ID": (-60.0, 220.0), "COMPONENT VALUE": (-100.0, -280.0)})
        _probe(board, "P_Y", "Y=~A", (1300.0, 0.0))
        board.link(("U1", "Y"), ("P_Y", "D0"))
        ua, ub = board.tip("U1", "A"), board.tip("U1", "B")
        np_pt = (-850.0, 0.0)
        board.node(np_pt, [
            [board.tip("SW_A", "Q0"), np_pt],
            [ua, (-850.0, ua[1]), np_pt],
            [ub, (-850.0, ub[1]), np_pt],
        ], [("SW_A", "Q0"), ("U1", "A"), ("U1", "B")])
        board.sync(); board.save(container); return project
    return builder


def _universal_2gate(gate: str, lib: str, y_label: str):
    """2x NAND->AND or 2x NOR->OR."""
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        _sw(board, "SW_A", "A", "1", (-2000.0, 300.0))
        _sw(board, "SW_B", "B", "1", (-2000.0, -300.0))
        board.part(gate, "U1", gate, at=(-600.0, 0.0), library=lib,
                   labels={"COMPONENT ID": (-60.0, 220.0), "COMPONENT VALUE": (-100.0, -280.0)})
        board.part(gate, "U2", gate, at=(900.0, 0.0), library=lib,
                   labels={"COMPONENT ID": (-60.0, 220.0), "COMPONENT VALUE": (-100.0, -280.0)})
        _probe(board, "P_Y", y_label, (2150.0, 0.0))
        sa, ua = board.tip("SW_A", "Q0"), board.tip("U1", "A")
        sb, ub = board.tip("SW_B", "Q0"), board.tip("U1", "B")
        board.link(("SW_A", "Q0"), ("U1", "A"), points=[sa, (-1350.0, sa[1]), (-1350.0, ua[1]), ua])
        board.link(("SW_B", "Q0"), ("U1", "B"), points=[sb, (-1350.0, sb[1]), (-1350.0, ub[1]), ub])
        board.link(("U2", "Y"), ("P_Y", "D0"))
        u2a, u2b = board.tip("U2", "A"), board.tip("U2", "B")
        n_pt = (150.0, 0.0)
        board.node(n_pt, [
            [board.tip("U1", "Y"), n_pt],
            [u2a, (150.0, u2a[1]), n_pt],
            [u2b, (150.0, u2b[1]), n_pt],
        ], [("U1", "Y"), ("U2", "A"), ("U2", "B")])
        board.sync(); board.save(container); return project
    return builder


def _universal_3gate(gate: str, lib: str, y_label: str):
    """3x NAND->OR or 3x NOR->AND (De Morgan)."""
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        _sw(board, "SW_A", "A", "1", (-2250.0, 600.0))
        _sw(board, "SW_B", "B", "0", (-2250.0, -600.0))
        board.part(gate, "U1", gate, at=(-750.0, 600.0), library=lib,
                   labels={"COMPONENT ID": (-60.0, 220.0), "COMPONENT VALUE": (-100.0, -280.0)})
        board.part(gate, "U2", gate, at=(-750.0, -600.0), library=lib,
                   labels={"COMPONENT ID": (-60.0, 220.0), "COMPONENT VALUE": (-100.0, -280.0)})
        board.part(gate, "U3", gate, at=(900.0, 0.0), library=lib,
                   labels={"COMPONENT ID": (-60.0, 220.0), "COMPONENT VALUE": (-100.0, -280.0)})
        _probe(board, "P_Y", y_label, (2150.0, 0.0))
        u1y, u3a = board.tip("U1", "Y"), board.tip("U3", "A")
        u2y, u3b = board.tip("U2", "Y"), board.tip("U3", "B")
        board.link(("U1", "Y"), ("U3", "A"), points=[u1y, (150.0, u1y[1]), (150.0, u3a[1]), u3a])
        board.link(("U2", "Y"), ("U3", "B"), points=[u2y, (150.0, u2y[1]), (150.0, u3b[1]), u3b])
        board.link(("U3", "Y"), ("P_Y", "D0"))
        for sref, uref, ny in (("SW_A", "U1", 600.0), ("SW_B", "U2", -600.0)):
            ua, ub = board.tip(uref, "A"), board.tip(uref, "B")
            np_pt = (-1550.0, ny)
            board.node(np_pt, [
                [board.tip(sref, "Q0"), np_pt],
                [ua, (-1550.0, ua[1]), np_pt],
                [ub, (-1550.0, ub[1]), np_pt],
            ], [(sref, "Q0"), (uref, "A"), (uref, "B")])
        board.sync(); board.save(container); return project
    return builder


def _nand_to_nor():
    """4x 74LS00 -> NOR gate."""
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        _sw(board, "SW_A", "A", "0", (-2500.0, 600.0))
        _sw(board, "SW_B", "B", "0", (-2500.0, -600.0))
        board.part("74LS00", "U1", "74LS00", at=(-1050.0, 600.0), library="74LS",
                   labels={"COMPONENT ID": (-60.0, 220.0), "COMPONENT VALUE": (-100.0, -280.0)})
        board.part("74LS00", "U2", "74LS00", at=(-1050.0, -600.0), library="74LS",
                   labels={"COMPONENT ID": (-60.0, 220.0), "COMPONENT VALUE": (-100.0, -280.0)})
        board.part("74LS00", "U3", "74LS00", at=(450.0, 0.0), library="74LS",
                   labels={"COMPONENT ID": (-60.0, 220.0), "COMPONENT VALUE": (-100.0, -280.0)})
        board.part("74LS00", "U4", "74LS00", at=(1850.0, 0.0), library="74LS",
                   labels={"COMPONENT ID": (-60.0, 220.0), "COMPONENT VALUE": (-100.0, -280.0)})
        _probe(board, "P_Y", "Y=~(A+B)", (3050.0, 0.0))
        u1y, u3a = board.tip("U1", "Y"), board.tip("U3", "A")
        u2y, u3b = board.tip("U2", "Y"), board.tip("U3", "B")
        board.link(("U1", "Y"), ("U3", "A"), points=[u1y, (-250.0, u1y[1]), (-250.0, u3a[1]), u3a])
        board.link(("U2", "Y"), ("U3", "B"), points=[u2y, (-250.0, u2y[1]), (-250.0, u3b[1]), u3b])
        board.link(("U4", "Y"), ("P_Y", "D0"))
        for sref, uref, ny in (("SW_A", "U1", 600.0), ("SW_B", "U2", -600.0)):
            ua, ub = board.tip(uref, "A"), board.tip(uref, "B")
            np_pt = (-1800.0, ny)
            board.node(np_pt, [
                [board.tip(sref, "Q0"), np_pt],
                [ua, (-1800.0, ua[1]), np_pt],
                [ub, (-1800.0, ub[1]), np_pt],
            ], [(sref, "Q0"), (uref, "A"), (uref, "B")])
        u4a, u4b = board.tip("U4", "A"), board.tip("U4", "B")
        n_mid = (1200.0, 0.0)
        board.node(n_mid, [
            [board.tip("U3", "Y"), n_mid],
            [u4a, (1200.0, u4a[1]), n_mid],
            [u4b, (1200.0, u4b[1]), n_mid],
        ], [("U3", "Y"), ("U4", "A"), ("U4", "B")])
        board.sync(); board.save(container); return project
    return builder


def _simple_gate2(gate: str, lib: str, y_label: str, a0: str = "1", b0: str = "1"):
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        _sw(board, "SW_A", "A", a0, (-1600.0, 300.0))
        _sw(board, "SW_B", "B", b0, (-1600.0, -300.0))
        board.part(gate, "U1", gate, at=(0.0, 0.0), library=lib,
                   labels={"COMPONENT ID": (-60.0, 220.0), "COMPONENT VALUE": (-100.0, -280.0)})
        _probe(board, "P_Y", y_label, (1450.0, -200.0))
        sa, ua = board.tip("SW_A", "Q0"), board.tip("U1", "A")
        sb, ub = board.tip("SW_B", "Q0"), board.tip("U1", "B")
        board.link(("SW_A", "Q0"), ("U1", "A"), points=[sa, (-850.0, sa[1]), (-850.0, ua[1]), ua])
        board.link(("SW_B", "Q0"), ("U1", "B"), points=[sb, (-850.0, sb[1]), (-850.0, ub[1]), ub])
        board.link(("U1", "Y"), ("P_Y", "D0"))
        board.sync(); board.save(container); return project
    return builder


def _simple_gate3(gate: str, lib: str, y_label: str, init: tuple[str, str, str]):
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        _sw(board, "SW_A", "A", init[0], (-1600.0, 250.0))
        _sw(board, "SW_B", "B", init[1], (-1600.0, -150.0))
        _sw(board, "SW_C", "C", init[2], (-1600.0, -550.0))
        board.part(gate, "U1", gate, at=(0.0, 0.0), library=lib,
                   labels={"COMPONENT ID": (60.0, 80.0), "COMPONENT VALUE": (40.0, -480.0)})
        _probe(board, "P_Y", y_label, (1450.0, -200.0))
        for sref, pin, col in [("SW_A", "A", -950.0), ("SW_B", "B", -800.0), ("SW_C", "C", -650.0)]:
            p0, p1 = board.tip(sref, "Q0"), board.tip("U1", pin)
            board.link((sref, "Q0"), ("U1", pin), points=[p0, (col, p0[1]), (col, p1[1]), p1])
        board.link(("U1", "Y"), ("P_Y", "D0"))
        board.sync(); board.save(container); return project
    return builder


# ---------------------------------------------------------------------------
# Generic Sync-Load Counter Factory (74LS161 / 74LS160 / 74LS163)
# ---------------------------------------------------------------------------
def _make_sync_counter(chip: str, detect_bits: tuple[int, ...], preset: int = 0,
                       freq: str = "4Hz", show_bcd: bool = True):
    """Build a strictly-orthogonal sync-load counter with 1, 2, or 3-input NAND feedback."""
    assert 1 <= len(detect_bits) <= 3
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        board.part(chip, "U1", chip, at=(0.0, 0.0), library="74LS",
                   labels={"COMPONENT ID": (120.0, 120.0), "COMPONENT VALUE": (80.0, -1240.0)})
        _clk(board, "CLK1", freq, (-1950.0, -800.0))
        board.link(("CLK1", "*"), ("U1", "CLK"))

        # D0..D3 preset ties: one vertical lane per bit above U1, ordered so
        # none of the four vertical lanes crosses another bit's horizontal
        # stub (top bit closest to U1, lower bits progressively further left).
        tie_y = 700.0
        for b in range(4):
            pin = f"D{b}"
            pt = board.tip("U1", pin)
            xcol = -450.0 - 160.0 * b
            if (preset >> b) & 1:
                term = board.power((xcol, tie_y), "VCC")
            else:
                term = board.ground((xcol, tie_y))
            board.link_to("U1", pin, term, points=[pt, (xcol, pt[1]), (xcol, tie_y)])

        # ENP, ENT -> VCC on two lanes left of the preset ladder; MR -> VCC
        # via a short drop-and-return below the chip so no wire crosses pins.
        for pin, xv in (("ENP", -1080.0), ("ENT", -1320.0)):
            pt = board.tip("U1", pin)
            board.link_to("U1", pin, board.power((xv, tie_y), "VCC"),
                          points=[pt, (xv, pt[1]), (xv, tie_y)])
        mr_tip = board.tip("U1", "MR")
        board.link_to("U1", "MR", board.power((-100.0, -1500.0), "VCC"),
                      points=[mr_tip, (-260.0, mr_tip[1]), (-260.0, -1500.0), (-100.0, -1500.0)])

        # Feedback gate U2: 1 bit -> 74LS04; 2 bits -> 74LS00; 3 bits -> 74LS10
        n = len(detect_bits)
        if n == 1:
            gname, g_pins = "74LS04", ("A",)
            board.part(gname, "U2", gname, at=(1550.0, -1250.0), library="74LS",
                       labels={"COMPONENT ID": (60.0, 120.0), "COMPONENT VALUE": (60.0, -240.0)})
        elif n == 2:
            gname, g_pins = "74LS00", ("A", "B")
            board.part(gname, "U2", gname, at=(1550.0, -1250.0), library="74LS",
                       labels={"COMPONENT ID": (60.0, 200.0), "COMPONENT VALUE": (60.0, -280.0)})
        else:
            gname, g_pins = "74LS10", ("A", "B", "C")
            board.part(gname, "U2", gname, at=(1550.0, -1100.0), library="74LS",
                       labels={"COMPONENT ID": (60.0, 60.0), "COMPONENT VALUE": (60.0, -480.0)})

        u2_y, load_tip = board.tip("U2", "Y"), board.tip("U1", "LOAD")
        board.link(("U2", "Y"), ("U1", "LOAD"),
                   points=[u2_y, (2550.0, u2_y[1]), (2550.0, -1700.0), (-450.0, -1700.0), (-450.0, load_tip[1]), load_tip])

        if show_bcd:
            board.part("7SEG-BCD-GRN", "DISP1", "CNT", at=(1600.0, 1300.0),
                       labels={"COMPONENT ID": (180.0, 120.0)})
        probe_y = {"Q0": 100.0, "Q1": -200.0, "Q2": -500.0, "Q3": -800.0}
        for pname, py in probe_y.items():
            _probe(board, f"P_{pname}", pname, (2900.0, py))

        # Map each detect bit -> gate input pin
        bit_to_gpin = {b: gp for b, gp in zip(detect_bits, g_pins)}
        g_col = {gp: 1180.0 - 110.0 * i for i, gp in enumerate(g_pins)}
        p_col = {0: 2550.0, 1: 2450.0, 2: 2350.0, 3: 2250.0}

        # Direct links for bits not tapped into U2 and (not show_bcd) -> just Q_b -> P_Q_b
        # Otherwise use board.node!
        for b in range(4):
            qpin = f"Q{b}"
            qtip = board.tip("U1", qpin)
            ptip = board.tip(f"P_{qpin}", "D0")
            branches, holders = [], []
            if show_bcd:
                dtip = board.tip("DISP1", f"D{b}")
                npt = (dtip[0], qtip[1])
                branches.append([qtip, npt]); holders.append(("U1", qpin))
                branches.append([dtip, npt]); holders.append(("DISP1", f"D{b}"))
                branches.append([ptip, (p_col[b], probe_y[qpin]), (p_col[b], qtip[1]), npt])
                holders.append((f"P_{qpin}", "D0"))
                if b in bit_to_gpin:
                    gp = bit_to_gpin[b]
                    gtip = board.tip("U2", gp)
                    branches.append([gtip, (g_col[gp], gtip[1]), (g_col[gp], qtip[1]), npt])
                    holders.append(("U2", gp))
                board.node(npt, branches, holders)
            else:
                if b in bit_to_gpin:
                    gp = bit_to_gpin[b]
                    gtip = board.tip("U2", gp)
                    npt = (g_col[gp], qtip[1])
                    board.node(npt, [
                        [qtip, npt],
                        [ptip, (p_col[b], probe_y[qpin]), (p_col[b], qtip[1]), npt],
                        [gtip, (g_col[gp], gtip[1]), npt],
                    ], [("U1", qpin), (f"P_{qpin}", "D0"), ("U2", gp)])
                else:
                    board.link(("U1", qpin), (f"P_{qpin}", "D0"),
                               points=[qtip, (p_col[b], qtip[1]), (p_col[b], probe_y[qpin]), ptip])

        board.sync(); board.save(container); return project
    return builder


def _make_74ls163_mod16():
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        board.part("74LS163", "U1", "74LS163", at=(0.0, 0.0), library="74LS",
                   labels={"COMPONENT ID": (120.0, 120.0), "COMPONENT VALUE": (80.0, -1240.0)})
        _clk(board, "CLK1", "4Hz", (-1350.0, -800.0))
        board.link(("CLK1", "*"), ("U1", "CLK"))
        for idx, pin in enumerate(("D0", "D1", "D2", "D3")):
            pt = board.tip("U1", pin); xd = -500.0 - 120.0 * idx
            board.link_to("U1", pin, board.ground((xd, -520.0)), points=[pt, (xd, pt[1]), (xd, -520.0)])
        for pin, xv, yv in (("ENP", -1150.0, -520.0), ("ENT", -1350.0, -520.0), ("LOAD", -650.0, -1100.0), ("MR", -900.0, -1100.0)):
            pt = board.tip("U1", pin)
            board.link_to("U1", pin, board.power((xv, yv), "VCC"), points=[pt, (xv, pt[1]), (xv, yv)])
        for idx, (qpin, ldev, py) in enumerate((("Q0", "LED-GREEN", 100.0), ("Q1", "LED-YELLOW", -250.0), ("Q2", "LED-RED", -600.0), ("Q3", "LED-BLUE", -950.0))):
            _probe(board, f"P_{qpin}", qpin, (1750.0, py))
            board.part("RESISTOR", f"R{idx+1}", "330", at=(2350.0, py), library="ASIMMDLS",
                       labels={"COMPONENT ID": (-40.0, 110.0), "COMPONENT VALUE": (-40.0, -110.0)})
            board.part(ldev, f"D{idx+1}", "", at=(2950.0, py), rotation=90.0, library="ACTIVE",
                       labels={"COMPONENT ID": (40.0, 150.0)})
            board.link((f"R{idx+1}", "2"), (f"D{idx+1}", "A"))
            dk = board.tip(f"D{idx+1}", "K")
            board.link_to(f"D{idx+1}", "K", board.ground((dk[0] + 150.0, dk[1] - 120.0)),
                          points=[dk, (dk[0] + 150.0, dk[1]), (dk[0] + 150.0, dk[1] - 120.0)])
        for idx, (qpin, py, xc) in enumerate((("Q0", 100.0, 1000.0), ("Q1", -250.0, 1150.0), ("Q2", -600.0, 1300.0), ("Q3", -950.0, 1450.0))):
            qt, pt, rt = board.tip("U1", qpin), board.tip(f"P_{qpin}", "D0"), board.tip(f"R{idx+1}", "1")
            board.node((xc, py), [
                [qt, (xc, qt[1]), (xc, py)],
                [pt, (xc, py)],
                [rt, (2050.0, rt[1]), (2050.0, py + 150.0), (xc, py + 150.0), (xc, py)],
            ], [("U1", qpin), (f"P_{qpin}", "D0"), (f"R{idx+1}", "1")])
        board.sync(); board.save(container); return project
    return builder


def _make_74ls193_updown():
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        board.part("74LS193", "U1", "74LS193", at=(0.0, 100.0), library="74LS",
                   labels={"COMPONENT ID": (120.0, 120.0), "COMPONENT VALUE": (80.0, -1140.0)})
        _clk(board, "CLK1", "3Hz", (-2950.0, -750.0))
        board.part("SW-SPDT", "SW1", "UP/DN", at=(-2050.0, -750.0), library="ACTIVE",
                   labels={"COMPONENT ID": (-80.0, 220.0), "COMPONENT VALUE": (-100.0, -240.0)})
        board.link(("CLK1", "*"), ("SW1", "COM"))
        board.part("RESISTOR", "R1", "4.7k", at=(-1400.0, -200.0), rotation=270.0, library="ASIMMDLS",
                   labels={"COMPONENT ID": (-220.0, 40.0), "COMPONENT VALUE": (-220.0, -80.0)})
        board.link_to("R1", "1", board.power((-1400.0, 150.0), "VCC"), points=[board.tip("R1", "1"), (-1400.0, 150.0)])
        board.part("RESISTOR", "R2", "4.7k", at=(-1400.0, -1250.0), rotation=270.0, library="ASIMMDLS",
                   labels={"COMPONENT ID": (110.0, 40.0), "COMPONENT VALUE": (110.0, -80.0)})
        r2_2 = board.tip("R2", "2")
        board.link_to("R2", "2", board.power((-1800.0, -1350.0), "VCC"), points=[r2_2, (-1800.0, r2_2[1]), (-1800.0, -1350.0)])
        for idx, pin in enumerate(("D0", "D1", "D2", "D3")):
            pt = board.tip("U1", pin); xd = -450.0 - 130.0 * idx
            board.link_to("U1", pin, board.ground((xd, -360.0)), points=[pt, (xd, pt[1]), (xd, -360.0)])
        board.link_to("U1", "PL", board.power((-500.0, -900.0), "VCC"), points=[board.tip("U1", "PL"), (-500.0, -700.0), (-500.0, -900.0)])
        board.link_to("U1", "MR", board.ground((-800.0, -1050.0)), points=[board.tip("U1", "MR"), (-800.0, -800.0), (-800.0, -1050.0)])
        for qpin, py, col in (("Q0", 200.0, 1150.0), ("Q1", -100.0, 1250.0), ("Q2", -400.0, 1350.0), ("Q3", -700.0, 1450.0)):
            _probe(board, f"P_{qpin}", qpin, (2050.0, py))
            p0, p1 = board.tip("U1", qpin), board.tip(f"P_{qpin}", "D0")
            board.link(("U1", qpin), (f"P_{qpin}", "D0"), points=[p0, (col, p0[1]), (col, py), p1])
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
        board.sync(); board.save(container); return project
    return builder


def _make_74ls112_div4():
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        _clk(board, "CLK1", "4Hz", (-2200.0, -300.0))
        board.part("74LS112", "U1", "74LS112", at=(-1000.0, 0.0), library="74LS",
                   labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (80.0, -680.0)})
        board.part("74LS112", "U2", "74LS112", at=(700.0, 0.0), library="74LS",
                   labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (80.0, -680.0)})
        _probe(board, "P_CLK", "CLK", (-1650.0, 500.0))
        _probe(board, "P_Q0", "Q0(f/2)", (200.0, 500.0))
        _probe(board, "P_Q1", "Q1(f/4)", (2050.0, -100.0))
        for uref in ("U1", "U2"):
            for pin, dx, dy in (("J", -250.0, 0.0), ("K", -250.0, 0.0), ("S", 0.0, 200.0), ("R", -250.0, -100.0)):
                pt = board.tip(uref, pin)
                if pin == "S":
                    board.link_to(uref, pin, board.power((pt[0], pt[1] + dy), "VCC"), points=[pt, (pt[0], pt[1] + dy)])
                elif pin == "R":
                    board.link_to(uref, pin, board.power((pt[0] + dx, pt[1] + dy), "VCC"), points=[pt, (pt[0], pt[1] + dy), (pt[0] + dx, pt[1] + dy)])
                else:
                    board.link_to(uref, pin, board.power((pt[0] + dx, pt[1]), "VCC"), points=[pt, (pt[0] + dx, pt[1])])
        board.link(("U2", "Q"), ("P_Q1", "D0"))
        c_pt = (-1800.0, -300.0)
        board.node(c_pt, [[board.tip("CLK1", "*"), c_pt], [board.tip("U1", "CLK"), c_pt], [board.tip("P_CLK", "D0"), (-1800.0, 500.0), c_pt]],
                   [("CLK1", "*"), ("U1", "CLK"), ("P_CLK", "D0")])
        q0_pt = (50.0, -100.0)
        board.node(q0_pt, [[board.tip("U1", "Q"), q0_pt], [board.tip("U2", "CLK"), (50.0, -300.0), q0_pt], [board.tip("P_Q0", "D0"), (50.0, 500.0), q0_pt]],
                   [("U1", "Q"), ("U2", "CLK"), ("P_Q0", "D0")])
        board.sync(); board.save(container); return project
    return builder


def _make_74ls139():
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        board.part("74LS139", "U1", "74LS139", at=(0.0, 300.0), library="74LS",
                   labels={"COMPONENT ID": (120.0, 120.0), "COMPONENT VALUE": (80.0, -560.0)})
        _sw(board, "SW_A", "A", "0", (-1500.0, 200.0))
        _sw(board, "SW_B", "B", "1", (-1500.0, -100.0))
        _sw(board, "SW_E", "~E", "0", (-1500.0, -400.0))
        for sref, pin, col in [("SW_A", "A", -850.0), ("SW_B", "B", -700.0), ("SW_E", "E", -550.0)]:
            p0, p1 = board.tip(sref, "Q0"), board.tip("U1", pin)
            board.link((sref, "Q0"), ("U1", pin), points=[p0, (col, p0[1]), (col, p1[1]), p1])
        for idx, (ypin, py) in enumerate((("Y0", 400.0), ("Y1", 100.0), ("Y2", -200.0), ("Y3", -500.0))):
            _probe(board, f"P_{ypin}", f"~{ypin}", (1850.0, py))
            p0, p1 = board.tip("U1", ypin), board.tip(f"P_{ypin}", "D0")
            col = 1150.0 + 100.0 * idx
            board.link(("U1", ypin), (f"P_{ypin}", "D0"), points=[p0, (col, p0[1]), (col, py), p1])
        board.sync(); board.save(container); return project
    return builder


def _make_74ls157():
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        board.part("74LS157", "U1", "74LS157", at=(0.0, 500.0), library="74LS",
                   labels={"COMPONENT ID": (120.0, 120.0), "COMPONENT VALUE": (80.0, -1350.0)})
        _sw(board, "SW_SEL", "A/~B", "0", (-1600.0, -500.0))
        p0, p1 = board.tip("SW_SEL", "Q0"), board.tip("U1", "$A$/B")
        board.link(("SW_SEL", "Q0"), ("U1", "$A$/B"), points=[p0, (-800.0, p0[1]), (-800.0, p1[1]), p1])
        board.link_to("U1", "E", board.ground((-600.0, -750.0)), points=[board.tip("U1", "E"), (-600.0, -600.0), (-600.0, -750.0)])
        # Bus A = 1010 (1A=1,2A=0,3A=1,4A=0), Bus B = 0101 (1B=0,2B=1,3B=0,4B=1)
        for idx, (apin, bpin, a_hi) in enumerate((("1A","1B",1),("2A","2B",0),("3A","3B",1),("4A","4B",0))):
            ap, bp = board.tip("U1", apin), board.tip("U1", bpin)
            if a_hi:
                xa, xb = -450.0 - 90.0 * idx, -1100.0 - 90.0 * idx
                board.link_to("U1", apin, board.power((xa, 650.0), "VCC"), points=[ap, (xa, ap[1]), (xa, 650.0)])
                board.link_to("U1", bpin, board.ground((xb, -400.0)), points=[bp, (xb, bp[1]), (xb, -400.0)])
            else:
                xa, xb = -1100.0 - 90.0 * idx, -450.0 - 90.0 * idx
                board.link_to("U1", apin, board.ground((xa, -400.0)), points=[ap, (xa, ap[1]), (xa, -400.0)])
                board.link_to("U1", bpin, board.power((xb, 650.0), "VCC"), points=[bp, (xb, bp[1]), (xb, 650.0)])
        for idx, (ypin, py) in enumerate((("1Y", 400.0), ("2Y", 150.0), ("3Y", -100.0), ("4Y", -350.0))):
            _probe(board, f"P_{ypin}", ypin, (1850.0, py))
            board.link(("U1", ypin), (f"P_{ypin}", "D0"), points=[board.tip("U1", ypin), (1200.0 + 80.0 * idx, board.tip("U1", ypin)[1]), (1200.0 + 80.0 * idx, py), board.tip(f"P_{ypin}", "D0")])
        board.sync(); board.save(container); return project
    return builder


def _make_74ls280():
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        board.part("74LS280", "U1", "74LS280", at=(0.0, 400.0), library="74LS",
                   labels={"COMPONENT ID": (120.0, 120.0), "COMPONENT VALUE": (80.0, -1150.0)})
        for ref, val, st, pin, sy, col in [
            ("SW0", "D0", "1", "D0", 300.0, -1000.0),
            ("SW1", "D1", "0", "D1", 0.0, -900.0),
            ("SW2", "D2", "1", "D2", -300.0, -800.0),
            ("SW3", "D3", "0", "D3", -600.0, -700.0),
        ]:
            _sw(board, ref, val, st, (-1800.0, sy))
            p0, p1 = board.tip(ref, "Q0"), board.tip("U1", pin)
            board.link((ref, "Q0"), ("U1", pin), points=[p0, (col, p0[1]), (col, p1[1]), p1])
        for idx, pin in enumerate(("D4", "D5", "D6", "D7", "D8")):
            pt = board.tip("U1", pin); xd = -450.0 - 95.0 * idx
            board.link_to("U1", pin, board.ground((xd, -750.0)), points=[pt, (xd, pt[1]), (xd, -750.0)])
        _probe(board, "P_EV", "EVEN", (1650.0, 300.0))
        _probe(board, "P_OD", "ODD", (1650.0, 100.0))
        board.link(("U1", "EVEN"), ("P_EV", "D0"))
        board.link(("U1", "ODD"), ("P_OD", "D0"))
        board.sync(); board.save(container); return project
    return builder


def _make_74ls283_inc():
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        board.part("74LS283", "U1", "74LS283", at=(0.0, 600.0), library="74LS",
                   labels={"COMPONENT ID": (120.0, 120.0), "COMPONENT VALUE": (80.0, -1340.0)})
        for ref, val, st, pin, sy, col in [
            ("SW0", "A0", "1", "A0", 500.0, -1200.0),
            ("SW1", "A1", "0", "A1", 200.0, -1100.0),
            ("SW2", "A2", "1", "A2", -100.0, -1000.0),
            ("SW3", "A3", "0", "A3", -400.0, -900.0),
        ]:
            _sw(board, ref, val, st, (-2000.0, sy))
            p0, p1 = board.tip(ref, "Q0"), board.tip("U1", pin)
            board.link((ref, "Q0"), ("U1", pin), points=[p0, (col, p0[1]), (col, p1[1]), p1])
        for idx, pin in enumerate(("B0", "B1", "B2", "B3")):
            pt = board.tip("U1", pin); xd = -450.0 - 110.0 * idx
            board.link_to("U1", pin, board.ground((xd, -650.0)), points=[pt, (xd, pt[1]), (xd, -650.0)])
        board.link_to("U1", "C0", board.power((-500.0, -680.0), "VCC"), points=[board.tip("U1", "C0"), (-500.0, -500.0), (-500.0, -680.0)])
        for idx, (spin, py) in enumerate((("S0", 500.0), ("S1", 250.0), ("S2", 0.0), ("S3", -250.0), ("C4", -500.0))):
            _probe(board, f"P_{spin}", spin, (1850.0, py))
            p0, p1 = board.tip("U1", spin), board.tip(f"P_{spin}", "D0")
            col = 1150.0 + 90.0 * idx
            board.link(("U1", spin), (f"P_{spin}", "D0"), points=[p0, (col, p0[1]), (col, py), p1])
        board.sync(); board.save(container); return project
    return builder


# ---------------------------------------------------------------------------
# Generic 74151 8-to-1 MUX Exam Function Factory
# ---------------------------------------------------------------------------
def _make_mux151(minterms: tuple[int, ...], init_abc: tuple[str, str, str] = ("1", "1", "0")):
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        board.part("74151", "U1", "74LS151", at=(0.0, 400.0),
                   labels={"COMPONENT ID": (120.0, 120.0), "COMPONENT VALUE": (80.0, -1580.0)})
        for ref, val, st, sy in (("SW_A", "A", init_abc[0], -600.0), ("SW_B", "B", init_abc[1], -900.0), ("SW_C", "C", init_abc[2], -1200.0)):
            _sw(board, ref, val, st, (-1750.0, sy))
        a_t, b_t, c_t = board.tip("U1", "A"), board.tip("U1", "B"), board.tip("U1", "C")
        board.link(("SW_A", "Q0"), ("U1", "A"))
        board.link(("SW_B", "Q0"), ("U1", "B"), points=[board.tip("SW_B", "Q0"), (-950.0, -900.0), (-950.0, b_t[1]), b_t])
        board.link(("SW_C", "Q0"), ("U1", "C"), points=[board.tip("SW_C", "Q0"), (-750.0, -1200.0), (-750.0, c_t[1]), c_t])
        board.link_to("U1", "E", board.ground((-450.0, -1200.0)), points=[board.tip("U1", "E"), (-450.0, -1000.0), (-450.0, -1200.0)])

        v_idx, g_idx = 0, 0
        for i in range(8):
            pin = f"X{i}"; pt = board.tip("U1", pin)
            if i in minterms:
                xv = -420.0 - 95.0 * v_idx; v_idx += 1
                board.link_to("U1", pin, board.power((xv, 580.0), "VCC"), points=[pt, (xv, pt[1]), (xv, 580.0)])
            else:
                xd = -1150.0 - 95.0 * g_idx; g_idx += 1
                board.link_to("U1", pin, board.ground((xd, -300.0)), points=[pt, (xd, pt[1]), (xd, -300.0)])

        _probe(board, "P_Y", "F", (1900.0, 300.0))
        _probe(board, "P_YN", "~F", (1900.0, -100.0))
        board.part("RESISTOR", "R1", "330", at=(1500.0, -550.0), rotation=270.0, library="ASIMMDLS",
                   labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (120.0, -80.0)})
        board.part("LED-GREEN", "D1", "F", at=(1500.0, -1300.0), rotation=0.0, library="ACTIVE",
                   labels={"COMPONENT ID": (150.0, 40.0)})
        board.link(("R1", "2"), ("D1", "A"))
        dk = board.tip("D1", "K")
        board.link_to("D1", "K", board.ground((dk[0], dk[1] - 200.0)), points=[dk, (dk[0], dk[1] - 200.0)])
        yn_t = board.tip("U1", "$Y$")
        board.link(("U1", "$Y$"), ("P_YN", "D0"), points=[yn_t, (1150.0, yn_t[1]), (1150.0, -100.0), board.tip("P_YN", "D0")])
        y_pt = (1500.0, 300.0)
        board.node(y_pt, [[board.tip("U1", "Y"), y_pt], [board.tip("P_Y", "D0"), y_pt], [board.tip("R1", "1"), y_pt]],
                   [("U1", "Y"), ("P_Y", "D0"), ("R1", "1")])
        board.sync(); board.save(container); return project
    return builder


# ---------------------------------------------------------------------------
# Arithmetic & Code Converters (dig-66 .. dig-70)
# ---------------------------------------------------------------------------
def _make_half_adder():
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        _sw(board, "SW_A", "A", "1", (-1850.0, 400.0))
        _sw(board, "SW_B", "B", "1", (-1850.0, -400.0))
        board.part("74LS86", "U1", "74LS86", at=(0.0, 500.0), library="74LS",
                   labels={"COMPONENT ID": (60.0, 80.0), "COMPONENT VALUE": (40.0, -480.0)})
        board.part("74LS08", "U2", "74LS08", at=(0.0, -250.0), library="74LS",
                   labels={"COMPONENT ID": (60.0, 80.0), "COMPONENT VALUE": (40.0, -480.0)})
        _probe(board, "P_S", "SUM", (1450.0, 300.0))
        _probe(board, "P_C", "CARRY", (1450.0, -450.0))
        board.link(("U1", "Y"), ("P_S", "D0"))
        board.link(("U2", "Y"), ("P_C", "D0"))
        na = (-1050.0, 400.0)
        board.node(na, [[board.tip("SW_A", "Q0"), na], [board.tip("U1", "A"), na], [board.tip("U2", "A"), (-1050.0, -350.0), na]],
                   [("SW_A", "Q0"), ("U1", "A"), ("U2", "A")])
        nb = (-750.0, -400.0)
        board.node(nb, [[board.tip("SW_B", "Q0"), nb], [board.tip("U1", "B"), (-750.0, 200.0), nb], [board.tip("U2", "B"), (-750.0, -550.0), nb]],
                   [("SW_B", "Q0"), ("U1", "B"), ("U2", "B")])
        board.sync(); board.save(container); return project
    return builder


def _make_half_subtractor():
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        _sw(board, "SW_A", "A", "0", (-2250.0, 400.0))
        _sw(board, "SW_B", "B", "1", (-2250.0, -400.0))
        board.part("74LS04", "U0", "74LS04", at=(-850.0, -350.0), library="74LS",
                   labels={"COMPONENT ID": (-60.0, 140.0), "COMPONENT VALUE": (-80.0, -240.0)})
        board.part("74LS86", "U1", "74LS86", at=(350.0, 500.0), library="74LS",
                   labels={"COMPONENT ID": (60.0, 80.0), "COMPONENT VALUE": (40.0, -480.0)})
        board.part("74LS08", "U2", "74LS08", at=(350.0, -250.0), library="74LS",
                   labels={"COMPONENT ID": (60.0, 80.0), "COMPONENT VALUE": (40.0, -480.0)})
        _probe(board, "P_D", "DIFF", (1750.0, 300.0))
        _probe(board, "P_BO", "BORROW", (1750.0, -450.0))
        board.link(("U0", "Y"), ("U2", "A"))
        board.link(("U1", "Y"), ("P_D", "D0"))
        board.link(("U2", "Y"), ("P_BO", "D0"))
        na = (-1450.0, 400.0)
        board.node(na, [[board.tip("SW_A", "Q0"), na], [board.tip("U1", "A"), na], [board.tip("U0", "A"), (-1450.0, -350.0), na]],
                   [("SW_A", "Q0"), ("U1", "A"), ("U0", "A")])
        nb = (-150.0, -550.0)
        board.node(nb, [[board.tip("SW_B", "Q0"), (-1450.0, -400.0), (-1450.0, -650.0), (-150.0, -650.0), nb],
                        [board.tip("U1", "B"), (-150.0, 200.0), nb], [board.tip("U2", "B"), nb]],
                   [("SW_B", "Q0"), ("U1", "B"), ("U2", "B")])
        board.sync(); board.save(container); return project
    return builder


def _make_bin_to_gray3():
    """G2 = B2, G1 = B2^B1, G0 = B1^B0."""
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        _sw(board, "SW2", "B2", "1", (-1850.0, 600.0))
        _sw(board, "SW1", "B1", "0", (-1850.0, 0.0))
        _sw(board, "SW0", "B0", "1", (-1850.0, -600.0))
        board.part("74LS86", "U1", "74LS86", at=(0.0, 200.0), library="74LS",
                   labels={"COMPONENT ID": (60.0, 80.0), "COMPONENT VALUE": (40.0, -480.0)})
        board.part("74LS86", "U2", "74LS86", at=(0.0, -400.0), library="74LS",
                   labels={"COMPONENT ID": (60.0, 80.0), "COMPONENT VALUE": (40.0, -480.0)})
        _probe(board, "P_G2", "G2", (1450.0, 600.0))
        _probe(board, "P_G1", "G1", (1450.0, 0.0))
        _probe(board, "P_G0", "G0", (1450.0, -600.0))
        board.link(("U1", "Y"), ("P_G1", "D0"))
        board.link(("U2", "Y"), ("P_G0", "D0"))
        board.link(("SW0", "Q0"), ("U2", "B"), points=[board.tip("SW0", "Q0"), (-900.0, -600.0), (-900.0, -700.0), board.tip("U2", "B")])
        n2 = (-1050.0, 600.0)
        board.node(n2, [[board.tip("SW2", "Q0"), n2], [board.tip("P_G2", "D0"), n2], [board.tip("U1", "A"), (-1050.0, 100.0), n2]],
                   [("SW2", "Q0"), ("P_G2", "D0"), ("U1", "A")])
        n1 = (-750.0, 0.0)
        board.node(n1, [[board.tip("SW1", "Q0"), n1], [board.tip("U1", "B"), (-750.0, -100.0), n1], [board.tip("U2", "A"), (-750.0, -500.0), n1]],
                   [("SW1", "Q0"), ("U1", "B"), ("U2", "A")])
        board.sync(); board.save(container); return project
    return builder


def _make_gray_to_bin3():
    """B2 = G2, B1 = B2^G1, B0 = B1^G0."""
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        _sw(board, "SW2", "G2", "1", (-2150.0, 600.0))
        _sw(board, "SW1", "G1", "1", (-2150.0, 0.0))
        _sw(board, "SW0", "G0", "1", (-2150.0, -600.0))
        board.part("74LS86", "U1", "74LS86", at=(-400.0, 200.0), library="74LS",
                   labels={"COMPONENT ID": (60.0, 80.0), "COMPONENT VALUE": (40.0, -480.0)})
        board.part("74LS86", "U2", "74LS86", at=(950.0, -400.0), library="74LS",
                   labels={"COMPONENT ID": (60.0, 80.0), "COMPONENT VALUE": (40.0, -480.0)})
        _probe(board, "P_B2", "B2", (2250.0, 600.0))
        _probe(board, "P_B1", "B1", (2250.0, 0.0))
        _probe(board, "P_B0", "B0", (2250.0, -600.0))
        board.link(("SW1", "Q0"), ("U1", "B"), points=[board.tip("SW1", "Q0"), (-1200.0, 0.0), (-1200.0, -100.0), board.tip("U1", "B")])
        board.link(("SW0", "Q0"), ("U2", "B"), points=[board.tip("SW0", "Q0"), (100.0, -600.0), (100.0, -700.0), board.tip("U2", "B")])
        board.link(("U2", "Y"), ("P_B0", "D0"))
        n2 = (-1350.0, 600.0)
        board.node(n2, [[board.tip("SW2", "Q0"), n2], [board.tip("P_B2", "D0"), n2], [board.tip("U1", "A"), (-1350.0, 100.0), n2]],
                   [("SW2", "Q0"), ("P_B2", "D0"), ("U1", "A")])
        n1 = (600.0, 0.0)
        board.node(n1, [[board.tip("U1", "Y"), n1], [board.tip("P_B1", "D0"), n1], [board.tip("U2", "A"), (600.0, -500.0), n1]],
                   [("U1", "Y"), ("P_B1", "D0"), ("U2", "A")])
        board.sync(); board.save(container); return project
    return builder


def _make_controlled_inv3():
    """3-bit controlled inverter (Y_i = A_i ^ INV): foundation of A - B subtractor."""
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        _sw(board, "SW_INV", "INV", "1", (-2150.0, -900.0))
        _sw(board, "SW0", "A0", "1", (-1850.0, 600.0))
        _sw(board, "SW1", "A1", "0", (-1850.0, 0.0))
        _sw(board, "SW2", "A2", "1", (-1850.0, -600.0))
        for idx, (sref, uy, py) in enumerate((("SW0", 700.0, 500.0), ("SW1", 100.0, -100.0), ("SW2", -500.0, -700.0)), 1):
            board.part("74LS86", f"U{idx}", "74LS86", at=(0.0, uy), library="74LS",
                       labels={"COMPONENT ID": (60.0, 80.0), "COMPONENT VALUE": (40.0, -480.0)})
            _probe(board, f"P_Y{idx-1}", f"Y{idx-1}", (1450.0, py))
            board.link((sref, "Q0"), (f"U{idx}", "A"))
            board.link((f"U{idx}", "Y"), (f"P_Y{idx-1}", "D0"))
        # Shared INV bus using 1 node + branch to U1/U2/U3.B
        n_inv = (-950.0, -900.0)
        board.node(n_inv, [
            [board.tip("SW_INV", "Q0"), n_inv],
            [board.tip("U1", "B"), (-950.0, 400.0), n_inv],
            [board.tip("U2", "B"), (-950.0, -200.0), n_inv],
            [board.tip("U3", "B"), (-950.0, -800.0), n_inv],
        ], [("SW_INV", "Q0"), ("U1", "B"), ("U2", "B"), ("U3", "B")])
        board.sync(); board.save(container); return project
    return builder


# ---------------------------------------------------------------------------
# Manifest Helper
# ---------------------------------------------------------------------------
def _spec(cid: str, fname: str, builder, title: str, subtitle: str, diff: str,
          summary: str, comps: list[str], tags: list[str], note: str,
          shot: str, anim: dict | None = None, target_t: float = 0.6) -> dict:
    return {
        "id": cid,
        "filename": fname,
        "builder": builder,
        "sim_shots": [(shot, target_t)],
        "anim": anim,
        "manifest": {
            "id": cid,
            "proteusVersion": "Proteus 9.1 SP2 (Build 42460)",
            "updated": "2026-12-30",
            "title": title,
            "subtitle": subtitle,
            "category": "digital-logic",
            "difficulty": diff,
            "summary": summary,
            "highlights": [subtitle, "全正交 90° 零斜线规范布线，PROSPICE 零报错实机验证"],
            "components": comps,
            "tags": tags,
            "usageNote": note,
            "coverIndex": 0,
            "images": [{"file": shot, "label": title}],
        },
    }


def _build_specs() -> list[dict]:
    specs: list[dict] = []

    # 1. Universal & Basic Gates (10)
    anim_1sw = {"mode": "interactive", "actions": [(None, 0.2, 900), ((-1500.0, 0.0), 0.25, 900), ((-1500.0, 0.0), 0.25, 900)]}
    anim_2sw_a = {"mode": "interactive", "actions": [(None, 0.2, 850), ((-2000.0, -300.0), 0.25, 850), ((-2000.0, 300.0), 0.25, 850), ((-2000.0, -300.0), 0.25, 850)]}
    anim_2sw_b = {"mode": "interactive", "actions": [(None, 0.2, 850), ((-2250.0, -600.0), 0.25, 850), ((-2250.0, 600.0), 0.25, 850), ((-2250.0, -600.0), 0.25, 850)]}
    anim_2sw_c = {"mode": "interactive", "actions": [(None, 0.2, 850), ((-2500.0, -600.0), 0.25, 850), ((-2500.0, 600.0), 0.25, 850), ((-2500.0, -600.0), 0.25, 850)]}
    anim_2sw_s = {"mode": "interactive", "actions": [(None, 0.2, 850), ((-1600.0, -300.0), 0.25, 850), ((-1600.0, 300.0), 0.25, 850), ((-1600.0, -300.0), 0.25, 850)]}
    anim_3sw = {"mode": "interactive", "actions": [(None, 0.2, 800), ((-1600.0, -550.0), 0.25, 800), ((-1600.0, -150.0), 0.25, 800), ((-1600.0, 250.0), 0.25, 800)]}

    specs += [
        _spec("dig-18-nand-to-not", "nand_to_not.pdsprj", _nand_or_nor_not("74LS00", "74LS"),
              "与非门 74LS00 构建非门（NOT）", "数电门电路等价转换基础 · 双输入短接法", "入门",
              "将 74LS00 二输入与非门的两个输入端短接，利用 ~(A·A) = ~A 实现反相非门功能。",
              ["74LS00", "LOGICSTATE", "LOGICPROBE"], ["74LS00", "与非门", "非门", "高校考题"],
              "点击左侧 A 开关即可验证 Y = ~A。", "01-与非转非门.png", anim_1sw, 0.3),
        _spec("dig-19-nand-to-and", "nand_to_and.pdsprj", _universal_2gate("74LS00", "74LS", "Y=A·B"),
              "双与非门 74LS00 构建与门（AND）", "德摩根等价转换 · 与非-非级联", "入门",
              "使用两级 74LS00 与非门实现标准二输入与门 Y = ~~(A·B) = A·B。",
              ["74LS00 ×2", "LOGICSTATE ×2", "LOGICPROBE"], ["74LS00", "与非门", "与门", "高校考题"],
              "拨动 A、B 开关遍历与门真值表。", "01-与非转与门.png", anim_2sw_a, 0.3),
        _spec("dig-20-nand-to-or", "nand_to_or.pdsprj", _universal_3gate("74LS00", "74LS", "Y=A+B"),
              "三与非门 74LS00 构建或门（OR）", "德摩根定律经典验证 · ~(~A·~B) = A+B", "入门",
              "利用德摩根定律，以三只 74LS00 与非门实现二输入或门功能。",
              ["74LS00 ×3", "LOGICSTATE ×2", "LOGICPROBE"], ["74LS00", "德摩根定律", "或门", "高校考题"],
              "拨动 A、B 开关验证或门真值表。", "01-与非转或门.png", anim_2sw_b, 0.3),
        _spec("dig-21-nand-to-nor", "nand_to_nor.pdsprj", _nand_to_nor(),
              "四与非门 74LS00 构建或非门（NOR）", "全与非门通用完备性验证 · Y = ~(A+B)", "入门",
              "使用四只 74LS00 与非门构建完整或非门，验证与非门逻辑完备性。",
              ["74LS00 ×4", "LOGICSTATE ×2", "LOGICPROBE"], ["74LS00", "或非门", "完备性", "高校考题"],
              "拨动 A、B 开关验证或非门真值表。", "01-与非转或非门.png", anim_2sw_c, 0.3),
        _spec("dig-22-nor-to-not", "nor_to_not.pdsprj", _nand_or_nor_not("74LS02", "74LS"),
              "或非门 74LS02 构建非门（NOT）", "或非门等价转换基础 · ~(A+A) = ~A", "入门",
              "将 74LS02 二输入或非门双输入短接实现反相非门，考研化简常用技巧。",
              ["74LS02", "LOGICSTATE", "LOGICPROBE"], ["74LS02", "或非门", "非门", "高校考题"],
              "点击左侧 A 开关验证 Y = ~A。", "01-或非转非门.png", anim_1sw, 0.3),
        _spec("dig-23-nor-to-or", "nor_to_or.pdsprj", _universal_2gate("74LS02", "74LS", "Y=A+B"),
              "双或非门 74LS02 构建或门（OR）", "或非门二次取反 · ~~(A+B) = A+B", "入门",
              "两级 74LS02 或非门级联构成标准二输入或门。",
              ["74LS02 ×2", "LOGICSTATE ×2", "LOGICPROBE"], ["74LS02", "或非门", "或门", "高校考题"],
              "拨动 A、B 开关验证或门真值表。", "01-或非转或门.png", anim_2sw_a, 0.3),
        _spec("dig-24-nor-to-and", "nor_to_and.pdsprj", _universal_3gate("74LS02", "74LS", "Y=A·B"),
              "三或非门 74LS02 构建与门（AND）", "德摩根对偶变换 · ~(~A+~B) = A·B", "入门",
              "三只 74LS02 或非门利用德摩根对偶律实现二输入与门。",
              ["74LS02 ×3", "LOGICSTATE ×2", "LOGICPROBE"], ["74LS02", "德摩根定律", "与门", "高校考题"],
              "拨动 A、B 开关验证与门真值表。", "01-或非转与门.png", anim_2sw_b, 0.3),
        _spec("dig-25-xnor-74ls266", "xnor_74ls266.pdsprj", _simple_gate2("74LS266", "74LS", "Y=A XNOR B", "1", "1"),
              "74LS266 同或门（XNOR 一位相等比较器）", "数字相等判别基础 · 相同出 1 相异出 0", "入门",
              "采用 74LS266 同或门直观演示一位二进制相等比较逻辑 Y = A⊙B。",
              ["74LS266", "LOGICSTATE ×2", "LOGICPROBE"], ["74LS266", "同或门", "比较器", "高校考题"],
              "拨动 A、B 开关观察同或门输出。", "01-同或门验证.png", anim_2sw_s, 0.3),
        _spec("dig-26-and3-74ls11", "and3_74ls11.pdsprj", _simple_gate3("74LS11", "74LS", "Y=ABC", ("1", "1", "1")),
              "74LS11 三输入与门逻辑验证", "多输入基本门电路 · 全 1 出 1", "入门",
              "采用 74LS11 三输入与门配合三路逻辑开关验证 Y = A·B·C。",
              ["74LS11", "LOGICSTATE ×3", "LOGICPROBE"], ["74LS11", "三输入与门", "门电路", "高校考题"],
              "拨动 A、B、C 开关验证全 1 输出高电平。", "01-三输入与门.png", anim_3sw, 0.3),
        _spec("dig-27-nor3-74ls27", "nor3_74ls27.pdsprj", _simple_gate3("74LS27", "74LS", "Y=~(A+B+C)", ("0", "0", "0")),
              "74LS27 三输入或非门逻辑验证", "多输入基本门电路 · 全 0 出 1", "入门",
              "采用 74LS27 三输入或非门验证 Y = ~(A+B+C)，常用于全零检测。",
              ["74LS27", "LOGICSTATE ×3", "LOGICPROBE"], ["74LS27", "三输入或非门", "全零检测", "高校考题"],
              "拨动 A、B、C 开关验证全 0 输出高电平。", "01-三输入或非门.png", anim_3sw, 0.3),
    ]

    # 2. 74LS161 Sync-Load Arbitrary-Modulus Counters (10)
    mod161_defs = [
        ("dig-28-mod3-74ls161", 3, (1,), True, "74LS04", "Q1"),
        ("dig-29-mod5-74ls161", 5, (2,), True, "74LS04", "Q2"),
        ("dig-30-mod6-74ls161", 6, (2, 0), True, "74LS00", "Q2·Q0"),
        ("dig-31-mod7-74ls161", 7, (2, 1), True, "74LS00", "Q2·Q1"),
        ("dig-32-mod9-74ls161", 9, (3,), True, "74LS04", "Q3"),
        ("dig-33-mod10-74ls161", 10, (3, 0), True, "74LS00", "Q3·Q0"),
        ("dig-34-mod11-74ls161", 11, (3, 1), False, "74LS00", "Q3·Q1"),
        ("dig-35-mod13-74ls161", 13, (3, 2), False, "74LS00", "Q3·Q2"),
        ("dig-36-mod14-74ls161", 14, (3, 2, 0), False, "74LS10", "Q3·Q2·Q0"),
        ("dig-37-mod15-74ls161", 15, (3, 2, 1), False, "74LS10", "Q3·Q2·Q1"),
    ]
    for cid, mod, bits, show_bcd, gate, expr in mod161_defs:
        term = mod - 1
        n_frames = min(mod + 2, 15)
        comps = ["74LS161", gate, "CLOCK (4Hz)", "LOGICPROBE ×4"] + (["7SEG-BCD-GRN"] if show_bcd else [])
        specs.append(_spec(
            cid, f"counter_74ls161_mod{mod}.pdsprj",
            _make_sync_counter("74LS161", bits, preset=0, freq="4Hz", show_bcd=show_bcd),
            f"74LS161 同步置数法 {mod} 进制计数器",
            f"数电考研高频母题 · 译码 {term} ({expr}) 同步归零", "中级",
            f"采用 74LS161 同步置数法实现严格 {mod} 进制循环（0~{term}）：由 {gate} 检测终止态 {term}（{term:04b}₂）产生低电平 LOAD 信号，下一时钟沿无毛刺归零。",
            comps, ["74LS161", f"{mod}进制", "同步置数", "高校考题"],
            f"纯硬件仿真，运行后自动以 4Hz 循环演示 0→{term}→0 完整 {mod} 进制计数。",
            f"01-74LS161_{mod}进制.png",
            {"mode": "series", "steps": [0.0] + [0.25] * (n_frames - 1), "frame_ms": 260}, 0.8,
        ))

    # 3. 74LS160 Sync-Load BCD Counters (5)
    mod160_defs = [
        ("dig-38-mod4-74ls160", 4, (1, 0), "74LS00", "Q1·Q0"),
        ("dig-39-mod5-74ls160", 5, (2,), "74LS04", "Q2"),
        ("dig-40-mod6-74ls160", 6, (2, 0), "74LS00", "Q2·Q0"),
        ("dig-41-mod7-74ls160", 7, (2, 1), "74LS00", "Q2·Q1"),
        ("dig-42-mod8-74ls160", 8, (2, 1, 0), "74LS10", "Q2·Q1·Q0"),
    ]
    for cid, mod, bits, gate, expr in mod160_defs:
        term = mod - 1
        specs.append(_spec(
            cid, f"counter_74ls160_mod{mod}.pdsprj",
            _make_sync_counter("74LS160", bits, preset=0, freq="4Hz", show_bcd=True),
            f"74LS160 同步置数法 {mod} 进制计数器",
            f"十进制计数器模数定制 · 译码 {term} ({expr}) 无毛刺归零", "中级",
            f"使用 BCD 十进制同步计数器 74LS160 配合 {gate} 检测 {term}（{term:04b}₂）同步置入 0000，实现稳定 {mod} 进制（0~{term}）循环计数。",
            ["74LS160", gate, "7SEG-BCD-GRN", "CLOCK (4Hz)", "LOGICPROBE ×4"],
            ["74LS160", f"{mod}进制", "BCD计数器", "高校考题"],
            f"纯硬件仿真，运行后自动演示 0→{term}→0 计数循环。",
            f"01-74LS160_{mod}进制.png",
            {"mode": "series", "steps": [0.0] + [0.25] * (mod + 1), "frame_ms": 260}, 0.8,
        ))

    # 4. Preset-Offset 74LS161 Counters (non-zero starting value — classic exam twist!) (5)
    offset_defs = [
        ("dig-43-offset-mod6-74ls161", 2, 7, (2, 1, 0), "74LS10", "Q2·Q1·Q0"),
        ("dig-44-offset-mod5-74ls161", 5, 9, (3, 0), "74LS00", "Q3·Q0"),
        ("dig-45-offset-mod8-74ls161", 1, 8, (3,), "74LS04", "Q3"),
        ("dig-46-offset-mod7-74ls161", 3, 9, (3, 0), "74LS00", "Q3·Q0"),
        ("dig-47-offset-mod4-74ls161", 6, 9, (3, 0), "74LS00", "Q3·Q0"),
    ]
    for cid, start, end, bits, gate, expr in offset_defs:
        mod = end - start + 1
        specs.append(_spec(
            cid, f"counter_74ls161_preset{start}to{end}.pdsprj",
            _make_sync_counter("74LS161", bits, preset=start, freq="4Hz", show_bcd=True),
            f"74LS161 预置偏移 {mod} 进制计数器（{start}~{end}）",
            f"考研进阶题型 · 预置初值 {start:04b}₂({start}) 译码 {end:04b}₂({end})", "进阶",
            f"高校数电考研常见变形题：预置端 D 置为 {start}（{start:04b}₂）而非 0，由 {gate} 检测 {end}（{expr}）触发同步置数，实现严格 {start}→{end}→{start} 共 {mod} 个有效状态循环。",
            ["74LS161", gate, "7SEG-BCD-GRN", "CLOCK (4Hz)", "LOGICPROBE ×4"],
            ["74LS161", "预置置数", f"{mod}进制", "考研变形题"],
            f"纯硬件仿真，运行后观察数码管按 {start}→{end}→{start} 循环计数。",
            f"01-预置偏移_{start}到{end}.png",
            {"mode": "series", "steps": [0.0] + [0.25] * (mod + 2), "frame_ms": 270}, 1.0,
        ))

    # 5. 74LS163, 74LS193, 74LS112, 74LS139, 74LS157, 74LS280, 74LS283+1 (8)
    specs += [
        _spec("dig-48-counter-74ls163-mod16", "counter_74ls163_mod16.pdsprj", _make_74ls163_mod16(),
              "74LS163 四位同步二进制模 16 计数器", "同步清零计数器标准演示 · 四色 LED + 二进制探针", "入门",
              "74LS163（与 161 的区别在于同步清零）自由运行 0000~1111 完整 16 进制计数，配备四色 LED 与探针实时读取。",
              ["74LS163", "CLOCK (4Hz)", "LED ×4", "330Ω ×4", "LOGICPROBE ×4"], ["74LS163", "模16计数器", "同步清零", "高校考题"],
              "运行后观察四色 LED 与 Q3~Q0 探针按 0000→1111 循环。", "01-74LS163模16.png",
              {"mode": "series", "steps": [0.0] + [0.25] * 11, "frame_ms": 250}, 0.8),
        _spec("dig-49-counter-74ls163-mod10", "counter_74ls163_mod10.pdsprj",
              _make_sync_counter("74LS163", (3, 0), preset=0, freq="4Hz", show_bcd=True),
              "74LS163 同步置数法十进制 BCD 计数器", "二进制改十进制经典题 · 译码 1001₂(9) 同步归零", "中级",
              "利用 74LS163 与 74LS00 检测 9（Q3·Q0）触发同步置数归零，实现 0~9 稳定 BCD 循环计数。",
              ["74LS163", "74LS00", "7SEG-BCD-GRN", "CLOCK (4Hz)", "LOGICPROBE ×4"], ["74LS163", "十进制", "BCD", "高校考题"],
              "运行后观察 0→9→0 完整十进制循环。", "01-74LS163十进制.png",
              {"mode": "series", "steps": [0.0] + [0.25] * 11, "frame_ms": 250}, 0.8),
        _spec("dig-50-updown-74ls193", "updown_74ls193.pdsprj", _make_74ls193_updown(),
              "74LS193 四位二进制可逆（加/减）计数器", "双时钟二进制加减计数 · SPDT 切换方向", "中级",
              "采用 74LS193 四位二进制可逆计数器与双 4.7kΩ 上拉电阻，拨动 SW1 实时在递增与递减方向间切换。",
              ["74LS193", "SW-SPDT", "CLOCK (3Hz)", "4.7kΩ ×2", "LOGICPROBE ×4"], ["74LS193", "可逆计数器", "二进制", "高校考题"],
              "运行后默认加计数，点击 SW1 切换为减计数。", "01-74LS193可逆.png",
              {"mode": "interactive", "actions": [(None, 0.35, 380), (None, 0.35, 380), ((-2050.0, -750.0), 0.35, 420), (None, 0.35, 380), (None, 0.35, 380)]}, 0.8),
        _spec("dig-51-jk-div4-74ls112", "jk_div4_74ls112.pdsprj", _make_74ls112_div4(),
              "74LS112 双 JK 触发器四分频电路", "下降沿 JK 触发器异步级联 · f/2 与 f/4 输出", "入门",
              "使用 74LS112 负边沿触发 JK 触发器搭建 T' 翻转链，同时观察 CLK、f/2、f/4 三级分频探针。",
              ["74LS112 ×2", "CLOCK (4Hz)", "LOGICPROBE ×3"], ["74LS112", "JK触发器", "分频器", "高校考题"],
              "运行后观察三路探针按 00→01→10→11 递减分频。", "01-74LS112四分频.png",
              {"mode": "series", "steps": [0.0] + [0.18] * 9, "frame_ms": 240}, 0.8),
        _spec("dig-52-decoder-74ls139", "decoder_74ls139.pdsprj", _make_74ls139(),
              "74LS139 二线-四线译码器（含使能端）", "MSI 地址译码基础 · 低电平有效独热输出", "入门",
              "交互控制地址 A/B 与低有效使能端 ~E，直观验证 74LS139 四路输出 ~Y0~Y3 唯一拉低与全高禁止。",
              ["74LS139", "LOGICSTATE ×3", "LOGICPROBE ×4"], ["74LS139", "译码器", "地址译码", "高校考题"],
              "拨动左侧 A、B 与 ~E 开关观察 ~Y0~Y3 变化。", "01-74LS139译码.png",
              {"mode": "interactive", "actions": [(None, 0.2, 850), ((-1500.0, 200.0), 0.25, 850), ((-1500.0, -100.0), 0.25, 850), ((-1500.0, -400.0), 0.25, 850)]}, 0.3),
        _spec("dig-53-mux-74ls157", "mux_74ls157.pdsprj", _make_74ls157(),
              "74LS157 四路二选一数据选择器", "双总线切换经典芯片 · 1010 vs 0101 实时切换", "入门",
              "输入总线 A=1010、B=0101，点击选择开关 A/~B 在两组四位总线间一键切换输出 Y1~Y4。",
              ["74LS157", "LOGICSTATE", "LOGICPROBE ×4"], ["74LS157", "数据选择器", "总线切换", "高校考题"],
              "点击 A/~B 开关在 1010 与 0101 两组总线间切换。", "01-74LS157选择器.png",
              {"mode": "interactive", "actions": [(None, 0.2, 950), ((-1600.0, -500.0), 0.25, 950), ((-1600.0, -500.0), 0.25, 950)]}, 0.3),
        _spec("dig-54-parity-74ls280", "parity_74ls280.pdsprj", _make_74ls280(),
              "74LS280 奇偶校验产生与检测器", "通信差错校验经典器件 · EVEN / ODD 实时翻转", "入门",
              "采用 74LS280 校验器接收四位数据 D0~D3，实时输出 EVEN（偶校验）与 ODD（奇校验）标志。",
              ["74LS280", "LOGICSTATE ×4", "LOGICPROBE ×2"], ["74LS280", "奇偶校验", "差错检测", "高校考题"],
              "拨动左侧 D0~D3 观察 1 的个数变化时 EVEN/ODD 翻转。", "01-74LS280奇偶校验.png",
              {"mode": "interactive", "actions": [(None, 0.2, 850), ((-1800.0, 0.0), 0.25, 850), ((-1800.0, -600.0), 0.25, 850), ((-1800.0, 300.0), 0.25, 850)]}, 0.3),
        _spec("dig-55-inc-74ls283", "inc_74ls283.pdsprj", _make_74ls283_inc(),
              "74LS283 四位二进制加一器（A + 1）", "计组 PC 自增单元原型 · C0=1, B=0000 巧用法", "入门",
              "将 74LS283 的 B 端全接地、进位输入 C0 置高电平，即可零额外门电路实现四位自增器 S = A + 1。",
              ["74LS283", "LOGICSTATE ×4", "LOGICPROBE ×5"], ["74LS283", "加一器", "程序计数器", "高校考题"],
              "拨动左侧 A0~A3，右侧 S3~S0 与 C4 实时显示 A+1。", "01-74LS283加一器.png",
              {"mode": "interactive", "actions": [(None, 0.2, 850), ((-2000.0, 200.0), 0.25, 850), ((-2000.0, -400.0), 0.25, 850), ((-2000.0, 500.0), 0.25, 850)]}, 0.3),
    ]

    # 6. 74151 8-to-1 MUX Exam Combinational Logic Functions (10)
    mux_defs = [
        ("dig-56-mux-odd-parity", (1, 2, 4, 7), "74LS151 实现三变量奇校验（异或链）", "F = A⊕B⊕C = Σm(1,2,4,7)"),
        ("dig-57-mux-even-parity", (0, 3, 5, 6), "74LS151 实现三变量偶校验（同或链）", "F = ~(A⊕B⊕C) = Σm(0,3,5,6)"),
        ("dig-58-mux-prime3", (2, 3, 5, 7), "74LS151 实现三位质数判别器", "F = Σm(2,3,5,7)（2,3,5,7 亮灯）"),
        ("dig-59-mux-div3", (0, 3, 6), "74LS151 实现三位被 3 整除检测器", "F = Σm(0,3,6)（0,3,6 亮灯）"),
        ("dig-60-mux-one-hot", (1, 2, 4), "74LS151 实现恰好一位为 1 检测器", "F = Σm(1,2,4) 独热码检验"),
        ("dig-61-mux-two-hot", (3, 5, 6), "74LS151 实现恰好两位为 1 检测器", "F = Σm(3,5,6) 双高判别"),
        ("dig-62-mux-alarm-gate", (5, 6, 7), "74LS151 实现逻辑函数 A·(B+C)", "F = Σm(5,6,7) 主控门限报警"),
        ("dig-63-mux-range1to5", (1, 2, 3, 4, 5), "74LS151 实现数值范围 1≤N≤5 检测", "F = Σm(1,2,3,4,5) 区间判别"),
        ("dig-64-mux-even-val", (0, 2, 4, 6), "74LS151 实现三位偶数检测器", "F = Σm(0,2,4,6) 末位判偶"),
        ("dig-65-mux-func-0257", (0, 2, 5, 7), "74LS151 实现组合函数 Σm(0,2,5,7)", "经典考研 MSI 真值表直连法"),
    ]
    anim_mux = {
        "mode": "interactive",
        "actions": [
            (None, 0.2, 850),
            ((-1750.0, -900.0), 0.25, 850),
            ((-1750.0, -600.0), 0.25, 850),
            ((-1750.0, -1200.0), 0.25, 850),
            ((-1750.0, -900.0), 0.25, 850),
        ],
    }
    for cid, mterms, title, sub in mux_defs:
        specs.append(_spec(
            cid, f"{cid}.pdsprj", _make_mux151(mterms),
            title, sub, "入门",
            f"高校《数字电子技术》MSI 组合逻辑高频考题：利用 8 选 1 数据选择器 74LS151 将最小项 {mterms} 接 VCC、其余接 GND，无需额外门电路即实现 {sub}。",
            ["74LS151 (74151)", "LOGICSTATE ×3", "LOGICPROBE ×2", "LED-GREEN", "330Ω"],
            ["74LS151", "数据选择器", "组合逻辑", "高校考题"],
            "运行后点击左侧 A、B、C 开关遍历输入组合并观察输出探针 F 与绿灯。",
            f"01-{cid}.png", anim_mux, 0.3,
        ))

    # 7. Arithmetic & Code Converters (5)
    specs += [
        _spec("dig-66-half-adder", "half_adder.pdsprj", _make_half_adder(),
              "经典一位半加器（74LS86 + 74LS08）", "S = A⊕B, C = A·B · 算术逻辑起点", "入门",
              "由一个异或门与一个与门组成标准一位半加器，直观验证两位相加的和数与进位。",
              ["74LS86", "74LS08", "LOGICSTATE ×2", "LOGICPROBE ×2"], ["半加器", "74LS86", "算术电路", "高校考题"],
              "拨动左侧 A、B 开关观察 SUM 与 CARRY。", "01-半加器.png",
              {"mode": "interactive", "actions": [(None, 0.2, 850), ((-1850.0, -400.0), 0.25, 850), ((-1850.0, 400.0), 0.25, 850), ((-1850.0, -400.0), 0.25, 850)]}, 0.3),
        _spec("dig-67-half-subtractor", "half_subtractor.pdsprj", _make_half_subtractor(),
              "经典一位半减器（差值与借位）", "D = A⊕B, Bout = ~A·B · 减法基础单元", "入门",
              "由异或门、非门和与门构建一位半减器，清晰展示 0-1=1（借位 1）等四组真值。",
              ["74LS86", "74LS04", "74LS08", "LOGICSTATE ×2", "LOGICPROBE ×2"], ["半减器", "借位", "算术电路", "高校考题"],
              "拨动左侧 A、B 开关观察 DIFF 与 BORROW。", "01-半减器.png",
              {"mode": "interactive", "actions": [(None, 0.2, 850), ((-2250.0, 400.0), 0.25, 850), ((-2250.0, -400.0), 0.25, 850), ((-2250.0, 400.0), 0.25, 850)]}, 0.3),
        _spec("dig-68-bin-to-gray3", "bin_to_gray_3bit.pdsprj", _make_bin_to_gray3(),
              "三位二进制转格雷码电路（Binary → Gray）", "高频面试/考研码制转换 · G2=B2, G1=B2⊕B1, G0=B1⊕B0", "入门",
              "两只 74LS86 异或门实现自然二进制码到循环格雷码的无延迟组合转换，消除跨时钟域多 bit 翻转毛刺。",
              ["74LS86 ×2", "LOGICSTATE ×3", "LOGICPROBE ×3"], ["格雷码", "码制转换", "74LS86", "IC面试题"],
              "拨动左侧 B2/B1/B0 开关，右侧实时输出对应格雷码 G2/G1/G0。", "01-二进制转格雷码.png",
              {"mode": "interactive", "actions": [(None, 0.2, 850), ((-1850.0, -600.0), 0.25, 850), ((-1850.0, 0.0), 0.25, 850), ((-1850.0, 600.0), 0.25, 850)]}, 0.3),
        _spec("dig-69-gray-to-bin3", "gray_to_bin_3bit.pdsprj", _make_gray_to_bin3(),
              "三位格雷码转二进制电路（Gray → Binary）", "高频面试/考研码制转换 · B2=G2, B1=B2⊕G1, B0=B1⊕G0", "入门",
              "级联异或链将格雷码逆变换回自然二进制码，与 Binary→Gray 构成完整编码/译码对。",
              ["74LS86 ×2", "LOGICSTATE ×3", "LOGICPROBE ×3"], ["格雷码", "二进制", "74LS86", "IC面试题"],
              "拨动左侧 G2/G1/G0 开关，右侧实时还原二进制码 B2/B1/B0。", "01-格雷码转二进制.png",
              {"mode": "interactive", "actions": [(None, 0.2, 850), ((-2150.0, -600.0), 0.25, 850), ((-2150.0, 0.0), 0.25, 850), ((-2150.0, 600.0), 0.25, 850)]}, 0.3),
        _spec("dig-70-controlled-inv", "controlled_inverter_3bit.pdsprj", _make_controlled_inv3(),
              "三位可控反相器（异或门补码电路核心）", "ALU 加减法切换核心 · INV=0 直通 / INV=1 按位取反", "入门",
              "三只 74LS86 异或门共用控制信号 INV：INV=0 时原码直通，INV=1 时按位取反输出反码，是补码减法器的核心模块。",
              ["74LS86 ×3", "LOGICSTATE ×4", "LOGICPROBE ×3"], ["可控反相器", "补码", "ALU", "高校考题"],
              "点击底部 INV 开关即可在直通与按位取反间一键切换。", "01-可控反相器.png",
              {"mode": "interactive", "actions": [(None, 0.2, 950), ((-2150.0, -900.0), 0.25, 950), ((-2150.0, -900.0), 0.25, 950)]}, 0.3),
    ]
    return specs


SPECS = _build_specs()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("targets", nargs="*")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--skip-existing", action="store_true")
    args = parser.parse_args(argv)
    master = cr.ensure_master()
    wanted = set(args.targets) if args.targets else None
    for spec in SPECS:
        if wanted and spec["id"] not in wanted:
            continue
        cr.run_spec(spec, master=master, dry_run=args.dry_run, skip_existing=args.skip_existing)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
