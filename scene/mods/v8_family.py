"""v8 FAMILY LOUNGE package: emerald velvet sofa, antique TV wall, indigo textile on the bare SW wall, indigo/rust rug.

    python3 mods/v8_family.py <in.blend> <out.blend>      # opens in.blend, apply(), saves out.blend (in.blend is never written)
    import v8_family; v8_family.apply(log=print)           # on whatever blend is open (idempotent: scene['v8_family_applied'])
    v8_family.check(log=print)                             # wall / furniture intersection + floating test of everything this mod placed

Scope: Family Lounge (x -3.47..1.03, y -5.36..-0.41) furnishings and walls only (not the ceiling). Every object created is named 'v8_family ...'.
Room facts (from v5.blend): brick TV wall face y -5.338 (x -3.30..0.05; the master-bedroom doorway is east of x 0.08); west wall face x -3.444
(y -5.36..-2.25); wall-mounted TV x -2.35..-0.90, z 0.93..1.75; the camera path runs along x ~0.5 (east strip) and y ~-1.0 (north strip).

1. SOFA #126 kept (a generous channel-tufted 3-seater) and re-covered in deep emerald velvet (#0f5a43..#1b6b4f, sheen, crushed-pile mottle);
   its three old scatter cushions are replaced by an indigo block-print, an ochre velvet and a mustard block-print cushion (2 + 1, asymmetric).
2. TV WALL (the TV itself is untouched, nothing covers it):
   - TV unit #125 (plain cane-door unit) replaced by an antique-style carved low console in old teak: turned bun feet, scalloped apron,
     three panelled doors with carved lotus rosettes, bead moulding under the top, aged-brass ring pulls and corner straps;
   - a pair of brass kuthuvilakku (Kerala oil lamps, lit) on the console's right end, beside (not under) the screen;
   - a Chettinad bracket shelf (carved scroll brackets, turned drops) on the left with an aged brass lota;
   - an old teak-framed Pichwai painting above the shelf;
   - an antique carved teak door fragment (studded lower panel, rosettes, bead rail, ring knocker) standing against the brick right of the console.
3. SW WALL (audit #23): an indigo block-print kantha wall hanging on a turned teak rod above Armchair #133; RUG #124 (kilim) replaced by an
   indigo-ground, rust-medallion hand-knotted rug sized to sit clear of the sofa and the armchair. The coffee table, urli and pouf that stand
   on the rug are lifted by the rug thickness.
"""
import bpy, bmesh, math, os, sys, json
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path: sys.path.insert(0, _HERE)
try:
    import common as C
except ModuleNotFoundError:                      # no assets/tools on this machine: the pbr helper also lives in scene/tools
    sys.path.insert(0, os.path.join(os.path.dirname(_HERE), 'tools')); import common as C
from common import mat, col, P, obj_from_bm, smooth, new_root, adopt, box
import decor, soft
from decor import _B, _N, _math, _mixc, _ramp, _noise, _bump

PFX = 'v8_family '
ROOM = 'Family Lounge'
RP = ROOM + ' – '
RECT = (-3.47, -5.36, 1.03, -0.41)
BRICK_Y = -5.338          # brick TV wall face
WEST_X = -3.444           # west wall face (south part)
TAU = 2 * math.pi
LOG = print
REPORT = {'package': 'family', 'removed': [], 'moved': [], 'modified': [], 'created': []}

def _T(x=0, y=0, z=0): return Matrix.Translation((x, y, z))
def _RZ(d): return Matrix.Rotation(math.radians(d), 4, 'Z')
_RXm = Matrix.Rotation(math.radians(-90), 4, 'X')     # lathe axis Z -> +Y (out of the brick wall, into the room)

def _bounds(o):
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return Vector([min(v[i] for v in bb) for i in range(3)]), Vector([max(v[i] for v in bb) for i in range(3)])
def _family(root):
    out = [root]
    for c in root.children: out += _family(c)
    return out
def _delete(objs):
    for o in objs:
        if o.name in bpy.data.objects:
            REPORT['removed'].append(o.name); d = o.data; bpy.data.objects.remove(o, do_unlink=True)
            if d is not None and getattr(d, 'users', 1) == 0:
                try:
                    (bpy.data.meshes if isinstance(d, bpy.types.Mesh) else bpy.data.lights).remove(d)
                except Exception: pass
def _in_room(o, pad=0.05):
    lo, hi = _bounds(o); x0, y0, x1, y1 = RECT
    return lo.x > x0 - pad and hi.x < x1 + pad and lo.y > y0 - pad and hi.y < y1 + pad
def _find(name, key=None):
    o = bpy.data.objects.get(name)
    if o: return o
    if key:
        for o in bpy.data.objects:
            if o.name.startswith(RP) and key in o.name and o.parent is None and _in_room(o): return o
    return None
def _created(o):
    REPORT['created'].append(o.name); return o
def _name_tree(root):
    for o in _family(root):
        if not o.name.startswith(PFX): o.name = PFX + o.name
    return root
def _pack_images():
    for im in bpy.data.images:
        if im.source == 'FILE' and not im.packed_file and im.filepath and os.path.exists(bpy.path.abspath(im.filepath)) and im.users:
            try: im.pack()
            except Exception as e: LOG('pack failed', im.name, e)

# ================================================================================================ materials
def _new_mat(name):
    m = bpy.data.materials.get(name)
    if m: return m, None, None
    m = bpy.data.materials.new(name); m.use_nodes = True; return m, m.node_tree, P(m)
def m_velvet():
    """deep emerald velvet: crushed-pile mottle, darker and richer face-on, silvery-green sheen at grazing angles"""
    m, nt, p = _new_mat(PFX + 'emerald velvet')
    if nt is None: return m
    L = nt.links.new; ob = decor._uvw(nt)
    crush = _noise(nt, ob, 7.0, 4.0, 0.62, 0.9, stretch=(1.0, 1.0, 2.2)); fine = _noise(nt, ob, 90.0, 2.0)
    face = _N(nt, 'LayerWeight'); face.inputs['Blend'].default_value = 0.45
    base = _ramp(nt, crush, [(0.25, col('#0a3d2d')), (0.55, col('#0e4c39')), (0.85, col('#145842'))])
    c = _mixc(nt, _math(nt, 'MULTIPLY', face.outputs['Facing'], 0.35), base, col('#1b6b4f'))
    L(c, p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.72; p.inputs['Specular IOR Level'].default_value = 0.12
    p.inputs['Sheen Weight'].default_value = 1.0; p.inputs['Sheen Roughness'].default_value = 0.30; p.inputs['Sheen Tint'].default_value = (*col('#5aa886'), 1)
    L(_bump(nt, fine, 0.06, 0.0006, _bump(nt, crush, 0.05, 0.002)), p.inputs['Normal']); return m
def m_teak(along='X'):
    """old teak: dark honey-brown with tight grain, waxed patina, grime in carved recesses (AO)"""
    m, nt, p = _new_mat(PFX + 'old teak ' + along)
    if nt is None: return m
    L = nt.links.new; ob = decor._uvw(nt)
    st = (2.0, 38.0, 38.0) if along == 'X' else (38.0, 38.0, 2.0)
    g1 = _noise(nt, ob, 1.3, 5.0, 0.62, 1.6, stretch=st); g2 = _noise(nt, ob, 10.0, 3.0, 0.5, 0.0, stretch=st)
    mot = _noise(nt, ob, 3.0, 3.0, 0.6, 0.0)
    c = _ramp(nt, g1, [(0.22, col('#5e3d20')), (0.50, col('#7a4f2b')), (0.80, col('#8f6036'))])
    c = _mixc(nt, _math(nt, 'MULTIPLY', g2, 0.30), c, col('#4e321b'))
    c = _mixc(nt, _math(nt, 'MULTIPLY', mot, 0.20), c, col('#8a5a30'))
    oi = _N(nt, 'ObjectInfo')                   # board-to-board variation: each part a slightly different plank
    c = _mixc(nt, 1.0, c, _ramp(nt, oi.outputs['Random'], [(0.0, (0.86, 0.86, 0.86)), (1.0, (1.10, 1.08, 1.04))]), 'MULTIPLY')
    ao = _N(nt, 'AmbientOcclusion'); ao.inputs['Distance'].default_value = 0.025; ao.only_local = True; ao.samples = 8
    grime = _math(nt, 'SUBTRACT', 1.0, ao.outputs['AO'])
    c = _mixc(nt, _math(nt, 'MULTIPLY', grime, 0.70), c, col('#2a180a'))
    L(c, p.inputs['Base Color'])
    L(_math(nt, 'MULTIPLY_ADD', _math(nt, 'ADD', g1, _math(nt, 'MULTIPLY', grime, 0.6)), 0.16, 0.42, clamp=True), p.inputs['Roughness'])
    p.inputs['Coat Weight'].default_value = 0.12; p.inputs['Coat Roughness'].default_value = 0.35
    pores = _noise(nt, ob, 5.0, 1.0, 0.5, 0.0, stretch=tuple(v * 14 for v in st))
    L(_bump(nt, pores, 0.15, 0.0004, _bump(nt, g1, 0.10, 0.0006)), p.inputs['Normal']); return m
def m_brass(): return decor._m_brass('aged')

# ================================================================================================ geometry helpers
def prism(name, poly, plane, w0, w1, m):
    """extrude a 2D polygon [(u, v), ...]; plane 'XZ' (extruded along Y from w0 to w1) or 'YZ' (along X)"""
    def P3(u, v, w): return (u, w, v) if plane == 'XZ' else (w, u, v)
    bm = bmesh.new(); a = [bm.verts.new(P3(u, v, w0)) for u, v in poly]; b = [bm.verts.new(P3(u, v, w1)) for u, v in poly]; n = len(poly)
    bm.faces.new(a[::-1]); bm.faces.new(b)
    for i in range(n): j = (i + 1) % n; bm.faces.new((a[i], a[j], b[j], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    o = obj_from_bm(name, bm, m); smooth(o, 35)
    bv = o.modifiers.new('micro bevel', 'BEVEL'); bv.width = 0.0025; bv.segments = 2; bv.limit_method = 'ANGLE'; bv.angle_limit = math.radians(40); bv.harden_normals = False
    return o
def bead(b, center, r, m, axis='Y', seg=10):
    """small sphere (bead / boss); axis = the direction the half facing the room looks"""
    M = _T(*center) @ (_RXm if axis == 'Y' else Matrix.Rotation(math.radians(90), 4, 'Y'))
    b.lathe([(0, -r), (r * 0.7, -r * 0.7), (r, 0), (r * 0.7, r * 0.7), (0, r)], m, seg=seg, M=M)
def rosette(b, center, R, m, lobes=8, depth=0.018, M0=None):
    """carved lotus rosette in relief on a wall plane facing +Y (back face flat on the plane through center)"""
    ring = [(math.cos(TAU * j / 48) * (1 + 0.13 * math.cos(lobes * TAU * j / 48)), math.sin(TAU * j / 48) * (1 + 0.13 * math.cos(lobes * TAU * j / 48))) for j in range(48)]
    prof = [(0, 0), (R, 0), (R * 1.0, depth * 0.25), (R * 0.82, depth * 0.55), (R * 0.62, depth * 0.45), (R * 0.45, depth * 0.62), (R * 0.32, depth * 0.85), (R * 0.18, depth), (0, depth * 1.08)]
    b.lathe(prof, m, ring=ring, M=(M0 or Matrix()) @ _T(*center) @ _RXm)
def drop(b, top, H, R, m, seg=16):
    """turned pendant drop hanging from `top` (a small finial)"""
    k = [(0.0, 0.0), (0.55, 0.0), (0.62, 0.06), (0.40, 0.14), (0.55, 0.24), (1.0, 0.45), (0.92, 0.62), (0.55, 0.78), (0.30, 0.90), (0.12, 0.97), (0.0, 1.0)]
    b.lathe([(r * R, -z * H) for r, z in k][::-1], m, seg=seg, M=_T(*top))

# ================================================================================================ 1. sofa
def sofa(log):
    root = _find(RP + 'Sofa #126', 'Sofa')
    if not root: log('v8 family: sofa not found, skipped'); return
    parts = _family(root); vel = m_velvet()
    for o in parts:
        if o.type != 'MESH': continue
        if any(k in o.name for k in ('_upholstery', '_back')) or (o.data.materials and o.data.materials[0] and 'Leather' in o.data.materials[0].name and '_scatter' not in o.name):
            for i, s in enumerate(o.material_slots):
                if s.material and not any(k in s.material.name.lower() for k in ('brass', 'wood')): o.material_slots[i].link = 'OBJECT'; o.material_slots[i].material = vel
            REPORT['modified'].append(o.name + ' (re-covered in emerald velvet)')
    old = [o for o in parts if '_scatter' in o.name]
    up = [o for o in parts if '_upholstery' in o.name or '_back' in o.name]
    _delete(old)
    bpy.context.view_layer.update()
    lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    for o in up:
        a, b = _bounds(o); lo = Vector(map(min, lo, a)); hi = Vector(map(max, hi, b))
    # BVH of the sofa to seat the cushions
    bm = bmesh.new(); dg = bpy.context.evaluated_depsgraph_get()
    for o in up:
        me = o.evaluated_get(dg).to_mesh(); t = bmesh.new(); t.from_mesh(me); t.transform(o.matrix_world); tmp = bpy.data.meshes.new('_t'); t.to_mesh(tmp); t.free(); bm.from_mesh(tmp); bpy.data.meshes.remove(tmp); o.evaluated_get(dg).to_mesh_clear()
    bvh = BVHTree.FromBMesh(bm); bm.free()
    front_y = lo.y          # the sofa faces -Y
    specs = [('Cushion indigo block print', -0.74, 0.48, 0.48, dict(color='#2b3f63', pattern='block', accent='#efe4cf', fabric='cotton'), 0.0),
             ('Cushion ochre velvet', -0.53, 0.40, 0.40, dict(color='#a8662a', fabric='velvet'), 0.0),
             ('Cushion mustard block print', 0.70, 0.46, 0.46, dict(color='#8c661c', pattern='block', accent='#7a2e2a', fabric='cotton'), 0.0)]
    cx = (lo.x + hi.x) / 2
    # seat surface and inner faces of the arms
    s0 = bvh.ray_cast(Vector((cx, (lo.y + hi.y) / 2 - 0.15, 1.2)), Vector((0, 0, -1))); zs = s0[0].z if s0[0] else 0.45
    probe = Vector((cx, (lo.y + hi.y) / 2 - 0.10, zs + 0.12))
    aL = bvh.ray_cast(probe, Vector((-1, 0, 0))); aR = bvh.ray_cast(probe, Vector((1, 0, 0)))
    armL = aL[0].x if aL[0] else lo.x + 0.22; armR = aR[0].x if aR[0] else hi.x - 0.22
    xs = [armL + 0.025 + specs[0][2] / 2]; xs.append(xs[0] + specs[0][2] / 2 + 0.035 + specs[1][2] / 2); xs.append(armR - 0.025 - specs[2][2] / 2)
    for (nm, fx, w, h, kw, yaw), x in zip(specs, xs):
        hit = bvh.ray_cast(Vector((x, lo.y - 0.3, zs + 0.25)), Vector((0, 1, 0)))
        yb = hit[0].y if hit[0] else (lo.y + hi.y) / 2 + 0.2
        c = soft.make_cushion(PFX + nm, w, h, **kw); bpy.context.view_layer.update()
        d = c['dims']
        yc = yb - d[1] * 0.75
        s = bvh.ray_cast(Vector((x, yc, 1.2)), Vector((0, 0, -1)))
        z = s[0].z if s[0] else zs
        c.location = (x, yc, z); c.rotation_euler = (0, 0, math.radians(yaw)); bpy.context.view_layer.update()
        for _ in range(60):
            hi_hit, lo_hit = _hits_bvh(c, bvh, split=0.03)
            if not hi_hit and not lo_hit: break
            if hi_hit: c.location.y -= 0.004
            if lo_hit: c.location.z += 0.002
            bpy.context.view_layer.update()
        log('  cushion %s at (%.3f, %.3f, %.3f), seat z %.3f' % (nm, c.location.x, c.location.y, c.location.z, z))
        _created(c); [REPORT['created'].append(o.name) for o in _family(c)[1:]]
    log('v8 family: sofa re-covered, 3 cushions')

def _hits_bvh(root, bvh, split=0.03):
    """-> (overlap above the bottom zone, overlap inside the bottom zone [zmin+3 mm, zmin+split])"""
    parts = [o for o in _family(root) if o.type == 'MESH']; bm = bmesh.new()
    for o in parts:
        t = bmesh.new(); t.from_mesh(o.data); t.transform(o.matrix_world); tmp = bpy.data.meshes.new('_t'); t.to_mesh(tmp); t.free(); bm.from_mesh(tmp); bpy.data.meshes.remove(tmp)
    zmin = min(v.co.z for v in bm.verts); bm.faces.ensure_lookup_table()
    for v in bm.verts:
        if v.co.z < zmin + 0.003: v.co.z = zmin + 0.003
    t = BVHTree.FromBMesh(bm); hi_, lo_ = False, False
    for a, _ in t.overlap(bvh):
        if bm.faces[a].calc_center_median().z > zmin + split: hi_ = True
        else: lo_ = True
    bm.free(); return hi_, lo_

# ================================================================================================ 2. TV wall
def tv_bounds():
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.name.startswith(RP) and 'TV screen' in o.name: return _bounds(o)
    return Vector((-2.35, -5.34, 0.93)), Vector((-0.90, -5.32, 1.75))

def console(cx, W=2.20, D=0.42, H=0.565):
    """carved low console, back on the brick wall, centred at x = cx"""
    tk = m_teak('X'); br = m_brass(); yb = BRICK_Y + 0.008; yf = yb + D; objs = []; b = _B(); c = _B()
    x0, x1 = cx - W / 2, cx + W / 2; ztop0, ztop1 = H - 0.035, H; zb0, zb1 = 0.10, 0.145
    # feet: turned buns
    for x in (x0 + 0.075, x1 - 0.075):
        for y in (yb + 0.07, yf - 0.06):
            b.lathe([(0, 0), (0.030, 0), (0.044, 0.018), (0.048, 0.040), (0.040, 0.062), (0.028, 0.074), (0.032, 0.084), (0.040, 0.092), (0.040, zb0), (0, zb0)], tk, seg=24, M=_T(x, y, 0))
    objs.append(box(PFX + 'TV console base', (W - 0.02, D - 0.03, zb1 - zb0), (cx, (yb + yf - 0.03) / 2 + 0.004, (zb0 + zb1) / 2), tk, bevel=0.008))
    objs.append(box(PFX + 'TV console carcass', (W - 0.07, D - 0.06, ztop0 - zb1 - 0.03), (cx, (yb + yf) / 2 - 0.02, (zb1 + ztop0 - 0.03) / 2), tk, bevel=0.004))
    objs.append(box(PFX + 'TV console frieze', (W - 0.04, D - 0.04, 0.03), (cx, (yb + yf) / 2 - 0.012, ztop0 - 0.015), tk, bevel=0.006))
    objs.append(box(PFX + 'TV console top', (W + 0.03, D + 0.01, ztop1 - ztop0), (cx, (yb + yf) / 2 + 0.003, (ztop0 + ztop1) / 2), tk, bevel=0.012))
    # bead moulding under the top and on the base
    yfr = yf - 0.026
    n = int((W - 0.06) / 0.028)
    for i in range(n + 1):
        bead(c, (x0 + 0.03 + i * (W - 0.06) / n, yfr + 0.004, ztop0 - 0.015), 0.0085, tk)
    # scalloped apron hanging under the base moulding between the feet
    ax0, ax1 = x0 + 0.13, x1 - 0.13; na = 14; poly = [(ax1, zb0), (ax0, zb0)]
    for i in range(na):
        u0 = ax0 + (ax1 - ax0) * i / na; u1 = ax0 + (ax1 - ax0) * (i + 1) / na
        for k in range(9):
            t = k / 8; poly.append((u0 + (u1 - u0) * t, zb0 - 0.012 - 0.026 * math.sin(math.pi * t) ** 0.8))
    poly = [poly[0], poly[1]] + poly[2:]
    objs.append(prism(PFX + 'TV console apron', [(u, v) for u, v in poly], 'XZ', yf - 0.040, yf - 0.022, tk))
    for i in range(1, na):
        u = ax0 + (ax1 - ax0) * i / na; drop(c, (u, yf - 0.031, zb0 - 0.010), 0.030, 0.008, tk, seg=12)
    # doors: frame + raised field + rosette + brass ring pull
    zd0, zd1 = zb1 + 0.012, ztop0 - 0.04; inner0, inner1 = x0 + 0.06, x1 - 0.06; gap = 0.035; nd = 3; dw = (inner1 - inner0 - gap * (nd - 1)) / nd
    yd = yf - 0.030
    for i in range(nd):
        a = inner0 + i * (dw + gap); bx_ = a + dw; mx = (a + bx_) / 2; mz = (zd0 + zd1) / 2; fw = 0.05
        for (sx, sz, px, pz) in ((fw, zd1 - zd0, a + fw / 2, mz), (fw, zd1 - zd0, bx_ - fw / 2, mz), (dw - 2 * fw, fw, mx, zd0 + fw / 2), (dw - 2 * fw, fw, mx, zd1 - fw / 2)):
            objs.append(box(PFX + f'TV console door{i} frame', (sx, 0.022, sz), (px, yd + 0.011, pz), tk, bevel=0.005))
        objs.append(box(PFX + f'TV console door{i} panel', (dw - 2 * fw + 0.004, 0.012, zd1 - zd0 - 2 * fw + 0.004), (mx, yd + 0.004, mz), tk, bevel=0.002))
        objs.append(box(PFX + f'TV console door{i} field', (dw - 2 * fw - 0.05, 0.014, zd1 - zd0 - 2 * fw - 0.05), (mx, yd + 0.012, mz), tk, bevel=0.009))
        rosette(c, (mx, yd + 0.019, mz), 0.048, tk, lobes=8, depth=0.016)
        # ring pull on the meeting stile side, brass backplate
        px = bx_ - fw / 2 if i < nd - 1 else a + fw / 2
        px = mx; pz = zd1 - fw / 2
        c2 = Matrix()
        b.lathe([(0, 0), (0.019, 0), (0.019, 0.002), (0.014, 0.004), (0.006, 0.006), (0.004, 0.012), (0, 0.013)], br, seg=24, M=_T(px, yd + 0.022, pz) @ _RXm)
        b.tube([(px + 0.017 * math.sin(TAU * k / 24), yd + 0.036, pz - 0.006 - 0.017 * (1 - math.cos(TAU * k / 24))) for k in range(25)], 0.0028, br, seg=8, caps=False)
    # brass corner straps on the carcass front corners
    for x, s in ((x0 + 0.012, 1), (x1 - 0.012, -1)):
        for z, t in ((ztop0 - 0.05, -1), (zb1 + 0.035, 1)):
            objs.append(box(PFX + 'TV console strap', (0.07, 0.003, 0.016), (x + s * 0.035, yf - 0.019, z), br, bevel=0.001))
            objs.append(box(PFX + 'TV console strap', (0.016, 0.003, 0.07), (x + s * 0.008, yf - 0.019, z + t * 0.027), br, bevel=0.001))
            for (dx, dz) in ((s * 0.06, 0), (s * 0.008, t * 0.05)):
                bead(c, (x + dx, yf - 0.0175, z + dz), 0.004, br, seg=8)
    objs += [b.obj(PFX + 'TV console turned'), c.obj(PFX + 'TV console carving')]
    root = new_root(PFX + 'TV console'); root.location = (cx, (yb + yf) / 2, 0); adopt(root, *objs); return root

def lamp(name, H, R=None):
    """brass kuthuvilakku: domed foot, knopped stem, five-wick bowl, finial; lit flames"""
    br = m_brass(); b = _B(); f = _B(); R = R or 0.20 * H
    k = [(0, 0), (1.0, 0), (1.0, 0.02), (0.86, 0.05), (0.62, 0.09), (0.32, 0.13), (0.18, 0.16), (0.15, 0.20), (0.26, 0.22), (0.26, 0.24), (0.14, 0.26),
         (0.12, 0.40), (0.22, 0.43), (0.22, 0.45), (0.12, 0.47), (0.11, 0.60), (0.20, 0.62), (0.20, 0.635), (0.14, 0.65), (0.25, 0.67), (0.60, 0.70),
         (0.85, 0.735), (0.92, 0.76), (0.88, 0.77), (0.76, 0.755), (0.20, 0.725), (0.10, 0.73), (0.10, 0.82), (0.18, 0.84), (0.10, 0.86), (0.15, 0.90),
         (0.06, 0.96), (0, 1.0)]
    b.lathe([(r * R, z * H) for r, z in k], br, seg=40)
    zr = 0.76 * H; rr = 0.88 * R; bulbs = []
    for i in range(5):
        a = TAU * i / 5 + 0.3; ca, sa = math.cos(a), math.sin(a)
        b.lathe([(0, -0.010), (0.008, -0.006), (0.010, 0.0), (0.006, 0.004), (0, 0.005)], br, seg=10, M=_T(ca * rr, sa * rr, zr))
        wick_top = (ca * (rr + 0.006), sa * (rr + 0.006), zr + 0.010)
        f.tube([(ca * (rr - 0.004), sa * (rr - 0.004), zr + 0.002), wick_top], 0.0018, decor._m_plain('Decor cotton wick', '#e9e1cf', 0.9), seg=6)
        bulbs.append(decor._flame(f, wick_top, h=0.022))
    root = new_root(name); adopt(root, b.obj(name + ' body'), f.obj(name + ' flames', angle=60)); root['bulb'] = (0.0, 0.0, zr + 0.03); return root

def lota(name, H=0.15):
    br = m_brass(); b = _B()
    k = [(0, 0), (0.24, 0), (0.27, 0.03), (0.40, 0.18), (0.48, 0.38), (0.46, 0.55), (0.34, 0.70), (0.19, 0.77), (0.16, 0.83), (0.20, 0.93), (0.27, 1.0),
         (0.25, 1.005), (0.18, 0.95), (0.13, 0.88), (0.0, 0.86)]
    b.lathe([(r * H, z * H) for r, z in k], br, seg=48); bead(b, (0, 0, 0.18 * H), 0.004, br)
    b2 = _B(); b2.lathe([(0.401 * H, 0.17 * H), (0.405 * H, 0.18 * H), (0.401 * H, 0.19 * H)], br, seg=48)
    root = new_root(name); adopt(root, b.obj(name + ' body')); return root

def bracket_shelf(name, cx, z_top, W=0.50, D=0.20):
    tk = m_teak('X'); b = _B(); objs = []; y0 = BRICK_Y + 0.001
    objs.append(box(name + ' board', (W, D, 0.032), (cx, y0 + D / 2, z_top - 0.016), tk, bevel=0.007))
    objs.append(box(name + ' back rail', (W - 0.04, 0.020, 0.075), (cx, y0 + 0.010, z_top - 0.032 - 0.0375), tk, bevel=0.004))
    objs.append(box(name + ' gallery', (W - 0.02, 0.016, 0.022), (cx, y0 + 0.012, z_top + 0.011), tk, bevel=0.005))
    # scroll brackets (profile in the Y-Z plane, cut from 30 mm teak)
    for x in (cx - W / 2 + 0.07, cx + W / 2 - 0.07):
        pts = [(0.0, 0.0), (0.168, 0.0)]
        for i in range(1, 25):
            t = i / 24; ang = t * math.pi / 2
            yy = 0.168 * math.cos(ang) ** 1.3 * (1 - 0.18 * math.sin(math.pi * t)) + 0.014 * max(0.0, math.sin(4 * math.pi * t)) ** 1.5; zz = -0.23 * math.sin(ang) ** 0.8
            pts.append((max(0.0, yy), zz))
        pts.append((0.0, -0.23))
        poly = [(y0 + p[0], z_top - 0.032 + p[1]) for p in pts]
        objs.append(prism(name + ' bracket', poly, 'YZ', x - 0.015, x + 0.015, tk))
        bead(b, (x, y0 + 0.018, z_top - 0.032 - 0.235), 0.016, tk, seg=14)
    for x in (cx - W / 2 + 0.028, cx + W / 2 - 0.028): drop(b, (x, y0 + D - 0.028, z_top - 0.032), 0.085, 0.017, tk)
    root = new_root(name); adopt(root, *objs, b.obj(name + ' turned')); return root

def door_fragment(name, x0, x1, H=1.86, T=0.05):
    tk = m_teak('Z'); br = m_brass(); objs = []; b = _B(); y0 = BRICK_Y + 0.010; yf = y0 + T; W = x1 - x0; cx = (x0 + x1) / 2; sw = 0.075
    def bx(n, sx, sz, px, pz, depth=T, yback=y0, bev=0.006):
        objs.append(box(name + ' ' + n, (sx, depth, sz), (px, yback + depth / 2, pz), tk, bevel=bev))
    bx('stile L', sw, H, x0 + sw / 2, H / 2); bx('stile R', sw, H, x1 - sw / 2, H / 2)
    rails = [(0.0, 0.16), (0.78, 0.86), (1.42, 1.50), (H - 0.08, H)]
    for i, (a, c) in enumerate(rails): bx(f'rail{i}', W - 2 * sw + 0.002, c - a, cx, (a + c) / 2)
    iw = W - 2 * sw; panels = [(0.16, 0.78), (0.86, 1.42), (1.50, H - 0.08)]
    for i, (a, c) in enumerate(panels):
        bx(f'panel{i}', iw + 0.004, c - a + 0.004, cx, (a + c) / 2, depth=0.020, bev=0.002)
        bx(f'field{i}', iw - 0.05, c - a - 0.05, cx, (a + c) / 2, depth=0.032, bev=0.010)
    yfi = y0 + 0.032
    # lower panel: brass bosses in a grid; middle panel: a big rosette + four small; top panel: three small rosettes
    for r_ in range(4):
        for c_ in range(2):
            bead(b, (cx + (c_ - 0.5) * 0.12, yfi, 0.16 + 0.11 + r_ * 0.13), 0.011, br, seg=12)
    rosette(b, (cx, yfi, 1.14), 0.085, tk, lobes=12, depth=0.022)
    for dx in (-0.09, 0.09):
        for dz in (-0.2, 0.2):
            rosette(b, (cx + dx * 0.9, yfi, 1.14 + dz), 0.022, tk, lobes=6, depth=0.010)
    for dx in (-0.09, 0, 0.09):
        rosette(b, (cx + dx, yfi, (1.50 + H - 0.08) / 2), 0.032 if dx == 0 else 0.024, tk, lobes=8, depth=0.014)
    # bead rails
    for zc in (0.82, 1.46):
        for i in range(9):
            bead(b, (x0 + sw + (i + 0.5) * iw / 9, yf + 0.004, zc), 0.0095, tk, seg=10)
    # brass studs on the stiles, and a ring knocker
    for z in (0.08, 0.5, 0.82, 1.14, 1.46, H - 0.04):
        for x in (x0 + sw / 2, x1 - sw / 2): bead(b, (x, yf, z), 0.008, br, seg=10)
    kx, kz = x0 + sw / 2, 0.98
    b.lathe([(0, 0), (0.022, 0), (0.022, 0.003), (0.012, 0.007), (0.006, 0.014), (0, 0.016)], br, seg=24, M=_T(kx, yf, kz) @ _RXm)
    b.tube([(kx + 0.028 * math.sin(TAU * k / 28), yf + 0.020, kz - 0.028 * (1 - math.cos(TAU * k / 28))) for k in range(29)], 0.004, br, seg=8, caps=False)
    objs.append(b.obj(name + ' carving'))
    root = new_root(name); adopt(root, *objs); return root

def tv_wall(log):
    old = _find(RP + 'TV unit #125', 'TV unit')
    lo, hi = tv_bounds(); tvx0, tvx1 = lo.x, hi.x; tvc = (tvx0 + tvx1) / 2
    if old:
        _delete([o for o in _family(old)][::-1])
    # carved console centred under the TV
    cw = 2.20; con = console(tvc, W=cw); _created(con); [REPORT['created'].append(o.name) for o in _family(con)[1:]]
    top_z = 0.565; x_end = tvc + cw / 2
    # pair of brass lamps at the right end, clear of the screen
    for nm, H, x in (('lamp tall', 0.38, x_end - 0.255), ('lamp short', 0.31, x_end - 0.115)):
        l = lamp(PFX + 'Kuthuvilakku ' + nm, H); l.location = (max(x, tvx1 + 0.2 * H + 0.02), BRICK_Y + 0.008 + 0.21, top_z)
        g = decor.add_glow(l, power=0.35, color=(1.0, 0.66, 0.38), radius=0.01); g.name = PFX + 'Kuthuvilakku ' + nm + ' glow'
        _created(l); [REPORT['created'].append(o.name) for o in _family(l)[1:]]
    # left: Chettinad bracket shelf with a brass lota, Pichwai above
    wall_x0 = -3.30; lx = (wall_x0 + tvx0) / 2
    sh = bracket_shelf(PFX + 'Chettinad bracket shelf', lx, 1.30); _created(sh); [REPORT['created'].append(o.name) for o in _family(sh)[1:]]
    lt = lota(PFX + 'Brass lota', 0.15); lt.location = (lx - 0.08, BRICK_Y + 0.001 + 0.11, 1.30); _created(lt); [REPORT['created'].append(o.name) for o in _family(lt)[1:]]
    art = decor.make_art(PFX + 'Pichwai painting', width=0.58, height=0.80, style='miniature', frame='teak', seed=0)
    art.location = (lx, BRICK_Y + 0.001, 1.30 + 0.15 + 0.08 + 0.40); art.rotation_euler = (0, 0, math.pi)
    _name_tree(art); _created(art); [REPORT['created'].append(o.name) for o in _family(art)[1:]]
    # right: antique carved door fragment standing on the floor against the brick
    dx1 = min(-0.05, hi.x + 0.95); dx0 = max(x_end + 0.05, dx1 - 0.44)
    df = door_fragment(PFX + 'Carved door fragment', dx0, dx1); _created(df); [REPORT['created'].append(o.name) for o in _family(df)[1:]]
    log('v8 family: TV wall dressed (console x %.2f..%.2f, door fragment x %.2f..%.2f)' % (tvc - cw / 2, x_end, dx0, dx1))

# ================================================================================================ 3. SW wall hanging + rug
def wall_hanging(name, yc, z_top, W=1.00, Hc=1.30, seed=1):
    """indigo block-print kantha panel hung by cloth tabs from a turned teak rod on two brass brackets (west wall, facing +X)"""
    path = decor._art_image('textile', W / Hc, seed); img = decor._img(path)
    m = bpy.data.materials.get(PFX + 'kantha hanging')
    if not m:
        m, nt, p = _new_mat(PFX + 'kantha hanging'); t = _N(nt, 'TexImage', _extension='EXTEND'); t.image = img
        nt.links.new(decor._uvw(nt, 'UV'), t.inputs[0]); nt.links.new(t.outputs['Color'], p.inputs['Base Color'])
        p.inputs['Roughness'].default_value = 0.85; p.inputs['Specular IOR Level'].default_value = 0.2; p.inputs['Sheen Weight'].default_value = 0.4; p.inputs['Sheen Roughness'].default_value = 0.5
        nt.links.new(_bump(nt, t.outputs['Color'], 0.12, 0.0006, _bump(nt, _noise(nt, decor._uvw(nt), 600.0, 2.0), 0.15, 0.0003)), p.inputs['Normal'])
    tk = m_teak('X'); br = m_brass()
    wx = WEST_X; rod_z = z_top; rx = wx + 0.055; nu, nv = 60, 40; ztop_c = rod_z - 0.045
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap'); V = []
    for j in range(nv + 1):
        v = j / nv; row = []                      # v = 1 at the top edge
        for i in range(nu + 1):
            u = i / nu
            fold = (0.008 * math.sin(TAU * u * 4.5 + 0.6) + 0.003 * math.sin(TAU * u * 11 + 1.3)) * (0.3 + 0.7 * (1 - v)) + 0.008
            x = wx + 0.004 + fold + (rx - wx - 0.012 - 0.008) * v ** 2
            y = yc - W / 2 + u * W; z = ztop_c - (1 - v) * Hc
            row.append(bm.verts.new((x, y, z)))
        V.append(row)
    for j in range(nv):
        for i in range(nu):
            f = bm.faces.new((V[j][i], V[j][i + 1], V[j + 1][i + 1], V[j + 1][i]))
            for l, (a_, c_) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))): l[uvl].uv = (a_ / nu, c_ / nv)
            f.smooth = True
    for f in bm.faces: f.normal_update()
    if sum(f.normal.x for f in bm.faces) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    cloth = obj_from_bm(name + ' cloth', bm, m)
    sol = cloth.modifiers.new('thick', 'SOLIDIFY'); sol.thickness = 0.003; sol.offset = 1.0
    b = _B(); L_ = W + 0.16
    b.tube([(rx, yc - L_ / 2, rod_z), (rx, yc + L_ / 2, rod_z)], 0.013, tk, seg=16)
    for s_ in (-1, 1):
        ye = yc + s_ * L_ / 2; M = _T(rx, ye, rod_z) @ Matrix.Rotation(math.radians(-90 * s_), 4, 'X')
        b.lathe([(0, 0), (0.016, 0.0), (0.020, 0.010), (0.014, 0.022), (0.018, 0.032), (0.008, 0.046), (0, 0.050)], tk, seg=16, M=M)
        yb_ = yc + s_ * (W / 2 + 0.035)
        b.lathe([(0, 0), (0.022, 0), (0.022, 0.004), (0.010, 0.008), (0, 0.008)], br, seg=20, M=_T(wx + 0.0005, yb_, rod_z) @ Matrix.Rotation(math.radians(90), 4, 'Y'))
        b.tube([(wx + 0.006, yb_, rod_z - 0.02), (rx, yb_, rod_z - 0.02)], 0.005, br, seg=10)
        b.tube([(rx - 0.0185 * math.cos(math.pi * k / 16), yb_, rod_z - 0.0185 * math.sin(math.pi * k / 16)) for k in range(17)], 0.0045, br, seg=8, caps=True)
    t_ = _B(); ntab = 7
    for i in range(ntab):
        y = yc - W / 2 + 0.05 + i * (W - 0.10) / (ntab - 1)
        if abs(abs(y - yc) - (W / 2 + 0.035)) < 0.03: continue
        pts = [(rx + 0.006, y, ztop_c + 0.004)] + [(rx + 0.020 * math.cos(math.radians(a)), y, rod_z + 0.020 * math.sin(math.radians(a))) for a in range(-70, 261, 15)] + [(rx - 0.004, y, ztop_c + 0.004)]
        t_.tube(pts, 0.0045, soft._plain_cloth('#26385a', 'cotton'), seg=8, caps=True)
    root = new_root(name); adopt(root, cloth, b.obj(name + ' rod'), t_.obj(name + ' tabs', angle=60)); return root

def rug_and_hanging(log):
    old = _find(RP + 'Rug #124', 'Rug')
    if old: _delete(_family(old)[::-1])
    W, Lr, T = 2.44, 1.44, 0.010; cx, cy = -1.30, -4.14
    rug = soft.make_rug(PFX + 'Rug indigo rust', W, Lr, pattern='jaipur', colors=['#2c3f63', '#a24a2e', '#c48d45', '#efe4cf', '#7f3326', '#1b2740'],
                        thickness=T, fringe=0.04, fringe_color='#e6dcc6', seed=13)
    rug.location = (cx, cy, 0.0); _created(rug); [REPORT['created'].append(o.name) for o in _family(rug)[1:]]
    bpy.context.view_layer.update()
    # furniture standing on the rug is lifted by its thickness
    x0, x1, y0, y1 = cx - W / 2, cx + W / 2, cy - Lr / 2, cy + Lr / 2
    for nm in ('Table #131', 'Pouf #134', 'Urli #132'):
        o = _find(RP + nm)
        if not o: continue
        lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
        for p in _family(o):
            if p.type == 'MESH': a, b = _bounds(p); lo = Vector(map(min, lo, a)); hi = Vector(map(max, hi, b))
        if lo.x > x0 and hi.x < x1 and lo.y > y0 and hi.y < y1:
            o.location.z += T + 0.0015; REPORT['moved'].append(f'{o.name} (+{(T + 0.0015) * 1000:.1f} mm in z, stands on the new rug)')
    hg = wall_hanging(PFX + 'Kantha wall hanging', yc=-4.12, z_top=2.38, W=1.00, Hc=1.30, seed=1)
    _created(hg); [REPORT['created'].append(o.name) for o in _family(hg)[1:]]
    log('v8 family: rug + wall hanging')

# ================================================================================================ verification
def _world_bm(objs):
    bm = bmesh.new(); dg = bpy.context.evaluated_depsgraph_get()
    for o in objs:
        if o.type != 'MESH': continue
        oe = o.evaluated_get(dg); me = oe.to_mesh(); me2 = me.copy(); me2.transform(o.matrix_world); bm.from_mesh(me2); bpy.data.meshes.remove(me2); oe.to_mesh_clear()
    return bm
def check(log=print, tol=0.01):
    """BVH overlap of every v8_family group against walls and all other meshes near the room; floating test (bottom within tol of the floor
    or of a support below / wall behind). Returns a list of problems."""
    bpy.context.view_layer.update(); probs = []
    groups = [o for o in bpy.data.objects if o.name.startswith(PFX) and o.parent is None and o.type == 'EMPTY']
    mine = {o.name for g in groups for o in _family(g)}
    owner = {o.name: g.name for g in groups for o in _family(g)}
    others = [o for o in bpy.data.objects if o.type == 'MESH' and o.name not in mine and not o.hide_render and o.name not in ('Ceilings',)
              and (lambda lo, hi: hi.x > RECT[0] - 0.4 and lo.x < RECT[2] + 0.4 and hi.y > RECT[1] - 0.4 and lo.y < RECT[3] + 0.4 and lo.z < 2.95)(*_bounds(o))]
    otrees = []
    for o in others:
        bm = _world_bm([o])
        if bm.faces: otrees.append((o.name, BVHTree.FromBMesh(bm)))
        bm.free()
    floor_names = {o.name for o in others if o.name.startswith('Floor')}
    # bodies lying on a support are allowed to touch it: shrink each group by 2 mm before testing
    for g in groups:
        parts = [o for o in _family(g) if o.type == 'MESH']
        bm = _world_bm(parts)
        if not bm.verts: bm.free(); continue
        ctr = sum((v.co for v in bm.verts), Vector()) / len(bm.verts)
        zmin = min(v.co.z for v in bm.verts)
        for v in bm.verts:
            if v.co.z < zmin + 0.003: v.co.z = zmin + 0.003            # lift the contact layer off its support
        t = BVHTree.FromBMesh(bm)
        hits = sorted({n for n, ot in otrees if t.overlap(ot) and n not in floor_names})
        allowed = []
        if 'Rug' in g.name: allowed = [n for n in hits if any(k in n for k in ('Table #131', 'Pouf #134'))]
        hits = [h for h in hits if h not in allowed]
        if hits: probs.append(f'{g.name}: intersects {hits}')
        # support: cast down from a grid of bottom points, and towards the wall for wall pieces
        dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene
        bot = [v.co.copy() for v in bm.verts if v.co.z < zmin + 0.004]
        gap_floor = zmin - 0.0
        supported = gap_floor <= tol
        if not supported:
            for p in bot[::max(1, len(bot) // 40)]:
                hit, loc, n, i, ob, _ = sc.ray_cast(dg, p + Vector((0, 0, 0.0005)), Vector((0, 0, -1)), distance=0.5)
                if hit and ob and owner.get(ob.name) != g.name and (p.z - loc.z) <= tol: supported = True; break
        if not supported:       # wall-hung: back within tol of a wall
            ymin = min(v.co.y for v in bm.verts); xmin = min(v.co.x for v in bm.verts)
            if abs(ymin - BRICK_Y) <= tol or abs(xmin - WEST_X) <= tol: supported = True
        bm.free()
        if not supported: probs.append(f'{g.name}: floating (bottom z {zmin:.3f})')
        log(f'check {g.name}: bottom z {zmin:.4f} {"OK" if not hits and supported else "PROBLEM"}')
    for p in probs: log('PROBLEM', p)
    if not probs: log('check: no intersections, nothing floating')
    return probs

# ================================================================================================ entry
def apply(log=print):
    global LOG; LOG = log
    sc = bpy.context.scene
    if sc.get('v8_family_applied'): log('v8 family: already applied'); return REPORT
    for k in REPORT:
        if isinstance(REPORT[k], list): REPORT[k].clear()
    sofa(log); tv_wall(log); rug_and_hanging(log)
    _pack_images(); bpy.context.view_layer.update(); sc['v8_family_applied'] = 1
    return REPORT

if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if x.endswith('.blend')]
    assert len(a) == 2, 'usage: python3 v8_family.py in.blend out.blend'
    src, dst = a
    assert os.path.abspath(src) != os.path.abspath(dst), 'refusing to overwrite the input'
    bpy.ops.wm.open_mainfile(filepath=src)
    rep = apply()
    probs = check()
    bpy.ops.wm.save_as_mainfile(filepath=dst, copy=True)
    js = os.path.join(_HERE, 'v8_family.json')
    rep = dict(rep, check_problems=probs)
    json.dump(rep, open(js, 'w'), indent=1, ensure_ascii=False)
    print('saved', dst, 'report', js)
