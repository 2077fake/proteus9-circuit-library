"""Batch Exp-Power: 23 Classic University Power Supply & Regulator Circuits (pwr-08 .. pwr-30).

Expands power-supply category from 7 -> 30 circuits:
  pwr-08..pwr-13 (6): 78xx Positive Linear Regulators (7806, 7808, 7809, 7815, 7818, 7824)
  pwr-14..pwr-17 (4): 79xx Negative Linear Regulators (7905, 7908, 7909, 7915)
  pwr-18..pwr-20 (3): Dual-Rail Symmetric Linear PSUs (±5V, ±9V, ±15V)
  pwr-21..pwr-26 (6): Zener Shunt Regulators (3.3V, 4.7V, 6.2V, 6.8V, 9.1V, 12V)
  pwr-27..pwr-30 (4): LM317T Switchable Adjustable Regulators (3.3/5V, 5/12V, 6/9V, 3.3/9V)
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


def _make_78xx(chip: str, vin: str, vout_str: str, r_led: str = "330"):
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        board.part("CELL", "B1", vin, at=(-2100.0, -200.0), library="DEVICE",
                   labels={"COMPONENT ID": (-220.0, 40.0), "COMPONENT VALUE": (-220.0, -80.0)})
        bm = board.tip("B1", "-")
        board.link_to("B1", "-", board.ground((bm[0], bm[1] - 300.0)), points=[bm, (bm[0], bm[1] - 300.0)])
        board.part(chip, "U1", chip, at=(0.0, 0.0), library="ANALOG",
                   labels={"COMPONENT ID": (-100.0, 260.0), "COMPONENT VALUE": (-100.0, 140.0)})
        ug = board.tip("U1", "GND")
        board.link_to("U1", "GND", board.ground((ug[0], ug[1] - 250.0)), points=[ug, (ug[0], ug[1] - 250.0)])
        board.part("CAPACITOR", "C1", "100uF", at=(-1000.0, -500.0), library="ACTIVE",
                   labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (120.0, -80.0)})
        board.link_to("C1", "2", board.ground((board.tip("C1", "2")[0], board.tip("C1", "2")[1] - 180.0)),
                      points=[board.tip("C1", "2"), (board.tip("C1", "2")[0], board.tip("C1", "2")[1] - 180.0)])
        board.part("CAPACITOR", "C2", "100uF", at=(1000.0, -500.0), library="ACTIVE",
                   labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (120.0, -80.0)})
        board.link_to("C2", "2", board.ground((board.tip("C2", "2")[0], board.tip("C2", "2")[1] - 180.0)),
                      points=[board.tip("C2", "2"), (board.tip("C2", "2")[0], board.tip("C2", "2")[1] - 180.0)])
        board.part("RESISTOR", "R1", r_led, at=(1650.0, -350.0), rotation=270.0, library="ASIMMDLS",
                   labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (120.0, -80.0)})
        board.part("LED-GREEN", "D1", "", at=(1650.0, -850.0), rotation=180.0, library="ACTIVE",
                   labels={"COMPONENT ID": (150.0, 40.0)})
        board.link(("R1", "2"), ("D1", "A"))
        dk = board.tip("D1", "K")
        board.link_to("D1", "K", board.ground((dk[0], dk[1] - 180.0)), points=[dk, (dk[0], dk[1] - 180.0)])
        _vm_to_gnd(board, "VM1", "VIN", (-1550.0, -550.0))
        _vm_to_gnd(board, "VM2", vout_str, (2350.0, -550.0))
        in_pt = (-1000.0, 0.0)
        board.node(in_pt, [[board.tip("B1", "+"), (-2100.0, 0.0), in_pt], [board.tip("VM1", "+"), (-1550.0, 0.0), in_pt],
                           [board.tip("C1", "1"), in_pt], [board.tip("U1", "VI"), in_pt]],
                   [("B1", "+"), ("VM1", "+"), ("C1", "1"), ("U1", "VI")])
        out_pt = (1650.0, 0.0)
        board.node(out_pt, [[board.tip("U1", "VO"), out_pt], [board.tip("C2", "1"), (1000.0, 0.0), out_pt],
                            [board.tip("R1", "1"), out_pt], [board.tip("VM2", "+"), (2350.0, 0.0), out_pt]],
                   [("U1", "VO"), ("C2", "1"), ("R1", "1"), ("VM2", "+")])
        board.sync(); board.save(container); return project
    return builder


def _make_79xx(chip: str, vin_mag: str, vout_str: str):
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        board.part("CELL", "B1", vin_mag, at=(-2100.0, 200.0), library="DEVICE",
                   labels={"COMPONENT ID": (-220.0, 40.0), "COMPONENT VALUE": (-220.0, -80.0)})
        bp = board.tip("B1", "+")
        board.link_to("B1", "+", board.ground((bp[0], bp[1] + 220.0)), points=[bp, (bp[0], bp[1] + 220.0)])
        board.part(chip, "U1", chip, at=(0.0, 0.0), library="ANALOG",
                   labels={"COMPONENT ID": (-100.0, 260.0), "COMPONENT VALUE": (-100.0, 140.0)})
        ug = board.tip("U1", "GND")
        board.link_to("U1", "GND", board.ground((ug[0], ug[1] - 250.0)), points=[ug, (ug[0], ug[1] - 250.0)])
        board.part("CAPACITOR", "C1", "100uF", at=(-1000.0, -500.0), library="ACTIVE",
                   labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (120.0, -80.0)})
        board.link_to("C1", "2", board.ground((board.tip("C1", "2")[0], board.tip("C1", "2")[1] - 180.0)),
                      points=[board.tip("C1", "2"), (board.tip("C1", "2")[0], board.tip("C1", "2")[1] - 180.0)])
        board.part("CAPACITOR", "C2", "100uF", at=(1000.0, -500.0), library="ACTIVE",
                   labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (120.0, -80.0)})
        board.link_to("C2", "2", board.ground((board.tip("C2", "2")[0], board.tip("C2", "2")[1] - 180.0)),
                      points=[board.tip("C2", "2"), (board.tip("C2", "2")[0], board.tip("C2", "2")[1] - 180.0)])
        _vm_to_gnd(board, "VM1", "VIN", (-1550.0, -550.0))
        _vm_to_gnd(board, "VM2", vout_str, (1850.0, -550.0))
        in_pt = (-1000.0, 0.0)
        board.node(in_pt, [[board.tip("B1", "-"), (-2100.0, 0.0), in_pt], [board.tip("VM1", "+"), (-1550.0, 0.0), in_pt],
                           [board.tip("C1", "1"), in_pt], [board.tip("U1", "VI"), in_pt]],
                   [("B1", "-"), ("VM1", "+"), ("C1", "1"), ("U1", "VI")])
        out_pt = (1000.0, 0.0)
        board.node(out_pt, [[board.tip("U1", "VO"), out_pt], [board.tip("C2", "1"), out_pt],
                            [board.tip("VM2", "+"), (1850.0, 0.0), out_pt]],
                   [("U1", "VO"), ("C2", "1"), ("VM2", "+")])
        board.sync(); board.save(container); return project
    return builder


def _make_dual_rail(pos_chip: str, neg_chip: str, vin_mag: str, vlabel: str):
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        board.part("CELL", "B1", vin_mag, at=(-2150.0, 700.0), library="DEVICE",
                   labels={"COMPONENT ID": (-220.0, 40.0), "COMPONENT VALUE": (-220.0, -80.0)})
        bm = board.tip("B1", "-")
        board.link_to("B1", "-", board.ground((bm[0], bm[1] - 180.0)), points=[bm, (bm[0], bm[1] - 180.0)])
        board.part(pos_chip, "U1", pos_chip, at=(0.0, 950.0), library="ANALOG",
                   labels={"COMPONENT ID": (-100.0, 260.0), "COMPONENT VALUE": (-100.0, 140.0)})
        board.link_to("U1", "GND", board.ground((board.tip("U1", "GND")[0], board.tip("U1", "GND")[1] - 180.0)),
                      points=[board.tip("U1", "GND"), (board.tip("U1", "GND")[0], board.tip("U1", "GND")[1] - 180.0)])
        for cref, cx in (("C1", -1100.0), ("C2", 1100.0)):
            board.part("CAPACITOR", cref, "100uF", at=(cx, 500.0), library="ACTIVE",
                       labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (120.0, -80.0)})
            c2 = board.tip(cref, "2")
            board.link_to(cref, "2", board.ground((c2[0], c2[1] - 150.0)), points=[c2, (c2[0], c2[1] - 150.0)])
        _vm_to_gnd(board, "VM1", f"+{vlabel}", (1950.0, 500.0))

        board.part("CELL", "B2", vin_mag, at=(-2150.0, -700.0), library="DEVICE",
                   labels={"COMPONENT ID": (-220.0, 40.0), "COMPONENT VALUE": (-220.0, -80.0)})
        bp = board.tip("B2", "+")
        board.link_to("B2", "+", board.ground((bp[0], bp[1] + 180.0)), points=[bp, (bp[0], bp[1] + 180.0)])
        board.part(neg_chip, "U2", neg_chip, at=(0.0, -950.0), library="ANALOG",
                   labels={"COMPONENT ID": (-100.0, 260.0), "COMPONENT VALUE": (-100.0, 140.0)})
        board.link_to("U2", "GND", board.ground((board.tip("U2", "GND")[0], board.tip("U2", "GND")[1] - 180.0)),
                      points=[board.tip("U2", "GND"), (board.tip("U2", "GND")[0], board.tip("U2", "GND")[1] - 180.0)])
        for cref, cx in (("C3", -1100.0), ("C4", 1100.0)):
            board.part("CAPACITOR", cref, "100uF", at=(cx, -1400.0), library="ACTIVE",
                       labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (120.0, -80.0)})
            c2 = board.tip(cref, "2")
            board.link_to(cref, "2", board.ground((c2[0], c2[1] - 150.0)), points=[c2, (c2[0], c2[1] - 150.0)])
        _vm_to_gnd(board, "VM2", f"-{vlabel}", (1950.0, -1400.0))

        board.node((-1100.0, 950.0), [[board.tip("B1", "+"), (-2150.0, 950.0), (-1100.0, 950.0)],
                                      [board.tip("C1", "1"), (-1100.0, 950.0)], [board.tip("U1", "VI"), (-1100.0, 950.0)]],
                   [("B1", "+"), ("C1", "1"), ("U1", "VI")])
        board.node((1100.0, 950.0), [[board.tip("U1", "VO"), (1100.0, 950.0)], [board.tip("C2", "1"), (1100.0, 950.0)],
                                     [board.tip("VM1", "+"), (1950.0, 950.0), (1100.0, 950.0)]],
                   [("U1", "VO"), ("C2", "1"), ("VM1", "+")])
        board.node((-1100.0, -950.0), [[board.tip("B2", "-"), (-2150.0, -950.0), (-1100.0, -950.0)],
                                       [board.tip("C3", "1"), (-1100.0, -950.0)], [board.tip("U2", "VI"), (-1100.0, -950.0)]],
                   [("B2", "-"), ("C3", "1"), ("U2", "VI")])
        board.node((1100.0, -950.0), [[board.tip("U2", "VO"), (1100.0, -950.0)], [board.tip("C4", "1"), (1100.0, -950.0)],
                                      [board.tip("VM2", "+"), (1950.0, -950.0), (1100.0, -950.0)]],
                   [("U2", "VO"), ("C4", "1"), ("VM2", "+")])
        board.sync(); board.save(container); return project
    return builder


def _make_zener(diode: str, vz: str, v_lo: str, v_hi: str, rs: str = "220", rl: str = "2.2k"):
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        board.part("CELL", "B1", v_lo, at=(-2450.0, 400.0), library="DEVICE",
                   labels={"COMPONENT ID": (-200.0, 40.0), "COMPONENT VALUE": (-200.0, -80.0)})
        board.part("CELL", "B2", v_hi, at=(-2450.0, -350.0), library="DEVICE",
                   labels={"COMPONENT ID": (-200.0, 40.0), "COMPONENT VALUE": (-200.0, -80.0)})
        for bref in ("B1", "B2"):
            bm = board.tip(bref, "-")
            board.link_to(bref, "-", board.ground((bm[0], bm[1] - 180.0)), points=[bm, (bm[0], bm[1] - 180.0)])
        board.part("SW-SPDT", "SW1", f"{v_lo}/{v_hi}", at=(-1650.0, 100.0), rotation=180.0, library="ACTIVE",
                   labels={"COMPONENT ID": (-80.0, 220.0), "COMPONENT VALUE": (-120.0, -240.0)})
        nc, no = board.tip("SW1", "NC"), board.tip("SW1", "NO")
        top_pin, bot_pin = ("NC", "NO") if nc[1] > no[1] else ("NO", "NC")
        tp, bp = board.tip("SW1", top_pin), board.tip("SW1", bot_pin)
        board.link(("B1", "+"), ("SW1", top_pin), points=[board.tip("B1", "+"), (-2450.0, tp[1]), tp])
        board.link(("B2", "+"), ("SW1", bot_pin), points=[board.tip("B2", "+"), (-2450.0, bp[1]), bp])
        _vm_to_gnd(board, "VM1", "VIN", (-1100.0, -450.0))
        board.part("RESISTOR", "R1", rs, at=(-300.0, 100.0), library="ASIMMDLS",
                   labels={"COMPONENT ID": (-40.0, 120.0), "COMPONENT VALUE": (-40.0, -120.0)})
        board.part(diode, "DZ1", vz, at=(650.0, -450.0), rotation=90.0, library="ZENERF",
                   labels={"COMPONENT ID": (120.0, 60.0), "COMPONENT VALUE": (120.0, -60.0)})
        dz_a = board.tip("DZ1", "A")
        board.link_to("DZ1", "A", board.ground((dz_a[0], dz_a[1] - 200.0)), points=[dz_a, (dz_a[0], dz_a[1] - 200.0)])
        board.part("RESISTOR", "R2", rl, at=(1450.0, -450.0), rotation=270.0, library="ASIMMDLS",
                   labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (120.0, -80.0)})
        r2_2 = board.tip("R2", "2")
        board.link_to("R2", "2", board.ground((r2_2[0], r2_2[1] - 200.0)), points=[r2_2, (r2_2[0], r2_2[1] - 200.0)])
        _vm_to_gnd(board, "VM2", "VOUT", (2150.0, -450.0))
        board.node((-1100.0, 100.0), [[board.tip("SW1", "COM"), (-1100.0, 100.0)], [board.tip("VM1", "+"), (-1100.0, 100.0)],
                                      [board.tip("R1", "1"), (-1100.0, 100.0)]], [("SW1", "COM"), ("VM1", "+"), ("R1", "1")])
        board.node((650.0, 100.0), [[board.tip("R1", "2"), (650.0, 100.0)], [board.tip("DZ1", "K"), (650.0, 100.0)],
                                    [board.tip("R2", "1"), (1450.0, 100.0), (650.0, 100.0)],
                                    [board.tip("VM2", "+"), (2150.0, 100.0), (650.0, 100.0)]],
                   [("R1", "2"), ("DZ1", "K"), ("R2", "1"), ("VM2", "+")])
        board.sync(); board.save(container); return project
    return builder


def _make_lm317(vin: str, r1: str, r2: str, r3: str, label: str):
    def builder(project: Path, *, blank: Path, master: Path) -> Path:
        board, container = Board.on(project, blank=blank, template=master)
        board.part("CELL", "B1", vin, at=(-2000.0, -200.0), library="DEVICE",
                   labels={"COMPONENT ID": (-220.0, 40.0), "COMPONENT VALUE": (-220.0, -80.0)})
        bm = board.tip("B1", "-")
        board.link_to("B1", "-", board.ground((bm[0], bm[1] - 250.0)), points=[bm, (bm[0], bm[1] - 250.0)])
        board.part("CAPACITOR", "C1", "10uF", at=(-1200.0, -450.0), library="ACTIVE",
                   labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (120.0, -80.0)})
        c1_2 = board.tip("C1", "2")
        board.link_to("C1", "2", board.ground((c1_2[0], c1_2[1] - 180.0)), points=[c1_2, (c1_2[0], c1_2[1] - 180.0)])
        board.part("LM317T", "U1", "LM317T", at=(0.0, 100.0),
                   labels={"COMPONENT ID": (-100.0, 260.0), "COMPONENT VALUE": (-100.0, 140.0)})
        board.part("RESISTOR", "R1", r1, at=(1050.0, -200.0), rotation=270.0, library="ASIMMDLS",
                   labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (120.0, -80.0)})
        board.part("SW-SPDT", "SW1", label, at=(400.0, -900.0), library="ACTIVE",
                   labels={"COMPONENT ID": (-80.0, 220.0), "COMPONENT VALUE": (-120.0, -240.0)})
        board.part("RESISTOR", "R2", r2, at=(1050.0, -1100.0), rotation=270.0, library="ASIMMDLS",
                   labels={"COMPONENT ID": (110.0, 40.0), "COMPONENT VALUE": (110.0, -80.0)})
        board.link_to("R2", "2", board.ground((board.tip("R2", "2")[0], board.tip("R2", "2")[1] - 180.0)),
                      points=[board.tip("R2", "2"), (board.tip("R2", "2")[0], board.tip("R2", "2")[1] - 180.0)])
        board.part("RESISTOR", "R3", r3, at=(1650.0, -1100.0), rotation=270.0, library="ASIMMDLS",
                   labels={"COMPONENT ID": (110.0, 40.0), "COMPONENT VALUE": (110.0, -80.0)})
        board.link_to("R3", "2", board.ground((board.tip("R3", "2")[0], board.tip("R3", "2")[1] - 180.0)),
                      points=[board.tip("R3", "2"), (board.tip("R3", "2")[0], board.tip("R3", "2")[1] - 180.0)])
        board.link(("SW1", "NC"), ("R2", "1"), points=[board.tip("SW1", "NC"), (1050.0, -800.0), board.tip("R2", "1")])
        board.link(("SW1", "NO"), ("R3", "1"), points=[board.tip("SW1", "NO"), (1650.0, -1000.0), board.tip("R3", "1")])
        board.part("CAPACITOR", "C2", "100uF", at=(2150.0, -450.0), library="ACTIVE",
                   labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (120.0, -80.0)})
        board.link_to("C2", "2", board.ground((board.tip("C2", "2")[0], board.tip("C2", "2")[1] - 180.0)),
                      points=[board.tip("C2", "2"), (board.tip("C2", "2")[0], board.tip("C2", "2")[1] - 180.0)])
        _vm_to_gnd(board, "VM1", "VOUT", (2850.0, -450.0))
        board.node((-1200.0, 100.0), [[board.tip("B1", "+"), (-2000.0, 100.0), (-1200.0, 100.0)],
                                      [board.tip("C1", "1"), (-1200.0, 100.0)], [board.tip("U1", "VI"), (-1200.0, 100.0)]],
                   [("B1", "+"), ("C1", "1"), ("U1", "VI")])
        board.node((0.0, -600.0), [[board.tip("U1", "ADJ"), (0.0, -600.0)], [board.tip("R1", "2"), (1050.0, -600.0), (0.0, -600.0)],
                                   [board.tip("SW1", "COM"), (0.0, -900.0), (0.0, -600.0)]],
                   [("U1", "ADJ"), ("R1", "2"), ("SW1", "COM")])
        board.node((1050.0, 100.0), [[board.tip("U1", "VO"), (1050.0, 100.0)], [board.tip("R1", "1"), (1050.0, 100.0)],
                                     [board.tip("C2", "1"), (2150.0, 100.0), (1050.0, 100.0)],
                                     [board.tip("VM1", "+"), (2850.0, 100.0), (1050.0, 100.0)]],
                   [("U1", "VO"), ("R1", "1"), ("C2", "1"), ("VM1", "+")])
        board.sync(); board.save(container); return project
    return builder


def _spec(cid: str, fname: str, builder, title: str, subtitle: str, diff: str,
          summary: str, comps: list[str], tags: list[str], note: str,
          shot: str, anim: dict | None = None) -> dict:
    return {
        "id": cid, "filename": fname, "builder": builder, "sim_shots": [(shot, 0.35)], "anim": anim,
        "manifest": {
            "id": cid, "proteusVersion": "Proteus 9.1 SP2 (Build 42460)", "updated": "2026-12-30",
            "title": title, "subtitle": subtitle, "category": "power-supply", "difficulty": diff,
            "summary": summary, "highlights": [subtitle, "全正交 90° 零斜线规范布线，双 DC 电压表直读验证"],
            "components": comps, "tags": tags, "usageNote": note, "coverIndex": 0,
            "images": [{"file": shot, "label": title}],
        },
    }


def _build_specs() -> list[dict]:
    specs: list[dict] = []
    # 78xx Positive (6)
    for cid, chip, vin, vout, rled in [
        ("pwr-08-7806-regulator", "7806", "12V", "+6.0V", "330"),
        ("pwr-09-7808-regulator", "7808", "12V", "+8.0V", "470"),
        ("pwr-10-7809-regulator", "7809", "12V", "+9.0V", "560"),
        ("pwr-11-7815-regulator", "7815", "20V", "+15.0V", "1k"),
        ("pwr-12-7818-regulator", "7818", "24V", "+18.0V", "1.2k"),
        ("pwr-13-7824-regulator", "7824", "30V", "+24.0V", "1.5k"),
    ]:
        specs.append(_spec(
            cid, f"psu_{chip}.pdsprj", _make_78xx(chip, vin, vout, rled),
            f"{chip} 三端正稳压电源（{vin} → {vout}）",
            f"78xx 线性稳压系列 · 输入 {vin} 稳压至 {vout} + 绿灯指示", "入门",
            f"经典 {chip} 三端线性正稳压器电路，配双 100µF 滤波电容、电源指示灯与双 DC 电压表，实测验证 {vin} → {vout} 稳压输出。",
            [chip, "100µF ×2", "LED-GREEN", f"{rled}Ω", "DC VOLTMETER ×2"],
            [chip, "线性稳压", "正电源", "直流电源"],
            f"运行后左侧电压表显示 {vin}，右侧电压表稳定输出 {vout}。", f"01-{chip}稳压.png",
        ))
    # 79xx Negative (4)
    for cid, chip, vin, vout in [
        ("pwr-14-7905-regulator", "7905", "9V", "-5.0V"),
        ("pwr-15-7908-regulator", "7908", "12V", "-8.0V"),
        ("pwr-16-7909-regulator", "7909", "12V", "-9.0V"),
        ("pwr-17-7915-regulator", "7915", "20V", "-15.0V"),
    ]:
        specs.append(_spec(
            cid, f"psu_{chip}.pdsprj", _make_79xx(chip, vin, vout),
            f"{chip} 三端负稳压电源（-{vin} → {vout}）",
            f"79xx 线性负稳压系列 · 输入 -{vin} 稳压至 {vout}", "入门",
            f"经典 {chip} 三端线性负稳压器，规范演示电池正极接地、负极输入的负电源稳压接法。",
            [chip, "100µF ×2", "DC VOLTMETER ×2"], [chip, "负稳压", "线性电源", "直流电源"],
            f"运行后直接读取右侧 {vout} 负压稳定输出。", f"01-{chip}负稳压.png",
        ))
    # Dual symmetric (3)
    for cid, pchip, nchip, vin, vl in [
        ("pwr-18-dual-7805-7905", "7805", "7905", "9V", "5V"),
        ("pwr-19-dual-7809-7909", "7809", "7909", "12V", "9V"),
        ("pwr-20-dual-7815-7915", "7815", "7915", "20V", "15V"),
    ]:
        specs.append(_spec(
            cid, f"dual_{pchip}_{nchip}.pdsprj", _make_dual_rail(pchip, nchip, vin, vl),
            f"{pchip} / {nchip} 正负对称 ±{vl} 双电源",
            f"模拟系统双极性供电母板 · ±{vin} → ±{vl}", "入门",
            f"由 {pchip} 与 {nchip} 构成的对称 ±{vl} 直流双电源，适配各类运放、比较器与音频功放电路。",
            [pchip, nchip, "100µF ×4", "DC VOLTMETER ×2"], [pchip, nchip, f"双电源", f"±{vl}"],
            f"运行后上下电压表分别显示 +{vl} 与 -{vl}。", f"01-双电源±{vl}.png",
        ))
    # Zener shunt regulators (6)
    anim_sw_z = {"mode": "interactive", "actions": [(None, 0.2, 1000), ((-1650.0, 100.0), 0.3, 1000), ((-1650.0, 100.0), 0.3, 1000)]}
    for cid, diode, vz, vlo, vhi, rs, rl in [
        ("pwr-21-zener-3v3", "1N4728A", "3.3V", "6V", "9V", "220", "2.2k"),
        ("pwr-22-zener-4v7", "1N4732A", "4.7V", "9V", "12V", "220", "2.2k"),
        ("pwr-23-zener-6v2", "1N4735A", "6.2V", "10V", "15V", "220", "2.2k"),
        ("pwr-24-zener-6v8", "1N4736A", "6.8V", "10V", "15V", "220", "2.2k"),
        ("pwr-25-zener-9v1", "1N4739A", "9.1V", "12V", "18V", "220", "3.3k"),
        ("pwr-26-zener-12v", "1N4742A", "12V", "16V", "22V", "330", "3.3k"),
    ]:
        specs.append(_spec(
            cid, f"zener_{vz.replace('.', 'v')}.pdsprj", _make_zener(diode, vz, vlo, vhi, rs, rl),
            f"{diode} 稳压二极管（{vz}）并联稳压电路",
            f"输入 {vlo}/{vhi} 波动 vs 输出钳位 {vz}", "入门",
            f"以 {diode}（{vz}）与限流电阻 {rs}Ω 组成经典并联稳压电路，拨动 SW1 切换 {vlo}/{vhi} 输入直观验证输出钳位特性。",
            [diode, f"R1={rs}Ω", f"RL={rl}Ω", "SW-SPDT", "DC VOLTMETER ×2"],
            [diode, "稳压二极管", vz, "高校考题"],
            f"点击 SW1 切换 {vlo} 与 {vhi} 输入，对比输出端稳压在 {vz} 附近。", f"01-稳压管{vz}.png", anim_sw_z,
        ))
    # LM317T switchable presets (4)
    anim_sw_317 = {"mode": "interactive", "actions": [(None, 0.2, 1000), ((400.0, -900.0), 0.3, 1000), ((400.0, -900.0), 0.3, 1000)]}
    for cid, vin, r1, r2, r3, lbl, desc in [
        ("pwr-27-lm317-3v3-5v", "12V", "240", "390", "720", "3.3V/5V", "3.3V ↔ 5.0V"),
        ("pwr-28-lm317-5v-12v", "18V", "240", "720", "2.05k", "5V/12V", "5.0V ↔ 11.9V"),
        ("pwr-29-lm317-6v-9v", "15V", "240", "910", "1.5k", "6V/9V", "6.0V ↔ 9.1V"),
        ("pwr-30-lm317-3v3-9v", "15V", "240", "390", "1.5k", "3.3V/9V", "3.3V ↔ 9.1V"),
    ]:
        specs.append(_spec(
            cid, f"lm317_{lbl.replace('/', '_').replace('.', 'v')}.pdsprj", _make_lm317(vin, r1, r2, r3, lbl),
            f"LM317T 可调稳压电源（{desc}）",
            f"公式验证 Vo ≈ 1.25(1+R2/R1) · R1={r1}Ω", "中级",
            f"LM317T 三端可调稳压器，通过 SW1 切换下偏电阻 {r2}Ω 与 {r3}Ω，在 {desc} 两档精准切换。",
            ["LM317T", f"R1={r1}Ω", f"R2={r2}Ω", f"R3={r3}Ω", "SW-SPDT", "DC VOLTMETER"],
            ["LM317", "可调稳压", lbl, "电赛基础"],
            f"点击底部 SW1 在 {desc} 两档间切换。", f"01-LM317_{lbl.replace('/', '_')}.png", anim_sw_317,
        ))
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
