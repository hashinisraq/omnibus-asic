#!/bin/bash
# EXPERIMENT R1b: phase-accurate proofs of pe_imem (fv_imem.v), BMC and k-induction, with
# clk2fflogic. SRC may point at a mutated copy of pe_engine.v (negative controls).
#   bash verif/formal/r1b/run_r1b_formal.sh [depth]
set -u
cd "$(dirname "$0")"
SRC=${SRC:-../../../src/pe_engine.v}
D=${1:-12}
OUT=${OUT:-build}; mkdir -p $OUT
yosys -q -l $OUT/imem.yosys.log -p "read_verilog -formal -DFV_IMEM -I.. $SRC fv_imem.v; prep -top fv_imem; flatten; \
  clk2fflogic; opt_clean; write_smt2 -wires $OUT/imem.smt2" || { echo "yosys FAILED"; exit 2; }
yosys-smtbmc -s z3 --presat -t $D $OUT/imem.smt2 > $OUT/imem.bmc.log 2>&1; b=$?
yosys-smtbmc -s z3 --presat -i -t $D $OUT/imem.smt2 > $OUT/imem.ind.log 2>&1; i=$?
r=PASS; [ $b = 0 ] && [ $i = 0 ] || r=FAIL
echo "$r  imem (BMC $D phases: $([ $b = 0 ] && echo pass || echo fail); k-induction $D: $([ $i = 0 ] && echo pass || echo fail))  src=$SRC"
[ $b != 0 ] && grep -m3 -E "Assert failed|failed" $OUT/imem.bmc.log
[ $r = PASS ]
