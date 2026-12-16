# M5 routing headroom: feasibility findings and proposal

Status: investigation only. No M5 RTL, no change to the approved M4 source, configuration or
evidence. Reference design: M4 d55 (`193b8f8` + `PL_TARGET_DENSITY_PCT` 55, run 49138494915).

## 1. Global-route layer adjustment: not feasible (measured)

The recommended first experiment was to shift routing demand from Metal3 to Metal4. The PDK
and the d55 run show that this cannot work:

| Layer | Direction (tech LEF) | Signal routing | d55 usage | d55 overflow |
|---|---|---|---|---|
| Metal1 | horizontal | no (min routing layer Metal2) | 0 % | 0 |
| Metal2 | vertical | yes | 78.18 % | 62 |
| **Metal3** | **horizontal** | yes, **the only horizontal routing layer** | **89.73 %** | **18,583** |
| Metal4 | vertical | yes | 29.73 % | 196 |
| TopMetal1 | horizontal | no (max routing layer Metal4) | | |

- Directions: `ihp-sg13cmos5l/libs.ref/sg13cmos5l_stdcell/lef/sg13cmos5l_tech.lef` at IHP-Open-PDK
  `e73adb4` (the pinned PDK), SHA-256 `d16bb609a966ce44...`.
- Routing range: d55 job log, `GRT-0020 Min routing layer: Metal2`, `GRT-0021 Max routing
  layer: Metal4`.
- The overflow is horizontal: max H overflow 16, max V overflow 1 (congestion report).

Metal4 is vertical, like Metal2. Horizontal demand can only use Metal3, so lowering Metal3's
capacity (layer adjustment) would raise its overflow rather than move demand. The vertical
layers have room (Metal4 at 30 %); the horizontal layer does not. Horizontal routing capacity
is the binding resource.

Changing the routing-layer range (Metal1 or TopMetal1 for signals) is outside the Tiny Tapeout
template (TopMetal1 carries the power grid; Metal1 holds the cell pins and rails) and is not
proposed.

## 2. Where the logic is (measured, pre-layout)

Hierarchical Yosys synthesis of `193b8f8` with the IHP sg13cmos5l typical liberty (same
liberty and flow family as `verif/ppa/synth_ihp.sh`, without flattening):
`docs/evidence/m5/synth_hier_193b8f8_typ.stat`.

| Block | Cells | Area (µm²) | Share |
|---|---|---|---|
| `pe_engine` (each) | 7,325 | 120,349 | |
| 3 x `pe_engine` | 21,975 | 361,046 | **93.0 %** |
| `pe_core` (shared logic, timestamp, IRQ) | 1,397 | 17,561 | 4.5 % |
| `pe_host_spi` | 564 | 9,754 | 2.5 % |
| total (hierarchical) | 23,937 | 388,374 | |

Inside one engine: 1,042 flip-flops (`dfrbpq_1`, 48.99 µm² each), of which **512 are the
instruction memory** (`reg [15:0] imem [0:31]`), plus its write decode and a 16-bit 32:1 read
mux. Other storage: configuration (11 x 16), TX / RX FIFOs (2 x 4 x 16), X, Y, OSR, ISR, CRC.

Library facts that matter (typical liberty): every flip-flop has a reset pin (`dfrbp*`,
`sdfrbp*`); there is no reset-less flip-flop. A flip-flop without reset in the RTL (all
1,536 instruction-memory bits) therefore needs RESET_B tied high, and LibreLane places one tie
cell per flop (3,270 `tiehi` in the routed M4 designs). The level-sensitive latch `dlhq_1`
(30.84 µm²) has no reset pin.

## 3. Proposal: measured feasibility, before any M5 decision

Measure routing headroom with a place + global-route run (stopping after global routing,
about 30 to 40 minutes) on isolated experiment branches. Each run produces per-layer usage and
overflow, the congestion distribution, estimated wire length and the post-global-route
timing. GitHub runners are used because the sandbox cannot pull the LibreLane image (ghcr.io
blocked). All branches use `193b8f8` + d55 configuration unless stated. None are merged.

| Run | Change (isolated) | Purpose |
|---|---|---|
| R0 | none (d55 to global routing) | calibration: must reproduce d55's 18,841 overflow and 89.73 % Metal3 exactly |
| R1 | instruction memory as latches (`dlhq`), same depth and behaviour | the largest reduction without losing capability: per bit 30.84 µm² and no tie cell, against 48.99 + 7.26 µm²; about -1,536 instances and about -10 % cell area (estimate, to be measured) |
| R2 | instruction memory 24 words instead of 32 | a capability trade (CEC uses 28 words; several programs exceed 16) |
| R3 | N = 2 engines | upper bound of the logic lever; large capability loss, for scale only |

R1 is the candidate; R2 and R3 bound the trade space. Adoption of any of them would be a
separate RTL decision with full verification (model, lockstep, formal, mutation, gate-level
SDF; a latch memory needs its write timing proven in addition), not part of this experiment.

## 4. More tiles: not available (measured)

The tile sizes the flow accepts for sg13cmos5l are defined in tt-support-tools
(`tech/ihp-sg13cmos5l/tile_sizes.yaml`). At the pinned commit `86656d9`, on the cmos5l branch
(`d66cf17`, 2026-09-21) and on `main` (`a329b99`, 2026-12-10) the list is the same and
**8x4 (1,724.16 x 710.64 µm) is the largest size**; the project already uses it
(`info.yaml`: `tiles: "8x4"`). No larger digital tile size exists for this PDK in the Tiny
Tapeout flow, so "more tiles" is not a contingency; cost and aspect ratio do not arise.
Logic reduction is the only lever that adds routing headroom at fixed die size.

## 5. Experiments R0 to R3 (approved; place + global route only)

Branches (each from `exp-m4-d55` `7b674ee`; only the listed files differ):

| Run | Branch | Commit | Files changed vs `7b674ee` |
|---|---|---|---|
| R0 | `grt-r0` | `49eea5f` | `.github/workflows/grt_exp.yaml` (the measurement workflow) |
| R1 | `grt-r1` | `79b2ecf` | workflow + `src/pe_engine.v` (latch instruction memory; LATCH lint waived, row enable renamed after the first run failed lint) |
| R2 | `grt-r2` | `015a3ee` | workflow + `src/pe_engine.v` (24 words) |
| R3 | `grt-r3` | `89fd199` | workflow + `src/project.v` (N = 2) |

Workflow: the pinned flow of the gds workflow (tt-support-tools `86656d9` user config,
LibreLane 3.1.0rc1 dockerized, `--pdk ihp-sg13cmos5l`, the same `src/config.json` with
density 55), with `--to OpenROAD.STAMidPNR-3`: synthesis through placement, CTS, resizer,
global routing (the one `GRT-0096` congestion report of the full flow), post-global-route
repair and timing. It stops before detailed routing. It logs the source SHA, file hashes,
LibreLane version, Docker image digest, PDK SOURCES and resolved configuration, and uploads
the run directory even on failure. The test workflow also runs on these pushes; R2 and R3
are expected to fail tests that need words 24 to 31 or a third engine.

### 5.1 Synthesis (pre-layout, sandbox)

Yosys 0.71, flat, IHP sg13cmos5l typical liberty (`34163f3e...`), `abc -D 33333`; the same
flow for all four. LibreLane's per-flop tie cells are not in these counts. Evidence:
`docs/evidence/m5/synth_variants/grt-r*.stat`.

| Run | Cells | Flip-flops | Latches | Area (µm²) | Area vs R0 | Cells vs R0 |
|---|---|---|---|---|---|---|
| R0 | 24,089 | 3,270 | 0 | 369,713 | | |
| R1 | 21,650 | 1,743 | 1,536 (`dlhq_1`) | 311,180 | -15.8 % | -10.1 % |
| R2 | 22,984 | 2,886 | 0 | 339,578 | -8.2 % | -4.6 % |
| R3 | 16,509 | 2,260 | 0 | 252,516 | -31.7 % | -31.5 % |

- R0's 3,270 flip-flops equal the routed d55 count.
- R1 inferred the intended structure: one latch process per word (`g_imem[0..31].q`), 512
  `dlhq_1` per engine, x 3 = 1,536.
- Flip-flop reconciliation (evidence `docs/evidence/m5/r1_reconcile/`, Q-net names of every
  mapped cell and the RTL-level register list of both versions):
  - RTL level (before mapping): R1 has exactly R0's 262 named register bits plus
    `imem_wa_q` 5, `imem_wd_q` 16, `imem_we_q` 1. Nothing is merged there.
  - Mapped engine: 1,042 = 512 `imem` + 5 + 2 + 2 anonymous + 521 named. The 5 anonymous bits
    in R0 are the instruction memory's read-address register: Yosys infers `imem` as a
    synchronous-read memory and absorbs the next-pc register into its read port
    (`RD_CLK_ENABLE 1`, read address driven by the next-pc mux; `grt-r0_memories.txt`).
    Mapped to flip-flops, that becomes a 5-bit duplicate of `pc`. In R1 the latch rows are
    read through a plain mux on `pc`, so the duplicate does not exist. The other anonymous
    2 + 2 bits are the TX and RX FIFO read-address registers, present in both.
  - So per engine R1 = 1,042 - 512 - 5 + 22 = 547 (measured 547).
  - Top level: 3 x 547 + 144 (core and host) = 1,785 expected; measured 1,743. The 42 bits
    are `imem_wa_q` and `imem_wd_q` (21 bits): the three engines receive the same host write
    bus, so the flattened design keeps one copy (2 x 21 merged). `imem_we_q` stays per
    engine.
- Tie cells: LibreLane ties RESET_B of every flip-flop whose reset is not used (R0: 3,270
  `tiehi` = 3,270 flip-flops, all reset logic is synchronous). `dlhq_1` has no reset pin, so
  R1 should need 1,743 ties, 1,527 fewer than R0; confirmed or corrected by the R1 run.
- R2: -384 flip-flops (3 x 8 words x 16 bits).
- In the routed flow each of the 1,536 R1 memory bits also loses its tie cell (latches have
  no reset pin), so R1's instance reduction in LibreLane should exceed the synthesis -10.1 %.

### 5.2 Physical results (full gds runs)

The `grt_exp` workflow failed on its first use (`runs/wokwi` missing). The user instead ran
the full gds workflow on each branch; the place and global-route data below come from those
runs, and the runs also went through detailed routing and sign-off checks. Same flow, pins
and density 55 as d55. Evidence: `docs/evidence/m5/grt_runs_metrics.txt` (extracted from the
job logs by `verif/physical/extract_run_metrics.py`). Step times are from step start times in
the log.

| Run | gds run | Result |
|---|---|---|
| R0 | 49325687972 | gds success. Calibration: all 64 key log lines identical to d55 49138494915 |
| R1 | 49733316791 | gds failed at the final timing checkers (setup, hold); routing, DRC, LVS, antenna passed; precheck and gl_test skipped |
| R1 (first) | 49325719900 | failed in lint (32 `%Error-LATCH`); kept as history |
| R2 | 49325779602 | gds success; timing, DRC, LVS clean |
| R3 | 49325806065 | gds success; gl_test fails as expected (tests need 3 engines) |

| Metric | R0 | R1 | R2 | R3 |
|---|---|---|---|---|
| Instances at placement | 39,099 | 34,663 (-11.3 %) | 37,379 (-4.4 %) | 22,405 (-42.7 %) |
| tiehi | 3,270 | 1,743 | 2,886 | 2,260 |
| Latches (`dlhq_1`) | 0 | 1,536 | 0 | 0 |
| Placement utilization | 47.23 % | 40.49 % | 44.18 % | 28.86 % |
| GRT Metal2 | 78.18 % | 60.78 % | 58.57 % | 33.52 % |
| GRT Metal3 | 89.73 % | 73.18 % | 72.89 % | 41.29 % |
| GRT Metal4 | 29.73 % | 11.66 % | 11.42 % | 5.26 % |
| GRT total overflow | 18,841 | 77 | 45 | 0 |
| Routed wirelength (µm) | 3,171,498 | 2,438,013 (-23.1 %) | 2,439,833 (-23.1 %) | 1,397,182 (-55.9 %) |
| Detailed routing | 146 min | 72 min | 46 min | 35 min |
| Setup (slow corner) | clean (WS 6.74 ns) | FAIL: 69 reg-to-reg violations | clean | clean |
| Hold (fast corner) | clean (WS 0.001 ns) | FAIL: 3 violations | clean | clean |
| DRC / LVS / antenna | pass | pass | pass | pass |

R1 notes:
- The tie and latch counts confirm 5.1: 1,743 ties (one per remaining flip-flop) and 1,536
  latches.
- Timing root cause: 5.2.2. (The clock-gating hypothesis written here before the STA
  reports were read was not confirmed; see 5.2.2.)

### 5.2.1 Comparison and recommendation (feasibility only; no sign-off claim)

- R0 reproduces d55 exactly, so the comparisons are normalized.
- Routability: R1 and R2 reach the same level (Metal3 73 %, overflow under 100, wirelength
  -23 %), against 89.7 % and 18,841 for R0. Either one gives M5 real headroom: about 16
  percentage points of Metal3 and half the detailed-routing time.
- R1 keeps the full capability (32 words, no ISA, assembler, host or program change) and has
  the larger area margin (utilization 40.5 % vs 44.2 %). It is not clean as built: it fails
  setup and hold, both most likely in the ad hoc latch enable, and it adds the latch
  verification burden of 5.3.
- R2 is clean as built but removes words 24 to 31 and changes the ISA, assembler, host range
  and documentation; `cec_tx.asm` (28 words) would no longer fit.
- R3 is a scaling bound only (removes a third of the product's concurrency).

Recommendation: R1 is the strongest candidate on capability and routing, subject to one
condition: its timing failures must be fixable without losing the routing gain or changing
the semantics (root cause in 5.2.2). R2 is the fallback if R1 cannot meet that condition. Neither
is adopted by this report.

The R1 adoption plan, for a separate decision, if an R1b passes:
1. RTL review of the latch memory and its write clocking.
2. Latch write and read timing proof: STA clean at all corners, plus gate-level SDF
   simulation at three corners with writes at every phase relation.
3. Initialization semantics: unknown at power-up, as today (documented imem residual);
   no change to the compatibility statement.
4. Full regression, formal (latches in the model) and mutation, on WSL.
5. A complete physical run with precheck and gl_test, and a routed comparison against d55.

### 5.2.2 R1 STA root cause (run 49733316791 artifact, measured)

Evidence: `docs/evidence/m5/r1_sta/` (`r1_metrics.json`, violator lists, worst paths,
`r1_sta_analysis.txt`); scripts `verif/physical/sta_categories.py`, `sta_violators.py`,
`sta_latch_decomp.py`. The reports give one worst path per endpoint.

Path categories (endpoints, worst slack):

| Corner | latch -> FF (setup) | FF -> latch D (setup / hold) | clock-gating checks (setup / hold) | FF -> FF hold |
|---|---|---|---|---|
| slow | 968, -1.925 ns, **69 violated** | 10.88 / 0.70 ns | 11.71 / 34.27 ns | 0.569 ns |
| typ | 968, +4.870 ns | 12.90 / 0.29 ns | 13.44 / 33.80 ns | 0.177 ns |
| fast | 968, +8.970 ns | 14.09 / 0.09 ns | 14.44 / 33.54 ns | **-0.039 ns, 3 violated** |

Setup (69, slow corner):
- All 69 are latch -> flip-flop paths with launch on `clk'` (the falling edge, when the row
  opens) and capture on the next rising edge: a half-cycle path. Every one starts at the same
  row, engine 0 word 31 (`g_imem[31].q[1]` 52 paths, `q[6]` 17), and ends at 69 different
  flip-flops (D nets unnamed after synthesis), through the instruction read mux on `pc` into
  the decode and execute logic.
- They are ordinary setup checks, not clock-gating checks. The 113 clock-gating checks that
  OpenSTA inferred on the row-enable gates pass at all corners with at least 11.7 ns setup
  margin. **The clock-gating hypothesis is not confirmed.**
- Worst path: launch latency 5.63 ns (clock fall to latch GATE: the row enable is a
  `nor2_1` with 2.06 ns delay and 2.8 ns slew, followed by a clock subtree that CTS built on
  the row-enable net), data 15.23 ns (latch Q to flip-flop D), capture latency 3.01 ns.
  Budget: 16.67 + 3.01 - 0.25 - 0.19 = 19.23 ns against 5.63 + 0.29 (latch GATE -> Q) +
  15.23 = 21.15 ns.
- Over all 968 latch-launched endpoints: launch latency 3.69 to 5.64 ns (median 4.33), data
  delay up to 15.23 ns. With the half-cycle budget, even a launch latency equal to the
  capture latency would leave only about +0.7 ns at the slow corner. The structural cause is the
  half cycle; the plain-logic gated clock adds 0.7 to 2.6 ns on top.
- The half-cycle path is functionally real: with the R1 timing, a word written by the host
  in cycle t is in the row from the middle of cycle t+1, and R0 semantics require a read of
  that word in cycle t+1 to return the new value at the edge ending t+1. So it cannot be
  declared false without changing the collision semantics.
- Side effect on the clock tree: CTS treated the 96 row enables as clocks and balanced the
  main tree against them: 63 delay buffers on `clk` (d55: 0), 857 clock buffers (d55: 534),
  worst setup skew 1.40 ns at fast (d55: 0.60).

Hold (3, fast corner):
- Flip-flop -> flip-flop in the host SPI shift registers (`u_spi.tx_sr[20]`, `rx_sr[23]`,
  `rx_sr[7]` to their next stages), -0.039 / -0.033 / -0.010 ns. No latch and no row enable
  on these paths. Cause: 0.41 ns clock skew between adjacent shift-register flip-flops, left
  after hold repair (1,516 hold buffers inserted). d55's hold margin was already 0.001 ns
  (`u_core.g_eng[2].u_eng.rx_rd[0]`), so this is hold-repair margin. A contribution from the
  changed clock tree (delay buffers, larger skew) is possible and not separable from these
  reports.

Conclusion: the R1 setup failures are caused by the latch rows opening in the second half of
the cycle (a half-cycle read path that the semantics need), made worse by the plain-logic
gated clock. They are not clock-gating check failures. The hold failures are not latch
paths.

### 5.2.3 R1b proposal (no RTL change made; for approval)

Open the rows in the first half of the cycle with the library's integrated clock gate
`sg13cmos5l_lgcp_1` (`clock_gating_integrated_cell : "latch_posedge"`; internal latch
transparent while CLK is low; GCLK = CLK and the latched enable), one per word per engine
(96 cells, 27.2 µm² each, 2,613 µm² total). Present in all corner liberty files; its LEF/GDS
and its status in the LibreLane PDK dont-use list are to be checked before dispatch (the
sandbox PDK copy holds only the liberty files):
- Enable: `imem_we && imem_addr == w`, sampled by the gate's latch during the low phase of
  the write cycle t (the same signals R0 samples at the edge ending t). No `imem_we_q` /
  `imem_wa_q` registers.
- Data: `imem_wd_q`, registered at the edge ending t (as in R1), stable through t+1.
- Row latch transparent while GCLK is high: the first half of cycle t+1 only.

Timing consequences (to be measured by R1b):
- Read: latch launch on the rising edge, capture on the next rising edge: a full cycle, the
  same budget as R0's synchronous read. The 15.2 ns worst data delay would have about 17 ns
  of margin before latency differences.
- Write: `imem_wd_q` (rising edge) to latch D, setup to the latch closing at mid-cycle (half
  cycle; short path, measured R1 margin 10.9 ns); hold against the next data change one full
  edge later.
- Enable: full cycle to the gate's setup at the rising edge, as in R0's write enable.
- CTS sees 96 standard clock gates instead of 96 plain-logic clocks.

Semantics to prove before the run (R0 = reference):

| Case | R0 (flip-flop memory) | R1b |
|---|---|---|
| Host write in cycle t, read of that word in cycle t | old value | old value (row closed in t) |
| Read in cycle t+1 | new value | new value (row open from the start of t+1, full-cycle path) |
| Writes in consecutive cycles, same or different words | each lands in the next cycle | each row pulses in its own cycle with that cycle's data |
| Engine running while written (collision) | as above | as above |
| Power-up | unknown, no reset | unknown, no reset |

Proof steps before dispatch: RTL equivalence of the read data against R0 at every cycle
boundary (cycle-level model with the gate's latch, formal where the tools support latches),
the full regression and mutation in the sandbox, and gate-level simulation of the
synthesized R1b with writes in every cycle relation. Then an isolated full gds run on a new
branch `grt-r1b` from `exp-m4-d55` (R1, d55 and M3 evidence untouched). If R1b does not
close timing with these semantics, R2 stays the fallback with its 24-word capability loss
(5.3).

### 5.3 Capability and verification implications (for any later decision)

- **R1**: same 32-word architecture, ISA, assembler and host interface. To prove before
  adoption: write timing (data / address / enable registered; latch open only while clk is
  low in the cycle after the write; the half-cycle path through the latch into the
  instruction decode must meet setup at all corners), glitch-free enable (decode AND !clk;
  a clock-gating cell or equivalent proof), read visibility (a word written in cycle t is
  read at the edge ending cycle t+1, as in the flip-flop version), behaviour while the engine
  runs (writes to the executing program), power-up contents (unknown, as today: the
  instruction memory is not reset), and the formal compatibility proof (latches in the
  model). Independent latch-timing check: gate-level SDF simulation at three corners with
  writes at every phase relation, plus STA of the latch enable and data paths.
- **R2**: addresses 24 to 31 removed; writes ignored and pc 24 to 31 reading `jmp 0` in the
  experiment. Programs longer than 24 words would no longer fit: `cec_tx.asm` (28 words) and
  any others, to be listed; the ISA (5-bit jump targets, `WRAP`), the assembler limit, the
  host `RD`/`WR_IMEM` range and the documented 32-word architecture would all change.
- **R3**: one engine fewer: two concurrent protocols instead of three; every three-engine
  example and test (for example `example_03_three_protocols`) and the 3-engine capture
  scenarios would no longer apply. Scaling bound only.

Approved at review: R0 to R3 as isolated measurements; no adoption without a separate decision.
