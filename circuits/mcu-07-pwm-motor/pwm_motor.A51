; =============================================================================
; mcu-07-pwm-motor : AT89C51 Timer0 PWM 3-Gear DC Motor Speed Controller
; University Course-Design Classic (11.0592 MHz Crystal)
;
; Hardware Mapping:
;   P0.0..P0.6 : Common-Anode 7-Segment Display (shows gear 1 / 2 / 3)
;   P1.0..P1.2 : Gear Indicator LEDs (D1=Green, D2=Yellow, D3=Red, active LOW)
;   P2.0       : PWM Gate Drive -> IRLZ44N Logic-Level MOSFET -> 12V DC Motor
;   P3.2       : Speed Gear Button K1 (active LOW, cycles Gear 1 -> 2 -> 3 -> 1)
;
; PWM Spec:
;   Timer0 Mode 1 tick = 500 us (TH0=0FEh, TL0=033h @ 11.0592 MHz)
;   10 ticks / period  = 5.0 ms (200 Hz PWM)
;   Gear 1 = 30% duty (3/10), Gear 2 = 60% duty (6/10), Gear 3 = 100% (10/10)
; =============================================================================

PWM_CNT  EQU 30H
PWM_DUTY EQU 31H
GEAR_IDX EQU 32H

         ORG 0000H
         LJMP MAIN

         ORG 000BH
         LJMP T0_ISR

         ORG 0030H
MAIN:
         MOV SP, #60H
         MOV PWM_CNT, #00H
         MOV GEAR_IDX, #00H       ; Start at Gear 1 (30% duty)
         CLR P2.0
         ACALL APPLY_GEAR

         ; Configure Timer0 Mode 1 (16-bit), 500 us tick @ 11.0592 MHz
         MOV TMOD, #01H
         MOV TH0, #0FEH
         MOV TL0, #033H
         SETB ET0
         SETB EA
         SETB TR0

LOOP:
         JB P3.2, LOOP            ; Poll K1 (active LOW)
         ACALL DELAY_15MS
         JB P3.2, LOOP            ; Reject bounce

         ; Advance gear: 0 -> 1 -> 2 -> 0
         INC GEAR_IDX
         MOV A, GEAR_IDX
         CJNE A, #03H, GEAR_OK
         MOV GEAR_IDX, #00H
GEAR_OK:
         ACALL APPLY_GEAR

WAIT_REL:
         JNB P3.2, WAIT_REL       ; Wait for key release
         ACALL DELAY_15MS
         SJMP LOOP

; -----------------------------------------------------------------------------
; Update PWM_DUTY, 7-Segment Display (P0), and Gear LEDs (P1) from GEAR_IDX
; -----------------------------------------------------------------------------
APPLY_GEAR:
         MOV A, GEAR_IDX
         MOV DPTR, #DUTY_TAB
         MOVC A, @A+DPTR
         MOV PWM_DUTY, A

         MOV A, GEAR_IDX
         MOV DPTR, #SEG_TAB
         MOVC A, @A+DPTR
         MOV P0, A

         MOV A, GEAR_IDX
         MOV DPTR, #LED_TAB
         MOVC A, @A+DPTR
         MOV P1, A
         RET

; -----------------------------------------------------------------------------
; Timer0 ISR: 200 Hz software PWM (10 slots x 500 us) on P2.0
; -----------------------------------------------------------------------------
T0_ISR:
         PUSH ACC
         PUSH PSW
         MOV TH0, #0FEH
         MOV TL0, #033H

         INC PWM_CNT
         MOV A, PWM_CNT
         CJNE A, #0AH, PWM_CMP
         MOV PWM_CNT, #00H
         MOV A, #00H
PWM_CMP:
         CLR C
         SUBB A, PWM_DUTY         ; CY=1 iff PWM_CNT < PWM_DUTY
         JC PWM_HIGH
         CLR P2.0
         SJMP PWM_DONE
PWM_HIGH:
         SETB P2.0
PWM_DONE:
         POP PSW
         POP ACC
         RETI

; -----------------------------------------------------------------------------
; ~15 ms Software Debounce Delay @ 11.0592 MHz
; -----------------------------------------------------------------------------
DELAY_15MS:
         MOV R6, #30
D15_OUT:
         MOV R7, #230
D15_IN:
         DJNZ R7, D15_IN
         DJNZ R6, D15_OUT
         RET

; Lookup Tables (indexed by GEAR_IDX = 0, 1, 2)
DUTY_TAB: DB 03H, 06H, 0AH        ; 30%, 60%, 100%
SEG_TAB:  DB 0F9H, 0A4H, 0B0H     ; Common-Anode '1', '2', '3'
LED_TAB:  DB 0FEH, 0FDH, 0FBH     ; Active-LOW P1.0, P1.1, P1.2

         END
