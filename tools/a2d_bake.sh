#!/bin/bash
# W, walk-in option A2d (orchestrator 07:50): tools/a2d_bake.sh <sha256>
#   fetch apartment-13c-a2d, reassemble blend/a2d/ parts (zstd if .zst) -> ~/w/a2d/v8_a2d.blend, verify sha256,
#   bake master_bedroom + master_bathroom with the v8 group settings into ~/w/a2d/site (own prep cache model3d/cache_a2d)
set -euo pipefail
cd "$(dirname "$0")/.."
SHA=$1; D=~/w/a2d; mkdir -p $D
git fetch -q origin apartment-13c-a2d
rm -rf $D/parts; mkdir -p $D/parts
git archive origin/apartment-13c-a2d blend/a2d | tar -x -C $D/parts
P=$(ls $D/parts/blend/a2d/ | grep -E 'part' | sort); echo "parts: $P"
cat $(for f in $P; do echo $D/parts/blend/a2d/$f; done) > $D/v8_a2d.assembled
if head -c4 $D/v8_a2d.assembled | od -An -tx1 | grep -q "28 b5 2f fd"; then
  python3.13 -c "import zstandard,sys;zstandard.ZstdDecompressor().copy_stream(open(sys.argv[1],'rb'),open(sys.argv[2],'wb'))" $D/v8_a2d.assembled $D/v8_a2d.blend
else mv $D/v8_a2d.assembled $D/v8_a2d.blend; fi
rm -f $D/v8_a2d.assembled
GOT=$(sha256sum $D/v8_a2d.blend | cut -d' ' -f1); echo "sha256 $GOT"
[ "$GOT" = "$SHA" ] || { echo "SHA MISMATCH (expected $SHA)"; exit 2; }
rm -rf $D/parts
BLEND=$D/v8_a2d.blend GLB_CACHE=cache_a2d python3.13 tools/export_glb_v8.py --rooms master_bedroom,master_bathroom --samples 96 --scale 1.0 --force \
  --site $D/site --work $D/work --skip-extras > $D/bake.log 2>&1
grep -E "ROOM TOTAL|exported room_" $D/bake.log | cut -c1-200
