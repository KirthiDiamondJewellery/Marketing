"""v8 WALLFIX: bring the scene's walls and openings in line with the architect's working drawing WD-04, and re-plan the master suite.

    import v8_wallfix; v8_wallfix.apply()                 # on the open blend
    python3 v8_wallfix.py in.blend out.blend               # CLI (never overwrites in.blend)

Source of truth: WD-04 (plans/working-drawing.pdf). The corrected plan data is out/plan_corrected.json (built from out/plan.json by
v8/wallcheck/work/make_corrected.py; every change is listed in its 'v8_corrections'). This module diffs plan.json against plan_corrected.json
wall by wall and, in the open scene:
  1. FALSE / SHRUNK openings: deletes the old opening piece (frame, glass, sill, lining, leaf) plus any dressing that belonged to it
     (curtains, blinds, window cushions), found by bounding-box overlap with the opening, not just by name; then fills the hole with a solid
     wall block whose faces copy the material of the coplanar wall plaster around it (object-space box projection = no seam).
  2. NEW / ENLARGED openings (W2, V, moved V1, wider doors, every door and French-door head raised to the 2.40 m beam bottom of the
     WD-04 schedule): cuts the wall with an exact boolean, re-materials the reveals, trims skirting that ran across, and builds the new
     door / window / vent / slider with mods/doors.py (same parts and materials as every other opening in the flat).
  3. Structural solids from WD-04 that show in the rooms or outside (RCC blocks, piers, nibs, ducts, ledges): solid wall-coloured blocks.
  4. MASTER SUITE re-plan (client: "the bed would be facing towards the door; there is no large window"): the south wall is now solid;
     the bed's headboard sits on it, facing north to door D. The walk-in wardrobe is rebuilt west of a new arched partition, entered on
     the D1 axis, with W2 lighting its dressing end.
  5. M10 Bedroom 3 alcove: wall 31 stops at x 7.383, pier 42 + wall 41 + wall 30 extension are built as one wall solid in the Walls frame,
     the old segment is cut out of 'Walls' in the same boolean, 'Floor Bedroom 3' and 'Ceilings' are extended into the alcove (no skirting:
     the skirting package runs later; the rooms package moves wardrobe #143 into the alcove). Clashes are logged in checks[m10_clashes].
Every object this module creates is named 'v8_wallfix ...'; removed / moved / created names are logged to mods/v8_wallfix.json.

PORTABLE (cloud helpers have only the repo: scene/mods + scene/tools, plans/ - no S/assets): plans are found in S/out or ../plans
(V8_PLAN0 / V8_PLAN1 override), the log goes to V8_LOGF if set. Without S/assets/tex (or with V8_NO_ASSETS=1) every PBR texture material
that is not already in the blend is a copy of a scene material with the same role (plaster / teak / brass / stone) or a procedural
Principled of the same colour, helper modules read no surface manifest and write generated pattern images to the temp dir; every fallback
is listed in LOG['notes']. Idempotent: scene['v8_wallfix_applied'] (+ 'v8_wallfix_m10'; an older v8 scene gets only the alcove)."""
import bpy, bmesh, math, os, sys, json
import numpy as np
from mathutils import Vector, Matrix

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path: sys.path.insert(0, _HERE)
S = os.path.dirname(_HERE)
REPO = os.path.dirname(S)
# ---- portability: the mod also runs from the repo copy (scene/mods) where there is NO S/assets folder (textures, tools).
#      V8_NO_ASSETS=1 forces that path even when the folder exists (test); V8_ASSETS=<dir> points at another assets folder.
def _env_on(k): return os.environ.get(k, '').strip().lower() not in ('', '0', 'false', 'no', 'off')
NO_ASSETS_ENV = _env_on('V8_NO_ASSETS')
ASSETS_DIR = os.environ.get('V8_ASSETS') or os.path.join(S, 'assets')
HAVE_ASSETS = (not NO_ASSETS_ENV) and os.path.isdir(os.path.join(ASSETS_DIR, 'tex'))
_PORT_NOTES = []
_TOOLS = os.path.join(ASSETS_DIR, 'tools')
for _p in (os.path.join(S, 'tools'), _TOOLS):          # repo layout keeps the tools in scene/tools; assets/tools wins when present
    if os.path.isdir(_p) and _p not in sys.path: sys.path.insert(0, _p)
try:
    import pbr as _pbr_mod                               # common.py does 'from pbr import pbr_material' at import time
except Exception as _e:
    import types
    _pbr_mod = types.ModuleType('pbr')
    def _no_pbr(name, tex_id, *a, **kw): raise FileNotFoundError(f'pbr tools not available (texture set {tex_id})')
    _pbr_mod.pbr_material = _no_pbr; sys.modules['pbr'] = _pbr_mod
    _PORT_NOTES.append(f'portable: pbr tools not importable ({_e!r:.80}); every PBR texture material falls back')
import common as C
_C_PBR = C.pbr
if not HAVE_ASSETS:
    _PORT_NOTES.append('portable: ' + ('V8_NO_ASSETS=1' if NO_ASSETS_ENV else f'no assets folder at {ASSETS_DIR}') + ' -> texture/tool fallbacks active')

def _find(env, *cands):
    p = os.environ.get(env)
    if p and os.path.exists(p): return p
    return next((c for c in cands if os.path.exists(c)), cands[0])

PFX = 'v8_wallfix '
PLAN0 = _find('V8_PLAN0', os.path.join(S, 'out', 'plan.json'), os.path.join(REPO, 'plans', 'plan.json'), os.path.join(S, 'plan.json'))
PLAN1 = _find('V8_PLAN1', os.path.join(S, 'out', 'plan_corrected.json'), os.path.join(REPO, 'plans', 'corrected', 'plan_corrected.json'))
LOGF = os.environ.get('V8_LOGF') or os.path.join(_HERE, 'v8_wallfix.json')
H = 2.9
LOG = {'package': 'v8_wallfix', 'removed': [], 'moved': [], 'created': [], 'infill': [], 'cuts': [], 'openings_built': [], 'notes': list(_PORT_NOTES), 'checks': [], 'm10': {}}

# ================================================================================================ portable materials / module patching
# role -> (keywords in the texture id or material name, existing materials to reuse (copied under the requested name), procedural base colour, roughness, metallic)
_ROLES = (
    ('plaster', ('stucco', 'plaster', 'limewash', 'paint', 'concrete', 'wall'), ('Master limewash sand', 'Walls plaster', 'Plaster neutral', 'Plaster Paint Master Bedroom', 'Baths sand plaster'), '#d8cbb6', 0.85, 0.0),
    ('teak', ('teak', 'veneer', 'wood', 'plank', 'beam', 'oak', 'walnut'), ('Master teak', 'Beam teak aged', 'Door teak', 'Baths teak', 'Kitchen teak', 'Wood teak', 'Decor wood teak uv'), '#6a4126', 0.55, 0.0),
    ('brass', ('brass', 'bronze', 'metal', 'copper', 'gold'), ('Antique brass', 'Decor brass aged', 'Lamp brass', 'Master aged brass', 'Storage brass'), '#b08a4a', 0.35, 1.0),
    ('stone', ('marble', 'stone', 'quartz', 'granite', 'terrazzo', 'kota', 'tile'), ('Baths cream marble floor', 'Baths beige stone wall', 'PBR Floor kota'), '#e3d8c6', 0.3, 0.0),
    ('fabric', ('fabric', 'linen', 'cotton', 'cloth', 'weave', 'rug', 'velvet', 'boucle', 'jute'), (), '#d9c9ae', 0.9, 0.0),
)
def _note(s):
    if s not in LOG['notes']: LOG['notes'].append(s); log(s)
def _fallback_material(name, tex_id, tint, why):
    key = f'{tex_id} {name}'.lower()
    role = next((r for r in _ROLES if any(k in key for k in r[1])), None)
    tl = C.col(tint) if tint is not None else None
    if role:
        src = next((bpy.data.materials[n] for n in role[2] if n in bpy.data.materials and n != name), None)
        if src is not None:
            m = src.copy(); m.name = name
            if tl is not None and m.use_nodes:
                mix = next((n for n in m.node_tree.nodes if n.bl_idname == 'ShaderNodeMix' and getattr(n, 'blend_type', '') == 'MULTIPLY' and n.data_type == 'RGBA'), None)
                if mix is not None and not mix.inputs[7].links: mix.inputs[7].default_value = (*tl[:3], 1)
                else:
                    p = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
                    if p is not None and not p.inputs['Base Color'].links: p.inputs['Base Color'].default_value = (*tl[:3], 1)
            _note(f"fallback material '{name}' ({tex_id}): copy of '{src.name}'{' re-tinted' if tl is not None else ''} [{why}]")
            return m
    colr = tl if tl is not None else C.col(role[3] if role else '#cfc4b4')
    m = C.mat(name, colr, role[4] if role else 0.6, role[5] if role else 0.0)
    if role and role[0] in ('plaster', 'fabric', 'stone'):
        try: C.add_bump(m, 300 if role[0] != 'fabric' else 400, 0.15)
        except Exception: pass
    _note(f"fallback material '{name}' ({tex_id}): procedural Principled {role[0] if role else 'generic'} [{why}]")
    return m
def safe_pbr(name, tex_id, tile=1.0, tint=None, **kw):
    """C.pbr that never crashes: existing material by name, else the texture set (only when the assets folder is there), else a fallback"""
    m = bpy.data.materials.get(name)
    if m: return m
    why = 'V8_NO_ASSETS=1' if NO_ASSETS_ENV else 'assets folder missing'
    if HAVE_ASSETS:
        before = set(bpy.data.materials.keys())
        try: return _C_PBR(name, tex_id, tile=tile, tint=tint, **kw)
        except Exception as e:
            why = f'texture set failed: {e!r:.90}'
            for k in set(bpy.data.materials.keys()) - before:
                try: bpy.data.materials.remove(bpy.data.materials[k])
                except Exception: pass
    return _fallback_material(name, tex_id, tint, why)
_PATCHED = {}
def _port_modules():
    """route every PBR loader of the helper modules through safe_pbr; without assets also hide the surface manifest and send generated
    pattern images to a temp folder (never create scene/assets/gen in the repo)"""
    import tempfile
    C.pbr = safe_pbr
    for mn in ('doors', 'soft', 'seating', 'decor', 'lamps', 'v5_master', 'casegoods', 'storage'):
        try: mod = __import__(mn)
        except Exception as e:
            if mn in ('doors', 'soft', 'seating', 'decor', 'lamps', 'v5_master'): _note(f'portable: helper module {mn} not importable: {e!r:.100}')
            continue
        if getattr(mod, 'pbr', None) is not None and mod.pbr is not safe_pbr: mod.pbr = safe_pbr
        if not HAVE_ASSETS and mn not in _PATCHED:
            if hasattr(mod, 'ASSETS'): mod.ASSETS = os.path.join(tempfile.gettempdir(), 'v8_wallfix_no_assets')
            if hasattr(mod, 'GEN'):
                mod.GEN = os.path.join(tempfile.gettempdir(), 'v8_wallfix_gen', mn)
                _note(f'portable: {mn}.GEN -> {mod.GEN} (generated pattern images, assets folder missing)')
            if callable(getattr(mod, 'surface', None)): mod.surface = lambda *a, **k: None
            if isinstance(getattr(mod, '_MAN', None), dict): mod._MAN.update(mtime='v8-no-assets', slots={})
            _PATCHED[mn] = True
    if not HAVE_ASSETS: C.ASSETS = os.path.join(tempfile.gettempdir(), 'v8_wallfix_no_assets')
def _try(label, fn, *a, **kw):
    """build a dressing piece; on any failure log it and return None (the room is still built)"""
    try: return fn(*a, **kw)
    except Exception as e:
        _note(f'skipped {label}: {e!r:.140}'); return None
DRESS = ('curtain', 'blind', 'chik', 'cushion', 'seat pad', 'valance', 'pelmet', 'roman', 'window seat', 'window ledge', 'sill')
PROTECT = ('Walls', 'Ceilings', 'Ceiling', 'Floor', 'Openings', 'Sun', 'Camera', 'World', 'Skirting')

def log(*a):
    s = ' '.join(str(x) for x in a); print('v8_wallfix:', s, flush=True)
def _new(o):
    LOG['created'].append(o.name); return o
def _coll(name):
    c = bpy.data.collections.get(name)
    if not c: c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c)
    return c
def _link(o, c):
    for u in list(o.users_collection): u.objects.unlink(o)
    c.objects.link(o)
    for ch in o.children: _link(ch, c)
def _remove_family(root, why):
    fam = C.family(root)
    for o in reversed(fam):
        LOG['removed'].append(f'{o.name}  [{why}]')
        bpy.data.objects.remove(o)
    return len(fam)
def _wbox(o):
    cs = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return Vector((min(c.x for c in cs), min(c.y for c in cs), min(c.z for c in cs))), Vector((max(c.x for c in cs), max(c.y for c in cs), max(c.z for c in cs)))
def _fam_box(root):
    ms = [q for q in C.family(root) if q.type in ('MESH', 'CURVE')]
    if not ms: return None
    pts = []
    for q in ms:
        lo, hi = _wbox(q); pts += [lo, hi]
    return Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))), Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
def _top(o):
    while o.parent: o = o.parent
    return o

# ================================================================================================ wall frames
def wall_frame(w):
    """(axis, t0, t1): across-the-wall extent; u = world x (axis x) or world y (axis y)"""
    x0, y0, x1, y1 = w['rect']
    return (w['axis'], y0, y1) if w['axis'] == 'x' else (w['axis'], x0, x1)
def u_range(w):
    x0, y0, x1, y1 = w['rect']; return (x0, x1) if w['axis'] == 'x' else (y0, y1)
def oreg(o):
    """opening region (u0, u1, z0, z1)"""
    a, b = o['a'], o['b']; z0 = 0.0 if o['type'] in ('door', 'slide', 'open') else float(o.get('sill') or 0.9)
    z1 = float(o.get('head') or (2.1 if o['type'] == 'door' else 2.3))
    return (min(a, b), max(a, b), z0, z1)
def okey(o):
    return (o['type'], round(o['a'], 4), round(o['b'], 4), round(float(o.get('sill') or 0), 3), round(float(o.get('head') or 0), 3), o.get('hinge'), o.get('swing'), bool(o.get('entry')))
def rect_minus(r, others):
    """(u0,u1,z0,z1) minus a list of rects -> list of disjoint rects (grid decomposition, merged along u)"""
    us = sorted({r[0], r[1]} | {v for o in others for v in (o[0], o[1]) if r[0] < v < r[1]})
    zs = sorted({r[2], r[3]} | {v for o in others for v in (o[2], o[3]) if r[2] < v < r[3]})
    cells = []
    for i in range(len(zs) - 1):
        za, zb = zs[i], zs[i + 1]; run = None
        for j in range(len(us) - 1):
            ua, ub = us[j], us[j + 1]; cu, cz = (ua + ub) / 2, (za + zb) / 2
            inside = any(o[0] - 1e-6 <= cu <= o[1] + 1e-6 and o[2] - 1e-6 <= cz <= o[3] + 1e-6 for o in others)
            if not inside:
                run = [run[0], ub] if run and abs(run[1] - ua) < 1e-9 else [ua, ub]
                if not cells or cells[-1][:2] != run or True: pass
            else:
                if run: cells.append((run[0], run[1], za, zb)); run = None
        if run: cells.append((run[0], run[1], za, zb))
    return [c for c in cells if c[1] - c[0] > 0.004 and c[3] - c[2] > 0.004]
def world_box(axis, t0, t1, u0, u1, z0, z1):
    return ((u0, t0, z0), (u1, t1, z1)) if axis == 'x' else ((t0, u0, z0), (t1, u1, z1))

def diff_plans(P0, P1):
    """per original wall index: removed old openings, added new openings, infill rects, cut rects"""
    out = []
    for wi, w0 in enumerate(P0['walls']):
        w1 = P1['walls'][wi]; old = list(w0['openings']); new = list(w1['openings'])
        ok = {okey(o) for o in new}; nk = {okey(o) for o in old}
        rem = [o for o in old if okey(o) not in ok]; add = [o for o in new if okey(o) not in nk]
        if not rem and not add: continue
        R_old = [oreg(o) for o in old]; R_new = [oreg(o) for o in new]
        infill = [c for o in rem for c in rect_minus(oreg(o), R_new)]
        cut = [c for o in add for c in rect_minus(oreg(o), R_old)]
        # Z3: a removed window that becomes an open grille keeps its hole
        for g in w1.get('v8_grilles', []):
            gr = (min(g['a'], g['b']), max(g['a'], g['b']), g['sill'], g['head'])
            infill = [c for f in infill for c in rect_minus(f, [gr])]
        out.append(dict(wi=wi, wall=w0, wall1=w1, rem=rem, add=add, infill=infill, cut=cut))
    return out

# ================================================================================================ wall plaster sampling
class WallIndex:
    """faces of the Walls object (world space), for material look-ups"""
    def __init__(self, w):
        self.w = w; me = w.data; mw = w.matrix_world; n3 = mw.to_3x3()
        self.mats = list(me.materials); N = len(me.polygons)
        c = np.zeros(N * 3); me.polygons.foreach_get('center', c); c = c.reshape(-1, 3)
        nn = np.zeros(N * 3); me.polygons.foreach_get('normal', nn); nn = nn.reshape(-1, 3)
        ar = np.zeros(N); me.polygons.foreach_get('area', ar); mi = np.zeros(N, int); me.polygons.foreach_get('material_index', mi)
        M = np.array(mw); self.c = c @ M[:3, :3].T + M[:3, 3]; R = np.array(n3); self.n = nn @ R.T
        self.n /= np.maximum(1e-9, np.linalg.norm(self.n, axis=1))[:, None]; self.a = ar; self.mi = mi
    def material_at(self, p, nrm, plane_tol=0.004, radius=1.2):
        """material of the nearest wall face lying in the plane through p with normal nrm"""
        p = np.array(p); nrm = np.array(nrm) / np.linalg.norm(nrm)
        ok = (self.n @ nrm > 0.98) & (np.abs((self.c - p) @ nrm) < plane_tol)
        d = np.linalg.norm(self.c - p, axis=1); ok &= d < radius
        if not ok.any():
            ok = (self.n @ nrm > 0.98) & (np.abs((self.c - p) @ nrm) < 0.06) & (d < radius * 2)
        if not ok.any(): return None
        i = np.where(ok)[0][np.argmin(d[ok])]; m = self.mats[self.mi[i]] if self.mi[i] < len(self.mats) else None
        return m

def _box_mesh(name, lo, hi, face_mats, bevel=0.0):
    """axis-aligned box in WORLD coordinates (identity object), faces: -x,+x,-y,+y,-z,+z -> materials face_mats (list of 6)"""
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    V = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    F = [(0, 4, 7, 3), (1, 2, 6, 5), (0, 1, 5, 4), (3, 7, 6, 2), (0, 3, 2, 1), (4, 5, 6, 7)]
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.update()
    uniq = []
    for m in face_mats:
        if m is not None and m not in uniq: uniq.append(m)
    for m in uniq: me.materials.append(m)
    for i, p in enumerate(me.polygons): p.material_index = uniq.index(face_mats[i]) if face_mats[i] in uniq else 0
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    if bevel > 0:
        m = o.modifiers.new('bev', 'BEVEL'); m.width = bevel; m.segments = 2; m.limit_method = 'ANGLE'; m.angle_limit = math.radians(40)
    return o

def _faces_mats(WI, lo, hi, room_mat=None):
    """per box face, the material of the coplanar wall plaster (fallback: room_mat / nearest)"""
    (x0, y0, z0), (x1, y1, z1) = lo, hi; cx, cy, cz = (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2
    probes = [((x0, cy, cz), (-1, 0, 0)), ((x1, cy, cz), (1, 0, 0)), ((cx, y0, cz), (0, -1, 0)), ((cx, y1, cz), (0, 1, 0)), ((cx, cy, z0), (0, 0, -1)), ((cx, cy, z1), (0, 0, 1))]
    out = []
    for p, n in probes:
        m = WI.material_at(p, n)
        out.append(m if m is not None else room_mat)
    fb = next((m for m in out if m is not None), None)
    return [m if m is not None else fb for m in out]

# ================================================================================================ opening pieces in the scene
def _pieces_on_wall(w):
    r = [round(v, 3) for v in w['rect']]; out = []
    for o in bpy.data.objects:
        if o.type == 'EMPTY' and 'opening' in o.keys() and 'wall_rect' in o.keys():
            if [round(v, 3) for v in o['wall_rect']] == r: out.append(o)
    return out
def _piece_for(w, op):
    ax = w['axis']; u0, u1, _, _ = oreg(op); best = None
    for p in _pieces_on_wall(w):
        u = p.location.x if ax == 'x' else p.location.y
        if p.get('opening') == op['type'] and u0 - 0.02 <= u <= u1 + 0.02:
            d = abs(u - (u0 + u1) / 2)
            if best is None or d < best[0]: best = (d, p)
    return best[1] if best else None

def _remove_dressing(w, reg, why, extra_names=()):
    """curtains / blinds / cushions / sills that dressed an opening that no longer exists (bbox overlap + name keywords)"""
    ax, t0, t1 = wall_frame(w); u0, u1, z0, z1 = reg; n = 0
    lo_ = Vector(world_box(ax, t0 - 0.45, t1 + 0.45, u0 - 0.65, u1 + 0.65, z0 - 0.25, z1 + 0.45)[0]); hi_ = Vector(world_box(ax, t0 - 0.45, t1 + 0.45, u0 - 0.65, u1 + 0.65, z0 - 0.25, z1 + 0.45)[1])
    root_names = sorted({_top(o).name for o in bpy.data.objects if o.type in ('MESH', 'CURVE', 'EMPTY')})
    for rn in root_names:                    # names, re-got each time: a removed family must not leave dead refs behind (ReferenceError)
        r = bpy.data.objects.get(rn)
        if r is None: continue
        nm = r.name.lower()
        if any(nm.startswith(p.lower()) for p in PROTECT) or r.name.startswith(PFX): continue
        if not (any(k in nm for k in DRESS) or r.name in extra_names): continue
        b = _fam_box(r)
        if not b: continue
        lo, hi = b
        if hi.x - lo.x > 6 or hi.y - lo.y > 6: continue
        c = (lo + hi) / 2
        if lo_.x <= c.x <= hi_.x and lo_.y <= c.y <= hi_.y and hi.z > z0 - 0.3 and lo.z < z1 + 0.5:
            n += _remove_family(r, why)
    return n

# ================================================================================================ wall surgery
def _dedupe_slots(o):
    """merge duplicate material slots (v5 Walls has 'Baths beige stone wall' and 'Plaster Paint Family Lounge' twice). The exact boolean with
    material_mode TRANSFER collapses duplicates without remapping the face indices, which shifted every face after the first duplicate by one
    or two slots (Bed 3 plaster -> 'Exposed brick', ...). Remap the faces to the first slot of each material, then rebuild the slot list."""
    me = o.data; mats = list(me.materials); uniq, remap = [], []
    for m in mats:
        if m in uniq: remap.append(uniq.index(m))
        else: uniq.append(m); remap.append(len(uniq) - 1)
    if len(uniq) == len(mats): return 0
    N = len(me.polygons); mi = np.zeros(N, dtype=np.int32); me.polygons.foreach_get('material_index', mi)
    rm = np.array(remap, dtype=np.int32); new = rm[np.clip(mi, 0, len(rm) - 1)]
    names0 = [mats[i].name if mats[i] else None for i in np.clip(mi, 0, len(mats) - 1)]
    me.materials.clear()
    for m in uniq: me.materials.append(m)
    me.polygons.foreach_set('material_index', new); me.update()
    names1 = [uniq[i].name if uniq[i] else None for i in new]
    assert names0 == names1, 'material slot de-duplication changed a face material'
    _note(f'{o.name}: {len(mats) - len(uniq)} duplicate material slots merged before the boolean ({len(mats)} -> {len(uniq)})')
    return len(mats) - len(uniq)

def _cut_walls(cuts, WI):
    """exact boolean: cut every (world lo, hi, reveal material) box out of the Walls object"""
    w = bpy.data.objects.get('Walls')
    if not w or not cuts: return 0
    _dedupe_slots(w)
    names_before = [m.name if m else None for m in w.data.materials]
    rev_mats = []
    bm = bmesh.new()
    for lo, hi, m in cuts:
        k = len(rev_mats); rev_mats.append(m)
        g = bmesh.ops.create_cube(bm, size=1.0)['verts']
        for v in g:
            v.co = Vector((lo[0] if v.co.x < 0 else hi[0], lo[1] if v.co.y < 0 else hi[1], lo[2] if v.co.z < 0 else hi[2]))
        for f in {f for v in g for f in v.link_faces}: f.material_index = k
    me = bpy.data.meshes.new(PFX + 'cutter'); bm.to_mesh(me); bm.free()
    for m in rev_mats: me.materials.append(m)
    cutter = bpy.data.objects.new(PFX + 'cutter', me); bpy.context.scene.collection.objects.link(cutter)
    cutter.matrix_world = Matrix(); cutter.hide_render = True
    winv = w.matrix_world.inverted(); cutter.data.transform(winv); cutter.matrix_world = w.matrix_world.copy()
    nf0 = len(w.data.polygons)
    mod = w.modifiers.new('v8_wallfix cut', 'BOOLEAN'); mod.operation = 'DIFFERENCE'; mod.solver = 'EXACT'; mod.object = cutter
    try: mod.material_mode = 'TRANSFER'
    except Exception: pass
    try: mod.use_hole_tolerant = True
    except Exception: pass
    dg = bpy.context.evaluated_depsgraph_get(); new = bpy.data.meshes.new_from_object(w.evaluated_get(dg), depsgraph=dg)
    w.modifiers.remove(mod); old = w.data; w.data = new
    if old.users == 0: bpy.data.meshes.remove(old)
    bpy.data.objects.remove(cutter); bpy.data.meshes.remove(me)
    after = [m.name if m else None for m in w.data.materials]
    if after[:len(names_before)] != names_before:
        _note(f'WARNING Walls material slots changed order in the boolean: {names_before} -> {after}')
    mi = np.zeros(len(w.data.polygons), dtype=np.int32); w.data.polygons.foreach_get('material_index', mi)
    if len(mi) and mi.max() >= len(after): _note(f'WARNING Walls face material index {mi.max()} >= {len(after)} slots after the boolean')
    log('walls cut:', len(cuts), 'boxes, faces', nf0, '->', len(w.data.polygons))
    return len(cuts)

def _trim_by_name(boxes, keys=('skirting',)):
    """delete the parts of skirting meshes that now run through a cut (door / slider widened) and cap the cut ends"""
    n = 0
    for o in list(bpy.data.objects):
        if o.type != 'MESH' or not any(k in o.name.lower() for k in keys): continue
        lo_o, hi_o = _wbox(o)
        hits = [(lo, hi) for lo, hi in boxes if hi[2] > 0.0 and lo[2] < 0.2 and all(lo[i] - 0.03 < hi_o[i] and hi[i] + 0.03 > lo_o[i] for i in range(3))]
        if not hits: continue
        mw = o.matrix_world; inv = mw.inverted(); bm = bmesh.new(); bm.from_mesh(o.data)
        for lo, hi in hits:
            ax = 0 if (hi[0] - lo[0]) > (hi[1] - lo[1]) else 1
            for val, sgn in ((lo[ax], 1), (hi[ax], -1)):
                pw = Vector((0, 0, 0)); pw[ax] = val; nw = Vector((0, 0, 0)); nw[ax] = 1.0
                pl = inv @ pw; nl = (inv.to_3x3().transposed().inverted() @ nw).normalized() if False else (mw.to_3x3().transposed() @ nw).normalized()
                bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=pl, plane_no=nl, clear_inner=False, clear_outer=False)
            kill = []
            for v in bm.verts:
                p = mw @ v.co
                if lo[ax] + 1e-4 < p[ax] < hi[ax] - 1e-4 and lo[1 - ax] - 0.06 < p[1 - ax] < hi[1 - ax] + 0.06 and p.z < 0.25: kill.append(v)
            if kill:
                bmesh.ops.delete(bm, geom=kill, context='VERTS'); n += 1
                edges = [e for e in bm.edges if e.is_boundary]
                try: bmesh.ops.holes_fill(bm, edges=edges, sides=0)
                except Exception: pass
        bm.to_mesh(o.data); bm.free(); o.data.update()
        LOG['notes'].append(f'skirting trimmed at a widened opening: {o.name}')
    return n

# ================================================================================================ building one opening (mirrors doors.build_openings)
# Doors whose leaf must open the other way (Dec 4: the utility/wet-kitchen leaf stood open into the utility and
# blocked the maid-room door approach, found by the fullheight door-swing check).
SWING_FLIP = {'Utility / Drying – Wet Kitchen', 'Wet Kitchen – Utility / Drying'}

def build_opening(plan, w, o, name_suffix='', park=None):
    import doors
    rooms = plan.get('rooms', [])
    def room_at(x, y):
        for r in rooms:
            for x0, y0, x1, y1 in r['rects']:
                if x0 - 1e-6 <= x <= x1 + 1e-6 and y0 - 1e-6 <= y <= y1 + 1e-6: return r
        return None
    short = lambda r: (r['name'].replace('Bedroom', 'Bed').replace('Bathroom', 'Bath') if r else 'outside')
    x0, y0, x1, y1 = w['rect']; ax = w['axis']; T = (y1 - y0) if ax == 'x' else (x1 - x0); tc = (y0 + y1) / 2 if ax == 'x' else (x0 + x1) / 2
    a, b = o['a'], o['b']; L = abs(b - a); m = (a + b) / 2; typ = o['type']
    loc = (m, tc) if ax == 'x' else (tc, m); rz = 0.0 if ax == 'x' else math.pi / 2; a_end = 1 if a > b else -1
    yw = Vector((0, 1)) if ax == 'x' else Vector((-1, 0))
    rp = room_at(loc[0] + yw.x * (T / 2 + 0.12), loc[1] + yw.y * (T / 2 + 0.12)); rm = room_at(loc[0] - yw.x * (T / 2 + 0.12), loc[1] - yw.y * (T / 2 + 0.12))
    outdoor = lambda r: r is None or r.get('outdoor'); ext = 0 if outdoor(rp) == outdoor(rm) else (1 if outdoor(rp) else -1)
    label = '%s – %s' % tuple(sorted((short(rp), short(rm)), key=lambda s: s == 'outside'))
    hard = lambda r: r is None or r.get('outdoor') or r.get('floor') not in ('oak',)
    nm = PFX + {'door': 'Door ', 'win': 'Window ', 'vent': 'Vent ', 'slide': 'Sliding door ', 'open': 'Threshold '}[typ] + label + name_suffix
    if typ == 'door' and label in SWING_FLIP and bpy.context.scene.get('v8_walkin_pantry_moved'):
        LOG['notes'].append(f'skipped {nm}: v8_walkin_pantry already moved and restyled this door (run v8_wallfix BEFORE v7/v8 kitchen modules)'); return None
    if typ == 'door':
        piece = doors.make_door(nm, L, T, hinge=a_end if o.get('hinge') == 'a' else -a_end, swing=-(o.get('swing') or 1) * (-1 if label in SWING_FLIP else 1), entry=bool(o.get('entry')),
                                head=o.get('head') or 2.1, threshold='stone' if hard(rp) or hard(rm) else 'wood')
    elif typ == 'win':
        piece = doors.make_window(nm, L, (o.get('head') or 2.1) - (o.get('sill') or 0.9), lights=1 if L < 0.8 else None); piece.location.z = o.get('sill') or 0.9
    elif typ == 'vent':
        piece = doors.make_vent(nm, L, (o.get('head') or 2.3) - (o.get('sill') or 1.85), ext or 1); piece.location.z = o.get('sill') or 1.85
    elif typ == 'slide':
        piece = doors.make_sliding_door(nm, L, T, o.get('head') or 2.3, park=park if park is not None else a_end, track=1, exterior=ext, sill=True)
    else:
        piece = doors.make_threshold(nm, L, T, 'stone' if hard(rp) or hard(rm) else 'wood')
    piece.location.x, piece.location.y = loc; piece.rotation_euler = (0, 0, rz)
    piece['opening'] = typ; piece['wall_rect'] = list(w['rect']); piece['v8'] = o.get('tag') or ''
    op_root = bpy.data.objects.get('Openings')
    if op_root:
        mw = piece.matrix_world.copy(); piece.parent = op_root; piece.matrix_parent_inverse = op_root.matrix_world.inverted()
    for q in C.family(piece): LOG['created'].append(q.name)
    LOG['openings_built'].append(dict(name=piece.name, type=typ, a=a, b=b, sill=o.get('sill'), head=o.get('head'), tag=o.get('tag')))
    try:
        col = next(iter(op_root.users_collection)) if op_root else None
        if col: _link(piece, col)
    except Exception: pass
    return piece

def _grille(w, g, WI):
    """Z3: open drying-yard edge - a slim antique-bronze MS grille (vertical bars + two rails) in the old window hole, over the 1.0 m parapet"""
    ax, t0, t1 = wall_frame(w); u0, u1 = min(g['a'], g['b']), max(g['a'], g['b']); z0, z1 = g['sill'], g['head']; tc = (t0 + t1) / 2
    import v5_master as VM
    mb = VM.MB(); L = u1 - u0; n = max(2, int(L / 0.11))
    bar = 0.016
    for k in range(1, n):
        u = u0 + L * k / n; p = (u, tc, (z0 + z1) / 2) if ax == 'x' else (tc, u, (z0 + z1) / 2)
        mb.box((bar, bar, z1 - z0) if True else None, p, 0, bevel=0.002)
    for z in (z0 + 0.02, z1 - 0.02, (z0 + z1) / 2):
        p = ((u0 + u1) / 2, tc, z) if ax == 'x' else (tc, (u0 + u1) / 2, z)
        mb.box((L, 0.03, 0.03) if ax == 'x' else (0.03, L, 0.03), p, 0, bevel=0.003)
    metal = C.mat('Grille antique bronze', '#3d3027', 0.45, 0.85)
    o = mb.build(PFX + 'Utility – drying-yard grille (Z3)', [metal]); _new(o)
    return o

# ================================================================================================ structural solids
SCENE_SOLIDS = {'MZ-03', 'MZ-09', 'MZ-12', 'NW-5/M2', 'M6d', 'M11', 'Z7'}   # M8 / M2d (bath3 duct) need the bath3 re-plan first
def _old_wall_boxes(P0):
    return [w['rect'] for w in P0['walls']]
def _rect_minus2(r, others):
    """2D rect (x0,y0,x1,y1) minus others"""
    return [(c[0], c[2], c[1], c[3]) for c in rect_minus((r[0], r[2], r[1], r[3]), [(o[0], o[2], o[1], o[3]) for o in others])]
def build_solids(P0, P1, WI, room_mats):
    made = []
    olds = _old_wall_boxes(P0)
    jobs = [(s['id'], s['rect'], s.get('z0', 0.0), s.get('z1', H), s['kind'], s.get('room', '')) for s in P1.get('v8_solids', []) if s['id'] in SCENE_SOLIDS]
    # new full-height wall pieces that add volume (columns / stubs / internal walls)
    for i, w in enumerate(P1['walls'][len(P0['walls']):]):
        if w.get('v8') in ('NW-1', 'M6/M3z', 'Z4-2', 'Z4-4', 'Z4-3/Z4'):
            jobs.append((w['v8'], w['rect'], 0.0, H, w.get('note', 'wall'), ''))
    for fid, r, z0, z1, kind, room in jobs:
        parts = _rect_minus2(r, olds)
        for k, (x0, y0, x1, y1) in enumerate(parts):
            if x1 - x0 < 0.01 or y1 - y0 < 0.01: continue
            lo, hi = (x0, y0, z0), (x1, y1, z1)
            fm = _faces_mats(WI, lo, hi)
            # faces that do not touch a wall plane: use the plaster of the room they face
            for fi, (p, n) in enumerate(((((x0 - 0.06), (y0 + y1) / 2), (-1, 0)), (((x1 + 0.06), (y0 + y1) / 2), (1, 0)), (((x0 + x1) / 2, y0 - 0.06), (0, -1)), (((x0 + x1) / 2, y1 + 0.06), (0, 1)))):
                rm = room_mats(p[0], p[1])
                if rm is not None and fm[fi] is None or (rm is not None and WI.material_at((p[0] - n[0] * 0.06, p[1] - n[1] * 0.06, 1.2), (n[0], n[1], 0), plane_tol=0.003) is None):
                    fm[fi] = rm
            o = _box_mesh(f'{PFX}{fid} {kind[:40]} {k + 1}', lo, hi, fm, bevel=0.004)
            o['v8_solid'] = fid; _new(o); made.append(o)
    return made

# ================================================================================================ master suite constants (plan frame = scene frame)
ROOM = 'Master Bedroom'; WIN = 'Master Walk-in'
X0, XE, YN, YS = -4.819, 1.031, -5.4625, -9.1125
XC = 0.981                               # face of the RCC column north of FD1 (MZ-12)
NIB = (0.64, -9.0125)                    # SE RCC nib: x 0.64..1.031, y YS..-9.0125
BLK = (-3.469, -5.6125)                  # NW RCC block: x X0..-3.469, y -5.6125..YN (MZ-09)
PX0, PX1 = -2.80, -2.70                  # new arched partition walk-in | bedroom
AY0, AY1 = -6.4125, -5.6125              # arch opening, on the D1 axis
ASPR, AW = 2.00, 0.80                    # arch springing, clear width (crown 2.40 = door head)
BX = -0.90                               # bed axis
BED_W, BED_L = 2.04, 2.19
NSW, NSD, NSH, NSG = 0.40, 0.40, 0.58, 0.02
PANEL_T = 0.036                          # cane headboard panel depth
JY = -6.51                               # walk-in joinery starts south of the arch / D1
HX0, HX1 = -3.38, PX0                    # hanging run (0.58 deep, against the partition)
WX0, WX1 = X0, -4.369                    # drawers + shelves run (0.45 deep, west wall)
W2C = -3.919                             # W2 centre

def _mats():
    import v5_master as VM
    M = VM._materials(); return M

def _master_clear():
    """remove the v5 master-suite pieces the re-plan replaces (walk-in, arch, niche, skirting, blinds, bedside lamps)"""
    n = 0; kill_prefix = [WIN + ' – ']
    kill = [f'{ROOM} – terracotta arch panel', f'{ROOM} – teak skirting', f'{ROOM} – chik blinds', f'{ROOM} – Bedside lamp W', f'{ROOM} – Bedside lamp E',
            f'{ROOM} – Bedside lamp W light', f'{ROOM} – Bedside lamp E light', f'{ROOM} – ceiling spot', f'{ROOM} – carving spot']
    names = [o.name for o in bpy.data.objects]
    for nm in names:
        o = bpy.data.objects.get(nm)
        if o is None: continue
        if (any(nm.startswith(p) for p in kill_prefix) or nm in kill) and o.parent is None:
            n += _remove_family(o, 'master re-plan')
    # lights that lived in the removed lamps / walk-in
    for nm in [o.name for o in bpy.data.objects]:
        o = bpy.data.objects.get(nm)
        if o is None: continue
        if o.type == 'LIGHT' and (o.name.startswith(WIN) or o.name.startswith(f'{ROOM} – Bedside')):
            LOG['removed'].append(o.name + '  [master re-plan]'); bpy.data.objects.remove(o); n += 1
    log('master: removed', n, 'v5 pieces')

def _move(name, M, why):
    o = bpy.data.objects.get(name)
    if not o: LOG['notes'].append('missing ' + name); return None
    o.matrix_world = M @ o.matrix_world; LOG['moved'].append(f'{name}  [{why}]'); return o
def _place_root(name, loc, rz, why):
    o = bpy.data.objects.get(name)
    if not o: LOG['notes'].append('missing ' + name); return None
    o.location = loc; o.rotation_euler = (0, 0, rz); LOG['moved'].append(f'{name}  [{why}]'); return o

def _prism_xz(poly, y0, y1, name, material, bevel=0.004):
    """extrude a polygon in the (x, z) plane along y from y0 to y1"""
    bm = bmesh.new(); a = [bm.verts.new((x, y0, z)) for x, z in poly]; b = [bm.verts.new((x, y1, z)) for x, z in poly]; n = len(poly)
    bm.faces.new(a); bm.faces.new(b[::-1])
    for i in range(n): bm.faces.new((a[i], b[i], b[(i + 1) % n], a[(i + 1) % n]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); o = C.obj_from_bm(name, bm, material)
    if bevel:
        m = o.modifiers.new('bev', 'BEVEL'); m.width = bevel; m.segments = 2; m.limit_method = 'ANGLE'; m.angle_limit = math.radians(30); C.finish(o)
    C.smooth(o, 30); return o

def _architecture(M, col):
    import v5_master as VM
    out = []
    a = AW / 2; ayc = (AY0 + AY1) / 2
    # partition: south part, north nib, spandrel over the arch
    out.append(C.box(f'{PFX}{WIN} – partition south', (PX1 - PX0, AY0 - YS, H), ((PX0 + PX1) / 2, (YS + AY0) / 2, H / 2), M['sand'], bevel=0.003))
    out.append(C.box(f'{PFX}{WIN} – partition north nib', (PX1 - PX0, YN - AY1, H), ((PX0 + PX1) / 2, (AY1 + YN) / 2, H / 2), M['sand'], bevel=0.003))
    arc = [(ayc + a * math.cos(math.pi - math.pi * i / 24), ASPR + a * math.sin(math.pi - math.pi * i / 24)) for i in range(25)]
    out.append(VM._prism_yz([(AY0, H)] + arc + [(AY1, H)], PX0, PX1, f'{PFX}{WIN} – arch spandrel', M['sand'], bevel=0.003))
    out.append(VM._arch_ring(ayc, a, ASPR, -0.022, 0.0, PX0 - 0.012, PX1 + 0.012, f'{PFX}{WIN} – arch lining', M['teak'], 0.003))
    for xa, xb, s in ((PX1, PX1 + 0.022, 'bedroom face'), (PX0 - 0.022, PX0, 'walk-in face')):
        out.append(VM._arch_ring(ayc, a, ASPR, -0.022, 0.085, xa, xb, f'{PFX}{WIN} – arch architrave {s}', M['teak'], 0.005))
    # terracotta limewash arch niche behind the bed (frames bed + nightstands), now on the south wall
    pa = 1.47; ps = 2.56 - pa
    out.append(VM._prism_xz_panel(f'{PFX}{ROOM} – terracotta arch panel (south wall)', BX, pa, ps, YS - 0.0005, YS + 0.009, M['terra']))
    for o in out: _new(o); _link(o, col)
    return out

def _headboard_panel(M, col):
    """full-width teak headboard panel with woven-cane insets on the south wall (behind the bed and both nightstands), teak ledge on top"""
    import v5_master as VM
    x0, x1 = BX - 1.42, BX + 1.42; z1 = 1.36; y0 = YS + 0.009; y1 = y0 + PANEL_T; mb = VM.MB()
    st = 0.07; rail = 0.08; n = 5; bw = (x1 - x0 - (n + 1) * st) / n
    mb.box((x1 - x0, 0.012, z1), ((x0 + x1) / 2, y0 + 0.006, z1 / 2), 1, bevel=0.002)                 # teak back board
    for k in range(n + 1):
        xs = x0 + st / 2 + k * (bw + st); mb.box((st, PANEL_T - 0.012, z1 - 0.10), (xs, y0 + 0.012 + (PANEL_T - 0.012) / 2, 0.10 + (z1 - 0.10) / 2), 0, bevel=0.004)
    for zc, hh in ((0.10 + rail / 2, rail), (z1 - rail / 2 - 0.04, rail)):
        mb.box((x1 - x0, PANEL_T - 0.012, hh), ((x0 + x1) / 2, y0 + 0.012 + (PANEL_T - 0.012) / 2, zc), 0, bevel=0.004)
    mb.box((x1 - x0 + 0.03, PANEL_T + 0.015, 0.04), ((x0 + x1) / 2, y0 + (PANEL_T + 0.015) / 2, z1 - 0.02), 0, bevel=0.006)   # ledge cap
    mb.box((x1 - x0 - 0.01, PANEL_T - 0.016, 0.10), ((x0 + x1) / 2, y0 + 0.008 + (PANEL_T - 0.016) / 2, 0.05), 1, bevel=0.003)  # plinth
    for k in range(n):                                                                                  # cane insets, set back 8 mm
        xa = x0 + st + k * (bw + st); mb.box((bw + 0.004, 0.004, z1 - 0.10 - 2 * rail - 0.04 + 0.004), (xa + bw / 2, y0 + 0.018, 0.10 + rail + (z1 - 0.10 - 2 * rail - 0.04) / 2), 2)
    o = mb.build(f'{PFX}{ROOM} – teak and cane headboard panel', [M['teak'], M['teak_dark'], M['cane']], 40); _new(o); _link(o, col)
    return o, y1 + 0.015 + 0.006

def _skirting(M, col, runs, name):
    import v5_master as VM
    T, Hs = 0.012, 0.09; mb = VM.MB(); n = 0
    for ax, c, s, u0, u1 in runs:
        u0, u1 = min(u0, u1), max(u0, u1)
        if u1 - u0 < 0.03: continue
        L = u1 - u0; m = (u0 + u1) / 2; cc = c + s * T / 2
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=(L, T, Hs) if ax == 'x' else (T, L, Hs), verts=bm.verts)
        top = [e for e in bm.edges if all(v.co.z > 0 for v in e.verts) and all((v.co.y if ax == 'x' else v.co.x) * s > 0 for v in e.verts)]
        bmesh.ops.bevel(bm, geom=top, offset=0.005, segments=3, profile=0.5, affect='EDGES', clamp_overlap=True)
        mb.add_bm(bm, 0, Matrix.Translation((m, cc, Hs / 2) if ax == 'x' else (cc, m, Hs / 2))); n += 1
    o = mb.build(name, [M['teak']], 30); _new(o); _link(o, col); return o

def _joinery(M, col):
    """walk-in: hanging run on the partition, drawers + shelves on the west wall; both carcasses run to the ceiling with a top cupboard band
    (teak frame-and-panel doors, brass knobs, scribed crown) - no dust tops. Warm teak backs, LED strips in channels behind the lips."""
    import v5_master as VM
    rs = np.random.RandomState(21)
    palette = [('#efe6d6', 'linen'), ('#d9c2a0', 'linen'), ('#b45a36', 'cotton'), ('#c8642a', 'linen'), ('#5a6a38', 'linen'), ('#2b3f63', 'cotton'),
               ('#f6f2ea', 'cotton'), ('#8a3b22', 'velvet'), ('#c9a27e', 'cotton'), ('#3f4a2a', 'linen'), ('#e7d6bd', 'cotton'), ('#7a2e3a', 'velvet')]
    cloth = [VM._cloth(c, f) for c, f in palette]
    base = [M['teak'], M['teak_dark'], M['brass'], M['shadow']]
    out = []; t = 0.022; ZB = 2.32
    def top_band(mb, xa, xb, ya, yb, front_x, sgn):
        """cupboard band z ZB..H: carcass box + 2 doors per bay with an 8 mm shadow gap, knobs, crown fillet scribed to the ceiling"""
        mb.box((xb - xa, ya - yb, t), ((xa + xb) / 2, (ya + yb) / 2, ZB + t / 2), 0, bevel=0.003)
        L = ya - yb; nd = max(2, int(round(L / 0.5))); dw = L / nd
        for k in range(nd):
            yc = ya - dw * (k + 0.5)
            mb.box((0.02, dw - 0.006, H - ZB - 0.05), (front_x + sgn * 0.01, yc, ZB + 0.008 + (H - ZB - 0.05) / 2), 0, bevel=0.003)
            mb.box((0.008, dw - 0.10, H - ZB - 0.17), (front_x + sgn * 0.022, yc, ZB + 0.008 + (H - ZB - 0.05) / 2), 1, bevel=0.002)     # raised panel
            ky = yc + (dw / 2 - 0.05) * (1 if k % 2 == 0 else -1)
            mb.sphere(0.012, (front_x + sgn * 0.034, ky, ZB + 0.10), 2, seg=12)
        mb.box((0.03, L + 0.01, 0.045), (front_x + sgn * 0.005, (ya + yb) / 2, H - 0.0225), 0, bevel=0.004)             # crown / scribe
    # ---------------- hanging run (front faces -x at HX0)
    mb = VM.MB(); HY0, HY1 = JY, YS + 0.004; xc = (HX0 + HX1) / 2; ydiv = (HY0 + HY1) / 2 + 0.25
    for yy in (HY0 - t / 2, ydiv, HY1 + t / 2): mb.box((HX1 - HX0, t, ZB), (xc, yy, ZB / 2), 0, bevel=0.004)
    mb.box((0.012, HY0 - HY1, ZB), (HX1 - 0.006, (HY0 + HY1) / 2, ZB / 2), 1, bevel=0.002)                               # warm teak back
    mb.box((HX1 - HX0 - 0.03, HY0 - HY1 - 0.01, 0.08), (xc + 0.015, (HY0 + HY1) / 2, 0.04), 3, bevel=0.002)             # recessed plinth
    mb.box((HX1 - HX0, HY0 - HY1, t), (xc, (HY0 + HY1) / 2, 0.08 + t / 2), 0, bevel=0.003)
    for (ya, yb), zs in (((HY0 - t, ydiv + t / 2), (2.08,)), ((ydiv - t / 2, HY1 + t), (2.08, 1.08))):
        for zr in zs: mb.cyl(0.0125, (ya - yb) - 0.002, (xc, (ya + yb) / 2, zr), 2, axis='Y', seg=16)
    mb.box((HX1 - HX0, ydiv - HY1 - t, t), (xc, (ydiv + HY1) / 2, 1.14), 0, bevel=0.003) if False else None
    top_band(mb, HX0, HX1, HY0, HY1, HX0, -1)
    nG = VM._hang_garments(mb, [4, 5, 6, 7, 8, 9, 10, 4, 6], HY0 - t, ydiv + t / 2, xc, 2.08, ['kurta', 'kurta', 'dress'], rs)
    nG += VM._hang_garments(mb, [4, 6, 9, 10, 11, 12, 13, 14, 15], ydiv - t / 2, HY1 + t, xc, 2.08, ['shirt'], rs)
    nG += VM._hang_garments(mb, [5, 8, 9, 12, 13, 15, 4], ydiv - t / 2, HY1 + t, xc, 1.08, ['shirt'], rs)
    # shoes on the plinth shelf of the long-hang bay
    shoe = [C.mat('Master leather tan', '#8a5530', 0.45), C.mat('Master leather dark', '#3b2416', 0.4), C.mat('Master suede olive', '#5f6440', 0.8), C.mat('Master jutti gold', '#b08a4a', 0.35, 0.6)]
    o = mb.build(f'{PFX}{WIN} – hanging run', base + cloth, angle=50); out.append(o)
    sb = VM.MB(); yy = HY0 - 0.12
    while yy > ydiv + 0.2:
        mi = rs.randint(len(shoe)); L = rs.uniform(0.25, 0.29)
        for s in (-1, 1): sb.box((L, 0.085, 0.07), (xc - 0.02, yy + s * 0.05, 0.08 + t + 0.035), mi, bevel=0.03, seg=3)
        yy -= rs.uniform(0.3, 0.36)
    out.append(sb.build(f'{PFX}{WIN} – shoes', shoe, 60))
    out.append(C.box(f'{PFX}{WIN} – LED channel hanging', (0.018, HY0 - HY1 - 0.08, 0.012), (HX0 + 0.03, (HY0 + HY1) / 2, ZB - 0.006), M['brass']))
    out.append(C.box(f'{PFX}{WIN} – LED strip hanging', (0.01, HY0 - HY1 - 0.09, 0.003), (HX0 + 0.03, (HY0 + HY1) / 2, ZB - 0.0135), M['led']))
    # ---------------- west run: drawers below, open shelves, top band (front faces +x at WX1)
    mb = VM.MB(); WY0, WY1 = JY, YS + 0.004; wx = (WX0 + WX1) / 2; ym = (WY0 + WY1) / 2
    for yy in (WY0 - t / 2, ym, WY1 + t / 2): mb.box((WX1 - WX0, t, ZB), (wx, yy, ZB / 2), 0, bevel=0.004)
    mb.box((0.012, WY0 - WY1, ZB), (WX0 + 0.006, ym, ZB / 2), 1, bevel=0.002)
    mb.box((WX1 - WX0 - 0.03, WY0 - WY1, 0.08), (wx - 0.015, ym, 0.04), 3, bevel=0.002)
    bays = [(WY0 - t, ym + t / 2), (ym - t / 2, WY1 + t)]; dz = (0.86 - 0.09) / 3
    for ya, yb in bays:
        for k in range(3):
            zc = 0.09 + dz * (k + 0.5)
            mb.box((0.02, (ya - yb) - 0.006, dz - 0.008), (WX1 - 0.01, (ya + yb) / 2, zc), 0, bevel=0.004)
            mb.box((0.016, 0.14, 0.012), (WX1 + 0.012, (ya + yb) / 2, zc + dz * 0.15), 2, bevel=0.004)
        mb.box((WX1 - WX0 + 0.012, ya - yb, 0.03), (wx + 0.006, (ya + yb) / 2, 0.875), 0, bevel=0.005)                  # teak top
        for zz in (1.24, 1.62, 1.98): mb.box((WX1 - WX0 - 0.005, ya - yb, t), (wx, (ya + yb) / 2, zz), 0, bevel=0.004)
    top_band(mb, WX0, WX1, WY0, WY1, WX1, 1)
    def stack(ya, yb, z0, items, frac=0.55, dy=0.0):
        wb = (ya - yb) * frac; ys = (ya + yb) / 2 + dy; zz = z0
        for _ in range(items):
            th = rs.uniform(0.035, 0.06); mi = 4 + rs.randint(len(cloth))
            mb.add_bm(VM._folded_bm(0.36 + rs.uniform(-0.015, 0.01), wb + rs.uniform(-0.02, 0.01), th, rs.randint(1 << 20)), mi,
                      Matrix.Translation((wx + 0.02 + rs.normal(0, 0.005), ys + rs.normal(0, 0.008), zz + th / 2)) @ Matrix.Rotation(rs.normal(0, 0.025), 4, 'Z'))
            zz += th
    (a0, a1), (b0, b1) = bays; s2 = (a0 - a1) * 0.22
    stack(a0, a1, 1.24 + t / 2, 3, 0.45, -s2); stack(a0, a1, 1.98 + t / 2, 2, 0.5, 0.04)
    stack(b0, b1, 1.24 + t / 2, 2, 0.42, s2); stack(b0, b1, 1.62 + t / 2, 4, 0.5, -0.03); stack(b0, b1, 1.98 + t / 2, 2, 0.45)
    o = mb.build(f'{PFX}{WIN} – drawers and shelves run', base + cloth, angle=50); out.append(o)
    for zz in (1.62, 1.98):
        out.append(C.box(f'{PFX}{WIN} – LED channel shelf {zz:.2f}', (0.016, WY0 - WY1 - 0.08, 0.012), (WX1 - 0.02, ym, zz - t / 2 - 0.006), M['brass']))
        out.append(C.box(f'{PFX}{WIN} – LED strip shelf {zz:.2f}', (0.008, WY0 - WY1 - 0.09, 0.003), (WX1 - 0.028, ym, zz - t / 2 - 0.0135), M['led']))
    # one brass-bound teak box + one antique brass lota on the shelves (curated, not filled)
    try:
        import decor
        v = decor.make_vase(f'{PFX}{WIN} – brass lota', height=0.2, style='brass'); v.location = (wx + 0.03, (a0 + a1) / 2 + s2 * 1.3, 1.62 + t / 2); out.append(v)
    except Exception as e: LOG['notes'].append('lota ' + repr(e)[:100])
    for o in out: _new(o); _link(o, col)
    log('walk-in garments', nG)
    return out

def _walkin_dressing(M, col, lights):
    import v5_master as VM, lamps, soft, seating
    out = []
    # arched full-length mirror on the face of the NW RCC block (landing), two brass shade sconces
    xc = (X0 + BLK[0]) / 2; yf = BLK[1]; mw_, mh_, msp = 0.34, 0.42, 1.78
    poly_in = [(xc - mw_, mh_)] + [(xc + mw_ * math.cos(math.pi - math.pi * i / 32), msp + mw_ * math.sin(math.pi - math.pi * i / 32)) for i in range(33)] + [(xc + mw_, mh_)]
    out.append(_prism_xz(poly_in, yf - 0.012, yf - 0.004, f'{PFX}{WIN} – dressing mirror glass', M['mirror'], bevel=0))
    fo = 0.055; R2 = mw_ + fo
    outer = [(xc - R2, mh_ - fo)] + [(xc + R2 * math.cos(math.pi - math.pi * i / 32), msp + R2 * math.sin(math.pi - math.pi * i / 32)) for i in range(33)] + [(xc + R2, mh_ - fo)]
    inner = [(xc + mw_, mh_ - fo)] + [(xc + mw_ * math.cos(math.pi * i / 32), msp + mw_ * math.sin(math.pi * i / 32)) for i in range(33)] + [(xc - mw_, mh_ - fo)]
    out.append(_prism_xz(outer + inner, yf - 0.034, yf - 0.003, f'{PFX}{WIN} – dressing mirror frame', M['teak_dark'], bevel=0.005))
    out.append(C.box(f'{PFX}{WIN} – dressing mirror rail', (2 * R2, 0.031, fo), (xc, yf - 0.0185, mh_ - fo / 2), M['teak_dark'], bevel=0.005))
    for k, sx in enumerate((-1, 1)):
        sc_ = _try(f'walk-in mirror sconce {k + 1}', lamps.make_sconce, f'{PFX}{WIN} – mirror sconce {k + 1}', 'shade')
        if sc_ is None: continue
        sc_.location = (xc + sx * 0.53, yf, 1.62); out.append(sc_)
        bpy.context.view_layer.update()
        bulb = sc_.matrix_world @ Vector(sc_['bulb']) if sc_.get('bulb') else Vector((xc + sx * 0.53, yf - 0.12, 1.7))
        lights.append(_light(f'{PFX}{WIN} – mirror sconce {k + 1} light', 'POINT', bulb, 8.0, size=0.03))
    # aisle runner + window bench under W2 + sheer on W2
    ax_ = (WX1 + HX0) / 2
    rn = _try('walk-in aisle runner', soft.make_rug, f'{PFX}{WIN} – aisle runner', 0.60, 2.05, pattern='dhurrie', colors=['#e3d3b8', '#a9522e', '#5a6a38', '#c98f26'], thickness=0.008, fringe=0.04)
    if rn is not None: rn.location = (ax_, -7.63, 0); out.append(rn)
    try:
        bn = seating.make_bench(f'{PFX}{WIN} – window bench', width=0.80, depth=0.38, height=0.44, wood='#6e4528', cushion_color='#a9522e', style='upholstered')
        bn.rotation_euler = (0, 0, math.pi); bn.location = (W2C, YS + 0.17 + 0.19, 0.0); out.append(bn)
    except Exception as e: LOG['notes'].append('bench ' + repr(e)[:120])
    cu = _try('W2 sheer', soft.make_curtain, f'{PFX}{WIN} – W2 sheer', 0.66, height=2.56, color='#f4eee2', sheer=True, side='both', gather=0.22, wall_gap=0.07, seed=3)
    if cu is not None: cu.rotation_euler = (0, 0, math.pi); cu.location = (W2C, YS + 0.07, 0.0); out.append(cu)
    # lights: antique-brass opal globe pendant over the aisle (no cane: client cane limit), brass flush light over the landing, soft fill
    pd = _try('walk-in globe pendant', lamps.make_pendant, f'{PFX}{WIN} – brass globe pendant', 'brass_globe', radius=0.13, drop=0.45)
    if pd is not None: pd.location = (ax_, -7.85, H); out.append(pd)
    bpy.context.view_layer.update()
    bz = pd.matrix_world @ Vector(pd['bulb']) if pd is not None and pd.get('bulb') else Vector((ax_, -7.85, H - 0.38))
    lights.append(_light(f'{PFX}{WIN} – pendant light', 'POINT', bz, 22.0, size=0.06))
    fl = VM.MB(); fx, fy = -3.95, (AY0 + AY1) / 2
    fl.cyl(0.11, 0.03, (fx, fy, H - 0.015), 0, seg=40); fl.cyl(0.085, 0.006, (fx, fy, H - 0.033), 1, seg=40)
    out.append(fl.build(f'{PFX}{WIN} – flush light', [M['brass'], C.mat('Master opal', '#fbf3e6', 0.3, 0.0, Emission_Color='#ffd6a0', Emission_Strength=1.5)]))
    lights.append(_light(f'{PFX}{WIN} – landing light', 'AREA', (fx, fy, H - 0.05), 10.0, shape='DISK', sx=0.4))
    lights.append(_light(f'{PFX}{WIN} – fill', 'AREA', (ax_, -7.7, H - 0.02), 16.0, sx=0.8, sy=2.0))
    for o in out: _new(o); _link(o, col)
    return out

def _light(name, kind, loc, energy, size=0.05, shape=None, sx=None, sy=None, spot=None):
    ld = bpy.data.lights.new(name, kind); ld.energy = energy
    try: ld.use_temperature = True; ld.temperature = 2700; ld.color = (1, 1, 1)
    except Exception: ld.color = (1.0, 0.71, 0.42)
    if kind in ('POINT', 'SPOT'): ld.shadow_soft_size = size
    if kind == 'SPOT' and spot: ld.spot_size = math.radians(spot); ld.spot_blend = 0.6
    if kind == 'AREA': ld.shape = shape or 'RECTANGLE'; ld.size = sx or size; ld.size_y = sy or size
    o = bpy.data.objects.new(name, ld); bpy.context.scene.collection.objects.link(o); o.location = loc; _new(o); return o

def _bedroom(M, col, lights):
    import lamps, seating, v5_master as VM
    out = []
    panel, yface = _headboard_panel(M, col); out.append(panel)
    # the antique carved teak bed turns round: headboard on the solid south wall, foot towards door D
    b = _place_root(f'{ROOM} – King bed (antique teak)', (BX, yface + 0.008 + BED_L / 2, 0.0), math.pi, 'headboard to the south wall, faces door D')
    for side, sx in (('W', -1), ('E', 1)):
        x = BX + sx * (BED_W / 2 + NSG + NSW / 2); y = yface + 0.006 + NSD / 2
        _place_root(f'{ROOM} – Nightstand {side}', (x, y, 0.0), math.pi, 'beside the bed on the south wall')
        sc_ = _try(f'bedside sconce {side}', lamps.make_sconce, f'{PFX}{ROOM} – bedside sconce {side}', 'shade')
        if sc_ is None: continue
        sc_.rotation_euler = (0, 0, math.pi)
        sc_.location = (x + sx * 0.04, YS + 0.009, 1.55); out.append(sc_); bpy.context.view_layer.update()
        bulb = sc_.matrix_world @ Vector(sc_['bulb']) if sc_.get('bulb') else Vector((x + sx * 0.04, YS + 0.12, 1.62))
        lights.append(_light(f'{PFX}{ROOM} – bedside sconce {side} light', 'POINT', bulb, 18.0, size=0.04))
    # upholstered end-of-bed bench, olive linen on teak
    bn = _try('end-of-bed bench', seating.make_bench, f'{PFX}{ROOM} – end-of-bed bench', width=1.40, depth=0.40, height=0.46, wood='#6e4528', cushion_color='#5f6b3e', style='upholstered')
    yfoot = yface + 0.008 + BED_L
    if bn is not None: bn.location = (BX, yfoot + 0.05 + 0.20, 0.0); out.append(bn)
    # antique carved door panel: on the north wall, on the bed axis - the first thing seen from the bed
    _place_root(f'{ROOM} – antique carved door panel', (BX, YN - 0.0015, 0.44), 0.0, 'north wall on the bed axis')
    sp = VM.MB(); sp.cyl(0.04, 0.012, (0, 0, -0.006), 0, seg=28); sp.cyl(0.03, 0.085, (0, 0, -0.055), 0, seg=28); sp.cyl(0.033, 0.01, (0, 0, -0.1), 0, seg=28)
    spo = sp.build(f'{PFX}{ROOM} – brass ceiling spot', [M['brass']]); spo.location = (BX, YN - 0.85, H); out.append(spo)
    l = _light(f'{PFX}{ROOM} – carving spot', 'SPOT', (BX, YN - 0.85, H - 0.11), 18.0, size=0.02, spot=34)
    l.rotation_euler = (Vector((BX, YN, 1.25)) - l.location).to_track_quat('-Z', 'Y').to_euler(); lights.append(l)
    # ceiling beams back on the bed axis (BX -+ 1.0), fan + its light between them over the bed
    for i, xb in enumerate((BX - 1.0, BX + 1.0)):
        o = bpy.data.objects.get(f'{ROOM} – ceiling beam {i + 1}')
        if o:
            lo, hi = _wbox(o); o.location.x += xb - (lo.x + hi.x) / 2; LOG['moved'].append(o.name + '  [bed axis]')
    fan = bpy.data.objects.get(f'{ROOM} – Ceiling fan'); fx, fy = BX, -7.55
    if fan:
        lo, hi = _fam_box(fan); fan.location += Vector((fx - (lo.x + hi.x) / 2, fy - (lo.y + hi.y) / 2, 0)); LOG['moved'].append(fan.name + '  [over the bed]')
    l0 = bpy.data.objects.get(f'{ROOM} – Light')
    if l0: l0.location = (fx, fy, H - 0.47); LOG['moved'].append(l0.name)
    rug = bpy.data.objects.get(f'{ROOM} – Jaipur rug')
    if rug:
        lo, hi = _fam_box(rug); rug.location += Vector((BX - (lo.x + hi.x) / 2, -7.62 - (lo.y + hi.y) / 2, 0)); LOG['moved'].append(rug.name + '  [under the lower 2/3 of the bed + bench]')
    art = bpy.data.objects.get(f'{ROOM} – block print textile')
    if art: art.location.x = XC - 0.001; LOG['moved'].append(art.name + '  [onto the RCC column face]')
    # skirting: bedroom + walk-in, regenerated for the new walls (stops at openings, joinery and the headboard panel)
    xp0, xp1 = BX - 1.42, BX + 1.42
    runs_b = [('x', YN, -1, PX1, 0.1014), ('y', XC, -1, YN, -6.95), ('x', -6.95, -1, XC, XE), ('y', XE, -1, -8.9625, NIB[1]), ('x', NIB[1], 1, NIB[0], XE),
              ('y', NIB[0], -1, NIB[1], YS), ('x', YS, 1, xp1 + 0.016, NIB[0]), ('x', YS, 1, PX1, xp0 - 0.016), ('y', PX1, 1, YS, AY0 - 0.085), ('y', PX1, 1, AY1 + 0.085, YN)]
    runs_w = [('y', X0, 1, -6.4125, JY), ('x', BLK[1], -1, X0, BLK[0]), ('y', BLK[0], 1, BLK[1], YN), ('x', YN, -1, BLK[0], PX0),
              ('y', PX0, -1, YN, AY1 + 0.085), ('y', PX0, -1, AY0 - 0.085, JY), ('x', YS, 1, WX1, HX0)]
    out.append(_skirting(M, col, runs_b, f'{PFX}{ROOM} – teak skirting'))
    out.append(_skirting(M, col, runs_w, f'{PFX}{WIN} – teak skirting'))
    for o in out: _new(o) if o.name not in LOG['created'] else None; _link(o, col)
    return out

def _fd1_curtains():
    """FD1 head is now 2.40: stretch the existing FD1 curtains so the rod clears the frame (z-scale about the floor, rod to 2.55)"""
    pass

def stretch_curtains(slides):
    """for every French door whose head was raised, keep its curtains clear of the frame: scale about the floor so the rod sits 0.15 above the new head"""
    for w, o in slides:
        ax, t0, t1 = wall_frame(w); u0, u1, _, head = oreg(o)
        lo_ = Vector(world_box(ax, t0 - 0.5, t1 + 0.5, u0 - 0.9, u1 + 0.9, 0, 3)[0]); hi_ = Vector(world_box(ax, t0 - 0.5, t1 + 0.5, u0 - 0.9, u1 + 0.9, 0, 3)[1])
        for rn in sorted({_top(q).name for q in bpy.data.objects if 'curtain' in q.name.lower()}):
            r = bpy.data.objects.get(rn)
            if r is None or r.name.startswith(PFX): continue
            b = _fam_box(r)
            if not b: continue
            lo, hi = b; c = (lo + hi) / 2
            if not (lo_.x <= c.x <= hi_.x and lo_.y <= c.y <= hi_.y): continue
            want = min(H - 0.08, head + 0.15)
            if hi.z >= want - 0.01: continue
            s = (want - lo.z) / max(0.1, hi.z - lo.z)
            M = Matrix.Translation((0, 0, lo.z)) @ Matrix.Diagonal((1, 1, s, 1)) @ Matrix.Translation((0, 0, -lo.z))
            r.matrix_world = M @ r.matrix_world; LOG['moved'].append(f'{r.name}  [curtain stretched x{s:.3f} to clear the {head:.2f} m head]')

# ================================================================================================ checks
def check_master():
    """AABB checks for the master suite: overlaps between floor-standing pieces, floating pieces, clearances"""
    bpy.context.view_layer.update(); roots = []
    for o in bpy.data.objects:
        if o.parent is not None or o.type not in ('EMPTY', 'MESH'): continue
        if not (o.name.startswith(ROOM) or o.name.startswith(WIN) or o.name.startswith(PFX + ROOM) or o.name.startswith(PFX + WIN)): continue
        b = _fam_box(o)
        if b and b[1].x > X0 - 0.3 and b[0].x < XE + 0.3 and b[1].y > YS - 0.3 and b[0].y < YN + 0.3: roots.append((o.name, b))
    issues = []
    soft_k = ('rug', 'runner', 'dhurrie', 'skirting', 'panel', 'partition', 'arch', 'beam', 'led', 'light', 'spot', 'sconce', 'mirror', 'sheer', 'curtain', 'fan', 'pendant', 'art', 'textile', 'cane', 'channel', 'lota', 'shoes', 'Light')
    for i in range(len(roots)):
        for j in range(i + 1, len(roots)):
            (n1, (a1, b1)), (n2, (a2, b2)) = roots[i], roots[j]
            ov = [min(b1[k], b2[k]) - max(a1[k], a2[k]) for k in range(3)]
            if min(ov) > 0.006 and not any(k.lower() in (n1 + n2).lower() for k in soft_k): issues.append(('overlap', n1, n2, [round(v, 3) for v in ov]))
    for n, (lo, hi) in roots:
        if hi.z < 2.0 and lo.z > 0.02 and not any(k.lower() in n.lower() for k in soft_k + ('lamp', 'mirror', 'basket', 'door panel')): issues.append(('floats', n, round(lo.z, 3)))
        if lo.z < -0.02 and 'rug' not in n.lower(): issues.append(('sinks', n, round(lo.z, 3)))
    get = lambda n: next((b for m, b in roots if m == n), None)
    bed = get(f'{ROOM} – King bed (antique teak)'); bench = get(f'{PFX}{ROOM} – end-of-bed bench')
    cl = {}
    if bed:
        lo, hi = bed; cl['bed x'] = (round(lo.x, 3), round(hi.x, 3)); cl['bed y'] = (round(lo.y, 3), round(hi.y, 3))
        cl['bed west side to partition (>=0.60)'] = round(lo.x - PX1, 3); cl['bed east side to east wall (>=0.60, FD1 route)'] = round(XE - hi.x, 3)
        dx = 0.98 - 0.9; cl['bed clear of door D swing (x>0.08 or y<-6.36)'] = bool(hi.x < 0.08 or lo.y > -5.4625 or hi.y < -6.36)
    if bench: cl['bench to north wall (>=0.90 route to the walk-in)'] = round(YN - bench[1].y, 3)
    cl['walk-in aisle (>=0.90)'] = round(HX0 - WX1, 3); cl['arch clear width'] = AW; cl['landing depth D1->joinery'] = round(AY0 - JY, 3)
    LOG['checks'].append(dict(master_clearances=cl, issues=issues)); log('master checks', cl); log('master issues', issues)
    return issues

def check_solids(made):
    """furniture that a new structural solid now intersects"""
    bpy.context.view_layer.update(); hits = []
    roots = [o for o in bpy.data.objects if o.parent is None and o.type in ('EMPTY', 'MESH') and not any(o.name.startswith(p) for p in PROTECT) and not o.name.startswith(PFX)]
    for s in made:
        a, b = _wbox(s)
        for r in roots:
            bb = _fam_box(r)
            if not bb: continue
            lo, hi = bb
            if hi.x - lo.x > 5 or hi.y - lo.y > 5: continue
            ov = [min(b[k], hi[k]) - max(a[k], lo[k]) for k in range(3)]
            if min(ov) > 0.004: hits.append((s.name, r.name, [round(v, 3) for v in ov]))
    LOG['checks'].append(dict(solid_clashes=hits)); log('solid clashes', hits); return hits

# ================================================================================================ M10: Bedroom 3 alcove (WD-04)
# wall 31 now stops at x 7.383; pier wall 42 + new wall 41 (inner face y 4.3075) + wall 30 extended: the room gains a 2.168 x 0.29 m alcove.
# Built from the plan data (v8_corrections id 'M10'): the old wall-31 segment is cut out of 'Walls' (same exact boolean as the openings),
# the new wall volume is one solid 'v8_wallfix M10 ...' that shares the Walls object frame (object-space plaster projection continues
# without a seam), and the room's own floor mesh and the 'Ceilings' slab are extended into the alcove. No skirting (skirting package).
M10_ID = 'M10'
def m10_data(P0, P1):
    cs = [c for c in P1.get('v8_corrections', []) if c.get('id') == M10_ID]
    if not cs: return None
    old = [w['rect'] for w in P0['walls']]; new = [w['rect'] for w in P1['walls']]
    changed = [(c['wall'], c['was'], c['now']) for c in cs if c.get('op') == 'rect']
    addw = [(c['wall'], c['now']) for c in cs if c.get('op') == 'add wall']
    ov = lambda a, b: a[0] < b[2] - 1e-6 and b[0] < a[2] - 1e-6 and a[1] < b[3] - 1e-6 and b[1] < a[3] - 1e-6
    def minus(r, others): return _merge_cells(_rect_minus2(r, [o for o in others if ov(r, o)]))   # rect_minus splits on every boundary
    removed, added = [], []
    for wi, was, now in changed:
        for r in minus(was, [now]):
            removed += [(wi, q) for q in minus(r, [n for j, n in enumerate(new) if j != wi])]
        added += [(wi, q) for q in minus(now, old)]
    for wi, now in addw: added += [(wi, q) for q in minus(now, old)]
    room_op = next((c for c in cs if c.get('op') == 'room'), None)
    room = alc = None
    if room_op:
        for r in P1['rooms']:
            if [list(map(float, x)) for x in r['rects']] == [list(map(float, x)) for x in room_op['now']]: room = r
        r0 = next((r for r in P0['rooms'] if room and r.get('id') == room.get('id')), None)
        if room:
            olds = [list(map(float, x)) for x in (r0['rects'] if r0 else [])]
            alc = [x for x in room['rects'] if list(map(float, x)) not in olds]
    if not removed and not added: return None
    return dict(removed=removed, added=added, room=room, alcove=alc or [], walls=P1['walls'], rooms=P1['rooms'])

def _merge_cells(cells):
    """merge axis-aligned cells that share a full edge (repeat until stable) -> fewer, larger rects (no internal cutter faces)"""
    cs = [tuple(c) for c in cells]; e = 1e-6; changed = True
    while changed and len(cs) > 1:
        changed = False
        for i in range(len(cs)):
            for j in range(i + 1, len(cs)):
                a, b = cs[i], cs[j]
                if abs(a[0] - b[0]) < e and abs(a[2] - b[2]) < e and (abs(a[3] - b[1]) < e or abs(b[3] - a[1]) < e): m = (a[0], min(a[1], b[1]), a[2], max(a[3], b[3]))
                elif abs(a[1] - b[1]) < e and abs(a[3] - b[3]) < e and (abs(a[2] - b[0]) < e or abs(b[2] - a[0]) < e): m = (min(a[0], b[0]), a[1], max(a[2], b[2]), a[3])
                else: continue
                cs = [c for k, c in enumerate(cs) if k not in (i, j)] + [m]; changed = True; break
            if changed: break
    return cs
def _pt_in(p, r, e=1e-6): return r[0] - e <= p[0] <= r[2] + e and r[1] - e <= p[1] <= r[3] + e
def _mat_or(name, hexcol, rough, why):
    m = bpy.data.materials.get(name)
    if m: return m
    _note(f"M10: material '{name}' not in the scene, procedural fallback [{why}]")
    return C.mat(name, hexcol, rough)

def m10_materials(D, WI):
    """room plaster / exterior plaster / internal plaster, sampled from the faces of the wall segment that goes"""
    wi, r = D['removed'][0] if D['removed'] else (None, None)
    room_name = D['room']['name'] if D['room'] else 'Bedroom 3'
    rm = ex = nt = None
    if WI and r:
        x0, y0, x1, y1 = r; ax = D['walls'][wi]['axis']; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        rc = next(iter(D['alcove']), None)
        if ax == 'x':
            inner_lo = rc is not None and rc[1] <= y0 + 1e-6 and rc[3] > y0       # alcove opens towards +y: room face of the old wall is y0
            pr, nr = ((cx, y0, 1.2), (0, -1, 0)) if inner_lo else ((cx, y1, 1.2), (0, 1, 0))
            pe, ne = ((cx, y1, 1.2), (0, 1, 0)) if inner_lo else ((cx, y0, 1.2), (0, -1, 0))
        else:
            inner_lo = rc is not None and rc[0] <= x0 + 1e-6 and rc[2] > x0
            pr, nr = ((x0, cy, 1.2), (-1, 0, 0)) if inner_lo else ((x1, cy, 1.2), (1, 0, 0))
            pe, ne = ((x1, cy, 1.2), (1, 0, 0)) if inner_lo else ((x0, cy, 1.2), (-1, 0, 0))
        rm = WI.material_at(pr, nr); ex = WI.material_at(pe, ne); nt = WI.material_at((cx, cy, H), (0, 0, 1), radius=2.5)
    rm = rm or _mat_or(f'Plaster Paint {room_name}', (D['room'] or {}).get('paint', '#ead6ca'), 0.85, 'room plaster not sampled')
    ex = ex or _mat_or('Plaster ext', '#d9d2c4', 0.9, 'exterior plaster not sampled')
    nt = nt or _mat_or('Plaster neutral', '#e8e2d6', 0.85, 'internal plaster not sampled')
    return rm, ex, nt

def m10_cut(D, WI, room_mat):
    """cutter boxes (world lo, hi, reveal material) for the old wall segment; an end that meets a remaining wall face stops 0.5 mm short
    (no coplanar faces in the exact boolean; the 0.5 mm sliver gets the room plaster)"""
    out = []
    for wi, (x0, y0, x1, y1) in D['removed']:
        ax = D['walls'][wi]['axis']; lo = [x0, y0, -0.01]; hi = [x1, y1, H + 0.01]
        k = 0 if ax == 'x' else 1; j = 1 - k
        lo[j] -= 0.002; hi[j] += 0.002
        if WI is not None:
            for end, sgn in ((lo, 1), (hi, -1)):
                v = end[k]; nrm = [0, 0, 0]; nrm[k] = 1.0
                ok = (np.abs(np.abs(WI.n[:, k]) - 1) < 0.02) & (np.abs(WI.c[:, k] - v) < 0.0015) & (WI.c[:, j] > lo[j]) & (WI.c[:, j] < hi[j])
                if ok.any(): end[k] = v + sgn * 0.0005
        out.append((tuple(lo), tuple(hi), room_mat))
        LOG['cuts'].append(dict(wall=wi, tag=M10_ID, lo=[round(v, 4) for v in lo], hi=[round(v, 4) for v in hi]))
    return out

def _ceiling_bottom_top(x, y):
    """z of the ceiling soffit and top above (x, y) from the 'Ceilings' mesh (fallback H, H + 0.12)"""
    o = bpy.data.objects.get('Ceilings')
    if not o or o.type != 'MESH': return H, H + 0.12, None
    mw = o.matrix_world; me = o.data; bot = top = None
    from mathutils.geometry import intersect_point_tri_2d
    for p in me.polygons:
        vs = [mw @ me.vertices[i].co for i in p.vertices]
        if len(vs) < 3: continue
        inside = any(intersect_point_tri_2d(Vector((x, y)), vs[0].xy, vs[i].xy, vs[i + 1].xy) for i in range(1, len(vs) - 1))
        if not inside: continue
        z = sum(v.z for v in vs) / len(vs); nz = (mw.to_3x3() @ p.normal).z
        if nz < -0.9: bot = z if bot is None else min(bot, z)
        if nz > 0.9: top = z if top is None else max(top, z)
    return (bot if bot is not None else H), (top if top is not None else (bot or H) + 0.12), o

def _covered_rects(o, up):
    """axis-aligned rectangles covered by the horizontal faces of o (facing up if up else down), world xy"""
    if not o or o.type != 'MESH': return []
    mw = o.matrix_world; me = o.data; groups = {}
    for p in me.polygons:
        nz = (mw.to_3x3() @ p.normal).z
        if (nz > 0.9) != up or abs(nz) < 0.9: continue
        vs = [mw @ me.vertices[i].co for i in p.vertices]
        key = (round(min(v.x for v in vs), 4), round(min(v.y for v in vs), 4), round(max(v.x for v in vs), 4), round(max(v.y for v in vs), 4))
        groups[key] = groups.get(key, 0.0) + p.area
    return [k for k, a in groups.items() if abs(a - (k[2] - k[0]) * (k[3] - k[1])) < 1e-3 * max(1e-3, (k[2] - k[0]) * (k[3] - k[1]))]

def _fit_uv(me, mw):
    """affine world-xy -> uv map fitted on the existing loops (None if the uvs are not planar-affine)"""
    uv = me.uv_layers.active
    if not uv or not len(me.loops): return None
    A = []; B = []
    for p in me.polygons:
        for li in p.loop_indices:
            w = mw @ me.vertices[me.loops[li].vertex_index].co; A.append((w.x, w.y, 1.0)); B.append(tuple(uv.data[li].uv))
    A = np.array(A); B = np.array(B); X, res, *_ = np.linalg.lstsq(A, B, rcond=None)
    return X if np.abs(A @ X - B).max() < 1e-3 else None

def _add_boxes_to_mesh(o, boxes, mat_index=0, faces=('-x', '+x', '-y', '+y', '-z', '+z')):
    """append world-space boxes (lo, hi) to o's mesh (in o's frame); only the listed faces. Returns the number of faces added"""
    me = o.data; inv = o.matrix_world.inverted(); X = _fit_uv(me, o.matrix_world)
    bm = bmesh.new(); bm.from_mesh(me); uvl = bm.loops.layers.uv.active; n = 0; new_v = []
    def P(x, y, z):
        v = bm.verts.new(inv @ Vector((x, y, z))); new_v.append(v); return v
    for (x0, y0, z0), (x1, y1, z1) in boxes:
        q = {'-z': [(x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (x1, y0, z0)], '+z': [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)],
             '-x': [(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)], '+x': [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)],
             '-y': [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], '+y': [(x0, y1, z0), (x0, y1, z1), (x1, y1, z1), (x1, y1, z0)]}
        for k in faces:
            pts = q[k]; f = bm.faces.new([P(*c) for c in pts]); f.material_index = mat_index; f.smooth = False; n += 1
            if uvl is not None:
                for lp, c in zip(f.loops, pts):
                    lp[uvl].uv = (float(c[0] * X[0, 0] + c[1] * X[1, 0] + X[2, 0]), float(c[0] * X[0, 1] + c[1] * X[1, 1] + X[2, 1])) if X is not None else \
                        ((c[0] - x0) / max(1e-6, x1 - x0) if k not in ('-x', '+x') else (c[1] - y0) / max(1e-6, y1 - y0), (c[2] - z0) / max(1e-6, z1 - z0) if k[1] != 'z' else (c[1] - y0) / max(1e-6, y1 - y0))
    if new_v: bmesh.ops.remove_doubles(bm, verts=new_v, dist=1e-5)          # weld the new boxes only; the existing mesh is untouched
    bm.to_mesh(me); bm.free(); me.update(); return n

def m10_build(D, mats):
    """after the cut: new wall solid, floor + ceiling into the alcove, alcove-end faces of 'Walls' re-plastered"""
    rm, ex, nt = mats; w = bpy.data.objects.get('Walls'); out = {}
    rooms = D['rooms']; wall_rects = [x['rect'] for x in D['walls']]
    alc = D['alcove']; room = D['room'] or {'name': 'Bedroom 3'}
    xm = sum((a[0] + a[2]) / 2 for a in alc) / max(1, len(alc)) if alc else 8.4
    probe_y = (alc[0][1] - 0.15) if alc else 3.9
    zb, zt, ceil = _ceiling_bottom_top(xm, probe_y)
    out['ceiling_z'] = [round(zb, 4), round(zt, 4)]
    # ---- 1. new wall volume (one object, Walls frame); per face: room plaster if it faces the alcove / room, exterior plaster if it faces
    #         outside, internal plaster where it touches another wall
    solids = [q for _, q in D['added']]
    def side_mat(px, py):
        if any(_pt_in((px, py), r) for rr in rooms if rr.get('name') == room['name'] for r in rr['rects']): return rm
        if any(_pt_in((px, py), r, -1e-6) for r in wall_rects) or any(_pt_in((px, py), r, -1e-6) for r in solids): return nt
        if any(_pt_in((px, py), r) for rr in rooms for r in rr['rects'] if not rr.get('outdoor')): return rm
        return ex
    bm = bmesh.new(); slots = []; inv = w.matrix_world.inverted() if w else Matrix()
    def slot(m):
        if m not in slots: slots.append(m)
        return slots.index(m)
    for (x0, y0, x1, y1) in solids:
        z0, z1 = 0.0, zb
        V = [bm.verts.new(inv @ Vector(c)) for c in ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))]
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; e = 0.03
        F = [((0, 4, 7, 3), side_mat(x0 - e, cy)), ((1, 2, 6, 5), side_mat(x1 + e, cy)), ((0, 1, 5, 4), side_mat(cx, y0 - e)), ((3, 7, 6, 2), side_mat(cx, y1 + e)),
             ((0, 3, 2, 1), nt), ((4, 5, 6, 7), nt)]
        # a long face that is partly room-facing: room plaster wins (the hidden part is inside another wall)
        for k, fy in ((2, (lambda: [(x, y0 - e) for x in np.linspace(x0 + 0.01, x1 - 0.01, 9)])), (3, (lambda: [(x, y1 + e) for x in np.linspace(x0 + 0.01, x1 - 0.01, 9)])),
                            (0, (lambda: [(x0 - e, y) for y in np.linspace(y0 + 0.01, y1 - 0.01, 9)])), (1, (lambda: [(x1 + e, y) for y in np.linspace(y0 + 0.01, y1 - 0.01, 9)]))):
            if any(side_mat(px, py) is rm for px, py in fy()): F[k] = (F[k][0], rm)
        for idx, m in F:
            f = bm.faces.new([V[i] for i in idx]); f.material_index = slot(m)
    me = bpy.data.meshes.new(PFX + 'M10 ' + room['name'] + ' alcove walls'); bm.normal_update(); bm.to_mesh(me); bm.free()
    for m in slots: me.materials.append(m)
    me.uv_layers.new(name='UVMap')
    so = bpy.data.objects.new(PFX + 'M10 ' + room['name'] + ' alcove walls (41, 42, 30 ext)', me)
    for c in (w.users_collection if w else [bpy.context.scene.collection]): c.objects.link(so)
    so.matrix_world = w.matrix_world.copy() if w else Matrix(); so['v8_solid'] = M10_ID; _new(so)
    out['wall_solid'] = dict(name=so.name, boxes=[[round(v, 4) for v in r] for r in solids], z=[0.0, round(zb, 4)],
                             mats=sorted({m.name for m in slots}))
    # ---- 2. floor: the room's floor mesh grows into the alcove (same object => same object-space oak projection)
    fo = bpy.data.objects.get(f"Floor {room['name']}")
    if fo is None or fo.type != 'MESH':
        fm = bpy.data.materials.get('PBR Floor oak') or _mat_or('PBR Floor oak', '#b58a5a', 0.45, 'no floor object')
        fme = bpy.data.meshes.new(PFX + f"M10 floor {room['name']}"); fme.materials.append(fm); fme.uv_layers.new(name='UVMap')
        fo = bpy.data.objects.new(PFX + f"M10 floor {room['name']}", fme); (w.users_collection[0] if w else bpy.context.scene.collection).objects.link(fo); _new(fo)
        _note(f"M10: no 'Floor {room['name']}' object, alcove floor is a new object")
    fcov = _covered_rects(fo, True); fz = 0.0
    if fo.data.polygons: fz = (fo.matrix_world @ fo.data.polygons[0].center).z
    cells = [c for a in alc for c in _rect_minus2(a, fcov)]
    fi = 0
    if fo.data.polygons and len(fo.data.materials):
        fi = fo.data.polygons[0].material_index
    nf = _add_boxes_to_mesh(fo, [((c[0], c[1], fz), (c[2], c[3], fz)) for c in cells], fi, faces=('+z',)) if cells else 0
    out['floor'] = dict(object=fo.name, cells=[[round(v, 4) for v in c] for c in cells], z=round(fz, 4), faces_added=nf)
    # ---- 3. ceiling slab over the alcove and the new walls
    if ceil is not None:
        ccov = _covered_rects(ceil, False)
        need = [c for r in (alc + solids) for c in _rect_minus2(r, ccov)]
        nc = _add_boxes_to_mesh(ceil, [((c[0], c[1], zb), (c[2], c[3], zt)) for c in need], 0) if need else 0
        out['ceiling'] = dict(object=ceil.name, cells=[[round(v, 4) for v in c] for c in need], faces_added=nc)
    else:
        need = [c for r in (alc + solids) for c in [r]]
        cm = _mat_or('Ceiling flat white', '#f4f1ea', 0.9, 'no Ceilings object')
        co = _box_mesh(PFX + 'M10 ceiling', (min(c[0] for c in need), min(c[1] for c in need), H), (max(c[2] for c in need), max(c[3] for c in need), H + 0.12), [cm] * 6); _new(co)
        out['ceiling'] = dict(object=co.name, note='new object, no Ceilings mesh')
    # ---- 4. Walls faces that now face the alcove (ends of the cut, the old corner block) get the room plaster
    nre = 0
    if w and alc:
        me = w.data; mw = w.matrix_world; n3 = mw.to_3x3()
        if rm.name not in [m.name for m in me.materials if m]: me.materials.append(rm)
        ri = [i for i, m in enumerate(me.materials) if m and m.name == rm.name][0]
        for p in me.polygons:
            c = mw @ p.center; n = (n3 @ p.normal).normalized()
            for a in alc:
                if not (a[1] - 1e-3 < c.y < a[3] + 1e-3 and -0.01 < c.z < zb + 0.01 and a[0] - 1e-3 < c.x < a[2] + 1e-3): continue
                if (abs(c.x - a[0]) < 0.0016 and n.x > 0.98) or (abs(c.x - a[2]) < 0.0016 and n.x < -0.98) or (abs(c.y - a[3]) < 0.0016 and n.y < -0.98):
                    if me.materials[p.material_index] is None or me.materials[p.material_index].name != rm.name: p.material_index = ri; nre += 1
        me.update()
    out['walls_faces_replastered'] = nre
    LOG['m10'].update(out); log('M10 built', out)
    return so

def m10_check(D, removed_boxes):
    """furniture / dressing that the removed wall segment or the new walls / alcove intersect, plus pieces within 0.15 m of the alcove mouth"""
    bpy.context.view_layer.update(); room = (D['room'] or {}).get('name', 'Bedroom 3')
    vols = [('removed wall', (lo[0], lo[1], 0.0), (hi[0], hi[1], H)) for lo, hi, _ in removed_boxes]
    vols += [('new wall', (r[0], r[1], 0.0), (r[2], r[3], H)) for _, r in D['added']]
    vols += [('alcove', (a[0], a[1], 0.0), (a[2], a[3], H)) for a in D['alcove']]
    mouth = [('alcove mouth', (a[0], a[1] - 0.15, 0.0), (a[2], a[1], H)) for a in D['alcove']]
    hits, near = [], []
    skip = PROTECT + ('Floor', 'Ceilings', PFX)
    for nm in [o.name for o in bpy.data.objects if o.parent is None]:
        r = bpy.data.objects.get(nm)
        if r is None or any(nm.startswith(p) for p in skip): continue
        if r.type not in ('EMPTY', 'MESH', 'CURVE', 'LIGHT'): continue
        if r.type == 'LIGHT':
            p = r.matrix_world.translation; bb = (p.copy(), p.copy())
        else: bb = _fam_box(r)
        if not bb: continue
        lo, hi = bb
        if hi.x - lo.x > 5 or hi.y - lo.y > 5: continue
        for kind, a, b in vols + mouth:
            ov = [min(b[k], hi[k]) - max(a[k], lo[k]) for k in range(3)]
            if min(ov) > (0.0 if kind == 'alcove mouth' else 0.002):
                rec = dict(object=nm, volume=kind, overlap=[round(v, 3) for v in ov], bbox=[[round(v, 3) for v in lo], [round(v, 3) for v in hi]])
                (near if kind == 'alcove mouth' else hits).append(rec)
    LOG['checks'].append(dict(m10_clashes=hits, m10_near_mouth=near))
    log('M10 clashes', [(h['object'], h['volume']) for h in hits]); log('M10 near the alcove mouth', [(h['object']) for h in near])
    return hits, near

# ================================================================================================ apply
def _stage(label, fn, *a, **kw):
    """run one build stage; a failure is logged (with its traceback) and the rest of the package still runs"""
    try: return fn(*a, **kw)
    except Exception as e:
        import traceback; traceback.print_exc(); _note(f'stage {label} failed: {e!r:.200}'); return None

def _m10_only(P0, P1):
    """upgrade path: a scene that already has v8_wallfix from before M10 was built gets only the alcove"""
    w = bpy.data.objects.get('Walls'); WI = WallIndex(w) if w else None
    D10 = m10_data(P0, P1)
    if not D10: _note('M10: no M10 entries in the corrected plan'); return
    mats = m10_materials(D10, WI); cut = m10_cut(D10, WI, mats[0])
    sc = bpy.context.scene
    if not sc.get('v8_wallfix_m10_cut'):
        _cut_walls(cut, WI); sc['v8_wallfix_m10_cut'] = 1
    m10_build(D10, mats); m10_check(D10, cut)

def _save_log():
    try:
        os.makedirs(os.path.dirname(LOGF), exist_ok=True); json.dump(LOG, open(LOGF, 'w'), indent=1)
    except Exception as e: log('log not written:', repr(e)[:120])

def heads_to_linings(WI, prefix=None, cut=True, passes=4):
    """Dec 4 (reviews R r2 / C r4): every rebuilt door lining runs to its new head (2.40) but some wall openings kept the old
    2.10 head (the utility/wet-kitchen door: a wall triangle cut through the casing), and the 2.40 cut left flat downward 'Walls'
    faces at z 2.10 inside 13 openings (a floating pale plank). Cut the wall up to the top of each lining, then delete any
    horizontal Walls face between 1.9 and 2.39 m whose centre lies inside a lining/frame footprint."""
    w = bpy.data.objects.get('Walls')
    if not w: return 0
    cuts = []; boxes = []
    for o in bpy.data.objects:
        if o.type != 'MESH' or not o.name.startswith(prefix or PFX) or not (o.name.endswith(' lining') or o.name.endswith(' frame')): continue
        lo, hi = _wbox(o); boxes.append((lo, hi))
        if not o.name.endswith(' lining') or 'arch' in o.name.lower() or hi.z < 2.2: continue
        ax = 0 if (hi.x - lo.x) < (hi.y - lo.y) else 1           # thickness axis = the lining's shorter plan extent
        a, b = lo.copy(), hi.copy(); a[ax] -= 0.02; b[ax] += 0.02
        a.z, b.z = 1.95, hi.z - 0.0005
        cuts.append((tuple(a), tuple(b), WI.mats[0] if WI else None))
    if cuts and cut: _cut_walls(cuts, WI)
    w = bpy.data.objects.get('Walls'); dead_total = 0
    for _pass in range(passes):     # Dec 4 18:10: one pass left 207 faces in the shipped build (bmesh delete exposes more); loop to 0
        me = w.data; bm = bmesh.new(); bm.from_mesh(me); mw = w.matrix_world; dead = []
        for f in bm.faces:
            vs = [mw @ v.co for v in f.verts]; zs = [v.z for v in vs]
            if max(zs) - min(zs) > 0.003 or not (1.9 < zs[0] < 2.39): continue
            c = sum(vs, Vector()) / len(vs)
            if any(lo.x - 0.005 < c.x < hi.x + 0.005 and lo.y - 0.005 < c.y < hi.y + 0.005 and zs[0] < hi.z - 0.01 for lo, hi in boxes): dead.append(f)
        if dead:
            bmesh.ops.delete(bm, geom=dead, context='FACES_ONLY'); bm.to_mesh(me); me.update()
        bm.free(); dead_total += len(dead)
        if not dead: break
    LOG['notes'].append(f'heads_to_linings[{prefix or PFX}]: {len(cuts) if cut else 0} openings cut up to their lining head, {dead_total} leftover soffit faces removed')
    log('heads_to_linings:', len(cuts) if cut else 0, 'cuts,', dead_total, 'leftover soffit faces removed')
    return dead_total

def apply(log_=None):
    sc = bpy.context.scene
    _port_modules()
    if sc.get('v8_wallfix_applied'):
        if not sc.get('v8_wallfix_m10'):
            P0 = json.load(open(PLAN0)); P1 = json.load(open(PLAN1))
            if _stage('M10 alcove (upgrade)', _m10_only, P0, P1) is None and LOG['m10']: sc['v8_wallfix_m10'] = 1
            _save_log()
        log('already applied'); return LOG
    log('plans:', PLAN0, PLAN1, '| assets:', ASSETS_DIR if HAVE_ASSETS else 'NONE (fallbacks)')
    P0 = json.load(open(PLAN0)); P1 = json.load(open(PLAN1))
    w = bpy.data.objects.get('Walls'); WI = WallIndex(w) if w else None
    D = diff_plans(P0, P1); infills = []; cuts = []; rebuild = []; slides_raised = []
    # ---- 1. remove the old pieces of every changed opening (+ dressing of false windows)
    for d in D:
        wl = d['wall']
        for o in d['rem']:
            p = _piece_for(wl, o)
            if p: _remove_family(p, f"wall {d['wi']} {o['type']} {o['a']:.3f}..{o['b']:.3f} replaced/removed")
            else: LOG['notes'].append(f"no scene piece found for wall {d['wi']} {o['type']} {o['a']}..{o['b']}")
            still = any(min(n['a'], n['b']) < max(o['a'], o['b']) and max(n['a'], n['b']) > min(o['a'], o['b']) and n['type'] == o['type'] for n in d['add'])
            if o['type'] in ('win', 'vent') and not still:
                k = _remove_dressing(wl, oreg(o), f"dressing of false {o['type']} on wall {d['wi']}")
                log(f"wall {d['wi']}: removed {k} dressing objects of the false {o['type']}")
        for o in d['add']:
            rebuild.append((d['wi'], d['wall1'], o))
            if o['type'] == 'slide': slides_raised.append((d['wall1'], o))
        ax, t0, t1 = wall_frame(wl)
        for c in d['infill']:
            lo, hi = world_box(ax, t0, t1, *c); infills.append((d['wi'], lo, hi))
        for c in d['cut']:
            lo, hi = world_box(ax, t0 - 0.002, t1 + 0.002, *c)
            m = None
            if WI:
                cu = (c[0] + c[1]) / 2; cz = min(max((c[2] + c[3]) / 2, 0.3), 2.0)
                for side, s in ((t0, -1), (t1, 1)):
                    p = (cu, side, cz) if ax == 'x' else (side, cu, cz); n = (0, s, 0) if ax == 'x' else (s, 0, 0)
                    mm = WI.material_at(p, n, radius=2.0)
                    if mm is not None and (m is None or 'xt' not in mm.name.lower()): m = mm if m is None or 'ext' in (m.name.lower()) else m
            cuts.append((lo, hi, m or (WI.mats[0] if WI else None))); LOG['cuts'].append(dict(wall=d['wi'], lo=[round(v, 4) for v in lo], hi=[round(v, 4) for v in hi]))
    # ---- 2. infill false / shrunk openings with solid wall (plaster continued)
    for wi, lo, hi in infills:
        fm = _faces_mats(WI, lo, hi) if WI else [None] * 6
        o = _box_mesh(f'{PFX}infill wall {wi} u{(lo[0] if hi[0]-lo[0]>hi[1]-lo[1] else lo[1]):.2f}', lo, hi, fm); _new(o)
        LOG['infill'].append(dict(wall=wi, lo=[round(v, 4) for v in lo], hi=[round(v, 4) for v in hi], mats=[m.name if m else None for m in fm]))
        if w:
            for c in w.users_collection: c.objects.link(o) if o.name not in c.objects else None
    # ---- M10: the old wall-31 segment east of the Bed 3 pier goes in the same boolean
    D10 = m10_data(P0, P1); m10cut = []; m10mats = None
    if D10:
        m10mats = m10_materials(D10, WI); m10cut = m10_cut(D10, WI, m10mats[0]); cuts += m10cut
    # ---- 3. cut new / enlarged openings
    if cuts:
        _cut_walls(cuts, WI); _trim_by_name([(lo, hi) for lo, hi, _ in cuts])
        if m10cut: sc['v8_wallfix_m10_cut'] = 1
    if D10 and _stage('M10 alcove', m10_build, D10, m10mats) is not None:
        m10_check(D10, m10cut); sc['v8_wallfix_m10'] = 1
    # ---- 4. Z3 grille, new openings on new walls (M8 bath3 internal wall is data-only here; Z2 vent through wall 4)
    for g in P1['walls'][1].get('v8_grilles', []): _grille(P1['walls'][1], g, WI)
    # ---- 5. rebuild every changed opening with doors.py
    for wi, wl, o in rebuild:
        park = None
        if wi == 23: park = -1          # FD1: panels park at the south end, the north half (next to the bed foot) is the way out
        try: build_opening(P1, wl, o, park=park)
        except Exception as e:
            import traceback; traceback.print_exc(); LOG['notes'].append(f'build failed wall {wi} {o}: {e!r}'[:300])
    stretch_curtains(slides_raised)
    _stage('door heads to linings', heads_to_linings, WI)
    # ---- 6. structural solids
    rooms = P1['rooms']
    WI2 = WallIndex(w) if w else None
    def room_mat(x, y):
        for r in rooms:
            for x0, y0, x1, y1 in r['rects']:
                if x0 <= x <= x1 and y0 <= y <= y1:
                    best = None; bd = 9
                    for (px, py), n in (((x0, (y0 + y1) / 2), (1, 0)), ((x1, (y0 + y1) / 2), (-1, 0)), (((x0 + x1) / 2, y0), (0, 1)), (((x0 + x1) / 2, y1), (0, -1))):
                        m = WI2.material_at((px, py, 1.2), (n[0], n[1], 0), plane_tol=0.01, radius=3.0)
                        dd = abs(px - x) + abs(py - y)
                        if m is not None and dd < bd: best, bd = m, dd
                    return best
        return WI2.material_at((x, y, 1.2), (1, 0, 0), plane_tol=5, radius=3) if WI2 else None
    made = build_solids(P0, P1, WI2, room_mat)
    # ---- 7. master suite re-plan
    col = _coll(ROOM); lights = []
    M = _stage('master materials', _mats)
    if M is None: _note('master re-plan skipped: materials / v5_master not available'); M = {}
    else: _master_clear()
    if M: _stage('master architecture', _architecture, M, col)
    if M: _stage('master bedroom', _bedroom, M, col, lights)
    if M: _stage('walk-in joinery', _joinery, M, col)
    if M: _stage('walk-in dressing', _walkin_dressing, M, col, lights)
    for l in lights: _link(l, col)
    _stage('door heads to linings (final sweep)', heads_to_linings, None, None, False)   # later stages leave 2.10 soffits again
    _stage('check master', check_master); _stage('check solids', check_solids, made)
    sc['v8_wallfix_applied'] = 1
    _save_log()
    log('removed', len(LOG['removed']), 'created', len(LOG['created']), 'moved', len(LOG['moved']), '->', LOGF)
    for r in LOG['removed']: print('  REMOVED', r)
    return LOG

if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    src, dst = args[0], args[1]
    if os.path.abspath(src) == os.path.abspath(dst): raise SystemExit('refusing to overwrite the input blend')
    bpy.ops.wm.open_mainfile(filepath=src)
    apply()
    bpy.ops.wm.save_as_mainfile(filepath=dst, compress=False)
    print('SAVED', dst, flush=True)
