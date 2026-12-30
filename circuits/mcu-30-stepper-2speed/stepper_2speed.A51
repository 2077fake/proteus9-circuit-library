; AT89C51 + ULN2003A Stepper Motor (2-Speed)
IDX      EQU 30H
DIRF     EQU 31H
         ORG 0000H
         LJMP MAIN
         ORG 0030H
MAIN:    MOV SP, #60H
         MOV IDX, #00H
         MOV DIRF, #00H
LOOP:    JB P3.2, STEP_GO
         ACALL D15
         JB P3.2, STEP_GO
         MOV A, DIRF
         XRL A, #01H
         MOV DIRF, A
W_UP:    JNB P3.2, W_UP
         ACALL D15
STEP_GO: MOV A, IDX
         MOV DPTR, #SEQ
         MOVC A, @A+DPTR
         MOV P2, A
         CPL A
         ANL A, #0FH
         ORL A, #0F0H
         MOV P1, A
         INC IDX
         ANL IDX, #07H
         MOV A, DIRF
         JZ FAST
         ACALL D_SLOW
         SJMP LOOP
FAST:    ACALL D_FAST
         SJMP LOOP
D15:     MOV R6, #25
DA1:     MOV R7, #220
DA2:     DJNZ R7, DA2
         DJNZ R6, DA1
         RET
D_NORM:  MOV R5, #14
DN1:     MOV R6, #20
DN2:     MOV R7, #160
DN3:     DJNZ R7, DN3
         DJNZ R6, DN2
         DJNZ R5, DN1
         RET
D_FAST:  MOV R5, #8
DF1:     MOV R6, #18
DF2:     MOV R7, #140
DF3:     DJNZ R7, DF3
         DJNZ R6, DF2
         DJNZ R5, DF1
         RET
D_SLOW:  MOV R5, #24
DS1:     MOV R6, #24
DS2:     MOV R7, #180
DS3:     DJNZ R7, DS3
         DJNZ R6, DS2
         DJNZ R5, DS1
         RET
SEQ:     DB 01H, 03H, 02H, 06H, 04H, 0CH, 08H, 09H
         END
