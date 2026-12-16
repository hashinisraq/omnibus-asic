// EXPERIMENT R1b: phase-sensitive gate-level simulation of the synthesized pe_imem
// (sg13cmos5l_lgcp_1 + sg13cmos5l_dlhq_1 + dfrbpq, PDK Verilog models) against the M4
// flip-flop memory. MODE sets when the inputs change inside each cycle:
//   0: 1 ns after the rising edge      1: 10 ns after (late high phase)
//   2: 20 ns after (low phase)         3: 32.3 ns after (1 ns before the next edge)
//   4: glitches: random values on we/waddr/raddr/wdata in both phases, final values
//      1 ns before the edge
// Checks: (C1) every sample 0.5 ns before a rising edge: rdata == reference for every
// word written since start. (C4) words never written read X (no reset, as before). (C2) rdata never changes while clk is
// low unless raddr changed at that instant. (C3) rdata never changes, with raddr unchanged,
// unless the word was written in the previous cycle.
`timescale 1ns/1ps
module tb;
  parameter MODE = 0, CYCLES = 20000, SEED = 1;
  localparam real T = 33.333;
  reg clk = 0, we = 0; reg [4:0] waddr = 0, raddr = 0; reg [15:0] wdata = 0;
  wire [15:0] rdata;
  pe_imem_gl dut (.clk(clk), .we(we), .waddr(waddr), .wdata(wdata), .raddr(raddr), .rdata(rdata));
  reg [15:0] ref_mem [0:31]; reg [31:0] wr = 0;
  reg we_d = 0; reg [4:0] wa_d = 0, wa_last = 0;
  integer nt1 = 0, nsame = 0;
  integer errs = 0, seed = SEED, cyc = 0, nwr = 0, nrdhit = 0, ncoll = 0, n;
  real t_raddr = -1.0;
  always #(T/2) clk = !clk;
  always @(posedge clk) begin
    if (we) begin ref_mem[waddr] <= wdata; wr[waddr] <= 1'b1; end
    we_d <= we; wa_d <= waddr;
  end
  always @(raddr) t_raddr = $realtime;
  // checker runs 1 ps after each rdata change, so that the same-instant clk flip-flop
  // updates (we_d, wa_d, t_raddr) have settled
  real tchg; reg ck;
  always @(rdata) if ($realtime > 2*T) begin
    tchg = $realtime; ck = clk;
    #0.001;
    if (tchg != t_raddr) begin
      if (!ck) begin errs = errs + 1; if (errs < 10) $display("C2 FAIL t=%0.3f rdata changed in low phase", tchg); end
      if (!(we_d && wa_d == raddr)) begin errs = errs + 1; if (errs < 10) $display("C3 FAIL t=%0.3f row %0d changed without a write", tchg, raddr); end
    end
  end
  task drive_final; begin
    we = ($random(seed) % 4) == 0;
    waddr = $random(seed);
    if (($random(seed) & 7) == 0) waddr = wa_last;      // back-to-back writes to one word
    wdata = $random(seed);
    case ($random(seed) & 3)
      0: raddr = waddr;                                 // the word being written (cycle t)
      1: raddr = wa_last;                               // the word written last cycle (t+1)
      default: raddr = $random(seed);
    endcase
    wa_last = waddr;
    if (we) nwr = nwr + 1; if (we && raddr == waddr) ncoll = ncoll + 1;
  end endtask
  task glitch; begin we = $random(seed); waddr = $random(seed); wdata = $random(seed); raddr = $random(seed); end endtask
  initial begin
    @(posedge clk);
    while (cyc < CYCLES) begin
      case (MODE)
        0: begin #1.0 drive_final; end
        1: begin #10.0 drive_final; end
        2: begin #20.0 drive_final; end
        3: begin #32.333 drive_final; end
        4: begin for (n = 0; n < 6; n = n + 1) begin #4.5 glitch; end #4.333 drive_final; end
      endcase
      @(posedge clk); cyc = cyc + 1;
    end
    $display("MODE %0d: %0d cycles, %0d writes, %0d reads of the word being written (cycle t), %0d reads of the word written the cycle before (t+1), %0d back-to-back writes to one word, %0d checked reads, errors %0d",
             MODE, cyc, nwr, ncoll, nt1, nsame, nrdhit, errs);
    if (errs == 0) $display("RESULT PASS"); else $display("RESULT FAIL");
    $finish;
  end
  // C1: sample 0.5 ns before every rising edge
  always @(posedge clk) begin
    #(T - 0.5);
    if (we_d && wa_d == raddr) nt1 = nt1 + 1;          // read in t+1 of the word written in t
    if (we && we_d && waddr == wa_d) nsame = nsame + 1; // back-to-back writes to one word
    if (wr[raddr]) begin
      nrdhit = nrdhit + 1;
      if (rdata !== ref_mem[raddr]) begin errs = errs + 1; if (errs < 10) $display("C1 FAIL t=%0.3f word %0d rdata %h ref %h", $realtime, raddr, rdata, ref_mem[raddr]); end
    end else if (rdata !== 16'hxxxx) begin               // C4: never written: unknown, as before
      errs = errs + 1; if (errs < 10) $display("C4 FAIL t=%0.3f unwritten word %0d reads %h", $realtime, raddr, rdata);
    end
  end
endmodule
