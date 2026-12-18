#!/bin/bash
# EXPERIMENT R1c: phase-sensitive gate-level simulation of pe_imem (tb_gl.v).
#   1. synthesize pe_imem alone as in the flow (__librelane__: sg13cmos5l_lgcp_1 cells;
#      latches mapped by the PDK latch map; flip-flops by dfflibmap)
#   2. PDK cell models with the timing checks removed and delayed_* nets tied (gl_sdf/prep.py;
#      Icarus 12 leaves them undriven otherwise)
#   3. five input-timing modes (tb_gl.v), then negative controls, each must fail in at least
#      one mode: four broken clock-gate models (N1-N4); row latches fed by wdata directly (N5);
#      write-data latch transparent while clk is high (N6, dlhrq instead of dllrq); gated
#      clock 1 ns late, i.e. the row closes after the write-data latch reopens (N7, the hold
#      race at the falling edge lost). Positive control P1: write-data latch output 1 ns late
#      (the same race won) must pass.
# Needs PDK_ROOT with ihp-sg13cmos5l (libs.ref lib, verilog) and libs.tech/librelane latch_map.v.
set -u
HERE=$(cd "$(dirname "$0")" && pwd); ROOT=$(cd "$HERE/../.." && pwd)
P=${PDK_ROOT:?}/ihp-sg13cmos5l
LIB=$P/libs.ref/sg13cmos5l_stdcell/lib/sg13cmos5l_stdcell_typ_1p20V_25C.lib
LM=$P/libs.tech/librelane/sg13cmos5l_stdcell/latch_map.v
OUT=${OUT:-$HERE/build}; mkdir -p $OUT; cd $OUT
CYC=${CYCLES:-20000}
cp $LIB lib.lib; cp $LM latch_map.v; cp $ROOT/src/pe_engine.v .
yosys -q -l synth.log -p "read_liberty -lib lib.lib; read_verilog -D__librelane__ -DSYNTHESIS pe_engine.v; synth -top pe_imem -flatten; \
  read_verilog -lib -overwrite latch_map.v; techmap -map latch_map.v; \
  dfflibmap -liberty lib.lib -dont_use *lgcp* -dont_use *slgcp* -dont_use *dfrbp_2 -dont_use *sdfbbp_1; \
  abc -liberty lib.lib -dont_use *lgcp* -dont_use *slgcp*; opt_clean; rename pe_imem pe_imem_gl; tee -o synth.stat stat; write_verilog -noattr imem_gl.v" > /dev/null 2>&1 || { echo "synthesis FAILED"; exit 2; }
echo "netlist: $(grep -c 'sg13cmos5l_lgcp_1 ' imem_gl.v) lgcp_1, $(grep -c 'sg13cmos5l_dlhq_1 ' imem_gl.v) dlhq_1, $(grep -c 'sg13cmos5l_dllrq_1 ' imem_gl.v) dllrq_1, $(grep -c 'sg13cmos5l_dfrbpq_1 ' imem_gl.v) dfrbpq_1"
python3 -I -c "import sys,importlib.util as u; s=u.spec_from_file_location('p','$ROOT/verif/gl_sdf/prep.py'); m=u.module_from_spec(s); s.loader.exec_module(m); m.models('$P/libs.ref/sg13cmos5l_stdcell/verilog','models')"
python3 -I - <<'PY'
m=open('models/sg13cmos5l_stdcell.v').read()
a=m.index('module sg13cmos5l_lgcp_1'); b=m.index('endmodule',a)+len('endmodule')
neg={'N1_no_latch':'assign GCLK = CLK & GATE;',
     'N2_latch_high':'reg l; always @(CLK or GATE) if (CLK) l <= GATE; assign GCLK = CLK & l;',
     'N3_low_phase':'reg l; always @(CLK or GATE) if (!CLK) l <= GATE; assign GCLK = !CLK & l;',
     'N4_r1_timing':'reg q; always @(posedge CLK) q <= GATE; assign GCLK = !CLK & q;',
     'N7_gclk_late':'reg l; always @(CLK or GATE) if (!CLK) l <= GATE; assign #1 GCLK = CLK & l;'}
for k,v in neg.items():
    open(f'cells_{k}.v','w').write(m[:a]+'module sg13cmos5l_lgcp_1 (output GCLK, input CLK, input GATE);\n  '+v+'\nendmodule'+m[b:])
a = m.index('module sg13cmos5l_dllrq_1'); b = m.index('endmodule', a) + len('endmodule')
open('cells_P1_data_late.v', 'w').write(m[:a] + 'module sg13cmos5l_dllrq_1 (output Q, input D, input GATE_N, input RESET_B);\n  reg l; always @(D or GATE_N) if (!GATE_N) l <= D; assign #1 Q = l;\nendmodule' + m[b:])
PY
sed 's/\.D(wd_l\[/.D(wdata[/' imem_gl.v > imem_gl_N5.v
python3 -I - <<'PY'
import re
s = open('imem_gl.v').read()
n = s.count('sg13cmos5l_dllrq_1 ')
s = re.sub(r'sg13cmos5l_dllrq_1 (\S+) \((.*?)\);', lambda m: 'sg13cmos5l_dlhrq_1 ' + m.group(1) + ' (' + m.group(2).replace('.GATE_N(', '.GATE(') + ');', s, flags=re.S)
open('imem_gl_N6.v', 'w').write(s)
print(f"N6: {n} write-data latches swapped to sg13cmos5l_dlhrq_1")
PY
run () {   # name mode netlist cells
  iverilog -g2005 -gspecify -o sim_$1_$2 -Ptb.MODE=$2 -Ptb.CYCLES=$CYC $HERE/tb_gl.v $3 $4 models/sg13cmos5l_udp.v > /dev/null 2>&1 || { echo "compile FAILED $1"; return 1; }
  vvp -n sim_$1_$2 > sim_$1_$2.log 2>&1; grep -q "RESULT PASS" sim_$1_$2.log
}
fails=0
for mode in 0 1 2 3 4; do
  if run r1c $mode imem_gl.v models/sg13cmos5l_stdcell.v; then r=PASS; else r=FAIL; fails=$((fails+1)); fi
  echo "$r  R1c mode $mode: $(grep '^MODE' sim_r1c_$mode.log | cut -d: -f2-)"
done
for k in N1_no_latch N2_latch_high N3_low_phase N4_r1_timing N5_unregistered_data N6_data_latch_high N7_gclk_late; do
  caught=""
  for mode in 0 1 2 3 4; do
    case $k in
      N5_unregistered_data) run $k $mode imem_gl_N5.v models/sg13cmos5l_stdcell.v ;;
      N6_data_latch_high)   run $k $mode imem_gl_N6.v models/sg13cmos5l_stdcell.v ;;
      *)                    run $k $mode imem_gl.v cells_$k.v ;;
    esac \
      || caught="$caught $mode:$(grep -m1 -oE '^C[1-4]' sim_${k}_$mode.log)"
  done
  if [ -n "$caught" ]; then echo "KILLED    $k (failing modes and first check:$caught)"; else echo "SURVIVED  $k"; fails=$((fails+1)); fi
done
ok=1
for mode in 0 1 2 3 4; do run P1 $mode imem_gl.v cells_P1_data_late.v || ok=0; done
if [ $ok = 1 ]; then echo "PASS      P1_data_late (positive control, all modes)"; else echo "FAIL      P1_data_late"; fails=$((fails+1)); fi
exit $fails
