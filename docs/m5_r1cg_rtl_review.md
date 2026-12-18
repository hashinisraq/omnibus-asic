# M5 R1c-g RTL review: pe_imem and pe_icg

Scope: the R1c instruction memory of the selected M5 physical candidate R1c-g.
Source: `src/pe_engine.v` at `grt-r1c-g` `3b7b715` (RTL identical to `grt-r1c` `b97dffd`;
`3b7b715` changes only `src/config.json`). Instance in pe_engine: lines 215 to 220 and the
read at line 265; modules `pe_imem` (line 703) and `pe_icg` (line 745). This review changes
no source. Findings that need a source change are listed in section 8 for a separate,
reviewed change.

## 1. Interface and connection

```
pe_imem u_imem (.clk(clk), .we(imem_we), .waddr(imem_addr), .wdata(imem_wdata),
                .raddr(pc), .rdata(imem_rdata));
wire [15:0] instr = exec_valid ? exec_instr : imem_rdata;
```

- Write port: driven from pe_core per engine: `imem_we = sel && h_cmd == WR_IMEM`,
  `imem_addr = h_addr[4:0]`, `imem_wdata = h_data`. `sel` includes `h_valid`, a one-cycle
  host strobe registered in `pe_host_spi` and cleared by reset (`h_valid <= 0`), so no write
  can occur during or right after reset; `h_addr` / `h_data` are host flip-flops.
- Read port: `raddr = pc` (engine flip-flops), `rdata` combinational, as `imem[pc]` in M4.
- Capacity: 32 words x 16 bits per engine, unchanged.

## 2. Structure

| Element | RTL | Cell (flow) | Count in chip |
|---|---|---|---|
| Row latches | `g_row[w].q`, `if (gclk) q <= wd_l` | `sg13cmos5l_dlhq_1` (transparent while GATE high) | 1,536 |
| Row clock gates | `pe_icg`, enable `we && waddr == w` | `sg13cmos5l_lgcp_1` | 96 |
| Write-data latch | `wd_l`, `if (!clk) wd_l <= wdata` | `sg13cmos5l_dllrq_1` (transparent while GATE_N low), RESET_B tied high | 16 (identical across the three engines, merged by synthesis) |
| Read mux | `row[raddr]` | combinational logic | per engine |

The write-data latch replaces M4's direct write: the three engines receive the same
`h_data`, so one latch bank serves all of them.

## 3. Write, read, collision semantics (cycle t = the cycle in which the host write is presented)

| Phase | Event |
|---|---|
| t, high | host flip-flops present we / waddr / wdata |
| t, low | `wd_l` transparent: follows wdata; the row's gate latch transparent: follows `we && waddr == w` |
| edge t -> t+1 | `wd_l` closes holding wdata(t); the gate latch closes holding enable(t); GCLK of the written row rises |
| t+1, high | the written row is transparent and takes `wd_l` = wdata(t), which settled in the low phase of t |
| t+1, falling edge | GCLK falls, the row closes; `wd_l` reopens for cycle t+1's wdata |

Observable behavior, identical to the M4 flip-flop memory (`imem[addr] <= wdata` at the edge
ending t, combinational read):

| Case | Result |
|---|---|
| Read of the written word in cycle t (same cycle) | old value (the row is closed during t) |
| Read in cycle t+1 | new value (the row is transparent from the start of t+1; the value is captured by clk flip-flops at the edge ending t+1) |
| Consecutive writes (t, t+1), same word | the row pulses in t+1 with wdata(t) and in t+2 with wdata(t+1); last write wins, each visible from the next cycle |
| Consecutive writes, different words | each row pulses in its own next cycle; `wd_l` holds each cycle's data through the next high phase |
| Arbitrary read address every cycle (including the word being written) | as above for every word; reads of other words unaffected |
| Engine running while the host writes (collision) | same as M4: the executing engine sees the old word in t and the new word from t+1 |

Evidence: phase-accurate formal proof against the M4 memory (A1 to A4, I1, I1b, I2, J1, J2;
BMC 8 phases plus k-induction; `verif/formal/r1c`), engine equivalence to `7b674ee` with the
memory substituted (N = 3, 4), compatibility proof, gate-level phase simulation in five
input-timing modes with reads in t and t+1 and back-to-back writes, 10 formal and 7
gate-level negative controls (m5_headroom.md 5.2.6).

## 4. Phase relationship of the write-data latch and the rows

- `wd_l` is transparent only while clk is low; rows are transparent only while their GCLK is
  high, which is inside the clk-high phase. The two are never transparent together by
  design; the only overlaps are the edges, which are timed (section 6).
- Rising edge: `wd_l` closes while the row opens. The row input does not change at this
  edge if the flip-flop -> `wd_l` hold check passes (the new wdata must not enter `wd_l`
  before it closes). Formal A4: the row input is constant while clk is high.
- Falling edge: the row closes while `wd_l` reopens. The new wdata must reach the row input
  after the row has closed: the `wd_l` -> row hold check at the row's closing edge.
- No time borrowing: the row input settles in the low phase, about half a cycle before the
  row opens (R1b's failure mode, data arriving after the row opened, is absent; measured:
  every borrow amount 0.000).

## 5. Clock gate: cell identity, polarity, enable, model

- Cell `sg13cmos5l_lgcp_1` from IHP-Open-PDK `e73adb4`: LEF 7.2 x 3.78 µm, GDS present,
  liberty `clock_gating_integrated_cell : "latch_posedge"` at slow, typ and fast; CLK is the
  clock pin, GATE the enable (setup / hold to the rising CLK), GCLK = CLK AND latched GATE,
  the internal latch transparent while CLK is low. Verilog model: `not(CLK)` -> latch on
  GATE -> `and` with CLK, same function (evidence/m5/r1b/pdk_lgcp_check.txt).
- Polarity: GCLK is high only in the first half of the cycle following a cycle in which the
  enable was high at the rising edge. The enable may glitch during the high phase (the gate
  latch is closed) and during the low phase as long as it settles before the rising edge
  (clock-gating setup / hold checks, 96, all positive at every corner).
- RTL model: under `__librelane__` (flow lint and synthesis) the cell is instantiated; in RTL
  simulation and formal a behavioral model of the same function is used, with non-blocking
  latch updates so that zero-delay simulation has no race between GCLK and clk flip-flops.
  The cell itself is exercised by the gate-level simulations (standalone phase test and the
  full-chip gl_test / SDF runs).
- PDK note: the cell is on the PDK's LibreLane `synth_exclude` / `pnr_exclude` lists. In
  LibreLane 3.1.0rc1 these make it unavailable for automatic mapping and resizing only; the
  instantiated cells are kept (96 in every netlist). The PDK gives no reason for the
  exclusion.

## 6. Synthesis, STA and clock topology

- Synthesis (Yosys 0.71, flat): 1,719 flip-flops, 16 `dllrq_1`, 1,536 `dlhq_1`, 96 `lgcp_1`.
  clk drives only flip-flop CLK, `dllrq` GATE_N and clock-gate CLK pins; every row latch's
  GATE is a GCLK (16 per gate) and its D a `wd_l` Q; no inferred clocks, no logic in clock
  paths.
- Constraints: the TinyTapeout `base.sdc` unchanged (one clock `clk`, 33.333 ns, 0.25 ns
  uncertainty). GCLK is clk propagated through the library clock gate; no generated clocks
  are needed or defined. check_setup is clean pre- and post-route.
- CTS (R1c and R1c-g, identical): clock gates are sinks of the `clk` root, flip-flops and
  write-data latches of `clk_regs` (1,735 sinks); 96 gated subtrees of 16 row latches; 3,367
  sinks; 1 delay buffer; 772 clock buffers.
- Final routed margins of R1c-g (slack after 0.25 ns uncertainty; slow / typ / fast):
  FF -> wd_l hold +0.580 / +0.269 / +0.099; wd_l -> row hold +1.098 / +0.524 / +0.236;
  clock-gating hold >= +1.248 / +0.680 / +0.366; latch D setup >= 11.03 ns; overall hold
  minimum +0.068 ns at fast (a flip-flop pair outside the memory).

## 7. Reset and power-up

- No element of pe_imem or pe_icg has a reset, as in M4 (the M4 memory had none). Row and
  write-data latch contents, and the gate latches, are unknown at power-up.
- After power-up, the first low phase of clk loads each gate latch with its enable; during
  reset `h_valid` is 0, so every enable is 0 and no row opens after the first low phase. Any
  row opening before that first low phase only writes unknown data into a memory whose
  contents are already unknown.
- The host loads programs after reset, as before; the documented power-up imem residual of
  the compatibility statement is unchanged.

## 8. Findings

| # | Finding | Severity | Action |
|---|---|---|---|
| 1 | Source comments still say "EXPERIMENT R1c (... measurement only, not adopted)" (pe_engine.v lines 215, 691) | documentation | update in the adoption change |
| 2 | `ifdef FV_IMEM` formal hooks include `r1c/*.vh` from inside src; inactive in the flow and simulation | none functional | keep, or move with the adoption change |
| 3 | Lint `PINMISSING` (VDD, VSS) on the `lgcp_1` instance (2 warnings); power is connected by the PDN, LVS passes | warning | optionally connect under `USE_POWER_PINS` in the adoption change |
| 4 | RTL simulation and formal use the behavioral clock gate; the cell is covered by gate-level simulation only | by design | keep gate-level runs in the regression for this memory |
| 5 | Minimum hold margin +68 ps at fast (outside the memory); memory same-edge margins +99 ps and +236 ps at fast | narrow, positive | no change; re-check on any physical change |
| 6 | `lgcp_1` is on the PDK exclusion lists without a documented reason | risk | record; ask upstream if needed |

No functional defect was found.
