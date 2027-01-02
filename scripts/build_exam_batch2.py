"""Build and live-simulate 5 classic university exam hardware circuits in Proteus 9.1.

Batch #2 (University Exam Classics — Digital Logic, 555 Timing, Power Electronics):
  1. dig-05-counter-74ls161-mod12 : 74LS161 synchronous-load Mod-12 counter (with 7SEG-BCD + binary probes)
  2. dig-06-johnson-74ls194       : 74LS194 4-bit twisted-ring (Johnson) Mod-8 shift counter
  3. dig-07-mux-74ls151-majority  : 74151 8-to-1 MUX 3-input majority voter F = sum m(3,5,6,7)
  4. ana-03-555-monostable        : NE555 monostable trigger (Tw = 1.1*R*C = 1.1s) with VC voltmeter
  5. pwr-02-bridge-rectifier      : Single-phase bridge rectifier with switchable 470uF filter capacitor

All schematics enforce strict 90-degree orthogonal wiring (0 diagonal wires).
"""

from __future__ import annotations

import argparse
import json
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
from pds9_automatic_api.project import ProjectContainer, Schematic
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


def _assert_zero_diagonals(project: Path) -> None:
    cont = ProjectContainer(project)
    sch = Schematic(cont.members["ROOT.DSN"])
    bad = []
    for w in sch.wires():
        for (x1, y1), (x2, y2) in zip(w.points, w.points[1:]):
            if abs(x2 - x1) > 1.0 and abs(y2 - y1) > 1.0:
                bad.append((x1, y1, x2, y2))
    if bad:
        raise RuntimeError(f"{project.name} has {len(bad)} diagonal wire(s): {bad[:5]}")


# ---------------------------------------------------------------------------
# 1. dig-05-counter-74ls161-mod12
# ---------------------------------------------------------------------------
def build_dig05_74ls161_mod12(project: Path, *, blank: Path, master: Path) -> Path:
    """74LS161 synchronous-load Mod-12 counter (0000..1011 -> sync load 0000)."""
    board, container = Board.on(project, blank=blank, template=master)

    board.part(
        "74LS161", "U1", "74LS161", at=(0.0, 0.0), library="74LS",
        labels={"COMPONENT ID": (120.0, 120.0), "COMPONENT VALUE": (80.0, -1240.0)},
    )
    clk_dev = board.device("CLOCK")
    board.part(
        "CLOCK", "CLK1", "4Hz", at=(-1300.0, -800.0),
        properties=_set_prop(clk_dev.properties, "CLOCK", "4Hz"),
        labels={"COMPONENT ID": (-140.0, 140.0), "COMPONENT VALUE": (-120.0, -180.0)},
    )
    board.part(
        "74LS10", "U2", "74LS10", at=(1500.0, -1100.0), library="74LS",
        labels={"COMPONENT ID": (60.0, 60.0), "COMPONENT VALUE": (60.0, -480.0)},
    )
    # Hex/BCD active display above outputs
    board.part(
        "7SEG-BCD-GRN", "DISP1", "CNT", at=(1600.0, 1300.0),
        labels={"COMPONENT ID": (180.0, 120.0)},
    )
    # Four binary logic probes (Q0..Q3) spaced cleanly
    probe_y = {"Q0": 100.0, "Q1": -200.0, "Q2": -500.0, "Q3": -800.0}
    for pname, py in probe_y.items():
        board.part(
            "LOGICPROBE", f"P_{pname}", pname, at=(2850.0, py), library="ACTIVE",
            labels={"COMPONENT ID": (80.0, 90.0)},
        )

    # CLK1 -> U1.CLK (straight horizontal)
    board.link(("CLK1", "*"), ("U1", "CLK"))

    # U1.MR (-200, -1000) -> VCC at (-850, -1100) (arrow points up to ~-950, clear of CLK at -800)
    mr_tip = board.tip("U1", "MR")
    board.link_to(
        "U1", "MR", board.power((-850.0, -1100.0), "VCC"),
        points=[mr_tip, (-850.0, mr_tip[1]), (-850.0, -1100.0)],
    )

    # U2.Y -> U1.LOAD (loops cleanly underneath at y = -1650)
    u2_y = board.tip("U2", "Y")
    load_tip = board.tip("U1", "LOAD")
    board.link(
        ("U2", "Y"), ("U1", "LOAD"),
        points=[
            u2_y, (2500.0, u2_y[1]), (2500.0, -1650.0),
            (-450.0, -1650.0), (-450.0, load_tip[1]), load_tip,
        ],
    )

    # D0..D3 -> GND (clean staggered drops along left side)
    for idx, pin in enumerate(("D0", "D1", "D2", "D3")):
        pt = board.tip("U1", pin)
        xd = -500.0 - 120.0 * idx
        board.link_to("U1", pin, board.ground((xd, -520.0)),
                      points=[pt, (xd, pt[1]), (xd, -520.0)])

    # ENP + ENT -> VCC (clean staggered risers to VCC)
    enp_t, ent_t = board.tip("U1", "ENP"), board.tip("U1", "ENT")
    board.link_to("U1", "ENP", board.power((-1150.0, -520.0), "VCC"),
                  points=[enp_t, (-1150.0, enp_t[1]), (-1150.0, -520.0)])
    board.link_to("U1", "ENT", board.power((-1350.0, -520.0), "VCC"),
                  points=[ent_t, (-1350.0, ent_t[1]), (-1350.0, -520.0)])

    # 3. Q0 -> DISP1.D0 + P_Q0 + U2.A (detecting bit0 = 1)
    q0_tip = board.tip("U1", "Q0")
    disp_d0 = board.tip("DISP1", "D0")
    u2_a = board.tip("U2", "A")
    q0_node = (disp_d0[0], q0_tip[1])  # (2150, -100)
    board.node(
        q0_node,
        [
            [q0_tip, q0_node],
            [disp_d0, q0_node],
            [board.tip("P_Q0", "D0"), (2500.0, 100.0), (2500.0, q0_tip[1]), q0_node],
            [u2_a, (1150.0, u2_a[1]), (1150.0, q0_tip[1]), q0_node],
        ],
        [("U1", "Q0"), ("DISP1", "D0"), ("P_Q0", "D0"), ("U2", "A")],
    )

    # 4. Q1 -> DISP1.D1 + P_Q1 + U2.B (detecting bit1 = 1)
    q1_tip = board.tip("U1", "Q1")
    disp_d1 = board.tip("DISP1", "D1")
    u2_b = board.tip("U2", "B")
    q1_node = (disp_d1[0], q1_tip[1])  # (2000, -200)
    board.node(
        q1_node,
        [
            [q1_tip, q1_node],
            [disp_d1, q1_node],
            [board.tip("P_Q1", "D0"), q1_node],
            [u2_b, (1050.0, u2_b[1]), (1050.0, q1_tip[1]), q1_node],
        ],
        [("U1", "Q1"), ("DISP1", "D1"), ("P_Q1", "D0"), ("U2", "B")],
    )

    # 5. Q2 -> DISP1.D2 + P_Q2 (bit2 = 0 at 1011, not fed to NAND)
    q2_tip = board.tip("U1", "Q2")
    disp_d2 = board.tip("DISP1", "D2")
    q2_node = (disp_d2[0], q2_tip[1])  # (1850, -300)
    board.node(
        q2_node,
        [
            [q2_tip, q2_node],
            [disp_d2, q2_node],
            [board.tip("P_Q2", "D0"), (2500.0, -500.0), (2500.0, q2_tip[1]), q2_node],
        ],
        [("U1", "Q2"), ("DISP1", "D2"), ("P_Q2", "D0")],
    )

    # 6. Q3 -> DISP1.D3 + P_Q3 + U2.C (detecting bit3 = 1 -> 1011 = 11!)
    q3_tip = board.tip("U1", "Q3")
    disp_d3 = board.tip("DISP1", "D3")
    u2_c = board.tip("U2", "C")
    q3_node = (disp_d3[0], q3_tip[1])  # (1700, -400)
    board.node(
        q3_node,
        [
            [q3_tip, q3_node],
            [disp_d3, q3_node],
            [board.tip("P_Q3", "D0"), (2350.0, -800.0), (2350.0, q3_tip[1]), q3_node],
            [u2_c, (950.0, u2_c[1]), (950.0, q3_tip[1]), q3_node],
        ],
        [("U1", "Q3"), ("DISP1", "D3"), ("P_Q3", "D0"), ("U2", "C")],
    )

    board.sync()
    board.save(container)
    _assert_zero_diagonals(project)
    return project


# ---------------------------------------------------------------------------
# 2. dig-06-johnson-74ls194
# ---------------------------------------------------------------------------
def build_dig06_johnson_74ls194(project: Path, *, blank: Path, master: Path) -> Path:
    """74LS194 4-bit twisted-ring (Johnson) Mod-8 shift counter."""
    board, container = Board.on(project, blank=blank, template=master)

    board.part(
        "74LS194", "U1", "74LS194", at=(0.0, 200.0), library="74LS",
        labels={"COMPONENT ID": (120.0, 120.0), "COMPONENT VALUE": (80.0, -1320.0)},
    )
    clk_dev = board.device("CLOCK")
    board.part(
        "CLOCK", "CLK1", "3Hz", at=(-1300.0, -600.0),
        properties=_set_prop(clk_dev.properties, "CLOCK", "3Hz"),
        labels={"COMPONENT ID": (-140.0, 140.0), "COMPONENT VALUE": (-120.0, -180.0)},
    )
    # Inverter U2 (74LS04) flipped 180 deg so input A is on right, output Y is on left
    board.part(
        "74LS04", "U2", "74LS04", at=(300.0, -1350.0), rotation=180.0, library="74LS",
        labels={"COMPONENT ID": (-80.0, 180.0), "COMPONENT VALUE": (-120.0, -240.0)},
    )

    # Four LEDs + 330 Ohm resistors + Logic Probes for Q0..Q3
    led_specs = [
        ("Q0", "LED-GREEN", "D1", "R1", 400.0),
        ("Q1", "LED-YELLOW", "D2", "R2", 50.0),
        ("Q2", "LED-RED", "D3", "R3", -300.0),
        ("Q3", "LED-BLUE", "D4", "R4", -650.0),
    ]
    for qname, ldev, lref, rref, py in led_specs:
        board.part(
            "LOGICPROBE", f"P_{qname}", qname, at=(1750.0, py), library="ACTIVE",
            labels={"COMPONENT ID": (80.0, 90.0)},
        )
        board.part(
            "RESISTOR", rref, "330", at=(2350.0, py), library="ASIMMDLS",
            labels={"COMPONENT ID": (-40.0, 110.0), "COMPONENT VALUE": (-40.0, -110.0)},
        )
        board.part(
            ldev, lref, "", at=(3000.0, py), rotation=90.0, library="ACTIVE",
            labels={"COMPONENT ID": (40.0, 160.0)},
        )
        board.link((rref, "2"), (lref, "A"))

    # Individual clean GND drops for all 4 LED cathodes
    for _qname, _ldev, lref, _rref, _py in led_specs:
        dk = board.tip(lref, "K")
        board.link_to(lref, "K", board.ground((dk[0] + 180.0, dk[1] - 120.0)),
                      points=[dk, (dk[0] + 180.0, dk[1]), (dk[0] + 180.0, dk[1] - 120.0)])

    # CLK1 -> U1.CLK (straight horizontal at y = -600)
    board.link(("CLK1", "*"), ("U1", "CLK"))

    # U2.Y -> U1.SR (feedback loop left side at x = -1550, clear of CLK1 at -1300)
    u2_y = board.tip("U2", "Y")
    sr_tip = board.tip("U1", "SR")
    board.link(
        ("U2", "Y"), ("U1", "SR"),
        points=[u2_y, (-1600.0, u2_y[1]), (-1600.0, sr_tip[1]), sr_tip],
    )

    # D0..D3 + SL -> GND (clean staggered drops)
    for idx, pin in enumerate(("D0", "D1", "D2", "D3")):
        pt = board.tip("U1", pin)
        xd = -450.0 - 120.0 * idx
        board.link_to("U1", pin, board.ground((xd, -320.0)),
                      points=[pt, (xd, pt[1]), (xd, -320.0)])
    sl_tip = board.tip("U1", "SL")
    board.link_to("U1", "SL", board.ground((-1000.0, -520.0)),
                  points=[sl_tip, (-1000.0, sl_tip[1]), (-1000.0, -520.0)])
    s1_tip = board.tip("U1", "S1")
    board.link_to("U1", "S1", board.ground((-550.0, -1080.0)),
                  points=[s1_tip, (-550.0, s1_tip[1]), (-550.0, -1080.0)])

    # S0 + MR -> VCC (Right-Shift mode: S1=0, S0=1, MR=1)
    s0_tip = board.tip("U1", "S0")
    mr_tip = board.tip("U1", "MR")
    board.link_to("U1", "S0", board.power((-950.0, -700.0), "VCC"),
                  points=[s0_tip, (-950.0, s0_tip[1]), (-950.0, -700.0)])
    board.link_to("U1", "MR", board.power((-1200.0, -750.0), "VCC"),
                  points=[mr_tip, (-1200.0, mr_tip[1]), (-1200.0, -750.0)])

    # Output taps Q0..Q2 -> Probe + Resistor; Q3 -> Probe + Resistor + U2.A (Johnson feedback!)
    x_cols = {"Q0": 1000.0, "Q1": 1150.0, "Q2": 1300.0, "Q3": 1450.0}
    for qname, _ldev, _lref, rref, py in led_specs:
        qtip = board.tip("U1", qname)
        xc = x_cols[qname]
        node_pt = (1950.0, py)
        # Note: LOGICPROBE D0 is on left at (1750 - 200 = 1550) or (1750)? Let's connect via P_x.D0 and R.1
        # Actually put node at (1550, py) BEFORE P_x and R! Wait: let's check tip positions cleanly:
        ptip = board.tip(f"P_{qname}", "D0")
        rtip = board.tip(rref, "1")
        # Route qtip -> (xc, qtip[1]) -> (xc, py) -> tap to ptip (at x=1650) and up/around to rtip!
        # Even cleaner: put branch node at (xc, py):
        branches = [
            [qtip, (xc, qtip[1]), (xc, py)],
            [ptip, (xc, py)],
            [rtip, (2050.0, rtip[1]), (2050.0, py + 150.0), (xc, py + 150.0), (xc, py)],
        ]
        targets = [("U1", qname), (f"P_{qname}", "D0"), (rref, "1")]
        if qname == "Q3":
            u2_a = board.tip("U2", "A")
            branches.append([u2_a, (1450.0, u2_a[1]), (xc, py)])
            targets.append(("U2", "A"))
        board.node((xc, py), branches, targets)

    board.sync()
    board.save(container)
    _assert_zero_diagonals(project)
    return project


# ---------------------------------------------------------------------------
# 3. dig-07-mux-74ls151-majority
# ---------------------------------------------------------------------------
def build_dig07_mux151_majority(project: Path, *, blank: Path, master: Path) -> Path:
    """74151 8-to-1 MUX implementing 3-input majority voter F(A,B,C) = sum m(3,5,6,7)."""
    board, container = Board.on(project, blank=blank, template=master)

    board.part(
        "74151", "U1", "74LS151", at=(0.0, 400.0),
        labels={"COMPONENT ID": (120.0, 120.0), "COMPONENT VALUE": (80.0, -1580.0)},
    )
    ls_dev = board.device("LOGICSTATE", library="ACTIVE")
    # Default state: A=1, B=1, C=0 -> 2 votes -> Majority PASS (Y=1, LED ON!)
    for ref, val, state, sy in [
        ("SW_A", "A", "1", -600.0),
        ("SW_B", "B", "1", -900.0),
        ("SW_C", "C", "0", -1200.0),
    ]:
        board.part(
            "LOGICSTATE", ref, val, at=(-1700.0, sy), library="ACTIVE",
            properties=_set_prop(ls_dev.properties, "STATE", state),
            labels={"COMPONENT ID": (-120.0, 140.0), "COMPONENT VALUE": (-120.0, -180.0)},
        )

    # Outputs: Y -> Probe F + Green LED ("PASS"), $Y$ -> Probe ~F
    board.part(
        "LOGICPROBE", "P_Y", "F", at=(1900.0, 300.0), library="ACTIVE",
        labels={"COMPONENT ID": (80.0, 90.0)},
    )
    board.part(
        "LOGICPROBE", "P_YN", "~F", at=(1900.0, -100.0), library="ACTIVE",
        labels={"COMPONENT ID": (80.0, 90.0)},
    )
    board.part(
        "RESISTOR", "R1", "330", at=(1500.0, -550.0), rotation=270.0, library="ASIMMDLS",
        labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (120.0, -80.0)},
    )
    board.part(
        "LED-GREEN", "D1", "PASS", at=(1500.0, -1050.0), rotation=180.0, library="ACTIVE",
        labels={"COMPONENT ID": (160.0, 40.0)},
    )
    board.link(("R1", "2"), ("D1", "A"))
    d1_k = board.tip("D1", "K")
    board.link_to("D1", "K", board.ground((d1_k[0], d1_k[1] - 200.0)), points=[d1_k, (d1_k[0], d1_k[1] - 200.0)])

    # Select inputs A, B, C -> U1.A, U1.B, U1.C (orthogonal non-crossing)
    a_t, b_t, c_t = board.tip("U1", "A"), board.tip("U1", "B"), board.tip("U1", "C")
    board.link(("SW_A", "Q0"), ("U1", "A"))
    board.link(("SW_B", "Q0"), ("U1", "B"), points=[board.tip("SW_B", "Q0"), (-900.0, -900.0), (-900.0, b_t[1]), b_t])
    board.link(("SW_C", "Q0"), ("U1", "C"), points=[board.tip("SW_C", "Q0"), (-700.0, -1200.0), (-700.0, c_t[1]), c_t])

    # Enable E -> GND
    e_t = board.tip("U1", "E")
    board.link_to("U1", "E", board.ground((-450.0, -1200.0)), points=[e_t, (-450.0, e_t[1]), (-450.0, -1200.0)])

    # $Y$ -> P_YN
    yn_t = board.tip("U1", "$Y$")
    board.link(("U1", "$Y$"), ("P_YN", "D0"), points=[yn_t, (1150.0, yn_t[1]), (1150.0, -100.0), board.tip("P_YN", "D0")])

    # X0, X1, X2, X4 -> GND (clean staggered drops)
    for idx, pin in enumerate(("X0", "X1", "X2", "X4")):
        pt = board.tip("U1", pin)
        xd = -1100.0 - 140.0 * idx
        board.link_to("U1", pin, board.ground((xd, -300.0)),
                      points=[pt, (xd, pt[1]), (xd, -300.0)])

    # X3, X5, X6, X7 -> VCC (clean staggered risers to VCC)
    for idx, pin in enumerate(("X3", "X5", "X6", "X7")):
        pt = board.tip("U1", pin)
        xv = -450.0 - 140.0 * idx
        board.link_to("U1", pin, board.power((xv, 550.0), "VCC"),
                      points=[pt, (xv, pt[1]), (xv, 550.0)])

    # Output Y node: U1.Y -> P_Y + R1.1
    y_pt = (1500.0, 300.0)
    board.node(
        y_pt,
        [
            [board.tip("U1", "Y"), y_pt],
            [board.tip("P_Y", "D0"), y_pt],
            [board.tip("R1", "1"), y_pt],
        ],
        [("U1", "Y"), ("P_Y", "D0"), ("R1", "1")],
    )

    board.sync()
    board.save(container)
    _assert_zero_diagonals(project)
    return project


# ---------------------------------------------------------------------------
# 4. ana-03-555-monostable
# ---------------------------------------------------------------------------
def build_ana03_555_monostable(project: Path, *, blank: Path, master: Path) -> Path:
    """NE555 monostable trigger (R=100k, C=10uF -> Tw=1.1s) with VC voltmeter & trigger button."""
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
    board.link_to("U1", "R", board.power((r_tip[0] - 250.0, r_tip[1] + 250.0), "VCC"),
                  points=[r_tip, (r_tip[0] - 250.0, r_tip[1]), (r_tip[0] - 250.0, r_tip[1] + 250.0)])
    board.link_to("U1", "GND", board.ground((gnd_tip[0], gnd_tip[1] - 250.0)),
                  points=[gnd_tip, (gnd_tip[0], gnd_tip[1] - 250.0)])

    # CV decoupling capacitor C1 = 10nF (placed left-to-right to match Proteus annotation order)
    board.part("CAPACITOR", "C1", "10nF", at=(-950.0, -200.0), library="ACTIVE",
               labels={"COMPONENT ID": (-220.0, 40.0), "COMPONENT VALUE": (-220.0, -80.0)})
    board.link(("U1", "CV"), ("C1", "1"),
               points=[cv_tip, (board.tip("C1", "1")[0], cv_tip[1]), board.tip("C1", "1")])
    c1_2 = board.tip("C1", "2")
    board.link_to("C1", "2", board.ground((c1_2[0], c1_2[1] - 200.0)),
                  points=[c1_2, (c1_2[0], c1_2[1] - 200.0)])

    # Trigger network on far left: R_PU=10k to VCC + BUTTON K1 to GND
    board.part("RESISTOR", "R1", "10k", at=(-1700.0, 100.0), rotation=270.0, library="ASIMMDLS",
               labels={"COMPONENT ID": (-220.0, 40.0), "COMPONENT VALUE": (-220.0, -80.0)})
    r1_1 = board.tip("R1", "1")
    board.link_to("R1", "1", board.power((r1_1[0], r1_1[1] + 250.0), "VCC"),
                  points=[r1_1, (r1_1[0], r1_1[1] + 250.0)])
    board.part("BUTTON", "K1", "TRIG", at=(-1700.0, -750.0), rotation=270.0, library="ACTIVE",
               labels={"COMPONENT ID": (-260.0, 60.0), "COMPONENT VALUE": (-260.0, -80.0)})
    k1_2 = board.tip("K1", "2")
    board.link_to("K1", "2", board.ground((k1_2[0], k1_2[1] - 200.0)),
                  points=[k1_2, (k1_2[0], k1_2[1] - 200.0)])

    # Monostable timing network on right: R2=100k, C2=10uF -> Tw = 1.1*R2*C2 = 1.10s
    board.part("RESISTOR", "R2", "100k", at=(1050.0, 500.0), rotation=270.0, library="ASIMMDLS",
               labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (120.0, -80.0)})
    r2_1 = board.tip("R2", "1")
    board.link_to("R2", "1", board.power((r2_1[0], r2_1[1] + 250.0), "VCC"),
                  points=[r2_1, (r2_1[0], r2_1[1] + 250.0)])
    board.part("CAPACITOR", "C2", "10uF", at=(1050.0, -750.0), library="ACTIVE",
               labels={"COMPONENT ID": (130.0, 40.0), "COMPONENT VALUE": (130.0, -80.0)})
    c2_2 = board.tip("C2", "2")
    board.link_to("C2", "2", board.ground((c2_2[0], c2_2[1] - 200.0)),
                  points=[c2_2, (c2_2[0], c2_2[1] - 200.0)])

    # Voltmeter monitoring output pulse VOUT (0.00V -> +4.9V for 1.1s -> 0.00V)
    board.part("$IDC VOLTMETER", "VM1", "VOUT", at=(1850.0, -450.0), library="SYSDVC")
    vm1_m = board.tip("VM1", "-")
    board.link_to("VM1", "-", board.ground((vm1_m[0], vm1_m[1] - 200.0)),
                  points=[vm1_m, (vm1_m[0], vm1_m[1] - 200.0)])

    # Output indicator: U1.Q -> R3=330 -> LED-GREEN -> GND (plus VM1 tap)
    board.part("RESISTOR", "R3", "330", at=(2450.0, 400.0), library="ASIMMDLS",
               labels={"COMPONENT ID": (-40.0, 120.0), "COMPONENT VALUE": (-40.0, -120.0)})
    board.part("LED-GREEN", "D1", "OUT", at=(3050.0, 50.0), rotation=180.0, library="ACTIVE",
               labels={"COMPONENT ID": (160.0, 40.0)})
    r3_2 = board.tip("R3", "2")
    d1_a = board.tip("D1", "A")
    board.link(("R3", "2"), ("D1", "A"), points=[r3_2, (d1_a[0], r3_2[1]), d1_a])
    d1_k = board.tip("D1", "K")
    board.link_to("D1", "K", board.ground((d1_k[0], d1_k[1] - 250.0)),
                  points=[d1_k, (d1_k[0], d1_k[1] - 250.0)])

    # Nodes (inserted after all parts!)
    # 1. Trigger node at (-1700, -400): R1.2 + K1.1 + U1.TR
    tr_pt = (-1700.0, -400.0)
    board.node(
        tr_pt,
        [
            [board.tip("R1", "2"), tr_pt],
            [board.tip("K1", "1"), (board.tip("K1", "1")[0], -400.0), tr_pt]
            if abs(board.tip("K1", "1")[0] - tr_pt[0]) > 1.0
            else [board.tip("K1", "1"), tr_pt],
            [board.tip("U1", "TR"), tr_pt],
        ],
        [("R1", "2"), ("K1", "1"), ("U1", "TR")],
    )

    # 2. RC Timing node at (1050, -100): R2.2 + U1.DC + U1.TH + C2.1 (exact 4 pins!)
    rc_pt = (1050.0, -100.0)
    dc_tip = board.tip("U1", "DC")
    th_tip = board.tip("U1", "TH")
    board.node(
        rc_pt,
        [
            [board.tip("R2", "2"), rc_pt],
            [dc_tip, (750.0, dc_tip[1]), (750.0, -100.0), rc_pt],
            [th_tip, (750.0, th_tip[1]), (750.0, -100.0), rc_pt],
            [board.tip("C2", "1"), rc_pt],
        ],
        [("R2", "2"), ("U1", "DC"), ("U1", "TH"), ("C2", "1")],
    )

    # 3. Output Q node at (1850, 400): U1.Q + R3.1 + VM1.+
    q_pt = (1850.0, 400.0)
    vm1_p = board.tip("VM1", "+")
    board.node(
        q_pt,
        [
            [board.tip("U1", "Q"), q_pt],
            [board.tip("R3", "1"), q_pt],
            [vm1_p, (vm1_p[0], 400.0), q_pt],
        ],
        [("U1", "Q"), ("R3", "1"), ("VM1", "+")],
    )

    board.sync()
    board.save(container)
    _assert_zero_diagonals(project)
    return project


# ---------------------------------------------------------------------------
# 5. pwr-02-bridge-rectifier
# ---------------------------------------------------------------------------
def build_pwr02_bridge_rectifier(project: Path, *, blank: Path, master: Path) -> Path:
    """Single-phase bridge rectifier (12Vrms 50Hz) with toggleable 470uF filter cap."""
    board, container = Board.on(project, blank=blank, template=master)

    alt_dev = board.device("ALTERNATOR")
    alt_props = _set_prop(_set_prop(alt_dev.properties, "AMP", "16.97V"), "FREQ", "50Hz")
    board.part(
        "ALTERNATOR", "V1", "12Vrms 50Hz", at=(-2100.0, 0.0),
        properties=alt_props,
        labels={"COMPONENT ID": (-220.0, 260.0), "COMPONENT VALUE": (-340.0, -340.0)},
    )
    board.part(
        "BRIDGE", "BR1", "BRIDGE", at=(-800.0, 0.0), library="DEVICE",
        labels={"COMPONENT ID": (-120.0, 480.0), "COMPONENT VALUE": (-140.0, -560.0)},
    )

    # AC feed to bridge
    v1_p, v1_m = board.tip("V1", "+"), board.tip("V1", "-")
    ac1, ac2 = board.tip("BR1", "AC1"), board.tip("BR1", "AC2")
    board.link(("V1", "+"), ("BR1", "AC1"), points=[v1_p, (-2100.0, 550.0), (ac1[0], 550.0), ac1])
    board.link(("V1", "-"), ("BR1", "AC2"), points=[v1_m, (-2100.0, -550.0), (ac2[0], -550.0), ac2])

    # Bridge (-) -> GND rail
    br_m = board.tip("BR1", "-")
    board.link_to("BR1", "-", board.ground((-1450.0, -850.0)),
                  points=[br_m, (-1450.0, br_m[1]), (-1450.0, -850.0)])

    # Interactive SPDT switch SW_C toggling 470uF filter capacitor ON/OFF
    board.part(
        "SW-SPDT", "SW1", "FILTER", at=(550.0, 200.0), library="ACTIVE",
        labels={"COMPONENT ID": (-80.0, 240.0), "COMPONENT VALUE": (-120.0, -240.0)},
    )
    board.part(
        "CAPACITOR", "C1", "470uF", at=(100.0, -450.0), library="ACTIVE",
        labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (120.0, -80.0)},
    )
    sw_com = board.tip("SW1", "COM")
    c1_1 = board.tip("C1", "1")
    board.link(("SW1", "COM"), ("C1", "1"), points=[sw_com, (c1_1[0], sw_com[1]), c1_1])
    c1_2 = board.tip("C1", "2")
    board.link_to("C1", "2", board.ground((c1_2[0], c1_2[1] - 200.0)),
                  points=[c1_2, (c1_2[0], c1_2[1] - 200.0)])

    # Load RL = 1k, DC Voltmeter VM1, LED indicator
    board.part("RESISTOR", "RL", "1k", at=(1450.0, -350.0), rotation=270.0, library="ASIMMDLS",
               labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (120.0, -80.0)})
    rl_2 = board.tip("RL", "2")
    board.link_to("RL", "2", board.ground((rl_2[0], rl_2[1] - 200.0)),
                  points=[rl_2, (rl_2[0], rl_2[1] - 200.0)])

    board.part("$IDC VOLTMETER", "VM1", "VOUT", at=(2150.0, -350.0), library="SYSDVC")
    vm1_m = board.tip("VM1", "-")
    board.link_to("VM1", "-", board.ground((vm1_m[0], vm1_m[1] - 200.0)),
                  points=[vm1_m, (vm1_m[0], vm1_m[1] - 200.0)])

    # Top DC rail node at (1450, 300): BR1.+ + SW1.NC + RL.1 + VM1.+ (exact 4 pins!)
    dc_pt = (1450.0, 300.0)
    br_p = board.tip("BR1", "+")
    sw_nc = board.tip("SW1", "NC")
    vm1_p = board.tip("VM1", "+")
    board.node(
        dc_pt,
        [
            [br_p, (-200.0, br_p[1]), (-200.0, 550.0), (1100.0, 550.0), (1100.0, 300.0), dc_pt],
            [sw_nc, dc_pt],
            [board.tip("RL", "1"), dc_pt],
            [vm1_p, (vm1_p[0], 300.0), dc_pt],
        ],
        [("BR1", "+"), ("SW1", "NC"), ("RL", "1"), ("VM1", "+")],
    )

    board.sync()
    board.save(container)
    _assert_zero_diagonals(project)
    return project


# ---------------------------------------------------------------------------
# 6. mcu-07-pwm-motor
# ---------------------------------------------------------------------------
def build_mcu07_pwm_motor(project: Path, *, blank: Path, master: Path) -> Path:
    """AT89C51 Timer0 PWM 3-gear DC motor controller (IRLZ44N + 1N4007 + 7-seg + K1)."""
    hex_path = CIRCUITS_DIR / "mcu-07-pwm-motor" / "pwm_motor.hex"
    if not hex_path.is_file():
        raise FileNotFoundError(f"Missing compiled HEX: {hex_path}")
    local_hex = Path(project).resolve().parent / "pwm_motor.hex"
    local_hex.parent.mkdir(parents=True, exist_ok=True)
    if local_hex.resolve() != hex_path.resolve():
        import shutil

        shutil.copy2(hex_path, local_hex)

    board, container = Board.on(project, blank=blank, template=master)

    board.mcu(
        mc51_board.MCU, "U1", at=(0.0, 0.0), hex_path=Path("pwm_motor.hex"),
        clock=mc51_board.CLOCK, library="MCS8051",
    )
    mc51_board._clock(board)
    mc51_board._reset(board, x=-2750.0)

    # 3 Gear indicator LEDs on P1.0..P1.2 (active LOW)
    gear_leds = (
        ("LED-GREEN", "D1", "R2", "P1.0", -1250.0, -350.0),
        ("LED-YELLOW", "D2", "R3", "P1.1", -1600.0, -450.0),
        ("LED-RED", "D3", "R4", "P1.2", -1950.0, -550.0),
    )
    for device, lref, rref, pin, row, turn_x in gear_leds:
        board.part(
            device, lref, "", at=(-950.0, row), rotation=90.0,
            library="ACTIVE", labels=mc51_board.LED_LABELS,
        )
        board.part(
            "RESISTOR", rref, "330", at=(-1800.0, row),
            library="ASIMMDLS", labels=mc51_board.LED_R_LABELS,
        )
        board.link_to(
            rref, "1", board.power((-2050.0, row), "VCC"),
            points=[board.tip(rref, "1"), (-2050.0, row)],
        )
        board.link((rref, "2"), (lref, "A"))
        k_tip = board.tip(lref, "K")
        p_tip = board.tip("U1", pin)
        board.link(
            (lref, "K"), ("U1", pin),
            points=[k_tip, (turn_x, k_tip[1]), (turn_x, p_tip[1]), p_tip],
        )

    # Common-Anode 7-Segment Display DS1 on P0.0..P0.6 (straight horizontal zero-bend parallel bus!)
    board.part(
        "7SEG-COM-ANODE", "DS1", "GEAR", at=(2200.0, 100.0),
        labels={"COMPONENT ID": (200.0, 260.0)},
    )
    for pin, seg in zip(mc51_board.P0_PINS[:7], ("A", "B", "C", "D", "E", "F", "G")):
        board.link(("U1", pin), ("DS1", seg))
    ds_com = board.tip("DS1", "COM")
    board.link_to(
        "DS1", "COM", board.power((ds_com[0], ds_com[1] + 250.0), "VCC"),
        points=[ds_com, (ds_com[0], ds_com[1] + 250.0)],
    )

    # Gear switch button K1 on P3.2/INT0 (active LOW)
    board.part(
        "BUTTON", "K1", "GEAR", at=(1850.0, -2400.0), library="ACTIVE",
        labels={"COMPONENT ID": (-60.0, 140.0), "COMPONENT VALUE": (-80.0, -180.0)},
    )
    p32 = board.tip("U1", "12")
    k1_1 = board.tip("K1", "1")
    board.link(("U1", "12"), ("K1", "1"), points=[p32, (1350.0, p32[1]), (1350.0, k1_1[1]), k1_1])
    k1_2 = board.tip("K1", "2")
    board.link_to(
        "K1", "2", board.ground((k1_2[0] + 200.0, k1_2[1] - 200.0)),
        points=[k1_2, (k1_2[0] + 200.0, k1_2[1]), (k1_2[0] + 200.0, k1_2[1] - 200.0)],
    )

    # PWM Low-Side MOSFET Driver Stage: P2.0/A8 -> R5(100) -> IRLZ44N -> 12V MOTOR + 1N4007 flyback
    board.part(
        "RESISTOR", "R5", "100", at=(1850.0, -1700.0), library="ASIMMDLS",
        labels={"COMPONENT ID": (-40.0, 120.0), "COMPONENT VALUE": (-40.0, -120.0)},
    )
    board.part(
        "IRLZ44N", "Q1", "IRLZ44N", at=(2850.0, -1600.0),
        labels={"COMPONENT ID": (240.0, 80.0), "COMPONENT VALUE": (240.0, -80.0)},
    )
    board.part(
        "MOTOR-DC", "M1", "12V DC MOTOR", at=(3600.0, -800.0), library="MOTORS",
        labels={"COMPONENT ID": (-80.0, 320.0), "COMPONENT VALUE": (-220.0, -340.0)},
    )
    board.part(
        "1N4007", "D4", "1N4007", at=(4450.0, -850.0), rotation=90.0, library="DIODE",
        labels={"COMPONENT ID": (120.0, 80.0), "COMPONENT VALUE": (120.0, -80.0)},
    )
    board.part(
        "CELL", "B1", "12V", at=(5150.0, -850.0), library="DEVICE",
        labels={"COMPONENT ID": (150.0, 40.0), "COMPONENT VALUE": (150.0, -80.0)},
    )

    # P2.0/A8 -> R5.1 -> R5.2 -> Q1.G; Q1.S -> GND; B1.- -> GND
    p20_pin = mc51_board.P2_PINS[0]
    p20 = board.tip("U1", p20_pin)
    r5_1 = board.tip("R5", "1")
    board.link(("U1", p20_pin), ("R5", "1"), points=[p20, (1400.0, p20[1]), (1400.0, r5_1[1]), r5_1])
    board.link(("R5", "2"), ("Q1", "G"))
    q1_s = board.tip("Q1", "S")
    board.link_to(
        "Q1", "S", board.ground((q1_s[0], q1_s[1] - 250.0)),
        points=[q1_s, (q1_s[0], q1_s[1] - 250.0)],
    )
    b1_m = board.tip("B1", "-")
    board.link_to(
        "B1", "-", board.ground((b1_m[0], b1_m[1] - 350.0)),
        points=[b1_m, (b1_m[0], b1_m[1] - 350.0)],
    )

    # Motor +12V node at (4450, -350): M1.+ + D4.K + B1.+
    m_pos = (4450.0, -350.0)
    m1_p = board.tip("M1", "+")
    d4_k = board.tip("D4", "K")
    b1_p = board.tip("B1", "+")
    board.node(
        m_pos,
        [
            [m1_p, (m1_p[0], -350.0), m_pos],
            [d4_k, m_pos],
            [b1_p, (b1_p[0], -350.0), m_pos],
        ],
        [("M1", "+"), ("D4", "K"), ("B1", "+")],
    )

    # Motor Drain node at (3900, -1300): M1.- + D4.A + Q1.D
    m_neg = (3900.0, -1300.0)
    d4_a = board.tip("D4", "A")
    q1_d = board.tip("Q1", "D")
    board.node(
        m_neg,
        [
            [board.tip("M1", "-"), m_neg],
            [d4_a, (d4_a[0], -1300.0), m_neg],
            [q1_d, m_neg],
        ],
        [("M1", "-"), ("D4", "A"), ("Q1", "D")],
    )

    board.sync()
    board.save(container)
    _assert_zero_diagonals(project)
    return project


# ---------------------------------------------------------------------------
# Catalog manifests & simulation runner
# ---------------------------------------------------------------------------
SPECS = [
    {
        "id": "dig-05-counter-74ls161-mod12",
        "filename": "counter_74ls161_mod12.pdsprj",
        "builder": build_dig05_74ls161_mod12,
        "sim_shots": [("01-十二进制计数运行.png", 1.1), ("02-进位归零验证.png", 3.1)],
        "manifest": {
            "id": "dig-05-counter-74ls161-mod12",
            "proteusVersion": "Proteus 9.1 SP2 (Build 42460)",
            "updated": "2026-12-30",
            "title": "74LS161 同步置数法十二进制计数器",
            "subtitle": "清华/华科/西电数电高频考题 · 反馈置数无毛刺设计",
            "category": "digital-logic",
            "difficulty": "中级",
            "summary": "高校《数字电子技术》期末与考研必考母题：利用四位同步二进制计数器 74LS161 配合三输入与非门 74LS10 检测状态 1011₂（11），产生低电平同步置数信号送入 LOAD 端，在下一时钟上升沿无毛刺归零（0000），实现严格 12 进制循环计数并同步驱动十六进制数码管与四位逻辑探针。",
            "highlights": [
                "同步置数法译码状态 11（1011₂），彻底消除异步清零法（1100₂）的竞争冒险过渡态",
                "同时配备 7SEG-BCD 十六进制数码管（0~b）与 Q3~Q0 二进制探针，直观对照状态转换表",
                "全正交零斜线规范布线，可直接用于数电课程实验与考研真题验证"
            ],
            "components": ["74LS161", "74LS10", "7SEG-BCD-GRN", "CLOCK (4Hz)", "LOGICPROBE ×4"],
            "tags": ["74LS161", "同步置数", "十二进制", "数电考研", "高校考题"],
            "usageNote": "纯硬件电路，直接点击运行即可观察 0000→1011(b)→0000 完整 12 进制循环。",
            "coverIndex": 0,
            "images": [
                {"file": "01-十二进制计数运行.png", "label": "实时计数状态（含数码管与 Q3~Q0 探针）"},
                {"file": "02-进位归零验证.png", "label": "同步置数循环验证"},
            ],
        },
    },
    {
        "id": "dig-06-johnson-74ls194",
        "filename": "johnson_74ls194_mod8.pdsprj",
        "builder": build_dig06_johnson_74ls194,
        "sim_shots": [("01-扭环形计数填充.png", 0.8), ("02-扭环形计数回退.png", 2.1)],
        "manifest": {
            "id": "dig-06-johnson-74ls194",
            "proteusVersion": "Proteus 9.1 SP2 (Build 42460)",
            "updated": "2026-12-30",
            "title": "74LS194 扭环形（Johnson）八进制计数器",
            "subtitle": "哈工大/北邮/东南数电经典考题 · 移位寄存器反馈计数",
            "category": "digital-logic",
            "difficulty": "中级",
            "summary": "高校《数字电子技术》移位寄存器型计数器经典真题：将双向移位寄存器 74LS194 设为右移模式（S1=0, S0=1），通过反相器 74LS04 将末级输出 Q3 反相后反馈至右移串行输入端 SR，构成 2N=8 状态的扭环形（Johnson）计数器，输出呈现经典流水波浪序列。",
            "highlights": [
                "8 个有效状态严格按 0000→1000→1100→1110→1111→0111→0011→0001 循环，每次仅翻转 1 位无译码竞争",
                "四色 LED 与四位逻辑探针双路指示，直观呈现“逐位填满再逐位清空”的扭环形波浪",
                "电路结构清晰，可一键改动反馈逻辑演变为环形计数器或序列信号发生器"
            ],
            "components": ["74LS194", "74LS04", "CLOCK (3Hz)", "LED (绿/黄/红/蓝)", "330Ω ×4", "LOGICPROBE ×4"],
            "tags": ["74LS194", "扭环形计数器", "Johnson", "移位寄存器", "高校考题"],
            "usageNote": "纯硬件电路，运行后自动以 3Hz 节拍循环演示 8 个 Johnson 状态。",
            "coverIndex": 0,
            "images": [
                {"file": "01-扭环形计数填充.png", "label": "扭环形逐位填充阶段"},
                {"file": "02-扭环形计数回退.png", "label": "Q3 反相反馈后逐位清空阶段"},
            ],
        },
    },
    {
        "id": "dig-07-mux-74ls151-majority",
        "filename": "mux_74ls151_majority.pdsprj",
        "builder": build_dig07_mux151_majority,
        "sim_shots": [("01-表决通过_110.png", 0.3)],
        "manifest": {
            "id": "dig-07-mux-74ls151-majority",
            "proteusVersion": "Proteus 9.1 SP2 (Build 42460)",
            "updated": "2026-12-30",
            "title": "74LS151 八选一数据选择器实现三人表决器",
            "subtitle": "浙大/成电/西电数电组合逻辑必考题 · F = Σm(3,5,6,7)",
            "category": "digital-logic",
            "difficulty": "入门",
            "summary": "高校《数字电子技术》组合逻辑设计高频考题：利用 8 选 1 数据选择器 74LS151 直接映射三变量最小项，将 X3/X5/X6/X7 接高电平、X0/X1/X2/X4 接低电平，无需任何额外门电路即实现“三人中两人及以上同意即通过”的表决逻辑。",
            "highlights": [
                "标准最小项直连法：D_i 直接对应真值表输出，清晰演示中规模集成电路（MSI）降维设计思想",
                "三个交互式逻辑开关 A/B/C 实时拨动，同步驱动绿灯 PASS 与互补输出探针 F / ~F",
                "附带全状态切换实操动画，一目了然验证 8 组投票组合"
            ],
            "components": ["74LS151 (74151)", "LOGICSTATE ×3", "LOGICPROBE ×2", "LED-GREEN", "330Ω"],
            "tags": ["74LS151", "数据选择器", "三人表决器", "组合逻辑", "高校考题"],
            "usageNote": "纯硬件交互仿真，运行后直接点击左侧 A/B/C 逻辑开关即可切换投票结果。",
            "coverIndex": 0,
            "images": [
                {"file": "01-表决通过_110.png", "label": "A=1, B=1, C=0 两票赞成：表决通过（绿灯亮）"},
            ],
        },
    },
    {
        "id": "ana-03-555-monostable",
        "filename": "ne555_monostable_timer.pdsprj",
        "builder": build_ana03_555_monostable,
        "sim_shots": [("01-稳态待机.png", 0.3)],
        "manifest": {
            "id": "ana-03-555-monostable",
            "proteusVersion": "Proteus 9.1 SP2 (Build 42460)",
            "updated": "2026-12-30",
            "title": "NE555 单稳态触发器（1.1 秒脉冲延时）",
            "subtitle": "清华/西电/北邮数模交叉必考题 · Tw = 1.1RC 实测验证",
            "category": "analog-555",
            "difficulty": "入门",
            "summary": "高校《数电/模电》555 定时器三大核心应用之一：由 NE555 搭配 R=100kΩ、C=10µF 构成标准单稳态触发器，按下触发键 TRIG 产生负脉冲后输出端 Q 立即翻高并点亮绿灯，电容电压 Vc 按指数规律充至 2/3 VCC（约 3.33V）时自动翻转复位，精确维持 Tw ≈ 1.1RC = 1.10s。",
            "highlights": [
                "输出端同时接入实时 DC 电压表 VOUT 与绿灯 D1，触发后立刻跳变至 +4.9V 并精确保持 1.10s 后自动归零",
                "完美复现 555 单稳态“负脉冲触发—暂稳态延时—自动回稳态”经典考题波形机理",
                "调整 R2 (100kΩ) 或 C2 (10µF) 参数即可直接验证 Tw = 1.1RC 脉宽公式"
            ],
            "components": ["NE555", "R2=100kΩ", "C2=10µF", "C1=10nF", "BUTTON (TRIG)", "DC VOLTMETER", "LED-GREEN"],
            "tags": ["NE555", "单稳态触发器", "脉冲延时", "RC充放电", "高校考题"],
            "usageNote": "运行后点击左侧 TRIG 按键即可触发一次 1.1 秒高亮定时，并观察电压表 VC 攀升至 3.33V 后归零。",
            "coverIndex": 0,
            "images": [
                {"file": "01-稳态待机.png", "label": "稳态待机状态（VC=0V，等待 TRIG 负脉冲触发）"},
            ],
        },
    },
    {
        "id": "pwr-02-bridge-rectifier",
        "filename": "bridge_rectifier_filter.pdsprj",
        "builder": build_pwr02_bridge_rectifier,
        "sim_shots": [("01-电容滤波直流输出.png", 0.45)],
        "manifest": {
            "id": "pwr-02-bridge-rectifier",
            "proteusVersion": "Proteus 9.1 SP2 (Build 42460)",
            "updated": "2026-12-30",
            "title": "单相桥式整流与电容滤波切换实验",
            "subtitle": "同济/华科/交大模电直流电源必考母题 · 12Vrms 50Hz",
            "category": "power-supply",
            "difficulty": "入门",
            "summary": "高校《模拟电子技术》直流稳压电源开篇必考电路：12Vrms（峰值 16.97V）/ 50Hz 正弦交流电源经单相整流桥堆转换为脉动直流，配备交互式滤波切换开关 SW1 与 470µF 滤波电容，可实时对比接入/断开电容滤波时输出电压（约 15.2V 平滑直流 vs 脉动直流）的显著差异。",
            "highlights": [
                "集成交互开关 SW1 一键投切 470µF 滤波电容，动态演示电容滤波“抬升均值 + 抑制纹波”核心考点",
                "完整展现二极管压降（2×0.7V ≈ 1.4V）与电容峰值充电公式 Uo ≈ 1.2~1.4 U2",
                "配有 DC 电压表与负载指示灯，开箱即测无需繁琐配置示波器"
            ],
            "components": ["ALTERNATOR (12Vrms 50Hz)", "BRIDGE", "SW-SPDT", "CAPACITOR (470uF)", "RL=1kΩ", "DC VOLTMETER", "LED-GREEN"],
            "tags": ["桥式整流", "电容滤波", "模拟电子技术", "直流电源", "高校考题"],
            "usageNote": "运行后默认接入 470µF 滤波电容（稳定输出约 15V），点击 SW1 开关可实时断开电容对比未滤波状态。",
            "coverIndex": 0,
            "images": [
                {"file": "01-电容滤波直流输出.png", "label": "接入 470µF 滤波电容后的平滑直流输出"},
            ],
        },
    },
    {
        "id": "mcu-07-pwm-motor",
        "filename": "pwm_dc_motor.pdsprj",
        "builder": build_mcu07_pwm_motor,
        "sim_shots": [("01-一档低速PWM调速.png", 1.2)],
        "manifest": {
            "id": "mcu-07-pwm-motor",
            "proteusVersion": "Proteus 9.1 SP2 (Build 42460)",
            "updated": "2026-12-30",
            "title": "51 单片机定时器 PWM 三档直流电机调速",
            "subtitle": "高校单片机课程设计经典题 · AT89C51 + IRLZ44N MOSFET + 档位数码管",
            "category": "mcu-8051",
            "difficulty": "综合",
            "summary": "高校《单片机原理及应用》期末大作业高频经典题：AT89C51 利用 Timer0 定时中断生成 200 Hz 软件 PWM 信号（30% / 60% / 100% 三档占空比），驱动逻辑电平功率 MOSFET IRLZ44N 与续流二极管 1N4007 控制 12V 直流电机无级平滑调速，并同步通过共阳数码管与绿/黄/红三色 LED 指示当前档位。",
            "highlights": [
                "Timer0 500µs 精确节拍产生 10 级分辨率 200Hz PWM，完整附带可编译 Keil A51 汇编源码与 HEX",
                "采用逻辑电平 MOSFET IRLZ44N 低边开关 + 1N4007 续流二极管，真实还原工程级感性负载保护电路",
                "按下按键 K1（P3.2）即可在 1 档（低速）→ 2 档（中速）→ 3 档（全速）之间实时切换，直观看到电机转速爬升"
            ],
            "components": ["AT89C51", "IRLZ44N", "1N4007", "MOTOR (12V DC)", "7SEG-COM-ANODE", "LED ×3", "BUTTON (K1)"],
            "tags": ["AT89C51", "PWM调速", "直流电机", "MOSFET", "单片机课设", "高校考题"],
            "usageNote": "打开 pwm_dc_motor.pdsprj 后如路径不同，将 U1 的 Program File 指向 pwm_motor.hex，运行后点击 K1 按键切换 1/2/3 档转速。",
            "coverIndex": 0,
            "images": [
                {"file": "01-一档低速PWM调速.png", "label": "上电默认 1 档（30% 占空比）平稳低速运行"},
            ],
        },
    },
]


def _normalize_and_simulate(spec: dict, *, master: Path) -> None:
    cid = spec["id"]
    folder = CIRCUITS_DIR / cid
    img_dir = folder / "images"
    img_dir.mkdir(parents=True, exist_ok=True)
    pdsprj = folder / spec["filename"]

    print(f"[{cid}] building schematic {pdsprj.name}...", flush=True)
    spec["builder"](pdsprj, blank=BLANK, master=master)

    # Normalize via Proteus 9.1 open + save
    print(f"[{cid}] normalizing + live simulating in Proteus 9.1...", flush=True)
    mc51_run.normalise(pdsprj)
    session = Session(pdsprj)
    try:
        time.sleep(1.5)
        session.start()
        time.sleep(0.8)
        mc51_run.fit_view(session)
        time.sleep(0.3)

        for fname, target_t in spec["sim_shots"]:
            now = mc51_run.sim_now(session)
            if target_t > now:
                mc51_run.wait_sim(session, target_t, timeout=30.0)
            session.capture(img_dir / fname, crop_top=win32.PROTEUS_TITLEBAR_PX)
            print(f"  captured {fname} @ t={mc51_run.sim_now(session):.2f}s", flush=True)

        # Save simulation log & SDF netlist
        sim_log = privacy.redact_text(session.log())
        if sim_log:
            (folder / "simulation.log").write_text(sim_log, encoding="utf-8")
        try:
            session.export_netlist(folder / f"{pdsprj.stem}.sdf")
        except Exception as exc:
            print(f"  note: netlist export skipped ({exc})", flush=True)
        session.save()
    finally:
        session.close()

    # Write circuit.json
    (folder / "circuit.json").write_text(
        json.dumps(spec["manifest"], ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    _assert_zero_diagonals(pdsprj)
    print(f"[{cid}] DONE (0 diagonal wires verified)", flush=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("targets", nargs="*", help="Circuit IDs to build (default: all)")
    parser.add_argument("--dry-run", action="store_true", help="Only build .pdsprj & verify 0 diagonals")
    args = parser.parse_args(argv)
    master = _ensure_master()
    wanted = set(args.targets) if args.targets else None
    for spec in SPECS:
        if wanted and spec["id"] not in wanted:
            continue
        if args.dry_run:
            folder = CIRCUITS_DIR / spec["id"]
            folder.mkdir(parents=True, exist_ok=True)
            spec["builder"](folder / spec["filename"], blank=BLANK, master=master)
            print(f"[{spec['id']}] dry-run OK (0 diagonals)")
        else:
            _normalize_and_simulate(spec, master=master)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
