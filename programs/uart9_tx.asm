; UART TX, 9 data bits + 1 stop (9N1), LSB first, 8 ticks per bit. Bit 8 is the
; multiprocessor / RS-485 address flag (1 = address byte, 0 = data byte).
; TX word: [8:0] = the 9 bits. Config as uart_tx.asm: CLKDIV = f_clk / (8 * baud),
; OUT_BASE = SIDE_BASE = TX pin, OUT_COUNT = 1, OUT_SHR = 1.
.side_set 1 opt
.wrap_target
    pull  block      side 1 [7]   ; stop bit / idle high, fetch next word
    set   x, 8       side 0 [7]   ; start bit, 8 ticks
bitloop:
    out   pins, 1                 ; data bit
    jmp   x--, bitloop      [6]   ; 1 + 7 = 8 ticks per bit
.wrap
