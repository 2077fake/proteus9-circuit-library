;=============================================================
; 实验八  串行口通讯
; 功能：单片机与上位机（串口调试终端）双向通讯：
;       ① 上电后主动发送欢迎信息；
;       ② 收到任意字符后原样回送（回显）；
;       ③ 收到 '1' 点亮 P1.0 的 LED，收到 '0' 熄灭，收到 '?' 返回命令表
; 参数：9600 bit/s，8 位数据，无校验，1 位停止位，晶振 11.0592MHz，12T
; 接线：P3.0(RXD)、P3.1(TXD) 经电平转换与上位机相连；P1.0 接 LED（低电平点亮）
;=============================================================
        ORG     0000H
        LJMP    MAIN                ; 复位后转入主程序
        ORG     0030H
MAIN:   MOV     SP, #5FH            ; 堆栈放在 60H 以上
        MOV     TMOD, #20H          ; 定时器 1 方式 2：8 位自动重装，作波特率发生器
        MOV     TH1, #0FDH          ; 256-11059200/(12*32*9600)=253=FDH
        MOV     TL1, #0FDH
        MOV     SCON, #50H          ; 串口方式 1（8 位 UART），REN=1 允许接收
        MOV     PCON, #00H          ; SMOD=0，波特率不倍增
        SETB    TR1                 ; 启动定时器 1
        SETB    TI                  ; 置位 TI，使第一个字节可以直接发送
        SETB    P1.0                ; LED 先熄灭（低电平点亮）
        MOV     DPTR, #BANNER       ; 上电先向上位机发送欢迎信息
        LCALL   SEND_STR
LOOP:   JNB     RI, LOOP            ; 等待上位机送来一个字节
        CLR     RI
        MOV     A, SBUF             ; 取出接收到的数据
        CJNE    A, #'?', CHK_ON
        MOV     DPTR, #HELP         ; '?'：返回命令表
        LCALL   SEND_STR
        SJMP    LOOP
CHK_ON: CJNE    A, #'1', CHK_OFF
        CLR     P1.0                ; '1'：点亮 LED
        MOV     DPTR, #ON
        LCALL   SEND_STR
        SJMP    LOOP
CHK_OFF:CJNE    A, #'0', CHK_CR
        SETB    P1.0                ; '0'：熄灭 LED
        MOV     DPTR, #OFF
        LCALL   SEND_STR
        SJMP    LOOP
CHK_CR: CJNE    A, #0DH, ECHO       ; 回车：补发换行，便于终端换行显示
        MOV     A, #0DH
        LCALL   PUTBYTE
        MOV     A, #0AH
        LCALL   PUTBYTE
        SJMP    LOOP
ECHO:   LCALL   PUTBYTE             ; 其余字符原样回送
        SJMP    LOOP
;------- 发送一个字节：先等上一个字节发送完毕 -----------------
PUTBYTE:JNB     TI, $               ; TI=1 表示发送缓冲器已空
        CLR     TI
        MOV     SBUF, A
        RET
;------- 发送以 00H 结尾的字符串 ------------------------------
SEND_STR:MOV    A, #0
        MOVC    A, @A+DPTR
        JZ      DONE
        LCALL   PUTBYTE
        INC     DPTR
        SJMP    SEND_STR
DONE:   RET
;------- 提示信息（ASCII 字符） ------------------------------
BANNER: DB      'AT89C51 UART READY', 0DH, 0AH
        DB      '9600 8N1  ?=HELP', 0DH, 0AH, 0
HELP:   DB      'CMD: 1=LED ON 0=LED OFF ?=HELP', 0DH, 0AH, 0
ON:     DB      'LED ON', 0DH, 0AH, 0
OFF:    DB      'LED OFF', 0DH, 0AH, 0
        END
