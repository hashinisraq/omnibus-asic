#!/bin/bash
# SPDX-FileCopyrightText: © 2026 Hashin Israq
# SPDX-License-Identifier: Apache-2.0
# Gate-level SDF simulation of the full-chip tests at the three sign-off corners, with the
# glitch monitor (M2 G4). Step 3c: per corner, a mandatory pin-11 handover pass (documented
# safe sequence, 0 glitches required) and a diagnostic pass (reported); every pulse of every
# pass is listed and classified against an RTL reference run (classify_pulses.py).
#   verif/gl_sdf/run_gl_sdf.sh <final.nl.v> <stapostpnr_dir> [out_dir]
# <stapostpnr_dir> is the '*-openroad-stapostpnr' folder of the GDS run (one subfolder per
# corner with the post-route SDF). Needs iverilog 12, cocotb, git (PDK models are fetched
# sparse from IHP-Open-PDK at the pinned commit). Corners run in parallel.
set -u
cd "$(dirname "$0")"
[ $# -ge 2 ] || { echo "usage: $0 <final.nl.v> <stapostpnr_dir> [out_dir]"; exit 2; }
NL=$(readlink -f "$1"); STA=$(readlink -f "$2"); OUT=$(readlink -f "${3:-out}")
PDK_COMMIT=e73adb4045731ddec21634146d536380057f6a26
CORNERS="nom_fast_1p32V_m40C nom_typ_1p20V_25C nom_slow_1p08V_125C"
[ -f "$NL" ] || { echo "netlist not found: $1"; exit 2; }
for c in $CORNERS; do
  ls "$STA/$c"/*.sdf > /dev/null 2>&1 || { echo "no SDF for corner $c under: $2"; exit 2; }
done
mkdir -p "$OUT"
# simulate a local copy of the netlist (an input on a Windows drive can become unreadable
# during a long run); its hash must equal the given netlist's hash
cp "$NL" "$OUT/netlist.v" || { echo "cannot copy netlist"; exit 2; }
[ "$(sha256sum < "$NL")" = "$(sha256sum < "$OUT/netlist.v")" ] || { echo "netlist copy differs"; exit 2; }
NL_IN=$NL; NL="$OUT/netlist.v"
P_ONLY=${PASSES_ONLY:-0}   # PASSES_ONLY=1: only the Step 3c handover passes (no self-test, no full suite)
PDK=pdk/IHP-Open-PDK
if [ ! -d $PDK ]; then
  mkdir -p pdk && git clone -q --filter=blob:none --sparse https://github.com/IHP-GmbH/IHP-Open-PDK $PDK
  git -C $PDK sparse-checkout set ihp-sg13cmos5l/libs.ref/sg13cmos5l_stdcell/verilog
fi
git -C $PDK checkout -q $PDK_COMMIT || { echo "PDK checkout failed"; exit 1; }
python3 prep.py models $PDK/ihp-sg13cmos5l/libs.ref/sg13cmos5l_stdcell/verilog "$OUT/models" | tee "$OUT/prep.txt"
{ echo "netlist  $(sha256sum < "$NL" | cut -d' ' -f1)  $NL_IN (simulated copy: $NL)"; echo "pdk      IHP-Open-PDK $PDK_COMMIT"
  echo "iverilog $(iverilog -V 2>&1 | head -1)"; echo "cocotb   $(python3 -c 'import cocotb; print(cocotb.__version__)')"; } > "$OUT/provenance.txt"
rm -f "$OUT/exit.txt"; [ $P_ONLY = 1 ] || rm -f "$OUT/glitch_report.txt"
[ $P_ONLY = 1 ] && echo "PASSES_ONLY=1: self-test and full suite skipped" >> "$OUT/provenance.txt"
# monitor sensitivity: a 1 ns pulse injected into the monitored outputs must be reported
# (the exit code is taken right after make: '[ ... ] || echo $?' would report the test)
if [ $P_ONLY != 1 ]; then
  make NOSDF=1 MON_SELFTEST=1 SDF_CORNER= SIM_BUILD=sim_build/selftest NETLIST="$NL" MODELS="$OUT/models" \
    COCOTB_RESULTS_FILE="$OUT/results_selftest.xml" GLITCH_OUT="$OUT/selftest.txt" \
    COCOTB_TEST_FILTER='test_host_readback\|test_zz' > "$OUT/sim_selftest.log" 2>&1
  echo "selftest exit $?" >> "$OUT/exit.txt"
fi
for c in $CORNERS; do
  sdf=$(ls "$STA/$c"/*.sdf)
  echo "sdf $c $(sha256sum "$sdf")" >> "$OUT/provenance.txt"
  python3 prep.py sdf "$sdf" "$OUT/$c.sdf" | sed "s/^/$c /" | tee -a "$OUT/prep.txt"
  [ $P_ONLY = 1 ] || ( make NETLIST="$NL" SDF="$OUT/$c.sdf" SDF_CORNER=$c MODELS="$OUT/models" \
      COCOTB_RESULTS_FILE="$OUT/results_$c.xml" GLITCH_OUT="$OUT/glitch_report.txt" \
      > "$OUT/sim_$c.log" 2>&1; echo "$c exit $?" >> "$OUT/exit.txt" ) &
done
wait
if [ $P_ONLY != 1 ]; then
  cat "$OUT/exit.txt"
  for c in $CORNERS; do
    echo "== $c"; grep -E "^\s+\*\* (test|TESTS)" "$OUT/sim_$c.log" | sed 's/^ *//'
  done
  cat "$OUT/selftest.txt" "$OUT/glitch_report.txt"
fi
# ---- Step 3c: IRQ pin-11 handover passes and pulse classification ----
# mandatory: the documented safe sequence (isa.md 9.5 note), 0 glitches required at every
# corner; diagnostic: sequences outside it (reported, not required). Each pass has an RTL
# reference run of the same tests (same timeline) for classify_pulses.py.
declare -A FILT=( [mandatory]='test_irq_pin11_handover_via_spi'
                  [diagnostic]='test_irq_via_spi\|test_irq_pin11_diag_via_spi' [full]='' )
PASSES="full mandatory diagnostic"; [ $P_ONLY = 1 ] && PASSES="mandatory diagnostic"
for p in $PASSES; do      # RTL references, one at a time (test/tb.v writes tb.fst)
  ( cd ../../test && rm -rf "$OUT/rtl_build_$p" && make -s FST= SIM_BUILD="$OUT/rtl_build_$p" \
      ${FILT[$p]:+COCOTB_TEST_FILTER="${FILT[$p]}"} COCOTB_RESULTS_FILE="$OUT/rtl_$p.xml" \
      > "$OUT/rtl_$p.log" 2>&1 && mv tb.fst "$OUT/rtl_$p.vcd" ); echo "rtl $p exit $?" >> "$OUT/exit.txt"
done
for p in mandatory diagnostic; do
  for c in $CORNERS; do
    ( make NETLIST="$NL" SDF="$OUT/$c.sdf" SDF_CORNER=$c MODELS="$OUT/models" SIM_BUILD=sim_build/${p}_$c \
        COCOTB_TEST_FILTER="${FILT[$p]}\|test_zz" COCOTB_RESULTS_FILE="$OUT/results_${p}_$c.xml" \
        GLITCH_OUT="$OUT/glitch_$p.txt" > "$OUT/sim_${p}_$c.log" 2>&1
      echo "$p $c exit $?" >> "$OUT/exit.txt" ) &
  done
  wait
done
rc=0
for p in $PASSES; do
  for c in $CORNERS; do
    log="$OUT/sim_${p}_$c.log"; [ $p = full ] && log="$OUT/sim_$c.log"
    echo "== $p $c"; grep -E "^\s+\*\* (test|TESTS)" "$log" | sed 's/^ *//'
    python3 classify_pulses.py "$log" "$OUT/rtl_$p.vcd" > "$OUT/pulses_${p}_$c.txt"; r=$?
    tail -1 "$OUT/pulses_${p}_$c.txt"
    [ $p = mandatory ] && [ $r != 0 ] && rc=1
  done
done
cat "$OUT/exit.txt"
grep -q "exit [^0]" "$OUT/exit.txt" && rc=1
[ $rc = 0 ] && echo "RESULT: PASS (all tests pass; mandatory handover: 0 glitches at every corner)" \
            || echo "RESULT: FAIL"
exit $rc
