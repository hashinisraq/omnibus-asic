# Protocols C report (`protocols-c`)

Scope: programs, reference models and tests only. No RTL, SDC, configuration or physical-flow
change. Based on `m4-ts` `7972a9a`. Reviewed separately from the M4 physical sign-off.

Status: **reviewed (Dec 18, 2026); integration into the milestone line recommended, subject
to the WSL N = 4 protocol-lockstep result, which is recorded (section 3: PASS)**. No RTL,
SDC, configuration or physical-flow change is authorized by this review.

## 1. Programs

| Protocol | Programs | Instr. |
|---|---|---|
| Biphase-mark code TX + RX (S/PDIF / AES3 channel code) | `bmc_tx.asm`, `bmc_rx.asm` | 6 + 9 |
| I2S receiver (target, 16-bit stereo) | `i2s_rx.asm` | 6 |
| UART 9-bit multidrop TX + RX, address match in the engine | `uart9_tx.asm`, `uart9_rx.asm` | 4 + 29 |
| PS/2 host-to-device | `ps2_tx.asm` | 25 |
| SPI 3-wire, half duplex, with CS | `spi_3wire.asm` | 22 |
| DMX512-A receiver | `dmx512_rx.asm` | 12 |
| GPIO expander, 74HC595 + 74HC165 chains | `shift_io.asm` | 16 |
| Wiegand receiver (timestamped bits) | `wiegand_rx.asm` | 15 |

Not selected: the 20 pre-registered flexibility-trial candidates
(`verif/flexibility/candidates.txt`), and SWD, MDIO and NEC IR receive, which already run on
`bidir_shift.asm` and `pulse_capture.asm`. Program details and limits: `docs/isa.md` 10.14.

## 2. Commits

| Commit | Content |
|---|---|
| `4737e44` | programs, reference models (`model/protocols.py`), model tests (`model/test_batch_c.py`), RTL lockstep test, sigrok cases; two test-code fixes (below) |
| `77a39b4` | golden manifest only: 10 programs added (54 programs, 684 words); the 44 existing entries unchanged |
| `7917678` | documentation (README table, isa.md 10.14, counts) |

Test-code fixes in `4737e44`:
- `verif/sigrok/run_sigrok.py`: the recorder was keyed by `id(chip)`; a freed chip's id can be
  reused, which merged two recordings (`spi_modes` failed intermittently in full runs, also on
  `7972a9a`). Now keyed by a per-chip serial number.
- `model/protocols.py` `i2s_decode`: a BCLK high for 2 or more clocks was counted twice. No
  existing result changed (the existing I2S tests use a 1-clock BCLK high).

## 3. Results

| Check | Sandbox | WSL |
|---|---|---|
| Golden manifest | OK, 54 programs, 684 words, sha256 cf7d6de13b2b33ce5f87775cf09ac7a4dfa02c9f12a3855f19ec39ba854634ee | same |
| `model/test_batch_c.py` | 17 / 17 | 17 / 17 |
| Model pytest (all) | 117 passed | 117 passed |
| Lockstep `test_batch_c_protocols`, N = 3 | PASS | PASS, 6,602 cycles |
| Lockstep `test_batch_c_protocols`, N = 4 | PASS | PASS, 6,602 cycles |
| Full lockstep suite, N = 3 | 41 / 41 PASS | not run |
| Playground cross-check, 300 random | 521 scenarios, 0 mismatches | not run |
| Host driver tests | PASS | not run |
| sigrok | 28 of 31 matched, 3 decoder limits, 0 failed | not run |

WSL tools: Icarus Verilog 12.0, cocotb 2.1.0, Python 3.12.

## 4. sigrok decoder limits (kept individually)

Each is a limit of the sigrok decoder (libsigrokdecode as installed), not of the program; in
each case the part the decoder can follow matches.

| Case | Limit | What is checked instead |
|---|---|---|
| `ps2` (existing, `ps2_rx.asm`) | the `ps2` decoder completes a frame only on the 12th falling clock edge, i.e. it takes the next frame's start bit, so frames after the first shift by one bit | the first frame decodes exactly; all frames are checked by the model tests |
| `dmx512` (existing) | the `dmx512` decoder looks for the next BREAK only after slot 512 or an invalid stop bit, so a short packet must be the last one it decodes | the first packet matches; all packets are checked by the receiver model |
| `dmx512_rx_stimulus` (new) | the same `dmx512` limit; also, with no mark between slots (legal, MTBF 0) this decoder version loses the slot timing, so the case decodes the stimulus with 1.6 bits of mark between slots | the first packet matches; `dmx512_rx.asm` is tested with MTBF 0 and with a mark between slots by the model tests |

## 5. Known program limits

`uart9_rx.asm` does not check the stop bit; `bmc_rx.asm` takes the first transition after
enable as a cell boundary (start from an idle line); `i2s_rx.asm` syncs to WS once and does
not re-check it; the BMC programs do not generate the S/PDIF preambles or subframes.
