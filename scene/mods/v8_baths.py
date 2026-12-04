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
TAU = 2 * math.pi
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
    """hand-made zellige, 10 x 10 cm, sand / ivory glaze: per-tile tone (pooled darker rims), per-tile gloss (roughness 0.05-0.25),
    per-tile tilt and a pillowed, uneven surface (world projected)"""
    name = PFX + 'zellige sand v2'
    m = bpy.data.materials.get(name)
    if m: return m
    from decor import _N, _math, _mixc, _ramp, _noise, _bump
    col = C.col
    m, nt, p = VB._new(name); L = nt.links.new
    u, v, (x, y, z) = VB._plan_uv(nt); rnd, jm, edge = VB._tile_grid(nt, u, v, 0.10, 0.10, 0.003)
    r_, g_, b_ = VB._sepv(nt, rnd)
    base = _ramp(nt, r_, [(0.0, col('#bfa27a')), (0.3, col('#d5bd96')), (0.6, col('#e8d8b9')), (0.85, col('#cdb085')), (1.0, col('#b89668'))])
    vec = VB._vadd(nt, VB._comb(nt, x, y, z), VB._vadd(nt, rnd, (17.0, 17.0, 17.0), 'MULTIPLY'))
    pool = _noise(nt, vec, 14.0, 3.0, 0.6)
    c = _mixc(nt, _math(nt, 'MULTIPLY', _math(nt, 'SMOOTHSTEP', 0.45, 0.75, pool), 0.35), base, col('#a98a62'))
    c = _mixc(nt, _math(nt, 'MULTIPLY', _math(nt, 'SUBTRACT', 1.0, edge), 0.5), c, col('#9c7c55'))    # glaze pooled at the rim
    c = _mixc(nt, jm, c, col('#ddd2bf')); L(c, p.inputs['Base Color'])
    gl = _math(nt, 'MULTIPLY_ADD', g_, 0.20, 0.05)                                                    # per-tile gloss 0.05..0.25
    L(_math(nt, 'ADD', _math(nt, 'MULTIPLY', jm, 0.6), _math(nt, 'MULTIPLY_ADD', pool, 0.05, gl), clamp=True), p.inputs['Roughness'])
    p.inputs['Coat Weight'].default_value = 0.5; p.inputs['Coat Roughness'].default_value = 0.05
    fu = _math(nt, 'FRACT', _math(nt, 'DIVIDE', u, 0.10)); fv = _math(nt, 'FRACT', _math(nt, 'DIVIDE', v, 0.10))
    tilt = _math(nt, 'ADD', _math(nt, 'MULTIPLY', _math(nt, 'SUBTRACT', fu, 0.5), _math(nt, 'MULTIPLY_ADD', g_, 1.2, -0.6)),
                 _math(nt, 'MULTIPLY', _math(nt, 'SUBTRACT', fv, 0.5), _math(nt, 'MULTIPLY_ADD', b_, 1.2, -0.6)))
    pillow = _math(nt, 'SMOOTHSTEP', 0.0, 1.0, edge)
    wav = _noise(nt, vec, 9.0, 2.0, 0.5)
    h = _math(nt, 'ADD', _math(nt, 'ADD', _math(nt, 'MULTIPLY', pillow, 0.8), _math(nt, 'MULTIPLY', wav, 0.45)), _math(nt, 'MULTIPLY', tilt, 0.5))
    L(_bump(nt, h, 0.55, 0.003), p.inputs['Normal'])
    return m

def _brick_uv_mat():
    """r1 review: hand-made brick slips (procedural, mesh UVs = metres along the wall / z): 215 x 65 mm running bond, flat faces with soft
    2-3 mm arrises, per-brick red -> sepia colour and firing variation, 10 mm recessed lime mortar"""
    name = PFX + 'brick handmade v2'
    m = bpy.data.materials.get(name)
    if m: return m
    from decor import _N, _math, _mixc, _ramp, _noise, _bump
    col = C.col; m, nt, p = VB._new(name); L = nt.links.new
    u, v, _ = VB._sepv(nt, _N(nt, 'TexCoord').outputs['UV'])
    rnd, jm, edge = VB._tile_grid(nt, u, v, 0.225, 0.075, 0.010, running=True)
    r1, r2, r3 = VB._sepv(nt, rnd)
    vec = VB._vadd(nt, VB._comb(nt, u, v, 0.0), VB._vadd(nt, rnd, (9.0, 9.0, 9.0), 'MULTIPLY'))
    c = _ramp(nt, r1, [(0.0, col('#8e4330')), (0.25, col('#a8543a')), (0.5, col('#b9643f')), (0.72, col('#9a5a3e')), (0.88, col('#7d4a36')), (1.0, col('#c27a52'))])
    burn = _noise(nt, vec, 18.0, 3.0, 0.6)
    c = _mixc(nt, _math(nt, 'MULTIPLY', _math(nt, 'SMOOTHSTEP', 0.5, 0.8, burn), 0.55), c, col('#5d3427'))
    c = _mixc(nt, _math(nt, 'MULTIPLY', _math(nt, 'SMOOTHSTEP', 0.6, 0.0, edge), 0.35), c, col('#6b3a2a'))
    spk = _N(nt, 'TexVoronoi', Scale=420.0); L(vec, spk.inputs['Vector'])
    c = _mixc(nt, _math(nt, 'MULTIPLY', _math(nt, 'LESS_THAN', spk.outputs['Distance'], 0.1), 0.35), c, col('#d9b48c'))
    lime = _mixc(nt, _math(nt, 'MULTIPLY', _noise(nt, vec, 60.0, 2.0), 0.7), col('#a99d86'), col('#8c816c'))
    c = _mixc(nt, jm, c, lime); L(c, p.inputs['Base Color'])
    L(_math(nt, 'ADD', _math(nt, 'MULTIPLY_ADD', burn, 0.1, 0.78), _math(nt, 'MULTIPLY', jm, 0.1), clamp=True), p.inputs['Roughness'])
    face = _math(nt, 'MULTIPLY', _noise(nt, vec, 28.0, 4.0, 0.6), 0.55)
    h = _math(nt, 'ADD', _math(nt, 'MULTIPLY', _math(nt, 'SMOOTHSTEP', 0.0, 0.6, edge), 1.0), face)
    L(_bump(nt, h, 0.8, 0.005), p.inputs['Normal'])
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
    o = _o('Bathroom 1 – drain root')
    if o: _move_world(o, (-t, 0, 0), note='#15 clear of the new zellige face')
    old_ss = _o('Bathroom 1 – rain shower')
    if old_ss: _remove(old_ss)
    ss = VB.make_shower_set(PFX + 'Bathroom 1 – rain shower', antique_brass(), head_h=2.15, reach=0.40, head_r=0.125, square=False)
    VB._put(ss, rect, 'E', (y0 + y1) / 2, off=t); _adopt(ss, room)
    REP['changed'].append('Bathroom 1 rain shower: square black set -> round 250 mm antique-brass set on the zellige face')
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
    if ss: _move_world(ss, (4.95 - ss.matrix_world.translation.x, 0, 0), note='#5 off the louvred vent, centred in the screened bay')
    else: _skip('Bathroom 3 – rain shower')
    # r1 review: the screen top rail ran into the louvre -> screen 0.86 -> 0.80 m (ends x 5.39), louvre moved east to x 5.50..6.01
    va, vb = _move_vent_x('Vent Bath 3 – Deck & Terrace Garden', (5.1316, 5.6416), 5.50, (-0.70, -0.48))
    scr = _o('Bathroom 3 – shower screen')
    if scr:
        M = scr.matrix_world.copy(); _remove(scr)
        g = VB.make_glass_screen(PFX + 'Bathroom 3 – shower screen', 0.80, 2.0, antique_brass()); g.matrix_world = M; _adopt(g, room)
    _rebuild_brick(room, 'S', x0, x1, [(va, vb, 1.85, 2.30)])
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
    # #8 + r1 review: one axis for vanity, vessel, tap and a larger (0.64 m) mirror at x -6.85; sconces symmetric 0.49 m off the axis at
    # the mirror's centre height -> right globe 85 mm clear of the glass; WC (x -7.47) keeps 55 mm to the vanity
    ax = -6.85
    for nm in ('Bathroom 2 – floating vanity', 'Bathroom 2 – oval vessel', 'Bathroom 2 – brass mixer', 'Bathroom 2 – jute mat'):
        o = _o(nm)
        if o: _move_world(o, (ax - o.matrix_world.translation.x, 0, 0), note='#8 vanity wall on one axis x -6.85')
        else: _skip(nm)
    mi = _o('Bathroom 2 – round timber mirror')
    if mi: _remove(mi)
    teak = bpy.data.materials.get('Baths teak') or VB.m_wood('teak')
    nm_ = VB.make_round_timber_mirror(PFX + 'Bathroom 2 – round timber mirror', 0.32, teak); VB._put(nm_, rect, 'N', ax, z=1.74); _adopt(nm_, room)
    for nm, x in (('Bathroom 2 – sconce 0', ax - 0.49), ('Bathroom 2 – sconce 1', ax + 0.49)):
        o = _o(nm)
        if o: _move_world(o, (x - o.matrix_world.translation.x, 0, 1.61 - o.matrix_world.translation.z), note='#8 symmetric beside the larger mirror')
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
    wall_m = m_verde(PFX + 'verde marble bookmatched v3', 0.6, 1.2, 0.0015, 0.18)
    floor_m = m_verde(PFX + 'verde marble honed v3', 0.6, 0.6, 0.0018, 0.36)
    slab_m = m_verde(PFX + 'verde slab v3', 0.0, 0.0, 0.0, 0.2)
    swaps = {'Baths verde marble': wall_m, 'Baths verde marble honed': floor_m, 'Baths verde slab': slab_m}
    w = _o('Walls'); n = 0
    if w and wall_m:
        for i, mm in enumerate(w.data.materials):
            if mm and mm.name == 'Baths verde marble': w.data.materials[i] = wall_m; n += 1
    for o in bpy.data.objects:
        if o.type != 'MESH' or not (o.name.startswith(room) or o.name == 'Floor ' + room): continue
        for i, mm in enumerate(o.data.materials):
            if mm and mm.name in swaps and swaps[mm.name]: o.data.materials[i] = swaps[mm.name]; n += 1
    REP['changed'].append(f'#26 verde marble: lighter book-matched slabs (#3f6b55 base, thin cream veins): {n} slots')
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
    _adopt(_root(PFX + f'{room} – cove and wall lighting', parts), room)
    mosaic_panel(room, rect, slab)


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


# ================================================================================================ round 2 (review baths_r1)
def antique_brass():
    """the flat's shared 'Antique brass' (same recipe as v7_main_kitchen.antique_brass): yellow-olive, patina noise, roughness 0.3-0.7"""
    m = bpy.data.materials.get('Antique brass')
    if m: return m
    from decor import _N, _ramp, _noise
    m, nt, p = VB._new('Antique brass'); ob = _N(nt, 'TexCoord').outputs['Object']; p.inputs['Metallic'].default_value = 1.0
    nt.links.new(_ramp(nt, _noise(nt, ob, 60.0, 4.0, 0.6), [(0.35, (0.30, 0.20, 0.09)), (0.65, (0.58, 0.41, 0.19))]), p.inputs['Base Color'])
    mr = _N(nt, 'MapRange'); mr.inputs[1].default_value = 0.3; mr.inputs[2].default_value = 0.7; mr.inputs[3].default_value = 0.28; mr.inputs[4].default_value = 0.45
    nt.links.new(_noise(nt, ob, 25.0, 3.0), mr.inputs[0]); nt.links.new(mr.outputs[0], p.inputs['Roughness'])
    return m

def m_verde(name, tw, th, joint, rough):
    """lighter verde (base ~#3f6b55) with crisp thin cream veins; tw > 0: slabs tw x th, book-matched (every other slab mirrored) with joints"""
    m = bpy.data.materials.get(name)
    if m: return m
    from decor import _N, _math, _mixc, _ramp, _noise, _bump
    col = C.col; m, nt, p = VB._new(name); L = nt.links.new
    u, v, (x, y, z) = VB._plan_uv(nt)
    if tw:
        uu = _math(nt, 'DIVIDE', u, tw); cidx = _math(nt, 'FLOOR', uu); fu = _math(nt, 'SUBTRACT', uu, cidx)
        odd = _math(nt, 'MODULO', _math(nt, 'ABSOLUTE', cidx), 2.0); fu2 = VB._fmix(nt, odd, fu, _math(nt, 'SUBTRACT', 1.0, fu))
        pair = _math(nt, 'FLOOR', _math(nt, 'DIVIDE', cidx, 2.0))
        vv = _math(nt, 'DIVIDE', v, th); row = _math(nt, 'FLOOR', vv)
        su = _math(nt, 'MULTIPLY', _math(nt, 'ADD', _math(nt, 'MULTIPLY', pair, 2.0), fu2), tw)
        vec = VB._comb(nt, su, _math(nt, 'ADD', v, _math(nt, 'MULTIPLY', row, 3.7)), _math(nt, 'MULTIPLY', pair, 5.3))
        dd = _math(nt, 'MINIMUM', _math(nt, 'MULTIPLY', _math(nt, 'MINIMUM', fu, _math(nt, 'SUBTRACT', 1.0, fu)), tw),
                   _math(nt, 'MULTIPLY', _math(nt, 'MINIMUM', _math(nt, 'SUBTRACT', vv, row), _math(nt, 'SUBTRACT', 1.0, _math(nt, 'SUBTRACT', vv, row))), th))
        jm = _math(nt, 'SMOOTHSTEP', joint * 0.5 + 0.0004, joint * 0.5 - 0.0002, dd); edge = _math(nt, 'SMOOTHSTEP', joint * 0.5, joint * 0.5 + 0.002, dd)
    else:
        vec = VB._wpos(nt); jm = None; edge = None
    c, vm = VB._veined(nt, vec, col('#2c5040'), col('#3f6b55'), col('#bdb899'), scale=0.75, width=0.014, amount=0.38, fine=0.45, c_fine=col('#628a72'), distort=2.0)
    cl = _noise(nt, VB._vadd(nt, vec, (4.0, 9.0, 2.0)), 1.1, 5.0, 0.62, 2.5)
    c = _mixc(nt, _math(nt, 'MULTIPLY', _math(nt, 'SMOOTHSTEP', 0.45, 0.8, cl), 0.5), c, col('#22443a'))
    mot = _noise(nt, vec, 7.0, 5.0, 0.6, 1.0)
    c = _mixc(nt, _math(nt, 'MULTIPLY', _math(nt, 'SMOOTHSTEP', 0.5, 0.75, mot), 0.25), c, col('#557f66'))
    if jm is not None: c = _mixc(nt, jm, c, col('#cfc6ad'))
    L(c, p.inputs['Base Color'])
    rr = _math(nt, 'MULTIPLY_ADD', _noise(nt, vec, 3.0, 2.0), 0.08, rough - 0.04)
    if jm is not None: rr = _math(nt, 'ADD', rr, _math(nt, 'MULTIPLY', jm, 0.5), clamp=True)
    L(rr, p.inputs['Roughness']); p.inputs['Coat Weight'].default_value = 0.25 if rough < 0.3 else 0.0; p.inputs['Coat Roughness'].default_value = 0.08
    if edge is not None: L(_bump(nt, edge, 0.5, 0.0012), p.inputs['Normal'])
    return m

def m_glass_col(name, hexc, rough=0.04):
    m = bpy.data.materials.get(name)
    if m: return m
    return VB.m_clear_glass(name, hexc, rough, 1.5)

def m_print(name, base, ink, kind='bagru', ink2=None, scale=0.05):
    """cotton towel / mat with a printed pattern (object space): 'bagru' = hand-block buti flowers + dot grid, 'ikat' = feathered diamonds,
    'stripe' = woven border stripes. Terry bump, sheen."""
    m = bpy.data.materials.get(name)
    if m: return m
    from decor import _N, _math, _mixc, _noise, _bump
    col = C.col; m, nt, p = VB._new(name); L = nt.links.new; ob = _N(nt, 'TexCoord').outputs['Object']; x, y, z = VB._sepv(nt, ob)
    a = _math(nt, 'ADD', x, y); b = z
    if kind == 'flat': a, b = x, y
    jit = _math(nt, 'MULTIPLY', _noise(nt, ob, 40.0, 2.0), 0.08)       # hand-printed wobble
    au = _math(nt, 'DIVIDE', _math(nt, 'ADD', a, _math(nt, 'MULTIPLY', jit, scale)), scale); bv = _math(nt, 'DIVIDE', b, scale)
    if kind == 'ikat':
        fz = _math(nt, 'ABSOLUTE', _math(nt, 'SUBTRACT', _math(nt, 'FRACT', _math(nt, 'MULTIPLY', au, 0.5)), 0.5))
        dia = _math(nt, 'ABSOLUTE', _math(nt, 'SUBTRACT', _math(nt, 'FRACT', _math(nt, 'ADD', bv, fz)), 0.5))
        feather = _math(nt, 'MULTIPLY', _noise(nt, VB._comb(nt, _math(nt, 'MULTIPLY', a, 3.0), _math(nt, 'MULTIPLY', b, 60.0), 0.0), 8.0, 2.0), 0.18)
        mk = _math(nt, 'SMOOTHSTEP', 0.20, 0.12, _math(nt, 'ADD', dia, feather))
        mk2 = _math(nt, 'SMOOTHSTEP', 0.06, 0.02, _math(nt, 'ADD', _math(nt, 'ABSOLUTE', _math(nt, 'SUBTRACT', dia, 0.33)), _math(nt, 'MULTIPLY', feather, 0.5)))
    elif kind == 'stripe':
        sb = _math(nt, 'FRACT', _math(nt, 'MULTIPLY', bv, 0.25))
        mk = _math(nt, 'MULTIPLY', _math(nt, 'GREATER_THAN', sb, 0.55), _math(nt, 'LESS_THAN', sb, 0.80))
        mk2 = _math(nt, 'MULTIPLY', _math(nt, 'GREATER_THAN', sb, 0.86), _math(nt, 'LESS_THAN', sb, 0.92))
    else:   # bagru: 6-petal buti on a half-drop grid + small dots between
        row = _math(nt, 'FLOOR', bv); au2 = _math(nt, 'ADD', au, _math(nt, 'MULTIPLY', _math(nt, 'MODULO', _math(nt, 'ABSOLUTE', row), 2.0), 0.5))
        fx = _math(nt, 'SUBTRACT', _math(nt, 'FRACT', au2), 0.5); fy = _math(nt, 'SUBTRACT', _math(nt, 'FRACT', bv), 0.5)
        r = _math(nt, 'SQRT', _math(nt, 'ADD', _math(nt, 'MULTIPLY', fx, fx), _math(nt, 'MULTIPLY', fy, fy))); th = _math(nt, 'ARCTAN2', fy, fx)
        petal = _math(nt, 'MULTIPLY', _math(nt, 'MULTIPLY_ADD', _math(nt, 'COSINE', _math(nt, 'MULTIPLY', th, 6.0)), 0.35, 0.65), 0.30)
        mk = _math(nt, 'SMOOTHSTEP', 0.015, -0.01, _math(nt, 'SUBTRACT', r, petal))
        mk2 = _math(nt, 'SMOOTHSTEP', 0.06, 0.04, r)
        dx = _math(nt, 'SUBTRACT', _math(nt, 'FRACT', _math(nt, 'ADD', au2, 0.5)), 0.5); dy = _math(nt, 'SUBTRACT', _math(nt, 'FRACT', _math(nt, 'ADD', bv, 0.5)), 0.5)
        dot = _math(nt, 'SMOOTHSTEP', 0.07, 0.05, _math(nt, 'SQRT', _math(nt, 'ADD', _math(nt, 'MULTIPLY', dx, dx), _math(nt, 'MULTIPLY', dy, dy))))
        mk = _math(nt, 'MAXIMUM', mk, dot)
    blot = _math(nt, 'MULTIPLY_ADD', _noise(nt, ob, 90.0, 3.0), 0.5, 0.65)          # uneven dye take-up
    c = _mixc(nt, _math(nt, 'MULTIPLY', mk, blot, clamp=True), col(base), col(ink))
    c = _mixc(nt, mk2, c, col(ink2 or ink))
    k = TAU / 0.006
    w = _math(nt, 'MULTIPLY', _math(nt, 'ABSOLUTE', _math(nt, 'SINE', _math(nt, 'MULTIPLY', a, k))), _math(nt, 'ABSOLUTE', _math(nt, 'SINE', _math(nt, 'MULTIPLY', b, k))))
    c = _mixc(nt, _math(nt, 'MULTIPLY', w, 0.18), c, (0.0, 0.0, 0.0), 'MULTIPLY') if False else _mixc(nt, _math(nt, 'MULTIPLY', w, 0.12), c, col('#2b241c'))
    L(c, p.inputs['Base Color']); p.inputs['Roughness'].default_value = 0.93; p.inputs['Sheen Weight'].default_value = 0.6; p.inputs['Sheen Roughness'].default_value = 0.45
    L(_bump(nt, w, -0.6, 0.0012, _bump(nt, _noise(nt, ob, 900.0, 2.0), 0.3, 0.0003)), p.inputs['Normal'])
    return m

PAL = {   # per-room clash: two hero colours, each used at least twice in the room (STYLE.md COLOUR)
    'Bathroom 1': ('#d81b72', '#4f9a3a'),        # rani pink + leaf green
    'Bathroom 2': ('#14608f', '#f09a1a'),        # peacock blue + saffron
    'Bathroom 3': ('#d6a31c', '#0f6f74'),        # mustard + teal
    'Powder Room': ('#2f3f8f', '#d6a31c'),       # indigo + mustard
    'Master Bathroom': ('#b5472a', '#c2185b'),   # rust + fuchsia
}

def _move_vent_x(louvre_root, ab, new_a, yspan):
    """slide a vent opening in 'Walls' along x (verts at its two jamb x's inside yspan) + its louvres; returns the new (a, b)"""
    a, b = ab; dx = new_a - a; w = _o('Walls')
    if not w: _skip('Walls'); return ab
    if w.data.users > 1: w.data = w.data.copy()
    Mw = w.matrix_world; Mi = Mw.inverted(); k = 0
    for v in w.data.vertices:
        p = Mw @ v.co
        if yspan[0] <= p.y <= yspan[1] and (abs(p.x - a) < 1e-3 or abs(p.x - b) < 1e-3): p.x += dx; v.co = Mi @ p; k += 1
    w.data.update(); REP['changed'].append(f'Walls: vent x {a}..{b} moved to {a + dx:.4f}..{b + dx:.4f} ({k} verts) - clear of the shower screen line')
    lr = _o(louvre_root)
    if lr: _move_world(lr, (dx, 0, 0), note='r1: louvre clear of the screen rail')
    else: _skip(louvre_root)
    return (a + dx, b + dx)

# ------------------------------------------------------------------------------------------------ master mosaic (hand-cut smalti)
def _lotus_motif(w_m, h_m, ppm=500):
    """smooth vector lotus-pond motif as an RGB mask image: R = gold smalti, G = cream smalti, B = verde smalti; packed into the blend"""
    from PIL import Image, ImageDraw
    W, Hh = int(w_m * ppm), int(h_m * ppm); im = Image.new('RGB', (W, Hh), (0, 0, 0)); d = ImageDraw.Draw(im)
    def P(xm, zm): return (xm * ppm, (h_m - zm) * ppm)
    def petal(cx, cz, L, wdt, ang, fill):
        pts = []
        for i in range(41):
            t = i / 40; s = math.sin(math.pi * t) ** 0.85 * wdt
            for sg in ((1,) if i < 41 else ()): pass
            pts.append((t * L, s))
        pts = pts + [(t, -s) for (t, s) in reversed(pts)]
        ca, sa = math.cos(ang), math.sin(ang)
        d.polygon([P(cx + px * ca - py * sa, cz + px * sa + py * ca) for px, py in pts], fill=fill)
    def lotus(cx, cz, s):
        for ang, L in ((90, 1.0), (62, 0.92), (118, 0.92), (35, 0.78), (145, 0.78), (12, 0.6), (168, 0.6)):
            petal(cx, cz, 0.30 * s * L, 0.075 * s * L, math.radians(ang), (255, 0, 0))
        for ang, L in ((90, 0.62), (70, 0.55), (110, 0.55)):
            petal(cx, cz + 0.02 * s, 0.30 * s * L, 0.04 * s * L, math.radians(ang), (0, 255, 0))
        d.ellipse([P(cx - 0.06 * s, cz + 0.02 * s), P(cx + 0.06 * s, cz - 0.03 * s)], fill=(0, 255, 0))
    def leaf(cx, cz, r, notch=20):
        d.pieslice([P(cx - r, cz + r * 0.42), P(cx + r, cz - r * 0.42)], start=-90 + notch / 2, end=270 - notch / 2, fill=(0, 0, 255))
        for k in range(9):
            a = math.radians(-90 + notch / 2 + k * (360 - notch) / 8)
            d.line([P(cx, cz), P(cx + r * 0.95 * math.cos(a), cz - r * 0.40 * math.sin(a))], fill=(255, 0, 0), width=max(2, int(0.008 * ppm)))
    def stem(x0, z0, x1, z1, bend):
        pts = []
        for i in range(31):
            t = i / 30; xx = x0 + (x1 - x0) * t + bend * math.sin(math.pi * t); zz = z0 + (z1 - z0) * t; pts.append(P(xx, zz))
        d.line(pts, fill=(0, 0, 255), width=max(3, int(0.02 * ppm)))
    def bud(cx, cz, s):
        petal(cx, cz, 0.16 * s, 0.05 * s, math.radians(90), (255, 0, 0)); petal(cx, cz, 0.12 * s, 0.03 * s, math.radians(90), (0, 255, 0))
    cx = w_m / 2
    # water lines (gold) along the bottom
    for i, zz in enumerate((0.10, 0.18, 0.26)):
        pts = [P(xx / 100.0, zz + 0.012 * math.sin(xx / 100.0 * 9 + i)) for xx in range(0, int(w_m * 100) + 1)]
        d.line(pts, fill=(255, 0, 0), width=max(3, int(0.01 * ppm)))
    for (lx, lz, r) in ((cx - 0.72, 0.36, 0.34), (cx + 0.78, 0.40, 0.32), (cx - 0.20, 0.26, 0.24), (cx + 0.26, 0.24, 0.22), (cx - 1.22, 0.28, 0.2), (cx + 1.22, 0.30, 0.2)):
        if 0 < lx < w_m: leaf(lx, lz, r)
    for (sx, top, bend, s) in ((cx, 1.22, 0.05, 1.9), (cx - 0.92, 0.98, -0.06, 1.45), (cx + 0.95, 1.02, 0.06, 1.45)):
        stem(sx, 0.12, sx, top - 0.12 * s, bend); lotus(sx, top - 0.12 * s, s)
    for (bx, bt, bend) in ((cx - 0.48, 0.80, -0.04), (cx + 0.52, 0.84, 0.04), (cx - 1.30, 0.66, 0.03), (cx + 1.28, 0.70, -0.03)):
        if 0.05 < bx < w_m - 0.05: stem(bx, 0.12, bx, bt, bend); bud(bx, bt, 1.5)
    # two birds (gold) in flight, simple arcs
    for (bx, bz, s) in ((cx - 0.55, 1.42, 1.4), (cx + 0.38, 1.52, 1.1)):
        for sg in (-1, 1):
            d.arc([P(bx + sg * 0.09 * s - 0.09 * s, bz + 0.05 * s), P(bx + sg * 0.09 * s + 0.09 * s, bz - 0.05 * s)], start=200, end=340, fill=(255, 0, 0), width=max(3, int(0.012 * ppm)))
    os.makedirs(VB.TEXDIR, exist_ok=True); path = os.path.join(VB.TEXDIR, f'v8_lotus2_{int(w_m * 100)}x{int(h_m * 100)}.png'); im.save(path)
    img = bpy.data.images.load(path, check_existing=True); img.colorspace_settings.name = 'Non-Color'
    try: img.pack()
    except Exception: pass
    return img

def m_smalti(name, img, x0, z0, w_m, h_m, s=0.012, joint=0.0016):
    """hand-cut smalti: one tile per 12 mm cell, each slightly rotated (+-3 deg) and sized, own colour / roughness; the motif is sampled
    once per tile at its centre (closest), gold tiles metallic. World projected on a north-facing wall (u = x - x0, v = z - z0)."""
    m = bpy.data.materials.get(name)
    if m: return m
    from decor import _N, _math, _mixc, _ramp, _noise, _bump
    col = C.col; m, nt, p = VB._new(name); L = nt.links.new; x, y, z = VB._sepv(nt, VB._wpos(nt))
    u = _math(nt, 'SUBTRACT', x, x0); v = _math(nt, 'SUBTRACT', z, z0)
    ci = _math(nt, 'FLOOR', _math(nt, 'DIVIDE', u, s)); ri = _math(nt, 'FLOOR', _math(nt, 'DIVIDE', v, s))
    cu = _math(nt, 'MULTIPLY', _math(nt, 'ADD', ci, 0.5), s); cv = _math(nt, 'MULTIPLY', _math(nt, 'ADD', ri, 0.5), s)
    wn = _N(nt, 'TexWhiteNoise', _noise_dimensions='3D'); L(VB._comb(nt, ci, ri, 0.37), wn.inputs['Vector']); r1, r2, r3 = VB._sepv(nt, wn.outputs['Color'])
    wn2 = _N(nt, 'TexWhiteNoise', _noise_dimensions='3D'); L(VB._comb(nt, ri, ci, 1.91), wn2.inputs['Vector']); q1, q2, q3 = VB._sepv(nt, wn2.outputs['Color'])
    ang = _math(nt, 'MULTIPLY', _math(nt, 'SUBTRACT', r1, 0.5), 0.105)
    lx = _math(nt, 'SUBTRACT', u, cu); ly = _math(nt, 'SUBTRACT', v, cv)
    ca = _math(nt, 'COSINE', ang); sa = _math(nt, 'SINE', ang)
    rx = _math(nt, 'SUBTRACT', _math(nt, 'MULTIPLY', lx, ca), _math(nt, 'MULTIPLY', ly, sa)); ry = _math(nt, 'ADD', _math(nt, 'MULTIPLY', lx, sa), _math(nt, 'MULTIPLY', ly, ca))
    half = _math(nt, 'MULTIPLY', _math(nt, 'MULTIPLY_ADD', r2, 0.10, 0.95), (s - joint) * 0.5)
    dd = _math(nt, 'MAXIMUM', _math(nt, 'ABSOLUTE', rx), _math(nt, 'ABSOLUTE', ry))
    jm = _math(nt, 'SMOOTHSTEP', -0.0002, 0.0003, _math(nt, 'SUBTRACT', dd, half))
    edge = _math(nt, 'SMOOTHSTEP', 0.0, 0.0018, _math(nt, 'SUBTRACT', half, dd))
    t = _N(nt, 'TexImage'); t.image = img; t.interpolation = 'Closest'; t.extension = 'EXTEND'
    L(VB._comb(nt, _math(nt, 'DIVIDE', cu, w_m), _math(nt, 'DIVIDE', cv, h_m), 0.0), t.inputs['Vector'])
    gR, gG, gB = VB._sepv(nt, t.outputs['Color'])
    gold = _math(nt, 'GREATER_THAN', gR, 0.5); cream = _math(nt, 'GREATER_THAN', gG, 0.5); green = _math(nt, 'GREATER_THAN', gB, 0.5)
    c_bg = _ramp(nt, q1, [(0.0, col('#2a231a')), (0.5, col('#352c20')), (1.0, col('#423627'))])
    c_bg = _mixc(nt, _math(nt, 'GREATER_THAN', q2, 0.982), c_bg, col('#9c7a36'))             # stray gold flecks in the ground
    c_gd = _ramp(nt, q1, [(0.0, col('#a8823a')), (0.5, col('#c9a24f')), (1.0, col('#e2c272'))])
    c_cr = _ramp(nt, q1, [(0.0, col('#ddd0b2')), (0.5, col('#eadfc6')), (1.0, col('#f4ecd9'))])
    c_gr = _ramp(nt, q1, [(0.0, col('#2f5a46')), (0.5, col('#3f6b55')), (1.0, col('#557f66'))])
    c = _mixc(nt, green, c_bg, c_gr); c = _mixc(nt, cream, c, c_cr); c = _mixc(nt, gold, c, c_gd)
    c = _mixc(nt, jm, c, col('#2a251e')); L(c, p.inputs['Base Color'])
    L(_math(nt, 'MULTIPLY', gold, _math(nt, 'SUBTRACT', 1.0, jm)), p.inputs['Metallic'])
    rough = _math(nt, 'ADD', _math(nt, 'MULTIPLY', q3, 0.18), _math(nt, 'ADD', 0.14, _math(nt, 'MULTIPLY', cream, 0.12)))
    L(_math(nt, 'ADD', rough, _math(nt, 'MULTIPLY', jm, 0.7), clamp=True), p.inputs['Roughness'])
    tilt = _math(nt, 'ADD', _math(nt, 'MULTIPLY', rx, _math(nt, 'MULTIPLY_ADD', q2, 6.0, -3.0)), _math(nt, 'MULTIPLY', ry, _math(nt, 'MULTIPLY_ADD', r3, 6.0, -3.0)))
    L(_bump(nt, _math(nt, 'ADD', _math(nt, 'MULTIPLY', edge, 0.002), _math(nt, 'MULTIPLY', tilt, 0.05)), 1.0, 0.6), p.inputs['Normal'])
    return m

def mosaic_panel(room, rect, slab):
    """r1 review: the pixel-bitmap mosaic + pier + heavy ledge -> ONE continuous hand-cut smalti lotus panel (N wall, z 1.25 -> ceiling),
    10 mm antique-brass edge trim, 20 mm verde sill with a hidden 2700 K grazing LED behind a brass lip"""
    x0, y0, x1, y1 = rect; old = _o('Master Bathroom – mosaic panel')
    if old: _remove(old)
    else: _skip('Master Bathroom – mosaic panel')
    br = antique_brass(); zs, zp = 1.23, 1.25; tr = 0.010; a0, a1 = x0 + tr, x1 - tr; w_m, h_m = a1 - a0, H - zp
    img = _lotus_motif(w_m, h_m); sm = m_smalti(PFX + 'smalti lotus v2', img, a0, zp, w_m, h_m)
    parts = [VB.wall_panel(PFX + f'{room} – smalti panel', rect, 'N', a0, a1, zp, H, sm, t=0.012, bevel=0.0)]
    parts.append(VB.wall_panel(PFX + f'{room} – smalti trim W', rect, 'N', x0, a0, zp, H, br, t=0.016, bevel=0.002))
    parts.append(VB.wall_panel(PFX + f'{room} – smalti trim E', rect, 'N', a1, x1, zp, H, br, t=0.016, bevel=0.002))
    parts.append(C.box(PFX + f'{room} – smalti sill', (x1 - x0, 0.065, zp - zs), ((x0 + x1) / 2, y1 - 0.0325, (zs + zp) / 2), slab, bevel=0.003))
    parts.append(C.box(PFX + f'{room} – smalti sill lip', (x1 - x0 - 0.004, 0.008, 0.016), ((x0 + x1) / 2, y1 - 0.061, zp + 0.008), br, bevel=0.002))
    pa, pb = (a0 + 0.03, y1 - 0.030, zp + 0.003), (a1 - 0.03, y1 - 0.030, zp + 0.003)
    parts.append(VB.make_led_strip(PFX + f'{room} – smalti LED', pa, pb, w=0.010, strength=30.0))
    parts.append(_light(PFX + f'{room} – smalti wash', 'AREA', ((a0 + a1) / 2, y1 - 0.034, zp + 0.012), 14.0 * w_m, aim=((a0 + a1) / 2, y1 + 0.02, 3.0),
                        size=0.03, sx=w_m - 0.08, sy=0.02, spread=50))
    _adopt(_root(PFX + f'{room} – smalti lotus panel', parts), room)
    REP['changed'].append('r1: master mosaic rebuilt as one continuous 12 mm hand-cut smalti lotus panel (pier removed), brass trim, 20 mm sill')

# ------------------------------------------------------------------------------------------------ passes
def _room_of(o):
    for r in RECT:
        if o.name.startswith((r + ' – ', PFX + r + ' – ')): return r
    return None

def metals():
    """STYLE: antique brass everywhere -> every bathroom metal (Bath 1 black, master bronze, the older aged brass, downlight trims)"""
    ab = antique_brass(); swap = {'Baths matte black metal', 'Baths aged bronze', 'Decor brass aged', 'Baths downlight trim'}; n = 0
    for o in bpy.data.objects:
        if o.type != 'MESH' or not _room_of(o): continue
        for i, mm in enumerate(o.data.materials):
            if mm and mm.name in swap: o.data.materials[i] = ab; n += 1
    REP['changed'].append(f'r1: {n} bathroom metal slots (black / bronze / aged brass / trims) -> shared Antique brass')
    g = bpy.data.materials.get('Glass pane baths')
    if g:
        pb = next(nd for nd in g.node_tree.nodes if nd.type == 'BSDF_PRINCIPLED'); pb.inputs['Base Color'].default_value = (0.98, 0.99, 0.985, 1)
        REP['changed'].append('shower glass: low-iron clear (no tint)')

def _towel_stack(name, specs, loc, rot=0.0):
    """folded towels: specs [(material, w, d, h)], bottom to top, slight offsets"""
    import random; rng = random.Random(len(name)); parts = []; z = 0.0
    for i, (m, w, d, h) in enumerate(specs):
        o = C.box(f'{name} {i}', (w, d, h), (rng.uniform(-0.006, 0.006), rng.uniform(-0.006, 0.006), z + h / 2), m, bevel=min(h * 0.48, 0.016), segments=6)
        o.rotation_euler = (0, 0, rng.uniform(-0.05, 0.05)); parts.append(o); z += h
    r = _root(name, parts); r.location = loc; r.rotation_euler = (0, 0, rot); return r

def _jute_border(name, border):
    m = bpy.data.materials.get(name)
    if m: return m
    src = bpy.data.materials.get('Baths jute braid') or VB.m_jute(); m = src.copy(); m.name = name; nt = m.node_tree
    from decor import _N, _math, _mixc
    p = next(nd for nd in nt.nodes if nd.type == 'BSDF_PRINCIPLED'); bc = p.inputs['Base Color']; s0 = bc.links[0].from_socket
    x, y, z = VB._sepv(nt, _N(nt, 'TexCoord').outputs['Object']); r = _math(nt, 'SQRT', _math(nt, 'ADD', _math(nt, 'MULTIPLY', x, x), _math(nt, 'MULTIPLY', y, y)))
    band = _math(nt, 'MULTIPLY', _math(nt, 'SMOOTHSTEP', 0.262, 0.268, r), _math(nt, 'SMOOTHSTEP', 0.318, 0.312, r))
    nt.links.new(_mixc(nt, _math(nt, 'MULTIPLY', band, 0.85), s0, C.col(border)), bc); return m

def textiles():
    """STYLE COLOUR: each bath gets two clashing hero colours, each at least twice, on textiles / glass only (+ one print per bath, no print
    in more than 2 rooms): bagru in Bath 1 + 2, ikat in master + Bath 3 (stripe), powder stripe"""
    made = []
    for room, (h1, h2) in PAL.items():
        key = room.split()[-1]
        towel = _o(f'{room} – brass towel shelf towel')
        kind = {'Bathroom 1': 'bagru', 'Bathroom 2': 'bagru', 'Bathroom 3': 'ikat', 'Master Bathroom': 'ikat', 'Powder Room': 'stripe'}[room]
        mt = m_print(PFX + f'{key} towel print', h1, h2, kind, ink2=h2)
        if towel:
            for i in range(len(towel.data.materials)): towel.data.materials[i] = mt
            made.append(towel.name)
    # Bath 1: rolled washstand towels pink / green / pink
    for i, nm in enumerate(('Bathroom 1 – rolled towel', 'Bathroom 1 – rolled towel.001', 'Bathroom 1 – rolled towel.002')):
        o = _o(nm)
        if o: o.data.materials[0] = m_print(PFX + ('1 towel pink s' if i != 1 else '1 towel green s'), PAL['Bathroom 1'][i == 1], '#f3d7e2' if i != 1 else '#cfe6c3', 'stripe', scale=0.014)
    # Bath 2: saffron + blue folded towels on the vanity's free left end, blue-bordered jute mat
    b2 = PAL['Bathroom 2']
    st = _towel_stack(PFX + 'Bathroom 2 – folded towels', [(m_print(PFX + '2 towel saffron s', b2[1], '#f7d9a6', 'stripe', scale=0.014), 0.145, 0.24, 0.035),
                      (m_print(PFX + '2 towel blue s', b2[0], '#cfe0ea', 'stripe', scale=0.014), 0.14, 0.23, 0.032)], (-7.168, -0.62, 0.84), 0.0)
    _adopt(st, 'Bathroom 2')
    jm = _o('Bathroom 2 – jute mat mat')
    if jm: jm.data.materials[0] = _jute_border(PFX + 'jute mat peacock border', b2[0])
    # Bath 3: mustard hand towel on the vanity's north end, teal-bordered mat
    b3 = PAL['Bathroom 3']
    st = _towel_stack(PFX + 'Bathroom 3 – folded towels', [(m_print(PFX + '3 towel mustard s', b3[0], '#f4dfa0', 'stripe', scale=0.014), 0.14, 0.24, 0.034),
                      (m_print(PFX + '3 towel teal s', b3[1], '#bfe0df', 'stripe', scale=0.014), 0.13, 0.22, 0.03)], (4.76, 2.365, 0.84), math.pi / 2)
    _adopt(st, 'Bathroom 3')
    jm = _o('Bathroom 3 – jute mat mat')
    if jm: jm.data.materials[0] = _jute_border(PFX + 'jute mat teal border', b3[1])
    # Master: rust / fuchsia ikat stack on the vanity's free north end, rust ikat bath mat in front of the vanity
    mb = PAL['Master Bathroom']
    st = _towel_stack(PFX + 'Master Bathroom – folded towels', [(m_print(PFX + 'M towel rust', mb[0], mb[1], 'ikat'), 0.24, 0.17, 0.04),
                      (m_print(PFX + 'M towel fuchsia', mb[1], '#f1c9a8', 'ikat'), 0.23, 0.16, 0.036)], (-7.62, -5.74, 0.86), 0.0)
    _adopt(st, 'Master Bathroom')
    mat_ = C.box(PFX + 'Master Bathroom – bath mat', (0.50, 0.80, 0.009), (-7.06, -6.08, 0.0045), m_print(PFX + 'M mat ikat', mb[0], mb[1], 'ikat', ink2='#e9c79b', scale=0.08), bevel=0.003)
    _adopt(mat_, 'Master Bathroom')
    REP['changed'].append('r1 colour: towels / mats / folded stacks per bath in clashing pairs (pink+green, peacock+saffron, mustard+teal, indigo+mustard, rust+fuchsia)')

# ---- shelf styling per bath (no combination twice)
def _strands(name, top, n, length, m, seed=3, spread=0.06, bias=None):
    """trailing rhipsalis: many fine (2-3 mm) jointed strands that arch briefly over the rim towards `bias` (into the room) and then hang
    almost straight down with a slight sway; lengths vary a lot"""
    import random; rng = random.Random(seed); objs = []
    for i in range(n):
        a = (bias + rng.uniform(-1.0, 1.0)) if bias is not None else rng.uniform(0, TAU); r0 = rng.uniform(0.0, 0.035)
        L = length * rng.uniform(0.25, 1.0); arch = spread * rng.uniform(0.6, 1.0); pts = []
        x, y, z = top[0] + r0 * math.cos(a), top[1] + r0 * math.sin(a), top[2] + rng.uniform(0.0, 0.004)
        ca, sa = math.cos(a), math.sin(a); sway = rng.uniform(-0.015, 0.015)
        for k in range(18):
            t = k / 17
            out = arch * min(1.0, t * 4.0) ** 0.6                     # short arch over the rim, then hangs
            zz = z + 0.006 * math.sin(min(1.0, t * 4.0) * math.pi) - L * max(0.0, t - 0.15) / 0.85
            pts.append((x + ca * out + sway * t * t * -sa, y + sa * out + sway * t * t * ca, zz))
        objs.append(VB._tube(f'{name} {i}', pts, rng.uniform(0.0011, 0.0017), m, seg=5))
    return decor._join(name, objs)

def _fern(name, base, n=11, seed=5, rot=0.0):
    """small fern: fronds of paired pinnae, arching, only towards the room half (local -Y) so nothing reaches into the wall"""
    import random; rng = random.Random(seed); bm = bmesh.new(); leaf_m = C.mat(PFX + 'fern frond', '#4d7a2c', 0.55, Sheen_Weight=0.2)
    for i in range(n):
        az = math.radians(215 + 110 * i / max(1, n - 1)) + rng.uniform(-0.1, 0.1); L = rng.uniform(0.08, 0.115); lift = rng.uniform(0.9, 1.4)
        spine = [Vector((math.cos(az) * L * t, math.sin(az) * L * t, (lift * L * t - 0.9 * L * t * t))) for t in [k / 12 for k in range(13)]]
        side = Vector((-math.sin(az), math.cos(az), 0))
        for k in range(1, 12):
            p = spine[k]; w = 0.035 * (1 - k / 13) + 0.006; dirv = (spine[k + 1] - spine[k]).normalized() if k < 12 else Vector((0, 0, -1))
            for sg in (-1, 1):
                tip = p + side * sg * w + dirv * w * 0.6 + Vector((0, 0, -0.004))
                v1 = bm.verts.new(p - dirv * 0.004); v2 = bm.verts.new(p + dirv * 0.006); v3 = bm.verts.new(tip)
                bm.faces.new((v1, v2, v3))
    o = C.obj_from_bm(name, bm, leaf_m); o.location = base; o.rotation_euler = (0, 0, rot)
    return o

def _pot(name, loc, r=0.055, h=0.10, m=None):
    m = m or bpy.data.materials.get('Kitchen v7 terracotta') or C.add_bump(C.mat(PFX + 'terracotta', '#b9663f', 0.88), 260.0, 0.35, 0.0012)
    o = VB._rev(name, [(0.0, 0.0), (r * 0.72, 0.0), (r * 0.78, 0.01), (r, h * 0.85), (r * 1.08, h * 0.88), (r * 1.08, h), (r * 0.96, h), (r * 0.9, h * 0.9), (0.0, h * 0.9)], m, 40)
    o.location = loc; return o

def _clear_items(shelf, names):
    targets = [q.name for q in shelf.children if any(q.name == f'{shelf.name} {nm}' or q.name.startswith(f'{shelf.name} {nm}.') for nm in names)]
    for tn in targets:
        q = bpy.data.objects.get(tn)
        if not q: continue
        for qq in reversed(_fam(q)): REP['removed'].append(qq.name); bpy.data.objects.remove(qq)

def _world_c(o):
    from common import bounds
    lo, hi = bounds([q for q in _fam(o) if q.type == 'MESH']); return (lo + hi) / 2, lo, hi

def shelves():
    ab = antique_brass()
    def get(room):
        s = _o(f'{room} – brass towel shelf')
        if not s: _skip(f'{room} shelf')
        return s
    def pos(s, nm):
        o = _o(f'{s.name} {nm}'); return _world_c(o) if o else None
    def add(s, room, o):
        _adopt(o, room); bpy.context.view_layer.update(); mw = o.matrix_basis.copy() if o.parent is None else o.matrix_world.copy()
        o.parent = s; o.matrix_parent_inverse = s.matrix_world.inverted() @ mw @ o.matrix_basis.inverted()
    # Bath 1: smoked-glass jar + trailing rhipsalis (upper), rani-pink glass soap bottle, leaf-green face cloths (lower)
    s = get('Bathroom 1')
    if s:
        jc = pos(s, 'jar'); bx = pos(s, 'lattice box')
        jar = _o(f'{s.name} jar')
        if jar: jar.data.materials[0] = m_glass_col(PFX + 'smoked glass', '#6f6458', 0.06)
        _clear_items(s, ('pothos', 'water', 'lattice box'))
        if jc: add(s, 'Bathroom 1', _strands(PFX + 'Bathroom 1 – rhipsalis', (jc[0].x, jc[0].y, jc[2].z - 0.005), 46, 0.40, C.mat(PFX + 'rhipsalis', '#6b9440', 0.55, Sheen_Weight=0.2), seed=7,
                                            spread=0.15, bias=s.matrix_world.to_euler().z - math.pi / 2))
        so = _o(f'{s.name} soap')
        if so: so.data.materials[0] = m_glass_col(PFX + 'rani pink glass', '#d81b72', 0.05)
    # Bath 2: amber apothecary jar with cotton buds (upper), peacock-blue glass bottle (lower), keep the brass lattice box
    s = get('Bathroom 2')
    if s:
        jc = pos(s, 'jar'); _clear_items(s, ('pothos', 'water', 'jar', 'jar collar'))
        if jc:
            c = jc[0]; zb = jc[1].z; parts = [VB._rev(PFX + 'Bathroom 2 – apothecary jar', [(0.0, 0.0), (0.045, 0.0), (0.047, 0.004), (0.047, 0.12), (0.032, 0.135), (0.03, 0.15), (0.0, 0.15)], m_glass_col(PFX + 'amber glass', '#b8661c', 0.04), 48)]
            parts.append(C.cyl(PFX + 'Bathroom 2 – apothecary lid', 0.036, 0.018, (0, 0, 0.159), ab, segments=32, bevel=0.004))
            import random; rng = random.Random(4)
            for i in range(26):
                a = rng.uniform(0, TAU); rr = rng.uniform(0, 0.032); hh = rng.uniform(0.07, 0.09)
                parts.append(C.cyl(PFX + f'Bathroom 2 – cotton bud {i}', 0.0016, hh, (rr * math.cos(a), rr * math.sin(a), 0.006 + hh / 2), C.mat(PFX + 'bud stick', '#f2efe8', 0.6), segments=6))
                parts.append(C.cyl(PFX + f'Bathroom 2 – cotton bud tip {i}', 0.004, 0.012, (rr * math.cos(a), rr * math.sin(a), 0.006 + hh), C.mat(PFX + 'cotton', '#fbf9f4', 0.95), segments=10, bevel=0.003))
            r = _root(PFX + 'Bathroom 2 – apothecary', parts); r.location = (c.x, c.y, zb); add(s, 'Bathroom 2', r)
        so = _o(f'{s.name} soap')
        if so: so.data.materials[0] = m_glass_col(PFX + 'peacock glass', PAL['Bathroom 2'][0], 0.05)
    # Bath 3: terracotta pot with a fern (upper), rolled teal ikat towel on the lower shelf
    s = get('Bathroom 3')
    if s:
        jc = pos(s, 'jar'); bx = pos(s, 'lattice box'); _clear_items(s, ('pothos', 'water', 'jar', 'jar collar', 'lattice box', 'soap', 'pump', 'pump collar'))
        if jc:
            c = jc[0].copy(); zb = jc[1].z; sc_ = _world_c(s)[0]; dlt = Vector((sc_.x - c.x, sc_.y - c.y, 0))
            if dlt.length > 1e-6: c += dlt.normalized() * 0.06
            pot = _pot(PFX + 'Bathroom 3 – fern pot', (c.x, c.y, zb), 0.05, 0.095)
            soil = C.cyl(PFX + 'Bathroom 3 – fern soil', 0.046, 0.004, (c.x, c.y, zb + 0.085), C.mat(PFX + 'soil', '#3a2a1e', 0.95), segments=32)
            fern = _fern(PFX + 'Bathroom 3 – fern', (c.x, c.y, zb + 0.088), rot=s.matrix_world.to_euler().z)
            add(s, 'Bathroom 3', _root(PFX + 'Bathroom 3 – fern in terracotta', [pot, soil, fern]))
        if bx:
            rt = C.cyl(PFX + 'Bathroom 3 – rolled towel', 0.035, 0.26, (0, 0, 0), m_print(PFX + '3 towel teal s', PAL['Bathroom 3'][1], '#bfe0df', 'stripe', scale=0.014), segments=32, axis='X', bevel=0.012)
            r = _root(PFX + 'Bathroom 3 – rolled towel root', [rt]); r.location = (bx[0].x + 0.06 * 0, bx[0].y, bx[1].z + 0.035); r.rotation_euler = (0, 0, s.matrix_world.to_euler().z); add(s, 'Bathroom 3', r)
    # Powder: indigo glass bud jar (upper, pothos removed), travertine soap dish (lower, box removed), mustard glass pump bottle
    s = get('Powder Room')
    if s:
        bx = pos(s, 'lattice box'); _clear_items(s, ('pothos', 'water', 'lattice box'))
        jar = _o(f'{s.name} jar')
        if jar: jar.data.materials[0] = m_glass_col(PFX + 'indigo glass', PAL['Powder Room'][0], 0.05)
        so = _o(f'{s.name} soap')
        if so: so.data.materials[0] = m_glass_col(PFX + 'mustard glass', PAL['Powder Room'][1], 0.05)
        if bx:
            dish = VB._rev(PFX + 'Powder Room – soap dish', [(0.0, 0.0), (0.045, 0.0), (0.06, 0.012), (0.062, 0.018), (0.055, 0.018), (0.04, 0.008), (0.0, 0.008)], VB.m_slab('Baths travertine', 'travertine'), 48)
            dish.scale = (1.0, 0.7, 1.0)
            soap = C.box(PFX + 'Powder Room – soap bar', (0.07, 0.045, 0.022), (0, 0, 0.019), C.mat(PFX + 'soap', '#e9dcc2', 0.6, Subsurface_Weight=0.2), bevel=0.009, segments=4)
            r = _root(PFX + 'Powder Room – soap dish root', [dish, soap]); r.location = (bx[0].x, bx[0].y, bx[1].z); r.rotation_euler = (0, 0, s.matrix_world.to_euler().z); add(s, 'Powder Room', r)
    # Master keeps the pothos (now the only one): leaf size 0.6-1.2x, a few yellowing leaves, irregular strand lengths
    pt = _o('Master Bathroom – brass towel shelf pothos')
    if pt and pt.type == 'MESH':
        import random; rng = random.Random(11); me = pt.data
        li = next((i for i, mm in enumerate(me.materials) if mm and 'leaf' in mm.name.lower()), None)
        if li is not None:
            yl = C.mat(PFX + 'pothos leaf yellowing', '#b5a23a', 0.5, Sheen_Weight=0.1); me.materials.append(yl); yi = len(me.materials) - 1
            bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); seen = set(); k = 0
            for f in bm.faces:
                if f.index in seen or f.material_index != li: continue
                isl = []; stack = [f]
                while stack:
                    q = stack.pop()
                    if q.index in seen or q.material_index != li: continue
                    seen.add(q.index); isl.append(q)
                    for e in q.edges:
                        for g in e.link_faces:
                            if g.index not in seen: stack.append(g)
                vs = {v for q in isl for v in q.verts}; cen = sum((v.co for v in vs), Vector()) / len(vs); sc = rng.uniform(0.6, 1.2)
                for v in vs: v.co = cen + (v.co - cen) * sc
                if rng.random() < 0.12:
                    for q in isl: q.material_index = yi
                k += 1
            bm.to_mesh(me); bm.free(); REP['changed'].append(f'master pothos: {k} leaves rescaled 0.6-1.2x, ~12 % yellowing')
    REP['changed'].append('r1 repetition: shelf styling differs in every bath (rhipsalis / apothecary / fern / soap dish / pothos)')

def details():
    ab = antique_brass()
    # brass end caps on the free glass edges (no dark glass edge reads as a black profile)
    for nm in ('Bathroom 1 – shower screen', 'Bathroom 2 – shower screen', PFX + 'Bathroom 3 – shower screen', 'Master Bathroom – shower screen'):
        s = _o(nm)
        if not s: continue
        g = next((q for q in _fam(s) if q.name.endswith(' glass')), None); ch = next((q for q in _fam(s) if q.name.endswith(' channel')), None)
        if not g or not ch: continue
        cg, lo, hi = _world_c(g); cc, _, _ = _world_c(ch)
        zc_, hz = (0.0125 + hi.z - 0.0165) / 2, (hi.z - 0.0165) - 0.0125
        if hi.x - lo.x > hi.y - lo.y:
            far_lo = abs(cc.x - lo.x) > abs(cc.x - hi.x); fx = lo.x - 0.0051 if far_lo else hi.x + 0.0051; loc = (fx, cg.y, zc_); sz = (0.010, 0.016, hz)
        else:
            far_lo = abs(cc.y - lo.y) > abs(cc.y - hi.y); fy = lo.y - 0.0051 if far_lo else hi.y + 0.0051; loc = (cg.x, fy, zc_); sz = (0.016, 0.010, hz)
        cap = C.box(PFX + nm.replace(PFX, '') + ' edge cap', sz, loc, ab, bevel=0.002); _adopt(cap, _room_of(s) or nm.replace(PFX, '').split(' – ')[0])
    # louvre vents in the baths: frosted glass blades in black steel
    lg = C.mat(PFX + 'louvre frosted glass', '#f4f2ec', 0.4, 0.0, Transmission_Weight=0.9, IOR=1.5)
    ls = C.mat(PFX + 'black steel', '#16161a', 0.45, 0.9)
    for nm in ('Vent West Balcony – Bath 1 louvres', 'Vent West Balcony – Bath 2 louvres', 'Vent Bath 3 – Deck & Terrace Garden louvres', 'Vent Master Bath – outside louvres'):
        o = _o(nm)
        if not o: continue
        for i, mm in enumerate(o.data.materials):
            if mm and 'glass' in mm.name.lower(): o.data.materials[i] = lg
            elif mm: o.data.materials[i] = ls
    # roll holders: a visible round brass backplate
    for r in RECT:
        h = _o(f'{r} – roll holder')
        if not h: continue
        rose = next((q for q in _fam(h) if q.name.endswith(' rose')), None)
        if not rose: continue
        c, lo, hi = _world_c(rose); n_ = Vector((1, 0, 0)) if hi.x - lo.x < hi.y - lo.y else Vector((0, 1, 0))
        k_ = 1.55; S = Matrix.Diagonal((1.0 if n_.x else k_, 1.0 if n_.y else k_, k_, 1.0))
        rose.matrix_world = Matrix.Translation(c) @ S @ Matrix.Translation(-c) @ rose.matrix_world
        REP['changed'].append(f'{rose.name}: backplate enlarged to 68 mm so the arm reads as fixed to the wall')
    # Bath 2 door: teak casing on the bathroom side (jambs + head), flush to the tile
    lin = _o('Door Bath 2 – Bed 2 lining')
    if lin:
        cg, lo, hi = _world_c(lin); y0 = RECT['Bathroom 2'][1]; teak = bpy.data.materials.get('Door teak') or bpy.data.materials.get('Baths teak'); t = 0.018
        parts = [C.box(PFX + 'Bathroom 2 – door casing E', (0.06, t, hi.z), (hi.x + 0.03, y0 + t / 2, hi.z / 2), teak, bevel=0.003),
                 C.box(PFX + 'Bathroom 2 – door casing W', (0.02, t, hi.z), (lo.x - 0.0085 - 0.01, y0 + t / 2, hi.z / 2), teak, bevel=0.003),
                 C.box(PFX + 'Bathroom 2 – door casing head', (hi.x + 0.06 - (lo.x - 0.0285), t, 0.06), (((hi.x + 0.06) + (lo.x - 0.0285)) / 2, y0 + t / 2, hi.z + 0.03), teak, bevel=0.003)]
        _adopt(_root(PFX + 'Bathroom 2 – door casing', parts), 'Bathroom 2')
    # Powder skirting review: olive paint strip -> 80 x 12 honed cream stone (a shade deeper than the floor), 3 mm top arris, all four runs
    VB.m_slab('Baths cream slab', 'cream')
    stone = _lighter('Baths cream slab', PFX + 'powder skirting stone', 0.88, 0.22, 0.38); k = 0
    for o in bpy.data.objects:
        if o.type == 'MESH' and (o.name.startswith('Powder Room – skirting ') or o.name.startswith(PFX + 'Powder Room – skirting ')):
            for i in range(len(o.data.materials)): o.data.materials[i] = stone; k += 1
    REP['changed'].append(f'powder skirting: olive paint -> honed cream stone 80 x 12 ({k} slots), stops at the door lining')
    # Powder: pendants 150 mm west so they hang beside the mirror, not in front of it
    for i in range(2):
        o = _o(f'Powder Room – glass pendant {i}')
        if o: _move_world(o, (-0.15, 0, 0), note='r1: beside the mirror, not in front of it')


# ------------------------------------------------------------------------------------------------ entry points
def apply(log=print):
    global REP, LOG
    LOG = log; _imports(); VB.LOG = log
    REP = {'removed': [], 'moved': [], 'created': [], 'changed': [], 'skipped': []}
    sc = bpy.context.scene
    if sc.get(FLAG):
        log('v8_baths: already applied to this file, nothing to do'); return REP
    for fn in (bathroom1, bathroom2, bathroom3, powder, master, finishing, metals, textiles, shelves, details):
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
