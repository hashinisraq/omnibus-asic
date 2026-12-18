; Biphase-mark code (BMC) transmitter: the channel code of S/PDIF and AES3, also used by
; USB Power Delivery. Every bit cell starts with a transition; a 1 has a second transition
; in the middle of the cell. Half cell = 8 ticks (cell = 16 ticks).
; Pins: TX = OUT_BASE = IN_BASE (OUT_COUNT 1): `mov pins, ~pins` toggles the line by reading
; it back through the input synchronizer, so CLKDIV >= 1 with 8-tick halves is fine.
; Config: OUT_SHR 1 (LSB first), AUTOPULL 1, PULL_THRESH 16. TX words: 16 bits each, sent
; back to back while the FIFO has data; the line holds its level when the FIFO is empty.
.wrap_target
top:
    out   x, 1                    ; next bit (autopull)
    mov   pins, ~pins  [6]        ; cell boundary transition
    jmp   !x, zero
    mov   pins, ~pins  [6]        ; 1: mid-cell transition
.wrap
zero:
    nop                [5]        ; 0: no mid-cell transition
    jmp   top
