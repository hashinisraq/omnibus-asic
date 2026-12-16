#!/bin/bash
# EXPERIMENT R1b negative controls for the phase-accurate pe_imem proof: each mutant breaks
# the gating, the phase or the data path of pe_imem / pe_icg; the proof (BMC, depth D
# phases) must fail on every one. Prints KILLED / SURVIVED per mutant.
set -u
cd "$(dirname "$0")"
D=${1:-8}
SRC=../../../src/pe_engine.v
W=$(mktemp -d); trap 'rm -rf "$W"' EXIT
declare -A M=(
  [h1_gate_latch_high]='s/    if (!clk) en_l <= en;/    if (clk) en_l <= en;/'
  [h2_rows_open_low_phase]='s/  assign gclk = clk \& en_l;/  assign gclk = !clk \& en_l;/'
  [h3_no_enable_latch]='s/  assign gclk = clk \& en_l;/  assign gclk = clk \& en;/'
  [h4_unregistered_data]='s/        if (gclk) q <= wd_q;/        if (gclk) q <= wdata;/'
  [h5_row_open_when_gclk_low]='s/        if (gclk) q <= wd_q;/        if (!gclk) q <= wd_q;/'
  [h6_data_reg_negedge]='s/  always @(posedge clk) wd_q <= wdata;/  always @(negedge clk) wd_q <= wdata;/'
  [h7_enable_ignores_we]='s/\.en(we \&\& waddr == gw)/.en(waddr == gw)/'
  [h8_read_wrong_address]='s/  assign rdata = row\[raddr\];/  assign rdata = row[waddr];/'
)
fails=0
for k in $(printf '%s\n' "${!M[@]}" | sort); do
  sed "${M[$k]}" $SRC > $W/pe_engine.v
  if cmp -s $SRC $W/pe_engine.v; then echo "INVALID  $k (pattern not found)"; fails=$((fails+1)); continue; fi
  ( mkdir -p $W/r1b; cp fv_imem.v ../*.vh $W/; cp fv_imem_inv.vh fv_icg_inv.vh $W/r1b/; cd $W && \
    yosys -q -p "read_verilog -formal -DFV_IMEM -I. pe_engine.v fv_imem.v; prep -top fv_imem; flatten; clk2fflogic; opt_clean; write_smt2 -wires m.smt2" >/dev/null 2>&1 || exit 9
    yosys-smtbmc -s z3 --presat -t $D m.smt2 > bmc.log 2>&1 ); r=$?
  if [ $r = 9 ]; then echo "INVALID  $k (does not compile)"; fails=$((fails+1)); continue; fi
  if [ $r != 0 ]; then echo "KILLED   $k ($(grep -m1 -oE 'Assert failed in [^ ]+: .*'  $W/bmc.log))"
  else echo "SURVIVED $k"; fails=$((fails+1)); fi
done
exit $fails
