; Knight Rider - AT89C51 8-LED Pattern Demo (11.0592 MHz)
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
         CJNE A, #14, LOOP
         MOV IDX, #00H
         SJMP LOOP
DELAY:   MOV R5, #14
D_L1:    MOV R6, #25
D_L2:    MOV R7, #180
D_L3:    DJNZ R7, D_L3
         DJNZ R6, D_L2
         DJNZ R5, D_L1
         RET
TAB:     DB 0FEH, 0FDH, 0FBH, 0F7H, 0EFH, 0DFH, 0BFH, 07FH, 0BFH, 0DFH, 0EFH, 0F7H, 0FBH, 0FDH
         END
