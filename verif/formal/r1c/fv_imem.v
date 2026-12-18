// SPDX-FileCopyrightText: © 2026 Hashin Israq
// SPDX-License-Identifier: Apache-2.0
// EXPERIMENT R1c: phase-accurate proof harness for pe_imem (src/pe_engine.v), with
// clk2fflogic: every solver step is one clock phase; clk is a primary input that toggles
// every step; the inputs (driven by clk flip-flops in the chip) change only in the step in
// which clk rises. The properties are in fv_imem_inv.vh and fv_icg_inv.vh (included into
// pe_imem / pe_icg with -DFV_IMEM):
//   A1  read equivalence with the M4 flip-flop memory at the end of every low phase (the
//       value every clk flip-flop captures at the next rising edge), for every word written
//       since power-up (unwritten words: unknown in both).
//   A2  the read word does not change while clk is low (rows change only in the first half
//       of a cycle); raddr is free, so this covers every row.
//   A3  the read word changes only in the cycle after a write to that word.
//   I1, I1b (write-data latch contents), A4 (write data stable while clk is high, i.e.
//       whenever a row can be open), I2 (unlabeled, fv_imem_inv.vh line 34), J1, J2
//       induction invariants (rows equal the shadow memory;
//       the gate holds the enable of the preceding low phase while clk is high).
`default_nettype none
module fv_imem (
    input wire        clk,
    input wire        we,
    input wire [4:0]  waddr,
    input wire [15:0] wdata,
    input wire [4:0]  raddr
);
  wire [15:0] rdata;
  pe_imem dut (.clk(clk), .we(we), .waddr(waddr), .wdata(wdata), .raddr(raddr), .rdata(rdata));
  reg init = 1'b1, clk_p, we_p; reg [4:0] waddr_p, raddr_p; reg [15:0] wdata_p;
  always @($global_clock) begin
    init <= 1'b0; clk_p <= clk; we_p <= we; waddr_p <= waddr; wdata_p <= wdata; raddr_p <= raddr;
  end
  always @* if (!init) begin
    assume (clk != clk_p);
    if (!(clk && !clk_p)) assume (we == we_p && waddr == waddr_p && wdata == wdata_p && raddr == raddr_p);
  end
endmodule
