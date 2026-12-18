# M2 reproduction of the Step 3a routed result (main, fea17b3)

M2 changed no RTL (`src/` of main `fea17b3` is identical to Step 3a `da51205`). This run
rebuilds main on the pinned toolchain and compares it with the approved Step 3a run. It is an
M2 result only: no M3 data is used or compared here.

| Item | Step 3a reference | M2 reproduction |
|---|---|---|
| CI run | 48817588543 (gds job 150097369767) | 48990092106 (gds job 150682408851, workflow_dispatch) |
| Commit built | da51205 | fea17b30a52f573a4c4039f9a6e899cbbf68cf1a (checkout log) |
| Toolchain | tt-gds-action 715292c, tt-support-tools 86656d9, LibreLane 3.1.0rc1, PDK e73adb40 | same (precheck job log: `HEAD is now at 86656d9`) |
| gds / precheck / gl_test / viewer | pass / pass / pass / pass | pass / pass / pass / pass |

## Comparison

| Compared | Result |
|---|---|
| Routed netlist `final/nl/*.nl.v` | byte-identical, sha256 `add562af8244f8484d71be33e7d6bf005699ec60e269a31fdb30a9a99797e5f1` |
| `resolved.json` (full flow configuration) | byte-identical, sha256 `29a941bfebb023ac8ed9eb46186b4c57da8ca363759b4b42b5c0050863a0ea06` |
| `metrics.json` (243 fields) | 233 identical; the 10 that differ are runtimes only (`dpl__legalize__runtime`, 9 `global_route__fastroute__*_s`) |
| Post-route STA reports, 3 corners (15 `.rpt` per corner, 45 files: max, min, checks, power, wns / ws / tns ...) | byte-identical |
| Post-route SDF, 3 corners | identical except the `DATE` header line |
| `sta.log`, 3 corners | identical except timestamps |
| Other files of `55-openroad-stapostpnr` | differ only by dates, command order (`COMMANDS`, parallel corners), process statistics and the same 10 runtime fields in `state_in/out.json` |
| GDS job log, 820 key result lines (`verif` script logkeys: OpenROAD INFO lines with numbers, Fmax table, Yosys cell counts, checker lines) | 818 identical; 2 differ only by a temporary DEF file name |

SDF sha256 of the reproduction (they differ from the Step 3a hashes only through the DATE line):
fast `cec1d4d433504bba9b262b14fe0159e4d6904cf84b36525f97d1a9c69b152422`,
typ `cd3c486225880c25a9395fefa2078bfd2571830d11c216f8ec19f26cd7e001f0`,
slow `e83709008cb8b6094b27a351fc5bb7700cf71faa8792c8f5eba667246fccb733`.
Step 3a SDF: fast `9c4e8233...5816`, typ `3c241fe9...4810`, slow `3d7cdd1f...7d09`.

Conclusion: PASS. main at fea17b3 reproduces the Step 3a routed result exactly (netlist,
configuration, every timing report); the only differences are dates, temporary names and
tool runtimes. This is the second reproduction on this toolchain (Step 1: run 48802796329).
