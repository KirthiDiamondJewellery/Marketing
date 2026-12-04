"""v8_linen -- Passage & Linen built-in linen cupboard + library (audit #30).

Replaces the pale pine 'Passage & Linen – Wardrobe #87' with a built-in, wall-to-wall, floor-to-ceiling unit in old teak
against the west wall of the passage (x -5.34..-3.47, y -1.91..-0.38):
  * 0 .. ~0.97 m : linen cupboard, three inset shaker doors with antique brass knobs; the middle door stands ajar showing
                   neat stacks of folded white and indigo linen.
  * 0.97 m .. ceiling : open library on (adjustable) shelves, books of varied size in muted cloth colours, a few lying flat,
                   antique brass bookends / lota / trinket box, a warm 2700 K LED strip under every shelf.
  * a slim antique-brass library rail with a teak hook ladder (walkway kept >= 0.9 m, bedroom doors untouched).

Usage:  apply() on the open blend (idempotent: removes previous 'v8_linen ' objects first)
        python3 v8_linen.py in.blend out.blend      (also writes v8_linen.json next to this file)
"""
import bpy, bmesh, math, random, json, os, sys
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

PKG = 'linen'
PFX = 'v8_linen '
# passage rectangle + defaults (used if ray casts fail)
PX0, PY0, PX1, PY1 = -5.339, -1.913, -3.469, -0.383
CEIL = 2.900
GAP = 0.002                      # clearance to walls / ceiling
OLD = ['Passage & Linen – Wardrobe #87']

# ---------------------------------------------------------------- helpers
def _srgb(h):
    h = h.lstrip('#'); v = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in v)

def _coll():
    c = bpy.data.collections.get('v8_linen')
    if c is None:
        c = bpy.data.collections.new('v8_linen'); bpy.context.scene.collection.children.link(c)
    return c

def _principled(m):
    return next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')

def _new_mat(name):
    m = bpy.data.materials.get(name)
    if m: return m, False
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    return m, True

def _img(prefix):
    for im in bpy.data.images:
        if im.name.startswith(prefix): return im
    return None

def mat_wood(name=PFX + 'old teak', base='teak_veneer', tint='#a37a5c', value=0.55, scale=1.6):
    m, new = _new_mat(name)
    if not new: return m
    nt = m.node_tree; p = _principled(m); L = nt.links.new
    diff, rough, nor = _img(base + '_diff'), _img(base + '_rough'), _img(base + '_nor')
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (scale, scale, scale)
    L(tc.outputs['UV'], mp.inputs['Vector'])
    if diff:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = diff; L(mp.outputs[0], t.inputs[0])
        hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Value'].default_value = value; hs.inputs['Saturation'].default_value = 0.85
        L(t.outputs[0], hs.inputs['Color'])
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1.0
        mx.inputs[7].default_value = (*_srgb(tint), 1); L(hs.outputs[0], mx.inputs[6]); L(mx.outputs[2], p.inputs['Base Color'])
    else:  # procedural fallback
        w = nt.nodes.new('ShaderNodeTexWave'); w.inputs['Scale'].default_value = 3; w.inputs['Distortion'].default_value = 6
        L(mp.outputs[0], w.inputs[0]); r = nt.nodes.new('ShaderNodeValToRGB')
        r.color_ramp.elements[0].color = (*_srgb('#3e2616'), 1); r.color_ramp.elements[1].color = (*_srgb('#6e4528'), 1)
        L(w.outputs['Fac'], r.inputs[0]); L(r.outputs[0], p.inputs['Base Color'])
    if rough:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = rough; t.image.colorspace_settings.name = 'Non-Color'; L(mp.outputs[0], t.inputs[0])
        ma = nt.nodes.new('ShaderNodeMath'); ma.operation = 'MULTIPLY_ADD'; ma.inputs[1].default_value = 0.5; ma.inputs[2].default_value = 0.22
        L(t.outputs[0], ma.inputs[0]); L(ma.outputs[0], p.inputs['Roughness'])
    else:
        p.inputs['Roughness'].default_value = 0.5
    if nor:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = nor; t.image.colorspace_settings.name = 'Non-Color'; L(mp.outputs[0], t.inputs[0])
        nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 0.5; L(t.outputs[0], nm.inputs['Color']); L(nm.outputs[0], p.inputs['Normal'])
    return m

def mat_plain(name, hexc, rough=0.6, metallic=0.0, bump=0.0, bump_scale=300.0, emission=0.0):
    m, new = _new_mat(PFX + name)
    if not new: return m
    p = _principled(m); c = _srgb(hexc)
    p.inputs['Base Color'].default_value = (*c, 1); p.inputs['Roughness'].default_value = rough; p.inputs['Metallic'].default_value = metallic
    if emission > 0:
        p.inputs['Emission Color'].default_value = (*c, 1); p.inputs['Emission Strength'].default_value = emission
    if bump > 0:
        nt = m.node_tree; tc = nt.nodes.new('ShaderNodeTexCoord'); n = nt.nodes.new('ShaderNodeTexNoise')
        n.inputs['Scale'].default_value = bump_scale; n.inputs['Detail'].default_value = 3
        b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = bump; b.inputs['Distance'].default_value = 0.002
        nt.links.new(tc.outputs['Object'], n.inputs['Vector']); nt.links.new(n.outputs[0], b.inputs['Height']); nt.links.new(b.outputs['Normal'], p.inputs['Normal'])
    return m

def mat_brass():
    m = bpy.data.materials.get('Decor brass aged')      # the house's antique brass
    return m if m else mat_plain('antique brass', '#a8823c', 0.35, 1.0, bump=0.15, bump_scale=80)

def mat_cloth(hexc):
    return mat_plain('book cloth ' + hexc.lstrip('#'), hexc, 0.78, bump=0.12, bump_scale=600)

# ---------------------------------------------------------------- geometry accumulators
class Acc:
    """accumulates boxes/prisms per material into one bmesh, with metre-scaled UVs along a grain axis"""
    def __init__(self):
        self.bm = bmesh.new(); self.uv = self.bm.loops.layers.uv.new('UVMap'); self.mats = []; self.matidx = {}
    def _mi(self, m):
        if m.name not in self.matidx: self.matidx[m.name] = len(self.mats); self.mats.append(m)
        return self.matidx[m.name]
    def _finish(self, verts, faces, m, grain, M, seed):
        mi = self._mi(m); rnd = random.Random(seed); off = (rnd.random() * 3, rnd.random() * 3)
        nv = [self.bm.verts.new(M @ Vector(v)) for v in verts]
        for f in faces:
            try: bf = self.bm.faces.new([nv[i] for i in f])
            except ValueError: continue
            bf.material_index = mi; bf.smooth = False
            # UV: in local (pre-M) coords, grain along `grain` axis
            ln = (Vector(verts[f[1]]) - Vector(verts[f[0]])).cross(Vector(verts[f[2]]) - Vector(verts[f[0]]))
            ax = max(range(3), key=lambda i: abs(ln[i])); tang = [i for i in range(3) if i != ax]
            g = 'xyz'.index(grain)
            if g in tang: ua, va = g, [t for t in tang if t != g][0]
            else: ua, va = tang
            for lp, i in zip(bf.loops, f):
                lp[self.uv].uv = (verts[i][ua] + off[0], verts[i][va] + off[1])
    def box(self, m, x0, x1, y0, y1, z0, z1, grain='z', M=Matrix(), bevel=0.0, seed=0):
        vs = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
        fs = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        if bevel <= 0:
            self._finish(vs, fs, m, grain, M, seed); return
        # beveled box: build in a temp bmesh, bevel, then copy with UVs
        tb = bmesh.new(); tv = [tb.verts.new(v) for v in vs]
        for f in fs: tb.faces.new([tv[i] for i in f])
        bmesh.ops.bevel(tb, geom=list(tb.edges), offset=min(bevel, 0.45 * min(x1 - x0, y1 - y0, z1 - z0)), segments=2, profile=0.5, affect='EDGES', clamp_overlap=True)
        tb.verts.index_update(); vv = [tuple(v.co) for v in tb.verts]; ff = [tuple(v.index for v in f.verts) for f in tb.faces]; tb.free()
        self._finish(vv, ff, m, grain, M, seed)
    def mesh(self, m, verts, faces, grain='z', M=Matrix(), seed=0):
        self._finish(verts, faces, m, grain, M, seed)
    def cyl(self, m, r, z0, z1, M=Matrix(), seg=24, r_top=None, grain='z'):
        rt = r if r_top is None else r_top
        vs = [(r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg), z0) for i in range(seg)] + \
             [(rt * math.cos(2 * math.pi * i / seg), rt * math.sin(2 * math.pi * i / seg), z1) for i in range(seg)]
        fs = [(i, (i + 1) % seg, seg + (i + 1) % seg, seg + i) for i in range(seg)] + [tuple(range(seg - 1, -1, -1)), tuple(range(seg, 2 * seg))]
        self._finish(vs, fs, m, grain, M, 0)
    def lathe(self, m, prof, M=Matrix(), seg=32):
        """prof: list of (r, z) bottom->top; closed with caps"""
        n = len(prof); vs = []
        for i in range(seg):
            a = 2 * math.pi * i / seg
            vs += [(r * math.cos(a), r * math.sin(a), z) for r, z in prof]
        fs = []
        for i in range(seg):
            j = (i + 1) % seg
            for k in range(n - 1): fs.append((i * n + k, j * n + k, j * n + k + 1, i * n + k + 1))
        fs.append(tuple(i * n for i in range(seg - 1, -1, -1))); fs.append(tuple(i * n + n - 1 for i in range(seg)))
        self._finish(vs, fs, m, 'z', M, 0)
    def build(self, name, smooth_angle=None, parent=None):
        me = bpy.data.meshes.new(name); self.bm.normal_update(); self.bm.to_mesh(me); self.bm.free()
        for m in self.mats: me.materials.append(m)
        if smooth_angle:
            for pg in me.polygons: pg.use_smooth = True
            try: me.set_sharp_from_angle(angle=math.radians(smooth_angle))
            except Exception: pass
        o = bpy.data.objects.new(name, me); _coll().objects.link(o)
        if parent: o.parent = parent
        return o

def _T(x, y, z): return Matrix.Translation((x, y, z))
def _Rz(a): return Matrix.Rotation(a, 4, 'Z')
def _Rx(a): return Matrix.Rotation(a, 4, 'X')

# ---------------------------------------------------------------- scene probing
def _ray(origin, direction, dist=3.0, ignore=()):
    dg = bpy.context.evaluated_depsgraph_get(); o = Vector(origin); d = Vector(direction).normalized()
    for _ in range(8):
        hit, loc, nrm, idx, ob, mw = bpy.context.scene.ray_cast(dg, o, d, distance=dist)
        if not hit: return None
        if ob.name.startswith(PFX) or ob.name in ignore or ob.type != 'MESH' or 'rug' in ob.name.lower():
            o = loc + d * 1e-4; continue
        return loc
    return None

def _probe():
    """wall planes of the passage (west/north/south) and ceiling underside, sanity-clamped to plan values"""
    c = Vector(((PX0 + PX1) / 2, (PY0 + PY1) / 2, 1.5))
    def pick(v, default):
        return v if v is not None and abs(v - default) < 0.06 else default
    hits = {}
    for key, d, axis, default in (('W', (-1, 0, 0), 0, PX0), ('N', (0, 1, 0), 1, PY1), ('S', (0, -1, 0), 1, PY0)):
        vals = []
        for z in (0.5, 1.5, 2.5):
            h = _ray((c.x if key == 'W' else -5.0, c.y, z), d)
            if h is not None: vals.append(h[axis])
        v = (max(vals) if d[axis] < 0 else min(vals)) if vals else None
        hits[key] = pick(v, default)
    h = _ray((c.x - 0.5, c.y, 1.5), (0, 0, 1)); hits['C'] = pick(h.z if h else None, CEIL)
    return hits

def _delete_tree(o, removed):
    for ch in list(o.children): _delete_tree(ch, removed)
    removed.append(o.name); bpy.data.objects.remove(o, do_unlink=True)

# ---------------------------------------------------------------- the unit
PLACED = []

def apply(seed=30):
    PLACED.clear()
    rep = {'package': PKG, 'removed': [], 'moved': [], 'created': [], 'warnings': []}
    # 0. idempotent: remove previous run
    for o in [o for o in bpy.data.objects if o.name.startswith(PFX)]:
        if o.name in bpy.data.objects: bpy.data.objects.remove(o, do_unlink=True)
    # 1. remove the old pine wardrobe (by name, else by bounds + name hint)
    for n in OLD:
        o = bpy.data.objects.get(n)
        if o: _delete_tree(o, rep['removed'])
    for o in list(bpy.data.objects):
        if o.name not in bpy.data.objects or o.parent is not None: continue
        nm = o.name.lower()
        if 'passage' in nm and ('wardrobe' in nm or 'linen cupboard' in nm):
            _delete_tree(o, rep['removed'])
    bpy.context.view_layer.update()
    W = _probe(); rep['walls'] = {k: round(v, 4) for k, v in W.items()}
    XB = W['W'] + GAP; Y0 = W['S'] + GAP; Y1 = W['N'] - GAP; ZT = W['C'] - GAP
    rnd = random.Random(seed)

    # dimensions
    BACK = 0.016; ES = 0.040; UPR = 0.025
    DL = 0.560                     # lower depth (door faces)
    DU = 0.340                     # library depth
    XL = XB + DL; XU = XB + DU
    PL = 0.100                     # plinth height
    BOT = (PL, PL + 0.02); TOP = (0.900, 0.930); LEDGE = (0.930, 0.966)
    FASCIA = ZT - 0.10
    inner0, inner1 = Y0 + ES, Y1 - ES
    bw = (inner1 - inner0 - 2 * UPR) / 3
    bays = [(inner0 + i * (bw + UPR), inner0 + i * (bw + UPR) + bw) for i in range(3)]   # south -> north
    uprights = [(b[1], b[1] + UPR) for b in bays[:2]]
    shelf_t = 0.028
    shelf_bot = [1.330, 1.700, 2.070, 2.440]
    rows = [(LEDGE[1], shelf_bot[0])] + [(shelf_bot[i] + shelf_t, shelf_bot[i + 1]) for i in range(3)] + [(shelf_bot[3] + shelf_t, FASCIA)]
    rep['dims'] = {'x_back': round(XB, 3), 'x_front_lower': round(XL, 3), 'x_front_library': round(XU, 3), 'y': [round(Y0, 3), round(Y1, 3)], 'top': round(ZT, 3)}

    teak = mat_wood(); teak_dk = mat_wood(PFX + 'old teak dark', value=0.40, tint='#97704f')
    brass = mat_brass(); shadow = mat_plain('shadow', '#0b0907', 0.9)
    led = mat_plain('LED strip 2700K', '#ffb46b', 0.4, emission=6.0)
    root = bpy.data.objects.new(PFX + 'Linen library (root)', None); _coll().objects.link(root); root.empty_display_size = 0.2

    # --- carcass (one object)
    A = Acc(); s = 0
    def bx(*a, **k):
        nonlocal s; s += 1; A.box(*a, seed=s, **k)
    bx(teak_dk, XB, XB + BACK, Y0, Y1, 0.001, ZT, grain='z')                      # back panel
    bx(shadow, XB + BACK, XL - 0.06, Y0 + 0.01, Y1 - 0.01, 0.001, PL, grain='y')   # recessed toe kick
    for ya, yb in ((Y0, Y0 + ES), (Y1 - ES, Y1)):                                   # end stiles (scribed to walls)
        bx(teak, XB + BACK, XL, ya, yb, 0.001, LEDGE[0], grain='z', bevel=0.003)
        bx(teak, XB + BACK, XU, ya, yb, LEDGE[1], FASCIA, grain='z', bevel=0.003)
    bx(teak, XB + BACK, XL, inner0, inner1, BOT[0], BOT[1], grain='y', bevel=0.002)  # bottom
    bx(teak, XB + BACK, XL, inner0, inner1, TOP[0], TOP[1], grain='y', bevel=0.002)  # top
    bx(teak, XB + BACK, XL + 0.016, Y0 + 0.002, Y1 - 0.002, LEDGE[0], LEDGE[1], grain='y', bevel=0.004)  # ledge / counter
    for ya, yb in uprights:
        bx(teak, XB + BACK, XL, ya, yb, BOT[1], TOP[0], grain='z', bevel=0.002)      # lower dividers
        bx(teak, XB + BACK, XU, ya, yb, LEDGE[1], FASCIA, grain='z', bevel=0.002)    # library uprights
    for b0, b1 in bays:
        bx(teak, XB + BACK, XL - 0.03, b0, b1, 0.500, 0.520, grain='y', bevel=0.002)  # linen shelf
        for zb in shelf_bot:                                                           # library shelves + front lip
            bx(teak, XB + BACK, XU - 0.006, b0 + 0.001, b1 - 0.001, zb, zb + shelf_t, grain='y', bevel=0.002)
            bx(teak, XU - 0.030, XU - 0.006, b0 + 0.001, b1 - 0.001, zb - 0.016, zb, grain='y', bevel=0.002)
    bx(teak, XB + BACK, XU, Y0 + 0.001, Y1 - 0.001, FASCIA, ZT, grain='y', bevel=0.003)         # fascia / crown box
    bx(teak, XU, XU + 0.018, Y0 + 0.001, Y1 - 0.001, ZT - 0.045, ZT, grain='y', bevel=0.006)    # cornice
    for b0, b1 in bays:                                                                   # brass shelf-pin strips (adjustable)
        for yy in (b0, b1 - 0.002):
            bx(brass, XU - 0.05, XU - 0.042, yy, yy + 0.002, LEDGE[1] + 0.02, FASCIA - 0.02, grain='z')
    carc = A.build(PFX + 'carcass', smooth_angle=35, parent=root)

    # --- doors (inset shaker), middle one ajar
    doors = []
    knob_side = ['N', 'S', 'S']     # A(south): hinge S, knob N ; B: hinge N ; C: hinge N
    for i, (b0, b1) in enumerate(bays):
        y0d, y1d = b0 + 0.003, b1 - 0.003; z0d, z1d = BOT[1] + 0.003, TOP[0] - 0.003; T = 0.022
        D = Acc(); w = y1d - y0d; h = z1d - z0d; fr = 0.065
        # local door coords: x 0..T (front at T), y 0..w, z 0..h
        D.box(teak, 0, T, 0, fr, 0, h, grain='z', bevel=0.002, seed=i * 10 + 1)
        D.box(teak, 0, T, w - fr, w, 0, h, grain='z', bevel=0.002, seed=i * 10 + 2)
        D.box(teak, 0, T, fr, w - fr, 0, fr + 0.01, grain='y', bevel=0.002, seed=i * 10 + 3)
        D.box(teak, 0, T, fr, w - fr, h - fr, h, grain='y', bevel=0.002, seed=i * 10 + 4)
        D.box(teak, 0.004, T - 0.008, fr - 0.002, w - fr + 0.002, fr + 0.008, h - fr + 0.002, grain='z', bevel=0.004, seed=i * 10 + 5)   # recessed panel
        kz = h - 0.12; ky = (w - 0.045) if knob_side[i] == 'N' else 0.045
        D.cyl(brass, 0.007, 0, 0.020, M=_T(T, ky, kz) @ Matrix.Rotation(math.pi / 2, 4, 'Y'), seg=16)
        D.lathe(brass, [(0.0, 0.018), (0.012, 0.019), (0.017, 0.026), (0.016, 0.033), (0.010, 0.037), (0.0, 0.0375)],
                M=_T(T, ky, kz) @ Matrix.Rotation(math.pi / 2, 4, 'Y'), seg=24)
        hinge_y = y0d if knob_side[i] == 'N' else y1d
        Mw = _T(XL - T, y0d, z0d)
        if i == 1:   # ajar: pivot on the front hinge-side corner (north edge)
            ang = math.radians(32)
            piv = Vector((XL, y1d, 0))
            Mw = _T(piv.x, piv.y, 0) @ _Rz(ang) @ _T(-piv.x, -piv.y, 0) @ Mw
        o = D.build(PFX + 'door %s' % 'SMN'[i], smooth_angle=35, parent=root); o.matrix_world = Mw
        doors.append(o)
        # brass butt hinges on the hinge edge (visible knuckle)
        H = Acc()
        for hz in (0.08, h - 0.14):
            H.cyl(brass, 0.0055, hz, hz + 0.06, M=_T(XL, hinge_y, z0d), seg=12)
        H.build(PFX + 'hinges %s' % 'SMN'[i], smooth_angle=60, parent=root)

    # --- folded linens behind the ajar door
    white = mat_plain('linen white', '#ece6da', 0.85, bump=0.25, bump_scale=900)
    ivory = mat_plain('linen ivory', '#ddd2bd', 0.85, bump=0.25, bump_scale=900)
    indigo = mat_plain('linen indigo', '#2b3a5e', 0.8, bump=0.25, bump_scale=900)
    indigo2 = mat_plain('linen indigo light', '#4f6489', 0.8, bump=0.25, bump_scale=900)
    Ln = Acc(); b0, b1 = bays[1]
    for zbase in (BOT[1], 0.520):
        stacks = [(b0 + 0.012, b0 + 0.012 + 0.205, [white, white, ivory, white, white]),
                  (b1 - 0.012 - 0.205, b1 - 0.012, [indigo, indigo2, indigo, white, indigo])]
        if zbase < 0.3: stacks = [(stacks[0][0], stacks[0][1], stacks[1][2]), (stacks[1][0], stacks[1][1], stacks[0][2])]   # indigo on the open side below
        for sy0, sy1, ms in stacks:
            z = zbase + 0.0005
            for k, m in enumerate(ms):
                t = rnd.uniform(0.042, 0.055); dy = rnd.uniform(-0.004, 0.004); dx = rnd.uniform(-0.006, 0.006)
                rz = math.radians(rnd.uniform(-1.2, 1.2)); cx, cy = XB + 0.32 + dx, (sy0 + sy1) / 2 + dy
                M = _T(cx, cy, z) @ _Rz(rz)
                Ln.box(m, -0.17, 0.17, -(sy1 - sy0) / 2 + 0.004, (sy1 - sy0) / 2 - 0.004, 0, t, grain='y', M=M, bevel=0.014, seed=k)
                PLACED.append(('linen', cx, cy, z))
                z += t + 0.0006
    Ln.build(PFX + 'folded linens', smooth_angle=60, parent=root)

    # --- books + brass objects
    palette = ['#6e2f33', '#7a5a2a', '#4f5a44', '#2f4f55', '#2d3550', '#a48a62', '#5b3b2e', '#3b3633', '#8a4b32', '#6a6a48', '#c9b99a', '#53412f']
    cloths = [mat_cloth(c) for c in palette]
    pages = mat_plain('book pages', '#e2d6bd', 0.9, bump=0.3, bump_scale=1500)
    gilt = brass
    Bk = Acc(); Br = Acc()

    def book(y, z, t, h, d, m, lean=0.0, flat=False, xfront=None):
        """y: left (south) face of the book; spine faces +X at xfront. returns nothing. lean: radians (top tilts to -y), pivot bottom-left"""
        # local: u (y) 0..t, v (z) 0..h, w (x) -d..0 (spine at 0)
        if flat:   # lying flat: u along y = h (length), v (z) = t, depth d
            M = _T(xfront, y, z)
            Bk.box(m, -d, 0, 0, h, 0, 0.003, grain='y', M=M); Bk.box(m, -d, 0, 0, h, t - 0.003, t, grain='y', M=M)
            Bk.box(m, -0.004, 0, 0, h, 0.003, t - 0.003, grain='y', M=M)
            Bk.box(pages, -d + 0.003, -0.004, 0.003, h - 0.003, 0.003, t - 0.003, grain='y', M=M)
            if rnd.random() < 0.6: Bk.box(gilt, -0.0005, 0.0003, h * 0.3, h * 0.6, t * 0.35, t * 0.65, grain='y', M=M)
            PLACED.append(('book flat', xfront - d / 2, y + h / 2, z))
            return
        M = _T(xfront, y, z) @ _Rx(lean)
        PLACED.append(('book', xfront - d / 2, y + (0.002 if lean else t / 2), z))
        Bk.box(m, -d, 0, 0, 0.003, 0, h, grain='z', M=M); Bk.box(m, -d, 0, t - 0.003, t, 0, h, grain='z', M=M)
        Bk.box(m, -0.004, 0, 0.003, t - 0.003, 0, h, grain='z', M=M)
        Bk.box(pages, -d + 0.002, -0.004, 0.003, t - 0.003, 0.004, h - 0.004, grain='z', M=M)
        r = rnd.random()
        if r < 0.45:   # label bands
            for zz in (0.12, 0.80) if r < 0.25 else (0.75,):
                Bk.box(gilt if r < 0.2 else cloths[10], -0.0003, 0.0004, 0.004, t - 0.004, h * zz, h * zz + 0.012, grain='y', M=M)

    def bookend(y, z, xf, facing):
        # solid cast-brass block bookend with a stepped top; occupies y .. y+0.022
        M = _T(xf - 0.115, y, z + 0.0005)
        Br.box(brass, 0, 0.10, 0, 0.022, 0, 0.115, grain='z', M=M, bevel=0.003)
        Br.box(brass, 0.01, 0.09, 0.003, 0.019, 0.115, 0.135, grain='z', M=M, bevel=0.003)
        Br.lathe(brass, [(0.0, 0.135), (0.008, 0.135), (0.011, 0.142), (0.0, 0.152)], M=M @ _T(0.05, 0.011, 0), seg=16)
        PLACED.append(('bookend', xf - 0.065, y + 0.011, z + 0.0005))
        return 0.024

    def lota(y, z, x, sc=1.0):
        prof = [(0.0, 0.0), (0.030, 0.0), (0.040, 0.010), (0.058, 0.040), (0.060, 0.060), (0.050, 0.085), (0.026, 0.105), (0.022, 0.118),
                (0.030, 0.126), (0.031, 0.130), (0.024, 0.131), (0.0, 0.128)]
        Br.lathe(brass, [(r * sc, zz * sc) for r, zz in prof], M=_T(x, y, z + 0.0005), seg=40)
        PLACED.append(('lota', x, y, z + 0.0005))

    def trinket(y, z, x):
        Br.box(brass, -0.045, 0.045, -0.035, 0.035, 0, 0.038, grain='x', M=_T(x, y, z + 0.0005), bevel=0.004)
        Br.box(brass, -0.048, 0.048, -0.038, 0.038, 0.038, 0.048, grain='x', M=_T(x, y, z + 0.0005), bevel=0.004)
        Br.lathe(brass, [(0.0, 0.048), (0.008, 0.048), (0.006, 0.056), (0.009, 0.062), (0.0, 0.066)], M=_T(x, y, z + 0.0005), seg=16)
        PLACED.append(('trinket box', x, y, z + 0.0005))

    def books_row(b0, b1, z0, clear, kind, front):
        y = b0 + 0.006; end = b1 - 0.006; zb = z0 + 0.0005
        hmax = min(0.31, clear - 0.03)
        def upright_group(limit):
            nonlocal y
            last = None
            grp_h = rnd.uniform(0.6, 1.0) * hmax
            while True:
                t = rnd.choice([0.018, 0.022, 0.026, 0.030, 0.035, 0.040, 0.048])
                h = max(0.16, min(hmax, grp_h * rnd.uniform(0.82, 1.08)))
                d = min(DU - BACK - 0.03, rnd.uniform(0.13, 0.22) + (h - 0.16) * 0.3)
                if y + t > limit: break
                xf = front - rnd.uniform(0.0, 0.012)
                book(y, zb, t, h, d, rnd.choice(cloths), xfront=xf); last = (y, t, h, d); y += t + rnd.uniform(0.0, 0.0015)
            return last
        def lean_one(last):
            nonlocal y
            if not last: return
            yn, tn, hn, _ = last; t = rnd.choice([0.022, 0.03, 0.036]); h = min(hmax, hn * rnd.uniform(0.85, 1.0))
            d = min(DU - BACK - 0.03, rnd.uniform(0.14, 0.2)); phi = math.radians(rnd.uniform(9, 16))
            zc = min(hn, h * math.cos(phi)) - 0.01; s_ = zc / math.cos(phi); yp = yn + tn + s_ * math.sin(phi) + 0.001
            if yp + t * math.cos(phi) > end: return
            book(yp, zb, t, h, d, rnd.choice(cloths), lean=phi, xfront=front - 0.01)   # +X-rotation about the bottom-left edge tilts the top to -y
            y = yp + t * math.cos(phi) + 0.002
        def flat_stack(width_max):
            nonlocal y
            n = rnd.randint(2, 4); L = min(width_max, rnd.uniform(0.20, 0.26)); zz = zb; ys = y + 0.01
            if ys + L > end: return None
            for k in range(n):
                t = rnd.choice([0.022, 0.028, 0.035, 0.045]); Lk = L - k * rnd.uniform(0.0, 0.02); d = rnd.uniform(0.15, 0.21)
                book(ys + (L - Lk) / 2, zz, t, Lk, d, rnd.choice(cloths), flat=True, xfront=front - 0.012 - rnd.uniform(0, 0.01))
                zz += t + 0.0004
            y = ys + L + 0.01
            return (ys + L / 2, zz)
        span = end - y
        if kind == 'full':
            y += bookend(y, zb, front, +1)
            upright_group(end - 0.03)
            bookend(y + 0.001, zb, front, -1)
        elif kind == 'lean':
            last = upright_group(b0 + span * rnd.uniform(0.55, 0.7))
            lean_one(last)
            if end - y > 0.14: lota(min(end - 0.07, y + 0.075), zb, front - 0.12, rnd.uniform(0.85, 1.0))
        elif kind == 'stack':
            upright_group(b0 + span * rnd.uniform(0.45, 0.55))
            top = flat_stack(end - y - 0.02)
            if top and clear - (top[1] - z0) > 0.09 and rnd.random() < 0.7: trinket(top[0], top[1], front - 0.10)
        elif kind == 'object':
            top = flat_stack(span * 0.6)
            if top and clear - (top[1] - z0) > 0.15: lota(top[0], top[1], front - 0.11, 0.9)
            upright_group(end)
        else:  # 'half'
            upright_group(b0 + span * 0.62)

    layout = [  # rows bottom->top, bays S, M, N
        ['stack', 'object', 'lean'],
        ['full', 'lean', 'stack'],
        ['lean', 'stack', 'full'],
        ['stack', 'full', 'half'],
        ['half', 'object', 'lean'],
    ]
    for ri, (z0, z1) in enumerate(rows):
        for bi, (b0, b1) in enumerate(bays):
            books_row(b0, b1, z0, z1 - z0 - (0.016 if ri < 4 else 0.0), layout[ri][bi], XU - 0.018)
    Bk.build(PFX + 'books', smooth_angle=40, parent=root)
    Br.build(PFX + 'brass objects', smooth_angle=50, parent=root)

    # --- LED strips (2700 K) under each shelf and under the fascia, one area light per bay
    Ld = Acc(); lights = []
    under = shelf_bot + [FASCIA]
    for zb in under:
        for bi, (b0, b1) in enumerate(bays):
            Ld.box(led, XU - 0.046, XU - 0.034, b0 + 0.012, b1 - 0.012, zb - 0.004, zb, grain='y')
            ld = bpy.data.lights.new(PFX + 'shelf LED', 'AREA'); ld.shape = 'RECTANGLE'; ld.size = b1 - b0 - 0.03; ld.size_y = 0.02
            ld.energy = 1.2; ld.color = (1.0, 1.0, 1.0)
            if hasattr(ld, 'use_temperature'): ld.use_temperature = True; ld.temperature = 2700
            else: ld.color = (1.0, 0.63, 0.32)
            try: ld.use_shadow = True
            except Exception: pass
            lo = bpy.data.objects.new(PFX + 'shelf LED %d-%d' % (under.index(zb), bi), ld); _coll().objects.link(lo)
            lo.location = (XU - 0.040, (b0 + b1) / 2, zb - 0.006); lo.rotation_euler = (0, 0, math.pi / 2); lo.parent = root
            lights.append(lo)
    Ld.build(PFX + 'LED strips', parent=root)

    # --- library rail + hook ladder
    Rl = Acc(); RZ = ZT - 0.19; RX = XU + 0.070; RR = 0.0125; ry0, ry1 = Y0 + 0.07, Y1 - 0.07
    Rl.cyl(brass, RR, ry0, ry1, M=_T(RX, 0, RZ) @ Matrix.Rotation(-math.pi / 2, 4, 'X') @ Matrix.Diagonal((1, 1, 1, 1)), seg=24)
    for yy in (ry0, ry1):
        Rl.lathe(brass, [(0.0, -0.002), (0.012, 0.0), (0.018, 0.012), (0.012, 0.026), (0.0, 0.03)],
                 M=_T(RX, yy, RZ) @ Matrix.Rotation(-math.pi / 2 if yy > ry0 else math.pi / 2, 4, 'X'), seg=20)
    for yy in [Y0 + ES / 2] + [(u0 + u1) / 2 for u0, u1 in uprights] + [Y1 - ES / 2]:
        Rl.cyl(brass, 0.006, XU, RX, M=_T(0, yy, RZ) @ Matrix.Rotation(math.pi / 2, 4, 'Y') @ _T(0, 0, 0), seg=12)   # bracket arm (x from XU to RX)
        Rl.cyl(brass, 0.016, XU, XU + 0.008, M=_T(0, yy, RZ) @ Matrix.Rotation(math.pi / 2, 4, 'Y'), seg=20)         # rosette
    rail = Rl.build(PFX + 'library rail', smooth_angle=50, parent=root)
    # fix rail bracket orientation: cyl along local z mapped by Ry(90) -> x; z0/z1 given as x positions already
    # hook ladder parked in front of the north bay
    Lad = Acc(); ztop = RZ + RR + 0.030; xb_top = RX + RR + 0.001; xb_foot = XB + 0.708; SD = 0.045; SW = 0.032
    lw = 0.40; lyc = (bays[2][0] + bays[2][1]) / 2 - 0.02
    def xb_at(z): return xb_top + (xb_foot - xb_top) * (1 - z / ztop)
    for yc in (lyc - lw / 2, lyc + lw / 2):
        y0s, y1s = yc - SW / 2, yc + SW / 2; zb_, zt_ = 0.003, ztop
        vs = [(xb_at(zb_), y0s, zb_), (xb_at(zb_) + SD, y0s, zb_), (xb_at(zt_) + SD, y0s, zt_), (xb_at(zt_), y0s, zt_),
              (xb_at(zb_), y1s, zb_), (xb_at(zb_) + SD, y1s, zb_), (xb_at(zt_) + SD, y1s, zt_), (xb_at(zt_), y1s, zt_)]
        fs = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (3, 7, 6, 2), (0, 4, 7, 3), (1, 2, 6, 5)]
        Lad.mesh(teak, vs, fs, grain='z')
        PLACED.append(('ladder foot', xb_at(0.0) + SD / 2, yc, 0.001))
        Lad.box(shadow, xb_at(0.02) - 0.001, xb_at(0.02) + SD + 0.001, y0s - 0.001, y1s + 0.001, 0.001, 0.003, grain='y')   # rubber foot
        # brass hook over the rail: top bar + drop behind rail
        Lad.box(brass, RX - RR - 0.012, xb_at(ztop - 0.02) + 0.01, yc - 0.006, yc + 0.006, RZ + RR + 0.0008, RZ + RR + 0.012, grain='x', bevel=0.002)
        Lad.box(brass, RX - RR - 0.012, RX - RR - 0.004, yc - 0.006, yc + 0.006, RZ - 0.02, RZ + RR + 0.012, grain='z', bevel=0.002)
    z = 0.28
    while z < ztop - 0.15:
        xc = xb_at(z) + SD / 2
        Lad.cyl(teak, 0.016, lyc - lw / 2 + SW / 2 - 0.004, lyc + lw / 2 - SW / 2 + 0.004, M=_T(xc, 0, z) @ Matrix.Rotation(-math.pi / 2, 4, 'X') @ Matrix.Scale(1, 4), seg=16, grain='z')
        z += 0.27
    ladder = Lad.build(PFX + 'library ladder', smooth_angle=40, parent=root)
    rep['walkway_m'] = round(PX1 - (xb_foot + SD + 0.001), 3)

    # --- skirting from other packages inside our footprint
    for o in list(bpy.data.objects):
        if o.type != 'MESH' or o.name.startswith(PFX) or 'skirt' not in o.name.lower(): continue
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
        xs = [v.x for v in bb]; ys = [v.y for v in bb]
        if min(xs) >= XB - 0.05 and max(xs) <= XL + 0.02 and min(ys) >= Y0 - 0.05 and max(ys) <= Y1 + 0.05 and max(xs) - min(xs) < 0.6:
            rep['removed'].append(o.name); bpy.data.objects.remove(o, do_unlink=True)
        elif max(xs) > XB - 0.02 and min(xs) < XL and max(ys) > Y0 and min(ys) < Y1 and max(xs) < PX1 + 0.5:
            rep['warnings'].append('skirting %r overlaps the linen unit footprint; trim it to x > %.3f' % (o.name, XL))

    bpy.context.view_layer.update()
    rep['created'] = sorted(o.name for o in bpy.data.objects if o.name.startswith(PFX))
    return rep

# ---------------------------------------------------------------- checks
def _bvh(o):
    dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); me = oe.to_mesh()
    bm = bmesh.new(); bm.from_mesh(me); bm.transform(o.matrix_world); t = BVHTree.FromBMesh(bm); oe.to_mesh_clear()
    return t, bm

def check(rep=None, tol=0.01):
    """intersections of our objects with walls / other objects, and floating islands (bottom must be within tol of a support)"""
    out = {'intersections': [], 'floating': []}
    mine = [o for o in bpy.data.objects if o.name.startswith(PFX) and o.type == 'MESH']
    zone = (PX0 - 0.3, PY0 - 0.3, PX1 + 0.3, PY1 + 0.3)
    others = []
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.name.startswith(PFX) or not o.visible_get(): continue
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
        if max(v.x for v in bb) < zone[0] or min(v.x for v in bb) > zone[2] or max(v.y for v in bb) < zone[1] or min(v.y for v in bb) > zone[3]: continue
        others.append(o)
    trees = {o.name: _bvh(o) for o in mine + others}
    def pairs(a, b):
        ta, tb = trees[a.name][0], trees[b.name][0]; return len(ta.overlap(tb))
    for a in mine:
        for b in others:
            n = pairs(a, b)
            if n: out['intersections'].append((a.name, b.name, n))
    # internal: books/linens/brass/ladder vs carcass & doors
    grp = {n: bpy.data.objects.get(PFX + n) for n in ('carcass', 'books', 'brass objects', 'folded linens', 'library ladder', 'library rail', 'door S', 'door M', 'door N')}
    for a, b in (('books', 'carcass'), ('brass objects', 'carcass'), ('folded linens', 'carcass'), ('library ladder', 'carcass'),
                 ('library ladder', 'library rail'), ('books', 'brass objects'), ('door M', 'carcass'), ('door M', 'folded linens'),
                 ('door S', 'carcass'), ('door N', 'carcass'), ('library rail', 'books')):
        if grp[a] and grp[b]:
            n = pairs(grp[a], grp[b])
            if n: out['intersections'].append((grp[a].name, grp[b].name, n))
    # floating: every free-standing item (book, linen, brass object, ladder foot) must have a support within tol below it
    dg = bpy.context.evaluated_depsgraph_get()
    for kind, x, y, z in PLACED:
        hit = bpy.context.scene.ray_cast(dg, Vector((x, y, z - 0.0002)), Vector((0, 0, -1)), distance=tol)
        if not hit[0]: out['floating'].append((kind, round(x, 3), round(y, 3), round(z, 4)))
        else: out.setdefault('supports', {}).setdefault(hit[4].name, 0); out['supports'][hit[4].name] += 1
    for t, bm in trees.values(): bm.free()
    return out

# ---------------------------------------------------------------- CLI
def main(argv):
    if '--' in argv: argv = argv[argv.index('--') + 1:]
    else: argv = argv[1:]
    if len(argv) < 2:
        print('usage: python3 v8_linen.py in.blend out.blend'); return 2
    src, dst = argv[0], argv[1]
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(src))
    rep = apply()
    rep['check'] = check(rep)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(dst), compress=False)
    js = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'v8_linen.json')
    with open(js, 'w') as f: json.dump(rep, f, indent=1)
    print(json.dumps({k: v for k, v in rep.items() if k != 'created'}, indent=1)); print('created', len(rep['created']), 'objects')
    return 0

if __name__ == '__main__':
    sys.exit(main(sys.argv))
