; =============================================================================
; mcu-10-ext-int-counter : AT89C51 Dual External Interrupt (INT0/INT1) Counter
; University 8051 Exam Classic (11.0592 MHz Crystal)
;
; Hardware Mapping:
;   P3.2 (INT0) : Button K1 (falling edge -> Count +1, wraps 99 -> 00)
;   P3.3 (INT1) : Button K2 (falling edge -> Count -1, wraps 00 -> 99)
;   P0.0..P0.6  : 7SEG-MPX2-CA segments A..G (active LOW)
;   P2.0, P2.1  : 7SEG-MPX2-CA digit 1 (tens) & digit 2 (ones) (active HIGH)
;   P1.0, P1.1  : D1 (Green = last INC) & D2 (Red = last DEC), active LOW
; =============================================================================

CNT_VAL  EQU 30H

         ORG 0000H
         LJMP MAIN

         ORG 0003H                ; External Interrupt 0 (INT0 -> INC)
         LJMP EXT0_ISR

         ORG 0013H                ; External Interrupt 1 (INT1 -> DEC)
         LJMP EXT1_ISR

         ORG 0030H
MAIN:
         MOV SP, #60H
         MOV CNT_VAL, #05H        ; Start at 05 so both INC and DEC are clear
         MOV P1, #0FEH            ; Green LED ON initially

         SETB IT0                 ; INT0 falling-edge triggered
         SETB IT1                 ; INT1 falling-edge triggered
         SETB EX0                 ; Enable INT0
         SETB EX1                 ; Enable INT1
         SETB EA                  ; Global interrupt enable

REFRESH:
         MOV A, CNT_VAL
         MOV B, #10
         DIV AB                   ; A = tens, B = ones
         MOV R2, A
         MOV R3, B

         ; Show tens digit (Digit 1)
         CLR P2.1
         MOV A, R2
         MOV DPTR, #SEG_TAB
         MOVC A, @A+DPTR
         MOV P0, A
         SETB P2.0
         ACALL DELAY_2MS
         CLR P2.0

         ; Show ones digit (Digit 2)
         MOV A, R3
         MOV DPTR, #SEG_TAB
         MOVC A, @A+DPTR
         MOV P0, A
         SETB P2.1
         ACALL DELAY_2MS
         CLR P2.1

         SJMP REFRESH

EXT0_ISR:
         PUSH ACC
         PUSH PSW
         INC CNT_VAL
         MOV A, CNT_VAL
         CJNE A, #100, E0_OK
         MOV CNT_VAL, #00H
E0_OK:
         MOV P1, #0FEH            ; Green LED ON (INC)
         POP PSW
         POP ACC
         RETI

EXT1_ISR:
         PUSH ACC
         PUSH PSW
         MOV A, CNT_VAL
         JNZ E1_DEC
         MOV CNT_VAL, #99
         SJMP E1_OK
E1_DEC:
         DEC CNT_VAL
E1_OK:
         MOV P1, #0FDH            ; Red LED ON (DEC)
         POP PSW
         POP ACC
         RETI

DELAY_2MS:
         MOV R6, #8
D2_O:    MOV R7, #115
D2_I:    DJNZ R7, D2_I
         DJNZ R6, D2_O
         RET

SEG_TAB:
         DB 0C0H, 0F9H, 0A4H, 0B0H, 099H, 092H, 082H, 0F8H, 080H, 090H

         END
