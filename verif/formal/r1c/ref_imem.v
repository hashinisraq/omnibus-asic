// EXPERIMENT R1b, equivalence only: pe_imem replaced by the M4 flip-flop memory (the code of
// src/pe_engine.v at 7b674ee, lines 215-217 and the imem[pc] read), to show that R1b changes
// nothing in pe_engine except the memory itself (equiv_engine_ref.sh).
module pe_imem (
    input  wire        clk,
    input  wire        we,
    input  wire [4:0]  waddr,
    input  wire [15:0] wdata,
    input  wire [4:0]  raddr,
    output wire [15:0] rdata
);
  reg [15:0] imem [0:31];
  always @(posedge clk)
    if (we) imem[waddr] <= wdata;
  assign rdata = imem[raddr];
endmodule
