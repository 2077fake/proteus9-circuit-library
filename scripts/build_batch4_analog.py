"""Batch #4: 8 Classic University Analog / Op-Amp / 555 / RC Exam Circuits (ana-04 .. ana-11).

  ana-04-opamp-noninverting  : LM741 Non-Inverting Amplifier (Av = +4, 1V/2V switchable)
  ana-05-opamp-adder         : LM741 Inverting Summing Amplifier (Vo = -(2V1 + V2))
  ana-06-opamp-subtractor    : LM741 Differential Subtractor (Vo = V2 - V1)
  ana-07-opamp-comparator    : LM741 Over-Voltage Comparator with Alarm LED
  ana-08-opamp-hysteresis    : LM741 Hysteresis (Schmitt) Comparator with Positive Feedback
  ana-09-555-schmitt         : NE555 Schmitt Trigger (Vt+ = 2/3 Vcc, Vt- = 1/3 Vcc)
  ana-10-bjt-ce-bias         : 2N2222 Common-Emitter Voltage-Divider Bias (Q-Point Voltmeters)
  ana-11-rc-charge-discharge : First-Order RC Charge/Discharge Transient (tau = RC = 1.0s)
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import circuit_runner as cr
from pds9_automatic_api.project.board import Board


def _lm741_dual_rails(board: Board, at: tuple[float, float] = (200.0, 0.0)) -> None:
    """Place LM741 U1 with clean +/-12V dual supply batteries B1/B2."""
    board.part(
        "LM741", "U1", "LM741", at=at, library="NATOA",
        labels={"COMPONENT ID": (120.0, 260.0), "COMPONENT VALUE": (120.0, -320.0)},
    )
    bx = at[0] - 700.0
    board.part("CELL", "B_VP", "12V", at=(bx, at[1] + 850.0), library="DEVICE",
               labels={"COMPONENT ID": (-200.0, 40.0), "COMPONENT VALUE": (-200.0, -80.0)})
    board.part("CELL", "B_VM", "12V", at=(bx, at[1] - 850.0), library="DEVICE",
               labels={"COMPONENT ID": (-200.0, 40.0), "COMPONENT VALUE": (-200.0, -80.0)})
    vp_t, vm_t = board.tip("U1", "V+"), board.tip("U1", "V-")
    board.link(("B_VP", "+"), ("U1", "V+"), points=[board.tip("B_VP", "+"), (vp_t[0], board.tip("B_VP", "+")[1]), vp_t])
    bm = board.tip("B_VP", "-")
    board.link_to("B_VP", "-", board.ground((bm[0], bm[1] - 150.0)), points=[bm, (bm[0], bm[1] - 150.0)])
    bp = board.tip("B_VM", "+")
    board.link_to("B_VM", "+", board.ground((bp[0], bp[1] + 150.0)), points=[bp, (bp[0], bp[1] + 150.0)])
    board.link(("B_VM", "-"), ("U1", "V-"), points=[board.tip("B_VM", "-"), (vm_t[0], board.tip("B_VM", "-")[1]), vm_t])


def _vm_to_gnd(board: Board, ref: str, val: str, at: tuple[float, float]) -> None:
    board.part("$IDC VOLTMETER", ref, val, at=at, library="SYSDVC")
    vm_m = board.tip(ref, "-")
    board.link_to(ref, "-", board.ground((vm_m[0], vm_m[1] - 200.0)), points=[vm_m, (vm_m[0], vm_m[1] - 200.0)])


# ---------------------------------------------------------------------------
# ana-04-opamp-noninverting
# ---------------------------------------------------------------------------
def build_ana04_noninverting(project: Path, *, blank: Path, master: Path) -> Path:
    """LM741 Non-Inverting Amplifier: R1=10k, Rf=30k -> Av = 1 + 3 = +4.0."""
    board, container = Board.on(project, blank=blank, template=master)
    _lm741_dual_rails(board, at=(200.0, 0.0))

    # Interactive input selector: SW1 switches between 1V (NC) and 2V (NO)
    board.part("CELL", "B1", "1V", at=(-2500.0, 450.0), library="DEVICE",
               labels={"COMPONENT ID": (-200.0, 40.0), "COMPONENT VALUE": (-200.0, -80.0)})
    board.part("CELL", "B2", "2V", at=(-2500.0, -250.0), library="DEVICE",
               labels={"COMPONENT ID": (-200.0, 40.0), "COMPONENT VALUE": (-200.0, -80.0)})
    for bref in ("B1", "B2"):
        bm = board.tip(bref, "-")
        board.link_to(bref, "-", board.ground((bm[0], bm[1] - 180.0)), points=[bm, (bm[0], bm[1] - 180.0)])

    board.part("SW-SPDT", "SW1", "1V/2V", at=(-1700.0, 100.0), rotation=180.0, library="ACTIVE",
               labels={"COMPONENT ID": (-80.0, 220.0), "COMPONENT VALUE": (-100.0, -240.0)})
    nc, no = board.tip("SW1", "NC"), board.tip("SW1", "NO")
    top_pin, bot_pin = ("NC", "NO") if nc[1] > no[1] else ("NO", "NC")
    tp, bp = board.tip("SW1", top_pin), board.tip("SW1", bot_pin)
    board.link(("B1", "+"), ("SW1", top_pin), points=[board.tip("B1", "+"), (-2500.0, tp[1]), tp])
    board.link(("B2", "+"), ("SW1", bot_pin), points=[board.tip("B2", "+"), (-2500.0, bp[1]), bp])

    # Feedback network: R1=10k to GND (placed cleanly right of VM1!), R2=30k from OP to -IP, RL=10k
    board.part("RESISTOR", "R1", "10k", at=(-950.0, -850.0), rotation=270.0, library="ASIMMDLS",
               labels={"COMPONENT ID": (110.0, 40.0), "COMPONENT VALUE": (110.0, -80.0)})
    r1_2 = board.tip("R1", "2")
    board.link_to("R1", "2", board.ground((r1_2[0], r1_2[1] - 200.0)), points=[r1_2, (r1_2[0], r1_2[1] - 200.0)])
    board.part("RESISTOR", "R2", "30k", at=(200.0, -1400.0), library="ASIMMDLS",
               labels={"COMPONENT ID": (-40.0, 120.0), "COMPONENT VALUE": (-40.0, -120.0)})
    board.part("RESISTOR", "R3", "10k", at=(1500.0, -550.0), rotation=270.0, library="ASIMMDLS",
               labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (120.0, -80.0)})
    r3_2 = board.tip("R3", "2")
    board.link_to("R3", "2", board.ground((r3_2[0], r3_2[1] - 200.0)), points=[r3_2, (r3_2[0], r3_2[1] - 200.0)])

    _vm_to_gnd(board, "VM1", "VIN", (-1500.0, -350.0))
    _vm_to_gnd(board, "VM2", "VOUT", (2150.0, -550.0))

    # Nodes
    in_pt = (-1500.0, 100.0)
    board.node(in_pt, [
        [board.tip("SW1", "COM"), in_pt],
        [board.tip("U1", "+IP"), in_pt],
        [board.tip("VM1", "+"), in_pt],
    ], [("SW1", "COM"), ("U1", "+IP"), ("VM1", "+")])

    fb_pt = (-650.0, -100.0)
    board.node(fb_pt, [
        [board.tip("U1", "-IP"), fb_pt],
        [board.tip("R1", "1"), (-950.0, -100.0), fb_pt],
        [board.tip("R2", "1"), (-650.0, -1400.0), fb_pt],
    ], [("U1", "-IP"), ("R1", "1"), ("R2", "1")])

    out_pt = (1500.0, 0.0)
    board.node(out_pt, [
        [board.tip("U1", "OP"), out_pt],
        [board.tip("R2", "2"), (1100.0, -1400.0), (1100.0, 0.0), out_pt],
        [board.tip("R3", "1"), out_pt],
        [board.tip("VM2", "+"), (2150.0, 0.0), out_pt],
    ], [("U1", "OP"), ("R2", "2"), ("R3", "1"), ("VM2", "+")])

    board.sync()
    board.save(container)
    return project


# ---------------------------------------------------------------------------
# ana-05-opamp-adder
# ---------------------------------------------------------------------------
def build_ana05_adder(project: Path, *, blank: Path, master: Path) -> Path:
    """LM741 Inverting Summing Amplifier: R1=10k, R2=20k, Rf=20k -> Vo = -(2*V1 + V2)."""
    board, container = Board.on(project, blank=blank, template=master)
    _lm741_dual_rails(board, at=(300.0, 0.0))

    pip = board.tip("U1", "+IP")
    board.link_to("U1", "+IP", board.ground((pip[0] - 200.0, pip[1] + 150.0)),
                  points=[pip, (pip[0] - 200.0, pip[1]), (pip[0] - 200.0, pip[1] + 150.0)])

    # V1 switchable between 1V and 2V via SW1; V2 fixed 2V
    board.part("CELL", "B1", "1V", at=(-2850.0, 500.0), library="DEVICE",
               labels={"COMPONENT ID": (-200.0, 40.0), "COMPONENT VALUE": (-200.0, -80.0)})
    board.part("CELL", "B2", "2V", at=(-2850.0, -50.0), library="DEVICE",
               labels={"COMPONENT ID": (-200.0, 40.0), "COMPONENT VALUE": (-200.0, -80.0)})
    board.part("CELL", "B3", "2V", at=(-2300.0, -700.0), library="DEVICE",
               labels={"COMPONENT ID": (-200.0, 40.0), "COMPONENT VALUE": (-200.0, -80.0)})
    for bref in ("B1", "B2", "B3"):
        bm = board.tip(bref, "-")
        board.link_to(bref, "-", board.ground((bm[0], bm[1] - 180.0)), points=[bm, (bm[0], bm[1] - 180.0)])

    board.part("SW-SPDT", "SW1", "V1", at=(-2050.0, 200.0), rotation=180.0, library="ACTIVE",
               labels={"COMPONENT ID": (-60.0, 220.0), "COMPONENT VALUE": (-60.0, -240.0)})
    nc, no = board.tip("SW1", "NC"), board.tip("SW1", "NO")
    top_pin, bot_pin = ("NC", "NO") if nc[1] > no[1] else ("NO", "NC")
    tp, bp = board.tip("SW1", top_pin), board.tip("SW1", bot_pin)
    board.link(("B1", "+"), ("SW1", top_pin), points=[board.tip("B1", "+"), (-2850.0, tp[1]), tp])
    board.link(("B2", "+"), ("SW1", bot_pin), points=[board.tip("B2", "+"), (-2850.0, bp[1]), bp])

    board.part("RESISTOR", "R1", "10k", at=(-1250.0, 200.0), library="ASIMMDLS",
               labels={"COMPONENT ID": (-40.0, 120.0), "COMPONENT VALUE": (-40.0, -120.0)})
    board.part("RESISTOR", "R2", "20k", at=(-1250.0, -450.0), library="ASIMMDLS",
               labels={"COMPONENT ID": (-40.0, 120.0), "COMPONENT VALUE": (-40.0, -120.0)})
    board.part("RESISTOR", "R3", "20k", at=(300.0, -1400.0), library="ASIMMDLS",
               labels={"COMPONENT ID": (-40.0, 120.0), "COMPONENT VALUE": (-40.0, -120.0)})
    board.part("RESISTOR", "R4", "10k", at=(1600.0, -550.0), rotation=270.0, library="ASIMMDLS",
               labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (120.0, -80.0)})
    r4_2 = board.tip("R4", "2")
    board.link_to("R4", "2", board.ground((r4_2[0], r4_2[1] - 200.0)), points=[r4_2, (r4_2[0], r4_2[1] - 200.0)])

    board.link(("SW1", "COM"), ("R1", "1"))
    b3_p, r2_1 = board.tip("B3", "+"), board.tip("R2", "1")
    board.link(("B3", "+"), ("R2", "1"), points=[b3_p, (-2300.0, r2_1[1]), r2_1])

    _vm_to_gnd(board, "VM1", "VOUT", (2250.0, -550.0))

    # Summing virtual-ground node (4 pins: R1.2 + R2.2 + U1.-IP + R3.1)
    sum_pt = (-700.0, -100.0)
    board.node(sum_pt, [
        [board.tip("R1", "2"), (-700.0, 200.0), sum_pt],
        [board.tip("R2", "2"), (-700.0, -450.0), sum_pt],
        [board.tip("U1", "-IP"), sum_pt],
        [board.tip("R3", "1"), (-700.0, -1400.0), sum_pt],
    ], [("R1", "2"), ("R2", "2"), ("U1", "-IP"), ("R3", "1")])

    out_pt = (1600.0, 0.0)
    board.node(out_pt, [
        [board.tip("U1", "OP"), out_pt],
        [board.tip("R3", "2"), (1200.0, -1400.0), (1200.0, 0.0), out_pt],
        [board.tip("R4", "1"), out_pt],
        [board.tip("VM1", "+"), (2250.0, 0.0), out_pt],
    ], [("U1", "OP"), ("R3", "2"), ("R4", "1"), ("VM1", "+")])

    board.sync()
    board.save(container)
    return project


# ---------------------------------------------------------------------------
# ana-06-opamp-subtractor
# ---------------------------------------------------------------------------
def build_ana06_subtractor(project: Path, *, blank: Path, master: Path) -> Path:
    """LM741 Differential Subtractor: R1=R2=R3=R4=10k -> Vo = V2 - V1."""
    board, container = Board.on(project, blank=blank, template=master)
    _lm741_dual_rails(board, at=(300.0, 0.0))

    # V1 = 3V fixed (inverting path); V2 switchable 5V / 1V (non-inverting path) -> Vo = +2V / -2V!
    board.part("CELL", "B1", "3V", at=(-2350.0, -300.0), library="DEVICE",
               labels={"COMPONENT ID": (-200.0, 40.0), "COMPONENT VALUE": (-200.0, -80.0)})
    board.part("CELL", "B2", "5V", at=(-2850.0, 550.0), library="DEVICE",
               labels={"COMPONENT ID": (-200.0, 40.0), "COMPONENT VALUE": (-200.0, -80.0)})
    board.part("CELL", "B3", "1V", at=(-2850.0, 50.0), library="DEVICE",
               labels={"COMPONENT ID": (-200.0, 40.0), "COMPONENT VALUE": (-200.0, -80.0)})
    for bref in ("B1", "B2", "B3"):
        bm = board.tip(bref, "-")
        board.link_to(bref, "-", board.ground((bm[0], bm[1] - 160.0)), points=[bm, (bm[0], bm[1] - 160.0)])

    board.part("SW-SPDT", "SW1", "V2", at=(-2050.0, 300.0), rotation=180.0, library="ACTIVE",
               labels={"COMPONENT ID": (-60.0, 220.0), "COMPONENT VALUE": (-60.0, -240.0)})
    nc, no = board.tip("SW1", "NC"), board.tip("SW1", "NO")
    top_pin, bot_pin = ("NC", "NO") if nc[1] > no[1] else ("NO", "NC")
    tp, bp = board.tip("SW1", top_pin), board.tip("SW1", bot_pin)
    board.link(("B2", "+"), ("SW1", top_pin), points=[board.tip("B2", "+"), (-2850.0, tp[1]), tp])
    board.link(("B3", "+"), ("SW1", bot_pin), points=[board.tip("B3", "+"), (-2850.0, bp[1]), bp])

    board.part("RESISTOR", "R1", "10k", at=(-1250.0, -100.0), library="ASIMMDLS",
               labels={"COMPONENT ID": (-40.0, 120.0), "COMPONENT VALUE": (-40.0, -120.0)})
    board.part("RESISTOR", "R2", "10k", at=(-1250.0, 300.0), library="ASIMMDLS",
               labels={"COMPONENT ID": (-40.0, 120.0), "COMPONENT VALUE": (-40.0, -120.0)})
    board.part("RESISTOR", "R3", "10k", at=(-700.0, 750.0), rotation=270.0, library="ASIMMDLS",
               labels={"COMPONENT ID": (-220.0, 40.0), "COMPONENT VALUE": (-220.0, -80.0)})
    r3_1 = board.tip("R3", "1")
    board.link_to("R3", "1", board.ground((r3_1[0], r3_1[1] + 150.0)), points=[r3_1, (r3_1[0], r3_1[1] + 150.0)])
    board.part("RESISTOR", "R4", "10k", at=(300.0, -1400.0), library="ASIMMDLS",
               labels={"COMPONENT ID": (-40.0, 120.0), "COMPONENT VALUE": (-40.0, -120.0)})

    b1_p, r1_1 = board.tip("B1", "+"), board.tip("R1", "1")
    board.link(("B1", "+"), ("R1", "1"), points=[b1_p, (-2350.0, r1_1[1]), r1_1])
    board.link(("SW1", "COM"), ("R2", "1"))

    _vm_to_gnd(board, "VM1", "VOUT", (2000.0, -550.0))

    # Nodes
    n_pos = (-700.0, 300.0)
    board.node(n_pos, [
        [board.tip("R2", "2"), n_pos],
        [board.tip("R3", "2"), n_pos],
        [board.tip("U1", "+IP"), (-700.0, 100.0), n_pos],
    ], [("R2", "2"), ("R3", "2"), ("U1", "+IP")])

    n_inv = (-600.0, -100.0)
    board.node(n_inv, [
        [board.tip("R1", "2"), n_inv],
        [board.tip("U1", "-IP"), n_inv],
        [board.tip("R4", "1"), (-600.0, -1400.0), n_inv],
    ], [("R1", "2"), ("U1", "-IP"), ("R4", "1")])

    out_pt = (1450.0, 0.0)
    board.node(out_pt, [
        [board.tip("U1", "OP"), out_pt],
        [board.tip("R4", "2"), (1450.0, -1400.0), out_pt],
        [board.tip("VM1", "+"), (2000.0, 0.0), out_pt],
    ], [("U1", "OP"), ("R4", "2"), ("VM1", "+")])

    board.sync()
    board.save(container)
    return project


# ---------------------------------------------------------------------------
# ana-07-opamp-comparator
# ---------------------------------------------------------------------------
def build_ana07_comparator(project: Path, *, blank: Path, master: Path) -> Path:
    """LM741 Over-Voltage Comparator (Vref = 3V; VIN = 5V -> Alarm LED ON, VIN = 1V -> OFF)."""
    board, container = Board.on(project, blank=blank, template=master)
    _lm741_dual_rails(board, at=(200.0, 0.0))

    # Vref = 3V on -IP; VIN switchable 5V (over-voltage) / 1V (normal) on +IP
    board.part("CELL", "B1", "5V", at=(-2450.0, 500.0), library="DEVICE",
               labels={"COMPONENT ID": (-200.0, 40.0), "COMPONENT VALUE": (-200.0, -80.0)})
    board.part("CELL", "B2", "1V", at=(-2450.0, -50.0), library="DEVICE",
               labels={"COMPONENT ID": (-200.0, 40.0), "COMPONENT VALUE": (-200.0, -80.0)})
    board.part("CELL", "B3", "3V", at=(-1200.0, -550.0), library="DEVICE",
               labels={"COMPONENT ID": (-200.0, 40.0), "COMPONENT VALUE": (-200.0, -80.0)})
    for bref in ("B1", "B2", "B3"):
        bm = board.tip(bref, "-")
        board.link_to(bref, "-", board.ground((bm[0], bm[1] - 180.0)), points=[bm, (bm[0], bm[1] - 180.0)])

    board.part("SW-SPDT", "SW1", "VIN", at=(-1650.0, 200.0), rotation=180.0, library="ACTIVE",
               labels={"COMPONENT ID": (-60.0, 220.0), "COMPONENT VALUE": (-60.0, -240.0)})
    nc, no = board.tip("SW1", "NC"), board.tip("SW1", "NO")
    top_pin, bot_pin = ("NC", "NO") if nc[1] > no[1] else ("NO", "NC")
    tp, bp = board.tip("SW1", top_pin), board.tip("SW1", bot_pin)
    board.link(("B1", "+"), ("SW1", top_pin), points=[board.tip("B1", "+"), (-2450.0, tp[1]), tp])
    board.link(("B2", "+"), ("SW1", bot_pin), points=[board.tip("B2", "+"), (-2450.0, bp[1]), bp])

    b3_p, u1_m = board.tip("B3", "+"), board.tip("U1", "-IP")
    board.link(("B3", "+"), ("U1", "-IP"), points=[b3_p, (-1200.0, u1_m[1]), u1_m])

    _vm_to_gnd(board, "VM1", "VIN", (-1150.0, 650.0))
    _vm_to_gnd(board, "VM2", "VOUT", (1500.0, -550.0))

    # Red Over-Voltage Alarm LED: R1=1k + LED-RED
    board.part("RESISTOR", "R1", "1k", at=(2050.0, 0.0), library="ASIMMDLS",
               labels={"COMPONENT ID": (-40.0, 120.0), "COMPONENT VALUE": (-40.0, -120.0)})
    board.part("LED-RED", "D1", "ALARM", at=(2650.0, -400.0), rotation=180.0, library="ACTIVE",
               labels={"COMPONENT ID": (160.0, 40.0)})
    r1_2, d1_a = board.tip("R1", "2"), board.tip("D1", "A")
    board.link(("R1", "2"), ("D1", "A"), points=[r1_2, (d1_a[0], r1_2[1]), d1_a])
    d1_k = board.tip("D1", "K")
    board.link_to("D1", "K", board.ground((d1_k[0], d1_k[1] - 200.0)), points=[d1_k, (d1_k[0], d1_k[1] - 200.0)])

    # Nodes
    in_pt = (-1150.0, 100.0)
    board.node(in_pt, [
        [board.tip("SW1", "COM"), (-1150.0, 200.0), in_pt],
        [board.tip("U1", "+IP"), in_pt],
        [board.tip("VM1", "+"), (-1150.0, 950.0), (-900.0, 950.0), (-900.0, 100.0), in_pt],
    ], [("SW1", "COM"), ("U1", "+IP"), ("VM1", "+")])

    out_pt = (1500.0, 0.0)
    board.node(out_pt, [
        [board.tip("U1", "OP"), out_pt],
        [board.tip("VM2", "+"), out_pt],
        [board.tip("R1", "1"), out_pt],
    ], [("U1", "OP"), ("VM2", "+"), ("R1", "1")])

    board.sync()
    board.save(container)
    return project


# ---------------------------------------------------------------------------
# ana-08-opamp-hysteresis
# ---------------------------------------------------------------------------
def build_ana08_hysteresis(project: Path, *, blank: Path, master: Path) -> Path:
    """LM741 Inverting Hysteresis Comparator (Positive feedback R1=10k, R2=20k -> Ut=+/-3.7V)."""
    board, container = Board.on(project, blank=blank, template=master)
    _lm741_dual_rails(board, at=(200.0, 0.0))

    # Input VIN switchable between +5V (> +Ut -> Vo=-10.6V) and -5V (< -Ut -> Vo=+10.9V)
    board.part("CELL", "B1", "5V", at=(-2450.0, 400.0), library="DEVICE",
               labels={"COMPONENT ID": (-200.0, 40.0), "COMPONENT VALUE": (-200.0, -80.0)})
    board.part("CELL", "B2", "5V", at=(-2450.0, -450.0), library="DEVICE",
               labels={"COMPONENT ID": (-200.0, 40.0), "COMPONENT VALUE": (-200.0, -80.0)})
    b1_m = board.tip("B1", "-")
    board.link_to("B1", "-", board.ground((b1_m[0], b1_m[1] - 150.0)), points=[b1_m, (b1_m[0], b1_m[1] - 150.0)])
    # B2 wired inverted (+ to GND, - is -5V!)
    b2_p = board.tip("B2", "+")
    board.link_to("B2", "+", board.ground((b2_p[0], b2_p[1] + 150.0)), points=[b2_p, (b2_p[0], b2_p[1] + 150.0)])

    board.part("SW-SPDT", "SW1", "+5V/-5V", at=(-1650.0, -100.0), rotation=180.0, library="ACTIVE",
               labels={"COMPONENT ID": (-80.0, 220.0), "COMPONENT VALUE": (-140.0, -240.0)})
    nc, no = board.tip("SW1", "NC"), board.tip("SW1", "NO")
    top_pin, bot_pin = ("NC", "NO") if nc[1] > no[1] else ("NO", "NC")
    tp, bp = board.tip("SW1", top_pin), board.tip("SW1", bot_pin)
    board.link(("B1", "+"), ("SW1", top_pin), points=[board.tip("B1", "+"), (-2450.0, tp[1]), tp])
    board.link(("B2", "-"), ("SW1", bot_pin), points=[board.tip("B2", "-"), (-2450.0, -850.0), (-2100.0, -850.0), (-2100.0, bp[1]), bp])

    # Positive feedback network on +IP: R1=10k to GND, R2=20k to OP
    board.part("RESISTOR", "R1", "10k", at=(-1050.0, 650.0), rotation=270.0, library="ASIMMDLS",
               labels={"COMPONENT ID": (-220.0, 40.0), "COMPONENT VALUE": (-220.0, -80.0)})
    r1_1 = board.tip("R1", "1")
    board.link_to("R1", "1", board.ground((r1_1[0], r1_1[1] + 150.0)), points=[r1_1, (r1_1[0], r1_1[1] + 150.0)])
    board.part("RESISTOR", "R2", "20k", at=(200.0, 1400.0), library="ASIMMDLS",
               labels={"COMPONENT ID": (-40.0, 120.0), "COMPONENT VALUE": (-40.0, -120.0)})

    board.part("RESISTOR", "R3", "1k", at=(2050.0, 0.0), library="ASIMMDLS",
               labels={"COMPONENT ID": (-40.0, 120.0), "COMPONENT VALUE": (-40.0, -120.0)})
    board.part("LED-GREEN", "D1", "HIGH", at=(2650.0, -400.0), rotation=180.0, library="ACTIVE",
               labels={"COMPONENT ID": (160.0, 40.0)})
    r3_2, d1_a = board.tip("R3", "2"), board.tip("D1", "A")
    board.link(("R3", "2"), ("D1", "A"), points=[r3_2, (d1_a[0], r3_2[1]), d1_a])
    d1_k = board.tip("D1", "K")
    board.link_to("D1", "K", board.ground((d1_k[0], d1_k[1] - 200.0)), points=[d1_k, (d1_k[0], d1_k[1] - 200.0)])

    _vm_to_gnd(board, "VM1", "VIN", (-1150.0, -600.0))
    _vm_to_gnd(board, "VM2", "VOUT", (1500.0, -550.0))

    # Nodes
    in_pt = (-1150.0, -100.0)
    board.node(in_pt, [
        [board.tip("SW1", "COM"), in_pt],
        [board.tip("U1", "-IP"), in_pt],
        [board.tip("VM1", "+"), in_pt],
    ], [("SW1", "COM"), ("U1", "-IP"), ("VM1", "+")])

    pf_pt = (-650.0, 100.0)
    board.node(pf_pt, [
        [board.tip("U1", "+IP"), pf_pt],
        [board.tip("R1", "2"), (-1050.0, 100.0), pf_pt],
        [board.tip("R2", "1"), (-650.0, 1400.0), pf_pt],
    ], [("U1", "+IP"), ("R1", "2"), ("R2", "1")])

    out_pt = (1500.0, 0.0)
    board.node(out_pt, [
        [board.tip("U1", "OP"), out_pt],
        [board.tip("R2", "2"), (1500.0, 1400.0), out_pt],
        [board.tip("VM2", "+"), out_pt],
        [board.tip("R3", "1"), out_pt],
    ], [("U1", "OP"), ("R2", "2"), ("VM2", "+"), ("R3", "1")])

    board.sync()
    board.save(container)
    return project


# ---------------------------------------------------------------------------
# ana-09-555-schmitt
# ---------------------------------------------------------------------------
def build_ana09_555_schmitt(project: Path, *, blank: Path, master: Path) -> Path:
    """NE555 Schmitt Trigger (TR & TH tied: Vt- = 1.67V, Vt+ = 3.33V) with interactive 1V/4V input."""
    board, container = Board.on(project, blank=blank, template=master)

    board.part("NE555", "U1", "NE555", at=(200.0, 0.0), library="ANALOG",
               labels={"COMPONENT ID": (-120.0, 560.0), "COMPONENT VALUE": (-150.0, -640.0)})
    vcc_t, r_t, gnd_t, cv_t = board.tip("U1", "VCC"), board.tip("U1", "R"), board.tip("U1", "GND"), board.tip("U1", "CV")
    board.link_to("U1", "VCC", board.power((vcc_t[0], vcc_t[1] + 250.0), "VCC"), points=[vcc_t, (vcc_t[0], vcc_t[1] + 250.0)])
    board.link_to("U1", "R", board.power((r_t[0] - 200.0, r_t[1] + 250.0), "VCC"),
                  points=[r_t, (r_t[0] - 200.0, r_t[1]), (r_t[0] - 200.0, r_t[1] + 250.0)])
    board.link_to("U1", "GND", board.ground((gnd_t[0], gnd_t[1] - 250.0)), points=[gnd_t, (gnd_t[0], gnd_t[1] - 250.0)])

    board.part("CAPACITOR", "C1", "10nF", at=(-750.0, -150.0), library="ACTIVE",
               labels={"COMPONENT ID": (-220.0, 40.0), "COMPONENT VALUE": (-220.0, -80.0)})
    board.link(("U1", "CV"), ("C1", "1"), points=[cv_t, (board.tip("C1", "1")[0], cv_t[1]), board.tip("C1", "1")])
    c1_2 = board.tip("C1", "2")
    board.link_to("C1", "2", board.ground((c1_2[0], c1_2[1] - 180.0)), points=[c1_2, (c1_2[0], c1_2[1] - 180.0)])

    # Input 1V (below 1.67V -> Q=HIGH!) vs 4V (above 3.33V -> Q=LOW!)
    board.part("CELL", "B1", "1V", at=(-2550.0, -100.0), library="DEVICE",
               labels={"COMPONENT ID": (-200.0, 40.0), "COMPONENT VALUE": (-200.0, -80.0)})
    board.part("CELL", "B2", "4V", at=(-2550.0, -800.0), library="DEVICE",
               labels={"COMPONENT ID": (-200.0, 40.0), "COMPONENT VALUE": (-200.0, -80.0)})
    for bref in ("B1", "B2"):
        bm = board.tip(bref, "-")
        board.link_to(bref, "-", board.ground((bm[0], bm[1] - 160.0)), points=[bm, (bm[0], bm[1] - 160.0)])

    board.part("SW-SPDT", "SW1", "1V/4V", at=(-1750.0, -400.0), rotation=180.0, library="ACTIVE",
               labels={"COMPONENT ID": (-80.0, 220.0), "COMPONENT VALUE": (-100.0, -240.0)})
    nc, no = board.tip("SW1", "NC"), board.tip("SW1", "NO")
    top_pin, bot_pin = ("NC", "NO") if nc[1] > no[1] else ("NO", "NC")
    tp, bp = board.tip("SW1", top_pin), board.tip("SW1", bot_pin)
    board.link(("B1", "+"), ("SW1", top_pin), points=[board.tip("B1", "+"), (-2550.0, tp[1]), tp])
    board.link(("B2", "+"), ("SW1", bot_pin), points=[board.tip("B2", "+"), (-2550.0, bp[1]), bp])

    _vm_to_gnd(board, "VM1", "VIN", (-1250.0, -900.0))
    _vm_to_gnd(board, "VM2", "VOUT", (1450.0, -450.0))

    board.part("RESISTOR", "R1", "330", at=(1950.0, 400.0), library="ASIMMDLS",
               labels={"COMPONENT ID": (-40.0, 120.0), "COMPONENT VALUE": (-40.0, -120.0)})
    board.part("LED-GREEN", "D1", "OUT", at=(2550.0, 50.0), rotation=180.0, library="ACTIVE",
               labels={"COMPONENT ID": (150.0, 40.0)})
    r1_2, d1_a = board.tip("R1", "2"), board.tip("D1", "A")
    board.link(("R1", "2"), ("D1", "A"), points=[r1_2, (d1_a[0], r1_2[1]), d1_a])
    d1_k = board.tip("D1", "K")
    board.link_to("D1", "K", board.ground((d1_k[0], d1_k[1] - 200.0)), points=[d1_k, (d1_k[0], d1_k[1] - 200.0)])

    # Schmitt input node tying SW1.COM + VM1.+ + U1.TR + U1.TH (4 pins!)
    in_pt = (-1250.0, -400.0)
    th_t = board.tip("U1", "TH")
    board.node(in_pt, [
        [board.tip("SW1", "COM"), in_pt],
        [board.tip("VM1", "+"), in_pt],
        [board.tip("U1", "TR"), in_pt],
        [th_t, (1000.0, th_t[1]), (1000.0, -1250.0), (-900.0, -1250.0), (-900.0, -400.0), in_pt],
    ], [("SW1", "COM"), ("VM1", "+"), ("U1", "TR"), ("U1", "TH")])

    out_pt = (1450.0, 400.0)
    board.node(out_pt, [
        [board.tip("U1", "Q"), out_pt],
        [board.tip("VM2", "+"), out_pt],
        [board.tip("R1", "1"), out_pt],
    ], [("U1", "Q"), ("VM2", "+"), ("R1", "1")])

    board.sync()
    board.save(container)
    return project


# ---------------------------------------------------------------------------
# ana-10-bjt-ce-bias
# ---------------------------------------------------------------------------
def build_ana10_bjt_ce_bias(project: Path, *, blank: Path, master: Path) -> Path:
    """2N2222 Common-Emitter Voltage-Divider Bias Amplifier with VB/VE/VC Q-point voltmeters."""
    board, container = Board.on(project, blank=blank, template=master)

    # 12V VCC battery on far left feeding top rail (y = 1100)
    board.part("CELL", "B1", "12V", at=(-2150.0, 200.0), library="DEVICE",
               labels={"COMPONENT ID": (-200.0, 40.0), "COMPONENT VALUE": (-200.0, -80.0)})
    b1_m = board.tip("B1", "-")
    board.link_to("B1", "-", board.ground((b1_m[0], b1_m[1] - 350.0)), points=[b1_m, (b1_m[0], b1_m[1] - 350.0)])

    # Divider R1=33k, R2=10k; Collector Rc=2.2k; Emitter Re=1k
    board.part("RESISTOR", "R1", "33k", at=(-1000.0, 600.0), rotation=270.0, library="ASIMMDLS",
               labels={"COMPONENT ID": (-220.0, 40.0), "COMPONENT VALUE": (-220.0, -80.0)})
    board.part("RESISTOR", "R2", "10k", at=(-1000.0, -600.0), rotation=270.0, library="ASIMMDLS",
               labels={"COMPONENT ID": (-220.0, 40.0), "COMPONENT VALUE": (-220.0, -80.0)})
    r2_2 = board.tip("R2", "2")
    board.link_to("R2", "2", board.ground((r2_2[0], r2_2[1] - 200.0)), points=[r2_2, (r2_2[0], r2_2[1] - 200.0)])

    board.part("2N2222", "Q1", "2N2222", at=(200.0, 0.0),
               labels={"COMPONENT ID": (220.0, 80.0), "COMPONENT VALUE": (220.0, -80.0)})
    board.part("RESISTOR", "R3", "2.2k", at=(300.0, 650.0), rotation=270.0, library="ASIMMDLS",
               labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (120.0, -80.0)})
    board.part("RESISTOR", "R4", "1k", at=(300.0, -700.0), rotation=270.0, library="ASIMMDLS",
               labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (120.0, -80.0)})
    r4_2 = board.tip("R4", "2")
    board.link_to("R4", "2", board.ground((r4_2[0], r4_2[1] - 200.0)), points=[r4_2, (r4_2[0], r4_2[1] - 200.0)])

    # Three DC voltmeters measuring exact Q-point: VB, VC, VE!
    _vm_to_gnd(board, "VM_B", "VB", (-1550.0, -550.0))
    _vm_to_gnd(board, "VM_C", "VC", (1250.0, 100.0))
    _vm_to_gnd(board, "VM_E", "VE", (1250.0, -800.0))

    # Top +12V rail node: B1.+ + R1.1 + R3.1
    top_pt = (-1000.0, 1100.0)
    board.node(top_pt, [
        [board.tip("B1", "+"), (-2150.0, 1100.0), top_pt],
        [board.tip("R1", "1"), top_pt],
        [board.tip("R3", "1"), (300.0, 1100.0), top_pt],
    ], [("B1", "+"), ("R1", "1"), ("R3", "1")])

    # Base node (4 pins: R1.2 + R2.1 + Q1.B + VM_B.+)
    vb_pt = (-1000.0, 0.0)
    board.node(vb_pt, [
        [board.tip("R1", "2"), vb_pt],
        [board.tip("R2", "1"), vb_pt],
        [board.tip("Q1", "B"), vb_pt],
        [board.tip("VM_B", "+"), (-1550.0, 0.0), vb_pt],
    ], [("R1", "2"), ("R2", "1"), ("Q1", "B"), ("VM_B", "+")])

    # Collector node: R3.2 + Q1.C + VM_C.+
    vc_pt = (300.0, 350.0)
    board.node(vc_pt, [
        [board.tip("R3", "2"), vc_pt],
        [board.tip("Q1", "C"), vc_pt],
        [board.tip("VM_C", "+"), (1250.0, 350.0), vc_pt],
    ], [("R3", "2"), ("Q1", "C"), ("VM_C", "+")])

    # Emitter node: Q1.E + R4.1 + VM_E.+
    ve_pt = (300.0, -350.0)
    board.node(ve_pt, [
        [board.tip("Q1", "E"), ve_pt],
        [board.tip("R4", "1"), ve_pt],
        [board.tip("VM_E", "+"), (1250.0, -350.0), ve_pt],
    ], [("Q1", "E"), ("R4", "1"), ("VM_E", "+")])

    board.sync()
    board.save(container)
    return project


# ---------------------------------------------------------------------------
# ana-11-rc-charge-discharge
# ---------------------------------------------------------------------------
def build_ana11_rc_transient(project: Path, *, blank: Path, master: Path) -> Path:
    """First-order RC circuit (Vs=10V, R=100k, C=10uF -> tau=1.0s) with Charge/Discharge SPDT."""
    board, container = Board.on(project, blank=blank, template=master)

    board.part("CELL", "B1", "10V", at=(-1950.0, 0.0), library="DEVICE",
               labels={"COMPONENT ID": (-200.0, 40.0), "COMPONENT VALUE": (-200.0, -80.0)})
    b1_m = board.tip("B1", "-")
    board.link_to("B1", "-", board.ground((b1_m[0], b1_m[1] - 250.0)), points=[b1_m, (b1_m[0], b1_m[1] - 250.0)])

    # SPDT SW1: default NC connects to 10V (charging!), toggling NO connects to GND (discharging!)
    board.part("SW-SPDT", "SW1", "CHG/DIS", at=(-1050.0, 200.0), rotation=180.0, library="ACTIVE",
               labels={"COMPONENT ID": (-80.0, 220.0), "COMPONENT VALUE": (-140.0, -240.0)})
    nc, no = board.tip("SW1", "NC"), board.tip("SW1", "NO")
    top_pin, bot_pin = ("NC", "NO") if nc[1] > no[1] else ("NO", "NC")
    tp, bp = board.tip("SW1", top_pin), board.tip("SW1", bot_pin)
    board.link(("B1", "+"), ("SW1", top_pin), points=[board.tip("B1", "+"), (-1950.0, tp[1]), tp])
    board.link_to("SW1", bot_pin, board.ground((bp[0] - 150.0, bp[1] - 350.0)),
                  points=[bp, (bp[0] - 150.0, bp[1]), (bp[0] - 150.0, bp[1] - 350.0)])

    board.part("RESISTOR", "R1", "100k", at=(-100.0, 200.0), library="ASIMMDLS",
               labels={"COMPONENT ID": (-40.0, 120.0), "COMPONENT VALUE": (-40.0, -120.0)})
    board.link(("SW1", "COM"), ("R1", "1"))

    board.part("CAPACITOR", "C1", "10uF", at=(700.0, -250.0), library="ACTIVE",
               labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (120.0, -80.0)})
    c1_2 = board.tip("C1", "2")
    board.link_to("C1", "2", board.ground((c1_2[0], c1_2[1] - 200.0)), points=[c1_2, (c1_2[0], c1_2[1] - 200.0)])

    _vm_to_gnd(board, "VM1", "VC", (1450.0, -250.0))

    vc_pt = (700.0, 200.0)
    board.node(vc_pt, [
        [board.tip("R1", "2"), vc_pt],
        [board.tip("C1", "1"), vc_pt],
        [board.tip("VM1", "+"), (1450.0, 200.0), vc_pt],
    ], [("R1", "2"), ("C1", "1"), ("VM1", "+")])

    board.sync()
    board.save(container)
    return project


# ---------------------------------------------------------------------------
# Specs & Manifests
# ---------------------------------------------------------------------------
SPECS = [
    {
        "id": "ana-04-opamp-noninverting",
        "filename": "opamp_noninverting_lm741.pdsprj",
        "builder": build_ana04_noninverting,
        "sim_shots": [("01-同相比例放大4倍.png", 0.3)],
        "anim": {
            "mode": "interactive",
            "actions": [
                (None, 0.25, 1100),
                ((-1700.0, 100.0), 0.35, 1100),   # Toggle 1V -> 2V => +4.00V -> +8.00V
                ((-1700.0, 100.0), 0.35, 1100),   # Toggle back 2V -> 1V => +4.00V
            ],
        },
        "manifest": {
            "id": "ana-04-opamp-noninverting",
            "proteusVersion": "Proteus 9.1 SP2 (Build 42460)",
            "updated": "2026-12-30",
            "title": "LM741 同相比例运算放大电路（Av = +4）",
            "subtitle": "模电运放线性应用必考母题 · 电压串联负反馈 + 双表直读",
            "category": "analog-555",
            "difficulty": "入门",
            "summary": "高校《模拟电子技术》运放基础必考电路：以 LM741 搭建同相比例放大器（R1=10kΩ, Rf=30kΩ, Av = 1 + Rf/R1 = +4.0），配备单刀双掷切换开关在 1V 与 2V 输入之间实时切换，双 DC 电压表直读验证 +4.00V 与 +8.00V 线性放大。",
            "highlights": [
                "高输入电阻、低输出电阻的典型电压串联负反馈拓扑",
                "实操动图一键切换 1.00V→+4.00V 与 2.00V→+8.00V，与反相放大器形成直观对照"
            ],
            "components": ["LM741", "R1=10kΩ", "Rf=30kΩ", "RL=10kΩ", "SW-SPDT", "DC VOLTMETER ×2"],
            "tags": ["LM741", "同相放大", "运算放大器", "模拟电子技术", "高校考题"],
            "usageNote": "运行后点击左侧 SW1 开关可在 1V / 2V 输入间切换，观察 VOUT 精确放大 4 倍。",
            "coverIndex": 0,
            "images": [{"file": "01-同相比例放大4倍.png", "label": "同相比例放大器实时双电压表读数"}],
        },
    },
    {
        "id": "ana-05-opamp-adder",
        "filename": "opamp_inverting_adder.pdsprj",
        "builder": build_ana05_adder,
        "sim_shots": [("01-反相求和运算.png", 0.3)],
        "anim": {
            "mode": "interactive",
            "actions": [
                (None, 0.25, 1100),
                ((-2050.0, 200.0), 0.35, 1100),   # Toggle V1: 1V <-> 2V => Vo: -4.00V <-> -6.00V
                ((-2050.0, 200.0), 0.35, 1100),
            ],
        },
        "manifest": {
            "id": "ana-05-opamp-adder",
            "proteusVersion": "Proteus 9.1 SP2 (Build 42460)",
            "updated": "2026-12-30",
            "title": "LM741 反相求和运算电路（加权模拟加法器）",
            "subtitle": "模电信号运算必考题 · Vo = -(2V1 + V2) 虚地法验证",
            "category": "analog-555",
            "difficulty": "中级",
            "summary": "高校《模拟电子技术》运算电路高频考题：利用运放反相端虚地特性，令 R1=10kΩ、R2=20kΩ、Rf=20kΩ，实现精确加权求和 Vo = -(2V1 + V2)；通过 SW1 切换 V1 在 1V / 2V 之间变化（V2=2V），输出电压表实时验证 -4.00V 与 -6.00V。",
            "highlights": [
                "直观演示不同权重的模拟量线性叠加（比例系数分别为 -2 与 -1）",
                "实操动图切换输入即刻看到输出在 -4.00V 与 -6.00V 间精确跳变"
            ],
            "components": ["LM741", "R1=10kΩ", "R2=20kΩ", "Rf=20kΩ", "SW-SPDT", "DC VOLTMETER"],
            "tags": ["LM741", "求和电路", "模拟加法器", "虚地", "高校考题"],
            "usageNote": "运行后点击 SW1 切换 V1（1V / 2V），验证输出 Vo = -(2V1 + V2)。",
            "coverIndex": 0,
            "images": [{"file": "01-反相求和运算.png", "label": "反相求和电路输出电压实测"}],
        },
    },
    {
        "id": "ana-06-opamp-subtractor",
        "filename": "opamp_diff_subtractor.pdsprj",
        "builder": build_ana06_subtractor,
        "sim_shots": [("01-差分减法运算.png", 0.3)],
        "anim": {
            "mode": "interactive",
            "actions": [
                (None, 0.25, 1100),
                ((-2050.0, 300.0), 0.35, 1100),   # Toggle V2: 5V <-> 1V against V1=3V => +2.00V <-> -2.00V
                ((-2050.0, 300.0), 0.35, 1100),
            ],
        },
        "manifest": {
            "id": "ana-06-opamp-subtractor",
            "proteusVersion": "Proteus 9.1 SP2 (Build 42460)",
            "updated": "2026-12-30",
            "title": "LM741 差分减法运算电路（Vo = V2 - V1）",
            "subtitle": "模电传感器电桥调理核心考题 · 四等阻对称差分放大",
            "category": "analog-555",
            "difficulty": "中级",
            "summary": "高校《模拟电子技术》减法电路与传感器电桥放大必考拓扑：采用四只 10kΩ 匹配电阻构成对称差分放大器（Vo = V2 - V1），固定 V1 = 3V，通过 SW1 切换 V2 在 5V 与 1V 之间变化，电压表直观呈现 +2.00V 与 -2.00V 双极性差分输出。",
            "highlights": [
                "精准验证电阻平衡条件 R1/Rf = R2/R3 下的共模抑制与纯净差模相减",
                "实操动图切换 V2=5V / 1V，电压表在 +2.00V 与 -2.00V 间精确翻转极性"
            ],
            "components": ["LM741", "10kΩ ×4", "SW-SPDT", "DC VOLTMETER"],
            "tags": ["LM741", "减法电路", "差分放大", "电桥调理", "高校考题"],
            "usageNote": "运行后点击 SW1 切换 V2（5V 或 1V），观察 VOUT 在 +2.00V 与 -2.00V 间切换。",
            "coverIndex": 0,
            "images": [{"file": "01-差分减法运算.png", "label": "四等阻差分减法器输出电压实测"}],
        },
    },
    {
        "id": "ana-07-opamp-comparator",
        "filename": "opamp_voltage_comparator.pdsprj",
        "builder": build_ana07_comparator,
        "sim_shots": [("01-过压比较报警.png", 0.3)],
        "anim": {
            "mode": "interactive",
            "actions": [
                (None, 0.25, 1100),
                ((-1650.0, 200.0), 0.35, 1100),   # Toggle VIN: 5V (>3V ALARM ON) <-> 1V (<3V ALARM OFF)
                ((-1650.0, 200.0), 0.35, 1100),
            ],
        },
        "manifest": {
            "id": "ana-07-opamp-comparator",
            "proteusVersion": "Proteus 9.1 SP2 (Build 42460)",
            "updated": "2026-12-30",
            "title": "LM741 单门限过压电压比较器（红灯报警）",
            "subtitle": "模电运放非线性应用高频考题 · Vref = 3.0V 阈值判别",
            "category": "analog-555",
            "difficulty": "入门",
            "summary": "高校《模拟电子技术》电压比较器基础必考题：LM741 工作于开环非线性区，反相端接 3.0V 基准电压 Vref，同相端通过 SW1 切换 5V（过压）与 1V（正常）；当 VIN > 3V 时输出饱和至 +10.8V 点亮红色报警灯，低于阈值则翻负熄灭。",
            "highlights": [
                "直观看懂运放开环饱和区输出特性（±10.8V 轨压）与单门限过压报警应用",
                "实操动图切换 5V / 1V 实时触发红灯亮灭与输出正负饱和翻转"
            ],
            "components": ["LM741", "SW-SPDT", "LED-RED", "1kΩ", "DC VOLTMETER ×2"],
            "tags": ["LM741", "电压比较器", "过压报警", "非线性区", "高校考题"],
            "usageNote": "运行后点击 SW1 在 5V（过压报警）与 1V（正常）之间切换，观察红灯与 VOUT 跳变。",
            "coverIndex": 0,
            "images": [{"file": "01-过压比较报警.png", "label": "过压比较器阈值判别实测"}],
        },
    },
    {
        "id": "ana-08-opamp-hysteresis",
        "filename": "opamp_hysteresis_schmitt.pdsprj",
        "builder": build_ana08_hysteresis,
        "sim_shots": [("01-滞回比较器翻转.png", 0.3)],
        "anim": {
            "mode": "interactive",
            "actions": [
                (None, 0.25, 1100),
                ((-1650.0, -100.0), 0.35, 1100),  # Toggle +5V <-> -5V across +/-3.7V hysteresis thresholds!
                ((-1650.0, -100.0), 0.35, 1100),
            ],
        },
        "manifest": {
            "id": "ana-08-opamp-hysteresis",
            "proteusVersion": "Proteus 9.1 SP2 (Build 42460)",
            "updated": "2026-12-30",
            "title": "LM741 反相滞回比较器（双门限施密特触发器）",
            "subtitle": "模电考研高频压轴考点 · 正反馈双门限 Ut = ±R1/(R1+R2)·Uz",
            "category": "analog-555",
            "difficulty": "进阶",
            "summary": "高校《模拟电子技术》期末与考研必考的滞回电压比较器：在 LM741 同相端引入由 R1=10kΩ、R2=20kΩ 组成的正反馈网络，产生对称双门限电压 Ut± ≈ ±3.6V（回差 ΔUt ≈ 7.2V），具备极强抗噪声抖动能力；切换 +5V / -5V 输入即可实时验证反相翻转与绿灯状态。",
            "highlights": [
                "正反馈滞回拓扑标准教科书电路，清晰验证反相传输特性（VIN>+Ut 输出负饱和，VIN<-Ut 输出正饱和）",
                "实操动图切换 ±5V 输入实时呈现输出正负翻转与绿灯亮灭"
            ],
            "components": ["LM741", "R1=10kΩ", "R2=20kΩ", "SW-SPDT", "LED-GREEN", "DC VOLTMETER ×2"],
            "tags": ["LM741", "滞回比较器", "施密特触发器", "正反馈", "考研高频"],
            "usageNote": "运行后点击 SW1 在 +5V 与 -5V 间切换，观察反相滞回翻转与 VOUT 电压表。",
            "coverIndex": 0,
            "images": [{"file": "01-滞回比较器翻转.png", "label": "滞回比较器正反馈双门限实测"}],
        },
    },
    {
        "id": "ana-09-555-schmitt",
        "filename": "ne555_schmitt_trigger.pdsprj",
        "builder": build_ana09_555_schmitt,
        "sim_shots": [("01-555施密特触发器.png", 0.3)],
        "anim": {
            "mode": "interactive",
            "actions": [
                (None, 0.25, 1100),
                ((-1750.0, -400.0), 0.35, 1100),  # Toggle 1V (<1.67V -> HIGH) <-> 4V (>3.33V -> LOW)
                ((-1750.0, -400.0), 0.35, 1100),
            ],
        },
        "manifest": {
            "id": "ana-09-555-schmitt",
            "proteusVersion": "Proteus 9.1 SP2 (Build 42460)",
            "updated": "2026-12-30",
            "title": "NE555 施密特触发器（双阈值波形整形电路）",
            "subtitle": "数电 555 三大经典应用全补齐 · Vt+ = 3.33V / Vt- = 1.67V",
            "category": "analog-555",
            "difficulty": "入门",
            "summary": "高校《数字电子技术》555 定时器三大必考应用（多谐/单稳态/施密特）收官之作：将 NE555 的 2 脚（TR）与 6 脚（TH）短接作为输入端，天然形成正向阈值 2/3 VCC（3.33V）与负向阈值 1/3 VCC（1.67V）的回差滞回特性；通过 SW1 切换 1V / 4V 输入即可实时验证反相施密特翻转。",
            "highlights": [
                "至此本库集齐 NE555 多谐振荡器 + 单稳态触发器 + 施密特触发器全部三大教材母题",
                "双电压表直读 VIN 与 VOUT，切换 1V（<1.67V 绿灯亮）与 4V（>3.33V 绿灯灭）清晰直观"
            ],
            "components": ["NE555", "C1=10nF", "SW-SPDT", "LED-GREEN", "330Ω", "DC VOLTMETER ×2"],
            "tags": ["NE555", "施密特触发器", "波形整形", "回差电压", "高校考题"],
            "usageNote": "运行后点击 SW1 在 1V 与 4V 间切换，验证 555 施密特触发器的双阈值反相输出。",
            "coverIndex": 0,
            "images": [{"file": "01-555施密特触发器.png", "label": "NE555 施密特触发器输入输出实测"}],
        },
    },
    {
        "id": "ana-10-bjt-ce-bias",
        "filename": "bjt_ce_divider_bias.pdsprj",
        "builder": build_ana10_bjt_ce_bias,
        "sim_shots": [("01-共射极静态工作点实测.png", 0.3)],
        "manifest": {
            "id": "ana-10-bjt-ce-bias",
            "proteusVersion": "Proteus 9.1 SP2 (Build 42460)",
            "updated": "2026-12-30",
            "title": "2N2222 共射极分压式偏置放大电路（静态工作点 Q 实测）",
            "subtitle": "模电三极管章节必考母题 · 三路 DC 电压表直读 VB / VE / VC",
            "category": "analog-555",
            "difficulty": "入门",
            "summary": "高校《模拟电子技术》双极型三极管静态分析必考母题：以 2N2222 搭建典型分压式射极偏置电路（VCC=12V, RB1=33kΩ, RB2=10kΩ, RC=2.2kΩ, RE=1kΩ），接入三只 DC 电压表分别直读基极 VB、发射极 VE、集电极 VC，一目了然验证 VBE ≈ 0.7V 且 VCE > 1V 的放大区静态工作点。",
            "highlights": [
                "三路电压表直接对应期末计算题的三大必求量：VB、VE、VC（进而得 IE、IC、VCE）",
                "可任意修改 RB1/RB2/RC/RE 观察晶体管从放大区进入饱和区或截止区的边界变化"
            ],
            "components": ["2N2222", "33kΩ", "10kΩ", "2.2kΩ", "1kΩ", "12V CELL", "DC VOLTMETER ×3"],
            "tags": ["2N2222", "共射极放大", "静态工作点", "分压偏置", "高校考题"],
            "usageNote": "纯硬件静态实测电路，运行后直接读取三只电压表的 VB、VE、VC 数值即可对照手算结果。",
            "coverIndex": 0,
            "images": [{"file": "01-共射极静态工作点实测.png", "label": "三路电压表实时读取放大区静态工作点 VB / VE / VC"}],
        },
    },
    {
        "id": "ana-11-rc-charge-discharge",
        "filename": "rc_first_order_transient.pdsprj",
        "builder": build_ana11_rc_transient,
        "sim_shots": [("01-RC充电过程.png", 1.0)],
        "anim": {
            "mode": "interactive",
            "actions": [
                (None, 0.20, 420),
                (None, 0.45, 420),
                (None, 0.55, 420),
                (None, 0.80, 500),
                ((-1050.0, 200.0), 0.30, 420),   # Flip SW1 -> Discharge to GND!
                (None, 0.55, 420),
                (None, 0.70, 500),
            ],
        },
        "manifest": {
            "id": "ana-11-rc-charge-discharge",
            "proteusVersion": "Proteus 9.1 SP2 (Build 42460)",
            "updated": "2026-12-30",
            "title": "一阶 RC 充放电动态响应电路（τ = RC = 1.0s）",
            "subtitle": "电路原理/考研一阶动态电路必考母题 · 零状态与零输入响应实测",
            "category": "analog-555",
            "difficulty": "入门",
            "summary": "高校《电路原理》一阶动态电路三要素法经典必考模型：10V 直流源经 R=100kΩ 对 C=10µF 充放电（时间常数 τ = RC = 1.00s），通过单刀双掷开关 SW1 在 10V 充电（零状态响应）与接地放电（零输入响应）间切换，电压表实时展现 1τ≈6.32V、2τ≈8.65V 与指数衰减全过程。",
            "highlights": [
                "精准对应考研“三要素法”公式 Vc(t) = 10(1 - e^-t) 与 Vc(t) = V0·e^-t",
                "实操动图完整录制电容指数攀升充电 + 拨动 SW1 后指数衰减放电的动态读数"
            ],
            "components": ["10V CELL", "SW-SPDT", "R1=100kΩ", "C1=10µF", "DC VOLTMETER"],
            "tags": ["RC充放电", "时间常数", "一阶电路", "电路原理", "高校考题"],
            "usageNote": "运行后默认开始 10V 充电，点击 SW1 切换至接地端即可实时观察电容指数放电过程。",
            "coverIndex": 0,
            "images": [{"file": "01-RC充电过程.png", "label": "一阶 RC 充放电电压实时读数（τ=1.0s）"}],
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
