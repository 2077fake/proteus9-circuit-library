; mcu-38-24c02-i2c-eeprom: AT89C51 + 24C02C I2C EEPROM + 7-Seg + OK LED
SCL      BIT P2.4
SDA      BIT P2.5
OK_LED   BIT P2.6
CNT      EQU 30H
READBACK EQU 31H

         ORG 0000H
         LJMP MAIN
         ORG 0030H
MAIN:    MOV SP, #60H
         SETB SCL
         SETB SDA
         SETB OK_LED
         MOV CNT, #00H

LOOP:    ; Write CNT to address 0x05 in 24C02C
         ACALL I2C_START
         MOV A, #0A0H
         ACALL I2C_TX
         MOV A, #05H
         ACALL I2C_TX
         MOV A, CNT
         ACALL I2C_TX
         ACALL I2C_STOP
         ACALL D10MS

         ; Random read from address 0x05
         ACALL I2C_START
         MOV A, #0A0H
         ACALL I2C_TX
         MOV A, #05H
         ACALL I2C_TX
         ACALL I2C_START
         MOV A, #0A1H
         ACALL I2C_TX
         ACALL I2C_RX_NACK
         MOV READBACK, A
         ACALL I2C_STOP

         ; Verify readback == CNT -> light green LED (active low)
         MOV A, READBACK
         CJNE A, CNT, BAD
         CLR OK_LED
         SJMP SHOW
BAD:     SETB OK_LED
SHOW:    MOV A, READBACK
         ANL A, #0FH
         MOV DPTR, #SEG_TAB
         MOVC A, @A+DPTR
         MOV P0, A

         MOV R4, #35
WAIT_E:  ACALL D10MS
         DJNZ R4, WAIT_E

         INC CNT
         MOV A, CNT
         CJNE A, #10, LOOP
         MOV CNT, #00H
         SJMP LOOP

I2C_DLY: NOP
         NOP
         NOP
         NOP
         RET

I2C_START:
         SETB SDA
         SETB SCL
         ACALL I2C_DLY
         CLR SDA
         ACALL I2C_DLY
         CLR SCL
         RET

I2C_STOP:
         CLR SDA
         SETB SCL
         ACALL I2C_DLY
         SETB SDA
         ACALL I2C_DLY
         RET

I2C_TX:  MOV R7, #8
TX1:     RLC A
         MOV SDA, C
         ACALL I2C_DLY
         SETB SCL
         ACALL I2C_DLY
         CLR SCL
         DJNZ R7, TX1
         SETB SDA
         ACALL I2C_DLY
         SETB SCL
         ACALL I2C_DLY
         CLR SCL
         RET

I2C_RX_NACK:
         SETB SDA
         MOV R7, #8
         CLR A
RX1:     SETB SCL
         ACALL I2C_DLY
         MOV C, SDA
         RLC A
         CLR SCL
         ACALL I2C_DLY
         DJNZ R7, RX1
         SETB SDA
         ACALL I2C_DLY
         SETB SCL
         ACALL I2C_DLY
         CLR SCL
         RET

D10MS:   MOV R5, #18
D10_1:   MOV R6, #240
D10_2:   DJNZ R6, D10_2
         DJNZ R5, D10_1
         RET

SEG_TAB: DB 0C0H, 0F9H, 0A4H, 0B0H, 099H, 092H, 082H, 0F8H, 080H, 090H
         END
