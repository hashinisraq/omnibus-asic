# Final validation

The final state of Omnibus: what was built, on which commit, and what every check returned.
Every number below comes from the runs listed here; the raw results are in
[evidence/final/](evidence/final/) and the CI log comparisons in
[evidence/m5/confirm_gds/](evidence/m5/confirm_gds/).

## 1. Final design and commits

| Item | Value |
|---|---|
| Design | R1c-g implementation, frozen at review on Dec 19, 2026 ([freeze_report.md](freeze_report.md)) |
| Design inputs | `src`, `test`, `info.yaml`, `.github`, `model` and `programs` identical to the freeze tag `freeze-r1cg` (`8339061`); `src` identical to the evidence-of-record commit `1636d01` (tree `7816e5f`) |
| Final verification commit | `5a9a017` (regression, coverage, mutation simulation), `3f52833` (mutation formal stage; only `verif/mutation/mutate.py` and a resume script differ from `5a9a017`) |
| Evidence of record (physical) | CI run 49976671319 (freeze) |
| Final CI builds | runs 50646823034 (`5a9a017`) and 50720909895 (`3f52833`): gds, precheck, gl_test and viewer green, design identical to the record run (section 3) |

After the freeze only verification code and documentation changed: two directed lockstep tests
and fixes to the mutation tool (section 4). Nothing that goes into the chip changed.

## 2. Regression of the final commit

`verif/baseline/run_final.sh 5a9a017` and `verif/baseline/run_final_extra.sh 5a9a017`, WSL
(Ubuntu 24.04; Yosys 0.33, Z3 5.5.0, Icarus 12.0, Verilator 5.020, cocotb 2.1.0, sigrok-cli
0.7.2), each in a detached throwaway worktree of the exact commit.

| Check | Result |
|---|---|
| Golden manifest | 54 programs, 684 words, sha256 `cf7d6de1...` |
| Golden model tests | 46 protocol and feature tests pass; pytest 117 passed; Batch C models 17/17 |
| RTL lockstep, 3 engines | 43 / 43 tests, 0 mismatches |
| RTL lockstep, 4 engines | 43 / 43 tests, 0 mismatches |
| Constrained random | 100 seeds x 4,000 cycles, 0 mismatches |
| Full chip over SPI | 10 / 10; SPI timing tests pass |
| Host driver | 10 / 10 |
| Examples | 5 / 5 |
| Playground cross-check | 521 scenarios, 445,021 clocks, 0 mismatches against the Python model |
| Lint, Yosys check | pass |
| Independent decoding (sigrok) | 28 of 31 cases decoded and matched, 3 decoder limits, 0 failed |
| Formal suite | 13 of 14 pass; `compat_equiv` fails (Gate A qualification, below) |
| R1c-g proofs | instruction-memory proof PASS; negative controls 10 / 10 killed; engine equivalence with the reference memory, N = 3 and N = 4, PASS; `compat_r1cref` PASS |
| Code coverage | `pe_core` line 58 / 58, branch 46 / 46, toggle 92.6 %; `pe_engine` line 111 / 112, branch 90 / 90, toggle 95.6 %; debug port toggle 96.1 % |
| Mutation testing | 200 mutants: 183 killed, 15 survived, 2 invalid; **92.4 %** of the 198 valid mutants; every survivor passes all formal proofs and has no visible effect ([survivors.md](../verif/mutation/survivors.md)) |

`compat_equiv`: the log is now captured (`evidence/final/wsl_5a9a017_formal_coverage_mutation/formal_logs/compat_equiv.log`).
Yosys has no SAT model for the 96 `$dlatch` cells of the instruction memory, so the 96
instruction-word bits stay unproven (`6117 / 6213` cells proven). The same equivalence with a
reference flip-flop memory (`compat_r1cref`) and the R1c-g memory proofs pass. This is the
Gate A limitation; the qualification stays as recorded in the freeze report.

## 3. Final CI builds

Each gds run is compared with the evidence-of-record run 49976671319 from the job logs, without
changing anything: the 3,678 OpenROAD INFO / WARNING lines (runtimes, memory figures and
temporary file names masked), the 16 checker, DRC, LVS and timing result lines, and the warning
counts.

| Run | Commit | Result |
|---|---|---|
| 50495310645 | `e411379` | all equal; gl_test 10 / 10 |
| 50646823034 | `5a9a017` | all equal |
| 50720909895 | `3f52833` | all equal; gl_test 10 / 10 |

Frozen physical figures (from the record run, unchanged in every build): utilization 41.58 %,
38,246 cells, 1,719 flip-flops, 1,552 latches, 96 clock gates; setup slack +11.026 / +12.949 /
+14.103 ns and hold slack +0.580 / +0.269 / +0.068 ns (slow / typ / fast); DRC, LVS and antenna
clean; precheck passed; 2 lint warnings (`PINMISSING` VDD / VSS on the `lgcp_1` instance, freeze
open item). Details in [freeze_report.md](freeze_report.md) section 2.

## 4. What changed after the freeze (verification only)

- **Two directed lockstep tests**, added because the final mutation run showed two paths no test
  drove (the RTL was correct in both, it agrees with the model and with a reference):
  `test_linecode_can_tx_stuff` (CAN-style bit stuffing by the line coder on TX, against
  `protocols.can_stuff`) and `test_pin_index_wraps_mod20` (pin indices modulo 20 with
  IN_BASE 31). Lockstep went from 41 to 43 tests.
- **Mutation tool fixes** (`verif/mutation/mutate.py`): stage 2 runs `test_random_pins` at its
  default seeds (at 40 seeds its coverage-closure assertion fails on the unmutated design too);
  a stage-1 timeout is retried before it counts as a hang, and a mutant that never elaborates is
  invalid; `compat_equiv` cannot count as a kill; the formal stage runs in parallel and records a
  proof timeout as inconclusive. Details in [survivors.md](../verif/mutation/survivors.md).
- **Final validation scripts**: `verif/baseline/run_final.sh`, `run_final_extra.sh`,
  `run_mutation_resume.sh`.

The earlier coverage and mutation figures (line 99-100 %, branch 97-100 %, 180 of 194 mutants)
were measured on the RTL before the latch instruction memory; they are superseded by section 2.

## 5. Open items

Unchanged from [freeze_report.md](freeze_report.md) section 4 (items 1 to 14): the six Gate C
findings; the `equiv_engine_ref.sh` default-SHA finding (not fixed; the runs above pass the
rewritten SHA `a8802eb` explicitly); §4 / `T_TS_FRAC` (no reconstruction); the +68 ps fast-corner
hold margin; the `lgcp_1` PDK exclusion-list issue; the PIN_EN + POL handover hazard; slew / cap /
fanout warnings as documented flow warnings (positive slack is not electrical compliance); Gate A
as a qualified pass; the instruction memory not reset at power-up. None is closed or reclassified
here. For item 13 the missing `compat_equiv` log now exists (section 2); the qualification itself
stays.
