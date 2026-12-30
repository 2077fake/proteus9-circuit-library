; AT89C51 Single-Button Start/Stop 0..9 Counter
CNT      EQU 30H
RUNF     EQU 31H
         ORG 0000H
         LJMP MAIN
         ORG 0030H
MAIN:    MOV SP, #60H
         MOV CNT, #00H
         MOV RUNF, #01H
         ACALL SHOW
LOOP:    MOV R5, #20
POLL:    ACALL D10
         JB P3.2, P_NEXT
         ACALL D10
         JB P3.2, P_NEXT
         MOV A, RUNF
         XRL A, #01H
         MOV RUNF, A
W_UP:    JNB P3.2, W_UP
         ACALL D10
P_NEXT:  DJNZ R5, POLL
         MOV A, RUNF
         JZ LOOP
         INC CNT
         MOV A, CNT
         CJNE A, #10, OK
         MOV CNT, #00H
OK:      ACALL SHOW
         SJMP LOOP
SHOW:    MOV A, CNT
         MOV DPTR, #TAB
         MOVC A, @A+DPTR
         MOV P0, A
         RET
D10:     MOV R6, #20
D1:      MOV R7, #220
D2:      DJNZ R7, D2
         DJNZ R6, D1
         RET
TAB:     DB 0C0H, 0F9H, 0A4H, 0B0H, 099H, 092H, 082H, 0F8H, 080H, 090H
         END
