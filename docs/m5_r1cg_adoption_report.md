# M5 R1c-g adoption report

Status: **approved at review (Dec 17, 2026). M5 R1c-g (`3b7b715`, CI run 49976671319) is the
M5 physical implementation.** The six RTL review findings stay open; the +68 ps fast hold
margin and the PDK exclusion-list risk are retained; the PIN_EN + POL hazard is not fixed.
M3 and M4 approved evidence is unchanged. M4 stays on d55. R2 remains the fallback for any
future issue that requires a new physical implementation; R1c is the comparison baseline.
No RTL, SDC, configuration or candidate-branch change was made for gates A, B or C.

## 1. Gate status

| Gate | Scope | Status | Evidence |
|---|---|---|---|
| Selection | routed flow, independent STA, electrical comparison | PASS (approved Dec 17, 2026) | `m5_headroom.md` 5.2.9, 5.2.10; `evidence/m5/r1cg_run/` |
| A | WSL regression, formal suite, R1c proofs, mutation on exact `3b7b715` | **QUALIFIED PASS**: regression 17 of 18, formal 13 of 14; `compat_equiv` not run to completion (Yosys cannot model `$dlatch`, cause confirmed); compensating proof `compat_r1cref.sh` PASS with pe_imem substituted by the M4 flip-flop memory (section 4.1) | `evidence/m5/r1cg_gate_a/` |
| B | routed SDF gate-level simulation, fast/typ/slow, full chip and pin-11 handover | **PASS** (accepted, d55 rerun limitation recorded) | `evidence/m5/r1cg_sdf/` |
| C | RTL review of pe_imem and pe_icg | **COMPLETE** (accepted as a review; 6 findings open, section 6) | `m5_r1cg_rtl_review.md` |

## 2. Candidate identity

| Item | Value |
|---|---|
| Branch / commit | `grt-r1c-g` `3b7b71564c062492b93af0cdaa0e9307adcb0b0d` |
| Tree | `43db9e567a63a0d9cb5c0a343fc7930fadc50f86` |
| Lineage | `3b7b715` = `b97dffd` (R1c, `grt-r1c`) + `src/config.json` only (4 lines: `RUN_POST_GRT_RESIZER_TIMING: 1` and 3 comment lines); `b97dffd` from `22953b4` (R1b) from `7b674ee` (d55) from `193b8f8` (M4 RTL) |
| RTL | `src/pe_engine.v` e034ce23bc417baa130cf96f8217fdd624fc43c8c30479236b00fef47841a81e |
| | `src/pe_core.v` 11c8de1eb18dbe435d0885bcf9f78935268b219f53e19cf0aab1740acb640ea1 |
| | `src/pe_host_spi.v` 927c664a3e79078758a50607c96f32963cd08da9c01eb97a6ab83537105df19d |
| | `src/project.v` e8abcee80247c79d09026031a2229f7f0f422c49ffdf11b49e462682dda47945 |
| Configuration | `src/config.json` 7e3b528eac615d8b756daedd092d822def206fe2029f7610c95db343cbd57fdc (density 55, `PL_RESIZER_HOLD_SLACK_MARGIN` 0.1, `GRT_RESIZER_HOLD_SLACK_MARGIN` 0.05, `RUN_POST_GRT_RESIZER_TIMING` 1) |
| Constraints | TinyTapeout flow SDC, unchanged: clk 33.333 ns, uncertainty 0.25 ns, transition 0.15 ns, I/O delay 6.667 ns; run SDC sha256 661d81e4dee394aea4e59ff6669c26f7873494fcde47d1a69597a16425ff38fa |

## 3. Physical provenance

| Item | Value |
|---|---|
| Toolchain | LibreLane 3.1.0rc1, tt-gds-action 715292c, tt-support-tools 86656d9, IHP-Open-PDK e73adb4045731ddec21634146d536380057f6a26 |
| CI run | 49976671319: gds success (job 154047690063, 2 h 08 min), precheck success, gl_test success; DRC, LVS, antenna pass |
| Artifact digests | tt_submission sha256:a360602668a34469ae311dca90ca924814c7232443a3a48f4f7813e8e808ef25 |
| | GDS_logs sha256:97f98bc6932548e60f4af02f378725b73ea8fe4f325795d1d3f5518538ab0156 |
| | gatelevel_test_results sha256:563be801b51f7692d3c83757f86066de5b0d49ae2d48c9d13ef14d6e13fb991c |
| | precheck_reports sha256:858039cf83d726f9f98a7a5d7efbb28bd87253a596a01a041347a9f760f4b519 |
| Final netlist | `tt_um_hashinisraq_protoemu.nl.v` e5c1a0a4c6d1055e3072bd2e0b425ddb9aec3a7fc2d129a134d535463f84ea27 |
| SPEF (nom) | 4129f8cde7d0108ceda07d33ee5c002d3f78808a80b4ddc503a2501bb5607356 |
| SDF fast 1p32V m40C | 5fa0c464940280e96ce1b2e50169ccd9a28c0a80bab2c5735b65b22a8a069f57 |
| SDF typ 1p20V 25C | 7816706c3e322100b06e7c106c220bc2b2362288f588b101ddd41f319a38f661 |
| SDF slow 1p08V 125C | e168cda801fc10a0f82b4e7afdf936b38332dfbdedb5c3b221bd849f1ba71b73 |
| Memory cells | 1,536 `sg13cmos5l_dlhq_1` rows, 96 `sg13cmos5l_lgcp_1` gates, 16 `sg13cmos5l_dllrq_1` write-data latches; all 36,142 SDF cell instances present in the netlist |
| Independent STA | OpenSTA `4cce1fa`, final netlist + nom SPEF + run SDC, propagated clocks; reproduces the flow |

Routed margins (ns, from `m5_headroom.md` 5.2.10):

| Check | slow | typ | fast |
|---|---|---|---|
| Overall setup | +11.03 | +12.95 | +14.10 |
| Overall hold | +0.580 | +0.269 | **+0.068** |
| FF -> wd_l hold (16) | +0.580 | +0.269 | +0.099 |
| wd_l -> row hold (1,536) | +1.098 | +0.524 | +0.236 |
| Clock-gating hold (96) | +1.248 | +0.680 | +0.366 |
| Latch borrowing | 0 | 0 | 0 |

## 4. Gate A: WSL verification on exact source

Run Dec 17, 2026 13:08 UTC, host HASHIN-ISRAQ, WSL2 kernel 6.18.58.1, detached worktree of
`3b7b715`; tree clean before and after (no modified or untracked tracked-path files).
Runner `evidence/m5/r1cg_gate_a/run_gate_a.sh`
(5704fba9e21ed7c0daeaf543e29fa3ffd4e7fd47ed94578237dc916bde6cbf87); uploaded result archive
`r1cg_gate_a.tgz` e1d680003af9fb092bf5c56ff073408efbc026422a0f0e5239b4a8abb3d13c91.

Tools: Yosys 0.33 (2584903a060), Z3 5.5.0, Icarus Verilog 12.0, Verilator 5.020, Python
3.12.3, cocotb 2.1.0.

| Step | Command | Exit | Time | Result |
|---|---|---|---|---|
| Regression | `verif/baseline/run_baseline.sh` | 1 | 2,973 s | 17 of 18 PASS; the failing step is `formal` (below) |
| Formal suite (in the regression) | `verif/formal/run_formal.sh` | 1 | 2,502 s | 13 of 14 PASS: host_spi, engine, core, engine_exec_any, core_exec_any proved for all time; cover_exec_any, cover_engine, cover_core, cover_irq, cover_ts reached; 3 structural checks PASS. FAIL: `compat_equiv` (expected, section 4.1) |
| pe_imem phase-accurate proof | `verif/formal/r1c/run_r1c_formal.sh 8` | 0 | 8 s | PASS, BMC 8 phases and k-induction 8 |
| Formal negative controls | `verif/formal/r1c/neg_controls.sh 8` | 0 | 4 s | 10 of 10 KILLED |
| Engine equivalence to `7b674ee` | `verif/formal/r1c/equiv_engine_ref.sh` | 0 | 563 s | PASS N = 3 (8,310 cells) and N = 4 (10,773 cells), 0 unproven |
| Compatibility, memory substituted | `verif/formal/r1c/compat_r1cref.sh` | 0 | 197 s | PASS, 7,749 of 7,749 cells, 5 of 5 outputs |
| Mutation | `verif/mutation/mutate.py --changed 727f313 -j 4` | 0 | 3,241 s | 16 mutants, 16 killed, 0 survived, 0 invalid (pe_engine.v 6, pe_core.v 10) |

### 4.1 The expected `compat_equiv` failure (why Gate A is a qualified pass)

`compat_equiv` compares the current core with the Step 1 core using Yosys SAT-based
`equiv_*` steps, which have no model for `$dlatch` cells; with latch rows in pe_imem it
cannot run. This is a real tool limitation: the full-chip compatibility proof has not been
run on the latch netlist itself. The same proof with pe_imem replaced by the M4 flip-flop memory
(`compat_r1cref.sh`) passes. Its scope is the design with pe_imem substituted; it is linked
to the latch memory by the pe_imem phase-accurate proof and the engine equivalence.
Confirmed on WSL at `3b7b715` (Yosys 0.33): the script reports `No SAT model available for
async FF cell ... ($dlatch)` on the pe_imem latches (first three: the gate latches of
engine 2 rows 9, 8, 7); `evidence/m5/r1cg_gate_a/compat_equiv_cause.txt`. This matches the
sandbox cause (`m5_headroom.md` 5.2.6).

### 4.2 Reconciliation with the sandbox

| Check | Sandbox (Yosys 0.71) | WSL (Yosys 0.33) |
|---|---|---|
| Sources | `b97dffd` (RTL identical to `3b7b715`; only config.json differs) | `3b7b715` |
| Regression | 17 of 18 (same failing step) | 17 of 18 |
| Formal suite | 13 of 14 (`compat_equiv`, latch limitation) | 13 of 14 (same) |
| pe_imem proof | PASS (BMC 8, k-induction 8) | PASS (same) |
| Negative controls | 10 of 10 killed | 10 of 10 killed |
| Engine equivalence | PASS, 8,390 / 10,856 cells | PASS, 8,310 / 10,773 cells |
| Compatibility (substituted) | PASS, 7,989 cells | PASS, 7,749 cells |
| Mutation | `--changed 7b674ee`: 4 valid, 4 killed | `--changed 727f313` (requested scope): 16 of 16 killed |

The cell counts differ between Yosys versions (different internal netlists); every cell is
proven in both. No result differs in outcome.

## 5. Gate B: routed SDF simulation

Exact R1c-g netlist and SDF (section 3), PDK e73adb4 cell models, Icarus Verilog 12.0,
cocotb 2.1.0, sandbox. Source tree `3b7b715` with only `verif/gl_sdf/{Makefile,
run_gl_sdf.sh, tb_sdf.v}` taken from `3db04fc`, the harness of the accepted d55 SDF
evidence (`evidence/m4/sdf_d55_wsl/run_gl_sdf_full_3db04fc.txt`); the difference from the
`3b7b715` versions is the selftest exit-code fix and an optional dump. All harness hashes:
`evidence/m5/r1cg_sdf/harness_provenance.txt`.

| Pass | fast | typ | slow |
|---|---|---|---|
| Monitor selftest (1 ns pulse injected) | detected | | |
| Full suite | 11 of 11 | 11 of 11 | 11 of 11 |
| Pin-11 handover, mandatory | 0 glitches | 0 glitches | 0 glitches |
| Pin-11 handover, diagnostic | 0 pulses | 0 pulses | 0 pulses |
| Output transitions | 1,392 | 1,392 | 1,392 |
| Narrowest pulse | 99.2 ns | 98.9 ns | 98.2 ns |
| Smallest clk-to-output | 1.13 ns | 1.62 ns | 2.49 ns |

Reconciliation with d55 (same harness): d55 shows 1,396 transitions including 2 diagnostic
glitches (4 edges) on `uo_out[6]`, the documented PIN_EN + POL combined-write hazard;
removing those, the functional transitions are equal (1,392). **The hazard is
architecturally present in R1c-g**; its absence from the R1c-g simulation depends on routing
and timing and does not show it is fixed. It remains documented in `isa.md` 9.5, with the pulse-free handover procedure.

Limitation: the 3db04fc harness was not rerun on d55 in the sandbox (d55 netlist and SDF not
available there); its validation against d55 is the accepted WSL d55 run.

## 6. Gate C: RTL review findings (open, carried into adoption)

Review `m5_r1cg_rtl_review.md`: no functional defect found. All six findings stay open.

| # | Finding | Class | Disposition |
|---|---|---|---|
| 1 | Source comments say "EXPERIMENT R1c ... not adopted" (pe_engine.v 215, 691) | verification hygiene | update in the adoption change |
| 2 | `ifdef FV_IMEM` hooks include `r1c/*.vh` from src (inactive in flow and simulation) | verification hygiene | keep, or move in the adoption change |
| 3 | Lint `PINMISSING` VDD/VSS on the `lgcp_1` instance (2); PDN connects power, LVS passes | verification hygiene | optional `USE_POWER_PINS` connection in the adoption change |
| 4 | RTL simulation and formal use the behavioral clock gate; the cell itself is covered only by gate-level simulation | simulation-model limitation | keep gate-level runs for this memory in the regression |
| 5 | Minimum hold +68 ps at fast (`u_core.presc_q[2]`, outside the memory); memory same-edge margins +99 ps and +236 ps at fast | **physical implementation risk (retained)** | no change; re-check on any physical change |
| 6 | `sg13cmos5l_lgcp_1` is on the PDK exclusion lists without a documented reason | **physical implementation risk (retained)** | record; ask upstream if needed |

## 7. Residual risks

1. Fast-corner hold margin +68 ps (positive but relatively narrow), after 0.25 ns clock
   uncertainty. Any physical change requires a new routed STA.
2. `lgcp_1` exclusion-list status unexplained; 96 instances in the design; LVS, DRC and gate
   level pass.
3. PIN_EN + POL combined-write hazard architecturally present (not observed in R1c-g SDF);
   documented with the pulse-free handover procedure in `isa.md` 9.5.
4. Clock-gate behavior verified at RTL and formal level only through the behavioral model;
   cell-level coverage is gate-level (CI gl_test, SDF at three corners).
5. Flow electrical warnings (max slew 232 / 14 / 0, max cap 63 / 64 / 70, max fanout 61):
   flow warnings, not checker failures; per-net severity open as for M4.
6. Instruction memory not reset; power-up contents unknown (unchanged from M4; documented).

## 8. Decision

Approved at review (Dec 17, 2026): R1c-g (`3b7b715`, run 49976671319) is the M5 physical
implementation, on gates A, B and C above, with the six findings and the residual risks
open. Gate A is recorded as QUALIFIED PASS. No further verification rerun is required. Any follow-up source change (findings 1 to 3) is a separate
reviewed change with its own regression and routed run.
