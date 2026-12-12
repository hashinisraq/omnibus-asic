# M2 report: verification and documentation closure

Branch `m2-closure`, based on `main` 8d486d9 (Step 3a, da51205, plus M1 documents). The RTL
in `src/` is unchanged from da51205: M2 changed tests, the model and JS model (divider
clarification), formal harnesses, scripts and documents only. Step 3a run 48817588543
remains the approved physical reference.

Status: all M2 items below are IMPLEMENTED and VERIFIED, except the items marked OPEN, which
need silicon. Requested: M2 closure review.

## 1. Final evidence

| Evidence | Commit | Result | File |
|---|---|---|---|
| Full regression | a0f6dde | 17 / 17 PASS, 0 failures (formal 1058 s) | `m2_results/m2_regression_final.txt` |
| Full regression | fa206e9 (G3) | 16 / 16 PASS (formal 899 s, native Yosys) | `m2_results/m2_regression_g3_fa206e9.txt` |
| Formal suite incl. G2 covers | da52c3d | 11 / 11 PASS on native Yosys (WSL): core induction 354 s, core_exec_any 431 s, cover_core 107 s, compat_equiv 226 s | `m2_results/m2_formal_final.txt` |
| Mutation, changed lines (fresh run) | adfb820 RTL = da51205 RTL | 160 mutants: 147 killed, 12 survived, 1 invalid; identical, mutant for mutant, to the committed `results_changed.json` | `m2_results/m2_mutation_fresh.txt`, `results_changed_fresh.json` |
| Gate-level SDF, full suite, 3 corners | a0f6dde, netlist / SDF of run 48817588543 | 6 / 6 tests PASS at fast, typ, slow; 0 glitches in 378 output transitions per corner; monitor self-test PASS. Input sha256 (provenance.txt) identical to the recorded run 48817588543 files: netlist add562af..., SDF fast 9c4e8233..., typ 3c241fe9..., slow 3d7cdd1f... | `m2_results/gl_sdf_run.txt`, `gl_sdf_out.zip` |

Regression steps at a0f6dde, in order:
- golden_manifest, model_tests, model_pytest;
- lockstep_n3, lockstep_n4, random_n3_100x4000;
- tt_top_spi, spi_timing, host_driver;
- examples 01 to 05;
- playground_xcheck;
- formal, lint.

## 2. Mutation testing (G1)

| Score | Value | Threshold 92.8 % |
|---|---|---|
| Raw: killed / valid | 147 / 159 = **92.45 %** | below; reported as required |
| Standard (proven-equivalent mutants excluded) | 147 / 147 = **100 %** | met |

All 12 survivors are proven equivalent by Yosys sequential equivalence at the `pe_core`
boundary (all 9 ports compared), at N = 3 (silicon).
- At N = 4, 83:11 and 86:30 are not equivalent. Both are killed by
  `test_release_only_engines_0_to_2` at N = 4.
- The two 305 mutants are proven with only the mutated engine output blacklisted. Its only
  consumer is guarded by `e_flag_we`.
- 24 logs: `verif/mutation/equiv_logs/`. Table and commands:
  `verif/mutation/survivors_changed.md`.

Coverage that was added after the first mutation run: the two BAD_CMD mutants (208:26,
208:84) are now killed by `test_exec_step_enabled_bad_cmd` and by the `FV_EXEC_ANY` proofs.

## 3. Formal (G2, G3, G8)

`verif/formal/run_formal.sh`. Runtimes in the sandbox (YoWASP Yosys 0.71, Z3 5.5.0); the WSL run on native Yosys is in section 1:

| Step | Kind | Result | Time |
|---|---|---|---|
| host_spi | BMC 6 + k-induction 6 (incl. F_HV_PULSE, F_H_STABLE proposed, F_FRAME_ONE) | PASS | 1 + 1 s |
| engine | BMC 3 + k-induction 3 | PASS | 8 + 7 s |
| core | BMC 2 + k-induction 2 (incl. F_HOST_EXCL) | PASS | 12 + 495 s |
| engine_exec_any | without the EXEC-while-disabled host rule | PASS | 2 + 17 s |
| cover_exec_any | EXEC / STEP to enabled engines, BAD_CMD | all reached | |
| core_exec_any | without the host rule | PASS | 12 + 500 s |
| cover_engine (G2) | stalled side-set denied; release + same-cycle drive; denied drive in a restart cycle; in a release cycle | all reached by step 4 | 27 s |
| cover_core (G2) | ALLOW grant creates a conflict over unchanged raw ownership; PIN_CONFLICT W1C vs present conflict; ERR W1C vs new PIN_DENIED | all reached (steps 8, 9, 12) | 48 s |
| compat_equiv (G3) | Step 3a core == Step 1 core under the 6.1 constraints, unbounded | 7993 / 7993 proven | 97 s |
| host_bus_structural (G3) | A1, A2, B1 (B2 on the routed netlist, run manually) | PASS | 35 s |

The core covers use a scripted host sequence: assumptions on the host bus at fixed cycles
after reset, with IMEM contents and pins free. A cover reached under extra assumptions is also
reachable in the unconstrained harness. Unconstrained, the search did not reach step 6 within
10 min.

G3 details and the C1 to C5 resolutions: [g3_formal.md](g3_formal.md). F_H_STABLE remains
PROPOSED (C3).

## 4. Simulation coverage and directed tests (G6, G7)

- G6: `test_push_drop_per_engine` checks the following, at N = 3 and N = 4:
  - each engine k < 3 sets only ERR[8 + k];
  - restarting engine k on its drop tick suppresses that bit;
  - restarting another engine on that tick does not;
  - engine 3 sets no ERR bit.
- G7: `test_random_pins` counts 47 required cross-coverage bins. All are hit at N = 3 and
  N = 4, and any hole fails the test. Counts are in `verif/coverage/pin_cross/`.

## 5. Gate level with SDF (G4)

[g4_sdf_glitch.md](g4_sdf_glitch.md):
- **Inputs:** Step 3a routed netlist and post-route SDF (sha256 recorded), IHP PDK e73adb40,
  Icarus 12.
- **Input transformations** (documented): the timing-check delayed nets are tied, so setup
  and hold are not simulated (they are covered by the signed-off STA); INTERCONNECT is folded
  into IOPATH.
- **Glitch monitor:** all 24 output bits; self-tested with an injected 1 ns pulse; an
  annotation check requires a clock-to-output delay above 0.
- **Result:** the full suite passes at all three corners with 0 glitches. Narrowest pulse
  about 133 ns; clock-to-output 1.06 / 1.52 / 2.34 ns.
- **Finding, fixed (test only):** an order dependency in `test_global_regs_via_spi`, where
  unwritten IMEM read as X at gate level (1ce223c).
- **Still to do:** IRQ routing handovers are added in Step 3c, and this run is repeated
  there.

## 6. SPI interface timing (G5)

[g5_spi_timing.md](g5_spi_timing.md):
- **Simulation:** every SCK / CS interval at its clock-term bound, with random phase and
  jitter, passes. Below-bound points are detected. The grid shows the bounds are sufficient,
  not tight.
- **Derived from post-route data:** the on-die T_IO share is 0.713 / 1.105 / 1.748 ns, and
  on-die t_dcd is at most 0.052 ns. This is a lower bound only.
- **Physical T_IO:** OPEN, needs silicon and the demo board. The inequalities and budgets
  are unchanged, and 2.5 MHz is not declared physically validated.

## 7. Model / spec clarifications and documentation

- **Divider semantics for an illegal EXEC / STEP to an enabled engine** (approved as a
  clarification): the divider advances as in any enabled cycle. A terminal-count tick in that
  cycle is consumed, so no program instruction issues and the delay does not decrement.
  - Recorded in `docs/isa.md` section 9.
  - Applied in `model/sim.py` and `playground/emu.js`.
  - Tested by `test_exec_enabled_keeps_tick_grid` in the model and
    `test_exec_step_enabled_bad_cmd` / `test_random_exec_enabled` in lockstep.
  - Proved by the divider and delay properties.
- **BAD_CMD for EXEC / STEP to an enabled engine:**
  - model, lockstep and full-chip tests;
  - the `FV_EXEC_ANY` proofs, whose only assumption is reset at start;
  - covers reached.
- **Documentation corrections D1 to D8 and D10 (b5764d3):** Step 1 routed numbers in isa.md
  sections 11 to 13, 30 MHz divider examples, title, test counts, the host docstring, and the
  `env -u OUT` fix.
- **README, `docs/verification.md`:** updated for every gap, with no em dashes.

## 8. Physical (reference and optional experiments)

- **M1:** CLOSED. Step 3a routed sign-off approved (run 48817588543); toolchain reproduction
  of Step 1 shown byte-identical.
- **Experiments** ([routed/experiments/README.md](routed/experiments/README.md)):
  - 1 INVALID;
  - 2 VALID, NOT ADOPTED;
  - 3 VALID, PREFERRED M5 CANDIDATE: fast hold +0.065 to +0.102 ns as achieved in that run;
    trade-offs in setup, slew and fanout; to be re-evaluated in M5.

## 9. Open items carried forward

| Item | Status | Where |
|---|---|---|
| Physical T_IO, physical t_dcd, host t_su | OPEN (silicon) | g5_spi_timing.md section 3 |
| F_H_STABLE frozen wording | PROPOSED (not recovered) | g3_formal.md |
| SDF run of IRQ pin-11 handovers | after Step 3c | g4_sdf_glitch.md |
| Experiment 3 re-evaluation on the integrated design | M5 | routed/experiments/README.md |
| Timing checks in gate-level simulation | covered by STA; Icarus 12 cannot evaluate them | g4_sdf_glitch.md |
| Yosys warnings "Range select out of bounds" from the helper function at `fv_core_props.vh:18` (pre-existing, no effect on results) | cleanup, M3 | verif/formal |

## 10. Commits on `m2-closure` (oldest first)

| Commit | Description |
|---|---|
| b5764d3 | documentation corrections D1 to D8, D10 |
| 42c5520, 565231b | mutation testing of the Step 1 + 3a logic (changed-lines mode), survivors analysed; table counts fixed |
| 4bd10da | BAD_CMD coverage; model divider fix; equivalence driver |
| 30badff | explicit divider semantics; delay property; N = 4 release test; `equiv_all.py` |
| f42e8d8 | `cover_exec_any` |
| de6da94 | equivalence logs for all 12 survivors at N = 3 and N = 4 |
| 42eedfa | informal survivor reasoning labelled as such |
| adfb820 | description of mutant 265:26 corrected |
| 5779ceb | G6: directed PUSH_DROP test for every engine |
| 5d9eaa5 | G8: BMC / induction runtime split per proof |
| 49000c3 | physical experiment records (experiments 1 and 2) |
| 826da46 | G7: cross coverage in `test_random_pins` |
| a96b25b, fa206e9, aee24dd | G3: host-bus properties, compatibility equivalence, structural check; review resolutions C1 to C5 and logs |
| e71aa27 | `.gitignore` repair |
| 1ce223c | test-order fix in `test_global_regs_via_spi` |
| 2a55412 | G5: SPI timing sweep and on-die T_IO share |
| a0f6dde | G4: gate-level SDF simulation |
| b83f021, 0070025 | experiment 3 report; experiment decisions |
| 938df06 | input check in `run_gl_sdf.sh` |
| (this batch) | G2 covers and this report |
