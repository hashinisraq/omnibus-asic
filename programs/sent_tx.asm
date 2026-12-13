; SENT transmitter (SAE J2716, automotive sensors), single wire, pulse-width nibbles.
; Tick = 3 us: CLKDIV = f_clk / 333.3 kHz (30 MHz: 90). Every pulse starts with 5 ticks
; low; sync pulse 56 ticks, nibble pulse 12 + value ticks (value 0..15). Frame = sync,
; status nibble, 6 data nibbles, CRC nibble (no pause pulse); frames back to back.
; TX words (AUTOPULL, PULL_THRESH 16, OUT_SHR 0): 4 nibbles per word, MSB first, two words
;   per frame: status, d1..d6, CRC (CRC-4 x^4+x^3+x^2+1, seed 5, computed by the host).
; The host keeps the TX FIFO fed (4 words = 2 frames of buffer).
; Config: SET_BASE = SENT pin (SET_COUNT 1).
    set   pins, 1                 ; idle high before the first frame
.wrap_target
    set   pins, 0           [4]   ; sync: low 5 ticks
    set   pins, 1           [31]  ; high 51 ticks
    set   y, 7              [18]
nib:
    set   pins, 0           [4]   ; low 5 ticks
    set   pins, 1           [3]
    out   x, 4                    ; nibble value
hi:
    jmp   x--, hi                 ; value + 1 ticks
    jmp   y--, nib                ; high = 4 + 1 + value + 1 + 1 = 7 + value ticks
.wrap
