; DMX512-A receiver (stage lighting): finds the BREAK, then receives the slots (start code
; and levels) at 250 kbit/s, 8N2, LSB first, 8x oversampling: CLKDIV = f_clk / 2 MHz
; (30 MHz: 15).
; A BREAK is a frame whose stop bit is low (the line stays low for >= 88 us): the engine
; pushes the marker 0xFFFF, waits for the MARK AFTER BREAK and resumes. A framing error
; inside a packet is reported the same way (the host drops that packet).
; Config: IN_BASE = JMP_PIN = RX, IN_SHR 1.
; RX words: 0xFFFF (packet start), then one word per slot: [7:0] (start code first).
    wait  1 pin 0                 ; idle (mark) line first
.wrap_target
start:
    wait  0 pin 0                 ; start bit (or BREAK)
    set   x, 7          [10]      ; to the middle of bit 0
bitloop:
    in    pins, 1
    jmp   x--, bitloop  [6]
    jmp   pin, slot               ; stop bit high: a slot
    mov   isr, ~null              ; stop bit low: BREAK
    push  block
    wait  1 pin 0                 ; MARK AFTER BREAK
    jmp   start
slot:
    in    null, 8                 ; right-align the byte
    push  block
.wrap
