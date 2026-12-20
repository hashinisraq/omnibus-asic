#!/bin/bash
# SPDX-FileCopyrightText: © 2026 Hashin Israq
# SPDX-License-Identifier: Apache-2.0
#
# Final validation: full regression of one exact commit in a detached throwaway worktree.
# Read-only on the branch (never commits). Records tools, source hashes against the approved
# R1c-g candidate, every step's command, exit code and time.
#   bash verif/baseline/run_final.sh <commit> [results dir]
# Run from the repository clone. Needs the tools listed in run_baseline.sh, plus sigrok-cli.
set -u
SHA=${1:?commit}
R=${2:-$HOME/final_results}
CAND=1636d011d79571afdfd92e3f0f7010f0d2b789b9      # grt-r1c-g (pre-rewrite 3b7b715)
# equiv_engine_ref.sh defaults to REF 7b674ee, a pre-rewrite SHA (d55); after the history
# rewrite the same commit is a8802eb (docs/evidence/history_rewrite/commit-map.txt)
D55=a8802eb43221c676ce0688cbbb75ef7aa3e4d296
CLONE=$(git rev-parse --show-toplevel) || exit 1
WT=$(mktemp -d -p "$HOME")/fin          # not under /tmp (YoWASP Yosys cannot open /tmp)
rm -rf "$R"; mkdir -p "$R"
cd "$CLONE"
git fetch -q origin --tags --force
for c in $CAND $D55; do git cat-file -e "$c^{commit}" 2>/dev/null || git fetch -q origin || exit 1; done
git worktree add -q --detach "$WT" "$SHA" || exit 1
cd "$WT"
S="$R/summary.txt"
{
  echo "final validation  $(date -u +%FT%TZ)  host $(hostname)  kernel $(uname -r)"
  echo "HEAD $(git rev-parse HEAD)  tree $(git rev-parse HEAD^{tree})"
  git status --porcelain | sed 's/^/DIRTY /'
  echo "--- tools"
  yosys -V; z3 --version; iverilog -V 2>&1 | head -1; verilator --version; python3 --version
  python3 -c 'import cocotb; print("cocotb", cocotb.__version__)'; node --version
  sigrok-cli -V 2>/dev/null | head -1
  echo "--- source identity against grt-r1c-g $CAND"
  for t in src verif/formal/r1c verif/gl_r1c; do
    a=$(git rev-parse "HEAD:$t"); b=$(git rev-parse "$CAND:$t")
    echo "$( [ "$a" = "$b" ] && echo MATCH || echo DIFF ) $t tree $a"
  done
  sha256sum src/*.v src/config.json
  FT=$(git rev-parse "freeze-r1cg^{commit}" 2>/dev/null)
  echo "--- source identity against the freeze tag freeze-r1cg ${FT:-missing}"
  for t in src test info.yaml verif model programs; do
    a=$(git rev-parse "HEAD:$t"); b=$(git rev-parse "$FT:$t" 2>/dev/null)
    echo "$( [ "$a" = "$b" ] && echo MATCH || echo DIFF ) $t"
  done
  echo "--- steps (exit code, seconds, command)"
} > "$S" 2>&1
run() {  # run <name> <cmd...>
  local n=$1; shift; local t=$(date +%s)
  "$@" > "$R/$n.txt" 2>&1; local rc=$?
  printf 'rc=%-3s %5ss  %-16s %s\n' "$rc" "$(( $(date +%s) - t ))" "$n" "$*" | tee -a "$S"
}
run baseline       env OUT="$R/baseline_logs" RUN_SIGROK=1 bash verif/baseline/run_baseline.sh
run batch_c_model  bash -c "cd model && python3 test_batch_c.py"
run imem_proof     bash verif/formal/r1c/run_r1c_formal.sh 8
run neg_controls   bash verif/formal/r1c/neg_controls.sh 8
run equiv_ref      bash verif/formal/r1c/equiv_engine_ref.sh $D55
run compat_r1cref  bash verif/formal/r1c/compat_r1cref.sh
echo "--- post-run tree (sigrok rewrites only the path line of verif/sigrok/out/*.txt)" >> "$S"
git status --porcelain >> "$S"
git diff --stat -- verif/sigrok/out >> "$S"
tar -czf "$R.tgz" -C "$(dirname "$R")" "$(basename "$R")"
cd "$CLONE"; git worktree remove --force "$WT"; rmdir "$(dirname "$WT")"
tail -12 "$S"
