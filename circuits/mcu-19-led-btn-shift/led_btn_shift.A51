; AT89C51 Button-Controlled 8-LED Shift-Left Register
PAT      EQU 30H
         ORG 0000H
         LJMP MAIN
         ORG 0030H
MAIN:    MOV SP, #60H
         MOV PAT, #0FEH
         MOV P1, PAT
LOOP:    JB P3.2, LOOP
         ACALL D15
         JB P3.2, LOOP
         MOV A, PAT
         RL A
         MOV PAT, A
         MOV P1, A
W_UP:    JNB P3.2, W_UP
         ACALL D15
         SJMP LOOP
D15:     MOV R6, #28
D1:      MOV R7, #220
D2:      DJNZ R7, D2
         DJNZ R6, D1
         RET
         END
