; AT89C51 Single-Digit Common-Anode 7-Segment Sequence (11.0592 MHz)
IDX      EQU 30H
         ORG 0000H
         LJMP MAIN
         ORG 0030H
MAIN:    MOV SP, #60H
         MOV IDX, #00H
LOOP:    MOV A, IDX
         MOV DPTR, #TAB
         MOVC A, @A+DPTR
         MOV P0, A
         ACALL DELAY
         INC IDX
         MOV A, IDX
         CJNE A, #10, LOOP
         MOV IDX, #00H
         SJMP LOOP
DELAY:   MOV R5, #22
D1:      MOV R6, #25
D2:      MOV R7, #180
D3:      DJNZ R7, D3
         DJNZ R6, D2
         DJNZ R5, D1
         RET
TAB:     DB 0C0H, 0A4H, 099H, 082H, 080H, 0F9H, 0B0H, 092H, 0F8H, 090H
         END
