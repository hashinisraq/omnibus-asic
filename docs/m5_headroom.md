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

### 5.2.4 R1b pre-dispatch verification (branch `grt-r1b`, measured; no physical run yet)

Approved at review: R1b as an isolated measurement, dispatched only after the checks below.
Branch `grt-r1b` from `exp-m4-d55` (`7b674ee`): RTL `78bb03f`; verification `aa9aa37` to
`22953b4` (`aa9aa37` also adds formal-only `ifdef FV_IMEM` includes to src, inactive in the
flow). R1, d55 and M3 evidence unchanged. Evidence: `docs/evidence/m5/r1b/`.

RTL (src/pe_engine.v): the memory becomes `pe_imem` (32 rows x 16 `dlhq` latches, one
`pe_icg` per row, registered write data, combinational read on `pc`); `pe_icg` is
`sg13cmos5l_lgcp_1` under `__librelane__` (flow lint and synthesis) and a behavioral model
of the same function elsewhere (non-blocking latch updates, so zero-delay RTL simulation has
no race between the gated clocks and the clk flip-flops). Everything else in pe_engine is
unchanged (check 2b).

**1. Cell check, `sg13cmos5l_lgcp_1` at the pinned PDK `e73adb4`**

| Item | Result |
|---|---|
| LEF | `MACRO sg13cmos5l_lgcp_1`, CLASS CORE, 7.2 x 3.78 µm, pins GATE, CLK (in), GCLK (out), VDD, VSS |
| GDS | cell present in `sg13cmos5l_stdcell.gds` |
| Liberty (slow 1.08 V 125 C, typ 1.20 V 25 C, fast 1.32 V -40 C) | `clock_gating_integrated_cell : "latch_posedge"`; CLK `clock_gate_clock_pin`, GATE `clock_gate_enable_pin` (setup_rising, hold_rising to CLK), GCLK `clock_gate_out_pin` (CLK -> GCLK positive unate, max_capacitance 0.3 pF); CLK min_pulse_width; statetable: internal latch transparent while CLK is low, GCLK = CLK & latched GATE; area 27.216 µm² |
| Verilog model | `not(CLK)` -> `ihp_latch` on GATE -> `and` with CLK: the same function and polarity |
| Clock polarity | rising-edge gate: GCLK pulses high in the first half of the cycle after GATE was high at the rising edge; matches the R1b design |
| Exclusion | **listed in both `synth_exclude.cells` and `pnr_exclude.cells`** of the PDK's LibreLane config (with `slgcp_1`, `sighold`, `sdfbbp_1`, `dfrbp_2`; the same list exists for sg13g2). In LibreLane 3.1.0rc1 these lists only become `-dont_use` for dfflibmap / abc and `set_dont_use` for the OpenROAD resizer; library cells are read as blackboxes, so an instantiated cell is kept (confirmed: synthesis keeps all 96). The PDK repository does not state why the cell is excluded; the likely reason is that an ICG must not be used as logic by abc or the resizer, but this is not confirmed. Risk, not a blocker for a measurement run. |

**2. Equivalence to R0 (M4 flip-flop memory)**

- 2a. pe_imem, phase-accurate (`verif/formal/r1b/run_r1b_formal.sh`, Yosys `clk2fflogic`:
  one solver step per clock phase; inputs change only at rising edges, as they come from clk
  flip-flops): **PASS**, BMC 8 phases and k-induction 8 (unbounded). Properties: A1 read data
  equals the flip-flop memory at the end of every low phase for every word written since
  power-up; A2 the read word never changes while clk is low; A3 the read word changes only at
  the rising edge after a write to that word; invariants I1 (registered data), I2 (every
  written row equals the flip-flop memory), J1/J2 (the gate holds the enable of the
  preceding low phase while clk is high; transparent while low). This covers same-cycle
  old-value reads, t+1 new-value reads, consecutive writes to the same or different words,
  writes while the engine reads (raddr free, every cycle) and power-up (unwritten words
  unconstrained in both).
- 2b. Whole engine (`verif/formal/r1b/equiv_engine_ref.sh`): pe_core + pe_engine at
  `7b674ee` against the R1b sources with pe_imem replaced by the M4 memory code: **PASS**,
  unbounded (equiv_induct -seq 4), N = 3: 8,390 cells proven, 0 unproven; N = 4: 10,856,
  0 unproven. So R1b differs from M4 only inside pe_imem, which 2a proves.

**3. Phase-sensitive gate-level simulation** (`verif/gl_r1b/run_gl_r1b.sh`): pe_imem
synthesized as in the flow (32 `lgcp_1`, 512 `dlhq_1`, 16 `dfrbpq_1`), PDK cell models,
20,000 random cycles per mode, inputs changing 1 ns, 10 ns, 20 ns or 32.3 ns after the
rising edge, or glitching in both phases and settling 1 ns before the edge. Checks: C1 read
data equals the reference 0.5 ns before every edge; C2 no read-data change while clk is low;
C3 no change without a write in the previous cycle; C4 never-written words read X.

| Mode | Writes | Reads of the word written that cycle (t) | Reads of the word written the cycle before (t+1) | Back-to-back writes to one word | Errors |
|---|---|---|---|---|---|
| 0 (+1 ns) | 4,874 | 1,469 | 1,506 | 178 | 0 |
| 1 (+10 ns) | 4,874 | 1,469 | 1,506 | 178 | 0 |
| 2 (+20 ns, low phase) | 4,874 | 1,469 | 1,506 | 178 | 0 |
| 3 (+32.3 ns) | 4,874 | 1,469 | 1,506 | 178 | 0 |
| 4 (glitches) | 5,107 | 1,518 | 1,579 | 209 | 0 |

**4. Regression, formal, mutation, negative controls**

- Baseline regression (`verif/baseline/run_baseline.sh`, sandbox, `78bb03f`): 17 of 18
  steps PASS (golden manifest, model tests, lockstep N = 3 and N = 4, 100 random seeds x 4,000
  cycles, full chip over SPI, SPI timing, host driver, 5 examples, playground cross-check,
  lint, Yosys check). The formal step: 13 of 14 PASS, including the engine and core proofs
  (the latch rows are modeled by `async2sync` there, so these proofs say nothing about the
  phase behavior; that is 2a). `compat_equiv` FAILED for a tool reason: its Yosys SAT steps
  cannot model latches (`No SAT model available for ... ($dlatch)`). Rerun with pe_imem
  replaced by the M4 memory (`verif/formal/r1b/compat_r1bref.sh`, sound by 2a and 2b):
  **PASS**, 7,989 of 7,989 cells proven, 5 of 5 outputs compared (the M4 count).
- Lint as the flow (`--Wall`, `__librelane__`, lgcp blackbox) and without: 0 warnings, 0
  errors. Yosys `check -assert` with the library: 0 problems.
- Mutation (`mutate.py --changed 7b674ee`): 5 sites on the changed lines; 4 valid, 4 killed
  by the lockstep suite, 1 invalid (does not compile).
- Negative controls, formal (`neg_controls.sh`): 8 hand mutants, all killed: gate latch
  transparent while high (I2), rows open while clk is low (A3), gate without latch (I2),
  unregistered latch data (I2), rows open while the gated clock is low (A3), data register on
  the falling edge (I1), enable ignores `we` (A3), read with the write address (A3).
- Negative controls, gate level (broken cell models), each must fail in at least one mode:
  no latch (C4 in modes 0, 1, 4), latch transparent while high (C4 / C3 in all modes), rows
  open in the low phase (C2 / C4 in all modes), R1 timing, rows open in the second half of
  t+1 (C2 in all modes: the cycle-level reads stay correct, only the phase checks catch it),
  unregistered latch data (C1 in modes 0, 1, 4). All killed. Modes where a control passes are
  the input timings that hide that defect (for example no-latch with inputs changing in the
  low phase), which is why all five modes run.

**5. Synthesis and the CTS precondition** (Yosys 0.71, flat, typ liberty; R1 rerun with the
same script for calibration: 21,654 cells, 1,743 FF, 1,536 latches, 311,173 µm², against the
recorded 21,650 / 1,743 / 1,536 / 311,180)

| Run | Cells | Flip-flops | Latches | Clock gates | Area (µm²) | Area vs R0 |
|---|---|---|---|---|---|---|
| R0 | 24,089 | 3,270 | 0 | 0 | 369,713 | |
| R1 | 21,650 | 1,743 | 1,536 | 0 | 311,180 | -15.8 % |
| R1b | 21,534 | 1,735 | 1,536 | 96 | 312,225 | -15.5 % |

- Flip-flops: R1's `imem_we_q` (3) and `imem_wa_q` (5, one copy after merging) are gone; the
  16 data bits remain (one copy shared by the three engines).
- Netlist structure (`verif/physical/icg_connectivity.py`): all 96 gates have CLK on the clk
  port; every latch GATE is a gate's GCLK, 16 latches per gate; every latch D is a flip-flop
  output; the clk port drives only flip-flop CLK pins (1,735) and gate CLK pins (96), no
  logic. In R1 clk also entered logic (the `!clk` term of each row enable), and that logic
  output became a clock net.
- CTS itself cannot be run here (OpenROAD is not available in the sandbox; the LibreLane
  image registry is blocked; the only installable OpenROAD build is from 2024 and not
  representative). Recognition of the gates by CTS and the absence of R1's row-enable clock
  trees are therefore acceptance criteria of the R1b run, checked before anything else:
  1. CTS log: no clock tree built on any `en` / row-enable net; one gated net per gate
     (GCLK, 16 sinks); report how CTS treats the 96 gates (sinks of the root tree, or
     traversed).
  2. Clock buffers, delay buffers on `clk` and skew against d55 (534, 0, 0.60 ns setup skew
     at fast) and R1 (857, 63, 1.40 ns).
  3. STA: 96 x clock-gating checks on the `lgcp_1` GATE pins reported by the library arcs;
     latch -> flip-flop paths launched on the rising edge (`clk`), not `clk'`.
  4. Setup and hold clean at all corners, DRC / LVS / antenna clean, precheck and gl_test
     pass.

Requested at review: dispatch the R1b full gds run (workflow `gds` on `grt-r1b`, pinned
flow, density 55 from `exp-m4-d55`) with the acceptance criteria above. Measurement only;
R2 stays the fallback.

### 5.2.5 R1b physical run 49792422377: did not complete (measured)

The gds job was cancelled at the 6 h job limit (12:05 to 18:05 UTC); precheck and gl_test
were skipped and no artifact was uploaded. Evidence: `docs/evidence/m5/r1b_run/`
(extracted from the job log).

Where the time went: synthesis to CTS took 5 min; CTS 26 s; then
`OpenROAD.ResizerTimingPostCTS` ran from 12:10:55 until cancellation (5 h 54 min,
about 5,800 repair iterations). Its `repair_timing -setup -setup_margin 0.05` found **1,536
endpoints with setup violations**, printed WNS 0.000 and TNS 0.0 on every iteration, never
reduced the count, and reported the same worst endpoint (`_62194_/D`) throughout. R1 and
d55 found no setup violations at this step (R1 19 min, d55 1.5 min).

Cause (inference from the log; the netlist was not uploaded, so the endpoint cell type is
not confirmed): 1,536 is exactly the number of row latches, so these are the latch D pins.
In R1b the write data `wd_q` is launched on the same rising edge that opens the row (GCLK),
so it always arrives while the latch is already transparent. OpenSTA then times the D pin by
time borrowing, which reports slack 0. A slack of 0 is below the resizer's 0.05 ns setup
margin, so every latch counts as violating, and no repair move can change it (the borrowed
time is not a delay to fix). In R1 the rows opened in the second half of the cycle and the
data arrived before they opened, so there was no borrowing. This is a timing-model and flow
interaction, not a measured functional or electrical failure: the real requirement on these
paths is setup to the latch closing edge (half cycle; R1 margin on the same data path 10.9
ns).

Clock-gate gate, from the CTS log only (STA not reached):
- All 96 `lgcp_1` kept (cell report: 96 clock-gate cells, 2,612.74 µm²).
- CTS recognized them: `clk` "for macros" has 96 sinks (the gates) and `clk_regs` has 1,735
  (the flip-flops); 98 clock nets plus 96 gated-clock nets `g_row[w].gclk` with 16 sinks
  each (5 clock buffers, depth 2 per gated net; R1 built the same per-row subtrees on its
  `row_en` nets).
- Latency balancing: 0 delay buffers (R1: 63). Clock buffers after CTS: 787 (d55 495 after
  CTS, 534 final; R1 857 final).
- No clock tree on any enable net; the enable logic stays data logic.
- Skew, the 96 clock-gating checks, latch launch/capture, setup/hold, DRC/LVS/antenna,
  precheck and gl_test: not available (the run stopped before STA).

Status: R1b is not a candidate (the run did not complete). Per the review instruction, the
run is investigated, not retried unchanged. Options for review (none implemented):
1. Design: hold the write data in a latch transparent while clk is low (wdata of cycle t
   settles in the low phase of t and is held through the high phase of t+1, while the row is
   open). Data then arrives before the row opens, so there is no borrowing. Same behavior
   as R0. New check: hold at the row's closing edge, where the data latch reopens on the same
   falling edge. Needs the same pre-dispatch verification as R1b.
2. Flow: lower the post-CTS (and post-GRT) resizer setup margin to 0. Not recommended: it
   is a configuration change from the pinned flow, it may still loop if the borrowing slack
   is reported as a tiny negative number, and it hides the case from the resizer instead
   of removing it.
3. Stop the latch path and take R2 (24-word imem) as the M5 headroom option.

### 5.2.6 R1c pre-dispatch verification (branch `grt-r1c`, in progress; no physical run)

Decided at review: R1c as an isolated experiment; R2 stays the fallback; R1b is not rerun and
the resizer margin is not changed. Branch `grt-r1c` from `grt-r1b` (`22953b4`): RTL and
verification `b97dffd` (`c324446` holds only the r1b -> r1c renames; all checks below ran on
the sources committed in `b97dffd`, byte-identical; mutation results `89ff8ea`). Evidence: `docs/evidence/m5/r1c/`.

Change from R1b (src/pe_engine.v, pe_imem only): the write-data flip-flop `wd_q` is replaced
by a latch `wd_l`, transparent while clk is low. It takes wdata in the second half of the
write cycle t and holds it from the rising edge that ends t through the high phase of t+1,
while the row is open. So the row's data settles before the row opens: no time borrowing at
the 1,536 row latches (the R1b failure).

**Phase and timing relationships** (one clock, `clk`; every gated clock is `clk` through a
library clock gate, so no generated clock is needed; all sequential cells are clocked from
the clk port, check 5):

| Edge | Event | Check (launch -> capture) | Window |
|---|---|---|---|
| rising, end of t | write-data latch closes; host flip-flop launches the next wdata | hold: host FF (rise) -> wd_l D, at wd_l closing (rise) | same-edge hold; setup to closing has a full cycle |
| rising, end of t | row opens (GCLK rises) | none at opening: row D settled in the low phase of t (arrives about 16.7 ns before the opening, if the hold above holds, nothing new enters wd_l) | no borrowing |
| falling, mid t+1 | row closes (GCLK falls); wd_l reopens and passes the next wdata | hold: wd_l (opening, fall) -> row D, at row closing (fall). **The same-edge race** | about 16 ns of setup window available for hold-fix delay |
| rising | clock gate closes its enable latch | clock-gating setup / hold on GATE vs CLK (library arcs) | full cycle / same-edge hold |
| rising, start of t+1 | row Q changes after GCLK rises | row (rise) -> read mux -> FF (next rise), full cycle; hold vs the same rise | as R1b |

Library values (`r1c_lib_arcs.txt`, input slew 0.1 ns): fast corner, clock gate CLK -> GCLK
0.12 / 0.13 ns, write-data latch GATE_N -> Q 0.15 / 0.19 ns, row latch hold at closing
-0.07 / -0.02 ns, write-data latch hold at closing -0.05 / -0.07 ns, flip-flop CLK -> Q 0.15
ns. Hand estimate of the falling-edge race with equal clock latency at the clock-gate CLK pin
and the write-data latch: hold slack = 0.15 (wd_l GATE_N -> Q) + data distribution - 0.12
(clock gate) - gated-net subtree + 0.02, so about +0.05 ns plus (distribution - subtree). R1b
built 2-level subtrees (about 0.17 ns at fast); the 16 data nets drive 96 latches each across
three engines, so they will be buffered too. **The sign therefore depends on the placed clock
tree and buffering; it is a real, constrained hold check that only STA on the routed design
can settle.** It is repairable without conflict: a hold fix delays the 16 data nets, which
have about 16 ns before the next row opening. Same for the rising-edge flip-flop -> wd_l
hold (+0.2 ns plus skew).

**Status of the review gates**

1. Phase relationship: formal A4 (below) proves the row input is constant while clk is high
   (whenever a row can be open), I1/I1b prove the write-data latch contents per phase; GL
   controls N7 (gated clock 1 ns late: the falling-edge race lost) is caught and P1
   (write-data latch 1 ns late: the race won) passes. The sub-phase timing itself: STA
   (pending, see the end of this section).
2. Setup and hold: relationship table and hand estimate above. Confirmation by STA: pending.
3. Functional equivalence:
   - pe_imem, phase-accurate (`run_r1c_formal.sh`): **PASS**, BMC 8 phases and k-induction 8,
     with A1-A4, I1, I1b, I2, J1, J2.
   - Whole engine vs `7b674ee` with pe_imem replaced by the M4 memory: **PASS**, N = 3
     8,390 / 0 unproven, N = 4 10,856 / 0 unproven.
   - Compatibility proof with the substitution: **PASS**, 7,989 / 7,989.
   - Baseline regression (sandbox, `b97dffd` sources): 17 of 18 steps PASS; formal 13 of 14 PASS;
     `compat_equiv` fails only because its SAT steps cannot model latches (as for R1b), and
     passes with the substitution above.
4. Negative controls and gate-level phase tests:
   - Formal (`neg_controls.sh`): 10 of 10 killed, including the write-data latch transparent
     while high (I1), the latch removed (I1) and **R1b's data flip-flop (A4)**: the phase
     property separates R1c from R1b.
   - GL (`run_gl_r1c.sh`, 5 input-timing modes x 20,000 cycles): R1c 0 errors in every mode
     (4,874 to 5,107 writes, about 1,500 reads in t and in t+1 of the written word per mode,
     178 to 209 back-to-back writes); N1 to N7 all killed; positive control P1 passes.
   - Mutation (`mutate.py --changed 7b674ee`): 4 of 4 valid killed, 1 invalid.
5. Synthesis (Yosys 0.71, flat, typ): 21,592 cells, 312,379 µm²; 1,719 flip-flops (R1b's 16
   `wd_q` flip-flops removed), 16 `dllrq_1` write-data latches (one copy shared by the three
   engines, as `wd_q` was), 1,536 `dlhq_1` row latches, 96 `lgcp_1`. Netlist structure: every
   clock gate on the clk port; every row latch GATE on a gated clock (16 each); every row
   latch D on a write-data latch Q; every write-data latch GATE_N on the clk port with RESET_B
   constant 1 and D from a host flip-flop (no logic); the clk port drives only 1,719 FF CLK,
   16 latch GATE_N and 96 clock-gate CLK pins.

**Open before dispatch:** a pre-route STA run of the synthesized netlist with the flow's
`base.sdc` at the three corners, to list every latch setup/hold check (including the two
same-edge races), the 96 clock-gating checks, confirm no time-borrowing endpoint and no
unconstrained endpoint. OpenSTA is not installed in the sandbox; building it was blocked by
the session's automatic safety check and is waiting for the user's approval. Without it the
timing part of gates 1 and 2 rests on the table and hand estimate above.

### 5.2.7 R1c pre-route STA (OpenSTA, measured)

Approved at review: an isolated OpenSTA build and pre-route analysis; RTL, constraints and
branches unchanged. Tool: OpenSTA `4cce1fa` built in the sandbox. Netlist: the flat Yosys
synthesis of the `b97dffd` sources (5.2.6, typ liberty; no placement, no wires, no buffering,
no CTS). Constraints: the flow's resolved `base.sdc` from the R1 run (one clock `clk`, 33.333
ns, uncertainty 0.25 ns, clock transition 0.15 ns, I/O delays 6.667 ns) with
`set_propagated_clock` removed, i.e. ideal clocks as the flow uses before CTS. The flow
defines no generated clock; the gated clocks are `clk` through the library clock gates.
Evidence: `docs/evidence/m5/r1c_sta/` (reports per corner), scripts
`verif/physical/r1c_sta.tcl`, `latch_d_borrow.tcl`.

**The two same-edge hold checks (worst path of each, every corner)**

| Corner | Check | Startpoint (launch) | Endpoint (capture) | Launch clock arrival | Data arrival | Capture clock arrival + uncertainty | Library hold | Required | Slack |
|---|---|---|---|---|---|---|---|---|---|
| slow | FF -> wd_l hold (rising) | _36234_ (rising edge-triggered flip-flop) | _38820_ (negative level-sensitive latch) | 0.000 (rise), ideal latency 0 | 0.468 | 0.250 (edge 0.000 + 0.250) | -0.145 | 0.105 | 0.363 |
| slow | wd_l -> row hold (falling) | _38805_ (negative level-sensitive latch) | _37781_ (positive level-sensitive latch) | 16.667 (fall), ideal latency 0 | 17.619 | 16.917 (edge 16.667 + 0.250) | -0.226 | 16.690 | 0.929 |
| typ | FF -> wd_l hold (rising) | _36234_ (rising edge-triggered flip-flop) | _38820_ (negative level-sensitive latch) | 0.000 (rise), ideal latency 0 | 0.291 | 0.250 (edge 0.000 + 0.250) | -0.102 | 0.148 | 0.144 |
| typ | wd_l -> row hold (falling) | _38805_ (negative level-sensitive latch) | _37781_ (positive level-sensitive latch) | 16.667 (fall), ideal latency 0 | 17.289 | 16.917 (edge 16.667 + 0.250) | -0.122 | 16.794 | 0.494 |
| fast | FF -> wd_l hold (rising) | _36234_ (rising edge-triggered flip-flop) | _38820_ (negative level-sensitive latch) | 0.000 (rise), ideal latency 0 | 0.221 | 0.250 (edge 0.000 + 0.250) | -0.042 | 0.208 | 0.013 |
| fast | wd_l -> row hold (falling) | _38805_ (negative level-sensitive latch) | _37781_ (positive level-sensitive latch) | 16.667 (fall), ideal latency 0 | 17.109 | 16.917 (edge 16.667 + 0.250) | -0.065 | 16.851 | 0.257 |

The rising-edge check is `u_spi.h_data[15]` (host data flip-flop) into the write-data latch
`wd_l[15]`; the falling-edge check is `wd_l[0]` into the row latch `g_row[12].q[0]` of engine
2. All 16 and all 1,536 endpoints of the two checks: positive at every corner (worst above).

**Constraint completeness and borrowing**
- `check_setup` (unconstrained endpoints, unclocked, no clock, multiple clocks, loops,
  generated clocks): no findings at any corner.
- No borrowing in R1c: every latch D endpoint has positive setup slack with respect to its
  opening edge (row D at least 14.99 ns, write-data latch D at least 15.59 ns, slow corner);
  every reported borrow amount is 0.000.
- The same script on the R1b netlist (`r1b_row_d_setup_end_slow.rpt`): **all 1,536 row-latch
  D endpoints at exactly 0.000 slack with time borrowing (1.584 ns on the worst)**, which
  confirms the R1b root cause of 5.2.5 by measurement.
- Clock-gating checks (96): setup at least 26.6 ns; hold positive at slow and typ (at least
  0.25 / 0.07 ns), **3 of 96 negative at fast (-0.030, -0.026, -0.026 ns, row 19 of each
  engine)**: the enable decode flip-flop to the gate's GATE at the same rising edge, before
  any hold repair.
- Whole design, pre-route: fast-corner hold worst -0.068 ns on ordinary flip-flop pairs; slow
  setup worst -0.106 ns on a flip-flop path through an unbuffered decode net. The approved
  R0 netlist analysed the same way shows the same hold paths (-0.068 ns) and a worse slow
  setup (-0.49 ns): pre-route artefacts that the flow's resizer repairs, not latch paths.

**Comparison with the +0.05 ns estimate (falling-edge race, fast)**
- Measured with ideal clocks: +0.257 ns after the 0.25 ns uncertainty. The data delay is
  larger than estimated (write-data latch GATE_N -> Q 0.442 ns, because the unbuffered net
  drives 96 latch inputs, 0.211 pF; the estimate assumed 0.15 ns into a small load), and the
  ideal clocks contain no clock-gate or subtree delay (the estimate included about 0.29 ns
  of it).
- Sensitivity (`skew_sweep.txt`): the check stays positive while the row gate's clock
  arrives up to about 0.25 ns later than the write-data latch's (+0.057 at 0.2 ns, -0.043 at
  0.3 ns, fast). The clock gate alone adds 0.12 ns and R1b's CTS built 2-level gated
  subtrees, so after CTS this check is expected near zero or slightly negative at fast
  before hold repair. That is the same finding as the estimate, now quantified: the check
  is real and constrained, its margin depends on CTS, and a hold fix (delay on the 16
  write-data nets) has about 15.7 ns of setup slack available without creating borrowing
  (row D setup slack at fast 15.75 ns).

Pre-route result against the review criteria: both same-edge hold checks positive at all
three corners; no unconstrained paths; no borrowing. Flags carried into the run's acceptance
gate: the rising-edge check has 0.013 ns beyond the 0.25 ns uncertainty at fast; the
falling-edge check depends on post-CTS skew (tolerance about 0.25 ns at fast); 3 clock-gating
hold checks are negative at fast pre-route. After CTS each of these must be positive with
the flow's own hold repair, at every corner, before R1c is accepted as a candidate.

### 5.2.8 R1c physical run 49952302990 (measured)

The run completed in 2 h 13 min (no stall: `ResizerTimingPostCTS` found no setup violations,
repaired hold on 1,453 endpoints with 1,458 buffers in 52 s) and **failed the hold checker
at the fast corner with 8 flip-flop -> flip-flop violations**; precheck and gl_test were
skipped. DRC, LVS and antenna pass. Evidence: `docs/evidence/m5/r1c_run/` (flow metrics,
violator lists, CTS report; post-route OpenSTA reports per corner from the run's netlist,
SPEF and SDC, which reproduce the flow's worst slacks exactly).

Acceptance gates, in the review order:

1. Clock topology: all 96 `lgcp_1` kept and recognized (`clk` for macros: 96 sinks);
   `clk_regs` 1,735 sinks (1,719 flip-flops + 16 write-data latches); 96 gated nets of 16
   row latches each; 3,367 sinks in total; 1 delay buffer (R1: 63); clock buffers 772 (d55
   534, R1 857). No clock tree on enable logic; check_setup finds no unclocked, unconstrained
   or generated-clock issues.
2. Same-edge hold checks (after 0.25 ns uncertainty; every endpoint positive at every corner):

| Corner | FF -> wd_l (rising), 16 endpoints | wd_l -> row (falling), 1,536 endpoints |
|---|---|---|
| slow | +0.571 | +1.070 |
| typ | +0.262 | +0.482 |
| fast | **+0.093** | **+0.183** |

   Fast-corner worst paths: rising, host flip-flop clock 0.744 ns, write-data latch GATE_N
   0.854 ns (0.110 ns later), a 0.233 ns hold buffer on the data; falling, write-data latch
   opens at 17.405 ns, the row's gated clock (through the clock gate) closes it at 17.622 ns
   (0.217 ns later, within the pre-route tolerance of about 0.25 ns), data through two fanout
   buffers (0.507 ns), no hold buffer on this path. Hold repair put buffers on all 16
   rising-edge paths (up to 0.319 ns) and on 896 of the 1,536 falling-edge paths (up to 0.430
   ns); without that delay the worst slacks would be about -0.140 and -0.101 ns. Both checks
   therefore end positive with usable margin, by the flow's own repair, as predicted in 5.2.7.
3. Clock-gating checks (96): setup at least 24.1 ns, hold at least +0.459 ns at fast (+0.785
   typ, +1.363 slow). The three pre-route fast-corner -30 ps checks are resolved.
4. Latch setup and borrowing: row latch D setup at least 11.49 ns, write-data latch D at
   least 15.0 ns; every borrow amount 0.000.
5. Overall: setup clean at all corners (worst +10.24 ns slow). Hold clean at slow and typ;
   **fast corner 8 violations**, worst -0.139 ns, total -0.602 ns: `u_core.sync1[11]`, `[6]`,
   `[9]` into their next stage, `h_data[0]`, `h_eng[0]` (two paths), `u_core.e_oe_own[15]`
   and engine 1 `cfg[4][9]`. None of them passes through a latch or clock gate. Worst path:
   0.356 ns of clock skew between neighbouring flip-flops, with a 0.234 ns hold buffer
   already inserted. The same sync1 paths had +0.15 to +0.21 ns in d55, so the change is
   most likely the different clock tree (worst hold skew at fast -0.847 ns vs d55 -0.725).
   This flow configuration repairs hold only after CTS; the post-GRT resizer step is skipped,
   so nothing repairs hold after routing.

Status: not a candidate (the run failed its hold checker, precheck and gl_test did not
run). The latch-specific gates pass; the remaining failure is ordinary flip-flop hold at the
fast corner. Options for review (none implemented, none weaken a constraint):
1. Raise the resizer's hold target margin (`PL_RESIZER_HOLD_SLACK_MARGIN`, now 0.1 ns) so
   hold repair before routing leaves room for the post-route skew change: a configuration
   change from the pinned flow, stricter rather than looser.
2. Enable hold repair after global routing (`RUN_POST_GRT_RESIZER_TIMING`, the
   `OpenROAD.ResizerTimingPostGRT` step, which this flow configuration skips; its hold target
   is `GRT_RESIZER_HOLD_SLACK_MARGIN`): also a configuration change.
3. Stop and use R2.

### 5.2.9 R1c-g: R1c with the post-global-routing resizer (run 49976671319, measured)

Decided at review: option 2 of 5.2.8 as an isolated experiment. Branch `grt-r1c-g`
(`3b7b715` from `b97dffd`): the only change is `"RUN_POST_GRT_RESIZER_TIMING": 1` in
`src/config.json`; RTL, SDC, hold margins (0.1 / 0.05 ns) and density unchanged. The flow is
identical to R1c up to global routing (same CTS report, same GRT 74.08 % / 127).

Flow result: gds success (2 h 08 min), setup and hold checkers clean at all corners, DRC,
LVS, antenna pass, **precheck pass, gl_test pass**. Evidence: `docs/evidence/m5/r1cg_run/`.

Post-GRT resizer (`resizer_post_grt.log`): setup, no violations; hold, 26 endpoints (WNS
-0.101, TNS -0.447 ns) repaired with 15 hold buffers, no resizing or cloning, WNS +0.051 ns
against its 0.05 ns margin, 5 s. Effect: +15 instances, GRT wirelength +137 (3,299,551 to
3,299,688), utilization 41.50 % to 41.52 %.

**Independent routed STA** (OpenSTA `4cce1fa`, final netlist + nom SPEF + the run's SDC,
propagated clocks; reproduces the flow: worst setup / hold slow 11.03 / 0.58, typ 12.95 /
0.27, fast 14.10 / 0.07 ns):

The eight R1c violators (same instance names; worst path from each startpoint to the R1c
endpoint), hold slack in ns:

| Startpoint -> endpoint | R1c fast | R1c-g slow | typ | fast |
|---|---|---|---|---|
| `u_core.sync1[11]` (_63139_) -> _63119_ | -0.139 | +0.993 | +0.454 | +0.160 |
| `u_core.sync1[6]` (_63134_) -> _63114_ | -0.131 | +1.030 | +0.477 | +0.175 |
| `u_core.sync1[9]` (_63137_) -> _63117_ | -0.096 | +1.090 | +0.509 | +0.193 |
| `h_data[0]` (_62478_) -> _63159_ | -0.076 | +1.321 | +0.631 | +0.277 |
| `h_eng[0]` (_62499_) -> _62690_ | -0.072 | +1.273 | +0.628 | +0.278 |
| `h_eng[0]` (_62499_) -> _62697_ | -0.063 | +1.297 | +0.643 | +0.288 |
| `u_core.e_oe_own[15]` (_62888_) -> _63093_ | -0.022 | +0.840 | +0.348 | +0.072 |
| `g_eng[1].cfg[4][9]` (_64031_) -> _62704_ | -0.003 | +1.475 | +0.741 | +0.327 |

Worst of them at fast, `sync1[11]`: launch clock 0.661 ns, capture 0.953 ns (0.292 ns
skew), data through the R1c hold buffer (0.239 ns) plus a post-GRT hold buffer `hold4118`
(0.231 ns).

R1c same-edge classes (all 16 / 1,536 endpoints positive at every corner):

| Corner | FF -> wd_l (rising) | wd_l -> row (falling) |
|---|---|---|
| slow | +0.580 | +1.098 |
| typ | +0.269 | +0.524 |
| fast | +0.099 (`h_data[11]` -> wd_l[11]; FF clock 0.683, wd_l GATE_N 0.782) | +0.236 (wd_l opens 17.340, row g_row[2] of engine 0 closes 17.535: 0.195 ns later) |

- Clock-gating checks (96): setup at least 24.5 / 27.7 / 29.6 ns, hold at least +1.248 /
  +0.680 / +0.366 ns (slow / typ / fast); worst hold: an enable flip-flop into engine 1 row 21.
- Latch setup: row D at least 11.03 ns, write-data latch D at least 15.05 ns (slow); every
  borrow 0.000.
- Overall worst setup: a row-latch D endpoint, +11.03 / +12.95 / +14.10 ns. Overall worst
  hold: slow and typ the FF -> wd_l class above (+0.580 / +0.269); fast `u_core.presc_q[2]`
  into the next prescaler stage, +0.068 ns (positive, beyond the 0.25 ns uncertainty).
- `check_setup` (unconstrained, unclocked, loops, generated clocks): no findings at any corner.
  Clock topology identical to R1c (96 gates; 96 x 16 gated sinks; 1,735 flip-flop/latch
  sinks; 1 delay buffer; 772 clock buffers).

Post-GRT impact versus R1c (final metrics): timing-repair buffers 2,392 vs 2,377; routed
wirelength 2,474,987 vs 2,498,112; DRT 40 vs 47 min; max-slew warnings slow / typ / fast
232 / 14 / 0 vs 229 / 24 / 2; max-cap 63 / 64 / 70 vs 76 / 79 / 80; max-fanout 61 vs 57 (all
corners); worst hold skew at fast -0.659 vs -0.847 ns. Global-route congestion unchanged
(the repair runs after GRT): Metal3 74.08 %, overflow 127.

Status: the independent routed STA confirms the flow at every gate listed by the review.
R1c-g remains an experiment; adoption into M5 is a separate decision (adoption plan, 5.2.1).

### 5.2.10 Decision: R1c-g selected as the physical implementation candidate

Approved at review (Dec 17, 2026): **R1c-g is the selected physical implementation
candidate.** R2 is the fallback. R1c is kept as the comparison baseline. M3 and M4 approved
evidence is unchanged. No further RTL or timing-constraint changes are authorized as part of
this acceptance.

**1. RTL architecture (R1c)**
- Branch `grt-r1c`, commit `b97dffd` (from `grt-r1b` `22953b4`, from `exp-m4-d55` `7b674ee`,
  the M4 RTL `193b8f8` with density 55). `c324446` holds only the r1b -> r1c renames.
- Instruction memory per engine: 32 rows x 16 `sg13cmos5l_dlhq_1` latches (1,536 in the
  chip), one `sg13cmos5l_lgcp_1` integrated clock gate per row (96), write data held by 16
  `sg13cmos5l_dllrq_1` latches transparent while clk is low (shared by the three engines).
  The row opens in the first half of the cycle after the write; reads are combinational on
  `pc`. Observable behavior identical to the M4 flip-flop memory (5.2.4, 5.2.6).
- Verification on these sources (5.2.6, 5.2.7): phase-accurate pe_imem proof, engine
  equivalence to `7b674ee` (N = 3 and 4), compatibility proof with the substitution,
  baseline regression 17 of 18 (the 18th is the compat script's latch limitation), formal
  and gate-level negative controls, mutation, pre-route OpenSTA.

**2. Flow configuration (R1c-g)**
- Branch `grt-r1c-g`, commit `3b7b715` = `b97dffd` + one line in `src/config.json`:
  `"RUN_POST_GRT_RESIZER_TIMING": 1`. Unchanged: RTL, SDC (from the TinyTapeout flow,
  clk 33.333 ns, uncertainty 0.25 ns), `PL_RESIZER_HOLD_SLACK_MARGIN` 0.1,
  `GRT_RESIZER_HOLD_SLACK_MARGIN` 0.05, `PL_TARGET_DENSITY_PCT` 55, tool versions
  (LibreLane 3.1.0rc1, tt-gds-action 715292c, tt-support-tools 86656d9, IHP-Open-PDK
  e73adb4).
- CI run 49976671319: gds success (job 154047690063, 2 h 08 min), precheck success, gl_test
  success; DRC, LVS, antenna pass.

**3. Independent routed STA and final corner margins** (OpenSTA `4cce1fa`, final netlist +
nom SPEF + run SDC, propagated clocks; reproduces the flow exactly), slack in ns:

| Check | slow | typ | fast |
|---|---|---|---|
| Overall setup (worst: a row-latch D) | +11.03 | +12.95 | +14.10 |
| Overall hold | +0.580 | +0.269 | **+0.068** (`u_core.presc_q[2]` -> next stage) |
| FF -> wd_l hold (16 endpoints) | +0.580 | +0.269 | +0.099 |
| wd_l -> row hold (1,536 endpoints) | +1.098 | +0.524 | +0.236 |
| Clock-gating setup (96) | +24.5 | +27.7 | +29.6 |
| Clock-gating hold (96) | +1.248 | +0.680 | +0.366 |
| Former R1c violators, worst of 8 | +0.840 | +0.348 | +0.072 (`e_oe_own[15]`) |
| Latch D setup / borrowing | >= 11.03 / 0 | >= 12.95 / 0 | >= 14.10 / 0 |

check_setup: no unconstrained, unclocked, loop or generated-clock findings. Clock topology:
96 gates, 96 gated nets x 16 row latches, 1,735 flip-flop / write-data latch sinks, 1 delay
buffer, 772 clock buffers (identical to R1c).

**4. Electrical warnings and hold margin**

| | d55 (M4 selected) | R1c | R1c-g |
|---|---|---|---|
| Max-slew warnings slow / typ / fast | 717 / 126 / 15 | 229 / 24 / 2 | 232 / 14 / 0 |
| Max-cap warnings slow / typ / fast | 259 / 259 / 262 | 76 / 79 / 80 | 63 / 64 / 70 |
| Max-fanout warnings (each corner) | 42 | 57 | 61 |
| Worst hold, fast | +0.001 | -0.139 | +0.068 |
| Worst hold skew, fast | -0.725 | -0.847 | -0.659 |
| Routed wirelength | 3,171,498 | 2,498,112 | 2,474,987 |
| GRT Metal3 / overflow | 89.73 % / 18,841 | 74.08 % / 127 | 74.08 % / 127 |
| Clock buffers | 534 | 772 | 772 |

The minimum hold margin of R1c-g, +68 ps at the fast corner after the 0.25 ns clock
uncertainty, is **positive but relatively narrow**. The warnings above are flow warnings,
not checker failures; their per-net severity remains open, as for M4. The post-GRT change
added 15 hold buffers; routed wirelength fell slightly and GRT congestion is unchanged.

**References**

| Item | Value |
|---|---|
| M4 RTL / d55 source | `193b8f8` / `7b674ee`; run 49138494915 |
| R1 (latch rows, plain-logic enable) | `79b2ecf`; run 49733316791 |
| R1b (clock gates, flip-flop write data) | `22953b4`; run 49792422377 (cancelled at 6 h) |
| R1c (write-data latch) | `b97dffd`; run 49952302990 (8 hold violations, fast) |
| **R1c-g (selected)** | **`3b7b715`; run 49976671319 (all jobs green)** |
| R2 (fallback, 24-word imem) | `015a3ee`; run 49325779602 |
| Evidence | `docs/evidence/m5/r1c/`, `r1c_sta/`, `r1c_run/`, `r1cg_run/` |


### 5.2.11 Adoption: R1c-g approved as the M5 physical implementation

Approved at review (Dec 17, 2026): R1c-g (`3b7b715`, CI run 49976671319) is the M5 physical
implementation. Gate A (WSL, exact source) QUALIFIED PASS: regression 17 of 18, formal 13 of
14, `compat_equiv` limited by the tool (`$dlatch`), compensating proof with pe_imem
substituted PASS. Gate B (routed SDF, three corners) PASS. Gate C (RTL review) complete,
six findings open. The +68 ps fast hold margin and the PDK exclusion-list risk are retained;
the PIN_EN + POL hazard is not fixed. M3 and M4 evidence unchanged; M4 stays on d55; R2 is
the fallback. Full report: `docs/m5_r1cg_adoption_report.md`.

### 5.2.12 R1c-g: per-net severity of the slew / cap / fanout warnings

Same method as M4 5b.3 (`verif/physical/drv_severity.py`, `verif/physical/drv_through.tcl`,
OpenSTA `4cce1fa` reproducing the run's worst slacks), run 49976671319. Counts equal the
flow's: slew 232 / 14 / 0, cap 63 / 64 / 70, fanout 61 (slow / typ / fast).

| | slow | typ | fast |
|---|---|---|---|
| Slew: nets, worst value / limit | 46, x1.91 | 5, x1.25 | 0 |
| Capacitance: nets, worst value / limit | 63, x1.73 | 64, x1.73 | 70, x1.74 |
| Fanout: nets, worst value / limit | 61, x2.38 (19 / 8) | same | same |
| Clock nets among them | 0 | 0 | 0 |
| Worst setup slack through them | +11.026 | +12.949 | +14.103 |
| Worst hold slack through them | +1.068 | +0.526 | +0.238 |

Mainly host data fan-out, debug read-out, reset fan-out and tool-made buffer nets. The
design's minimum hold (+0.068 ns, fast) is not on these nets. Checker warnings with positive
timing on every affected path; this quantifies residual risk 5 of the adoption report and
does not change it. Evidence: `evidence/m5/r1cg_run/drv_severity.txt`,
`evidence/m5/r1cg_run/drv_through_slack.txt`.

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
