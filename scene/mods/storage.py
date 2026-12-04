"""Storage & built pieces: wardrobe (almirah), TV + TV console, jhoola swing, mandir, jaali screen.  Contract: see common.py (front faces -Y)."""
import bpy, bmesh, math
from mathutils import Vector
from common import new_root, adopt, mat, col, box, cyl, smooth, finish, thumb, reset_scene, add_bump, pbr
import os
from common import ASSETS

def wood(c='#8a5a33', name=None):
    n = name or ('Wood ' + str(c))
    m = bpy.data.materials.get(n)
    if m: return m
    tex = os.path.join(ASSETS, 'tex', 'teak_veneer', 'maps.json')
    if os.path.exists(tex):
        try: return pbr(n, 'teak_veneer', tile=1.0, tint=_tint(c))
        except Exception: pass
    return add_bump(mat(n, c, 0.45), 600, 0.1)
def _tint(c):
    """tint that maps the teak texture's mean colour onto c (texture mean ~ #9a6a43)"""
    a, b = col(c), col('#9a6a43'); return tuple(min(2.0, x / max(1e-3, y)) for x, y in zip(a, b))
def brass(): return mat('Storage brass', '#c29a4a', 0.28, 1.0)
def cane_panel():
    from lamps import cane_mat
    return cane_mat()

def panel_door(name, w, h, x, y, z, m, raised=True, insert=None):
    """door leaf with a raised inner panel; front at -Y. (x, y, z) = centre of the leaf's back face"""
    t = 0.022; parts = [box(name, (w - 0.004, t, h - 0.004), (x, y - t / 2, z), m, bevel=0.004)]
    iw, ih = w - 0.12, h - 0.12
    if insert is not None:
        parts.append(box(name + ' insert', (iw, 0.006, ih), (x, y - t - 0.001, z), insert, bevel=0.002))
        for dz in (-1, 1): parts.append(box(name + ' rail', (iw + 0.03, 0.012, 0.03), (x, y - t - 0.006, z + dz * (ih / 2 + 0.008)), m, bevel=0.004))
        for dx in (-1, 1): parts.append(box(name + ' stile', (0.03, 0.012, ih + 0.03), (x + dx * (iw / 2 + 0.008), y - t - 0.006, z), m, bevel=0.004))
    elif raised:
        parts.append(box(name + ' panel', (iw, 0.012, ih), (x, y - t - 0.004, z), m, bevel=0.01, segments=2))
    return parts

def make_wardrobe(name, width=1.8, depth=0.58, height=2.35, style='antique', wood_color=None, wood=None):
    wc = wood or wood_color or '#5a3620'; m = globals()['wood'](wc); root = new_root(name); P = []
    plinth = 0.1 if style != 'antique' else 0.14; top = 0.08 if style != 'modern' else 0.0
    body_h = height - plinth - top
    if style == 'antique':
        for sx in (-1, 1):
            for sy in (-1, 1): P.append(box(name + ' foot', (0.08, 0.08, plinth), (sx * (width / 2 - 0.06), sy * (depth / 2 - 0.06), plinth / 2), m, bevel=0.012))
        P.append(box(name + ' skirt', (width, depth, 0.05), (0, 0, plinth - 0.025), m, bevel=0.01))
    else: P.append(box(name + ' plinth', (width - 0.04, depth - 0.06, plinth), (0, 0.02, plinth / 2), mat('Storage shadow', '#2a2622', 0.7)))
    P.append(box(name + ' carcass', (width, depth - 0.025, body_h), (0, 0.0125, plinth + body_h / 2), m, bevel=0.006))
    if top:
        P.append(box(name + ' cornice', (width + 0.07, depth + 0.04, 0.035), (0, -0.0, height - 0.0175), m, bevel=0.012))
        P.append(box(name + ' frieze', (width + 0.03, depth + 0.02, top - 0.035), (0, 0.0, height - top + (top - 0.035) / 2), m, bevel=0.008))
    n = max(2, round(width / 0.5)); dw = width / n; fy = -depth / 2 + 0.012
    ins = cane_panel() if style == 'cane' else None
    for i in range(n):
        x = -width / 2 + dw * (i + 0.5); zc = plinth + body_h / 2
        if style == 'antique':
            P += panel_door(f'{name} door{i}', dw, body_h * 0.62, x, fy, plinth + body_h * 0.62 / 2 + body_h * 0.36, m)
            P += panel_door(f'{name} drawer{i}', dw, body_h * 0.34, x, fy, plinth + body_h * 0.17, m)
            hz = plinth + body_h * 0.55
        else:
            P += panel_door(f'{name} door{i}', dw, body_h, x, fy, zc, m, raised=style != 'modern', insert=ins)
            hz = plinth + body_h * 0.5
        hx = x + (dw / 2 - 0.05) * (1 if i % 2 == 0 else -1)
        if style == 'modern': P.append(box(f'{name} pull{i}', (0.012, 0.025, 0.32), (hx, fy - 0.035, hz), brass(), bevel=0.004))
        else:
            P.append(cyl(f'{name} knob{i}', 0.018, 0.03, (hx, fy - 0.035, hz), brass(), segments=20, axis='Y', bevel=0.006))
            if style == 'antique': P.append(cyl(f'{name} dknob{i}', 0.014, 0.025, (x, fy - 0.035, plinth + body_h * 0.17), brass(), segments=16, axis='Y', bevel=0.005))
    adopt(root, *P); root['dims'] = (width, depth, height); return root

def make_tv(name, width=1.45):
    """wall-mounted TV; origin at the centre of the panel on the wall, wall at +Y"""
    root = new_root(name); h = width * 9 / 16; d = 0.03
    frame = box(name + ' body', (width, d, h), (0, -d / 2 - 0.01, 0), mat('TV body', '#141414', 0.35, 0.3), bevel=0.003)
    scr = box(name + ' screen', (width - 0.012, 0.002, h - 0.012), (0, -d - 0.0105, 0), mat('TV screen', '#030405', 0.08, 0.0, Coat_Weight=1.0, Coat_Roughness=0.03))
    adopt(root, frame, scr); root['dims'] = (width, d + 0.01, h); return root

def make_tv_console(name, width=1.8, depth=0.4, height=0.48, wood_color=None, wood=None):
    m = globals()['wood'](wood or wood_color or '#6b4226'); root = new_root(name); P = []
    legh = 0.12; bh = height - legh
    for sx in (-1, 1):
        for sy in (-1, 1): P.append(cyl(name + ' leg', 0.02, legh, (sx * (width / 2 - 0.06), sy * (depth / 2 - 0.06), legh / 2), m, radius_top=0.025, segments=16))
    P.append(box(name + ' body', (width, depth - 0.02, bh), (0, 0.01, legh + bh / 2), m, bevel=0.012))
    P.append(box(name + ' top', (width + 0.02, depth + 0.01, 0.03), (0, 0, height - 0.015), m, bevel=0.01))
    n = max(2, round(width / 0.45)); dw = (width - 0.04) / n; ins = cane_panel()
    for i in range(n):
        x = -width / 2 + 0.02 + dw * (i + 0.5)
        P += panel_door(f'{name} door{i}', dw, bh - 0.06, x, -depth / 2 + 0.012, legh + bh / 2 - 0.01, m, insert=ins)
        P.append(cyl(f'{name} knob{i}', 0.012, 0.022, (x + dw * 0.35 * (1 if i % 2 else -1), -depth / 2 - 0.02, legh + bh / 2), brass(), segments=16, axis='Y', bevel=0.004))
    adopt(root, *P); root['dims'] = (width, depth, height); return root

def make_swing(name, width=1.5, depth=0.62, ceiling_h=2.9, seat_h=0.45, cushion_colors=None):
    """teak jhoola bench hung on brass chains from the ceiling (z = ceiling_h)"""
    m = wood('#6a4326'); root = new_root(name); P = []; cc = cushion_colors or ['#c4562f', '#d9a441', '#1f5d63']
    P.append(box(name + ' seat', (width, depth, 0.05), (0, 0, seat_h - 0.025), m, bevel=0.012))
    for i in range(9): P.append(box(f'{name} slat{i}', (0.035, 0.03, 0.42), (-width / 2 + 0.08 + i * (width - 0.16) / 8, depth / 2 - 0.03, seat_h + 0.24), m, bevel=0.008))
    P.append(box(name + ' backrail', (width, 0.05, 0.05), (0, depth / 2 - 0.03, seat_h + 0.47), m, bevel=0.012))
    for sx in (-1, 1):
        P.append(box(name + ' arm', (0.05, depth, 0.05), (sx * (width / 2 - 0.025), 0, seat_h + 0.25), m, bevel=0.012))
        P.append(box(name + ' armpost', (0.045, 0.045, 0.25), (sx * (width / 2 - 0.025), -depth / 2 + 0.03, seat_h + 0.125), m, bevel=0.01))
    fab = lambda c: add_bump(mat('Swing cushion ' + c, c, 0.85, Sheen_Weight=0.4), 400, 0.15)
    P.append(box(name + ' mattress', (width - 0.12, depth - 0.1, 0.07), (0, -0.03, seat_h + 0.035), fab(cc[2 % len(cc)]), bevel=0.03, segments=4))
    for i, c in enumerate(cc[:3]):
        x = (i - 1) * width * 0.3
        cu = box(f'{name} cushion{i}', (0.42, 0.13, 0.4), (x, depth / 2 - 0.13, seat_h + 0.27), fab(c), bevel=0.06, segments=5); cu.rotation_euler = (math.radians(-12), 0, 0); P.append(cu)
    ch = mat('Swing chain', '#b08a45', 0.3, 1.0); bm = bmesh.new()
    from mathutils import Matrix
    for sx in (-1, 1):
        for sy in (-1, 1):
            a = Vector((sx * (width / 2 - 0.03), sy * (depth / 2 - 0.03), seat_h)); b = Vector((sx * (width / 2 - 0.03), 0, ceiling_h))
            L = (b - a).length; n = int(L / 0.045); q = (b - a).to_track_quat('Z', 'Y')
            for k in range(n):
                p = a.lerp(b, (k + 0.5) / n)
                M = Matrix.Translation(p) @ q.to_matrix().to_4x4() @ Matrix.Rotation(math.radians(90 * (k % 2)), 4, 'Z') @ Matrix.Rotation(math.radians(90), 4, 'X')
                # oval link = torus-like ring built from a swept circle
                R, r_, seg, rs = 0.016, 0.004, 12, 6; rings = []
                for i in range(seg):
                    t = 2 * math.pi * i / seg; cx, cy = R * 0.75 * math.cos(t), R * 1.25 * math.sin(t)
                    ring = [bm.verts.new(M @ Vector((cx + r_ * math.cos(2 * math.pi * j / rs) * math.cos(t), cy + r_ * math.cos(2 * math.pi * j / rs) * math.sin(t), r_ * math.sin(2 * math.pi * j / rs)))) for j in range(rs)]
                    rings.append(ring)
                for i in range(seg):
                    A, B = rings[i], rings[(i + 1) % seg]
                    for j in range(rs): bm.faces.new((A[j], A[(j + 1) % rs], B[(j + 1) % rs], B[j]))
        P.append(cyl(name + ' hook', 0.03, 0.03, (sx * (width / 2 - 0.03), 0, ceiling_h - 0.015), ch, segments=16))
    from common import obj_from_bm
    P.append(smooth(obj_from_bm(name + ' chains', bm, ch), 80))
    adopt(root, *P); root['dims'] = (width, depth, ceiling_h); return root

def make_mandir(name, width=0.64, depth=0.6, height=1.95):
    """carved teak home temple: cabinet base, open shrine with pillars, stepped shikhara dome, brass diya and bells"""
    m = wood('#7a4a28'); g = mat('Mandir gold', '#c9a24a', 0.25, 1.0); root = new_root(name); P = []
    base_h = height * 0.42; shrine_h = height * 0.33; z1 = base_h; z2 = base_h + shrine_h
    P.append(box(name + ' base', (width, depth, base_h - 0.04), (0, 0, (base_h - 0.04) / 2 + 0.04), m, bevel=0.01))
    for sx in (-1, 1): P.append(box(name + ' foot', (0.06, depth - 0.04, 0.04), (sx * (width / 2 - 0.04), 0, 0.02), m, bevel=0.008))
    P += panel_door(name + ' doorL', width / 2 - 0.02, base_h - 0.12, -width / 4, -depth / 2 + 0.012, base_h / 2 + 0.02, m)
    P += panel_door(name + ' doorR', width / 2 - 0.02, base_h - 0.12, width / 4, -depth / 2 + 0.012, base_h / 2 + 0.02, m)
    P.append(box(name + ' ledge', (width + 0.04, depth + 0.03, 0.035), (0, -0.005, z1 + 0.0175), m, bevel=0.01))
    P.append(box(name + ' back', (width - 0.04, 0.03, shrine_h), (0, depth / 2 - 0.035, z1 + shrine_h / 2), mat('Mandir back', '#8f2f2a', 0.6), bevel=0.005))
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * (width / 2 - 0.04), sy * (depth / 2 - 0.05)
            P.append(cyl(name + ' pillar', 0.022, shrine_h - 0.07, (x, y, z1 + 0.035 + (shrine_h - 0.07) / 2), m, segments=12))
            P.append(box(name + ' capital', (0.06, 0.06, 0.035), (x, y, z2 - 0.0175), m, bevel=0.006))
    P.append(box(name + ' lintel', (width + 0.03, depth + 0.02, 0.05), (0, 0, z2 + 0.025), m, bevel=0.01))
    # stepped shikhara
    zt = z2 + 0.05; hh = height - zt
    for i in range(4):
        s = 1 - i * 0.2; t = hh * 0.13
        P.append(box(f'{name} tier{i}', (width * s, depth * s, t), (0, 0, zt + i * t + t / 2), m, bevel=0.01))
    dome_z = zt + 4 * hh * 0.13
    from lamps import lathe
    P.append(lathe(name + ' dome', [(width * 0.2, dome_z), (width * 0.19, dome_z + hh * 0.1), (width * 0.1, dome_z + hh * 0.22), (0.015, height - 0.06), (0.0, height - 0.06)], m, closed_top=True))
    P.append(lathe(name + ' kalash', [(0.0, height - 0.065), (0.02, height - 0.05), (0.012, height - 0.03), (0.003, height)], g, closed_top=True))
    P.append(lathe(name + ' diya', [(0.0, z1 + 0.035), (0.04, z1 + 0.04), (0.045, z1 + 0.06), (0.0, z1 + 0.05)], g))
    P.append(cyl(name + ' flame', 0.006, 0.02, (0, -0.02, z1 + 0.07), mat('Diya flame', '#ffb347', 0.5, Emission_Color='#ffa040', Emission_Strength=25), segments=8, radius_top=0.001))
    for sx in (-1, 1):
        P.append(lathe(name + ' bell', [(0.0, z2 - 0.17), (0.03, z2 - 0.17), (0.022, z2 - 0.13), (0.01, z2 - 0.11), (0.0, z2 - 0.105)], g))
        P[-1].location.x = sx * (width / 2 - 0.12); P[-1].location.y = -depth / 2 + 0.06
        P.append(cyl(name + ' bellcord', 0.002, 0.1, (sx * (width / 2 - 0.12), -depth / 2 + 0.06, z2 - 0.055), g, segments=6))
    P.append(box(name + ' idol plinth', (0.18, 0.12, 0.08), (0, depth / 2 - 0.15, z1 + 0.075), g, bevel=0.01))
    P.append(lathe(name + ' idol', [(0.0, z1 + 0.115), (0.05, z1 + 0.12), (0.04, z1 + 0.2), (0.03, z1 + 0.24), (0.0, z1 + 0.27)], g, closed_top=True)); P[-1].location.y = depth / 2 - 0.15
    # marigold garland across the front
    mg = mat('Marigold', '#f29a1d', 0.7)
    for i in range(15):
        t = i / 14; x = -width / 2 + 0.05 + t * (width - 0.1); z = z2 - 0.03 - 0.07 * math.sin(math.pi * t)
        s = bpy.data.meshes.new('mg'); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.018); bm.to_mesh(s); bm.free()
        o = bpy.data.objects.new(name + ' marigold', s); s.materials.append(mg); bpy.context.scene.collection.objects.link(o); o.location = (x, -depth / 2 + 0.02, z); P.append(o)
    adopt(root, *P); root['dims'] = (width, depth, height); return root

def jaali_mat(c='#6a4326'):
    """lattice of pierced quatrefoil-like openings (fully transparent holes: sunlight casts patterned shadows)"""
    n = 'Jaali ' + str(c); m = bpy.data.materials.get(n)
    if m: return m
    m = bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new
    out = N('ShaderNodeOutputMaterial'); pb = N('ShaderNodeBsdfPrincipled'); pb.inputs['Base Color'].default_value = (*col(c), 1); pb.inputs['Roughness'].default_value = 0.5
    tc = N('ShaderNodeTexCoord'); mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (9, 9, 9); L(tc.outputs['Object'], mp.inputs['Vector'])
    # repeat cell: fract(p) - 0.5 in XZ, holes = 4 circles around the cell centre (quatrefoil) minus a centre boss
    sep = N('ShaderNodeSeparateXYZ'); L(mp.outputs['Vector'], sep.inputs[0])
    def fr(sock):
        a = N('ShaderNodeMath'); a.operation = 'FRACT'; L(sock, a.inputs[0]); b = N('ShaderNodeMath'); b.operation = 'SUBTRACT'; b.inputs[1].default_value = 0.5; L(a.outputs[0], b.inputs[0]); return b.outputs[0]
    u, v = fr(sep.outputs['X']), fr(sep.outputs['Z'])
    def circ(cx, cy, r):
        dx = N('ShaderNodeMath'); dx.operation = 'SUBTRACT'; L(u, dx.inputs[0]); dx.inputs[1].default_value = cx
        dy = N('ShaderNodeMath'); dy.operation = 'SUBTRACT'; L(v, dy.inputs[0]); dy.inputs[1].default_value = cy
        cm = N('ShaderNodeCombineXYZ'); L(dx.outputs[0], cm.inputs[0]); L(dy.outputs[0], cm.inputs[1])
        ln = N('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; L(cm.outputs[0], ln.inputs[0])
        lt = N('ShaderNodeMath'); lt.operation = 'LESS_THAN'; lt.inputs[1].default_value = r; L(ln.outputs['Value'], lt.inputs[0]); return lt.outputs[0]
    acc = None
    for cx, cy in ((0.2, 0), (-0.2, 0), (0, 0.2), (0, -0.2)):
        c_ = circ(cx, cy, 0.16)
        if acc is None: acc = c_
        else: mx = N('ShaderNodeMath'); mx.operation = 'MAXIMUM'; L(acc, mx.inputs[0]); L(c_, mx.inputs[1]); acc = mx.outputs[0]
    boss = circ(0, 0, 0.09); hole = N('ShaderNodeMath'); hole.operation = 'SUBTRACT'; L(acc, hole.inputs[0]); L(boss, hole.inputs[1])
    cl = N('ShaderNodeMath'); cl.operation = 'MAXIMUM'; cl.inputs[1].default_value = 0.0; L(hole.outputs[0], cl.inputs[0])
    tr = N('ShaderNodeBsdfTransparent'); mix = N('ShaderNodeMixShader'); L(cl.outputs[0], mix.inputs[0]); L(pb.outputs[0], mix.inputs[1]); L(tr.outputs[0], mix.inputs[2])
    L(mix.outputs[0], out.inputs[0]); return m

def make_jaali_screen(name, width=2.0, height=2.2, thickness=0.04, wood_color=None, wood=None):
    c = wood or wood_color or '#6a4326'; m = globals()['wood'](c); root = new_root(name); P = []
    fw = 0.06
    P.append(box(name + ' lattice', (width - 2 * fw, thickness * 0.6, height - 2 * fw - 0.08), (0, 0, 0.08 + fw + (height - 2 * fw - 0.08) / 2), jaali_mat(c)))
    for sx in (-1, 1): P.append(box(name + ' stile', (fw, thickness, height), (sx * (width / 2 - fw / 2), 0, height / 2), m, bevel=0.006))
    for z in (0.08 + fw / 2, height - fw / 2): P.append(box(name + ' rail', (width, thickness, fw), (0, 0, z), m, bevel=0.006))
    P.append(box(name + ' plinth', (width, thickness + 0.02, 0.08), (0, 0, 0.04), m, bevel=0.006))
    adopt(root, *P); root['dims'] = (width, thickness, height); return root

if __name__ == '__main__':
    reset_scene(); objs = []; x = 0
    for r in [make_wardrobe('W1', 1.5, style='antique'), make_wardrobe('W2', 1.2, style='modern', wood='#c9a27a'), make_wardrobe('W3', 1.2, style='cane', wood='#a87b50'),
              make_tv_console('TVC', 1.8), make_swing('SW', ceiling_h=2.4), make_mandir('M'), make_jaali_screen('J', 1.6, 2.1)]:
        w = r['dims'][0]; r.location = (x + w / 2, 0, 0); x += w + 0.4; objs.append(r)
    t = make_tv('TV'); t.location = (objs[3].location.x, 0.25, 1.2); objs.append(t)
    thumb(objs, 'proc_storage')
