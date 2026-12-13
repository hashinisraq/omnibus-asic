; Quad-SPI flash read, Fast Read Quad Output (0x6B): command and 24-bit address on IO0,
; 8 dummy clocks, then data on IO0..IO3, high nibble first (needs QE = 1 in the flash).
; SPI mode 0: IO0 changes while SCK is low, the flash samples on the rising edge; the flash
; drives data after the falling edge and the engine samples on the rising edge.
; SCK = tick rate / 4. The 2-clock input synchronizer must fit in the low phase:
; CLKDIV >= 2 (30 MHz, CLKDIV 2: 3.75 MHz).
; TX words (OUT_SHR 0, AUTOPULL 1, PULL_THRESH 16): nibble count - 1 (a multiple of 4,
;   minus 1), then [command, address 23:16], [address 15:0].
; RX words (IN_SHR 0, AUTOPUSH 1, PUSH_THRESH 16): 2 data bytes each, first byte in [15:8].
; Config: SIDE_BASE = SCK, SET_BASE = CS# (SET_COUNT 1), OUT_BASE = IN_BASE = IO0 (uio,
;   OUT_COUNT 1; IO1..IO3 on the next three uio pins, inputs).
.side_set 1 opt
    set   pins, 1                  ; CS# idle high
.wrap_target
    pull  block        side 0
    out   y, 16                    ; nibble count - 1
    set   x, 31                    ; 8 command + 24 address bits
    mov   pindirs, ~null           ; drive IO0
    set   pins, 0                  ; CS# low
cmd:
    out   pins, 1      side 0 [1]  ; IO0 while SCK low
    jmp   x--, cmd     side 1 [1]  ; rising edge: the flash samples
    mov   pindirs, null side 0     ; release IO0
    set   x, 7
dummy:
    nop                side 0 [1]
    jmp   x--, dummy   side 1 [1]
quad:
    nop                side 0 [1]  ; the flash drives the next nibble
    in    pins, 4      side 1 [1]  ; rising edge: sample IO3..IO0
    jmp   y--, quad
    set   pins, 1      side 0      ; CS# high
.wrap
