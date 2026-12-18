/*
 * Copyright (c) 2026 Hashin Israq
 * SPDX-License-Identifier: Apache-2.0
 *
 * pe_core: N engines + pin mux + input synchronizers + shared flags +
 * parallel host bus (one transaction per cycle). Cycle-exact implementation
 * of model/sim.py class Chip (Chip.cycle). The SPI host front end wraps this.
 *
 * Host bus: h_valid with h_cmd/h_eng/h_addr/h_data for one cycle.
 *   Reads (RD_RXF=4, RD_STATUS=5, RD_DBG=9, RD_GLB=11): h_rdata is valid combinationally
 *   in the same cycle (pre-edge state); RD_RXF pops at the edge.
 *   Writes (WR_IMEM=1, WR_CFG=2, WR_TXF=3, CTRL=6, EXEC=7, STEP=8, WR_GLB=10) act at the
 *   edge. Commands 12..15 are invalid (BAD_CMD).
 * Global registers (WR_GLB / RD_GLB, h_addr[3:0]; docs/isa.md section 9):
 *   0 TS (read-only)   1 TS_DIV (write clears TS, spec 9.6)   2 FLAGS / W1S   3 FLAGS / W1C
 *   4 ERR (W1C)   5 PIN_CONFLICT (W1C)   6 IRQ (W1C)   7 IRQ_CFG   8 TX_LEVEL   9 RX_LEVEL
 *   10..15 reserved (BAD_CMD).
 * ERR: [2:0] TXF_OVF  [3] SPI_ABORT  [6:4] RXF_UDF  [7] BAD_CMD  [10:8] PUSH_DROP
 *      [11] CONFLICT_ANY (read-only, = |PIN_CONFLICT)  [14:12] PIN_DENIED.
 *   Sticky, write-one-to-clear; an event in the same cycle as the clear wins.
 * Pin ownership (docs/isa.md section 9.4): effective ownership = raw ownership (engine out_own
 *   / oe_own) AND the engine's ALLOW (cfg 11, pins 5..19; pins 0..4 never). Value and OE are
 *   resolved independently, highest effective owner wins. PIN_CONFLICT[k] (pin 5+k) latches
 *   2+ effective value owners (pins 5..19) or 2+ effective OE owners (pins 12..19); a present
 *   conflict wins over its W1C. CTRL[10:8] releases engine 0..2's pins. RD_DBG 7 / 8 return
 *   raw value ownership of pins 5..19 / raw OE ownership of pins 12..19.
 * Interrupts (docs/isa.md section 9.5): sticky irq[e] here, set by the engine's irq_set
 *   event (set wins over IRQ W1C), cleared by restart / W1C / reset. IRQ_CFG [2:0] MASK
 *   [3] ERR_EN [4] PIN_EN [5] POL. IRQ_OUT <= |(irq & MASK) | ERR_EN & ERR_ANY (pre-edge
 *   values); status bit 13. PIN_EN routes IRQ_OUT ^ POL to pin 11 (pad and engine input) and
 *   removes pin 11 from every engine's effective ownership (a drive of it is PIN_DENIED).
 */
`default_nettype none

module pe_core #(
    parameter N = 4
) (
    input  wire          clk,
    input  wire          rst_n,
    // pins
    input  wire [4:0]    pin_in_lo,   // engine pins 0..4   (ui[3..7])
    input  wire [7:0]    uio_in,      // engine pins 12..19
    output wire [6:0]    uo_pins,     // engine pins 5..11  (uo[0..6])
    output wire [7:0]    uio_out,
    output wire [7:0]    uio_oe,
    // host bus
    input  wire          h_valid,
    input  wire [3:0]    h_cmd,
    input  wire [3:0]    h_eng,
    input  wire [7:0]    h_addr,
    input  wire [15:0]   h_data,
    input  wire          h_abort,     // SPI frame aborted by CS (pulse from pe_host_spi)
    output reg  [15:0]   h_rdata,
    output wire [15:0]   h_status,    // same layout as RD_STATUS
    // lockstep observation
    output wire [128*N-1:0] dbg_flat,
    output wire [7:0]    flags,
    output wire [15:0]   err,         // stored ERR bits (bit 11 is computed, reads via RD_GLB)
    output wire [14:0]   pin_conflict,
    output wire [N+6:0]  irq_state,   // {IRQ_OUT, IRQ_CFG[5:0], irq[N-1:0]}
    output wire [31:0]   ts_state     // {TS_DIV, presc, TS} (spec 9.6), for lockstep
);

  localparam WR_IMEM = 4'd1, WR_CFG = 4'd2, WR_TXF = 4'd3, RD_RXF = 4'd4,
             RD_STATUS = 4'd5, CTRL = 4'd6, EXEC = 4'd7, STEP = 4'd8, RD_DBG = 4'd9,
             WR_GLB = 4'd10, RD_GLB = 4'd11;
  localparam G_TS = 4'd0, G_TS_DIV = 4'd1, G_FLAGS_SET = 4'd2, G_FLAGS_CLR = 4'd3, G_ERR = 4'd4,
             G_PIN_CONFLICT = 4'd5, G_IRQ = 4'd6, G_IRQ_CFG = 4'd7, G_TX_LEVEL = 4'd8,
             G_RX_LEVEL = 4'd9;
  localparam NE = (N < 3) ? N : 3;      // engines that report in ERR

  // ---------------- per-engine wiring ----------------
  wire [20*N-1:0] e_out_val, e_out_own, e_oe_val, e_oe_own;
  wire [N-1:0]    e_flag_we, e_flag_val, e_irq_set, e_txf_full, e_rxf_nempty;
  wire [N-1:0]    e_txf_rej, e_push_drop, e_restart, e_release, e_pin_denied;
  wire [15*N-1:0] e_allow;
  wire [3*N-1:0]  e_flag_idx;
  wire [16*N-1:0] e_rxf_rdata;

  reg  [N-1:0]    en;
  reg  [7:0]      flags_q;
  reg  [19:0]     sync1, sync2;

  wire            sel_valid = h_valid && (h_eng < N);

  genvar g;
  generate
    for (g = 0; g < N; g = g + 1) begin : g_eng
      wire sel = sel_valid && (h_eng == g);
      assign e_restart[g] = h_valid && h_cmd == CTRL && h_data[4+g];
      if (g < 3) begin : g_rel
        assign e_release[g] = h_valid && h_cmd == CTRL && h_data[8+g];
      end else begin : g_norel
        assign e_release[g] = 1'b0;
      end
      pe_engine u_eng (
        .clk        (clk),
        .rst_n      (rst_n),
        .en         (en[g]),
        .restart    (e_restart[g]),
        .pin_release(e_release[g]),
        .pin11_lock (pin_en),
        .cfg_we     (sel && h_cmd == WR_CFG),
        .cfg_addr   (h_addr[3:0]),
        .cfg_wdata  (h_data),
        .imem_we    (sel && h_cmd == WR_IMEM),
        .imem_addr  (h_addr[4:0]),
        .imem_wdata (h_data),
        .txf_push   (sel && h_cmd == WR_TXF),
        .txf_wdata  (h_data),
        .txf_full   (e_txf_full[g]),
        .txf_rej    (e_txf_rej[g]),
        .rxf_pop    (sel && h_cmd == RD_RXF),
        .rxf_rdata  (e_rxf_rdata[16*g +: 16]),
        .rxf_nempty (e_rxf_nempty[g]),
        .exec_valid (sel && h_cmd == EXEC),
        .exec_instr (h_data),
        .step       (sel && h_cmd == STEP),
        .pins_in    (sync2),
        .ts         (ts_q),
        .flags_in   (flags_q),
        .out_val    (e_out_val[20*g +: 20]),
        .out_own    (e_out_own[20*g +: 20]),
        .oe_val     (e_oe_val[20*g +: 20]),
        .oe_own     (e_oe_own[20*g +: 20]),
        .flag_we    (e_flag_we[g]),
        .flag_idx   (e_flag_idx[3*g +: 3]),
        .flag_val   (e_flag_val[g]),
        .irq_set    (e_irq_set[g]),
        .push_drop  (e_push_drop[g]),
        .allow      (e_allow[15*g +: 15]),
        .pin_denied (e_pin_denied[g]),
        .dbg        (dbg_flat[128*g +: 128])
      );
    end
  endgenerate

  // ---------------- pin resolution: highest engine that effectively owns the pin wins -----
  // effective ownership = raw ownership AND ALLOW (pins 5..19); value and OE independent
  wire [20*N-1:0] e_out_eff, e_oe_eff;
  // IRQ routing on pin 11: ALLOW bit 6 counts as 0 for every engine
  wire [15*N-1:0] allow_eff = e_allow & ~{N{8'b0, pin_en, 6'b0}};
  generate
    for (g = 0; g < N; g = g + 1) begin : g_eff
      assign e_out_eff[20*g +: 20] = e_out_own[20*g +: 20] & {allow_eff[15*g +: 15], 5'b0};
      assign e_oe_eff[20*g +: 20]  = e_oe_own[20*g +: 20]  & {allow_eff[15*g +: 15], 5'b0};
    end
  endgenerate

  reg [19:0] pin_val, pin_oe;
  reg [19:0] v_seen, v_dup, o_seen, o_dup;
  integer p, e;
  always @* begin
    pin_val = 20'h0;
    pin_oe  = 20'h0;
    v_seen = 20'h0; v_dup = 20'h0; o_seen = 20'h0; o_dup = 20'h0;
    for (p = 0; p < 20; p = p + 1)
      for (e = 0; e < N; e = e + 1) begin
        if (e_out_eff[20*e + p]) begin
          pin_val[p] = e_out_val[20*e + p];
          v_dup[p]   = v_dup[p] | v_seen[p];
          v_seen[p]  = 1'b1;
        end
        if (e_oe_eff[20*e + p]) begin
          pin_oe[p] = e_oe_val[20*e + p];
          o_dup[p]  = o_dup[p] | o_seen[p];
          o_seen[p] = 1'b1;
        end
      end
  end
  // conflict condition (pins 5..19 in bits 14:0): OE has no effect on output-only pins 5..11
  wire [14:0] conf_cond = v_dup[19:5] | {o_dup[19:12], 7'b0};

  // pin 11 with IRQ routing: IRQ_OUT ^ POL on the pad and on the engines' input view.
  // The non-routed input of this mux is the engines' pin-11 value resolved with the unmasked
  // ALLOW (equal to pin_val[11] whenever routing is off), so it does not depend on PIN_EN:
  // when routing turns off, the mux select changes while its data input is already stable,
  // and the pad cannot pulse at the handover (pin_val[11] itself is forced low by PIN_EN).
  reg        pin11_eng;
  integer    e11;
  always @* begin
    pin11_eng = 1'b0;
    for (e11 = 0; e11 < N; e11 = e11 + 1)
      if (e_out_own[20*e11 + 11] && e_allow[15*e11 + 6]) pin11_eng = e_out_val[20*e11 + 11];
  end
  // Hazard-free mux: the consensus term p11_c (routed AND engine value) holds the pad at 1
  // while the select changes with both inputs at 1 (both terms of a plain AND-OR mux can be
  // 0 for an instant there). The OR is a separate module kept through flattening
  // (pe_or3_keep), so logic optimization cannot remove the logically redundant term.
  // Function is unchanged: pin11 = pin_en ? (IRQ_OUT ^ POL) : pin11_eng.
  wire       p11_routed = irq_out_q ^ irq_cfg_q[5];
  wire       p11_r = pin_en & p11_routed;
  wire       p11_e = ~pin_en & pin11_eng;
  wire       p11_c = p11_routed & pin11_eng;
  wire       pin11;
  pe_or3_keep u_p11_or (.a(p11_r), .b(p11_e), .c(p11_c), .y(pin11));
  assign uo_pins = {pin11, pin_val[10:5]};
  assign uio_out = pin_val[19:12];
  assign uio_oe  = pin_oe[19:12];

  // ---------------- 2-flop input synchronizer ----------------
  wire [19:0] raw = {uio_in, pin11, pin_val[10:5], pin_in_lo};

  // ---------------- global register decode ----------------
  wire [3:0] g_addr  = h_addr[3:0];
  wire       glb_wr  = h_valid && h_cmd == WR_GLB;
  wire       glb_rd  = h_valid && h_cmd == RD_GLB;
  wire       host_fset = glb_wr && g_addr == G_FLAGS_SET;
  wire       host_fclr = glb_wr && g_addr == G_FLAGS_CLR;
  wire       err_w1c   = glb_wr && g_addr == G_ERR;
  wire       conf_w1c  = glb_wr && g_addr == G_PIN_CONFLICT;
  wire       irq_w1c   = glb_wr && g_addr == G_IRQ;
  wire       cfg_wr    = glb_wr && g_addr == G_IRQ_CFG;
  wire       div_wr    = glb_wr && g_addr == G_TS_DIV;

  // ---------------- timestamp (spec 9.6): TS advances every TS_DIV + 1 clocks ----------
  // A TS_DIV write clears TS and the prescaler and wins over a tick in the same cycle.
  // Engines (IN source 7) and RD_GLB 0 read the pre-edge TS.
  reg [15:0] ts_q;
  reg [7:0]  presc_q, ts_div_q;
  always @(posedge clk) begin
    if (!rst_n) begin
      ts_q <= 16'h0; presc_q <= 8'h0; ts_div_q <= 8'h0;
    end else if (div_wr) begin
      ts_q <= 16'h0; presc_q <= 8'h0; ts_div_q <= h_data[7:0];
    end else if (presc_q == ts_div_q) begin
      ts_q <= ts_q + 16'h1; presc_q <= 8'h0;
    end else begin
      presc_q <= presc_q + 8'h1;
    end
  end
  assign ts_state = {ts_div_q, presc_q, ts_q};

  // ---------------- flags: host write first, then engines in index order (higher wins) ----
  reg [7:0] flags_d;
  integer f;
  always @* begin
    flags_d = flags_q;
    if (host_fset) flags_d = flags_d | h_data[7:0];
    if (host_fclr) flags_d = flags_d & ~h_data[7:0];
    for (f = 0; f < N; f = f + 1)
      if (e_flag_we[f]) flags_d[e_flag_idx[3*f +: 3]] = e_flag_val[f];
  end
  assign flags = flags_q;

  // ---------------- ERR: sticky error register, write-one-to-clear (events win) ----------
  wire eng_cmd = h_cmd == WR_IMEM || h_cmd == WR_CFG || h_cmd == WR_TXF || h_cmd == RD_RXF ||
                 h_cmd == EXEC || h_cmd == STEP || h_cmd == RD_DBG;
  reg        bad_cmd;
  reg [15:0] err_set;
  reg [15:0] err_q;
  integer x;
  always @* begin
    bad_cmd = 1'b0;
    if (h_valid) begin
      if (h_cmd >= 4'd12)                                   bad_cmd = 1'b1;   // invalid command
      if (eng_cmd && !(h_eng < N))                          bad_cmd = 1'b1;   // no such engine
      if (h_cmd == WR_CFG && g_addr >= 4'd12)               bad_cmd = 1'b1;
      if (h_cmd == RD_DBG && g_addr >= 4'd9)                bad_cmd = 1'b1;
      if ((h_cmd == WR_GLB || h_cmd == RD_GLB) && g_addr >= 4'd10) bad_cmd = 1'b1;
      if (h_cmd == WR_GLB && (g_addr == G_TS || g_addr == G_TX_LEVEL || g_addr == G_RX_LEVEL))
                                                            bad_cmd = 1'b1;   // read-only
      for (x = 0; x < N; x = x + 1)                                           // EXEC/STEP only
        if ((h_cmd == EXEC || h_cmd == STEP) && h_eng == x[3:0] && en[x]) bad_cmd = 1'b1;
    end
    err_set = 16'h0;
    for (x = 0; x < NE; x = x + 1) begin
      err_set[0 + x] = e_txf_rej[x];                                          // TXF_OVF
      err_set[4 + x] = h_valid && h_cmd == RD_RXF && h_eng == x[3:0] && !e_rxf_nempty[x]; // RXF_UDF
      err_set[8 + x] = e_push_drop[x] && !e_restart[x];                       // PUSH_DROP
      err_set[12 + x] = e_pin_denied[x];                                      // PIN_DENIED
    end
    err_set[3] = h_abort;                                                     // SPI_ABORT
    err_set[7] = bad_cmd;                                                     // BAD_CMD
  end
  assign err = err_q;

  always @(posedge clk) begin
    if (!rst_n)       err_q <= 16'h0;
    else if (err_w1c) err_q <= (err_q & ~(h_data & 16'h77FF)) | err_set;
    else              err_q <= err_q | err_set;
  end

  // PIN_CONFLICT: sticky, W1C; a conflict present before the edge wins over the clear
  reg [14:0] conf_q;
  always @(posedge clk) begin
    if (!rst_n)        conf_q <= 15'h0;
    else if (conf_w1c) conf_q <= (conf_q & ~h_data[14:0]) | conf_cond;
    else               conf_q <= conf_q | conf_cond;
  end
  assign pin_conflict = conf_q;
  wire [15:0] err_rd = err_q | {4'h0, |conf_q, 11'h0};    // [11] CONFLICT_ANY

  // ---------------- interrupts (docs/isa.md section 9.5) ----------------
  reg  [N-1:0] irq_q;
  reg  [5:0]   irq_cfg_q;
  reg          irq_out_q;
  wire         pin_en  = irq_cfg_q[4];
  reg  [2:0]   irq_lo;                                  // irq of engines 0..2 (IRQ register)
  reg  [N-1:0] irq_d;                                  // next sticky IRQ bits
  integer      iq;                                     // combinational loop index only
  always @* begin
    irq_lo = 3'b000;
    for (iq = 0; iq < NE; iq = iq + 1) irq_lo[iq] = irq_q[iq];
    for (iq = 0; iq < N; iq = iq + 1)
      if (e_restart[iq])                                  // restart clears (and cancels the event)
        irq_d[iq] = 1'b0;
      else                                                // set wins over W1C
        irq_d[iq] = (irq_q[iq] & ~(irq_w1c && iq < 3 && h_data[iq])) | e_irq_set[iq];
  end
  always @(posedge clk) begin
    if (!rst_n) begin
      irq_q <= {N{1'b0}}; irq_cfg_q <= 6'h0; irq_out_q <= 1'b0;
    end else begin
      irq_q <= irq_d;
      if (cfg_wr) irq_cfg_q <= h_data[5:0];
      irq_out_q <= |(irq_lo & irq_cfg_q[2:0]) | (irq_cfg_q[3] & |err_rd[14:0]);
    end
  end
  assign irq_state = {irq_out_q, irq_cfg_q, irq_q};

  always @(posedge clk) begin
    if (!rst_n) begin
      sync1 <= 20'h0; sync2 <= 20'h0; flags_q <= 8'h0; en <= {N{1'b0}};
    end else begin
      sync1   <= raw;
      sync2   <= sync1;
      flags_q <= flags_d;
      if (h_valid && h_cmd == CTRL) en <= h_data[N-1:0];
    end
  end

  // ---------------- status (RD_STATUS layout) ----------------
  reg [15:0] status_w;
  always @* begin
    status_w = 16'h0;
    status_w[N-1:0]   = e_txf_full;
    status_w[4+N-1:4] = e_rxf_nempty;
    status_w[8+N-1:8] = irq_q;
    status_w[12]      = |err_rd[14:0];                  // ERR_ANY
    status_w[13]      = irq_out_q;                      // IRQ_OUT, before polarity
  end
  assign h_status = status_w;

  // ---------------- FIFO levels (engines 0..3, one nibble each) ----------------
  reg [15:0] tx_level, rx_level;
  integer l;
  always @* begin
    tx_level = 16'h0; rx_level = 16'h0;
    for (l = 0; l < N && l < 4; l = l + 1) begin
      tx_level[4*l +: 3] = dbg_flat[128*l + 101 +: 3];
      rx_level[4*l +: 3] = dbg_flat[128*l + 104 +: 3];
    end
  end

  // ---------------- host read data (pre-edge) ----------------
  reg [127:0] dsel;
  reg [19:0]  osel, oesel;
  integer s;
  always @* begin
    h_rdata = 16'h0;
    dsel    = 128'h0;
    osel    = 20'h0;
    oesel   = 20'h0;
    for (s = 0; s < N; s = s + 1)
      if (h_eng == s[3:0]) begin
        dsel  = dbg_flat[128*s +: 128];
        osel  = e_out_own[20*s +: 20];
        oesel = e_oe_own[20*s +: 20];
      end
    if (h_valid) begin
      case (h_cmd)
        RD_RXF: if (sel_valid) h_rdata = e_rxf_rdata[16*h_eng[1:0] +: 16];
        RD_STATUS: h_rdata = status_w;
        RD_DBG: if (sel_valid) begin
          case (g_addr)
            4'd0: h_rdata = {11'h0, dsel[4:0]};     // PC
            4'd1: h_rdata = dsel[20:5];             // X
            4'd2: h_rdata = dsel[36:21];            // Y
            4'd3: h_rdata = dsel[52:37];            // OSR
            4'd4: h_rdata = dsel[68:53];            // ISR
            4'd5: h_rdata = dsel[122:107];          // CRC (right-aligned value)
            4'd6: h_rdata = {8'h0, flags_q};        // FLAGS
            4'd7: h_rdata = {1'b0, osel[19:5]};     // raw value ownership, pins 5..19
            4'd8: h_rdata = {8'h0, oesel[19:12]};   // raw OE ownership, pins 12..19
            default: h_rdata = 16'h0;               // 9..15 bad
          endcase
        end
        RD_GLB: case (g_addr)
            G_FLAGS_SET, G_FLAGS_CLR: h_rdata = {8'h0, flags_q};
            G_ERR:      h_rdata = err_rd;
            G_PIN_CONFLICT: h_rdata = {1'b0, conf_q};
            G_IRQ:      h_rdata = {13'h0, irq_lo};
            G_IRQ_CFG:  h_rdata = {10'h0, irq_cfg_q};
            G_TS:       h_rdata = ts_q;
            G_TS_DIV:   h_rdata = {8'h0, ts_div_q};
            G_TX_LEVEL: h_rdata = tx_level;
            G_RX_LEVEL: h_rdata = rx_level;
            default:    h_rdata = 16'h0;            // 10..15 reserved
          endcase
        default: ;
      endcase
    end
  end

  wire _unused = &{1'b0, pin_oe[11:0], pin_val[4:0], pin_val[11], h_addr[7:4], glb_rd,
                   dsel[127:123], dsel[106:69], osel[4:0], oesel[11:0], v_seen, o_seen,
                   v_dup[4:0], o_dup[11:0]};

`ifdef FORMAL
`include "fv_core_props.vh"
`endif

endmodule

// 3-input OR kept as its own module through synthesis (keep_hierarchy): the pin-11 pad mux
// needs its consensus term, which logic optimization would otherwise remove as redundant.
(* keep_hierarchy *)
module pe_or3_keep (
    input  wire a, b, c,
    output wire y
);
  assign y = a | b | c;
endmodule
