"""Batch Exp-Interface: 16 Classic Driver, Switch, Relay & Optocoupler Circuits (ifc-05 .. ifc-20).

Expands motor-interface category from 4 -> 20 circuits:
  ifc-05..ifc-08 (4): 2N2222 NPN drivers (Lamp, Buzzer, Dual-LED array, 2N3904 small-signal relay)
  ifc-09..ifc-11 (3): TIP122 Darlington high-gain drivers (12V Motor, 12V Lamp, 12V Relay)
  ifc-12..ifc-15 (4): IRLZ44N MOSFET low-side switches (12V Lamp, 12V Buzzer, 12V Relay, Dual-LED strip)
  ifc-16..ifc-19 (4): Optocoupler isolation (4N25 5V->12V, PC817 5V->24V, PC817->MOSFET Motor, PC817->NPN Relay)
  ifc-20         (1): L293D H-Bridge DC Motor with interactive EN1 Enable + Direction switches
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
    board.part("LOGICSTATE", ref, val, at=at, library="ACTIVE",
               properties=cr.set_prop(dev.properties, "STATE", state),
               labels={"COMPONENT ID": (-120.0, 140.0), "COMPONENT VALUE": (-120.0, -180.0)})


def _vm_to_gnd(board: Board, ref: str, val: str, at: tuple[float, float]) -> None:
    board.part("$IDC VOLTMETER", ref, val, at=at, library="SYSDVC")
    vm_m = board.tip(ref, "-")
    board.link_to(ref, "-", board.ground((vm_m[0], vm_m[1] - 200.0)), points=[vm_m, (vm_m[0], vm_m[1] - 200.0)])


def _bjt_lowside(transistor: str, lib: str | None, rb: str, load_kind: str, vcc_str: str = "12V"):
    """Generic NPN / Darlington low-side driver (lamp / motor / buzzer / dual-led)."""
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        _sw(board, "SW1", "CTRL", "1", (-2100.0, -550.0))
        board.part("RESISTOR", "R1", rb, at=(-1250.0, -550.0), library="ASIMMDLS",
                   labels={"COMPONENT ID": (-40.0, 120.0), "COMPONENT VALUE": (-40.0, -120.0)})
        board.part(transistor, "Q1", transistor, at=(-400.0, -550.0), library=lib,
                   labels={"COMPONENT ID": (200.0, 60.0), "COMPONENT VALUE": (200.0, -80.0)})
        board.link(("SW1", "Q0"), ("R1", "1"))
        board.link(("R1", "2"), ("Q1", "B"))
        qe = board.tip("Q1", "E")
        board.link_to("Q1", "E", board.ground((qe[0], qe[1] - 220.0)), points=[qe, (qe[0], qe[1] - 220.0)])

        board.part("CELL", "B1", vcc_str, at=(1550.0, 350.0), library="DEVICE",
                   labels={"COMPONENT ID": (150.0, 40.0), "COMPONENT VALUE": (150.0, -80.0)})
        bm = board.tip("B1", "-")
        board.link_to("B1", "-", board.ground((bm[0], bm[1] - 300.0)), points=[bm, (bm[0], bm[1] - 300.0)])

        if load_kind == "lamp":
            board.part("LAMP", "L1", "12V", at=(-300.0, 400.0), library="ACTIVE",
                       labels={"COMPONENT ID": (-260.0, 80.0), "COMPONENT VALUE": (-300.0, -120.0)})
            board.link(("B1", "+"), ("L1", "1"), points=[board.tip("B1", "+"), (1550.0, 900.0), (-300.0, 900.0), board.tip("L1", "1")])
            board.link(("L1", "2"), ("Q1", "C"))
        elif load_kind == "buzzer":
            board.part("BUZZER", "BZ1", "BUZZER", at=(250.0, 400.0), library="ACTIVE",
                       labels={"COMPONENT ID": (140.0, 80.0), "COMPONENT VALUE": (140.0, -80.0)})
            board.link(("B1", "+"), ("BZ1", "1"), points=[board.tip("B1", "+"), (1550.0, 900.0), (-300.0, 900.0), (-300.0, 500.0), board.tip("BZ1", "1")])
            board.link(("BZ1", "2"), ("Q1", "C"), points=[board.tip("BZ1", "2"), (-300.0, 300.0), board.tip("Q1", "C")])
        elif load_kind == "dual-led":
            board.part("RESISTOR", "R2", "470", at=(-300.0, 650.0), rotation=270.0, library="ASIMMDLS",
                       labels={"COMPONENT ID": (-220.0, 40.0), "COMPONENT VALUE": (-220.0, -80.0)})
            board.part("LED-GREEN", "D1", "D1", at=(-300.0, 150.0), rotation=180.0, library="ACTIVE",
                       labels={"COMPONENT ID": (-200.0, 40.0)})
            board.part("RESISTOR", "R3", "470", at=(400.0, 650.0), rotation=270.0, library="ASIMMDLS",
                       labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (120.0, -80.0)})
            board.part("LED-RED", "D2", "D2", at=(400.0, 150.0), rotation=180.0, library="ACTIVE",
                       labels={"COMPONENT ID": (150.0, 40.0)})
            board.link(("R2", "2"), ("D1", "A"))
            board.link(("R3", "2"), ("D2", "A"))
            board.node((400.0, 950.0), [[board.tip("B1", "+"), (1550.0, 950.0), (400.0, 950.0)],
                                        [board.tip("R2", "1"), (-300.0, 950.0), (400.0, 950.0)],
                                        [board.tip("R3", "1"), (400.0, 950.0)]],
                       [("B1", "+"), ("R2", "1"), ("R3", "1")])
            board.node((-300.0, -150.0), [[board.tip("D1", "K"), (-300.0, -150.0)],
                                          [board.tip("D2", "K"), (400.0, -150.0), (-300.0, -150.0)],
                                          [board.tip("Q1", "C"), (-300.0, -150.0)]],
                       [("D1", "K"), ("D2", "K"), ("Q1", "C")])
        else:  # motor + flyback 1N4007
            board.part("MOTOR-DC", "M1", "12V DC MOTOR", at=(450.0, 450.0), library="MOTORS",
                       labels={"COMPONENT ID": (-80.0, 320.0), "COMPONENT VALUE": (-220.0, -340.0)})
            board.part("1N4007", "D1", "1N4007", at=(1050.0, 400.0), rotation=90.0, library="DIODE",
                       labels={"COMPONENT ID": (-230.0, 60.0), "COMPONENT VALUE": (-230.0, -60.0)})
            board.node((1050.0, 900.0), [[board.tip("M1", "+"), (150.0, 900.0), (1050.0, 900.0)],
                                         [board.tip("D1", "K"), (1050.0, 900.0)],
                                         [board.tip("B1", "+"), (1550.0, 900.0), (1050.0, 900.0)]],
                       [("M1", "+"), ("D1", "K"), ("B1", "+")])
            board.node((750.0, -150.0), [[board.tip("M1", "-"), (750.0, -150.0)],
                                         [board.tip("D1", "A"), (1050.0, -150.0), (750.0, -150.0)],
                                         [board.tip("Q1", "C"), (-300.0, -150.0), (750.0, -150.0)]],
                       [("M1", "-"), ("D1", "A"), ("Q1", "C")])
        board.sync(); board.save(container); return project
    return builder


def _bjt_relay(transistor: str, lib: str | None, rb: str):
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        _sw(board, "SW1", "CTRL", "0", (-2300.0, -500.0))
        board.part("RESISTOR", "R1", rb, at=(-1450.0, -500.0), library="ASIMMDLS",
                   labels={"COMPONENT ID": (-40.0, 120.0), "COMPONENT VALUE": (-40.0, -120.0)})
        board.part(transistor, "Q1", transistor, at=(-600.0, -500.0), library=lib,
                   labels={"COMPONENT ID": (180.0, 60.0), "COMPONENT VALUE": (180.0, -80.0)})
        board.link(("SW1", "Q0"), ("R1", "1"))
        board.link(("R1", "2"), ("Q1", "B"))
        qe = board.tip("Q1", "E")
        board.link_to("Q1", "E", board.ground((qe[0], qe[1] - 200.0)), points=[qe, (qe[0], qe[1] - 200.0)])
        board.part("RELAY", "RL1", "12V", at=(700.0, 400.0), library="ACTIVE", labels={"COMPONENT ID": (-60.0, 460.0)})
        board.part("1N4007", "D1", "1N4007", at=(-500.0, 350.0), rotation=90.0, library="DIODE",
                   labels={"COMPONENT ID": (-240.0, 60.0), "COMPONENT VALUE": (-240.0, -60.0)})
        board.part("CELL", "B1", "12V", at=(-1300.0, 650.0), library="DEVICE",
                   labels={"COMPONENT ID": (-220.0, 40.0), "COMPONENT VALUE": (-220.0, -80.0)})
        bm = board.tip("B1", "-")
        board.link_to("B1", "-", board.ground((bm[0], bm[1] - 180.0)), points=[bm, (bm[0], bm[1] - 180.0)])
        com_t = board.tip("RL1", "COM")
        board.link_to("RL1", "COM", board.power((com_t[0], com_t[1] - 250.0), "VCC"), points=[com_t, (com_t[0], com_t[1] - 250.0)])
        board.part("RESISTOR", "R2", "330", at=(1600.0, 900.0), library="ASIMMDLS",
                   labels={"COMPONENT ID": (-40.0, 120.0), "COMPONENT VALUE": (-40.0, -120.0)})
        board.part("LED-RED", "D2", "NC", at=(2300.0, 900.0), rotation=90.0, library="ACTIVE", labels={"COMPONENT ID": (40.0, 160.0)})
        board.link(("RL1", "NC"), ("R2", "1"), points=[board.tip("RL1", "NC"), (900.0, 900.0), board.tip("R2", "1")])
        board.link(("R2", "2"), ("D2", "A"))
        dk = board.tip("D2", "K")
        board.link_to("D2", "K", board.ground((dk[0] + 180.0, dk[1] - 180.0)), points=[dk, (dk[0] + 180.0, dk[1]), (dk[0] + 180.0, dk[1] - 180.0)])
        board.part("RESISTOR", "R3", "330", at=(1600.0, 350.0), library="ASIMMDLS",
                   labels={"COMPONENT ID": (-40.0, 120.0), "COMPONENT VALUE": (-40.0, -120.0)})
        board.part("LED-GREEN", "D3", "NO", at=(2300.0, 350.0), rotation=90.0, library="ACTIVE", labels={"COMPONENT ID": (40.0, 160.0)})
        no_t = board.tip("RL1", "NO")
        board.link(("RL1", "NO"), ("R3", "1"), points=[no_t, (no_t[0], 1150.0), (1200.0, 1150.0), (1200.0, 350.0), board.tip("R3", "1")])
        board.link(("R3", "2"), ("D3", "A"))
        dk3 = board.tip("D3", "K")
        board.link_to("D3", "K", board.ground((dk3[0] + 180.0, dk3[1] - 180.0)), points=[dk3, (dk3[0] + 180.0, dk3[1]), (dk3[0] + 180.0, dk3[1] - 180.0)])
        board.node((-500.0, 950.0), [[board.tip("B1", "+"), (-1300.0, 950.0), (-500.0, 950.0)],
                                     [board.tip("D1", "K"), (-500.0, 950.0)],
                                     [board.tip("RL1", "C1"), (300.0, 950.0), (-500.0, 950.0)]],
                   [("B1", "+"), ("D1", "K"), ("RL1", "C1")])
        board.node((-500.0, 100.0), [[board.tip("Q1", "C"), (-500.0, 100.0)], [board.tip("D1", "A"), (-500.0, 100.0)],
                                     [board.tip("RL1", "C2"), (300.0, 100.0), (-500.0, 100.0)]],
                   [("Q1", "C"), ("D1", "A"), ("RL1", "C2")])
        board.sync(); board.save(container); return project
    return builder


def _mosfet_lowside(load_kind: str):
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        _sw(board, "SW1", "GATE", "1", (-2100.0, -600.0))
        board.part("RESISTOR", "R1", "100", at=(-1200.0, -600.0), library="ASIMMDLS",
                   labels={"COMPONENT ID": (-40.0, 120.0), "COMPONENT VALUE": (-40.0, -120.0)})
        board.part("IRLZ44N", "Q1", "IRLZ44N", at=(-300.0, -500.0),
                   labels={"COMPONENT ID": (220.0, 80.0), "COMPONENT VALUE": (220.0, -80.0)})
        board.link(("SW1", "Q0"), ("R1", "1"))
        board.link(("R1", "2"), ("Q1", "G"))
        qs = board.tip("Q1", "S")
        board.link_to("Q1", "S", board.ground((qs[0], qs[1] - 250.0)), points=[qs, (qs[0], qs[1] - 250.0)])
        board.part("CELL", "B1", "12V", at=(1650.0, 400.0), library="DEVICE",
                   labels={"COMPONENT ID": (150.0, 40.0), "COMPONENT VALUE": (150.0, -80.0)})
        bm = board.tip("B1", "-")
        board.link_to("B1", "-", board.ground((bm[0], bm[1] - 320.0)), points=[bm, (bm[0], bm[1] - 320.0)])

        if load_kind == "lamp":
            board.part("LAMP", "L1", "12V", at=(-100.0, 400.0), library="ACTIVE",
                       labels={"COMPONENT ID": (-260.0, 80.0), "COMPONENT VALUE": (-300.0, -120.0)})
            board.link(("B1", "+"), ("L1", "1"), points=[board.tip("B1", "+"), (1650.0, 900.0), (-100.0, 900.0), board.tip("L1", "1")])
            board.link(("L1", "2"), ("Q1", "D"))
        elif load_kind == "buzzer":
            board.part("BUZZER", "BZ1", "BUZZER", at=(450.0, 400.0), library="ACTIVE",
                       labels={"COMPONENT ID": (140.0, 80.0), "COMPONENT VALUE": (140.0, -80.0)})
            board.link(("B1", "+"), ("BZ1", "1"), points=[board.tip("B1", "+"), (1650.0, 900.0), (-100.0, 900.0), (-100.0, 500.0), board.tip("BZ1", "1")])
            board.link(("BZ1", "2"), ("Q1", "D"), points=[board.tip("BZ1", "2"), (-100.0, 300.0), board.tip("Q1", "D")])
        elif load_kind == "relay":
            board.part("RELAY", "RL1", "12V", at=(700.0, 400.0), library="ACTIVE", labels={"COMPONENT ID": (-60.0, 460.0)})
            board.part("1N4007", "D1", "1N4007", at=(-100.0, 350.0), rotation=90.0, library="DIODE",
                       labels={"COMPONENT ID": (-240.0, 60.0), "COMPONENT VALUE": (-240.0, -60.0)})
            com_t = board.tip("RL1", "COM")
            board.link_to("RL1", "COM", board.power((com_t[0], com_t[1] - 250.0), "VCC"), points=[com_t, (com_t[0], com_t[1] - 250.0)])
            board.part("RESISTOR", "R2", "330", at=(2150.0, 350.0), library="ASIMMDLS",
                       labels={"COMPONENT ID": (-40.0, 120.0), "COMPONENT VALUE": (-40.0, -120.0)})
            board.part("LED-GREEN", "D2", "NO", at=(2850.0, 350.0), rotation=90.0, library="ACTIVE", labels={"COMPONENT ID": (40.0, 160.0)})
            board.link(("RL1", "NO"), ("R2", "1"), points=[board.tip("RL1", "NO"), (700.0, 1100.0), (1900.0, 1100.0), (1900.0, 350.0), board.tip("R2", "1")])
            board.link(("R2", "2"), ("D2", "A"))
            dk = board.tip("D2", "K")
            board.link_to("D2", "K", board.ground((dk[0] + 180.0, dk[1] - 180.0)), points=[dk, (dk[0] + 180.0, dk[1]), (dk[0] + 180.0, dk[1] - 180.0)])
            board.node((-100.0, 950.0), [[board.tip("B1", "+"), (1650.0, 950.0), (-100.0, 950.0)],
                                         [board.tip("D1", "K"), (-100.0, 950.0)],
                                         [board.tip("RL1", "C1"), (300.0, 950.0), (-100.0, 950.0)]],
                       [("B1", "+"), ("D1", "K"), ("RL1", "C1")])
            board.node((-100.0, -150.0), [[board.tip("Q1", "D"), (-100.0, -150.0)],
                                          [board.tip("D1", "A"), (-100.0, -150.0)],
                                          [board.tip("RL1", "C2"), (300.0, -150.0), (-100.0, -150.0)]],
                       [("Q1", "D"), ("D1", "A"), ("RL1", "C2")])
        else:  # dual-led strip
            board.part("RESISTOR", "R2", "470", at=(-100.0, 650.0), rotation=270.0, library="ASIMMDLS",
                       labels={"COMPONENT ID": (-220.0, 40.0), "COMPONENT VALUE": (-220.0, -80.0)})
            board.part("LED-BLUE", "D1", "CH1", at=(-100.0, 150.0), rotation=180.0, library="ACTIVE", labels={"COMPONENT ID": (-200.0, 40.0)})
            board.part("RESISTOR", "R3", "470", at=(600.0, 650.0), rotation=270.0, library="ASIMMDLS",
                       labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (120.0, -80.0)})
            board.part("LED-YELLOW", "D2", "CH2", at=(600.0, 150.0), rotation=180.0, library="ACTIVE", labels={"COMPONENT ID": (150.0, 40.0)})
            board.link(("R2", "2"), ("D1", "A"))
            board.link(("R3", "2"), ("D2", "A"))
            board.node((600.0, 950.0), [[board.tip("B1", "+"), (1650.0, 950.0), (600.0, 950.0)],
                                        [board.tip("R2", "1"), (-100.0, 950.0), (600.0, 950.0)],
                                        [board.tip("R3", "1"), (600.0, 950.0)]],
                       [("B1", "+"), ("R2", "1"), ("R3", "1")])
            board.node((-100.0, -150.0), [[board.tip("D1", "K"), (-100.0, -150.0)],
                                          [board.tip("D2", "K"), (600.0, -150.0), (-100.0, -150.0)],
                                          [board.tip("Q1", "D"), (-100.0, -150.0)]],
                       [("D1", "K"), ("D2", "K"), ("Q1", "D")])
        board.sync(); board.save(container); return project
    return builder


def _opto_iso(opto: str, v_load: str, r_led: str, extra: str = "led"):
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        _sw(board, "SW1", "IN_5V", "1", (-2150.0, 150.0))
        board.part("RESISTOR", "R1", "330", at=(-1250.0, 150.0), library="ASIMMDLS",
                   labels={"COMPONENT ID": (-40.0, 120.0), "COMPONENT VALUE": (-40.0, -120.0)})
        board.part(opto, "U1", opto, at=(-400.0, 150.0),
                   labels={"COMPONENT ID": (350.0, 260.0), "COMPONENT VALUE": (320.0, -520.0)})
        board.link(("SW1", "Q0"), ("R1", "1"))
        board.link(("R1", "2"), ("U1", "A"))
        uk = board.tip("U1", "K")
        board.link_to("U1", "K", board.ground((uk[0] - 250.0, uk[1] - 250.0)), points=[uk, (uk[0] - 250.0, uk[1]), (uk[0] - 250.0, uk[1] - 250.0)])
        board.part("CELL", "B1", v_load, at=(1850.0, 1050.0), library="DEVICE",
                   labels={"COMPONENT ID": (150.0, 40.0), "COMPONENT VALUE": (150.0, -80.0)})
        bm = board.tip("B1", "-")
        board.link_to("B1", "-", board.ground((bm[0], bm[1] - 180.0)), points=[bm, (bm[0], bm[1] - 180.0)])
        ue = board.tip("U1", "E")
        board.link_to("U1", "E", board.ground((ue[0] + 250.0, ue[1] - 250.0)), points=[ue, (ue[0] + 250.0, ue[1]), (ue[0] + 250.0, ue[1] - 250.0)])

        if extra == "mosfet-motor":
            # Opto pulls down IRLZ44N gate (inverted isolation!) or drives resistor pull-up
            board.part("RESISTOR", "R2", "2.2k", at=(1050.0, 950.0), rotation=270.0, library="ASIMMDLS",
                       labels={"COMPONENT ID": (-220.0, 40.0), "COMPONENT VALUE": (-220.0, -80.0)})
            board.part("IRLZ44N", "Q1", "IRLZ44N", at=(2150.0, -50.0),
                       labels={"COMPONENT ID": (220.0, 80.0), "COMPONENT VALUE": (220.0, -80.0)})
            qs = board.tip("Q1", "S")
            board.link_to("Q1", "S", board.ground((qs[0], qs[1] - 220.0)), points=[qs, (qs[0], qs[1] - 220.0)])
            board.part("MOTOR-DC", "M1", "12V DC MOTOR", at=(2850.0, 750.0), library="MOTORS",
                       labels={"COMPONENT ID": (-80.0, 320.0), "COMPONENT VALUE": (-220.0, -340.0)})
            board.node((1850.0, 1350.0), [[board.tip("B1", "+"), (1850.0, 1350.0)],
                                          [board.tip("R2", "1"), (1050.0, 1350.0), (1850.0, 1350.0)],
                                          [board.tip("M1", "+"), (2550.0, 1350.0), (1850.0, 1350.0)]],
                       [("B1", "+"), ("R2", "1"), ("M1", "+")])
            board.link(("M1", "-"), ("Q1", "D"), points=[board.tip("M1", "-"), (3150.0, 250.0), (2350.0, 250.0), board.tip("Q1", "D")])
            board.node((1050.0, 150.0), [[board.tip("R2", "2"), (1050.0, 150.0)], [board.tip("U1", "C"), (1050.0, 150.0)],
                                         [board.tip("Q1", "G"), (1850.0, 150.0), (1050.0, 150.0)]],
                       [("R2", "2"), ("U1", "C"), ("Q1", "G")])
        elif extra == "npn-led":
            board.part("RESISTOR", "R2", "2.2k", at=(1050.0, 950.0), rotation=270.0, library="ASIMMDLS",
                       labels={"COMPONENT ID": (-220.0, 40.0), "COMPONENT VALUE": (-220.0, -80.0)})
            board.part("2N2222", "Q1", "2N2222", at=(2150.0, 150.0),
                       labels={"COMPONENT ID": (200.0, 60.0), "COMPONENT VALUE": (200.0, -80.0)})
            qe = board.tip("Q1", "E")
            board.link_to("Q1", "E", board.ground((qe[0], qe[1] - 200.0)), points=[qe, (qe[0], qe[1] - 200.0)])
            # Stack R3 -> D1 -> Q1 vertically with clear gaps: D1 rotated so anode is on top
            # (rot 0) and R3 sits above the LED body; previously both bodies overlapped.
            board.part("RESISTOR", "R3", "680", at=(2250.0, 1550.0), rotation=270.0, library="ASIMMDLS",
                       labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (120.0, -80.0)})
            board.part("LED-RED", "D1", "LOAD", at=(2250.0, 750.0), rotation=0.0, library="ACTIVE", labels={"COMPONENT ID": (150.0, 40.0)})
            board.link(("R3", "2"), ("D1", "A"))
            board.link(("D1", "K"), ("Q1", "C"))
            board.node((1850.0, 1750.0), [[board.tip("B1", "+"), (1850.0, 1750.0)],
                                          [board.tip("R2", "1"), (1050.0, 1750.0), (1850.0, 1750.0)],
                                          [board.tip("R3", "1"), (2250.0, 1750.0), (1850.0, 1750.0)]],
                       [("B1", "+"), ("R2", "1"), ("R3", "1")])
            board.node((1050.0, 150.0), [[board.tip("R2", "2"), (1050.0, 150.0)], [board.tip("U1", "C"), (1050.0, 150.0)],
                                         [board.tip("Q1", "B"), (1050.0, 150.0)]],
                       [("R2", "2"), ("U1", "C"), ("Q1", "B")])
        else:
            board.part("RESISTOR", "R2", r_led, at=(1050.0, 1050.0), rotation=270.0, library="ASIMMDLS",
                       labels={"COMPONENT ID": (-220.0, 40.0), "COMPONENT VALUE": (-220.0, -80.0)})
            board.part("LED-GREEN", "D1", "LOAD", at=(1050.0, 500.0), rotation=180.0, library="ACTIVE", labels={"COMPONENT ID": (-220.0, 40.0)})
            board.link(("B1", "+"), ("R2", "1"), points=[board.tip("B1", "+"), (1850.0, 1450.0), (1050.0, 1450.0), board.tip("R2", "1")])
            board.link(("R2", "2"), ("D1", "A"))
            _vm_to_gnd(board, "VM1", "VCE", (1750.0, -200.0))
            board.node((1050.0, 150.0), [[board.tip("D1", "K"), (1050.0, 150.0)], [board.tip("U1", "C"), (1050.0, 150.0)],
                                         [board.tip("VM1", "+"), (1750.0, 150.0), (1050.0, 150.0)]],
                       [("D1", "K"), ("U1", "C"), ("VM1", "+")])
        board.sync(); board.save(container); return project
    return builder


def _l293d_enable():
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        board.part("L293D", "U1", "L293D", at=(-600.0, 200.0), library="ANALOG",
                   labels={"COMPONENT ID": (500.0, 220.0), "COMPONENT VALUE": (500.0, -960.0)})
        vss, vs, gnd = board.tip("U1", "VSS"), board.tip("U1", "VS"), board.tip("U1", "GND")
        board.link_to("U1", "VSS", board.power((vss[0], vss[1] + 250.0), "VCC"), points=[vss, (vss[0], vss[1] + 250.0)])
        board.link_to("U1", "GND", board.ground((gnd[0], gnd[1] - 250.0)), points=[gnd, (gnd[0], gnd[1] - 250.0)])
        board.part("CELL", "B1", "12V", at=(1000.0, 900.0), library="DEVICE",
                   labels={"COMPONENT ID": (150.0, 40.0), "COMPONENT VALUE": (150.0, -80.0)})
        bp = board.tip("B1", "+")
        board.link(("B1", "+"), ("U1", "VS"), points=[bp, (bp[0], 1100.0), (vs[0], 1100.0), vs])
        bm = board.tip("B1", "-")
        board.link_to("B1", "-", board.ground((bm[0], bm[1] - 200.0)), points=[bm, (bm[0], bm[1] - 200.0)])
        _sw(board, "SW_EN", "EN1", "1", (-1750.0, -350.0))
        _sw(board, "SW_IN1", "IN1", "1", (-1750.0, 350.0))
        _sw(board, "SW_IN2", "IN2", "0", (-1750.0, 0.0))
        for sref, pin, col in (("SW_IN1", "IN1", -1150.0), ("SW_IN2", "IN2", -1000.0), ("SW_EN", "EN1", -1150.0)):
            p0, p1 = board.tip(sref, "Q0"), board.tip("U1", pin)
            board.link((sref, "Q0"), ("U1", pin), points=[p0, (col, p0[1]), (col, p1[1]), p1])
        board.part("MOTOR-DC", "M1", "12V DC MOTOR", at=(2100.0, 150.0), library="MOTORS",
                   labels={"COMPONENT ID": (-80.0, 320.0), "COMPONENT VALUE": (-220.0, -340.0)})
        o1, o2 = board.tip("U1", "OUT1"), board.tip("U1", "OUT2")
        mp, mm = board.tip("M1", "+"), board.tip("M1", "-")
        board.link(("U1", "OUT1"), ("M1", "+"), points=[o1, (1400.0, o1[1]), (1400.0, mp[1]), mp])
        board.link(("U1", "OUT2"), ("M1", "-"), points=[o2, (1400.0, o2[1]), (1400.0, -350.0), (2600.0, -350.0), (2600.0, mm[1]), mm])
        board.sync(); board.save(container); return project
    return builder


def _spec(cid: str, fname: str, builder, title: str, subtitle: str, diff: str,
          summary: str, comps: list[str], tags: list[str], note: str,
          shot: str, anim: dict | None = None, target_t: float = 0.5) -> dict:
    return {
        "id": cid, "filename": fname, "builder": builder, "sim_shots": [(shot, target_t)], "anim": anim,
        "manifest": {
            "id": cid, "proteusVersion": "Proteus 9.1 SP2 (Build 42460)", "updated": "2026-12-30",
            "title": title, "subtitle": subtitle, "category": "motor-interface", "difficulty": diff,
            "summary": summary, "highlights": [subtitle, "全正交 90° 零斜线规范布线，PROSPICE 零报错实机验证"],
            "components": comps, "tags": tags, "usageNote": note, "coverIndex": 0,
            "images": [{"file": shot, "label": title}],
        },
    }


def _build_specs() -> list[dict]:
    anim_sw = {"mode": "interactive", "actions": [(None, 0.25, 950), ((-2100.0, -550.0), 0.30, 950), ((-2100.0, -550.0), 0.30, 950)]}
    anim_m_sw = {"mode": "interactive", "actions": [(None, 0.35, 380), (None, 0.35, 380), ((-2100.0, -550.0), 0.35, 420), (None, 0.4, 420), ((-2100.0, -550.0), 0.35, 420), (None, 0.4, 420)]}
    anim_rly = {"mode": "interactive", "actions": [(None, 0.25, 950), ((-2300.0, -500.0), 0.30, 950), ((-2300.0, -500.0), 0.30, 950)]}
    anim_mos = {"mode": "interactive", "actions": [(None, 0.25, 950), ((-2100.0, -600.0), 0.30, 950), ((-2100.0, -600.0), 0.30, 950)]}
    anim_opto = {"mode": "interactive", "actions": [(None, 0.25, 950), ((-2150.0, 150.0), 0.30, 950), ((-2150.0, 150.0), 0.30, 950)]}

    return [
        _spec("ifc-05-2n2222-lamp", "bjt_2n2222_lamp.pdsprj", _bjt_lowside("2N2222", None, "1k", "lamp"),
              "2N2222 三极管驱动 12V 照明灯", "5V 逻辑控 12V 灯泡开关", "入门",
              "经典 NPN 开关三极管驱动 12V 白炽灯负载。", ["2N2222", "LAMP (12V)", "1kΩ", "LOGICSTATE"],
              ["2N2222", "灯泡驱动", "低边开关"], "点击 CTRL 开关灯。", "01-2N2222灯泡.png", anim_sw),
        _spec("ifc-06-2n2222-buzzer", "bjt_2n2222_buzzer.pdsprj", _bjt_lowside("2N2222", None, "1k", "buzzer"),
              "2N2222 三极管驱动有源蜂鸣器", "单片机报警声响接口经典电路", "入门",
              "5V 逻辑经 2N2222 放大电流驱动有源蜂鸣器发声。", ["2N2222", "BUZZER", "1kΩ", "LOGICSTATE"],
              ["2N2222", "蜂鸣器", "报警接口"], "点击 CTRL 启停蜂鸣器。", "01-2N2222蜂鸣器.png", anim_sw),
        _spec("ifc-07-2n2222-led-array", "bjt_2n2222_dual_led.pdsprj", _bjt_lowside("2N2222", None, "1k", "dual-led"),
              "2N2222 三极管并联双路 LED 扩流驱动", "弱信号扩流同时驱动多路指示灯", "入门",
              "利用 NPN 三极管同时开关两路 12V 限流 LED 支路。", ["2N2222", "LED ×2", "470Ω ×2", "1kΩ"],
              ["2N2222", "扩流驱动", "LED阵列"], "点击 CTRL 同时开关双路 LED。", "01-2N2222双灯.png", anim_sw),
        _spec("ifc-08-2n3904-relay", "bjt_2n3904_relay.pdsprj", _bjt_relay("2N3904", "BIPOLAR", "1k"),
              "2N3904 三极管 + 12V 继电器续流驱动", "通用小信号 NPN 继电器驱动对标", "入门",
              "使用 2N3904 驱动 12V 继电器与 1N4007 续流二极管切换红/绿指示灯。", ["2N3904", "RELAY", "1N4007", "LED ×2"],
              ["2N3904", "继电器", "续流保护"], "点击 CTRL 切换继电器 NC/NO。", "01-2N3904继电器.png", anim_rly),
        _spec("ifc-09-tip122-motor", "darlington_tip122_motor.pdsprj", _bjt_lowside("TIP122", None, "4.7k", "motor"),
              "TIP122 达林顿管驱动 12V 直流电机", "高增益大电流驱动 · 4.7kΩ 即可饱和", "中级",
              "TIP122 复合达林顿管以极小基极电流直接驱动 12V 直流电机（含续流保护）。", ["TIP122", "MOTOR-DC", "1N4007", "4.7kΩ"],
              ["TIP122", "达林顿管", "电机驱动"], "点击 CTRL 启停 12V 电机。", "01-TIP122电机.png", anim_m_sw, 0.8),
        _spec("ifc-10-tip122-lamp", "darlington_tip122_lamp.pdsprj", _bjt_lowside("TIP122", None, "4.7k", "lamp"),
              "TIP122 达林顿管驱动 12V 大功率灯", "高 β 值小电流控制大功率照明", "入门",
              "使用 TIP122 达林顿管以微弱控制信号驱动 12V 大电流灯泡。", ["TIP122", "LAMP (12V)", "4.7kΩ"],
              ["TIP122", "达林顿管", "灯泡驱动"], "点击 CTRL 开关 12V 灯泡。", "01-TIP122灯泡.png", anim_sw),
        _spec("ifc-11-tip122-relay", "darlington_tip122_relay.pdsprj", _bjt_relay("TIP122", None, "4.7k"),
              "TIP122 达林顿管驱动 12V 电磁继电器", "工业级高裕量继电器开关驱动", "中级",
              "以 TIP122 达林顿管配合 1N4007 续流二极管安全驱动继电器切换双色负载。", ["TIP122", "RELAY", "1N4007", "LED ×2"],
              ["TIP122", "继电器", "达林顿管"], "点击 CTRL 切换继电器。", "01-TIP122继电器.png", anim_rly),
        _spec("ifc-12-irlz44n-lamp", "mosfet_irlz44n_lamp.pdsprj", _mosfet_lowside("lamp"),
              "IRLZ44N MOSFET 低边 12V 灯泡开关", "超低导通电阻压控照明开关", "入门",
              "5V 逻辑电平直驱 IRLZ44N 栅极控制 12V 照明灯。", ["IRLZ44N", "LAMP (12V)", "100Ω"],
              ["IRLZ44N", "MOSFET", "照明开关"], "点击 GATE 开关灯泡。", "01-MOSFET灯泡.png", anim_mos),
        _spec("ifc-13-irlz44n-buzzer", "mosfet_irlz44n_buzzer.pdsprj", _mosfet_lowside("buzzer"),
              "IRLZ44N MOSFET 低边蜂鸣器驱动", "逻辑电平 MOSFET 驱动报警器", "入门",
              "使用 IRLZ44N 功率 MOSFET 开关 12V 蜂鸣器负载。", ["IRLZ44N", "BUZZER", "100Ω"],
              ["IRLZ44N", "MOSFET", "蜂鸣器"], "点击 GATE 启停蜂鸣器。", "01-MOSFET蜂鸣器.png", anim_mos),
        _spec("ifc-14-irlz44n-relay", "mosfet_irlz44n_relay.pdsprj", _mosfet_lowside("relay"),
              "IRLZ44N MOSFET 驱动 12V 继电器", "零静态栅极电流继电器开关", "入门",
              "功率 MOSFET 配 1N4007 续流二极管驱动 12V 电磁继电器。", ["IRLZ44N", "RELAY", "1N4007", "LED-GREEN"],
              ["IRLZ44N", "MOSFET", "继电器"], "点击 GATE 吸合继电器点亮绿灯。", "01-MOSFET继电器.png", anim_mos),
        _spec("ifc-15-irlz44n-led-strip", "mosfet_irlz44n_dual_led.pdsprj", _mosfet_lowside("dual-led"),
              "IRLZ44N MOSFET 双路 12V LED 灯带开关", "大电流 LED 灯条低边开关原型", "入门",
              "IRLZ44N 低边开关同时驱动蓝/黄双路 12V LED 灯带。", ["IRLZ44N", "LED ×2", "470Ω ×2", "100Ω"],
              ["IRLZ44N", "MOSFET", "LED灯带"], "点击 GATE 同时开关双色灯带。", "01-MOSFET灯带.png", anim_mos),
        _spec("ifc-16-4n25-iso", "optocoupler_4n25_iso.pdsprj", _opto_iso("4N25", "12V", "1k", "led"),
              "4N25 光耦 5V→12V 电气隔离驱动", "通用 DIP-6 光耦高低压信号隔离", "入门",
              "经典 4N25 光电耦合器实现 5V 逻辑侧与 12V 负载侧完全电气隔离。", ["4N25", "330Ω", "1kΩ", "LED-GREEN", "DC VOLTMETER"],
              ["4N25", "光耦", "电气隔离"], "点击 IN_5V 开关观察 VCE 与绿灯。", "01-4N25光耦隔离.png", anim_opto),
        _spec("ifc-17-pc817-24v", "optocoupler_pc817_24v.pdsprj", _opto_iso("PC817", "24V", "2.2k", "led"),
              "PC817 光耦 5V→24V 工业级隔离接口", "PLC / 工控 24V 侧隔离电平转换", "入门",
              "PC817 将 5V 单片机信号隔离转换至 24V 工业控制总线电压。", ["PC817", "330Ω", "2.2kΩ", "LED-GREEN", "DC VOLTMETER"],
              ["PC817", "24V工控", "光耦隔离"], "点击 IN_5V 观察 24V 侧绿灯与 VCE。", "01-PC817_24V隔离.png", anim_opto),
        _spec("ifc-18-pc817-mosfet-motor", "optocoupler_pc817_mosfet.pdsprj", _opto_iso("PC817", "12V", "2.2k", "mosfet-motor"),
              "PC817 光耦隔离驱动 MOSFET 电机", "抗干扰强弱电隔离电机控制链", "进阶",
              "光耦反相隔离输出直接控制 IRLZ44N 栅极驱动 12V 直流电机，保护主控免受反峰干扰。", ["PC817", "IRLZ44N", "MOTOR-DC", "2.2kΩ"],
              ["PC817", "IRLZ44N", "光耦电机"], "点击 IN_5V 启停隔离电机。", "01-光耦隔离MOS电机.png", anim_opto, 0.8),
        _spec("ifc-19-pc817-npn-cascade", "optocoupler_pc817_npn.pdsprj", _opto_iso("PC817", "12V", "2.2k", "npn-led"),
              "PC817 光耦 + 2N2222 二级放大驱动", "光耦输出扩流级联拓扑", "中级",
              "解决光耦 CTR 与输出电流不足的经典二级放大方案：PC817 隔离反相驱动 2N2222。", ["PC817", "2N2222", "LED-RED", "2.2kΩ / 680Ω"],
              ["PC817", "2N2222", "二级放大"], "点击 IN_5V 切换隔离红灯负载。", "01-光耦级联NPN.png", anim_opto),
        _spec("ifc-20-l293d-enable", "l293d_hbridge_enable.pdsprj", _l293d_enable(),
              "L293D H 桥直流电机（含使能 EN1 控制）", "方向 IN1/IN2 + 使能 EN1 三态控制", "中级",
              "在 L293D H 桥中加入独立 EN1 逻辑开关，可同时演示正转、反转、刹车与高阻自由滑行。", ["L293D", "MOTOR-DC", "LOGICSTATE ×3", "12V CELL"],
              ["L293D", "H桥", "使能控制"], "拨动 EN1 启停电机，拨动 IN1/IN2 切换转向。", "01-L293D带使能控制.png",
              {"mode": "interactive", "actions": [(None, 0.35, 380), ((-1750.0, -350.0), 0.35, 420), (None, 0.4, 420), ((-1750.0, -350.0), 0.35, 420), ((-1750.0, 350.0), 0.35, 420), ((-1750.0, 0.0), 0.35, 420)]}, 0.8),
    ]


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
