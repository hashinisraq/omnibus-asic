// EXPERIMENT R1b, formal only (FV_IMEM): induction invariants inside pe_imem, against a
// shadow flip-flop memory. Each solver step is one clock phase (clk2fflogic); fv_imem.v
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
  always @* if (!fv_init && fv_e) I1: assert (wd_q == fv_wd_d);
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
