# M5 adoption onto the milestone line (`m5-adopt`)

Status: **approved at review (Dec 18, 2026) for the merge into main and the confirmation GDS
run; this is not the final freeze sign-off.** Kept with the approval: Gate A is a QUALIFIED
PASS, not unconditional; the formal suite is 13 / 14 (`compat_equiv`, Yosys `$dlatch`); the
missing `compat_equiv` log of this WSL run is an explicit evidence limitation; the six Gate C
findings and the `equiv_engine_ref.sh` default-SHA finding (section 4) are OPEN, the latter
not fixed (only overridden by the runner). Approved scope (review, Dec 18, 2026): import the approved R1c-g
sources, configuration and verification files exactly; no incidental edits; the six Gate C
findings stay OPEN.

The R1c-g physical evidence remains CI run 49976671319, made from candidate `3b7b715`
(after the history rewrite `1636d01`). The confirmation GDS run on main, after the merge, is
additional evidence and does not replace it.

## 1. Branch

| Commit | Content |
|---|---|
| `f1ef12c` | base: `m4-ts` (M4 closed on d55; protocols-c merged) |
| `39643ae` | import from `grt-r1c-g` `1636d01`, byte-identical: `src/pe_engine.v`, `src/config.json`, `verif/formal/r1c/*` (9 files), `verif/gl_r1c/*` (3 files), `verif/mutation/results_r1b.json`, `results_r1c.json`; hashes in `evidence/m5/adopt/import_hashes.txt` |
| `586bd46` | validation runner `verif/baseline/run_m5_adopt.sh` (new file) |
| `81a73e1` | runner: passes the rewritten d55 SHA to `equiv_engine_ref.sh`; worktree outside /tmp |

## 2. Source identity

| Check | Result |
|---|---|
| git tree `src` | `7816e5f4`, identical to `1636d01` |
| git tree `verif/formal/r1c` | `d7979ba8`, identical |
| git tree `verif/gl_r1c` | `69027b80`, identical |
| sha256 `src/pe_engine.v` | e034ce23bc417baa130cf96f8217fdd624fc43c8c30479236b00fef47841a81e |
| sha256 `src/config.json` | 7e3b528eac615d8b756daedd092d822def206fe2029f7610c95db343cbd57fdc |
| sha256 `src/pe_core.v`, `pe_host_spi.v`, `project.v` | 11c8de1e..., 927c664a..., e8abcee8... (as in `m5_r1cg_adoption_report.md` section 2) |
| Other GDS inputs vs `1636d01` | `test/` and `.github/` identical; `info.yaml` differs only in the title ("Omnibus: ...") |

The source hashes equal those recorded for the approved candidate in
`m5_r1cg_adoption_report.md` section 2. No comment, formatting or other edit was made to an
imported file.

## 3. Regression (WSL, exact commit `81a73e1`)

Command: `bash verif/baseline/run_m5_adopt.sh 81a73e18900800ae177ad02acf3c309a654e8501
~/m5_adopt_results` (detached throwaway worktree; tree clean before the run). Dec 18, 2026
12:16 UTC, host HASHIN-ISRAQ, WSL2 kernel 6.18.58.1. Tools: Yosys 0.33 (2584903a060), Z3
5.5.0, Icarus Verilog 12.0, Verilator 5.020, Python 3.12.3, cocotb 2.1.0, node 18.19.1,
sigrok-cli 0.7.2. Logs: `evidence/m5/adopt/wsl_81a73e1/` (uploaded archive sha256
dea1918c3ec6306e867694f241ddf76dec5f156d6489e4b3d9410a0686d1a4bd).

| Step | Command | Exit | Result |
|---|---|---|---|
| Baseline regression | `RUN_SIGROK=1 verif/baseline/run_baseline.sh` | 1 | 19 of 20 steps PASS; the failing step is `formal` (next row) |
| - golden manifest | | | OK, 54 programs, 684 words |
| - model tests, pytest | | | PASS; 117 passed |
| - lockstep N = 3, N = 4 | | | 41 / 41 and 41 / 41 (includes the Batch C protocol test) |
| - random lockstep, TT top SPI, SPI timing, host driver, 5 examples | | | PASS |
| - playground cross-check | | | 521 scenarios, 0 mismatches |
| - lint, Yosys check | | | PASS |
| - sigrok | | | 28 of 31 matched, 3 decoder limits (ps2, dmx512, dmx512_rx_stimulus; `protocols_c_report.md` 4), 0 failed |
| - formal suite | `verif/formal/run_formal.sh` | | 13 of 14 PASS (5 proofs for all time, 5 cover sets, 3 structural); FAIL `compat_equiv` (4.1) |
| Batch C model tests | `cd model && python3 test_batch_c.py` | 0 | 17 / 17 |
| pe_imem phase-accurate proof | `verif/formal/r1c/run_r1c_formal.sh 8` | 0 | PASS, BMC 8 and k-induction 8 |
| Formal negative controls | `verif/formal/r1c/neg_controls.sh 8` | 0 | 10 / 10 KILLED |
| Engine equivalence to d55 | `verif/formal/r1c/equiv_engine_ref.sh a8802eb` | 0 | PASS N = 3 (8,310 cells) and N = 4 (10,773 cells), 0 unproven |
| Compatibility, memory substituted | `verif/formal/r1c/compat_r1cref.sh` | 0 | PASS, 5 of 5 outputs, unbounded (`equiv_induct -seq 4`) |

### 3.1 Gate A status: QUALIFIED PASS

As in Gate A (`m5_r1cg_adoption_report.md` 4.1): `compat_equiv` compares the core with the
Step 1 core using Yosys SAT-based `equiv_*`, which has no model for `$dlatch`; with the latch
rows of pe_imem it cannot run. Its cause was confirmed on WSL with the identical `src` tree
and the same Yosys 0.33 (`evidence/m5/r1cg_gate_a/compat_equiv_cause.txt`); the log of this
run's `compat_equiv` was not kept (it lives in the worktree's build directory). The
compensating proof `compat_r1cref.sh` passes, with the scope stated there: the design with
pe_imem substituted by the M4 flip-flop memory, linked to the latch memory by the pe_imem
proof and the engine equivalence. **This is not an unconditional pass.**

The results equal Gate A's (regression 17 / 18 then, 19 / 20 now with the added sigrok and
example steps; formal 13 / 14; same proofs, same cell counts with Yosys 0.33).

## 4. Finding from this validation: a pre-rewrite SHA in an imported script

`verif/formal/r1c/equiv_engine_ref.sh` takes the reference commit as an argument and defaults
to `7b674ee` (d55), a SHA from before the history rewrite that no longer exists (it is
`a8802eb` now: `evidence/history_rewrite/commit-map.txt`). The script was imported unchanged,
as required; the runner passes `a8802eb` explicitly. A sandbox pre-run of `586bd46` found it
(the step failed with "invalid object name") together with a sandbox-only Yosys path issue
(YoWASP Yosys cannot open files under /tmp), fixed in the runner by `81a73e1`. Recommended
for a later reviewed change: make the default the rewritten SHA. Classification: verification
hygiene.

## 5. Open items carried

- Gate C findings 1 to 6 (`m5_r1cg_adoption_report.md` section 6): OPEN, unchanged.
- The finding of section 4: OPEN (verification hygiene).
- §4 wording and T_TS_FRAC (`m4_report.md` sections 1 and 6): OPEN.
- Residual risks of `m5_r1cg_adoption_report.md` section 7, including the +68 ps fast hold
  margin, the PDK exclusion-list risk for `lgcp_1` and the PIN_EN + POL hazard (not fixed).

## 6. Next, after approval

1. Merge `m5-adopt` into `main`.
2. Confirmation GDS on main; compare with run 49976671319: area, utilization, timing at the
   three corners, DRC, LVS, antenna. Any mismatch is reported, not tuned; an unexpected
   difference stops the freeze sign-off until investigated.
