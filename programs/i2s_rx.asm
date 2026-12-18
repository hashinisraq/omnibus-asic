; I2S receiver (target), 16-bit stereo, Philips format: follows BCLK and WS from the
; controller; SD is sampled on BCLK rising edges, MSB first; WS changes one BCLK before the
; MSB (WS 0 = left, 1 = right).
; Pins: SD = IN_BASE, BCLK = IN_BASE + 1, WS = IN_BASE + 2.
; Config: IN_SHR 0 (MSB first), AUTOPUSH 1, PUSH_THRESH 16. BCLK high and low times must be
; at least 3 ticks each (CLKDIV 1: BCLK <= f_clk / 6).
; RX words: left, right, left, right, ... starting with the first left word after enable.
    wait  1 pin 2
    wait  0 pin 2                 ; WS falls: a left word starts one BCLK later
    wait  1 pin 1                 ; this rising edge still carries the previous word's LSB
.wrap_target
    wait  0 pin 1
    wait  1 pin 1                 ; BCLK rising
    in    pins, 1                 ; sample SD
.wrap
