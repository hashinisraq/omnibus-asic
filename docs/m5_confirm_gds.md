# M5 confirmation GDS on main

Confirmation run **50306161965** on `main` `cbe93c8` (merge of `m5-adopt`), compared with the
original R1c-g run **49976671319** (candidate `3b7b715`, after the history rewrite `1636d01`).
The original run stays the physical evidence of record; this run is additional evidence.
Nothing was tuned.

Result: **no design difference.** Every design file of the submission is byte-identical or
differs only in run-dependent fields (dates, repository path, commit, title, runtimes).

## 1. Runs

| | Original | Confirmation |
|---|---|---|
| Run | 49976671319 | 50306161965 |
| Commit | `3b7b715` (`grt-r1c-g`) | `cbe93c8` (`main`) |
| Jobs | gds 154047690063, precheck 154105096733, gl_test 154105096628 | gds 155172345569, precheck 155277377231, gl_test 155277377342 |
| Result | gds, precheck, gl_test success | gds, precheck, gl_test, viewer success |
| tt_submission digest | sha256:a360602668a3... | sha256:7704b843c172... |

Same toolchain (LibreLane 3.1.0rc1, tt-gds-action 715292c, IHP-Open-PDK e73adb4). Same
GDS inputs: `src`, `test/`, `.github/` trees identical (`m5_adopt_report.md` section 2);
`info.yaml` differs only in the title.

## 2. Comparison

| Item | Original | Confirmation | |
|---|---|---|---|
| Final netlist `tt_um_hashinisraq_protoemu.v` | e5c1a0a4c6d1055e... | same | identical |
| LEF | 50dd98c60f8f1913... | same | identical |
| OASIS | 18f13ff9d085ce4a... | same | identical |
| GDS | 4aebc7ac5ad8ccd2... | 30f666adcba43cec... | identical with the BGNLIB / BGNSTR dates masked (165dd5ec...) |
| SPEF (nom) | 4129f8cde7d0108c... | cee2c1508beb882e... | identical with the `*DATE` line masked |
| `src/*` in the artifact | | | identical |
| `stats/synthesis-stats.txt` | | | identical |
| `stats/metrics.csv` | | | 239 of 249 metrics identical; the 10 that differ are runtimes |
| `resolved.json` | | | identical with the repository path masked |
| Instances / standard cells | 115,622 / 38,246 | same | |
| Utilization | 41.58 % | same | |
| Wire length | 2,474,987 um | same | |
| Setup WS slow / typ / fast | +11.026 / +12.949 / +14.103 ns | same | |
| Hold WS slow / typ / fast | +0.580 / +0.269 / +0.068 ns | same | |
| Setup / hold violations | 0 / 0 at every corner | same | |
| Fmax estimate slow / typ / fast | 45.6 / 72.2 / 110.9 MHz | same | |
| Max slew / cap / fanout warnings | 232 / 70 / 61 (worst corner) | same | flow warnings, residual risk retained |
| Routing DRC, Magic DRC, illegal overlap | 0 | 0 | |
| LVS | Circuits match uniquely | same | |
| Antenna (nets / pins) | 0 / 0 | 0 / 0 | |
| precheck (incl. KLayout DRC) | passed | passed | |
| Gate-level tests | 10 / 10 | 10 / 10 | same list |

Log comparison (gds jobs, timestamps stripped): all 3,678 OpenROAD `[INFO]` / `[WARNING]`
lines equal except memory figures and temporary file names; the post-route STA tables and
all 27 checker steps equal. Evidence: `evidence/m5/confirm_gds/` (`submission_compare.txt`,
`log_compare.txt`, both `metrics.csv`); tool: `verif/physical/compare_submission.py`.

## 2.1 Further reproductions on main (docs-only commits)

| Run | Commit | Result |
|---|---|---|
| 50380465569 | `cf12430` (this report, README) | success; all 3,678 OpenROAD INFO / WARNING lines and all checker results equal to run 49976671319 |
| 50380948666 | `6f2780c` (freeze report) | success; same |
| 50453400098 | `5ac8f16` (docs, README, playground) | success (gds, precheck, gl_test, viewer); 3,678 OpenROAD INFO / WARNING lines equal with runtimes, DRT-0267 memory and temporary file names masked; post-route STA table rows equal; the 24 checker / Magic / KLayout / Netgen steps and their results equal apart from clock times; precheck passed; gl_test TESTS=10 PASS=10, same list. tt_submission artifact 21,148,172 bytes (record 19,809,557); its contents were not compared file by file |
| 50474419052 | `3f273c8` (after the re-authoring rewrite; docs only) | success (gds, precheck, gl_test, viewer); same comparison as above: 3,678 OpenROAD lines equal (masked), STA rows equal, the 24 checker steps and 16 results equal, the 2 lint warnings (PINMISSING VDD/VSS on `lgcp_1`, Gate C finding 3) and the warning counts equal, precheck passed, gl_test 10/10. See `docs/evidence/m5/confirm_gds/log_compare_50474419052.txt` |
| 50495310645 | `e411379` (docs) | success; same comparison, all equal; see `docs/evidence/m5/confirm_gds/log_compare_final_runs.txt` |
| 50646823034 | `5a9a017` (two lockstep tests, mutation tool fixes, final validation scripts; no design input changed) | success; all equal (same file) |
| 50720909895 | `3f52833` (mutation tool; final validation commit for the regression results) | success; all equal, gl_test 10/10 (same file) |

Note on EST-0026. OpenROAD prints at most 1,000 EST-0026 messages ("Missing route to pin") in
`OpenROAD.ResizerTimingPostGRT`; which pins are printed varies from run to run, so these lines are
compared by count only. The variation is not a design difference: run 50306161965, whose netlist and
GDS were shown identical to the record file by file (section 2), also prints a different set of pins
than the record run (73 of about 340 pin names differ).

## 3. Expected differences (not design)

- GDS and SPEF dates; commit, repository and run in `commit_id.json`; the repository path in
  `resolved.json`; the title in `info.yaml`.
- Artifact sizes: `tt_submission` also bundles the `docs/` folder, which is larger on main
  (395 against 92 files uploaded); `GDS_logs` is smaller by the shorter repository path in
  the logs.
- Run time (2 h 44 min against 2 h 08 min, different cloud runner).

## 4. Open items (unchanged)

The six Gate C findings, the `equiv_engine_ref.sh` default-SHA finding, §4 / T_TS_FRAC, and
the residual risks of `m5_r1cg_adoption_report.md` section 7 remain OPEN. This report is
input to the freeze sign-off review, not the sign-off.
