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

More tiles stays the contingency. Its cost and configuration implications (tile count in
`info.yaml`, shuttle pricing, die aspect and therefore horizontal-track count) are to be
documented from the current Tiny Tapeout rules before it is considered.

Decision requested: approve runs R0 to R3 as isolated measurements (experiment branches with
a place + global-route workflow; RTL variants for R1 to R3 on scratch branches only).
