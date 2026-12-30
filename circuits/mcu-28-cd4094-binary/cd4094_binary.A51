; AT89C51 + CD4094 3-Wire Serial 8-Bit Binary LED Counter
CNT      EQU 30H
         ORG 0000H
         LJMP MAIN
         ORG 0030H
MAIN:    MOV SP, #60H
         MOV CNT, #00H
         CLR P1.1
         CLR P1.2
LOOP:    MOV A, CNT
         ACALL SEND
         ACALL DELAY
         INC CNT
         SJMP LOOP
SEND:    MOV R2, #8
S_BIT:   RLC A
         MOV P1.0, C
         SETB P1.1
         NOP
         CLR P1.1
         DJNZ R2, S_BIT
         SETB P1.2
         NOP
         CLR P1.2
         RET
DELAY:   MOV R5, #18
D1:      MOV R6, #25
D2:      MOV R7, #180
D3:      DJNZ R7, D3
         DJNZ R6, D2
         DJNZ R5, D1
         RET
         END
