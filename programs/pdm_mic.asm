; PDM microphone capture, stereo on one data line (two MEMS mics, L/R select pins opposite).
; The engine drives the PDM clock by side-set and samples the data line once per clock
; phase: the mic that drives after the rising edge is sampled at the end of the high phase,
; the other one at the end of the low phase. RX words: 16 bits, MSB first, alternating
; [high-phase mic, low-phase mic, ...] (8 samples of each); the host splits and decimates.
; PDM clock = f_clk / (2 x CLKDIV x (1 + D)), D = delay below (30 MHz, CLKDIV 1, D = 4: 3 MHz).
; Config: SIDE_BASE = CLK pin, IN_BASE = DATA pin, SIDE_COUNT 1, IN_SHR 0, AUTOPUSH 1,
;   PUSH_THRESH 16.
.side_set 1
.wrap_target
    in    pins, 1           side 1 [4]   ; rising edge: sample the low-phase mic
    in    pins, 1           side 0 [4]   ; falling edge: sample the high-phase mic
.wrap
