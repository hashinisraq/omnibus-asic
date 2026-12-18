; Wiegand receiver (access-control readers): a low pulse on D0 is a 0 bit, on D1 a 1 bit;
; both lines idle high. Every bit is pushed with its timestamp, so the host splits frames at
; the long gap after the last bit and checks the format (26, 34, 37 bits ...) and parity.
; RX word: [15] bit, [14:0] TS[14:0] at the pulse (set TS_DIV for the resolution, e.g.
; 255: 8.5 us per count at 30 MHz, a 15-bit wrap every 280 ms).
; Pins: D0 = IN_BASE = JMP_PIN, D1 = IN_BASE + 1. Tick = 2 us (CLKDIV = f_clk / 500 kHz):
; the poll loop samples every 8 to 10 us, pulses must be >= 20 us (Wiegand: 20-100 us).
; Config: IN_SHR 0, OUT_SHR 1.
    wait  1 pin 0
    wait  1 pin 1                 ; idle lines first
.wrap_target
poll:
    jmp   pin, d0high
    set   x, 0                    ; D0 low: bit 0
    jmp   got
d0high:
    mov   osr, pins
    out   null, 1
    out   x, 1                    ; x = D1
    jmp   x--, poll               ; D1 high: no pulse (x = 1 -> 0)
    set   x, 1                    ; D1 low: bit 1
got:
    in    x, 1
    in    ts, 15
    push  block
    wait  1 pin 0
    wait  1 pin 1                 ; end of the pulse
.wrap
