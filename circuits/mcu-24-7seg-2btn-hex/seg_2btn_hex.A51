; AT89C51 2-Button Hex Adjuster (K1=+1, K2=-1 on 7-Seg 0..F)
CNT      EQU 30H
         ORG 0000H
         LJMP MAIN
         ORG 0030H
MAIN:    MOV SP, #60H
         MOV CNT, #05H
         ACALL SHOW
LOOP:    JB P3.2, CHK2
         ACALL D15
         JB P3.2, CHK2
         INC CNT
         ANL CNT, #0FH
         ACALL SHOW
W1:      JNB P3.2, W1
         ACALL D15
CHK2:    JB P3.3, LOOP
         ACALL D15
         JB P3.3, LOOP
         DEC CNT
         ANL CNT, #0FH
         ACALL SHOW
W2:      JNB P3.3, W2
         ACALL D15
         SJMP LOOP
SHOW:    MOV A, CNT
         MOV DPTR, #TAB
         MOVC A, @A+DPTR
         MOV P0, A
         RET
D15:     MOV R6, #28
D1:      MOV R7, #220
D2:      DJNZ R7, D2
         DJNZ R6, D1
         RET
TAB:     DB 0C0H, 0F9H, 0A4H, 0B0H, 099H, 092H, 082H, 0F8H
         DB 080H, 090H, 088H, 083H, 0C6H, 0A1H, 086H, 08EH
         END
