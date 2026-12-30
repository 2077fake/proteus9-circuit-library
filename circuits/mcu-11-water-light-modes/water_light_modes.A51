; =============================================================================
; mcu-11-water-light-modes : AT89C51 4-Mode Fancy LED Chaser + Mode Display
; University 8051 Intro Lab & Exam Classic (11.0592 MHz Crystal)
;
; Hardware Mapping:
;   P1.0..P1.7 : 8 Active-LOW LEDs (2x Green, 2x Yellow, 2x Red, 2x Blue)
;   P0.0..P0.6 : Common-Anode 7-Segment Display showing Mode 1 / 2 / 3 / 4
;   P3.2       : Button K1 (active LOW, cycles Mode 1 -> 2 -> 3 -> 4 -> 1)
; =============================================================================

MODE_ID  EQU 30H
STEP_ID  EQU 31H

         ORG 0000H
         LJMP MAIN

         ORG 0030H
MAIN:
         MOV SP, #60H
         MOV MODE_ID, #00H        ; Mode 1: Single-LED chaser
         MOV STEP_ID, #00H
         ACALL SHOW_MODE

RUN_LOOP:
         ; Fetch LED pattern for (MODE_ID * 8 + STEP_ID)
         MOV A, MODE_ID
         RL A
         RL A
         RL A                     ; A = MODE_ID * 8
         ADD A, STEP_ID
         MOV DPTR, #PAT_TAB
         MOVC A, @A+DPTR
         MOV P1, A

         ; Advance step 0..7
         INC STEP_ID
         MOV A, STEP_ID
         ANL A, #07H
         MOV STEP_ID, A

         ; Delay ~180 ms while polling K1 every ~10 ms for instant response
         MOV R5, #18
POLL_W:
         ACALL DELAY_10MS
         JB P3.2, POLL_NEXT
         ACALL DELAY_10MS
         JB P3.2, POLL_NEXT
         ; Advance Mode 0..3
         INC MODE_ID
         MOV A, MODE_ID
         ANL A, #03H
         MOV MODE_ID, A
         MOV STEP_ID, #00H
         ACALL SHOW_MODE
WAIT_UP:
         JNB P3.2, WAIT_UP
         ACALL DELAY_10MS
         SJMP RUN_LOOP
POLL_NEXT:
         DJNZ R5, POLL_W
         SJMP RUN_LOOP

SHOW_MODE:
         MOV A, MODE_ID
         MOV DPTR, #MODE_SEG
         MOVC A, @A+DPTR
         MOV P0, A
         RET

DELAY_10MS:
         MOV R6, #20
D10_O:   MOV R7, #230
D10_I:   DJNZ R7, D10_I
         DJNZ R6, D10_O
         RET

MODE_SEG:
         DB 0F9H, 0A4H, 0B0H, 099H ; '1', '2', '3', '4'

; 4 modes x 8 active-LOW LED bytes
PAT_TAB:
         ; Mode 1: Single-LED chaser
         DB 0FEH, 0FDH, 0FBH, 0F7H, 0EFH, 0DFH, 0BFH, 07FH
         ; Mode 2: Dual converge & diverge
         DB 07EH, 0BDH, 0DBH, 0E7H, 0DBH, 0BDH, 07EH, 0FFH
         ; Mode 3: Odd / Even alternating blink
         DB 0AAH, 055H, 0AAH, 055H, 0F0H, 00FH, 0F0H, 00FH
         ; Mode 4: Progressive bar fill
         DB 0FEH, 0FCH, 0F8H, 0F0H, 0E0H, 0C0H, 080H, 000H

         END
