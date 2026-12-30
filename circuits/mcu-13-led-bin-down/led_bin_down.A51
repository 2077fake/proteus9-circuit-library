; AT89C51 8-Bit Binary LED Down Counter (active LOW)
CNT      EQU 30H
         ORG 0000H
         LJMP MAIN
         ORG 0030H
MAIN:    MOV SP, #60H
         MOV CNT, #0FFH
LOOP:    MOV A, CNT
         CPL A
         MOV P1, A
         ACALL DELAY
         DEC CNT
         SJMP LOOP
DELAY:   MOV R5, #18
D1:      MOV R6, #25
D2:      MOV R7, #180
D3:      DJNZ R7, D3
         DJNZ R6, D2
         DJNZ R5, D1
         RET
         END
