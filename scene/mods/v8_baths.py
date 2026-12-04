"""v8 package 'baths': fixes every bathroom / powder-room finding of audit/AUDIT_REPORT.md (client-approved scene change).

    apply(log=print) -> report dict {'removed': [...], 'moved': [...], 'created': [...], 'changed': [...], 'skipped': [...]}
    python3 v8_baths.py in.blend out.blend [report.json]

Works on whatever blend is open (v5 or later, other v7/v8 mods may already have run): every target is looked up by name and
skipped with a log line if missing. Every object this module creates is named 'v8_baths ...'. Runs once per file (scene flag).
Touches only Bathroom 1-3, the Master Bathroom and the Powder Room (plus the Bath 2 vent opening and its louvres, which belong
to the Bath 2 west wall).

  Bathroom 1   #15  wet bay (behind the black screen) clad full height on its N, S and E faces in hand-made sand-glazed zellige
                    (10 x 10 cm, glossy, uneven glaze), the black shower set and drain moved 12 mm out onto the new face
  Bathroom 3   #5   rain shower (head, arm, mixer) moved off the louvred vent: x 5.36 -> 4.86
               #14  brick slips rebuilt as ONE continuous mesh with world-space UVs (along-wall metres, z), no per-panel seams
                    round the vent cut-out (Bath 2 brick rebuilt the same way)
               #35  vanity reeds get a 'v8_baths teak vertical' copy of the teak (box mapping rotated 90 deg) so the grain runs along the flutes
  Bathroom 2   #8   mirror, both sconces, vessel and mixer shifted 0.10 m west (sconce globe now ~8 cm clear of the glass and channel)
               #34  louvred vent raised 0.30 m (sill 1.85 -> 2.15, head 2.30 -> 2.60) so the open door leaf (top 2.075) no longer covers it
  Powder Room  #10  east skirting rebuilt with a gap at the doorway (cut at the jambs, y 3.199..3.943)
               #11  NE pier face (y 4.6975, x -3.769..-3.569) bisected at the east wall and given the palm mural
               #33  towel shelf moved from the east wall beside the vanity to the south wall at x -4.85 (west of the door swing)
  Master Bath  #37  bronze mirror raised 7 cm (bottom rail 1.23 -> 1.30) so the spout lever is clear; mirror wash raised with it
               #26  lighter verde marble copies (+20 % walls / slab, +15 % floor, roughness 0.12 -> 0.2), downlights 60 / 40 / 70 W
                    (shower spot 75 deg), 2700 K perimeter cove (verde ledges on W, S, E walls with up-lighting LED + ceiling wash),
                    shower wall-wash from under the S cove, LED under the shower-bench lip
"""
import bpy, bmesh, math, os, sys, json
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

_HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (_HERE, os.path.join(os.path.dirname(_HERE), 'tools')):
    if _p not in sys.path: sys.path.insert(0, _p)

PFX = 'v8_baths '
H = 2.9
FLAG = 'v8_baths_applied'
RECT = {   # plan rects (x0, y0, x1, y1) from scene/plan.json
    'Master Bathroom': (-7.869, -7.8125, -5.019, -5.4625),
    'Bathroom 1': (-7.869, 3.1675, -5.439, 4.6975),
    'Bathroom 2': (-7.869, -1.9125, -5.439, -0.3825),
    'Bathroom 3': (4.591, -0.4925, 6.121, 2.7547),
    'Powder Room': (-5.339, 3.1675, -3.569, 4.6975),
}
WARM = (1.0, 0.70, 0.43)            # ~2700 K (linear)
REP = None
LOG = print
VB = C = decor = None


def _imports():
    global VB, C, decor
    if VB is None:
        import v5_baths as _vb, common as _c, decor as _d
        VB, C, decor = _vb, _c, _d


# ------------------------------------------------------------------------------------------------ bookkeeping
def _o(name): return bpy.data.objects.get(name)
def _fam(o): return [o] + list(o.children_recursive)
def _skip(what):
    REP['skipped'].append(what); LOG('  -- skip:', what)
def _coll(room):
    c = bpy.data.collections.get(room)
    if not c: c = bpy.data.collections.new(room); bpy.context.scene.collection.children.link(c)
    return c
def _adopt(o, room):
    """link a created object (and its children) into the room collection only, record the names"""
    c = _coll(room)
    for q in _fam(o):
        for u in list(q.users_collection): u.objects.unlink(q)
        c.objects.link(q)
        assert q.name.startswith(PFX), q.name
        REP['created'].append(q.name)
    return o
def _remove(o):
    for q in reversed(_fam(o)):
        REP['removed'].append(q.name); bpy.data.objects.remove(q)
def _move_world(o, d=None, M=None, note=''):
    """move a root (world-space translation d or full matrix M applied on the left)"""
    M = M or Matrix.Translation(Vector(d))
    p0 = o.matrix_world.translation.copy(); o.matrix_world = M @ o.matrix_world
    REP['moved'].append({'name': o.name, 'from': [round(v, 4) for v in p0], 'to': [round(v, 4) for v in o.matrix_world.translation], 'note': note})
def _set_light(o, energy=None, spot=None):
    if energy is not None: o.data.energy = energy
    if spot is not None: o.data.spot_size = math.radians(spot)
def _warm(ld):
    ld.color = WARM
    try: ld.use_temperature = True; ld.temperature = 2700.0; ld.color = (1, 1, 1)
    except Exception: pass
def _light(name, kind, loc, energy, aim=None, **kw):
    o = VB._light(name, kind, loc, energy, aim=aim, **kw); _warm(o.data)
    if kind == 'AREA': o.visible_camera = False          # show the glow, never the emitter
    return o
def _root(name, parts):
    r = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(r)
    for p in parts: p.parent = r
    return r


# ------------------------------------------------------------------------------------------------ materials
def m_zellige():
    """hand-made zellige, 10 x 10 cm, sand / ivory glaze with pooled darker edges, uneven glossy surface (world projected)"""
    name = PFX + 'zellige sand'
    m = bpy.data.materials.get(name)
    if m: return m
    from decor import _N, _math, _mixc, _ramp, _noise, _bump
    col = C.col
    m, nt, p = VB._new(name); L = nt.links.new
    u, v, (x, y, z) = VB._plan_uv(nt); rnd, jm, edge = VB._tile_grid(nt, u, v, 0.10, 0.10, 0.003)
    r_, g_, b_ = VB._sepv(nt, rnd)
    base = _ramp(nt, r_, [(0.0, col('#c9b08a')), (0.35, col('#d8c39f')), (0.7, col('#e6d6b8')), (1.0, col('#d2b991'))])
    vec = VB._vadd(nt, VB._comb(nt, x, y, z), VB._vadd(nt, rnd, (17.0, 17.0, 17.0), 'MULTIPLY'))
    pool = _noise(nt, vec, 14.0, 3.0, 0.6)
    c = _mixc(nt, _math(nt, 'MULTIPLY', _math(nt, 'SMOOTHSTEP', 0.45, 0.75, pool), 0.35), base, col('#b39470'))
    c = _mixc(nt, _math(nt, 'MULTIPLY', _math(nt, 'SUBTRACT', 1.0, edge), 0.45), c, col('#a98a63'))    # glaze pooled at the rim
    c = _mixc(nt, jm, c, col('#d9cdb8')); L(c, p.inputs['Base Color'])
    L(_math(nt, 'ADD', _math(nt, 'MULTIPLY', jm, 0.6), _math(nt, 'MULTIPLY_ADD', pool, 0.08, 0.05), clamp=True), p.inputs['Roughness'])
    p.inputs['Coat Weight'].default_value = 0.6; p.inputs['Coat Roughness'].default_value = 0.04
    wav = _noise(nt, vec, 7.0, 2.0, 0.5)
    h = _math(nt, 'ADD', _math(nt, 'MULTIPLY', edge, 0.6), _math(nt, 'MULTIPLY', wav, 0.5))
    L(_bump(nt, h, 0.45, 0.003), p.inputs['Normal'])
    return m

def _brick_uv_mat():
    """'Baths brick slips' (box projected, object space) -> copy driven by the mesh UVs (metres along the wall, z)"""
    name = PFX + 'brick slips uv'
    m = bpy.data.materials.get(name)
    if m: return m
    src = bpy.data.materials.get('Baths brick slips') or VB.m_brick()
    m = src.copy(); m.name = name; nt = m.node_tree
    for n in list(nt.nodes):
        if n.type == 'TEX_COORD':
            for l in list(n.outputs['Object'].links): nt.links.new(n.outputs['UV'], l.to_socket)
        if n.type == 'TEX_IMAGE': n.projection = 'FLAT'
    return m

def _teak_vertical():
    name = PFX + 'teak vertical'
    m = bpy.data.materials.get(name)
    if m: return m
    src = bpy.data.materials.get('Baths teak') or VB.m_wood('teak')
    m = src.copy(); m.name = name
    for n in m.node_tree.nodes:
        if n.type == 'MAPPING': n.inputs['Rotation'].default_value = (math.radians(90), 0.0, 0.0)
    return m

def _lighter(src_name, new_name, gain, rough_from=0.12, rough_to=None):
    """copy of a Principled material with the base colour multiplied by `gain` (HSV value) and the roughness constant raised"""
    m = bpy.data.materials.get(new_name)
    if m: return m
    src = bpy.data.materials.get(src_name)
    if not src: return None
    m = src.copy(); m.name = new_name; nt = m.node_tree; p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    bc = p.inputs['Base Color']
    hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Value'].default_value = gain; hs.inputs['Saturation'].default_value = 0.97
    if bc.links:
        s = bc.links[0].from_socket; nt.links.new(s, hs.inputs['Color'])
    else: hs.inputs['Color'].default_value = bc.default_value
    nt.links.new(hs.outputs['Color'], bc)
    if rough_to is not None:
        ro = p.inputs['Roughness']
        if ro.links:
            n = ro.links[0].from_node
            for i in n.inputs:
                if not i.is_linked and isinstance(i.default_value, float) and abs(i.default_value - rough_from) < 1e-3: i.default_value = rough_to
        elif abs(ro.default_value - rough_from) < 0.03: ro.default_value = rough_to
    return m


# ------------------------------------------------------------------------------------------------ geometry
def continuous_panel(name, rect, side, a0, a1, z0, z1, t, holes, m, uv_scale=1.0):
    """wall cladding a0..a1 x z0..z1, t thick, as ONE mesh (shared vertices, no seams) cut round rectangular holes [(a, b, z_lo, z_hi)].
    UVs are world metres: u = distance along the wall (left -> right as seen from the room), v = z; reveal faces continue the mapping."""
    o_, u_, n_ = VB._frame(rect, side)
    right = (-n_).cross(Vector((0, 0, 1)))               # viewer's right when facing the wall
    xs = sorted({a0, a1, *[max(a0, min(a1, h[0])) for h in holes], *[max(a0, min(a1, h[1])) for h in holes]})
    zs = sorted({z0, z1, *[max(z0, min(z1, h[2])) for h in holes], *[max(z0, min(z1, h[3])) for h in holes]})
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap'); V = {}
    def vert(i, j, d):
        k = (i, j, d)
        if k not in V: V[k] = bm.verts.new(tuple(VB._wp(rect, side, xs[i], zs[j], d)))
        return V[k]
    def uv_of(co, d_off=Vector((0, 0))):
        return (co.dot(right) * uv_scale + d_off.x, co.z * uv_scale + d_off.y)
    cells = set()
    for i in range(len(xs) - 1):
        for j in range(len(zs) - 1):
            if xs[i + 1] - xs[i] < 1e-4 or zs[j + 1] - zs[j] < 1e-4: continue
            xm, zm = (xs[i] + xs[i + 1]) / 2, (zs[j] + zs[j + 1]) / 2
            if any(h[0] <= xm <= h[1] and h[2] <= zm <= h[3] for h in holes): continue
            cells.add((i, j))
    for (i, j) in cells:
        f = bm.faces.new((vert(i, j, t), vert(i + 1, j, t), vert(i + 1, j + 1, t), vert(i, j + 1, t)))
        if f.normal.dot(n_) < 0: f.normal_flip()
        for l in f.loops: l[uvl].uv = uv_of(l.vert.co)
    # side faces on every boundary edge of the front
    for (i, j) in cells:
        for (di, dj, e) in ((0, -1, ((i, j), (i + 1, j))), (0, 1, ((i, j + 1), (i + 1, j + 1))), (-1, 0, ((i, j), (i, j + 1))), (1, 0, ((i + 1, j), (i + 1, j + 1)))):
            if (i + di, j + dj) in cells: continue
            (pa, pb) = e
            q = [vert(*pa, t), vert(*pb, t), vert(*pb, 0.0), vert(*pa, 0.0)]
            try: f = bm.faces.new(q)
            except ValueError: continue
            cen = VB._wp(rect, side, (xs[i] + xs[i + 1]) / 2, (zs[j] + zs[j + 1]) / 2, t / 2)
            if f.normal.dot(f.calc_center_median() - cen) < 0: f.normal_flip()
            for l in f.loops:
                dd = (l.vert.co - VB._wp(rect, side, 0, 0, 0)).dot(n_)        # depth below the front, carries the pattern round the arris
                off = Vector((0, -(t - dd) * uv_scale)) if dj != 0 else Vector(((t - dd) * uv_scale * (-1 if di < 0 else 1), 0))
                l[uvl].uv = uv_of(l.vert.co, off)
    o = C.obj_from_bm(name, bm, m)
    for pl in o.data.polygons: pl.use_smooth = False
    return o


# ------------------------------------------------------------------------------------------------ rooms
def bathroom1():
    room = 'Bathroom 1'; rect = RECT[room]; x0, y0, x1, y1 = rect
    scr = _o('Bathroom 1 – shower screen')
    if scr:
        from common import bounds
        lo, hi = bounds([q for q in _fam(scr) if q.type == 'MESH']); a_scr = hi.x + 0.001
    else: a_scr = x1 - 0.82 + 0.012
    t = 0.012; z = m_zellige(); parts = []
    parts.append(VB.wall_panel(PFX + 'Bathroom 1 – shower zellige N', rect, 'N', a_scr, x1 - t, 0.0, H, z, t=t, bevel=0.002))
    parts.append(VB.wall_panel(PFX + 'Bathroom 1 – shower zellige S', rect, 'S', a_scr, x1 - t, 0.0, H, z, t=t, bevel=0.002))
    parts.append(VB.wall_panel(PFX + 'Bathroom 1 – shower zellige E', rect, 'E', y0, y1, 0.0, H, z, t=t, bevel=0.002))
    _adopt(_root(PFX + 'Bathroom 1 – shower zellige', [p for p in parts if p]), room)
    for nm in ('Bathroom 1 – rain shower', 'Bathroom 1 – drain root'):
        o = _o(nm)
        if o: _move_world(o, (-t, 0, 0), note='#15 onto the new zellige face')
        else: _skip(nm)
    dl = _o('Bathroom 1 – downlight 1')
    lt = next((c for c in _fam(dl) if c.type == 'LIGHT'), None) if dl else None
    if lt: _set_light(lt, 40.0); REP['changed'].append(f'{lt.name}: 24 -> 40 W (shower bay exposure)')
    REP['changed'].append('#15 Bathroom 1 wet bay clad in zellige (N, S, E), 12 mm')

def _rebuild_brick(room, side, a0, a1, holes):
    rect = RECT[room]; old = _o(f'{room} – brick accent') or _o(f'{room} – brick accent 0')
    if not old: _skip(f'{room} – brick accent'); return None
    t = 0.02
    if old.type == 'MESH':
        from common import bounds
        lo, hi = bounds([old]); t = round((hi - lo)[0 if side in 'WE' else 1], 4) or 0.02
    new = continuous_panel(PFX + f'{room} – brick accent', rect, side, a0, a1, 0.0, H, t, holes, _brick_uv_mat())
    par = old.parent; _remove(old)
    _adopt(new, room)
    if par: REP['changed'].append(f'{room} brick: kept {par.name} (LED / wall washer), slips replaced by {new.name}')
    return new

def bathroom3():
    room = 'Bathroom 3'; rect = RECT[room]; x0, y0, x1, y1 = rect
    ss = _o('Bathroom 3 – rain shower')
    if ss: _move_world(ss, (4.86 - ss.matrix_world.translation.x, 0, 0), note='#5 off the louvred vent (x 5.13..5.64)')
    else: _skip('Bathroom 3 – rain shower')
    _rebuild_brick(room, 'S', x0, x1, [(5.1316, 5.6416, 1.85, 2.30)])
    tv = _teak_vertical(); k = 0
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.name.startswith('Bathroom 3 – floating vanity reed'):
            for i, mm in enumerate(o.data.materials):
                if mm and mm.name.startswith('Baths teak'): o.data.materials[i] = tv; k += 1
    REP['changed'].append(f'#35 Bathroom 3 vanity reeds -> {tv.name} ({k} slots)')
    if not k: _skip('Bathroom 3 reeds')

def _raise_vent(room_side_y, louvre_root, dz=0.30, x_lo=-8.09, x_hi=-7.86):
    """move a vent opening in the 'Walls' mesh up by dz (verts at the sill / head heights inside the opening's y span) + its louvres"""
    w = _o('Walls')
    if not w: _skip('Walls'); return
    ya, yb, s, hd = room_side_y
    if w.data.users > 1: w.data = w.data.copy()
    Mi = w.matrix_world.inverted(); Mw = w.matrix_world; k = 0
    for v in w.data.vertices:
        p = Mw @ v.co
        if x_lo <= p.x <= x_hi and ya - 0.003 <= p.y <= yb + 0.003:
            if abs(p.z - hd) < 1e-3: p.z = hd + dz; v.co = Mi @ p; k += 1
            elif abs(p.z - s) < 1e-3: p.z = s + dz; v.co = Mi @ p; k += 1
    w.data.update(); REP['changed'].append(f'Walls: vent y {ya}..{yb} raised {dz} m ({k} verts): sill {s}->{s + dz}, head {hd}->{hd + dz}')
    lr = _o(louvre_root)
    if lr: _move_world(lr, (0, 0, dz), note='#34 vent raised with its opening')
    else: _skip(louvre_root)

def bathroom2():
    room = 'Bathroom 2'; rect = RECT[room]; x0, y0, x1, y1 = rect
    for nm in ('Bathroom 2 – round timber mirror', 'Bathroom 2 – sconce 0', 'Bathroom 2 – sconce 1', 'Bathroom 2 – oval vessel', 'Bathroom 2 – brass mixer'):
        o = _o(nm)
        if o: _move_world(o, (-0.10, 0, 0), note='#8 clear of the shower glass')
        else: _skip(nm)
    _raise_vent((-1.463, -0.913, 1.85, 2.30), 'Vent West Balcony – Bath 2')
    _rebuild_brick(room, 'E', y0, y1, [])

def powder():
    room = 'Powder Room'; rect = RECT[room]; x0, y0, x1, y1 = rect
    # 10: east skirting cut at the door jambs
    old = _o('Powder Room – skirting E'); par = _o('Powder Room – skirting E root')
    olive = bpy.data.materials.get('Baths olive paint') or VB.m_paint('Baths olive paint', '#5f6648', 0.55)
    t = 0.012
    if old:
        if old.data.materials and old.data.materials[0]: olive = old.data.materials[0]
        _remove(old)
    if par and not par.children: _remove(par)
    door = (3.1993, 3.9431)
    lin = _o('Door Powder Room – Dining lining')
    if lin:
        from common import bounds
        lo, hi = bounds([lin]); door = (lo.y, hi.y)
    sk = VB.wall_panel(PFX + 'Powder Room – skirting E', rect, 'E', y0 + t, y1 - t, 0.0, 0.08, olive, t=t, holes=[(door[0] - 0.001, door[1] + 0.001, -1.0, 2.2)], bevel=0.003)   # butts the N / S runs
    if sk: _adopt(_root(PFX + 'Powder Room – skirting E root', [sk]), room)
    # 11: NE pier face gets the mural
    w = _o('Walls'); mural = bpy.data.materials.get('Baths palm panorama')
    if w and mural:
        if w.data.users > 1: w.data = w.data.copy()
        mi = next((i for i, mm in enumerate(w.data.materials) if mm == mural), None)
        bm = bmesh.new(); bm.from_mesh(w.data); Mw = w.matrix_world; Mi = Mw.inverted(); nfix = 0
        cand = [f for f in bm.faces if abs((Mw @ f.calc_center_median()).y - y1) < 0.004 and f.normal.y < -0.9
                and x1 - 0.25 < (Mw @ f.calc_center_median()).x < x1 + 0.12 and f.material_index != mi]
        for f in cand:
            xs = [(Mw @ v.co).x for v in f.verts]
            if min(xs) < x1 - 1e-3 < max(xs) - 2e-3:
                res = bmesh.ops.bisect_plane(bm, geom=list(f.verts) + list(f.edges) + [f], plane_co=Mi @ Vector((x1, 0, 0)), plane_no=(1, 0, 0))
        bm.faces.ensure_lookup_table()
        for f in bm.faces:
            c = Mw @ f.calc_center_median()
            if abs(c.y - y1) < 0.004 and f.normal.y < -0.9 and x0 < c.x < x1 and f.material_index != mi:
                f.material_index = mi; nfix += 1
        bm.to_mesh(w.data); bm.free(); w.data.update()
        REP['changed'].append(f'#11 Walls: {nfix} powder north-wall face(s) bisected at x {x1} and given Baths palm panorama')
        if not nfix: _skip('powder NE pier face (already fixed?)')
    else: _skip('Walls / Baths palm panorama')
    # 33: towel shelf to the south wall
    sh = _o('Powder Room – brass towel shelf')
    if sh:
        p0 = sh.matrix_world.translation.copy()
        VB._put(sh, rect, 'S', -4.85, z=0.98)
        bpy.context.view_layer.update()
        REP['moved'].append({'name': sh.name, 'from': [round(v, 4) for v in p0], 'to': [round(v, 4) for v in sh.matrix_world.translation], 'note': '#33 south wall west of the door swing'})
    else: _skip('Powder Room – brass towel shelf')

def master():
    room = 'Master Bathroom'; rect = RECT[room]; x0, y0, x1, y1 = rect
    # 37: mirror up 7 cm (+ its wash light)
    for nm in ('Master Bathroom – bronze mirror', 'Master Bathroom – mirror wash root'):
        o = _o(nm)
        if not o: _skip(nm); continue
        if nm.endswith('root') and o.type == 'EMPTY':
            for c in o.children: _move_world(c, (0, 0, 0.07), note='#37 above the raised mirror')
        else: _move_world(o, (0, 0, 0.07), note='#37 bottom rail 1.23 -> 1.30, clear of the spout lever')
    # 26: lighter verde
    wall_m = _lighter('Baths verde marble', PFX + 'verde marble', 1.2, 0.12, 0.2)
    floor_m = _lighter('Baths verde marble honed', PFX + 'verde marble honed', 1.15)
    slab_m = _lighter('Baths verde slab', PFX + 'verde slab', 1.2, 0.14, 0.2)
    swaps = {'Baths verde marble': wall_m, 'Baths verde marble honed': floor_m, 'Baths verde slab': slab_m}
    w = _o('Walls'); n = 0
    if w and wall_m:
        for i, mm in enumerate(w.data.materials):
            if mm and mm.name == 'Baths verde marble': w.data.materials[i] = wall_m; n += 1
    for o in bpy.data.objects:
        if o.type != 'MESH' or not (o.name.startswith(room) or o.name == 'Floor ' + room): continue
        for i, mm in enumerate(o.data.materials):
            if mm and mm.name in swaps and swaps[mm.name]: o.data.materials[i] = swaps[mm.name]; n += 1
    REP['changed'].append(f'#26 verde marble lightened (walls +20 %, slab +20 %, floor +15 %, rough 0.12 -> 0.2): {n} slots')
    for i, (e, sp) in enumerate(((60.0, None), (40.0, None), (70.0, 75.0))):
        r = _o(f'Master Bathroom – downlight {i}')
        lt = next((c for c in _fam(r) if c.type == 'LIGHT'), None) if r else None
        if lt: _set_light(lt, e, sp); REP['changed'].append(f'{lt.name}: {e} W' + (f', {sp} deg' if sp else ''))
        else: _skip(f'Master Bathroom – downlight {i}')
    # 2700 K perimeter cove (W, S, E) with up-light, S cove also washes the shower wall, bench lip LED
    slab = slab_m or bpy.data.materials.get('Baths verde slab'); zc0, zc1, d = 2.70, 2.75, 0.10; parts = []
    runs = {'W': (y0 + 0.002, y1 - 0.035), 'E': (y0 + 0.002, y1 - 0.035), 'S': (x0 + d + 0.002, x1 - d - 0.002)}
    for side, (a0, a1) in runs.items():
        o_, u_, n_ = VB._frame(rect, side); L_ = a1 - a0
        c = VB._wp(rect, side, (a0 + a1) / 2, (zc0 + zc1) / 2, d / 2)
        size = (L_, d, zc1 - zc0) if side in 'NS' else (d, L_, zc1 - zc0)
        parts.append(C.box(PFX + f'{room} – cove ledge {side}', size, tuple(c), slab, bevel=0.004))
        pa = VB._wp(rect, side, a0 + 0.03, zc1 + 0.003, d - 0.025); pb = VB._wp(rect, side, a1 - 0.03, zc1 + 0.003, d - 0.025)
        parts.append(VB.make_led_strip(PFX + f'{room} – cove LED {side}', tuple(pa), tuple(pb), w=0.012, strength=40.0))
        up = _light(PFX + f'{room} – cove uplight {side}', 'AREA', tuple((pa + pb) / 2 + Vector((0, 0, 0.012))), 10.0 * L_,
                    aim=tuple((pa + pb) / 2 + Vector((0, 0, 1)) + n_ * 0.35), size=0.03, sx=L_ - 0.08, sy=0.03, spread=160)
        if side in 'WE': up.data.size, up.data.size_y = 0.03, L_ - 0.08
        parts.append(up)
    # shower wall wash from under the S cove (aimed at the foot of the S wall), plus a visible LED line under the ledge
    sa, sb = -6.93, x1 - 0.03
    pa = VB._wp(rect, 'S', sa, zc0 - 0.003, 0.022); pb = VB._wp(rect, 'S', sb, zc0 - 0.003, 0.022)
    led = VB.make_led_strip(PFX + f'{room} – shower wash LED', tuple(pa), tuple(pb), w=0.012, strength=25.0); parts.append(led)
    lc = VB._wp(rect, 'S', (x0 + d + x1 - d) / 2, zc0 - 0.035, d - 0.006)
    parts.append(C.box(PFX + f'{room} – cove lip S', (x1 - x0 - 2 * d - 0.004, 0.012, 0.07), tuple(lc), slab, bevel=0.002))   # hides the tape, shows the glow
    ww = _light(PFX + f'{room} – shower wall wash', 'AREA', tuple((pa + pb) / 2 - Vector((0, 0, 0.01))), 32.0 * (sb - sa),
                aim=tuple(VB._wp(rect, 'S', (sa + sb) / 2, 0.0, 0.30)), size=0.03, sx=sb - sa - 0.06, sy=0.03, spread=60)
    parts.append(ww)
    # bench lip LED (bench front edge at x1 - 0.42, underside z 0.44)
    b = _o('Master Bathroom – shower bench')
    bx, by0, by1, bz = x1 - 0.42, y0 + 0.10, y0 + 1.0, 0.44
    if b:
        from common import bounds
        lo, hi = bounds([b]); bx, by0, by1, bz = lo.x, lo.y, hi.y, lo.z
    parts.append(VB.make_led_strip(PFX + f'{room} – bench LED', (bx + 0.03, by0 + 0.03, bz - 0.003), (bx + 0.03, by1 - 0.03, bz - 0.003), w=0.012, strength=30.0))
    parts.append(_light(PFX + f'{room} – bench glow', 'AREA', (bx + 0.03, (by0 + by1) / 2, bz - 0.012), 10.0, aim=(bx + 0.03, (by0 + by1) / 2, 0.0),
                        size=0.02, sx=0.02, sy=by1 - by0 - 0.08, spread=100))
    # lip on the front of the existing mosaic ledge (z 1.235..1.265, 0.10 deep) so its LED tape is hidden, only the wash shows
    led = _o('Master Bathroom – mosaic ledge')
    if led:
        from common import bounds
        lo, hi = bounds([led])
        parts.append(C.box(PFX + f'{room} – mosaic ledge lip', (hi.x - lo.x, 0.012, 0.028), ((lo.x + hi.x) / 2, lo.y + 0.006, hi.z + 0.014), slab, bevel=0.002))
    else: _skip('Master Bathroom – mosaic ledge')
    _adopt(_root(PFX + f'{room} – cove and wall lighting', parts), room)


def finishing():
    """quality bar: no white ceiling discs (bath 2 / 3 downlight trims -> antique brass), no exposed LED tape (bath 2 / 3 ceiling-edge
    wall washers get a lime-plaster fascia lip), emitters hidden from camera"""
    br = VB.m_brass(); k = 0
    for room in ('Bathroom 2', 'Bathroom 3'):
        for i in range(4):
            t = _o(f'{room} – downlight {i} trim')
            if not t: continue
            for j, mm in enumerate(t.data.materials):
                if mm and mm.name == 'Baths downlight trim': t.data.materials[j] = br; k += 1
    REP['changed'].append(f'downlight trims Bathroom 2 / 3 -> antique brass ({k} slots)')
    ceil = bpy.data.materials.get('Ceiling flat white') or VB.m_paint('Baths lip plaster', '#f1ece2', 0.85)
    for room, side, (a0, a1) in (('Bathroom 2', 'E', RECT['Bathroom 2'][1::2]), ('Bathroom 3', 'S', RECT['Bathroom 3'][0::2])):
        if not _o(f'{room} – wall washer LED'): _skip(f'{room} – wall washer LED'); continue
        rect = RECT[room]; c = VB._wp(rect, side, (a0 + a1) / 2, H - 0.04, 0.066)
        size = (a1 - a0, 0.012, 0.08) if side in 'NS' else (0.012, a1 - a0, 0.08)
        _adopt(C.box(PFX + f'{room} – wall washer lip', size, tuple(c), ceil, bevel=0.002), room)
        w = _o(f'{room} – wall washer')
        if w: w.visible_camera = False
    for room in RECT:
        for o in bpy.data.objects:
            if o.type == 'LIGHT' and o.data.type == 'AREA' and o.name.startswith((room, PFX + room)) and o.visible_camera:
                o.visible_camera = False; REP['changed'].append(f'{o.name}: hidden from camera')


# ------------------------------------------------------------------------------------------------ entry points
def apply(log=print):
    global REP, LOG
    LOG = log; _imports(); VB.LOG = log
    REP = {'removed': [], 'moved': [], 'created': [], 'changed': [], 'skipped': []}
    sc = bpy.context.scene
    if sc.get(FLAG):
        log('v8_baths: already applied to this file, nothing to do'); return REP
    for fn in (bathroom1, bathroom2, bathroom3, powder, master, finishing):
        try: fn()
        except Exception as e:
            import traceback; traceback.print_exc(); _skip(f'{fn.__name__}: {e!r}')
    sc[FLAG] = True
    bpy.context.view_layer.update()
    log(f"v8_baths: {len(REP['created'])} created, {len(REP['removed'])} removed, {len(REP['moved'])} moved, {len(REP['skipped'])} skipped")
    return REP


def main(argv):
    if len(argv) < 2: print(__doc__); sys.exit(2)
    src, dst = argv[0], argv[1]
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(src))
    rep = apply()
    try: bpy.ops.file.pack_all()
    except Exception as e: print('pack_all:', e)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(dst), compress=True)
    out = argv[2] if len(argv) > 2 else os.path.splitext(os.path.abspath(dst))[0] + '.v8_baths.json'
    with open(out, 'w') as f: json.dump(rep, f, indent=1)
    print('saved', dst, 'report', out)


if __name__ == '__main__':
    main(sys.argv[1:])
