#!/bin/bash
# W: tools/glb_collect.sh <branch> <gNN>  -> fetch the worker branch, extract model3d/site-glb/<gNN>/ and install it with glb_install.py
set -euo pipefail
cd "$(dirname "$0")/.."
BR=$1; G=$2; T=~/w/collect/$G; rm -rf $T; mkdir -p $T
git fetch -q origin "$BR"
git archive "origin/$BR" "model3d/site-glb/$G" | tar -x -C $T
ls -la $T/model3d/site-glb/$G | awk 'NR>1{print $5, $9}'
python3.13 tools/glb_install.py $T/model3d/site-glb/$G
