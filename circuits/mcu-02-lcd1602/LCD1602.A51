;==============================================================================
; 实例 02：LCD1602 字符液晶显示与双页切换（AT89C51 + LM016L）
;   P0.0~P0.7 : LM016L 8 位数据总线 D0~D7（配 10k 排阻上拉）
;   P2.0      : RS（0=指令，1=数据）
;   P2.1      : RW（固定拉低，写模式）
;   P2.2      : E （高脉冲锁存）
;   P3.2      : 翻页按键 K1（低电平触发，切换第 1 页 / 第 2 页）
;==============================================================================
        RS      BIT P2.0
        RW      BIT P2.1
        EN      BIT P2.2
        PG_IDX  EQU 30H

        ORG     0000H
        LJMP    MAIN

        ORG     0100H
MAIN:
        MOV     SP, #60H
        MOV     PG_IDX, #0
        CLR     RW
        CLR     EN
        ACALL   DELAY_20MS
        ACALL   LCD_INIT
        ACALL   SHOW_PAGE

LOOP:
        JB      P3.2, LOOP
        ACALL   DELAY_20MS
        JB      P3.2, LOOP
        MOV     A, PG_IDX
        XRL     A, #01H
        MOV     PG_IDX, A
        ACALL   SHOW_PAGE
WAIT_UP:
        JNB     P3.2, WAIT_UP
        ACALL   DELAY_20MS
        SJMP    LOOP

;------------------------------------------------------------------------------
; HD44780 初始化：8 位总线、2 行、5x7 点阵、开显示无光标、清屏
;------------------------------------------------------------------------------
LCD_INIT:
        MOV     A, #38H
        ACALL   LCD_CMD
        MOV     A, #0CH
        ACALL   LCD_CMD
        MOV     A, #06H
        ACALL   LCD_CMD
        MOV     A, #01H
        ACALL   LCD_CMD
        ACALL   DELAY_20MS
        RET

SHOW_PAGE:
        MOV     A, PG_IDX
        JNZ     SHOW_P2
        MOV     A, #80H
        ACALL   LCD_CMD
        MOV     DPTR, #STR_P1_L1
        ACALL   LCD_STR
        MOV     A, #0C0H
        ACALL   LCD_CMD
        MOV     DPTR, #STR_P1_L2
        ACALL   LCD_STR
        RET
SHOW_P2:
        MOV     A, #80H
        ACALL   LCD_CMD
        MOV     DPTR, #STR_P2_L1
        ACALL   LCD_STR
        MOV     A, #0C0H
        ACALL   LCD_CMD
        MOV     DPTR, #STR_P2_L2
        ACALL   LCD_STR
        RET

LCD_CMD:
        CLR     RS
        CLR     RW
        MOV     P0, A
        SETB    EN
        ACALL   DELAY_1MS
        CLR     EN
        ACALL   DELAY_1MS
        RET

LCD_DATA:
        SETB    RS
        CLR     RW
        MOV     P0, A
        SETB    EN
        ACALL   DELAY_1MS
        CLR     EN
        ACALL   DELAY_1MS
        RET

LCD_STR:
        CLR     A
        MOVC    A, @A+DPTR
        JZ      STR_END
        ACALL   LCD_DATA
        INC     DPTR
        SJMP    LCD_STR
STR_END:
        RET

DELAY_1MS:
        MOV     R7, #230
D1_L:   DJNZ    R7, D1_L
        RET

DELAY_20MS:
        MOV     R6, #40
D20_1:  MOV     R7, #230
D20_2:  DJNZ    R7, D20_2
        DJNZ    R6, D20_1
        RET

STR_P1_L1: DB   'ATELIER 51 LAB  ', 0
STR_P1_L2: DB   'AT89C51 LCD1602 ', 0
STR_P2_L1: DB   'PROTEUS 9.1 SIM ', 0
STR_P2_L2: DB   'PAGE 2: READY!  ', 0

        END
