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
| R1 | `grt-r1` | `47f019b` | workflow + `src/pe_engine.v` (latch instruction memory) |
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

### 5.2 Global routing: OPEN (runs pending)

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
