# Render worker brief: apartment 13C walkthrough (v8)

You render one segment of the walkthrough video. Helper W (branch `apartment-13c-helper-w`) assembles all the segments into the final video.

## Inputs from the orchestrator

| Input | Value |
|---|---|
| Your index | `K` (0-based) |
| Number of segments | `N` (24) |
| Your output branch | `apartment-13c-render-k<NN>`, where `NN` is `K` as two digits |

Push to that branch only. Never open a pull request.

## What everyone renders

Every worker renders the same shared `v8.blend`. W builds it once at the freeze and publishes it on `apartment-13c-helper-w` under `blend/v8_final/`.

Do not rebuild it yourself: `v8_decor` is not deterministic, so a rebuilt file would put different decor in your segment.

The river view behind the windows is packed inside the blend, so you need no panorama and no asset downloads.

## 1. Set up (before 00:30 UTC)

```bash
cd <repo checkout>                         # the Marketing repo, any branch
python3.13 -m pip install bpy==5.3.0       # Python 3.13; bpy ships Cycles + OIDN
command -v ffmpeg || sudo apt-get install -y ffmpeg
git fetch origin apartment-13c-helper-w
git checkout --detach origin/apartment-13c-helper-w    # the whole branch: walk_v8 imports scene/campath, scene/mods, scene/tools
python3.13 -c "import bpy, PIL" || python3.13 -m pip install pillow
python3.13 tools/walk_v8.py info           # expect: path 108.1 m, 188.4 s, 2262 frames at 12 fps
python3.13 tools/walk_v8.py split 24       # your range is line K+1
```

## 2. Fetch the final blend (after W's message, ~00:45-00:55 UTC)

```bash
git fetch origin apartment-13c-helper-w
git checkout --detach origin/apartment-13c-helper-w    # now includes blend/v8_final/ (5 x 95 MB parts)
mkdir -p ~/w/out ~/w/walk8
cat blend/v8_final/v8.blend.part-* > ~/w/out/v8.blend
(cd ~/w/out && sha256sum -c $OLDPWD/blend/v8_final/v8.blend.sha256)     # must print: v8.blend: OK
cp blend/v8_final/wb_plan.json ~/w/walk8/wb_plan.json                    # per-frame WB / EV, 1 s blends between rooms
```

If the sha256 check fails, stop and tell the orchestrator. Never render from a mismatched blend.

## 3. Render and encode your segment

```bash
export BLEND=~/w/out/v8.blend OUT=~/w/walk8 FPS=12 RES=1280 SPP_DN=12 SEED=0 CLAMP_IND=4 GUIDING=1
python3.13 tools/walk_v8.py segment K 24 > ~/w/walk8/seg.log 2>&1
```

| Setting | Value |
|---|---|
| Frames | ~94 for segment K of 24, e.g. 0-94, 94-189, ... |
| Resolution / rate | 1280x720 at 12 fps |
| Samples | 12 spp, Cycles OIDN per frame (albedo + normal, accurate prefilter) |
| Seed | fixed for every frame |
| White balance | per frame from `wb_plan.json` |
| Time | ~75 s per frame on 4 CPUs, ~2 h per segment |
| Frames written to | `$OUT/out/o_#####.png` |
| Encode | x264 CRF 12, slow, yuv420p, 12 fps -> `$OUT/seg_kKK.mp4` + `$OUT/seg_kKK.frames.json` |

- Run it under a harness-tracked background task, and keep the task alive.
- Never use `pkill -f` or `pgrep -f`.
- If the session restarts, re-run the same command: frames that already exist are skipped.
- If a frame fails, `segment` stops and names the missing frames. Re-run it.

## 4. Deliver

Commit only the mp4 and its `frames.json`. No PNG, EXR or blend.

```bash
git checkout -B apartment-13c-render-k<NN> origin/apartment-13c-helper-w
mkdir -p renders/v8-segments && cp ~/w/walk8/seg_kKK.mp4 ~/w/walk8/seg_kKK.frames.json renders/v8-segments/
git add renders/v8-segments && git commit -m "walkthrough v8 segment K/24 (frames F0-F1)"
git push -u origin apartment-13c-render-k<NN>
```

End the commit message with the attribution trailer your session gives you.

Then send W a message with your branch name and the content of `frames.json`.

## Checks before you push

- [ ] `frames.json` frame count equals `f1 - f0`.
- [ ] `blend_sha256` matches `blend/v8_final/v8.blend.sha256`.
- [ ] You opened 3 frames from the start, middle and end of your range.
  - No black frames.
  - No camera inside a wall.
  - The white balance is warm cream, not grey or lavender.
- [ ] The mp4 plays and has the same frame count:
  ```bash
  ffprobe -v error -count_frames -select_streams v:0 -show_entries stream=nb_read_frames -of csv=p=0 renders/v8-segments/seg_kKK.mp4
  ```
