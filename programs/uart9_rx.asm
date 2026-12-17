; UART RX, 9 data bits (multidrop), with the address match done by the engine: data bytes
; reach the host only while this node is addressed (like 8051 mode 3 with SM2, RS-485
; multidrop, MDB). LSB first, 8x oversampling: CLKDIV = f_clk / (8 x baud).
; Config: IN_BASE = JMP_PIN = RX, IN_SHR 1.
; TX word (once, after enable, before the bus traffic): own address with bit 8 set,
; 0x100 | addr.
; RX words: 0x100 | addr when this node is addressed, then its data bytes [7:0]. An address
; byte for another node ends the selection. The stop bit is not checked.
    pull  block
    out   y, 16                   ; 0x100 | own address
    wait  1 pin 0                 ; idle line first
.wrap_target
unsel:                            ; not addressed: data bytes are dropped
    wait  0 pin 0                 ; start bit
    set   x, 8          [10]      ; to the middle of bit 0
u_bit:
    in    pins, 1
    jmp   !x, u_last
    jmp   x--, u_bit    [5]       ; 8 ticks per bit
u_last:
    jmp   pin, address            ; bit 8 still on the line: 1 = address byte
    mov   isr, null               ; data for another node
    wait  1 pin 0                 ; stop bit
.wrap
address:
    in    null, 7                 ; right-align the 9 bits
    mov   x, isr
    jmp   x!=y, drop              ; another node is addressed
    push  block                   ; 0x100 | addr: this node is addressed
    wait  1 pin 0
sel:                              ; addressed: data bytes go to the host
    wait  0 pin 0
    set   x, 8          [10]
s_bit:
    in    pins, 1
    jmp   !x, s_last
    jmp   x--, s_bit    [5]
s_last:
    jmp   pin, address
    in    null, 7
    push  block                   ; data byte
    wait  1 pin 0
    jmp   sel
drop:
    mov   isr, null
    wait  1 pin 0
    jmp   unsel
