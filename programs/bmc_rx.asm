; Biphase-mark code (BMC) receiver for bmc_tx.asm (cell = 16 ticks at the receiver).
; Every cell starts with a transition; the receiver waits for it, then samples the line
; 10 ticks later (about 2/3 of the cell): unchanged = 0, changed back = 1. Tolerates a
; cell of 14 to 18 ticks (+-12 %).
; Pins: RX = IN_BASE = JMP_PIN. Config: IN_SHR 1 (LSB first), AUTOPUSH 1, PUSH_THRESH 16.
; RX words: 16 decoded bits, first bit in bit 0. The first transition after an idle line is
; taken as a cell boundary, so start the stream from an idle line.
    set   y, 1
.wrap_target
top:
    jmp   pin, hi
    wait  1 pin 0      [9]        ; boundary (rising): to about 2/3 of the cell
    jmp   pin, zero               ; still high: 0
one:
    in    y, 1
    jmp   top
hi:
    wait  0 pin 0      [9]        ; boundary (falling)
    jmp   pin, one                ; high again: 1
zero:
    in    null, 1
.wrap
