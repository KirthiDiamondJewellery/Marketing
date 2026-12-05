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

---

# GLB worker brief: per-room light-baked models for the 3D viewer

You bake one group of rooms for the phone 3D viewer (`model3d/site`). There are 6 GLB workers, g00 to g05. Helper W merges the results and republishes the viewer.

## Inputs from the orchestrator

| Input | Value |
|---|---|
| Your index | `NN` (00-05) |
| Your output branch | `apartment-13c-glb-gNN` |

Push to that branch only. No blend, no work/ or cache/ files in git.

## Room groups

The groups are balanced by estimated bake time (measured kitchen 26.6 min at 96 samples / scale 1.0 on 4 CPUs). Each group is estimated at about 0.94 h of baking, plus about 3 min of scene preparation.

| Worker | `--rooms` |
|---|---|
| g00 | `master_bedroom,foyer` |
| g01 | `bedroom_1,passage_linen,utility_drying,maids_bathroom` (the nursery, with small rooms only) |
| g02 | `kitchen,living,maids_room,bathroom_1` |
| g03 | `bedroom_2,dining,west_balcony,master_balcony` |
| g04 | `deck_terrace_garden,family_lounge,bathroom_3,bathroom_2` |
| g05 | `wet_kitchen,bedroom_3,master_bathroom,powder_room` |

## 1. Set up (before the freeze)

Same as section 1 of the render brief: `bpy`, a checkout of `apartment-13c-helper-w`, and `python3.13 tools/walk_v8.py info`. Then:

```bash
(cd model3d/tools && npm ci)        # gltf-transform quantize (KHR_mesh_quantization)
```

Send the orchestrator: `gNN ready <room ids>`.

## 2. Wait for `GO <sha256>`, then fetch the blend

Do section 2 of the render brief. The sha256 printed by `sha256sum -c` must equal the one in the GO message.

## 3. Bake

```bash
export BLEND=~/w/out/v8.blend
python3.13 tools/export_glb_v8.py --rooms <your ids> --samples 96 --scale 1.0 --force \
        --site ~/w/glb/site --work ~/w/glb/work --skip-extras > ~/w/glb/bake.log 2>&1
```

- `tools/export_glb_v8.py` runs the unchanged `model3d/bake3d.py` on the shared blend.
- It uses its own prep cache (`model3d/cache_v8`, built on the first run, about 2.5 min) and the camera grade of `v8.blend`.
- Run it under a harness-tracked background task.
- The log prints `ROOM TOTAL` per room. A rerun with `--force-older-than <file>` resumes after a crash.

## 4. Deliver

```bash
git checkout -B apartment-13c-glb-gNN origin/apartment-13c-helper-w
mkdir -p model3d/site-glb/gNN
cp ~/w/glb/site/room_*.glb model3d/site-glb/gNN/
cp ~/w/glb/site/manifest.json model3d/site-glb/gNN/manifest_gNN.json
cp ~/w/glb/work/atlas_*.jpg model3d/site-glb/gNN/ 2>/dev/null || true
git add model3d/site-glb/gNN && git commit -m "v8 GLB group gNN: <room ids>"
git push -u origin apartment-13c-glb-gNN
```

End the commit message with your session's attribution trailer. Then send:
- `gNN done <files> <sha256>` on success;
- `gNN FAILED <reason>` on failure, with the last 20 lines of `bake.log`.

## Checks before you push

- [ ] One `room_<id>.glb` per room in your group.
- [ ] Each GLB is between 0.3 and 6 MB.
- [ ] `bake.log` shows `ROOM TOTAL` for every room and no Traceback.
- [ ] `manifest_gNN.json` lists exactly your rooms.

W merges the six `manifest_gNN.json` files into `model3d/site/manifest.json`, copies the GLBs into `model3d/site/`, and republishes the viewer.

---

# Pano worker brief: one 360° photo for the viewer (v8 final blend)

You render one or more 4096x2048 equirectangular panos. Helper W collects them and commits `model3d/site/pano_<id>.jpg`.

1. Set up and fetch the final blend exactly as in sections 1-2 of the render brief (sha256 must be `38cc567b…`).
2. Render (~65 min per pano on 4 CPUs; run under a harness-tracked background task):
   ```bash
   git fetch origin apartment-13c-helper-w && git checkout --detach origin/apartment-13c-helper-w
   BLEND=~/w/out/v8.blend RES=4096 SPP=64 OUT=~/w/pano python3.13 tools/pano_v8.py <id> [<id> ...] > ~/w/pano/log.txt 2>&1
   ```
   Ids: foyer living dining kitchen powder family master walkin master_bath bed1 bath1 bed2 bath2 bed3 bath3 deck.
3. Convert and deliver (JPEG only, no PNG in git):
   ```bash
   OUT=~/w/pano python3.13 tools/pano_v8.py jpeg <id> ...        # writes model3d/site/pano_<id>.jpg (q85, <= 600 KB)
   git checkout -B apartment-13c-pano-<id> && git add model3d/site/pano_<id>.jpg && cp ~/w/pano/pano_<id>.json renders/ 2>/dev/null
   git commit -m "pano <id> from v8 final blend" && git push -u origin apartment-13c-pano-<id>
   ```
   Then send W: `pano <id> done <branch> <seconds>` plus the content of `~/w/pano/pano_<id>.json`.
