#!/bin/bash
# frames walk5/out/o_#####.png (12 fps) -> out/v5/Walkthrough-v5.mp4 (24 fps, motion-interpolated) + Seedance clips
set -e
S=/tmp/claude-0/-home-user-Kirthi/faf36dbd-5653-5766-9b53-830c112cca9f/scratchpad; cd $S; mkdir -p out/v5
N=$(ls walk5/out/o_*.png | wc -l); DUR=$(python3 -c "print($N/12)")
ffmpeg -y -loglevel error -framerate 12 -i walk5/out/o_%05d.png \
  -vf "minterpolate=fps=24:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1,fade=t=in:st=0:d=0.8,fade=t=out:st=$(python3 -c "print($DUR-1.0)"):d=1.0,format=yuv420p" \
  -c:v libx264 -preset slow -crf 15 -movflags +faststart out/v5/Walkthrough-v5.mp4
# Seedance inputs: three clips cut at room transitions (living+dining+kitchen | family+master | deck)
# Seedance inputs: four clips cut at key holds (foyer+living+dining+kitchen | family -> master | master + walk-in | back through family to the deck)
cut(){ ffmpeg -y -loglevel error -ss $1 ${3:+-t $3} -i out/v5/Walkthrough-v5.mp4 -c:v libx264 -crf 15 -an out/v5/Seedance-v5-clip-$2.mp4; }
cut 0 1 19.3; cut 19.3 2 17.0; cut 36.3 3 19.3; cut 55.6 4
ls -la out/v5
