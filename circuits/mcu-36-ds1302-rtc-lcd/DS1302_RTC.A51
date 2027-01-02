; mcu-36-ds1302-rtc-lcd: AT89C51 + DS1302 RTC + LCD1602 (11.0592 MHz)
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
