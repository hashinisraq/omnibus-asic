# M4 report: Step 3b timestamp

Branch `m4-ts`, started from the approved M3 baseline `727f313`. The approved M3 references
are immutable: final RTL `0a80e6b`, GDS source `5273005`, GDS run 49013951548, report
`docs/m3_report.md` at `727f313`. The IRQ implementation is unchanged.

Labels: **VERIFIED** = checked against independent evidence; **PASS** = the run or check
passed; **OPEN** = not done yet or not resolved; **SIGN-OFF** = routed physical result from the
M4 GDS run (none yet; pre-layout numbers are estimates).

Status: **M4 closed at review (Dec 18, 2026): the M4 physical implementation (d55, run
49138494915, `exp-m4-d55`) and its evidence are approved for milestone closure** (section 7).
One item stays **OPEN**: the original frozen §4 latency-bound wording and the T_TS_FRAC
definition (section 1, register in section 6). M5 continues separately
(`docs/m5_headroom.md`, `docs/m5_r1cg_adoption_report.md`).

## 0. Evidence provenance

| Item | Identity | Role |
|---|---|---|
| RTL under test | `193b8f8` | the only RTL SHA for M4 evidence (later commits on `m4-ts` change docs only) |
| GDS run 49095060778 | `193b8f8`, workflow_dispatch, default configuration | **sole primary evidence GDS**; all routed and SIGN-OFF entries come from this run |
| GDS run 49096548784 | `8d216cc` (docs-only diff from `193b8f8`: isa.md, m4_report.md, verification.md) | **reproducibility evidence only**; not a sign-off candidate and not a replacement |
| M3 reference | GDS run 49013951548 at `5273005` | approved, immutable comparison baseline |

Reproducibility: the artifact hashes of the two GDS runs (GDS, LEF, netlists, SDF, SPEF,
reports) are compared file by file. Every difference is listed with its cause. Expected
non-deterministic metadata (timestamps, run paths, host names) is identified as such; any
other difference is OPEN until explained. Result: OPEN (runs in progress).

WSL results name the tested SHA (`git log -1` line in each log) and the tool versions (Yosys,
Z3, Icarus, cocotb, Verilator, Python). Sandbox and WSL results are reconciled item by item in
section 3.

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

At integer D both ends of the window are reached.

**Review decision 1:** the window is a **derived verification bound**, not the frozen
requirement, and is labelled so in isa.md §9.6 (informative). Its derivation there uses only
three existing rules:
1. the 2-flop synchronizer: the level is seen from cycle e + 2;
2. the divider phase: `wait` is satisfied 0 to `ceil(D) - 1` cycles later;
3. the capture rule: `in ts` executes `floor(D)` to `ceil(D)` cycles after that and samples
   the pre-edge TS.

Scope: no delay, no CTRL / restart / release during the window, and **no stall**. A stalled
`in ts` is evaluated from the completing retry: its capture is the pre-edge TS of that cycle,
checked exactly by `test_stalled_in_ts_samples_on_completion`, not against the window.

**OPEN:** the original frozen §4 wording and the T_TS_FRAC definition, until the original
source is recovered. Neither is reconstructed here, and the derived window is not a
specification clarification or an approved replacement: it is a verification bound only. The
frozen specification is unchanged; if the recovered text differs, the tests change only in
the window expression.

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

## 3. Verification (sandbox and WSL)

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
| Mutation, changed lines since `727f313` (`mutate.py --changed 727f313`, stage 1 incl. `test_ts_scenarios`) | PASS, 11 / 11 killed (pe_core 10, pe_engine 1), 0 survivors | `evidence/m4/mutation_m4_sandbox.txt` |
| Formal | see section 4 | |

### WSL run at `193b8f8` and reconciliation with the sandbox

Tested SHA: `193b8f80c02467a56e2918527d51ae56d3878362` (the regression log's first line and
`git log -1` in the tools log). Tools: Yosys 0.33 (2584903a060), Z3 5.5.0, Icarus Verilog 12.0,
Verilator 5.020, Python 3.12.3, cocotb 2.1.0, WSL2 kernel 6.18.58.1. Sandbox: YoWASP Yosys 0.71
for formal and synthesis, same Python flow. The RTL is the same in both: `src/` last changed in
`ba0145f`, and every later commit up to `193b8f8` touches verification, host, playground or
docs only.

Commands:
```
bash verif/baseline/run_baseline.sh            # regression incl. formal, lint, yosys_check
python3 verif/mutation/mutate.py --changed 727f313 --results results_m4_wsl.json -j 4
```

| Item | WSL `193b8f8` | Sandbox | Reconciled |
|---|---|---|---|
| Regression (`run_baseline.sh`, 18 steps) | PASS, failures 0 | the same steps PASS individually | VERIFIED |
| golden_manifest, model_tests, model_pytest | PASS | PASS (100 / 100) | VERIFIED |
| lockstep_n3, lockstep_n4, random_n3_100x4000 | PASS (111 s, 125 s, 109 s) | PASS (40 / 40 each) | VERIFIED |
| tt_top_spi, spi_timing, host_driver | PASS | PASS (10 / 10, 10 / 10) | VERIFIED |
| examples 01..05, playground_xcheck | PASS | PASS (521 scenarios, 0 mismatches) | VERIFIED |
| formal (14 steps) | PASS, 1654 s | PASS | VERIFIED, same verdict on every step (section 4) |
| lint (Verilator `-Wall`), yosys_check | PASS | PASS | VERIFIED |
| Mutation `--changed 727f313` | 11 / 11 killed, 0 survived, 0 invalid | 11 / 11 killed | VERIFIED: the same 11 mutants (file:line:col), all killed in both |

Evidence: `evidence/m4/regression_wsl_193b8f8.txt`, `formal_wsl_193b8f8.txt`,
`mutation_wsl_193b8f8.txt`, `tools_wsl_193b8f8.txt`; sandbox `formal_sandbox_m4.txt`,
`mutation_m4_sandbox.txt`.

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

| Check | Sandbox | WSL `193b8f8` |
|---|---|---|
| host_spi, engine, core, engine_exec_any, core_exec_any (BMC + k-induction) | PASS; core induction 1376 s | PASS, proved for all time at the same depths; core induction 335 s, core_exec_any 684 s |
| cover_exec_any, cover_engine (incl. 3 `in ts` covers), cover_core, cover_irq, cover_ts (4 covers) | PASS | PASS, at the same depths (6, 8, 14, 14, 12 cycles) |
| ts_same_structural (F_TS_SAME), ts_fanout_structural, host_bus_structural | PASS | PASS |
| compat_equiv | PASS with the timestamp value tied off (7989 / 7989); see the scope finding below | PASS, tied off, 185 s |
| F_IN_TS sensitivity (RTL leg `ts >> 1`) | FAIL as expected at step 0 | not part of the regression (sandbox check) |

Run times differ by tool build and host; the depths and verdicts are identical.

The compatibility result is not unrestricted initial-state equivalence: it holds with the
engines' timestamp value tied off, within the scope accepted in the review (section 4).

Evidence: `evidence/m4/formal_sandbox_m4.txt`, `evidence/m4/formal_wsl_193b8f8.txt`.

### Compatibility scope finding (flagged for review)

IN source 7 changes meaning in Step 3b: it returned 0 in Step 1 and Step 3a / 3c, and now
returns TS, as frozen. The frozen 6.1 constraints already exclude IN source 7 from every
host-written word (WR_IMEM, EXEC). But instruction memory is not reset, so a power-up word
can hold it. The equivalence proof starts from arbitrary matched states, and in such a state
the two cores now really differ: Step 1 shifts 0, M4 shifts TS. The unmodified proof leaves
144 cells unproven, all on that data path (n_isr, ISR, RX data).

What is proven now:
1. **Unbounded equivalence with the timestamp value tied off.** The gate side reads a copy of
   `pe_core.v` in which only `.ts (ts_q)` becomes `.ts (16'h0)` (the script checks that
   exactly one line changed). M4 then equals Step 1 under 6.1: 7989 / 7989 proven, every
   compared output matched.
2. **The timestamp's only way into engine state.**
   - `ts_fanout_check.py`: the `ts` port is read by exactly one cell, the IN source `$pmux`.
   - F_IN_TS: that path changes ISR / RX data exactly as an IN with source 7 defines.

Together: under 6.1, M4 behaves exactly like Step 1 except for the value an IN source 7
instruction shifts in. Host-written programs cannot contain one, so in practice there is no
difference. The single remaining case is an engine enabled while its instruction memory still
holds power-up contents that happen to encode IN source 7. Then Step 1 shifts 0 and M4 shifts
TS; both are garbage-in cases.

**Review decision 2: accepted** as the Step 3b compatibility scope. §6.1 is unchanged: no
"imem loaded before enable" contract is added, since that would be a new environmental
contract needing its own specification decision.

**Residual difference (documented, accepted):** an engine enabled while its instruction memory
still holds power-up contents that encode IN source 7 shifts in TS on M4 and 0 on Step 1. No
other difference exists under 6.1, by items 1 and 2 above.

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

## 5a. GDS runs at the default configuration: no layout (OPEN, blocking)

Both M4 GDS runs were stopped by GitHub's 6-hour job limit inside the first detailed-routing
step. Neither produced a layout, so there is no routed result and no SIGN-OFF entry from them.
Evidence: `evidence/m4/gds_timeout_analysis.txt` (extract of the three job logs; full-log
SHA-256: M3 `f1ac9a77...`, M4 primary `e2c722a4...`, M4 repro `053714dd...`).

| Item | M3 run 49013951548 | M4 run 49095060778 (and 49096548784) |
|---|---|---|
| Instances at global placement | 38,591 | 39,099 (+1.3 %) |
| Utilization at global placement | 46.65 % | 47.23 % |
| Routability inflation | budget of 30 % used up (+29.30 %) | budget used up (+29.97 %) |
| Placement HPWL | 1,896,340 µm | 2,141,117 µm (+12.9 %) |
| Global-route wirelength | 3,249,057 µm | 4,868,078 µm (+49.8 %) |
| Global-route usage Metal2 / Metal3 / Metal4 | 58.0 / 76.9 / 11.0 % | 79.0 / 92.3 / 33.0 % |
| Global-route overflow (total) | 0 | 27,185 (Metal3 26,754) |
| Detailed routing, iteration 0 violations | 22,374 | 74,331 |
| Detailed routing to 0 violations | iteration 8, 40 min | 776 left after iteration 23 (5 h 39 min); 671 after iteration 24 in the repro run; timeout |

Root cause: routing congestion, not a functional or timing failure. Timing repair found no
setup violation and the same hold-buffer count as M3. The M3 placement was already at the
routability limit: the placer spent its whole 30 % inflation budget. The +1.3 % instances
then pushed global routing past capacity on Metal3. Detours raise the wirelength by 50 %, and
detailed routing then converges too slowly to finish in 6 hours. The timestamp logic itself
is small (+32 FF, about 500 cells); the step is a non-linear routability cliff.

Reproducibility: the two runs report identical numbers at every step (placement HPWL,
global-route wirelength and overflow, and the violation count after each of detailed-routing
iterations 0 to 23). The flow is deterministic, so an unchanged rerun would time out the same
way. The planned file-by-file artifact hash comparison cannot be done, because neither run
produced artifacts.

Decision requested (physical configuration): see the proposal in the review message; no
configuration is changed on `m4-ts` without approval.

## 5b. Approved placement-density experiments

Section 5a is kept as historical evidence of the original default-density failure (runs
49095060778 and 49096548784, analysis commit `383b751`).

Approved at review: two isolated experiments, run in parallel. In each, the RTL is exactly
`193b8f8` and the only change is one `src/config.json` line. The toolchain, PDK, every other
configuration value and the source tree are unchanged (`git diff --stat 193b8f8 <branch>`:
`src/config.json`, 1 line). `m4-ts` and M3 are not modified.

| Branch | Commit | PL_TARGET_DENSITY_PCT | GDS run | Result |
|---|---|---|---|---|
| `exp-m4-d55` | `7b674ee` | 55 | 49138494915 | gds, precheck, gl_test PASS; selected candidate (below) |
| `exp-m4-d50` | `8079772` | 50 | 49138484187 | FAIL: 1 hold violation at nom_fast_1p32V_m40C (sign-off); precheck and gl_test not run |

Results (`evidence/m4/density_experiments_analysis.txt`, extract of the job logs):

| Item | M3 49013951548 (60) | M4 49095060778 (60) | M4 d55 49138494915 | M4 d50 49138484187 |
|---|---|---|---|---|
| Utilization at global placement | 46.65 % | 47.23 % | 47.23 % | 47.23 % |
| Routability inflation | +29.30 % | +29.97 % | +29.97 % | +29.97 % |
| Placement HPWL | 1,896,340 µm | 2,141,117 µm | 2,128,469 µm | 2,113,998 µm |
| Global-route wirelength | 3,249,057 µm | 4,868,078 µm | 4,664,016 µm | 4,653,799 µm |
| Global-route usage Metal3 | 76.92 % | 92.25 % | 89.73 % | 88.21 % |
| Global-route overflow (total) | 0 | 27,185 | 18,841 | 15,006 |
| Detailed routing iteration 0 | 22,374 | 74,331 | 51,132 | 46,788 |
| Detailed routing, first pass to 0 violations | iteration 8, 38 min | not reached (776 after iteration 23) | iteration 21, 1 h 45 min | iteration 12, 53 min |
| Detailed routing, all passes | 62 min (4 passes) | timeout | 2 h 47 min (3 passes) | 1 h 12 min (3 passes) |
| gds job | 2 h 35 min | timeout 6 h | 4 h 48 min | failed at 2 h 38 min |
| Setup violations (3 corners) | 0 | n/a | 0 | 0 |
| Hold violations (3 corners) | 0 | n/a | 0 | **1 (fast corner)** |
| Magic DRC, LVS, antenna | PASS | n/a | PASS | PASS |
| Max slew / max cap checker warnings | slew: slow, typ; cap: all 3 | n/a | slew and cap: all 3 corners | slew and cap: all 3 corners |
| precheck, gl_test | PASS | n/a | PASS | not run |

**Selection: d55** (`exp-m4-d55`, `7b674ee`, run 49138494915) is the only configuration that
passes the CI sign-off: gds, precheck and gl_test; 0 setup and 0 hold violations at all three
corners; Magic DRC, LVS and antenna PASS. d50 routes faster but fails the hold check at the
fast corner, so it does not qualify. d55 is the selected candidate and becomes the M4 evidence
configuration once the rest of the selection rule is met (OPEN):
- exact per-corner slack, slew / cap / fanout counts, area, power, utilization and wire
  length from its `metrics.json` (the job-log tables are truncated); d55 reports slew
  warnings at all 3 corners where M3 had 2, to be quantified;
- the SDF full suite at fast, typical and slow on its routed netlist and SDFs;
- the pin-11 consensus check on its netlist.

Review decision: d55 is accepted as the selected M4 physical candidate; d50 is rejected
(hold violation). M4 is not SIGN-OFF until the metrics, SDF, consensus and reproducibility
evidence below is complete and reviewed.

Outstanding for d55 (OPEN):
1. Exact per-corner setup and hold slack, slew / cap / fanout counts, area, power,
   utilization and wire length from `metrics.json`, compared against M3. The rise in
   slew / cap warnings (all 3 corners, against slew at 2 and cap at 3 corners in M3) is to
   be explained by severity and distribution; a warning count alone is not a violation.
2. The SDF full suite at fast, typical and slow on the d55 routed netlist and SDFs.
3. The routed pin-11 consensus check on the d55 netlist, with the negative control.
4. The reproducibility build (run 49199227948, `7b674ee`), compared file by file.
5. The M3 matched-density reference (run 49199213672, `exp-m3-d55` `65df285`), comparative
   only.

### 5b.1 Reproducibility run and M3 matched-density reference (job logs)

- **d55 reproducibility, run 49199227948** (`7b674ee`): gds, precheck and gl_test PASS. The
  62 key log lines (placement HPWL, global-route wire length and per-layer congestion, the
  violation count after every detailed-routing iteration, the sign-off checker results) are
  identical to the primary run 49138494915; the only differences are the wall-clock times
  printed on 8 checker lines (`evidence/m4/repro_d55_keyline_diff.txt`). The file-by-file
  artifact hash comparison stays OPEN until the artifacts are downloaded.
- **M3 matched-density reference, run 49199213672** (`65df285`, comparative only): gds,
  precheck and gl_test PASS; utilization 46.65 %, HPWL 1,879,620 µm, global-route wire
  length 3,352,456 µm, Metal2 / 3 / 4 at 59.57 / 76.54 / 13.30 %, **0 overflow**; detailed
  routing 0th iteration 24,424, done in 61 min; no setup or hold violations; DRC and LVS
  clean; slew and cap warnings as in M3.
- Conclusion: at the same density 55, M3 has 0 overflow and Metal3 at 76.5 %, M4 has 18,841
  and 89.7 %. The congestion comes from the M4 logic change, not from the configuration.

### 5b.2 d55 sign-off evidence (WSL and artifacts)

Netlist under test: d55 `final/nl` SHA-256 `a47ef443c124...` (run 49138494915), identical in the
reproducibility run.

| Item | Result | Evidence |
|---|---|---|
| Pin-11 consensus, routed d55 netlist | **PASS**: pad = OR3(PIN_EN&R, ~PIN_EN&E, R&E) through buffers only | `evidence/m4/consensus_structural_routed_d55.txt` |
| SDF full suite, 3 corners | **11 / 11 tests PASS** at fast, typ and slow | `evidence/m4/sdf_d55_wsl/` |
| Mandatory pin-11 handover pass | **0 glitches** at all 3 corners | same |
| Diagnostic pass (sequences outside the documented one) | 2 sub-clock pulses on uo_out[6] at all 3 corners (0.24 / 0.44 / 0.85 ns); **root cause found: documented function hazard** of a write that changes PIN_EN and POL together (below); M3: 0 by path delays | same, `evidence/m4/pin11_diag_d55/` |
| Runner RESULT | **PASS** with the fixed runner (`3db04fc`): selftest exit 0, all passes exit 0 (`run_gl_sdf_full_3db04fc.txt`); the first run printed FAIL only through the runner bug below | `evidence/m4/sdf_d55_wsl/` |
| Reproducibility, file by file | 1,017 common files: 687 identical; **0 content differences**; 19 GDS / SPEF / SDF differ only in their date fields; the other 311 differ only in run metadata (below) | `evidence/m4/repro_d55_hash_compare.txt`, `repro_d55_classify.txt` |
| Routed comparison against M3 | below | `docs/routed/m4_d55_vs_m3.md` |

**Runner bug (fixed).** `run_gl_sdf.sh` wrote `[ $P_ONLY = 1 ] || echo "selftest exit $?"`:
`$?` there is the status of the `[ ]` test on the same line, so a full run always reported
`selftest exit 1` (introduced with `PASSES_ONLY` in `6098ed0`, after the M3 full run, which
reported `selftest exit 0`). The self-test itself passed (2 / 2, injected 1 ns pulse
reported; `selftest.txt` is byte-identical to M3's). Fixed: the exit code is taken right after
`make`. A full rerun with the fixed runner is pending.

**Diagnostic pulses: root cause.** Gate-level waveform of both pulses (fast corner, `GL_DUMP`
window, `evidence/m4/pin11_diag_d55/trace.txt`): one IRQ_CFG write clears PIN_EN
(`pin11_lock` 1 to 0) and POL (`irq_cfg_q[5]` 1 to 0, so R = IRQ_OUT xor POL 1 to 0) in the
same clock, while the engine value E stays 1. The output is 1 before (PIN_EN = R = E = 1) and
1 after (PIN_EN = R = 0, E = 1), but the two inputs change together: `p11_r` and `p11_c` (R&E)
fall at +400 / +440 ps, `p11_e` (~PIN_EN&E) rises at +700 ps, so the OR output is low for
about 260 ps (240 ps at the pad). This is a function hazard of a two-input change, which no
logic cover removes, and it is the case `isa.md` §9.5 already names ("one write that changes
PIN_EN and POL together") and excludes from the pulse-free handover procedure; the diagnostic
test exercises it on purpose (case (b), `test_irq_pin11_diag_via_spi`). The consensus term
(PIN_EN change with R = E stable) is unaffected and the mandatory pass is clean. M3's 0 pulses
in the same test came from its path delays, not from a guarantee. Classification: documented
behaviour of an unsupported sequence; no design change.

**Reproducibility classification** (`verif/physical/compare_repro.py`, run on WSL over both
runs' full artifacts): GDS (final, KLayout, Magic, submission) equal record by record after the
BGNLIB / BGNSTR dates; SPEF and SDF equal without their date lines; no file is CONTENT. The
other differing files are run metadata: `runtime.txt` and `*.process_stats.json` (run times),
`# <date>` comment lines in `resolved.sdc` and OpenROAD logs, the random `tmp/<id>.bb.v` black-box
paths (and the lint / json-header files that name them), Magic `timestamp` lines (`.mag`,
`.ext`), the workflow URL in `commit_id.json`, line order of parallel log output (`flow.log`,
`yosys-synthesis.log`; the synthesized netlist is identical), test durations in `results.xml`,
and `metrics.json` / `metrics.csv`, whose first difference is `global_route__fastroute__initial_rsmt_s`
(a run time in seconds). Full key-by-key `metrics.json` comparison (`evidence/m4/repro_d55_metrics_keys.txt`): 10 keys
differ, all run times (nine `global_route__fastroute__*_s` stage times and
`dpl__legalize__runtime`); every design metric is identical. The gate-level test waveform `tb.fst`
(`verif/physical/compare_fst.py`, `evidence/m4/repro_d55_tbfst.txt`): same size, 8 differing
bytes, all inside the simulator run date in the FST header ("Sun Dec 13 21:57:28 2026" against
"Mon Dec 14 06:21:26 2026"); equal byte for byte with that date blanked: **TIMESTAMP-ONLY**.
Its `results.xml` differs only in timestamps, host name, wall times and the cocotb random
seed, which the gate-level tests do not use.

**Routed metrics against M3** (`docs/routed/m4_d55_vs_m3.md`; M3 at density 60, d55 at 55):
instances 43,227 to 43,594; cell area 592,775 to 598,803 µm²; utilization 49.06 to 49.56 %;
routed wire length 2,524,834 to 3,171,498 µm (+25.6 %); DRC, LVS, antenna 0; setup slack
fast / typ / slow +21.02 / +18.02 / +12.93 to +21.03 / +16.53 / **+6.74** ns; hold slack
+0.033 / +0.213 / +0.537 to **+0.001** / +0.200 / +0.540 ns; no setup or hold violation.
Max-cap pins 80 to 262 (all corners), max-slew pins at slow 219 to 717, typ 24 to 126, fast 0
to 15; max-fanout 60 to 42. The new cap / slew nets are mainly the host decode fan-out
(`h_addr`, `h_cmd`, `h_data` to configuration, instruction-memory and debug registers), which
is consistent with the longer, detoured routing. They are checker warnings (precheck PASS),
not sign-off errors; their severity per net is in 5b.3.

### 5b.3 Per-net severity of the slew / cap / fanout warnings (d55)

`verif/physical/drv_severity.py` maps each violating pin of the flow's `checks.rpt` (run
49138494915) to its net and driver with the final netlist; its counts equal the flow's
(slew 717 / 126 / 15, cap 259 / 259 / 262, fanout 42 at slow / typ / fast).
`verif/physical/drv_through.tcl` (OpenSTA `4cce1fa`, final netlist + nom SPEF + run SDC,
propagated clock; it reproduces the flow's worst slacks +6.739 / +16.527 / +21.033 setup and
+0.540 / +0.200 / +0.001 hold) gives the worst slack of every path through those nets.
Evidence: `evidence/m4/drv_severity_d55.txt`, `evidence/m4/drv_through_slack_d55.txt`.

| | slow | typ | fast |
|---|---|---|---|
| Slew: nets, worst value / limit | 152, x2.66 (10 nets above x2) | 40, x1.74 | 8, x1.18 |
| Capacitance: nets, worst value / limit | 259, x2.11 | 259, x2.11 | 262, x2.13 |
| Fanout: nets, worst value / limit | 42, x1.75 (14 / 8) | same | same |
| Clock nets among them | 0 | 0 | 0 |
| Worst setup slack through them | +6.739 | +16.527 | +21.033 |
| Worst hold slack through them | +1.305 | +0.624 | +0.265 |

Distribution: the nets are mainly the host data, address and engine-select fan-out
(`h_data`, `h_addr`, `h_eng`), reset fan-out, the timestamp bus to the engines and the debug
read-out, plus tool-made buffer nets on them (consistent with 5b). No clock net is affected.
The worst setup path of the design runs through such a net (+6.739 ns at slow); every hold
path through them has at least +265 ps; the design's minimum hold (+0.001 ns, fast) is on a
path that does not touch them. Where a slew exceeds the library table range the delay is
extrapolated; the setup margin on those paths is at least 6.7 ns. Classification (accepted at
review): documented flow warnings, with the residual risk retained. Positive timing slack on
the affected paths is not electrical compliance: the slew, capacitance and fanout limits are
still exceeded on these nets. For comparison,
the M5 implementation R1c-g has 46 / 5 / 0 slew nets and 63 / 64 / 70 cap nets
(`evidence/m5/r1cg_run/drv_severity.txt`).

### 5c. Routing-headroom risk for M5

The numbers are from the job logs (global-route congestion report and detailed-routing
progress).

| Item | M3 (60) | M4 d55 (selected) | Limit / note |
|---|---|---|---|
| Metal2 usage | 57.97 % | 78.18 % | |
| Metal3 usage | 76.92 % | **89.73 %** | the binding layer |
| Metal4 usage | 10.95 % | 29.73 % | far from full |
| Global-route overflow edges | 0 | **18,841** (Metal3 18,583, Metal4 196, Metal2 62) | detailed routing has to repair these |
| Detailed routing, all passes | 62 min | 2 h 47 min | |
| gds job | 2 h 35 min | 4 h 48 min | **80 % of the 6 h GitHub limit** |
| Slew / cap checker warnings | slew 2, cap 3 corners | slew and cap at all 3 corners | quantified once metrics.json is in |

What the data shows:
- **Sensitivity:** M4 added about 1.3 % instances (the timestamp, +32 FF) to M3 and moved
  Metal3 from 76.9 % to 92.3 % and overflow from 0 to 27,185 at the same configuration.
  The design is past the point where routing cost grows in proportion to logic.
- **The density lever is spent:** 55 recovered about 2.5 points of Metal3 and 31 % of the
  overflow; 50 routes faster but fails hold at the fast corner; the placer's 30 %
  routability-inflation budget is used up in every run.
- **The load is on Metal3:** Metal4 stays at about 30 %; the shortage is on one layer,
  not on all routing resources.
- **Runtime:** at 4 h 48 min, d55 leaves about 1 h 12 min of the 6 h limit. Based on the
  M3 to M4 step, an M5 increase of a similar size (about 1 % of instances) would likely
  bring d55 back to the density-60 condition: Metal3 above 92 %, overflow above 27,000,
  detailed routing past the limit.

Follow-up measurement (`docs/m5_headroom.md`): in the IHP sg13cmos5l tech LEF at the pinned
PDK, Metal3 is the **only horizontal signal-routing layer** (Metal2 and Metal4 are vertical;
routing range Metal2 to Metal4). The overflow is horizontal (max H 16, max V 1), so
global-route layer adjustment cannot move it onto Metal4: that option is not feasible.

Assessment: **high risk.** M5 cannot add even a small amount of logic at 8x4 with the
current configuration and still be expected to route inside the GitHub limit. Options, each
needing a separate decision before M5: (a) reduce logic elsewhere to fund M5 additions,
(b) more tiles, (c) flow settings that shift load from Metal3 to Metal4 (shown infeasible in
`docs/m5_headroom.md`: Metal4 is vertical). The M3
matched-density reference (5) gives a second data point for how much of the change comes
from the configuration rather than the logic.


Selection rule: completing detailed routing is not enough. A configuration qualifies only if
it passes every applicable physical sign-off check: DRC, LVS, antenna, setup and hold at all
three corners, slew / cap / fanout, precheck and the gate-level test, plus the SDF full suite
and the pin-11 consensus check on its netlist. For each run, congestion, utilization,
wirelength, timing and area are recorded.
- One qualifies: it becomes the M4 evidence configuration.
- Both qualify: their physical and timing results are compared, and the reason for the
  choice is recorded.
- Neither qualifies: M4 stays OPEN, and the next experiment is proposed separately.

After selection:
1. **Primary evidence:** the qualifying M4 run becomes the sole primary M4 GDS evidence.
2. **Reproducibility:** a separate run at exactly the same configuration, compared file by
   file; unexplained differences stay OPEN.
3. **Matched-density reference:** the approved M3 source `5273005` (the source of run
   49013951548), plus the same single `PL_TARGET_DENSITY_PCT` line, built as comparative
   evidence only. It does not replace or change M3's approved evidence or status.
   Provenance checked before launch: `5273005` has the same `src/`, `info.yaml` and
   `.github/` as the approved RTL `0a80e6b` and the report commit `727f313`, and the same
   `src/config.json` and workflow as M4 `193b8f8`.

## 6. Open items

- **WSL:** done, PASS at `193b8f8` (section 3); `verif/mutation/results_m4_wsl.json` has the
  same 11 mutant ids and statuses as the sandbox `results_m4.json`.
- **M4 GDS:** d55 selected (run 49138494915, section 5b); routed comparison against M3, SDF
  full suite, pin-11 consensus and reproducibility done (5b, 5b.1, 5b.2).
- **Slew / cap / fanout severity per net:** analysed (5b.3), accepted as documented flow
  warnings; residual risk retained (the limits are still exceeded; positive slack is not
  electrical compliance).
- **`tb.fst` reproducibility:** done, TIMESTAMP-ONLY (5b.2).
- **Frozen §4 latency-bound wording and T_TS_FRAC: OPEN.** Not reconstructed; kept open
  until the original source is recovered (section 1). The derived bound is a verification
  bound only, not a specification clarification.
- **Carried forward:** silicon T_IO / t_dcd / t_su, F_H_STABLE wording, Experiment 3 (M5).

## 7. Closure decision (review, Dec 18, 2026)

| Item | Decision |
|---|---|
| M4 physical implementation | **Approved for milestone closure on d55**: `exp-m4-d55` (`a8802eb`, before the history rewrite `7b674ee`), GDS run 49138494915 |
| `tb.fst` reproducibility (5b.2) | accepted as timestamp-only variation |
| Slew / cap / fanout warnings (5b.3) | accepted as documented flow warnings; residual risk retained; positive slack is not electrical compliance |
| §4 wording and T_TS_FRAC (section 1) | **OPEN**; not reconstructed; the derived bound is not promoted to a specification clarification |
| CI references | the original run ids in this report are kept unchanged |
| History rewrite | commit SHAs in this report are pre-rewrite values; the old-to-new map is kept in `docs/evidence/history_rewrite/commit-map.txt` |
| Protocol additions (`protocols-c`) | reviewed separately (`docs/protocols_c_report.md`); not part of the M4 physical sign-off |

No RTL, SDC, configuration or physical-flow change was authorized by this review.

