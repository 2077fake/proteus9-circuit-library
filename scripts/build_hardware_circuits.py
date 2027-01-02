"""Build and live-simulate 4 hardware Proteus 9.1 circuits (Analog, Power, Motor).

Uses the local pds9_automatic_api engine to draw:
  1. ana-01-ne555-astable   : NE555 astable multivibrator with dual alternating LEDs
  2. ana-02-opamp-inverting : LM741 inverting amplifier (Av = -3) with dual DC voltmeters
  3. pwr-01-7805-regulator  : 7805 12V -> 5.00V linear regulator with dual DC voltmeters
  4. ifc-01-l293d-dc-motor  : L293D H-bridge bidirectional DC motor driver with SPDT switches

Each circuit is normalized by Proteus 9.1, simulated live, captured with titlebar
cropping, and archived with its .pdsprj, simulation log, and SDF 8.0 netlist.
"""

from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

import privacy

ENGINE_ROOT = Path(
    os.environ.get("ATELIER51_ROOT", r"F:\相关项目\数字IC设计\keil-proteus-8051-lab")
)
sys.path.insert(0, str(ENGINE_ROOT))
sys.path.insert(0, str(ENGINE_ROOT / "scripts"))

import mc51_board
import mc51_run
from pds9_automatic_api import Session, win32
from pds9_automatic_api.project.board import Board

REPO_ROOT = Path(__file__).resolve().parent.parent
CIRCUITS_DIR = REPO_ROOT / "circuits"
MASTER_DIR = Path(
    os.environ.get("MC51_MASTER_DIR", r"F:\相关项目\数字IC设计\单片机实验作业\_母版")
)
BLANK = MASTER_DIR / "空白工程.pdsprj"
DONOR = MASTER_DIR / "模板.pdsprj"
MASTER = MASTER_DIR / "母版.pdsprj"


def _ensure_master() -> Path:
    if not MASTER.is_file():
        mc51_board.make_master(MASTER, blank=BLANK, donor=DONOR)
    return MASTER


def _set_prop(props: str, key: str, value: str) -> str:
    return mc51_board.set_property(props, key, value)


def build_ne555_astable(project: Path, *, blank: Path, master: Path) -> Path:
    """NE555 astable multivibrator driving alternating Red/Green LEDs (~1.4 Hz)."""
    board, container = Board.on(project, blank=blank, template=master)

    board.part(
        "NE555", "U1", "NE555", at=(0.0, 0.0), library="ANALOG",
        labels={"COMPONENT ID": (-120.0, 560.0), "COMPONENT VALUE": (-150.0, -640.0)},
    )
    # Supply & reset
    vcc_tip = board.tip("U1", "VCC")
    r_tip = board.tip("U1", "R")
    gnd_tip = board.tip("U1", "GND")
    cv_tip = board.tip("U1", "CV")
    board.link_to("U1", "VCC", board.power((vcc_tip[0], vcc_tip[1] + 250.0), "VCC"),
                  points=[vcc_tip, (vcc_tip[0], vcc_tip[1] + 250.0)])
    board.link_to("U1", "R", board.power((r_tip[0] - 200.0, r_tip[1] + 250.0), "VCC"),
                  points=[r_tip, (r_tip[0] - 200.0, r_tip[1]), (r_tip[0] - 200.0, r_tip[1] + 250.0)])
    board.link_to("U1", "GND", board.ground((gnd_tip[0], gnd_tip[1] - 250.0)),
                  points=[gnd_tip, (gnd_tip[0], gnd_tip[1] - 250.0)])

    # Control voltage decoupling cap C2 = 10nF
    board.part("CAPACITOR", "C2", "10nF", at=(-1000.0, -300.0), library="ACTIVE",
               labels={"COMPONENT ID": (-220.0, 40.0), "COMPONENT VALUE": (-220.0, -80.0)})
    board.link(("U1", "CV"), ("C2", "1"),
               points=[cv_tip, (board.tip("C2", "1")[0], cv_tip[1]), board.tip("C2", "1")])
    c2_2 = board.tip("C2", "2")
    board.link_to("C2", "2", board.ground((c2_2[0], c2_2[1] - 250.0)),
                  points=[c2_2, (c2_2[0], c2_2[1] - 250.0)])

    # Timing network on the right/bottom: R1=10k, R2=47k, C1=10uF -> f ~ 1.38 Hz
    board.part("RESISTOR", "R1", "10k", at=(1000.0, 650.0), rotation=270.0, library="ASIMMDLS",
               labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (120.0, -80.0)})
    board.part("RESISTOR", "R2", "47k", at=(1000.0, -100.0), rotation=270.0, library="ASIMMDLS",
               labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (120.0, -80.0)})
    board.part("CAPACITOR", "C1", "10uF", at=(1000.0, -800.0), library="ACTIVE",
               labels={"COMPONENT ID": (130.0, 40.0), "COMPONENT VALUE": (130.0, -80.0)})

    r1_1 = board.tip("R1", "1")
    board.link_to("R1", "1", board.power((r1_1[0], r1_1[1] + 250.0), "VCC"),
                  points=[r1_1, (r1_1[0], r1_1[1] + 250.0)])
    c1_2 = board.tip("C1", "2")
    board.link_to("C1", "2", board.ground((c1_2[0], c1_2[1] - 250.0)),
                  points=[c1_2, (c1_2[0], c1_2[1] - 250.0)])

    # Dual alternating LEDs driven by Q (pin 3):
    # D1 (RED) lights when Q=LOW; D2 (GREEN) lights when Q=HIGH
    board.part("RESISTOR", "R3", "330", at=(2100.0, 950.0), rotation=270.0, library="ASIMMDLS",
               labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (120.0, -80.0)})
    board.part("LED-RED", "D1", "", at=(2100.0, 450.0), rotation=180.0, library="ACTIVE",
               labels={"COMPONENT ID": (160.0, 40.0)})
    board.part("LED-GREEN", "D2", "", at=(2100.0, -150.0), rotation=180.0, library="ACTIVE",
               labels={"COMPONENT ID": (160.0, 40.0)})
    board.part("RESISTOR", "R4", "330", at=(2100.0, -650.0), rotation=270.0, library="ASIMMDLS",
               labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (120.0, -80.0)})

    r3_1 = board.tip("R3", "1")
    board.link_to("R3", "1", board.power((r3_1[0], r3_1[1] + 250.0), "VCC"),
                  points=[r3_1, (r3_1[0], r3_1[1] + 250.0)])
    board.link(("R3", "2"), ("D1", "A"))
    board.link(("D2", "K"), ("R4", "1"))
    r4_2 = board.tip("R4", "2")
    board.link_to("R4", "2", board.ground((r4_2[0], r4_2[1] - 250.0)),
                  points=[r4_2, (r4_2[0], r4_2[1] - 250.0)])

    # Nodes (inserted after all parts!)
    # 1. DC node: U1.DC (500, 200) + R1.2 + R2.1
    dc_pt = (1000.0, 200.0)
    board.node(
        dc_pt,
        [
            [board.tip("U1", "DC"), dc_pt],
            [board.tip("R1", "2"), dc_pt],
            [board.tip("R2", "1"), dc_pt],
        ],
        [("U1", "DC"), ("R1", "2"), ("R2", "1")],
    )

    # 2. TH/TR/C1/R2 node at (1000, -400)
    th_pt = (1000.0, -400.0)
    tr_tip = board.tip("U1", "TR")
    board.node(
        th_pt,
        [
            [board.tip("U1", "TH"), th_pt],
            [tr_tip, (-700.0, tr_tip[1]), (-700.0, -1050.0), (650.0, -1050.0), (650.0, -400.0), th_pt],
            [board.tip("R2", "2"), th_pt],
            [board.tip("C1", "1"), th_pt],
        ],
        [("U1", "TH"), ("U1", "TR"), ("R2", "2"), ("C1", "1")],
    )

    # 3. Output Q node: U1.Q (500, 400) -> (2100, 150) tying D1.K and D2.A
    q_pt = (2100.0, 150.0)
    q_tip = board.tip("U1", "Q")
    board.node(
        q_pt,
        [
            [q_tip, (1650.0, q_tip[1]), (1650.0, 150.0), q_pt],
            [board.tip("D1", "K"), q_pt],
            [board.tip("D2", "A"), q_pt],
        ],
        [("U1", "Q"), ("D1", "K"), ("D2", "A")],
    )

    board.sync()
    board.save(container)
    return project


def build_opamp_inverting(project: Path, *, blank: Path, master: Path) -> Path:
    """LM741 inverting amplifier (Rin=10k, Rf=30k -> Av=-3, +2.00V in -> -6.00V out)."""
    board, container = Board.on(project, blank=blank, template=master)

    board.part(
        "LM741", "U1", "LM741", at=(200.0, 0.0), library="NATOA",
        labels={"COMPONENT ID": (120.0, 260.0), "COMPONENT VALUE": (120.0, -320.0)},
    )
    # Dual +/-12V power rails for LM741
    board.part("CELL", "B2", "12V", at=(-500.0, 800.0), library="DEVICE",
               labels={"COMPONENT ID": (-200.0, 40.0), "COMPONENT VALUE": (-200.0, -80.0)})
    board.part("CELL", "B3", "12V", at=(-500.0, -800.0), library="DEVICE",
               labels={"COMPONENT ID": (-200.0, 40.0), "COMPONENT VALUE": (-200.0, -80.0)})
    vp_tip = board.tip("U1", "V+")
    vm_tip = board.tip("U1", "V-")
    board.link(("B2", "+"), ("U1", "V+"),
               points=[board.tip("B2", "+"), (vp_tip[0], board.tip("B2", "+")[1]), vp_tip])
    b2_m = board.tip("B2", "-")
    board.link_to("B2", "-", board.ground((b2_m[0], b2_m[1] - 150.0)),
                  points=[b2_m, (b2_m[0], b2_m[1] - 150.0)])
    b3_p = board.tip("B3", "+")
    board.link_to("B3", "+", board.ground((b3_p[0], b3_p[1] + 150.0)),
                  points=[b3_p, (b3_p[0], b3_p[1] + 150.0)])
    board.link(("B3", "-"), ("U1", "V-"),
               points=[board.tip("B3", "-"), (vm_tip[0], board.tip("B3", "-")[1]), vm_tip])

    # Non-inverting input +IP grounded
    pip = board.tip("U1", "+IP")
    board.link_to("U1", "+IP", board.ground((pip[0] - 200.0, pip[1] - 200.0)),
                  points=[pip, (pip[0] - 200.0, pip[1]), (pip[0] - 200.0, pip[1] - 200.0)])

    # Input source B1 = 2V + input resistor R1 = 10k + feedback resistor R2 = 30k + load R3 = 10k
    board.part("CELL", "B1", "2V", at=(-2100.0, -200.0), library="DEVICE",
               labels={"COMPONENT ID": (-220.0, 40.0), "COMPONENT VALUE": (-220.0, -80.0)})
    b1_m = board.tip("B1", "-")
    board.link_to("B1", "-", board.ground((b1_m[0], b1_m[1] - 250.0)),
                  points=[b1_m, (b1_m[0], b1_m[1] - 250.0)])

    board.part("RESISTOR", "R1", "10k", at=(-1200.0, -100.0), library="ASIMMDLS",
               labels={"COMPONENT ID": (-40.0, 120.0), "COMPONENT VALUE": (-40.0, -120.0)})
    board.part("RESISTOR", "R2", "30k", at=(200.0, -1350.0), library="ASIMMDLS",
               labels={"COMPONENT ID": (-40.0, 120.0), "COMPONENT VALUE": (-40.0, -120.0)})
    board.part("RESISTOR", "R3", "10k", at=(1500.0, -550.0), rotation=270.0, library="ASIMMDLS",
               labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (120.0, -80.0)})
    r3_2 = board.tip("R3", "2")
    board.link_to("R3", "2", board.ground((r3_2[0], r3_2[1] - 200.0)),
                  points=[r3_2, (r3_2[0], r3_2[1] - 200.0)])

    # Input & output DC voltmeters for clear live readout
    board.part("$IDC VOLTMETER", "VM1", "VIN", at=(-1700.0, -650.0), library="SYSDVC")
    vm1_m = board.tip("VM1", "-")
    board.link_to("VM1", "-", board.ground((vm1_m[0], vm1_m[1] - 200.0)),
                  points=[vm1_m, (vm1_m[0], vm1_m[1] - 200.0)])

    board.part("$IDC VOLTMETER", "VM2", "VOUT", at=(2150.0, -550.0), library="SYSDVC")
    vm2_m = board.tip("VM2", "-")
    board.link_to("VM2", "-", board.ground((vm2_m[0], vm2_m[1] - 200.0)),
                  points=[vm2_m, (vm2_m[0], vm2_m[1] - 200.0)])

    # Nodes (after all parts!)
    # 1. Input node: B1.+ -> R1.1 + VM1.+
    in_pt = (-1700.0, -100.0)
    board.node(
        in_pt,
        [
            [board.tip("B1", "+"), (-2100.0, -100.0), in_pt],
            [board.tip("R1", "1"), in_pt],
            [board.tip("VM1", "+"), in_pt],
        ],
        [("B1", "+"), ("R1", "1"), ("VM1", "+")],
    )

    # 2. Inverting virtual-ground node: R1.2 + U1.-IP + R2.1
    inv_pt = (-650.0, -100.0)
    board.node(
        inv_pt,
        [
            [board.tip("R1", "2"), inv_pt],
            [board.tip("U1", "-IP"), inv_pt],
            [board.tip("R2", "1"), (-650.0, -1350.0), inv_pt],
        ],
        [("R1", "2"), ("U1", "-IP"), ("R2", "1")],
    )

    # 3. Output node: U1.OP + R2.2 + R3.1 + VM2.+
    out_pt = (1500.0, 0.0)
    board.node(
        out_pt,
        [
            [board.tip("U1", "OP"), out_pt],
            [board.tip("R2", "2"), (1100.0, -1350.0), (1100.0, 0.0), out_pt],
            [board.tip("R3", "1"), out_pt],
            [board.tip("VM2", "+"), (2150.0, 0.0), out_pt],
        ],
        [("U1", "OP"), ("R2", "2"), ("R3", "1"), ("VM2", "+")],
    )

    board.sync()
    board.save(container)
    return project


def build_7805_regulator(project: Path, *, blank: Path, master: Path) -> Path:
    """7805 linear 5V power supply (12V in -> 5.00V out) with filter caps, LED & dual voltmeters."""
    board, container = Board.on(project, blank=blank, template=master)

    board.part("CELL", "B1", "12V", at=(-2100.0, -200.0), library="DEVICE",
               labels={"COMPONENT ID": (-220.0, 40.0), "COMPONENT VALUE": (-220.0, -80.0)})
    b1_m = board.tip("B1", "-")
    board.link_to("B1", "-", board.ground((b1_m[0], b1_m[1] - 350.0)),
                  points=[b1_m, (b1_m[0], b1_m[1] - 350.0)])

    board.part("7805", "U1", "7805", at=(0.0, 0.0), library="ANALOG",
               labels={"COMPONENT ID": (-100.0, 260.0), "COMPONENT VALUE": (-100.0, 140.0)})
    u1_gnd = board.tip("U1", "GND")
    board.link_to("U1", "GND", board.ground((u1_gnd[0], u1_gnd[1] - 250.0)),
                  points=[u1_gnd, (u1_gnd[0], u1_gnd[1] - 250.0)])

    # Input & output filter capacitors
    board.part("CAPACITOR", "C1", "100uF", at=(-1000.0, -500.0), library="ACTIVE",
               labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (120.0, -80.0)})
    c1_2 = board.tip("C1", "2")
    board.link_to("C1", "2", board.ground((c1_2[0], c1_2[1] - 200.0)),
                  points=[c1_2, (c1_2[0], c1_2[1] - 200.0)])

    board.part("CAPACITOR", "C2", "100uF", at=(1000.0, -500.0), library="ACTIVE",
               labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (120.0, -80.0)})
    c2_2 = board.tip("C2", "2")
    board.link_to("C2", "2", board.ground((c2_2[0], c2_2[1] - 200.0)),
                  points=[c2_2, (c2_2[0], c2_2[1] - 200.0)])

    # Power indicator branch: R1=330 + D1 (LED-GREEN)
    board.part("RESISTOR", "R1", "330", at=(1650.0, -350.0), rotation=270.0, library="ASIMMDLS",
               labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (120.0, -80.0)})
    board.part("LED-GREEN", "D1", "", at=(1650.0, -850.0), rotation=180.0, library="ACTIVE",
               labels={"COMPONENT ID": (150.0, 40.0)})
    board.link(("R1", "2"), ("D1", "A"))
    d1_k = board.tip("D1", "K")
    board.link_to("D1", "K", board.ground((d1_k[0], d1_k[1] - 180.0)),
                  points=[d1_k, (d1_k[0], d1_k[1] - 180.0)])

    # Dual DC voltmeters (input 12.0V, output 5.00V)
    board.part("$IDC VOLTMETER", "VM1", "VIN", at=(-1550.0, -550.0), library="SYSDVC")
    vm1_m = board.tip("VM1", "-")
    board.link_to("VM1", "-", board.ground((vm1_m[0], vm1_m[1] - 200.0)),
                  points=[vm1_m, (vm1_m[0], vm1_m[1] - 200.0)])

    board.part("$IDC VOLTMETER", "VM2", "VOUT", at=(2350.0, -550.0), library="SYSDVC")
    vm2_m = board.tip("VM2", "-")
    board.link_to("VM2", "-", board.ground((vm2_m[0], vm2_m[1] - 200.0)),
                  points=[vm2_m, (vm2_m[0], vm2_m[1] - 200.0)])

    # Input node: B1.+ + VM1.+ + C1.1 + U1.VI
    in_pt = (-1000.0, 0.0)
    board.node(
        in_pt,
        [
            [board.tip("B1", "+"), (-2100.0, 0.0), in_pt],
            [board.tip("VM1", "+"), (-1550.0, 0.0), in_pt],
            [board.tip("C1", "1"), in_pt],
            [board.tip("U1", "VI"), in_pt],
        ],
        [("B1", "+"), ("VM1", "+"), ("C1", "1"), ("U1", "VI")],
    )

    # Output node: U1.VO + C2.1 + R1.1 + VM2.+
    out_pt = (1650.0, 0.0)
    board.node(
        out_pt,
        [
            [board.tip("U1", "VO"), out_pt],
            [board.tip("C2", "1"), (1000.0, 0.0), out_pt],
            [board.tip("R1", "1"), out_pt],
            [board.tip("VM2", "+"), (2350.0, 0.0), out_pt],
        ],
        [("U1", "VO"), ("C2", "1"), ("R1", "1"), ("VM2", "+")],
    )

    board.sync()
    board.save(container)
    return project


def build_l293d_dc_motor(project: Path, *, blank: Path, master: Path) -> Path:
    """L293D H-bridge bidirectional DC motor driver with interactive SPDT switches."""
    board, container = Board.on(project, blank=blank, template=master)

    board.part(
        "L293D", "U1", "L293D", at=(-600.0, 200.0), library="ANALOG",
        labels={"COMPONENT ID": (500.0, 220.0), "COMPONENT VALUE": (500.0, -960.0)},
    )
    # Power rails: VSS (5V logic) -> VCC, VS (12V motor) -> 12V CELL, EN1 -> VCC, GND -> GND
    vss_tip = board.tip("U1", "VSS")
    vs_tip = board.tip("U1", "VS")
    en1_tip = board.tip("U1", "EN1")
    gnd_tip = board.tip("U1", "GND")
    board.link_to("U1", "VSS", board.power((vss_tip[0], vss_tip[1] + 250.0), "VCC"),
                  points=[vss_tip, (vss_tip[0], vss_tip[1] + 250.0)])
    board.link_to("U1", "EN1", board.power((en1_tip[0] - 250.0, en1_tip[1] - 300.0), "VCC"),
                  points=[en1_tip, (en1_tip[0] - 250.0, en1_tip[1]), (en1_tip[0] - 250.0, en1_tip[1] - 300.0)])
    board.link_to("U1", "GND", board.ground((gnd_tip[0], gnd_tip[1] - 250.0)),
                  points=[gnd_tip, (gnd_tip[0], gnd_tip[1] - 250.0)])

    board.part("CELL", "B1", "12V", at=(900.0, 950.0), library="DEVICE",
               labels={"COMPONENT ID": (140.0, 40.0), "COMPONENT VALUE": (140.0, -80.0)})
    board.link(("B1", "+"), ("U1", "VS"),
               points=[board.tip("B1", "+"), (vs_tip[0], board.tip("B1", "+")[1]), vs_tip])
    b1_m = board.tip("B1", "-")
    board.link_to("B1", "-", board.ground((b1_m[0], b1_m[1] - 150.0)),
                  points=[b1_m, (b1_m[0], b1_m[1] - 150.0)])

    # Two interactive SPDT direction switches on IN1 & IN2
    # SW1 defaults to STATE=0 (NC=VCC -> HIGH), SW2 defaults to STATE=1 (NO=GND -> LOW)
    # so the motor spins forward immediately when Play is pressed!
    sw_dev = board.device("SW-SPDT", library="ACTIVE")
    sw1_props = _set_prop(sw_dev.properties, "STATE", "0")
    sw2_props = _set_prop(sw_dev.properties, "STATE", "1")
    board.part("SW-SPDT", "SW1", "IN1", at=(-1500.0, 350.0), rotation=180.0,
               library="ACTIVE", properties=sw1_props,
               labels={"COMPONENT ID": (-60.0, 220.0), "COMPONENT VALUE": (-60.0, -240.0)})
    board.part("SW-SPDT", "SW2", "IN2", at=(-1500.0, -350.0), rotation=180.0,
               library="ACTIVE", properties=sw2_props,
               labels={"COMPONENT ID": (-60.0, 220.0), "COMPONENT VALUE": (-60.0, -240.0)})

    # Wire SW1/SW2 COM -> U1 IN1/IN2, NC -> VCC, NO -> GND
    in1_tip, in2_tip = board.tip("U1", "IN1"), board.tip("U1", "IN2")
    sw1_c, sw2_c = board.tip("SW1", "COM"), board.tip("SW2", "COM")
    board.link(("SW1", "COM"), ("U1", "IN1"),
               points=[sw1_c, (-1000.0, sw1_c[1]), (-1000.0, in1_tip[1]), in1_tip])
    board.link(("SW2", "COM"), ("U1", "IN2"),
               points=[sw2_c, (-1000.0, sw2_c[1]), (-1000.0, in2_tip[1]), in2_tip])

    for sw_ref in ("SW1", "SW2"):
        nc = board.tip(sw_ref, "NC")
        no = board.tip(sw_ref, "NO")
        # Rotated 180 deg: NC is at y-100, NO is at y+100; put VCC on NO (top) and GND on NC (bottom)
        # Wait: let's route dynamically using actual y of NC vs NO so VCC is always above and GND below!
        if nc[1] > no[1]:
            high_pin, low_pin = "NC", "NO"
            high_pt, low_pt = nc, no
        else:
            high_pin, low_pin = "NO", "NC"
            high_pt, low_pt = no, nc
        board.link_to(sw_ref, high_pin, board.power((high_pt[0] - 250.0, high_pt[1] + 150.0), "VCC"),
                      points=[high_pt, (high_pt[0] - 250.0, high_pt[1]), (high_pt[0] - 250.0, high_pt[1] + 150.0)])
        board.link_to(sw_ref, low_pin, board.ground((low_pt[0] - 250.0, low_pt[1] - 150.0)),
                      points=[low_pt, (low_pt[0] - 250.0, low_pt[1]), (low_pt[0] - 250.0, low_pt[1] - 150.0)])

    # DC Motor across OUT1 & OUT2
    board.part("MOTOR-DC", "M1", "12V DC MOTOR", at=(2100.0, 150.0), library="MOTORS",
               labels={"COMPONENT ID": (-80.0, 320.0), "COMPONENT VALUE": (-220.0, -340.0)})
    out1_tip, out2_tip = board.tip("U1", "OUT1"), board.tip("U1", "OUT2")
    m_p, m_m = board.tip("M1", "+"), board.tip("M1", "-")
    board.link(("U1", "OUT1"), ("M1", "+"),
               points=[out1_tip, (1400.0, out1_tip[1]), (1400.0, m_p[1]), m_p])
    board.link(("U1", "OUT2"), ("M1", "-"),
               points=[out2_tip, (1400.0, out2_tip[1]), (1400.0, -350.0), (2600.0, -350.0), (2600.0, m_m[1]), m_m])

    board.sync()
    board.save(container)
    return project


SPECS = {
    "ana-01-ne555-astable": {
        "sheet": "ne555_astable",
        "builder": build_ne555_astable,
        "shots": [
            (0.6, "02-仿真运行-阶段1.png"),
            (1.1, "03-仿真运行-阶段2.png"),
        ],
    },
    "ana-02-opamp-inverting": {
        "sheet": "opamp_inverting",
        "builder": build_opamp_inverting,
        "shots": [
            (0.5, "02-仿真读数.png"),
        ],
    },
    "pwr-01-7805-regulator": {
        "sheet": "regulator_7805",
        "builder": build_7805_regulator,
        "shots": [
            (0.5, "02-稳压输出5V.png"),
        ],
    },
    "ifc-01-l293d-dc-motor": {
        "sheet": "l293d_dc_motor",
        "builder": build_l293d_dc_motor,
        "shots": [
            (1.0, "02-正转驱动.png"),
        ],
    },
}


def run_one(key: str) -> None:
    spec = SPECS[key]
    folder = CIRCUITS_DIR / key
    shots = folder / "images"
    shots.mkdir(parents=True, exist_ok=True)
    project = folder / f"{spec['sheet']}.pdsprj"

    master = _ensure_master()
    spec["builder"](project, blank=BLANK, master=master)
    print(f"[{key}] drew {project} ({project.stat().st_size} B)", flush=True)

    mc51_run.normalise(project)

    session = Session(project)
    try:
        time.sleep(2.0)
        mc51_run.fit_view(session)
        time.sleep(0.4)
        session.capture(shots / "01-原理图.png", crop_top=win32.PROTEUS_TITLEBAR_PX)

        session.start()
        time.sleep(0.8)
        mc51_run.fit_view(session)
        for target_t, filename in spec["shots"]:
            reached = mc51_run.wait_sim(session, target_t, timeout=45.0)
            session.capture(shots / filename, crop_top=win32.PROTEUS_TITLEBAR_PX)
            print(f"[{key}] shot {filename} at sim {reached:.2f}s", flush=True)

        (folder / "simulation.log").write_text(privacy.redact_text(session.log()), encoding="utf-8")
        session.export_netlist(folder / f"{spec['sheet']}.sdf")
        session.save()
    finally:
        code = session.close()
    print(f"[{key}] closed exit code {code}", flush=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("target", nargs="?", default="all", choices=["all", *SPECS])
    args = parser.parse_args(argv)
    targets = list(SPECS) if args.target == "all" else [args.target]
    for key in targets:
        run_one(key)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
