"""Reference-driven restyle of the built scene (user's mood board): exposed red-brick feature walls, gilt gallery wall, black track
lighting, walnut + sage-zellige + marble kitchen with brass globe pendants, black steel glazing, teal / petrol / mustard / ochre /
burnt-orange / olive soft furnishings, warmer light.
   IN=out/v3.blend OUT=out/v4.blend python3 restyle.py"""
import bpy, sys, os, math, json
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, 'mods'), os.path.join(HERE, 'assets', 'tools')]
E = os.environ.get
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, E('IN', 'out/v3.blend')))
import common as C, lamps, assetlib
from pbr import pbr_material
scene = bpy.context.scene; LOG = []
def log(*a): s = ' '.join(str(x) for x in a); print(s, flush=True); LOG.append(s)
origin = bpy.data.objects.get('World origin (texture space)')
def ws(m):
    for n in m.node_tree.nodes:
        if n.type == 'TEX_COORD' and origin: n.object = origin
    return m
def P(m): return next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None) if m and m.node_tree else None
def swap(old, new):
    k = 0
    for me in bpy.data.meshes:
        for i, m in enumerate(me.materials):
            if m is old: me.materials[i] = new; k += 1
    return k
def coll(name):
    c = bpy.data.collections.get(name)
    if not c: c = bpy.data.collections.new(name); scene.collection.children.link(c)
    return c
def link(o, c):
    for u in list(o.users_collection): u.objects.unlink(o)
    c.objects.link(o)
    for ch in o.children: link(ch, c)
def lum(c): return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]

# ---------------------------------------------------------------- 1. palette (mood board: teal, petrol, mustard, ochre, burnt orange, olive)
def recolour(name, hexc, rough=None, sheen=None):
    m = bpy.data.materials.get(name); p = P(m)
    if not p: log('recolour: no material', name); return
    c = C.col(hexc); bc = p.inputs['Base Color']; nt = m.node_tree
    if bc.is_linked:
        src = bc.links[0].from_socket; mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'COLOR'; mx.inputs[0].default_value = 1.0
        nt.links.new(src, mx.inputs[6]); mx.inputs[7].default_value = (*c, 1)
        hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Value'].default_value = max(0.25, min(1.6, lum(c) / 0.42))
        nt.links.new(mx.outputs[2], hs.inputs['Color']); nt.links.new(hs.outputs['Color'], bc)
    else: bc.default_value = (*c, 1)
    if rough is not None and not p.inputs['Roughness'].is_linked: p.inputs['Roughness'].default_value = rough
    if sheen is not None and 'Sheen Weight' in p.inputs: p.inputs['Sheen Weight'].default_value = sheen
TEAL, PETROL, MUSTARD, OCHRE, RUST, OLIVE = '#0f6f74', '#0b4a63', '#d6a31c', '#c98f26', '#c8642a', '#5a6a38'
for name, hexc in [('seat_linen_24406b', OLIVE), ('soft_boucle_8f9c7c', TEAL), ('soft_boucle_c17a58', MUSTARD), ('soft_boucle_cb9a3f', MUSTARD),
                   ('seat_cotton_cb9a3f', MUSTARD), ('seat_print_buti_8f9c7c', OLIVE), ('seat_boucle_c17a58', RUST), ('seat_velvet_1f5257', PETROL),
                   ('seat_leather_c17a58', OLIVE), ('seat_velvet_24406b', TEAL), ('seat_linen_b9c2a3', OCHRE), ('Swing cushion #1f5d63', TEAL),
                   ('Swing cushion #c4562f', RUST), ('Swing cushion #d9a441', MUSTARD)]:
    recolour(name, hexc, sheen=0.6 if 'velvet' in name or 'boucle' in name else None)
log('palette applied')

# ---------------------------------------------------------------- 2. black steel glazing (Crittall look)
for n in ('Aluminium bronze',):
    m = bpy.data.materials.get(n); p = P(m)
    if p: p.inputs['Base Color'].default_value = (*C.col('#1b1a19'), 1); p.inputs['Metallic'].default_value = 0.65; p.inputs['Roughness'].default_value = 0.42; log('steel frames:', n)

# ---------------------------------------------------------------- 3. exposed brick feature walls
brick = ws(pbr_material('Exposed brick', 'red_bricks_04', tile=2.6, normal_strength=1.4, rough_mul=1.0, rough_add=0.08))
wp1 = bpy.data.materials.get('Wallpaper 1') or bpy.data.materials.get('Wallpaper jaal_sage')
if wp1: log('living brick wall: slots swapped', swap(wp1, brick))
plan = json.load(open(os.path.join(HERE, 'out', 'plan.json'))); ROOMS = {r['name']: r['rects'][0] for r in plan['rooms']}
fx0, fy0, fx1, fy1 = ROOMS['Family Lounge']
tvx0, tvx1 = C.plan_xy(735, 0)[0], C.plan_xy(1065, 0)[0]
clad = C.box('Family Lounge – brick TV wall', (tvx1 - tvx0, 0.025, 2.9), ((tvx0 + tvx1) / 2, fy0 + 0.0125, 1.45), brick, bevel=0.004)
link(clad, coll('Family Lounge'))
# sideboard wall in the dining (west) keeps the palm wallpaper; the brick appears in living + family = continuity across the open plan

# ---------------------------------------------------------------- 4. gilt gallery wall above the living-room sofa (east brick wall)
lx0, ly0, lx1, ly1 = ROOMS['Living']; wallx = 4.4666; yc = C.plan_xy(0, 905)[1]
gal = coll('Living')
GALLERY = [('fancy_picture_frame_02', 1.35, 0.0, 1.78), ('fancy_picture_frame_01', 1.15, -0.98, 2.1), ('fancy_picture_frame_01', 1.0, -0.98, 1.42),
           ('ornate_mirror_01', 1.0, 0.86, 1.80), ('hanging_picture_frame_03', 0.0, 1.42, 1.55), ('standing_picture_frame_01', 0.0, 0, 0)]
for aid, s, dy, zc in GALLERY:
    if not s or not os.path.exists(os.path.join(HERE, 'assets', 'lib', aid + '.blend')): continue
    r = assetlib.instance(aid, f'Living – gallery {aid}'); r.scale = (s, s, s); r.rotation_euler = (0, 0, math.radians(-90))
    bpy.context.view_layer.update(); lo, hi = C.bounds(C.family(r))
    r.location += Vector((wallx - 0.004 - hi.x, yc + dy - (lo.y + hi.y) / 2, zc - (lo.z + hi.z) / 2)); link(r, gal)
try:
    import decor
    a = decor.make_art('Living – gallery botanical', width=0.42, height=0.55, style='botanical', frame='brass', seed=3); a.rotation_euler = (0, 0, math.radians(-90))
    bpy.context.view_layer.update(); lo, hi = C.bounds(C.family(a)); a.location += Vector((wallx - 0.004 - hi.x, yc - 1.62 - (lo.y + hi.y) / 2, 2.12 - (lo.z + hi.z) / 2)); link(a, gal)
except Exception as e: log('gallery art', repr(e)[:150])
log('gallery wall placed')

# ---------------------------------------------------------------- 5. black track lighting aimed at the brick walls
black = C.mat('Track black', '#161514', 0.45, 0.6)
def track(name, a, b, targets, room, energy=160.0, cone=24):
    a, b = Vector(a), Vector(b); root = C.new_root(name); d = b - a; L = d.length; parts = []
    rail = C.box(name + ' rail', (L, 0.045, 0.045), (0, 0, 0), black, bevel=0.004); rail.location = (a + b) / 2; rail.rotation_euler = (0, 0, math.atan2(d.y, d.x)); parts.append(rail)
    for i, t in enumerate(targets):
        p = a.lerp(b, (i + 0.5) / len(targets)); t = Vector(t); aim = (t - (p + Vector((0, 0, -0.12)))).normalized()
        stem = C.cyl(f'{name} stem{i}', 0.008, 0.08, p + Vector((0, 0, -0.055)), black, segments=10); parts.append(stem)
        head_c = p + Vector((0, 0, -0.12))
        head = C.cyl(f'{name} head{i}', 0.04, 0.15, (0, 0, 0), black, segments=24, bevel=0.004); head.location = head_c
        head.rotation_euler = aim.to_track_quat('-Z', 'Y').to_euler(); parts.append(head)
        lens = C.cyl(f'{name} lens{i}', 0.031, 0.004, (0, 0, -0.076), C.mat('Track lens', '#fff4e0', 0.2, 0.0, Emission_Color='#ffd8a0', Emission_Strength=8.0), segments=20)
        lens.parent = head; parts.append(lens)
        ld = bpy.data.lights.new(f'{name} spot{i}', 'SPOT'); ld.energy = energy; ld.spot_size = math.radians(cone); ld.spot_blend = 0.15; ld.color = (1.0, 0.84, 0.68); ld.shadow_soft_size = 0.02
        lo_ = bpy.data.objects.new(f'{name} spot{i}', ld); scene.collection.objects.link(lo_); lo_.location = head_c + aim * 0.075; lo_.rotation_euler = aim.to_track_quat('-Z', 'Y').to_euler(); parts.append(lo_)
    C.adopt(root, *[q for q in parts if q.parent is None]); link(root, coll(room)); return root
H = 2.9
track('Living – track', (wallx - 1.15, yc - 1.5, H - 0.02), (wallx - 1.15, yc + 1.5, H - 0.02), [(wallx, yc - 1.25, 1.85), (wallx, yc - 0.6, 1.7), (wallx, yc, 1.8), (wallx, yc + 0.6, 1.75), (wallx, yc + 1.25, 1.65)], 'Living')
fy_w = fy0 + 0.025
track('Family Lounge – track', (tvx0 + 0.2, fy_w + 1.2, H - 0.02), (tvx1 - 0.2, fy_w + 1.2, H - 0.02), [(tvx0 + 0.4, fy_w, 1.5), ((tvx0 + tvx1) / 2 - 0.5, fy_w, 1.2), ((tvx0 + tvx1) / 2 + 0.5, fy_w, 1.2), (tvx1 - 0.4, fy_w, 1.5)], 'Family Lounge', energy=110)
for r in [o for o in bpy.data.objects if o.name.endswith(' track rail')]: log('rail z', r.name, round(r.matrix_world.translation.z, 3))
dx0, dy0, dx1, dy1 = ROOMS['Dining']
log('tracks added')

# ---------------------------------------------------------------- 6. kitchen: walnut cabinetry, sage zellige, marble, brass globe pendants
walnut = ws(pbr_material('Kitchen walnut', 'walnut_veneer', tile=1.2, value=0.8, saturation=1.0))
if P(walnut) and not P(walnut).inputs['Roughness'].is_linked: P(walnut).inputs['Roughness'].default_value = 0.35
for n in ('Kitchen indigo lacquer', 'Kitchen indigo carcass', 'Kitchen light oak'):
    m = bpy.data.materials.get(n)
    if m: log('kitchen', n, '-> walnut', swap(m, walnut))
marble = bpy.data.materials.get('Kitchen quartz')
def calacatta(name='Kitchen calacatta', base='#f3efe8', base2='#e3ddd3'):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; p = P(m)
    tc = N('ShaderNodeTexCoord'); tc.object = origin
    warp = N('ShaderNodeTexNoise'); warp.inputs['Scale'].default_value = 1.2; warp.inputs['Detail'].default_value = 6.0; L(tc.outputs['Object'], warp.inputs['Vector'])
    mixv = N('ShaderNodeMix'); mixv.data_type = 'VECTOR'; mixv.inputs[0].default_value = 0.3; L(tc.outputs['Object'], mixv.inputs[4]); L(warp.outputs['Color'], mixv.inputs[5])
    def veins(scale, dist, detail, fmax):
        w = N('ShaderNodeTexWave'); w.wave_type = 'BANDS'; w.bands_direction = 'DIAGONAL'; w.inputs['Scale'].default_value = scale; w.inputs['Distortion'].default_value = dist
        w.inputs['Detail'].default_value = detail; w.inputs['Detail Roughness'].default_value = 0.55; L(mixv.outputs[1], w.inputs['Vector'])
        v = N('ShaderNodeMapRange'); v.inputs['From Min'].default_value = 0.0; v.inputs['From Max'].default_value = fmax; v.inputs['To Min'].default_value = 1.0; v.inputs['To Max'].default_value = 0.0
        L(w.outputs['Fac'], v.inputs['Value']); return v
    mot = N('ShaderNodeTexNoise'); mot.inputs['Scale'].default_value = 3.0; mot.inputs['Detail'].default_value = 4.0; L(tc.outputs['Object'], mot.inputs['Vector'])
    g = N('ShaderNodeMix'); g.data_type = 'RGBA'; L(mot.outputs['Fac'], g.inputs[0]); g.inputs[6].default_value = (*C.col(base), 1); g.inputs[7].default_value = (*C.col(base2), 1)
    vh = veins(1.4, 3.5, 2.5, 0.25); h = N('ShaderNodeMix'); h.data_type = 'RGBA'; hf = N('ShaderNodeMath'); hf.operation = 'MULTIPLY'; L(vh.outputs[0], hf.inputs[0]); hf.inputs[1].default_value = 0.32; L(hf.outputs[0], h.inputs[0]); L(g.outputs[2], h.inputs[6]); h.inputs[7].default_value = (*C.col('#bdb5aa'), 1); g = h
    v2 = veins(5.0, 5.0, 2.5, 0.02); f = N('ShaderNodeMix'); f.data_type = 'RGBA'; L(v2.outputs[0], f.inputs[0]); L(g.outputs[2], f.inputs[6]); f.inputs[7].default_value = (*C.col('#cfc6b8'), 1)
    v1 = veins(1.4, 3.5, 2.5, 0.04); ramp = N('ShaderNodeMix'); ramp.data_type = 'RGBA'; vf = N('ShaderNodeMath'); vf.operation = 'MULTIPLY'; L(v1.outputs[0], vf.inputs[0]); vf.inputs[1].default_value = 0.7; L(vf.outputs[0], ramp.inputs[0]); L(f.outputs[2], ramp.inputs[6]); ramp.inputs[7].default_value = (*C.col('#7d766e'), 1)
    L(ramp.outputs[2], p.inputs['Base Color']); p.inputs['Roughness'].default_value = 0.15
    if 'Coat Weight' in p.inputs: p.inputs['Coat Weight'].default_value = 0.25; p.inputs['Coat Roughness'].default_value = 0.08
    if 'Subsurface Weight' in p.inputs: p.inputs['Subsurface Weight'].default_value = 0.1
    return m
cala = calacatta()
if marble: log('island/counters -> calacatta', swap(marble, cala))
# waterfall ends on the island: split the merged worktop mesh into linked islands, the free-standing one at worktop height is the island
import bmesh
qz = bpy.data.objects.get('Kitchen fitout.quartz'); best = None
if qz:
    bm = bmesh.new(); bm.from_mesh(qz.data); bm.transform(qz.matrix_world); bm.faces.ensure_lookup_table(); seen = set()
    for f0 in bm.faces:
        if f0.index in seen: continue
        stack = [f0]; isl = []; seen.add(f0.index)
        while stack:
            f = stack.pop(); isl.append(f)
            for e in f.edges:
                for g_ in e.link_faces:
                    if g_.index not in seen: seen.add(g_.index); stack.append(g_)
        vs_ = {v for f in isl for v in f.verts}; xs = [v.co.x for v in vs_]; ys = [v.co.y for v in vs_]; zs = [v.co.z for v in vs_]
        lo, hi = Vector((min(xs), min(ys), min(zs))), Vector((max(xs), max(ys), max(zs)))
        kx0_, ky0_, kx1_, ky1_ = ROOMS['Kitchen']
        free = lo.x > kx0_ + 0.7 and hi.x < kx1_ - 0.3 and lo.y > ky0_ - 1.5 and hi.y < ky1_ - 0.7
        if 0.85 < hi.z < 0.97 and free and (best is None or (hi.x - lo.x) * (hi.y - lo.y) > best[0]): best = ((hi.x - lo.x) * (hi.y - lo.y), lo, hi)
    bm.free()
if best:
    _, lo, hi = best; kc = coll('Kitchen')
    if (hi.x - lo.x) >= (hi.y - lo.y):
        for xe in (lo.x - 0.015, hi.x + 0.015): link(C.box('Kitchen – island waterfall', (0.03, hi.y - lo.y, hi.z), (xe, (lo.y + hi.y) / 2, hi.z / 2), cala, bevel=0.003), kc)
    else:
        for ye in (lo.y - 0.015, hi.y + 0.015): link(C.box('Kitchen – island waterfall', (hi.x - lo.x, 0.03, hi.z), ((lo.x + hi.x) / 2, ye, hi.z / 2), cala, bevel=0.003), kc)
    log('island waterfall', tuple(round(v, 2) for v in (*lo, *hi)))
else: log('island waterfall: island not found')
def zellige(name='Kitchen sage zellige'):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; p = P(m)
    tc = N('ShaderNodeTexCoord'); tc.object = origin; sep = N('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], sep.inputs[0])
    add = N('ShaderNodeMath'); add.operation = 'ADD'; L(sep.outputs['X'], add.inputs[0]); L(sep.outputs['Y'], add.inputs[1])
    cmb = N('ShaderNodeCombineXYZ'); L(add.outputs[0], cmb.inputs['X']); L(sep.outputs['Z'], cmb.inputs['Y'])
    br = N('ShaderNodeTexBrick'); br.offset = 0.0; br.squash = 1.0
    br.inputs['Scale'].default_value = 1.0; br.inputs['Brick Width'].default_value = 0.065; br.inputs['Row Height'].default_value = 0.13; br.inputs['Mortar Size'].default_value = 0.0025; br.inputs['Mortar Smooth'].default_value = 0.4
    br.inputs['Color1'].default_value = (1, 1, 1, 1); br.inputs['Color2'].default_value = (1, 1, 1, 1); br.inputs['Mortar'].default_value = (0, 0, 0, 1); br.inputs['Bias'].default_value = 0.0
    L(cmb.outputs[0], br.inputs['Vector'])
    snap = N('ShaderNodeVectorMath'); snap.operation = 'SNAP'; snap.inputs[1].default_value = (0.065, 0.13, 0.065); L(cmb.outputs[0], snap.inputs[0])
    wn = N('ShaderNodeTexWhiteNoise'); wn.noise_dimensions = '3D'; L(snap.outputs[0], wn.inputs['Vector'])
    cr = N('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (*C.col('#4f6e4a'), 1); cr.color_ramp.elements[1].color = (*C.col('#88a47c'), 1); L(wn.outputs['Value'], cr.inputs[0])
    nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 40.0; nz.inputs['Detail'].default_value = 3.0; L(cmb.outputs[0], nz.inputs['Vector'])
    ov = N('ShaderNodeMix'); ov.data_type = 'RGBA'; ov.blend_type = 'OVERLAY'; ov.inputs[0].default_value = 0.25; L(cr.outputs['Color'], ov.inputs[6]); L(nz.outputs['Color'], ov.inputs[7])
    gm = N('ShaderNodeMix'); gm.data_type = 'RGBA'; L(br.outputs['Fac'], gm.inputs[0]); L(ov.outputs[2], gm.inputs[6]); gm.inputs[7].default_value = (*C.col('#cfc8b6'), 1)
    L(gm.outputs[2], p.inputs['Base Color'])
    rr = N('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.05; rr.inputs['To Max'].default_value = 0.18; L(wn.outputs['Value'], rr.inputs['Value']); L(rr.outputs[0], p.inputs['Roughness'])
    if 'Coat Weight' in p.inputs: p.inputs['Coat Weight'].default_value = 0.8; p.inputs['Coat Roughness'].default_value = 0.04
    gq = N('ShaderNodeMath'); gq.operation = 'MULTIPLY'; L(br.outputs['Fac'], gq.inputs[0]); gq.inputs[1].default_value = -0.6
    m1 = N('ShaderNodeMath'); m1.operation = 'MULTIPLY_ADD'; L(wn.outputs['Value'], m1.inputs[0]); m1.inputs[1].default_value = 0.3; L(gq.outputs[0], m1.inputs[2])
    m2 = N('ShaderNodeMath'); m2.operation = 'MULTIPLY_ADD'; L(nz.outputs['Fac'], m2.inputs[0]); m2.inputs[1].default_value = 0.5; L(m1.outputs[0], m2.inputs[2])
    bump = N('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.5; bump.inputs['Distance'].default_value = 0.002
    L(m2.outputs[0], bump.inputs['Height']); L(bump.outputs['Normal'], p.inputs['Normal']); return m
old = bpy.data.materials.get('Kitchen athangudi tiles')
if old: log('kitchen backsplash -> sage zellige', swap(old, zellige()))

# kitchen hood: plastered chimney instead of stainless (faces of the steel mesh above the worktop, east of the fridge)
st = bpy.data.objects.get('Kitchen fitout.steel')
if st:
    hm = C.mat('Kitchen hood plaster', '#ebe5da', 0.88); me = st.data
    if hm.name not in [m.name for m in me.materials if m]: me.materials.append(hm)
    k = me.materials.find(hm.name); mw = st.matrix_world; n = 0
    for f in me.polygons:
        c = mw @ f.center
        if c.z > 1.6 and c.x > -1.6: f.material_index = k; n += 1
    log('hood faces plastered', n)
lamps_objs = [o for o in bpy.data.objects if o.type == 'LIGHT' and o.name.startswith('Lamp ')]
for r in [o for o in bpy.data.objects if o.parent is None and o.name.startswith('Kitchen – Pendant lamp')]:
    loc = r.matrix_world.translation.copy(); fam = C.family(r)
    near = sorted(lamps_objs, key=lambda l: (Vector((l.location.x, l.location.y)) - Vector((loc.x, loc.y))).length)
    for o in fam: bpy.data.objects.remove(o)
    g = lamps.make_pendant(f'Kitchen – globe pendant', 'brass_globe', 0.12, 0.98); g.location = (loc.x, loc.y, H); link(g, coll('Kitchen'))
    if near and (Vector((near[0].location.x, near[0].location.y)) - Vector((loc.x, loc.y))).length < 0.5:
        bpy.context.view_layer.update(); near[0].location = g.matrix_world @ Vector(g['bulb']); lamps_objs.remove(near[0])
    log('kitchen pendant -> brass globe at', tuple(round(v, 2) for v in loc))

# ---------------------------------------------------------------- 6b. open doorway family -> master (the walkthrough passes through it)
for o in [o for o in bpy.data.objects if o.name.startswith('Door Family Lounge – Master Bed') and any(k in o.name for k in ('leaf', 'handle', 'hinge'))]: bpy.data.objects.remove(o)
# ---------------------------------------------------------------- 6c. softer plaster (fine texture, limewash white), clean flat ceilings
def after_base(m, fac, hexc):
    p = P(m); nt = m.node_tree; bc = p.inputs['Base Color']
    if not bc.is_linked: bc.default_value = tuple(a * (1 - fac) + b * fac for a, b in zip(bc.default_value[:3], C.col(hexc))) + (1,); return
    src = bc.links[0].from_socket; mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs[0].default_value = fac
    nt.links.new(src, mx.inputs[6]); mx.inputs[7].default_value = (*C.col(hexc), 1); nt.links.new(mx.outputs[2], bc)
def base_lum(m):
    p = P(m); bc = p.inputs['Base Color']
    if not bc.is_linked: return lum(bc.default_value)
    n = bc.links[0].from_node
    for k in ('Color', 'Color1', 'A'):
        if k in n.inputs and not n.inputs[k].is_linked: return lum(n.inputs[k].default_value)
    return 0.5
for m in bpy.data.materials:
    if m.name.startswith('Plaster') and m.node_tree and m.name != 'Plaster ceil':
        for n in m.node_tree.nodes:
            if n.type == 'NORMAL_MAP': n.inputs['Strength'].default_value = 0.7 if m.name == 'Plaster ext' else 0.08
        p = P(m)
        if p and not p.inputs['Roughness'].is_linked: p.inputs['Roughness'].default_value = max(0.85, p.inputs['Roughness'].default_value)
        if p and m.name not in ('Plaster ext', 'Plaster Paint Foyer') and base_lum(m) > 0.3: after_base(m, 0.7, '#e9e2d6'); log('limewash', m.name)
m = bpy.data.materials.get('Plaster ext')
if P(m): after_base(m, 0.6, '#d9c8ab'); log('warm exterior plaster')
soil = bpy.data.materials.get('PBR Floor grass')
if soil: log('terrace bed -> soil', swap(soil, ws(pbr_material('Terrace soil', 'rocky_terrain_02', tile=1.5, normal_strength=1.5, value=0.7))))
ceil = bpy.data.objects.get('Ceilings')
if ceil:
    cm = C.mat('Ceiling flat white', '#f4f0e8', 0.92)
    for i_, _ in enumerate(ceil.data.materials): ceil.data.materials[i_] = cm
    log('ceilings flat white')
fo = bpy.data.materials.get('Floor oak')
if fo and P(fo) and P(fo).inputs['Base Color'].is_linked:
    nt = fo.node_tree; bc = P(fo).inputs['Base Color']; src = bc.links[0].from_socket; hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = 0.85
    nt.links.new(src, hs.inputs['Color']); nt.links.new(hs.outputs['Color'], bc); log('oak desaturated')
tvs = bpy.data.materials.get('TV screen')
if P(tvs): P(tvs).inputs['Base Color'].default_value = (*C.col('#050607'), 1); P(tvs).inputs['Roughness'].default_value = 0.16; P(tvs).inputs['Coat Weight'].default_value = 0.0
# ---------------------------------------------------------------- 6d. QA fixes
def shift_with_lights(root, d, radius=0.6):
    """move a placed piece and the plan lamp light(s) that sit in it"""
    bpy.context.view_layer.update(); lo, hi = C.bounds(C.family(root)); c = (lo + hi) / 2
    for l in [o for o in bpy.data.objects if o.type == 'LIGHT' and o.parent is None and (Vector((o.location.x, o.location.y)) - Vector((c.x, c.y))).length < radius and lo.z - 0.1 < o.location.z < hi.z + 0.1]:
        l.location += d
    root.location += d
dg = bpy.context.evaluated_depsgraph_get
# jhoola: hang the seat at 0.42 m above the deck, then pull the whole swing 0.35 m off the facade
sw = next((o for o in bpy.data.objects if o.parent is None and 'Jhoola swing' in o.name), None)
if sw:
    bpy.context.view_layer.update(); fam = C.family(sw)
    seat = [o for o in fam if o.name.endswith(' seat')]; lo, _ = C.bounds(seat)
    hit, hp, *_ = scene.ray_cast(dg(), Vector((lo.x, lo.y, 3.0)), Vector((0, 0, -1)), distance=6)
    hit2, hp2, *_ = scene.ray_cast(dg(), Vector((C.bounds(fam)[0].x - 0.3, lo.y, 3.0)), Vector((0, 0, -1)), distance=6)
    deck = 0.0
    for h_, p_ in ((hit, hp), (hit2, hp2)):
        if h_ and p_.z < 0.3: deck = p_.z
    dz = deck + 0.42 - lo.z
    posts = [o for o in fam if ' post' in o.name and 'armpost' not in o.name]; pz = deck - C.bounds(posts)[0].z if posts else 0.0
    for c in sw.children:
        c.location.z += pz if (' beam' in c.name or (' post' in c.name and 'armpost' not in c.name)) else dz
    sw.location.y -= 0.35
    bpy.context.view_layer.update()
    beam = [o for o in fam if o.name.endswith(' beam')]; ch = [o for o in fam if o.name.endswith(' chains')]
    log('swing: seat lifted', round(dz, 3), 'deck', round(deck, 3), 'chain top', round(C.bounds(ch)[1].z, 2) if ch else '-', 'beam', tuple(round(v, 2) for v in C.bounds(beam)[0]) if beam else '-')
# family floor lamp: removed with its light (it stacked behind the console table lamp)
fl = bpy.data.objects.get('Family Lounge – Floor lamp #135')
if fl:
    bpy.context.view_layer.update(); lo, hi = C.bounds(C.family(fl)); c = (lo + hi) / 2
    for l in [o for o in bpy.data.objects if o.type == 'LIGHT' and o.parent is None and (Vector((o.location.x, o.location.y)) - Vector((c.x, c.y))).length < 0.6 and lo.z - 0.1 < o.location.z < hi.z + 0.1]: bpy.data.objects.remove(l)
    for o in C.family(fl): bpy.data.objects.remove(o)
    log('family floor lamp removed')
wp3 = bpy.data.materials.get('Wallpaper buta_indigo')
if wp3: log('family paisley -> limewash', swap(wp3, bpy.data.materials.get('Plaster Paint Family Lounge')))
# deck-door sheers: stack each panel at its jamb (0.45 m wide) so the slider is clear
bpy.context.view_layer.update()
cl = [o for o in bpy.data.objects if o.name.startswith('Family Lounge – Curtains #138_cloth')]
if cl:
    lo, hi = C.bounds(cl); ax = 0 if (hi.x - lo.x) > (hi.y - lo.y) else 1; mid = (lo[ax] + hi[ax]) / 2
    for o in cl:
        a, b = C.bounds([o]); w = b[ax] - a[ax]
        if w <= 0.46: continue
        outer = a[ax] if abs(a[ax] - mid) > abs(b[ax] - mid) else b[ax]; sc_ = 0.45 / w
        pv = Vector((0, 0, 0)); pv[ax] = outer
        S_ = Matrix.Diagonal(Vector((sc_ if ax == 0 else 1, sc_ if ax == 1 else 1, 1, 1)))
        o.matrix_world = Matrix.Translation(pv) @ S_ @ Matrix.Translation(-pv) @ o.matrix_world
        log('sheer stacked', o.name, round(w, 2), '->', 0.45)
# foyer entrance door closed (the open leaf showed a white void and the mirror reflected it)
fd = [o for o in bpy.data.objects if o.name.startswith('Door Foyer – outside') and any(k in o.name for k in ('leaf', 'brass', 'hinge'))]
lf = bpy.data.objects.get('Door Foyer – outside leaf')
if lf:
    bpy.context.view_layer.update(); hp_ = lf.matrix_world.translation.copy(); oc = bpy.data.objects['Door Foyer – outside'].matrix_world.translation
    best = None
    for sgn in (1, -1):
        R = Matrix.Translation(hp_) @ Matrix.Rotation(sgn * math.pi / 2, 4, 'Z') @ Matrix.Translation(-hp_)
        lo, hi = C.bounds([lf]); cc = (lo + hi) / 2; c2 = R @ cc
        dd = (Vector((c2.x, c2.y)) - Vector((oc.x, oc.y))).length
        if best is None or dd < best[0]: best = (dd, R)
    for o in fd:
        if o.parent and o.parent.name == 'Door Foyer – outside': o.matrix_world = best[1] @ o.matrix_world
    log('foyer door closed, leaf centre offset', round(best[0], 3))
# living poufs off the deck threshold onto the rug
for nm, xy in (('Living – Pouf #23', (3.0, 2.35)), ('Living – Pouf #24', (2.2, 2.45)), ('Deck & Terrace Garden – Plant #161', (1.75, -5.0))):
    o = bpy.data.objects.get(nm)
    if o: o.location.x, o.location.y = xy
rb = bpy.data.objects.get('Living – Rug #11_body')
if rb: rb.data.materials[0] = ws(pbr_material('Living jute', 'hessian_380', tile=0.6)); log('living rug -> jute')
rf = bpy.data.objects.get('Living – Rug #11_fringe')
if rf: rf.data.materials[0] = C.mat('Living jute fringe', '#c9b38a', 0.9)
# ceiling fans (matte black) instead of the repeated cane dome in the family lounge and master bedroom
for room in ('Family Lounge', 'Master Bedroom'):
    r = bpy.data.objects.get(f'{room} – Ceiling pendant')
    if not r: continue
    loc = r.matrix_world.translation.copy()
    if room == 'Family Lounge': loc.y += 0.95
    for o in C.family(r): bpy.data.objects.remove(o)
    f = lamps.make_fan(f'{room} – Ceiling fan', light_kit=True); f.location = (loc.x, loc.y, H); link(f, coll(room))
    l = bpy.data.objects.get(f'{room} – Light')
    if l: l.location = (loc.x, loc.y, H - 0.47); l.data.shadow_soft_size = 0.08
    log('fan in', room)
# ---------------------------------------------------------------- 6e. v5: rustic pass, tan leather, per-room palettes (DESIGN.md)
leather = bpy.data.materials.get('Leather tan')
if not leather:
    leather = bpy.data.materials.new('Leather tan'); leather.use_nodes = True; nt = leather.node_tree; N = nt.nodes.new; L = nt.links.new; p = P(leather)
    tc = N('ShaderNodeTexCoord'); n1 = N('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = 6.0; n1.inputs['Detail'].default_value = 6.0; L(tc.outputs['Object'], n1.inputs['Vector'])
    cm = N('ShaderNodeMix'); cm.data_type = 'RGBA'; L(n1.outputs['Fac'], cm.inputs[0]); cm.inputs[6].default_value = (*C.col('#7a4422'), 1); cm.inputs[7].default_value = (*C.col('#a8653a'), 1)
    L(cm.outputs[2], p.inputs['Base Color'])
    rr = N('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.38; rr.inputs['To Max'].default_value = 0.6; L(n1.outputs['Fac'], rr.inputs['Value']); L(rr.outputs[0], p.inputs['Roughness'])
    v = N('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = 900.0; L(tc.outputs['Object'], v.inputs['Vector'])
    bump = N('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.12; bump.inputs['Distance'].default_value = 0.0005; L(v.outputs['Distance'], bump.inputs['Height']); L(bump.outputs['Normal'], p.inputs['Normal'])
    if 'Sheen Weight' in p.inputs: p.inputs['Sheen Weight'].default_value = 0.15
def reskin(root_name, old_names, new_mat):
    r = bpy.data.objects.get(root_name)
    if not r: log('reskin: missing', root_name); return 0
    k = 0
    for o in C.family(r):
        if o.type != 'MESH': continue
        if o.data.users > 1: o.data = o.data.copy()
        for i_, m in enumerate(o.data.materials):
            if m and m.name in old_names: o.data.materials[i_] = new_mat; k += 1
    log('reskin', root_name, '->', new_mat.name, k); return k
reskin('Family Lounge – Sofa #126', ('seat_velvet_1f5257', 'seat_boucle_c17a58'), leather)
reskin('Living – Armchair #14', ('seat_linen_24406b',), leather)
# aged brass, honed marble, rustic limewash mottling
for n in ('Lamp brass', 'Kitchen brass', 'Storage brass', 'seat_brass', 'brass', 'Brass door hardware', 'Decor brass bright'):
    p = P(bpy.data.materials.get(n))
    if p and not p.inputs['Base Color'].is_linked: p.inputs['Base Color'].default_value = (*C.col('#a9823f'), 1); p.inputs['Roughness'].default_value = max(0.38, p.inputs['Roughness'].default_value if not p.inputs['Roughness'].is_linked else 0.38)
p = P(cala)
if p: p.inputs['Roughness'].default_value = 0.3; p.inputs['Coat Weight'].default_value = 0.0
for m in bpy.data.materials:
    if m.name.startswith('Plaster Paint') and P(m):
        nt = m.node_tree; bc = P(m).inputs['Base Color']
        nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.6; nz.inputs['Detail'].default_value = 5.0; nz.inputs['Roughness'].default_value = 0.6
        tc = nt.nodes.new('ShaderNodeTexCoord'); tc.object = origin; nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
        mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.35; mr.inputs['From Max'].default_value = 0.7; mr.inputs['To Min'].default_value = 0.0; mr.inputs['To Max'].default_value = 0.14
        nt.links.new(nz.outputs['Fac'], mr.inputs['Value'])
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; nt.links.new(mr.outputs[0], mx.inputs[0]); mx.inputs[7].default_value = (*C.col('#b9a88e'), 1)
        if bc.is_linked: nt.links.new(bc.links[0].from_socket, mx.inputs[6])
        else: mx.inputs[6].default_value = bc.default_value
        nt.links.new(mx.outputs[2], bc)
# each bedroom leads with its own palette (tinted limewash), the shared threads stay oak / brass / limewash
for room, hexc in (('Bedroom 1', '#d6cfae'), ('Bedroom 2', '#c3cfcb'), ('Bedroom 3', '#e2c6a2'), ('Master Bedroom', '#e6d3bd')):
    m = bpy.data.materials.get(f'Plaster Paint {room}')
    if P(m): after_base(m, 0.55, hexc); log('palette wall', room, hexc)
# kitchen: fridge and lower steel faces panelled in walnut (no stainless on show)
if st:
    k = st.data.materials.find(walnut.name)
    if k < 0: st.data.materials.append(walnut); k = len(st.data.materials) - 1
    hk = st.data.materials.find('Kitchen hood plaster'); n = 0
    for f in st.data.polygons:
        if f.material_index != hk: f.material_index = k; n += 1
    log('stainless faces -> walnut panels', n)
# one open living / dining / family space: no screens or dividers between them (owner, 2026-12-03)
for r in [o for o in bpy.data.objects if o.parent is None and ('Jaali screen' in o.name or o.name == 'Dining – Plant #48')]:
    for o in C.family(r): bpy.data.objects.remove(o)
    log('divider removed')
# exposed teak beams: dining (main beam carrying the pendants + rafters) and kitchen (rafters)
beam_m = ws(pbr_material('Beam teak aged', 'dark_wood', tile=1.6, value=0.75, saturation=0.9))
def beam(name, a, b, w=0.16, d=0.2, c='Dining'):
    a, b = Vector(a), Vector(b); m = (a + b) / 2; L_ = (b - a).length
    o = C.box(name, (L_, w, d), (0, 0, 0), beam_m, bevel=0.012); o.location = (m.x, m.y, H - d / 2); o.rotation_euler = (0, 0, math.atan2(b.y - a.y, b.x - a.x)); link(o, coll(c)); return o
dx0, dy0, dx1, dy1 = ROOMS['Dining']
beam('Dining – beam main', (-1.22, dy0 + 0.05), (-1.22, dy1 - 0.05), 0.22, 0.28)
for x0, x1 in ((dx0 + 0.05, dx1 - 0.05),):
    for y in (dy0 + 0.05, dy1 - 0.08): beam('Dining – beam plate', (x0, y), (x1, y), 0.14, 0.18)
    for y in (0.35, 1.0, 1.62, 2.3, 2.95, 3.55): beam('Dining – rafter', (x0, y), (x1, y), 0.1, 0.14)
kx0, ky0, kx1, ky1 = ROOMS['Kitchen']
for y in (5.25, 6.1, 6.9): beam('Kitchen – rafter', (kx0 + 0.03, y), (kx1 - 0.03, y), 0.12, 0.16, 'Kitchen')
log('beams added')
# v5 room modules (built by separate builders): master suite with walk-in wardrobe, bathrooms
CAMS = {}
for modname in ('v5_master', 'v5_baths'):
    if os.path.exists(os.path.join(HERE, 'mods', modname + '.py')) and E('NO_' + modname.upper()) is None:
        try:
            mod = __import__(modname); r = mod.apply(log=log); CAMS[modname] = r if isinstance(r, dict) else {}; log('module applied', modname)
        except Exception as e:
            import traceback; traceback.print_exc(); log('MODULE FAILED', modname, repr(e)[:200])
json.dump(CAMS, open(os.path.join(HERE, 'out', 'v5_cams.json'), 'w'), indent=1, default=lambda v: list(v))
# ---------------------------------------------------------------- 7. golden low sun, view out of the windows, softer grade
w = scene.world; nt = w.node_tree
env = next((n for n in nt.nodes if n.type == 'TEX_ENVIRONMENT'), None); mp = next((n for n in nt.nodes if n.type == 'MAPPING'), None)
hdr = os.path.join(HERE, 'assets', 'hdri', E('HDRI', 'kloofendal_48d_partly_cloudy_puresky_2k.hdr'))
view_hdr = os.path.join(HERE, 'assets', 'hdri', E('VIEW_HDRI', 'kloofendal_48d_partly_cloudy_4k.hdr'))
sun_az = float(E('SUN_AZ', scene.get('sun_az', -50)))
if env and mp and os.path.exists(hdr):
    import numpy as np
    def load_clamped(path, nm):
        img = bpy.data.images.load(path); w_, h_ = img.size; px = np.empty(w_ * h_ * 4, dtype=np.float32); img.pixels.foreach_get(px); px = px.reshape(h_, w_, 4)
        l_ = px[..., 0] * 0.2126 + px[..., 1] * 0.7152 + px[..., 2] * 0.0722; iy, ix = np.unravel_index(np.argmax(l_), l_.shape)
        cap = 25.0 * float(np.median(l_)); k = np.minimum(1.0, cap / np.maximum(l_, 1e-6)); px[..., :3] *= k[..., None]
        out = bpy.data.images.new(nm, w_, h_, alpha=True, float_buffer=True); out.pixels.foreach_set(px.ravel()); out.pack()
        return out, (ix + 0.5) / w_, ((iy + 0.5) / h_ - 0.5) * 180
    img, u, el = load_clamped(hdr, 'sky_nosun'); rot = math.radians(sun_az) - (math.pi - 2 * math.pi * u)
    env.image = img; mp.inputs['Rotation'].default_value = (0, 0, -rot); log('HDRI', os.path.basename(hdr), 'sun clamped, elev was', round(el, 1))
    bg = next(n for n in nt.nodes if n.type == 'BACKGROUND'); bg_str = bg.inputs['Strength'].default_value
    if os.path.exists(view_hdr):
        vimg, _, _ = load_clamped(view_hdr, 'view_nosun')
        env2 = nt.nodes.new('ShaderNodeTexEnvironment'); env2.image = vimg; nt.links.new(mp.outputs['Vector'], env2.inputs['Vector'])
        tc = nt.nodes.new('ShaderNodeTexCoord'); sz = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'], sz.inputs[0])
        mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -0.15; mr.inputs['From Max'].default_value = -0.02; mr.inputs['To Min'].default_value = 0.35; mr.inputs['To Max'].default_value = 0.0
        nt.links.new(sz.outputs['Z'], mr.inputs['Value'])
        hz = nt.nodes.new('ShaderNodeMix'); hz.data_type = 'RGBA'; nt.links.new(mr.outputs[0], hz.inputs[0]); nt.links.new(env2.outputs['Color'], hz.inputs[6]); hz.inputs[7].default_value = (*C.col('#d8c4a8'), 1)
        tm = nt.nodes.new('ShaderNodeMix'); tm.data_type = 'RGBA'; tm.blend_type = 'MULTIPLY'; tm.inputs[0].default_value = 0.25; nt.links.new(hz.outputs[2], tm.inputs[6]); tm.inputs[7].default_value = (*C.col('#ffd2a0'), 1)
        lp = nt.nodes.new('ShaderNodeLightPath'); mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
        nt.links.new(lp.outputs['Is Camera Ray'], mx.inputs[0]); nt.links.new(env.outputs['Color'], mx.inputs[6]); nt.links.new(tm.outputs[2], mx.inputs[7])
        nt.links.new(mx.outputs[2], bg.inputs['Color']); log('window view HDRI', os.path.basename(view_hdr))
    sd = bpy.data.lights.new('Sun golden', 'SUN'); sd.energy = float(E('SUN_E', 4.5)); sd.color = (1.0, 0.74, 0.50); sd.angle = math.radians(0.6)
    so = bpy.data.objects.new('Sun golden', sd); scene.collection.objects.link(so)
    elv = math.radians(float(E('SUN_EL', 12))); az = math.radians(sun_az)
    sdir = Vector((math.cos(elv) * math.cos(az), math.cos(elv) * math.sin(az), math.sin(elv)))
    so.rotation_euler = sdir.to_track_quat('Z', 'Y').to_euler(); log('sun lamp az', sun_az, 'el', math.degrees(elv))
vs = scene.view_settings
try: vs.use_white_balance = True; vs.white_balance_temperature = float(E('WB', 6600)); vs.white_balance_tint = 0.0
except Exception as e: log('white balance', e)
vs.exposure = float(E('EXPOSURE', 0.1))
for lk in ('Medium Contrast', 'AgX - Medium Contrast'):
    try: vs.look = lk; break
    except Exception: pass
log('look', vs.view_transform, vs.look)
for o in bpy.data.objects:
    if o.type == 'LIGHT' and o.name.startswith('Lamp '): o.data.color = (1.0, 0.79, 0.60)
log('light set')
bpy.ops.file.pack_all()
out = os.path.join(HERE, E('OUT', 'out/v4.blend')); bpy.ops.wm.save_as_mainfile(filepath=out); log('saved', out, round(os.path.getsize(out) / 1e6, 1), 'MB')
