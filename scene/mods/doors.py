"""Everything that sits IN the wall openings of the apartment: doors, windows, vents, sliding doors and the glass balustrades.
(see common.py for the module CONTRACT)

    build_openings(plan, thresholds=True, open_thresholds=True, balustrade=True) -> root      POSITIONAL: the whole apartment, real coordinates
    make_door(name, width=0.80, wall=0.10, hinge=-1, swing=-1, entry=False, head=2.10, threshold='wood')
    make_window(name, width=1.5, height=1.2, lights=None)
    make_vent(name, width=0.55, height=0.45, exterior=1)
    make_sliding_door(name, width=2.0, wall=0.20, height=2.30, park=-1, track=1, exterior=0, sill=True)
    make_balustrade(name, points, height=1.05, base_z=-0.035)
    make_threshold(name, width, wall, kind='wood')
    glass_material() / frosted_glass_material()                                              the shared 'Glass pane' / 'Glass frosted' materials
    surface(slot)                                                                            texture-set id of a manifest slot (or None)

LOCAL FRAME of every opening piece (make_*): origin on the floor (windows/vents: on the sill) at the CENTRE of the opening, on the wall
centre line; X runs along the wall, Y across it, Z up. The wall is not part of the piece. Metres.
Wood is UV-mapped per member (stiles vertical grain, rails horizontal grain, linings along their length) and uses the scanned veneer of the
manifest slots wood_teak / wood_teak_dark when they exist (else teak_veneer / dark_wood from S/assets/tex, else a procedural grain).
"""
import bpy, bmesh, math, os, sys, json, random, hashlib
from mathutils import Vector, Matrix

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path: sys.path.insert(0, _HERE)
from common import col, mat, pbr, add_bump, new_root, thumb, reset_scene, plan_rect, family, tri_count, bounds, P, S, ASSETS

GEN = os.path.join(ASSETS, 'gen', 'doors')

# ------------------------------------------------------------------------------------------------ dimensions (metres)
LINING = 0.040        # jamb / head lining: thickness at the door stop = how far it stands into the opening
REBATE = 0.018        # depth of the rebate the leaf closes into (the lining is LINING - REBATE thick there)
PROUD = 0.006         # the lining stands this much proud of the plaster on both wall faces
LEAF_T = 0.040        # door leaf thickness
LEAF_OFF = 0.008      # open leaf: gap between the opening edge and the back face of the leaf (room for the hinge knuckle)
HINGE_GAP = 0.0085    # open leaf: gap between the lining edge and the hinge edge of the leaf
LEAF_GAP = 0.003      # joint between the closed leaf and the rebate
BACKSET = 0.060       # lever spindle to the free edge of the leaf
HANDLE_Z = 1.00       # lever height above the floor
FRAME_W = 0.050       # sight width of the aluminium window frame / slider stiles and rails
ALU = '#3a332c'       # powder-coated aluminium, warm dark bronze
TRACK = 0.027         # sliding doors: track centre lines at y = +-TRACK
BALCONY_RAILS_PX = ([1182, 1975, 1300, 1981], [1294, 1745, 1300, 1981], [1182, 1745, 1300, 1751])   # last loop of buildWalls() in app.js

# ================================================================================================ surfaces / materials
_MAN = {'mtime': None, 'slots': {}}
def _manifest():
    path = os.path.join(ASSETS, 'manifest_surfaces.json')
    try: mt = os.path.getmtime(path)
    except OSError: mt = None
    if mt != _MAN['mtime']:
        slots = {}
        try:
            d = json.load(open(path))
            for k in ('entries', 'slots', 'surfaces', 'materials'):
                if isinstance(d, dict) and isinstance(d.get(k), (dict, list)): d = d[k]; break
            items = d.items() if isinstance(d, dict) else [((e.get('slot') or e.get('name')), e) for e in d if isinstance(e, dict)]
            for k, v in items:
                if isinstance(v, str): v = {'id': v}
                if not isinstance(v, dict) or not isinstance(k, str): continue
                if v.get('recommended') is False or v.get('verified') is False: continue
                tid = next((v[x] for x in ('id', 'tex', 'tex_id', 'texture') if isinstance(v.get(x), str)), None)
                if tid and (k not in slots or v.get('recommended')): slots[k] = dict(v, id=tid)
        except Exception: slots = {}
        _MAN.update(mtime=mt, slots=slots)
    return _MAN['slots']
def _texmaps(tex_id):
    try:
        maps = json.load(open(os.path.join(ASSETS, 'tex', tex_id, 'maps.json')))
        return {k: v for k, v in maps.items() if isinstance(v, str) and os.path.exists(v)}
    except Exception: return {}
def surface(slot):
    """Poly Haven texture-set id chosen for a surface slot ('wood_teak', 'wood_teak_dark', 'stone_quartz', 'metal_brass', ...) in
    S/assets/manifest_surfaces.json, or None when the manifest, the slot or the downloaded set is missing (callers then fall back)."""
    e = _manifest().get(slot)
    return e['id'] if e and 'Diffuse' in _texmaps(e['id']) else None
_DIMS = {}
def _tile(slot, tex_id, default=1.0):
    """metres covered by one repeat of a texture set: manifest value, else the catalogue's real-world size"""
    e = _manifest().get(slot) or {}
    if e.get('id') == tex_id:
        for k in ('tile_m', 'tile', 'size_m'):
            if isinstance(e.get(k), (int, float)) and e[k] > 0: return float(e[k])
    if not _DIMS:
        try: _DIMS.update({k: v.get('dimensions') for k, v in json.load(open(os.path.join(ASSETS, 'ph_textures.json'))).items()})
        except Exception: pass
        _DIMS['_'] = None
    d = _DIMS.get(tex_id)
    return float(d[0]) / 1000.0 if d and d[0] else default
def _texinfo(tex_id):
    """{'grain': 'U'|'V' (image axis the wood grain runs along), 'mean': linear rgb mean of the diffuse map, 'rough': mean roughness}; cached"""
    maps = _texmaps(tex_id); cache = os.path.join(GEN, 'texinfo.json'); key = '%s:%d' % (tex_id, int(os.path.getmtime(maps['Diffuse'])))
    try: db = json.load(open(cache))
    except Exception: db = {}
    if key in db: return db[key]
    import numpy as np
    def small(path, n):
        im = bpy.data.images.load(path); c = im.copy(); c.scale(n, n); px = np.empty(n * n * 4, np.float32); c.pixels.foreach_get(px)
        bpy.data.images.remove(c)
        if im.users == 0: bpy.data.images.remove(im)
        return px.reshape(n, n, 4)[..., :3]
    px = small(maps['Diffuse'], 128); lin = np.where(px <= 0.04045, px / 12.92, ((px + 0.055) / 1.055) ** 2.4)
    g = px.mean(axis=2); gx = float(np.abs(np.diff(g, axis=1)).mean()); gy = float(np.abs(np.diff(g, axis=0)).mean())
    info = {'grain': 'U' if gx < gy else 'V', 'mean': [float(v) for v in lin.reshape(-1, 3).mean(0)],
            'rough': float(small(maps['Rough'], 64)[..., 0].mean()) if 'Rough' in maps else None}
    db[key] = info
    try:
        os.makedirs(GEN, exist_ok=True); json.dump(db, open(cache, 'w'), indent=1)
    except Exception: pass
    return info

def _nodes(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    return m, m.node_tree
def _math(nt, op, a, b=None, c=None, clamp=False):
    n = nt.nodes.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
    for i, v in enumerate((a, b, c)):
        if v is None: continue
        if isinstance(v, (int, float)): n.inputs[i].default_value = v
        else: nt.links.new(v, n.inputs[i])
    return n.outputs[0]
def _mixrgb(nt, mode, fac, a, b):
    n = nt.nodes.new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = mode
    for sock, v in ((n.inputs[0], fac), (n.inputs[6], a), (n.inputs[7], b)):
        if isinstance(v, (int, float)): sock.default_value = v
        elif isinstance(v, (tuple, list)): sock.default_value = (*v[:3], 1)
        else: nt.links.new(v, sock)
    return n.outputs[2]

def glass_material():
    """THE shared clear glass ('Glass pane'): Mix(Transparent, Glossy 0.02) by a facing-angle Fresnel (0.06 facing -> 0.6 grazing) for camera
    rays only; every other ray (shadow, diffuse, glossy bounces) passes straight through, so it adds no noise, no refraction and no caustics."""
    m = bpy.data.materials.get('Glass pane')
    if m: return m
    m, nt = _nodes('Glass pane')
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial'); lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.5
    lp = nt.nodes.new('ShaderNodeLightPath'); cam = lp.outputs['Is Camera Ray']
    fres = _math(nt, 'MULTIPLY_ADD', _math(nt, 'POWER', lw.outputs['Facing'], 2.4), 0.54, 0.06)
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); nt.links.new(_mixrgb(nt, 'MIX', cam, (1, 1, 1), (0.93, 0.965, 0.95)), tr.inputs['Color'])
    gl = nt.nodes.new('ShaderNodeBsdfGlossy'); gl.distribution = 'GGX'; gl.inputs['Roughness'].default_value = 0.02; gl.inputs['Color'].default_value = (1, 1, 1, 1)
    mx = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(_math(nt, 'MULTIPLY', fres, cam), mx.inputs[0])
    nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(gl.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs['Surface'])
    m.diffuse_color = (0.75, 0.88, 0.92, 0.18); m.roughness = 0.05
    for k, v in (('surface_render_method', 'BLENDED'), ('use_transparent_shadow', True), ('use_backface_culling', False)):
        try: setattr(m, k, v)
        except Exception: pass
    return m
def frosted_glass_material():
    """translucent white acid-etched glass for the vent louvres ('Glass frosted'): glows with the daylight behind it, hides the view"""
    m = bpy.data.materials.get('Glass frosted')
    if m: return m
    m, nt = _nodes('Glass frosted')
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial'); tl = nt.nodes.new('ShaderNodeBsdfTranslucent'); tl.inputs['Color'].default_value = (0.86, 0.9, 0.88, 1)
    df = nt.nodes.new('ShaderNodeBsdfDiffuse'); df.inputs['Color'].default_value = (0.78, 0.83, 0.81, 1)
    m1 = nt.nodes.new('ShaderNodeMixShader'); m1.inputs[0].default_value = 0.32; nt.links.new(tl.outputs[0], m1.inputs[1]); nt.links.new(df.outputs[0], m1.inputs[2])
    gl = nt.nodes.new('ShaderNodeBsdfGlossy'); gl.distribution = 'GGX'; gl.inputs['Roughness'].default_value = 0.24
    lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.5
    m2 = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(_math(nt, 'MULTIPLY_ADD', _math(nt, 'POWER', lw.outputs['Facing'], 2.0), 0.3, 0.05), m2.inputs[0])
    nt.links.new(m1.outputs[0], m2.inputs[1]); nt.links.new(gl.outputs[0], m2.inputs[2]); nt.links.new(m2.outputs[0], out.inputs['Surface'])
    m.diffuse_color = (0.85, 0.9, 0.88, 0.8)
    return m

WOODS = {   # kind: (material name, manifest slot, local fallbacks, target mean colour (sRGB), target roughness, coat weight)
    'teak':    ('Door teak', 'wood_teak', ('teak_veneer', 'oak_veneer_01', 'walnut_veneer'), '#8f5d36', 0.40, 0.10),
    'antique': ('Door teak antique', 'wood_teak_dark', ('dark_wood', 'rosewood_veneer1', 'walnut_veneer'), '#4d2c1a', 0.34, 0.22),
}
def _wood(kind):
    """-> (material, swap_uv). Mesh UVs are metres with the grain along V; swap_uv tells the mesh builder that the scanned grain runs along U."""
    name, slot, local, target, rough, coat = WOODS[kind]
    m = bpy.data.materials.get(name)
    if m: return m, bool(m.get('swap_uv', False))
    tid = surface(slot) or next((t for t in local if 'Diffuse' in _texmaps(t)), None)
    m, nt = _nodes(name); p = P(m); swap = False
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); nt.links.new(tc.outputs['UV'], mp.inputs['Vector'])
    oi = nt.nodes.new('ShaderNodeObjectInfo'); at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'tone'
    hs = nt.nodes.new('ShaderNodeHueSaturation'); nt.links.new(_math(nt, 'MULTIPLY_ADD', oi.outputs['Random'], 0.14, 0.93), hs.inputs['Value'])
    tgt = col(target)
    if tid:
        maps = _texmaps(tid); info = _texinfo(tid); swap = info['grain'] == 'U'; tile = _tile(slot, tid)
        mp.inputs['Scale'].default_value = (1 / tile, 1 / tile, 1)
        def tex(key, cs):
            if key not in maps: return None
            t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(maps[key], check_existing=True); t.image.colorspace_settings.name = cs
            nt.links.new(mp.outputs['Vector'], t.inputs['Vector']); return t
        d = tex('Diffuse', 'sRGB'); nt.links.new(d.outputs['Color'], hs.inputs['Color'])
        tint = [min(2.5, tgt[i] / max(info['mean'][i], 1e-3)) for i in range(3)]
        c = _mixrgb(nt, 'MULTIPLY', 1.0, hs.outputs['Color'], tint)
        r = tex('Rough', 'Non-Color')
        if r and info.get('rough'): nt.links.new(_math(nt, 'MULTIPLY_ADD', r.outputs['Color'], 1.2, rough - 1.2 * info['rough'], clamp=True), p.inputs['Roughness'])
        else: p.inputs['Roughness'].default_value = rough
        n = tex('nor_gl', 'Non-Color')
        if n:
            nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 0.8
            nt.links.new(n.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], p.inputs['Normal'])
    else:   # procedural straight grain: stretched noise along V
        mp.inputs['Scale'].default_value = (38, 1.6, 1)
        n1 = nt.nodes.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = 1.0; n1.inputs['Detail'].default_value = 7; n1.inputs['Distortion'].default_value = 0.6
        nt.links.new(mp.outputs['Vector'], n1.inputs['Vector'])
        ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].position = 0.3; ramp.color_ramp.elements[1].position = 0.72
        ramp.color_ramp.elements[0].color = (*[v * 0.62 for v in tgt], 1); ramp.color_ramp.elements[1].color = (*[min(1, v * 1.35) for v in tgt], 1)
        nt.links.new(n1.outputs[0], ramp.inputs[0]); nt.links.new(ramp.outputs[0], hs.inputs['Color']); c = hs.outputs['Color']
        b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = 0.15; b.inputs['Distance'].default_value = 0.0006
        nt.links.new(n1.outputs[0], b.inputs['Height']); nt.links.new(b.outputs['Normal'], p.inputs['Normal'])
        nt.links.new(_math(nt, 'MULTIPLY_ADD', n1.outputs[0], 0.2, rough - 0.1, clamp=True), p.inputs['Roughness'])
    nt.links.new(_mixrgb(nt, 'MULTIPLY', 1.0, c, at.outputs['Color']), p.inputs['Base Color'])
    for k, v in (('Coat Weight', coat), ('Coat Roughness', 0.22), ('Specular IOR Level', 0.5)):
        if k in p.inputs: p.inputs[k].default_value = v
    m['swap_uv'] = swap; m.diffuse_color = (*tgt, 1)
    return m, swap

def _brass():
    name = 'Brass door hardware'; m = bpy.data.materials.get(name)
    if m: return m
    tid = surface('metal_brass')
    if tid:
        try: return pbr(name, tid, tile=_tile('metal_brass', tid, 0.5))
        except Exception: pass
    m = mat(name, '#c9a04e', rough=0.3, metallic=1.0); nt = m.node_tree; p = P(m)   # satin, lightly aged brass
    tc = nt.nodes.new('ShaderNodeTexCoord'); n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 55; n.inputs['Detail'].default_value = 5
    nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
    nt.links.new(_math(nt, 'MULTIPLY_ADD', n.outputs[0], 0.2, 0.2, clamp=True), p.inputs['Roughness'])
    nt.links.new(_mixrgb(nt, 'MIX', n.outputs[0], col('#b8893a'), col('#d2ab5c')), p.inputs['Base Color'])
    return m
def _alu():
    m = bpy.data.materials.get('Aluminium bronze')
    return m or add_bump(mat('Aluminium bronze', ALU, rough=0.42, metallic=0.35), scale=1400, strength=0.05, distance=0.0002)
def _steel(): return mat('Steel brushed', (0.56, 0.56, 0.58), rough=0.3, metallic=1.0)
def _gasket(): return mat('Glazing gasket', (0.012, 0.012, 0.013), rough=0.7)
def _dark(): return mat('Hardware shadow', (0.008, 0.007, 0.006), rough=0.55)
def _glass_edge(): return mat('Glass edge', '#3f7f6e', rough=0.12, Coat_Weight=0.5)
def _stone():
    name = 'Stone threshold'; m = bpy.data.materials.get(name)
    if m: return m
    tid = surface('stone_quartz')
    if tid:
        try: return pbr(name, tid, tile=_tile('stone_quartz', tid, 1.0))
        except Exception: pass
    return add_bump(mat(name, '#ddd6c9', rough=0.28, Coat_Weight=0.2), scale=420, strength=0.04, distance=0.0002)

# ================================================================================================ geometry kernel
def _round_poly(pts, radii, seg=2):
    """round the corners of a 2D polygon (radii[i] = 0 keeps corner i sharp) -> new point list, same orientation"""
    out = []; n = len(pts)
    for i, p in enumerate(pts):
        r = radii[i] if i < len(radii) else 0; p = Vector(p)
        if r <= 0: out.append((p.x, p.y)); continue
        a = Vector(pts[i - 1]) - p; b = Vector(pts[(i + 1) % n]) - p; la, lb = a.length, b.length; a.normalize(); b.normalize()
        ang = a.angle(b); d = min(r / math.tan(ang / 2), la * 0.45, lb * 0.45); rr = d * math.tan(ang / 2)
        c = p + (a + b).normalized() * (rr / math.sin(ang / 2)); p0 = p + a * d; p1 = p + b * d
        a0 = math.atan2(p0.y - c.y, p0.x - c.x); a1 = math.atan2(p1.y - c.y, p1.x - c.x); da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
        out += [(c.x + rr * math.cos(a0 + da * k / seg), c.y + rr * math.sin(a0 + da * k / seg)) for k in range(seg + 1)]
    return out
def _rrect(n0, n1, q0, q1, r=0.002, seg=2):
    """rounded rectangle profile (CCW) in the (n, q) plane"""
    return _round_poly([(n0, q0), (n1, q0), (n1, q1), (n0, q1)], [r] * 4, seg)

class _Ctx:
    def __init__(self, g, M): self.g, self.M = g, M
    def __enter__(self):
        g = self.g; self.old = (g.M, g.flip); g.M = g.M @ self.M; g.flip = g.M.to_3x3().determinant() < 0
    def __exit__(self, *a): self.g.M, self.g.flip = self.old

class _Geo:
    """Face collector: welds vertices by position, carries a transform stack (mirrors flip the winding automatically), per-corner UVs
    (metres, grain along V) and a per-corner grey 'tone' colour (member-to-member wood variation, darker in recesses), explicit sharp edges,
    and writes a mesh with area-weighted custom normals so bevels shade round while the flats stay flat."""
    def __init__(self, seed=0):
        self.bm = bmesh.new(); self.uv = self.bm.loops.layers.uv.new('UVMap'); self.tone = self.bm.loops.layers.float_color.new('tone')
        self.vmap = {}; self.M = Matrix.Identity(4); self.flip = False; self.sharp = set(); self.rng = random.Random(seed); self.swap = False
    def at(self, M): return _Ctx(self, M)
    def vert(self, p):
        w = self.M @ Vector(p); k = (round(w.x * 1e5), round(w.y * 1e5), round(w.z * 1e5))
        v = self.vmap.get(k)
        if v is None: v = self.vmap[k] = self.bm.verts.new(w)
        return v
    def face(self, pts, mat=0, uvs=None, tone=1.0, sharp=None):
        """pts: 3+ points, counter-clockwise seen from outside (in the current local frame)"""
        vs = [self.vert(p) for p in pts]; n = len(vs); keep = [i for i in range(n) if vs[i] is not vs[i - 1]]
        if len(keep) < 3 or len({vs[i] for i in keep}) < len(keep): return None
        if self.flip: keep.reverse()
        try: f = self.bm.faces.new([vs[i] for i in keep])
        except ValueError: return None
        f.material_index = mat; f.smooth = True
        for l, i in zip(f.loops, keep):
            if uvs: l[self.uv].uv = (uvs[i][1], uvs[i][0]) if self.swap else uvs[i]
            t = tone[i] if isinstance(tone, (list, tuple)) else tone; l[self.tone] = (t, t, t, 1.0)
        for i, j in (sharp or ()):
            e = self.bm.edges.get((vs[i], vs[j])) if vs[i] is not vs[j] else None
            if e: self.sharp.add(e)
        return f
    def _off(self): return (self.rng.uniform(0, 3), self.rng.uniform(0, 3))
    # ---- primitives ------------------------------------------------------------------------------------------------
    def from_bm(self, tmp, mat=0, tone=1.0, grain=None):
        """feed the faces of a temporary bmesh; grain = 'x'|'y'|'z' (local axis the wood grain follows) adds planar wood UVs"""
        ou, ov = self._off(); gi = 'xyz'.index(grain) if grain else None; tmp.normal_update()
        for f in tmp.faces:
            pts = [v.co.copy() for v in f.verts]; uvs = None
            if grain:
                a = max(range(3), key=lambda i: abs(f.normal[i])); b, c = [i for i in range(3) if i != a]
                if b == gi: b, c = c, b
                uvs = [(p[b] + ou, p[c] + ov) for p in pts]
            self.face(pts, mat, uvs, tone)
    def box(self, lo, hi, r=0.0, seg=2, mat=0, tone=1.0, grain=None):
        """axis-aligned box with all edges rounded (r = radius, seg = segments; seg 1 = chamfer)"""
        s = [hi[i] - lo[i] for i in range(3)]; tmp = bmesh.new(); bmesh.ops.create_cube(tmp, size=1.0); bmesh.ops.scale(tmp, vec=s, verts=tmp.verts)
        if r > 0: bmesh.ops.bevel(tmp, geom=list(tmp.edges), offset=min(r, min(s) * 0.45), segments=seg, profile=0.5, affect='EDGES', clamp_overlap=True)
        bmesh.ops.translate(tmp, vec=[(lo[i] + hi[i]) / 2 for i in range(3)], verts=tmp.verts); self.from_bm(tmp, mat, tone, grain); tmp.free()
    def lathe(self, prof, seg=16, mat=0, tone=1.0, rfun=None):
        """revolve [(r, h)] about local Z; the profile runs bottom -> top along the outside (r = 0 points close the solid)"""
        ring = lambda r, h: [(r * (rfun(k / seg) if rfun else 1) * math.cos(2 * math.pi * k / seg), r * (rfun(k / seg) if rfun else 1) * math.sin(2 * math.pi * k / seg), h) for k in range(seg)]
        R = [ring(r, h) for r, h in prof]
        for i in range(len(R) - 1):
            for k in range(seg):
                k1 = (k + 1) % seg; self.face([R[i][k], R[i][k1], R[i + 1][k1], R[i + 1][k]], mat, None, tone)
    def tube(self, pts, radii, seg=10, mat=0, tone=1.0, squash=1.0):
        """round tube along a 3D polyline with a radius per point (0 closes an end); squash flattens the section along its binormal"""
        pts = [Vector(p) for p in pts]; n = len(pts); tans = [(pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized() for i in range(n)]
        ref = Vector((0, 0, 1)) if abs(tans[0].z) < 0.9 else Vector((1, 0, 0)); nrm = (ref - tans[0] * ref.dot(tans[0])).normalized(); R = []
        for i in range(n):
            t = tans[i]
            if i: nrm = tans[i - 1].rotation_difference(t) @ nrm; nrm = (nrm - t * nrm.dot(t)).normalized()
            b = t.cross(nrm); R.append([pts[i] + (nrm * math.cos(2 * math.pi * k / seg) + b * (squash * math.sin(2 * math.pi * k / seg))) * radii[i] for k in range(seg)])
        for i in range(n - 1):
            for k in range(seg):
                k1 = (k + 1) % seg; self.face([R[i][k], R[i][k1], R[i + 1][k1], R[i + 1][k]], mat, None, tone)
        if radii[0] > 1e-6: self.face(R[0][::-1], mat, None, tone)
        if radii[-1] > 1e-6: self.face(R[-1], mat, None, tone)
    def sweep(self, path, prof, closed=False, mat=0, tone=1.0, wood=False, caps=True):
        """mitred sweep of a closed profile [(n, q)] (CCW; n = offset to the RIGHT of the travel direction, q = local y) along a polyline
        [(x, z)] in the local XZ plane. A rectangle walked clockwise (up the left side first) has n pointing inwards."""
        Pp = [Vector(p) for p in path]; n = len(Pp); ns = n if closed else n - 1; m = len(prof)
        dirs = [(Pp[(i + 1) % n] - Pp[i]).normalized() for i in range(ns)]; right = lambda d: Vector((d.y, -d.x))
        per = [0.0]
        for j in range(m): per.append(per[-1] + (Vector(prof[(j + 1) % m]) - Vector(prof[j])).length)
        mit, turn = [], []
        for i in range(n):
            d0 = dirs[(i - 1) % ns] if (closed or i > 0) else dirs[0]; d1 = dirs[i % ns] if (closed or i < ns) else dirs[-1]
            n0, n1 = right(d0), right(d1); mit.append((n0 + n1) / (1.0 + n0.dot(n1))); turn.append(d0.dot(d1) < 0.996)
        S_ = lambda i, j: (Pp[i].x + prof[j][0] * mit[i].x, prof[j][1], Pp[i].y + prof[j][0] * mit[i].y)
        for i in range(ns):
            i2 = (i + 1) % n; d = dirs[i]; ln = (Pp[i2] - Pp[i]).length; ou, ov = self._off(); tn = tone[i] if isinstance(tone, (list, tuple)) else tone
            for j in range(m):
                j2 = (j + 1) % m; uvs = None
                if wood:
                    va, vb = prof[j][0] * mit[i].dot(d), ln + prof[j][0] * mit[i2].dot(d); vc, vd = prof[j2][0] * mit[i].dot(d), ln + prof[j2][0] * mit[i2].dot(d)
                    uvs = [(per[j] + ou, va + ov), (per[j + 1] + ou, vc + ov), (per[j + 1] + ou, vd + ov), (per[j] + ou, vb + ov)]
                self.face([S_(i, j), S_(i, j2), S_(i2, j2), S_(i2, j)], mat, uvs, tn, sharp=[p for p, t in (((0, 1), turn[i]), ((2, 3), turn[i2])) if t])
        if caps and not closed:
            self.face([S_(0, j) for j in range(m)][::-1], mat, None, tone[0] if isinstance(tone, (list, tuple)) else tone)
            self.face([S_(n - 1, j) for j in range(m)], mat, None, tone[-1] if isinstance(tone, (list, tuple)) else tone)
    def rect_loft(self, x0, z0, x1, z1, prof, y=0.0, mat=0, uv=None, tone=1.0, ao=None, cap=False, sides=None, cuts=None):
        """concentric rectangular loops in the local XZ plane facing -Y: prof = [(inset, depth)] from the outer loop inwards (depth = +Y).
        uv: 'along' (grain follows each side, mitred), 'planar' (vertical grain) or None; ao: tone multiplier per profile point;
        sides: tone multiplier per side (bottom, right, top, left); cap closes the innermost loop; cuts = (xs, zs): extra split lines so the
        strips share their edges with a neighbouring grid of faces (no T-junctions -> smooth shading across)."""
        C = lambda j: [(x0 + prof[j][0], y + prof[j][1], z0 + prof[j][0]), (x1 - prof[j][0], y + prof[j][1], z0 + prof[j][0]),
                       (x1 - prof[j][0], y + prof[j][1], z1 - prof[j][0]), (x0 + prof[j][0], y + prof[j][1], z1 - prof[j][0])]
        per = [0.0]
        for j in range(len(prof) - 1): per.append(per[-1] + math.hypot(prof[j + 1][0] - prof[j][0], prof[j + 1][1] - prof[j][1]))
        ao = ao or [1.0] * len(prof); pu, pv = self._off()
        def at(pnt, ax, c): q = list(pnt); q[ax] = c; return tuple(q)
        for k in range(4):
            k1 = (k + 1) % 4; ou, ov = self._off(); st = tone * (sides[k] if sides else 1.0); ax = 0 if k % 2 == 0 else 2
            for j in range(len(prof) - 1):
                a, b = C(j), C(j + 1); cs = []
                if cuts:
                    lo = max(min(a[k][ax], a[k1][ax]), min(b[k][ax], b[k1][ax])) + 2e-5; hi = min(max(a[k][ax], a[k1][ax]), max(b[k][ax], b[k1][ax])) - 2e-5
                    cs = sorted((c for c in cuts[0 if ax == 0 else 1] if lo < c < hi), reverse=a[k][ax] > a[k1][ax])
                outer = [a[k]] + [at(a[k], ax, c) for c in cs] + [a[k1]]; inner = [b[k]] + [at(b[k], ax, c) for c in cs] + [b[k1]]
                for s in range(len(outer) - 1):
                    q = [outer[s], outer[s + 1], inner[s + 1], inner[s]]; uvs = None
                    if uv == 'along': uvs = [(per[j] + ou, q[0][ax] + ov), (per[j] + ou, q[1][ax] + ov), (per[j + 1] + ou, q[2][ax] + ov), (per[j + 1] + ou, q[3][ax] + ov)]
                    elif uv == 'planar': uvs = [(p[0] + pu, p[2] + pv) for p in q]
                    self.face(q, mat, uvs, [st * ao[j], st * ao[j], st * ao[j + 1], st * ao[j + 1]], sharp=([(3, 0)] if s == 0 else []) + ([(1, 2)] if s == len(outer) - 2 else []))
        if cap:
            q = C(len(prof) - 1); self.face(q, mat, [(p[0] + pu, p[2] + pv) for p in q] if uv else None, tone * ao[-1])
    # ---- output ----------------------------------------------------------------------------------------------------
    def mesh(self, name, materials, angle=38.0):
        bm = self.bm; bm.normal_update(); lim = math.radians(angle)
        for e in bm.edges:
            if len(e.link_faces) == 2 and (e in self.sharp or e.calc_face_angle(0.0) > lim): e.smooth = False
        bm.verts.index_update(); bm.faces.index_update(); nor = {}
        for v in bm.verts:   # area-weighted normal per smooth fan
            fs = list(v.link_faces)
            if not fs: continue
            grp = {f: f for f in fs}
            def find(f):
                while grp[f] is not f: f = grp[f]
                return f
            for e in v.link_edges:
                if e.smooth and len(e.link_faces) == 2: grp[find(e.link_faces[0])] = find(e.link_faces[1])
            acc = {}
            for f in fs: r = find(f); acc[r] = acc.get(r, Vector((0, 0, 0))) + f.normal * f.calc_area()
            for f in fs: nor[(f.index, v.index)] = acc[find(f)].normalized() if acc[find(f)].length > 1e-12 else f.normal.copy()
        me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
        for m in materials: me.materials.append(m)
        ln = [nor[(p.index, me.loops[li].vertex_index)] for p in me.polygons for li in p.loop_indices]
        try: me.normals_split_custom_set(ln)
        except Exception: pass
        me.update(); return me

def _mesh(key, build):
    """get-or-build a mesh datablock for a parameter key, so identical parts share their mesh data"""
    name = key[0] + '.' + hashlib.md5(repr(key).encode()).hexdigest()[:10]; me = bpy.data.meshes.get(name)
    if me is None or me.get('dw_key') != repr(key):
        me = build(name); me.name = name; me['dw_key'] = repr(key)
    return me
def _seed(key): return int(hashlib.md5(repr(key).encode()).hexdigest()[:8], 16)
def _obj(name, me, parent, M=None):
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.parent = parent
    if M is not None: o.matrix_basis = M
    return o
def _T(x=0.0, y=0.0, z=0.0, rz=0.0): return Matrix.Translation((x, y, z)) @ Matrix.Rotation(rz, 4, 'Z')
_MIRX = Matrix.Diagonal((-1, 1, 1, 1)); _MIRY = Matrix.Diagonal((1, -1, 1, 1))

# ================================================================================================ door leaf
def _leaf_layout(W, H, style):
    """frame-and-panel layout -> dict(xs, zs cut lines (without the edge roundover), panels [(x0, z0, x1, z1)], stile, rails, muntins)"""
    if style == 'chettinad':            # grid of small square panels: 3 columns, as many rows as keep them square
        ws, top, bot, mw = 0.105, 0.110, 0.200, 0.050; ncol = 3
        pw = (W - 2 * ws - (ncol - 1) * mw) / ncol; nrow = max(2, round((H - top - bot + mw) / (pw + mw))); ph = (H - top - bot - (nrow - 1) * mw) / nrow
        cols = [(ws + i * (pw + mw), ws + i * (pw + mw) + pw) for i in range(ncol)]; rows = [(bot + j * (ph + mw), bot + j * (ph + mw) + ph) for j in range(nrow)]
    else:                               # two panels: tall upper, shorter lower, lock rail behind the handle
        ws = min(0.100, max(0.078, W * 0.135)); top, bot = 0.100, 0.200; lock = (HANDLE_Z - 0.115, HANDLE_Z + 0.035)
        cols = [(ws, W - ws)]; rows = [(bot, lock[0]), (lock[1], H - top)]
    return dict(ws=ws, cols=cols, rows=rows, panels=[(c[0], r[0], c[1], r[1]) for r in rows for c in cols])

_STICK = {  # bevelled sticking around a panel: [(inset, depth)], and the fake-AO tone per point
    'panel2':    ([(0, 0), (0.0018, 0.0006), (0.0040, 0.0021), (0.0100, 0.0086), (0.0120, 0.0103), (0.0130, 0.0110)], [1.0, 1.0, 0.97, 0.82, 0.66, 0.55]),
    'chettinad': ([(0, 0), (0.0018, 0.0007), (0.0042, 0.0030), (0.0108, 0.0100), (0.0124, 0.0113), (0.0134, 0.0120)], [1.0, 1.0, 0.95, 0.72, 0.52, 0.42]),
}
def _field(style, w, h):
    """the panel inside the sticking: flat margin, then the raised field -> ([(inset, depth)], ao)"""
    if style == 'chettinad':            # shallow pyramid with a flat square top (raised square panel)
        d0 = _STICK[style][0][-1][1]; half = min(w, h) / 2; top = half * 0.30
        return ([(0, d0), (0.011, d0), (0.0125, d0 - 0.0008), (half - top - 0.002, 0.0028), (half - top, 0.0020)], [0.42, 0.62, 0.74, 0.98, 1.0])
    d0 = _STICK[style][0][-1][1]
    return ([(0, d0), (0.021, d0), (0.0228, d0 - 0.0007), (0.0460, 0.0052), (0.0485, 0.0045)], [0.55, 0.86, 0.92, 1.0, 1.0])

def _leaf_mesh(W, H, style, kind):
    """door leaf, local frame: hinge edge at x = 0, free edge at x = W, thickness centred on y = 0, bottom at z = 0. Both faces identical."""
    key = ('DoorLeaf', round(W, 4), round(H, 4), style, kind)
    def build(name):
        wood, swap = _wood(kind); g = _Geo(_seed(key)); g.swap = swap; rng = g.rng; L = _leaf_layout(W, H, style); r = 0.0025; yf = -LEAF_T / 2
        ws = L['ws']; tn = lambda: rng.uniform(0.88, 1.07)
        xs = sorted({r, W - r, ws, W - ws} | {v for c in L['cols'] for v in c}); zs = sorted({r, H - r} | {v for rw in L['rows'] for v in rw})
        memb = {}
        def member(xm, zm):
            """which board a grid cell belongs to -> (key, grain) or None inside a panel"""
            if xm < ws: return ('stile', 0), 'V'
            if xm > W - ws: return ('stile', 1), 'V'
            row = next((j for j, (a, b) in enumerate(L['rows']) if a < zm < b), None)
            if row is None: return ('rail', sum(1 for a, b in L['rows'] if b <= zm)), 'H'
            if any(a < xm < b for a, b in L['cols']): return None
            return ('muntin', row, sum(1 for a, b in L['cols'] if b <= xm)), 'V'
        def info(k):
            if k not in memb: memb[k] = (tn(), rng.uniform(0, 3), rng.uniform(0, 3))
            return memb[k]
        ptone = [tn() for _ in L['panels']]; rails_n = len(L['rows'])
        arc = [(r * (1 - math.sin(a)), r * (1 - math.cos(a))) for a in (math.pi / 2, math.pi / 3, math.pi / 6, 0.0)]
        stick, stick_ao = _STICK[style]
        def side():
            g.rect_loft(0, 0, W, H, arc, y=yf, mat=0, uv='along', sides=[info(('rail', 0))[0], info(('stile', 1))[0], info(('rail', rails_n))[0], info(('stile', 0))[0]], cuts=(xs[1:-1], zs[1:-1]))
            for i in range(len(xs) - 1):
                for j in range(len(zs) - 1):
                    x0, x1, z0, z1 = xs[i], xs[i + 1], zs[j], zs[j + 1]; mk = member((x0 + x1) / 2, (z0 + z1) / 2)
                    if mk is None: continue
                    t, ou, ov = info(mk[0]); q = [(x0, yf, z0), (x1, yf, z0), (x1, yf, z1), (x0, yf, z1)]
                    g.face(q, 0, [((p[0] + ou, p[2] + ov) if mk[1] == 'V' else (p[2] + ou, p[0] + ov)) for p in q], t)
            for (x0, z0, x1, z1), pt in zip(L['panels'], ptone):
                g.rect_loft(x0, z0, x1, z1, stick, y=yf, uv='along', tone=0.97, ao=stick_ao)
                i5 = stick[-1][0]; fp, fao = _field(style, x1 - x0 - 2 * i5, z1 - z0 - 2 * i5)
                g.rect_loft(x0 + i5, z0 + i5, x1 - i5, z1 - i5, fp, y=yf, uv='planar', tone=pt, ao=fao, cap=True)
        side()
        with g.at(_MIRY): side()
        y0, y1 = yf + r, -yf - r; ou, ov = g._off()      # edge band (hinge edge, free edge, bottom, top), split like the faces it meets
        xc = [0.0] + xs[1:-1] + [W]; zc = [0.0] + zs[1:-1] + [H]; t0, t1 = info(('stile', 0))[0], info(('stile', 1))[0]
        for i in range(len(zc) - 1):
            za, zb = zc[i], zc[i + 1]
            for q, t in (([(0, y0, za), (0, y0, zb), (0, y1, zb), (0, y1, za)], t0), ([(W, y0, za), (W, y1, za), (W, y1, zb), (W, y0, zb)], t1)):
                g.face(q, 0, [(p[1] + ou, p[2] + ov) for p in q], t)
        for i in range(len(xc) - 1):
            xa, xb = xc[i], xc[i + 1]
            for q in ([(xa, y0, 0), (xa, y1, 0), (xb, y1, 0), (xb, y0, 0)], [(xa, y0, H), (xb, y0, H), (xb, y1, H), (xa, y1, H)]):
                g.face(q, 0, [(p[1] + ou, p[0] + ov) for p in q], 0.95)
        return g.mesh(name, [wood])
    return _mesh(key, build)

# ================================================================================================ door hardware
def _hemi(p, t, r, steps=3):
    """stations that close a tube of radius r with a dome beyond point p in direction t -> ([points], [radii])"""
    p, t = Vector(p), Vector(t).normalized(); a = [math.pi / 2 * k / steps for k in range(1, steps + 1)]
    return [p + t * (r * math.sin(x)) for x in a], [max(r * math.cos(x), 0.0) for x in a]
def _lever_mesh():
    """lever on a round rose + keyhole escutcheon on BOTH faces of a 40 mm leaf, and the latch forend on the free edge.
    Local frame: spindle axis = Y through the origin, levers point to -X (towards the hinges), free edge of the leaf at x = +BACKSET."""
    key = ('DoorLever', LEAF_T, BACKSET)
    def build(name):
        g = _Geo(7); yf = LEAF_T / 2
        def face_set():     # built on the -Y face, looking at it: lathe axis Z -> -Y
            with g.at(Matrix.Translation((0, -yf, 0)) @ Matrix.Rotation(math.radians(90), 4, 'X')):
                g.lathe([(0.0262, 0), (0.0262, 0.0042), (0.0250, 0.0066), (0.0225, 0.0078), (0.0140, 0.0084), (0.0122, 0.0100), (0.0118, 0.0140), (0, 0.0140)], seg=20)
                with g.at(Matrix.Translation((0, -0.072, 0))):       # escutcheon 72 mm below the spindle (local y of the lathe frame = -Z world)
                    g.lathe([(0.0235, 0), (0.0235, 0.0036), (0.0224, 0.0058), (0.0200, 0.0066), (0.0102, 0.0070), (0.0096, 0.0086), (0, 0.0086)], seg=16)
                    g.box((-0.0014, -0.0050, 0.0086), (0.0014, 0.0050, 0.0089), mat=1)
                    g.lathe([(0, 0.0086), (0.0030, 0.0086), (0.0030, 0.0089), (0, 0.0089)], seg=8, mat=1)
            rn, bend = 0.0092, 0.016; y0 = -yf - 0.012; yb = -yf - 0.046          # neck out of the rose, quarter bend, grip towards -X
            pts = [(0, y0, 0), (0, yb + bend, 0)] + [(-bend * (1 - math.cos(a)), yb + bend * (1 - math.sin(a)), 0) for a in (math.radians(v) for v in (22.5, 45, 67.5, 90))]
            pts += [(-0.050, yb, 0), (-0.090, yb, 0.0005), (-0.122, yb, 0.0008)]; rad = [rn, rn, rn, rn, rn, rn, 0.0088, 0.0084, 0.0082]
            hp, hr = _hemi(pts[-1], (-1, 0, 0), rad[-1]); g.tube(pts + hp, rad + hr, seg=10, squash=1.0)
        face_set()
        with g.at(_MIRY): face_set()
        x = BACKSET                                                              # latch forend on the free edge
        g.box((x, -0.0115, -0.105), (x + 0.0010, 0.0115, 0.055), r=0.0004, seg=1)
        g.box((x + 0.0008, -0.0070, -0.0125), (x + 0.0120, 0.0070, 0.0125), r=0.0030, seg=2)
        g.box((x + 0.0008, -0.0062, -0.0860), (x + 0.0016, 0.0062, -0.0580), r=0.0003, seg=1)
        return g.mesh(name, [_brass(), _dark()])
    return _mesh(key, build)
def _hinge_mesh(mirror, scale=1.0):
    """brass butt hinge seen on an open door: knuckle with finials and the two plates in the gap between leaf and lining.
    Local frame: knuckle axis = Z through the origin (centre height), the leaf lies on the +X side (back face at x = +7 mm) and swings to +Y."""
    key = ('DoorHinge', bool(mirror), round(scale, 3))
    def build(name):
        g = _Geo(11); r = 0.0065 * scale; h = 0.050 * scale; gr = 0.0057 * scale
        with g.at(_MIRX if mirror else Matrix.Identity(4)):
            prof = [(0, -h - 0.0072), (0.0034, -h - 0.0062), (0.0046, -h - 0.0034), (0.0040, -h - 0.0012), (r, -h)]
            for zc in (-h / 3, h / 3): prof += [(r, zc - 0.0007), (gr, zc), (r, zc + 0.0007)]
            prof += [(r, h), (0.0040, h + 0.0012), (0.0046, h + 0.0034), (0.0034, h + 0.0062), (0, h + 0.0072)]
            g.lathe(prof, seg=10)
            g.box((0.0, 0.0002, -h), (0.0390, 0.0017, h), r=0.0003, seg=1)       # plate let into the hinge edge of the leaf
            g.box((0.0, -0.0072, -h), (0.0200, -0.0055, h), r=0.0003, seg=1)     # plate on the lining
        return g.mesh(name, [_brass(), _dark()])
    return _mesh(key, build)
def _entry_hardware_mesh(W, H):
    """Chettinad entry door: domed brass studs on the frame grid, a ring pull on a petalled rose and a keyhole escutcheon, both faces.
    Same local frame as the leaf."""
    key = ('EntryBrass', round(W, 4), round(H, 4))
    def build(name):
        g = _Geo(23); L = _leaf_layout(W, H, 'chettinad'); yf = LEAF_T / 2; cols, rows, ws = L['cols'], L['rows'], L['ws']
        mx = [(cols[i][1] + cols[i + 1][0]) / 2 for i in range(len(cols) - 1)]; rz = [(rows[j][1] + rows[j + 1][0]) / 2 for j in range(len(rows) - 1)]
        zr = (rows[len(rows) // 2][0] + rows[len(rows) // 2][1]) / 2          # ring pull: on the lock stile, level with the middle panel row
        xr = W - ws / 2; ze = zr - 0.258                                        # lock: one grid pitch lower, between two studs
        stud = [(0, 0), (0.0165, 0), (0.0165, 0.0010), (0.0138, 0.0018), (0.0128, 0.0034), (0.0108, 0.0066), (0.0068, 0.0090), (0.0030, 0.0100), (0, 0.0102)]
        def face_set():
            to_face = Matrix.Translation((0, -yf, 0)) @ Matrix.Rotation(math.radians(90), 4, 'X')      # lathe Z -> -Y, lathe y -> -Z
            for x in [ws / 2] + mx + [W - ws / 2]:
                for z in rz + ([rows[0][0] - 0.05, rows[-1][1] + 0.055] if x in mx else []):
                    with g.at(Matrix.Translation((x, 0, z)) @ to_face): g.lathe(stud, seg=10)
            with g.at(Matrix.Translation((xr, 0, zr + 0.030)) @ to_face):
                petal = lambda u: 1.0 + 0.085 * math.cos(2 * math.pi * 8 * u)
                g.lathe([(0, 0), (0.0370, 0), (0.0370, 0.0016), (0.0340, 0.0030), (0.0250, 0.0042), (0.0170, 0.0075), (0.0100, 0.0092), (0, 0.0096)], seg=32, rfun=petal)
                g.lathe([(0.0085, 0.0080), (0.0085, 0.0135), (0.0070, 0.0165), (0.0040, 0.0182), (0, 0.0186)], seg=12)     # boss the ring hangs from
            R, rr = 0.0420, 0.0048; zt = zr + 0.030                               # ring: hangs from the boss, its bottom rests on the door
            off = lambda z: 0.0055 + (0.0135 - 0.0055) * (z - (zt - 2 * R)) / (2 * R)     # stand-off from the face, top -> bottom
            ring = [(xr + R * math.sin(2 * math.pi * k / 24), zt - R + R * math.cos(2 * math.pi * k / 24)) for k in range(24)]
            g.tube([(x, -yf - off(z), z) for x, z in ring + ring[:1]], [rr] * 25, seg=8)
            with g.at(Matrix.Translation((xr, 0, ze)) @ to_face):               # keyhole escutcheon
                g.lathe([(0, 0), (0.0200, 0), (0.0200, 0.0022), (0.0180, 0.0036), (0.0090, 0.0044), (0, 0.0046)], seg=20, rfun=lambda u: 1.0)
                g.lathe([(0, 0.0046), (0.0036, 0.0046), (0.0036, 0.0049), (0, 0.0049)], seg=8, mat=1)
                g.box((-0.0015, 0.0, 0.0046), (0.0015, 0.0085, 0.0049), mat=1)
        face_set()
        with g.at(_MIRY): face_set()
        x = W                                                                    # mortise lock forend with latch and deadbolt
        g.box((x, -0.0125, ze - 0.105), (x + 0.0010, 0.0125, ze + 0.105), r=0.0004, seg=1)
        g.box((x + 0.0008, -0.0075, ze + 0.030), (x + 0.0125, 0.0075, ze + 0.060), r=0.0030, seg=2)
        g.box((x + 0.0008, -0.0070, ze - 0.055), (x + 0.0018, 0.0070, ze - 0.005), r=0.0003, seg=1)
        return g.mesh(name, [_brass(), _dark()])
    return _mesh(key, build)

# ================================================================================================ door lining, threshold
def _lining_mesh(L, T, head, swing, hinge, kind):
    """rebated jamb + head lining through the wall thickness (mitred at the head), with the brass strike plate on the latch jamb.
    Opening-local frame; swing = +-1: side (y) the leaf opens to = side of the rebate; hinge = +-1: end (x) the leaf hangs on."""
    key = ('DoorLining', round(L, 4), round(T, 4), round(head, 4), swing, hinge, kind)
    def build(name):
        wood, swap = _wood(kind); g = _Geo(_seed(key)); g.swap = swap; h = T / 2 + PROUD; rw = LEAF_T + LEAF_GAP
        prof = _round_poly([(0, -h), (LINING, -h), (LINING, h - rw), (LINING - REBATE, h - rw), (LINING - REBATE, h), (0, h)], [0.0015, 0.003, 0.0025, 0, 0.003, 0.0015], 2)
        with g.at(Matrix.Diagonal((1, swing, 1, 1))):
            g.sweep([(-L / 2, 0), (-L / 2, head), (L / 2, head), (L / 2, 0)], prof, mat=0, wood=True, tone=[g.rng.uniform(0.9, 1.05) for _ in range(3)])
            xs = -hinge * (L / 2 - (LINING - REBATE)); qc = h - LEAF_T / 2        # strike plate in the rebate of the latch jamb
            xa, xb = sorted((xs, xs + hinge * 0.0011)); g.box((xa, qc - 0.0125, HANDLE_Z - 0.036), (xb, qc + 0.0125, HANDLE_Z + 0.036), r=0.0004, seg=1, mat=1)
            xa, xb = sorted((xs + hinge * 0.0009, xs + hinge * 0.0014)); g.box((xa, qc - 0.0070, HANDLE_Z - 0.0150), (xb, qc + 0.0050, HANDLE_Z + 0.0150), mat=2)
        return g.mesh(name, [wood, _brass(), _dark()])
    return _mesh(key, build)
def _threshold_mesh(L, T, kind, lip=0.0, top=0.004, bottom=-0.016):
    """flush floor strip that closes the gap in the finished floor under an opening (wood: grain across the doorway; or stone).
    lip: extra projection past the +Y wall face (nosing of a slider sill on the outdoor side)."""
    key = ('Threshold', round(L, 4), round(T, 4), kind, round(lip, 4), round(top, 4), round(bottom, 4))
    def build(name):
        g = _Geo(_seed(key)); h = T / 2 + PROUD
        if kind == 'stone': m = _stone()
        else: m, g.swap = _wood(kind)
        g.box((-L / 2, -h, bottom), (L / 2, h + lip, top), r=0.0022, seg=2, grain=None if kind == 'stone' else 'x', tone=g.rng.uniform(0.9, 1.0))
        return g.mesh(name, [m])
    return _mesh(key, build)
def make_threshold(name, width, wall, kind='wood'):
    """floor strip through an opening without a door (kind: 'wood' | 'antique' | 'stone'); opening-local frame"""
    root = new_root(name); _obj(name + ' threshold', _threshold_mesh(width, wall, 'teak' if kind == 'wood' else kind), root)
    root['dims'] = (width, wall + 2 * PROUD, 0.004); return root

def make_door(name, width=0.80, wall=0.10, hinge=-1, swing=-1, entry=False, head=2.10, threshold='wood'):
    """Hinged door in an opening `width` wide through a wall `wall` thick: rebated 4 cm teak lining on both jambs and the head, and the leaf
    (4 cm, frame-and-panel) standing OPEN at 90 degrees just outside the wall face.
      hinge = -1 | +1   end of the opening (local x) the leaf hangs on
      swing = -1 | +1   side of the wall (local y) the leaf opens to
      entry             the Chettinad main door: antique dark teak, grid of raised square panels, brass studs, ring pull
      threshold         'wood' | 'stone' | None: flush floor strip through the wall thickness
    Local frame: origin on the floor at the centre of the opening on the wall centre line, X along the wall, Y across.
    Clear width left in the opening: width - 0.088 (2 x 4 cm lining; the open leaf stays within 4.8 cm of the hinge-side opening edge)."""
    root = new_root(name); kind = 'antique' if entry else 'teak'; style = 'chettinad' if entry else 'panel2'
    _obj(name + ' lining', _lining_mesh(width, wall, head, swing, hinge, kind), root)
    W = width - 2 * (LINING - REBATE) - 2 * LEAF_GAP; z0 = 0.007; H = head - (LINING - REBATE) - LEAF_GAP - z0
    xc = hinge * (width / 2 - LEAF_OFF - LEAF_T / 2); yh = swing * (wall / 2 + PROUD + HINGE_GAP)
    M = _T(xc, yh, z0, swing * math.pi / 2)                                      # leaf local +X (hinge edge -> free edge) -> the swing direction
    _obj(name + ' leaf', _leaf_mesh(W, H, style, kind), root, M)
    if entry: _obj(name + ' brass', _entry_hardware_mesh(W, H), root, M)
    else: _obj(name + ' handle', _lever_mesh(), root, M @ Matrix.Translation((W - BACKSET, 0, HANDLE_Z - z0)))
    xk = hinge * (width / 2 - LEAF_OFF + 0.007); yk = swing * (wall / 2 + PROUD + 0.007); hs = 1.25 if entry else 1.0
    for i, z in enumerate((0.24, (head - 0.02) / 2, head - 0.02 - 0.24)):
        _obj(name + ' hinge %d' % (i + 1), _hinge_mesh(hinge * swing > 0, hs), root, _T(xk, yk, z, 0.0 if swing > 0 else math.pi))
    if threshold: _obj(name + ' threshold', _threshold_mesh(width, wall, 'stone' if threshold == 'stone' else kind), root)
    root['dims'] = (width, wall + 2 * PROUD + W, head); root['leaf_width'] = W; root['clear_width'] = width - LINING - (LEAF_OFF + LEAF_T)
    return root

# ================================================================================================ windows, vents
def _window_mesh(L, H, lights):
    key = ('Window', round(L, 4), round(H, 4), lights)
    def build(name):
        g = _Geo(3); fw = FRAME_W; d = 0.035
        g.sweep([(-L / 2, 0), (-L / 2, H), (L / 2, H), (L / 2, 0)], _rrect(0, fw, -d, d, 0.0025), closed=True)
        lw = (L - 2 * fw - (lights - 1) * fw) / lights
        for i in range(lights):
            x0 = -L / 2 + fw + i * (lw + fw); x1 = x0 + lw
            if i: g.box((x0 - fw, -d, fw - 0.004), (x0, d, H - fw + 0.004), r=0.0025, seg=2)       # mullion
            ring = [(x0, fw), (x0, H - fw), (x1, H - fw), (x1, fw)]
            g.sweep(ring, _rrect(-0.001, 0.013, -0.023, 0.023, 0.0015), closed=True)               # glazing bead / sash line
            g.sweep(ring, [(0.0125, -0.0075), (0.0195, -0.0060), (0.0195, 0.0060), (0.0125, 0.0075)], closed=True, mat=1)   # gasket
            e = 0.016; g.face([(x0 + e, 0, fw + e), (x1 - e, 0, fw + e), (x1 - e, 0, H - fw - e), (x0 + e, 0, H - fw - e)], 2)
        return g.mesh(name, [_alu(), _gasket(), glass_material()])
    return _mesh(key, build)
def make_window(name, width=1.5, height=1.2, lights=None):
    """Slim bronze aluminium window: 5 cm frame, 2 lights (3 when wider than 1.8 m) divided by 5 cm mullions, beads, black gaskets, thin glass.
    Local frame: origin at the centre of the SILL line on the wall centre line (place it at z = sill height), X along the wall."""
    root = new_root(name); n = lights or (3 if width > 1.8 else 2)
    _obj(name + ' frame', _window_mesh(width, height, n), root); root['dims'] = (width, 0.07, height); return root

def _vent_mesh(L, H, ext):
    key = ('Vent', round(L, 4), round(H, 4), ext)
    def build(name):
        g = _Geo(5); fw = 0.035; d = 0.030
        g.sweep([(-L / 2, 0), (-L / 2, H), (L / 2, H), (L / 2, 0)], _rrect(0, fw, -d, d, 0.002), closed=True)
        ih = H - 2 * fw; n = max(3, round(ih / 0.088)); pitch = ih / n; bw = min(0.105, pitch * 1.22); ang = math.radians(38) * (-1 if ext >= 0 else 1)
        for k in range(n):
            with g.at(Matrix.Translation((0, 0, fw + pitch * (k + 0.5))) @ Matrix.Rotation(ang, 4, 'X')):
                g.box((-L / 2 + fw + 0.0125, -bw / 2, -0.0028), (L / 2 - fw - 0.0125, bw / 2, 0.0028), r=0.0012, seg=1, mat=1)
                for s in (-1, 1):       # blade holders
                    xa, xb = sorted((s * (L / 2 - fw + 0.001), s * (L / 2 - fw - 0.0135)))
                    g.box((xa, -bw / 2 - 0.003, -0.0055), (xb, bw / 2 + 0.003, 0.0055), r=0.0012, seg=1)
        return g.mesh(name, [_alu(), frosted_glass_material()])
    return _mesh(key, build)
def make_vent(name, width=0.55, height=0.45, exterior=1):
    """Small high ventilator: bronze aluminium frame with frosted glass louvre blades, tilted so that they drain to the `exterior` side (+-1, local y).
    Local frame as make_window (origin on the sill line)."""
    root = new_root(name); _obj(name + ' louvres', _vent_mesh(width, height, 1 if exterior >= 0 else -1), root); root['dims'] = (width, 0.085, height); return root

# ================================================================================================ sliding doors
def _slider_frame_mesh(L, H, D, z0):
    """outer frame: two jambs, head track with skirts, floor track with two rails. Symmetric in x and y."""
    key = ('SliderFrame', round(L, 4), round(H, 4), round(D, 4), round(z0, 4))
    def build(name):
        g = _Geo(2); jw = 0.030; b = dict(r=0.0015, seg=1)
        for s in (-1, 1):
            xa, xb = sorted((s * L / 2, s * (L / 2 - jw))); g.box((xa, -D / 2, z0), (xb, D / 2, H), **b)
        g.box((-L / 2 + jw - 0.001, -D / 2, H - 0.040), (L / 2 - jw + 0.001, D / 2, H), **b)                       # head
        for ya, yb in ((-D / 2, -D / 2 + 0.003), (-0.0015, 0.0015), (D / 2 - 0.003, D / 2)):
            g.box((-L / 2 + jw - 0.001, ya, H - 0.062), (L / 2 - jw + 0.001, yb, H - 0.039), r=0.0008, seg=1)        # skirts / divider of the head channels
        g.box((-L / 2 + jw - 0.001, -D / 2, z0 - 0.001), (L / 2 - jw + 0.001, D / 2, z0 + 0.005), r=0.0015, seg=1)   # floor track base
        for s in (-1, 1):
            g.box((-L / 2 + jw - 0.001, s * TRACK - 0.004, z0 + 0.003), (L / 2 - jw + 0.001, s * TRACK + 0.004, z0 + 0.017), r=0.003, seg=2)
        return g.mesh(name, [_alu()])
    return _mesh(key, build)
def _slider_panel_mesh(W, H):
    """one glazed sliding panel: 5 cm stiles/rails, black gasket, glass. Local frame: centred in x and y, bottom at z = 0."""
    key = ('SliderPanel', round(W, 4), round(H, 4))
    def build(name):
        g = _Geo(4); ring = [(-W / 2, 0), (-W / 2, H), (W / 2, H), (W / 2, 0)]
        g.sweep(ring, _rrect(0, FRAME_W - 0.007, -0.017, 0.017, 0.0022), closed=True)
        g.sweep(ring, [(FRAME_W - 0.0075, -0.0085), (FRAME_W, -0.0065), (FRAME_W, 0.0065), (FRAME_W - 0.0075, 0.0085)], closed=True, mat=1)
        e = FRAME_W - 0.003; g.face([(-W / 2 + e, 0, e), (W / 2 - e, 0, e), (W / 2 - e, 0, H - e), (-W / 2 + e, 0, H - e)], 2)
        return g.mesh(name, [_alu(), _gasket(), glass_material()])
    return _mesh(key, build)
def _bar_pull_mesh():
    """slim vertical brass pull: flat bar on two posts. Local frame: mounted on a face in the plane y = 0, the bar stands out to -Y, centre at z = 0."""
    key = ('SliderPull', 1)
    def build(name):
        g = _Geo(6)
        g.box((-0.0055, -0.0340, -0.20), (0.0055, -0.0220, 0.20), r=0.0035, seg=2)
        for z in (-0.14, 0.14):
            with g.at(Matrix.Translation((0, 0, z)) @ Matrix.Rotation(math.radians(90), 4, 'X')):
                g.lathe([(0, 0), (0.0085, 0), (0.0085, 0.0016), (0.0048, 0.0030), (0.0048, 0.0240), (0, 0.0240)], seg=10)
        return g.mesh(name, [_brass()])
    return _mesh(key, build)
def _flush_pull_mesh():
    """recessed finger pull on the inner face of a sliding panel (plane y = 0, facing -Y)"""
    key = ('SliderFlushPull', 1)
    def build(name):
        g = _Geo(8); g.box((-0.0130, -0.0012, -0.085), (0.0130, 0.0, 0.085), r=0.0005, seg=1); g.box((-0.0085, -0.0015, -0.070), (0.0085, -0.0010, 0.070), mat=1)
        return g.mesh(name, [_brass(), _dark()])
    return _mesh(key, build)
def make_sliding_door(name, width=2.0, wall=0.20, height=2.30, park=-1, track=1, exterior=0, sill=True):
    """Two-panel aluminium sliding glass door drawn OPEN: outer frame, floor track and head track, two glazed panels with slim 5 cm stiles and
    rails on two parallel tracks, both parked on one half of the opening, slim brass pull handles on the outward faces.
      park = -1 | +1      end (local x) both panels are parked at; the other half is free to walk through
      track = -1 | +1     side (local y) of the track that carries the panel standing fully home at the parked end
      exterior = -1|0|+1  outdoor side (local y): the stone sill gets a 2 cm nosing there
      sill                flush stone sill through the wall thickness under the tracks
    Local frame: origin on the floor at the centre of the opening on the wall centre line."""
    root = new_root(name); L, H = width, height; D = max(0.09, min(0.12, wall - 0.03)); z0 = 0.004 if sill else 0.0
    if sill:
        o = _obj(name + ' sill', _threshold_mesh(L, wall, 'stone', lip=0.02 if exterior else 0.0, top=z0, bottom=-0.034), root)
        if exterior < 0: o.matrix_basis = _T(rz=math.pi)
    _obj(name + ' frame', _slider_frame_mesh(L, H, D, z0), root)
    Wp = L / 2 - 0.008; Hp = H - 0.047 - (z0 + 0.011); stag = min(0.15, max(0.07, 0.06 * L - 0.03)); pm = _slider_panel_mesh(Wp, Hp); zp = z0 + 0.011
    xa = park * (L / 2 - 0.033 - Wp / 2); xb = park * (L / 2 - 0.033 - stag - Wp / 2); ya, yb = track * TRACK, -track * TRACK
    _obj(name + ' panel A', pm, root, _T(xa, ya, zp)); _obj(name + ' panel B', pm, root, _T(xb, yb, zp))
    pull, flush = _bar_pull_mesh(), _flush_pull_mesh(); zh = 1.02; sa = park * (Wp / 2 - FRAME_W / 2 + 0.003)
    face = lambda y, side: _T(0, y + side * 0.017, zh, 0.0 if side < 0 else math.pi)       # a face of a panel at track y, looking to `side`
    _obj(name + ' pull A', pull, root, Matrix.Translation((xa + sa, 0, 0)) @ face(ya, track))          # parked panel: pull on its jamb-side stile
    _obj(name + ' pull B', pull, root, Matrix.Translation((xb - sa, 0, 0)) @ face(yb, -track))         # sliding panel: pull on its leading stile
    _obj(name + ' flush pull B', flush, root, Matrix.Translation((xb - sa, 0, 0)) @ face(yb, track))
    root['dims'] = (L, max(wall, D), H); root['free'] = (park * (L / 2 - 0.033 - stag - Wp) * 1.0, -park * (L / 2 - 0.030))
    return root

# ================================================================================================ balustrade
def make_balustrade(name, points, height=1.05, base_z=-0.035, rail_top=None):
    """Frameless glass balustrade along a polyline [(x, y), ...] (corners mitred): 12 mm toughened glass panels up to 1.25 m wide with green
    polished edges, two small steel base shoes per panel standing on base_z, and a slim brushed-steel cap rail (top at height + 0.05).
    POSITIONAL: the points are used as given (root at the origin)."""
    root = new_root(name); pts = [Vector((p[0], p[1])) for p in points]; top = rail_top or height + 0.05; g = _Geo(_seed(('bal', [tuple(p) for p in pts])))
    gz0, gz1 = 0.018, top - 0.012; th = 0.006
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]; d = (b - a); ln = d.length; d.normalize(); ang = math.atan2(d.y, d.x)
        s0 = 0.012 if i == 0 else 0.022; s1 = 0.012 if i == len(pts) - 2 else 0.022; run = ln - s0 - s1; n = max(1, math.ceil(run / 1.25)); gap = 0.012; pw = (run - (n - 1) * gap) / n
        with g.at(Matrix.Translation((a.x, a.y, 0)) @ Matrix.Rotation(ang, 4, 'Z')):          # local x along the run
            for k in range(n):
                x0 = s0 + k * (pw + gap); x1 = x0 + pw
                g.face([(x0, 0, gz0), (x1, 0, gz0), (x1, 0, gz1), (x0, 0, gz1)], 0)
                for q in ([(x0, th, gz0), (x0, -th, gz0), (x0, -th, gz1), (x0, th, gz1)], [(x1, -th, gz0), (x1, th, gz0), (x1, th, gz1), (x1, -th, gz1)],
                          [(x0, -th, gz0), (x0, th, gz0), (x1, th, gz0), (x1, -th, gz0)]): g.face(q, 2)
                for xs in ((x0 + pw * 0.22, x0 + pw * 0.78) if pw > 0.5 else ((x0 + x1) / 2,)):   # base shoes
                    g.box((xs - 0.050, -0.024, base_z + 0.006), (xs + 0.050, 0.024, 0.105), r=0.004, seg=2, mat=1)
                    g.box((xs - 0.062, -0.042, base_z), (xs + 0.062, 0.042, base_z + 0.008), r=0.002, seg=1, mat=1)
                    g.box((xs - 0.051, -0.0085, 0.1045), (xs + 0.051, 0.0085, 0.1065), mat=3)       # rubber setting strip at the mouth of the shoe
    # cap rail: rounded 40 x 25 mm section swept along the polyline (in the horizontal plane)
    prof = _rrect(-0.020, 0.020, 0.0, 0.025, 0.005, 2)
    with g.at(Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, top), (0, 0, 0, 1)))):          # sweep plane XZ -> world XY, profile q -> world -z
        g.sweep([(p.x, p.y) for p in pts], prof, closed=False, mat=1)
    me = g.mesh(name + ' mesh', [glass_material(), _steel(), _glass_edge(), _gasket()]); _obj(name + ' glass and rail', me, root)
    lo = (min(p.x for p in pts), min(p.y for p in pts)); hi = (max(p.x for p in pts), max(p.y for p in pts)); root['dims'] = (hi[0] - lo[0], hi[1] - lo[1], top - base_z)
    return root
def _rail_polyline(rects):
    """chain the centre lines of axis-aligned rects [xmin, ymin, xmax, ymax] that meet at right angles into one polyline"""
    segs = []
    for x0, y0, x1, y1 in rects:
        if (x1 - x0) >= (y1 - y0): segs.append([Vector((x0, (y0 + y1) / 2)), Vector((x1, (y0 + y1) / 2))])
        else: segs.append([Vector(((x0 + x1) / 2, y0)), Vector(((x0 + x1) / 2, y1))])
    def corner(s, t):
        """snap the nearest ends of two perpendicular segments onto the crossing of their centre lines"""
        hs = abs(s[0].y - s[1].y) < 1e-6; ht = abs(t[0].y - t[1].y) < 1e-6
        if hs == ht: return False
        h, v = (s, t) if hs else (t, s); c = Vector((v[0].x, h[0].y)); ih = min((0, 1), key=lambda i: (h[i] - c).length); iv = min((0, 1), key=lambda i: (v[i] - c).length)
        if (h[ih] - c).length > 0.15 or (v[iv] - c).length > 0.15: return False
        h[ih] = c.copy(); v[iv] = c.copy(); return True
    for i in range(len(segs)):
        for j in range(i + 1, len(segs)): corner(segs[i], segs[j])
    chain = list(segs[0]); rest = segs[1:]; grew = True
    while rest and grew:
        grew = False
        for s in list(rest):
            for a, b in ((0, 1), (1, 0)):
                if (s[a] - chain[-1]).length < 1e-4: chain.append(s[b]); rest.remove(s); grew = True; break
                if (s[a] - chain[0]).length < 1e-4: chain.insert(0, s[b]); rest.remove(s); grew = True; break
    return [(p.x, p.y) for p in chain]

# ================================================================================================ the apartment
def build_openings(plan, thresholds=True, open_thresholds=True, balustrade=True):
    """Rebuild everything that sits in the wall openings of the plan (json.load of S/out/plan.json), in real coordinates:
      'door'   lining + open leaf + hardware (+ flush threshold: teak between timber floors, stone to tiled / outdoor floors)
      'open'   nothing but the threshold strip (the trim module adds the casing); open_thresholds=False leaves it out
      'win'    slim bronze aluminium window (2 lights, 3 when wider than 1.8 m)      'vent'  frosted louvre ventilator
      'slide'  two-panel sliding glass door parked open on the 'a' half, stone sill
      and the glass balustrade of the master balcony.
    Returns the root Empty 'Openings' (at the origin); every opening is a child Empty placed at the centre of its opening."""
    root = new_root('Openings'); rooms = plan.get('rooms', [])
    def room_at(x, y):
        for r in rooms:
            for x0, y0, x1, y1 in r['rects']:
                if x0 - 1e-6 <= x <= x1 + 1e-6 and y0 - 1e-6 <= y <= y1 + 1e-6: return r
        return None
    short = lambda r: (r['name'].replace('Bedroom', 'Bed').replace('Bathroom', 'Bath') if r else 'outside')
    for w in plan['walls']:
        x0, y0, x1, y1 = w['rect']; ax = w['axis']; T = (y1 - y0) if ax == 'x' else (x1 - x0); tc = (y0 + y1) / 2 if ax == 'x' else (x0 + x1) / 2
        for o in w.get('openings', []):
            a, b = o['a'], o['b']; L = abs(b - a); m = (a + b) / 2; typ = o['type']
            # local frame of the opening: X = world +x (axis 'x') or world +y (axis 'y'), Y = across the wall; plan side t (+1 = south / east) = local -Y
            loc = (m, tc) if ax == 'x' else (tc, m); rz = 0.0 if ax == 'x' else math.pi / 2; a_end = 1 if a > b else -1
            yw = Vector((0, 1)) if ax == 'x' else Vector((-1, 0))                # world direction of local +Y
            rp = room_at(loc[0] + yw.x * (T / 2 + 0.12), loc[1] + yw.y * (T / 2 + 0.12)); rm = room_at(loc[0] - yw.x * (T / 2 + 0.12), loc[1] - yw.y * (T / 2 + 0.12))
            outdoor = lambda r: r is None or r.get('outdoor'); ext = 0 if outdoor(rp) == outdoor(rm) else (1 if outdoor(rp) else -1)
            label = '%s – %s' % tuple(sorted((short(rp), short(rm)), key=lambda s: s == 'outside')); piece = None
            hard = lambda r: r is None or r.get('outdoor') or r.get('floor') not in ('oak',)
            if typ == 'door':
                piece = make_door('Door ' + label, L, T, hinge=a_end if o.get('hinge') == 'a' else -a_end, swing=-(o.get('swing') or 1), entry=bool(o.get('entry')), head=o.get('head') or 2.1,
                                  threshold=None if not thresholds else ('stone' if hard(rp) or hard(rm) else 'wood'))
            elif typ == 'open':
                if thresholds and open_thresholds: piece = make_threshold('Threshold ' + label, L, T, 'stone' if hard(rp) or hard(rm) else 'wood')
            elif typ == 'win':
                piece = make_window('Window ' + label, L, (o.get('head') or 2.1) - (o.get('sill') or 0.9)); piece.location.z = o.get('sill') or 0.9
            elif typ == 'vent':
                piece = make_vent('Vent ' + label, L, (o.get('head') or 2.3) - (o.get('sill') or 1.85), ext or 1); piece.location.z = o.get('sill') or 1.85
            elif typ == 'slide':
                piece = make_sliding_door('Sliding door ' + label, L, T, o.get('head') or 2.3, park=a_end, track=1, exterior=ext, sill=thresholds)
            if piece is None: continue
            piece.parent = root; piece.location.x, piece.location.y = loc; piece.rotation_euler = (0, 0, rz)
            piece['opening'] = typ; piece['wall_rect'] = list(w['rect'])
    if balustrade:
        try: make_balustrade('Balustrade Master Balcony', _rail_polyline([plan_rect(r) for r in BALCONY_RAILS_PX])).parent = root
        except Exception as e: print('doors: balustrade failed', repr(e)[:200])
    root['dims'] = (0, 0, 0); root['tris'] = tri_count(family(root))
    return root

# ================================================================================================ demo
if __name__ == '__main__':
    which = sys.argv[1] if len(sys.argv) > 1 else 'all'
    def demo(tag, builders, **kw):
        reset_scene(); roots = []; x = 0.0
        for fn in builders:
            r = fn(); w = r['dims'][0]; r.location.x = x + w / 2; x += w + 0.5; roots.append(r)
        return thumb(roots, tag, **kw)
    if which in ('all', 'doors'):
        demo('proc_doors', [lambda: make_door('Door', 0.80, 0.10, hinge=-1, swing=-1), lambda: make_door('Entry', 0.98, 0.23, hinge=1, swing=-1, entry=True, threshold='stone'),
                            lambda: make_window('Window', 1.5, 1.2), lambda: make_vent('Vent', 0.55, 0.45), lambda: make_sliding_door('Slider', 2.0, 0.20),
                            lambda: make_balustrade('Balustrade', [(0, 0), (1.2, 0), (1.2, -1.0)])])
    if which in ('all', 'door'): demo('proc_doors_door', [lambda: make_door('Door', 0.80, 0.10, hinge=-1, swing=-1)], views=('front', 'persp', 'back'))
    if which in ('all', 'entry'): demo('proc_doors_entry', [lambda: make_door('Entry', 0.98, 0.23, hinge=1, swing=-1, entry=True, threshold='stone')], views=('front', 'persp', 'back'))
    if which in ('all', 'glazing'):
        demo('proc_doors_glazing', [lambda: make_window('Window', 1.5, 1.2), lambda: make_vent('Vent', 0.55, 0.45), lambda: make_sliding_door('Slider', 2.0, 0.20, exterior=1)])
