;==============================================================================
; 实例 04：四相八拍步进电机驱动（AT89C51 + ULN2003A + MOTOR-STEPPER）
;   P2.0~P2.3 : 经 ULN2003A 驱动步进电机四相绕组（A1/B1/A2/B2，高电平励磁）
;   P1.0~P1.3 : 四相励磁状态指示 LED（低电平点亮）
;   P3.2      : 正反转切换按键 K1（低电平有效）
;==============================================================================
        STEP_IX EQU 30H         ; 当前拍序 0~7
        DIR     EQU 31H         ; 0=顺时针 1=逆时针

        ORG     0000H
        LJMP    MAIN

        ORG     0100H
MAIN:
        MOV     SP, #60H
        MOV     STEP_IX, #0
        MOV     DIR, #0

LOOP:
        ; 检测正反转按键 P3.2
        JB      P3.2, DO_STEP
        ACALL   DELAY_20MS
        JB      P3.2, DO_STEP
        MOV     A, DIR
        XRL     A, #01H
        MOV     DIR, A
WAIT_REL:
        JNB     P3.2, WAIT_REL
        ACALL   DELAY_20MS

DO_STEP:
        MOV     A, STEP_IX
        MOV     DPTR, #STEP_TAB
        MOVC    A, @A+DPTR
        MOV     P2, A           ; 高电平驱动 ULN2003A
        CPL     A               ; 取反点亮 P1 口低有效相序 LED
        ORL     A, #0F0H
        MOV     P1, A

        ACALL   DELAY_150MS

        MOV     A, DIR
        JNZ     REV_STEP
        INC     STEP_IX
        SJMP    WRAP_IX
REV_STEP:
        DEC     STEP_IX
WRAP_IX:
        ANL     STEP_IX, #07H
        SJMP    LOOP

DELAY_20MS:
        MOV     R6, #40
D20_1:  MOV     R7, #230
D20_2:  DJNZ    R7, D20_2
        DJNZ    R6, D20_1
        RET

DELAY_150MS:
        MOV     R3, #3
D150_0: MOV     R6, #100
D150_1: MOV     R7, #230
D150_2: DJNZ    R7, D150_2
        DJNZ    R6, D150_1
        DJNZ    R3, D150_0
        RET

; 四相八拍励磁表：A -> AB -> B -> BC -> C -> CD -> D -> DA
STEP_TAB:
        DB      01H, 03H, 02H, 06H, 04H, 0CH, 08H, 09H

        END
