; mcu-39-dac0832-waveform: AT89C51 + DAC0832 + LM741 staircase wave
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
