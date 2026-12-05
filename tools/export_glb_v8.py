"""Per-room light-baked GLBs of the integrated v8 apartment for the phone 3D viewer (model3d/site), via the unchanged model3d/bake3d.py.

    python3.13 tools/export_glb_v8.py --list                                  # prep + room / tri list only
    python3.13 tools/export_glb_v8.py --rooms kitchen,living --samples 32 --scale 0.5     # test
    python3.13 tools/export_glb_v8.py --rooms all --samples 96 --scale 1.0 --force          # final (rooms can be split across sessions)

Only the source blend and the cache folder differ from bake3d's defaults (patched in memory; bake3d.py on disk is never edited):
  SRC_BLEND = $BLEND (default ~/w/out/v8.blend)       CACHE = model3d/cache_v8 (the v5 prep cache must not be reused)
The camera grade of v8.blend (v8_lighting: use_white_balance, 3500 K) is set before bake3d's save_render writes the atlases, so the baked
textures carry the same RENDER GRADE as the stills. Every other bake3d.py option passes through unchanged (--site/--work for tests).
Room ids come from tour/rooms.json (bake3d.load_rooms). Sessions can split the rooms: each writes its own room_<id>.glb and merges
site/manifest.json per run (run the sessions' outputs through one final `--rooms <id> ...` merge pass, or copy the GLBs + merge manifests).
"""
import os, sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BAKE = os.path.join(REPO, 'model3d', 'bake3d.py')
BLEND = os.path.expanduser(os.environ.get('BLEND', '~/w/out/v8.blend'))
WB = float(os.environ.get('WB', '3500'))
DECIMATE = os.environ.get('DECIMATE', '')

src = open(BAKE).read()
PATCHES = [
    ("SRC_BLEND = os.path.join(S, 'out', 'v5.blend')", f"SRC_BLEND = {BLEND!r}"),
    ("CACHE = os.path.join(HERE, 'cache')", f"CACHE = os.path.join(HERE, {os.environ.get('GLB_CACHE', 'cache_v8') + ('_dec' + __import__('hashlib').md5((os.environ.get('DECIMATE', '') + '|' + os.environ.get('B3_FLOOR', '') + '|' + os.environ.get('B3_CAPSCALE', '')).encode()).hexdigest()[:6] if (os.environ.get('DECIMATE') or os.environ.get('B3_FLOOR') or os.environ.get('B3_CAPSCALE')) else '')!r})"),   # GLB_CACHE=cache_a2d for another blend
    # shelf_pack: with very many islands (planted balconies) the per-island margins alone overflow the tile, so place(0) is None and the
    # bisection ends with pos = None (TypeError in zip). Halve the margin until a zero-scale placement fits, then pack as before.
    ("    lo_, hi_ = 0.0, 1.0 / max(float(W.max()), float(H.max()), 1e-9)",
     "    _m0 = margin\n"
     "    while place(0.0) is None and margin > 1e-7: margin *= 0.5\n"
     "    if margin != _m0: print(f'  shelf_pack: {len(W)} islands overflow at margin {_m0:.5f} -> margin {margin:.6f}', flush=True)\n"
     "    lo_, hi_ = 0.0, 1.0 / max(float(W.max()), float(H.max()), 1e-9)"),
    # opt-in B3_FLOOR=regex:tris lowers bake3d's per-object decimation floor (1500) for matching objects only (dense planting)
    ("    def cap_of(n, k): return max(FLOOR, k * base[n])",
     "    _FL = os.environ.get('B3_FLOOR', ''); _FLRX = re.compile(_FL.rsplit(':', 1)[0]) if _FL else None\n"
     "    _CS = [(re.compile(x.rsplit(':', 1)[0]), float(x.rsplit(':', 1)[1])) for x in os.environ.get('B3_CAPSCALE', '').split(';') if x]\n"
     "    def _csf(n): return next((f for r, f in _CS if r.search(n)), 1.0)      # B3_CAPSCALE='rx1:f1;rx2:f2' - first match wins\n"
     "    def cap_of(n, k): return max(float(_FL.rsplit(':', 1)[1]) if _FLRX and _FLRX.search(n) else FLOOR, k * base[n]) * _csf(n)"),
]
for old, new in PATCHES:
    assert old in src, f'bake3d.py changed: anchor {old!r} not found'
    src = src.replace(old, new, 1)
# grade: every blend bake3d opens gets the v8 camera white balance before anything is baked / saved
ANCHOR = 'from mathutils import Vector, Matrix\n'
assert ANCHOR in src and src.count('bpy.ops.wm.open_mainfile(') >= 1
src = src.replace('bpy.ops.wm.open_mainfile(', '_open_graded(')
src = src.replace(ANCHOR, ANCHOR + f"""
def _open_graded(*a, **k):
    r = bpy.ops.wm.open_mainfile(*a, **k); vs = bpy.context.scene.view_settings
    vs.use_white_balance = True; vs.white_balance_temperature = {WB}
    _fp = k.get('filepath', a[0] if a else '')
    if {DECIMATE!r} and os.path.abspath(_fp) == os.path.abspath({BLEND!r}):
        _decimate()
    return r

def _decimate():
    # opt-in (env DECIMATE=regex:ratio[;regex:ratio]): collapse-decimate matching meshes of the SOURCE blend in memory before prep
    # (modifier stack evaluated, then the decimated copy replaces the mesh); the .blend on disk is never written
    import re as _re
    dg = bpy.context.evaluated_depsgraph_get()
    for spec in {DECIMATE!r}.split(';'):
        rx, ratio = spec.rsplit(':', 1); rx = _re.compile(rx); ratio = float(ratio)
        for o in [o for o in bpy.data.objects if o.type == 'MESH' and rx.search(o.name)]:
            n0 = sum(len(p.vertices) - 2 for p in o.data.polygons)
            m = o.modifiers.new('_b3_decimate', 'DECIMATE'); m.decimate_type = 'COLLAPSE'; m.ratio = ratio; m.use_collapse_triangulate = True
            dg.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data = me
            print(f'  decimate {{o.name}}: {{n0}} -> {{sum(len(p.vertices) - 2 for p in me.polygons)}} tris (ratio {{ratio}})', flush=True)
""", 1)
sys.path.insert(0, os.path.join(REPO, 'scene'))          # bake3d imports detglass (scene/detglass.py); its own S is the repo root here
sys.argv = [BAKE] + sys.argv[1:]
exec(compile(src, BAKE, 'exec'), {'__name__': '__main__', '__file__': BAKE})
