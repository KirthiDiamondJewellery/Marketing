#!/bin/bash
cd "$(dirname "$0")"
(BLEND=out/v5.blend OUT=walk5 FPS=12 RES=1280 SPP=6 CLAMP_IND=4 GUIDING=1 python3 walk3.py frames 0 566 >> walk5/render.log 2>&1; echo RENDER_DONE >> walk5/render.log) &
(RADIUS=5 SIGMA=2.5 EXT=png WAIT=1 nice -n 15 python3 synth.py walk5 0 561 >> walk5/synth.log 2>&1; echo SYNTH_DONE >> walk5/synth.log) &
(cd model3d && nice -n 10 python3 bake3d.py --rooms all --samples 96 --scale 1.0 --force-older-than bake_start.stamp >> bake_full.out 2>&1; echo BAKE_EXIT $? >> bake_full.out) &
wait
