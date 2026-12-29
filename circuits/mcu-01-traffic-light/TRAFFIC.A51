;==============================================================================
; 实例 01：十字路口交通灯控制器（AT89C51 + 双向红黄绿 LED + 两位数码管倒计时）
;   P0.0~P0.7 : 7SEG-MPX2-CA 共阳数码管段码（低电平点亮）
;   P2.0~P2.1 : 两位公共端位选（高电平选通：P2.0=十位，P2.1=个位）
;   P1.0~P1.2 : 东西方向 红/黄/绿 LED（低电平点亮）
;   P1.3~P1.5 : 南北方向 红/黄/绿 LED（低电平点亮）
;   P3.2(INT0): 紧急全红切换按键（低电平有效）
; 晶振：11.0592 MHz，Timer0 方式 1 定时 50 ms，20 次 = 1 s
;==============================================================================
        TICK    EQU 30H         ; 50 ms 计数器
        STATE   EQU 31H         ; 0=东西绿 1=东西黄 2=南北绿 3=南北黄
        SEC     EQU 32H         ; 当前阶段剩余秒数
        EMERG   EQU 33H         ; 0=正常 1=紧急全红

        ORG     0000H
        LJMP    MAIN
        ORG     000BH
        LJMP    T0_ISR

        ORG     0100H
MAIN:
        MOV     SP, #60H
        MOV     TICK, #0
        MOV     STATE, #0
        MOV     SEC, #5
        MOV     EMERG, #0
        ACALL   APPLY_LIGHTS

        ; Timer0 方式 1，50 ms @ 11.0592 MHz -> 65536 - 46080 = 4C00H
        MOV     TMOD, #01H
        MOV     TH0, #4CH
        MOV     TL0, #00H
        SETB    ET0
        SETB    EA
        SETB    TR0

LOOP:
        ACALL   CHECK_KEY
        ACALL   SCAN_DISP
        SJMP    LOOP

;------------------------------------------------------------------------------
; 检测紧急全红按键 P3.2（低电平触发，切换正常/全红模式）
;------------------------------------------------------------------------------
CHECK_KEY:
        JB      P3.2, CK_RET
        ACALL   DELAY_2MS
        JB      P3.2, CK_RET
        MOV     A, EMERG
        XRL     A, #01H
        MOV     EMERG, A
        ACALL   APPLY_LIGHTS
CK_WAIT:
        ACALL   SCAN_DISP
        JNB     P3.2, CK_WAIT
CK_RET:
        RET

;------------------------------------------------------------------------------
; 根据 STATE / EMERG 更新 P1 口六只交通灯
;------------------------------------------------------------------------------
APPLY_LIGHTS:
        MOV     A, EMERG
        JZ      AL_NORMAL
        MOV     P1, #0F6H       ; P1.0=0(EW_R), P1.3=0(NS_R) 双红
        RET
AL_NORMAL:
        MOV     A, STATE
        MOV     DPTR, #LIGHT_TAB
        MOVC    A, @A+DPTR
        MOV     P1, A
        RET

;------------------------------------------------------------------------------
; 两位数码管动态扫描显示 SEC（紧急模式下显示 00）
;------------------------------------------------------------------------------
SCAN_DISP:
        MOV     A, EMERG
        JZ      SD_VAL
        CLR     A
        SJMP    SD_SPLIT
SD_VAL:
        MOV     A, SEC
SD_SPLIT:
        MOV     B, #10
        DIV     AB              ; A=十位, B=个位
        MOV     R2, A           ; 暂存十位
        MOV     R3, B           ; 暂存个位

        ; 显示十位（P2.0=1）
        MOV     P2, #00H
        MOV     A, R2
        MOV     DPTR, #SEG_TAB
        MOVC    A, @A+DPTR
        MOV     P0, A
        MOV     P2, #01H
        ACALL   DELAY_2MS

        ; 显示个位（P2.1=1）
        MOV     P2, #00H
        MOV     A, R3
        MOV     DPTR, #SEG_TAB
        MOVC    A, @A+DPTR
        MOV     P0, A
        MOV     P2, #02H
        ACALL   DELAY_2MS
        MOV     P2, #00H
        RET

;------------------------------------------------------------------------------
; Timer0 中断：50 ms 节拍，每 1 秒递减倒计时并推进状态机
;------------------------------------------------------------------------------
T0_ISR:
        PUSH    ACC
        PUSH    PSW
        MOV     TH0, #4CH
        MOV     TL0, #00H
        MOV     A, EMERG
        JNZ     T0_EXIT
        INC     TICK
        MOV     A, TICK
        CJNE    A, #20, T0_EXIT
        MOV     TICK, #0
        DEC     SEC
        MOV     A, SEC
        JNZ     T0_EXIT
        ; 进入下一阶段（0->1->2->3->0）
        INC     STATE
        MOV     A, STATE
        ANL     A, #03H
        MOV     STATE, A
        MOV     DPTR, #TIME_TAB
        MOVC    A, @A+DPTR
        MOV     SEC, A
        ACALL   APPLY_LIGHTS
T0_EXIT:
        POP     PSW
        POP     ACC
        RETI

DELAY_2MS:
        MOV     R6, #4
D2_1:   MOV     R7, #230
D2_2:   DJNZ    R7, D2_2
        DJNZ    R6, D2_1
        RET

; 共阳数码管段码 0~9（低电平亮）
SEG_TAB:
        DB      0C0H, 0F9H, 0A4H, 0B0H, 99H
        DB      92H,  82H,  0F8H, 80H,  90H

; 四阶段灯色：EW绿NS红(0F3H)、EW黄NS红(0F5H)、EW红NS绿(0DEH)、EW红NS黄(0EEH)
LIGHT_TAB:
        DB      0F3H, 0F5H, 0DEH, 0EEH

; 四阶段持续秒数：5s / 2s / 5s / 2s
TIME_TAB:
        DB      5, 2, 5, 2

        END
