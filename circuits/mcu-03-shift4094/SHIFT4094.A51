;==============================================================================
; 实例 03：CD4094 三线串入并出锁存扩展 8 路多色 LED（AT89C51 + CD4094）
;   P2.0 : D   （串行数据输入，高位先行）
;   P2.1 : CLK （移位寄存器时钟，上升沿移位）
;   P2.2 : STB （锁存选通端，高脉冲将移位寄存器内容锁存至 Q0~Q7）
;   CD4094 OE 接高电平，Q0~Q7 经 330 Ohm 电阻驱动 8 只多色 LED（高电平点亮）
;==============================================================================
        SER_D   BIT P2.0
        SHCP    BIT P2.1
        STCP    BIT P2.2

        ORG     0000H
        LJMP    MAIN

        ORG     0100H
MAIN:
        MOV     SP, #60H
        CLR     SER_D
        CLR     SHCP
        CLR     STCP

NEXT_CYCLE:
        MOV     DPTR, #PATTERNS
        MOV     R5, #PAT_LEN
PAT_LOOP:
        CLR     A
        MOVC    A, @A+DPTR
        ACALL   SHIFT_4094
        ACALL   DELAY_200MS
        INC     DPTR
        DJNZ    R5, PAT_LOOP
        SJMP    NEXT_CYCLE

;------------------------------------------------------------------------------
; 将累加器 A 的 8 位串行移入 CD4094 并锁存输出（MSB 先出 -> bit7 到 Q7）
;------------------------------------------------------------------------------
SHIFT_4094:
        MOV     R4, #8
S4094_B:
        RLC     A
        MOV     SER_D, C
        CLR     SHCP
        NOP
        SETB    SHCP
        NOP
        CLR     SHCP
        DJNZ    R4, S4094_B
        SETB    STCP
        NOP
        NOP
        CLR     STCP
        RET

DELAY_200MS:
        MOV     R3, #4
D200_0: MOV     R6, #100
D200_1: MOV     R7, #230
D200_2: DJNZ    R7, D200_2
        DJNZ    R6, D200_1
        DJNZ    R3, D200_0
        RET

; 花样序列：交替闪烁 -> 双向对撞 -> 单灯流水
PATTERNS:
        DB      0AAH, 55H, 0F0H, 0FH
        DB      81H, 42H, 24H, 18H, 24H, 42H, 81H
        DB      01H, 02H, 04H, 08H, 10H, 20H, 40H, 80H
PAT_LEN EQU     $ - PATTERNS

        END
