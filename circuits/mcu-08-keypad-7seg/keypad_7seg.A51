; =============================================================================
; mcu-08-keypad-7seg : AT89C51 4x4 Matrix Keypad Scanner + 7-Segment Display
; University Course-Design Classic (11.0592 MHz Crystal)
;
; Hardware Mapping:
;   P0.0..P0.6 : Common-Anode 7-Segment Display (shows pressed hex key 0..F)
;   P1.0..P1.3 : Keypad Rows A, B, C, D (scanned active-LOW one row at a time)
;   P1.4..P1.7 : Keypad Columns 1, 2, 3, 4 (read active-LOW)
;   P2.0       : Key-Hit Indicator LED (active LOW)
; =============================================================================

LAST_KEY EQU 30H

         ORG 0000H
         LJMP MAIN

         ORG 0030H
MAIN:
         MOV SP, #60H
         MOV LAST_KEY, #00H       ; Boot displaying '0'
         SETB P2.0
         ACALL SHOW_DIGIT

SCAN_LOOP:
         ; Row A (P1.0 = 0): keys 7, 8, 9, A (idx 0..3)
         MOV P1, #0FEH
         ACALL SETTLE
         MOV A, P1
         ANL A, #0F0H
         CJNE A, #0F0H, HIT_ROW0

         ; Row B (P1.1 = 0): keys 4, 5, 6, B (idx 4..7)
         MOV P1, #0FDH
         ACALL SETTLE
         MOV A, P1
         ANL A, #0F0H
         CJNE A, #0F0H, HIT_ROW1

         ; Row C (P1.2 = 0): keys 1, 2, 3, C (idx 8..11)
         MOV P1, #0FBH
         ACALL SETTLE
         MOV A, P1
         ANL A, #0F0H
         CJNE A, #0F0H, HIT_ROW2

         ; Row D (P1.3 = 0): keys C, 0, E, F (idx 12..15)
         MOV P1, #0F7H
         ACALL SETTLE
         MOV A, P1
         ANL A, #0F0H
         CJNE A, #0F0H, HIT_ROW3

         SETB P2.0                ; No key pressed -> LED OFF
         SJMP SCAN_LOOP

HIT_ROW0:
         MOV R2, #00H
         SJMP DECODE_COL
HIT_ROW1:
         MOV R2, #04H
         SJMP DECODE_COL
HIT_ROW2:
         MOV R2, #08H
         SJMP DECODE_COL
HIT_ROW3:
         MOV R2, #0CH

DECODE_COL:
         CLR P2.0                 ; Key pressed -> LED ON
         JNB ACC.4, COL_0
         JNB ACC.5, COL_1
         JNB ACC.6, COL_2
         JNB ACC.7, COL_3
         SJMP SCAN_LOOP
COL_0:   MOV A, #00H
         SJMP GOT_IDX
COL_1:   MOV A, #01H
         SJMP GOT_IDX
COL_2:   MOV A, #02H
         SJMP GOT_IDX
COL_3:   MOV A, #03H

GOT_IDX:
         ADD A, R2
         MOV DPTR, #KEY_VAL_TAB
         MOVC A, @A+DPTR
         MOV LAST_KEY, A
         ACALL SHOW_DIGIT
         ACALL DELAY_15MS
         SJMP SCAN_LOOP

SHOW_DIGIT:
         MOV A, LAST_KEY
         MOV DPTR, #SEG_HEX_TAB
         MOVC A, @A+DPTR
         MOV P0, A
         RET

SETTLE:
         NOP
         NOP
         NOP
         NOP
         RET

DELAY_15MS:
         MOV R6, #25
D15_O:   MOV R7, #220
D15_I:   DJNZ R7, D15_I
         DJNZ R6, D15_O
         RET

; KEYPAD-SMALLCALC layout (A..D rows x 1..4 cols) -> hex values 0..F
KEY_VAL_TAB:
         DB 07H, 08H, 09H, 0AH    ; Row A: 7, 8, 9, div(A)
         DB 04H, 05H, 06H, 0BH    ; Row B: 4, 5, 6, mul(b)
         DB 01H, 02H, 03H, 0CH    ; Row C: 1, 2, 3, sub(C)
         DB 0DH, 00H, 0EH, 0FH    ; Row D: ON/C(d), 0, =(E), +(F)

; Common-Anode 7-Segment codes for 0..9, A, b, C, d, E, F
SEG_HEX_TAB:
         DB 0C0H, 0F9H, 0A4H, 0B0H, 099H, 092H, 082H, 0F8H
         DB 080H, 090H, 088H, 083H, 0C6H, 0A1H, 086H, 08EH

         END
