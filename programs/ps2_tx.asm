; PS/2 host-to-device send (commands to a keyboard or mouse: LEDs, reset, rate).
; Open drain: DATA = SET_BASE = OUT_BASE = IN_BASE, CLK = SET_BASE + 1 (SET_COUNT 2,
; OUT_COUNT 1); pindir 1 pulls a line low. Both lines need pull-ups.
; Sequence: CLK low >= 100 us, DATA low (start bit), release CLK; the device then clocks:
; the engine changes DATA while CLK is low, the device samples on the rising edge.
; 8 data bits LSB first, odd parity from the CRC unit, stop bit (released), then the
; device ACK (DATA low for one clock).
; Tick = 4 us: CLKDIV = f_clk / 250 kHz (30 MHz: 120).
; Config: OUT_SHR 1, CRC_WIDTH 1, CRC_POLY 1, CRC_INIT 0, CRC_SNOOP_IN 0.
; TX word: byte [7:0]. RX word: [0] = DATA at the ACK clock (0 = acknowledged).
    set   pins, 0                 ; a driven line is low
    crc   on
.wrap_target
    pull  block
    mov   osr, ~osr               ; pindir 1 = low, so send the bits inverted
    crc   reset
    set   pindirs, 2   [24]       ; CLK low 100 us
    set   pindirs, 3              ; DATA low: start bit
    set   pindirs, 1              ; release CLK
    set   x, 7
bits:
    wait  0 pin 1                 ; device pulls CLK low
    out   pindirs, 1              ; next data bit
    wait  1 pin 1                 ; device samples on the rising edge
    jmp   x--, bits
    wait  0 pin 1
    mov   pindirs, crc            ; parity: XOR of the inverted bits = ~(odd parity bit)
    wait  1 pin 1
    wait  0 pin 1
    set   pindirs, 0              ; release DATA: stop bit
    wait  1 pin 1
    wait  0 pin 1                 ; ACK clock: the device holds DATA low
    in    pins, 1
    wait  1 pin 1
    wait  1 pin 0                 ; device releases DATA
    in    null, 15
    push  block
.wrap
