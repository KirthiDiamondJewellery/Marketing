#!/bin/bash
# W only, once, after the FINAL build: put the one shared v8.blend + the walkthrough WB plan where every render worker fetches them.
#   tools/publish_final_blend.sh [~/w/out/v8.blend] [~/w/wbprobe/wb_plan.json]
# -> blend/v8_final/v8.blend.part-0N (95 MB each, like blend/v5.*), v8.blend.sha256, wb_plan.json, build_log.json, FINAL_MANIFEST.json
#    on branch apartment-13c-helper-w. Every worker renders this exact file: v8_decor is not deterministic, so per-worker rebuilds would
#    show different decor in different video segments.
set -euo pipefail
cd "$(dirname "$0")/.."
BLEND=${1:-$HOME/w/out/v8.blend}; PLAN=${2:-$HOME/w/wbprobe/wb_plan.json}; D=blend/v8_final
rm -rf "$D"; mkdir -p "$D"
split -b 95m -d -a 2 "$BLEND" "$D/v8.blend.part-"
( cd "$D" && sha256sum "$BLEND" | awk '{print $1"  v8.blend"}' > v8.blend.sha256 )
cp "$PLAN" "$D/wb_plan.json"
cp "$HOME/w/out/integration/build_log.json" "$D/build_log.json"
[ -f tools/FINAL_MANIFEST.json ] && cp tools/FINAL_MANIFEST.json "$D/FINAL_MANIFEST.json"
git add "$D"
git commit -q -m "blend/v8_final: shared final v8.blend for the render workers ($(cut -c1-12 "$D/v8.blend.sha256")) + wb_plan.json

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01HzxrSDATabsePgWeVMKdgW"
for i in 1 2 3 4; do git push -q origin apartment-13c-helper-w && break; sleep $((2 ** i)); done
git rev-parse HEAD
