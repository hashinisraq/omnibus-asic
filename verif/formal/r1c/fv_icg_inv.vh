// EXPERIMENT R1b, formal only (FV_IMEM): induction invariant inside pe_icg (behavioral
// model). One solver step per clock phase; fv_imem.v makes clk toggle every step.
// While clk is high the gate holds the enable of the preceding low phase; while clk is
// low it is transparent.
  reg fv_init = 1'b1, fv_en_p;
  always @($global_clock) begin fv_init <= 1'b0; fv_en_p <= en; end
  always @* if (!fv_init) begin
    if (clk) J1: assert (en_l == fv_en_p);
    else     J2: assert (en_l == en);
  end
