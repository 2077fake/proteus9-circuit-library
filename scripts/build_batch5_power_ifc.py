"""Batch #5: 5 Power Supply + 3 Motor/Interface Exam Circuits (pwr-03..07, ifc-02..04).

  pwr-03-zener-regulator     : 1N4733A (5.1V) Zener Shunt Voltage Regulator (9V/12V input toggle)
  pwr-04-dual-7812-7912      : 7812 / 7912 Symmetric +/-12V Dual-Rail Power Supply
  pwr-05-lm317-adjustable    : LM317T Adjustable Regulator (5.0V / 9.0V Switchable)
  pwr-06-halfwave-rectifier  : Single-Phase Half-Wave Rectifier with Toggleable 470uF Filter
  pwr-07-voltage-doubler     : Greinacher Voltage Doubler (12Vrms AC -> ~31V DC)
  ifc-02-bjt-relay-driver    : 2N2222 + 12V Relay + 1N4007 Flyback Dual-LED Load Driver
  ifc-03-optocoupler-pc817   : PC817 Optocoupler 5V-to-12V Galvanic Isolation Driver
  ifc-04-mosfet-switch       : IRLZ44N Logic-Level MOSFET Low-Side 12V DC Motor Switch
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import circuit_runner as cr
from pds9_automatic_api.project.board import Board


def _vm_to_gnd(board: Board, ref: str, val: str, at: tuple[float, float]) -> None:
    board.part("$IDC VOLTMETER", ref, val, at=at, library="SYSDVC")
    vm_m = board.tip(ref, "-")
    board.link_to(ref, "-", board.ground((vm_m[0], vm_m[1] - 200.0)), points=[vm_m, (vm_m[0], vm_m[1] - 200.0)])


def _logic_sw(board: Board, ref: str, val: str, state: str, at: tuple[float, float]) -> None:
    dev = board.device("LOGICSTATE", library="ACTIVE")
    board.part(
        "LOGICSTATE", ref, val, at=at, library="ACTIVE",
        properties=cr.set_prop(dev.properties, "STATE", state),
        labels={"COMPONENT ID": (-120.0, 140.0), "COMPONENT VALUE": (-120.0, -180.0)},
    )


# ---------------------------------------------------------------------------
# pwr-03-zener-regulator
# ---------------------------------------------------------------------------
def build_pwr03_zener_regulator(project: Path, *, blank: Path, master: Path) -> Path:
    """1N4733A (5.1V) Zener shunt regulator with switchable 9V/12V unregulated input."""
    board, container = Board.on(project, blank=blank, template=master)

    board.part("CELL", "B1", "9V", at=(-2450.0, 400.0), library="DEVICE",
               labels={"COMPONENT ID": (-200.0, 40.0), "COMPONENT VALUE": (-200.0, -80.0)})
    board.part("CELL", "B2", "12V", at=(-2450.0, -350.0), library="DEVICE",
               labels={"COMPONENT ID": (-200.0, 40.0), "COMPONENT VALUE": (-200.0, -80.0)})
    for bref in ("B1", "B2"):
        bm = board.tip(bref, "-")
        board.link_to(bref, "-", board.ground((bm[0], bm[1] - 180.0)), points=[bm, (bm[0], bm[1] - 180.0)])

    board.part("SW-SPDT", "SW1", "9V/12V", at=(-1650.0, 100.0), rotation=180.0, library="ACTIVE",
               labels={"COMPONENT ID": (-80.0, 220.0), "COMPONENT VALUE": (-120.0, -240.0)})
    nc, no = board.tip("SW1", "NC"), board.tip("SW1", "NO")
    top_pin, bot_pin = ("NC", "NO") if nc[1] > no[1] else ("NO", "NC")
    tp, bp = board.tip("SW1", top_pin), board.tip("SW1", bot_pin)
    board.link(("B1", "+"), ("SW1", top_pin), points=[board.tip("B1", "+"), (-2450.0, tp[1]), tp])
    board.link(("B2", "+"), ("SW1", bot_pin), points=[board.tip("B2", "+"), (-2450.0, bp[1]), bp])

    _vm_to_gnd(board, "VM1", "VIN", (-1100.0, -450.0))

    board.part("RESISTOR", "R1", "220", at=(-300.0, 100.0), library="ASIMMDLS",
               labels={"COMPONENT ID": (-40.0, 120.0), "COMPONENT VALUE": (-40.0, -120.0)})
    # 1N4733A Zener (reverse biased: K on top rail, A to GND -> rotation=90!)
    board.part("1N4733A", "DZ1", "5.1V", at=(650.0, -450.0), rotation=90.0, library="ZENERF",
               labels={"COMPONENT ID": (120.0, 60.0), "COMPONENT VALUE": (120.0, -60.0)})
    dz_a = board.tip("DZ1", "A")
    board.link_to("DZ1", "A", board.ground((dz_a[0], dz_a[1] - 200.0)), points=[dz_a, (dz_a[0], dz_a[1] - 200.0)])

    board.part("RESISTOR", "R2", "1k", at=(1450.0, -450.0), rotation=270.0, library="ASIMMDLS",
               labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (120.0, -80.0)})
    r2_2 = board.tip("R2", "2")
    board.link_to("R2", "2", board.ground((r2_2[0], r2_2[1] - 200.0)), points=[r2_2, (r2_2[0], r2_2[1] - 200.0)])

    _vm_to_gnd(board, "VM2", "VOUT", (2150.0, -450.0))

    # Nodes (always last!)
    in_pt = (-1100.0, 100.0)
    board.node(in_pt, [
        [board.tip("SW1", "COM"), in_pt],
        [board.tip("VM1", "+"), in_pt],
        [board.tip("R1", "1"), in_pt],
    ], [("SW1", "COM"), ("VM1", "+"), ("R1", "1")])

    out_pt = (650.0, 100.0)
    board.node(out_pt, [
        [board.tip("R1", "2"), out_pt],
        [board.tip("DZ1", "K"), out_pt],
        [board.tip("R2", "1"), (1450.0, 100.0), out_pt],
        [board.tip("VM2", "+"), (2150.0, 100.0), out_pt],
    ], [("R1", "2"), ("DZ1", "K"), ("R2", "1"), ("VM2", "+")])

    board.sync()
    board.save(container)
    return project


# ---------------------------------------------------------------------------
# pwr-04-dual-7812-7912
# ---------------------------------------------------------------------------
def build_pwr04_dual_7812_7912(project: Path, *, blank: Path, master: Path) -> Path:
    """Symmetric +/-12V Dual-Rail Linear Power Supply using 7812 and 7912 (+/-15V in)."""
    board, container = Board.on(project, blank=blank, template=master)

    # Top rail: +15V -> 7812 -> +12.0V
    board.part("CELL", "B1", "15V", at=(-2150.0, 700.0), library="DEVICE",
               labels={"COMPONENT ID": (-220.0, 40.0), "COMPONENT VALUE": (-220.0, -80.0)})
    b1_m = board.tip("B1", "-")
    board.link_to("B1", "-", board.ground((b1_m[0], b1_m[1] - 180.0)), points=[b1_m, (b1_m[0], b1_m[1] - 180.0)])

    board.part("7812", "U1", "7812", at=(0.0, 950.0), library="ANALOG",
               labels={"COMPONENT ID": (-100.0, 260.0), "COMPONENT VALUE": (-100.0, 140.0)})
    u1_g = board.tip("U1", "GND")
    board.link_to("U1", "GND", board.ground((u1_g[0], u1_g[1] - 180.0)), points=[u1_g, (u1_g[0], u1_g[1] - 180.0)])

    board.part("CAPACITOR", "C1", "100uF", at=(-1100.0, 500.0), library="ACTIVE",
               labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (120.0, -80.0)})
    c1_2 = board.tip("C1", "2")
    board.link_to("C1", "2", board.ground((c1_2[0], c1_2[1] - 150.0)), points=[c1_2, (c1_2[0], c1_2[1] - 150.0)])

    board.part("CAPACITOR", "C2", "100uF", at=(1100.0, 500.0), library="ACTIVE",
               labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (120.0, -80.0)})
    c2_2 = board.tip("C2", "2")
    board.link_to("C2", "2", board.ground((c2_2[0], c2_2[1] - 150.0)), points=[c2_2, (c2_2[0], c2_2[1] - 150.0)])

    _vm_to_gnd(board, "VM1", "+12V", (1950.0, 500.0))

    # Bottom rail: -15V (B2 '+' grounded, '-' is -15V!) -> 7912 -> -12.0V
    board.part("CELL", "B2", "15V", at=(-2150.0, -700.0), library="DEVICE",
               labels={"COMPONENT ID": (-220.0, 40.0), "COMPONENT VALUE": (-220.0, -80.0)})
    b2_p = board.tip("B2", "+")
    board.link_to("B2", "+", board.ground((b2_p[0], b2_p[1] + 180.0)), points=[b2_p, (b2_p[0], b2_p[1] + 180.0)])

    board.part("7912", "U2", "7912", at=(0.0, -950.0), library="ANALOG",
               labels={"COMPONENT ID": (-100.0, 260.0), "COMPONENT VALUE": (-100.0, 140.0)})
    u2_g = board.tip("U2", "GND")
    board.link_to("U2", "GND", board.ground((u2_g[0], u2_g[1] - 180.0)), points=[u2_g, (u2_g[0], u2_g[1] - 180.0)])

    board.part("CAPACITOR", "C3", "100uF", at=(-1100.0, -1400.0), library="ACTIVE",
               labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (120.0, -80.0)})
    c3_2 = board.tip("C3", "2")
    board.link_to("C3", "2", board.ground((c3_2[0], c3_2[1] - 150.0)), points=[c3_2, (c3_2[0], c3_2[1] - 150.0)])

    board.part("CAPACITOR", "C4", "100uF", at=(1100.0, -1400.0), library="ACTIVE",
               labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (120.0, -80.0)})
    c4_2 = board.tip("C4", "2")
    board.link_to("C4", "2", board.ground((c4_2[0], c4_2[1] - 150.0)), points=[c4_2, (c4_2[0], c4_2[1] - 150.0)])

    _vm_to_gnd(board, "VM2", "-12V", (1950.0, -1400.0))

    # Nodes (always last!)
    p_in = (-1100.0, 950.0)
    board.node(p_in, [
        [board.tip("B1", "+"), (-2150.0, 950.0), p_in],
        [board.tip("C1", "1"), p_in],
        [board.tip("U1", "VI"), p_in],
    ], [("B1", "+"), ("C1", "1"), ("U1", "VI")])

    p_out = (1100.0, 950.0)
    board.node(p_out, [
        [board.tip("U1", "VO"), p_out],
        [board.tip("C2", "1"), p_out],
        [board.tip("VM1", "+"), (1950.0, 950.0), p_out],
    ], [("U1", "VO"), ("C2", "1"), ("VM1", "+")])

    n_in = (-1100.0, -950.0)
    board.node(n_in, [
        [board.tip("B2", "-"), (-2150.0, -950.0), n_in],
        [board.tip("C3", "1"), n_in],
        [board.tip("U2", "VI"), n_in],
    ], [("B2", "-"), ("C3", "1"), ("U2", "VI")])

    n_out = (1100.0, -950.0)
    board.node(n_out, [
        [board.tip("U2", "VO"), n_out],
        [board.tip("C4", "1"), n_out],
        [board.tip("VM2", "+"), (1950.0, -950.0), n_out],
    ], [("U2", "VO"), ("C4", "1"), ("VM2", "+")])

    board.sync()
    board.save(container)
    return project


# ---------------------------------------------------------------------------
# pwr-05-lm317-adjustable
# ---------------------------------------------------------------------------
def build_pwr05_lm317(project: Path, *, blank: Path, master: Path) -> Path:
    """LM317T adjustable regulator: R1=240, switchable R2=720 (~5.0V) vs 1.5k (~9.1V)."""
    board, container = Board.on(project, blank=blank, template=master)

    board.part("CELL", "B1", "15V", at=(-2000.0, -200.0), library="DEVICE",
               labels={"COMPONENT ID": (-220.0, 40.0), "COMPONENT VALUE": (-220.0, -80.0)})
    b1_m = board.tip("B1", "-")
    board.link_to("B1", "-", board.ground((b1_m[0], b1_m[1] - 250.0)), points=[b1_m, (b1_m[0], b1_m[1] - 250.0)])

    board.part("CAPACITOR", "C1", "10uF", at=(-1200.0, -450.0), library="ACTIVE",
               labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (120.0, -80.0)})
    c1_2 = board.tip("C1", "2")
    board.link_to("C1", "2", board.ground((c1_2[0], c1_2[1] - 180.0)), points=[c1_2, (c1_2[0], c1_2[1] - 180.0)])

    board.part("LM317T", "U1", "LM317T", at=(0.0, 100.0),
               labels={"COMPONENT ID": (-100.0, 260.0), "COMPONENT VALUE": (-100.0, 140.0)})

    # Feedback R1 = 240 Ohm from VO to ADJ; SPDT SW1 switches R2=720 (~5V) vs R3=1.5k (~9.1V) to GND!
    board.part("RESISTOR", "R1", "240", at=(1050.0, -200.0), rotation=270.0, library="ASIMMDLS",
               labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (120.0, -80.0)})
    board.part("SW-SPDT", "SW1", "5V/9V", at=(400.0, -900.0), library="ACTIVE",
               labels={"COMPONENT ID": (-80.0, 220.0), "COMPONENT VALUE": (-120.0, -240.0)})

    board.part("RESISTOR", "R2", "720", at=(1050.0, -1100.0), rotation=270.0, library="ASIMMDLS",
               labels={"COMPONENT ID": (110.0, 40.0), "COMPONENT VALUE": (110.0, -80.0)})
    r2_2 = board.tip("R2", "2")
    board.link_to("R2", "2", board.ground((r2_2[0], r2_2[1] - 180.0)), points=[r2_2, (r2_2[0], r2_2[1] - 180.0)])

    board.part("RESISTOR", "R3", "1.5k", at=(1650.0, -1100.0), rotation=270.0, library="ASIMMDLS",
               labels={"COMPONENT ID": (110.0, 40.0), "COMPONENT VALUE": (110.0, -80.0)})
    r3_2 = board.tip("R3", "2")
    board.link_to("R3", "2", board.ground((r3_2[0], r3_2[1] - 180.0)), points=[r3_2, (r3_2[0], r3_2[1] - 180.0)])

    board.link(("SW1", "NC"), ("R2", "1"), points=[board.tip("SW1", "NC"), (1050.0, -800.0), board.tip("R2", "1")])
    board.link(("SW1", "NO"), ("R3", "1"), points=[board.tip("SW1", "NO"), (1650.0, -1000.0), board.tip("R3", "1")])

    board.part("CAPACITOR", "C2", "100uF", at=(2150.0, -450.0), library="ACTIVE",
               labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (120.0, -80.0)})
    c2_2 = board.tip("C2", "2")
    board.link_to("C2", "2", board.ground((c2_2[0], c2_2[1] - 180.0)), points=[c2_2, (c2_2[0], c2_2[1] - 180.0)])

    _vm_to_gnd(board, "VM1", "VOUT", (2850.0, -450.0))

    # Nodes (always last!)
    in_pt = (-1200.0, 100.0)
    board.node(in_pt, [
        [board.tip("B1", "+"), (-2000.0, 100.0), in_pt],
        [board.tip("C1", "1"), in_pt],
        [board.tip("U1", "VI"), in_pt],
    ], [("B1", "+"), ("C1", "1"), ("U1", "VI")])

    adj_pt = (0.0, -600.0)
    board.node(adj_pt, [
        [board.tip("U1", "ADJ"), adj_pt],
        [board.tip("R1", "2"), (1050.0, -600.0), adj_pt],
        [board.tip("SW1", "COM"), (0.0, -900.0), adj_pt],
    ], [("U1", "ADJ"), ("R1", "2"), ("SW1", "COM")])

    out_pt = (1050.0, 100.0)
    board.node(out_pt, [
        [board.tip("U1", "VO"), out_pt],
        [board.tip("R1", "1"), out_pt],
        [board.tip("C2", "1"), (2150.0, 100.0), out_pt],
        [board.tip("VM1", "+"), (2850.0, 100.0), out_pt],
    ], [("U1", "VO"), ("R1", "1"), ("C2", "1"), ("VM1", "+")])

    board.sync()
    board.save(container)
    return project


# ---------------------------------------------------------------------------
# pwr-06-halfwave-rectifier
# ---------------------------------------------------------------------------
def build_pwr06_halfwave(project: Path, *, blank: Path, master: Path) -> Path:
    """Single-phase half-wave rectifier (12Vrms 50Hz + 1N4007 + switchable 470uF cap)."""
    board, container = Board.on(project, blank=blank, template=master)

    alt_dev = board.device("ALTERNATOR")
    alt_props = cr.set_prop(cr.set_prop(alt_dev.properties, "AMP", "16.97V"), "FREQ", "50Hz")
    board.part("ALTERNATOR", "V1", "12Vrms 50Hz", at=(-2000.0, -150.0), properties=alt_props,
               labels={"COMPONENT ID": (-220.0, 260.0), "COMPONENT VALUE": (-340.0, -340.0)})
    v1_m = board.tip("V1", "-")
    board.link_to("V1", "-", board.ground((v1_m[0], v1_m[1] - 250.0)), points=[v1_m, (v1_m[0], v1_m[1] - 250.0)])

    board.part("1N4007", "D1", "1N4007", at=(-950.0, 300.0), library="DIODE",
               labels={"COMPONENT ID": (-40.0, 140.0), "COMPONENT VALUE": (-60.0, -150.0)})
    v1_p, d1_a = board.tip("V1", "+"), board.tip("D1", "A")
    board.link(("V1", "+"), ("D1", "A"), points=[v1_p, (-2000.0, 300.0), d1_a])

    board.part("SW-SPDT", "SW1", "FILTER", at=(350.0, 200.0), library="ACTIVE",
               labels={"COMPONENT ID": (-80.0, 240.0), "COMPONENT VALUE": (-120.0, -240.0)})
    board.part("CAPACITOR", "C1", "470uF", at=(-100.0, -450.0), library="ACTIVE",
               labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (120.0, -80.0)})
    sw_c, c1_1 = board.tip("SW1", "COM"), board.tip("C1", "1")
    board.link(("SW1", "COM"), ("C1", "1"), points=[sw_c, (c1_1[0], sw_c[1]), c1_1])
    c1_2 = board.tip("C1", "2")
    board.link_to("C1", "2", board.ground((c1_2[0], c1_2[1] - 200.0)), points=[c1_2, (c1_2[0], c1_2[1] - 200.0)])

    board.part("RESISTOR", "R1", "1k", at=(1250.0, -350.0), rotation=270.0, library="ASIMMDLS",
               labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (120.0, -80.0)})
    r1_2 = board.tip("R1", "2")
    board.link_to("R1", "2", board.ground((r1_2[0], r1_2[1] - 200.0)), points=[r1_2, (r1_2[0], r1_2[1] - 200.0)])

    _vm_to_gnd(board, "VM1", "VOUT", (1950.0, -350.0))

    dc_pt = (1250.0, 300.0)
    board.node(dc_pt, [
        [board.tip("D1", "K"), (-400.0, 300.0), (-400.0, 550.0), (950.0, 550.0), (950.0, 300.0), dc_pt],
        [board.tip("SW1", "NC"), dc_pt],
        [board.tip("R1", "1"), dc_pt],
        [board.tip("VM1", "+"), (1950.0, 300.0), dc_pt],
    ], [("D1", "K"), ("SW1", "NC"), ("R1", "1"), ("VM1", "+")])

    board.sync()
    board.save(container)
    return project


# ---------------------------------------------------------------------------
# pwr-07-voltage-doubler
# ---------------------------------------------------------------------------
def build_pwr07_voltage_doubler(project: Path, *, blank: Path, master: Path) -> Path:
    """Greinacher half-wave voltage doubler (12Vrms 50Hz -> ~31V DC boost!)."""
    board, container = Board.on(project, blank=blank, template=master)

    alt_dev = board.device("ALTERNATOR")
    alt_props = cr.set_prop(cr.set_prop(alt_dev.properties, "AMP", "16.97V"), "FREQ", "50Hz")
    board.part("ALTERNATOR", "V1", "12Vrms 50Hz", at=(-2150.0, -250.0), properties=alt_props,
               labels={"COMPONENT ID": (-220.0, 260.0), "COMPONENT VALUE": (-340.0, -340.0)})
    v1_m = board.tip("V1", "-")
    board.link_to("V1", "-", board.ground((v1_m[0], v1_m[1] - 250.0)), points=[v1_m, (v1_m[0], v1_m[1] - 250.0)])

    # Coupling/clamping cap C1 = 470uF horizontal (rotation=90 -> pins left/right!)
    board.part("CAPACITOR", "C1", "470uF", at=(-1150.0, 300.0), rotation=90.0, library="ACTIVE",
               labels={"COMPONENT ID": (-40.0, 140.0), "COMPONENT VALUE": (-60.0, -160.0)})
    v1_p, c1_1 = board.tip("V1", "+"), board.tip("C1", "1")
    board.link(("V1", "+"), ("C1", "1"), points=[v1_p, (-2150.0, c1_1[1]), c1_1])

    # Clamp diode D1 (1N4007, A to GND, K to node -> rotation=90!)
    board.part("1N4007", "D1", "1N4007", at=(-300.0, -350.0), rotation=90.0, library="DIODE",
               labels={"COMPONENT ID": (120.0, 60.0), "COMPONENT VALUE": (120.0, -60.0)})
    d1_a = board.tip("D1", "A")
    board.link_to("D1", "A", board.ground((d1_a[0], d1_a[1] - 200.0)), points=[d1_a, (d1_a[0], d1_a[1] - 200.0)])

    # Rectifier diode D2 (1N4007 horizontal, A on left, K on right)
    board.part("1N4007", "D2", "1N4007", at=(450.0, 300.0), library="DIODE",
               labels={"COMPONENT ID": (-40.0, 140.0), "COMPONENT VALUE": (-60.0, -150.0)})

    # Storage cap C2 = 470uF + Load R1 = 4.7k + Voltmeter VM1 (~31V DC!)
    board.part("CAPACITOR", "C2", "470uF", at=(1150.0, -350.0), library="ACTIVE",
               labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (120.0, -80.0)})
    c2_2 = board.tip("C2", "2")
    board.link_to("C2", "2", board.ground((c2_2[0], c2_2[1] - 200.0)), points=[c2_2, (c2_2[0], c2_2[1] - 200.0)])

    board.part("RESISTOR", "R1", "4.7k", at=(1850.0, -350.0), rotation=270.0, library="ASIMMDLS",
               labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (120.0, -80.0)})
    r1_2 = board.tip("R1", "2")
    board.link_to("R1", "2", board.ground((r1_2[0], r1_2[1] - 200.0)), points=[r1_2, (r1_2[0], r1_2[1] - 200.0)])

    _vm_to_gnd(board, "VM1", "2xVpk", (2550.0, -350.0))

    # Nodes (always last!)
    clamp_pt = (-300.0, 300.0)
    board.node(clamp_pt, [
        [board.tip("C1", "2"), clamp_pt],
        [board.tip("D1", "K"), clamp_pt],
        [board.tip("D2", "A"), clamp_pt],
    ], [("C1", "2"), ("D1", "K"), ("D2", "A")])

    out_pt = (1150.0, 300.0)
    board.node(out_pt, [
        [board.tip("D2", "K"), out_pt],
        [board.tip("C2", "1"), out_pt],
        [board.tip("R1", "1"), (1850.0, 300.0), out_pt],
        [board.tip("VM1", "+"), (2550.0, 300.0), out_pt],
    ], [("D2", "K"), ("C2", "1"), ("R1", "1"), ("VM1", "+")])

    board.sync()
    board.save(container)
    return project


# ---------------------------------------------------------------------------
# ifc-02-bjt-relay-driver
# ---------------------------------------------------------------------------
def build_ifc02_relay_driver(project: Path, *, blank: Path, master: Path) -> Path:
    """2N2222 NPN transistor + 12V SPDT Relay + 1N4007 flyback switching Red(NC)/Green(NO) loads."""
    board, container = Board.on(project, blank=blank, template=master)

    _logic_sw(board, "SW1", "CTRL", "0", (-2300.0, -500.0))
    board.part("RESISTOR", "R1", "1k", at=(-1450.0, -500.0), library="ASIMMDLS",
               labels={"COMPONENT ID": (-40.0, 120.0), "COMPONENT VALUE": (-40.0, -120.0)})
    board.part("2N2222", "Q1", "2N2222", at=(-600.0, -500.0),
               labels={"COMPONENT ID": (180.0, 60.0), "COMPONENT VALUE": (180.0, -80.0)})
    board.link(("SW1", "Q0"), ("R1", "1"))
    board.link(("R1", "2"), ("Q1", "B"))
    q1_e = board.tip("Q1", "E")
    board.link_to("Q1", "E", board.ground((q1_e[0], q1_e[1] - 200.0)), points=[q1_e, (q1_e[0], q1_e[1] - 200.0)])

    # 12V Relay + 1N4007 flyback diode across coil C1/C2
    board.part("RELAY", "RL1", "12V", at=(700.0, 400.0), library="ACTIVE",
               labels={"COMPONENT ID": (-60.0, 460.0)})
    board.part("1N4007", "D1", "1N4007", at=(-500.0, 350.0), rotation=90.0, library="DIODE",
               labels={"COMPONENT ID": (-240.0, 60.0), "COMPONENT VALUE": (-240.0, -60.0)})
    board.part("CELL", "B1", "12V", at=(-1300.0, 650.0), library="DEVICE",
               labels={"COMPONENT ID": (-220.0, 40.0), "COMPONENT VALUE": (-220.0, -80.0)})
    b1_m = board.tip("B1", "-")
    board.link_to("B1", "-", board.ground((b1_m[0], b1_m[1] - 180.0)), points=[b1_m, (b1_m[0], b1_m[1] - 180.0)])

    # Relay contact output side: COM -> 5V VCC; NC -> Red LED (Standby); NO -> Green LED (Active!)
    com_t = board.tip("RL1", "COM")
    board.link_to("RL1", "COM", board.power((com_t[0], com_t[1] - 250.0), "VCC"),
                  points=[com_t, (com_t[0], com_t[1] - 250.0)])

    board.part("RESISTOR", "R2", "330", at=(1600.0, 900.0), library="ASIMMDLS",
               labels={"COMPONENT ID": (-40.0, 120.0), "COMPONENT VALUE": (-40.0, -120.0)})
    board.part("LED-RED", "D2", "NC", at=(2300.0, 900.0), rotation=90.0, library="ACTIVE",
               labels={"COMPONENT ID": (40.0, 160.0)})
    board.link(("RL1", "NC"), ("R2", "1"), points=[board.tip("RL1", "NC"), (900.0, 900.0), board.tip("R2", "1")])
    board.link(("R2", "2"), ("D2", "A"))
    d2_k = board.tip("D2", "K")
    board.link_to("D2", "K", board.ground((d2_k[0] + 180.0, d2_k[1] - 180.0)),
                  points=[d2_k, (d2_k[0] + 180.0, d2_k[1]), (d2_k[0] + 180.0, d2_k[1] - 180.0)])

    board.part("RESISTOR", "R3", "330", at=(1600.0, 350.0), library="ASIMMDLS",
               labels={"COMPONENT ID": (-40.0, 120.0), "COMPONENT VALUE": (-40.0, -120.0)})
    board.part("LED-GREEN", "D3", "NO", at=(2300.0, 350.0), rotation=90.0, library="ACTIVE",
               labels={"COMPONENT ID": (40.0, 160.0)})
    no_t = board.tip("RL1", "NO")
    board.link(("RL1", "NO"), ("R3", "1"), points=[no_t, (no_t[0], 1150.0), (1200.0, 1150.0), (1200.0, 350.0), board.tip("R3", "1")])
    board.link(("R3", "2"), ("D3", "A"))
    d3_k = board.tip("D3", "K")
    board.link_to("D3", "K", board.ground((d3_k[0] + 180.0, d3_k[1] - 180.0)),
                  points=[d3_k, (d3_k[0] + 180.0, d3_k[1]), (d3_k[0] + 180.0, d3_k[1] - 180.0)])

    # Nodes (always last!)
    # Coil +12V node: B1.+ + D1.K + RL1.C1
    c_pos = (-500.0, 950.0)
    board.node(c_pos, [
        [board.tip("B1", "+"), (-1300.0, 950.0), c_pos],
        [board.tip("D1", "K"), c_pos],
        [board.tip("RL1", "C1"), (300.0, 950.0), c_pos],
    ], [("B1", "+"), ("D1", "K"), ("RL1", "C1")])

    # Coil collector node: Q1.C + D1.A + RL1.C2
    c_neg = (-500.0, 100.0)
    board.node(c_neg, [
        [board.tip("Q1", "C"), c_neg],
        [board.tip("D1", "A"), c_neg],
        [board.tip("RL1", "C2"), (300.0, 100.0), c_neg],
    ], [("Q1", "C"), ("D1", "A"), ("RL1", "C2")])

    board.sync()
    board.save(container)
    return project


# ---------------------------------------------------------------------------
# ifc-03-optocoupler-pc817
# ---------------------------------------------------------------------------
def build_ifc03_optocoupler(project: Path, *, blank: Path, master: Path) -> Path:
    """PC817 optocoupler 5V-logic to 12V-load galvanic isolation driver."""
    board, container = Board.on(project, blank=blank, template=master)

    # 5V Input side
    _logic_sw(board, "SW1", "IN_5V", "1", (-2150.0, 150.0))
    board.part("RESISTOR", "R1", "330", at=(-1250.0, 150.0), library="ASIMMDLS",
               labels={"COMPONENT ID": (-40.0, 120.0), "COMPONENT VALUE": (-40.0, -120.0)})
    board.part("PC817", "U1", "PC817", at=(-400.0, 150.0),
               labels={"COMPONENT ID": (350.0, 260.0), "COMPONENT VALUE": (320.0, -520.0)})
    board.link(("SW1", "Q0"), ("R1", "1"))
    board.link(("R1", "2"), ("U1", "A"))
    uk = board.tip("U1", "K")
    board.link_to("U1", "K", board.ground((uk[0] - 250.0, uk[1] - 250.0)),
                  points=[uk, (uk[0] - 250.0, uk[1]), (uk[0] - 250.0, uk[1] - 250.0)])

    # 12V Isolated Load side: B1(12V) -> R2(1k) -> LED-GREEN -> U1.C -> U1.E -> GND
    board.part("CELL", "B1", "12V", at=(1650.0, 1050.0), library="DEVICE",
               labels={"COMPONENT ID": (150.0, 40.0), "COMPONENT VALUE": (150.0, -80.0)})
    b1_m = board.tip("B1", "-")
    board.link_to("B1", "-", board.ground((b1_m[0], b1_m[1] - 180.0)), points=[b1_m, (b1_m[0], b1_m[1] - 180.0)])

    board.part("RESISTOR", "R2", "1k", at=(1050.0, 1050.0), rotation=270.0, library="ASIMMDLS",
               labels={"COMPONENT ID": (-220.0, 40.0), "COMPONENT VALUE": (-220.0, -80.0)})
    board.part("LED-GREEN", "D1", "LOAD", at=(1050.0, 500.0), rotation=180.0, library="ACTIVE",
               labels={"COMPONENT ID": (-220.0, 40.0)})
    b1_p, r2_1 = board.tip("B1", "+"), board.tip("R2", "1")
    board.link(("B1", "+"), ("R2", "1"), points=[b1_p, (1650.0, 1450.0), (1050.0, 1450.0), r2_1])
    board.link(("R2", "2"), ("D1", "A"))

    ue = board.tip("U1", "E")
    board.link_to("U1", "E", board.ground((ue[0] + 250.0, ue[1] - 250.0)),
                  points=[ue, (ue[0] + 250.0, ue[1]), (ue[0] + 250.0, ue[1] - 250.0)])

    _vm_to_gnd(board, "VM1", "VCE", (1750.0, -200.0))

    # Collector node: D1.K + U1.C + VM1.+
    c_pt = (1050.0, 150.0)
    board.node(c_pt, [
        [board.tip("D1", "K"), c_pt],
        [board.tip("U1", "C"), c_pt],
        [board.tip("VM1", "+"), (1750.0, 150.0), c_pt],
    ], [("D1", "K"), ("U1", "C"), ("VM1", "+")])

    board.sync()
    board.save(container)
    return project


# ---------------------------------------------------------------------------
# ifc-04-mosfet-switch
# ---------------------------------------------------------------------------
def build_ifc04_mosfet_switch(project: Path, *, blank: Path, master: Path) -> Path:
    """IRLZ44N logic-level MOSFET low-side switch driving 12V DC motor + 1N4007 flyback."""
    board, container = Board.on(project, blank=blank, template=master)

    _logic_sw(board, "SW1", "GATE", "1", (-2100.0, -600.0))
    board.part("RESISTOR", "R1", "100", at=(-1200.0, -600.0), library="ASIMMDLS",
               labels={"COMPONENT ID": (-40.0, 120.0), "COMPONENT VALUE": (-40.0, -120.0)})
    board.part("IRLZ44N", "Q1", "IRLZ44N", at=(-300.0, -500.0),
               labels={"COMPONENT ID": (220.0, 80.0), "COMPONENT VALUE": (220.0, -80.0)})
    board.link(("SW1", "Q0"), ("R1", "1"))
    board.link(("R1", "2"), ("Q1", "G"))
    q1_s = board.tip("Q1", "S")
    board.link_to("Q1", "S", board.ground((q1_s[0], q1_s[1] - 250.0)), points=[q1_s, (q1_s[0], q1_s[1] - 250.0)])

    board.part("MOTOR-DC", "M1", "12V DC MOTOR", at=(600.0, 450.0), library="MOTORS",
               labels={"COMPONENT ID": (-80.0, 320.0), "COMPONENT VALUE": (-220.0, -340.0)})
    board.part("1N4007", "D1", "1N4007", at=(1450.0, 400.0), rotation=90.0, library="DIODE",
               labels={"COMPONENT ID": (120.0, 80.0), "COMPONENT VALUE": (120.0, -80.0)})
    board.part("CELL", "B1", "12V", at=(2150.0, 400.0), library="DEVICE",
               labels={"COMPONENT ID": (150.0, 40.0), "COMPONENT VALUE": (150.0, -80.0)})
    b1_m = board.tip("B1", "-")
    board.link_to("B1", "-", board.ground((b1_m[0], b1_m[1] - 350.0)), points=[b1_m, (b1_m[0], b1_m[1] - 350.0)])

    # Nodes (always last!)
    m_pos = (1450.0, 900.0)
    board.node(m_pos, [
        [board.tip("M1", "+"), (300.0, 900.0), m_pos],
        [board.tip("D1", "K"), m_pos],
        [board.tip("B1", "+"), (2150.0, 900.0), m_pos],
    ], [("M1", "+"), ("D1", "K"), ("B1", "+")])

    m_neg = (900.0, -200.0)
    board.node(m_neg, [
        [board.tip("M1", "-"), m_neg],
        [board.tip("D1", "A"), (1450.0, -200.0), m_neg],
        [board.tip("Q1", "D"), m_neg],
    ], [("M1", "-"), ("D1", "A"), ("Q1", "D")])

    board.sync()
    board.save(container)
    return project


# ---------------------------------------------------------------------------
# Specs & Manifests
# ---------------------------------------------------------------------------
SPECS = [
    {
        "id": "pwr-03-zener-regulator",
        "filename": "zener_5v1_regulator.pdsprj",
        "builder": build_pwr03_zener_regulator,
        "sim_shots": [("01-稳压管5V1钳位输出.png", 0.3)],
        "anim": {
            "mode": "interactive",
            "actions": [
                (None, 0.25, 1100),
                ((-1650.0, 100.0), 0.35, 1100),   # Input 9V <-> 12V while Vout stays ~5.1V!
                ((-1650.0, 100.0), 0.35, 1100),
            ],
        },
        "manifest": {
            "id": "pwr-03-zener-regulator",
            "proteusVersion": "Proteus 9.1 SP2 (Build 42460)",
            "updated": "2026-12-30",
            "title": "1N4733A 稳压二极管（5.1V）并联稳压电路",
            "subtitle": "模电二极管应用必考母题 · 输入 9V/12V 波动 vs 输出稳压对比",
            "category": "power-supply",
            "difficulty": "入门",
            "summary": "高校《模拟电子技术》二极管章节必考并联稳压电路：由限流电阻 R1=220Ω 与反向击穿工作的 5.1V 稳压管 1N4733A 组成，配合 SW1 切换 9V 与 12V 未稳压输入，双 DC 电压表直观对比输入大幅波动时输出端如何牢牢钳位在 5.1V 附近。",
            "highlights": [
                "清晰验证稳压管反向击穿区动态电阻极小的稳压机理与限流电阻 R1 选型计算",
                "实操动图切换 9.00V / 12.0V 输入，右侧 VOUT 几乎纹丝不动维持在 ~5.1V"
            ],
            "components": ["1N4733A (5.1V)", "R1=220Ω", "RL=1kΩ", "SW-SPDT", "DC VOLTMETER ×2"],
            "tags": ["稳压二极管", "1N4733A", "并联稳压", "电源电路", "高校考题"],
            "usageNote": "运行后点击 SW1 在 9V 与 12V 输入间切换，对比左侧 VIN 波动与右侧 VOUT 稳定读数。",
            "coverIndex": 0,
            "images": [{"file": "01-稳压管5V1钳位输出.png", "label": "输入波动与稳压管 5.1V 钳位输出双表对比"}],
        },
    },
    {
        "id": "pwr-04-dual-7812-7912",
        "filename": "dual_7812_7912_psu.pdsprj",
        "builder": build_pwr04_dual_7812_7912,
        "sim_shots": [("01-正负12V对称双电源.png", 0.35)],
        "manifest": {
            "id": "pwr-04-dual-7812-7912",
            "proteusVersion": "Proteus 9.1 SP2 (Build 42460)",
            "updated": "2026-12-30",
            "title": "7812 / 7912 正负双 12V 对称线性稳压电源",
            "subtitle": "模电运放/功放双电源母板 · ±15V 输入 → ±12.0V 精准输出",
            "category": "power-supply",
            "difficulty": "入门",
            "summary": "高校《模拟电子技术》实验箱与课程设计最常用双极性电源电路：正电源支路采用 7812、负电源支路采用 7912，配合四只 100µF 退耦滤波电容将 ±15V 稳压至对称 +12.0V / -12.0V，可直接为 LM741 运放与 OCL 功放供电。",
            "highlights": [
                "正负双支路对称布局，直读 +12.0V 与 -12.0V 双 DC 电压表",
                "完整示范 79xx 负稳压芯片输入接负压（电池正极接地、负极接 VI）的标准接法"
            ],
            "components": ["7812", "7912", "100µF ×4", "15V CELL ×2", "DC VOLTMETER ×2"],
            "tags": ["7812", "7912", "正负双电源", "线性稳压", "运放供电"],
            "usageNote": "纯硬件直流双电源，运行后双电压表分别稳定显示 +12.0V 与 -12.0V。",
            "coverIndex": 0,
            "images": [{"file": "01-正负12V对称双电源.png", "label": "7812 / 7912 对称输出 +12.0V 与 -12.0V 实测"}],
        },
    },
    {
        "id": "pwr-05-lm317-adjustable",
        "filename": "lm317_adjustable_psu.pdsprj",
        "builder": build_pwr05_lm317,
        "sim_shots": [("01-LM317可调输出5V.png", 0.35)],
        "anim": {
            "mode": "interactive",
            "actions": [
                (None, 0.25, 1100),
                ((400.0, -900.0), 0.35, 1100),   # Toggle SW1: R2=720 (~5.0V) <-> R3=1.5k (~9.1V)!
                ((400.0, -900.0), 0.35, 1100),
            ],
        },
        "manifest": {
            "id": "pwr-05-lm317-adjustable",
            "proteusVersion": "Proteus 9.1 SP2 (Build 42460)",
            "updated": "2026-12-30",
            "title": "LM317T 可调直流稳压电源（5V / 9V 档位切换）",
            "subtitle": "模电三端可调稳压器必考题 · Vo = 1.25(1 + R2/R1) 实测验证",
            "category": "power-supply",
            "difficulty": "中级",
            "summary": "高校《模拟电子技术》与电子设计竞赛高频电源电路：采用经典三端可调正稳压器 LM317T，基准反馈电阻 R1=240Ω，通过交互开关 SW1 切换下偏电阻 R2=720Ω 与 R3=1.5kΩ，输出电压在 5.0V 与 9.1V 两档精准切换，完美印证教材公式 Vo ≈ 1.25(1 + R2/R1)。",
            "highlights": [
                "精准对应公式验证：1.25×(1+720/240)=5.00V，1.25×(1+1500/240)=9.06V",
                "实操动图一键切换 5V / 9V 稳压档位，直观看到电压表实时跃迁"
            ],
            "components": ["LM317T", "R1=240Ω", "R2=720Ω", "R3=1.5kΩ", "SW-SPDT", "10µF / 100µF", "DC VOLTMETER"],
            "tags": ["LM317", "可调稳压电源", "线性电源", "模电考题", "电赛基础"],
            "usageNote": "运行后点击底部 SW1 开关即可在 5.0V 与 9.1V 两档稳压输出间实时切换。",
            "coverIndex": 0,
            "images": [{"file": "01-LM317可调输出5V.png", "label": "LM317T 稳压输出实测"}],
        },
    },
    {
        "id": "pwr-06-halfwave-rectifier",
        "filename": "halfwave_rectifier_filter.pdsprj",
        "builder": build_pwr06_halfwave,
        "sim_shots": [("01-半波整流电容滤波.png", 0.45)],
        "anim": {
            "mode": "interactive",
            "actions": [
                (None, 0.35, 900),
                ((350.0, 200.0), 0.30, 500),     # Disconnect 470uF cap -> unfiltered half-wave!
                (None, 0.08, 450),
                (None, 0.08, 450),
                ((350.0, 200.0), 0.35, 900),     # Reconnect 470uF cap -> smooth ~15.8V DC!
            ],
        },
        "manifest": {
            "id": "pwr-06-halfwave-rectifier",
            "proteusVersion": "Proteus 9.1 SP2 (Build 42460)",
            "updated": "2026-12-30",
            "title": "单相半波整流与电容滤波对比电路",
            "subtitle": "模电整流滤波基础对照题 · 12Vrms 50Hz + 单二极管 1N4007",
            "category": "power-supply",
            "difficulty": "入门",
            "summary": "与桥式整流形成经典期末对比的单相半波整流电路：12Vrms/50Hz 交流源经单只 1N4007 二极管实现半波整流（仅 1 个管压降 0.7V），并配交互开关 SW1 投切 470µF 滤波电容，直观对比半波整流与全波桥式整流在压降、纹波和效率上的差异。",
            "highlights": [
                "与本库 pwr-02 桥式整流采用完全一致的 12Vrms/50Hz/470µF/1kΩ 参数，方便教学横向对比",
                "实操动图一键投切滤波电容，清晰呈现平滑直流与半波脉动差异"
            ],
            "components": ["ALTERNATOR (12Vrms 50Hz)", "1N4007", "SW-SPDT", "470µF", "RL=1kΩ", "DC VOLTMETER"],
            "tags": ["半波整流", "电容滤波", "1N4007", "模电对比题", "直流电源"],
            "usageNote": "运行后默认接入 470µF 滤波电容，点击 SW1 可断开电容对比未滤波半波脉动。",
            "coverIndex": 0,
            "images": [{"file": "01-半波整流电容滤波.png", "label": "单相半波整流接 470µF 滤波输出"}],
        },
    },
    {
        "id": "pwr-07-voltage-doubler",
        "filename": "voltage_doubler_greinacher.pdsprj",
        "builder": build_pwr07_voltage_doubler,
        "sim_shots": [("01-二倍压整流升压31V.png", 0.9)],
        "anim": {
            "mode": "series",
            "steps": [0.0] + [0.12] * 7,
            "frame_ms": 260,
        },
        "manifest": {
            "id": "pwr-07-voltage-doubler",
            "proteusVersion": "Proteus 9.1 SP2 (Build 42460)",
            "updated": "2026-12-30",
            "title": "二倍压整流升压电路（Greinacher 电荷泵倍压器）",
            "subtitle": "模电拓展高频考题 · 12Vrms 交流无电感升压至 ~31V DC",
            "category": "power-supply",
            "difficulty": "中级",
            "summary": "高校《模拟电子技术》特种整流拓展考题：由两只 1N4007 二极管与两只 470µF 电容构成的经典 Greinacher 半波二倍压整流器；负半周通过 D1 将 C1 充至峰值 U2m，正半周电源与 C1 电压串联叠加经 D2 向 C2 充电，将 12Vrms 交流直接升压至约 31V 直流输出。",
            "highlights": [
                "无需变压器升压或电感开关，仅用两管两容即可实现接近 2√2·U2 ≈ 32V 的直流升压",
                "实操动图清晰记录上电后输出电压逐周期泵升并稳定在 ~31V 的建压过程"
            ],
            "components": ["ALTERNATOR (12Vrms 50Hz)", "1N4007 ×2", "470µF ×2", "RL=4.7kΩ", "DC VOLTMETER"],
            "tags": ["倍压整流", "二倍压", "电荷泵", "无电感升压", "高校考题"],
            "usageNote": "纯硬件仿真，运行后观察右侧 DC 电压表从 0V 泵升至约 +31V 稳定直流。",
            "coverIndex": 0,
            "images": [{"file": "01-二倍压整流升压31V.png", "label": "12Vrms 交流经二倍压整流升压至 ~31V DC"}],
        },
    },
    {
        "id": "ifc-02-bjt-relay-driver",
        "filename": "bjt_relay_driver.pdsprj",
        "builder": build_ifc02_relay_driver,
        "sim_shots": [("01-继电器常态NC红灯.png", 0.3)],
        "anim": {
            "mode": "interactive",
            "actions": [
                (None, 0.25, 1000),
                ((-2300.0, -500.0), 0.35, 1000),  # CTRL=1 -> Q1 ON -> Relay pulls in -> Green NO LED ON!
                ((-2300.0, -500.0), 0.35, 1000),  # CTRL=0 -> Q1 OFF -> Relay drops -> Red NC LED ON!
            ],
        },
        "manifest": {
            "id": "ifc-02-bjt-relay-driver",
            "proteusVersion": "Proteus 9.1 SP2 (Build 42460)",
            "updated": "2026-12-30",
            "title": "NPN 三极管 + 12V 继电器驱动与续流保护电路",
            "subtitle": "单片机弱电控强电必考接口 · 2N2222 + 1N4007 续流 + NC/NO 切换",
            "category": "motor-interface",
            "difficulty": "入门",
            "summary": "高校《单片机接口技术》与嵌入式硬件面试必考经典电路：5V 逻辑控制信号经 1kΩ 基极电阻驱动 2N2222 饱和导通，激励 12V 电磁继电器吸合，线圈两端反并联 1N4007 续流二极管吸收关断反向电动势；触点在常闭 NC（红灯）与常开 NO（绿灯）间清晰切换。",
            "highlights": [
                "精准呈现“限流基极电阻 + NPN 饱和开关 + 线圈反并联续流二极管”黄金三要素",
                "实操动图实机切换 CTRL=0/1，直观看到继电器衔铁动作与红/绿双路负载切换"
            ],
            "components": ["2N2222", "RELAY (12V)", "1N4007", "LOGICSTATE", "LED-RED / LED-GREEN", "1kΩ / 330Ω"],
            "tags": ["继电器驱动", "2N2222", "续流二极管", "弱电控强电", "硬件面试"],
            "usageNote": "运行后点击左侧 CTRL 开关切换 0/1，观察继电器吸合释放与红/绿灯交替切换。",
            "coverIndex": 0,
            "images": [{"file": "01-继电器常态NC红灯.png", "label": "常态 CTRL=0 时继电器常闭触点 NC 导通（红灯亮）"}],
        },
    },
    {
        "id": "ifc-03-optocoupler-pc817",
        "filename": "optocoupler_pc817_iso.pdsprj",
        "builder": build_ifc03_optocoupler,
        "sim_shots": [("01-光耦PC817隔离导通.png", 0.3)],
        "anim": {
            "mode": "interactive",
            "actions": [
                (None, 0.25, 1000),
                ((-2150.0, 150.0), 0.35, 1000),   # IN_5V=0 -> Opto OFF -> LED OFF, VCE=+12V
                ((-2150.0, 150.0), 0.35, 1000),   # IN_5V=1 -> Opto ON -> LED ON, VCE~0.1V
            ],
        },
        "manifest": {
            "id": "ifc-03-optocoupler-pc817",
            "proteusVersion": "Proteus 9.1 SP2 (Build 42460)",
            "updated": "2026-12-30",
            "title": "PC817 光电耦合器 5V→12V 电气隔离驱动电路",
            "subtitle": "工控/嵌入式高低压隔离经典电路 · 红外光耦隔离 + VCE 实时监测",
            "category": "motor-interface",
            "difficulty": "入门",
            "summary": "工业控制与单片机抗干扰设计核心接口电路：输入侧 5V 逻辑信号经 330Ω 限流驱动 PC817 内部红外 LED，光敏三极管侧受光导通驱动 12V 负载支路点亮绿色指示灯，同时接入 DC 电压表直读光耦集射压降 VCE 在 12V（截止）与 ~0.1V（饱和）间的切换。",
            "highlights": [
                "通过“电→光→电”隔离信号传输，有效阻断 12V/24V 工业侧浪涌反灌损坏 5V 单片机",
                "实操动图切换 5V 逻辑开关，实时观察 12V 负载绿灯亮灭与 VCE 电压表翻转"
            ],
            "components": ["PC817", "LOGICSTATE", "12V CELL", "330Ω", "1kΩ", "LED-GREEN", "DC VOLTMETER"],
            "tags": ["PC817", "光电耦合器", "电气隔离", "电平转换", "工控接口"],
            "usageNote": "运行后点击左侧 IN_5V 开关切换 1/0，观察右侧 12V 隔离负载绿灯与 VCE 读数。",
            "coverIndex": 0,
            "images": [{"file": "01-光耦PC817隔离导通.png", "label": "IN_5V=1 时 PC817 导通驱动 12V 侧绿灯点亮"}],
        },
    },
    {
        "id": "ifc-04-mosfet-switch",
        "filename": "mosfet_irlz44n_motor.pdsprj",
        "builder": build_ifc04_mosfet_switch,
        "sim_shots": [("01-MOSFET低边驱动12V电机.png", 0.9)],
        "anim": {
            "mode": "interactive",
            "actions": [
                (None, 0.35, 380),
                (None, 0.35, 380),
                ((-2100.0, -600.0), 0.35, 420),   # GATE=0 -> MOSFET OFF -> Motor coasts down!
                (None, 0.45, 420),
                ((-2100.0, -600.0), 0.35, 420),   # GATE=1 -> MOSFET ON -> Motor spins back up!
                (None, 0.45, 420),
            ],
        },
        "manifest": {
            "id": "ifc-04-mosfet-switch",
            "proteusVersion": "Proteus 9.1 SP2 (Build 42460)",
            "updated": "2026-12-30",
            "title": "IRLZ44N 逻辑电平功率 MOSFET 低边电机开关",
            "subtitle": "电力电子/嵌入式大电流开关经典电路 · 5V 栅极直驱 12V 直流电机",
            "category": "motor-interface",
            "difficulty": "入门",
            "summary": "现代单片机/嵌入式系统驱动大电流感性负载的首选方案：采用逻辑电平 N 沟道功率 MOSFET（IRLZ44N）作为低边电子开关，5V 逻辑信号经 100Ω 栅极阻尼电阻即可低导通电阻驱动 12V 直流电机，并反并联 1N4007 续流二极管保护漏极免受关断尖峰击穿。",
            "highlights": [
                "压控型栅极几乎零静态驱动电流，比传统三极管更适合 3.3V/5V 单片机大电流 PWM 驱动",
                "实操动图开关 GATE 实时观察电机高速运转 → 惯性减速 → 重新加速的 RPM 变化"
            ],
            "components": ["IRLZ44N", "MOTOR-DC (12V)", "1N4007", "100Ω", "LOGICSTATE", "12V CELL"],
            "tags": ["IRLZ44N", "MOSFET", "低边开关", "直流电机", "续流保护"],
            "usageNote": "运行后点击左侧 GATE 开关切换 1/0，实时观察 12V 直流电机启停与转速读数。",
            "coverIndex": 0,
            "images": [{"file": "01-MOSFET低边驱动12V电机.png", "label": "GATE=1 时 IRLZ44N 饱和导通驱动 12V 电机高速运转"}],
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
