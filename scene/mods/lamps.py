"""Lamps: floor lamp, table lamp, pendants (cane dome / brass cone / brass lantern), wall sconce.  Contract: see common.py.
Every lamp sets root['bulb'] (root-local position for the point light)."""
import bpy, bmesh, math
from mathutils import Vector, Matrix
from common import new_root, adopt, mat, col, box, cyl, smooth, finish, obj_from_bm, thumb, reset_scene, P

def lathe(name, prof, material=None, segs=48, thick=0.0, closed_top=False):
    """surface of revolution about Z from profile [(r, z), ...]; optional solidify thickness"""
    bm = bmesh.new(); rings = []
    for r, z in prof:
        ring = [bm.verts.new((r * math.cos(2 * math.pi * i / segs), r * math.sin(2 * math.pi * i / segs), z)) for i in range(segs)]; rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for i in range(segs): bm.faces.new((a[i], a[(i + 1) % segs], b[(i + 1) % segs], b[i]))
    if closed_top and prof[-1][0] > 1e-4: bm.faces.new(list(reversed(rings[-1])))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = obj_from_bm(name, bm, material); smooth(o, 60)
    if thick: m = o.modifiers.new('s', 'SOLIDIFY'); m.thickness = thick; m.offset = 0; finish(o)
    return o

def brass(): return mat('Lamp brass', '#c29a4a', 0.28, 1.0)
def black_metal(): return mat('Lamp black metal', '#1c1a18', 0.45, 0.9)
def shade_mat(color='#efe6d6'):
    """fabric shade that glows when lit from inside: diffuse + translucent mix"""
    name = 'Lamp shade ' + (color if isinstance(color, str) else str(color))
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new
    out = N('ShaderNodeOutputMaterial'); mix = N('ShaderNodeMixShader'); mix.inputs[0].default_value = 0.45
    d = N('ShaderNodeBsdfDiffuse'); d.inputs['Color'].default_value = (*col(color), 1); d.inputs['Roughness'].default_value = 0.9
    t = N('ShaderNodeBsdfTranslucent'); t.inputs['Color'].default_value = (*[min(1, c * 1.1) for c in col(color)], 1)
    L(d.outputs[0], mix.inputs[1]); L(t.outputs[0], mix.inputs[2]); L(mix.outputs[0], out.inputs[0]); return m
def cane_mat():
    """woven cane: rattan colour with a woven (perforated) pattern, light passes through the gaps"""
    m = bpy.data.materials.get('Lamp cane weave')
    if m: return m
    m = bpy.data.materials.new('Lamp cane weave'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new
    out = N('ShaderNodeOutputMaterial'); pb = N('ShaderNodeBsdfPrincipled'); pb.inputs['Base Color'].default_value = (*col('#b98a52'), 1); pb.inputs['Roughness'].default_value = 0.6
    tc = N('ShaderNodeTexCoord'); w1 = N('ShaderNodeTexWave'); w2 = N('ShaderNodeTexWave')
    for w, d in ((w1, 'X'), (w2, 'Y')): w.bands_direction = d; w.wave_profile = 'SIN'; w.inputs['Scale'].default_value = 9.0; w.inputs['Distortion'].default_value = 0.0
    L(tc.outputs['Generated'], w1.inputs['Vector']); L(tc.outputs['Generated'], w2.inputs['Vector'])
    mx = N('ShaderNodeMath'); mx.operation = 'MAXIMUM'; L(w1.outputs['Fac'], mx.inputs[0]); L(w2.outputs['Fac'], mx.inputs[1])
    gt = N('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0.35; L(mx.outputs[0], gt.inputs[0])
    tr = N('ShaderNodeBsdfTransparent'); mix = N('ShaderNodeMixShader'); L(gt.outputs[0], mix.inputs[0]); L(tr.outputs[0], mix.inputs[1]); L(pb.outputs[0], mix.inputs[2])
    bump = N('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.6; L(mx.outputs[0], bump.inputs['Height']); L(bump.outputs['Normal'], pb.inputs['Normal'])
    L(mix.outputs[0], out.inputs[0]); return m
def glass(): return mat('Lamp glass', '#f4efe4', 0.05, 0.0, Transmission_Weight=1.0, IOR=1.45)
def bulb_mat(): return mat('Lamp bulb', '#fff1d6', 0.3, 0.0, Emission_Color='#ffd9a8', Emission_Strength=6.0)

def make_floor_lamp(name, height=1.6, shade_color='#efe6d6', metal='#c29a4a'):
    root = new_root(name); m = mat('Lamp metal ' + metal, metal, 0.3, 1.0); parts = []
    parts.append(lathe(name + ' base', [(0.0, 0.0), (0.15, 0.0), (0.155, 0.012), (0.14, 0.03), (0.03, 0.045), (0.0, 0.05)], m, closed_top=True))
    parts.append(cyl(name + ' pole', 0.011, height - 0.33, (0, 0, 0.05 + (height - 0.33) / 2), m, segments=16))
    sh_h = 0.34; z0 = height - sh_h
    parts.append(lathe(name + ' shade', [(0.23, z0), (0.23, z0 + 0.01), (0.2, z0 + sh_h - 0.01), (0.2, z0 + sh_h)], shade_mat(shade_color), thick=0.004))
    parts.append(cyl(name + ' harp', 0.006, 0.2, (0, 0, z0 + 0.06), m, segments=12))
    parts.append(lathe(name + ' bulb', [(0.0, z0 + 0.1), (0.035, z0 + 0.13), (0.03, z0 + 0.18), (0.012, z0 + 0.2), (0.0, z0 + 0.2)], bulb_mat(), segs=24))
    adopt(root, *parts); root['dims'] = (0.31, 0.31, height); root['bulb'] = (0, 0, z0 + 0.15); return root

def make_table_lamp(name, height=0.5, base='ceramic', base_color='#c17a58', shade_color='#f2eadb'):
    root = new_root(name); parts = []
    bh = height * 0.55
    if base == 'brass': bm_ = brass(); prof = [(0, 0), (0.07, 0), (0.075, 0.01), (0.03, 0.03), (0.022, bh * 0.4), (0.05, bh * 0.62), (0.03, bh * 0.85), (0.012, bh), (0, bh)]
    elif base == 'wood': bm_ = mat('Lamp wood', '#6b4226', 0.5); prof = [(0, 0), (0.06, 0), (0.06, 0.02), (0.035, 0.03), (0.035, bh), (0, bh)]
    else:
        bm_ = mat('Lamp ceramic ' + str(base_color), base_color, 0.18, 0.0, Coat_Weight=0.6)
        prof = [(0, 0), (0.055, 0), (0.075, 0.03), (0.1, bh * 0.35), (0.095, bh * 0.6), (0.05, bh * 0.85), (0.025, bh * 0.95), (0.02, bh), (0, bh)]
    parts.append(lathe(name + ' base', prof, bm_, closed_top=True))
    parts.append(cyl(name + ' stem', 0.007, height * 0.22, (0, 0, bh + height * 0.11), brass(), segments=12))
    sh0 = height * 0.6; sh1 = height
    r0, r1 = height * 0.34, height * 0.25
    parts.append(lathe(name + ' shade', [(r0, sh0), (r1, sh1)], shade_mat(shade_color), thick=0.003))
    parts.append(lathe(name + ' bulb', [(0, sh0 + 0.03), (0.028, sh0 + 0.05), (0.024, sh0 + 0.09), (0, sh0 + 0.1)], bulb_mat(), segs=20))
    adopt(root, *parts); root['dims'] = (2 * r0, 2 * r0, height); root['bulb'] = (0, 0, sh0 + 0.07); return root

def make_pendant(name, style='cane_dome', radius=0.32, drop=0.9):
    """origin at the ceiling fixing, hangs down -Z; drop = distance from ceiling to the bottom of the shade"""
    root = new_root(name); parts = []; r = max(0.12, radius); bot = -drop
    parts.append(cyl(name + ' canopy', 0.06, 0.025, (0, 0, -0.0125), brass() if style != 'cane_dome' else black_metal(), segments=32, bevel=0.004))
    if style == 'cane_dome':
        h = r * 0.75; top = bot + h
        parts.append(cyl(name + ' cord', 0.004, drop - h, (0, 0, -(drop - h) / 2), black_metal(), segments=8))
        prof = [(r * math.sin(a), bot + h * (1 - math.cos(a)) * 0 + h - h * math.cos(a) ** 0.0 * 0 + 0) for a in []]
        prof = [(r * math.cos(t), bot + h * math.sin(t)) for t in [i * (math.pi / 2) / 16 for i in range(17)]]
        prof = [(max(x, 0.03), z) for x, z in prof]
        parts.append(lathe(name + ' dome', prof, cane_mat(), thick=0.006))
        parts.append(lathe(name + ' rim', [(r + 0.004, bot - 0.006), (r + 0.006, bot), (r + 0.004, bot + 0.006)], mat('Lamp cane rim', '#8c6437', 0.5), thick=0.006))
        bulb = (0, 0, bot + h * 0.45)
    elif style == 'brass_cone':
        h = r * 1.1; top = bot + h
        parts.append(cyl(name + ' rod', 0.006, drop - h, (0, 0, -(drop - h) / 2), brass(), segments=12))
        prof = [(r, bot), (r * 0.98, bot + 0.01), (r * 0.35, top - 0.04), (r * 0.12, top - 0.01), (0.02, top)]
        sh = lathe(name + ' cone', prof, brass(), thick=0.003)
        inner = mat('Lamp inner white', '#f3ede2', 0.6); sh.data.materials.append(inner)
        parts.append(sh); bulb = (0, 0, bot + h * 0.3)
    elif style == 'brass_globe':   # opal glass globe on a long brass rod (kitchen island)
        gr = max(0.09, min(r, 0.14)); h = gr * 2.3; top = bot + h
        parts.append(cyl(name + ' rod', 0.007, drop - h, (0, 0, -(drop - h) / 2), brass(), segments=12))
        parts.append(lathe(name + ' gallery', [(0.012, top + 0.002), (0.035, top - 0.01), (0.04, top - 0.035), (0.03, top - 0.045)], brass(), segs=32, thick=0.002))
        opal = mat('Lamp opal globe', '#f6efe2', 0.3, 0.0, Transmission_Weight=0.35, Subsurface_Weight=0.6, Subsurface_Radius=(0.3, 0.25, 0.2))
        prof = [(0.03, top - 0.04)] + [(gr * math.sin(t), bot + gr * 1.15 + gr * 1.1 * math.cos(t)) for t in [math.pi * (0.12 + 0.88 * i / 20) for i in range(21)]]
        prof[-1] = (0.0, prof[-1][1])
        parts.append(lathe(name + ' globe', prof, opal, segs=40, thick=0.003))
        bulb = (0, 0, bot + gr * 1.15)
    else:  # brass_lantern: hexagonal frame with glass panes and a pierced cap
        h = r * 2.2; top = bot + h
        parts.append(cyl(name + ' chain', 0.005, drop - h - 0.12, (0, 0, -(drop - h - 0.12) / 2), brass(), segments=8))
        n = 6; rr = r * 0.8
        for i in range(n):
            a = 2 * math.pi * i / n; x, y = rr * math.cos(a), rr * math.sin(a)
            parts.append(cyl(f'{name} post{i}', 0.008, h * 0.82, (x, y, bot + h * 0.47), brass(), segments=8))
        for z in (bot + h * 0.06, bot + h * 0.88):
            parts.append(lathe(name + ' ring', [(rr + 0.012, z - 0.012), (rr + 0.016, z), (rr + 0.012, z + 0.012)], brass(), segs=6, thick=0.01))
        parts.append(lathe(name + ' glass', [(rr * 0.98, bot + h * 0.07), (rr * 0.98, bot + h * 0.87)], glass(), segs=6, thick=0.003))
        parts.append(lathe(name + ' cap', [(rr + 0.02, bot + h * 0.88), (rr * 0.6, bot + h * 0.98), (0.03, top), (0.0, top + 0.1)], brass(), segs=6, thick=0.003))
        parts.append(lathe(name + ' bottom', [(0.0, bot - 0.03), (rr * 0.5, bot + 0.01), (rr + 0.015, bot + h * 0.06)], brass(), segs=6, thick=0.003))
        bulb = (0, 0, bot + h * 0.45)
    bz = bulb[2]
    parts.append(lathe(name + ' bulb', [(0, bz - 0.04), (0.035, bz - 0.01), (0.03, bz + 0.03), (0.012, bz + 0.05), (0, bz + 0.05)], bulb_mat(), segs=20))
    adopt(root, *parts); root['dims'] = (2 * r, 2 * r, drop); root['bulb'] = bulb; return root

def make_sconce(name, style='brass_globe'):
    """origin at the wall contact, wall at +Y, lamp projects to -Y"""
    root = new_root(name); parts = []
    parts.append(cyl(name + ' plate', 0.055, 0.015, (0, -0.0075, 0), brass(), segments=32, axis='Y', bevel=0.003))
    arm = cyl(name + ' arm', 0.007, 0.16, (0, -0.08, 0), brass(), segments=10, axis='Y'); parts.append(arm)
    if style == 'shade':
        parts.append(cyl(name + ' cup', 0.02, 0.05, (0, -0.16, 0.03), brass(), segments=16))
        parts.append(lathe(name + ' shade', [(0.1, 0.06), (0.07, 0.2)], shade_mat('#f2eadb'), thick=0.003)); parts[-1].location = (0, -0.16, 0)
        bulb = (0, -0.16, 0.12)
    else:
        parts.append(cyl(name + ' cup', 0.03, 0.03, (0, -0.16, 0.0), brass(), segments=24, bevel=0.004))
        g = lathe(name + ' globe', [(0.0, 0.0), (0.03, 0.005), (0.07, 0.04), (0.08, 0.09), (0.06, 0.15), (0.03, 0.17)], mat('Lamp opal glass', '#f7f1e6', 0.25, 0.0, Transmission_Weight=0.6, Subsurface_Weight=0.4), thick=0.003)
        g.location = (0, -0.16, 0.012); parts.append(g); bulb = (0, -0.16, 0.09)
    bz = bulb
    b = lathe(name + ' bulb', [(0, -0.03), (0.025, -0.01), (0.02, 0.025), (0, 0.03)], bulb_mat(), segs=16); b.location = bz; parts.append(b)
    adopt(root, *parts); root['dims'] = (0.2, 0.26, 0.25); root['bulb'] = bulb; return root

if __name__ == '__main__':
    reset_scene(); objs = []
    for i, f in enumerate([lambda: make_floor_lamp('F'), lambda: make_table_lamp('T', base='ceramic'), lambda: make_table_lamp('T2', base='brass'),
                           lambda: make_pendant('P1', 'cane_dome', drop=0.9), lambda: make_pendant('P2', 'brass_cone', 0.2, 0.9), lambda: make_pendant('P3', 'brass_lantern', 0.16, 0.9),
                           lambda: make_sconce('S1'), lambda: make_sconce('S2', 'shade')]):
        r = f(); r.location = (i * 0.75, 0, 1.6 if r.name.startswith('P') else 1.2 if r.name.startswith('S') else 0); objs.append(r)
    thumb(objs, 'proc_lamps')

def make_fan(name, light_kit=False, span=0.66):
    """ceiling fan, matte black, origin at the ceiling fixing point; 3 slim blades; optional opal light kit (bulb in root['bulb'])"""
    root = new_root(name); parts = []; bk = mat('Fan matte black', '#1a1918', 0.55, 0.6)
    parts.append(cyl(name + ' canopy', 0.07, 0.05, (0, 0, -0.025), bk, segments=32, bevel=0.006))
    parts.append(cyl(name + ' downrod', 0.012, 0.25, (0, 0, -0.17), bk, segments=12))
    parts.append(cyl(name + ' motor', 0.09, 0.09, (0, 0, -0.33), bk, segments=40, bevel=0.02))
    for k in range(3):
        a = 2 * math.pi * k / 3
        b = box(f'{name} blade{k}', (span, 0.12, 0.008), (0, 0, 0), bk, bevel=0.003)
        b.location = (math.cos(a) * (span / 2 + 0.06), math.sin(a) * (span / 2 + 0.06), -0.33); b.rotation_euler = (math.radians(8), 0, a)
        parts.append(b)
    if light_kit:
        parts.append(cyl(name + ' opal', 0.1, 0.05, (0, 0, -0.4), mat('Fan opal', '#fbf6ec', 0.3, 0.0, Emission_Color='#ffe2b8', Emission_Strength=2.5), segments=40, bevel=0.02))
    root['bulb'] = (0, 0, -0.45); root['dims'] = (2 * span + 0.12, 2 * span + 0.12, 0.45)
    adopt(root, *parts); return root
