#!/bin/bash
# SPDX-FileCopyrightText: © 2026 Hashin Israq
# SPDX-License-Identifier: Apache-2.0
#
# Resume a mutation run from its results file, on one exact commit, in a detached
# throwaway worktree. Finished mutants are kept; only missing steps run (in practice
# the formal check of the survivors).
#   bash verif/baseline/run_mutation_resume.sh <commit> <results_final.json> [results dir] [jobs]
set -u
SHA=${1:?commit}
IN=$(readlink -f "${2:?results json}")
R=${3:-$HOME/final_mutation_results}
J=${4:-4}
CLONE=$(git rev-parse --show-toplevel) || exit 1
WT=$(mktemp -d -p "$HOME")/mr          # not under /tmp (YoWASP Yosys cannot open /tmp)
export MUT_WORK=$(dirname "$WT")/mut
rm -rf "$R"; mkdir -p "$R"
cd "$CLONE"
git fetch -q origin --tags --force
git worktree add -q --detach "$WT" "$SHA" || exit 1
cd "$WT"
S="$R/summary.txt"
{
  echo "mutation resume  $(date -u +%FT%TZ)  host $(hostname)  jobs $J"
  echo "HEAD $(git rev-parse HEAD)  tree $(git rev-parse HEAD^{tree})"
  echo "input $IN  sha256 $(sha256sum "$IN" | cut -c1-64)"
  sha256sum src/*.v verif/mutation/mutate.py
  echo "--- steps (exit code, seconds, command)"
} > "$S" 2>&1
cp "$IN" "$R/results_input.json"
cp "$IN" verif/mutation/results_final.json
t=$(date +%s)
python3 verif/mutation/mutate.py -j "$J" --results results_final.json > "$R/mutation.txt" 2>&1
printf 'rc=%-3s %6ss  mutation\n' "$?" "$(( $(date +%s) - t ))" | tee -a "$S"
python3 verif/mutation/mutate.py --report --results results_final.json > "$R/mut_report.txt" 2>&1
cp verif/mutation/results_final.json "$R/"
tar -czf "$R.tgz" -C "$(dirname "$R")" "$(basename "$R")"
cd "$CLONE"; git worktree remove --force "$WT"; rm -rf "$(dirname "$WT")"
tail -4 "$S"; tail -32 "$R/mut_report.txt"
