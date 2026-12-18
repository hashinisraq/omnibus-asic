// EXPERIMENT R1c, formal only (FV_IMEM): induction invariants inside pe_imem, against a
// shadow flip-flop memory (R1c: write data through a latch transparent while clk is low). Each solver step is one clock phase (clk2fflogic); fv_imem.v
// drives clk and holds the inputs between rising edges.
  reg [15:0] fv_ref [0:31];
  reg [31:0] fv_wr = 32'h0;
  reg        fv_we_d = 1'b0;
  reg [4:0]  fv_wa_d;
  reg [15:0] fv_wd_d;
  reg        fv_e = 1'b0;          // a rising edge has happened
  always @(posedge clk) begin
    if (we) begin fv_ref[waddr] <= wdata; fv_wr[waddr] <= 1'b1; end
    fv_e <= 1'b1; fv_we_d <= we; fv_wa_d <= waddr; fv_wd_d <= wdata;
  end
  reg fv_init = 1'b1;
  always @($global_clock) fv_init <= 1'b0;
  // write-data latch: while clk is high it holds the wdata of the cycle that just ended (I1);
  // while clk is low it is transparent (I1b); it does not change while clk is high (A4:
  // stable at the row input for the whole time a row can be open)
  reg [15:0] fv_wdl_p;
  always @($global_clock) fv_wdl_p <= wd_l;
  always @* if (!fv_init && fv_e) begin
    if (clk) I1: assert (wd_l == fv_wd_d);
    else     I1b: assert (wd_l == wdata);
    if (clk) A4: assert (wd_l == fv_wdl_p);
  end
  reg [15:0] fv_rdata_p; reg [4:0] fv_raddr_p; reg fv_clk_p;
  always @($global_clock) begin fv_rdata_p <= rdata; fv_raddr_p <= raddr; fv_clk_p <= clk; end
  always @* if (!fv_init) begin
    if (!clk && fv_wr[raddr]) A1: assert (rdata == fv_ref[raddr]);
    if (!clk) A2: assert (rdata == fv_rdata_p);
    if (raddr == fv_raddr_p && !(clk && !fv_clk_p && fv_we_d && fv_wa_d == raddr)) A3: assert (rdata == fv_rdata_p);
  end
  generate for (gw = 0; gw < 32; gw = gw + 1) begin : g_fv
    always @* if (!fv_init && fv_wr[gw]) assert (row[gw] == fv_ref[gw]);
  end endgenerate
