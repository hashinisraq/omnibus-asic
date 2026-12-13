# M4 report: Step 3b timestamp

Branch `m4-ts`, started from the approved M3 baseline `727f313`. The approved M3 references
are immutable: final RTL `0a80e6b`, GDS source `5273005`, GDS run 49013951548, report
`docs/m3_report.md` at `727f313`. The IRQ implementation is unchanged.

Labels: **VERIFIED** = checked against independent evidence; **PASS** = the run or check
passed; **OPEN** = not done yet.

Status: OPEN. Implementation and sandbox verification are complete. Still open: the WSL
regression, formal and mutation runs, the M4 GDS run, and the routed comparison against M3.

## 1. Specification (docs/isa.md §9.6)

Source: the frozen Step 3b decisions, as relayed in `notes/parallel-work-report.md` §3.1 and
the working agreement. No scope was added; no ISA encoding, register or host interface changed
beyond the frozen definition.

| Item | Behaviour |
|---|---|
| State | TS[15:0], presc[7:0], TS_DIV[7:0]; reset clears all three |
| Every clock | TS_DIV write: TS <- 0, presc <- 0, TS_DIV <- data[7:0] (wins over a tick); else presc == TS_DIV: TS + 1 (mod 2^16), presc <- 0; else presc + 1 |
| Host | RD_GLB 0 = pre-edge TS; WR_GLB 0 = BAD_CMD; RD_GLB 1 = {8'h0, TS_DIV}; WR_GLB 1 bits 15:8 ignored, no BAD_CMD |
| Engines | `in ts, n` = IN source 7 (0x40E0 for n = 16), normal IN rules, never line-coded; sample = pre-edge TS of the cycle the IN completes (a stall moves it to the retry that completes); EXEC samples in the EXEC cycle |
| Not touched by | engine restart, release, CTRL, EXEC, STEP, every host command other than WR_GLB 1 |

### Specification gap (flagged, not filled by assumption)

The frozen spec's latency-bound text (§4) and its exact test case `T_TS_FRAC` are not in this
repository or in the session history. In their place, isa.md §9.6 states a capture window
**derived** from the existing rules: the 2-flop synchronizer (§3) and the fractional-divider
tick (§3).

`wait 1 pin k` then `in ts`, divider D, input edge registered at clock edge e: the capture
cycle is in `[e + 2 + floor(D), e + 1 + 2*ceil(D)]`.

The tests check every capture against this window. Over the swept phases at each divider, the
observed range against the derived window is:

| D | 1 | 1 + 1/256 | 1.5 | 1 + 255/256 | 2.5 | 3 | 7 + 255/256 |
|---|---|---|---|---|---|---|---|
| observed | 3..3 | 3..3 | 3..4 | 4..5 | 4..6 | 5..7 | 10..17 |
| window | 3..3 | 3..5 | 3..5 | 3..5 | 4..7 | 5..7 | 9..17 |

At integer D the window is tight at both ends. **Request:** confirm that the frozen §4 bounds
match this window, or provide their text; the tests are parameterised by the window
expression only.

## 2. Implementation

| Commit | Content |
|---|---|
| `45ccba3` | spec: isa.md §9.6 |
| `48e77af` | model: `sim.py`, assembler `in ts`, `model/test_ts.py` (11 tests), expected change in `test_global_regs.py` (TS_DIV reads back its 8 bits) |
| `ba0145f` | RTL: `pe_core.v` (TS, presc, TS_DIV, RD_GLB 0 / 1, `ts_state` port), `pe_engine.v` (IN source 7 = `ts` input), `project.v` |
| `7adcaa7` | verification: lockstep TS state every clock, `test_ts_scenarios`, random `in ts` (8 % of random words), TS_DIV / TS traffic with required counts, `test/test.py` `test_ts_via_spi`, JS cross-check of every timestamp scenario |
| `de01f87` | formal: F_TS_NEXT, F_TS_GAP, F_PRESC_INV, F_RD_TS, F_IN_TS, divider ghost (F_PHASE), covers, F_TS_SAME structural check |
| `337c9e9` | playground JS model |
| `27562ac` | host API `timestamp()`, `ts_div()` |
| `2e360e8` | README, verification, user guide, write-up |

## 3. Verification (sandbox; WSL OPEN)

| Item | Result | Notes |
|---|---|---|
| Model tests `model/test_ts.py` | PASS, 11 / 11 | expected values from the spec formula, not the model |
| Model mutation check (3 injected bugs: tick condition, write not clearing, sampling after the edge) | PASS: 10, 10 and 5 tests fail | |
| All model tests | PASS, 100 / 100 | |
| RTL replay `test_ts_scenarios` | PASS, 11 scenarios, 110,924 cycles, 0 mismatches | wrap at 0xFFFF included |
| Lockstep N = 3 and N = 4 | PASS, 40 / 40 each | TS state compared every clock; random global test: about 330 `in ts`, 340 TS_DIV writes, 1300 TS reads per run, all required; 53 IRQ / pin coverage bins still hit |
| Full chip over SPI | PASS, 10 / 10 | `test_ts_via_spi`: exact TS values from the fixed frame length (L = 398 clocks) |
| Host library | PASS, 10 / 10 | |
| JS vs Python | PASS, 521 scenarios, 445,021 clocks, 0 mismatches | an injected JS tick bug gives 101 mismatching scenarios |
| Lint (Verilator `-Wall`), Yosys CHECK | PASS, clean | |
| Formal | see section 4 | |

The required checks map to the tests as follows:
- **Reset:** `test_reset_rate_and_readback`.
- **TS_DIV writes:** `test_div_write_in_tick_cycle_wins` and the rate tests.
- **Prescaler:** rates at TS_DIV 0, 1, 29 and 255; F_TS_GAP and F_PRESC_INV.
- **Engine sampling latency:** the capture-window test, `in ts` via EXEC, in the write cycle,
  and stalled; F_IN_TS.
- **Host reads:** RD_GLB 0 / 1 in the model, lockstep, SPI and host tests; F_RD_TS.

## 4. Formal

Properties derived from §9.6:
- **F_TS_NEXT:** the next state of TS, presc and TS_DIV. The relation contains no input other
  than the WR_GLB 1 decode, so F_TS_ISOLATED is implied.
- **F_TS_GAP:** a ghost gap counter. Every change is +1 and comes exactly TS_DIV + 1 clocks
  after the previous change or write; no change is missed.
- **F_PRESC_INV:** presc <= TS_DIV.
- **F_RD_TS:** RD_GLB 0 and 1 return TS and TS_DIV.
- **F_IN_TS** (engine): the ISA-defined shift of `ts`, with and without autopush. The
  expected value is computed from the instruction bits and the config register.
- **Divider ghost (F_PHASE):** the accumulator equals a ghost of the §3 formula and gives
  `tick_now`. Two engines with the same history therefore tick together. This is stated per
  engine, without hierarchical references.
- **F_TS_SAME:** structural check (`structural/ts_same_check.py`) that every engine's `ts`
  port is the `ts_q` flip-flops, bit for bit, at N = 3 and N = 4.

| Check | Sandbox result |
|---|---|
| engine (BMC 3 + k-induction 3, incl. F_IN_TS and the divider ghost) | PASS (bmc 6 s, induction 13 s) |
| F_IN_TS sensitivity (RTL leg `ts >> 1`) | FAIL as expected at step 0 |
| F_TS_SAME | PASS at N = 3 and N = 4 |
| Full suite (13 checks incl. cover_ts, ts_same_structural, compat_equiv) | OPEN, sandbox run in progress |

The compatibility proof with Step 1 is unaffected in scope. The frozen 6.1 constraints already
exclude commands 10 / 11 and IN source 7, so TS_DIV stays 0, and TS counts in registers with
no Step 1 counterpart that drive no compared output.

## 5. PPA (pre-layout estimate; routed sign-off OPEN)

Same flow and liberty as the M3 pre-layout numbers (`verif/ppa/synth_ihp.sh`, typ map).

| Item | M3 final `5273005` | M4 `ba0145f` | Delta |
|---|---|---|---|
| Area | 379,942.43 µm² | 382,164.65 µm² | +2,222.22 µm² (+0.58 %) |
| Flip-flops | 3,238 | 3,270 | +32 (TS 16, presc 8, TS_DIV 8; the plan said +32) |
| Sequential area | 158,625.73 µm² | 160,193.38 µm² | +1,567.65 µm² |
| Worst slack slow / typ / fast | +11.909 / +19.519 / +24.271 ns | +11.541 / +19.352 / +24.163 ns | -0.37 / -0.17 / -0.11 ns |

The worst path is still engine PC -> decode -> execute -> CRC (no timestamp logic), so the
slack change is mapping variance. The ppa_plan estimate was +2.3 to 2.9k µm²; the measured
value is inside it. Routed numbers come from the M4 GDS run (OPEN).

## 6. Open items

- **WSL:** `run_baseline.sh` (incl. formal and yosys_check) and
  `mutate.py --changed 727f313`, on the final M4 commit.
- **M4 GDS run (default configuration):** routed comparison against M3 run 49013951548
  (area, flip-flops, utilization, wire length, setup / hold at 3 corners, slew / cap /
  fanout, DRC, LVS, antenna, power), and an M4 SDF rerun of the full suite.
- **Frozen §4 latency bounds:** confirmation requested (section 1).
- **Carried forward:** silicon T_IO / t_dcd / t_su, F_H_STABLE wording, Experiment 3 (M5).
