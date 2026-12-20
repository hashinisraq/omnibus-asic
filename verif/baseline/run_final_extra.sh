#!/bin/bash
# SPDX-FileCopyrightText: © 2026 Hashin Israq
# SPDX-License-Identifier: Apache-2.0
#
# Final validation, part 2: the slow suites on one exact commit, in a detached throwaway
# worktree (read-only on the branch). Complements run_final.sh.
#   bash verif/baseline/run_final_extra.sh <commit> [results dir] [jobs]
# 1. formal suite on its own, keeping every log (including compat_equiv.log)
# 2. code coverage (verif/coverage/run_coverage.sh)
# 3. mutation testing, full plan (verif/mutation/mutate.py), results_final.json
# Needs the tools of run_baseline.sh. Several hours (stage 3 is the long one).
set -u
SHA=${1:?commit}
R=${2:-$HOME/final_extra_results}
J=${3:-2}
CLONE=$(git rev-parse --show-toplevel) || exit 1
WT=$(mktemp -d -p "$HOME")/fx          # not under /tmp (YoWASP Yosys cannot open /tmp)
export MUT_WORK=$(dirname "$WT")/mut
rm -rf "$R"; mkdir -p "$R"
cd "$CLONE"
git fetch -q origin --tags --force
git worktree add -q --detach "$WT" "$SHA" || exit 1
cd "$WT"
S="$R/summary.txt"
{
  echo "final validation part 2  $(date -u +%FT%TZ)  host $(hostname)  kernel $(uname -r)  jobs $J"
  echo "HEAD $(git rev-parse HEAD)  tree $(git rev-parse HEAD^{tree})"
  git status --porcelain | sed 's/^/DIRTY /'
  echo "--- tools"
  yosys -V; z3 --version; iverilog -V 2>&1 | head -1; verilator --version; python3 --version
  python3 -c 'import cocotb; print("cocotb", cocotb.__version__)'
  sha256sum src/*.v
  echo "--- steps (exit code, seconds, command)"
} > "$S" 2>&1
run() {  # run <name> <cmd...>
  local n=$1; shift; local t=$(date +%s)
  "$@" > "$R/$n.txt" 2>&1; local rc=$?
  printf 'rc=%-3s %6ss  %-10s %s\n' "$rc" "$(( $(date +%s) - t ))" "$n" "$*" | tee -a "$S"
}
run formal    bash verif/formal/run_formal.sh
mkdir -p "$R/formal_logs"; cp verif/formal/build/*.log verif/formal/build/*.txt "$R/formal_logs/" 2>/dev/null
run coverage  bash verif/coverage/run_coverage.sh
mkdir -p "$R/coverage"; cp verif/coverage/build/coverage.info verif/coverage/build/*.log "$R/coverage/" 2>/dev/null
run mutation  python3 verif/mutation/mutate.py -j "$J" --results results_final.json
run mut_report python3 verif/mutation/mutate.py --report --results results_final.json
cp verif/mutation/results_final.json "$R/" 2>/dev/null
echo "--- post-run tree" >> "$S"; git status --porcelain >> "$S"
tar -czf "$R.tgz" -C "$(dirname "$R")" "$(basename "$R")"
cd "$CLONE"; git worktree remove --force "$WT"; rm -rf "$(dirname "$WT")"
tail -8 "$S"
