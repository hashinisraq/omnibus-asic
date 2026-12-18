# History rewrite (Dec 17, 2026)

The repository history was rewritten once with `git filter-repo` (2.47.0) to re-attribute
16 early commits (Dec 11 to 12) to hashinisraq and remove 35 co-author / session trailer
lines from commit messages. No file content changed: the tree of every branch and tag was
compared before and after and was identical. Approved CI references (run ids) are unchanged;
GitHub keeps the runs and their artifacts.

Commit SHAs written in the milestone reports and evidence before Dec 17 are pre-rewrite
values. `commit-map.txt` (the filter-repo `commit-map`, 161 commits, old then new SHA per
line; sha256 dbe11510fe0b4fe509ccda6d316d1520309f70cb1d88a02e42f9ae864700d9ff) maps each one
to its commit in the current history. Every new SHA in it exists in the repository.

Key references:

| Reference | Before | After |
|---|---|---|
| M3 approved baseline | `727f313` | `e738b16` |
| M3 final RTL | `0a80e6b` | `9baeb5f` |
| M3 GDS source | `5273005` | `5c4c84f` |
| M4 RTL at WSL verification | `193b8f8` | `cf4bd7b` |
| M4 physical implementation, d55 (`exp-m4-d55`) | `7b674ee` | `a8802eb` |
| M5 R1c-g (`grt-r1c-g`) | `3b7b715` | `1636d01` |
| R1c (`grt-r1c`) | `b97dffd` | `9769bb5` |
| R2 fallback (`grt-r2`) | `015a3ee` | `e93c2c5` |
| SDF harness used for d55 and R1c-g | `3db04fc` | `3acddb4` |
| `m4-ts` at the rewrite | `12fb32a` | `51a148d` |

Look up any other SHA: `grep ^<old sha prefix> docs/evidence/history_rewrite/commit-map.txt`.
