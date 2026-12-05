#!/bin/bash
# W: tools/glb_merge_commit.sh <commit> <branch> [<commit> <branch> ...]  -> merge each worker delivery, one commit + push
set -euo pipefail
cd "$(dirname "$0")/.."
MSG=""
while [ $# -ge 2 ]; do
  C=$1; B=$2; shift 2
  git fetch -q origin "+refs/heads/$B:refs/remotes/origin/$B"
  OUT=$(python3.13 tools/glb_merge_room.py "$C"); echo "$OUT"
  echo "$OUT" | grep -q "accepted blend sha in meta: \['" || { echo "REJECTED $C (no accepted blend sha)"; git checkout -q -- model3d/site; continue; }
  echo "$OUT" | grep -q "header check: OK" || { echo "HEADER FAIL $C"; git checkout -q -- model3d/site; exit 1; }
  MSG="$MSG $(echo "$OUT" | grep -oE '^\[merge\] [a-z0-9_]+:' | grep -v header | sed 's/\[merge\] //;s/://' | tr '\n' ' ')($B ${C:0:7})"
done
git add model3d/site
git diff --cached --quiet && { echo "nothing new"; exit 0; }
git commit -qm "model3d/site: CW rebake (blend bcbc4e72) -$MSG

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01HzxrSDATabsePgWeVMKdgW"
for i in 1 2 3 4; do git push -q origin apartment-13c-helper-w && break; sleep $((2 ** i)); done
git log --oneline -1
