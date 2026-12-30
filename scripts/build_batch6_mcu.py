"""Batch #6: 4 Classic University 8051 MCU Course-Design Circuits (mcu-08 .. mcu-11).

  mcu-08-keypad-7seg       : AT89C51 4x4 Matrix Keypad Scanner + 7-Segment Display (0..F)
  mcu-09-adc0808-voltmeter : AT89C51 + ADC0808 Digital Voltmeter (0.0..5.0V, 2.5V/4.5V toggle)
  mcu-10-ext-int-counter   : AT89C51 Dual External Interrupt (INT0/INT1) Up/Down Counter (00..99)
  mcu-11-water-light-modes : AT89C51 4-Mode Fancy 8-LED Water Light + Mode 7-Seg Display
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import circuit_runner as cr
import mc51_board
from pds9_automatic_api.project.board import Board


def _led_branch(
    board: Board,
    *,
    device: str,
    lref: str,
    rref: str,
    pin: str,
    row: float,
    turn_x: float,
    led_x: float = -950.0,
    res_x: float = -1800.0,
) -> None:
    board.part(device, lref, "", at=(led_x, row), rotation=90.0, library="ACTIVE", labels=mc51_board.LED_LABELS)
    board.part("RESISTOR", rref, "330", at=(res_x, row), library="ASIMMDLS", labels=mc51_board.LED_R_LABELS)
    board.link_to(rref, "1", board.power((res_x - 250.0, row), "VCC"), points=[board.tip(rref, "1"), (res_x - 250.0, row)])
    board.link((rref, "2"), (lref, "A"))
    k_tip, p_tip = board.tip(lref, "K"), board.tip("U1", pin)
    board.link((lref, "K"), ("U1", pin), points=[k_tip, (turn_x, k_tip[1]), (turn_x, p_tip[1]), p_tip])


# ---------------------------------------------------------------------------
# mcu-08-keypad-7seg
# ---------------------------------------------------------------------------
def build_mcu08_keypad(project: Path, *, blank: Path, master: Path) -> Path:
    """AT89C51 + 4x4 Matrix Keypad (P1) + Common-Anode 7-Seg (P0) + Hit LED (P2.0)."""
    board, container = Board.on(project, blank=blank, template=master)

    board.mcu(mc51_board.MCU, "U1", at=(0.0, 0.0), hex_path=Path("keypad_7seg.hex"),
              clock=mc51_board.CLOCK, library="MCS8051")
    mc51_board._clock(board)
    # Place reset circuit at x=-3700 so C3/R1 sit completely clear left of the 4x4 keypad,
    # and the RST wire at y=-800 passes cleanly above the keypad top edge (y=-950)!
    mc51_board._reset(board, x=-3700.0)

    # 7-Segment Display DS1 aligned straight-horizontal with P0.0..P0.6!
    board.part("7SEG-COM-ANODE", "DS1", "KEY", at=(2200.0, 100.0), labels={"COMPONENT ID": (200.0, 260.0)})
    for pin, seg in zip(mc51_board.P0_PINS[:7], ("A", "B", "C", "D", "E", "F", "G")):
        board.link(("U1", pin), ("DS1", seg))
    ds_com = board.tip("DS1", "COM")
    board.link_to("DS1", "COM", board.power((ds_com[0], ds_com[1] + 250.0), "VCC"),
                  points=[ds_com, (ds_com[0], ds_com[1] + 250.0)])

    # Key-Hit LED D1 on P2.0
    board.part("RESISTOR", "R2", "330", at=(2700.0, -1000.0), library="ASIMMDLS",
               labels={"COMPONENT ID": (-40.0, 110.0), "COMPONENT VALUE": (-40.0, -110.0)})
    board.part("LED-GREEN", "D1", "HIT", at=(1950.0, -1000.0), rotation=270.0, library="ACTIVE",
               labels={"COMPONENT ID": (-40.0, 150.0)})
    board.link_to("R2", "2", board.power((3050.0, -1000.0), "VCC"), points=[board.tip("R2", "2"), (3050.0, -1000.0)])
    board.link(("R2", "1"), ("D1", "A"))
    board.link(("U1", mc51_board.P2_PINS[0]), ("D1", "K"))

    # 4x4 Matrix Keypad on LEFT below clock/reset, connected cleanly to P1.0..P1.7!
    # KEYPAD-SMALLCALC tips: A(-200,-300), B(-200,-700), C(-200,-1100), D(-200,-1500),
    # 1(300,-2000), 2(700,-2000), 3(1100,-2000), 4(1500,-2000)
    # Place KP1 at (-2500, -950): clear below RST(-800), clear right of C3/R1(-3700), clear above sheet bottom!
    kp_at = (-2500.0, -950.0)
    board.part("KEYPAD-SMALLCALC", "KP1", "4x4 KEYPAD", at=kp_at, library="ACTIVE",
               labels={"COMPONENT ID": (500.0, 120.0)})

    # Rows A..D -> P1.0..P1.3 via clean left/bottom lanes (x=-3040..-2830, y=-3430..-3250)
    for idx, (row_pin, p1_pin) in enumerate(zip(("A", "B", "C", "D"), mc51_board.P1_PINS[:4])):
        p0 = board.tip("KP1", row_pin)
        p1 = board.tip("U1", p1_pin)
        xl = -3040.0 + 70.0 * idx
        yb = -3430.0 + 60.0 * idx
        xr = -380.0 - 60.0 * idx
        board.link(("KP1", row_pin), ("U1", p1_pin),
                   points=[p0, (xl, p0[1]), (xl, yb), (xr, yb), (xr, p1[1]), p1])

    # Cols 1..4 -> P1.4..P1.7 via clean inner bottom lanes (y=-3190..-3010)
    for idx, (col_pin, p1_pin) in enumerate(zip(("1", "2", "3", "4"), mc51_board.P1_PINS[4:])):
        p0 = board.tip("KP1", col_pin)
        p1 = board.tip("U1", p1_pin)
        yb = -3190.0 + 60.0 * idx
        xr = -800.0 + 60.0 * idx
        board.link(("KP1", col_pin), ("U1", p1_pin),
                   points=[p0, (p0[0], yb), (xr, yb), (xr, p1[1]), p1])

    board.sync()
    board.save(container)
    return project


# ---------------------------------------------------------------------------
# mcu-09-adc0808-voltmeter
# ---------------------------------------------------------------------------
def build_mcu09_adc_voltmeter(project: Path, *, blank: Path, master: Path) -> Path:
    """AT89C51 + ADC0808 Digital Voltmeter (2.5V / 4.5V switchable -> 2-digit 7-seg)."""
    board, container = Board.on(project, blank=blank, template=master)

    board.mcu(mc51_board.MCU, "U1", at=(1000.0, 0.0), hex_path=Path("adc_voltmeter.hex"),
              clock=mc51_board.CLOCK, library="MCS8051")
    # Clock & reset relative to U1 at (1000, 0) -> use standard U1 at (0, 0) and put ADC0808 at (-2800, -1400)!
    board, container = Board.on(project, blank=blank, template=master)
    board.mcu(mc51_board.MCU, "U1", at=(0.0, 0.0), hex_path=Path("adc_voltmeter.hex"),
              clock=mc51_board.CLOCK, library="MCS8051")
    mc51_board._clock(board)
    # Place reset circuit at x=-3700 so C3/R1 sit completely clear left of the 4x4 keypad,
    # and the RST wire at y=-800 passes cleanly above the keypad top edge (y=-950)!
    mc51_board._reset(board, x=-3700.0)

    # 2-Digit Common-Anode Display DS1 on P0.0..P0.7 (A..H including decimal point!) & P2.6, P2.7
    ds_at = (2000.0, 1900.0)
    board.part("7SEG-MPX2-CA", "DS1", "VOLTS", at=ds_at, library="DISPLAY",
               labels={"COMPONENT ID": (300.0, 180.0)})
    for idx, (pin, seg) in enumerate(zip(mc51_board.P0_PINS, ("A", "B", "C", "D", "E", "F", "G", "H"))):
        p0, p1 = board.tip("U1", pin), board.tip("DS1", seg)
        col = ds_at[0] + 100.0 * idx
        board.link(("U1", pin), ("DS1", seg), points=[p0, (col, p0[1]), (col, 600.0), p1])
    for idx, (pin, dig) in enumerate(zip((mc51_board.P2_PINS[6], mc51_board.P2_PINS[7]), ("1", "2"))):
        p0, p1 = board.tip("U1", pin), board.tip("DS1", dig)
        col = ds_at[0] + 1100.0 + 100.0 * idx
        board.link(("U1", pin), ("DS1", dig), points=[p0, (col, p0[1]), (col, 600.0), p1])

    # ADC0808 on LEFT-BOTTOM at (-2400, -1100):
    # Right pins (x = -1200): CLOCK(-1200), START(-1300), EOC(-1500), OUT1(-1700)..OUT8(-2400), OE(-2700)
    # Left pins  (x = -2600): IN0(-1200)..IN7(-1900), ADD A/B/C(-2100..-2300), ALE(-2400), VREF+(-2600), VREF-(-2700)
    board.part("ADC0808", "U2", "ADC0808", at=(-2400.0, -1100.0), library="ANALOG",
               labels={"COMPONENT ID": (250.0, 120.0), "COMPONENT VALUE": (200.0, -1840.0)})

    # 500kHz ADC CLOCK
    clk_dev = board.device("CLOCK")
    board.part("CLOCK", "CLK1", "500kHz", at=(-700.0, -1200.0),
               properties=cr.set_prop(clk_dev.properties, "CLOCK", "500kHz"),
               labels={"COMPONENT ID": (-60.0, 140.0), "COMPONENT VALUE": (-80.0, -160.0)})
    board.link(("CLK1", "*"), ("U2", "CLOCK"))

    # VREF(+) -> VCC, VREF(-) -> GND, ADD A/B/C -> GND (selects IN0!)
    vp = board.tip("U2", "VREF(+)")
    board.link_to("U2", "VREF(+)", board.power((-3000.0, -2450.0), "VCC"), points=[vp, (-3000.0, vp[1]), (-3000.0, -2450.0)])
    for idx, pin in enumerate(("VREF(-)", "ADD A", "ADD B", "ADD C")):
        pt = board.tip("U2", pin)
        xd = -3150.0 - 110.0 * idx
        board.link_to("U2", pin, board.ground((xd, -2850.0)), points=[pt, (xd, pt[1]), (xd, -2850.0)])

    # Interactive analog input on IN0: SW1 switches between 2.5V and 4.5V!
    board.part("CELL", "B1", "2.5V", at=(-4600.0, -900.0), library="DEVICE",
               labels={"COMPONENT ID": (-200.0, 40.0), "COMPONENT VALUE": (-220.0, -80.0)})
    board.part("CELL", "B2", "4.5V", at=(-4600.0, -1650.0), library="DEVICE",
               labels={"COMPONENT ID": (-200.0, 40.0), "COMPONENT VALUE": (-220.0, -80.0)})
    for bref in ("B1", "B2"):
        bm = board.tip(bref, "-")
        board.link_to(bref, "-", board.ground((bm[0], bm[1] - 180.0)), points=[bm, (bm[0], bm[1] - 180.0)])
    board.part("SW-SPDT", "SW1", "2.5V/4.5V", at=(-3750.0, -1200.0), rotation=180.0, library="ACTIVE",
               labels={"COMPONENT ID": (-80.0, 220.0), "COMPONENT VALUE": (-160.0, -240.0)})
    nc, no = board.tip("SW1", "NC"), board.tip("SW1", "NO")
    top_pin, bot_pin = ("NC", "NO") if nc[1] > no[1] else ("NO", "NC")
    tp, bp = board.tip("SW1", top_pin), board.tip("SW1", bot_pin)
    board.link(("B1", "+"), ("SW1", top_pin), points=[board.tip("B1", "+"), (-4600.0, tp[1]), tp])
    board.link(("B2", "+"), ("SW1", bot_pin), points=[board.tip("B2", "+"), (-4600.0, bp[1]), bp])
    board.link(("SW1", "COM"), ("U2", "IN0"))

    # 8-bit parallel data bus: OUT1(MSB)..OUT8(LSB) -> P1.7..P1.0 (clean parallel orthogonal bus!)
    out_pins = ("OUT1", "OUT2", "OUT3", "OUT4", "OUT5", "OUT6", "OUT7", "OUT8")
    p1_rev = list(reversed(mc51_board.P1_PINS))  # P1.7 down to P1.0
    for idx, (opin, p1pin) in enumerate(zip(out_pins, p1_rev)):
        p0, p1 = board.tip("U2", opin), board.tip("U1", p1pin)
        col = -1050.0 + 95.0 * idx
        board.link(("U2", opin), ("U1", p1pin), points=[p0, (col, p0[1]), (col, p1[1]), p1])

    # Control lines routed cleanly underneath U1 to P2.1 (EOC) and P2.2 (OE)
    eoc_t, p21 = board.tip("U2", "EOC"), board.tip("U1", mc51_board.P2_PINS[1])
    board.link(("U2", "EOC"), ("U1", mc51_board.P2_PINS[1]),
               points=[eoc_t, (-1150.0, eoc_t[1]), (-1150.0, -3100.0), (1450.0, -3100.0), (1450.0, p21[1]), p21])
    oe_t, p22 = board.tip("U2", "OE"), board.tip("U1", mc51_board.P2_PINS[2])
    board.link(("U2", "OE"), ("U1", mc51_board.P2_PINS[2]),
               points=[oe_t, (-1100.0, oe_t[1]), (-1100.0, -3200.0), (1550.0, -3200.0), (1550.0, p22[1]), p22])

    # Node (always last!): P2.0 -> U2.START + U2.ALE
    st_pt = (-1250.0, -3000.0)
    st_t = board.tip("U2", "START")
    ale_t = board.tip("U2", "ALE")
    p20 = board.tip("U1", mc51_board.P2_PINS[0])
    board.node(st_pt, [
        [st_t, (-1250.0, st_t[1]), st_pt],
        [ale_t, (-2850.0, ale_t[1]), (-2850.0, -3000.0), st_pt],
        [p20, (1350.0, p20[1]), (1350.0, -3000.0), st_pt],
    ], [("U2", "START"), ("U2", "ALE"), ("U1", mc51_board.P2_PINS[0])])

    board.sync()
    board.save(container)
    return project


# ---------------------------------------------------------------------------
# mcu-10-ext-int-counter
# ---------------------------------------------------------------------------
def build_mcu10_ext_int(project: Path, *, blank: Path, master: Path) -> Path:
    """AT89C51 Dual External Interrupt (INT0=+1, INT1=-1) 00..99 Counter with 2-digit 7-seg."""
    board, container = Board.on(project, blank=blank, template=master)

    board.mcu(mc51_board.MCU, "U1", at=(0.0, 0.0), hex_path=Path("ext_int_counter.hex"),
              clock=mc51_board.CLOCK, library="MCS8051")
    mc51_board._clock(board)
    # Place reset circuit at x=-3700 so C3/R1 sit completely clear left of the 4x4 keypad,
    # and the RST wire at y=-800 passes cleanly above the keypad top edge (y=-950)!
    mc51_board._reset(board, x=-3700.0)

    # 2 Direction LEDs on P1.0 (Green = INC) & P1.1 (Red = DEC)
    _led_branch(board, device="LED-GREEN", lref="D1", rref="R2", pin="P1.0", row=-1300.0, turn_x=-350.0)
    _led_branch(board, device="LED-RED", lref="D2", rref="R3", pin="P1.1", row=-1700.0, turn_x=-450.0)

    # 2-Digit Common-Anode Display DS1 on P0.0..P0.6 & P2.0..P2.1
    ds_at = (2000.0, 1900.0)
    board.part("7SEG-MPX2-CA", "DS1", "COUNT", at=ds_at, library="DISPLAY",
               labels={"COMPONENT ID": (300.0, 180.0)})
    for idx, (pin, seg) in enumerate(zip(mc51_board.P0_PINS[:7], ("A", "B", "C", "D", "E", "F", "G"))):
        p0, p1 = board.tip("U1", pin), board.tip("DS1", seg)
        col = ds_at[0] + 100.0 * idx
        board.link(("U1", pin), ("DS1", seg), points=[p0, (col, p0[1]), (col, 600.0), p1])
    for idx, (pin, dig) in enumerate(zip(mc51_board.P2_PINS[:2], ("1", "2"))):
        p0, p1 = board.tip("U1", pin), board.tip("DS1", dig)
        col = ds_at[0] + 1100.0 + 100.0 * idx
        board.link(("U1", pin), ("DS1", dig), points=[p0, (col, p0[1]), (col, 600.0), p1])

    # Two interrupt buttons: K1 (+1 on INT0 = pin 12) & K2 (-1 on INT1 = pin 13)
    for kref, kval, u_pin, ky in [("K1", "INC +1", "12", -1900.0), ("K2", "DEC -1", "13", -2450.0)]:
        board.part("BUTTON", kref, kval, at=(2200.0, ky), library="ACTIVE",
                   labels={"COMPONENT ID": (-60.0, 140.0), "COMPONENT VALUE": (-100.0, -180.0)})
        p0, p1 = board.tip("U1", u_pin), board.tip(kref, "1")
        col = 1500.0 if kref == "K1" else 1350.0
        board.link(("U1", u_pin), (kref, "1"), points=[p0, (col, p0[1]), (col, p1[1]), p1])
        k2 = board.tip(kref, "2")
        board.link_to(kref, "2", board.ground((k2[0] + 200.0, k2[1] - 180.0)),
                      points=[k2, (k2[0] + 200.0, k2[1]), (k2[0] + 200.0, k2[1] - 180.0)])

    board.sync()
    board.save(container)
    return project


# ---------------------------------------------------------------------------
# mcu-11-water-light-modes
# ---------------------------------------------------------------------------
def build_mcu11_water_light(project: Path, *, blank: Path, master: Path) -> Path:
    """AT89C51 4-Mode Fancy 8-LED Water Light (P1) + Mode Display (P0) + K1 Button (P3.2)."""
    board, container = Board.on(project, blank=blank, template=master)

    board.mcu(mc51_board.MCU, "U1", at=(0.0, 0.0), hex_path=Path("water_light_modes.hex"),
              clock=mc51_board.CLOCK, library="MCS8051")
    mc51_board._clock(board)
    # Place reset circuit at x=-3700 so C3/R1 sit completely clear left of the 4x4 keypad,
    # and the RST wire at y=-800 passes cleanly above the keypad top edge (y=-950)!
    mc51_board._reset(board, x=-3700.0)

    # 8 colorful LEDs on P1.0..P1.7 (strictly non-crossing nested turn columns!)
    colors = ("LED-GREEN", "LED-GREEN", "LED-YELLOW", "LED-YELLOW", "LED-RED", "LED-RED", "LED-BLUE", "LED-BLUE")
    turn_xs = (-320.0, -390.0, -460.0, -530.0, -530.0, -460.0, -390.0, -320.0)
    for idx, (dev, pin, tx) in enumerate(zip(colors, mc51_board.P1_PINS, turn_xs)):
        row = -1050.0 - 270.0 * idx
        _led_branch(board, device=dev, lref=f"D{idx+1}", rref=f"R{idx+2}", pin=pin, row=row, turn_x=tx)

    # Common-Anode 7-Segment Display DS1 aligned straight-horizontal with P0.0..P0.6!
    board.part("7SEG-COM-ANODE", "DS1", "MODE", at=(2200.0, 100.0), labels={"COMPONENT ID": (200.0, 260.0)})
    for pin, seg in zip(mc51_board.P0_PINS[:7], ("A", "B", "C", "D", "E", "F", "G")):
        board.link(("U1", pin), ("DS1", seg))
    ds_com = board.tip("DS1", "COM")
    board.link_to("DS1", "COM", board.power((ds_com[0], ds_com[1] + 250.0), "VCC"),
                  points=[ds_com, (ds_com[0], ds_com[1] + 250.0)])

    # Mode button K1 on P3.2 (pin 12)
    board.part("BUTTON", "K1", "MODE", at=(2150.0, -2100.0), library="ACTIVE",
               labels={"COMPONENT ID": (-60.0, 140.0), "COMPONENT VALUE": (-80.0, -180.0)})
    p32, k1_1 = board.tip("U1", "12"), board.tip("K1", "1")
    board.link(("U1", "12"), ("K1", "1"), points=[p32, (1500.0, p32[1]), (1500.0, k1_1[1]), k1_1])
    k1_2 = board.tip("K1", "2")
    board.link_to("K1", "2", board.ground((k1_2[0] + 200.0, k1_2[1] - 200.0)),
                  points=[k1_2, (k1_2[0] + 200.0, k1_2[1]), (k1_2[0] + 200.0, k1_2[1] - 200.0)])

    board.sync()
    board.save(container)
    return project


# ---------------------------------------------------------------------------
# Specs & Manifests
# ---------------------------------------------------------------------------
SPECS = [
    {
        "id": "mcu-08-keypad-7seg",
        "filename": "keypad_4x4_7seg.pdsprj",
        "builder": build_mcu08_keypad,
        "sim_shots": [("01-4x4矩阵键盘上电待机.png", 0.6)],
        "anim": {
            "mode": "interactive",
            # KEYPAD-SMALLCALC at (-2500, -950): cols at x=-2200,-1800,-1400,-1000; rows at y=-1250,-1650,-2050,-2450
            "actions": [
                (None, 0.25, 900),                 # Boot '0'
                ((-2200.0, -2050.0), 0.35, 950),   # Press '1' (Row C, Col 1) -> displays '1'!
                ((-1800.0, -1650.0), 0.35, 950),   # Press '5' (Row B, Col 2) -> displays '5'!
                ((-1400.0, -1250.0), 0.35, 950),   # Press '9' (Row A, Col 3) -> displays '9'!
                ((-1000.0, -1250.0), 0.35, 950),   # Press '÷'(A) (Row A, Col 4) -> displays 'A'!
            ],
        },
        "manifest": {
            "id": "mcu-08-keypad-7seg",
            "proteusVersion": "Proteus 9.1 SP2 (Build 42460)",
            "updated": "2026-12-30",
            "title": "51 单片机 4×4 矩阵键盘扫描与数码管键值显示",
            "subtitle": "高校单片机课设高频核心模块 · 逐行扫描 + 0~F 十六进制显示",
            "category": "mcu-8051",
            "difficulty": "中级",
            "summary": "高校《单片机原理及应用》计算器/密码锁课程设计必考核心模块：AT89C51 仅用 8 根 P1 口线完成 4×4 矩阵键盘（16 个按键）逐行扫描与消抖解码，实时将按键键值（0~9, A~F）送至 P0 口共阳数码管显示，并同步点亮按键命中指示绿灯。",
            "highlights": [
                "标准 4 行 4 列逐行扫描汇编程序，附带完整 Keil A51 源码与相对路径 HEX（解压即跑）",
                "实操动图实机依次按下矩阵键盘 1 / 5 / 9 / ÷(A)，数码管同步秒切对应字符"
            ],
            "components": ["AT89C51", "KEYPAD-SMALLCALC (4×4)", "7SEG-COM-ANODE", "LED-GREEN", "11.0592MHz CRYSTAL"],
            "tags": ["AT89C51", "矩阵键盘", "数码管", "逐行扫描", "单片机课设"],
            "usageNote": "解压后直接打开 keypad_4x4_7seg.pdsprj 点击运行，用鼠标点击左侧 4×4 键盘任意按键即可在数码管查看键值。",
            "coverIndex": 0,
            "images": [{"file": "01-4x4矩阵键盘上电待机.png", "label": "4×4 矩阵键盘扫描电路原理与上电待机"}],
        },
    },
    {
        "id": "mcu-09-adc0808-voltmeter",
        "filename": "adc0808_digital_voltmeter.pdsprj",
        "builder": build_mcu09_adc_voltmeter,
        "sim_shots": [("01-ADC0808数字电压表2V5.png", 0.9)],
        "anim": {
            "mode": "interactive",
            "actions": [
                (None, 0.35, 1100),                # 2.5V input -> displays '2.5'
                ((-3750.0, -1200.0), 0.55, 1100),  # Flip SW1 to 4.5V -> displays '4.5'!
                ((-3750.0, -1200.0), 0.55, 1100),  # Flip SW1 back to 2.5V -> displays '2.5'!
            ],
        },
        "manifest": {
            "id": "mcu-09-adc0808-voltmeter",
            "proteusVersion": "Proteus 9.1 SP2 (Build 42460)",
            "updated": "2026-12-30",
            "title": "51 单片机 + ADC0808 数字电压表（0.0~5.0V）",
            "subtitle": "高校单片机 A/D 转换压轴必考题 · 8 位逐次逼近采样 + 小数点数码管",
            "category": "mcu-8051",
            "difficulty": "综合",
            "summary": "高校《单片机原理及应用》A/D 模数转换经典大作业：AT89C51 控制 8 位并行 ADC0808 完成 START/ALE 触发、EOC 判忙、OE 读数全时序，通过定点运算 (ADC×50+128)/256 将 0~255 量化值精确换算为 0.0~5.0V，在两位共阳数码管上动态刷新显示（带小数点）。",
            "highlights": [
                "完整展现 ADC0808 转换控制时序（START/ALE/EOC/OE/500kHz CLOCK）与 8051 定点标度变换算法",
                "实操动图实机拨动 SW1 在 2.5V 与 4.5V 间切换，数码管实时精确跳变显示 2.5 ↔ 4.5"
            ],
            "components": ["AT89C51", "ADC0808", "7SEG-MPX2-CA", "SW-SPDT", "CLOCK (500kHz)", "11.0592MHz CRYSTAL"],
            "tags": ["AT89C51", "ADC0808", "数字电压表", "模数转换", "高校课设"],
            "usageNote": "解压后直接打开 adc0808_digital_voltmeter.pdsprj 运行，点击左侧 SW1 切换 2.5V / 4.5V 模拟输入即可实时读数。",
            "coverIndex": 0,
            "images": [{"file": "01-ADC0808数字电压表2V5.png", "label": "ADC0808 采集 2.5V 并在双位数码管精确显示 2.5"}],
        },
    },
    {
        "id": "mcu-10-ext-int-counter",
        "filename": "ext_int_updown_counter.pdsprj",
        "builder": build_mcu10_ext_int,
        "sim_shots": [("01-外部中断双向计数05.png", 0.6)],
        "anim": {
            "mode": "interactive",
            "actions": [
                (None, 0.25, 900),                 # Boot '05' (Green LED)
                ((2200.0, -1900.0), 0.35, 900),    # Click K1 (INT0) -> '06'
                ((2200.0, -1900.0), 0.35, 900),    # Click K1 (INT0) -> '07'
                ((2200.0, -2450.0), 0.35, 900),    # Click K2 (INT1) -> '06' (Red LED!)
                ((2200.0, -2450.0), 0.35, 900),    # Click K2 (INT1) -> '05'
            ],
        },
        "manifest": {
            "id": "mcu-10-ext-int-counter",
            "proteusVersion": "Proteus 9.1 SP2 (Build 42460)",
            "updated": "2026-12-30",
            "title": "51 单片机双外部中断（INT0/INT1）双向计数器",
            "subtitle": "高校 51 单片机中断系统必考母题 · 下降沿触发 00~99 加减计数",
            "category": "mcu-8051",
            "difficulty": "中级",
            "summary": "高校《单片机原理及应用》中断系统核心考题：配置 IT0=IT1=1、EX0=EX1=1 使能双下降沿外部中断，K1（INT0）触发加一中断、K2（INT1）触发减一中断（支持 00↔99 边界回绕），主循环无阻塞动态扫描两位共阳数码管并以绿/红 LED 指示最近增减方向。",
            "highlights": [
                "标准 0003H（INT0）与 0013H（INT1）双中断向量 + 现场保护 PUSH/POP 教科书范例",
                "实操动图实机依次按下 K1(+1) 与 K2(-1)，清晰展示 05→06→07→06→05 与绿/红方向灯切换"
            ],
            "components": ["AT89C51", "7SEG-MPX2-CA", "BUTTON ×2 (INT0/INT1)", "LED-GREEN / LED-RED", "11.0592MHz CRYSTAL"],
            "tags": ["AT89C51", "外部中断", "INT0", "INT1", "双向计数器", "高校考题"],
            "usageNote": "解压后直接打开 ext_int_updown_counter.pdsprj 运行，点击 K1(+1) 或 K2(-1) 触发外部中断加减计数。",
            "coverIndex": 0,
            "images": [{"file": "01-外部中断双向计数05.png", "label": "双外部中断计数器上电显示初始值 05"}],
        },
    },
    {
        "id": "mcu-11-water-light-modes",
        "filename": "water_light_4modes.pdsprj",
        "builder": build_mcu11_water_light,
        "sim_shots": [("01-多花样流水灯模式1.png", 0.7)],
        "anim": {
            "mode": "interactive",
            "actions": [
                (None, 0.22, 260),
                (None, 0.22, 260),
                (None, 0.22, 260),
                ((2150.0, -2100.0), 0.25, 300),    # Click K1 -> Mode 2 (Converge/Diverge)
                (None, 0.22, 260),
                (None, 0.22, 260),
                ((2150.0, -2100.0), 0.25, 300),    # Click K1 -> Mode 3 (Alternating blink)
                (None, 0.22, 260),
                ((2150.0, -2100.0), 0.25, 300),    # Click K1 -> Mode 4 (Progressive bar fill)
                (None, 0.22, 260),
                (None, 0.22, 260),
            ],
        },
        "manifest": {
            "id": "mcu-11-water-light-modes",
            "proteusVersion": "Proteus 9.1 SP2 (Build 42460)",
            "updated": "2026-12-30",
            "title": "51 单片机四模式彩色花样流水灯（带模式数码管）",
            "subtitle": "高校 51 单片机入门第一课经典大实验 · 查表法驱动 8 路彩灯",
            "category": "mcu-8051",
            "difficulty": "入门",
            "summary": "各大高校 51 单片机实验课最经典的 I/O 查表法综合实验：P1 口驱动 8 路四色 LED（绿/黄/红/蓝），内置单灯流水、双向奔赴、奇偶交替、渐进累积 4 套查表花样，按下 K1 按键即时切换并在右侧共阳数码管实时显示当前模式编号（1~4）。",
            "highlights": [
                "采用 MOVC 查表法管理 4×8=32 组灯光帧，代码精简工整，极易二次改编花样",
                "实操动图实机依次按下 K1 完整遍历模式 1→2→3→4 四种酷炫彩灯效果"
            ],
            "components": ["AT89C51", "LED ×8 (绿/黄/红/蓝)", "330Ω ×8", "7SEG-COM-ANODE", "BUTTON (K1)", "11.0592MHz CRYSTAL"],
            "tags": ["AT89C51", "流水灯", "查表法", "I/O控制", "单片机入门"],
            "usageNote": "解压后直接打开 water_light_4modes.pdsprj 运行，点击右下角 K1 按键随时在 4 种花样模式间切换。",
            "coverIndex": 0,
            "images": [{"file": "01-多花样流水灯模式1.png", "label": "模式 1 单灯彩色流水运行状态"}],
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
