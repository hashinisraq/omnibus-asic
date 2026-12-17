; SPI 3-wire (half duplex, one shared SDIO line) controller with chip select, mode 0,
; MSB first, as used by many sensors and RF chips. A transaction is a list of segments:
;   header word: [15] 1 = write (controller drives SDIO), 0 = read (released, sampled)
;                [14:10] bit count - 1 (write: 1..32, read: 1..16)
;                [9] 1 = raise CS after this segment (end of transaction)
;   write: followed by ceil(n/16) data words, bits in time order from bit 15
;   read:  produces one RX word, the n sampled bits in [n-1:0] (first bit highest)
; CS falls before the first segment and stays low until a segment with [9] = 1.
; SCK = tick / 4, CLKDIV >= 2 (a read sample sees SDIO through the 2-clock input
; synchronizer). SDIO changes while SCK is low; both sides sample on the rising edge.
; Pins: SCK = SIDE_BASE, CS = SIDE_BASE + 1 (side-set 2), SDIO = OUT_BASE = IN_BASE =
; SET_BASE (counts 1, a uio pin). Config: OUT_SHR 0, IN_SHR 0, AUTOPULL 1, PULL_THRESH 16.
.side_set 2 opt                   ; side value: bit 0 = SCK, bit 1 = CS
idle:
    pull  block        side 2     ; CS high, SCK low
    jmp   seg          side 0     ; CS low: a transaction starts
.wrap_target
txn:
    pull  block        side 0     ; next segment, CS stays low
seg:
    out   x, 1                    ; direction
    out   y, 5                    ; bit count - 1
    jmp   !x, read
    out   x, 1                    ; end flag
    out   null, 9                 ; drop the rest: the next OUT autopulls data
    set   pindirs, 1              ; drive SDIO
wloop:
    out   pins, 1      side 0 [1]
    jmp   y--, wloop   side 1 [1] ; SCK rising: the target samples
    set   pindirs, 0              ; release SDIO while SCK is high: a read may follow,
    jmp   done         side 0     ; and the target drives from this falling edge
read:
    out   x, 1
    out   null, 9
    set   pindirs, 0              ; release SDIO
rloop:
    nop                side 0 [1]
    in    pins, 1      side 1 [1] ; SCK rising: sample SDIO
    jmp   y--, rloop
    push  block        side 0
done:
    jmp   !x, txn
    jmp   idle         side 0 [1]
.wrap
