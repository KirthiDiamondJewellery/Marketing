# bake3d.py: light-mapped GLBs for the 13C phone viewer

## What the pipeline does
1. **Prep** (about 90 s, cached to `cache/prepped_<maxtris>.blend`; use `--reprep` to rebuild). It opens `out/v5.blend` read-only and takes the 1728 render-visible meshes.
   - Splits the multi-room `Walls` / `Ceilings` meshes along every room-rectangle edge (bisect). This is needed because their faces are up to 80 m² and span several rooms.
   - Makes all mesh data single-user and applies modifiers.
   - Decimates heavy meshes with a size-aware cap, `max(1500, k*(3000+12000*diag_m))`, where `k` is solved so the total is 1.25M tris. This goes from 6.45M to 1.27M display tris. Affected: 349 objects, including the relief walls, plants, pebbles, towels, carved panel and frieze.
2. **Classify**, per face:
   - **Room:** taken from the room collection. Structure objects use the face centre plus 6 cm along the normal, tested against `tour/rooms.json`. Master Balcony uses its collection bbox. Anything else (exterior faces, slab, corridors outside the rectangles) goes to `shell`.
   - **Kind:** `wall` (Walls, door/window/vent openings, thin tall wall-like objects, `relief`/`backsplash`/`wallpaper` names), `floor` (`Floor *`, thresholds/sills), `ceiling` (up-facing roof faces are dropped), `beam` (rafter/beam), `outdoor` (Deck/West Balcony/Master Balcony collections, balustrade), `glass` (Glass BSDF, transmission > 0.5, or glass/water/lens names, but not black glass/mirror/opal), `sheer` (`soft_curtain_sheer_*`), and `furn` for everything else.
   - **Metal flag:** metallic > 0.5, or a linked metallic plus a metal name.
3. **Join** into about 4 objects per room: `arch` (wall/floor/ceiling/beam), `furn`, `metal`, `glass`, `sheer`. Bake time is dominated by about 6 s of Cycles re-sync per baked object, so 53 separate objects took 4x longer. Joining is what makes the bake practical.
   - Joining would change *Object* / *Generated* / *Object Info Random* coordinates. So before the join, each vertex stores its object-space position, generated coords and object random as attributes (`b3_obj`, `b3_gen`, `b3_rand`). All 220 such links in the 372 node trees are rewired to Attribute nodes.
   - The render UV is standardised to `UVMap`. A face attribute `b3_kind` remembers the kind.
4. **Per room bake:**
   - Applies `detglass.fix_scene_glass()`, the same window glass the tour panos and walkthrough use. Without it the sun does not get through windows and everything bakes about 5x too dark.
   - Uses the same light-path settings as `pano.py` (8/4/3/6 bounces, clamp indirect 4).
   - Lightmap UV layer `lm`: Smart UV Project 60°, then pack_islands CONCAVE with about 6 px margin.
   - Atlas size from area / texel target: arch 2.0 cm, furn 1.0 cm, metal 1.2 cm at `--scale 1`. Sizes are clamped to 512–4096 (256 minimum at scale < 1), metal max 2048.
   - Cycles **COMBINED** bake with direct+indirect, diffuse+transmission+emission, and **no glossy**. The `metal` group is the exception and includes glossy, otherwise metals bake black. Margin is ≥ 8 px with EXTEND.
   - DIFFUSE-colour albedo bake, then **OIDN** (compositor Denoise, HDR, Accurate prefilter, High quality, albedo-guided). I checked that it removes the noise.
   - `save_render` with the scene's **Filmic / Medium Contrast / exposure 0.1** writes a display-ready sRGB JPEG q88 (`work/atlas_<room>_<group>.jpg`). The linear bake is kept as `work/<room>_<group>_raw.exr`.
5. **Export** writes copies of the room's objects:
   - Faces whose baked radiance is about 0 everywhere are culled (hidden backs, undersides, faces covered by other geometry). This only applies to furn/metal and removes about 18 % of tris.
   - The copies are split by `b3_kind` and joined per kind into nodes `wall__<room>`, `floor__<room>`, `ceiling__<room>`, `beam__<room>`, `furn__<room>`, `outdoor__<room>`, `glass__<room>`, `sheer__<room>`.
   - Materials are **KHR_materials_unlit**, with `baseColorTexture` = atlas and `texCoord` 0. They are named `gloss_<room>_<group>` when the source material is marble, glaze, zellige, polished, ceramic, lacquer, enamel, mirror or (non-matte) metal, and `mat_<room>_<group>` otherwise.
   - Glass and sheer use a plain baseColorFactor with alpha (0.12 for glass, 0.45 for frosted/lens, 0.55 for sheer). They have no UVs and no bake.
   - GLB is +Y up with embedded JPEGs.
   - Post-processed with `tools/quantize.mjs` (gltf-transform `quantize` = **KHR_mesh_quantization**: int16 pos/uv, int8 normals). Three's GLTFLoader supports this natively, so **no decoder needs vendoring**, and it roughly halves the GLB size. Quantization puts a scale/offset on each mesh node, so the viewer must not assume identity node transforms. GLTFLoader handles this automatically.
6. **`site/manifest.json`** is merged per run. It holds rooms (id, name, glb, bbox in three coords, tris, bytes, kinds, atlases), `floorY` 0, `ceilingY` 2.903, spawn at the foyer eye height 1.6 looking at the living room (yaw is a three.js Euler Y, where 0 looks along -Z), and panos (three coords; z from points.json, default 1.5). `env.jpg` is a 2048x1024 equirect of the world as the camera sees it (centre = +X, same convention as the panos), Filmic and display-ready. Panos are copied to `site/`.

## Commands
```
cd model3d
nice -n 10 python3 bake3d.py --rooms kitchen --samples 32 --scale 0.5      # test (~4 min)
nice -n 10 python3 bake3d.py --rooms all --samples 96 --scale 1.0          # final (resumable: skips existing room_*.glb; --force to redo)
nice -n 10 python3 bake3d.py --list                                         # prep + work/classes.json, work/mats.json
nice -n 10 python3 check_render.py kitchen kitchen [out.jpg] [extra,rooms]   # equirect of the GLB (emission only) above the Cycles pano
```
Other options:
- `--furn-texel <cm>`: finer furniture for hero rooms.
- `--max-tris`: a new value builds a new cache.
- `--quantize 0`
- `--normals 0`
- `--cull 0`
- `--albedo-samples`
- `--no-denoise`
- `--threads`

`tools/` needs `node` plus the local `node_modules` (@gltf-transform 4.x, already installed).

Only one Blender process should load the scene at a time; it peaks at about 4–5 GB from v5.blend or about 2.5 GB from the cache.

## Measured (kitchen; the machine is shared with walk3.py, so the bake got about 1.6 cores)
| run | arch | furn | metal | room total | GLB |
|---|---|---|---|---|---|
| test `--samples 32 --scale 0.5` | 512² bake 44 s | 768² 106 s | 512² 43 s | 239 s | 2.19 MB float (1.2 MB quantized) |
| final `--samples 96 --scale 1` | 1024² 472 s | 1536² 975 s | 1024² 352 s (min clamp, now 512) | 1877 s | 1.68 MB quantized, 57.8k tris |

- Throughput is about 210k bake samples/s while walk3 runs, plus about 6 s per bake call. Albedo costs about 2–3 % and OIDN about 1 s.
- Prep: 90 s (first time only). Loading the cache: 1 s.
- **Full run extrapolated** (all 23 rooms + shell, about 40M texels at 96 spp): **about 5–5.5 h with walk3 running, about 2–2.5 h on a free machine.** The largest items are shell (~50 min), master bedroom (~30 min) and kitchen (~25 min).
- **Expected site size:**
  - GLBs: about 1.05M tris after culling at about 17 B/tri quantized, so about 18 MB of geometry.
  - Atlases: about 7–12 MB.
  - Panos: 8.2 MB.
  - env.jpg: 0.2 MB.
  - Total about 35–40 MB, inside the 60 MB budget.
  - Triangles total 1.27M display (about 1.05M exported), within budget.

## Quality check
`check/check_kitchen.jpg` (and `check_kitchen_4k.jpg`, `crop_kitchen.jpg`) puts the exported GLB, rendered with pure emission of the baked texture (equivalent to MeshBasicMaterial), above `tour/pano_kitchen.jpg`.
- Brightness, colour, sun/lamp lighting, pendants, zellige, calacatta and brass all match.
- No black faces, seams or holes are visible, and no noise.
- Purple areas are openings into rooms not loaded in the check.

## Limitations
- **Fine wood grain:** below the 1 cm furniture texel it bakes as a soft mottled tone, not crisp grain (visible on the kitchen cabinet fronts in `crop_kitchen.jpg`). Use `--furn-texel 0.6` for hero rooms (about 2.8x the bake time for that room).
- **Glossy is excluded on dielectrics:** marble and glazed surfaces lose their specular sheen. The viewer should add a subtle env reflection to `gloss_*` materials.
- **Metals bake glossy from the bake direction:** mirrors show a frozen, blurry reflection.
- **Duplicate materials:** a material that is both glossy and matte inside one group shares the atlas through two material names. The image is stored once.
- **Hidden-face culling:** uses radiance < 0.002. A furniture face lit only through a tiny gap could be culled; none were seen.
- **Large triangles:** walls/arch are not culled, and big triangles are kept whole.
- **`shell` contents:** the exterior plus any wall/ceiling area outside the rooms.json rectangles (corridor patches). The viewer should always load `shell`.
- **Normal-mapped materials without a UV map** (most procedural props) bake with the same degenerate tangents Cycles uses in the render, so they match the original.
- **Prepped cache:** `--max-tris` changes and edits to v5.blend need `--reprep`.

## Integration changes (end-to-end pass)
- **Lightmap UV bug fixed.** `uv_layers.new(do_init=False)` leaves the layer uninitialised, and `pack_islands(CLOSEST_UDIM)` packs islands that lie beyond u/v = 1 into far UDIM tiles. On living/furn this gave fill 0.00, an all-black bake, and every furniture face culled (the room exported with no furniture). The layer is now zero-filled, the normalised UVs are rescaled into the 0–1 tile, and if `pack_islands` still returns fill < 0.12 or out-of-tile UVs, a numpy **shelf packer** (`shelf_pack`) is used and the better of the two is kept. `pack_islands` proved flaky: kitchen/metal and living/furn/metal fail on some runs.
- **Demodulated denoise (`--demod 1`, default).** `L = combined / albedo` is OIDN-denoised (saved to `work/<room>_<g>_light_dn.exr`), then multiplied by the albedo bake and colour-managed to JPEG. Plain albedo-guided OIDN produced blotchy "mottled" wood. `--albedo-samples` now defaults to 8. Metal is unchanged (no albedo pass).
- **Ceiling fixtures** (`FIXTURE_RX`: pendant, track rail/stem/head/lens, ceiling fan, downlight, light fixture, ceiling spot, flush light, chandelier, lantern, ceiling hanger, cove LED; max z > 1.8 m) are now classified as kind `ceiling` but baked in the `furn` atlas (`b3_fixture`). The viewer hides them with the ceilings in Dollhouse, so pendants and track lights no longer float above the cut walls, and shows them in Walk. This required `--reprep`; the cache in `cache/` is already rebuilt.
- `--site` / `--work` overrides allow test bakes outside `site/`.
- **Final run:** use `--force`, because `site/` holds test-quality GLBs that would otherwise be skipped: `nice -n 10 python3 bake3d.py --rooms all --samples 96 --scale 1.0 --force`.

## Review fixes (post-integration)
- tools/quantize.mjs: `dedup({ keepUniqueNames: true })` - gloss_* / gloss_mirror_* materials survived nowhere before (dedup merged them into mat_*).
- demodulated_save: albedo floor is now a continuous clamp `A = max(A, 0.02)` (the per-channel switch to 1.0 caused green/red speckle in dark teak/walnut).
- pad_atlas(): after cull_hidden_faces, texels outside the kept faces' UVs (+2 px) are filled from the nearest covered texel (scipy EDT) -> no black mip fringes. Atlases are now written as lossless PNG in work/ and JPEG-encoded once, after padding.
- lightmap_uv: degenerate (zero-area) faces are deselected before pack_islands; shelf packer fallback unchanged.
- --adapt (default 2.0): if the achieved UV fill gives a texel > 1.25x target, the atlas grows (max 2x linear, cap 4096 / metal 2048).
- --glossy 1 (default): arch/furn bakes include the GLOSSY pass with unlinked roughness floored at --gloss-rough 0.35 during the bake (restored after).
- --hero-boost 3 (default) for carved/hero objects (HERO_RX) in the decimation budget; --max-tris default 1.4e6 (cache file prepped_1400000.blend).
- mirror materials export as gloss_mirror_<room>_<grp> so the viewer's mirror reflectivity rule fires.
- --force-older-than FILE: resumable forced rebuild (re-bakes rooms whose GLB is missing or older than FILE).
