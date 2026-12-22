# Verification

How the chip was checked, layer by layer. Each layer catches a kind of mistake the layer
before it cannot. Every number here comes from a script in this repository; the command to
reproduce it is given in each section and collected in §10. The final run of every layer on
the final commit is summarised in [final_validation.md](final_validation.md).

## 1. Summary

| Layer | Question it answers | Result |
|---|---|---|
| Golden model | Does a program do what the spec says, against an independent device model? | 46 protocol and feature tests |
| RTL lockstep | Does the RTL do exactly what the model does, every clock? | 43 tests (directed and random), 0 mismatches, with 3 and with 4 engines |
| Constrained random | ... also on random programs, configs, pins and host traffic? | 100 seeds x 4,000 cycles, plus global-register and pin-ownership random runs (8 seeds x 3,000 cycles each), 0 mismatches |
| Full chip over SPI | Does it work through the real host port, also as a gate netlist? | 10 tests, RTL and gate level |
| Host driver | Does the host library drive the chip correctly? | 10 tests on the model behind the SPI frame protocol |
| Third-party RTL | Does the I2C program talk to RTL nobody on the project wrote? | OpenCores `i2cSlave`, passes (local check) |
| Formal proofs | Do key properties hold for every input, not only tested ones? | 3 block proofs plus the illegal-EXEC variants, unbounded (k-induction); unbounded equivalence with the approved Step 1 core (spec 6.1); structural host-bus check |
| Code coverage | How much of the RTL do the tests reach? | line 99.1-100 %, branch 100 %, toggle 92.6-95.6 % (§6) |
| Mutation testing | If a bug is inserted on purpose, does a test notice? | final R1c-g RTL: 183 of 198 valid mutants killed (92.4 %); the 15 survivors pass every formal proof and have no visible effect; 2 gaps found and closed with new tests. Step 3c IRQ lines: 41 of 41 killed (100 %) |
| Independent decoding | Does an outside decoder agree with the waveforms? | sigrok: 28 of 31 cases, 3 decoder limits (protocols_c_report.md 4) |
| Physical sign-off | Does the layout meet timing and the shuttle rules? | frozen R1c-g implementation: gds, precheck, DRC, LVS, antenna pass, gate-level 10/10; formal suite 13/14 with the latch-memory qualification (freeze_report.md) |

## 2. Golden model and reference devices

`model/sim.py` is a cycle-accurate model of the chip written from `docs/isa.md`, not from the
RTL. `model/protocols.py` holds reference devices written from the protocol standards: UART
decoder and generator, I2C target with clock stretching, SPI target (modes 0-3), JTAG TAP,
SW-DP, MDIO PHY, PS/2 keyboard, 1-Wire device, NEC receiver, USB low-speed receiver, CAN
node with arbitration, HDLC decoder, Manchester decoder, WS2812 decoder.
`model/test_model.py` runs each protocol program on the model against its device.

## 3. RTL lockstep and constrained random

`verif/test_core.py` (cocotb, Icarus) runs the RTL of `pe_core` and the model side by side
and compares, every clock: all output pins and enables, the shared flags, every host read,
and each engine's PC, X, Y, OSR, ISR, shift counters, delay, FIFO levels and CRC.

- 43 tests in all (the directed tests and the random tests below): every protocol program,
  multi-engine concurrency, the line coder, FIFO edge cases (blocking and non-blocking
  PUSH / PULL at full and empty FIFOs). Run with 3 and with 4 engines.
- Added by the final mutation run (§7): `test_linecode_can_tx_stuff` (CAN-style bit stuffing
  by the line coder on TX, 3 frames against the reference stuffer `protocols.can_stuff`) and
  `test_pin_index_wraps_mod20` (pin indices modulo 20 with IN_BASE 31).
- Every clock the lockstep also compares PIN_CONFLICT and each engine's raw pin state (value
  and OE ownership, stored values), so raw ownership is checked independently of what the
  ALLOW mask lets through to the pins.
- Pin ownership (Step 3a): `test_pin_scenarios` replays every scenario of
  `model/test_pin_ownership.py` (where the spec is asserted on the model) op for op against
  the RTL; `test_random_pins` adds random ALLOW writes, releases, PIN_CONFLICT / ERR W1C and
  raw ownership reads on top of random programs.
- Timestamp (Step 3b): the lockstep also compares TS, the prescaler and TS_DIV every clock.
  `test_ts_scenarios` replays the 11 spec tests of `model/test_ts.py` op for op against the
  RTL (110,924 cycles): reset and rate at TS_DIV 0, 1, 29 and 255, the 0xFFFF wrap, a TS_DIV
  write in a tick cycle (the write wins, next increment exactly TS_DIV + 1 clocks later),
  WR_GLB TS = BAD_CMD, engine restart and CTRL leave TS alone, `in ts` through EXEC, `in ts`
  in the TS_DIV write cycle (old TS), a stalled `in ts` sampling on completion, packing with
  IN_SHR 0 and 1, CRC snoop of a TS word, three engines started by one CTRL capturing the
  same value, and the derived capture bound (isa.md 9.6, no stall) at D = 1, 1+1/256, 1.5, 1+255/256, 2.5, 3 and 7+255/256.
  The random tests issue `in ts` (8 % of random words), TS_DIV writes and TS / TS_DIV reads
  (counted and required).
- Interrupts (Step 3c): the lockstep also compares the core IRQ state (sticky bits, IRQ_CFG,
  IRQ_OUT) every clock. `test_irq_scenarios` replays the 11 spec tests of `model/test_irq.py`
  (per-engine W1C, set wins over W1C, restart cancels a same-cycle event, IRQ_OUT latency,
  ERR aggregation of every ERR source, pin-11 routing in both polarities with exact cycles,
  conflict suppression while routed, stuff and Manchester events acknowledged without restart)
  op for op against the RTL; `test_random_pins` adds random IRQ_CFG writes and W1C, with
  IRQ coverage bins (routed cycles, a denied pin-11 drive while routed, routing on and off,
  W1C that clears).
- `test_random_lockstep`: random 16-bit instruction words, random config registers, random
  pin levels and random host traffic (including commands to engines that do not exist).
  Odd seeds generate mostly line-coder instructions. 100 seeds x 4,000 cycles: 0 mismatches.

## 4. Full chip, gate level, host driver, third-party RTL

- `test/test.py`: the whole chip through the SPI host port (readback, UART, SPI loopback,
  three protocols on three engines at once, IRQ and the pin-11 handover into and out of
  routing with a live driver). The Tiny Tapeout `gl_test` job runs the same
  tests on the post-layout netlist.
- `verif/gl_sdf/`: the same tests on the routed netlist with post-route SDF delays at the
  three sign-off corners (fast, typ, slow) and a glitch monitor on all 24 output bits (no
  pulse narrower than one clock; self-tested with an injected 1 ns pulse). Pin-handover tests
  pass at all corners with 0 glitches. Provenance, method and the Icarus-related input
  transformations: [g4_sdf_glitch.md](g4_sdf_glitch.md).
- `test/test_spi_timing.py`: SPI host-port timing at the derived bounds (SCK high 3T, low 4T,
  CS setup 6T, hold 3T, high 4T), random clock phase and jitter, plus below-bound
  sensitivity. The on-die share of T_IO from post-route data is 0.71 / 1.11 / 1.75 ns (fast /
  typ / slow). Physical T_IO is not measured yet: [g5_spi_timing.md](g5_spi_timing.md).
- `host/test_host.py`: the host library (`host/protoemu.py`, `host/drivers.py`) against the
  model behind the same 32-bit frame protocol as the silicon.
- `verif/i2c_rtl/`: the I2C program, loaded over SPI, against the OpenCores `i2cSlave`
  (Steve Fielding, LGPL-2.1). The third-party source is not redistributed; the harness and
  the instructions to rerun are in the repository.

## 5. Formal proofs

`verif/formal/run_formal.sh` (Yosys + yosys-smtbmc + Z3). Each proof is a bounded model check
from reset followed by k-induction, so it holds for all time, for every input sequence. The
properties are embedded in the RTL modules behind `ifdef FORMAL` (`verif/formal/*_props.vh`);
synthesis and simulation never see them.

| Block | Properties | Result |
|---|---|---|
| `pe_host_spi` | A shadow decoder written from the frame spec runs on the same samples: a command is issued exactly when the 32nd bit of a frame arrives, carries exactly the 32 bits shifted in, once per frame; an aborted frame issues nothing; MISO bit k of a frame is bit 31-k of {previous read data, status}. Any SPI waveform, any timing. | proved |
| `pe_engine` | FIFO counts never exceed 4; full / not-empty flags match the counts; the engine never pops an empty TX FIFO or overflows the RX FIFO; one arbitrary word tracked through each FIFO comes out in order and unchanged; shift counters stay within 0..16; line coder: with stuffing on and the config unchanged, at most STUFF_N data bits of a run pass before a stuff bit, and a stuff bit is pending exactly at STUFF_N. Pin ownership (Step 3a): ALLOW changes only on a WR_CFG to 11; release clears raw ownership and stored values on every pin and wins over a same-cycle drive; without release, raw ownership never shrinks and does not change when no instruction issues (so restart and ALLOW writes leave it alone); PIN_DENIED needs an issue cycle (an instruction presented on a tick, completing or stalling; an ALLOW change alone never sets it); every side-set outside ALLOW sets it, also when the instruction stalls, and every completed pin write outside ALLOW sets it, with restart and release left free (so neither suppresses it), and nothing else sets it; a denied drive leaves a disallowed pin raw-owned, and a pin 5..19 that becomes owned outside ALLOW was reported as denied. Any program, any config, any pins. Interrupts (Step 3c): an IRQ event needs an issued, completing (not stalled) instruction and no restart; a completing SYS irq always raises it; any other event comes from the line coder; with IRQ routing on, a drive of pin 11 sets PIN_DENIED even with ALLOW bit 6 = 1. Timestamp (Step 3b): a completing IN with source 7 shifts ts[n-1:0] into ISR exactly as the ISA defines (IN_SHR 0 / 1, autopush pushes the shifted word), F_IN_TS; the fractional divider equals a ghost of the §3 formula and gives tick_now, so engines started together tick together (F_PHASE). | proved |
| `pe_core` (3 engines) | A pin shows the value of the highest-numbered engine that effectively owns it (raw ownership AND ALLOW, re-derived from the spec), and is low / undriven when nobody does, values and output enables independently; PIN_CONFLICT next state (so a conflict created by a drive or by an ALLOW grant over existing raw ownership is latched exactly one clock later) (2+ effective value owners on pins 5..19 or 2+ effective OE owners on pins 12..19, a present conflict wins over W1C); release decode (CTRL[10:8], engines 0..2); ERR next state including PIN_DENIED, and a denied drive always reaches ERR also in a restart, release or ERR-clear cycle; ERR bit 11 not stored, read as OR of PIN_CONFLICT, and part of ERR_ANY; RD_DBG 7 / 8 return the raw (unmasked) ownership of the addressed engine; a shared flag takes the value of the highest engine writing it and is otherwise unchanged; the input synchronizer delays exactly two clocks; engine enables change only on CTRL frames. Interrupts (Step 3c, re-derived from isa.md 9.5): next sticky IRQ (restart clears and cancels, set wins over W1C, W1C per engine), IRQ_CFG register (6 bits, restart keeps it), IRQ_OUT one cycle after its inputs, status bit 13 = IRQ_OUT, the pin-11 pad = IRQ_OUT ^ POL while routed and the stored value otherwise, no conflict on pin 11 while routed. Timestamp (Step 3b, from isa.md 9.6): next state of TS, prescaler and TS_DIV (a TS_DIV write clears and wins over a tick, no other input matters), a ghost tick-gap counter (every change is +1 and exactly TS_DIV + 1 clocks after the previous one, none missed), presc <= TS_DIV, RD_GLB 0 / 1. | proved |

| `pe_host_spi` host bus (G3) | F_HV_PULSE (P3); F_H_STABLE (proposed form): the host-bus fields change only with `h_valid`; F_FRAME_ONE: at most one command per CS-low frame. F_HOST_ONE (one transaction per clock) holds by construction and is backed by the structural check below. | proved |
| `pe_core` host exclusivity (G3) | F_HOST_EXCL: per engine, a CTRL strobe (restart, release) never coincides with WR_TXF, WR_CFG, WR_IMEM, RD_RXF, EXEC or STEP to that engine, and implies a CTRL command. | proved |
| Reachability (G2) | Covers: a stalled side-set outside ALLOW sets PIN_DENIED; release with a same-cycle drive; a denied drive in a restart and in a release cycle (engine harness, unconstrained); an ALLOW grant creates a conflict over unchanged raw ownership; PIN_CONFLICT W1C against a present conflict; ERR W1C against a new PIN_DENIED (core harness, scripted host sequence, other inputs free). Step 3c (cover_irq): set wins over W1C, the entry handover of the pad, a pad toggle while routed, a denied pin-11 drive while routed, the exit handover restoring the stored value, ERR_EN alone raising IRQ_OUT. Step 3b (cover_ts, cover_engine): TS_DIV write in a tick cycle, a TS change at TS_DIV = 2, RD_GLB TS / TS_DIV, `in ts` with and without autopush and stalled. | all reached |
| Compatibility (G3, spec 6.1) | Current core (Step 3a + 3c + 3b) == approved Step 1 core under the 6.1 host constraints, on `uo_out[6:0]`, `uio_out`, `uio_oe`, `status[11:0]` and the read data of common reads: Yosys sequential equivalence, every net matched by name, `equiv_induct -seq 4`, 7989 / 7989 proven (unbounded; Step 3b: with the engines' timestamp input tied to 0, because IN source 7 now returns TS and instruction memory is not reset; accepted scope, residual difference only for an engine enabled on power-up instruction memory that encodes IN source 7, see docs/m4_report.md; Step 3c: IRQ_CFG proven to stay 0, the engine-internal `n_irq` excluded from name matching because its meaning changed, the sticky bits in `status[11:8]` still compared). Dropping one constraint makes it fail. Details and open clarifications: [g3_formal.md](g3_formal.md). | proved |
| Host bus structure (G3) | Not a proof, a netlist check (`verif/formal/structural/host_bus_check.py`): the core's 34 host-bus bits are driven only by `pe_host_spi` flip-flops, and the raw SPI pins reach only their synchronizer flops, in the elaborated RTL, a flattened synthesis and the routed netlist. | pass |

Assumptions: reset at the start; EXEC / STEP only while the engine is disabled (host rule,
isa.md §9). For the stuffing property, STUFF_ANY with STUFF_N = 1 is excluded (the stuff bit
starts the next run).

Sensitivity check: with one injected bug in each block (`txf_full` at 3 words, the command
issued after 31 bits) the proofs fail, so they are not vacuous. Step 3a: release ignored,
pin 5 never denied, conflict detection ignoring OE, stalled side-set not counted as a drive,
and PIN_DENIED suppressed by restart / release each make a proof fail.

## 6. Code coverage

`verif/coverage/run_coverage.sh`: the whole lockstep suite (40 random seeds) records its
stimulus; a Verilator build of `pe_core` with line, branch and toggle coverage replays it.
Final run on the frozen R1c-g RTL (commit `5a9a017`, [final_validation.md](final_validation.md)):

| Module | Line | Branch | Toggle |
|---|---|---|---|
| `pe_core` | 58 / 58 (100 %) | 46 / 46 (100 %) | 1194 / 1290 (92.6 %) |
| `pe_engine` (3 instances merged) | 111 / 112 (99.1 %) | 90 / 90 (100 %) | 1713 / 1792 (95.6 %) |
| `pe_engine` debug port | | | 123 / 128 (96.1 %) |

(The earlier figures, `pe_core` 21 / 21 lines and 96.7 % toggle, were measured on the RTL
before the latch instruction memory; the counts changed with the R1c-g RTL.)

The host port `pe_host_spi` is not in this replay (the lockstep suite drives `pe_core`
directly); it is covered by the full-chip tests and fully proved formally (§5).

Notes on the gaps:

- The one line Verilator reports as not reached (`pe_engine.v`, Manchester first half on
  OUT) is reached: its branch is counted as taken (branch coverage 100 %), the Manchester
  tests pass against an independent decoder, and a Verilator waveform of the same replay shows
  the half-bit state toggling. The line counter is attributed elsewhere by Verilator's
  optimisation of that combinational block.
- Untoggled bits are the high bits of the clock divider and its accumulator (the random test
  keeps dividers at 1-3 so that engines stay busy; large dividers are covered by the protocol
  tests only up to their values), the status bits of a 4th engine (constant 0 with 3 engines,
  by design), and the high bits of the host address byte.

## 7. Mutation testing

`verif/mutation/mutate.py`: 200 mutants, each one change to one line of the RTL (operator
swap such as `==` / `!=`, `&&` / `||`, `+` / `-`, `<` / `<=`; a constant changed by one; a
`1'b0` / `1'b1` swap; an inversion removed). Sites are sampled with a fixed seed from all
sites in `pe_engine.v` (150), `pe_core.v` (25) and `pe_host_spi.v` (25). Engine and core
mutants run a fast subset of the lockstep suite with 6 random seeds, then the whole suite with
40 random seeds; host-port mutants run the full-chip suite. Every survivor is then run through
the whole formal suite and checked by hand.

Final run on the frozen R1c-g RTL (`5a9a017`, formal stage resumed on `3f52833`; results
`verif/mutation/results_final.json`):

| File | Mutants | Killed | Survived | Invalid |
|---|---|---|---|---|
| `pe_engine.v` | 150 | 136 | 13 | 1 |
| `pe_core.v` | 25 | 22 | 2 | 1 |
| `pe_host_spi.v` | 25 | 25 | 0 | 0 |
| **total** | 200 | 183 | 15 | 2 |

Kill rate over the 198 valid mutants: **92.4 %**. 165 were killed by the first simulation pass
(one by a simulation hang), 12 by the whole suite with 40 random seeds, and 6 host-port mutants
passed every simulation and were caught only by the formal proof of `pe_host_spi`.

All 15 survivors pass every formal proof and were checked by hand
(`verif/mutation/survivors.md`): none changes anything visible outside its module. Examples: a
clamp `> 16` changed to `>= 16` (16 maps to 16 either way), unused wires, a default value that
is always overwritten before it is read, a dead store, the RX FIFO read pointer reset to 1
instead of 0 (a circular FIFO; order is proved formally), a run counter that differs only above
STUFF_N (the formal stuffing property). The 2 invalid mutants change `generate` loops and do not
elaborate.

Two mutants first survived and were not equivalent: no test drove hardware CAN-style stuffing on
TX, or a pin index of exactly 60 (IN_BASE 31). The RTL was correct in both cases; the two
directed tests of §3 now kill them. The run also found three faults in the mutation tool itself
(a stage-2 test that fails at 40 seeds on the unmutated design, timeouts counted as hangs,
`compat_equiv` counted as a kill); they are fixed and described in `survivors.md`.

What the 6 formal-only kills show: the full-chip tests send well-formed SPI frames, so host
port mutants that only misbehave on unusual waveforms (more than 32 clock edges in a frame,
MISO after the 32nd bit or before the first frame, the CS-fall detector) pass every
simulation. The formal proof covers every waveform and catches them.

The earlier run on the pre-R1c-g RTL (196 mutants, 180 of 194 killed, 92.8 %) is kept in
`verif/mutation/survivors_pre_r1cg.md`.

### Step 3c (IRQ) lines

`mutate.py --changed fea17b3 --results results_m3.json`: every mutant site on a line of
`pe_engine.v` / `pe_core.v` added or changed by Step 3c, no sampling (stage 1 adds
`test_irq_scenarios` to the changed-line test set).

| File | Mutants | Killed | Survived | Invalid |
|---|---|---|---|---|
| `pe_engine.v` | 10 | 10 | 0 | 0 |
| `pe_core.v` | 31 | 31 | 0 | 0 |
| **total** | 41 | 41 | 0 | 0 |

Kill rate **100 %**, all in the first simulation pass (no 40-seed or formal stage needed).
Log: [evidence/m3/mutation_m3_de93492.txt](evidence/m3/mutation_m3_de93492.txt).

## 8. Independent decoding (sigrok)

`verif/sigrok/run_sigrok.py` re-runs protocol tests, records every pin every clock, writes a
VCD and decodes it with sigrok-cli (libsigrokdecode shares no code with this project). The
recorded waveforms come from the model, which equals the RTL cycle for cycle (§3).

| Case | Decoder | Checked |
|---|---|---|
| UART TX, RX | `uart` | bytes |
| UART 8E1 / 8O1 | `uart` (parity even / odd) | bytes, no parity warning |
| SPI modes 0-3 with CS | `spi` (CPOL / CPHA per mode) | MOSI and MISO bytes |
| I2C write, repeated START, read | `i2c` | full transaction incl. ACK / NACK |
| JTAG IDCODE | `jtag` | IDCODE 0x1BA01477 |
| SWD | `swd` | ACK OK, DPIDR 0x2BA01477 |
| MDIO | `mdio` | register values |
| 1-Wire | `onewire_link` | presence, ROM bytes |
| NEC infrared | `ir_nec` | address 0x04, command 0x08 (time-scaled carrier) |
| USB low speed (software stuffing) | `usb_signalling` + `usb_packet` | DATA0 and ACK packets |
| USB low speed (line coder) | `usb_signalling` + `usb_packet` | DATA0 and ACK packets |
| CAN 2.0 | `can` | ID, data, CRC, ACK |
| WS2812 | `rgb_led_ws281x` | both LED colours |
| PS/2 | `ps2` | first frame only: decoder limit, below |
| DMX512 | `dmx512` | first packet only: decoder limit, below |
| LIN master | `uart` + `lin` | break, sync, ID parity, data, checksum |
| MIDI | `uart` + `midi` | note on, note off |
| Modbus RTU | `uart` + `modbus` | both frames: CRC correct (CRC appended by the engine) |
| Wiegand 26 | `wiegand` | all 26 bits |
| DALI | `dali` | both forward frames |
| I2S | `i2s` | left and right samples |
| PWM | `pwm` | duty cycles |
| Microwire 93C46 | `microwire` + `eeprom93xx` | READ, address, data (address size + 1 skips the 93C46 dummy bit) |
| RC-5 | `ir_rc5` | address 5, command 53 |

PS/2 decoder limit: sigrok's `ps2` decoder completes a frame on the 12th falling clock edge,
which is the next frame's start bit, so every frame after the first is shifted by one bit
(`ps2/pd.py`, `handle_bits`). The first frame decodes exactly; the model test checks all
frames against the PS/2 reference device.

DMX512 decoder limit: sigrok's `dmx512` decoder looks for the next BREAK only after slot 512
or after an invalid stop bit, so after a short packet it reads the next BREAK as slots. The
first packet decodes exactly; the model test checks both packets with its own decoder.

HDLC, Manchester, DShot and quadrature have no sigrok decoder; they are
checked by the independent decoders in `model/protocols.py`.

## 9. Bugs and findings

- Model: a host command to an engine that does not exist crashed the model; the RTL ignores
  it. Found when the random test started sending such commands; the model now ignores them
  too (reads return 0), and the random test keeps sending them.
- Coverage found that blocking / non-blocking PUSH on a full RX FIFO was not reliably
  reached by random tests; `test_fifo_edge_cases` now covers PUSH / PULL at the FIFO limits.
- Earlier findings (before this phase): CRC timing (28.5 to 10.3 ns), EXEC / STEP timing
  in the model, SPI target power-up CS edge, SWD ACK formula, 1-Wire presence loop.

## 10. How to run

```bash
cd model && python3 test_model.py                         # golden model
cd verif && make N=3                                       # RTL lockstep (directed)
cd verif && make N=3 TESTCASE=test_random_lockstep SEEDS=100 CYCLES=4000
cd test && make                                            # full chip over SPI
python3 host/test_host.py                                  # host driver
verif/formal/run_formal.sh                                 # formal proofs (yosys, z3)
verif/coverage/run_coverage.sh                             # code coverage (verilator)
python3 verif/mutation/mutate.py -j 4 --results results_final.json   # mutation testing (hours)
bash verif/baseline/run_final.sh <commit>                  # final regression of one commit
bash verif/baseline/run_final_extra.sh <commit>            # formal, coverage, mutation of one commit
python3 verif/sigrok/run_sigrok.py                         # sigrok decoding (sigrok-cli)
cd verif/i2c_rtl && make                                   # needs the OpenCores i2cSlave
```
