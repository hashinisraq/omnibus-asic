#!/bin/bash
# EXPERIMENT R1c: unbounded sequential equivalence (Yosys equiv_make / equiv_simple /
# equiv_induct -seq 4 / equiv_status -assert) of pe_core + pe_engine at REF (default 7b674ee,
# the M4 d55 source) against the current pe_core + pe_engine with pe_imem replaced by
# ref_imem.v (the M4 flip-flop memory), for N = 3 and N = 4. With the phase-accurate pe_imem
# proof (run_r1c_formal.sh), this covers the whole engine.
set -u
REF=${1:-7b674ee}
HERE=$(cd "$(dirname "$0")" && pwd); ROOT=$(cd "$HERE/../../.." && pwd)
W=$(mktemp -d -p "$HERE" .tmp.XXXX); trap 'rm -rf "$W"' EXIT
cd "$W"
git -C "$ROOT" show "$REF:src/pe_core.v" | sed 's/^module pe_core\b/module pe_core_ref/' > ref_core.v
git -C "$ROOT" show "$REF:src/pe_engine.v" | sed 's/^module pe_engine\b/module pe_engine_ref/' > ref_eng.v
sed -i 's/\bpe_engine\b/pe_engine_ref/' ref_core.v
cp "$ROOT/src/pe_core.v" "$ROOT/src/pe_engine.v" "$HERE/ref_imem.v" .
rc=0
for N in ${NS:-3 4}; do
  # the memory state of the substituted pe_imem gets the flattened names of the reference
  # memory (g_eng[e].u_eng.imem[w]), so equiv_make matches it
  : > ren_$N.ys
  for ((e = 0; e < N; e++)); do
    for w in $(seq 0 31); do echo "rename g_eng[$e].u_eng.u_imem.imem[$w] g_eng[$e].u_eng.imem[$w]" >> ren_$N.ys; done
    echo "rename \$\\g_eng[$e].u_eng.u_imem.imem\$rdreg[0]\$q \$\\g_eng[$e].u_eng.imem\$rdreg[0]\$q" >> ren_$N.ys
  done
  yosys -q -l eq_$N.log -p "read_verilog -DSYNTHESIS ref_core.v ref_eng.v; hierarchy -top pe_core_ref -chparam N $N; setattr -mod -unset keep_hierarchy *; \
    prep -top pe_core_ref -flatten; memory -nomap; memory_map; opt_clean; rename pe_core_ref gold; design -stash g; \
    read_verilog -DSYNTHESIS pe_core.v pe_engine.v; read_verilog -overwrite ref_imem.v; hierarchy -top pe_core -chparam N $N; \
    setattr -mod -unset keep_hierarchy *; prep -top pe_core -flatten; memory -nomap; memory_map; opt_clean; cd pe_core; script ren_$N.ys; cd ..; rename pe_core gate; design -stash n; \
    design -copy-from g -as gold gold; design -copy-from n -as gate gate; \
    equiv_make gold gate eq; hierarchy -top eq; equiv_simple -seq 4; equiv_induct -seq 4; \
    equiv_status -assert" > /dev/null 2>&1 && r=PASS || { r=FAIL; rc=1; }
  echo "$r  N=$N  $(grep -E 'Of those cells' eq_$N.log | tail -1 | sed 's/^ *//')"
  [ $r = FAIL ] && grep -A12 "unproven \$equiv cells in module eq" eq_$N.log | head -14
done
echo "reference $REF ($(git -C "$ROOT" rev-parse --short "$REF")) vs working tree with ref_imem.v, $(yosys -V)"
exit $rc
