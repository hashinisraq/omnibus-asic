; HDMI-CEC initiator, open drain via PINDIRS (the bus has a pull-up). Tick = 50 us:
; CLKDIV = f_clk / 20 kHz (30 MHz: 1500). Start bit: low 3.7 ms, period 4.5 ms. Data bit:
; period 2.4 ms, low 0.6 ms (1) or 1.5 ms (0). Every bit is sampled at 1.05 ms and returned
; (arbitration readback and ACK). A directly addressed block that is not acknowledged ends
; the frame: the engine releases the line, sets its IRQ and halts; the host reads the NACK
; word, restarts the engine (CTRL) and retries after the signal-free time.
; TX words (AUTOPULL, PULL_THRESH 16, OUT_SHR 0): header = number of CEC bits - 1 (10 per
;   block), then symbols MSB first, 16 bits per word: '1' = ACK slot of a directly addressed
;   block, '0' b = data / EOM bit b (also the ACK bit of a broadcast block, sent as 1).
; RX words (AUTOPUSH, PUSH_THRESH 10, IN_SHR 0): one per block, [9:2] data as seen on the
;   bus, [1] EOM, [0] ACK slot (directed: 0 = acknowledged; broadcast: 0 = rejected).
; Config: SET_BASE = IN_BASE = JMP_PIN = CEC pin (uio, SET_COUNT 1).
    set   pins, 0                 ; value 0 whenever the pin is driven
.wrap_target
    pull  block
    out   x, 16                   ; bits - 1
    set   pindirs, 1        [31]  ; start bit: low 74 ticks (3.7 ms)
    jmp   s1                [31]
s1:
    jmp   s2                [9]
s2:
    set   pindirs, 0        [11]  ; high until 4.5 ms (with the 2 ticks of the next symbol)
bit:
    out   y, 1                    ; 1 = directed ACK slot
    jmp   !y, data
    set   pindirs, 1        [11]  ; ACK slot: send '1' (low 0.6 ms) ...
    set   pindirs, 0        [8]
    in    pins, 1                 ; ... the follower holds 0 to 1.5 ms: sample at 1.05 ms
    jmp   pin, nack               ; still high: nobody acknowledged
    jmp   tail              [9]
data:
    out   y, 1
    jmp   !y, zero
    set   pindirs, 1        [11]  ; '1': low 0.6 ms
    set   pindirs, 0        [8]
    in    pins, 1                 ; sample at 1.05 ms
    jmp   tail              [8]
zero:
    set   pindirs, 1        [20]  ; '0': low 1.5 ms
    in    pins, 1                 ; sample at 1.05 ms
    jmp   rel               [7]
rel:
    set   pindirs, 0
tail:
    jmp   last              [11]  ; rest of the 2.4 ms bit
last:
    jmp   x--, bit
.wrap
nack:
    irq                           ; frame ended by a NACK: tell the host
stop:
    jmp   stop                    ; line released; wait for a restart
