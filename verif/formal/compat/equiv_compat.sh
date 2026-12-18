#!/bin/bash
# SPDX-FileCopyrightText: © 2026 Hashin Israq
# SPDX-License-Identifier: Apache-2.0
# Compatibility (frozen spec 6.1), unbounded: current core == Step 1 core under the 6.1 input
# constraints, by Yosys sequential equivalence. blacklist.txt keeps the three internal
# status words (status, u_core.h_status, u_core.status_w) and the raw read data (rdata,
# u_core.h_rdata, which carries status for RD_STATUS) out of the net matching: their bit 12
# (ERR_ANY, which in Step 3a includes CONFLICT_ANY) is outside the 6.1 contract. The compared
# outputs st = status[11:0] and rd (masked read data) are still matched and proven. Step 3c:
# the engine-internal n_irq (u_core.g_eng[e].u_eng.n_irq) is also kept out: in Step 1 it is
# the next sticky IRQ value, in Step 3c the one-cycle IRQ event (the sticky bit moved to the
# core), so the same name has a different meaning. status[11:8] (the sticky bits) stays compared. (equiv_make by net name, equiv_simple and
# equiv_induct over SEQ steps, equiv_status -assert). Exit code 0 = every matched net proven.
#   verif/formal/compat/equiv_compat.sh [SEQ]
set -u
cd "$(dirname "$0")"
SEQ=${1:-4}
OUT=${OUT:-build}; mkdir -p $OUT
SRC=../../../src
t0=$SECONDS
yosys -q -p "read_verilog -DSYNTHESIS pe_core_s1.v pe_engine_s1.v equiv_compat.v; hierarchy -top compat_gold; \
  prep -top compat_gold -flatten; memory; opt_clean; rename compat_gold gold; write_rtlil $OUT/gold.il" || exit 3
# Step 3b: the engines' timestamp input is tied to 0 on the gate side (a copy of pe_core.v in
# which only the line `.ts (ts_q),` changes). IN source 7 is the one instruction that reads it;
# the 6.1 constraints exclude IN source 7 from every host-written word, but instruction memory
# is not reset, so a power-up word could hold it. What this proof shows: with the timestamp
# value removed, the current core equals Step 1 under 6.1. The timestamp's only path into
# engine state is a completing IN source 7 (F_IN_TS, ts_fanout_check.py); see m4_report.md.
sed 's/^        \.ts         (ts_q),$/        .ts         (16'"'"'h0),/' $SRC/pe_core.v > $OUT/pe_core_ts0.v
[ "$(diff $SRC/pe_core.v $OUT/pe_core_ts0.v | grep -c '^[<>]')" = 2 ] || { echo "ts tie-off not applied exactly once"; exit 3; }
yosys -q -p "read_verilog -DSYNTHESIS $OUT/pe_core_ts0.v $SRC/pe_engine.v equiv_compat.v; hierarchy -top compat_gate; setattr -mod -unset keep_hierarchy *; \
  prep -top compat_gate -flatten; memory; opt_clean; rename compat_gate gate; write_rtlil $OUT/gate.il" || exit 3
yosys -q -l $OUT/equiv.log -p "read_rtlil $OUT/gold.il; read_rtlil $OUT/gate.il; equiv_make -blacklist blacklist.txt gold gate eq; \
  hierarchy -top eq; tee -q -o $OUT/outputs.txt select -list o:*; \
  tee -q -o $OUT/outputs_equiv.txt select -list t:\$equiv %x:+[Y] o:* %i; \
  equiv_simple -seq $SEQ; equiv_induct -seq $SEQ; tee -o $OUT/status.txt equiv_status; equiv_status -assert"
rc=$?
grep -E "Found|unproven|proven" $OUT/status.txt | head -5
miss=$(comm -23 <(sed 's/_gold$//' $OUT/outputs.txt | sed 's/.*\///' | sort -u) <(sed 's/.*\///' $OUT/outputs_equiv.txt | sed 's/_gold$//' | sort -u))
echo "outputs: $(wc -l < $OUT/outputs.txt) listed, compared through \$equiv: $(wc -l < $OUT/outputs_equiv.txt)${miss:+, NOT compared: $miss}"
[ -z "$miss" ] || rc=1
[ $rc = 0 ] && echo "PASS  compat equivalence (unbounded, equiv_induct -seq $SEQ, $((SECONDS-t0)) s)" \
            || echo "FAIL  compat equivalence ($((SECONDS-t0)) s, see $OUT/status.txt)"
exit $rc
