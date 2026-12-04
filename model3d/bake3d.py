#!/usr/bin/env python3
"""bake3d.py - bake the 13C apartment (out/v5.blend) into light-mapped, unlit GLBs for the phone viewer.

Pipeline (see BAKE_NOTES.md):
  1. open v5.blend (read only), make every visible mesh single-user, apply modifiers, decimate heavy meshes
     so the whole display scene is <= --max-tris.  The display meshes REPLACE the originals in memory, so the
     scene that is baked is exactly the scene that is exported (no overlap of hi/lo poly).
  2. classify every face -> (room id, kind, metal flag) and split objects accordingly.
       kinds: wall floor ceiling beam furn outdoor glass sheer
  3. per room: build atlas groups  arch (wall/floor/ceiling/beam), furn (furn/outdoor), metal (metal faces of any kind)
     -> lightmap UV layer 'lm' (smart project, per-object world-area normalisation, pack), Cycles COMBINED bake
        (diffuse+transmission+emission, direct+indirect; glossy only for the metal group), DIFFUSE-colour albedo bake,
        OIDN denoise in the compositor, Filmic / Medium Contrast / exposure via save_render -> JPEG.
  4. export copies of the room's meshes, joined by kind, with unlit baked materials -> site/room_<id>.glb,
     update site/manifest.json, copy tour panoramas, render env.jpg.

CLI:
  nice -n 10 python3 bake3d.py --rooms kitchen --samples 32 --scale 0.5      (test)
  nice -n 10 python3 bake3d.py --rooms all --samples 96 --scale 1.0          (final)
"""
import argparse, json, math, os, re, shutil, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
S = os.path.dirname(HERE)
SRC_BLEND = os.path.join(S, 'out', 'v5.blend')
SITE = os.path.join(HERE, 'site')
WORK = os.path.join(HERE, 'work')
CACHE = os.path.join(HERE, 'cache')
LOG = os.path.join(HERE, 'bake.log')
TOUR = os.path.join(S, 'tour')

ap = argparse.ArgumentParser()
ap.add_argument('--rooms', default='kitchen', help="comma list of room ids, or 'all'")
ap.add_argument('--samples', type=int, default=96)
ap.add_argument('--albedo-samples', type=int, default=8)
ap.add_argument('--scale', type=float, default=1.0, help='texel density multiplier (0.5 = half resolution)')
ap.add_argument('--max-tris', type=float, default=1.4e6)
ap.add_argument('--hero-boost', type=float, default=3.0, help='decimation cap multiplier for carved/hero pieces (beds, doors, jaali, relief)')
ap.add_argument('--force', action='store_true', help='re-bake rooms whose glb exists')
ap.add_argument('--force-older-than', default='', help='re-bake rooms whose glb is missing or older than this file (resumable --force)')
ap.add_argument('--reprep', action='store_true', help='ignore cache/prepped.blend')
ap.add_argument('--no-denoise', action='store_true')
ap.add_argument('--threads', type=int, default=4)
ap.add_argument('--cull', type=float, default=0.002, help='drop faces whose baked radiance is below this (hidden faces); 0=off')
ap.add_argument('--quantize', type=int, default=1, help='post-process GLB with KHR_mesh_quantization (tools/quantize.mjs)')
ap.add_argument('--arch-texel', type=float, default=0, help='override wall/floor/ceiling texel in cm at --scale 1 (default 2.0; 1.3 gives crisp tiles at ~2.4x arch bake time)')
ap.add_argument('--furn-texel', type=float, default=0, help='override furniture texel size in cm at --scale 1 (default 1.0)')
ap.add_argument('--normals', type=int, default=1, help='export vertex normals (1/0)')
ap.add_argument('--list', action='store_true', help='prep, list rooms + tri counts, exit')
ap.add_argument('--skip-extras', action='store_true', help='do not copy panos / render env.jpg')
ap.add_argument('--demod', type=int, default=1, help='denoise lighting = combined/albedo, then multiply the crisp albedo back (fixes mottled wood grain)')
ap.add_argument('--glossy', type=int, default=1, help='include dielectric specular (GLOSSY pass, roughness floored at --gloss-rough) in arch/furn bakes')
ap.add_argument('--gloss-rough', type=float, default=0.35)
ap.add_argument('--adapt', type=float, default=2.0, help='max linear atlas growth when the achieved UV fill is poorer than planned (1=off)')
ap.add_argument('--site', default='', help='override output site/ folder (testing)')
ap.add_argument('--work', default='', help='override work/ folder (testing)')
args = ap.parse_args([a for a in sys.argv[1:]])
if args.site: SITE = os.path.abspath(args.site)
if args.work: WORK = os.path.abspath(args.work)

import bpy, bmesh
from mathutils import Vector, Matrix

os.makedirs(SITE, exist_ok=True); os.makedirs(WORK, exist_ok=True); os.makedirs(CACHE, exist_ok=True)
T0 = time.time()


def log(*a):
    msg = '[%7.1fs] ' % (time.time() - T0) + ' '.join(str(x) for x in a)
    print(msg, flush=True)
    with open(LOG, 'a') as f:
        f.write(msg + '\n')


def slug(s):
    s = s.lower().replace("'", '')
    return re.sub(r'[^a-z0-9]+', '_', s).strip('_')


# ----------------------------------------------------------------------------------------------- materials
METAL_RX = re.compile(r'brass|steel|iron|chrome|alumin|gold|copper|nickel|metal|mirror|silver|bronze', re.I)
GLOSS_RX = re.compile(r'marble|calacatta|polish|glaze|zellige|quartz|ceramic|granite|black glass|lacquer|enamel|mirror|'
                      r'brass|steel|chrome|\bgold\b|copper|nickel|silver', re.I)
GLASS_RX = re.compile(r'glass|water|lens', re.I)
NOT_GLASS_RX = re.compile(r'black glass|mirror|opal|bulb', re.I)
SHEER_RX = re.compile(r'sheer|voile', re.I)


def iter_nodes(nt, depth=0):
    for n in nt.nodes:
        yield n
        if n.type == 'GROUP' and n.node_tree is not None and depth < 4:
            yield from iter_nodes(n.node_tree, depth + 1)


def inp(n, *names):
    for nm in names:
        if nm in n.inputs:
            return n.inputs[nm]
    return None


_MINFO = {}


def mat_info(m):
    """-> dict(glass, sheer, metal, gloss, color(lin rgb), alpha)"""
    key = m.name if m else None
    if key in _MINFO:
        return _MINFO[key]
    d = dict(glass=False, sheer=False, metal=False, gloss=False, color=(0.8, 0.8, 0.8), alpha=1.0, frosted=False)
    if m is None:
        _MINFO[key] = d; return d
    nm = m.name
    has_glass_bsdf = False; met_val = None; met_linked = False; trans = 0.0; col = None
    if m.use_nodes and m.node_tree:
        for n in iter_nodes(m.node_tree):
            if n.type in ('BSDF_GLASS', 'BSDF_REFRACTION'):
                has_glass_bsdf = True
                c = inp(n, 'Color')
                if c is not None and not c.is_linked: col = tuple(c.default_value[:3])
            elif n.type == 'BSDF_PRINCIPLED':
                mt = inp(n, 'Metallic')
                if mt is not None:
                    if mt.is_linked: met_linked = True
                    else: met_val = max(met_val or 0, mt.default_value)
                tw = inp(n, 'Transmission Weight', 'Transmission')
                if tw is not None and not tw.is_linked: trans = max(trans, tw.default_value)
                bc = inp(n, 'Base Color')
                if bc is not None and not bc.is_linked and col is None: col = tuple(bc.default_value[:3])
            elif n.type == 'BSDF_GLOSSY' and met_val is None:
                met_val = 0.0
    else:
        col = tuple(m.diffuse_color[:3])
    if SHEER_RX.search(nm):
        d['sheer'] = True
    elif (has_glass_bsdf or trans > 0.5 or GLASS_RX.search(nm)) and not NOT_GLASS_RX.search(nm):
        d['glass'] = True
        d['frosted'] = bool(re.search(r'frost|lens|opal', nm, re.I))
    if not d['glass'] and not d['sheer']:
        if (met_val is not None and met_val > 0.5) or (met_linked and METAL_RX.search(nm)):
            d['metal'] = True
        elif met_val is None and not met_linked and METAL_RX.search(nm) and not (m.use_nodes and m.node_tree):
            d['metal'] = True
    d['gloss'] = bool((d['metal'] or GLOSS_RX.search(nm)) and not re.search(r'honed|matte|gasket|plaster', nm, re.I))
    if col is not None: d['color'] = col
    _MINFO[key] = d
    return d


# ----------------------------------------------------------------------------------------------- rooms
OUTDOOR_COLLS = {'Deck & Terrace Garden', 'West Balcony', 'Master Balcony'}
ROOM_COLLS = None
RECTS = []          # (slug, name, x0, y0, x1, y1)


def load_rooms():
    global ROOM_COLLS
    rooms = json.load(open(os.path.join(TOUR, 'rooms.json')))
    for r in rooms:
        x0, y0, x1, y1 = r['r']
        RECTS.append((slug(r['name']), r['name'], min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)))
    rc = bpy.data.collections.get('Rooms')
    ROOM_COLLS = {c.name: c for c in (rc.children if rc else [])}
    names = {r[1] for r in RECTS}
    for cn, c in ROOM_COLLS.items():       # rooms with a collection but no rectangle (Master Balcony): bbox of floor-level objects
        if cn in names: continue
        pts = []
        for o in c.all_objects:
            if o.type == 'MESH':
                pts += [o.matrix_world @ Vector(b) for b in o.bound_box]
        if pts:
            xs = [p.x for p in pts]; ys = [p.y for p in pts]
            RECTS.append((slug(cn), cn, min(xs), min(ys), max(xs), max(ys)))


def room_at(x, y, tol=0.0):
    best = None
    for sid, nm, x0, y0, x1, y1 in RECTS:
        if x0 - tol <= x <= x1 + tol and y0 - tol <= y <= y1 + tol:
            a = (x1 - x0) * (y1 - y0)
            if best is None or a < best[0]: best = (a, sid)
    return best[1] if best else None


def room_near(x, y, maxd=0.6):
    r = room_at(x, y)
    if r: return r
    best = None
    for sid, nm, x0, y0, x1, y1 in RECTS:
        dx = max(x0 - x, 0, x - x1); dy = max(y0 - y, 0, y - y1); dd = math.hypot(dx, dy)
        if best is None or dd < best[0]: best = (dd, sid)
    return best[1] if best and best[0] <= maxd else 'shell'


ROOM_NAMES = {}


# ----------------------------------------------------------------------------------------------- prep
def tri_count(me):
    if len(me.polygons) == 0: return 0
    ls = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_total', ls)
    return int((ls - 2).sum())


def display_objects():
    sc = bpy.context.scene
    out = []
    for o in sc.objects:
        if o.type != 'MESH' or o.hide_render or not o.visible_get():
            continue
        if any(c.hide_render for c in o.users_collection): continue
        if re.search(r'dome|hdri|skysphere', o.name, re.I): continue
        out.append(o)
    return out


def cut_by_rooms(o):
    """bisect a multi-room mesh (Walls, Ceilings) along every room-rectangle edge so each face lies in one room"""
    xs = sorted({round(v, 3) for r in RECTS for v in (r[2], r[4])})
    ys = sorted({round(v, 3) for r in RECTS for v in (r[3], r[5])})
    inv = o.matrix_world.inverted()
    bm = bmesh.new(); bm.from_mesh(o.data)
    n0 = len(bm.faces)
    for axis, vals in ((0, xs), (1, ys)):
        for v in vals:
            co = Vector((0, 0, 0)); co[axis] = v
            no = Vector((0, 0, 0)); no[axis] = 1
            lco = inv @ co; lno = (inv.to_3x3().inverted_safe().transposed() @ no).normalized()
            geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
            bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-4, plane_co=lco, plane_no=lno)
    bm.to_mesh(o.data); n1 = len(bm.faces); bm.free()
    log('prep: cut %s by room edges: %d -> %d faces' % (o.name, n0, n1))


def prep_scene():
    sc = bpy.context.scene
    objs = display_objects()
    for nm in ('Walls', 'Ceilings'):
        o = bpy.data.objects.get(nm)
        if o is not None and o in objs: cut_by_rooms(o)
    log('prep: %d display meshes' % len(objs))
    # object-linked materials -> mesh-linked; single-user data
    seen = set()
    for o in objs:
        if o.data.users > 1 or o.data.name in seen:
            o.data = o.data.copy()
        seen.add(o.data.name)
        for i, s in enumerate(o.material_slots):
            if s.link == 'OBJECT':
                m = s.material; s.link = 'DATA'; o.data.materials[i] = m
    dg = bpy.context.evaluated_depsgraph_get()
    tris = {}; diag = {}
    for o in objs:
        eo = o.evaluated_get(dg)
        tris[o.name] = tri_count(eo.data)
        d = Vector(o.dimensions); diag[o.name] = max(d.length, 0.05)
    tot = sum(tris.values())
    # cap(o) = k * (3000 + 12000 * diag); find k so that total <= max_tris
    base = {n: 3000 + 12000 * diag[n] for n in tris}
    nh = 0
    for n in base:
        if HERO_RX.search(n): base[n] *= args.hero_boost; nh += 1
    log('prep: hero boost x%.1f on %d objects' % (args.hero_boost, nh))
    FLOOR = 1500          # never decimate below this

    def cap_of(n, k): return max(FLOOR, k * base[n])

    def total(k): return sum(min(t, cap_of(n, k)) for n, t in tris.items())
    lo, hi = 0.05, 50.0
    if total(hi) <= args.max_tris: k = hi
    else:
        for _ in range(40):
            mid = math.sqrt(lo * hi)
            if total(mid) > args.max_tris: hi = mid
            else: lo = mid
        k = lo
    log('prep: eval tris %d -> target %d (k=%.3f, est %d)' % (tot, args.max_tris, k, total(k)))
    ndec = 0
    for o in objs:
        cap = cap_of(o.name, k)
        if tris[o.name] > cap * 1.05:
            m = o.modifiers.new('bake3d_decimate', 'DECIMATE'); m.decimate_type = 'COLLAPSE'
            m.ratio = max(0.01, cap / tris[o.name]); m.use_collapse_triangulate = True
            ndec += 1
    dg = bpy.context.evaluated_depsgraph_get()
    for o in objs:
        if len(o.modifiers) == 0: continue
        old = o.data
        eo = o.evaluated_get(dg)
        me = bpy.data.meshes.new_from_object(eo, preserve_all_data_layers=True, depsgraph=dg)
        # keep texture space so Generated coordinates do not move
        try:
            me.use_auto_texspace = False
            me.texspace_location = old.texspace_location; me.texspace_size = old.texspace_size
        except Exception:
            pass
        me.name = old.name
        o.modifiers.clear(); o.data = me
        if old.users == 0: bpy.data.meshes.remove(old)
    newtot = sum(tri_count(o.data) for o in objs)
    log('prep: decimated %d objects, display tris %d' % (ndec, newtot))
    return objs


def obj_room_from_colls(o):
    for c in o.users_collection:
        if c.name in ROOM_COLLS: return slug(c.name), c.name
        # nested?
        for cn, rc in ROOM_COLLS.items():
            if c.name in [x.name for x in rc.children_recursive]: return slug(cn), cn
    return None, None


PER_FACE_ROOM = re.compile(r'^(Walls|Ceilings|Floor slab|Floor)$')
OPENING_RX = re.compile(r'^(Window|Vent|Sliding door|Door|Balustrade) ')
WALLISH_RX = re.compile(r'(\bwall\b|relief|wallpaper|backsplash|panelling|paneling|wainscot|skirting|cladding|cornice|dado)', re.I)
BEAM_RX = re.compile(r'rafter|\bbeam', re.I)
# ceiling-hung light fixtures / fans: exported under 'ceiling__' so the viewer hides them in Dollhouse (with the
# ceilings) and shows them in Walk; otherwise pendants, track lights and fans float above the cut walls.
FIXTURE_RX = re.compile(r'pendant|\btrack (rail|stem|head|lens)|ceiling fan|downlight|light fixture|ceiling spot|'
                        r'flush light|chandelier|lantern|ceiling hanger|cove LED|ceiling light|'
                        r'curtains? #?\d*_(rod|rings|finial|bracket)', re.I)


def classify(objs):
    """split objects so that every object has one (room, kind, metal) key; stores keys as custom props."""
    out = []
    ceil_z = 2.9
    cobj = bpy.data.objects.get('Ceilings')
    if cobj:
        zs = [(cobj.matrix_world @ v.co).z for v in cobj.data.vertices]
        ceil_z = min(zs)
    for o in list(objs):
        me = o.data; n = len(me.polygons)
        if n == 0: continue
        mw = o.matrix_world; nmw = mw.to_3x3().inverted_safe().transposed()
        cen = np.empty(n * 3, np.float32); me.polygons.foreach_get('center', cen); cen = cen.reshape(-1, 3)
        nor = np.empty(n * 3, np.float32); me.polygons.foreach_get('normal', nor); nor = nor.reshape(-1, 3)
        mi = np.empty(n, np.int32); me.polygons.foreach_get('material_index', mi)
        M = np.array(mw); R = np.array(nmw)
        wc = cen @ M[:3, :3].T + M[:3, 3]
        wn = nor @ R.T; wn /= np.maximum(np.linalg.norm(wn, axis=1, keepdims=True), 1e-9)
        slots = [s.material for s in o.material_slots]
        minfo = [mat_info(slots[i] if i < len(slots) else None) for i in range(max(len(slots), 1))]
        mi = np.clip(mi, 0, len(minfo) - 1)
        isglass = np.array([x['glass'] for x in minfo])[mi]
        issheer = np.array([x['sheer'] for x in minfo])[mi]
        ismetal = np.array([x['metal'] for x in minfo])[mi]
        # ---- room
        coll = [c.name for c in o.users_collection]
        if 'Structure' in coll and PER_FACE_ROOM.match(o.name):
            p = wc + wn * 0.06
            rooms = np.array([room_near(x, y, 0.02) for x, y in p[:, :2]], dtype=object)
            if o.name.startswith('Floor'):        # slab / generic floor: exterior
                rooms[:] = 'shell'
        elif 'Structure' in coll:
            m = re.match(r'^Floor (.+)$', o.name)
            if m and slug(m.group(1)) in ROOM_NAMES:
                r = slug(m.group(1))
            else:
                c = (mw @ (sum((Vector(b) for b in o.bound_box), Vector()) / 8))
                r = room_near(c.x, c.y, 0.6)
            rooms = np.array([r] * n, dtype=object)
        else:
            r, _ = obj_room_from_colls(o)
            if r is None:
                c = (mw @ (sum((Vector(b) for b in o.bound_box), Vector()) / 8)); r = room_near(c.x, c.y, 0.6)
            rooms = np.array([r] * n, dtype=object)
        # ---- kind
        kinds = np.array(['furn'] * n, dtype=object)
        fixture = False
        drop = np.zeros(n, bool)
        bb = [mw @ Vector(b) for b in o.bound_box]
        xs = [p.x for p in bb]; ys = [p.y for p in bb]; zs = [p.z for p in bb]
        thin = min(max(xs) - min(xs), max(ys) - min(ys)); height = max(zs) - min(zs)
        mnames = ' '.join(m.name for m in slots if m)
        if 'Structure' in coll:
            if o.name == 'Walls':
                kinds[:] = 'wall'
            elif o.name == 'Ceilings':
                kinds[:] = 'ceiling'
                drop = wn[:, 2] > 0.5                     # roof side of the ceiling slab: never seen from inside
            elif o.name.startswith('Floor'):
                kinds[:] = 'floor'
            elif re.search(r'threshold|sill', o.name):
                kinds[:] = 'floor'
            elif o.name.startswith('Balustrade'):
                kinds[:] = 'outdoor'
            elif OPENING_RX.match(o.name):
                kinds[:] = 'wall'
            else:
                kinds[:] = 'furn'
        else:
            outdoor = any(c in OUTDOOR_COLLS for c in coll) or (obj_room_from_colls(o)[1] in OUTDOOR_COLLS)
            if BEAM_RX.search(o.name) or re.search(r'\bBeam ', mnames):
                kinds[:] = 'beam'
            elif 'Ceiling flat white' in mnames and min(zs) > ceil_z - 0.6:
                kinds[:] = 'ceiling'
            elif outdoor:
                kinds[:] = 'outdoor'
            elif WALLISH_RX.search(o.name) or (thin < 0.08 and height > 1.2 and max(zs) > 1.8 and min(zs) < 0.4):
                kinds[:] = 'wall'
            elif FIXTURE_RX.search(o.name) and max(zs) > 1.8:
                kinds[:] = 'ceiling'; fixture = True
            else:
                kinds[:] = 'furn'
        kinds[isglass] = 'glass'; kinds[issheer] = 'sheer'
        metal = ismetal & ~isglass & ~issheer
        keys = np.array(['%s|%s|%d' % (r, k, int(mt)) for r, k, mt in zip(rooms, kinds, metal)], dtype=object)
        keys[drop] = '-'
        uk = [k for k in dict.fromkeys(keys.tolist()) if k != '-']
        if not uk:
            bpy.data.objects.remove(o); continue
        parts = []
        if len(uk) == 1 and not drop.any():
            parts = [(o, uk[0])]
        else:
            for j, k in enumerate(uk):
                if j == 0: ob = o
                else:
                    ob = o.copy(); ob.data = o.data.copy()
                    for c in o.users_collection: c.objects.link(ob)
                    ob.name = o.name + '~' + str(j)
                parts.append((ob, k))
            for ob, k in parts:
                bm = bmesh.new(); bm.from_mesh(ob.data); bm.faces.ensure_lookup_table()
                kill = [f for f in bm.faces if keys[f.index] != k]
                bmesh.ops.delete(bm, geom=kill, context='FACES')
                bm.to_mesh(ob.data); bm.free()
        for ob, k in parts:
            r, kd, mt = k.split('|')
            ob['b3_room'] = r; ob['b3_kind'] = kd; ob['b3_metal'] = int(mt)
            ob['b3_fixture'] = int(fixture and kd == 'ceiling')
            out.append(ob)
    return out


KINDS = ['wall', 'floor', 'ceiling', 'beam', 'furn', 'outdoor', 'glass', 'sheer']


def _hash01(name):
    h = 2166136261
    for ch in name.encode():
        h = ((h ^ ch) * 16777619) & 0xffffffff
    return (h % 100003) / 100003.0


def add_coord_attrs(o):
    """per-vertex copies of the coordinates materials read from the OBJECT (object space, generated, object random),
    so they survive joining; per-face kind index; render UV layer standardised to 'UVMap'."""
    me = o.data
    n = len(me.vertices)
    co = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', co)
    a = me.attributes.get('b3_obj') or me.attributes.new('b3_obj', 'FLOAT_VECTOR', 'POINT')
    a.data.foreach_set('vector', co)
    loc = np.array(me.texspace_location, np.float32); size = np.array(me.texspace_size, np.float32)
    size = np.where(np.abs(size) < 1e-8, 1e-8, size)
    gen = (co.reshape(-1, 3) - (loc - size)) / (2 * size)
    g = me.attributes.get('b3_gen') or me.attributes.new('b3_gen', 'FLOAT_VECTOR', 'POINT')
    g.data.foreach_set('vector', gen.astype(np.float32).ravel())
    r = me.attributes.get('b3_rand') or me.attributes.new('b3_rand', 'FLOAT', 'POINT')
    r.data.foreach_set('value', np.full(n, _hash01(o.name), np.float32))
    k = me.attributes.get('b3_kind') or me.attributes.new('b3_kind', 'INT', 'FACE')
    k.data.foreach_set('value', np.full(len(me.polygons), KINDS.index(o['b3_kind']), np.int32))
    # render UV -> 'UVMap' (materials only use the default/render UV); drop the others
    if len(me.uv_layers) == 0:
        me.uv_layers.new(name='UVMap', do_init=False)
    ren = next((l for l in me.uv_layers if l.active_render), me.uv_layers[0])
    for l in list(me.uv_layers):
        if l.name != ren.name: me.uv_layers.remove(l)
    me.uv_layers[0].name = 'UVMap'


def patch_materials(mats):
    """replace object-dependent coordinates by the per-vertex attributes written in add_coord_attrs"""
    done = set(); cnt = [0]

    def attr_node(nt, name, loc):
        a = nt.nodes.new('ShaderNodeAttribute'); a.attribute_type = 'GEOMETRY'; a.attribute_name = name
        a.location = loc; return a

    def fix(nt, depth=0):
        if nt.as_pointer() in done or depth > 6: return
        done.add(nt.as_pointer())
        for n in list(nt.nodes):
            if n.type == 'TEX_COORD' and n.object is None:
                for outname, attr in (('Object', 'b3_obj'), ('Generated', 'b3_gen')):
                    links = [l for l in nt.links if l.from_node == n and l.from_socket.name == outname]
                    if links:
                        a = attr_node(nt, attr, n.location + Vector((0, -200)))
                        for l in links:
                            to = l.to_socket; nt.links.remove(l); nt.links.new(a.outputs['Vector'], to); cnt[0] += 1
            elif n.type == 'OBJECT_INFO':
                links = [l for l in nt.links if l.from_node == n and l.from_socket.name == 'Random']
                if links:
                    a = attr_node(nt, 'b3_rand', n.location + Vector((0, -200)))
                    for l in links:
                        to = l.to_socket; nt.links.remove(l); nt.links.new(a.outputs['Fac'], to); cnt[0] += 1
            elif n.type == 'GROUP' and n.node_tree is not None:
                fix(n.node_tree, depth + 1)
    for m in mats:
        if m and m.node_tree: fix(m.node_tree)
    log('prep: patched %d object-coordinate links in %d node trees' % (cnt[0], len(done)))


def group_of(o):
    k = o['b3_kind']
    if k in ('glass', 'sheer'): return k
    if o['b3_metal']: return 'metal'
    if o.get('b3_fixture'): return 'furn'          # light fixtures keep the finer furniture texel
    if k in ('wall', 'floor', 'ceiling', 'beam'): return 'arch'
    return 'furn'


def join_groups(objs):
    """one object per (room, group): groups arch/furn/metal are baked, glass/sheer are not"""
    mats = {s.material for o in objs for s in o.material_slots if s.material}
    for o in objs: add_coord_attrs(o)
    patch_materials(mats)
    buckets = {}
    for o in objs: buckets.setdefault((o['b3_room'], group_of(o)), []).append(o)
    coll = bpy.data.collections.new('b3_display'); bpy.context.scene.collection.children.link(coll)
    out = []
    for (room, grp), lst in sorted(buckets.items()):
        nm = 'b3|%s|%s' % (room, grp)
        base = bpy.data.objects.new(nm, bpy.data.meshes.new(nm)); coll.objects.link(base)
        deselect_all()
        for o in lst:
            o.hide_set(False); o.hide_viewport = False; o.select_set(True)
        base.select_set(True); set_active(base)
        bpy.ops.object.join()
        base['b3_room'] = room; base['b3_group'] = grp
        me = base.data
        if 'UVMap' in me.uv_layers: me.uv_layers['UVMap'].active_render = True
        out.append(base)
    log('prep: joined into %d group objects' % len(out))
    return out


def atlas_group(o):
    g = o['b3_group']
    return None if g in ('glass', 'sheer') else g


# texel size in metres at --scale 1
TEXEL = {'arch': 0.02, 'furn': 0.01, 'metal': 0.012}
HERO_RX = re.compile(r'carv|relief|jaali|lattice|headboard|\bbed\b|bed frame|\bdoor\b|main door|pooja|mandir|statue|sculpt|idol', re.I)
MIRROR_RX = re.compile(r'mirror', re.I)
PACK_EFF = 0.62


def world_area(o):
    me = o.data
    n = len(me.polygons)
    if n == 0: return 0.0
    a = np.empty(n, np.float32); me.polygons.foreach_get('area', a)
    s = o.matrix_world.to_scale()
    return float(a.sum()) * abs(s.x * s.y * s.z) ** (2 / 3)


def uv_area(me, layer):
    uv = np.empty(len(me.loops) * 2, np.float32); layer.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
    tot = 0.0
    ls = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_start', ls)
    lt = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_total', lt)
    # vectorised shoelace per polygon
    idx_poly = np.repeat(np.arange(len(lt)), lt)
    nxt = np.arange(len(me.loops)) + 1
    ends = ls + lt
    nxt[ends - 1] = ls
    x = uv[:, 0]; y = uv[:, 1]
    cross = x * y[nxt] - x[nxt] * y
    pa = np.abs(np.bincount(idx_poly, cross, minlength=len(lt))) * 0.5
    return float(pa.sum())


def set_active(o):
    bpy.context.view_layer.objects.active = o


def deselect_all():
    vl = bpy.context.view_layer
    vl.update()
    for o in vl.objects:
        if o.select_get(): o.select_set(False)


def lightmap_uv(objs, size):
    """'lm' UV layer packed for all objs into one atlas with uniform world texel density"""
    for o in objs:
        me = o.data
        if len(me.uv_layers) == 0:
            me.uv_layers.new(name='UVMap')        # zero UVs, keeps procedural UV lookups as before
        ren = next((l for l in me.uv_layers if l.active_render), me.uv_layers[0])
        lm = me.uv_layers.get('lm') or me.uv_layers.new(name='lm', do_init=False)
        # do_init=False leaves the layer UNINITIALISED; smart_project skips degenerate faces, whose loops then
        # keep garbage (up to 1e38 / NaN) and wreck pack_islands (living/furn baked to ~0 fill). Zero-fill first.
        lm.data.foreach_set('uv', np.zeros(len(me.loops) * 2, np.float32))
        me.uv_layers.active = lm
        ren.active_render = True
    deselect_all()
    for o in objs: o.select_set(True)
    set_active(objs[0])
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.reveal()
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.0, area_weight=0.0,
                             correct_aspect=True, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    # normalise UV scale per object so texel density is uniform in world space
    for o in objs:
        me = o.data; lm = me.uv_layers['lm']
        ua = uv_area(me, lm); wa = world_area(o)
        if ua <= 1e-12 or wa <= 1e-12: continue
        f = math.sqrt(wa / ua)
        uv = np.empty(len(me.loops) * 2, np.float32); lm.data.foreach_get('uv', uv)
        lm.data.foreach_set('uv', uv * f)
    # bring the whole set back into the 0-1 tile with ONE uniform factor (keeps relative texel density).
    # pack_islands(CLOSEST_UDIM) otherwise packs islands lying beyond u/v=1 into far UDIM tiles: the
    # living-room furniture (f~9) ended up spread over tiles 0..9 -> ~0 fill in tile 0 -> black bake, all culled.
    lo, hi = np.array([1e30, 1e30]), np.array([-1e30, -1e30])
    for o in objs:
        me = o.data; uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers['lm'].data.foreach_get('uv', uv)
        uv = uv.reshape(-1, 2)
        if len(uv): lo = np.minimum(lo, uv.min(0)); hi = np.maximum(hi, uv.max(0))
    ext = float(max((hi - lo).max(), 1e-9))
    for o in objs:
        me = o.data; lmd = me.uv_layers['lm'].data
        uv = np.empty(len(me.loops) * 2, np.float32); lmd.foreach_get('uv', uv)
        uv = ((uv.reshape(-1, 2) - lo) / ext * 0.98 + 0.01).astype(np.float32)
        lmd.foreach_set('uv', uv.ravel())
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.object.mode_set(mode='OBJECT')
    pre = {o.name: _get_lm(o) for o in objs}
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.context.scene.tool_settings.mesh_select_mode = (False, False, True)
    for o in objs:          # zero-area (degenerate) faces collapse to one UV point and wreck pack_islands' scaling
        bm = bmesh.from_edit_mesh(o.data)
        for v in bm.verts: v.select = False
        for e in bm.edges: e.select = False
        for f in bm.faces: f.select = False
        for f in bm.faces:
            if f.calc_area() > 1e-10: f.select_set(True)
        bm.select_flush_mode(); bmesh.update_edit_mesh(o.data)
    bpy.ops.uv.select_all(action='SELECT')
    margin_px = max(3.0, 6.0 * size / 2048)
    bpy.ops.uv.pack_islands(udim_source='CLOSEST_UDIM', rotate=True, rotate_method='ANY', scale=True,
                            margin_method='FRACTION', margin=margin_px / size, shape_method='CONCAVE')
    bpy.ops.object.mode_set(mode='OBJECT')
    ua = sum(uv_area(o.data, o.data.uv_layers['lm']) for o in objs)
    wa = sum(world_area(o) for o in objs)
    lo = min(float(_get_lm(o).min()) if len(o.data.loops) else 0 for o in objs)
    hi = max(float(_get_lm(o).max()) if len(o.data.loops) else 0 for o in objs)
    if ua < 0.12 or lo < -1e-3 or hi > 1.001:
        # retry once inside the original bounding box (CLOSEST_UDIM spilled islands into tile 1001+ on living)
        log('    pack_islands CLOSEST_UDIM: fill %.4f, range %.3f..%.3f -> retry ORIGINAL_AABB' % (ua, lo, hi))
        for o in objs: o.data.uv_layers['lm'].data.foreach_set('uv', pre[o.name].ravel())
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.uv.select_all(action='SELECT')
        try:
            bpy.ops.uv.pack_islands(udim_source='ORIGINAL_AABB', rotate=True, rotate_method='ANY', scale=True,
                                    margin_method='FRACTION', margin=margin_px / size, shape_method='CONCAVE')
        except Exception as e:
            log('    ORIGINAL_AABB pack failed:', e)
        bpy.ops.object.mode_set(mode='OBJECT')
        ua = sum(uv_area(o.data, o.data.uv_layers['lm']) for o in objs)
        lo = min(float(_get_lm(o).min()) if len(o.data.loops) else 0 for o in objs)
        hi = max(float(_get_lm(o).max()) if len(o.data.loops) else 0 for o in objs)
    if ua < 0.12 or lo < -1e-3 or hi > 1.001:
        # Blender's pack_islands sometimes collapses everything (seen on living/furn: fill 0.002, UVs
        # scattered over several UDIM tiles). Fall back to a deterministic numpy shelf packer.
        log('    pack_islands failed (fill %.4f, range %.3f..%.3f) -> shelf packer' % (ua, lo, hi))
        packed = {o.name: _get_lm(o) for o in objs}
        for o in objs: o.data.uv_layers['lm'].data.foreach_set('uv', pre[o.name].ravel())
        shelf_pack(objs, margin_px / size)
        ua2 = sum(uv_area(o.data, o.data.uv_layers['lm']) for o in objs)
        if ua2 < ua and lo >= -1e-3 and hi <= 1.001:      # pack_islands result was valid and better: keep it
            for o in objs: o.data.uv_layers['lm'].data.foreach_set('uv', packed[o.name].ravel())
            log('    keeping pack_islands result (%.3f > shelf %.3f)' % (ua, ua2))
        else:
            ua = ua2
    return ua, wa


def _get_lm(o):
    me = o.data; uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers['lm'].data.foreach_get('uv', uv)
    return uv.reshape(-1, 2)


def shelf_pack(objs, margin):
    """pack the UV islands of 'lm' (uniform scale, 90deg rotation of tall islands) into the 0-1 tile"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    isl = []   # (obj index, loop indices array, uv array)
    data = []
    for oi, o in enumerate(objs):
        me = o.data; uv = _get_lm(o).astype(np.float64)
        nl, nf = len(me.loops), len(me.polygons)
        if nf == 0: data.append(None); continue
        lv = np.empty(nl, np.int32); me.loops.foreach_get('vertex_index', lv)
        lt = np.empty(nf, np.int32); me.polygons.foreach_get('loop_total', lt)
        fid = np.repeat(np.arange(nf), lt)
        q = np.round(uv * 1e5).astype(np.int64)
        _, key = np.unique(np.stack([lv.astype(np.int64), q[:, 0], q[:, 1]], 1), axis=0, return_inverse=True)
        key = key.ravel(); nk = int(key.max()) + 1
        g = coo_matrix((np.ones(nl), (fid, key)), shape=(nf, nk)).tocsr()
        ff = (g @ g.T)
        _, lab = connected_components(ff, directed=False)
        ll = lab[fid]
        data.append((uv, ll))
        for c in np.unique(ll):
            isl.append((oi, c))
    # island boxes
    boxes = []
    for oi, o in enumerate(objs):
        if data[oi] is None: continue
        uv, ll = data[oi]
        order = np.argsort(ll, kind='stable'); sl = ll[order]
        starts = np.r_[0, np.flatnonzero(np.diff(sl)) + 1]; ends = np.r_[starts[1:], len(sl)]
        for a, b in zip(starts, ends):
            idx = order[a:b]; p = uv[idx]; mn = p.min(0); mx = p.max(0); w, h = mx - mn
            rot = h > w * 1.2
            boxes.append([oi, idx, mn, (h, w) if rot else (w, h), rot])
    boxes.sort(key=lambda b: -b[3][1])
    W = np.array([b[3][0] for b in boxes]); H = np.array([b[3][1] for b in boxes])

    def place(sc):
        pos = []; x = y = rowh = 0.0
        for w, h in zip(W * sc + margin, H * sc + margin):
            if w > 1.0: return None
            if x + w > 1.0: y += rowh; x = 0.0; rowh = 0.0
            pos.append((x, y)); x += w; rowh = max(rowh, h)
        return pos if y + rowh <= 1.0 else None
    lo_, hi_ = 0.0, 1.0 / max(float(W.max()), float(H.max()), 1e-9)
    for _ in range(40):
        mid = (lo_ + hi_) / 2
        if place(mid) is None: hi_ = mid
        else: lo_ = mid
    sc = lo_; pos = place(sc)
    out = [d[0].copy() if d is not None else None for d in data]
    for (oi, idx, mn, wh, rot), (px, py) in zip(boxes, pos):
        p = data[oi][0][idx] - mn
        if rot: p = p[:, ::-1]      # transpose (mirror) - fine for a lightmap
        out[oi][idx] = p * sc + np.array([px + margin / 2, py + margin / 2])
    for oi, o in enumerate(objs):
        if out[oi] is not None: o.data.uv_layers['lm'].data.foreach_set('uv', out[oi].astype(np.float32).ravel())
    log('    shelf packer: %d islands, scale %.4f' % (len(boxes), sc))


_DEFAULT_MAT = None


def ensure_materials(objs):
    global _DEFAULT_MAT
    for o in objs:
        if len(o.material_slots) == 0 or any(s.material is None for s in o.material_slots):
            if _DEFAULT_MAT is None:
                _DEFAULT_MAT = bpy.data.materials.new('b3_default'); _DEFAULT_MAT.use_nodes = True
            if len(o.material_slots) == 0: o.data.materials.append(_DEFAULT_MAT)
            for i, s in enumerate(o.material_slots):
                if s.material is None: o.data.materials[i] = _DEFAULT_MAT


def floor_roughness(mats, r):
    """raise unlinked Principled/Glossy roughness to >= r; returns [(socket, old)] for restoring"""
    out = []
    for m in mats:
        if not (m.use_nodes and m.node_tree): continue
        for n in iter_nodes(m.node_tree):
            if n.type in ('BSDF_PRINCIPLED', 'BSDF_GLOSSY', 'BSDF_ANISOTROPIC'):
                sk = inp(n, 'Roughness')
                if sk is not None and not sk.is_linked and sk.default_value < r:
                    out.append((sk, sk.default_value)); sk.default_value = r
    return out


def set_bake_target(objs, img):
    mats = {s.material for o in objs for s in o.material_slots if s.material}
    for m in mats:
        if not m.use_nodes: m.use_nodes = True
        nt = m.node_tree
        n = nt.nodes.get('b3_target')
        if n is None:
            n = nt.nodes.new('ShaderNodeTexImage'); n.name = 'b3_target'; n.location = (-1200, -800)
        n.image = img
        for x in nt.nodes: x.select = False
        n.select = True; nt.nodes.active = n


def bake(objs, img, kind, passes, samples):
    sc = bpy.context.scene
    sc.cycles.samples = samples
    set_bake_target(objs, img)
    deselect_all()
    for o in objs: o.select_set(True)
    set_active(objs[0])
    bpy.ops.object.bake(type=kind, pass_filter=passes, margin=sc.render.bake.margin, margin_type='EXTEND',
                        use_clear=True, uv_layer='lm', target='IMAGE_TEXTURES', save_mode='INTERNAL')


def denoise_and_save(img, alb, path, scn_view, denoise=True, exr=False):
    """OIDN (compositor) on the baked radiance, then Filmic/Medium Contrast/exposure -> sRGB JPEG
    (exr=True: write the denoised result as linear float EXR instead, no view transform)"""
    N = img.size[0]
    dsc = bpy.data.scenes.get('b3_denoise') or bpy.data.scenes.new('b3_denoise')
    dsc.render.engine = 'CYCLES'
    dsc.render.resolution_x = N; dsc.render.resolution_y = img.size[1]; dsc.render.resolution_percentage = 100
    dsc.render.compositor_device = 'CPU'
    vs = dsc.view_settings
    vs.view_transform = scn_view['view_transform']; vs.look = scn_view['look']
    vs.exposure = scn_view['exposure']; vs.gamma = scn_view['gamma']
    dsc.display_settings.display_device = scn_view['display']
    if exr:
        dsc.render.image_settings.file_format = 'OPEN_EXR'; dsc.render.image_settings.color_depth = '32'
        dsc.render.image_settings.color_mode = 'RGB'
    elif path.lower().endswith('.png'):
        dsc.render.image_settings.file_format = 'PNG'; dsc.render.image_settings.color_depth = '8'
        dsc.render.image_settings.color_mode = 'RGB'
    else:
        dsc.render.image_settings.file_format = 'JPEG'; dsc.render.image_settings.quality = 88
        dsc.render.image_settings.color_mode = 'RGB'
    ng = bpy.data.node_groups.get('b3_comp')
    if ng: bpy.data.node_groups.remove(ng)
    ng = bpy.data.node_groups.new('b3_comp', 'CompositorNodeTree')
    ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    dsc.compositing_node_group = ng
    i = ng.nodes.new('CompositorNodeImage'); i.image = img
    o = ng.nodes.new('NodeGroupOutput')
    if args.no_denoise or not denoise:
        ng.links.new(i.outputs['Image'], o.inputs[0])
    else:
        d = ng.nodes.new('CompositorNodeDenoise')
        try:
            d.inputs['HDR'].default_value = True
            d.inputs['Quality'].default_value = 'High'
        except Exception: pass
        ng.links.new(i.outputs['Image'], d.inputs['Image'])
        if alb is not None:
            a = ng.nodes.new('CompositorNodeImage'); a.image = alb
            ng.links.new(a.outputs['Image'], d.inputs['Albedo'])
        ng.links.new(d.outputs['Image'], o.inputs[0])
    bpy.ops.render.render(write_still=False, scene=dsc.name)
    rr = bpy.data.images['Render Result']
    rr.save_render(path, scene=dsc)


def demodulated_save(img, alb, path, scn_view, room, g):
    """lightmap-style denoise: L = combined / albedo is smooth, so OIDN cleans it without smearing texture
    detail; the (crisp, cheap) albedo bake is multiplied back afterwards. Without this, fine procedural
    wood grain + bake noise turns into blotchy 'mottled' cabinet fronts after OIDN."""
    N = img.size[0]
    C = np.array(img.pixels[:], np.float32).reshape(-1, 4)
    A = np.array(alb.pixels[:], np.float32).reshape(-1, 4)[:, :3]
    # continuous per-channel floor (a per-channel switch to 1.0 flipped dark-wood texels between L and C -> hue speckle)
    A = np.maximum(A, 0.02)
    L = C.copy(); L[:, :3] = C[:, :3] / A
    limg = bpy.data.images.new('b3_L', N, N, float_buffer=True, alpha=False)
    limg.pixels.foreach_set(L.ravel())
    lpath = os.path.join(WORK, '%s_%s_light_dn.exr' % (room, g))
    denoise_and_save(limg, None, lpath, scn_view, exr=True)
    dn = bpy.data.images.load(lpath, check_existing=False)
    D = np.array(dn.pixels[:], np.float32).reshape(-1, 4)
    out = C.copy(); out[:, :3] = np.maximum(D[:, :3], 0) * A; out[:, 3] = 1
    oimg = bpy.data.images.new('b3_out', N, N, float_buffer=True, alpha=False)
    oimg.pixels.foreach_set(out.ravel())
    denoise_and_save(oimg, None, path, scn_view, denoise=False)
    for im in (limg, dn, oimg): bpy.data.images.remove(im)


# ----------------------------------------------------------------------------------------------- export
_GLASS_MATS = {}


def glass_material(orig, sheer):
    info = mat_info(orig)
    key = ('sheer_' if sheer else 'glass_') + slug(orig.name if orig else 'none')
    if key in _GLASS_MATS: return _GLASS_MATS[key]
    m = bpy.data.materials.new(key)
    m.use_nodes = True
    p = m.node_tree.nodes.get('Principled BSDF')
    c = info['color']
    if sheer:
        a = 0.55
    elif info.get('frosted'):
        a = 0.45
    else:
        a = 0.12
        c = tuple(min(1.0, x) for x in c)
    p.inputs['Base Color'].default_value = (*c, 1.0)
    p.inputs['Alpha'].default_value = a
    p.inputs['Roughness'].default_value = 0.05 if not sheer else 0.8
    try:
        m.surface_render_method = 'BLENDED'
    except Exception: pass
    _GLASS_MATS[key] = m
    return m


def baked_material(name, imgpath):
    m = bpy.data.materials.get(name)
    if m: return m
    img = bpy.data.images.load(imgpath, check_existing=True)
    img.colorspace_settings.name = 'sRGB'
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = img
    uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UVMap'
    nt.links.new(uvn.outputs['UV'], tex.inputs['Vector'])
    em = nt.nodes.new('ShaderNodeEmission')
    lp = nt.nodes.new('ShaderNodeLightPath')
    mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(tex.outputs['Color'], em.inputs['Color'])
    nt.links.new(lp.outputs['Is Camera Ray'], mix.inputs[0])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs['Surface'])
    return m


RAWPX = {}


def cull_hidden_faces(me, px):
    """delete faces whose baked radiance is ~0 everywhere (backs against walls, undersides, faces inside other geometry)"""
    if px is None or args.cull <= 0 or 'lm' not in me.uv_layers: return 0
    H, W = px.shape[:2]
    uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers['lm'].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
    ls = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_start', ls)
    lt = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_total', lt)
    pid = np.repeat(np.arange(len(lt)), lt)
    cen = np.zeros((len(lt), 2)); np.add.at(cen, pid, uv); cen /= lt[:, None]
    lum = px.max(2)
    def samp(p):
        x = np.clip((p[:, 0] * W).astype(int), 0, W - 1); y = np.clip((p[:, 1] * H).astype(int), 0, H - 1)
        return lum[y, x]
    best = samp(cen)
    for w in (0.92, 0.6, 0.3):                      # near each corner, and two rings further in
        m = np.zeros(len(lt)); np.maximum.at(m, pid, samp(w * uv + (1 - w) * cen[pid]))
        best = np.maximum(best, m)
    kill = best < args.cull
    if not kill.any(): return 0
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if kill[f.index]], context='FACES')
    bm.to_mesh(me); bm.free()
    return int(kill.sum())


def pad_atlas(path, meshes, dil=2):
    """texels not covered by any (kept) face's 'lm' UVs are black or stale (hidden faces get culled after the bake):
    with trilinear mips they bleed dark fringes. Replace them by the nearest covered texel; write the final JPEG."""
    from PIL import Image, ImageDraw
    from scipy import ndimage
    out = os.path.splitext(path)[0] + '.jpg'
    im = Image.open(path).convert('RGB'); W, H = im.size
    mk = Image.new('L', (W, H), 0); dr = ImageDraw.Draw(mk)
    for me in meshes:
        if 'lm' not in me.uv_layers or len(me.polygons) == 0: continue
        uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers['lm'].data.foreach_get('uv', uv)
        P = uv.reshape(-1, 2) * np.array([W, H], np.float32); P[:, 1] = H - P[:, 1]
        ls = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_start', ls)
        lt = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_total', lt)
        Pl = P.tolist()
        for a, n in zip(ls.tolist(), lt.tolist()):
            dr.polygon(Pl[a:a + n], fill=255, outline=255)
    m = np.asarray(mk) > 0
    cov = m.mean()
    if dil: m = ndimage.binary_dilation(m, iterations=dil)
    a = np.asarray(im)
    # texels of kept faces that received no light at all (hidden parts of partly visible faces) are pure black in
    # the lossless PNG; treat them as unused too, so they do not bleed into the visible texels' mip levels
    m = m & (a.max(2) > 2)
    if m.any() and not m.all():
        idx = ndimage.distance_transform_edt(~m, return_distances=False, return_indices=True)
        a = a[idx[0], idx[1]]; del idx
    Image.fromarray(a).save(out, quality=88, optimize=True)
    log('    pad %s: covered %.3f -> %s' % (os.path.basename(path), cov, os.path.basename(out)))
    return out


def export_room(room, objs, atlas_paths, path):
    """copies of the room's group objects, split per kind (face attribute b3_kind) and joined per kind; unlit baked
    materials (gloss_* where the source material is glossy); GLB with +Y up and embedded JPEG atlases"""
    coll = bpy.data.collections.new('b3_export_' + room)
    bpy.context.scene.collection.children.link(coll)
    parts = {}
    copies = []
    for o in objs:
        grp = o['b3_group']
        c = o.copy(); c.data = o.data.copy(); coll.objects.link(c)
        for k in list(c.keys()): del c[k]
        nk = cull_hidden_faces(c.data, RAWPX.get((room, grp))) if grp in ('furn', 'metal') else 0
        if nk: log('  %s/%s: culled %d hidden faces' % (room, grp, nk))
        copies.append((o, c, grp))
    final_atlas = {}
    for g, pth in atlas_paths.items():     # fill unused (incl. culled) texels from their nearest used texel
        final_atlas[g] = pad_atlas(pth, [c.data for o, c, grp in copies if grp == g])
    for o, c, grp in copies:
        me = c.data
        slots = [s.material for s in o.material_slots]
        newmats, remap = [], []
        for m in slots or [None]:
            if grp in ('glass', 'sheer'):
                nm = glass_material(m, grp == 'sheer')
            else:
                g = mat_info(m)['gloss'] if m else False
                pre = ('gloss_mirror_' if (g and MIRROR_RX.search(m.name)) else 'gloss_' if g else 'mat_')
                nm = baked_material(pre + room + '_' + grp, final_atlas[grp])
            if nm not in newmats: newmats.append(nm)
            remap.append(newmats.index(nm))
        mi = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('material_index', mi)
        mi = np.array(remap, np.int32)[np.clip(mi, 0, len(remap) - 1)]
        me.materials.clear()
        for m in newmats: me.materials.append(m)
        me.polygons.foreach_set('material_index', mi)
        for l in list(me.uv_layers):
            if l.name != 'lm' or grp in ('glass', 'sheer'): me.uv_layers.remove(l)
        kinds = np.empty(len(me.polygons), np.int32); me.attributes['b3_kind'].data.foreach_get('value', kinds)
        for a in [a.name for a in me.attributes if a.name.startswith('b3_') or a.name in ('cg', 'Col', 'tone', 'hem', 'ao')]:
            try: me.attributes.remove(me.attributes[a])
            except Exception: pass
        for a in list(me.color_attributes): me.color_attributes.remove(a)
        uk = sorted(set(kinds.tolist()))
        for j, ki in enumerate(uk):
            if j == len(uk) - 1: part = c
            else:
                part = c.copy(); part.data = c.data.copy(); coll.objects.link(part)
            if len(uk) > 1:
                bm = bmesh.new(); bm.from_mesh(part.data); bm.faces.ensure_lookup_table()
                bmesh.ops.delete(bm, geom=[f for f in bm.faces if kinds[f.index] != ki], context='FACES')
                bm.to_mesh(part.data); bm.free()
            parts.setdefault(KINDS[ki], []).append(part)
    finals = []
    for kind, lst in sorted(parts.items()):
        name = kind + '__' + room
        base = bpy.data.objects.new(name, bpy.data.meshes.new(name)); coll.objects.link(base)
        deselect_all()
        for c in lst: c.select_set(True)
        base.select_set(True); set_active(base)
        bpy.ops.object.join()
        me = base.data
        if 'lm' in me.uv_layers: me.uv_layers['lm'].name = 'UVMap'
        # drop unused material slots
        mi = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('material_index', mi)
        used = sorted(set(mi.tolist()))
        if len(used) < len(me.materials):
            keep = [me.materials[i] for i in used]; remap = {u: i for i, u in enumerate(used)}
            mi = np.array([remap[x] for x in mi], np.int32)
            me.materials.clear()
            for m in keep: me.materials.append(m)
            me.polygons.foreach_set('material_index', mi)
        finals.append(base)
    deselect_all()
    for f in finals: f.select_set(True)
    set_active(finals[0])
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_yup=True,
                              export_apply=True, export_texcoords=True, export_normals=args.normals,
                              export_tangents=False, export_materials='EXPORT', export_image_format='AUTO',
                              export_vertex_color='NONE', export_attributes=False, export_cameras=False,
                              export_lights=False, export_extras=False, export_animations=False)
    if args.quantize and os.path.exists(os.path.join(HERE, 'tools', 'quantize.mjs')):
        import subprocess
        tmp = path + '.q.glb'
        r = subprocess.run(['node', os.path.join(HERE, 'tools', 'quantize.mjs'), path, tmp], capture_output=True, text=True,
                           cwd=os.path.join(HERE, 'tools'))
        if r.returncode == 0 and os.path.exists(tmp):
            log('  quantized %.2f -> %.2f MB' % (os.path.getsize(path) / 1e6, os.path.getsize(tmp) / 1e6))
            os.replace(tmp, path)
        else:
            log('  !! quantize failed, keeping float GLB:', r.stderr[-300:])
    tris = sum(tri_count(f.data) for f in finals)
    pts = np.concatenate([np.array([f.matrix_world @ Vector(b) for b in f.bound_box]) for f in finals])
    mn = pts.min(0); mx = pts.max(0)
    bbox = [float(mn[0]), float(mn[2]), float(-mx[1]), float(mx[0]), float(mx[2]), float(-mn[1])]
    kinds = {f.name.split('__')[0]: tri_count(f.data) for f in finals}
    for f in finals:
        me = f.data; bpy.data.objects.remove(f); bpy.data.meshes.remove(me)
    for o in list(coll.objects):
        me = o.data; bpy.data.objects.remove(o)
        if me and me.users == 0: bpy.data.meshes.remove(me)
    bpy.data.collections.remove(coll)
    return tris, bbox, kinds


# ----------------------------------------------------------------------------------------------- extras
def write_manifest(updates, ceil_z):
    mpath = os.path.join(SITE, 'manifest.json')
    man = json.load(open(mpath)) if os.path.exists(mpath) else {}
    man.update({'version': 1, 'units': 'm', 'up': 'y', 'floorY': 0, 'ceilingY': round(ceil_z, 3)})
    rooms = {r['id']: r for r in man.get('rooms', [])}
    rooms.update(updates)
    man['rooms'] = [rooms[k] for k in sorted(rooms)]
    pts = json.load(open(os.path.join(TOUR, 'points.json')))
    sp = next((p for p in pts if p['id'] == 'foyer'), pts[0])
    tgt = next((p for p in pts if p['id'] == 'living'), pts[-1])
    # yaw: rotation about three +Y of a camera that looks down -Z at yaw 0 (three.js default camera)
    dx = tgt['xy'][0] - sp['xy'][0]; dz = -(tgt['xy'][1] - sp['xy'][1])
    yaw = math.atan2(-dx, -dz)
    man['spawn'] = {'pos': [sp['xy'][0], 1.6, -sp['xy'][1]], 'yaw': round(yaw, 4), 'room': 'foyer',
                    'yawConvention': 'three.js Euler Y; 0 looks along -Z'}
    man['panos'] = [{'id': p['id'], 'name': p['name'], 'pos': [p['xy'][0], p.get('z', 1.5), -p['xy'][1]],
                     'img': 'pano_%s.jpg' % p['id'], 'links': p.get('links', [])} for p in pts]
    man['panoConvention'] = 'equirect; image centre looks along blender +X = three +X; image x = 0.5 - yaw/2pi, yaw CCW from +X seen from above'
    if os.path.exists(os.path.join(SITE, 'env.jpg')):
        man['env'] = 'env.jpg'
    json.dump(man, open(mpath, 'w'), indent=1)


def copy_panos():
    pts = json.load(open(os.path.join(TOUR, 'points.json')))
    for p in pts:
        src = os.path.join(TOUR, 'pano_%s.jpg' % p['id'])
        dst = os.path.join(SITE, 'pano_%s.jpg' % p['id'])
        if os.path.exists(src) and not os.path.exists(dst): shutil.copy2(src, dst)


def render_env(scn_view):
    """2048x1024 equirect of the world as the camera sees it (centre = +X), display-ready"""
    dst = os.path.join(SITE, 'env.jpg')
    if os.path.exists(dst) and not args.force: return
    sc = bpy.context.scene
    esc = bpy.data.scenes.new('b3_env')
    esc.world = sc.world
    esc.render.engine = 'CYCLES'; esc.cycles.samples = 16; esc.cycles.use_denoising = False
    esc.render.resolution_x = 2048; esc.render.resolution_y = 1024; esc.render.resolution_percentage = 100
    esc.render.threads_mode = 'FIXED'; esc.render.threads = args.threads
    cd = bpy.data.cameras.new('b3_envcam'); cd.type = 'PANO'
    try: cd.panorama_type = 'EQUIRECTANGULAR'
    except Exception: cd.cycles.panorama_type = 'EQUIRECTANGULAR'
    cam = bpy.data.objects.new('b3_envcam', cd); esc.collection.objects.link(cam)
    cam.location = (0, 0, 1.5); cam.rotation_euler = (math.pi / 2, 0, -math.pi / 2)
    esc.camera = cam
    vs = esc.view_settings
    vs.view_transform = scn_view['view_transform']; vs.look = scn_view['look']; vs.exposure = scn_view['exposure']
    esc.render.image_settings.file_format = 'JPEG'; esc.render.image_settings.quality = 85
    esc.render.filepath = dst
    bpy.ops.render.render(write_still=True, scene=esc.name)
    log('env.jpg written')


# ----------------------------------------------------------------------------------------------- main
def main():
    log('=' * 30, 'bake3d start', ' '.join(sys.argv[1:]))
    cache = os.path.join(CACHE, 'prepped_%d.blend' % int(args.max_tris))
    if os.path.exists(cache) and not args.reprep:
        bpy.ops.wm.open_mainfile(filepath=cache)
        log('loaded cached prepped scene', cache)
        load_rooms()
        objs = [o for o in bpy.context.scene.objects if o.type == 'MESH' and 'b3_group' in o.keys()]
    else:
        bpy.ops.wm.open_mainfile(filepath=SRC_BLEND)
        log('loaded', SRC_BLEND)
        load_rooms()
        for sid, nm, *_ in RECTS: ROOM_NAMES[sid] = nm
        objs = prep_scene()
        objs = classify(objs)
        objs = join_groups(objs)
        bpy.ops.wm.save_as_mainfile(filepath=cache, compress=False, copy=True)
        log('saved prepped cache', cache)
    for sid, nm, *_ in RECTS: ROOM_NAMES[sid] = nm
    ROOM_NAMES['shell'] = 'Exterior shell'
    sc = bpy.context.scene
    scn_view = dict(view_transform=sc.view_settings.view_transform, look=sc.view_settings.look,
                    exposure=sc.view_settings.exposure, gamma=sc.view_settings.gamma,
                    display=sc.display_settings.display_device)
    ceil_z = 2.9
    c = bpy.data.objects.get('Ceilings')
    rooms = {}
    for o in objs: rooms.setdefault(o['b3_room'], []).append(o)
    zs = []
    for o in objs:
        if o['b3_group'] != 'arch' or o['b3_room'] == 'shell': continue
        me = o.data; k = np.empty(len(me.polygons), np.int32); me.attributes['b3_kind'].data.foreach_get('value', k)
        c = np.empty(len(me.polygons) * 3, np.float32); me.polygons.foreach_get('center', c)
        zs += c.reshape(-1, 3)[k == KINDS.index('ceiling'), 2].tolist()
    if zs: ceil_z = float(np.percentile(zs, 10))
    # window glass as in the tour / walkthrough renders (pure transparency + Fresnel mirror, so the sun gets in)
    sys.path.insert(0, S)
    import detglass
    log('detglass:', detglass.fix_scene_glass())
    summary = {r: (len(l), sum(tri_count(o.data) for o in l)) for r, l in rooms.items()}
    log('rooms:', ', '.join('%s(%d obj, %d tris)' % (r, n, t) for r, (n, t) in sorted(summary.items())))
    log('total display tris %d' % sum(t for n, t in summary.values()))
    if args.list:
        dump = {}
        for o in objs:
            me = o.data; k = np.empty(len(me.polygons), np.int32); me.attributes['b3_kind'].data.foreach_get('value', k)
            dump.setdefault(o['b3_room'], {})[o['b3_group']] = {
                'tris': tri_count(me), 'area_m2': round(world_area(o), 1),
                'kinds': {KINDS[i]: int((k == i).sum()) for i in set(k.tolist())},
                'materials': [s_.material.name for s_ in o.material_slots if s_.material]}
        json.dump(dump, open(os.path.join(WORK, 'classes.json'), 'w'), indent=1)
        mats = {}
        for o in objs:
            for s_ in o.material_slots:
                if s_.material: mats[s_.material.name] = {k: v for k, v in mat_info(s_.material).items() if k != 'color' and v}
        json.dump(mats, open(os.path.join(WORK, 'mats.json'), 'w'), indent=0)
        return
    # render settings for baking
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
    sc.render.threads_mode = 'FIXED'; sc.render.threads = args.threads
    sc.cycles.use_denoising = False
    c = sc.cycles   # same light-path settings as tour/pano renders (pano.py)
    c.max_bounces = 8; c.diffuse_bounces = 4; c.glossy_bounces = 3; c.transmission_bounces = 6
    c.transparent_max_bounces = 16; c.sample_clamp_indirect = 4.0
    sc.render.bake.margin = max(8, int(16 * args.scale))
    sc.render.bake.margin_type = 'EXTEND'
    want = list(rooms) if args.rooms == 'all' else [r.strip() for r in args.rooms.split(',')]
    # order: interior rooms first, shell last
    want = sorted(want, key=lambda r: (r == 'shell', r))
    updates = {}
    mpath = os.path.join(SITE, 'manifest.json')
    for room in want:
        if room not in rooms:
            log('!! unknown room', room, 'known:', sorted(rooms)); continue
        glb = os.path.join(SITE, 'room_%s.glb' % room)
        if os.path.exists(glb) and not args.force:
            if not args.force_older_than:
                log('skip', room, '(glb exists)'); continue
            if os.path.getmtime(glb) >= os.path.getmtime(args.force_older_than):
                log('skip', room, '(glb newer than %s)' % os.path.basename(args.force_older_than)); continue
        tr = time.time()
        robjs = rooms[room]
        groups = {}
        for o in robjs:
            g = atlas_group(o)
            if g: groups.setdefault(g, []).append(o)
        ensure_materials([o for l in groups.values() for o in l])
        atlas_paths = {}; ginfo = {}
        for g, lst in sorted(groups.items()):
            tg = time.time()
            wa = sum(world_area(o) for o in lst)
            texel = (args.furn_texel / 100 if (g == 'furn' and args.furn_texel > 0) else
                     args.arch_texel / 100 if (g == 'arch' and args.arch_texel > 0) else TEXEL[g]) / args.scale
            N = math.sqrt(wa / PACK_EFF) / texel
            N = int(min(4096, max(256 if args.scale < 1 else 512, math.ceil(N / 256) * 256)))
            if g == 'metal': N = min(N, 2048)
            ua, wa = lightmap_uv(lst, N)
            dens = math.sqrt(wa / max(ua, 1e-9)) / N
            cap = 2048 if g == 'metal' else 4096
            if args.adapt > 1 and dens > 1.25 * texel and N < cap:
                # poorer fill than PACK_EFF assumed (many tiny islands): grow the atlas; UVs are resolution independent
                N2 = int(min(cap, math.ceil(N * min(dens / texel, args.adapt) / 256) * 256))
                log('    %s: fill %.3f -> texel %.2fcm > target %.2fcm: atlas %d -> %d' % (g, ua, dens * 100, texel * 100, N, N2))
                dens *= N / N2; N = N2
            tuv = time.time() - tg
            img = bpy.data.images.new('b3_%s_%s' % (room, g), N, N, float_buffer=True, alpha=False)
            passes = {'DIRECT', 'INDIRECT', 'DIFFUSE', 'TRANSMISSION', 'EMIT'}
            restore = []
            if g == 'metal': passes |= {'GLOSSY'}
            elif args.glossy:
                # dielectric specular adds the sheen/brightness the Cycles renders have; a roughness floor keeps the
                # (view-independent) bake from freezing sharp mirror-like reflections into the texture
                passes |= {'GLOSSY'}
                restore = floor_roughness({s_.material for o in lst for s_ in o.material_slots if s_.material}, args.gloss_rough)
            tb = time.time()
            bake(lst, img, 'COMBINED', passes, args.samples)
            for sock, v in restore: sock.default_value = v
            tbake = time.time() - tb
            alb = None
            ta = time.time()
            if g != 'metal' and not args.no_denoise:
                alb = bpy.data.images.new('b3_%s_%s_alb' % (room, g), N, N, float_buffer=True, alpha=False)
                bake(lst, alb, 'DIFFUSE', {'COLOR'}, args.albedo_samples)
            talb = time.time() - ta
            raw = os.path.join(WORK, '%s_%s_raw.exr' % (room, g))
            img.filepath_raw = raw; img.file_format = 'OPEN_EXR'; img.save()
            RAWPX[(room, g)] = np.array(img.pixels[:], np.float32).reshape(N, N, 4)[..., :3]
            path = os.path.join(WORK, 'atlas_%s_%s.png' % (room, g))     # lossless; padded + JPEG-encoded at export
            td = time.time()
            if args.demod and alb is not None:
                demodulated_save(img, alb, path, scn_view, room, g)
            else:
                denoise_and_save(img, alb, path, scn_view)
            tdn = time.time() - td
            atlas_paths[g] = path
            ginfo[g] = dict(size=N, objs=len(lst), tris=sum(tri_count(o.data) for o in lst), area_m2=round(wa, 1),
                            uv_fill=round(ua, 3), texel_cm=round(dens * 100, 2))
            ginfo[g].update(t_uv=round(tuv), t_bake=round(tbake), t_albedo=round(talb), t_denoise=round(tdn))
            log('  %s/%s: %d tris area %.1fm2 atlas %d uvfill %.2f texel %.2fcm | uv %.0fs bake %.0fs albedo %.0fs denoise+save %.0fs'
                % (room, g, ginfo[g]['tris'], wa, N, ua, dens * 100, tuv, tbake, talb, tdn))
            bpy.data.images.remove(img)
            if alb: bpy.data.images.remove(alb)
        te = time.time()
        tris, bbox, kinds = export_room(room, robjs, atlas_paths, glb)
        sz = os.path.getsize(glb)
        log('  %s: exported %s %.2f MB, %d tris %s, export %.0fs, ROOM TOTAL %.0fs'
            % (room, os.path.basename(glb), sz / 1e6, tris, kinds, time.time() - te, time.time() - tr))
        updates[room] = {'id': room, 'name': ROOM_NAMES.get(room, room), 'glb': os.path.basename(glb),
                         'bbox': [round(x, 3) for x in bbox], 'tris': tris, 'bytes': sz, 'kinds': kinds,
                         'atlases': {g: v['size'] for g, v in ginfo.items()}}
        write_manifest(updates, ceil_z)
    if not args.skip_extras:
        copy_panos()
        render_env(scn_view)
    write_manifest(updates, ceil_z)
    log('done in %.0fs' % (time.time() - T0))


main()
