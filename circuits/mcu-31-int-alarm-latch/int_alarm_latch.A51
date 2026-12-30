; AT89C51 Dual External Interrupt Alarm Latch (INT0=SET ALARM, INT1=CLEAR)
         ORG 0000H
         LJMP MAIN
         ORG 0003H
         LJMP E0_ISR
         ORG 0013H
         LJMP E1_ISR
         ORG 0030H
MAIN:    MOV SP, #60H
         MOV P1, #0FEH
         SETB IT0
         SETB IT1
         SETB EX0
         SETB EX1
         SETB EA
HERE:    SJMP HERE
E0_ISR:  MOV P1, #0FDH
         RETI
E1_ISR:  MOV P1, #0FEH
         RETI
         END
