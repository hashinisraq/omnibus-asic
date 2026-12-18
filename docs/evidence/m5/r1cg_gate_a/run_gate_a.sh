#!/bin/bash
# Gate A (M5 R1c-g): WSL regression, formal, R1c proofs, mutation on exact source 3b7b715.
# Read-only on the candidate: runs in a detached throwaway worktree, never commits.
#   bash run_gate_a.sh [clone]   (clone default ~/tt-protocol-emulator)
set -u
SHA=3b7b715
CLONE=${1:-$HOME/tt-protocol-emulator}
WT=$HOME/r1cg_gate_a
R=$HOME/r1cg_gate_a_results
DEST=/mnt/d/Git/jane_street_asic_competition/wed
rm -rf "$R"; mkdir -p "$R"
cd "$CLONE" || exit 1
git fetch origin || exit 1
git worktree remove --force "$WT" 2>/dev/null; rm -rf "$WT"
git worktree add --detach "$WT" $SHA || exit 1
cd "$WT"
S="$R/summary.txt"
{
  echo "gate A  $(date -u +%FT%TZ)  host $(hostname)  kernel $(uname -r)"
  echo "HEAD $(git rev-parse HEAD)  tree $(git rev-parse HEAD^{tree})"
  git status --porcelain | sed 's/^/DIRTY /'
  echo "--- tools"
  yosys -V; yosys-smtbmc -h 2>&1 | head -1; z3 --version
  iverilog -V 2>&1 | head -1; verilator --version; python3 --version
  python3 -c 'import cocotb; print("cocotb", cocotb.__version__)'
  echo "--- source sha256"
  sha256sum src/*.v src/*.json src/*.sdc 2>/dev/null
  echo "--- steps (exit code, seconds, command)"
} > "$S" 2>&1
run() {  # run <name> <cmd...>
  local n=$1; shift; local t=$(date +%s)
  "$@" > "$R/$n.txt" 2>&1; local rc=$?
  printf 'rc=%-3s %5ss  %-14s %s\n' "$rc" "$(( $(date +%s) - t ))" "$n" "$*" | tee -a "$S"
}
run regression env OUT=/tmp/r1cg_baseline bash verif/baseline/run_baseline.sh
run imem_proof bash verif/formal/r1c/run_r1c_formal.sh 8
run neg_controls bash verif/formal/r1c/neg_controls.sh 8
run equiv_ref bash verif/formal/r1c/equiv_engine_ref.sh
run compat_r1cref bash verif/formal/r1c/compat_r1cref.sh
run mutation python3 verif/mutation/mutate.py --changed 727f313 --results "$R/mutation.json" -j 4
echo "--- post-run tree (must be clean apart from ignored build dirs)" >> "$S"
git status --porcelain >> "$S"
cp -r /tmp/r1cg_baseline "$R/baseline_logs" 2>/dev/null
cd "$CLONE"; git worktree remove --force "$WT"
tar -C "$HOME" -czf "$DEST/r1cg_gate_a.tgz" "$(basename "$R")" && ls -la "$DEST/r1cg_gate_a.tgz"
cat "$S" | tail -8
