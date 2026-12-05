#!/bin/bash
# W: rebake viewer GLBs from a new shared blend (generalised from a2d_bake.sh).
#   tools/glb_rebake.sh <sha256> <branch> <dir-in-branch> <rooms|all> [tag]
#   e.g. tools/glb_rebake.sh 4cc2... apartment-13c-a2d blend/a2d master_bedroom,master_bathroom a2d
# 1 fetch <branch>, cat <dir>/*part* in order (zstd auto-detected) -> ~/w/<tag>/scene.blend, verify sha256 (hard stop)
# 2 bake3d via export_glb_v8 (96 spp, scale 1.0, v8 grade) with its own prep cache model3d/cache_<tag> -> ~/w/<tag>/site
# 3 tools/glb_install.py ~/w/<tag>/site : furn atlas > 2048 shrunk, header check, copy + manifest merge into model3d/site (no commit)
set -euo pipefail
cd "$(dirname "$0")/.."
SHA=$1; BR=$2; DIR=$3; ROOMS=$4; TAG=${5:-rebake}; D=~/w/$TAG; mkdir -p $D
if [ -f $D/scene.blend ] && [ "$(sha256sum $D/scene.blend | cut -d' ' -f1)" = "$SHA" ]; then echo "blend already verified"; else
  git fetch -q origin "$BR"
  rm -rf $D/parts; mkdir -p $D/parts; git archive "origin/$BR" "$DIR" | tar -x -C $D/parts
  P=$(ls $D/parts/$DIR | grep part | sort); echo "parts:" $P
  cat $(for f in $P; do echo $D/parts/$DIR/$f; done) > $D/assembled
  if head -c4 $D/assembled | od -An -tx1 | grep -q "28 b5 2f fd"; then
    python3.13 -c "import zstandard,sys;zstandard.ZstdDecompressor().copy_stream(open(sys.argv[1],'rb'),open(sys.argv[2],'wb'))" $D/assembled $D/scene.blend
  else mv $D/assembled $D/scene.blend; fi
  rm -rf $D/assembled $D/parts
  GOT=$(sha256sum $D/scene.blend | cut -d' ' -f1); echo "sha256 $GOT"
  [ "$GOT" = "$SHA" ] || { echo "SHA MISMATCH (expected $SHA)"; exit 2; }
fi
echo "rooms: $ROOMS (bake3d resolves all)"
BLEND=$D/scene.blend GLB_CACHE=cache_$TAG python3.13 tools/export_glb_v8.py --rooms "$ROOMS" --samples 96 --scale 1.0 --force \
  --site $D/site --work $D/work --skip-extras > $D/bake.log 2>&1
grep -E "exported room_" $D/bake.log | cut -c1-200
python3.13 tools/glb_install.py $D/site
