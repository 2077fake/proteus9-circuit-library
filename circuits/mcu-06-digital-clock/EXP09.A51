;=============================================================
; 实验九  多功能数字时钟
; 功能：① 六位数码管显示 时.分.秒，第 2、4 位带小数点，
;          第 4 位的小数点每秒钟闪烁一次
;       ② 四个按键——选择、加、减、确认，用来设定起始时间：
;          选择键每按一次，被修改的两位依次右移并闪烁；
;          加减键修改数值，确认键结束修改
;       ③ 计时用 Timer0 方式 1 定时中断完成
; 接法：P0.0~P0.7 接 7SEG-MPX6-CA 的段 A~H（共阳极，低电平点亮）
;       P2.0~P2.5 接六位的公共端 1~6（高电平选中该位）
;       P3.2 选择，P3.3 加，P3.4 减，P3.5 确认（按下接地，低有效）
; 参数：晶振 11.0592MHz，12T 方式；定时 50ms，20 次为 1s
;=============================================================
        ORG     0000H
        LJMP    MAIN
        ORG     000BH
        LJMP    T0ISR               ; Timer0 中断入口
        ORG     0030H

BLINK   BIT     20H.0               ; 每 0.5s 翻转一次，供小数点与调整位闪烁

H1      EQU     30H                 ; 时十位
H0      EQU     31H                 ; 时个位
M1      EQU     32H                 ; 分十位
M0      EQU     33H                 ; 分个位
S1      EQU     34H                 ; 秒十位
S0      EQU     35H                 ; 秒个位
TICK    EQU     36H                 ; 50ms 计数（0~19）
EDIT    EQU     37H                 ; 0 走时，1 调时，2 调分，3 调秒
KCAND   EQU     38H                 ; 本次按键采样
KLAST   EQU     39H                 ; 已确认的按键状态
KCNT    EQU     3AH                 ; 采样稳定计数

;------- 主程序 ----------------------------------------------
MAIN:   MOV     SP, #5FH            ; 堆栈放在 60H 以上
        MOV     TMOD, #01H          ; Timer0 方式 1：16 位定时
        MOV     TH0, #4CH           ; 65536-46080=19456 → 50.00ms
        MOV     TL0, #00H
        MOV     TICK, #0
        MOV     EDIT, #0
        MOV     KLAST, #0
        MOV     KCNT, #0
        CLR     BLINK
        MOV     H1, #1              ; 上电显示 12.00.00
        MOV     H0, #2
        MOV     M1, #0
        MOV     M0, #0
        MOV     S1, #0
        MOV     S0, #0
        SETB    ET0                 ; 允许 Timer0 中断
        SETB    EA
        SETB    TR0                 ; 启动定时器

LOOP:   LCALL   SCAN                ; 扫描一遍六位数码管
        LCALL   KEYS                ; 读一次按键
        SJMP    LOOP
;------- Timer0 中断：50ms 一次 -------------------------------
T0ISR:  PUSH    ACC
        MOV     TH0, #4CH           ; 重装初值
        MOV     TL0, #00H
        INC     TICK
        MOV     A, TICK
        CJNE    A, #10, T_NB
        CPL     BLINK               ; 0.5s 到，闪烁标志翻转
T_NB:   CJNE    A, #20, T_DONE
        MOV     TICK, #0
        MOV     A, EDIT
        JNZ     T_DONE              ; 调整时间时暂停走时
        LCALL   TICK1               ; 1s 到，时间加 1
T_DONE: POP     ACC
        RETI
;------- 时间加 1s，逢 10 进 1、逢 6 进 1、逢 24 归零 --------
TICK1:  INC     S0
        MOV     A, S0
        CJNE    A, #10, T_RET
        MOV     S0, #0
        INC     S1
        MOV     A, S1
        CJNE    A, #6, T_RET
        MOV     S1, #0
        INC     M0
        MOV     A, M0
        CJNE    A, #10, T_RET
        MOV     M0, #0
        INC     M1
        MOV     A, M1
        CJNE    A, #6, T_RET
        MOV     M1, #0
        INC     H0
        MOV     A, H0
        CJNE    A, #10, T_HOUR
        MOV     H0, #0
        INC     H1
T_HOUR: MOV     A, H1
        CJNE    A, #2, T_H3
        MOV     A, H0
        CJNE    A, #4, T_RET
        SJMP    T_CLEAR
T_H3:   MOV     A, H1
        CJNE    A, #3, T_RET
T_CLEAR: MOV    H1, #0
        MOV     H0, #0
T_RET:  RET
;------- 扫描六位数码管 --------------------------------------
SCAN:   MOV     DPTR, #SEGTAB
        MOV     R0, #30H            ; R0 指向显示缓冲区
        MOV     R1, #01H            ; R1 为位选码，先选第 1 位
        MOV     R2, #0              ; R2 为当前位号 0~5
SC_FRAME:
        MOV     A, @R0
        MOVC    A, @A+DPTR          ; 查表得段码
        MOV     R3, A
        CJNE    R2, #1, SC_DOT4
        ANL     A, #7FH             ; 第 2 位小数点常亮
        MOV     R3, A
        SJMP    SC_EDIT
SC_DOT4:CJNE    R2, #3, SC_EDIT
        JNB     BLINK, SC_EDIT
        ANL     A, #7FH             ; 第 4 位小数点按 1s 周期闪烁
        MOV     R3, A
SC_EDIT:MOV     A, EDIT
        JZ      SC_SHOW
        DEC     A
        RL      A                   ; 选中两位的起始位号 0/2/4
        MOV     R4, A
        MOV     A, R2
        CLR     C
        SUBB    A, R4
        JZ      SC_MAYBE
        DEC     A
        JNZ     SC_SHOW
SC_MAYBE:
        JB      BLINK, SC_SHOW
        MOV     R3, #0FFH           ; 闪烁暗相：两位整位熄灭
SC_SHOW:
        MOV     P0, R3              ; 段码
        MOV     P2, R1              ; 位选
        LCALL   DLY1
        MOV     P0, #0FFH           ; 消隐
        MOV     P2, #00H
        INC     R0
        MOV     A, R1
        RL      A
        MOV     R1, A
        INC     R2
        CJNE    R2, #6, SC_FRAME
        RET
;------- 延时约 1ms ------------------------------------------
DLY1:   MOV     R7, #2
D1:     MOV     R6, #230
D2:     DJNZ    R6, D2
        DJNZ    R7, D1
        RET
;------- 按键扫描：三次采样一致才认这次变化 ------------------
KEYS:   MOV     A, P3
        CPL     A
        ANL     A, #3CH             ; P3.2~P3.5，按下为 1
        XRL     A, KCAND
        JZ      KE_SAME
        MOV     A, P3
        CPL     A
        ANL     A, #3CH
        MOV     KCAND, A
        MOV     KCNT, #0
        RET
KE_SAME:
        INC     KCNT
        MOV     A, KCNT
        CJNE    A, #3, KE_RET
        MOV     KCNT, #0
        MOV     A, KCAND
        XRL     A, KLAST
        JZ      KE_RET              ; 状态没变
        MOV     A, KLAST
        CPL     A
        ANL     A, KCAND            ; 只取新按下的键
        MOV     KLAST, KCAND
        JZ      KE_RET
        JNB     ACC.2, KE_PLUS
        LCALL   KEY_SEL
        RET
KE_PLUS:
        JNB     ACC.3, KE_MINUS
        LCALL   KEY_PLUS
        RET
KE_MINUS:
        JNB     ACC.4, KE_CONF
        LCALL   KEY_MINUS
        RET
KE_CONF:
        MOV     EDIT, #0            ; 确认键结束修改
KE_RET: RET
;------- 选择键：调时→调分→调秒→调时 ------------------------
KEY_SEL:
        INC     EDIT
        MOV     A, EDIT
        CJNE    A, #4, KS_RET
        MOV     EDIT, #1
KS_RET: RET
;------- 加键 ------------------------------------------------
KEY_PLUS:
        MOV     A, EDIT
        JZ      KP_RET
        CJNE    A, #1, KP_MIN
        LCALL   INC_H
        RET
KP_MIN: CJNE    A, #2, KP_SEC
        MOV     R0, #33H            ; 分个位
        MOV     R1, #32H            ; 分十位
        LCALL   INC_PAIR
        RET
KP_SEC: MOV     R0, #35H            ; 秒个位
        MOV     R1, #34H            ; 秒十位
        LCALL   INC_PAIR
KP_RET: RET
;------- 减键 ------------------------------------------------
KEY_MINUS:
        MOV     A, EDIT
        JZ      KM_RET
        CJNE    A, #1, KM_MIN
        LCALL   DEC_H
        RET
KM_MIN: CJNE    A, #2, KM_SEC
        MOV     R0, #33H
        MOV     R1, #32H
        LCALL   DEC_PAIR
        RET
KM_SEC: MOV     R0, #35H
        MOV     R1, #34H
        LCALL   DEC_PAIR
KM_RET: RET
;------- 时加 1，24 归零 ------------------------------------
INC_H:  INC     H0
        MOV     A, H0
        CJNE    A, #10, IH_CHK
        MOV     H0, #0
        INC     H1
IH_CHK: MOV     A, H1
        CJNE    A, #2, IH_H3
        MOV     A, H0
        CJNE    A, #4, IH_RET
        SJMP    IH_CLEAR
IH_H3:  MOV     A, H1
        CJNE    A, #3, IH_RET
IH_CLEAR:
        MOV     H1, #0
        MOV     H0, #0
IH_RET: RET
;------- 时减 1，00 回绕到 23 --------------------------------
DEC_H:  MOV     A, H0
        JNZ     DH_ONE
        MOV     A, H1
        JNZ     DH_UP
        MOV     H1, #2
        MOV     H0, #3              ; 00 的前一秒是 23
        RET
DH_UP:  DEC     H1
        MOV     H0, #9
        RET
DH_ONE: DEC     H0
        RET
;------- 分、秒加 1，59 归零（R0 个位，R1 十位）--------------
INC_PAIR:
        INC     @R0
        MOV     A, @R0
        CJNE    A, #10, IP_RET
        MOV     @R0, #0
        INC     @R1
        MOV     A, @R1
        CJNE    A, #6, IP_RET
        MOV     @R1, #0
IP_RET: RET
;------- 分、秒减 1，00 回绕到 59 ----------------------------
DEC_PAIR:
        MOV     A, @R0
        JNZ     DP_ONE
        MOV     A, @R1
        JNZ     DP_UP
        MOV     @R1, #5
        MOV     @R0, #9
        RET
DP_UP:  DEC     @R1
        MOV     @R0, #9
        RET
DP_ONE: DEC     @R0
        RET
;------- 共阳极段码表 0~9 -----------------------------------
SEGTAB: DB      0C0H,0F9H,0A4H,0B0H,99H,92H,82H,0F8H,80H,90H
        END
