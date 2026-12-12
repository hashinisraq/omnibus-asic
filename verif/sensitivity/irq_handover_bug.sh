#!/bin/bash
# SPDX-FileCopyrightText: © 2026 Hashin Israq
# SPDX-License-Identifier: Apache-2.0
# Sensitivity check of the pin-11 handover test (M3): inject one handover bug into a copy of
# src/ and run the three pin-11 / IRQ full-chip tests (test_irq_via_spi, the mandatory
# handover test, the diagnostic handover test; RTL) on it. At least one must FAIL on every
# injected bug, all must PASS on the unmodified source. src/ itself is never modified.
#   bash verif/sensitivity/irq_handover_bug.sh
set -u
ROOT=$(cd "$(dirname "$0")/../.." && pwd); cd "$ROOT/test"
W=$(mktemp -d); trap 'rm -rf "$W"' EXIT
# name | sed expression on pe_core.v
BUGS=(
  "pad_ignores_polarity|s/wire       p11_routed = irq_out_q ^ irq_cfg_q\[5\];/wire       p11_routed = irq_out_q;/"
  "pad_never_routed|s/pe_or3_keep u_p11_or (.a(p11_r), .b(p11_e), .c(p11_c), .y(pin11));/assign pin11 = pin11_eng;/"
  "pad_ignores_engine_value|s/wire       p11_e = ~pin_en \& pin11_eng;/wire       p11_e = 1'b0;/"
  "pin_denied_not_locked|s/\.pin11_lock (pin_en)/.pin11_lock (1'b0)/"
  "w1c_has_no_effect|s/wire       irq_w1c   = glb_wr \&\& g_addr == G_IRQ;/wire       irq_w1c   = 1'b0;/"
  "consensus_term_wrong|s/wire       p11_c = p11_routed \& pin11_eng;/wire       p11_c = p11_routed | pin11_eng;/"
)
run() {   # src_dir
  make -s SRC_DIR="$1" SIM_BUILD="$W/b_$2" COCOTB_TEST_FILTER="test_irq_via_spi\|test_irq_pin11_handover_via_spi\|test_irq_pin11_diag_via_spi" \
    COCOTB_RESULTS_FILE="$W/r_$2.xml" > "$W/log_$2.txt" 2>&1
  if grep -q "TESTS=3 PASS=3 FAIL=0" "$W/log_$2.txt"; then echo PASS
  elif grep -qE "TESTS=3 PASS=[0-9] FAIL=[1-9]" "$W/log_$2.txt"; then echo FAIL; fi
}
rc=0
r=$(run "$ROOT/src" clean); echo "unmodified source: ${r:-ERROR}"; [ "$r" = PASS ] || rc=1
for b in "${BUGS[@]}"; do
  n=${b%%|*}; e=${b#*|}
  rm -rf "$W/src"; cp -r "$ROOT/src" "$W/src"; sed -i "$e" "$W/src/pe_core.v"
  if cmp -s "$ROOT/src/pe_core.v" "$W/src/pe_core.v"; then echo "$n: NOT APPLIED"; rc=1; continue; fi
  r=$(run "$W/src" "$n")
  why=$(grep -oE "test_irq\w+ +FAIL" "$W/log_$n.txt" | awk '{print $1}' | tr '\n' ' ')
  echo "$n: ${r:-ERROR} ($why)"; [ "$r" = FAIL ] || rc=1
done
echo "iverilog: $(iverilog -V 2>&1 | head -1); cocotb: $(python3 -c 'import cocotb; print(cocotb.__version__)')"
[ $rc = 0 ] && echo "RESULT: PASS (clean passes, every injected bug fails)" || echo "RESULT: FAIL"
exit $rc
