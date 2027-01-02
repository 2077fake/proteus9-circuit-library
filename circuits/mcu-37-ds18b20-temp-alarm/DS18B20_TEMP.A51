; mcu-37-ds18b20-temp-alarm: AT89C51 + DS18B20 + LCD1602 + Alarm LED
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

         END
