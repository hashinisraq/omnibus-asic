; GPIO expander over shift registers: 74HC595 (serial in, parallel out) and 74HC165
; (parallel in, serial out) chains on one shared clock. Each byte shifts 8 output bits out
; and 8 input bits in at the same time.
; TX word: [15:8] byte for the 595 chain (MSB first), [0] 1 = last byte of a group:
; latch the 595 outputs after it. The 165 chain loads its inputs at the start of a group.
; RX word: [7:0] byte from the 165 chain (QH first = D7 of the last chip).
; Pins: SCK = SIDE_BASE (shift clock of both chips), DS (595 data) = OUT_BASE (OUT_COUNT 1),
; QH (165 output) = IN_BASE, PL (165 load, active low) = SET_BASE, RCLK (595 latch) =
; SET_BASE + 1 (SET_COUNT 2). Config: OUT_SHR 0, IN_SHR 0. SCK = tick / 5.
.side_set 1 opt
    set   pins, 1                 ; PL high, RCLK low
.wrap_target
    pull  block        side 0
    set   pins, 0      [1]        ; PL low: the 165 chain loads its inputs
    set   pins, 1                 ; PL high
shift:
    set   x, 7
bit:
    in    pins, 1      side 0     ; QH
    out   pins, 1      [1]        ; DS
    jmp   x--, bit     side 1 [2] ; SCK rising: both chains shift
    push  block        side 0
    out   null, 7
    out   y, 1                    ; last byte of the group?
    jmp   !y, more
    set   pins, 3      [1]        ; RCLK rising: 595 outputs update
    set   pins, 1
.wrap
more:
    pull  block
    jmp   shift
