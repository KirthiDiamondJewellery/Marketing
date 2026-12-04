"""Apartment 13C, v3 build: real-scale shell from the plan + scanned CC0 models + procedural props + PBR surfaces + HDRI daylight.
   python3 build_v3.py            -> out/v3.blend + out/v3_report.json
   env: OUT=path, ROOMS=Living,Dining (dress only some rooms), SUN_AZ, SKY, HDRI_SLOT, NO_DOORS=1, NO_TRIM=1
Inputs: out/Apartment-13C.glb + out/plan.json (from export.sh), assets/manifest_*.json, assets/mapping_default.json, assets/mapping_final.json, mods/*.py
Every placement of the plan (kind, room, footprint, front) is realised, in this order of preference, by
  1. the most specific valid mapping entry (scanned model 'asset' or procedural 'proc'),   2. the built-in default for its kind,   3. the softened primitive."""
import bpy, bmesh, json, math, os, sys, importlib, inspect, traceback, glob
from collections import defaultdict, Counter
from mathutils import Vector, Matrix, noise
S = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(S, 'mods'), os.path.join(S, 'assets', 'tools')]
import common as C
import assetlib
from pbr import pbr_material
OUT = os.environ.get('OUT', os.path.join(S, 'out', 'v3.blend'))
ONLY_ROOMS = [r for r in os.environ.get('ROOMS', '').split(',') if r]
plan = json.load(open(os.path.join(S, 'out', 'plan.json'))); H = plan['H']
ROOM = {r['name']: r for r in plan['rooms']}
MC = plan['materials']
PRINT = {'printIndigo': '#24406b', 'printMustard': '#d9a441', 'printRose': '#c96f5a', 'printIvory': '#f1eadb', 'printTeal': '#1f5d63', 'printSage': '#b9c2a3', 'printClay': '#c17a58',
         'kantha': '#b8336a', 'caneM': '#d9bd8c', 'cane': '#d9bd8c', 'rugDhurrie': '#24406b', 'rugKilim': '#8f2f2a', 'rugKilim2': '#1f5d63', 'rugJaipur': '#d8c7ad', 'rugIndigo': '#2b3f63', 'lampGlow': '#f4e6cc'}
def mname(arg): return arg[4:] if isinstance(arg, str) and arg.startswith('mat:') else None
def mcol(arg, default='#f1eadb'):
    n = mname(arg)
    return (PRINT.get(n) or MC.get(n) or default) if n else default
def arg(p, i, default=None): return p['args'][i] if len(p['args']) > i and p['args'][i] is not None else default
LOG = []
def log(*a): print(*a, flush=True)
def warn(*a): LOG.append(' '.join(str(x) for x in a)); print('WARN', *a, flush=True)

# ------------------------------------------------------------------ modules, manifests, mapping
_MODS = {}
def mod(name):
    if name not in _MODS:
        try: _MODS[name] = importlib.import_module(name)
        except Exception as e: _MODS[name] = None; warn('module', name, 'unavailable:', repr(e)[:200])
    return _MODS[name]
def proc_fn(path):
    try: mn, fn = path.split('.', 1)
    except ValueError: return None
    m = mod(mn); return getattr(m, fn, None) if m else None
def load_json(path, default):
    try: return json.load(open(path))
    except Exception: return default
SURF = {}
for e in load_json(os.path.join(S, 'assets', 'manifest_surfaces.json'), {}).get('entries', []):
    if not e.get('recommended') or e.get('verified') is False: continue
    if e.get('kind') == 'hdri' or os.path.exists(os.path.join(S, 'assets', 'tex', e['id'], 'maps.json')): SURF[e['slot']] = e
MAPPING, ADDITIONS = [], []
for f in ['mapping_default.json'] + [f'manifest_{l}.json' for l in ('seating', 'tables_storage', 'lighting', 'decor', 'plants')] + ['mapping_final.json'] + [x for x in os.environ.get('EXTRA_MAPPING', '').split(',') if x]:
    d = load_json(f if os.path.isabs(f) else os.path.join(S, 'assets', f), {})
    for e in d.get('mapping', []): e['_src'] = f; MAPPING.append(e)
    for e in d.get('additions', []): e['_src'] = f; ADDITIONS.append(e)
cnt = Counter()
for p in plan['placements']: p['_index'] = cnt[(p['room'], p['kind'])]; cnt[(p['room'], p['kind'])] += 1
def has_asset(a): return bool(a) and os.path.exists(os.path.join(S, 'assets', 'lib', a + '.blend'))
def entry_valid(e):
    if e.get('asset'): return has_asset(e['asset'])
    if e.get('proc'): return proc_fn((e['proc'] or {}).get('fn', '')) is not None
    return True                                   # explicit "use the default"
def resolve(p):
    best, bs = None, -1
    for e in MAPPING:
        sel = e.get('select') or {}
        if sel.get('kind') != p['kind']: continue
        if sel.get('room') and sel['room'] != p['room']: continue
        if sel.get('n') is not None and sel['n'] != p['n']: continue
        if sel.get('index') is not None and sel['index'] != p['_index']: continue
        if not entry_valid(e): continue
        sc = (4 if sel.get('n') is not None else 0) + (2 if sel.get('index') is not None else 0) + (1 if sel.get('room') else 0)
        if sc >= bs: best, bs = e, sc
    return best

# ------------------------------------------------------------------ import shell + primitives
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.join(S, 'out', 'Apartment-13C.glb'))
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'; scene.unit_settings.scale_length = 1.0
def path(o):
    p = []
    while o.parent: o = o.parent; p.append(o)
    return p[::-1]
info = {o: (path(o), o.matrix_world.copy()) for o in bpy.data.objects}
for o in info: o.parent = None
for o, (_, mw) in info.items(): o.matrix_world = mw
def base(n): return n.rsplit('.', 1)[0] if n[-4:-3] == '.' and n[-3:].isdigit() else n
SOFT = {'boucle', 'sage', 'clay', 'blush', 'velvetTeal', 'ochre', 'linenSheer', 'linen', 'white', 'ivory', 'mustard', 'rust', 'magenta', 'indigo', 'peacock', 'emerald', 'maroon', 'marigold', 'kantha',
        'printIndigo', 'printMustard', 'printRose', 'printIvory', 'printTeal', 'printSage', 'printClay', 'fabGrey', 'fabBlue', 'fabSand', 'fabRust', 'fabGreen', 'fabMustard', 'fabPlum', 'fabNavy', 'caneM'}
RUG = {'rugDhurrie', 'rugKilim', 'rugKilim2', 'rugJaipur', 'rugIndigo', 'rugA', 'rugB', 'rugC', 'rugD'}
WOOD = {'teak', 'teakDark', 'oakLight', 'oak', 'walnut', 'door', 'entry', 'trunk', 'cab', 'cabIndigo', 'cabGreen'}
LEAF = {'leaf', 'leaf2'}
OPENING_MATS = {'frame', 'glass', 'door', 'entry', 'rail'}
def matname(o): return base(o.data.materials[0].name) if o.data.materials else ''
doorsm = mod('doors'); doors_ok = bool(doorsm and hasattr(doorsm, 'build_openings')) and not os.environ.get('NO_DOORS')
groups, lights = defaultdict(list), []
for o, (p, _) in info.items():
    names = [base(a.name) for a in p]
    if o.type == 'LIGHT': lights.append(o); continue
    if o.type != 'MESH': continue
    if 'Walls' in names:
        if doors_ok and matname(o) in OPENING_MATS: bpy.data.objects.remove(o); continue
        key = ('Structure', 'Walls')
    elif 'Ceilings' in names: key = ('Structure', 'Ceilings')
    elif base(o.name).startswith('Floor'): key = ('Structure', base(o.name))
    elif any(n.startswith('LightFixture ') for n in names): key = (next(n for n in names if n.startswith('LightFixture '))[13:], 'Light fixture')
    elif 'Furniture' in names:
        i = names.index('Furniture'); key = (names[i + 1], names[i + 2] if len(names) > i + 2 else 'Decor')
    else: key = ('Structure', 'Floor slab')
    groups[key].append(o)

# ------------------------------------------------------------------ geometry helpers for placements
ANG = {'S': 0.0, 'E': 90.0, 'N': 180.0, 'W': 270.0}; VEC = {'S': (0, -1), 'N': (0, 1), 'E': (1, 0), 'W': (-1, 0)}; OPP = {'N': 'S', 'S': 'N', 'E': 'W', 'W': 'E'}
ORIGIN_KINDS = {'Plant', 'Pot plant', 'Shrub', 'Tree', 'Tulsi planter', 'Floor lamp', 'Table lamp', 'Vase', 'Urli', 'Candle', 'Lantern', 'Books', 'Pouf', 'Round table', 'Stool'}
PLANT_KINDS = {'Plant', 'Pot plant', 'Shrub', 'Tree'}
HANG_KINDS = {'Pendant lamp'}; WALL_KINDS = {'Mirror', 'Wall art', 'Wall sconce'}
def mode_of(k): return 'origin' if k in ORIGIN_KINDS else 'hang' if k in HANG_KINDS else 'wall' if k in WALL_KINDS else 'foot'
def rect_of(p):
    """footprint (xmin,ymin,xmax,ymax) in metres: the plan rect when the piece was defined by one, else its bbox"""
    a = arg(p, 0)
    if isinstance(a, list) and len(a) == 4 and all(isinstance(v, (int, float)) for v in a):
        r = C.plan_rect(a); return (min(r[0], r[2]), min(r[1], r[3]), max(r[0], r[2]), max(r[1], r[3]))
    b = p['bbox']; return (b[0], b[1], b[3], b[4])
def base_xy(p):
    a = p['args']
    if len(a) > 1 and all(isinstance(v, (int, float)) for v in a[:2]): return C.plan_xy(a[0], a[1])
    x0, y0, x1, y1 = rect_of(p); return ((x0 + x1) / 2, (y0 + y1) / 2)
def room_centre(room):
    r = ROOM[room]['rects'][0]; return ((r[0] + r[2]) / 2, (r[1] + r[3]) / 2)
def side_towards(p, target):
    x0, y0, x1, y1 = rect_of(p); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    if (x1 - x0) < (y1 - y0): return 'E' if target[0] > cx else 'W'
    return 'N' if target[1] > cy else 'S'
def nearest_wall_side(p):
    b = p['bbox']; cx, cy = (b[0] + b[3]) / 2, (b[1] + b[4]) / 2; best = None
    for r in ROOM[p['room']]['rects']:
        for side, d in (('W', abs(cx - r[0])), ('E', abs(cx - r[2])), ('S', abs(cy - r[1])), ('N', abs(cy - r[3]))):
            if best is None or d < best[1]: best = (side, d, r)
    return best
def meshes_of(root): return [o for o in C.family(root) if o.type == 'MESH']
def bounds_of(root):
    ms = meshes_of(root)
    if not ms: bpy.context.view_layer.update(); t = root.matrix_world.translation.copy(); return t, t.copy()
    return C.bounds(ms)
SOLIDS = [w['rect'] for w in plan['walls']] + [a['rect'] for a in plan['accents']]
def wall_plane(F, b, tol=0.09):
    """coordinate of the wall (or wallpaper panel) surface behind a wall piece that faces F and whose primitive bbox is b"""
    ax = 0 if F in ('E', 'W') else 1; pos = F in ('E', 'N')            # piece faces +axis: the wall is on its - side
    back = b[ax] if pos else b[ax + 3]; lo, hi = (b[1], b[4]) if ax == 0 else (b[0], b[3]); best = None
    for w in SOLIDS:
        o0, o1 = (w[1], w[3]) if ax == 0 else (w[0], w[2])
        if o1 < lo or o0 > hi: continue
        face = w[ax + 2] if pos else w[ax]
        if abs(face - back) > tol: continue
        if best is None or (face > best if pos else face < best): best = face
    return back if best is None else best
def settle(r, p, F=None, mode=None, angle=None, rotz=0.0, lift=0.0, z=None):
    """rotate a library-convention piece (front -Y) and move it onto placement p"""
    b = p['bbox']; mode = mode or mode_of(p['kind']); zz = b[2] if z is None else z
    if mode == 'origin':
        x, y = base_xy(p); r.rotation_euler = (0, 0, math.radians((ANG[F] if F else 0.0) + rotz)); r.location = (x, y, zz + lift); return r
    if mode == 'hang':
        x, y = base_xy(p); r.rotation_euler = (0, 0, math.radians(rotz)); r.location = (x, y, H if z is None else z); return r
    if mode == 'wall':
        F = F or 'S'; r.rotation_euler = (0, 0, math.radians(ANG[F] + rotz)); r.location = ((b[0] + b[3]) / 2, (b[1] + b[4]) / 2, (b[2] + b[5]) / 2)
        lo, hi = bounds_of(r); d = Vector(((b[0] + b[3]) / 2 - (lo.x + hi.x) / 2, (b[1] + b[4]) / 2 - (lo.y + hi.y) / 2, (b[2] + b[5]) / 2 - (lo.z + hi.z) / 2 + lift))
        wp = wall_plane(F, b)
        if F == 'E': d.x = wp - lo.x
        elif F == 'W': d.x = wp - hi.x
        elif F == 'N': d.y = wp - lo.y
        else: d.y = wp - hi.y
        r.location = Vector(r.location) + d; return r
    x0, y0, x1, y1 = rect_of(p)
    r.rotation_euler = (0, 0, math.radians((angle if angle is not None else (ANG[F] if F else 0.0)) + rotz)); r.location = ((x0 + x1) / 2, (y0 + y1) / 2, zz)
    lo, hi = bounds_of(r); d = Vector(((x0 + x1) / 2 - (lo.x + hi.x) / 2, (y0 + y1) / 2 - (lo.y + hi.y) / 2, zz + lift - lo.z))
    if F:                                           # back flush with the back of the footprint
        fx, fy = VEC[F]
        if fx > 0: d.x = x0 - lo.x
        elif fx < 0: d.x = x1 - hi.x
        elif fy > 0: d.y = y0 - lo.y
        else: d.y = y1 - hi.y
    r.location = Vector(r.location) + d; return r
def attach(child, root):
    bpy.context.view_layer.update(); mw = child.matrix_world.copy(); child.parent = root; child.matrix_world = mw

def simple_pot(name, radius=0.2, height=0.34, color='#b5673f'):
    """fallback planter (used when mods/decor.py is missing): returns root with soil_z / soil_r"""
    root = C.new_root(name); m = C.mat('Pot ' + color, color, 0.75); C.add_bump(m, scale=120, strength=0.15)
    prof = [(0.0, 0.0), (radius * 0.62, 0.0), (radius * 0.7, 0.02), (radius * 0.96, height * 0.9), (radius * 1.0, height * 0.92), (radius * 1.0, height), (radius * 0.9, height), (radius * 0.86, height - 0.04), (0.0, height - 0.04)]
    bm = bmesh.new(); seg = 40
    rings = [[bm.verts.new((rr * math.cos(2 * math.pi * i / seg), rr * math.sin(2 * math.pi * i / seg), z)) for i in range(seg)] if rr > 0 else [bm.verts.new((0, 0, z))] for rr, z in prof]
    for a, b_ in zip(rings, rings[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            if len(a) == 1: bm.faces.new((a[0], b_[i], b_[j]))
            elif len(b_) == 1: bm.faces.new((a[i], b_[0], a[j]))
            else: bm.faces.new((a[i], b_[i], b_[j], a[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o = C.obj_from_bm(name + ' pot', bm, m); C.smooth(o, 50)
    soil = C.cyl(name + ' soil', radius * 0.87, 0.02, (0, 0, height - 0.035), C.mat('Soil', '#2b2018', 0.95), segments=32)
    C.adopt(root, o, soil); root['soil_z'] = height - 0.025; root['soil_r'] = radius * 0.86; root['dims'] = (radius * 2, radius * 2, height); return root
def make_pot(name, spec):
    spec = spec or {}; kw = dict(radius=spec.get('radius') or 0.2, height=spec.get('height') or 0.34, style=spec.get('style') or 'terracotta', color=spec.get('color'))
    fn = proc_fn('decor.make_planter')
    if fn:
        try:
            sig = inspect.signature(fn).parameters; r = fn(name, **{k: v for k, v in kw.items() if k in sig and v is not None})
            if 'soil_z' not in r: r['soil_z'] = kw['height'] - 0.03
            return r
        except Exception as e: warn('make_planter failed', repr(e)[:160])
    return simple_pot(name, kw['radius'], kw['height'], kw['color'] or {'terracotta': '#b5673f', 'ceramic': '#2a6a6c', 'brass': '#b8893a', 'basket': '#c9a36b', 'concrete': '#bdb8ae'}.get(kw['style'], '#b5673f'))

def call_proc(fnpath, name, kwargs, p=None, F=None, long_is_width=True):
    """call a procedural builder; fills width/depth/length/radius from the placement footprint. returns (root, angle or None)"""
    fn = proc_fn(fnpath)
    if fn is None: raise RuntimeError('no such builder ' + fnpath)
    sig = inspect.signature(fn).parameters; kw = dict(kwargs or {}); angle = None
    if p is not None and mode_of(p['kind']) == 'foot':
        x0, y0, x1, y1 = rect_of(p); wx, wy = x1 - x0, y1 - y0
        if F: across, along = (wx, wy) if F in ('N', 'S') else (wy, wx)
        elif long_is_width: across, along = max(wx, wy), min(wx, wy); angle = 90.0 if wy > wx else 0.0
        else: across, along = min(wx, wy), max(wx, wy); angle = 90.0 if wx > wy else 0.0
        for a_, v in (('width', across), ('depth', along), ('length', along)):
            if a_ in sig and a_ not in kw: kw[a_] = v
    elif p is not None and 'radius' in sig and 'radius' not in kw and p['kind'] in ('Round table', 'Pouf', 'Urli'):
        b = p['bbox']; kw['radius'] = min(b[3] - b[0], b[4] - b[1]) / 2
    if not any(q.kind == q.VAR_KEYWORD for q in sig.values()):
        for a_ in [a_ for a_ in kw if a_ not in sig]: warn('dropping unknown argument', a_, 'for', fnpath); del kw[a_]
    return fn(name, **kw), angle
def build_proc(p, fnpath, kwargs, e=None, F=None, mode=None, z=None):
    e = e or {}; F = F or e.get('front') or p.get('front'); k = p['kind']
    if k == 'Wall sconce' and not F: F = OPP[nearest_wall_side(p)[0]]
    r, angle = call_proc(fnpath, p['name'], kwargs, p, F, k != 'Rug')
    return settle(r, p, F, mode, angle=angle, rotz=e.get('rotz') or 0.0, lift=e.get('lift') or 0.0, z=z)
def build_asset(p, e):
    k = p['kind']; mode = mode_of(k); F = e.get('front') or p.get('front'); b = p['bbox']; name = p['name']
    r = assetlib.instance(e['asset'], name, recolor=e.get('recolor')); aw, ad, ah = (max(float(v), 1e-4) for v in r['dims'])
    x0, y0, x1, y1 = rect_of(p); wx, wy, wz = x1 - x0, y1 - y0, b[5] - b[2]; rotz = e.get('rotz') or 0.0; lift = e.get('lift') or 0.0; mul = e.get('scale') or 1.0
    fit = e.get('fit') or ('height' if k in PLANT_KINDS else 'keep' if mode in ('origin', 'hang') or k in ('Chair', 'Armchair') else 'footprint')
    if mode == 'wall':
        F = F or 'S'; tw = wy if F in ('E', 'W') else wx; s = (min(tw / aw, wz / ah) if fit != 'keep' else 1.0) * mul; r.scale = (s, s, s)
        return settle(r, p, F, 'wall', rotz=rotz, lift=lift)
    if mode in ('origin', 'hang'):
        bw, bd = b[3] - b[0], b[4] - b[1]; pot = None; base_z = 0.0
        if k in PLANT_KINDS and e.get('pot'): pot = make_pot(name + ' planter', e['pot']); base_z = float(pot['soil_z'])
        s = (max(0.05, wz - base_z) / ah if fit == 'height' else min(bw / aw, bd / ad) if fit in ('footprint', 'width') else 1.0) * mul
        if k in PLANT_KINDS: s = min(max(s, 0.2), 5.0)
        r.scale = (s, s, s)
        if mode == 'hang':
            hb = arg(p, 2, b[2]); zb = min(hb, H - ah * s) if isinstance(hb, (int, float)) else H - ah * s; settle(r, p, None, 'hang', rotz=rotz, z=zb + lift)
            gap = H - (zb + lift + ah * s)
            if gap > 0.02: rod = C.cyl(name + ' rod', 0.008, gap, (r.location.x, r.location.y, H - gap / 2), C.mat('Lamp rod', '#2a2018', 0.4, 0.8), segments=12); attach(rod, r)
            return r
        settle(r, p, F, 'origin', rotz=rotz, lift=lift + base_z)
        if pot is not None: pot.location = (r.location.x, r.location.y, b[2] + lift); attach(r, pot); return pot
        return r
    angle = ANG[F] if F else (90.0 if ((aw >= ad) != (wx >= wy)) else 0.0)
    quarter = int(round(angle / 90.0)) % 2 == 1; tw, td = (wy, wx) if quarter else (wx, wy)
    if fit == 'footprint':
        sx, sy = tw / aw, td / ad; s = min(sx, sy)
        if e.get('stretch'): sx, sy = min(sx, s * 1.2), min(sy, s * 1.2); sz = min(max(wz / ah, s * 0.85), s * 1.15)
        else: sx = sy = sz = s
    elif fit == 'height': sx = sy = sz = wz / ah
    elif fit == 'width': sx = sy = sz = tw / aw
    else: sx = sy = sz = 1.0
    sx, sy, sz = sx * mul, sy * mul, sz * mul
    if not (0.6 <= sx <= 1.7): warn('scale out of range', name, e['asset'], round(sx, 2))
    r.scale = (sx, sy, sz); return settle(r, p, F, 'foot', angle=angle, rotz=rotz, lift=lift)

# ------------------------------------------------------------------ built-in defaults per kind
ART_STYLE = {'Foyer': 'miniature', 'Living': 'abstract', 'Dining': 'botanical', 'Master Bedroom': 'textile'}
def default_for(p):
    k, name, room = p['kind'], p['name'], p['room']; b = p['bbox']; F = p.get('front'); outdoor = bool(ROOM.get(room, {}).get('outdoor'))
    x0, y0, x1, y1 = rect_of(p); wx, wy, wz = x1 - x0, y1 - y0, b[5] - b[2]
    across, along = ((wx, wy) if F in ('N', 'S') else (wy, wx)) if F else (max(wx, wy), min(wx, wy))
    def P_(fn, **kw):
        if proc_fn(fn) is None: return None, None
        return (lambda: build_proc(p, fn, {k_: v for k_, v in kw.items() if v is not None})), 'proc:' + fn
    if k == 'Bed':
        o = arg(p, 4, {}) if isinstance(arg(p, 4, {}), dict) else {}
        style = 'simple' if 'Maid' in room else 'cane' if o.get('headM') == 'mat:cane' else 'upholstered' if o.get('headM') else 'teak'
        return P_('bed.make_bed', style=style, head_color=mcol(o.get('headM'), '#c17a58'), cover_color=mcol(arg(p, 2)), runner_color=mcol(o['runner']) if o.get('runner') else None,
                  accent_color=mcol(o['accent']) if o.get('accent') else None, wood=mcol(arg(p, 3), '#4a2c1a'), pillows=2 if across > 1.3 else 1)
    if k == 'Wardrobe': return P_('storage.make_wardrobe', height=arg(p, 3, 2.35), style='antique' if arg(p, 4) else 'modern', wood=mcol(arg(p, 2), '#8a5a33'))
    if k == 'TV unit' and proc_fn('storage.make_tv_console'):
        def fn():
            r = build_proc(p, 'storage.make_tv_console', dict(height=0.48, wood=mcol(arg(p, 2), '#8a5a33')))
            tvf = proc_fn('storage.make_tv')
            if tvf:
                t = tvf(name + ' TV', width=1.45); t.rotation_euler = (0, 0, math.radians(ANG[F])); wp = wall_plane(F, [x0, y0, 0, x1, y1, 2]); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
                t.location = (wp if F in ('E', 'W') else cx, wp if F in ('N', 'S') else cy, 1.34); p['_extra'] = [t]
            return r
        return fn, 'proc:storage.make_tv_console'
    if k == 'Curtains' and proc_fn('soft.make_curtain'):
        F2 = side_towards(p, room_centre(room)); span = max(wx, wy)
        def fn():
            r = proc_fn('soft.make_curtain')(name, width=max(0.6, span - 0.24), height=2.55, color=mcol(arg(p, 4), '#f4eee2'), sheer=True, side='both', gather=0.26)
            r.location = ((x0 + x1) / 2, (y0 + y1) / 2, 0); r.rotation_euler = (0, 0, math.radians(ANG[F2])); return r
        return fn, 'proc:soft.make_curtain'
    if k == 'Rug':
        mn = mname(arg(p, 1)) or ''; pat = {'rugDhurrie': 'dhurrie', 'rugKilim': 'kilim', 'rugKilim2': 'kilim', 'rugJaipur': 'jaipur', 'kantha': 'kantha', 'rugIndigo': 'indigo_stripe'}.get(mn, 'dhurrie')
        cols = {'rugKilim2': ['#1f5d63', '#efe4d0', '#c4562f', '#d9a441'], 'rugKilim': ['#8f2f2a', '#efe4d0', '#24406b', '#d9a441']}.get(mn)
        return P_('soft.make_rug', pattern=pat, colors=cols)
    if k == 'Pouf': return P_('soft.make_pouf', radius=min(b[3] - b[0], b[4] - b[1]) / 2, height=wz, color=mcol(arg(p, 3), '#c17a58'))
    if k == 'Floor lamp': return P_('lamps.make_floor_lamp', height=1.62)
    if k == 'Table lamp':
        bm_ = mname(arg(p, 3)) or 'brass'
        return P_('lamps.make_table_lamp', height=0.52, base='brass' if bm_ == 'brass' else 'ceramic', base_color=mcol(arg(p, 3), '#b8893a'))
    if k == 'Pendant lamp':
        m_ = mname(arg(p, 4)) or 'cane'; hb = arg(p, 2, 1.7)
        return P_('lamps.make_pendant', style='cane_dome' if m_ == 'cane' else 'brass_lantern' if room == 'Foyer' else 'brass_cone', radius=arg(p, 3, 20) * 0.01, drop=H - hb)
    if k == 'Wall sconce' and proc_fn('lamps.make_sconce'):
        side, d, rr = nearest_wall_side(p); cx, cy = (b[0] + b[3]) / 2, (b[1] + b[4]) / 2
        if side == 'W': cx = rr[0]
        elif side == 'E': cx = rr[2]
        elif side == 'S': cy = rr[1]
        else: cy = rr[3]
        def fn():
            r = proc_fn('lamps.make_sconce')(name); r.location = (cx, cy, arg(p, 2, 1.7)); r.rotation_euler = (0, 0, math.radians(ANG[OPP[side]])); return r
        return fn, 'proc:lamps.make_sconce'
    if k == 'Jhoola swing' and proc_fn('storage.make_swing'):
        ch = 2.35 if outdoor else H
        def fn():
            r = build_proc(p, 'storage.make_swing', dict(ceiling_h=ch), z=0.0)
            if outdoor:                                # a teak pergola frame to hang it from
                teak = C.mat('Pergola teak', '#6a4326', 0.5); fx, fy = VEC[F]; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; px_, py_ = abs(fy), abs(fx); hw = across / 2 + 0.2
                parts = [C.box(name + ' beam', (px_ * (2 * hw + 0.3) + py_ * 0.12, py_ * (2 * hw + 0.3) + px_ * 0.12, 0.14), (cx, cy, ch + 0.07), teak, bevel=0.012)]
                parts += [C.box(name + ' post', (0.12, 0.12, ch), (cx + px_ * hw * sg, cy + py_ * hw * sg, ch / 2), teak, bevel=0.012) for sg in (-1, 1)]
                for o_ in parts: attach(o_, r)
            return r
        return fn, 'proc:storage.make_swing'
    if k == 'Mandir' and proc_fn('storage.make_mandir'):
        Fm = F or side_towards(p, room_centre(room))
        return (lambda: build_proc(p, 'storage.make_mandir', dict(height=1.95), F=Fm)), 'proc:storage.make_mandir'
    if k == 'Jaali screen': return P_('storage.make_jaali_screen', height=2.2, thickness=0.04)
    if k == 'Sofa':
        mn = mname(arg(p, 2)) or ''; sc = [mcol(c) for c in arg(p, 3, [])] if isinstance(arg(p, 3), list) else None
        return P_('seating.make_sofa', style='velvet' if 'velvet' in mn.lower() else 'boucle', color=mcol(arg(p, 2), '#efe7d8'), scatter=sc)
    if k == 'Armchair': return P_('seating.make_armchair', style='outdoor' if outdoor else 'cane', wood='#6a4326' if outdoor else '#5a3620', cushion_color=mcol(arg(p, 4) or arg(p, 3), '#efe7d8'))
    if k == 'Chair':
        style = 'carver' if room == 'Dining' and F in ('N', 'S') else 'desk' if room.startswith('Bedroom') else 'cane'
        return P_('seating.make_dining_chair', style=style, wood='#c7a274' if style == 'desk' else '#5a3620', seat_color=mcol(arg(p, 3), '#efe7d8'))
    if k == 'Bench': return P_('seating.make_bench', height=0.46, wood=mcol(arg(p, 1), '#8a5a33'), cushion_color=mcol(arg(p, 2)) if arg(p, 2) else None, style='upholstered' if room == 'Master Bedroom' else 'plank')
    if k == 'Stool': return P_('seating.make_stool', height=0.68)
    if k == 'Table':
        h = arg(p, 1, 0.76); style = 'dining' if room == 'Dining' else 'desk' if h > 0.6 and (room.startswith('Bedroom') or 'Maid' in room) else 'side'
        return P_('casegoods.make_table', height=h, style=style, wood=mcol(arg(p, 2), '#8a5a33'))
    if k == 'Round table':
        rad = min(b[3] - b[0], b[4] - b[1]) / 2; h = arg(p, 3, 0.4); top = mname(arg(p, 4)) or ''
        style = ('brass_tray' if outdoor else 'marble') if rad >= 0.33 else 'brass_tray' if top == 'brass' else 'teak_drum'
        return P_('casegoods.make_round_table', radius=rad, height=h, style=style, wood=mcol(arg(p, 5) or arg(p, 4), '#8a5a33') if top != 'brass' else '#5a3620')
    if k == 'Console': return P_('casegoods.make_console', height=arg(p, 2, 0.8), style='antique' if mname(arg(p, 1)) == 'teakDark' else 'cane', wood=mcol(arg(p, 1), '#4a2c1a'))
    if k == 'Nightstand':
        mn = mname(arg(p, 1)) or 'teakDark'
        return P_('casegoods.make_nightstand', height=0.52, style='oak' if mn == 'oakLight' else 'teak', wood=mcol(arg(p, 1), '#4a2c1a'))
    if k == 'Mirror': return P_('decor.make_mirror', radius=arg(p, 3, 36) * 0.01, style='brass_round')
    if k == 'Wall art': return P_('decor.make_art', width=wy if F in ('E', 'W') else wx, height=wz, style=ART_STYLE.get(room, 'abstract'), frame='teak', seed=p['n'])
    if k == 'Vase':
        fl = mname(arg(p, 4)) or 'marigold'
        return P_('decor.make_vase', height=0.3, style='ceramic', color=mcol(arg(p, 3), '#2a6a6c'), stems='marigold' if fl in ('marigold', 'magenta') else 'eucalyptus')
    if k == 'Urli': return P_('decor.make_urli', radius=arg(p, 3, 17) * 0.01)
    if k == 'Books': return P_('decor.make_books')
    if k == 'Candle': return P_('decor.make_candle')
    if k == 'Lantern': return P_('decor.make_lantern')
    if k == 'Tulsi planter': return P_('decor.make_tulsi')
    return None, None
kitchenm = mod('kitchen'); bathm = mod('bath'); trimm = mod('trim'); wallm = mod('wallpapers')
kitchen_ok = bool(kitchenm and hasattr(kitchenm, 'build_kitchen')) and (not ONLY_ROOMS or 'Kitchen' in ONLY_ROOMS)
bath_ok = bool(bathm and hasattr(bathm, 'build_bathrooms')) and not ONLY_ROOMS
def builder_for(p):
    k = p['kind']; e = resolve(p)
    if k == 'Counter' and p['room'] == 'Kitchen' and kitchen_ok: return (lambda: None), 'proc:kitchen'
    if k in ('Vanity', 'WC', 'Shower') and bath_ok: return (lambda: None), 'proc:bath'
    if e and e.get('asset'): return (lambda: build_asset(p, e)), 'asset:' + e['asset']
    if e and e.get('proc'): return (lambda: build_proc(p, e['proc']['fn'], e['proc'].get('kwargs') or {}, e)), 'proc:' + e['proc']['fn']
    return default_for(p)

decisions = {}
for p in plan['placements']:
    if ONLY_ROOMS and p['room'] not in ONLY_ROOMS: continue
    try: fn, tag = builder_for(p)
    except Exception as ex: warn('builder_for failed', p['name'], repr(ex)[:200]); fn = tag = None
    if fn: decisions[p['name']] = (p, fn, tag)
replaced_keys = {(p['room'], f"{p['kind']} #{p['n']}") for p, _, _ in decisions.values()}
if kitchen_ok: replaced_keys.add(('Kitchen', 'Decor'))
def is_ceiling_piece(a): return (a.get('location') or [0, 0, 0])[2] > 1.9 and not a.get('drop', True)
ROOM_PEND = set()
if proc_fn('lamps.make_pendant'):
    for r in plan['rooms']:
        if not r.get('pend') or (ONLY_ROOMS and r['name'] not in ONLY_ROOMS): continue
        replaced_keys.add((r['name'], 'Light fixture'))
        if not any(a.get('room') == r['name'] and is_ceiling_piece(a) and math.hypot(a['location'][0] - r['light'][0], a['location'][1] - r['light'][1]) < 0.7 for a in ADDITIONS): ROOM_PEND.add(r['name'])
for r in plan['rooms']:
    if r['outdoor']: replaced_keys.add((r['name'], 'Light fixture'))
for key in list(groups):
    if key in replaced_keys:
        for o in groups.pop(key): bpy.data.objects.remove(o)
log('replacing', len(decisions), 'of', len(plan['placements']), 'placements;', dict(Counter(t.split(':')[0] for _, _, t in decisions.values())))

# ------------------------------------------------------------------ soften what stays primitive
for key, objs in groups.items():
    for o in objs:
        me = o.data.copy(); o.data = me
        bm = bmesh.new(); bm.from_mesh(me); bm.transform(o.matrix_world)
        if key[0] != 'Structure':
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); mn = matname(o)
            if len(bm.verts) == 8 and mn not in ('glass', 'jaali', 'water', 'screen', 'mirror'):
                d = sorted((max(v.co[i] for v in bm.verts) - min(v.co[i] for v in bm.verts)) for i in range(3))
                w = 0.05 if mn in SOFT else 0.004 if mn in RUG else 0.007 if mn in WOOD else 0.004
                w = min(w, d[0] * 0.42, d[1] * 0.3)
                if w > 0.0008: bmesh.ops.bevel(bm, geom=list(bm.edges), offset=w, offset_type='OFFSET', segments=4 if mn in SOFT else 2, profile=0.5, affect='EDGES', clamp_overlap=True)
            elif mn in LEAF:
                for v in bm.verts:
                    n = v.normal if v.normal.length else v.co.normalized()
                    v.co += n * (noise.noise(v.co * 5.0) * 0.07 + noise.noise(v.co * 14.0) * 0.025)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            for f in bm.faces: f.smooth = True
        bm.to_mesh(me); bm.free(); o.matrix_world = Matrix.Identity(4)
        if key[0] != 'Structure':
            try: me.set_sharp_from_angle(angle=math.radians(38))
            except Exception: pass
for o in [o for o in bpy.data.objects if o.type == 'EMPTY']: bpy.data.objects.remove(o)

def coll(name, parent=None):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in (parent or scene.collection).children: (parent or scene.collection).children.link(c)
    return c
structure, rooms_c, lighting = coll('Structure'), coll('Rooms'), coll('Sun & Camera')
def move(o, c):
    for u in list(o.users_collection): u.objects.unlink(o)
    c.objects.link(o)
def link_to(root, room):
    c = coll(room, rooms_c) if room in ROOM or room == 'Master Balcony' else structure
    for o in C.family(root): move(o, c)
for (room, kind), objs in sorted(groups.items(), key=lambda kv: str(kv[0])):
    a = objs[0]
    if len(objs) > 1:
        with bpy.context.temp_override(active_object=a, selected_editable_objects=objs, selected_objects=objs): bpy.ops.object.join()
    with bpy.context.temp_override(active_object=a, selected_editable_objects=[a], selected_objects=[a]): bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY', center='BOUNDS')
    a.name = kind if room == 'Structure' else f'{room} – {kind}'; a.data.name = a.name
    if room != 'Structure': m = a.modifiers.new('Weighted normals', 'WEIGHTED_NORMAL'); m.keep_sharp = True
    move(a, structure if room == 'Structure' else coll(room, rooms_c))
ceil = bpy.data.objects.get('Ceilings')

# ------------------------------------------------------------------ surface materials (PBR, world-space mapped)
origin = bpy.data.objects.new('World origin (texture space)', None); structure.objects.link(origin)
def worldspace(m):
    for n in m.node_tree.nodes:
        if n.type == 'TEX_COORD': n.object = origin
    return m
def surf(slot, name, tint=None, **kw):
    e = SURF.get(slot)
    if not e: return None
    return bpy.data.materials.get(name) or pbr_material(name, e['id'], tile=e.get('tile_m') or 1.0, tint=C.col(tint) if tint else None, **kw)
def Pn(m): return next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
def setv(p, k, v):
    if k in p.inputs: p.inputs[k].default_value = v
def swap(old, new):
    if not new or old is new: return
    for me in bpy.data.meshes:
        for i, m in enumerate(me.materials):
            if m is old: me.materials[i] = new
WALLKEYS = ['jaal_sage', 'palm_dark', 'buta_indigo', 'jaal_rose', 'buta_ochre', 'leaf_light', 'buta_teal']
FLOORSLOT = {'Floor oak': ('floor_oak', dict(rotz=float(os.environ.get('PLANK_ROT', '90')))), 'Floor bathp': ('tile_bath', {}), 'Floor kota': ('stone_kota', {}), 'Floor terra': ('tile_terracotta', {}), 'Floor deck': ('deck_wood', {}), 'Floor grass': ('grass', {}), 'Floor bath': ('tile_bath', {})}
wall_fn = getattr(wallm, 'make_wallpaper_material', None) if wallm else None
matlog = Counter()
for m in list(bpy.data.materials):
    if not m.node_tree: continue
    n = base(m.name); p = Pn(m)
    if not p: continue
    new = None
    try:
        if n in FLOORSLOT: slot, kw = FLOORSLOT[n]; new = surf(slot, 'PBR ' + n, **kw); new and worldspace(new)
        elif n.startswith('Paint ') or n in ('neutral', 'ext', 'ceil'):
            room = n[6:] if n.startswith('Paint ') else None
            if room == 'Powder Room' and wall_fn: new = wall_fn('powder_palm')
            else:
                tint = ROOM[room]['paint'] if room in ROOM and ROOM[room]['paint'] else {'neutral': '#f4f2ee', 'ext': '#e9e3d8', 'ceil': '#fafafa'}.get(n, '#f1e9da')
                new = surf('wall_plaster', 'Plaster ' + n, tint=tint); new and worldspace(new)
        elif n.startswith('Wallpaper ') and wall_fn:
            i = int(n.split()[1]) - 1
            if 0 <= i < len(WALLKEYS): new = wall_fn(WALLKEYS[i])
        elif n == 'boucle': new = surf('fabric_boucle', 'Fabric boucle', tint=MC.get(n))
        elif n == 'velvetTeal': new = surf('fabric_velvet', 'Fabric velvet teal', tint=MC.get(n))
        elif n in ('linen', 'linenSheer', 'white'): new = surf('fabric_linen', 'Fabric ' + n, tint=MC.get(n))
        elif n in SOFT and n not in ('kantha', 'caneM'): new = surf('fabric_cotton', 'Fabric ' + n, tint=PRINT.get(n) or MC.get(n))
        elif n in RUG: new = surf('rug_weave', 'Rug ' + n, tint=PRINT.get(n) or MC.get(n))
        elif n in ('cane', 'caneM'): new = surf('cane_rattan', 'Cane')
        elif n in ('teakDark', 'walnut', 'entry'): new = surf('wood_teak_dark', 'Wood ' + n)
        elif n in ('teak', 'oak', 'door', 'trunk'): new = surf('wood_teak', 'Wood ' + n)
        elif n == 'oakLight': new = surf('wood_oak_light', 'Wood oak light')
        elif n in ('quartz', 'stone'): new = surf('stone_quartz', 'Stone ' + n)
        elif n == 'brass': new = surf('metal_brass', 'Brass')
    except Exception as e: warn('material', n, repr(e)[:160])
    if new: swap(m, new); matlog['pbr'] += 1; continue
    matlog['fallback'] += 1
    if n == 'glass':
        setv(p, 'Base Color', (0.9, 0.97, 1, 1)); setv(p, 'Alpha', 0.1); setv(p, 'Roughness', 0.02); setv(p, 'Metallic', 0.0)
        if hasattr(m, 'surface_render_method'): m.surface_render_method = 'BLENDED'
    elif n == 'mirror': setv(p, 'Metallic', 1.0); setv(p, 'Roughness', 0.03); setv(p, 'Base Color', (0.92, 0.94, 0.95, 1))
    elif n == 'brass': setv(p, 'Metallic', 1.0); setv(p, 'Base Color', (0.78, 0.57, 0.22, 1)); setv(p, 'Roughness', 0.28)
    elif n == 'lampGlow': setv(p, 'Emission Color', (1.0, 0.72, 0.42, 1)); setv(p, 'Emission Strength', 4.0)
    elif n in ('quartz', 'stone', 'ceramic'): setv(p, 'Roughness', 0.18); setv(p, 'Coat Weight', 0.15)
    elif n in SOFT or n in RUG or n in WOOD or n in LEAF or n.startswith('Paint ') or n.startswith('Wallpaper') or n in ('neutral', 'ext', 'ceil', 'terracotta', 'cane'):
        C.add_bump(m, scale=380 if n in SOFT else 150 if n in RUG else 60 if n in WOOD else 70, strength=0.3 if n in SOFT or n in RUG else 0.12)
        setv(p, 'Roughness', 0.95 if n in SOFT or n in RUG else 0.45 if n in WOOD else 0.85)
log('materials', dict(matlog), '| surface slots', sorted(SURF))

# ------------------------------------------------------------------ build replacements
done, failed = Counter(), []
def run(p, fn, tag):
    try:
        r = fn()
        if r is not None:
            link_to(r, p['room']); p['_root'] = r
            for x in p.get('_extra', []): link_to(x, p['room'])
        done[tag.split(':')[0]] += 1; p['_tag'] = tag
    except Exception as e:
        failed.append(p['name']); warn('FAILED', p['name'], tag, repr(e)[:300]); traceback.print_exc()
def is_surface_item(p): return p['bbox'][2] > 0.06 and mode_of(p['kind']) not in ('hang', 'wall') and p['kind'] not in ('Curtains', 'TV unit')
floor_items = [d for d in decisions.values() if not is_surface_item(d[0])]
surface_items = [d for d in decisions.values() if is_surface_item(d[0])]
for p, fn, tag in floor_items: run(p, fn, tag)
def positional(label, fn, room):
    try:
        r = fn()
        if r is not None: link_to(r, room)
        done[label] += 1
    except Exception as e: warn(label, 'failed', repr(e)[:300]); traceback.print_exc()
if kitchen_ok: positional('kitchen', lambda: kitchenm.build_kitchen('Kitchen fitout'), 'Kitchen')
if bath_ok: positional('bath', lambda: bathm.build_bathrooms(plan), 'Structure')
if doors_ok: positional('doors', lambda: doorsm.build_openings(plan), 'Structure')
if trimm and hasattr(trimm, 'build_trim') and not os.environ.get('NO_TRIM'): positional('trim', lambda: trimm.build_trim(plan), 'Structure')
if ceil: ceil.hide_viewport = False; ceil.hide_render = False

def support_z(x, y, zg, half=0.06):
    """height of the surface under (x, y) near the expected height zg"""
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); best = None
    for dx, dy in ((0, 0), (half, 0), (-half, 0), (0, half), (0, -half)):
        hit, loc, nor, idx, ob, mw = scene.ray_cast(dg, Vector((x + dx, y + dy, zg + 0.45)), Vector((0, 0, -1)), distance=1.3)
        if hit and abs(loc.z - zg) < 0.42 and (best is None or loc.z > best): best = loc.z
    return best
for p, fn, tag in sorted(surface_items, key=lambda d: d[0]['bbox'][2]):
    b = p['bbox']; cx, cy = base_xy(p); z = support_z(cx, cy, b[2])
    run(p, fn, tag); r = p.get('_root')
    if r is not None and z is not None: r.location.z += z - b[2]
    elif r is not None: warn('no support found under', p['name'])
for p in plan['placements']:                       # kept primitives that sit on replaced furniture follow the new surface
    if p['name'] in decisions or not is_surface_item(p): continue
    o = bpy.data.objects.get(p['name'])
    if not o: continue
    b = p['bbox']; o.hide_viewport = True; z = support_z((b[0] + b[3]) / 2, (b[1] + b[4]) / 2, b[2]); o.hide_viewport = False
    if z is not None and abs(z - b[2]) > 0.004: o.location.z += z - b[2]
# nightstands carried a small lamp in the plan
tl = proc_fn('lamps.make_table_lamp')
for p in plan['placements']:
    r = p.get('_root')
    if p['kind'] != 'Nightstand' or r is None or not tl: continue
    try:
        lo, hi = bounds_of(r); accent = {'Master Bedroom': '#c17a58', 'Bedroom 1': '#8f9c7c', 'Bedroom 2': '#cb9a3f', 'Bedroom 3': '#2a6a6c'}.get(p['room'], '#c17a58')
        lamp = tl(p['name'] + ' lamp', height=0.44, base='ceramic', base_color=accent); lamp.location = ((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, hi.z); link_to(lamp, p['room']); p['_lamp_root'] = lamp
    except Exception as e: warn('nightstand lamp failed', p['name'], repr(e)[:160])
# styling additions
for i, a in enumerate(ADDITIONS):
    if ONLY_ROOMS and a.get('room') not in ONLY_ROOMS: continue
    nm = a.get('name') or f"{a.get('room', '')} – {a.get('asset') or (a.get('proc') or {}).get('fn')} +{i}"
    try:
        x, y, z = a['location']
        if a.get('drop', True):
            zz = support_z(x, y, z, half=0.03); z = zz if zz is not None else z
        if a.get('asset'):
            if not has_asset(a['asset']): warn('addition asset missing', a['asset']); continue
            r = assetlib.instance(a['asset'], nm, recolor=a.get('recolor'))
        elif a.get('proc'):
            if proc_fn(a['proc'].get('fn', '')) is None: warn('addition builder missing', a['proc'].get('fn')); continue
            r, _ = call_proc(a['proc']['fn'], nm, a['proc'].get('kwargs') or {})
        else: continue
        s = a.get('scale') or 1.0; r.scale = (s, s, s); r.rotation_euler = (0, 0, math.radians(a.get('rotz') or 0))
        if a.get('pot'):
            pot = make_pot(nm + ' planter', a['pot']); pot.location = (x, y, z); r.location = (x, y, z + float(pot['soil_z'])); link_to(pot, a.get('room') or 'Structure')
        else: r.location = (x, y, z)
        link_to(r, a.get('room') or 'Structure'); a['_root'] = r; done['addition'] += 1
    except Exception as e: warn('addition failed', nm, repr(e)[:200])

# ------------------------------------------------------------------ lights
lamp_by_index = {}
for l in lights:
    n = base(l.name)
    if l.data.type == 'SUN' or n == 'Sun': bpy.data.objects.remove(l); continue
    if n.startswith('Lamp '):
        I = float(n.split()[1]); i = int(n.split()[2][1:]); lamp_by_index[i] = l
        l.data.energy = I * 6; l.data.color = (1.0, 0.74, 0.47); l.data.shadow_soft_size = 0.06; l.name = f'Lamp {i}'; move(l, coll('Lamps', lighting)); continue
    room = n[6:] if n.startswith('Light ') else None
    if room not in ROOM or ROOM[room]['outdoor']: bpy.data.objects.remove(l); continue
    l.name = f'{room} – Light'; l.data.name = l.name; l.data.energy = ROOM[room]['I'] * 5; l.data.color = (1.0, 0.84, 0.64); l.data.shadow_soft_size = 0.16
    move(l, coll(room, rooms_c))
    if room in ROOM_PEND:
        try:
            lx, ly = ROOM[room]['light']; r = proc_fn('lamps.make_pendant')(f'{room} – Ceiling pendant', style='cane_dome', radius=0.33, drop=0.88); r.location = (lx, ly, H); link_to(r, room)
            bpy.context.view_layer.update(); l.location = r.matrix_world @ Vector(r['bulb']) if 'bulb' in r else Vector((lx, ly, H - 0.8))
        except Exception as e: warn('ceiling pendant failed', room, repr(e)[:200])
bpy.context.view_layer.update()
for p in plan['placements']:
    r = p.get('_lamp_root') or p.get('_root')
    if r is None: continue
    for i in p.get('lamps', []):
        l = lamp_by_index.get(i)
        if not l: continue
        if 'bulb' in r: l.location = r.matrix_world @ Vector(r['bulb'])
        else:
            lo, hi = bounds_of(r); l.location = ((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z + (hi.z - lo.z) * (0.4 if mode_of(p['kind']) == 'hang' else 0.8))

# ------------------------------------------------------------------ world, camera, render defaults
world = bpy.data.worlds.new('Sky'); scene.world = world; world.use_nodes = True; wn = world.node_tree; bg = wn.nodes['Background']
hd = SURF.get(os.environ.get('HDRI_SLOT', 'hdri_sky')); hdr_path = None
if hd:
    c = sorted(glob.glob(os.path.join(S, 'assets', 'hdri', hd['id'] + '_*.hdr')), key=os.path.getsize); hdr_path = c[-1] if c else None
SUN_AZ = float(os.environ.get('SUN_AZ', '-50'))      # direction TO the sun, degrees from +X (east) towards +Y (north): -50 = south-east
if hdr_path:
    import numpy as np
    img = bpy.data.images.load(hdr_path); w_, h_ = img.size; px = np.empty(w_ * h_ * 4, dtype=np.float32); img.pixels.foreach_get(px); px = px.reshape(h_, w_, 4)
    lum = px[..., 0] * 0.2126 + px[..., 1] * 0.7152 + px[..., 2] * 0.0722; iy, ix = np.unravel_index(np.argmax(lum), lum.shape)
    u, v = (ix + 0.5) / w_, (iy + 0.5) / h_; elev = (v - 0.5) * math.pi
    az_tex = math.pi - 2 * math.pi * u                # Blender equirect: u = 0.5 - azimuth / (2 pi)  (verified by render with sun_check.py)
    rot = math.radians(SUN_AZ) - az_tex               # turn the environment about Z so the sun ends up at SUN_AZ
    tc = wn.nodes.new('ShaderNodeTexCoord'); mp = wn.nodes.new('ShaderNodeMapping'); env = wn.nodes.new('ShaderNodeTexEnvironment'); env.image = img
    mp.inputs['Rotation'].default_value = (0, 0, -rot)  # the Mapping node rotates the lookup vector, so the image turns the opposite way
    wn.links.new(tc.outputs['Generated'], mp.inputs['Vector']); wn.links.new(mp.outputs['Vector'], env.inputs['Vector']); wn.links.new(env.outputs['Color'], bg.inputs[0])
    bg.inputs[1].default_value = float(os.environ.get('SKY', '1.0'))
    scene['hdri'] = os.path.basename(hdr_path); scene['sun_az'] = SUN_AZ; scene['sun_el'] = math.degrees(elev)
    log('HDRI', os.path.basename(hdr_path), 'sun elevation', round(math.degrees(elev), 1), 'tex azimuth', round(math.degrees(az_tex) % 360, 1), 'mapping rot', round(math.degrees(-rot) % 360, 1))
else:
    sky = wn.nodes.new('ShaderNodeTexSky')
    for t in ('MULTIPLE_SCATTERING', 'NISHITA'):
        try: sky.sky_type = t; break
        except Exception: pass
    sky.sun_elevation = math.radians(38); sky.sun_rotation = math.radians(90 - SUN_AZ)
    wn.links.new(sky.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = float(os.environ.get('SKY', '0.12'))
cam = bpy.data.objects.new('Camera', bpy.data.cameras.new('Camera')); lighting.objects.link(cam)
cam.location = (9.5, -17, 19); cam.data.lens = 32
cam.rotation_euler = (Vector((0.5, 0.3, 0)) - cam.location).to_track_quat('-Z', 'Y').to_euler(); scene.camera = cam
scene.render.resolution_x, scene.render.resolution_y = 1600, 1000
scene.render.engine = 'CYCLES'; scene.cycles.samples = 128; scene.cycles.use_denoising = True
vt = [i.identifier for i in type(scene.view_settings).bl_rna.properties['view_transform'].enum_items]
scene.view_settings.view_transform = 'AgX' if 'AgX' in vt else 'Filmic'
try: scene.view_settings.look = 'Medium High Contrast'
except Exception: pass

# ------------------------------------------------------------------ report + save
rep = {'placements': [], 'additions': [], 'warnings': LOG, 'failed': failed}
bpy.context.view_layer.update()
for p in plan['placements']:
    r = p.get('_root'); row = {'name': p['name'], 'kind': p['kind'], 'room': p['room'], 'front': p.get('front'), 'plan_bbox': p['bbox'], 'tag': p.get('_tag') or ('primitive' if p['name'] not in decisions else 'failed')}
    if r is not None:
        lo, hi = bounds_of(r); row['bbox'] = [round(v, 3) for v in (*lo, *hi)]; row['object'] = r.name
    rep['placements'].append(row)
for a in ADDITIONS:
    r = a.get('_root')
    if r is not None: lo, hi = bounds_of(r); rep['additions'].append({'name': r.name, 'room': a.get('room'), 'src': a.get('_src'), 'bbox': [round(v, 3) for v in (*lo, *hi)]})
json.dump(rep, open(os.path.splitext(OUT)[0] + '_report.json', 'w'), indent=1)
tris = sum(len(p_.vertices) - 2 for o in bpy.data.objects if o.type == 'MESH' for p_ in o.data.polygons)
log('built', dict(done), 'failed', failed, '| objects', dict(Counter(o.type for o in bpy.data.objects)), 'tris(incl. instances)', tris)
if LOG: log('WARNINGS:\n  ' + '\n  '.join(LOG))
try: bpy.ops.file.pack_all()
except Exception as e: warn('pack_all', repr(e)[:120])
bpy.ops.wm.save_as_mainfile(filepath=OUT)
log('saved', OUT, round(os.path.getsize(OUT) / 1e6, 1), 'MB')
