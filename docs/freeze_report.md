# Freeze report: R1c-g physical implementation

**Physical implementation freeze approved at review (Dec 19, 2026)**, with the qualifications
and open items of section 4. The approval covers the physical implementation only. It is
not a claim of complete specification closure, nor an unconditional closure of every
verification finding. No further RTL or physical-flow change is authorized under this
freeze.

## 1. Frozen implementation

| Item | Value |
|---|---|
| Design | `tt_um_hashinisraq_protoemu`, Omnibus, 3 engines, IHP SG13CMOS5L, 8x4 tiles, 30 MHz |
| Implementation | R1c-g: latch instruction memory (1,536 `dlhq_1` rows, 16 `dllrq_1` write-data latches, 96 `lgcp_1` row clock gates), post-global-routing resizer on |
| Approved candidate | `grt-r1c-g` `3b7b715` (after the history rewrite `1636d01`) |
| On main | `cbe93c8` (merge of `m5-adopt`): `src`, `test/`, `.github/` trees identical to the candidate; `info.yaml` differs only in the title |
| RTL / config sha256 | `pe_engine.v` e034ce23..., `pe_core.v` 11c8de1e..., `pe_host_spi.v` 927c664a..., `project.v` e8abcee8..., `config.json` 7e3b528e... (full values: `m5_r1cg_adoption_report.md` section 2) |
| Final netlist sha256 | e5c1a0a4c6d1055e3072bd2e0b425ddb9aec3a7fc2d129a134d535463f84ea27 |
| GDS sha256, dates masked | 165dd5ecd87bfe3fb1ef1a42130bb25f2f0ba2bd91f9410ea0ae6cb185a9f7dc |
| Toolchain | LibreLane 3.1.0rc1, tt-gds-action 715292c, tt-support-tools 86656d9, IHP-Open-PDK e73adb4 |

## 2. Evidence

| Role | Run | Commit | Report |
|---|---|---|---|
| **Evidence of record** | **49976671319** | `3b7b715` / `1636d01` | `m5_r1cg_adoption_report.md` |
| Independent main-branch confirmation | 50306161965 | `cbe93c8` | `m5_confirm_gds.md` (no design difference, no tuning) |

Gates (`m5_r1cg_adoption_report.md` section 1; `m5_adopt_report.md`):

| Gate | Status |
|---|---|
| Selection: routed flow, independent STA, electrical comparison | PASS |
| A: regression, formal, R1c proofs, mutation | **QUALIFIED PASS**: formal 13 / 14, `compat_equiv` cannot run (Yosys `$dlatch`); compensating proof `compat_r1cref.sh` with the memory substituted; the `compat_equiv` log of the m5-adopt WSL run was not kept |
| B: routed SDF simulation, 3 corners | PASS (d55 rerun limitation recorded) |
| C: RTL review | complete, 6 findings OPEN |
| m5-adopt branch regression (WSL, `81a73e1`) | 19 / 20 baseline steps; lockstep N = 3 and N = 4 41 / 41; same qualification as Gate A |
| Confirmation GDS | identical design to the evidence of record |

Frozen figures (both runs): utilization 41.58 %, 38,246 standard cells, wire length
2,474,987 um; setup WS +11.026 / +12.949 / +14.103 ns and hold WS +0.580 / +0.269 / +0.068 ns
(slow / typ / fast); 0 setup and 0 hold violations; routing DRC, Magic DRC, illegal overlap 0;
LVS "Circuits match uniquely"; antenna 0 / 0; precheck passed; gate-level tests 10 / 10.

## 3. Archive

GitHub keeps CI artifacts for 90 days: those of run 49976671319 expire on Mar 17, 2027 and
those of run 50306161965 on Mar 18, 2027. They are archived outside Actions (section 3.1). The
evidence extracted into the repository stays in `docs/evidence/m5/` (`r1cg_run/`,
`r1cg_sta/`, `r1cg_sdf/`, `r1cg_gate_a/`, `adopt/`, `confirm_gds/`).

| Run | Artifact | Bytes | Digest (sha256) |
|---|---|---|---|
| 49976671319 | tt_submission | 19,809,557 | a360602668a34469ae311dca90ca924814c7232443a3a48f4f7813e8e808ef25 |
| 49976671319 | GDS_logs | 359,084,232 | 97f98bc6932548e60f4af02f378725b73ea8fe4f325795d1d3f5518538ab0156 |
| 49976671319 | gatelevel_test_results | 2,271,908 | 563be801b51f7692d3c83757f86066de5b0d49ae2d48c9d13ef14d6e13fb991c |
| 49976671319 | precheck_reports | 6,899 | 858039cf83d726f9f98a7a5d7efbb28bd87253a596a01a041347a9f760f4b519 |
| 49976671319 | gds_render | 24,240,693 | c9d6be8052c69db2f09b1721e8ec083896f76e6d82b0461047fd28cb13302f3a |
| 50306161965 | tt_submission | 20,370,019 | 7704b843c17291113cb831c0db994c30b0f0a31d622076e54e0bd7b115043139 |
| 50306161965 | GDS_logs | 359,062,983 | 8c23dd1f2a749619d6519b570bf2fb02ea80cd68c17104edd6721ecb8abf16de |
| 50306161965 | gatelevel_test_results | 2,272,445 | 168b7f5c5875588b967f949ee27da6e431a87f35ab52c10032287526d7b2a037 |
| 50306161965 | precheck_reports | 6,900 | 77a423342e58d8f3820f4837f9fbb09a1b9a010dc21afeee41a9c439d46b9840 |
| 50306161965 | gds_render | 24,240,693 | 6ecc09798f85eeee7effc2c7f882e8cc3f9385803263ac9c243f3afd5d347cf6 |

### 3.1 Where the archive is kept

- Git tag `freeze-r1cg` on the commit that adds this report (the tag name does not start with
  `v`, so it starts no GDS run).
- A GitHub release on that tag with the downloaded artifacts of both runs attached as
  assets (release assets do not expire). Each attached file is checked against the digest
  above.
- A local copy of the same files (D:\Git\jane_street_asic_competition\archive).

## 4. Qualifications and open items (kept in the freeze record)

None of these is closed, reclassified or removed by the freeze.

| # | Item | Class | Source |
|---|---|---|---|
| 1-6 | Gate C findings 1 to 6: EXPERIMENT comments; FV_IMEM hooks; PINMISSING VDD/VSS lint on `lgcp_1`; behavioral clock gate in RTL simulation and formal; +68 ps fast hold margin; `lgcp_1` on the PDK exclusion lists | 1-3 verification hygiene, 4 simulation-model limitation, 5-6 physical implementation risk | `m5_r1cg_adoption_report.md` 6 |
| 7 | `verif/formal/r1c/equiv_engine_ref.sh` defaults to the pre-rewrite SHA `7b674ee`; runs pass the rewritten `a8802eb` explicitly; the default is **not fixed** | verification hygiene | `m5_adopt_report.md` 4 |
| 8 | §4 latency-bound wording and T_TS_FRAC: **OPEN**; no reconstruction or substitution with the derived bound | specification | `m4_report.md` 1, 6 |
| 9 | +68 ps fast-corner hold margin (`u_core.presc_q[2]`), after 0.25 ns clock uncertainty | physical risk | `m5_r1cg_adoption_report.md` 7 |
| 10 | `sg13cmos5l_lgcp_1` on the PDK exclusion lists without a documented reason (96 instances; LVS, DRC and gate level pass) | physical risk | `m5_r1cg_adoption_report.md` 7 |
| 11 | PIN_EN + POL combined-write handover hazard: architecturally present, not fixed (not observed in the R1c-g SDF simulation); pulse-free procedure in `isa.md` 9.5 | design hazard, documented | `m5_r1cg_adoption_report.md` 5, 7 |
| 12 | Max slew / cap / fanout: documented flow warnings (232 / 70 / 61 at the worst corner, no clock nets); positive timing slack on the affected paths is **not electrical compliance**; residual risk retained | physical risk | `m5_headroom.md` 5.2.12, `m4_report.md` 5b.3 |
| 13 | Gate A qualification: `compat_equiv` cannot run on the latch netlist (Yosys `$dlatch`); the `compat_equiv` log of the m5-adopt WSL run was not kept | verification limitation | `m5_adopt_report.md` 3.1 |
| 14 | Instruction memory not reset; power-up contents unknown (documented behavior) | documented behavior | `m5_r1cg_adoption_report.md` 7 |

## 5. Post-freeze maintenance changes

Each entry below was decided individually; none changes the frozen implementation, its
identity (section 1), its evidence (sections 2 and 3) or the open items (section 4).

| # | Date | Change | Checks |
|---|---|---|---|
| 1 | Dec 19, 2026 | Re-authoring of one commit: the merge of protocols-c into m4-ts (`f1ef12c`) had been made with an AI tool's author and committer identity, against the repository's authorship rule. It is re-authored as hashinisraq; its tree, parents' trees, dates and message are unchanged. Its 17 descendants are rewritten with the same trees, authors, dates and messages (their signatures are dropped), and the annotated tag `freeze-r1cg` is recreated with the same tagger, date and message on the rewritten copy of `6f2780c` (`8339061`). Branches `main`, `m4-ts`, `m5-adopt` and `docs-final` moved; no other commit, branch or tag changed | every rewritten commit has a tree identical to its original; the evidence-of-record commit `1636d01` (branch `grt-r1c-g`) and all M3 and M4 evidence commits are unchanged; the release assets are unchanged. Old to new map: `docs/evidence/history_rewrite/commit-map-2.txt` (18 commits, sha256 c554abd5a22cc51e...). SHAs quoted in earlier documents (for example `cbe93c8`, `cf12430`, `6f2780c`, `b7bccef`, `5ac8f16`) refer to the originals and are translated by that map |
| 2 | Dec 20-22, 2026 | Final validation (verification code only): two directed lockstep tests (`test_linecode_can_tx_stuff`, `test_pin_index_wraps_mod20`) for paths the final mutation run showed were not driven, mutation-tool fixes, final validation scripts, and the final regression, coverage and mutation results; [final_validation.md](final_validation.md) | `src`, `test`, `info.yaml`, `.github`, `model` and `programs` identical to `freeze-r1cg`; CI runs 50646823034 and 50720909895 reproduce the record run (log comparison). For item 13 the `compat_equiv` log is now captured (`docs/evidence/final/`); it shows the `$dlatch` cause, and the qualification is unchanged. No open item closed |

## 6. Scope after the freeze

Allowed without reopening the freeze: programs, host software, documentation and tests that
do not change `src/`, `info.yaml` design fields, the flow configuration or the GDS. Any change
to RTL, configuration or the physical flow needs a new review and new physical evidence.
