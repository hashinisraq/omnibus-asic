; UART TX, 9 data bits (multidrop / "9-bit mode"): bit 8 marks an address byte (1) or a
; data byte (0), as in RS-485 multidrop buses, MDB vending machines and 8051 mode 3.
; LSB first, 1 stop bit, 8 ticks per bit: CLKDIV = f_clk / (8 x baud).
; Config: OUT_BASE = SIDE_BASE = TX, OUT_COUNT 1, OUT_SHR 1.
; TX words: [8:0] = {address flag, byte}.
.side_set 1 opt
.wrap_target
    pull  block      side 1 [7]   ; stop bit / idle high
    set   x, 8       side 0 [7]   ; start bit
bitloop:
    out   pins, 1                 ; 9 data bits
    jmp   x--, bitloop      [6]
.wrap
