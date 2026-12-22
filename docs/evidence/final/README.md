# Final validation evidence

Result directories as produced by the scripts (WSL, Ubuntu 24.04, host HASHIN-ISRAQ), unmodified.

| Directory | Script | Commit | Archive sha256 |
|---|---|---|---|
| `wsl_5a9a017_regression/` | `verif/baseline/run_final.sh 5a9a017` | `5a9a017` | `3a378719316ec3ab876911e91c619ab0bd053fb5e37d3db9096869c38813aa1a` (final_results.tgz) |
| `wsl_5a9a017_formal_coverage_mutation/` | `verif/baseline/run_final_extra.sh 5a9a017 ... 4` | `5a9a017` | `bc64c7b092563d4c91d86eb6f3adda9d9c3381502bb98ec3a1c91c8397347148` (final_extra_results.tgz) |
| `wsl_3f52833_mutation_resume/` | `verif/baseline/run_mutation_resume.sh 3f52833 ...` | `3f52833` | `ebed98054ba2370be459793a1363f5dea107d12193a117ea4ad1fe81776b6aa8` (final_mutation_results.tgz) |

The mutation stage of the second directory stopped in its formal check (a proof run hit the
old 1-hour limit; `mutation.txt` ends with the traceback). The third directory resumes it from
that `results_final.json` (`results_input.json`) with the fixed tool; its `results_final.json`
is the final mutation result, also in `verif/mutation/results_final.json`.

`formal_logs/compat_equiv.log` is the log of the one failing formal check (`compat_equiv`),
missing from earlier evidence. CI log comparisons of the final builds are in
`docs/evidence/m5/confirm_gds/`. Summary: [docs/final_validation.md](../../final_validation.md).
