#!/bin/bash
# SPDX-FileCopyrightText: © 2026 Hashin Israq
# SPDX-License-Identifier: Apache-2.0
# Unbounded sequential equivalence of the current pe_core (with pe_engine) against pe_core at a
# git reference, by Yosys (equiv_make by net name, equiv_simple + equiv_induct -seq 4,
# equiv_status -assert), for N = 3 and N = 4. Used to show that an RTL restructuring changes
# no behavior (keep_hierarchy is cleared so the current core flattens). Extra arguments are net names kept out of the name matching (internal nets
# that exist on one side only, e.g. a loop index that the old code turned into a flop).
#   bash verif/formal/rtl_equiv_ref.sh <git-ref> [blacklisted-net ...]
set -u
REF=$1; shift
ROOT=$(cd "$(dirname "$0")/../.." && pwd)
W=$(mktemp -d -p "$PWD" .rtleq.XXXX); trap 'rm -rf "$W"' EXIT
cd "$W"
git -C "$ROOT" show "$REF:src/pe_core.v" | sed 's/^module pe_core\b/module pe_core_ref/' > ref_core.v
git -C "$ROOT" show "$REF:src/pe_engine.v" | sed 's/^module pe_engine\b/module pe_engine_ref/' > ref_eng.v
sed -i 's/\bpe_engine\b/pe_engine_ref/' ref_core.v
cp "$ROOT/src/pe_core.v" "$ROOT/src/pe_engine.v" .
: > bl.txt; for n in "$@"; do echo "$n" >> bl.txt; done
rc=0
for N in 3 4; do
  yosys -q -l eq_$N.log -p "read_verilog -DSYNTHESIS ref_core.v ref_eng.v; hierarchy -top pe_core_ref -chparam N $N; \
    prep -top pe_core_ref -flatten; memory; opt_clean; rename pe_core_ref gold; design -stash g; \
    read_verilog -DSYNTHESIS pe_core.v pe_engine.v; hierarchy -top pe_core -chparam N $N; setattr -mod -unset keep_hierarchy *; \
    prep -top pe_core -flatten; memory; opt_clean; rename pe_core gate; design -stash n; \
    design -copy-from g -as gold gold; design -copy-from n -as gate gate; \
    equiv_make -blacklist bl.txt gold gate eq; hierarchy -top eq; equiv_simple -seq 4; equiv_induct -seq 4; \
    equiv_status -assert" > /dev/null 2>&1 && r=PASS || { r=FAIL; rc=1; }
  echo "$r  N=$N  $(grep -E 'Of those cells' eq_$N.log | tail -1 | sed 's/^ *//')"
done
echo "reference $REF ($(git -C "$ROOT" rev-parse --short "$REF")), blacklist: ${*:-none}, $(yosys -V)"
exit $rc
