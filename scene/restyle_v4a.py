"""Reference-driven restyle of the built scene (user's mood board): exposed red-brick feature walls, gilt gallery wall, black track
lighting, walnut + sage-zellige + marble kitchen with brass globe pendants, black steel glazing, teal / petrol / mustard / ochre /
burnt-orange / olive soft furnishings, warmer light.
   IN=out/v3.blend OUT=out/v4.blend python3 restyle.py"""
import bpy, sys, os, math, json
from mathutils import Vector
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
           ('ornate_mirror_01', 1.0, 0.86, 1.80), ('hanging_picture_frame_03', 0.85, 1.42, 1.55), ('standing_picture_frame_01', 0.0, 0, 0)]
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
def track(name, a, b, targets, room, energy=75.0, cone=30):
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
        ld = bpy.data.lights.new(f'{name} spot{i}', 'SPOT'); ld.energy = energy; ld.spot_size = math.radians(cone); ld.spot_blend = 0.3; ld.color = (1.0, 0.84, 0.68); ld.shadow_soft_size = 0.02
        lo_ = bpy.data.objects.new(f'{name} spot{i}', ld); scene.collection.objects.link(lo_); lo_.location = head_c + aim * 0.075; lo_.rotation_euler = aim.to_track_quat('-Z', 'Y').to_euler(); parts.append(lo_)
    C.adopt(root, *[q for q in parts if q.parent is None]); link(root, coll(room)); return root
H = 2.9
track('Living – track', (wallx - 1.15, yc - 1.5, H - 0.02), (wallx - 1.15, yc + 1.5, H - 0.02), [(wallx, yc - 1.25, 1.85), (wallx, yc - 0.6, 1.7), (wallx, yc, 1.8), (wallx, yc + 0.6, 1.75), (wallx, yc + 1.25, 1.65)], 'Living')
fy_w = fy0 + 0.025
track('Family Lounge – track', (tvx0 + 0.2, fy_w + 1.2, H - 0.02), (tvx1 - 0.2, fy_w + 1.2, H - 0.02), [(tvx0 + 0.4, fy_w, 1.5), ((tvx0 + tvx1) / 2 - 0.5, fy_w, 1.2), ((tvx0 + tvx1) / 2 + 0.5, fy_w, 1.2), (tvx1 - 0.4, fy_w, 1.5)], 'Family Lounge', energy=40)
for r in [o for o in bpy.data.objects if o.name.endswith(' track rail')]: log('rail z', r.name, round(r.matrix_world.translation.z, 3))
dx0, dy0, dx1, dy1 = ROOMS['Dining']
log('tracks added')

# ---------------------------------------------------------------- 6. kitchen: walnut cabinetry, sage zellige, marble, brass globe pendants
walnut = ws(pbr_material('Kitchen walnut', 'walnut_veneer', tile=1.2, value=0.62, saturation=0.85))
for n in ('Kitchen indigo lacquer', 'Kitchen indigo carcass', 'Kitchen light oak'):
    m = bpy.data.materials.get(n)
    if m: log('kitchen', n, '-> walnut', swap(m, walnut))
marble = bpy.data.materials.get('Kitchen quartz')
def calacatta(name='Kitchen calacatta'):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; p = P(m)
    tc = N('ShaderNodeTexCoord'); tc.object = origin
    warp = N('ShaderNodeTexNoise'); warp.inputs['Scale'].default_value = 1.2; warp.inputs['Detail'].default_value = 6.0; L(tc.outputs['Object'], warp.inputs['Vector'])
    mixv = N('ShaderNodeMix'); mixv.data_type = 'VECTOR'; mixv.inputs[0].default_value = 0.55; L(tc.outputs['Object'], mixv.inputs[4]); L(warp.outputs['Color'], mixv.inputs[5])
    wave = N('ShaderNodeTexWave'); wave.wave_type = 'BANDS'; wave.bands_direction = 'DIAGONAL'; wave.inputs['Scale'].default_value = 2.4; wave.inputs['Distortion'].default_value = 9.0
    wave.inputs['Detail'].default_value = 8.0; L(mixv.outputs[1], wave.inputs['Vector'])
    vein = N('ShaderNodeMapRange'); vein.inputs['From Min'].default_value = 0.0; vein.inputs['From Max'].default_value = 0.028; vein.inputs['To Min'].default_value = 1.0; vein.inputs['To Max'].default_value = 0.0
    L(wave.outputs['Fac'], vein.inputs['Value'])
    ramp = N('ShaderNodeMix'); ramp.data_type = 'RGBA'; L(vein.outputs[0], ramp.inputs[0]); ramp.inputs[6].default_value = (*C.col('#f1ece4'), 1); ramp.inputs[7].default_value = (*C.col('#a39684'), 1)
    L(ramp.outputs[2], p.inputs['Base Color']); p.inputs['Roughness'].default_value = 0.08
    if 'Coat Weight' in p.inputs: p.inputs['Coat Weight'].default_value = 0.6; p.inputs['Coat Roughness'].default_value = 0.05
    if 'Subsurface Weight' in p.inputs: p.inputs['Subsurface Weight'].default_value = 0.15
    return m
if marble: log('island/counters -> calacatta', swap(marble, calacatta()))
def zellige(name='Kitchen sage zellige'):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; p = P(m)
    tc = N('ShaderNodeTexCoord'); tc.object = origin; sep = N('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], sep.inputs[0])
    add = N('ShaderNodeMath'); add.operation = 'ADD'; L(sep.outputs['X'], add.inputs[0]); L(sep.outputs['Y'], add.inputs[1])
    cmb = N('ShaderNodeCombineXYZ'); L(add.outputs[0], cmb.inputs['X']); L(sep.outputs['Z'], cmb.inputs['Y'])
    br = N('ShaderNodeTexBrick'); br.offset = 0.0; br.squash = 1.0
    br.inputs['Scale'].default_value = 1.0; br.inputs['Brick Width'].default_value = 0.1; br.inputs['Row Height'].default_value = 0.1; br.inputs['Mortar Size'].default_value = 0.0025; br.inputs['Mortar Smooth'].default_value = 0.4
    br.inputs['Color1'].default_value = (*C.col('#6f8a6a'), 1); br.inputs['Color2'].default_value = (*C.col('#55704f'), 1); br.inputs['Mortar'].default_value = (*C.col('#d9d3c4'), 1); br.inputs['Bias'].default_value = 0.0
    L(cmb.outputs[0], br.inputs['Vector'])
    nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 28.0; nz.inputs['Detail'].default_value = 3.0; L(cmb.outputs[0], nz.inputs['Vector'])
    mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'OVERLAY'; mx.inputs[0].default_value = 0.35; L(br.outputs['Color'], mx.inputs[6]); L(nz.outputs['Color'], mx.inputs[7])
    L(mx.outputs[2], p.inputs['Base Color']); p.inputs['Roughness'].default_value = 0.12
    if 'Coat Weight' in p.inputs: p.inputs['Coat Weight'].default_value = 0.5
    bump = N('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.35; bump.inputs['Distance'].default_value = 0.002
    inv = N('ShaderNodeMath'); inv.operation = 'ADD'; L(br.outputs['Fac'], inv.inputs[0]); L(nz.outputs['Fac'], inv.inputs[1])
    L(inv.outputs[0], bump.inputs['Height']); L(bump.outputs['Normal'], p.inputs['Normal']); return m
old = bpy.data.materials.get('Kitchen athangudi tiles')
if old: log('kitchen backsplash -> sage zellige', swap(old, zellige()))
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
# ---------------------------------------------------------------- 6c. softer plaster (fine texture, no grainy stucco)
for m in bpy.data.materials:
    if m.name.startswith('Plaster') and m.node_tree:
        for n in m.node_tree.nodes:
            if n.type == 'NORMAL_MAP': n.inputs['Strength'].default_value = 0.25
# ---------------------------------------------------------------- 6d. QA fixes (own review)
def shift_with_lights(root, d, radius=0.6):
    """move a placed piece and the plan lamp light(s) that sit in it"""
    bpy.context.view_layer.update(); lo, hi = C.bounds(C.family(root)); c = (lo + hi) / 2
    for l in [o for o in bpy.data.objects if o.type == 'LIGHT' and o.parent is None and (Vector((o.location.x, o.location.y)) - Vector((c.x, c.y))).length < radius and lo.z - 0.1 < o.location.z < hi.z + 0.1]:
        l.location += d
    root.location += d
# swing: the engine set its lowest part (the hanging seat) on the deck; lift the hanging parts so the chains meet the pergola beam
sw = next((o for o in bpy.data.objects if o.parent is None and 'Jhoola swing' in o.name), None)
if sw:
    for c in sw.children:
        if not any(k in c.name for k in (' post', ' beam')): c.location.z += 0.44
    log('swing lifted')
# family floor lamp stood in the walkthrough line of sight: move it to the west end of the sofa
fl = bpy.data.objects.get('Family Lounge – Floor lamp #135')
if fl:
    d = Vector((*(Vector(C.plan_xy(772, 1282)) - Vector(C.plan_xy(1048, 1280))), 0)); shift_with_lights(fl, d); log('family floor lamp moved', tuple(round(v, 2) for v in d))
# deck-door sheer: gather it towards the wall end so the doorway is clear
for o in bpy.data.objects:
    if o.name.startswith('Family Lounge – Curtains #138_cloth1'): o.location.y -= 0.28
# ---------------------------------------------------------------- 7. warmer late-afternoon light
w = scene.world; nt = w.node_tree
env = next((n for n in nt.nodes if n.type == 'TEX_ENVIRONMENT'), None); mp = next((n for n in nt.nodes if n.type == 'MAPPING'), None)
hdr = os.path.join(HERE, 'assets', 'hdri', E('HDRI', 'kloofendal_38d_partly_cloudy_puresky_2k.hdr'))
if env and mp and os.path.exists(hdr):
    import numpy as np
    img = bpy.data.images.load(hdr); w_, h_ = img.size; px = np.empty(w_ * h_ * 4, dtype=np.float32); img.pixels.foreach_get(px); px = px.reshape(h_, w_, 4)
    l_ = px[..., 0] * 0.2126 + px[..., 1] * 0.7152 + px[..., 2] * 0.0722; iy, ix = np.unravel_index(np.argmax(l_), l_.shape); u = (ix + 0.5) / w_
    sun_az = float(E('SUN_AZ', scene.get('sun_az', -50))); rot = math.radians(sun_az) - (math.pi - 2 * math.pi * u)
    env.image = img; mp.inputs['Rotation'].default_value = (0, 0, -rot); log('HDRI', os.path.basename(hdr), 'sun elev', round(((iy + 0.5) / h_ - 0.5) * 180, 1))
vs = scene.view_settings
try: vs.use_white_balance = True; vs.white_balance_temperature = float(E('WB', 7000)); vs.white_balance_tint = 0.0
except Exception as e: log('white balance', e)
for o in bpy.data.objects:
    if o.type == 'LIGHT' and o.name.startswith('Lamp '): o.data.energy *= 1.25; o.data.color = (1.0, 0.72, 0.45)
log('light warmed')
bpy.ops.file.pack_all()
out = os.path.join(HERE, E('OUT', 'out/v4.blend')); bpy.ops.wm.save_as_mainfile(filepath=out); log('saved', out, round(os.path.getsize(out) / 1e6, 1), 'MB')
