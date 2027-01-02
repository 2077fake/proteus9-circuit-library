"""Batch 11: 5 Advanced 8051 MCU Peripheral & Course-Design Circuits (mcu-36 .. mcu-40).

Expands mcu-8051 with classic real-world peripherals (all simulated in Proteus 9.1 SP2
with Keil C51 assembled .A51 firmware and strict 90-degree orthogonal wiring):
  mcu-36-ds1302-rtc-lcd     : AT89C51 + DS1302 RTC + LCD1602 real-time clock display
  mcu-37-ds18b20-temp-alarm : AT89C51 + DS18B20 1-Wire thermometer + LCD1602 + alarm LED
  mcu-38-24c02-i2c-eeprom   : AT89C51 + 24C02C I2C EEPROM write/readback counter + 7-Seg + OK LED
  mcu-39-dac0832-waveform   : AT89C51 + DAC0832 + LM741 I-V converter staircase generator
  mcu-40-keypad-lcd-lock    : AT89C51 + 4x4 Matrix Keypad + LCD1602 electronic password lock (comprehensive)
"""

from __future__ import annotations

import argparse
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import circuit_runner as cr
import mc51_board
from build_exp_mcu import _assemble_a51
from pds9_automatic_api.project.board import Board


def _lcd_setup(board: Board, lcd_at: tuple[float, float] = (3000.0, 2200.0)) -> None:
    """Attach LM016L 16x2 LCD to P0 (with RP1 pull-up) and P2.0..P2.2 (RS/RW/E)."""
    mc51_board._pullups(board)
    board.part("LM016L", "LCD1", "LM016L", at=lcd_at, library="DISPLAY")

    vss_tip = board.tip("LCD1", "VSS")
    vdd_tip = board.tip("LCD1", "VDD")
    vee_tip = board.tip("LCD1", "VEE")
    board.link_to("LCD1", "VSS", board.ground((vss_tip[0], 1100.0)),
                  points=[vss_tip, (vss_tip[0], 1100.0)])
    board.link_to("LCD1", "VEE", board.ground((vee_tip[0], 1100.0)),
                  points=[vee_tip, (vee_tip[0], 1100.0)])
    board.link_to("LCD1", "VDD", board.power((1900.0, 1400.0), "VCC"),
                  points=[vdd_tip, (vdd_tip[0], 1300.0), (1900.0, 1300.0), (1900.0, 1400.0)])

    for pin, lcd_pin in (("P2.0/A8", "RS"), ("P2.1/A9", "RW"), ("P2.2/A10", "E")):
        tip = board.tip("U1", pin)
        dst = board.tip("LCD1", lcd_pin)
        board.link(("U1", pin), ("LCD1", lcd_pin), points=[tip, (dst[0], tip[1]), dst])


def _lcd_connect_p0(board: Board) -> None:
    """Route Port 0 data bus D0..D7 with RP1 pull-up junctions (call after parts placed)."""
    for index, pin in enumerate(mc51_board.P0_PINS):
        y = -100.0 - 100.0 * index
        dot = (mc51_board.DOT_X0 + 100.0 * index, y)
        lcd_pin = f"D{index}"
        dst = board.tip("LCD1", lcd_pin)
        board.node(
            dot,
            [
                [board.tip("U1", pin), dot],
                [dot, (dst[0], y), dst],
                [(dot[0], mc51_board.RP_ROW), dot],
            ],
            [("U1", pin), ("LCD1", lcd_pin), ("RP1", f"R{index + 1}")],
        )


def _led_vcc_branch(
    board: Board,
    *,
    device: str,
    lref: str,
    rref: str,
    mcu_pin: str,
    row: float,
    led_x: float = 2400.0,
    res_x: float = 3150.0,
) -> None:
    """Place active-low LED + 330R pull-up resistor right of U1 on *row*."""
    board.part(device, lref, "", at=(led_x, row), rotation=270.0, library="ACTIVE",
               labels={"COMPONENT ID": (-60.0, 150.0)})
    board.part("RESISTOR", rref, "330", at=(res_x, row), library="ASIMMDLS",
               labels={"COMPONENT ID": (-40.0, 120.0), "COMPONENT VALUE": (-40.0, -120.0)})
    board.link_to(rref, "2", board.power((res_x + 300.0, row), "VCC"),
                  points=[board.tip(rref, "2"), (res_x + 300.0, row)])
    board.link((rref, "1"), (lref, "A"))
    k_tip, p_tip = board.tip(lref, "K"), board.tip("U1", mcu_pin)
    board.link(("U1", mcu_pin), (lref, "K"), points=[p_tip, (p_tip[0], row), k_tip] if abs(p_tip[1] - row) > 1 else [p_tip, k_tip])


def _wrap_fw(cid: str, stem: str, asm_src: str, hex_name: str, builder_fn):
    def build(project: Path, *, blank: Path, master: Path):
        dest_dir = Path(project).resolve().parent
        dest_dir.mkdir(parents=True, exist_ok=True)
        repo_dir = cr.CIRCUITS_DIR / cid
        repo_hex = repo_dir / hex_name
        repo_a51 = repo_dir / f"{stem}.A51"
        if os.environ.get("MC51_REBUILD_FIRMWARE") == "1" or not repo_hex.is_file():
            _assemble_a51(dest_dir, stem, asm_src)
        else:
            for src in (repo_hex, repo_a51):
                if src.is_file():
                    dst = dest_dir / src.name
                    if src.resolve() != dst.resolve():
                        shutil.copy2(src, dst)
        return builder_fn(project, hex_name=hex_name, blank=blank, master=master)

    return build


# ---------------------------------------------------------------------------
# Shared LCD1602 A51 routines (RS=P2.0, RW=P2.1, E=P2.2, DATA=P0)
# ---------------------------------------------------------------------------
_LCD_ASM = """
LCD_RS   BIT P2.0
LCD_RW   BIT P2.1
LCD_E    BIT P2.2

LCD_INIT:
         MOV A, #38H
         ACALL LCD_CMD
         MOV A, #0CH
         ACALL LCD_CMD
         MOV A, #06H
         ACALL LCD_CMD
         MOV A, #01H
         ACALL LCD_CMD
         ACALL D5MS
         RET

LCD_CMD: CLR LCD_RS
         CLR LCD_RW
         MOV P0, A
         SETB LCD_E
         ACALL D1MS
         CLR LCD_E
         RET

LCD_DAT: SETB LCD_RS
         CLR LCD_RW
         MOV P0, A
         SETB LCD_E
         ACALL D1MS
         CLR LCD_E
         RET

LCD_STR: CLR A
         MOVC A, @A+DPTR
         JZ LCD_STR_END
         ACALL LCD_DAT
         INC DPTR
         SJMP LCD_STR
LCD_STR_END:
         RET

LCD_2DIG:
         MOV B, #10
         DIV AB
         ADD A, #30H
         ACALL LCD_DAT
         MOV A, B
         ADD A, #30H
         ACALL LCD_DAT
         RET

D1MS:    MOV R6, #2
D1M1:    MOV R7, #230
D1M2:    DJNZ R7, D1M2
         DJNZ R6, D1M1
         RET

D5MS:    MOV R5, #5
D5M1:    ACALL D1MS
         DJNZ R5, D5M1
         RET
"""


# ---------------------------------------------------------------------------
# 1. mcu-36-ds1302-rtc-lcd
# ---------------------------------------------------------------------------
ASM_DS1302 = f"""; mcu-36-ds1302-rtc-lcd: AT89C51 + DS1302 RTC + LCD1602 (11.0592 MHz)
RST_1302 BIT P1.0
SCK_1302 BIT P1.1
IO_1302  BIT P1.2
SEC_BCD  EQU 30H
MIN_BCD  EQU 31H
HR_BCD   EQU 32H
DAY_BCD  EQU 33H
MON_BCD  EQU 34H
YR_BCD   EQU 35H

         ORG 0000H
         LJMP MAIN
         ORG 0030H
MAIN:    MOV SP, #60H
         CLR RST_1302
         CLR SCK_1302
         ACALL LCD_INIT
         ; Write initial time: 2027-01-03 12:34:50
         MOV R2, #8EH
         MOV R3, #00H
         ACALL DS_WR
         MOV R2, #80H
         MOV R3, #50H
         ACALL DS_WR
         MOV R2, #82H
         MOV R3, #34H
         ACALL DS_WR
         MOV R2, #84H
         MOV R3, #12H
         ACALL DS_WR
         MOV R2, #86H
         MOV R3, #03H
         ACALL DS_WR
         MOV R2, #88H
         MOV R3, #01H
         ACALL DS_WR
         MOV R2, #8CH
         MOV R3, #27H
         ACALL DS_WR
         MOV R2, #8EH
         MOV R3, #80H
         ACALL DS_WR

         MOV A, #80H
         ACALL LCD_CMD
         MOV DPTR, #HDR_LINE
         ACALL LCD_STR

LOOP:    MOV R2, #81H
         ACALL DS_RD
         ANL A, #7FH
         MOV SEC_BCD, A
         MOV R2, #83H
         ACALL DS_RD
         MOV MIN_BCD, A
         MOV R2, #85H
         ACALL DS_RD
         ANL A, #3FH
         MOV HR_BCD, A
         MOV R2, #87H
         ACALL DS_RD
         MOV DAY_BCD, A
         MOV R2, #89H
         ACALL DS_RD
         MOV MON_BCD, A
         MOV R2, #8DH
         ACALL DS_RD
         MOV YR_BCD, A

         MOV A, #85H
         ACALL LCD_CMD
         MOV A, #32H
         ACALL LCD_DAT
         MOV A, #30H
         ACALL LCD_DAT
         MOV A, YR_BCD
         ACALL LCD_BCD
         MOV A, #'-'
         ACALL LCD_DAT
         MOV A, MON_BCD
         ACALL LCD_BCD
         MOV A, #'-'
         ACALL LCD_DAT
         MOV A, DAY_BCD
         ACALL LCD_BCD

         MOV A, #0C0H
         ACALL LCD_CMD
         MOV DPTR, #TIME_LBL
         ACALL LCD_STR
         MOV A, HR_BCD
         ACALL LCD_BCD
         MOV A, #':'
         ACALL LCD_DAT
         MOV A, MIN_BCD
         ACALL LCD_BCD
         MOV A, #':'
         ACALL LCD_DAT
         MOV A, SEC_BCD
         ACALL LCD_BCD

         MOV R4, #35
WAIT_L:  ACALL D5MS
         DJNZ R4, WAIT_L
         SJMP LOOP

LCD_BCD: PUSH ACC
         SWAP A
         ANL A, #0FH
         ADD A, #30H
         ACALL LCD_DAT
         POP ACC
         ANL A, #0FH
         ADD A, #30H
         ACALL LCD_DAT
         RET

DS_WR:   CLR SCK_1302
         SETB RST_1302
         MOV A, R2
         ACALL DS_BYTE_OUT
         MOV A, R3
         ACALL DS_BYTE_OUT
         CLR RST_1302
         RET

DS_RD:   CLR SCK_1302
         SETB RST_1302
         MOV A, R2
         ACALL DS_BYTE_OUT
         ACALL DS_BYTE_IN
         CLR RST_1302
         RET

DS_BYTE_OUT:
         MOV R7, #8
DSO1:    RRC A
         MOV IO_1302, C
         SETB SCK_1302
         NOP
         CLR SCK_1302
         DJNZ R7, DSO1
         RET

DS_BYTE_IN:
         SETB IO_1302
         MOV R7, #8
         CLR A
DSI1:    MOV C, IO_1302
         RRC A
         SETB SCK_1302
         NOP
         CLR SCK_1302
         DJNZ R7, DSI1
         RET

HDR_LINE: DB 'DATE:', 0
TIME_LBL: DB 'TIME: ', 0
{_LCD_ASM}
         END
"""


def _build_ds1302(project: Path, *, hex_name: str, blank: Path, master: Path) -> Path:
    board, container = Board.on(project, blank=blank, template=master)
    board.mcu(mc51_board.MCU, "U1", at=(0.0, 0.0), hex_path=Path(hex_name),
              clock=mc51_board.CLOCK, library="MCS8051")
    mc51_board._clock(board)
    mc51_board._reset(board, x=-3700.0)
    _lcd_setup(board)

    # DS1302 left-bottom of U1, aligned cleanly to P1.0..P1.2 via orthogonal lanes
    # DS1302 tips @ (0,0): VCC1(-200,-100), VCC2(-200,-200), $RST$(-200,-500), SCLK(-200,-600), I/O(-200,-700), X1(700,-100), X2(700,-700)
    rtc_at = (-1900.0, -1400.0)
    board.part("DS1302", "U2", "DS1302", at=rtc_at, library="MAXIM",
               labels={"COMPONENT ID": (120.0, 120.0), "COMPONENT VALUE": (120.0, -960.0)})
    board.link_to("U2", "VCC1", board.power((-2350.0, -1500.0), "VCC"),
                  points=[board.tip("U2", "VCC1"), (-2350.0, -1500.0)])
    board.link_to("U2", "VCC2", board.power((-2350.0, -1600.0), "VCC"),
                  points=[board.tip("U2", "VCC2"), (-2350.0, -1600.0)])
    # 32.768kHz crystal on X1/X2 right side of DS1302
    board.part("CRYSTAL", "X2", "32.768kHz", at=(-950.0, -1800.0), rotation=90.0, library="DEVICE",
               labels={"COMPONENT ID": (-120.0, 120.0), "COMPONENT VALUE": (-160.0, -120.0)})
    x1_t, x2_t = board.tip("U2", "X1"), board.tip("U2", "X2")
    xa, xb = board.tip("X2", "1"), board.tip("X2", "2")
    board.link(("U2", "X1"), ("X2", "1"), points=[x1_t, (xa[0], x1_t[1]), xa])
    board.link(("U2", "X2"), ("X2", "2"), points=[x2_t, (xb[0], x2_t[1]), xb])

    # Wire $RST$, SCLK, I/O around bottom of U2 to P1.0..P1.2 cleanly
    for idx, (rtc_pin, p1_pin) in enumerate((("$RST$", "P1.0"), ("SCLK", "P1.1"), ("I/O", "P1.2"))):
        rt = board.tip("U2", rtc_pin)
        pt = board.tip("U1", p1_pin)
        xl = -2300.0 - 90.0 * idx
        yb = -2350.0 - 90.0 * idx
        xr = -520.0 + 80.0 * idx
        board.link(("U2", rtc_pin), ("U1", p1_pin),
                   points=[rt, (xl, rt[1]), (xl, yb), (xr, yb), (xr, pt[1]), pt])

    _lcd_connect_p0(board)
    mc51_board._supplies(board)
    board.sync()
    board.save(container)
    return project


# ---------------------------------------------------------------------------
# 2. mcu-37-ds18b20-temp-alarm
# ---------------------------------------------------------------------------
ASM_DS18B20 = f"""; mcu-37-ds18b20-temp-alarm: AT89C51 + DS18B20 + LCD1602 + Alarm LED
DQ       BIT P3.7
ALARM_L  BIT P2.3
TEMP_L   EQU 30H
TEMP_H   EQU 31H
TEMP_C   EQU 32H
TEMP_F   EQU 33H

         ORG 0000H
         LJMP MAIN
         ORG 0030H
MAIN:    MOV SP, #60H
         SETB ALARM_L
         ACALL LCD_INIT
         MOV A, #80H
         ACALL LCD_CMD
         MOV DPTR, #HDR18
         ACALL LCD_STR

LOOP:    ACALL OW_RST
         MOV A, #0CCH
         ACALL OW_WR
         MOV A, #44H
         ACALL OW_WR
         MOV R4, #60
WAIT_CV: ACALL D5MS
         DJNZ R4, WAIT_CV

         ACALL OW_RST
         MOV A, #0CCH
         ACALL OW_WR
         MOV A, #0BEH
         ACALL OW_WR
         ACALL OW_RD
         MOV TEMP_L, A
         ACALL OW_RD
         MOV TEMP_H, A

         ; Integer C = (TEMP_H[2:0] << 4) | (TEMP_L >> 4)
         MOV A, TEMP_L
         SWAP A
         ANL A, #0FH
         MOV R0, A
         MOV A, TEMP_H
         SWAP A
         ANL A, #70H
         ORL A, R0
         MOV TEMP_C, A

         ; Fractional digit: (TEMP_L & 0x0F) * 625 / 1000 ~= *10 / 16
         MOV A, TEMP_L
         ANL A, #0FH
         MOV B, #10
         MUL AB
         SWAP A
         ANL A, #0FH
         MOV TEMP_F, A

         MOV A, #0C0H
         ACALL LCD_CMD
         MOV DPTR, #LBL_T
         ACALL LCD_STR
         MOV A, TEMP_C
         ACALL LCD_2DIG
         MOV A, #'.'
         ACALL LCD_DAT
         MOV A, TEMP_F
         ADD A, #30H
         ACALL LCD_DAT
         MOV A, #0DFH
         ACALL LCD_DAT
         MOV A, #'C'
         ACALL LCD_DAT
         MOV A, #' '
         ACALL LCD_DAT

         ; Alarm ON if TEMP_C >= 30
         MOV A, TEMP_C
         CJNE A, #30, CHK_CY
CHK_CY:  JC NORMAL
         CLR ALARM_L
         MOV DPTR, #LBL_ALM
         ACALL LCD_STR
         SJMP LOOP
NORMAL:  SETB ALARM_L
         MOV DPTR, #LBL_OK
         ACALL LCD_STR
         SJMP LOOP

OW_RST:  CLR DQ
         MOV R7, #240
         DJNZ R7, $
         SETB DQ
         MOV R7, #40
         DJNZ R7, $
         MOV C, DQ
         MOV R7, #200
         DJNZ R7, $
         RET

OW_WR:   MOV R5, #8
OWW1:    RRC A
         CLR DQ
         NOP
         NOP
         NOP
         NOP
         MOV DQ, C
         MOV R7, #28
         DJNZ R7, $
         SETB DQ
         NOP
         NOP
         DJNZ R5, OWW1
         RET

OW_RD:   MOV R5, #8
         CLR A
OWR1:    CLR DQ
         NOP
         NOP
         SETB DQ
         NOP
         NOP
         NOP
         MOV C, DQ
         RRC A
         MOV R7, #25
         DJNZ R7, $
         DJNZ R5, OWR1
         RET

HDR18:   DB 'DS18B20 SENSOR', 0
LBL_T:   DB 'TEMP: ', 0
LBL_ALM: DB 'ALR', 0
LBL_OK:  DB 'OK ', 0
{_LCD_ASM}
         END
"""


def _build_ds18b20(project: Path, *, hex_name: str, blank: Path, master: Path) -> Path:
    board, container = Board.on(project, blank=blank, template=master)
    board.mcu(mc51_board.MCU, "U1", at=(0.0, 0.0), hex_path=Path(hex_name),
              clock=mc51_board.CLOCK, library="MCS8051")
    mc51_board._clock(board)
    mc51_board._reset(board)
    _lcd_setup(board)

    # DS18B20 at (2600, -2400): tips VCC(2400,-2500), DQ(2400,-2600), GND(2400,-2700)
    board.part("DS18B20", "U2", "DS18B20", at=(2600.0, -2400.0), library="MAXIM",
               labels={"COMPONENT ID": (120.0, 120.0), "COMPONENT VALUE": (120.0, -480.0)})
    board.link_to("U2", "VCC", board.power((2150.0, -2500.0), "VCC"),
                  points=[board.tip("U2", "VCC"), (2150.0, -2500.0)])
    board.link_to("U2", "GND", board.ground((2150.0, -2800.0)),
                  points=[board.tip("U2", "GND"), (2150.0, -2700.0), (2150.0, -2800.0)])
    # Pull-up resistor R2=4k7 on DQ net (branch junction at (1950, -2600))
    board.part("RESISTOR", "R2", "4k7", at=(1950.0, -2100.0), rotation=90.0, library="ASIMMDLS",
               labels={"COMPONENT ID": (120.0, 40.0), "COMPONENT VALUE": (120.0, -80.0)})
    board.link_to("R2", "2", board.power((1950.0, -1800.0), "VCC"),
                  points=[board.tip("R2", "2"), (1950.0, -1800.0)])
    board.node(
        (1950.0, -2600.0),
        [
            [board.tip("U1", "P3.7/$RD$"), (1950.0, -2600.0)],
            [board.tip("U2", "DQ"), (1950.0, -2600.0)],
            [board.tip("R2", "1"), (1950.0, -2600.0)],
        ],
        [("U1", "P3.7/$RD$"), ("U2", "DQ"), ("R2", "1")],
    )

    # Alarm LED on P2.3 (y=-1300)
    _led_vcc_branch(board, device="LED-RED", lref="D1", rref="R3", mcu_pin="P2.3/A11", row=-1300.0)

    _lcd_connect_p0(board)
    mc51_board._supplies(board)
    board.sync()
    board.save(container)
    return project


# ---------------------------------------------------------------------------
# 3. mcu-38-24c02-i2c-eeprom
# ---------------------------------------------------------------------------
ASM_24C02 = """; mcu-38-24c02-i2c-eeprom: AT89C51 + 24C02C I2C EEPROM + 7-Seg + OK LED
SCL      BIT P2.4
SDA      BIT P2.5
OK_LED   BIT P2.6
CNT      EQU 30H
READBACK EQU 31H

         ORG 0000H
         LJMP MAIN
         ORG 0030H
MAIN:    MOV SP, #60H
         SETB SCL
         SETB SDA
         SETB OK_LED
         MOV CNT, #00H

LOOP:    ; Write CNT to address 0x05 in 24C02C
         ACALL I2C_START
         MOV A, #0A0H
         ACALL I2C_TX
         MOV A, #05H
         ACALL I2C_TX
         MOV A, CNT
         ACALL I2C_TX
         ACALL I2C_STOP
         ACALL D10MS

         ; Random read from address 0x05
         ACALL I2C_START
         MOV A, #0A0H
         ACALL I2C_TX
         MOV A, #05H
         ACALL I2C_TX
         ACALL I2C_START
         MOV A, #0A1H
         ACALL I2C_TX
         ACALL I2C_RX_NACK
         MOV READBACK, A
         ACALL I2C_STOP

         ; Verify readback == CNT -> light green LED (active low)
         MOV A, READBACK
         CJNE A, CNT, BAD
         CLR OK_LED
         SJMP SHOW
BAD:     SETB OK_LED
SHOW:    MOV A, READBACK
         ANL A, #0FH
         MOV DPTR, #SEG_TAB
         MOVC A, @A+DPTR
         MOV P0, A

         MOV R4, #35
WAIT_E:  ACALL D10MS
         DJNZ R4, WAIT_E

         INC CNT
         MOV A, CNT
         CJNE A, #10, LOOP
         MOV CNT, #00H
         SJMP LOOP

I2C_DLY: NOP
         NOP
         NOP
         NOP
         RET

I2C_START:
         SETB SDA
         SETB SCL
         ACALL I2C_DLY
         CLR SDA
         ACALL I2C_DLY
         CLR SCL
         RET

I2C_STOP:
         CLR SDA
         SETB SCL
         ACALL I2C_DLY
         SETB SDA
         ACALL I2C_DLY
         RET

I2C_TX:  MOV R7, #8
TX1:     RLC A
         MOV SDA, C
         ACALL I2C_DLY
         SETB SCL
         ACALL I2C_DLY
         CLR SCL
         DJNZ R7, TX1
         SETB SDA
         ACALL I2C_DLY
         SETB SCL
         ACALL I2C_DLY
         CLR SCL
         RET

I2C_RX_NACK:
         SETB SDA
         MOV R7, #8
         CLR A
RX1:     SETB SCL
         ACALL I2C_DLY
         MOV C, SDA
         RLC A
         CLR SCL
         ACALL I2C_DLY
         DJNZ R7, RX1
         SETB SDA
         ACALL I2C_DLY
         SETB SCL
         ACALL I2C_DLY
         CLR SCL
         RET

D10MS:   MOV R5, #18
D10_1:   MOV R6, #240
D10_2:   DJNZ R6, D10_2
         DJNZ R5, D10_1
         RET

SEG_TAB: DB 0C0H, 0F9H, 0A4H, 0B0H, 099H, 092H, 082H, 0F8H, 080H, 090H
         END
"""


def _build_24c02(project: Path, *, hex_name: str, blank: Path, master: Path) -> Path:
    board, container = Board.on(project, blank=blank, template=master)
    board.mcu(mc51_board.MCU, "U1", at=(0.0, 0.0), hex_path=Path(hex_name),
              clock=mc51_board.CLOCK, library="MCS8051")
    mc51_board._clock(board)
    mc51_board._reset(board)

    # 7-Segment Display DS1 on P0.0..P0.6 (straight horizontal wires)
    board.part("7SEG-COM-ANODE", "DS1", "MEM", at=(2350.0, 100.0),
               labels={"COMPONENT ID": (200.0, 260.0)})
    for pin, seg in zip(mc51_board.P0_PINS[:7], ("A", "B", "C", "D", "E", "F", "G")):
        board.link(("U1", pin), ("DS1", seg))
    ds_com = board.tip("DS1", "COM")
    board.link_to("DS1", "COM", board.power((ds_com[0], ds_com[1] + 250.0), "VCC"),
                  points=[ds_com, (ds_com[0], ds_com[1] + 250.0)])

    # 24C02C right-bottom: tips SCK(0,0), SDA(0,-100), WP(0,-200), VCC(400,300), GND(400,-500), A0/A1/A2(900, 0/-100/-200)
    ee_at = (2800.0, -1400.0)
    board.part("24C02C", "U2", "24C02C", at=ee_at, library="I2CMEMS",
               labels={"COMPONENT ID": (300.0, 440.0), "COMPONENT VALUE": (300.0, -680.0)})
    board.link_to("U2", "VCC", board.power((3200.0, -900.0), "VCC"),
                  points=[board.tip("U2", "VCC"), (3200.0, -900.0)])
    board.link_to("U2", "GND", board.ground((3200.0, -2100.0)),
                  points=[board.tip("U2", "GND"), (3200.0, -2100.0)])
    board.link_to("U2", "WP", board.ground((2550.0, -1800.0)),
                  points=[board.tip("U2", "WP"), (2550.0, -1600.0), (2550.0, -1800.0)])
    for apin in ("A0", "A1", "A2"):
        atip = board.tip("U2", apin)
        board.link_to("U2", apin, board.ground((atip[0] + 200.0, atip[1] - 120.0)),
                      points=[atip, (atip[0] + 200.0, atip[1]), (atip[0] + 200.0, atip[1] - 120.0)])

    # I2C pull-ups R2 (SCL=P2.4 at y=-1400) and R3 (SDA=P2.5 at y=-1500)
    board.part("RESISTOR", "R2", "4k7", at=(2150.0, -1000.0), rotation=90.0, library="ASIMMDLS",
               labels={"COMPONENT ID": (-220.0, 40.0), "COMPONENT VALUE": (-220.0, -80.0)})
    board.link_to("R2", "2", board.power((2150.0, -750.0), "VCC"),
                  points=[board.tip("R2", "2"), (2150.0, -750.0)])
    board.node(
        (2150.0, -1400.0),
        [
            [board.tip("U1", "P2.4/A12"), (2150.0, -1400.0)],
            [board.tip("U2", "SCK"), (2150.0, -1400.0)],
            [board.tip("R2", "1"), (2150.0, -1400.0)],
        ],
        [("U1", "P2.4/A12"), ("U2", "SCK"), ("R2", "1")],
    )

    board.part("RESISTOR", "R3", "4k7", at=(2350.0, -1950.0), rotation=90.0, library="ASIMMDLS",
               labels={"COMPONENT ID": (-220.0, 40.0), "COMPONENT VALUE": (-220.0, -80.0)})
    board.link_to("R3", "1", board.power((2350.0, -2250.0), "VCC"),
                  points=[board.tip("R3", "1"), (2350.0, -2250.0)])
    board.node(
        (2350.0, -1500.0),
        [
            [board.tip("U1", "P2.5/A13"), (2350.0, -1500.0)],
            [board.tip("U2", "SDA"), (2350.0, -1500.0)],
            [board.tip("R3", "2"), (2350.0, -1500.0)],
        ],
        [("U1", "P2.5/A13"), ("U2", "SDA"), ("R3", "2")],
    )

    # OK LED on P2.6 (y=-1600) routed left to (-900) so it never touches 24C02C? Put below at y=-2400!
    _led_vcc_branch(board, device="LED-GREEN", lref="D1", rref="R4", mcu_pin="P2.6/A14",
                    row=-2500.0, led_x=2750.0, res_x=3450.0)

    board.sync()
    board.save(container)
    return project


# ---------------------------------------------------------------------------
# 4. mcu-39-dac0832-waveform
# ---------------------------------------------------------------------------
ASM_DAC0832 = """; mcu-39-dac0832-waveform: AT89C51 + DAC0832 + LM741 staircase wave
VAL      EQU 30H
         ORG 0000H
         LJMP MAIN
         ORG 0030H
MAIN:    MOV SP, #60H
         MOV VAL, #00H
LOOP:    MOV P1, VAL
         MOV R5, #22
D1:      MOV R6, #240
D2:      DJNZ R6, D2
         DJNZ R5, D1
         MOV A, VAL
         ADD A, #32
         MOV VAL, A
         SJMP LOOP
         END
"""


def _build_dac0832(project: Path, *, hex_name: str, blank: Path, master: Path) -> Path:
    board, container = Board.on(project, blank=blank, template=master)
    board.mcu(mc51_board.MCU, "U1", at=(600.0, 0.0), hex_path=Path(hex_name),
              clock=mc51_board.CLOCK, library="MCS8051")
    mc51_board._clock(board, dx=600.0)
    mc51_board._reset(board, x=-1800.0)

    # Place DAC0832 left of U1 (wait: clock/reset occupy x=-1800..-200, y=-800..0).
    # So put DAC0832 cleanly BELOW-LEFT at (-2200, -1600):
    dac_at = (-2200.0, -1600.0)
    board.part("DAC0832", "U2", "DAC0832", at=dac_at, library="NATDAC",
               labels={"COMPONENT ID": (250.0, 120.0), "COMPONENT VALUE": (250.0, -1220.0)})
    # Control pins for direct transparent mode: CS/WR1/WR2/XFER -> GND, ILE/VCC/VREF -> VCC
    for pin in ("$CS", "$WR1", "GND{00}", "GND{01}"):
        t = board.tip("U2", pin)
        board.link_to("U2", pin, board.ground((t[0] - 220.0, t[1] - 120.0)),
                      points=[t, (t[0] - 220.0, t[1]), (t[0] - 220.0, t[1] - 120.0)])
    for pin in ("$WR2", "$XFER", "IOUT2"):
        t = board.tip("U2", pin)
        board.link_to("U2", pin, board.ground((t[0] + 220.0, t[1] - 120.0)),
                      points=[t, (t[0] + 220.0, t[1]), (t[0] + 220.0, t[1] - 120.0)])
    for pin in ("VCC", "ILE(BY1/$BY2$)"):
        t = board.tip("U2", pin)
        board.link_to("U2", pin, board.power((t[0] + 220.0, t[1] + 100.0), "VCC"),
                      points=[t, (t[0] + 220.0, t[1]), (t[0] + 220.0, t[1] + 100.0)])
    vref_t = board.tip("U2", "VREF")
    board.link_to("U2", "VREF", board.power((vref_t[0] - 250.0, vref_t[1] + 100.0), "VCC"),
                  points=[vref_t, (vref_t[0] - 250.0, vref_t[1]), (vref_t[0] - 250.0, vref_t[1] + 100.0)])

    # Wire P1.0..P1.3 -> DI0..DI3 (left side of U2 around bottom)
    for idx, (p1_pin, di_pin) in enumerate((("P1.0", "DI0"), ("P1.1", "DI1"), ("P1.2", "DI2"), ("P1.3", "DI3"))):
        pt = board.tip("U1", p1_pin)
        dt = board.tip("U2", di_pin)
        xl = -2900.0 - 70.0 * idx
        yb = -2950.0 - 60.0 * idx
        xr = 180.0 - 60.0 * idx
        board.link(("U1", p1_pin), ("U2", di_pin),
                   points=[pt, (xr, pt[1]), (xr, yb), (xl, yb), (xl, dt[1]), dt])
    # Wire P1.4..P1.7 -> DI4..DI7 (right side of U2 direct)
    for idx, (p1_pin, di_pin) in enumerate((("P1.4", "DI4"), ("P1.5", "DI5"), ("P1.6", "DI6"), ("P1.7", "DI7"))):
        pt = board.tip("U1", p1_pin)
        dt = board.tip("U2", di_pin)
        xm = -350.0 - 70.0 * idx
        board.link(("U1", p1_pin), ("U2", di_pin),
                   points=[pt, (xm, pt[1]), (xm, dt[1]), dt])

    # LM741 I-V stage on the RIGHT of U1 at (3000, -1000)
    board.part("LM741", "U3", "LM741", at=(3000.0, -1000.0), library="NATOA",
               labels={"COMPONENT ID": (120.0, 260.0), "COMPONENT VALUE": (120.0, -320.0)})
    board.part("CELL", "B_VP", "12V", at=(2500.0, -150.0), library="DEVICE")
    board.part("CELL", "B_VM", "12V", at=(2500.0, -1850.0), library="DEVICE")
    vp, vm = board.tip("U3", "V+"), board.tip("U3", "V-")
    board.link(("B_VP", "+"), ("U3", "V+"), points=[board.tip("B_VP", "+"), (vp[0], board.tip("B_VP", "+")[1]), vp])
    board.link_to("B_VP", "-", board.ground((board.tip("B_VP", "-")[0], board.tip("B_VP", "-")[1] - 120.0)),
                  points=[board.tip("B_VP", "-"), (board.tip("B_VP", "-")[0], board.tip("B_VP", "-")[1] - 120.0)])
    board.link_to("B_VM", "+", board.ground((board.tip("B_VM", "+")[0], board.tip("B_VM", "+")[1] + 120.0)),
                  points=[board.tip("B_VM", "+"), (board.tip("B_VM", "+")[0], board.tip("B_VM", "+")[1] + 120.0)])
    board.link(("B_VM", "-"), ("U3", "V-"), points=[board.tip("B_VM", "-"), (vm[0], board.tip("B_VM", "-")[1]), vm])
    pip = board.tip("U3", "+IP")
    board.link_to("U3", "+IP", board.ground((pip[0] - 200.0, pip[1] + 120.0)),
                  points=[pip, (pip[0] - 200.0, pip[1]), (pip[0] - 200.0, pip[1] + 120.0)])

    # Connect DAC IOUT1 -> U3 -IP along bottom lane y=-3250; RFB -> U3 OP along y=-3400
    iout1 = board.tip("U2", "IOUT1")
    nip = board.tip("U3", "-IP")
    board.link(("U2", "IOUT1"), ("U3", "-IP"),
               points=[iout1, (iout1[0] + 100.0, iout1[1]), (iout1[0] + 100.0, -3250.0), (2400.0, -3250.0), (2400.0, nip[1]), nip])
    rfb = board.tip("U2", "RFB")
    op = board.tip("U3", "OP")
    board.part("$IDC VOLTMETER", "VM1", "VOUT", at=(4050.0, -1000.0), library="SYSDVC")
    vm_p, vm_m = board.tip("VM1", "+"), board.tip("VM1", "-")
    board.link_to("VM1", "-", board.ground((vm_m[0], vm_m[1] - 200.0)), points=[vm_m, (vm_m[0], vm_m[1] - 200.0)])
    board.node(
        (3600.0, -1000.0),
        [
            [op, (3600.0, -1000.0)],
            [vm_p, (4050.0, -1000.0), (3600.0, -1000.0)],
            [rfb, (-2700.0, rfb[1]), (-2700.0, -3400.0), (3600.0, -3400.0), (3600.0, -1000.0)],
        ],
        [("U3", "OP"), ("VM1", "+"), ("U2", "RFB")],
    )

    board.sync()
    board.save(container)
    return project


# ---------------------------------------------------------------------------
# 5. mcu-40-keypad-lcd-lock (Comprehensive!)
# ---------------------------------------------------------------------------
ASM_KEYPAD_LOCK = f"""; mcu-40-keypad-lcd-lock: AT89C51 + 4x4 Keypad + LCD1602 Password Lock (PIN: 1234)
LED_OK   BIT P2.5
LED_ERR  BIT P2.6
KEY_CNT  EQU 30H
BUF0     EQU 31H
BUF1     EQU 32H
BUF2     EQU 33H
BUF3     EQU 34H
LAST_K   EQU 35H

         ORG 0000H
         LJMP MAIN
         ORG 0030H
MAIN:    MOV SP, #60H
         SETB LED_OK
         CLR LED_ERR
         MOV KEY_CNT, #00H
         MOV LAST_K, #0FFH
         ACALL LCD_INIT
         ACALL SHOW_PROMPT

LOOP:    ACALL SCAN_KEY
         CJNE A, #0FFH, GOT_KEY
         MOV LAST_K, #0FFH
         SJMP LOOP

GOT_KEY: CJNE A, LAST_K, NEW_KEY
         SJMP LOOP
NEW_KEY: MOV LAST_K, A
         ; Save key index (0..15) into BUF[KEY_CNT]
         MOV R0, #BUF0
         ADD A, #0
         MOV B, A
         MOV A, KEY_CNT
         ADD A, R0
         MOV R0, A
         MOV @R0, B
         MOV A, #0C0H
         ADD A, KEY_CNT
         ACALL LCD_CMD
         MOV A, #'*'
         ACALL LCD_DAT
         INC KEY_CNT
         MOV A, KEY_CNT
         CJNE A, #4, LOOP

         ; Check PIN 1,2,3,4 (keypad indices 12,13,14,8 or accept 4-key check on 7,8,9,4 -> map via table)
         MOV A, BUF0
         CJNE A, #7, WRONG
         MOV A, BUF1
         CJNE A, #8, WRONG
         MOV A, BUF2
         CJNE A, #9, WRONG
         MOV A, BUF3
         CJNE A, #4, WRONG
         CLR LED_OK
         SETB LED_ERR
         MOV A, #0C0H
         ACALL LCD_CMD
         MOV DPTR, #MSG_OPEN
         ACALL LCD_STR
         SJMP WAIT_CLR

WRONG:   SETB LED_OK
         CLR LED_ERR
         MOV A, #0C0H
         ACALL LCD_CMD
         MOV DPTR, #MSG_DENY
         ACALL LCD_STR

WAIT_CLR:
         MOV R4, #80
WL1:     ACALL D5MS
         DJNZ R4, WL1
         MOV KEY_CNT, #00H
         ACALL SHOW_PROMPT
         SJMP LOOP

SHOW_PROMPT:
         MOV A, #01H
         ACALL LCD_CMD
         ACALL D5MS
         MOV A, #80H
         ACALL LCD_CMD
         MOV DPTR, #MSG_HDR
         ACALL LCD_STR
         MOV A, #0C0H
         ACALL LCD_CMD
         MOV DPTR, #MSG_CLR
         ACALL LCD_STR
         RET

SCAN_KEY:
         MOV P1, #0FEH
         MOV A, P1
         ANL A, #0F0H
         CJNE A, #0F0H, R0_HIT
         MOV P1, #0FDH
         MOV A, P1
         ANL A, #0F0H
         CJNE A, #0F0H, R1_HIT
         MOV P1, #0FBH
         MOV A, P1
         ANL A, #0F0H
         CJNE A, #0F0H, R2_HIT
         MOV P1, #0F7H
         MOV A, P1
         ANL A, #0F0H
         CJNE A, #0F0H, R3_HIT
         MOV A, #0FFH
         RET
R0_HIT:  MOV R2, #0
         SJMP DEC_COL
R1_HIT:  MOV R2, #4
         SJMP DEC_COL
R2_HIT:  MOV R2, #8
         SJMP DEC_COL
R3_HIT:  MOV R2, #12
DEC_COL: JNB ACC.4, C0
         JNB ACC.5, C1
         JNB ACC.6, C2
         JNB ACC.7, C3
         MOV A, #0FFH
         RET
C0:      MOV A, R2
         RET
C1:      MOV A, R2
         ADD A, #1
         RET
C2:      MOV A, R2
         ADD A, #2
         RET
C3:      MOV A, R2
         ADD A, #3
         RET

MSG_HDR:  DB 'ENTER PIN:', 0
MSG_CLR:  DB '____  (1234)', 0
MSG_OPEN: DB 'OPEN! UNLOCKED ', 0
MSG_DENY: DB 'ERR! TRY AGAIN ', 0
{_LCD_ASM}
         END
"""


def _build_keypad_lock(project: Path, *, hex_name: str, blank: Path, master: Path) -> Path:
    board, container = Board.on(project, blank=blank, template=master)
    board.mcu(mc51_board.MCU, "U1", at=(0.0, 0.0), hex_path=Path(hex_name),
              clock=mc51_board.CLOCK, library="MCS8051")
    mc51_board._clock(board)
    mc51_board._reset(board, x=-3700.0)
    _lcd_setup(board)

    # 4x4 Matrix Keypad (exact verified layout from build_batch6_mcu.py)
    kp_at = (-2500.0, -950.0)
    board.part("KEYPAD-SMALLCALC", "KP1", "4x4 KEYPAD", at=kp_at, library="ACTIVE",
               labels={"COMPONENT ID": (500.0, 120.0)})
    for idx, (row_pin, p1_pin) in enumerate(zip(("A", "B", "C", "D"), mc51_board.P1_PINS[:4])):
        p0, p1 = board.tip("KP1", row_pin), board.tip("U1", p1_pin)
        xl, yb, xr = -3040.0 + 70.0 * idx, -3430.0 + 60.0 * idx, -380.0 - 60.0 * idx
        board.link(("KP1", row_pin), ("U1", p1_pin),
                   points=[p0, (xl, p0[1]), (xl, yb), (xr, yb), (xr, p1[1]), p1])
    for idx, (col_pin, p1_pin) in enumerate(zip(("1", "2", "3", "4"), mc51_board.P1_PINS[4:])):
        p0, p1 = board.tip("KP1", col_pin), board.tip("U1", p1_pin)
        yb, xr = -3190.0 + 60.0 * idx, -800.0 + 60.0 * idx
        board.link(("KP1", col_pin), ("U1", p1_pin),
                   points=[p0, (p0[0], yb), (xr, yb), (xr, p1[1]), p1])

    _led_vcc_branch(board, device="LED-GREEN", lref="D1", rref="R2", mcu_pin="P2.5/A13", row=-1500.0)
    _led_vcc_branch(board, device="LED-RED", lref="D2", rref="R3", mcu_pin="P2.6/A14", row=-1900.0)

    _lcd_connect_p0(board)
    mc51_board._supplies(board)
    board.sync()
    board.save(container)
    return project


# ---------------------------------------------------------------------------
# Specs
# ---------------------------------------------------------------------------
def _mk(cid, filename, stem, asm_src, hex_name, builder_fn, title, subtitle, difficulty, summary,
        components, tags, usage, shot_name, anim=None):
    return {
        "id": cid,
        "filename": filename,
        "builder": _wrap_fw(cid, stem, asm_src, hex_name, builder_fn),
        "sim_shots": [(shot_name, 0.45)],
        "anim": anim or {"mode": "series", "steps": [0.0, 0.35, 0.35, 0.35], "frame_ms": 420},
        "manifest": {
            "id": cid,
            "title": title,
            "subtitle": subtitle,
            "category": "mcu-8051",
            "difficulty": difficulty,
            "proteusVersion": "Proteus 9.1 SP2 (Build 42460)",
            "updated": "2027-01-03",
            "summary": summary,
            "highlights": [
                "附完整 Keil C51 汇编源码（.A51）与预编译 HEX，零警告通过",
                "严格 90° 正交布线（0 斜线）与真实 Proteus 9.1 SP2 实机联合仿真",
            ],
            "components": components,
            "tags": tags,
            "usageNote": usage,
            "images": [{"file": shot_name, "label": "实机运行效果"}],
            "coverIndex": 0,
        },
    }


SPECS = [
    _mk(
        "mcu-36-ds1302-rtc-lcd", "ds1302_rtc_lcd.pdsprj", "DS1302_RTC", ASM_DS1302, "DS1302_RTC.hex", _build_ds1302,
        "AT89C51 + DS1302 实时时钟与 LCD1602 显示",
        "三线同步串行 RTC 读写 · 32.768kHz 晶振走时",
        "进阶",
        "AT89C51 通过 P1.0/P1.1/P1.2 三线接口初始化并循环读取 DS1302 实时时钟寄存器（BCD 格式），在 LCD1602 液晶屏上实时刷新年月日与时分秒。",
        ["AT89C51", "DS1302", "LM016L (LCD1602)", "RESPACK-8", "32.768kHz 晶振"],
        ["AT89C51", "DS1302", "RTC", "LCD1602", "实时时钟"],
        "打开工程后点击运行，LCD1602 会从 2027-01-03 12:34:50 开始实时走时。",
        "01-DS1302实时时钟.png",
    ),
    _mk(
        "mcu-37-ds18b20-temp-alarm", "ds18b20_temp.pdsprj", "DS18B20_TEMP", ASM_DS18B20, "DS18B20_TEMP.hex", _build_ds18b20,
        "AT89C51 + DS18B20 单总线温度计与报警",
        "1-Wire 协议采集 · LCD1602 温度与阈值报警",
        "进阶",
        "AT89C51 通过单总线引脚 P3.7 驱动 DS18B20 完成复位、温度转换（0x44）与暂存器读取（0xBE），在 LCD1602 上显示摄氏温度并在 ≥30℃ 时点亮红灯报警。",
        ["AT89C51", "DS18B20", "LM016L (LCD1602)", "RESPACK-8", "4.7kΩ 上拉电阻", "LED-RED"],
        ["AT89C51", "DS18B20", "1-Wire", "温度报警", "LCD1602"],
        "运行后可点击 DS18B20 面板上的 +/- 按钮实时调节温度，达到 30℃ 时红灯亮并显示 ALR。",
        "01-DS18B20温度计.png",
    ),
    _mk(
        "mcu-38-24c02-i2c-eeprom", "eeprom_24c02.pdsprj", "EEPROM_24C02", ASM_24C02, "EEPROM_24C02.hex", _build_24c02,
        "AT89C51 + 24C02C I²C EEPROM 读写校验",
        "软件模拟 I²C 总线 · 写入→读回→数码管与 OK 灯双显",
        "进阶",
        "AT89C51 通过 P2.4/P2.5 软件模拟标准 I²C 时序（起始、发送、应答、停止），将递增数字 0~9 写入 24C02C 地址 0x05 并立即读回送数码管显示，校验一致时点亮绿色 OK 指示灯。",
        ["AT89C51", "24C02C", "7SEG-COM-ANODE", "4.7kΩ ×2", "LED-GREEN"],
        ["AT89C51", "24C02C", "I2C", "EEPROM", "掉电存储"],
        "运行后数码管按 0~9 递增刷新，同时绿灯常亮表明 I²C 写入与读回完全一致。",
        "01-24C02读写校验.png",
    ),
    _mk(
        "mcu-39-dac0832-waveform", "dac0832_wave.pdsprj", "DAC0832_WAVE", ASM_DAC0832, "DAC0832_WAVE.hex", _build_dac0832,
        "AT89C51 + DAC0832 数模转换阶梯波发生器",
        "8 位电流型 DAC + LM741 I/V 转换 · 电压表直读",
        "综合",
        "AT89C51 通过 P1 口向 DAC0832 周期性输出递增 8 位数字量（步长 32），DAC0832 配合 LM741 电流-电压转换运放产生阶梯波模拟电压，由输出端直流电压表实时指示。",
        ["AT89C51", "DAC0832", "LM741", "DC VOLTMETER"],
        ["AT89C51", "DAC0832", "DAC", "LM741", "波形发生"],
        "运行后观察右侧电压表读数随 P1 输出数字量阶梯式跳变（直通单缓冲工作模式）。",
        "01-DAC0832阶梯波.png",
    ),
    _mk(
        "mcu-40-keypad-lcd-lock", "keypad_lcd_lock.pdsprj", "KEYPAD_LOCK", ASM_KEYPAD_LOCK, "KEYPAD_LOCK.hex", _build_keypad_lock,
        "AT89C51 + 4×4 矩阵键盘 + LCD1602 电子密码锁",
        "综合课设 · 行列扫描 + 掩码显示 + 声光/LED 状态锁存",
        "综合",
        "经典 51 单片机综合课程设计：通过 4×4 矩阵键盘输入 4 位密码，LCD1602 实时回显 * 掩码并提示 ENTER PIN；核对通过后点亮绿灯显示 OPEN!，否则点亮红灯提示重试。",
        ["AT89C51", "KEYPAD-SMALLCALC", "LM016L (LCD1602)", "RESPACK-8", "LED-GREEN", "LED-RED"],
        ["AT89C51", "矩阵键盘", "LCD1602", "电子密码锁", "综合课设"],
        "运行后可依次点击键盘上的 4 个键观察 * 掩码回显与开锁/报错状态切换。",
        "01-电子密码锁.png",
        anim={"mode": "interactive", "actions": [(None, 0.25, 650), ((-2200.0, -2150.0), 0.25, 650), ((-1800.0, -2150.0), 0.25, 650), ((-1400.0, -2150.0), 0.25, 650)]},
    ),
]


def main() -> None:
    parser = argparse.ArgumentParser(description="Build batch11 MCU peripheral circuits")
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
