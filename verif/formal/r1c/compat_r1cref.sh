#!/bin/bash
# EXPERIMENT R1c: the frozen-spec 6.1 compatibility proof (../compat/equiv_compat.sh) on the
# R1c sources with pe_imem replaced by the M4 flip-flop memory (ref_imem.v). The script's
# Yosys SAT steps cannot model latch rows ($dlatch); the substitution is sound because
# run_r1c_formal.sh proves pe_imem equal to that memory phase-accurately (2a in
# docs/m5_headroom.md 5.2.4) and equiv_engine_ref.sh proves the rest of the engine unchanged.
#   bash verif/formal/r1c/compat_r1cref.sh
set -u -o pipefail
HERE=$(cd "$(dirname "$0")" && pwd); ROOT=$(cd "$HERE/../../.." && pwd)
T=$(mktemp -d -p "$HERE" .tmp.XXXX); trap 'rm -rf "$T" "$ROOT/verif/formal/compat/equiv_compat_r1cref.sh"' EXIT
python3 -I - "$T" "$ROOT" "$HERE" <<'PY'
import sys
t, root, here = sys.argv[1:]
s = open(root + '/src/pe_engine.v').read()
a = s.index('// ----------------------------------------------------------------------------\n// EXPERIMENT R1c: instruction memory as 32 rows')
open(t + '/pe_engine.v', 'w').write(s[:a] + open(here + '/ref_imem.v').read())
ren = []
for e in range(3):
    for w in range(32):
        ren.append(f"rename u_core.g_eng[{e}].u_eng.u_imem.imem[{w}] u_core.g_eng[{e}].u_eng.imem[{w}]")
    ren.append(f"rename $\\u_core.g_eng[{e}].u_eng.u_imem.imem$rdreg[0]$q $\\u_core.g_eng[{e}].u_eng.imem$rdreg[0]$q")
open(t + '/ren.ys', 'w').write("\n".join(ren) + "\n")
PY
cp "$ROOT/src/pe_core.v" "$T/"
sed -e "s#^SRC=../../../src#SRC=$T#" \
    -e "s#prep -top compat_gate -flatten; memory; opt_clean; rename compat_gate gate;#prep -top compat_gate -flatten; memory; opt_clean; cd compat_gate; script $T/ren.ys; cd ..; rename compat_gate gate;#" \
    "$ROOT/verif/formal/compat/equiv_compat.sh" > "$ROOT/verif/formal/compat/equiv_compat_r1cref.sh"
grep -q "ren.ys" "$ROOT/verif/formal/compat/equiv_compat_r1cref.sh" || { echo "substitution not applied"; exit 3; }
cd "$ROOT/verif/formal/compat" && bash equiv_compat_r1cref.sh 4 2>&1 | grep -v "Latch inferred"
