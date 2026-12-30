"""Batch Exp-Analog: 34 Classic University Analog, Op-Amp, 555 & RC Circuits (ana-12 .. ana-45).

Expands analog-555 category from 11 -> 45 circuits:
  ana-12..ana-15 (4): LM741 Inverting Amplifiers (Av = -1, -2, -5, -10)
  ana-16..ana-20 (5): LM741 Non-Inverting Amplifiers (Av = +1 Buffer, +2, +3, +5, +11)
  ana-21..ana-25 (5): LM741 Comparators (Vref=1.5V, 2.0V, 2.5V, 4.0V, Inverting Vref=2.5V)
  ana-26..ana-30 (5): LM741 Nonlinear/Math (Non-Inv Hysteresis, 2-in Equal Adder, 3-in Adder, Diff Gain=2, Diff Gain=5)
  ana-31..ana-35 (5): NE555 Astable Oscillators (0.7Hz, 1.0Hz, 2.0Hz, 3.0Hz, 5.0Hz)
  ana-36..ana-39 (4): NE555 Monostable Timers (0.55s, 1.65s, 2.20s, 3.30s)
  ana-40..ana-45 (6): Classic DC/BJT Circuits (Emitter Follower, 3x Voltage Dividers, Balanced/Unbalanced Wheatstone Bridge, Diode OR Gate)
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import circuit_runner as cr
from pds9_automatic_api.project.board import Board


def _vm(board: Board, ref: str, val: str, at: tuple[float, float]) -> None:
    board.part("$IDC VOLTMETER", ref, val, at=at, library="SYSDVC")
    m = board.tip(ref, "-")
    board.link_to(ref, "-", board.ground((m[0], m[1] - 200.0)), points=[m, (m[0], m[1] - 200.0)])


def _rails(board: Board, at: tuple[float, float] = (200.0, 0.0), chip: str = "LM741", lib: str = "NATOA") -> None:
    board.part(chip, "U1", chip, at=at, library=lib,
               labels={"COMPONENT ID": (120.0, 260.0), "COMPONENT VALUE": (120.0, -320.0)})
    bx = at[0] - 700.0
    board.part("CELL", "B_VP", "12V", at=(bx, at[1] + 850.0), library="DEVICE",
               labels={"COMPONENT ID": (-200.0, 40.0), "COMPONENT VALUE": (-200.0, -80.0)})
    board.part("CELL", "B_VM", "12V", at=(bx, at[1] - 850.0), library="DEVICE",
               labels={"COMPONENT ID": (-200.0, 40.0), "COMPONENT VALUE": (-200.0, -80.0)})
    vp, vm = board.tip("U1", "V+"), board.tip("U1", "V-")
    board.link(("B_VP", "+"), ("U1", "V+"), points=[board.tip("B_VP", "+"), (vp[0], board.tip("B_VP", "+")[1]), vp])
    bm = board.tip("B_VP", "-")
    board.link_to("B_VP", "-", board.ground((bm[0], bm[1] - 150.0)), points=[bm, (bm[0], bm[1] - 150.0)])
    bp = board.tip("B_VM", "+")
    board.link_to("B_VM", "+", board.ground((bp[0], bp[1] + 150.0)), points=[bp, (bp[0], bp[1] + 150.0)])
    board.link(("B_VM", "-"), ("U1", "V-"), points=[board.tip("B_VM", "-"), (vm[0], board.tip("B_VM", "-")[1]), vm])


def _make_inv_amp(rin: str, rf: str, v1: str, v2: str):
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        _rails(board, (200.0, 0.0))
        pip = board.tip("U1", "+IP")
        board.link_to("U1", "+IP", board.ground((pip[0] - 200.0, pip[1] + 150.0)),
                      points=[pip, (pip[0] - 200.0, pip[1]), (pip[0] - 200.0, pip[1] + 150.0)])
        board.part("CELL", "B1", v1, at=(-2850.0, 300.0), library="DEVICE",
                   labels={"COMPONENT ID": (-200.0, 40.0), "COMPONENT VALUE": (-200.0, -80.0)})
        board.part("CELL", "B2", v2, at=(-2850.0, -400.0), library="DEVICE",
                   labels={"COMPONENT ID": (-200.0, 40.0), "COMPONENT VALUE": (-200.0, -80.0)})
        for bref in ("B1", "B2"):
            bm = board.tip(bref, "-")
            board.link_to(bref, "-", board.ground((bm[0], bm[1] - 160.0)), points=[bm, (bm[0], bm[1] - 160.0)])
        board.part("SW-SPDT", "SW1", f"{v1}/{v2}", at=(-2050.0, -100.0), rotation=180.0, library="ACTIVE",
                   labels={"COMPONENT ID": (-80.0, 220.0), "COMPONENT VALUE": (-100.0, -240.0)})
        nc, no = board.tip("SW1", "NC"), board.tip("SW1", "NO")
        tp_pin, bp_pin = ("NC", "NO") if nc[1] > no[1] else ("NO", "NC")
        board.link(("B1", "+"), ("SW1", tp_pin), points=[board.tip("B1", "+"), (-2850.0, board.tip("SW1", tp_pin)[1]), board.tip("SW1", tp_pin)])
        board.link(("B2", "+"), ("SW1", bp_pin), points=[board.tip("B2", "+"), (-2850.0, board.tip("SW1", bp_pin)[1]), board.tip("SW1", bp_pin)])
        board.part("RESISTOR", "R1", rin, at=(-1150.0, -100.0), library="ASIMMDLS",
                   labels={"COMPONENT ID": (-40.0, 120.0), "COMPONENT VALUE": (-40.0, -120.0)})
        board.part("RESISTOR", "R2", rf, at=(200.0, -1400.0), library="ASIMMDLS",
                   labels={"COMPONENT ID": (-40.0, 120.0), "COMPONENT VALUE": (-40.0, -120.0)})
        board.part("RESISTOR", "R3", "10k", at=(1500.0, -550.0), rotation=270.0, library="ASIMMDLS",
                   labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (120.0, -80.0)})
        r3_2 = board.tip("R3", "2")
        board.link_to("R3", "2", board.ground((r3_2[0], r3_2[1] - 200.0)), points=[r3_2, (r3_2[0], r3_2[1] - 200.0)])
        _vm(board, "VM1", "VIN", (-1650.0, -650.0))
        _vm(board, "VM2", "VOUT", (2150.0, -550.0))
        board.node((-1650.0, -100.0), [[board.tip("SW1", "COM"), (-1650.0, -100.0)], [board.tip("R1", "1"), (-1650.0, -100.0)],
                                       [board.tip("VM1", "+"), (-1650.0, -100.0)]], [("SW1", "COM"), ("R1", "1"), ("VM1", "+")])
        board.node((-650.0, -100.0), [[board.tip("R1", "2"), (-650.0, -100.0)], [board.tip("U1", "-IP"), (-650.0, -100.0)],
                                      [board.tip("R2", "1"), (-650.0, -1400.0), (-650.0, -100.0)]], [("R1", "2"), ("U1", "-IP"), ("R2", "1")])
        board.node((1500.0, 0.0), [[board.tip("U1", "OP"), (1500.0, 0.0)], [board.tip("R2", "2"), (1100.0, -1400.0), (1100.0, 0.0), (1500.0, 0.0)],
                                   [board.tip("R3", "1"), (1500.0, 0.0)], [board.tip("VM2", "+"), (2150.0, 0.0), (1500.0, 0.0)]],
                   [("U1", "OP"), ("R2", "2"), ("R3", "1"), ("VM2", "+")])
        board.sync(); board.save(container); return project
    return builder


def _make_noninv_amp(r1: str | None, rf: str | None, v1: str, v2: str):
    """r1=None & rf=None -> Voltage Follower (Av=+1)."""
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        _rails(board, (200.0, 0.0))
        board.part("CELL", "B1", v1, at=(-2550.0, 450.0), library="DEVICE",
                   labels={"COMPONENT ID": (-200.0, 40.0), "COMPONENT VALUE": (-200.0, -80.0)})
        board.part("CELL", "B2", v2, at=(-2550.0, -250.0), library="DEVICE",
                   labels={"COMPONENT ID": (-200.0, 40.0), "COMPONENT VALUE": (-200.0, -80.0)})
        for bref in ("B1", "B2"):
            bm = board.tip(bref, "-")
            board.link_to(bref, "-", board.ground((bm[0], bm[1] - 180.0)), points=[bm, (bm[0], bm[1] - 180.0)])
        board.part("SW-SPDT", "SW1", f"{v1}/{v2}", at=(-1800.0, 100.0), rotation=180.0, library="ACTIVE",
                   labels={"COMPONENT ID": (-80.0, 220.0), "COMPONENT VALUE": (-100.0, -240.0)})
        nc, no = board.tip("SW1", "NC"), board.tip("SW1", "NO")
        tp_pin, bp_pin = ("NC", "NO") if nc[1] > no[1] else ("NO", "NC")
        board.link(("B1", "+"), ("SW1", tp_pin), points=[board.tip("B1", "+"), (-2550.0, board.tip("SW1", tp_pin)[1]), board.tip("SW1", tp_pin)])
        board.link(("B2", "+"), ("SW1", bp_pin), points=[board.tip("B2", "+"), (-2550.0, board.tip("SW1", bp_pin)[1]), board.tip("SW1", bp_pin)])
        board.part("RESISTOR", "R3", "10k", at=(1500.0, -550.0), rotation=270.0, library="ASIMMDLS",
                   labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (120.0, -80.0)})
        r3_2 = board.tip("R3", "2")
        board.link_to("R3", "2", board.ground((r3_2[0], r3_2[1] - 200.0)), points=[r3_2, (r3_2[0], r3_2[1] - 200.0)])
        _vm(board, "VM1", "VIN", (-1450.0, -350.0))
        _vm(board, "VM2", "VOUT", (2150.0, -550.0))
        board.node((-1450.0, 100.0), [[board.tip("SW1", "COM"), (-1450.0, 100.0)], [board.tip("U1", "+IP"), (-1450.0, 100.0)],
                                      [board.tip("VM1", "+"), (-1450.0, 100.0)]], [("SW1", "COM"), ("U1", "+IP"), ("VM1", "+")])
        if r1 is None or rf is None:
            board.node((1500.0, 0.0), [[board.tip("U1", "OP"), (1500.0, 0.0)],
                                      [board.tip("U1", "-IP"), (-650.0, -100.0), (-650.0, -1400.0), (1100.0, -1400.0), (1100.0, 0.0), (1500.0, 0.0)],
                                      [board.tip("R3", "1"), (1500.0, 0.0)], [board.tip("VM2", "+"), (2150.0, 0.0), (1500.0, 0.0)]],
                       [("U1", "OP"), ("U1", "-IP"), ("R3", "1"), ("VM2", "+")])
        else:
            board.part("RESISTOR", "R1", r1, at=(-950.0, -850.0), rotation=270.0, library="ASIMMDLS",
                       labels={"COMPONENT ID": (110.0, 40.0), "COMPONENT VALUE": (110.0, -80.0)})
            r1_2 = board.tip("R1", "2")
            board.link_to("R1", "2", board.ground((r1_2[0], r1_2[1] - 200.0)), points=[r1_2, (r1_2[0], r1_2[1] - 200.0)])
            board.part("RESISTOR", "R2", rf, at=(200.0, -1400.0), library="ASIMMDLS",
                       labels={"COMPONENT ID": (-40.0, 120.0), "COMPONENT VALUE": (-40.0, -120.0)})
            board.node((-650.0, -100.0), [[board.tip("U1", "-IP"), (-650.0, -100.0)], [board.tip("R1", "1"), (-950.0, -100.0), (-650.0, -100.0)],
                                          [board.tip("R2", "1"), (-650.0, -1400.0), (-650.0, -100.0)]], [("U1", "-IP"), ("R1", "1"), ("R2", "1")])
            board.node((1500.0, 0.0), [[board.tip("U1", "OP"), (1500.0, 0.0)], [board.tip("R2", "2"), (1100.0, -1400.0), (1100.0, 0.0), (1500.0, 0.0)],
                                       [board.tip("R3", "1"), (1500.0, 0.0)], [board.tip("VM2", "+"), (2150.0, 0.0), (1500.0, 0.0)]],
                       [("U1", "OP"), ("R2", "2"), ("R3", "1"), ("VM2", "+")])
        board.sync(); board.save(container); return project
    return builder


def _make_comparator(vref: str, v_hi: str, v_lo: str, inverting: bool = False, led: str = "LED-RED"):
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        _rails(board, (200.0, 0.0))
        board.part("CELL", "B1", v_hi, at=(-2450.0, 500.0), library="DEVICE",
                   labels={"COMPONENT ID": (-200.0, 40.0), "COMPONENT VALUE": (-200.0, -80.0)})
        board.part("CELL", "B2", v_lo, at=(-2450.0, -50.0), library="DEVICE",
                   labels={"COMPONENT ID": (-200.0, 40.0), "COMPONENT VALUE": (-200.0, -80.0)})
        board.part("CELL", "B3", vref, at=(-1200.0, -600.0), library="DEVICE",
                   labels={"COMPONENT ID": (-200.0, 40.0), "COMPONENT VALUE": (-200.0, -80.0)})
        for bref in ("B1", "B2", "B3"):
            bm = board.tip(bref, "-")
            board.link_to(bref, "-", board.ground((bm[0], bm[1] - 180.0)), points=[bm, (bm[0], bm[1] - 180.0)])
        board.part("SW-SPDT", "SW1", "VIN", at=(-1650.0, 200.0), rotation=180.0, library="ACTIVE",
                   labels={"COMPONENT ID": (-60.0, 220.0), "COMPONENT VALUE": (-60.0, -240.0)})
        nc, no = board.tip("SW1", "NC"), board.tip("SW1", "NO")
        tp_pin, bp_pin = ("NC", "NO") if nc[1] > no[1] else ("NO", "NC")
        board.link(("B1", "+"), ("SW1", tp_pin), points=[board.tip("B1", "+"), (-2450.0, board.tip("SW1", tp_pin)[1]), board.tip("SW1", tp_pin)])
        board.link(("B2", "+"), ("SW1", bp_pin), points=[board.tip("B2", "+"), (-2450.0, board.tip("SW1", bp_pin)[1]), board.tip("SW1", bp_pin)])
        vin_pin = "-IP" if inverting else "+IP"
        ref_pin = "+IP" if inverting else "-IP"
        rp = board.tip("U1", ref_pin)
        board.link(("B3", "+"), ("U1", ref_pin), points=[board.tip("B3", "+"), (-1200.0, rp[1]), rp])
        _vm(board, "VM1", "VIN", (-1150.0, 650.0))
        _vm(board, "VM2", "VOUT", (1500.0, -550.0))
        board.part("RESISTOR", "R1", "1k", at=(2050.0, 0.0), library="ASIMMDLS",
                   labels={"COMPONENT ID": (-40.0, 120.0), "COMPONENT VALUE": (-40.0, -120.0)})
        board.part(led, "D1", "OUT", at=(2650.0, -400.0), rotation=180.0, library="ACTIVE", labels={"COMPONENT ID": (150.0, 40.0)})
        board.link(("R1", "2"), ("D1", "A"), points=[board.tip("R1", "2"), (board.tip("D1", "A")[0], board.tip("R1", "2")[1]), board.tip("D1", "A")])
        dk = board.tip("D1", "K")
        board.link_to("D1", "K", board.ground((dk[0], dk[1] - 200.0)), points=[dk, (dk[0], dk[1] - 200.0)])
        in_pt = (-1150.0, board.tip("U1", vin_pin)[1])
        board.node(in_pt, [[board.tip("SW1", "COM"), (-1150.0, 200.0), in_pt], [board.tip("U1", vin_pin), in_pt],
                           [board.tip("VM1", "+"), (-1150.0, 950.0), (-900.0, 950.0), (-900.0, in_pt[1]), in_pt]],
                   [("SW1", "COM"), ("U1", vin_pin), ("VM1", "+")])
        board.node((1500.0, 0.0), [[board.tip("U1", "OP"), (1500.0, 0.0)], [board.tip("VM2", "+"), (1500.0, 0.0)],
                                   [board.tip("R1", "1"), (1500.0, 0.0)]], [("U1", "OP"), ("VM2", "+"), ("R1", "1")])
        board.sync(); board.save(container); return project
    return builder


def _make_noninv_hysteresis():
    """Non-inverting Schmitt trigger (LM741 positive feedback R1=10k, R2=20k)."""
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        _rails(board, (200.0, 0.0))
        ip = board.tip("U1", "-IP")
        board.link_to("U1", "-IP", board.ground((ip[0] - 200.0, ip[1] - 200.0)),
                      points=[ip, (ip[0] - 200.0, ip[1]), (ip[0] - 200.0, ip[1] - 200.0)])
        board.part("CELL", "B1", "6V", at=(-2850.0, 400.0), library="DEVICE",
                   labels={"COMPONENT ID": (-200.0, 40.0), "COMPONENT VALUE": (-200.0, -80.0)})
        board.part("CELL", "B2", "6V", at=(-2850.0, -450.0), library="DEVICE",
                   labels={"COMPONENT ID": (-200.0, 40.0), "COMPONENT VALUE": (-200.0, -80.0)})
        bm = board.tip("B1", "-")
        board.link_to("B1", "-", board.ground((bm[0], bm[1] - 150.0)), points=[bm, (bm[0], bm[1] - 150.0)])
        bp = board.tip("B2", "+")
        board.link_to("B2", "+", board.ground((bp[0], bp[1] + 150.0)), points=[bp, (bp[0], bp[1] + 150.0)])
        board.part("SW-SPDT", "SW1", "+6V/-6V", at=(-2050.0, 100.0), rotation=180.0, library="ACTIVE",
                   labels={"COMPONENT ID": (-80.0, 220.0), "COMPONENT VALUE": (-140.0, -240.0)})
        nc, no = board.tip("SW1", "NC"), board.tip("SW1", "NO")
        tp_pin, bp_pin = ("NC", "NO") if nc[1] > no[1] else ("NO", "NC")
        board.link(("B1", "+"), ("SW1", tp_pin), points=[board.tip("B1", "+"), (-2850.0, board.tip("SW1", tp_pin)[1]), board.tip("SW1", tp_pin)])
        board.link(("B2", "-"), ("SW1", bp_pin), points=[board.tip("B2", "-"), (-2850.0, -850.0), (-2500.0, -850.0), (-2500.0, board.tip("SW1", bp_pin)[1]), board.tip("SW1", bp_pin)])
        board.part("RESISTOR", "R1", "10k", at=(-1200.0, 100.0), library="ASIMMDLS",
                   labels={"COMPONENT ID": (-40.0, 120.0), "COMPONENT VALUE": (-40.0, -120.0)})
        board.part("RESISTOR", "R2", "20k", at=(200.0, 1400.0), library="ASIMMDLS",
                   labels={"COMPONENT ID": (-40.0, 120.0), "COMPONENT VALUE": (-40.0, -120.0)})
        _vm(board, "VM1", "VIN", (-1650.0, -600.0))
        _vm(board, "VM2", "VOUT", (1500.0, -550.0))
        board.part("RESISTOR", "R3", "1k", at=(2050.0, 0.0), library="ASIMMDLS",
                   labels={"COMPONENT ID": (-40.0, 120.0), "COMPONENT VALUE": (-40.0, -120.0)})
        board.part("LED-GREEN", "D1", "HIGH", at=(2650.0, -400.0), rotation=180.0, library="ACTIVE", labels={"COMPONENT ID": (150.0, 40.0)})
        board.link(("R3", "2"), ("D1", "A"), points=[board.tip("R3", "2"), (board.tip("D1", "A")[0], board.tip("R3", "2")[1]), board.tip("D1", "A")])
        dk = board.tip("D1", "K")
        board.link_to("D1", "K", board.ground((dk[0], dk[1] - 200.0)), points=[dk, (dk[0], dk[1] - 200.0)])
        board.node((-650.0, 100.0), [[board.tip("R1", "2"), (-650.0, 100.0)], [board.tip("U1", "+IP"), (-650.0, 100.0)],
                                     [board.tip("R2", "1"), (-650.0, 1400.0), (-650.0, 100.0)]], [("R1", "2"), ("U1", "+IP"), ("R2", "1")])
        board.node((1500.0, 0.0), [[board.tip("U1", "OP"), (1500.0, 0.0)], [board.tip("R2", "2"), (1500.0, 1400.0), (1500.0, 0.0)],
                                   [board.tip("VM2", "+"), (1500.0, 0.0)], [board.tip("R3", "1"), (1500.0, 0.0)]],
                   [("U1", "OP"), ("R2", "2"), ("VM2", "+"), ("R3", "1")])
        board.node((-1650.0, 100.0), [[board.tip("SW1", "COM"), (-1650.0, 100.0)], [board.tip("VM1", "+"), (-1650.0, 100.0)],
                                      [board.tip("R1", "1"), (-1650.0, 100.0)]], [("SW1", "COM"), ("VM1", "+"), ("R1", "1")])
        board.sync(); board.save(container); return project
    return builder


def _make_adder(r1: str, r2: str, rf: str, v1a: str, v1b: str, v2: str):
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        _rails(board, (300.0, 0.0))
        pip = board.tip("U1", "+IP")
        board.link_to("U1", "+IP", board.ground((pip[0] - 200.0, pip[1] + 150.0)),
                      points=[pip, (pip[0] - 200.0, pip[1]), (pip[0] - 200.0, pip[1] + 150.0)])
        board.part("CELL", "B1", v1a, at=(-2850.0, 500.0), library="DEVICE",
                   labels={"COMPONENT ID": (-200.0, 40.0), "COMPONENT VALUE": (-200.0, -80.0)})
        board.part("CELL", "B2", v1b, at=(-2850.0, -50.0), library="DEVICE",
                   labels={"COMPONENT ID": (-200.0, 40.0), "COMPONENT VALUE": (-200.0, -80.0)})
        board.part("CELL", "B3", v2, at=(-2300.0, -700.0), library="DEVICE",
                   labels={"COMPONENT ID": (-200.0, 40.0), "COMPONENT VALUE": (-200.0, -80.0)})
        for bref in ("B1", "B2", "B3"):
            bm = board.tip(bref, "-")
            board.link_to(bref, "-", board.ground((bm[0], bm[1] - 160.0)), points=[bm, (bm[0], bm[1] - 160.0)])
        board.part("SW-SPDT", "SW1", "V1", at=(-2050.0, 200.0), rotation=180.0, library="ACTIVE",
                   labels={"COMPONENT ID": (-60.0, 220.0), "COMPONENT VALUE": (-60.0, -240.0)})
        nc, no = board.tip("SW1", "NC"), board.tip("SW1", "NO")
        tp_pin, bp_pin = ("NC", "NO") if nc[1] > no[1] else ("NO", "NC")
        board.link(("B1", "+"), ("SW1", tp_pin), points=[board.tip("B1", "+"), (-2850.0, board.tip("SW1", tp_pin)[1]), board.tip("SW1", tp_pin)])
        board.link(("B2", "+"), ("SW1", bp_pin), points=[board.tip("B2", "+"), (-2850.0, board.tip("SW1", bp_pin)[1]), board.tip("SW1", bp_pin)])
        board.part("RESISTOR", "R1", r1, at=(-1250.0, 200.0), library="ASIMMDLS",
                   labels={"COMPONENT ID": (-40.0, 120.0), "COMPONENT VALUE": (-40.0, -120.0)})
        board.part("RESISTOR", "R2", r2, at=(-1250.0, -450.0), library="ASIMMDLS",
                   labels={"COMPONENT ID": (-40.0, 120.0), "COMPONENT VALUE": (-40.0, -120.0)})
        board.part("RESISTOR", "R3", rf, at=(300.0, -1400.0), library="ASIMMDLS",
                   labels={"COMPONENT ID": (-40.0, 120.0), "COMPONENT VALUE": (-40.0, -120.0)})
        board.part("RESISTOR", "R4", "10k", at=(1600.0, -550.0), rotation=270.0, library="ASIMMDLS",
                   labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (120.0, -80.0)})
        r4_2 = board.tip("R4", "2")
        board.link_to("R4", "2", board.ground((r4_2[0], r4_2[1] - 200.0)), points=[r4_2, (r4_2[0], r4_2[1] - 200.0)])
        board.link(("SW1", "COM"), ("R1", "1"))
        board.link(("B3", "+"), ("R2", "1"), points=[board.tip("B3", "+"), (-2300.0, board.tip("R2", "1")[1]), board.tip("R2", "1")])
        _vm(board, "VM1", "VOUT", (2250.0, -550.0))
        board.node((-700.0, -100.0), [[board.tip("R1", "2"), (-700.0, 200.0), (-700.0, -100.0)],
                                      [board.tip("R2", "2"), (-700.0, -450.0), (-700.0, -100.0)],
                                      [board.tip("U1", "-IP"), (-700.0, -100.0)],
                                      [board.tip("R3", "1"), (-700.0, -1400.0), (-700.0, -100.0)]],
                   [("R1", "2"), ("R2", "2"), ("U1", "-IP"), ("R3", "1")])
        board.node((1600.0, 0.0), [[board.tip("U1", "OP"), (1600.0, 0.0)], [board.tip("R3", "2"), (1200.0, -1400.0), (1200.0, 0.0), (1600.0, 0.0)],
                                   [board.tip("R4", "1"), (1600.0, 0.0)], [board.tip("VM1", "+"), (2250.0, 0.0), (1600.0, 0.0)]],
                   [("U1", "OP"), ("R3", "2"), ("R4", "1"), ("VM1", "+")])
        board.sync(); board.save(container); return project
    return builder


def _make_subtractor(r_in: str, r_fb: str, v1: str, v2a: str, v2b: str):
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        _rails(board, (300.0, 0.0))
        board.part("CELL", "B1", v1, at=(-2350.0, -300.0), library="DEVICE",
                   labels={"COMPONENT ID": (-200.0, 40.0), "COMPONENT VALUE": (-200.0, -80.0)})
        board.part("CELL", "B2", v2a, at=(-2850.0, 550.0), library="DEVICE",
                   labels={"COMPONENT ID": (-200.0, 40.0), "COMPONENT VALUE": (-200.0, -80.0)})
        board.part("CELL", "B3", v2b, at=(-2850.0, 50.0), library="DEVICE",
                   labels={"COMPONENT ID": (-200.0, 40.0), "COMPONENT VALUE": (-200.0, -80.0)})
        for bref in ("B1", "B2", "B3"):
            bm = board.tip(bref, "-")
            board.link_to(bref, "-", board.ground((bm[0], bm[1] - 160.0)), points=[bm, (bm[0], bm[1] - 160.0)])
        board.part("SW-SPDT", "SW1", "V2", at=(-2050.0, 300.0), rotation=180.0, library="ACTIVE",
                   labels={"COMPONENT ID": (-60.0, 220.0), "COMPONENT VALUE": (-60.0, -240.0)})
        nc, no = board.tip("SW1", "NC"), board.tip("SW1", "NO")
        tp_pin, bp_pin = ("NC", "NO") if nc[1] > no[1] else ("NO", "NC")
        board.link(("B2", "+"), ("SW1", tp_pin), points=[board.tip("B2", "+"), (-2850.0, board.tip("SW1", tp_pin)[1]), board.tip("SW1", tp_pin)])
        board.link(("B3", "+"), ("SW1", bp_pin), points=[board.tip("B3", "+"), (-2850.0, board.tip("SW1", bp_pin)[1]), board.tip("SW1", bp_pin)])
        board.part("RESISTOR", "R1", r_in, at=(-1250.0, -100.0), library="ASIMMDLS",
                   labels={"COMPONENT ID": (-40.0, 120.0), "COMPONENT VALUE": (-40.0, -120.0)})
        board.part("RESISTOR", "R2", r_in, at=(-1250.0, 300.0), library="ASIMMDLS",
                   labels={"COMPONENT ID": (-40.0, 120.0), "COMPONENT VALUE": (-40.0, -120.0)})
        board.part("RESISTOR", "R3", r_fb, at=(-700.0, 750.0), rotation=270.0, library="ASIMMDLS",
                   labels={"COMPONENT ID": (-220.0, 40.0), "COMPONENT VALUE": (-220.0, -80.0)})
        r3_1 = board.tip("R3", "1")
        board.link_to("R3", "1", board.ground((r3_1[0], r3_1[1] + 150.0)), points=[r3_1, (r3_1[0], r3_1[1] + 150.0)])
        board.part("RESISTOR", "R4", r_fb, at=(300.0, -1400.0), library="ASIMMDLS",
                   labels={"COMPONENT ID": (-40.0, 120.0), "COMPONENT VALUE": (-40.0, -120.0)})
        board.link(("B1", "+"), ("R1", "1"), points=[board.tip("B1", "+"), (-2350.0, board.tip("R1", "1")[1]), board.tip("R1", "1")])
        board.link(("SW1", "COM"), ("R2", "1"))
        _vm(board, "VM1", "VOUT", (2000.0, -550.0))
        board.node((-700.0, 300.0), [[board.tip("R2", "2"), (-700.0, 300.0)], [board.tip("R3", "2"), (-700.0, 300.0)],
                                     [board.tip("U1", "+IP"), (-700.0, 100.0), (-700.0, 300.0)]], [("R2", "2"), ("R3", "2"), ("U1", "+IP")])
        board.node((-600.0, -100.0), [[board.tip("R1", "2"), (-600.0, -100.0)], [board.tip("U1", "-IP"), (-600.0, -100.0)],
                                      [board.tip("R4", "1"), (-600.0, -1400.0), (-600.0, -100.0)]], [("R1", "2"), ("U1", "-IP"), ("R4", "1")])
        board.node((1450.0, 0.0), [[board.tip("U1", "OP"), (1450.0, 0.0)], [board.tip("R4", "2"), (1450.0, -1400.0), (1450.0, 0.0)],
                                   [board.tip("VM1", "+"), (2000.0, 0.0), (1450.0, 0.0)]], [("U1", "OP"), ("R4", "2"), ("VM1", "+")])
        board.sync(); board.save(container); return project
    return builder


def _make_555_astable(r1: str, r2: str, c1: str):
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        board.part("NE555", "U1", "NE555", at=(0.0, 0.0), library="ANALOG",
                   labels={"COMPONENT ID": (-120.0, 560.0), "COMPONENT VALUE": (-150.0, -640.0)})
        vcc, r_t, gnd, cv = board.tip("U1", "VCC"), board.tip("U1", "R"), board.tip("U1", "GND"), board.tip("U1", "CV")
        board.link_to("U1", "VCC", board.power((vcc[0], vcc[1] + 250.0), "VCC"), points=[vcc, (vcc[0], vcc[1] + 250.0)])
        board.link_to("U1", "R", board.power((r_t[0] - 200.0, r_t[1] + 250.0), "VCC"), points=[r_t, (r_t[0] - 200.0, r_t[1]), (r_t[0] - 200.0, r_t[1] + 250.0)])
        board.link_to("U1", "GND", board.ground((gnd[0], gnd[1] - 250.0)), points=[gnd, (gnd[0], gnd[1] - 250.0)])
        board.part("CAPACITOR", "C1", "10nF", at=(-1000.0, -300.0), library="ACTIVE",
                   labels={"COMPONENT ID": (-220.0, 40.0), "COMPONENT VALUE": (-220.0, -80.0)})
        board.link(("U1", "CV"), ("C1", "1"), points=[cv, (board.tip("C1", "1")[0], cv[1]), board.tip("C1", "1")])
        c1_2 = board.tip("C1", "2")
        board.link_to("C1", "2", board.ground((c1_2[0], c1_2[1] - 250.0)), points=[c1_2, (c1_2[0], c1_2[1] - 250.0)])
        board.part("RESISTOR", "R1", r1, at=(1000.0, 650.0), rotation=270.0, library="ASIMMDLS",
                   labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (120.0, -80.0)})
        board.part("RESISTOR", "R2", r2, at=(1000.0, -100.0), rotation=270.0, library="ASIMMDLS",
                   labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (120.0, -80.0)})
        board.part("CAPACITOR", "C2", c1, at=(1000.0, -800.0), library="ACTIVE",
                   labels={"COMPONENT ID": (130.0, 40.0), "COMPONENT VALUE": (130.0, -80.0)})
        r1_1 = board.tip("R1", "1")
        board.link_to("R1", "1", board.power((r1_1[0], r1_1[1] + 250.0), "VCC"), points=[r1_1, (r1_1[0], r1_1[1] + 250.0)])
        c2_2 = board.tip("C2", "2")
        board.link_to("C2", "2", board.ground((c2_2[0], c2_2[1] - 250.0)), points=[c2_2, (c2_2[0], c2_2[1] - 250.0)])
        board.part("RESISTOR", "R3", "330", at=(2100.0, 950.0), rotation=270.0, library="ASIMMDLS",
                   labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (120.0, -80.0)})
        board.part("LED-RED", "D1", "", at=(2100.0, 450.0), rotation=180.0, library="ACTIVE", labels={"COMPONENT ID": (160.0, 40.0)})
        board.part("LED-GREEN", "D2", "", at=(2100.0, -150.0), rotation=180.0, library="ACTIVE", labels={"COMPONENT ID": (160.0, 40.0)})
        board.part("RESISTOR", "R4", "330", at=(2100.0, -650.0), rotation=270.0, library="ASIMMDLS",
                   labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (120.0, -80.0)})
        board.link_to("R3", "1", board.power((board.tip("R3", "1")[0], board.tip("R3", "1")[1] + 250.0), "VCC"),
                      points=[board.tip("R3", "1"), (board.tip("R3", "1")[0], board.tip("R3", "1")[1] + 250.0)])
        board.link(("R3", "2"), ("D1", "A"))
        board.link(("D2", "K"), ("R4", "1"))
        r4_2 = board.tip("R4", "2")
        board.link_to("R4", "2", board.ground((r4_2[0], r4_2[1] - 250.0)), points=[r4_2, (r4_2[0], r4_2[1] - 250.0)])
        board.node((1000.0, 200.0), [[board.tip("U1", "DC"), (1000.0, 200.0)], [board.tip("R1", "2"), (1000.0, 200.0)],
                                     [board.tip("R2", "1"), (1000.0, 200.0)]], [("U1", "DC"), ("R1", "2"), ("R2", "1")])
        tr = board.tip("U1", "TR")
        board.node((1000.0, -400.0), [[board.tip("U1", "TH"), (1000.0, -400.0)],
                                      [tr, (-700.0, tr[1]), (-700.0, -1050.0), (650.0, -1050.0), (650.0, -400.0), (1000.0, -400.0)],
                                      [board.tip("R2", "2"), (1000.0, -400.0)], [board.tip("C2", "1"), (1000.0, -400.0)]],
                   [("U1", "TH"), ("U1", "TR"), ("R2", "2"), ("C2", "1")])
        q = board.tip("U1", "Q")
        board.node((2100.0, 150.0), [[q, (1650.0, q[1]), (1650.0, 150.0), (2100.0, 150.0)],
                                     [board.tip("D1", "K"), (2100.0, 150.0)], [board.tip("D2", "A"), (2100.0, 150.0)]],
                   [("U1", "Q"), ("D1", "K"), ("D2", "A")])
        board.sync(); board.save(container); return project
    return builder


def _make_555_mono(r2: str, c2: str):
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        board.part("NE555", "U1", "NE555", at=(0.0, 0.0), library="ANALOG",
                   labels={"COMPONENT ID": (-120.0, 560.0), "COMPONENT VALUE": (-150.0, -640.0)})
        vcc, r_t, gnd, cv = board.tip("U1", "VCC"), board.tip("U1", "R"), board.tip("U1", "GND"), board.tip("U1", "CV")
        board.link_to("U1", "VCC", board.power((vcc[0], vcc[1] + 250.0), "VCC"), points=[vcc, (vcc[0], vcc[1] + 250.0)])
        board.link_to("U1", "R", board.power((r_t[0] - 250.0, r_t[1] + 250.0), "VCC"), points=[r_t, (r_t[0] - 250.0, r_t[1]), (r_t[0] - 250.0, r_t[1] + 250.0)])
        board.link_to("U1", "GND", board.ground((gnd[0], gnd[1] - 250.0)), points=[gnd, (gnd[0], gnd[1] - 250.0)])
        board.part("CAPACITOR", "C1", "10nF", at=(-950.0, -200.0), library="ACTIVE",
                   labels={"COMPONENT ID": (-220.0, 40.0), "COMPONENT VALUE": (-220.0, -80.0)})
        board.link(("U1", "CV"), ("C1", "1"), points=[cv, (board.tip("C1", "1")[0], cv[1]), board.tip("C1", "1")])
        c1_2 = board.tip("C1", "2")
        board.link_to("C1", "2", board.ground((c1_2[0], c1_2[1] - 200.0)), points=[c1_2, (c1_2[0], c1_2[1] - 200.0)])
        board.part("RESISTOR", "R1", "10k", at=(-1700.0, 100.0), rotation=270.0, library="ASIMMDLS",
                   labels={"COMPONENT ID": (-220.0, 40.0), "COMPONENT VALUE": (-220.0, -80.0)})
        board.link_to("R1", "1", board.power((board.tip("R1", "1")[0], board.tip("R1", "1")[1] + 250.0), "VCC"),
                      points=[board.tip("R1", "1"), (board.tip("R1", "1")[0], board.tip("R1", "1")[1] + 250.0)])
        board.part("BUTTON", "K1", "TRIG", at=(-1700.0, -750.0), rotation=270.0, library="ACTIVE",
                   labels={"COMPONENT ID": (-260.0, 60.0), "COMPONENT VALUE": (-260.0, -80.0)})
        k1_2 = board.tip("K1", "2")
        board.link_to("K1", "2", board.ground((k1_2[0], k1_2[1] - 200.0)), points=[k1_2, (k1_2[0], k1_2[1] - 200.0)])
        board.part("RESISTOR", "R2", r2, at=(1050.0, 500.0), rotation=270.0, library="ASIMMDLS",
                   labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (120.0, -80.0)})
        board.link_to("R2", "1", board.power((board.tip("R2", "1")[0], board.tip("R2", "1")[1] + 250.0), "VCC"),
                      points=[board.tip("R2", "1"), (board.tip("R2", "1")[0], board.tip("R2", "1")[1] + 250.0)])
        board.part("CAPACITOR", "C2", c2, at=(1050.0, -750.0), library="ACTIVE",
                   labels={"COMPONENT ID": (130.0, 40.0), "COMPONENT VALUE": (130.0, -80.0)})
        c2_2 = board.tip("C2", "2")
        board.link_to("C2", "2", board.ground((c2_2[0], c2_2[1] - 200.0)), points=[c2_2, (c2_2[0], c2_2[1] - 200.0)])
        _vm(board, "VM1", "VOUT", (1850.0, -450.0))
        board.part("RESISTOR", "R3", "330", at=(2450.0, 400.0), library="ASIMMDLS",
                   labels={"COMPONENT ID": (-40.0, 120.0), "COMPONENT VALUE": (-40.0, -120.0)})
        board.part("LED-GREEN", "D1", "OUT", at=(3050.0, 50.0), rotation=180.0, library="ACTIVE", labels={"COMPONENT ID": (160.0, 40.0)})
        board.link(("R3", "2"), ("D1", "A"), points=[board.tip("R3", "2"), (board.tip("D1", "A")[0], board.tip("R3", "2")[1]), board.tip("D1", "A")])
        dk = board.tip("D1", "K")
        board.link_to("D1", "K", board.ground((dk[0], dk[1] - 250.0)), points=[dk, (dk[0], dk[1] - 250.0)])
        k1_1 = board.tip("K1", "1")
        board.node((-1700.0, -400.0), [[board.tip("R1", "2"), (-1700.0, -400.0)],
                                       [k1_1, (k1_1[0], -400.0), (-1700.0, -400.0)] if abs(k1_1[0] + 1700.0) > 1.0 else [k1_1, (-1700.0, -400.0)],
                                       [board.tip("U1", "TR"), (-1700.0, -400.0)]],
                   [("R1", "2"), ("K1", "1"), ("U1", "TR")])
        dc_t, th_t = board.tip("U1", "DC"), board.tip("U1", "TH")
        board.node((1050.0, -100.0), [[board.tip("R2", "2"), (1050.0, -100.0)], [dc_t, (750.0, dc_t[1]), (750.0, -100.0), (1050.0, -100.0)],
                                      [th_t, (750.0, th_t[1]), (750.0, -100.0), (1050.0, -100.0)], [board.tip("C2", "1"), (1050.0, -100.0)]],
                   [("R2", "2"), ("U1", "DC"), ("U1", "TH"), ("C2", "1")])
        board.node((1850.0, 400.0), [[board.tip("U1", "Q"), (1850.0, 400.0)], [board.tip("R3", "1"), (1850.0, 400.0)],
                                     [board.tip("VM1", "+"), (1850.0, 400.0)]], [("U1", "Q"), ("R3", "1"), ("VM1", "+")])
        board.sync(); board.save(container); return project
    return builder


def _make_divider(vin: str, r1: str, r2: str):
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        board.part("CELL", "B1", vin, at=(-1200.0, 0.0), library="DEVICE",
                   labels={"COMPONENT ID": (-200.0, 40.0), "COMPONENT VALUE": (-200.0, -80.0)})
        bm = board.tip("B1", "-")
        board.link_to("B1", "-", board.ground((bm[0], bm[1] - 250.0)), points=[bm, (bm[0], bm[1] - 250.0)])
        board.part("RESISTOR", "R1", r1, at=(0.0, 450.0), rotation=270.0, library="ASIMMDLS",
                   labels={"COMPONENT ID": (-220.0, 40.0), "COMPONENT VALUE": (-220.0, -80.0)})
        board.part("RESISTOR", "R2", r2, at=(0.0, -450.0), rotation=270.0, library="ASIMMDLS",
                   labels={"COMPONENT ID": (-220.0, 40.0), "COMPONENT VALUE": (-220.0, -80.0)})
        board.link(("B1", "+"), ("R1", "1"), points=[board.tip("B1", "+"), (-1200.0, 800.0), (0.0, 800.0), board.tip("R1", "1")])
        r2_2 = board.tip("R2", "2")
        board.link_to("R2", "2", board.ground((r2_2[0], r2_2[1] - 200.0)), points=[r2_2, (r2_2[0], r2_2[1] - 200.0)])
        _vm(board, "VM1", "VOUT", (1050.0, -450.0))
        board.node((0.0, 0.0), [[board.tip("R1", "2"), (0.0, 0.0)], [board.tip("R2", "1"), (0.0, 0.0)],
                                [board.tip("VM1", "+"), (1050.0, 0.0), (0.0, 0.0)]], [("R1", "2"), ("R2", "1"), ("VM1", "+")])
        board.sync(); board.save(container); return project
    return builder


def _make_emitter_follower():
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        board.part("CELL", "B1", "12V", at=(1250.0, 450.0), library="DEVICE",
                   labels={"COMPONENT ID": (150.0, 40.0), "COMPONENT VALUE": (150.0, -80.0)})
        bm = board.tip("B1", "-")
        board.link_to("B1", "-", board.ground((bm[0], bm[1] - 300.0)), points=[bm, (bm[0], bm[1] - 300.0)])
        board.part("CELL", "B2", "5V", at=(-2150.0, -150.0), library="DEVICE",
                   labels={"COMPONENT ID": (-200.0, 40.0), "COMPONENT VALUE": (-200.0, -80.0)})
        board.part("CELL", "B3", "8V", at=(-2150.0, -850.0), library="DEVICE",
                   labels={"COMPONENT ID": (-200.0, 40.0), "COMPONENT VALUE": (-200.0, -80.0)})
        for bref in ("B2", "B3"):
            bm = board.tip(bref, "-")
            board.link_to(bref, "-", board.ground((bm[0], bm[1] - 150.0)), points=[bm, (bm[0], bm[1] - 150.0)])
        board.part("SW-SPDT", "SW1", "5V/8V", at=(-1350.0, -150.0), rotation=180.0, library="ACTIVE",
                   labels={"COMPONENT ID": (-80.0, 220.0), "COMPONENT VALUE": (-100.0, -240.0)})
        nc, no = board.tip("SW1", "NC"), board.tip("SW1", "NO")
        tp_pin, bp_pin = ("NC", "NO") if nc[1] > no[1] else ("NO", "NC")
        board.link(("B2", "+"), ("SW1", tp_pin), points=[board.tip("B2", "+"), (-2150.0, board.tip("SW1", tp_pin)[1]), board.tip("SW1", tp_pin)])
        board.link(("B3", "+"), ("SW1", bp_pin), points=[board.tip("B3", "+"), (-2150.0, board.tip("SW1", bp_pin)[1]), board.tip("SW1", bp_pin)])
        board.part("2N2222", "Q1", "2N2222", at=(0.0, 100.0), labels={"COMPONENT ID": (200.0, 60.0), "COMPONENT VALUE": (200.0, -80.0)})
        board.link(("B1", "+"), ("Q1", "C"), points=[board.tip("B1", "+"), (1250.0, 900.0), (100.0, 900.0), board.tip("Q1", "C")])
        board.part("RESISTOR", "R1", "1k", at=(100.0, -700.0), rotation=270.0, library="ASIMMDLS",
                   labels={"COMPONENT ID": (-220.0, 40.0), "COMPONENT VALUE": (-220.0, -80.0)})
        r1_2 = board.tip("R1", "2")
        board.link_to("R1", "2", board.ground((r1_2[0], r1_2[1] - 200.0)), points=[r1_2, (r1_2[0], r1_2[1] - 200.0)])
        _vm(board, "VM1", "VIN", (-850.0, -500.0))
        _vm(board, "VM2", "VOUT", (800.0, -700.0))
        board.node((-850.0, 100.0), [[board.tip("SW1", "COM"), (-850.0, -150.0), (-850.0, 100.0)],
                                     [board.tip("VM1", "+"), (-850.0, 100.0)], [board.tip("Q1", "B"), (-850.0, 100.0)]],
                   [("SW1", "COM"), ("VM1", "+"), ("Q1", "B")])
        board.node((100.0, -350.0), [[board.tip("Q1", "E"), (100.0, -350.0)], [board.tip("R1", "1"), (100.0, -350.0)],
                                     [board.tip("VM2", "+"), (800.0, -350.0), (100.0, -350.0)]],
                   [("Q1", "E"), ("R1", "1"), ("VM2", "+")])
        board.sync(); board.save(container); return project
    return builder


def _make_wheatstone():
    """Wheatstone Bridge: 10k/10k/10k vs switchable 10k (0.00V balanced) / 20k (unbalanced)."""
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        board.part("CELL", "B1", "10V", at=(-1900.0, 0.0), library="DEVICE",
                   labels={"COMPONENT ID": (-200.0, 40.0), "COMPONENT VALUE": (-200.0, -80.0)})
        bm = board.tip("B1", "-")
        board.link_to("B1", "-", board.ground((bm[0], bm[1] - 350.0)), points=[bm, (bm[0], bm[1] - 350.0)])
        board.part("RESISTOR", "R1", "10k", at=(-700.0, 550.0), rotation=270.0, library="ASIMMDLS",
                   labels={"COMPONENT ID": (-220.0, 40.0), "COMPONENT VALUE": (-220.0, -80.0)})
        board.part("RESISTOR", "R2", "10k", at=(-700.0, -550.0), rotation=270.0, library="ASIMMDLS",
                   labels={"COMPONENT ID": (-220.0, 40.0), "COMPONENT VALUE": (-220.0, -80.0)})
        board.link_to("R2", "2", board.ground((board.tip("R2", "2")[0], board.tip("R2", "2")[1] - 200.0)),
                      points=[board.tip("R2", "2"), (board.tip("R2", "2")[0], board.tip("R2", "2")[1] - 200.0)])
        board.part("RESISTOR", "R3", "10k", at=(700.0, 550.0), rotation=270.0, library="ASIMMDLS",
                   labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (120.0, -80.0)})
        board.part("SW-SPDT", "SW1", "BAL/UNBAL", at=(700.0, -400.0), rotation=270.0, library="ACTIVE",
                   labels={"COMPONENT ID": (220.0, 60.0), "COMPONENT VALUE": (220.0, -60.0)})
        board.part("RESISTOR", "R4", "10k", at=(500.0, -1050.0), rotation=270.0, library="ASIMMDLS",
                   labels={"COMPONENT ID": (-220.0, 40.0), "COMPONENT VALUE": (-220.0, -80.0)})
        board.part("RESISTOR", "R5", "20k", at=(1050.0, -1050.0), rotation=270.0, library="ASIMMDLS",
                   labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (120.0, -80.0)})
        board.link_to("R4", "2", board.ground((board.tip("R4", "2")[0], board.tip("R4", "2")[1] - 160.0)),
                      points=[board.tip("R4", "2"), (board.tip("R4", "2")[0], board.tip("R4", "2")[1] - 160.0)])
        board.link_to("R5", "2", board.ground((board.tip("R5", "2")[0], board.tip("R5", "2")[1] - 160.0)),
                      points=[board.tip("R5", "2"), (board.tip("R5", "2")[0], board.tip("R5", "2")[1] - 160.0)])
        board.link(("SW1", "NC"), ("R4", "1"), points=[board.tip("SW1", "NC"), (500.0, board.tip("SW1", "NC")[1]), board.tip("R4", "1")])
        board.link(("SW1", "NO"), ("R5", "1"), points=[board.tip("SW1", "NO"), (1050.0, board.tip("SW1", "NO")[1]), board.tip("R5", "1")])
        _vm(board, "VM_A", "VA", (-1250.0, -450.0))
        _vm(board, "VM_B", "VB", (1600.0, -350.0))
        board.node((-700.0, 1000.0), [[board.tip("B1", "+"), (-1900.0, 1000.0), (-700.0, 1000.0)],
                                      [board.tip("R1", "1"), (-700.0, 1000.0)], [board.tip("R3", "1"), (700.0, 1000.0), (-700.0, 1000.0)]],
                   [("B1", "+"), ("R1", "1"), ("R3", "1")])
        board.node((-700.0, 0.0), [[board.tip("R1", "2"), (-700.0, 0.0)], [board.tip("R2", "1"), (-700.0, 0.0)],
                                   [board.tip("VM_A", "+"), (-1250.0, 0.0), (-700.0, 0.0)]], [("R1", "2"), ("R2", "1"), ("VM_A", "+")])
        board.node((700.0, 0.0), [[board.tip("R3", "2"), (700.0, 0.0)], [board.tip("SW1", "COM"), (700.0, 0.0)],
                                  [board.tip("VM_B", "+"), (1600.0, 0.0), (700.0, 0.0)]], [("R3", "2"), ("SW1", "COM"), ("VM_B", "+")])
        board.sync(); board.save(container); return project
    return builder


def _make_diode_or():
    """Diode OR Logic Gate (2x 1N4148 + 10k pull-down)."""
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        dev = board.device("LOGICSTATE", library="ACTIVE")
        board.part("LOGICSTATE", "SW_A", "A", at=(-1800.0, 350.0), library="ACTIVE",
                   properties=cr.set_prop(dev.properties, "STATE", "1"),
                   labels={"COMPONENT ID": (-120.0, 140.0), "COMPONENT VALUE": (-120.0, -180.0)})
        board.part("LOGICSTATE", "SW_B", "B", at=(-1800.0, -350.0), library="ACTIVE",
                   properties=cr.set_prop(dev.properties, "STATE", "0"),
                   labels={"COMPONENT ID": (-120.0, 140.0), "COMPONENT VALUE": (-120.0, -180.0)})
        board.part("1N4148", "D1", "1N4148", at=(-500.0, 350.0), library="DIODE",
                   labels={"COMPONENT ID": (-40.0, 130.0), "COMPONENT VALUE": (-60.0, -140.0)})
        board.part("1N4148", "D2", "1N4148", at=(-500.0, -350.0), library="DIODE",
                   labels={"COMPONENT ID": (-40.0, 130.0), "COMPONENT VALUE": (-60.0, -140.0)})
        board.link(("SW_A", "Q0"), ("D1", "A"))
        board.link(("SW_B", "Q0"), ("D2", "A"))
        board.part("RESISTOR", "R1", "10k", at=(450.0, -650.0), rotation=270.0, library="ASIMMDLS",
                   labels={"COMPONENT ID": (-220.0, 40.0), "COMPONENT VALUE": (-220.0, -80.0)})
        board.link_to("R1", "2", board.ground((board.tip("R1", "2")[0], board.tip("R1", "2")[1] - 180.0)),
                      points=[board.tip("R1", "2"), (board.tip("R1", "2")[0], board.tip("R1", "2")[1] - 180.0)])
        _vm(board, "VM1", "VOUT", (1200.0, -650.0))
        board.node((450.0, 0.0), [[board.tip("D1", "K"), (450.0, 350.0), (450.0, 0.0)],
                                  [board.tip("D2", "K"), (450.0, -350.0), (450.0, 0.0)],
                                  [board.tip("R1", "1"), (450.0, 0.0)],
                                  [board.tip("VM1", "+"), (1200.0, 0.0), (450.0, 0.0)]],
                   [("D1", "K"), ("D2", "K"), ("R1", "1"), ("VM1", "+")])
        board.sync(); board.save(container); return project
    return builder


def _spec(cid: str, fname: str, builder, title: str, subtitle: str, diff: str,
          summary: str, comps: list[str], tags: list[str], note: str,
          shot: str, anim: dict | None = None, target_t: float = 0.35) -> dict:
    return {
        "id": cid, "filename": fname, "builder": builder, "sim_shots": [(shot, target_t)], "anim": anim,
        "manifest": {
            "id": cid, "proteusVersion": "Proteus 9.1 SP2 (Build 42460)", "updated": "2026-12-30",
            "title": title, "subtitle": subtitle, "category": "analog-555", "difficulty": diff,
            "summary": summary, "highlights": [subtitle, "全正交 90° 零斜线规范布线，PROSPICE 零报错实机验证"],
            "components": comps, "tags": tags, "usageNote": note, "coverIndex": 0,
            "images": [{"file": shot, "label": title}],
        },
    }


def _build_specs() -> list[dict]:
    specs: list[dict] = []
    sw_inv = {"mode": "interactive", "actions": [(None, 0.2, 1000), ((-2050.0, -100.0), 0.3, 1000), ((-2050.0, -100.0), 0.3, 1000)]}
    sw_ni = {"mode": "interactive", "actions": [(None, 0.2, 1000), ((-1800.0, 100.0), 0.3, 1000), ((-1800.0, 100.0), 0.3, 1000)]}
    sw_cmp = {"mode": "interactive", "actions": [(None, 0.2, 1000), ((-1650.0, 200.0), 0.3, 1000), ((-1650.0, 200.0), 0.3, 1000)]}
    sw_add = {"mode": "interactive", "actions": [(None, 0.2, 1000), ((-2050.0, 200.0), 0.3, 1000), ((-2050.0, 200.0), 0.3, 1000)]}
    sw_sub = {"mode": "interactive", "actions": [(None, 0.2, 1000), ((-2050.0, 300.0), 0.3, 1000), ((-2050.0, 300.0), 0.3, 1000)]}

    # Inverting amps (4)
    for cid, rin, rf, av, v1, v2 in [
        ("ana-12-inv-amp-g1", "10k", "10k", "-1", "2V", "5V"),
        ("ana-13-inv-amp-g2", "10k", "20k", "-2", "1V", "3V"),
        ("ana-14-inv-amp-g5", "10k", "50k", "-5", "1V", "2V"),
        ("ana-15-inv-amp-g10", "10k", "100k", "-10", "0.5V", "1V"),
    ]:
        specs.append(_spec(cid, f"{cid}.pdsprj", _make_inv_amp(rin, rf, v1, v2),
                           f"LM741 反相比例放大器（Av = {av}）", f"Rin={rin}, Rf={rf} · {v1}/{v2} 输入切换", "入门",
                           f"典型反相比例运算放大电路，增益 Av = -Rf/Rin = {av}，拨动 SW1 在 {v1}/{v2} 间切换双表直读。",
                           ["LM741", f"Rin={rin}", f"Rf={rf}", "SW-SPDT", "DC VOLTMETER ×2"],
                           ["LM741", "反相放大", f"Av={av}", "高校考题"],
                           f"点击 SW1 在 {v1} 与 {v2} 间切换观察 {av} 倍反相输出。", f"01-{cid}.png", sw_inv))

    # Non-inverting amps + Buffer (5)
    specs.append(_spec("ana-16-voltage-follower", "opamp_follower.pdsprj", _make_noninv_amp(None, None, "2V", "5V"),
                       "LM741 电压跟随器（缓冲器 Av = +1）", "高输入阻抗低输出阻抗隔离 · Vout = Vin", "入门",
                       "运放输出直接短接反相端构成单位增益缓冲器，完美实现阻抗变换与信号隔离。",
                       ["LM741", "SW-SPDT", "DC VOLTMETER ×2"], ["LM741", "电压跟随器", "缓冲器", "高校考题"],
                       "点击 SW1 在 2V/5V 间切换，观察 VOUT 精确跟随 VIN。", "01-电压跟随器.png", sw_ni))
    for cid, r1, rf, av, v1, v2 in [
        ("ana-17-noninv-amp-g2", "10k", "10k", "+2", "2V", "4V"),
        ("ana-18-noninv-amp-g3", "10k", "20k", "+3", "1V", "3V"),
        ("ana-19-noninv-amp-g5", "10k", "40k", "+5", "1V", "2V"),
        ("ana-20-noninv-amp-g11", "1k", "10k", "+11", "0.5V", "0.9V"),
    ]:
        specs.append(_spec(cid, f"{cid}.pdsprj", _make_noninv_amp(r1, rf, v1, v2),
                           f"LM741 同相比例放大器（Av = {av}）", f"R1={r1}, Rf={rf} · {v1}/{v2} 输入切换", "入门",
                           f"同相比例放大电路 Av = 1 + Rf/R1 = {av}，双 DC 电压表直读验证线性放大。",
                           ["LM741", f"R1={r1}", f"Rf={rf}", "SW-SPDT", "DC VOLTMETER ×2"],
                           ["LM741", "同相放大", f"Av={av}", "高校考题"],
                           f"点击 SW1 切换 {v1}/{v2} 输入观察 {av} 倍输出。", f"01-{cid}.png", sw_ni))

    # Comparators (5)
    for cid, vref, vh, vl, inv, led, title in [
        ("ana-21-cmp-1v5", "1.5V", "3V", "0.5V", False, "LED-RED", "LM741 电压比较器（Vref = 1.5V）"),
        ("ana-22-cmp-2v0", "2.0V", "4V", "1V", False, "LED-YELLOW", "LM741 电压比较器（Vref = 2.0V）"),
        ("ana-23-cmp-2v5", "2.5V", "5V", "1V", False, "LED-GREEN", "LM741 电压比较器（Vref = 2.5V）"),
        ("ana-24-cmp-4v0", "4.0V", "6V", "2V", False, "LED-BLUE", "LM741 电压比较器（Vref = 4.0V）"),
        ("ana-25-cmp-inverting", "2.5V", "5V", "1V", True, "LED-RED", "LM741 反相过压比较器（VIN>2.5V 翻负）"),
    ]:
        specs.append(_spec(cid, f"{cid}.pdsprj", _make_comparator(vref, vh, vl, inv, led),
                           title, f"参考阈值 {vref} · {vh}/{vl} 输入切换", "入门",
                           f"开环比较器对比输入电压与基准 {vref}，实时翻转输出饱和电压与报警灯。",
                           ["LM741", "SW-SPDT", led, "1kΩ", "DC VOLTMETER ×2"],
                           ["LM741", "比较器", f"Vref={vref}", "高校考题"],
                           f"点击 SW1 在 {vh} 与 {vl} 间切换观察比较器翻转。", f"01-{cid}.png", sw_cmp))

    # Nonlinear / Math (5)
    specs += [
        _spec("ana-26-noninv-hysteresis", "opamp_noninv_hysteresis.pdsprj", _make_noninv_hysteresis(),
              "LM741 同相滞回比较器（双门限施密特）", "正反馈同相输入 · ±6V 切换验证翻转", "进阶",
              "经典同相滞回比较器，由 R1=10k/R2=20k 正反馈产生对称回差门限，抗干扰强。",
              ["LM741", "R1=10kΩ", "R2=20kΩ", "SW-SPDT", "LED-GREEN", "DC VOLTMETER ×2"],
              ["LM741", "同相滞回", "施密特触发器", "考研高频"],
              "点击 SW1 在 +6V / -6V 间切换观察同相滞回翻转。", "01-同相滞回比较器.png",
              {"mode": "interactive", "actions": [(None, 0.2, 1000), ((-2050.0, 100.0), 0.3, 1000), ((-2050.0, 100.0), 0.3, 1000)]}),
        _spec("ana-27-adder-equal", "opamp_adder_equal.pdsprj", _make_adder("10k", "10k", "10k", "1V", "3V", "2V"),
              "LM741 等权反相加法器（Vo = -(V1+V2)）", "R1=R2=Rf=10kΩ · 实时切换相加", "中级",
              "等权重双输入反相求和电路，V1 切换 1V/3V 与 V2=2V 相加，验证 -3.00V / -5.00V。",
              ["LM741", "10kΩ ×3", "SW-SPDT", "DC VOLTMETER"], ["LM741", "加法器", "反相求和", "高校考题"],
              "点击 SW1 切换 V1 验证 Vo = -(V1+V2)。", "01-等权加法器.png", sw_add),
        _spec("ana-28-adder-avg", "opamp_averager.pdsprj", _make_adder("20k", "20k", "10k", "2V", "6V", "4V"),
              "LM741 反相平均值电路（Vo = -(V1+V2)/2）", "R1=R2=20kΩ, Rf=10kΩ · 模拟均值计算", "中级",
              "信号调理常用反相平均器，输出精确等于两输入电压负平均值。",
              ["LM741", "20kΩ ×2", "10kΩ", "SW-SPDT", "DC VOLTMETER"], ["LM741", "均值电路", "反相求和", "高校考题"],
              "点击 SW1 切换 V1(2V/6V) 观察输出 -3.00V / -5.00V。", "01-反相均值电路.png", sw_add),
        _spec("ana-29-subtractor-g2", "opamp_subtractor_g2.pdsprj", _make_subtractor("10k", "20k", "2V", "4V", "1V"),
              "LM741 差分减法器（Av = 2, Vo = 2(V2-V1)）", "R1=R2=10kΩ, R3=R4=20kΩ", "中级",
              "带 2 倍增益的对称差分放大减法器，固定 V1=2V 切换 V2=4V/1V 验证 +4V / -2V。",
              ["LM741", "10kΩ ×2", "20kΩ ×2", "SW-SPDT", "DC VOLTMETER"], ["LM741", "差分放大", "减法器", "高校考题"],
              "点击 SW1 切换 V2 观察 Vo = 2(V2 - V1)。", "01-2倍差分减法.png", sw_sub),
        _spec("ana-30-subtractor-g5", "opamp_subtractor_g5.pdsprj", _make_subtractor("10k", "50k", "2V", "3V", "1V"),
              "LM741 差分减法器（Av = 5, Vo = 5(V2-V1)）", "R1=R2=10kΩ, R3=R4=50kΩ", "中级",
              "高增益差分放大器，将 ±1V 微小差模电压放大至 ±5.00V 输出。",
              ["LM741", "10kΩ ×2", "50kΩ ×2", "SW-SPDT", "DC VOLTMETER"], ["LM741", "差分放大", "高增益", "高校考题"],
              "点击 SW1 切换 V2 观察 Vo = 5(V2 - V1)。", "01-5倍差分减法.png", sw_sub),
    ]

    # NE555 Astable oscillators (5 distinct frequencies)
    for cid, r1, r2, c2, freq_lbl in [
        ("ana-31-555-astable-07hz", "10k", "100k", "10uF", "0.69Hz"),
        ("ana-32-555-astable-1hz", "10k", "68k", "10uF", "0.99Hz"),
        ("ana-33-555-astable-2hz", "10k", "33k", "10uF", "1.90Hz"),
        ("ana-34-555-astable-3hz", "10k", "20k", "10uF", "2.88Hz"),
        ("ana-35-555-astable-5hz", "10k", "10k", "10uF", "4.80Hz"),
    ]:
        specs.append(_spec(cid, f"{cid}.pdsprj", _make_555_astable(r1, r2, c2),
                           f"NE555 多谐振荡器（≈ {freq_lbl} 双色闪烁）",
                           f"R1={r1}, R2={r2}, C2={c2} · f = 1.44/((R1+2R2)C)", "入门",
                           f"NE555 无稳态振荡器，参数 R1={r1}、R2={r2}、C2={c2}，理论频率约 {freq_lbl}，驱动红绿 LED 交替闪烁。",
                           ["NE555", f"R1={r1}", f"R2={r2}", f"C2={c2}", "LED-RED", "LED-GREEN"],
                           ["NE555", "多谐振荡器", freq_lbl, "高校考题"],
                           f"运行后观察红/绿双色 LED 按约 {freq_lbl} 交替闪烁。", f"01-555振荡_{freq_lbl}.png",
                           {"mode": "series", "steps": [0.0] + [0.12] * 9, "frame_ms": 180}, 0.6))

    # NE555 Monostable timers (4 distinct pulse widths)
    mono_anim = {"mode": "interactive", "actions": [(None, 0.2, 800), ((-1700.0, -750.0), 0.15, 450), (None, 0.35, 450), (None, 0.6, 800)]}
    for cid, r2, c2, tw in [
        ("ana-36-555-mono-055s", "50k", "10uF", "0.55s"),
        ("ana-37-555-mono-165s", "150k", "10uF", "1.65s"),
        ("ana-38-555-mono-220s", "200k", "10uF", "2.20s"),
        ("ana-39-555-mono-330s", "300k", "10uF", "3.30s"),
    ]:
        specs.append(_spec(cid, f"{cid}.pdsprj", _make_555_mono(r2, c2),
                           f"NE555 单稳态触发器（脉宽 {tw}）",
                           f"R2={r2}, C2={c2} · Tw ≈ 1.1RC = {tw}", "入门",
                           f"经典 555 单稳态定时电路，参数 R2={r2}、C2={c2}，按下 TRIG 后输出 +4.9V 脉冲维持约 {tw} 后自动归零。",
                           ["NE555", f"R2={r2}", f"C2={c2}", "BUTTON (TRIG)", "LED-GREEN", "DC VOLTMETER"],
                           ["NE555", "单稳态", tw, "高校考题"],
                           f"点击 TRIG 按键触发一次约 {tw} 的正脉冲。", f"01-555单稳态_{tw}.png", mono_anim, 0.3))

    # Classic BJT / DC / Diode circuits (6)
    specs += [
        _spec("ana-40-emitter-follower", "bjt_emitter_follower.pdsprj", _make_emitter_follower(),
              "2N2222 射极跟随器（共集电极缓冲）", "Av ≈ 1 · Ve ≈ Vb - 0.7V 压降实测", "入门",
              "经典共集电极放大电路，高输入阻抗低输出阻抗，切换 5V/8V 输入直观验证 Ve 始终低于 Vb 约 0.7V。",
              ["2N2222", "R1=1kΩ", "SW-SPDT", "DC VOLTMETER ×2"], ["2N2222", "射极跟随器", "共集电极", "高校考题"],
              "点击 SW1 切换 5V/8V 观察 VOUT ≈ VIN - 0.7V。", "01-射极跟随器.png",
              {"mode": "interactive", "actions": [(None, 0.2, 1000), ((-1350.0, -150.0), 0.3, 1000), ((-1350.0, -150.0), 0.3, 1000)]}),
        _spec("ana-41-divider-1to1", "voltage_divider_1to1.pdsprj", _make_divider("10V", "10k", "10k"),
              "电阻分压电路（1:1 等分 → 5.00V）", "电路原理入门母题 · Vout = Vin·R2/(R1+R2)", "入门",
              "10V 经两只 10kΩ 等值电阻分压输出精确 5.00V。", ["10V CELL", "10kΩ ×2", "DC VOLTMETER"],
              ["分压电路", "欧姆定律", "电路原理"], "运行后直接读取分压输出 5.00V。", "01-等比分压5V.png"),
        _spec("ana-42-divider-1to2", "voltage_divider_1to2.pdsprj", _make_divider("12V", "10k", "20k"),
              "电阻分压电路（1:2 → 8.00V）", "12V 直流源分压至 8.00V 实测", "入门",
              "12V 经 10kΩ/20kΩ 电阻分压精确输出 8.00V。", ["12V CELL", "10kΩ", "20kΩ", "DC VOLTMETER"],
              ["分压电路", "欧姆定律", "电路原理"], "运行后读取 8.00V 输出。", "01-分压8V.png"),
        _spec("ana-43-divider-3to1", "voltage_divider_3to1.pdsprj", _make_divider("12V", "30k", "10k"),
              "电阻分压电路（3:1 → 3.00V）", "12V 采样分压至 3.00V ADC 量程原型", "入门",
              "12V 经 30kΩ/10kΩ 分压至 3.00V，单片机电压采样经典前端。", ["12V CELL", "30kΩ", "10kΩ", "DC VOLTMETER"],
              ["分压电路", "电压采样", "电路原理"], "运行后读取 3.00V 输出。", "01-分压3V.png"),
        _spec("ana-44-wheatstone-bridge", "wheatstone_bridge.pdsprj", _make_wheatstone(),
              "惠斯通电桥（平衡 vs 失衡切换实验）", "传感器测量必考母题 · R1·R4 = R2·R3", "中级",
              "经典惠斯通电桥：SW1 切至 10kΩ 时 VA=VB=5.00V（平衡），切至 20kΩ 时 VB 跃升至 6.67V（失衡）。",
              ["10kΩ ×4", "20kΩ", "SW-SPDT", "DC VOLTMETER ×2"], ["惠斯通电桥", "传感器", "电路原理", "高校考题"],
              "点击 SW1 在平衡(10k)与失衡(20k)桥臂间切换。", "01-惠斯通电桥.png",
              {"mode": "interactive", "actions": [(None, 0.2, 1000), ((700.0, -400.0), 0.3, 1000), ((700.0, -400.0), 0.3, 1000)]}),
        _spec("ana-45-diode-or-gate", "diode_or_gate.pdsprj", _make_diode_or(),
              "二极管“或”门逻辑电路（2×1N4148）", "数电分立元件入门考题 · 正极钳位取大值", "入门",
              "两只 1N4148 二极管与 10kΩ 下拉电阻构成典型二极管或门，验证 0.7V 管压降。",
              ["1N4148 ×2", "10kΩ", "LOGICSTATE ×2", "DC VOLTMETER"], ["二极管或门", "1N4148", "分立逻辑", "高校考题"],
              "拨动 A/B 开关观察输出高电平(~4.3V)与低电平(0V)。", "01-二极管或门.png",
              {"mode": "interactive", "actions": [(None, 0.2, 900), ((-1800.0, 350.0), 0.25, 900), ((-1800.0, -350.0), 0.25, 900), ((-1800.0, 350.0), 0.25, 900)]}),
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
