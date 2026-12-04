#!/bin/bash
cd "$(dirname "$0")"
BLEND=out/v5.blend RES=3072 SPP=20 python3 pano.py living dining kitchen family deck master walkin powder master_bath bed1 bath1 bed2 bath2 bed3 bath3 >> tour/pano.log 2>&1
echo PANOS_DONE >> tour/pano.log
BLEND=out/v5.blend OUT=walk5 FPS=12 RES=1280 SPP=6 CLAMP_IND=4 GUIDING=1 python3 walk3.py frames 0 849 > walk5/render.log 2>&1
echo RENDER_DONE >> walk5/render.log
