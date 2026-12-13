; SBUS TX (RC receivers, flight controllers): 100 kbit/s, 8E2, inverted line (idle low).
; 25-byte frames (0x0F, 22 bytes of 16 x 11-bit channels, flags, 0x00), built by the host.
; The host sends each byte inverted (~b & 0xFF), so OUT drives the inverted data bits. The
; inverted parity bit comes from the CRC unit in 1-bit mode: an even number of inverted
; bits leaves the XOR equal to the even parity of b, and CRC_INIT = 1 inverts it.
; Config: CLKDIV = f_clk / (8 * 100 kHz) (30 MHz: 37.5), OUT_BASE = SIDE_BASE = TX,
; OUT_COUNT 1, OUT_SHR 1, CRC_WIDTH 1, CRC_POLY 1, CRC_INIT 1, CRC_SNOOP_IN 0.
.side_set 1 opt
    crc   on
.wrap_target
    pull  block      side 0 [7]   ; second stop bit / idle low, fetch next byte
    crc   reset      side 1       ; start bit (high) begins
    set   x, 7              [6]   ; start bit: 8 ticks in total
bitloop:
    out   pins, 1
    jmp   x--, bitloop      [6]
    mov   pins, crc         [7]   ; inverted even parity bit
    set   y, 0       side 0 [7]   ; first stop bit (low)
.wrap
