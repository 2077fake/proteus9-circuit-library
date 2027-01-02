; mcu-40-keypad-lcd-lock: AT89C51 + 4x4 Keypad + LCD1602 Password Lock (PIN: 1234)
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
