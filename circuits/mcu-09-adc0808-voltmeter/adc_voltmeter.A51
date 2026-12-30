; =============================================================================
; mcu-09-adc0808-voltmeter : AT89C51 + ADC0808 Digital Voltmeter (0.0 ~ 5.0 V)
; University Course-Design Classic (11.0592 MHz Crystal)
;
; Hardware Mapping:
;   P1.7..P1.0 : ADC0808 OUT1(MSB)..OUT8(LSB)
;   P2.0       : ADC0808 START & ALE (tied together, pulse HIGH->LOW to convert)
;   P2.1       : ADC0808 EOC (goes HIGH when conversion finishes)
;   P2.2       : ADC0808 OE (HIGH enables tri-state data outputs)
;   P0.0..P0.7 : 7SEG-MPX2-CA segments A..G + DP (bit7 = DP active LOW)
;   P2.6, P2.7 : 7SEG-MPX2-CA digit 1 (ones + DP) & digit 2 (tenths), active HIGH
; =============================================================================

DIG_HI   EQU 30H
DIG_LO   EQU 31H

         ORG 0000H
         LJMP MAIN

         ORG 0030H
MAIN:
         MOV SP, #60H
         MOV P1, #0FFH            ; Configure P1 as input
         CLR P2.0                 ; START/ALE = 0
         SETB P2.1                ; EOC input
         CLR P2.2                 ; OE = 0
         CLR P2.6
         CLR P2.7
         MOV DIG_HI, #00H
         MOV DIG_LO, #00H

MAIN_LOOP:
         ; Trigger ADC0808 conversion on IN0
         CLR P2.2
         SETB P2.0
         NOP
         NOP
         CLR P2.0

         ; Wait for EOC to go LOW (conversion started) then HIGH (done)
         MOV R5, #40
WAIT_S:  JNB P2.1, WAIT_E
         DJNZ R5, WAIT_S
WAIT_E:  JNB P2.1, WAIT_E

         ; Read 8-bit ADC result from P1
         SETB P2.2
         NOP
         NOP
         MOV A, P1
         CLR P2.2

         ; Convert 0..255 -> 0..50 tenths of a volt: (A * 50 + 128) / 256
         MOV B, #50
         MUL AB                   ; B:A = ADC * 50
         ADD A, #128
         MOV A, B
         ADDC A, #00H             ; A = 0..50 (e.g. 25 -> 2.5V, 45 -> 4.5V)

         MOV B, #10
         DIV AB                   ; A = ones (0..5), B = tenths (0..9)
         MOV DIG_HI, A
         MOV DIG_LO, B

         ; Refresh 2-digit multiplexed display 18 cycles (~36 ms) before next sample
         MOV R4, #18
DISP_LP:
         ; Digit 1 (ones + decimal point ON -> clear bit7)
         CLR P2.7
         MOV A, DIG_HI
         MOV DPTR, #SEG_TAB
         MOVC A, @A+DPTR
         ANL A, #7FH              ; Turn on decimal point (H)
         MOV P0, A
         SETB P2.6
         ACALL DELAY_1MS
         CLR P2.6

         ; Digit 2 (tenths, no decimal point)
         MOV A, DIG_LO
         MOV DPTR, #SEG_TAB
         MOVC A, @A+DPTR
         MOV P0, A
         SETB P2.7
         ACALL DELAY_1MS
         CLR P2.7

         DJNZ R4, DISP_LP
         SJMP MAIN_LOOP

DELAY_1MS:
         MOV R6, #4
D1_O:    MOV R7, #115
D1_I:    DJNZ R7, D1_I
         DJNZ R6, D1_O
         RET

SEG_TAB:
         DB 0C0H, 0F9H, 0A4H, 0B0H, 099H, 092H, 082H, 0F8H, 080H, 090H

         END
