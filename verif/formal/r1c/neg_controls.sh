#!/bin/bash
# EXPERIMENT R1c negative controls for the phase-accurate pe_imem proof: each mutant breaks
# the gating, the phase or the data path of pe_imem / pe_icg; the proof (BMC, depth D
# phases) must fail on every one. Prints KILLED / SURVIVED / INVALID per mutant.
set -u
cd "$(dirname "$0")"
HERE=$(pwd)
D=${1:-8}
SRC=../../../src/pe_engine.v
W=$(mktemp -d -p "$HERE" .tmp.XXXX); trap 'rm -rf "$W"' EXIT
# name|literal text|replacement (\n = newline)
MUT='h1_gate_latch_high|    if (!clk) en_l <= en;|    if (clk) en_l <= en;
h2_rows_open_low_phase|  assign gclk = clk & en_l;|  assign gclk = !clk & en_l;
h3_no_enable_latch|  assign gclk = clk & en_l;|  assign gclk = clk & en;
h4_row_takes_wdata_directly|        if (gclk) q <= wd_l;|        if (gclk) q <= wdata;
h5_row_open_when_gclk_low|        if (gclk) q <= wd_l;|        if (!gclk) q <= wd_l;
h6_data_latch_transparent_high|    if (!clk) wd_l <= wdata;|    if (clk) wd_l <= wdata;
h7_enable_ignores_we|.en(we && waddr == gw)|.en(waddr == gw)
h8_read_wrong_address|  assign rdata = row[raddr];|  assign rdata = row[waddr];
h9_data_latch_removed|    if (!clk) wd_l <= wdata;|    wd_l <= wdata;
h10_r1b_data_flop|  always @*\n    if (!clk) wd_l <= wdata;|  always @(posedge clk) wd_l <= wdata;'
fails=0
while IFS='|' read -r k a b; do
  python3 -I - "$SRC" "$W/pe_engine.v" "$a" "$b" <<'PY' || { echo "INVALID  $k (pattern not found)"; fails=$((fails+1)); continue; }
import sys
src, dst, a, b = sys.argv[1:]
a = a.replace('\\n', '\n'); b = b.replace('\\n', '\n')
s = open(src).read()
if a not in s: sys.exit(1)
open(dst, 'w').write(s.replace(a, b, 1))
PY
  ( mkdir -p $W/r1c; cp fv_imem.v ../*.vh $W/; cp fv_imem_inv.vh fv_icg_inv.vh $W/r1c/; cd $W && \
    yosys -q -p "read_verilog -formal -DFV_IMEM -I. pe_engine.v fv_imem.v; prep -top fv_imem; flatten; clk2fflogic; opt_clean; write_smt2 -wires m.smt2" >/dev/null 2>&1 || exit 9
    yosys-smtbmc -s z3 --presat -t $D m.smt2 > bmc.log 2>&1 ); r=$?
  if [ $r = 9 ]; then echo "INVALID  $k (does not compile)"; fails=$((fails+1)); continue; fi
  if [ $r != 0 ]; then echo "KILLED   $k ($(grep -m1 -oE 'Assert failed in [^ ]+: .*' $W/bmc.log))"
  else echo "SURVIVED $k"; fails=$((fails+1)); fi
done <<< "$MUT"
exit $fails
