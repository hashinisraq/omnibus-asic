# M3 report: Step 3c interrupts

Branch `m3-irq`, based on `main` `fea17b3` (M2 closed). Frozen specification: docs/isa.md §9.5
(cycle behaviour). The Step 3a physical reference (run 48817588543) is unchanged. The M2
reproduction is a separate result: [routed/reproduction_m2_main.md](routed/reproduction_m2_main.md).

Labels: **VERIFIED** = checked against independent evidence; **PASS** = the run or check
passed; **OPEN** = not done yet, or needs silicon.

Status: **READY FOR CLOSURE REVIEW.** All M3 exit criteria pass (summary below); the only
open items are the carried-forward ones in section 9.

## Closure summary

| Criterion | Label | Section |
|---|---|---|
| Specification §9.5 and physical handover note (Option A) | VERIFIED | 2 |
| Final RTL `0a80e6b`, equivalence chain from `de93492` | VERIFIED | 3 |
| WSL regression 18 / 18, formal 11 / 11, mutation 54 / 54, lint, yosys_check on `5273005` | PASS | 4 |
| Compatibility with Step 1 (scope: IRQ_CFG = 0) | PASS | 4 |
| GDS 49013951548: built SHA, default configuration, precheck, gl_test | PASS | 5 |
| Consensus term on the routed netlist | VERIFIED | 6 |
| Routed comparison with Step 3a (DRC, LVS, antenna 0; setup better; hold positive) | PASS | 7 |
| Pin-11 handover SDF at fast / typ / slow: 0 glitches (sandbox and WSL) | PASS | 8 |
| Silicon timing, F_H_STABLE wording, Experiment 3 | OPEN, carried forward | 9 |

## 1. Final revisions

| Item | Commit |
|---|---|
| Final RTL | `0a80e6b` (hazard-free pin-11 pad mux); no RTL change after it |
| Final source revision built by GDS | `5273005` (RTL of `0a80e6b`, tests, specification note, scripts) |
| Head with evidence | see the last commit of the branch (evidence and documentation only after `5273005`, plus the classifier and runner fixes `bd86982`, `6098ed0`) |
| Superseded, historical only | `de93492` (first implementation), `37b5e08` (synthesis-check failure), `86cdc2f` (exit hazard), `014b2f9` (mux without consensus term) |

## 2. What Step 3c adds (specification §9.5)

- Each engine has a sticky IRQ bit in the core. It is set by an IRQ event (SYS irq, a stuff
  error or a Manchester violation) when the instruction completes. Restart clears it and
  cancels a same-cycle event; W1C clears it (WR_GLB 6), and set wins over W1C.
- IRQ_CFG (global register 7) holds MASK, ERR_EN, PIN_EN and POL. IRQ_OUT is a register; it
  is also RD_STATUS bit 13.
- Pin 11 routing: the pad and the engines' input view show IRQ_OUT ^ POL. ALLOW_eff bit 6 is
  0 while routed, an engine drive of pin 11 sets PIN_DENIED, raw ownership is kept, and
  routing creates no new conflict.
- Physical handover note (added in M3, Option A): it documents the pin-11 behaviour between
  clock edges and the procedure for a pulse-free handover. The cycle behaviour is unchanged.

## 3. Implementation history

| Step | Finding | Correction | Evidence |
|---|---|---|---|
| GDS 49002042569 (`37b5e08`) | Synthesis check failed: the integer loop index of the IRQ block was assigned in both a combinational and a clocked block, so Yosys made a 32-bit register with conflicting drivers | `55fe4ed`: `irq_d` built combinationally, `irq_q <= irq_d`; new regression step `yosys_check` (`86cdc2f`), which fails on `de93492` and passes after the fix and on Step 3a | `evidence/m3/rtl_fix_equiv.txt` |
| Unit-delay check of `86cdc2f` | 0.3 ns pulse on `uo_out[6]` when routing turns off: the mux select (PIN_EN) and its non-routed input (`pin_val[11]`, masked by PIN_EN) switched at the same edge | `014b2f9`: the non-routed input is `pin11_eng` (unmasked ALLOW) | `evidence/m3/pin11_hazard_unit_delay.txt` |
| Unit-delay check of `014b2f9` with the Option A safe sequence | 0.2 ns pulses when leaving routing with equal, stable inputs and pad 0: the mux was synthesized as an AND-OR (`a22oi`) without a consensus term | `0a80e6b`: `pad = PIN_EN·R + ¬PIN_EN·E + R·E`, with the OR kept as module `pe_or3_keep` (LibreLane's ABC `&fraig` would otherwise remove the redundant term) | same file |

Every correction is equivalent to the revision before it (Yosys sequential equivalence,
`equiv_induct -seq 4`, N = 3 and N = 4):

| Gold | Gate | Blacklist | N = 3 | N = 4 |
|---|---|---|---|---|
| `de93492` | `55fe4ed` | `iq` (loop index) | 8202 / 8202 | 10651 / 10651 |
| `86cdc2f` | `014b2f9` | none | 8236 / 8236 | 10686 / 10686 |
| `014b2f9` | `0a80e6b` | none | 8269 / 8269 | 10719 / 10719 |

The `iq` exclusion is safe for these reasons:
- `iq` is a procedural loop index. In the gold design it became a register only because of the
  synthesis defect, and in the fixed design it is a combinational temporary.
- It drives no output and no architectural state: `irq_q`, IRQ_CFG, IRQ_OUT, every engine
  register, the pins and the host read data are all matched and proven.
- Without the blacklist, the only 3 unproven cells are `iq` itself (N = 4 run).

Command: `bash verif/formal/rtl_equiv_ref.sh <gold> [blacklist]`.

## 4. Verification of the final RTL: PASS

All on `5273005485bf9f0137818ba370e6454028952bf2` (RTL of `0a80e6b`). Tools:
- WSL2 6.18.58.1;
- Yosys 0.33 (2584903a060), Z3 5.5.0;
- Icarus 12.0, cocotb 2.1.0;
- Verilator 5.020.

Details: `evidence/m3/tools_wsl_5273005.txt`.

| Item | Result | Evidence |
|---|---|---|
| WSL regression (`bash verif/baseline/run_baseline.sh`) | PASS, 18 / 18 steps, 0 failures: golden manifest, model tests, pytest, lockstep N = 3 / 4, random 100 x 4000, full chip SPI, SPI timing, host driver, 5 examples, playground cross-check, formal (1195 s), lint, yosys_check | `evidence/m3/regression_wsl_5273005.txt` |
| Formal suite (the regression's formal step; primary) | PASS, 11 / 11: host_spi, engine, core, engine_exec_any, cover_exec_any, core_exec_any, cover_engine, cover_core, cover_irq, compat_equiv, host_bus_structural | `evidence/m3/regression_formal_wsl_5273005.txt` |
| Mutation, changed lines since `fea17b3` (`mutate.py --changed fea17b3 -j 4`) | PASS, 54 / 54 killed (51 by a failing test, 3 by timeout from a hanging loop mutant), 0 survivors, 0 invalid | `evidence/m3/mutation_wsl_5273005.txt`, `verif/mutation/results_m3_5273005.json` |
| Lint (Verilator `-Wall`), `yosys_check` | PASS (regression steps) | regression log |
| Sandbox, final RTL | lockstep 39 / 39 at N = 3 and N = 4, full chip 9 / 9, host tests pass | this report |
| Injected handover bugs, 6 (`verif/sensitivity/irq_handover_bug.sh`) | PASS: the unmodified source passes and every bug fails at least one IRQ test (list below) | `evidence/m3/handover_injected_bugs.txt` |

The six injected bugs, and the tests that catch each one:
1. Pad ignores POL: `test_irq_via_spi`, the mandatory handover test and the diagnostic test.
2. Pad never routed: `test_irq_via_spi` and the diagnostic test.
3. Pad ignores the engine value: `test_irq_via_spi` and the diagnostic test.
4. PIN_DENIED lock missing: the mandatory handover test.
5. W1C has no effect: `test_irq_via_spi` and the mandatory handover test.
6. Consensus term wrong (OR in place of AND): `test_irq_via_spi` and the diagnostic test.

Removing the consensus term entirely changes no Boolean value, so no simulation can catch it.
It is checked structurally (section 6).

Historical results, not final evidence:
- `de93492`: regression 17 / 17, formal 11 / 11, mutation 41 / 41.
- `86cdc2f`: regression 18 / 18, mutation 41 / 41.

The `014b2f9` revision was not run on WSL.

### Compatibility proof scope

`compat_equiv` proves the current core equivalent to the approved Step 1 core under the
spec 6.1 host constraints. The scope of that claim is as follows:
- The constraints exclude WR_GLB, so IRQ_CFG stays 0. The proof therefore establishes
  backward compatibility while the IRQ feature is off. It says nothing about IRQ routing
  being enabled; that case is covered by the IRQ properties, lockstep and directed tests.
- Gold names `u_core.irq_cfg_q = 0`, so the gate's register is matched and proven to stay 0.
- `u_core.g_eng[e].u_eng.n_irq` is excluded from name matching. In Step 1 it is the next
  sticky value; in Step 3c it is the one-cycle event, so the same name has a different
  meaning.
- `status[11:8]` (the sticky bits) remains a compared output.

## 5. GDS run on `5273005`: PASS

| Item | Value |
|---|---|
| Run | 49013951548 (gds #41, workflow_dispatch, branch `m3-irq`) |
| Built SHA | `5273005485bf9f0137818ba370e6454028952bf2` (checkout log: fetch `+5273005485bf…`; `origin/m3-irq`) |
| Configuration | default: `resolved.json` byte-identical to Step 3a (sha256 `29a941bf…0ea06`), so no Experiment 3 setting is present |
| Toolchain, PDK | tt-gds-action 715292c, tt-support-tools 86656d9 (`HEAD is now at 86656d9`), LibreLane 3.1.0rc1, PDK e73adb40 |
| gds / precheck / gl_test | pass / pass ("Precheck passed") / pass |
| viewer | skipped by design: the workflow publishes the viewer for `main` only (`if: github.ref == 'refs/heads/main'`) |
| Routed netlist | sha256 `6b7b2324147d045ec15102751a72e6ffc48350d9abf277f26d8df635bb999648` |
| SDF fast / typ / slow | `307177f0…f4c974b` / `ba0a2ddc…9739e5d` / `7c21a9c9…a935f9c` |
| metrics.json | sha256 `86e96e14…c4325` |

## 6. Routed consensus-term preservation: VERIFIED

`python3 verif/physical/check_consensus.py tt_um_hashinisraq_protoemu.nl.v sg13cmos5l_stdcell_typ_1p20V_25C.lib 3 4000`.
The liberty file is from PDK e73adb40, sha256 `34163f3e…124ad`. Result: **PASS** on the
routed netlist (flat OpenROAD output):

```
uo_out[6] <- sg13cmos5l_buf_1 _73940_ <- sg13cmos5l_or3_1 u_core.u_p11_or/_0_
  A = u_core.p11_e = and2 _59923_ = ~PIN_EN & E   (4000 / 4000 vectors)
  B = u_core.p11_c = and2 _59924_ = R & E         (consensus term)
  C = u_core.p11_r = and2 _58821_ = PIN_EN & R
```

R and E are derived independently, from the named state flops:
- R = IRQ_OUT ^ POL. The IRQ_OUT flop is named `h_status[13]`, because it drives RD_STATUS
  bit 13. POL is `irq_cfg_q[5]`.
- E is the value of the highest engine that has own and allow on pin 11.
- PIN_EN is the single IRQ_CFG[4] register, which synthesis named
  `g_eng[0].u_eng.pin11_lock`.

All three terms reach the pad through one OR3 and one buffer, and nothing else drives the pad.
Negative control: the plain mux of `014b2f9` FAILs. Evidence:
`evidence/m3/consensus_structural_routed.txt` and `consensus_structural_prelayout.txt`.

## 7. Routed comparison against Step 3a: PASS

Full table: [routed/m3_vs_s3a.md](routed/m3_vs_s3a.md). Reference run 48817588543; the
reference artifact hashes match the M2 records.

| Metric | Step 3a | M3 final | Delta |
|---|---|---|---|
| Std cells | 43,011 | 43,227 | +216 |
| Flip-flops | 3,231 | 3,238 | +7 (IRQ_CFG 6, IRQ_OUT 1) |
| Std-cell area | 589,059 µm² | 592,775 µm² | +3,716 µm² (+0.63 %) |
| Utilization | 48.76 % | 49.06 % | +0.31 pt |
| Routed wire length | 2,801,312 µm | 2,524,834 µm | -9.9 % |
| Antenna diodes | 60 | 118 | +58 (0 antenna violations either way) |
| Power, total (typ) | 8.099 mW | 8.074 mW | -0.3 % |
| DRC (route, Magic), LVS, antenna violations, power grid, disconnected critical pins | 0 | 0 | none |
| Max slew violations (slow / typ / fast) | 512 / 48 / 2 | 219 / 24 / 0 | fewer |
| Max cap violations (fast) | 178 | 80 | fewer |
| Max fanout violations | 57 | 60 | +3 (list in m3_vs_s3a.md; 1 net touches flip-flops new in Step 3c) |

Post-route timing (setup and hold WS / TNS / violations):

| Corner | Setup WS | Hold WS | TNS, violations |
|---|---|---|---|
| fast 1.32 V -40 °C | +20.818 -> +21.022 ns | +0.0647 -> **+0.0334 ns** | 0, 0 |
| typ 1.20 V 25 °C | +17.817 -> +18.023 ns | +0.2796 -> +0.2128 ns | 0, 0 |
| slow 1.08 V 125 °C | +11.690 -> +12.934 ns | +0.6347 -> +0.5366 ns | 0, 0 |

Notes:
- **Critical paths:** at every corner the worst setup path is a reset or host input into the
  engine RX memory. There is no IRQ logic on it.
- **Pin-11 output path** (through the OR3): setup slack +23.99 ns at fast (Step 3a +24.02)
  and +22.81 ns at typ; at slow it is not among the 1000 worst endpoints.
- **Hold:** the worst fast-corner hold path moved to an input synchronizer path
  (`sync1[9]` -> engine 0 `pins_in[9]`), which does not involve pin 11. Margin is +33.4 ps,
  positive with no violation, but smaller than Step 3a (+64.7 ps). Experiment 3 (the M5
  candidate, kept separate) targets fast hold.

## 8. Gate-level SDF, pin-11 handover (mandatory exit criterion)

| Item | Value |
|---|---|
| Inputs | routed netlist of GDS 49013951548 (sha256 `6b7b2324…`), SDF fast / typ / slow of the same run, built from `5273005` |
| Tests, testbench, classifier | source `5273005` (`test/test.py`, `verif/gl_sdf/tb_sdf.v`, `classify_pulses.py`) |
| Simulator | Icarus 12.0 `-gspecify` with SDF annotation, cocotb 2.1.0, IHP cell models of PDK e73adb40 (timing checks removed) |
| Pulse rule | every pulse narrower than one clock is printed. It is FUNCTIONAL only when the RTL run of the same tests has the same bit at the same level for exactly one clock (33,334 ps) and the gate edges lag the RTL edges by 0 to 10,000 ps; otherwise it is a GLITCH. Nothing is filtered. |

### Mandatory pass (`test_irq_pin11_handover_via_spi`): sandbox PASS

Coverage of the mandatory test:
- POL 0 and 1, IRQ_OUT 0 and 1;
- entry and exit for every combination;
- a live engine that re-drives pin 11 throughout (PIN_DENIED is set while routed);
- the pad must hold its value over each handover window.

| Corner | Test | Output transitions | Pulses < 1 clock | Functional | Glitches | Narrowest pulse |
|---|---|---|---|---|---|---|
| fast 1.32 V -40 °C | PASS | 136 | 0 | 0 | **0** | 399.958 ns |
| typ 1.20 V 25 °C | PASS | 136 | 0 | 0 | **0** | 399.918 ns |
| slow 1.08 V 125 °C | PASS | 136 | 0 | 0 | **0** | 399.878 ns |

### Diagnostic pass (`test_irq_pin11_diag_via_spi`, `test_irq_via_spi`): sandbox, reported

Coverage of the diagnostic pass:
- a toggling driver at entry and exit;
- PIN_EN and POL changed in one write;
- stable but different mux inputs;
- IRQ_OUT changing in the cycle of the select change (d = 395..399, 397 = same edge);
- `test_irq_via_spi`, which also uses combined writes.

| Corner | Tests | Output transitions | Pulses < 1 clock | Functional | Glitches | Narrowest pulse |
|---|---|---|---|---|---|---|
| fast | 2 / 2 PASS | 834 | 0 | 0 | 0 | 99.742 ns |
| typ | 2 / 2 PASS | 834 | 0 | 0 | 0 | 99.582 ns |
| slow | 2 / 2 PASS | 834 | 0 | 0 | 0 | 99.262 ns |

How to read these results:
- In these SDF conditions, even the diagnostic sequences outside the documented safe sequence
  showed no pulse.
- This is an observation for the tested netlist, SDF and simulator; it is not a guarantee.
  The simulator applies inertial cell delays, which can absorb a very short pulse.
- The §9.5 physical note therefore stays as written: only the safe sequence is documented as
  pulse-free, and that claim rests on the consensus term (section 6).
- The pre-layout unit-delay runs are the negative control. The same diagnostic and safe
  sequences produced 0.1 to 0.3 ns pulses without the consensus term or the `pin11_eng`
  change (`evidence/m3/pin11_hazard_unit_delay.txt`).

Evidence: `evidence/m3/sdf_handover_sandbox/` (provenance with every hash and command,
per-corner results, monitor lines, classifier output).

### WSL runs: PASS, reconciled with the sandbox

WSL used Icarus 12.0 and cocotb 2.1.0, with the same netlist hash (`6b7b2324…`), the same
three SDF hashes and PDK e73adb40 (`evidence/m3/sdf_handover_wsl/`). There were two runs:

1. **Full suite**, `bash run_gl_sdf.sh` at source `5273005`: 10 / 10 tests at fast, typ and
   slow, including both handover tests. Results:
   - 1348 output transitions per corner;
   - 0 pulses narrower than one clock, so 0 functional and 0 glitches;
   - narrowest pulse 99.742 / 99.582 / 99.262 ns (fast / typ / slow);
   - glitch-monitor self-test PASS.

   The separate passes of this run ended with `make` exit 2: the netlist on `/mnt/d` became
   unreadable during the run ("No rule to make target"), an input-path problem. Two fixes:
   - `6098ed0`: the runner simulates a hash-checked local copy of the netlist.
   - `bd86982`: the classifier refuses a log that is not a completed passing run.

   Those incomplete passes are not counted as evidence.
2. **Handover passes**, `PASSES_ONLY=1 bash run_gl_sdf.sh` at `6098ed0`, inputs re-extracted
   from the GDS 49013951548 artifacts (netlist sha256 checked). `RESULT: PASS`.

   | Pass | fast | typ | slow |
   |---|---|---|---|
   | Mandatory: test, pulses, glitches | PASS, 0, **0** | PASS, 0, **0** | PASS, 0, **0** |
   | Diagnostic: tests, pulses, glitches | 2 / 2 PASS, 0, 0 | 2 / 2 PASS, 0, 0 | 2 / 2 PASS, 0, 0 |

Reconciliation:
- The sandbox and WSL agree at every corner. Test outcomes, pulse counts (0), glitch counts
  (0) and simulated test durations are identical: 897,151.28 ns mandatory,
  1,419,795.06 ns diagnostic.
- The narrowest pulses of the passes are identical: 399.958 / 399.918 / 399.878 ns
  (mandatory) and 99.742 / 99.582 / 99.262 ns (diagnostic).
- Since `5273005` there is no difference in `src/`, `test/`, `tb_sdf.v` or `test_gl_sdf.py`.
  The changes after it (`bd86982`, `6098ed0`) are limited to the classifier's
  incomplete-log check and the runner's input handling.

**Mandatory exit criterion: PASS.** The safe-sequence pin-11 handover has 0 glitches at
fast, typical and slow on the routed M3 netlist, in both environments.

## 9. Open items carried forward

- Physical T_IO / t_dcd / t_su (silicon).
- F_H_STABLE wording (PROPOSED).
- Experiment 3 re-evaluation in M5, kept separate from this default-configuration result.
