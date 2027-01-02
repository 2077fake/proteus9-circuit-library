"""Batch 12: 7 Classic Analog & Op-Amp Topologies (ana-106 .. ana-112).

Expands analog-555 beyond basic LM741 gain/adder gradients into genuine analog topologies:
  ana-106-opamp-integrator     : LM741 inverting integrator with SPDT ±1V step input
  ana-107-opamp-differentiator : LM741 practical differentiator with RC input & step switch
  ana-108-lm358-active-lpf     : LM358 1st-order active low-pass filter (Av=2, fc≈159Hz)
  ana-109-lm358-active-hpf     : LM358 1st-order active high-pass filter (DC blocking)
  ana-110-lm393-window-comp    : LM393 dual-threshold window comparator (1.5V..3.5V)
  ana-111-lm386-audio-amp      : LM386 low-voltage audio power amplifier (Av=20, 9V rail)
  ana-112-ne556-dual-timer     : NE556 timer astable oscillator with alternating LEDs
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
    board.link_to(ref, "-", board.ground((m[0], m[1] - 180.0)), points=[m, (m[0], m[1] - 180.0)])


def _dual_rails(board: Board, uref: str, chip: str, lib: str, at: tuple[float, float], v: str = "12V") -> None:
    board.part(chip, uref, chip, at=at, library=lib,
               labels={"COMPONENT ID": (120.0, 260.0), "COMPONENT VALUE": (120.0, -320.0)})
    bx = at[0] - 700.0
    board.part("CELL", "B_VP", v, at=(bx, at[1] + 850.0), library="DEVICE",
               labels={"COMPONENT ID": (-200.0, 40.0), "COMPONENT VALUE": (-200.0, -80.0)})
    board.part("CELL", "B_VM", v, at=(bx, at[1] - 850.0), library="DEVICE",
               labels={"COMPONENT ID": (-200.0, 40.0), "COMPONENT VALUE": (-200.0, -80.0)})
    vp, vm = board.tip(uref, "V+"), board.tip(uref, "V-")
    board.link(("B_VP", "+"), (uref, "V+"), points=[board.tip("B_VP", "+"), (vp[0], board.tip("B_VP", "+")[1]), vp])
    bm = board.tip("B_VP", "-")
    board.link_to("B_VP", "-", board.ground((bm[0], bm[1] - 150.0)), points=[bm, (bm[0], bm[1] - 150.0)])
    bp = board.tip("B_VM", "+")
    board.link_to("B_VM", "+", board.ground((bp[0], bp[1] + 150.0)), points=[bp, (bp[0], bp[1] + 150.0)])
    board.link(("B_VM", "-"), (uref, "V-"), points=[board.tip("B_VM", "-"), (vm[0], board.tip("B_VM", "-")[1]), vm])


def _step_switch(board: Board, v_hi: str, v_lo: str, *, sw_x: float = -2200.0, y: float = 0.0) -> None:
    board.part("CELL", "B1", v_hi, at=(sw_x - 750.0, y + 320.0), library="DEVICE",
               labels={"COMPONENT ID": (-200.0, 40.0), "COMPONENT VALUE": (-200.0, -80.0)})
    board.part("CELL", "B2", v_lo, at=(sw_x - 750.0, y - 320.0), library="DEVICE",
               labels={"COMPONENT ID": (-200.0, 40.0), "COMPONENT VALUE": (-200.0, -80.0)})
    board.part("SW-SPDT", "SW1", "STEP", at=(sw_x, y), rotation=180.0, library="ACTIVE",
               labels={"COMPONENT ID": (-120.0, 220.0), "COMPONENT VALUE": (-120.0, -240.0)})
    board.link(("B1", "+"), ("SW1", "NO"), points=[board.tip("B1", "+"), (sw_x - 350.0, board.tip("B1", "+")[1]), (sw_x - 350.0, board.tip("SW1", "NO")[1]), board.tip("SW1", "NO")])
    board.link(("B2", "+"), ("SW1", "NC"), points=[board.tip("B2", "+"), (sw_x - 350.0, board.tip("B2", "+")[1]), (sw_x - 350.0, board.tip("SW1", "NC")[1]), board.tip("SW1", "NC")])
    for bref in ("B1", "B2"):
        bm = board.tip(bref, "-")
        board.link_to(bref, "-", board.ground((bm[0], bm[1] - 140.0)), points=[bm, (bm[0], bm[1] - 140.0)])


def build_integrator(project: Path, *, blank: Path, master: Path) -> Path:
    board, container = Board.on(project, blank=blank, template=master)
    _dual_rails(board, "U1", "LM741", "NATOA", (300.0, 0.0))
    _step_switch(board, "2V", "0V", sw_x=-2150.0, y=-100.0)
    pip = board.tip("U1", "+IP")
    board.link_to("U1", "+IP", board.ground((pip[0] - 200.0, pip[1] + 160.0)),
                  points=[pip, (pip[0] - 200.0, pip[1]), (pip[0] - 200.0, pip[1] + 160.0)])

    board.part("RESISTOR", "R1", "100k", at=(-1200.0, -100.0), library="ASIMMDLS",
               labels={"COMPONENT ID": (-60.0, 120.0), "COMPONENT VALUE": (-60.0, -120.0)})
    board.part("CAP", "C1", "10uF", at=(300.0, -900.0), library="DEVICE",
               labels={"COMPONENT ID": (-60.0, 140.0), "COMPONENT VALUE": (-60.0, -160.0)})
    board.part("RESISTOR", "R2", "1M", at=(300.0, -1450.0), library="ASIMMDLS",
               labels={"COMPONENT ID": (-60.0, 120.0), "COMPONENT VALUE": (-60.0, -120.0)})
    _vm(board, "VM1", "VIN", (-1650.0, -650.0))
    _vm(board, "VM2", "VOUT", (1700.0, 0.0))

    board.node((-1650.0, -100.0),
               [[board.tip("SW1", "COM"), (-1650.0, -100.0)],
                [board.tip("R1", "1"), (-1650.0, -100.0)],
                [board.tip("VM1", "+"), (-1650.0, -100.0)]],
               [("SW1", "COM"), ("R1", "1"), ("VM1", "+")])
    board.node((-450.0, -100.0),
               [[board.tip("R1", "2"), (-450.0, -100.0)],
                [board.tip("U1", "-IP"), (-450.0, -100.0)],
                [board.tip("C1", "1"), (-450.0, -900.0), (-450.0, -100.0)],
                [board.tip("R2", "1"), (-450.0, -1450.0), (-450.0, -100.0)]],
               [("R1", "2"), ("U1", "-IP"), ("C1", "1"), ("R2", "1")])
    board.node((1150.0, 0.0),
               [[board.tip("U1", "OP"), (1150.0, 0.0)],
                [board.tip("VM2", "+"), (1700.0, 0.0), (1150.0, 0.0)],
                [board.tip("C1", "2"), (1150.0, -900.0), (1150.0, 0.0)],
                [board.tip("R2", "2"), (1150.0, -1450.0), (1150.0, 0.0)]],
               [("U1", "OP"), ("VM2", "+"), ("C1", "2"), ("R2", "2")])
    board.sync()
    board.save(container)
    return project


def build_differentiator(project: Path, *, blank: Path, master: Path) -> Path:
    board, container = Board.on(project, blank=blank, template=master)
    _dual_rails(board, "U1", "LM741", "NATOA", (300.0, 0.0))
    _step_switch(board, "3V", "0V", sw_x=-2350.0, y=-100.0)
    pip = board.tip("U1", "+IP")
    board.link_to("U1", "+IP", board.ground((pip[0] - 200.0, pip[1] + 160.0)),
                  points=[pip, (pip[0] - 200.0, pip[1]), (pip[0] - 200.0, pip[1] + 160.0)])

    board.part("CAP", "C1", "10uF", at=(-1500.0, -100.0), library="DEVICE",
               labels={"COMPONENT ID": (-60.0, 140.0), "COMPONENT VALUE": (-60.0, -160.0)})
    board.part("RESISTOR", "R1", "10k", at=(-950.0, -100.0), library="ASIMMDLS",
               labels={"COMPONENT ID": (-60.0, 120.0), "COMPONENT VALUE": (-60.0, -120.0)})
    board.part("RESISTOR", "R2", "100k", at=(300.0, -900.0), library="ASIMMDLS",
               labels={"COMPONENT ID": (-60.0, 120.0), "COMPONENT VALUE": (-60.0, -120.0)})
    _vm(board, "VM1", "VIN", (-1850.0, -650.0))
    _vm(board, "VM2", "VOUT", (1700.0, 0.0))

    board.node((-1850.0, -100.0),
               [[board.tip("SW1", "COM"), (-1850.0, -100.0)],
                [board.tip("C1", "1"), (-1850.0, -100.0)],
                [board.tip("VM1", "+"), (-1850.0, -100.0)]],
               [("SW1", "COM"), ("C1", "1"), ("VM1", "+")])
    board.link(("C1", "2"), ("R1", "1"))
    board.node((-450.0, -100.0),
               [[board.tip("R1", "2"), (-450.0, -100.0)],
                [board.tip("U1", "-IP"), (-450.0, -100.0)],
                [board.tip("R2", "1"), (-450.0, -900.0), (-450.0, -100.0)]],
               [("R1", "2"), ("U1", "-IP"), ("R2", "1")])
    board.node((1150.0, 0.0),
               [[board.tip("U1", "OP"), (1150.0, 0.0)],
                [board.tip("VM2", "+"), (1700.0, 0.0), (1150.0, 0.0)],
                [board.tip("R2", "2"), (1150.0, -900.0), (1150.0, 0.0)]],
               [("U1", "OP"), ("VM2", "+"), ("R2", "2")])
    board.sync()
    board.save(container)
    return project


def build_lm358_lpf(project: Path, *, blank: Path, master: Path) -> Path:
    """LM358 1st-order active low-pass filter (fc=159Hz, passband gain Av=+2)."""
    board, container = Board.on(project, blank=blank, template=master)
    _dual_rails(board, "U1", "LM358", "NATOA", (350.0, 0.0))
    _step_switch(board, "3V", "1V", sw_x=-2350.0, y=100.0)

    board.part("RESISTOR", "R1", "10k", at=(-1200.0, 100.0), library="ASIMMDLS",
               labels={"COMPONENT ID": (-60.0, 120.0), "COMPONENT VALUE": (-60.0, -120.0)})
    board.part("CAP", "C1", "100nF", at=(-600.0, -450.0), rotation=90.0, library="DEVICE",
               labels={"COMPONENT ID": (130.0, 40.0), "COMPONENT VALUE": (130.0, -80.0)})
    c1_b = board.tip("C1", "2")
    board.link_to("C1", "2", board.ground((c1_b[0], c1_b[1] - 160.0)), points=[c1_b, (c1_b[0], c1_b[1] - 160.0)])

    board.part("RESISTOR", "R2", "10k", at=(-1000.0, -1000.0), library="ASIMMDLS",
               labels={"COMPONENT ID": (-60.0, 120.0), "COMPONENT VALUE": (-60.0, -120.0)})
    board.link_to("R2", "1", board.ground((-1450.0, -1100.0)),
                  points=[board.tip("R2", "1"), (-1450.0, -1000.0), (-1450.0, -1100.0)])
    board.part("RESISTOR", "R3", "10k", at=(350.0, -1000.0), library="ASIMMDLS",
               labels={"COMPONENT ID": (-60.0, 120.0), "COMPONENT VALUE": (-60.0, -120.0)})
    _vm(board, "VM1", "VIN", (-1850.0, -550.0))
    _vm(board, "VM2", "VOUT", (1750.0, 0.0))

    board.node((-1850.0, 100.0),
               [[board.tip("SW1", "COM"), (-1850.0, 100.0)],
                [board.tip("R1", "1"), (-1850.0, 100.0)],
                [board.tip("VM1", "+"), (-1850.0, 100.0)]],
               [("SW1", "COM"), ("R1", "1"), ("VM1", "+")])
    board.node((-600.0, 100.0),
               [[board.tip("R1", "2"), (-600.0, 100.0)],
                [board.tip("U1", "+IP"), (-600.0, 100.0)],
                [board.tip("C1", "1"), (-600.0, 100.0)]],
               [("R1", "2"), ("U1", "+IP"), ("C1", "1")])
    board.node((-300.0, -1000.0),
               [[board.tip("R2", "2"), (-300.0, -1000.0)],
                [board.tip("R3", "1"), (-300.0, -1000.0)],
                [board.tip("U1", "-IP"), (-300.0, -100.0), (-300.0, -1000.0)]],
               [("R2", "2"), ("R3", "1"), ("U1", "-IP")])
    board.node((1150.0, 0.0),
               [[board.tip("U1", "OP"), (1150.0, 0.0)],
                [board.tip("VM2", "+"), (1750.0, 0.0), (1150.0, 0.0)],
                [board.tip("R3", "2"), (1150.0, -1000.0), (1150.0, 0.0)]],
               [("U1", "OP"), ("VM2", "+"), ("R3", "2")])
    board.sync()
    board.save(container)
    return project


def build_lm358_hpf(project: Path, *, blank: Path, master: Path) -> Path:
    """LM358 1st-order active high-pass filter (DC blocking, fc≈159Hz)."""
    board, container = Board.on(project, blank=blank, template=master)
    _dual_rails(board, "U1", "LM358", "NATOA", (350.0, 0.0))
    _step_switch(board, "3V", "0V", sw_x=-2350.0, y=100.0)

    board.part("CAP", "C1", "10uF", at=(-1200.0, 100.0), library="DEVICE",
               labels={"COMPONENT ID": (-60.0, 140.0), "COMPONENT VALUE": (-60.0, -160.0)})
    board.part("RESISTOR", "R1", "100k", at=(-600.0, -450.0), rotation=90.0, library="ASIMMDLS",
               labels={"COMPONENT ID": (130.0, 40.0), "COMPONENT VALUE": (130.0, -80.0)})
    r1_b = board.tip("R1", "2")
    board.link_to("R1", "2", board.ground((r1_b[0], r1_b[1] - 160.0)), points=[r1_b, (r1_b[0], r1_b[1] - 160.0)])

    board.part("RESISTOR", "R2", "10k", at=(-1000.0, -1000.0), library="ASIMMDLS",
               labels={"COMPONENT ID": (-60.0, 120.0), "COMPONENT VALUE": (-60.0, -120.0)})
    board.link_to("R2", "1", board.ground((-1450.0, -1100.0)),
                  points=[board.tip("R2", "1"), (-1450.0, -1000.0), (-1450.0, -1100.0)])
    board.part("RESISTOR", "R3", "10k", at=(350.0, -1000.0), library="ASIMMDLS",
               labels={"COMPONENT ID": (-60.0, 120.0), "COMPONENT VALUE": (-60.0, -120.0)})
    _vm(board, "VM1", "VIN", (-1850.0, -550.0))
    _vm(board, "VM2", "VOUT", (1750.0, 0.0))

    board.node((-1850.0, 100.0),
               [[board.tip("SW1", "COM"), (-1850.0, 100.0)],
                [board.tip("C1", "1"), (-1850.0, 100.0)],
                [board.tip("VM1", "+"), (-1850.0, 100.0)]],
               [("SW1", "COM"), ("C1", "1"), ("VM1", "+")])
    board.node((-600.0, 100.0),
               [[board.tip("C1", "2"), (-600.0, 100.0)],
                [board.tip("U1", "+IP"), (-600.0, 100.0)],
                [board.tip("R1", "1"), (-600.0, 100.0)]],
               [("C1", "2"), ("U1", "+IP"), ("R1", "1")])
    board.node((-300.0, -1000.0),
               [[board.tip("R2", "2"), (-300.0, -1000.0)],
                [board.tip("R3", "1"), (-300.0, -1000.0)],
                [board.tip("U1", "-IP"), (-300.0, -100.0), (-300.0, -1000.0)]],
               [("R2", "2"), ("R3", "1"), ("U1", "-IP")])
    board.node((1150.0, 0.0),
               [[board.tip("U1", "OP"), (1150.0, 0.0)],
                [board.tip("VM2", "+"), (1750.0, 0.0), (1150.0, 0.0)],
                [board.tip("R3", "2"), (1150.0, -1000.0), (1150.0, 0.0)]],
               [("U1", "OP"), ("VM2", "+"), ("R3", "2")])
    board.sync()
    board.save(container)
    return project


def build_lm393_window_comp(project: Path, *, blank: Path, master: Path) -> Path:
    """LM393 dual-threshold window comparator (1.5V low, 3.5V high, red/green alarm LEDs)."""
    board, container = Board.on(project, blank=blank, template=master)
    _step_switch(board, "4.5V", "2.5V", sw_x=-2500.0, y=0.0)
    _vm(board, "VM1", "VIN", (-2050.0, -650.0))

    # Upper comparator U1: +IP = VIN, -IP = 3.5V -> high when VIN > 3.5V
    board.part("LM393", "U1", "LM393", at=(200.0, 800.0), library="TEXOAC",
               labels={"COMPONENT ID": (120.0, 260.0), "COMPONENT VALUE": (120.0, -320.0)})
    board.link_to("U1", "V+", board.power((100.0, 1400.0), "VCC"), points=[board.tip("U1", "V+"), (100.0, 1400.0)])
    board.link_to("U1", "GND", board.ground((100.0, 250.0)), points=[board.tip("U1", "GND"), (100.0, 250.0)])
    board.part("CELL", "B_HI", "3.5V", at=(-1000.0, 500.0), library="DEVICE")
    board.link(("B_HI", "+"), ("U1", "-IP"), points=[board.tip("B_HI", "+"), (-450.0, board.tip("B_HI", "+")[1]), (-450.0, board.tip("U1", "-IP")[1]), board.tip("U1", "-IP")])
    board.link_to("B_HI", "-", board.ground((board.tip("B_HI", "-")[0], board.tip("B_HI", "-")[1] - 120.0)),
                  points=[board.tip("B_HI", "-"), (board.tip("B_HI", "-")[0], board.tip("B_HI", "-")[1] - 120.0)])

    # Lower comparator U2: +IP = 1.5V, -IP = VIN -> low when VIN > 1.5V
    board.part("LM393", "U2", "LM393", at=(200.0, -800.0), library="TEXOAC",
               labels={"COMPONENT ID": (120.0, 260.0), "COMPONENT VALUE": (120.0, -320.0)})
    board.link_to("U2", "V+", board.power((100.0, -200.0), "VCC"), points=[board.tip("U2", "V+"), (100.0, -200.0)])
    board.link_to("U2", "GND", board.ground((100.0, -1350.0)), points=[board.tip("U2", "GND"), (100.0, -1350.0)])
    board.part("CELL", "B_LO", "1.5V", at=(-1000.0, -500.0), library="DEVICE")
    board.link(("B_LO", "+"), ("U2", "+IP"), points=[board.tip("B_LO", "+"), (-450.0, board.tip("B_LO", "+")[1]), (-450.0, board.tip("U2", "+IP")[1]), board.tip("U2", "+IP")])
    board.link_to("B_LO", "-", board.ground((board.tip("B_LO", "-")[0], board.tip("B_LO", "-")[1] - 120.0)),
                  points=[board.tip("B_LO", "-"), (board.tip("B_LO", "-")[0], board.tip("B_LO", "-")[1] - 120.0)])

    # Shared VIN bus to U1.+IP, U2.-IP, VM1.+
    board.node((-1700.0, 0.0),
               [[board.tip("SW1", "COM"), (-1700.0, 0.0)],
                [board.tip("VM1", "+"), (-2050.0, 0.0), (-1700.0, 0.0)],
                [board.tip("U1", "+IP"), (-1700.0, 900.0), (-1700.0, 0.0)],
                [board.tip("U2", "-IP"), (-1700.0, -900.0), (-1700.0, 0.0)]],
               [("SW1", "COM"), ("VM1", "+"), ("U1", "+IP"), ("U2", "-IP")])

    # Open-collector pull-up + status LEDs
    for uref, lref, dev, rref, y in (("U1", "D1", "LED-RED", "R1", 800.0), ("U2", "D2", "LED-YELLOW", "R2", -800.0)):
        board.part(dev, lref, "", at=(1500.0, y), rotation=270.0, library="ACTIVE")
        board.part("RESISTOR", rref, "330", at=(2150.0, y), library="ASIMMDLS")
        board.link_to(rref, "2", board.power((2450.0, y), "VCC"), points=[board.tip(rref, "2"), (2450.0, y)])
        board.link((rref, "1"), (lref, "A"))
        board.link((uref, "OP"), (lref, "K"))
    board.sync()
    board.save(container)
    return project


def build_lm386_amp(project: Path, *, blank: Path, master: Path) -> Path:
    """LM386 low-voltage audio power amplifier (9V supply, Av=20)."""
    board, container = Board.on(project, blank=blank, template=master)
    board.part("LM386", "U1", "LM386", at=(200.0, 0.0), library="ANALOG",
               labels={"COMPONENT ID": (120.0, 260.0), "COMPONENT VALUE": (120.0, -320.0)})
    board.part("CELL", "B_SUP", "9V", at=(-500.0, 800.0), library="DEVICE")
    vp = board.tip("U1", "V+")
    board.link(("B_SUP", "+"), ("U1", "V+"), points=[board.tip("B_SUP", "+"), (vp[0], board.tip("B_SUP", "+")[1]), vp])
    bm = board.tip("B_SUP", "-")
    board.link_to("B_SUP", "-", board.ground((bm[0], bm[1] - 140.0)), points=[bm, (bm[0], bm[1] - 140.0)])
    vm = board.tip("U1", "V-")
    board.link_to("U1", "V-", board.ground((vm[0], vm[1] - 200.0)), points=[vm, (vm[0], vm[1] - 200.0)])
    nip = board.tip("U1", "-IP")
    board.link_to("U1", "-IP", board.ground((nip[0] - 200.0, nip[1] - 160.0)),
                  points=[nip, (nip[0] - 200.0, nip[1]), (nip[0] - 200.0, nip[1] - 160.0)])

    _step_switch(board, "0.2V", "0V", sw_x=-2100.0, y=100.0)
    board.part("RESISTOR", "R1", "10k", at=(-1200.0, 100.0), library="ASIMMDLS")
    board.link(("SW1", "COM"), ("R1", "1"))
    board.link(("R1", "2"), ("U1", "+IP"))

    # Output DC coupling + load resistor + dual voltmeters (raw Vout ~4.5V & coupled AC)
    board.part("CAP", "C1", "220uF", at=(1150.0, 0.0), library="DEVICE")
    board.part("RESISTOR", "RL", "8", at=(1850.0, -550.0), rotation=90.0, library="ASIMMDLS")
    rl_b = board.tip("RL", "2")
    board.link_to("RL", "2", board.ground((rl_b[0], rl_b[1] - 160.0)), points=[rl_b, (rl_b[0], rl_b[1] - 160.0)])
    _vm(board, "VM1", "V_DC", (900.0, 850.0))
    _vm(board, "VM2", "V_LOAD", (2450.0, 0.0))

    board.node((800.0, 0.0),
               [[board.tip("U1", "OP"), (800.0, 0.0)],
                [board.tip("C1", "1"), (800.0, 0.0)],
                [board.tip("VM1", "+"), (900.0, 850.0), (800.0, 850.0), (800.0, 0.0)]],
               [("U1", "OP"), ("C1", "1"), ("VM1", "+")])
    board.node((1850.0, 0.0),
               [[board.tip("C1", "2"), (1850.0, 0.0)],
                [board.tip("RL", "1"), (1850.0, 0.0)],
                [board.tip("VM2", "+"), (2450.0, 0.0), (1850.0, 0.0)]],
               [("C1", "2"), ("RL", "1"), ("VM2", "+")])
    board.sync()
    board.save(container)
    return project


def build_ne556_astable(project: Path, *, blank: Path, master: Path) -> Path:
    """NE556 timer configured as ~1.4Hz astable driving alternating red/green LEDs."""
    board, container = Board.on(project, blank=blank, template=master)
    board.part("NE556", "U1", "NE556", at=(0.0, 0.0), library="ANALOG",
               labels={"COMPONENT ID": (-120.0, 820.0), "COMPONENT VALUE": (-120.0, -880.0)})
    board.link_to("U1", "VCC", board.power((0.0, 1050.0), "VCC"), points=[board.tip("U1", "VCC"), (0.0, 1050.0)])
    board.link_to("U1", "GND", board.ground((0.0, -1050.0)), points=[board.tip("U1", "GND"), (0.0, -1050.0)])
    board.link_to("U1", "R", board.power((-900.0, 650.0), "VCC"),
                  points=[board.tip("U1", "R"), (-900.0, 400.0), (-900.0, 650.0)])

    board.part("CAP", "C2", "10nF", at=(-1050.0, -150.0), rotation=90.0, library="DEVICE")
    board.link(("U1", "CV"), ("C2", "1"), points=[board.tip("U1", "CV"), (-1050.0, 0.0), board.tip("C2", "1")])
    board.link_to("C2", "2", board.ground((-1050.0, -480.0)), points=[board.tip("C2", "2"), (-1050.0, -480.0)])

    # Timing resistors R1=10k, R2=47k, C1=10uF on right side
    board.part("RESISTOR", "R1", "10k", at=(1150.0, 600.0), rotation=90.0, library="ASIMMDLS")
    board.link_to("R1", "2", board.power((1150.0, 950.0), "VCC"), points=[board.tip("R1", "2"), (1150.0, 950.0)])
    board.part("RESISTOR", "R2", "47k", at=(1150.0, -100.0), rotation=90.0, library="ASIMMDLS")
    board.part("CAP", "C1", "10uF", at=(1150.0, -750.0), rotation=90.0, library="DEVICE")
    board.link_to("C1", "2", board.ground((1150.0, -1100.0)), points=[board.tip("C1", "2"), (1150.0, -1100.0)])

    board.node((1150.0, 200.0),
               [[board.tip("U1", "DC"), (1150.0, 200.0)],
                [board.tip("R1", "1"), (1150.0, 200.0)],
                [board.tip("R2", "2"), (1150.0, 200.0)]],
               [("U1", "DC"), ("R1", "1"), ("R2", "2")])
    board.node((1150.0, -400.0),
               [[board.tip("R2", "1"), (1150.0, -400.0)],
                [board.tip("C1", "1"), (1150.0, -400.0)],
                [board.tip("U1", "TH"), (1150.0, -400.0)],
                [board.tip("U1", "TR"), (-800.0, -400.0), (-800.0, -900.0), (750.0, -900.0), (750.0, -400.0), (1150.0, -400.0)]],
               [("R2", "1"), ("C1", "1"), ("U1", "TH"), ("U1", "TR")])

    # Red/Green LEDs driven by Q
    board.part("RESISTOR", "R3", "330", at=(1950.0, 400.0), library="ASIMMDLS")
    board.part("LED-RED", "D1", "OUT", at=(2550.0, 400.0), rotation=90.0, library="ACTIVE")
    board.link(("U1", "Q"), ("R3", "1"))
    board.link(("R3", "2"), ("D1", "A"))
    board.link_to("D1", "K", board.ground((2900.0, 300.0)), points=[board.tip("D1", "K"), (2900.0, 400.0), (2900.0, 300.0)])
    board.sync()
    board.save(container)
    return project


def _mk(cid, filename, builder, title, subtitle, diff, summary, comps, tags, usage, shot, anim):
    return {
        "id": cid,
        "filename": filename,
        "builder": builder,
        "sim_shots": [(shot, 0.35)],
        "anim": anim,
        "manifest": {
            "id": cid,
            "title": title,
            "subtitle": subtitle,
            "category": "analog-555",
            "difficulty": diff,
            "proteusVersion": "Proteus 9.1 SP2 (Build 42460)",
            "updated": "2027-01-03",
            "summary": summary,
            "highlights": [
                "补齐经典模电核心拓扑（积分/微分/有源滤波/窗口比较/功放/556）",
                "严格 90° 正交布线（0 斜线）与真实 Proteus 9.1 SP2 仿真验证",
            ],
            "components": comps,
            "tags": tags,
            "usageNote": usage,
            "images": [{"file": shot, "label": "实机仿真效果"}],
            "coverIndex": 0,
        },
    }


SPECS = [
    _mk(
        "ana-106-opamp-integrator", "lm741_integrator.pdsprj", build_integrator,
        "LM741 反相积分运算电路", "阶跃输入转线性斜坡 · 并联 1MΩ 直流复位", "进阶",
        "LM741 配合 R1=100kΩ 与 C1=10µF 组成经典反相积分器（时间常数 τ=1s），并联 R2=1MΩ 防止直流失调饱和。切换阶跃开关后观察输出电压表线性斜坡变化。",
        ["LM741", "10µF 电容", "100kΩ", "1MΩ", "DC VOLTMETER ×2"],
        ["LM741", "积分器", "运算放大器", "模拟运算"],
        "点击 SW1 在 0V / 2V 间切换，观察 VOUT 端按 -1/(RC)∫Vin dt 缓慢爬升/下降。",
        "01-LM741积分器.png",
        {"mode": "interactive", "actions": [(None, 0.2, 650), ((-2150.0, -100.0), 0.5, 650), ((-2150.0, -100.0), 0.5, 650)]},
    ),
    _mk(
        "ana-107-opamp-differentiator", "lm741_differentiator.pdsprj", build_differentiator,
        "LM741 实用微分运算电路", "输入串限流电阻抑制高频噪声 · 阶跃尖峰响应", "进阶",
        "LM741 配合输入 C1=10µF、限流 R1=10kΩ 与反馈 R2=100kΩ 组成实用微分电路。切换阶跃开关时，输出电压表立即产生与输入变化率成正比的暂态响应并随后回零。",
        ["LM741", "10µF 电容", "10kΩ", "100kΩ", "DC VOLTMETER ×2"],
        ["LM741", "微分器", "运算放大器", "暂态响应"],
        "点击 SW1 切换输入 0V / 3V，观察 VOUT 瞬态跳变与指数衰减回 0V 过程。",
        "01-LM741微分器.png",
        {"mode": "interactive", "actions": [(None, 0.2, 650), ((-2350.0, -100.0), 0.35, 650), ((-2350.0, -100.0), 0.35, 650)]},
    ),
    _mk(
        "ana-108-lm358-active-lpf", "lm358_lpf.pdsprj", build_lm358_lpf,
        "LM358 一阶有源低通滤波器", "同相通带增益 Av=+2 · 截止频率 fc≈159Hz", "中级",
        "使用单/双电源通用运放 LM358 搭建一阶有源低通滤波器：前级 R1=10kΩ 与 C1=100nF 决定截止频率 fc=1/(2πRC)≈159Hz，后级同相放大提供 +2 倍通带增益。",
        ["LM358", "100nF 电容", "10kΩ ×3", "DC VOLTMETER ×2"],
        ["LM358", "低通滤波器", "有源滤波", "运放"],
        "切换 SW1 在 1V / 3V 间变动，直流低频信号以 Av=+2 稳定通过，输出读数 2V / 6V。",
        "01-LM358有源低通.png",
        {"mode": "interactive", "actions": [(None, 0.2, 650), ((-2350.0, 100.0), 0.3, 650), ((-2350.0, 100.0), 0.3, 650)]},
    ),
    _mk(
        "ana-109-lm358-active-hpf", "lm358_hpf.pdsprj", build_lm358_hpf,
        "LM358 一阶有源高通滤波器", "隔直通交 · 截止频率与 RC 时间常数验证", "中级",
        "LM358 输入端串联 C1=10µF 隔直电容并经 R1=100kΩ 下拉接地，稳态直流输出被完全阻断，而输入阶跃跳变瞬间可通过高通网络并按 τ=RC 衰减。",
        ["LM358", "10µF 电容", "100kΩ", "10kΩ ×2", "DC VOLTMETER ×2"],
        ["LM358", "高通滤波器", "隔直通交", "有源滤波"],
        "切换 SW1 产生阶跃跳变，观察 VOUT 先跳变随后回落到 0V（隔直特性）。",
        "01-LM358有源高通.png",
        {"mode": "interactive", "actions": [(None, 0.2, 650), ((-2350.0, 100.0), 0.35, 650), ((-2350.0, 100.0), 0.35, 650)]},
    ),
    _mk(
        "ana-110-lm393-window-comp", "lm393_window_comp.pdsprj", build_lm393_window_comp,
        "LM393 双阈值窗口比较器", "1.5V~3.5V 正常窗口 · 超限 LED 双路报警", "中级",
        "两路开漏比较器 LM393 分别设定上限 3.5V 与下限 1.5V 阈值；当输入电压超出窗口范围时，对应红灯/黄灯亮起报警，处于窗口内时指示状态直观区分。",
        ["LM393 ×2", "LED-RED", "LED-YELLOW", "330Ω ×2", "DC VOLTMETER"],
        ["LM393", "窗口比较器", "电压监测", "双阈值"],
        "切换 SW1 在 2.5V（窗口内）与 4.5V（超上限）间变动，观察红灯状态翻转。",
        "01-LM393窗口比较器.png",
        {"mode": "interactive", "actions": [(None, 0.2, 650), ((-2500.0, 0.0), 0.25, 650), ((-2500.0, 0.0), 0.25, 650)]},
    ),
    _mk(
        "ana-111-lm386-audio-amp", "lm386_audio_amp.pdsprj", build_lm386_amp,
        "LM386 低电压音频功率放大器", "9V 单电源供电 · 内置 20 倍增益与隔直输出", "中级",
        "经典音频功放 LM386 单电源 9V 供电，输出端静态直流偏置约 VCC/2（≈4.5V），经 C1=220µF 隔直电容耦合到 8Ω 负载电阻 RL。",
        ["LM386", "220µF 电容", "10kΩ", "8Ω 负载", "DC VOLTMETER ×2"],
        ["LM386", "音频功放", "功率放大", "单电源"],
        "观察 V_DC 静态中点约 4.5V、V_LOAD 隔直后接近 0V；切换输入可见耦合瞬态。",
        "01-LM386音频功放.png",
        {"mode": "interactive", "actions": [(None, 0.2, 650), ((-2100.0, 100.0), 0.3, 650), ((-2100.0, 100.0), 0.3, 650)]},
    ),
    _mk(
        "ana-112-ne556-dual-timer", "ne556_astable.pdsprj", build_ne556_astable,
        "NE556 定时器多谐振荡闪灯", "10k/47k/10µF · ≈1.4Hz 方波驱动 LED", "入门",
        "使用双定时器芯片 NE556 的定时单元搭出经典无稳态多谐振荡器（R1=10kΩ、R2=47kΩ、C1=10µF，f≈1.4Hz），输出方波经 330Ω 限流驱动红灯周期闪烁。",
        ["NE556", "10kΩ", "47kΩ", "330Ω", "10µF", "10nF", "LED-RED"],
        ["NE556", "多谐振荡", "定时电路", "LED闪烁"],
        "运行后观察输出端 LED 以约 1.4Hz 频率规律闪烁。",
        "01-NE556多谐振荡.png",
        {"mode": "series", "steps": [0.0, 0.35, 0.35, 0.35, 0.35], "frame_ms": 380},
    ),
]


def main() -> None:
    parser = argparse.ArgumentParser(description="Build batch12 analog topology circuits")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("ids", nargs="*")
    args = parser.parse_args()
    master = cr.ensure_master()
    chosen = [s for s in SPECS if not args.ids or s["id"] in args.ids]
    for spec in chosen:
        cr.run_spec(spec, master=master, dry_run=args.dry_run, skip_existing=not args.force)


if __name__ == "__main__":
    main()
