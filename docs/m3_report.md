# M3 report: Step 3c interrupts

Branch `m3-irq`, based on `main` `fea17b3` (M2 closed). Frozen specification: docs/isa.md §9.5
(cycle behaviour). The Step 3a physical reference (run 48817588543) is unchanged. The M2
reproduction is a separate result: [routed/reproduction_m2_main.md](routed/reproduction_m2_main.md).

Labels: **VERIFIED** = checked against independent evidence; **PASS** = the run or check
passed; **OPEN** = not done yet, or needs silicon.

Status: OPEN, waiting for GDS run 49013951548, the routed checks and the WSL evidence on the
final RTL (sections 4 to 7).

## 1. Final revisions

| Item | Commit |
|---|---|
| Final RTL | `0a80e6b` (hazard-free pin-11 pad mux); no RTL change after it |
| Final source revision built by GDS | `5273005` (RTL of `0a80e6b`, tests, specification note, scripts) |
| Head with evidence | see the last commit of the branch |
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

## 4. Verification of the final RTL — OPEN (WSL run on `5273005` in progress)

| Item | Result | Evidence |
|---|---|---|
| WSL regression (`run_baseline.sh`, 18 steps incl. `yosys_check`) | OPEN | `evidence/m3/regression_wsl_5273005.txt` |
| Formal suite, 11 checks (incl. `cover_irq`, `compat_equiv`) | OPEN (WSL); sandbox run on the final RTL: see `evidence/m3/formal_sandbox_final.txt` | |
| Mutation, changed lines since `fea17b3` | OPEN | `evidence/m3/mutation_wsl_5273005.txt` |
| Lint (Verilator `-Wall`), `yosys_check` | OPEN (WSL); clean in the sandbox | |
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

## 5. GDS run on `5273005` — OPEN

| Item | Value |
|---|---|
| Run | 49013951548 (gds #41, workflow_dispatch, branch `m3-irq`) |
| Built SHA (checkout log) | OPEN |
| Configuration | default (resolved.json compared with Step 3a: OPEN); no Experiment 3 settings |
| Toolchain, PDK | OPEN (expected: tt-gds-action 715292c, tt-support-tools 86656d9, LibreLane 3.1.0rc1, PDK e73adb40) |
| gds / precheck / gl_test / viewer | OPEN |
| Artifact hashes (netlist, SDF x 3, metrics, resolved) | OPEN |

## 6. Routed consensus-term preservation — OPEN

Command: `python3 verif/physical/check_consensus.py <final nl.v> <liberty> 3 4000` (`75254bb`).
The check traces `uo_out[6]` back through buffers only to a 3-input OR. It evaluates each OR
input as a Boolean function of the flop outputs (liberty functions, random vectors) against
PIN_EN&R, ¬PIN_EN&E and R&E, where R = IRQ_OUT ^ POL and E (the highest engine with own & allow
on pin 11 gives its value) are computed from the named state flops.

Negative control on the pre-layout netlists: the consensus netlists (hierarchical and
flattened) PASS; `014b2f9` FAILs, because an `a22oi` drives the pad. Evidence:
`evidence/m3/consensus_structural_prelayout.txt`.

## 7. Routed comparison against Step 3a — OPEN

Reference: run 48817588543. The reference artifact hashes match the M2 records (netlist
`add562af…`, SDF fast `9c4e8233…`, typ `3c241fe9…`, slow `3d7cdd1f…`). Tool:
`verif/ppa/routed_compare.py`. To be reported: cells, flip-flops, area, utilization, wire
length, setup and hold WS / TNS / violations at 3 corners, max slew / cap / fanout, DRC, LVS,
antenna, critical paths, power.

## 8. Gate-level SDF, pin-11 handover — OPEN (mandatory exit criterion)

Command: `bash verif/gl_sdf/run_gl_sdf.sh <nl.v> <stapostpnr_dir> <out>` (runner `d35f7d6`).
- Full suite at fast, typ and slow.
- Mandatory pass: `test_irq_pin11_handover_via_spi`, the safe sequence. It covers both POL
  values, both IRQ_OUT values, entry and exit, and a live re-driving engine. 0 glitches
  required at every corner.
- Diagnostic pass: `test_irq_pin11_diag_via_spi` and `test_irq_via_spi`, covering a toggling
  driver, combined PIN_EN+POL writes, stable different inputs, and IRQ_OUT changes swept
  ±2 cycles around the select edge. Reported, not required.
- Every pulse is listed and classified against an RTL reference run (`classify_pulses.py`).
  FUNCTIONAL needs a matching RTL one-clock level, with the gate edges lagging by 0 to 10 ns;
  every other pulse is a GLITCH.

The unit-delay pre-checks (not sign-off) are in `evidence/m3/pin11_hazard_unit_delay.txt`.

## 9. Open items carried forward

- Physical T_IO / t_dcd / t_su (silicon).
- F_H_STABLE wording (PROPOSED).
- Experiment 3 re-evaluation in M5, kept separate from this default-configuration result.
