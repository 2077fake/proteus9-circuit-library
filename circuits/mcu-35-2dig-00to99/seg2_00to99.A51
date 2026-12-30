; AT89C51 2-Digit Multiplexed 7-Segment Auto Counter
CNT      EQU 30H
         ORG 0000H
         LJMP MAIN
         ORG 0030H
MAIN:    MOV SP, #60H
         MOV CNT, #0
LOOP:    MOV R4, #40
DISP:    MOV A, CNT
         MOV B, #10
         DIV AB
         MOV R2, A
         MOV R3, B
         CLR P2.1
         MOV A, R2
         MOV DPTR, #TAB
         MOVC A, @A+DPTR
         MOV P0, A
         SETB P2.0
         ACALL D2
         CLR P2.0
         MOV A, R3
         MOV DPTR, #TAB
         MOVC A, @A+DPTR
         MOV P0, A
         SETB P2.1
         ACALL D2
         CLR P2.1
         DJNZ R4, DISP
         INC CNT
         MOV A, CNT
         CJNE A, #100, LOOP
         MOV CNT, #0
         SJMP LOOP
D2:      MOV R6, #8
D21:     MOV R7, #115
D22:     DJNZ R7, D22
         DJNZ R6, D21
         RET
TAB:     DB 0C0H, 0F9H, 0A4H, 0B0H, 099H, 092H, 082H, 0F8H, 080H, 090H
         END
