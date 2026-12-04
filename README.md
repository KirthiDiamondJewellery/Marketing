# Apartment 13C — design visualisation

Blender scene, scripts and outputs for the Apartment 13C interior design (rustic modern Indian).
Read `DESIGN.md` before changing anything.

- `plans/` — source working drawing and extracted plan data
- `references/` — owner's mood-board and bathroom reference images
- `scene/` — Blender build + restyle scripts, camera path, render / denoise / assembly scripts (`mods/` = furniture modules)
- `blend/` — the finished scene `v5.blend`, split in parts: `cat blend/v5.blend.part-* > v5.blend && sha256sum -c blend/v5.blend.sha256`
- `model3d/` — light-baked interactive 3D model: `bake3d.py` (Cycles bake + glTF export) and `site/` (three.js viewer)
- `tour/` — 360° panorama tour
- `renders/` — finished walkthrough videos and stills

Requirements: Python with the `bpy` pip module (Blender 5.x), ffmpeg, Node (for `model3d/tools`).

## Viewing the 360° tour

`tour/` is a self-contained web page (16 panoramas, 3072×1536 or larger). Browsers block local file loading, so serve it:
`cd tour && python3 -m http.server 8000`, then open http://localhost:8000 (drag to look, tap the brass markers to move between rooms, map in the corner).
