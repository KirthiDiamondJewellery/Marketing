# Apartment 13C: baked 3D viewer notes

The viewer lives in `site/`: `index.html`, `app.js` and `vendor/`. The bake pipeline writes `manifest.json`, `room_*.glb` and `env.jpg` into the same folder.

## Files
| file | purpose |
|---|---|
| `site/index.html` | UI shell. Its look matches the original `apt/` model: dark panel, ☰ Controls, the ↺ ↑ ↻ / ← ↓ → pad, and the help pill |
| `site/app.js` | The viewer itself (ES module, no external URLs) |
| `site/vendor/three.module.min.js` | three r170, the same file as `apt/vendor` |
| `site/vendor/OrbitControls.js`, `GLTFLoader.js`, `BufferGeometryUtils.js` | From `node_modules/three` r170, with `'three'` imports rewritten to `./three.module.min.js`. No importmap is needed |
| `site/vendor/meshopt_decoder.module.js` | Loaded on demand, only if a GLB uses `EXT_meshopt_compression` |
| `site/rooms.json`, `site/pano_*.jpg` | Copied from `tour/`. Used for the plan, the labels and the 360° overlay |
| `tools/make_testsite.py` | bpy script that generates the synthetic test GLBs, manifest and orientation pano |
| `tools/sync_testsite.sh` | Copies the viewer into `testsite/` |
| `tools/test.js` | Playwright test, 55 checks: Pixel 7 + desktop, screenshots in `shots/` |
| `tools/test_iframe.js`, `tools/cors_server.py` | Loads the viewer inside `<iframe sandbox="allow-scripts">` (opaque origin) |

**GLTFLoader patch.** Embedded images are decoded with `createImageBitmap(blob)` directly, so no `blob:` URLs are needed. The image is downscaled to `GLTFLoader.maxTextureSize` when it is larger. The patch is marked `PATCH (apt13c viewer)`.

## How the viewer reads the contract
- **Coordinates.** Everything is in three.js coordinates, as in glTF: `x = bx`, `y = bz`, `z = -by`.
- **`spawn.yaw`** is a heading in radians, measured counter-clockwise from +X when seen from above. That is the same as a Blender yaw and the pano yaw. The walk camera uses `rotation.y = yaw - π/2`, so `yaw = 0` looks along Blender +X.
- **`panos[].pos`** is in three.js coordinates. `pos[1]` is the eye height of the photo; it is used to tilt the hotspots. Pano convention: the image centre faces Blender +X, and `x = 0.5 - yaw/2π`. This was verified with a synthetic pano (`testsite/pano_orient.jpg`): facing Blender +Y in walk mode opens the photo showing "+Y" in the centre, and +X shows "+X" with +Y on the left.
- **`env.jpg`** must use the same convention as the panos. That happens to be three.js's equirect convention. Blender's own world-texture equirect has its centre facing −X, so if `env.jpg` is cut straight from the world HDRI it needs a 0.5 horizontal shift. The image is used as `scene.background` (sky seen through windows and around the dollhouse). A blurred 256×128 copy feeds the gloss reflections.
- **Mesh kind.** The viewer walks up from each mesh through its ancestors and takes the first `wall__ / floor__ / ceiling__ / furn__ / glass__ / sheer__ / outdoor__ / beam__` prefix it finds. A mesh with no prefix is treated as `furn`.
- **Materials.**
  - Everything except glass and sheer becomes `MeshBasicMaterial({map})`: sRGB, no tone mapping, vertex colours off. It reuses the glTF `map` object, so `texCoord` and texture transforms survive.
  - `gloss_*` materials get `combine = MixOperation` with the blurred env. Reflectivity is 0.07 by default, 0.14 for brass/metal/chrome and 0.35 for mirrors. Reflections are off on Low.
  - `glass__`: tinted, opacity 0.12. `sheer__`: map or colour, opacity 0.55. Both are double-sided with `depthWrite` off and `renderOrder` 2.
- **Cutaway.** A world clipping plane at `floorY + 1.2` is applied to `wall__`, `ceiling__` and `beam__`, and also to `glass__` and `sheer__`, so window glass and curtains don't float above cut walls. Back faces of cut walls are drawn in a flat section colour (`#4a423a`) so the walls read as solid. The clip height animates during mode changes, so the walls rise as you enter walk mode.
- **Ceilings and beams** are hidden in Dollhouse and shown in Walk.

## Features
- **Progressive loading.** Rooms load nearest to `spawn` first, `shell` last, two at a time, with a progress bar. The model renders as each room arrives.
- **Dollhouse.** OrbitControls with damping. One finger rotates; two fingers pinch-zoom and pan. The camera distance fits the plan to the screen, including portrait phones, and the target is clamped to the model's bounds. Tapping a room (in the model, the plan or the room list) flies the camera to it.
- **Walk inside.**
  - Eye height 1.5 m above the local floor height, so a raised deck works.
  - Drag to look, grab style like the 360 viewer. Pinch or wheel changes the field of view.
  - The pad from the original model, plus W A S D / arrow keys and Q E to turn.
  - Tap the floor (or a rug) to walk there; a brass ring marks the target.
  - Mode changes are a smooth 1.3–1.4 s swoop, with position, orientation and field of view interpolated.
- **Collision.** A 2D grid with 8 cm cells is rasterised once per mesh in background slices.
  - Blocking: triangles of `wall__ / furn__ / outdoor__` that fall within 0.12–1.55 m above `floorY`, with a 0.2 m body radius.
  - Walkable: `floor__` triangles, plus horizontal `outdoor__` triangles below `floorY + 0.6`. You cannot step into the void past the balcony or terrace.
  - `glass__` does not block, so closed sliding doors can be walked through.
- **360° photos.** Brass "360" sprites mark each pano spot: at 1.0 m in Dollhouse (scaled up with distance), and low at 0.3 m in Walk (hidden when you stand on one).
  - Tapping a marker, a map dot, a list entry, or the "360° …" button (shown when you are within 1.8 m of a spot) opens a full-screen equirect overlay. It uses the tour's shader and a separate canvas, and the 3D render loop pauses while it is open.
  - The photo opens facing the same way as the 3D camera. Linked panos appear as hotspots and as buttons at the bottom.
  - "✕ Back to 3D" puts the walker at the last photo's spot, facing the same way.
  - Panos are fetched as blobs and decoded with `createImageBitmap`, because a plain `<img>` taints WebGL in an opaque-origin iframe. The decoded copy is freed after upload.
- **Plan.** An SVG mini-map, top right, built from `rooms.json` (or from the manifest boxes if that file is missing). Text and dots stay a constant pixel size. In Walk it shows you-are-here plus a heading cone; in Dollhouse it shows the orbit target. Tap a room to go there (in Walk, to the 360 spot in that room if there is one), or a dot to open its photo.
- **Panel.**
  - Labels, Map and 360° spots toggles, and Reset view.
  - Quality: Low / Medium / High. Pixel-ratio cap 1 / 1.5 / 2. Texture cap 1024 / 2048 / 4096: changing it reloads the GLBs from the HTTP cache. Reflections are off on Low.
  - A GPU / triangle / texture readout.
  - Day only; there is no Night button.
- **Phones.**
  - Medium is the default on phones and High on desktop. URL overrides: `?q=low|med|high` and `?mode=walk`.
  - Buttons are at least 44 px and there are no hover dependencies. `localStorage` is not used.
  - The panel collapses behind ☰ Controls below 760 px.
- **Robustness.** Rendering is on demand (only when something moves), with no shadows and frustum culling on. Decoded texture bitmaps are closed once uploaded. If the WebGL context is lost, the viewer drops one quality tier and reloads.

## Advice for the bake pipeline
- Merge meshes per room + kind + material. 1734 separate meshes means about 1700 draw calls, which is heavy on a phone; aim for a few hundred in total. Node names must keep the kind prefix.
- Keep each room's walls/floor/ceiling in that room's GLB, and terraces, plants and the exterior in `shell`. Labels and the plan come from `rooms.json`, so GLB ids don't need to match room names.
- GPU memory per texture is about 4 / 16 / 64 MB at 1024 / 2048 / 4096 px (plus a third for mipmaps). The Medium tier halves 4096 bakes to 2048 on phones, so a 4K atlas is only worth it where detail matters, such as floors and feature walls.
- `KHR_materials_unlit` is optional, because the viewer rebuilds every material anyway.

## Testing
```
cd model3d && nice -n 10 python3 tools/make_testsite.py $PWD/testdata $PWD/../tour   # once
tools/sync_testsite.sh
NODE_PATH=/opt/node-tools/node_modules node tools/test.js            # 55 checks, shots/ *.png
NODE_PATH=/opt/node-tools/node_modules node tools/test_iframe.js     # sandboxed iframe, opaque origin
NODE_PATH=/opt/node-tools/node_modules node tools/test.js $PWD/site  # (once the real bake is in site/)
```
`test.js` has assumptions specific to the test set: the room names, the spawn, and the wall at x = 5. For the real site, use it as a smoke test only.

## Open issues / not verified
- Not tried on a real Pixel or in Brave; testing was headless Chromium with SwiftShader. Real draw-call and memory behaviour depends on the bake's mesh and texture counts.
- The meshopt decoder path is untested: no meshopt-compressed GLB was available. Draco is not supported.
- Gloss reflections are a cheap "mix with a blurred sky" on an unlit material, not PBR. They are deliberately subtle.
- The collision band is heuristic. Very low furniture (under 12 cm) doesn't block. Pendant lamps that hang lower than 1.55 m do block.
- The artifact host must serve `.glb`, `.json` and `.jpg` to `fetch()` from the page. The original `apt/` model already relies on module scripts loading, which needs the same CORS behaviour.

## Integration changes (end-to-end pass on the real bake)
- `spawn.yaw`: the bake writes a three.js Euler-Y heading and marks it with `spawn.yawConvention: "three.js Euler Y; ..."`. The viewer now honours that field. Without the field it still reads a Blender yaw.
- `env.jpg` is loaded with fetch + createImageBitmap + canvas instead of TextureLoader (`<img>`), which would taint WebGL in the opaque-origin artifact iframe. This was verified in the sandboxed iframe test.
- The background is the plain sky colour `#cfe2f1` in Dollhouse, as in the original `apt/`. The baked `env.jpg` sky is used only in Walk; looking down onto its blurry ground in Dollhouse looked muddy.
- Walk field of view is portrait-aware (`walkFov()`): 70° vertical on landscape, widened to keep about 60° horizontal on a portrait phone (about 95° vertical on a Pixel 7). Pinch range goes up to 100°.
- `tools/real.js [siteDir] [shotsDir]` takes real-data screenshots (Pixel 7 + desktop 1440×900): dollhouse, cutaway, full height, walk spawn, walk at the kitchen pano facing the island and the hob, and the 360 overlay. `ONLY=desktop` runs just one device.
- `tools/test_iframe_real.js site` loads the real site in `<iframe sandbox="allow-scripts">`.

## Review fixes (post-integration)
- Walk FOV recomputed on resize/rotation (walkZoom keeps the user's pinch zoom); wheel clamp 35-100.
- Phone layout also for landscape phones (`max-height: 520px`): Controls toggle + closable panel; help pill between near-button and pad. Map room names hidden at phone size.
- Unbaked rooms: dimmed in list/map; in Walk, choosing one opens its 360 photo (or a message). Spawn falls back to the nearest baked room. Rooms baked into a shared GLB (shell terraces) are recognised from floor coverage in the walk grid.
- Walkable mask gets a 16 cm morphological closing so floorless wall-thickness strips in door openings between separately baked rooms are passable (walls still block).
- Pano: load token (stale decodes are dropped and closed), context-loss guard (listeners once, restore handler), hotspot buttons reused (taps during the cross-fade no longer lost).
- dt clamp 0.25 s with <= 6 cm collision sub-steps (walking speed no longer drops below 10 fps).
