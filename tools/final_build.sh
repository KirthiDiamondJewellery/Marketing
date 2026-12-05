#!/bin/bash
# W at the freeze (00:30 UTC): the ONE final build every render / GLB worker uses.
#   tools/final_build.sh            -> prints "BLEND PUBLISHED <sha256>" at the end (send it to the orchestrator)
# 1 FINAL_MANIFEST.json from apartment-13c  2 stop overview renders  3 integrate --pins  4 per-room WB probe (no full renders)
# 5 walkthrough wb_plan.json (room WB / EV, 1 s blends)  6 publish blend/v8_final (5 x 95 MB parts + sha256 + plan) on apartment-13c-helper-w
set -euo pipefail
cd "$(dirname "$0")/.."
T0=$(date +%s); say(){ echo "[final $(( $(date +%s) - T0 ))s] $*"; }
git fetch -q origin apartment-13c
git show origin/apartment-13c:tools/FINAL_MANIFEST.json > tools/FINAL_MANIFEST.json
say "FINAL_MANIFEST.json: $(python3 -c "import json;d=json.load(open('tools/FINAL_MANIFEST.json'));d=d.get('modules',d);print(len(d),'modules')")"
for p in $(ps -eo pid,args | awk '$2=="python3.13" && $3=="tools/integration_render.py"{print $1}'); do kill "$p" || true; done
[ -d ~/w/out/integration ] && { rm -rf ~/w/out/archive/integration_prefinal; mv ~/w/out/integration ~/w/out/archive/integration_prefinal; }
python3.13 tools/integrate.py --pins tools/FINAL_MANIFEST.json > ~/w/logs/final_build.log 2>&1
grep -q "\[integrate\] done" ~/w/logs/final_build.log || { say "BUILD FAILED"; tail -30 ~/w/logs/final_build.log; exit 1; }
RAISED=$(grep -c "\[integrate\] =====.*raised in" ~/w/logs/final_build.log || true)
say "build done ($RAISED modules raised): $(grep '\[integrate\] done' ~/w/logs/final_build.log)"
if [ -n "${SKIP_PROBE:-}" ] && [ -f ~/w/wbprobe/wb_plan.json ]; then say "SKIP_PROBE: reusing ~/w/wbprobe/wb_plan.json"; else
rm -rf ~/w/wbprobe; mkdir -p ~/w/wbprobe
python3.13 tools/integration_render.py --blend ~/w/out/v8.blend --out ~/w/wbprobe --probe-only > ~/w/logs/final_probe.log 2>&1
say "WB probe: $(grep -c '^\[probe\]' ~/w/logs/final_probe.log) rooms"
OUT=~/w/wbprobe python3.13 tools/walk_v8.py wbplan ~/w/wbprobe/views.json > ~/w/logs/final_wbplan.log 2>&1
say "wb_plan: $(tail -1 ~/w/logs/final_wbplan.log)"; fi
cp ~/w/wbprobe/views.json audit/final_wb_views.json; cp ~/w/out/integration/build_log.json audit/integration_build_log.json
git add tools/FINAL_MANIFEST.json audit/final_wb_views.json audit/integration_build_log.json
git commit -q -m "final build from FINAL_MANIFEST.json: build log + per-room WB probe

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01HzxrSDATabsePgWeVMKdgW" || true
tools/publish_final_blend.sh ~/w/out/v8.blend ~/w/wbprobe/wb_plan.json
SHA=$(cut -d' ' -f1 blend/v8_final/v8.blend.sha256)
say "BLEND PUBLISHED $SHA"
