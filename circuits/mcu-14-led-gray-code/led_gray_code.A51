; Gray Code - AT89C51 8-LED Pattern Demo (11.0592 MHz)
IDX      EQU 30H
         ORG 0000H
         LJMP MAIN
         ORG 0030H
MAIN:    MOV SP, #60H
         MOV IDX, #00H
LOOP:    MOV A, IDX
         MOV DPTR, #TAB
         MOVC A, @A+DPTR
         MOV P1, A
         ACALL DELAY
         INC IDX
         MOV A, IDX
         CJNE A, #16, LOOP
         MOV IDX, #00H
         SJMP LOOP
DELAY:   MOV R5, #18
D_L1:    MOV R6, #25
D_L2:    MOV R7, #180
D_L3:    DJNZ R7, D_L3
         DJNZ R6, D_L2
         DJNZ R5, D_L1
         RET
TAB:     DB 0FFH, 0FEH, 0FCH, 0FDH, 0F9H, 0F8H, 0FAH, 0FBH, 0F3H, 0F2H, 0F0H, 0F1H, 0F5H, 0F4H, 0F6H, 0F7H
         END
