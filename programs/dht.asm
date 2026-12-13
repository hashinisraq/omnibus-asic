; DHT11 / DHT22 (AM2302) temperature and humidity sensor, single open-drain wire with a
; pull-up. The engine drives the start pulse, then reads 40 bits: each bit is ~50 us low
; followed by a high pulse of 26-28 us (0) or 70 us (1); the bit is the line level 40 us
; after the rising edge. Tick = 2 us: CLKDIV = f_clk / 500 kHz (30 MHz: 60).
; TX word (OUT_SHR 1): [5:0] = bits - 1 (39), [15:6] = start-low length / 32 ticks - 1
;   (DHT22 >= 1 ms: 15; DHT11 >= 18 ms: 281).
; RX: 5 bytes, MSB first (AUTOPUSH, PUSH_THRESH 8): humidity H, L, temperature H, L,
;   checksum (sum of the first four, mod 256), checked by the host.
; Config: SET_BASE = IN_BASE = data pin (uio, SET_COUNT 1), OUT_SHR 1, IN_SHR 0.
    set   pins, 0                 ; value 0 whenever the pin is driven
.wrap_target
    pull  block
    out   y, 6                    ; bit count - 1
    out   x, 10                   ; start length
    set   pindirs, 1              ; drive the line low
start:
    jmp   x--, start        [31]  ; (x + 1) x 32 ticks
    set   pindirs, 0              ; release; the sensor answers after 20-40 us
    wait  0 pin 0                 ; response low (80 us)
    wait  1 pin 0                 ; response high (80 us)
    wait  0 pin 0                 ; first bit starts
bitloop:
    wait  1 pin 0                 ; high part of the bit
    jmp   sample            [19]  ; 20 ticks
sample:
    in    pins, 1                 ; high after 40 us: 1, low again: 0
    wait  0 pin 0                 ; next bit (or the 50 us end pulse)
    jmp   y--, bitloop
.wrap
