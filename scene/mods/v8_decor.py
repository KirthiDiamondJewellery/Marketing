"""v8 DECOR VARIATION package (audit #25: identical decor repeated so often it looks copy-pasted).

    python3 v8_decor.py in.blend out.blend          (or: import v8_decor; v8_decor.apply())

Scope: foyer, dining tabletop + console, passage, Bedrooms 2 and 3, master bedroom, walk-in, master balcony, West Balcony.
Excluded (other packages): Bedroom 1, Family Lounge, Living, dining walls, kitchens, deck, bathrooms (incl. powder), linen cupboard,
and every object whose name starts with 'v7' or 'v8'.

What it does (each swap removes the repeated piece and builds a different one in the SAME footprint, on the SAME support surface,
re-seated by a downward ray cast so nothing floats; footprints that clipped a wall/curtain/rug are nudged clear and logged as moved):
  Foyer      Urli #5 kept (the one urli the audit keeps); Vase #4 (shared vase + marigolds) -> ribbed terracotta matka with dried grass;
             Mirror #2 (round brass, also in dining + powder) -> carved-teak arched (jharokha) mirror with brass studs;
             Plant #9 (fiddle-leaf urn, 13x in the flat) -> dracaena marginata in a hammered brass planter.
  Dining     tabletop Urli #35 -> turned mango-wood bowl with pomegranates; Vase #36 -> celadon bottle vase with tuberose spikes;
             console Urli #45 -> pair of turned brass candle stands with ivory pillar candles (lit, ~2000 K flame).
  Bedroom 2  bolster (same velvet bolster as the master) -> indigo dabu block-print cotton.
  Bedroom 3  Plant #147 -> rubber plant in a limewashed stone pot; the two identical linen cushions -> one soft ikat, one kantha.
  Master     Plant #122 -> snake plant in a jute basket (audit); balcony Plant #216 -> bougainvillea in a terracotta pot (audit).
  Walk-in    basket 2 (same wicker basket as basket 3 in the same unit) -> woven seagrass box with a leather rim and pull.
  W. Balcony Plant #190 -> bird of paradise (ribbed terracotta); #191 -> ZZ plant (ribbed matka); #192 -> areca palm (grey stone);
             Pot plant #193 -> jade plant (terracotta); #194 -> echeveria rosettes (celadon bowl); #195 -> aloe (stone bowl);
             ground ferns #197/200/203/206/209/212 -> lantana mounds, #198/201/204/207/210/213 -> ornamental grass clumps;
             the remaining 7 ferns get individual yaw and a 0.88-1.0 scale about their base.
  Coordinator round (settle-package review + client notes "colour and clash", "prints as accents", no new cane/rattan/woven pieces):
  Family     Plant #136 -> monstera in a peacock-glazed pot; Plant #137 -> olive standard in a rust-glazed pot;
             Urli #132 -> peacock-glazed bowl; Pouf #134 -> solid-teak bajot stool ONLY if #134 still exists (the family package
             normally replaces it first with the ikat drum ottoman = the room's patterned hero; then this swap is skipped).
  Living     Urli #17 -> stacked art books (mustard / teal / rani pink) + small antique-brass bowl; Plant #22 removed (wedged behind
             side table + lamp + curtain), so the corner reads calm.
  Deck       Plant #161 -> areca in a saffron glaze; Pouf #159 -> kilim floor cushion (saffron / indigo / madder), on the dhurrie;
             haworthia Pot plants #167/#168/#183/#184/#185 -> barrel cactus, kalanchoe, peperomia, jade, echeveria in saffron /
             indigo glazes and terracotta (haworthia kept at #166 + kitchen #57).
  Master     snake plant pot -> indigo glaze; walk-in box -> solid teak with an antique-brass pull (no woven pieces).
  Bedroom 3  rubber plant pot -> mustard glaze (wallpaper gold).
  Result: the urn plant 13 -> 2, haworthia pot 10 -> 2, urli 6 -> 2, pumpkin pouf 3 -> 1 (+ the living pair in another colour).
Every created object is named 'v8_decor ...'; the run log (removed / moved / created / modified) is written next to this file as
v8_decor.json when run from the CLI (apply() returns the same dict).
"""
import bpy, bmesh, math, os, sys, json, random
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

PFX = 'v8_decor '
LOG = {'removed': [], 'moved': [], 'created': [], 'modified': [], 'skipped': []}

# ---------------------------------------------------------------------------------------------------------------- materials
def col(c):
    if isinstance(c, str):
        h = c.lstrip('#'); v = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in v)
    return tuple(c[:3])

def _new_mat(name):
    m = bpy.data.materials.new(name)
    if not m.node_tree: m.use_nodes = True
    nt = m.node_tree; p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    return m, nt, p

def _set(p, k, v):
    if k in p.inputs: p.inputs[k].default_value = v

def _noise_bump(nt, p, scale=60.0, strength=0.25, dist=0.002, coord='Object'):
    tc = nt.nodes.new('ShaderNodeTexCoord'); n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale
    b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = strength; b.inputs['Distance'].default_value = dist
    nt.links.new(tc.outputs[coord], n.inputs['Vector']); nt.links.new(n.outputs[0], b.inputs['Height']); nt.links.new(b.outputs['Normal'], p.inputs['Normal'])
    return tc, n

def _ramp_mix(nt, p, fac_socket, c1, c2, positions=(0.35, 0.65)):
    r = nt.nodes.new('ShaderNodeValToRGB'); e = r.color_ramp.elements
    e[0].position, e[1].position = positions; e[0].color = (*col(c1), 1); e[1].color = (*col(c2), 1)
    nt.links.new(fac_socket, r.inputs['Fac']); nt.links.new(r.outputs['Color'], p.inputs['Base Color']); return r

def M(name, base='#888888', rough=0.5, metal=0.0, var=None, bump=None, **kw):
    """get-or-create 'v8_decor <name>' with optional noise colour variation (var = second colour) and noise bump"""
    full = PFX + name
    m = bpy.data.materials.get(full)
    if m: return m
    m, nt, p = _new_mat(full)
    _set(p, 'Base Color', (*col(base), 1)); _set(p, 'Roughness', rough); _set(p, 'Metallic', metal)
    for k, v in kw.items(): _set(p, k.replace('_', ' '), v)
    if var:
        tc = nt.nodes.new('ShaderNodeTexCoord'); n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = var[1] if len(var) > 1 else 8.0
        nt.links.new(tc.outputs['Object'], n.inputs['Vector']); _ramp_mix(nt, p, n.outputs[0], base, var[0])
    if bump: _noise_bump(nt, p, *bump)
    return m

def existing(name, fallback):
    return bpy.data.materials.get(name) or fallback()

def leaf_mat(name, base, rough=0.45, trans=0.25, var=None):
    full = PFX + name
    m = bpy.data.materials.get(full)
    if m: return m
    m, nt, p = _new_mat(full)
    _set(p, 'Base Color', (*col(base), 1)); _set(p, 'Roughness', rough); _set(p, 'Specular IOR Level', 0.4)
    if var:
        tc = nt.nodes.new('ShaderNodeTexCoord'); n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 25.0
        nt.links.new(tc.outputs['Object'], n.inputs['Vector']); _ramp_mix(nt, p, n.outputs[0], base, var)
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    tr = nt.nodes.new('ShaderNodeBsdfTranslucent'); tr.inputs['Color'].default_value = (*[c * 0.9 for c in col(var or base)], 1)
    mix = nt.nodes.new('ShaderNodeMixShader'); mix.inputs['Fac'].default_value = trans
    nt.links.new(p.outputs[0], mix.inputs[1]); nt.links.new(tr.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], out.inputs['Surface'])
    return m

def snake_mat():
    full = PFX + 'snake plant leaf'
    m = bpy.data.materials.get(full)
    if m: return m
    m, nt, p = _new_mat(full)
    _set(p, 'Roughness', 0.38)
    tc = nt.nodes.new('ShaderNodeTexCoord'); w = nt.nodes.new('ShaderNodeTexWave'); w.wave_type = 'BANDS'; w.bands_direction = 'Z'
    w.inputs['Scale'].default_value = 14.0; w.inputs['Distortion'].default_value = 9.0; w.inputs['Detail'].default_value = 3.0
    nt.links.new(tc.outputs['Object'], w.inputs['Vector'])
    _ramp_mix(nt, p, w.outputs['Fac'], '#233d25', '#4f6c45', (0.4, 0.85))
    return m

def flame_mat():
    full = PFX + 'candle flame'
    m = bpy.data.materials.get(full)
    if m: return m
    m = bpy.data.materials.new(full)
    if not m.node_tree: m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != 'OUTPUT_MATERIAL': nt.nodes.remove(n)
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    e = nt.nodes.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (1.0, 0.55, 0.18, 1); e.inputs['Strength'].default_value = 12.0
    nt.links.new(e.outputs[0], out.inputs['Surface']); return m

def textile_mat(kind):
    """procedural Indian textile prints on Object coordinates (no UVs needed)"""
    full = PFX + 'textile ' + kind
    m = bpy.data.materials.get(full)
    if m: return m
    m, nt, p = _new_mat(full)
    _set(p, 'Roughness', 0.85); _set(p, 'Sheen Weight', 0.35)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mix_rgb = lambda: nt.nodes.new('ShaderNodeMix')
    if kind == 'dabu indigo':                                       # indigo ground, ivory block-printed buta dots in a half-drop grid
        v = nt.nodes.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = 26.0; v.inputs['Randomness'].default_value = 0.15
        nt.links.new(tc.outputs['Object'], v.inputs['Vector'])
        v2 = nt.nodes.new('ShaderNodeTexVoronoi'); v2.inputs['Scale'].default_value = 78.0; v2.inputs['Randomness'].default_value = 0.0
        nt.links.new(tc.outputs['Object'], v2.inputs['Vector'])
        mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'MINIMUM'
        a = nt.nodes.new('ShaderNodeMath'); a.operation = 'MULTIPLY'; a.inputs[1].default_value = 1.0
        nt.links.new(v.outputs['Distance'], a.inputs[0])
        b = nt.nodes.new('ShaderNodeMath'); b.operation = 'MULTIPLY'; b.inputs[1].default_value = 1.9
        nt.links.new(v2.outputs['Distance'], b.inputs[0])
        nt.links.new(a.outputs[0], mx.inputs[0]); nt.links.new(b.outputs[0], mx.inputs[1])
        nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 140.0; nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
        ad = nt.nodes.new('ShaderNodeMath'); ad.operation = 'MULTIPLY_ADD'; ad.inputs[1].default_value = 0.12
        nt.links.new(nz.outputs[0], ad.inputs[0]); nt.links.new(mx.outputs[0], ad.inputs[2])
        _ramp_mix(nt, p, ad.outputs[0], '#ece3cf', '#24345e', (0.24, 0.30))
    elif kind == 'ikat rust':                                       # soft ikat: feathered, bled diamonds in muted madder / ivory / indigo
        sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sep.inputs[0])
        # thread bleed: high-frequency noise along the weft (Z) only, so motif edges are jagged/feathered like resist-dyed yarn
        cz = nt.nodes.new('ShaderNodeCombineXYZ'); mz = nt.nodes.new('ShaderNodeMath'); mz.operation = 'MULTIPLY'; mz.inputs[1].default_value = 260.0
        nt.links.new(sep.outputs['Z'], mz.inputs[0]); nt.links.new(mz.outputs[0], cz.inputs['Z'])
        mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'MULTIPLY'; mx.inputs[1].default_value = 6.0
        nt.links.new(sep.outputs['X'], mx.inputs[0]); nt.links.new(mx.outputs[0], cz.inputs['X'])
        nb = nt.nodes.new('ShaderNodeTexNoise'); nb.inputs['Scale'].default_value = 1.0; nb.inputs['Detail'].default_value = 2.0
        nt.links.new(cz.outputs[0], nb.inputs['Vector'])
        za = nt.nodes.new('ShaderNodeMath'); za.operation = 'PINGPONG'; za.inputs[1].default_value = 0.035
        nt.links.new(sep.outputs['Z'], za.inputs[0])
        s1 = nt.nodes.new('ShaderNodeMath'); s1.operation = 'MULTIPLY_ADD'; s1.inputs[1].default_value = 0.8
        nt.links.new(za.outputs[0], s1.inputs[0]); nt.links.new(sep.outputs['X'], s1.inputs[2])
        s2 = nt.nodes.new('ShaderNodeMath'); s2.operation = 'MULTIPLY_ADD'; s2.inputs[1].default_value = 0.012
        nt.links.new(nb.outputs[0], s2.inputs[0]); nt.links.new(s1.outputs[0], s2.inputs[2])
        sc = nt.nodes.new('ShaderNodeMath'); sc.operation = 'MULTIPLY'; sc.inputs[1].default_value = 12.0
        nt.links.new(s2.outputs[0], sc.inputs[0])
        f = nt.nodes.new('ShaderNodeMath'); f.operation = 'FRACT'; nt.links.new(sc.outputs[0], f.inputs[0])
        r = nt.nodes.new('ShaderNodeValToRGB'); e = r.color_ramp.elements
        e[0].position = 0.0; e[0].color = (*col('#e9dfca'), 1); e[1].position = 1.0; e[1].color = (*col('#e9dfca'), 1)
        for pos, c in ((0.18, '#e9dfca'), (0.30, '#9a4a33'), (0.46, '#9a4a33'), (0.55, '#e9dfca'), (0.66, '#e9dfca'), (0.76, '#3a4766'), (0.86, '#3a4766'), (0.95, '#e9dfca')):
            el = e.new(pos); el.color = (*col(c), 1)
        nt.links.new(f.outputs[0], r.inputs['Fac']); nt.links.new(r.outputs['Color'], p.inputs['Base Color'])
    elif kind == 'kantha ochre':                                    # turmeric cotton with fine running-stitch rows
        sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sep.inputs[0])
        nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 9.0; nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
        zz = nt.nodes.new('ShaderNodeMath'); zz.operation = 'MULTIPLY_ADD'; zz.inputs[1].default_value = 0.01
        nt.links.new(nz.outputs[0], zz.inputs[0]); nt.links.new(sep.outputs['Z'], zz.inputs[2])
        rows = nt.nodes.new('ShaderNodeMath'); rows.operation = 'PINGPONG'; rows.inputs[1].default_value = 0.0045
        nt.links.new(zz.outputs[0], rows.inputs[0])
        rs = nt.nodes.new('ShaderNodeMath'); rs.operation = 'LESS_THAN'; rs.inputs[1].default_value = 0.0012
        nt.links.new(rows.outputs[0], rs.inputs[0])
        dx = nt.nodes.new('ShaderNodeMath'); dx.operation = 'PINGPONG'; dx.inputs[1].default_value = 0.004
        nt.links.new(sep.outputs['X'], dx.inputs[0])
        ds = nt.nodes.new('ShaderNodeMath'); ds.operation = 'GREATER_THAN'; ds.inputs[1].default_value = 0.0015
        nt.links.new(dx.outputs[0], ds.inputs[0])
        mm = nt.nodes.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'
        nt.links.new(rs.outputs[0], mm.inputs[0]); nt.links.new(ds.outputs[0], mm.inputs[1])
        _ramp_mix(nt, p, mm.outputs[0], '#c8902f', '#f1e6cf', (0.4, 0.6))
    elif kind == 'kilim':                                           # flat-woven kilim: stepped diamond lattice in madder / indigo / ochre on ecru
        sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sep.inputs[0])
        def axis(sign):
            a = nt.nodes.new('ShaderNodeMath'); a.operation = 'MULTIPLY_ADD'; a.inputs[1].default_value = sign
            nt.links.new(sep.outputs['Y'], a.inputs[0]); nt.links.new(sep.outputs['X'], a.inputs[2])
            st = nt.nodes.new('ShaderNodeMath'); st.operation = 'SNAP'; st.inputs[1].default_value = 0.012      # stepped (woven) edges
            nt.links.new(a.outputs[0], st.inputs[0])
            pp = nt.nodes.new('ShaderNodeMath'); pp.operation = 'PINGPONG'; pp.inputs[1].default_value = 0.09
            nt.links.new(st.outputs[0], pp.inputs[0]); return pp
        u, v = axis(1.0), axis(-1.0)
        mn = nt.nodes.new('ShaderNodeMath'); mn.operation = 'MINIMUM'; nt.links.new(u.outputs[0], mn.inputs[0]); nt.links.new(v.outputs[0], mn.inputs[1])
        r = nt.nodes.new('ShaderNodeValToRGB'); e = r.color_ramp.elements; r.color_ramp.interpolation = 'CONSTANT'
        e[0].position = 0.0; e[0].color = (*col('#a3302a'), 1); e[1].position = 0.015; e[1].color = (*col('#e39a1c'), 1)
        for pos, c in ((0.04, '#243a7a'), (0.058, '#e39a1c'), (0.07, '#f2e3c4'), (0.08, '#243a7a')):
            el = e.new(pos); el.color = (*col(c), 1)
        sc = nt.nodes.new('ShaderNodeMath'); sc.operation = 'MULTIPLY'; sc.inputs[1].default_value = 1.0
        nt.links.new(mn.outputs[0], sc.inputs[0]); nt.links.new(sc.outputs[0], r.inputs['Fac']); nt.links.new(r.outputs['Color'], p.inputs['Base Color'])
    _noise_bump(nt, p, 300.0, 0.25, 0.001)
    return m

def glaze_mat(hexc):
    full = PFX + 'glaze ' + hexc
    m = bpy.data.materials.get(full)
    if m: return m
    m, nt, p = _new_mat(full)
    base = col(hexc); dark = tuple(c * 0.45 for c in base)
    tc = nt.nodes.new('ShaderNodeTexCoord'); n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 5.0; n.inputs['Detail'].default_value = 6.0
    nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
    r = nt.nodes.new('ShaderNodeValToRGB'); e = r.color_ramp.elements
    e[0].position = 0.35; e[0].color = (*dark, 1); e[1].position = 0.65; e[1].color = (*base, 1)
    nt.links.new(n.outputs[0], r.inputs['Fac']); nt.links.new(r.outputs['Color'], p.inputs['Base Color'])
    _set(p, 'Roughness', 0.12); _set(p, 'Coat Weight', 0.6); _set(p, 'Coat Roughness', 0.05)
    _noise_bump(nt, p, 25.0, 0.08, 0.002)
    return m

def mat_brass(): return existing('Decor brass aged', lambda: M('brass', '#b08a3e', 0.35, 1.0))
def mat_mirror(): return existing('Decor mirror glass', lambda: M('mirror', '#e6ebe8', 0.02, 1.0))
def mat_wax(): return existing('Decor wax', lambda: M('wax', '#f2e6cc', 0.42))
def mat_wick(): return existing('Decor wick', lambda: M('wick', '#1a1714', 0.9))
def mat_terracotta(): return M('terracotta', '#a85a3a', 0.85, var=('#c47a52', 6.0), bump=(40.0, 0.2))
def mat_terracotta_pale(): return M('terracotta pale', '#c08562', 0.88, var=('#d7a585', 5.0), bump=(40.0, 0.2))
def mat_celadon(): return M('celadon glaze', '#9fb5a0', 0.18, var=('#b9cbb5', 4.0), Coat_Weight=0.4)
def mat_teak():
    """old teak (#6b4423-#8a5a30), satin, with wavy grain, roughness variation and a fine pore bump (STYLE: one teak family)"""
    full = PFX + 'old teak'
    m = bpy.data.materials.get(full)
    if m: return m
    m, nt, p = _new_mat(full)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    w = nt.nodes.new('ShaderNodeTexWave'); w.wave_type = 'BANDS'; w.bands_direction = 'X'
    w.inputs['Scale'].default_value = 42.0; w.inputs['Distortion'].default_value = 1.6; w.inputs['Detail'].default_value = 4.0; w.inputs['Detail Scale'].default_value = 1.5
    nt.links.new(tc.outputs['Object'], w.inputs['Vector'])
    _ramp_mix(nt, p, w.outputs['Fac'], '#74492a', '#87582f', (0.3, 0.8))
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 30.0; nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 0.38; mr.inputs['To Max'].default_value = 0.55
    nt.links.new(n.outputs[0], mr.inputs['Value']); nt.links.new(mr.outputs['Result'], p.inputs['Roughness'])
    _noise_bump(nt, p, 400.0, 0.15, 0.0008)
    return m
def mat_mango(): return M('mango wood', '#8a5a34', 0.5, var=('#a87444', 10.0), bump=(90.0, 0.2))
def mat_stone(): return M('limewashed stone', '#d8d0c2', 0.9, var=('#bfb4a2', 5.0), bump=(30.0, 0.4))
def mat_stone_grey(): return M('grey stone', '#8d8a82', 0.85, var=('#a7a399', 7.0), bump=(35.0, 0.45))
def mat_jute(): return M('jute weave', '#a88a5c', 0.95, var=('#8a6d43', 60.0), bump=(220.0, 0.6, 0.002))
def mat_seagrass(): return M('seagrass weave', '#9c9160', 0.92, var=('#7e7448', 70.0), bump=(260.0, 0.6, 0.002))
def mat_leather(): return M('tan leather', '#7a4a2a', 0.55)
def mat_soil(): return M('potting soil', '#2e241c', 0.95, var=('#45372b', 40.0), bump=(80.0, 0.6))
def mat_pomegranate(): return M('pomegranate skin', '#8e1f24', 0.4, var=('#b5463a', 9.0), bump=(50.0, 0.15))
def mat_stem(): return M('green stem', '#4f6136', 0.6)
def mat_twig(): return M('twig bark', '#5a4632', 0.8)
def mat_dry(): return M('dried grass', '#cdb58a', 0.8, var=('#b0925f', 20.0))

# ---------------------------------------------------------------------------------------------------------------- geometry
class Builder:
    """accumulates faces per material into one bmesh; emits one mesh object"""
    def __init__(self): self.bm = bmesh.new(); self.mats = []
    def mi(self, m):
        if m not in self.mats: self.mats.append(m)
        return self.mats.index(m)
    def face(self, vs, m):
        f = self.bm.faces.new(vs); f.material_index = self.mi(m); f.smooth = True; return f
    def v(self, co): return self.bm.verts.new(co)
    def emit(self, name, smooth_angle=40, bevel=0.0):
        me = bpy.data.meshes.new(PFX + name); self.bm.normal_update(); self.bm.to_mesh(me); self.bm.free()
        for m in self.mats: me.materials.append(m)
        o = bpy.data.objects.new(PFX + name, me)
        if bevel:                                 # 2-3 mm micro bevel on hard edges (quality bar #1)
            b = o.modifiers.new('micro bevel', 'BEVEL'); b.width = bevel; b.segments = 2; b.limit_method = 'ANGLE'
            b.angle_limit = math.radians(35); b.harden_normals = False
        return o

def lathe(B, prof, m, segs=48, ribs=0, rib_amp=0.0, rib_from=0.0, cx=0.0, cy=0.0, z0=0.0, rot=0.0):
    """solid of revolution. prof: [(r, z)] running outside-up then inside-down; r == 0 makes a pole."""
    rings = []
    for (r, z) in prof:
        if r <= 1e-6:
            rings.append([B.v((cx, cy, z0 + z))]); continue
        ring = []
        for i in range(segs):
            a = 2 * math.pi * i / segs + rot
            rr = r * (1 + rib_amp * math.cos(ribs * a)) if (ribs and z >= rib_from) else r
            ring.append(B.v((cx + rr * math.cos(a), cy + rr * math.sin(a), z0 + z)))
        rings.append(ring)
    for r0, r1 in zip(rings[:-1], rings[1:]):
        if len(r0) == 1 and len(r1) == 1: continue
        if len(r0) == 1:
            for i in range(segs): B.face([r0[0], r1[i], r1[(i + 1) % segs]], m)
        elif len(r1) == 1:
            for i in range(segs): B.face([r0[i], r1[0], r0[(i + 1) % segs]], m)
        else:
            for i in range(segs): B.face([r0[i], r1[i], r1[(i + 1) % segs], r0[(i + 1) % segs]], m)

def chaikin(prof, it=2):
    """soften a lathe profile (keeps the first and last point, i.e. the poles)"""
    for _ in range(it):
        out = [prof[0]]
        for a, b in zip(prof[:-1], prof[1:]):
            out += [(a[0] * .75 + b[0] * .25, a[1] * .75 + b[1] * .25), (a[0] * .25 + b[0] * .75, a[1] * .25 + b[1] * .75)]
        out.append(prof[-1]); prof = out
    return prof

def frame_of(d):
    d = Vector(d).normalized(); up = Vector((0, 0, 1)) if abs(d.z) < 0.95 else Vector((1, 0, 0))
    s = d.cross(up).normalized(); u = s.cross(d).normalized(); return s, u

def tube(B, pts, radii, m, k=6):
    """polyline tube"""
    rings = []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)])
        s, u = frame_of(d); r = radii[i] if isinstance(radii, (list, tuple)) else radii
        rings.append([B.v(p + r * (math.cos(2 * math.pi * j / k) * s + math.sin(2 * math.pi * j / k) * u)) for j in range(k)])
    for r0, r1 in zip(rings[:-1], rings[1:]):
        for j in range(k): B.face([r0[j], r1[j], r1[(j + 1) % k], r0[(j + 1) % k]], m)
    B.face(list(reversed(rings[0])), m)

def blade(B, base, d, side, length, width, m, n=8, droop=0.0, fold=0.15, shape='lance', twist=0.0, curl=0.0):
    """a leaf: spine from base along d (unit), drooping by droop*t^2, width profile by shape, V-folded along the midrib"""
    d = Vector(d).normalized(); side = Vector(side).normalized(); nrm = side.cross(d).normalized()
    prev = None
    for i in range(n + 1):
        t = i / n
        if shape == 'lance': w = width * (math.sin(math.pi * min(t * 1.15, 1.0)) ** 0.7 if t < 0.999 else 0.0)
        elif shape == 'oval': w = width * math.sin(math.pi * t) ** 0.55
        elif shape == 'paddle': w = width * (math.sin(math.pi * t) ** 0.35) * (0.3 if t < 0.04 else 1.0)
        elif shape == 'strap': w = width * (1.0 - t ** 3) * (0.6 + 0.4 * min(1, t * 6))
        else: w = width * (1 - t)
        a = twist * t
        sd = side * math.cos(a) + nrm * math.sin(a); nn = sd.cross(d).normalized()
        c = base + d * (length * t) + Vector((0, 0, -droop * t * t)) + nn * (curl * t * t)
        l = B.v(c - sd * w * 0.5 + nn * (fold * w * 0.5)); mid = B.v(c); r = B.v(c + sd * w * 0.5 + nn * (fold * w * 0.5))
        row = (l, mid, r)
        if prev:
            B.face([prev[0], prev[1], row[1], row[0]], m); B.face([prev[1], prev[2], row[2], row[1]], m)
        prev = row

def ellipsoid(B, c, r, m, segs=12, rings=8):
    prof = [(0.0, -r[2])] + [(math.sin(math.pi * i / rings), -math.cos(math.pi * i / rings) * r[2]) for i in range(1, rings)] + [(0.0, r[2])]
    vs = []
    lathe_b = Builder()  # not used; build directly
    rings_v = []
    for (s, z) in prof:
        if s == 0.0: rings_v.append([B.v((c[0], c[1], c[2] + z))]); continue
        rings_v.append([B.v((c[0] + r[0] * s * math.cos(2 * math.pi * j / segs), c[1] + r[1] * s * math.sin(2 * math.pi * j / segs), c[2] + z)) for j in range(segs)])
    lathe_b.bm.free()
    for r0, r1 in zip(rings_v[:-1], rings_v[1:]):
        if len(r0) == 1:
            for j in range(segs): B.face([r0[0], r1[j], r1[(j + 1) % segs]], m)
        elif len(r1) == 1:
            for j in range(segs): B.face([r0[j], r1[0], r0[(j + 1) % segs]], m)
        else:
            for j in range(segs): B.face([r0[j], r1[j], r1[(j + 1) % segs], r0[(j + 1) % segs]], m)

def rbox(B, lo, hi, m):
    lo, hi = Vector(lo), Vector(hi)
    vs = [B.v((x, y, z)) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]
    for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)): B.face([vs[i] for i in f], m)

# ---------------------------------------------------------------------------------------------------------------- pots
def pot(B, kind, R, H):
    """planter of outer radius R, height H standing on z=0; returns soil height"""
    if kind == 'brass hammered':
        prof = [(0, 0), (R * .72, 0), (R * .80, .01), (R * .95, H * .35), (R, H * .70), (R * .97, H * .93), (R * 1.02, H * .96), (R * 1.02, H), (R * .94, H), (R * .9, H * .9), (0, H * .9)]
        lathe(B, prof, mat_brass(), 56)
    elif kind == 'matka terracotta':
        prof = [(0, 0), (R * .55, 0), (R * .85, H * .2), (R, H * .5), (R * .9, H * .8), (R * .72, H * .93), (R * .78, H), (R * .7, H), (R * .64, H * .9), (0, H * .9)]
        lathe(B, prof, mat_terracotta(), 56, ribs=28, rib_amp=0.025, rib_from=H * 0.15)
    elif kind == 'ribbed terracotta':
        prof = [(0, 0), (R * .7, 0), (R * .74, .02), (R * .98, H * .92), (R, H), (R * .93, H), (R * .9, H * .9), (0, H * .9)]
        lathe(B, prof, mat_terracotta(), 64, ribs=22, rib_amp=0.035, rib_from=0.02)
    elif kind == 'aged terracotta cylinder':
        prof = [(0, 0), (R * .9, 0), (R * .95, .012), (R, .03), (R, H * .9), (R * 1.04, H * .92), (R * 1.04, H), (R * .9, H), (R * .88, H * .9), (0, H * .9)]
        lathe(B, prof, M('aged terracotta', '#9c5a3c', 0.9, var=('#c9b29a', 3.5), bump=(45.0, 0.3)), 56)
    elif kind.startswith('glazed '):                 # 'glazed <hex>': hand-glazed stoneware cylinder with a rolled lip, glaze pooling darker
        hexc = kind.split()[1]
        prof = [(0, 0), (R * .82, 0), (R * .88, .012), (R * .97, H * .18), (R, H * .55), (R * .96, H * .9), (R * 1.03, H * .95), (R * 1.02, H), (R * .9, H), (R * .87, H * .9), (0, H * .9)]
        lathe(B, chaikin(prof, 1), glaze_mat(hexc), 56)
    elif kind == 'stone limewash':
        prof = [(0, 0), (R * .86, 0), (R * .9, .015), (R, H * .12), (R, H * .96), (R * .97, H), (R * .86, H), (R * .84, H * .9), (0, H * .9)]
        lathe(B, prof, mat_stone(), 48)
    elif kind == 'stone grey':
        prof = [(0, 0), (R * .6, 0), (R * .85, H * .25), (R, H * .75), (R, H), (R * .9, H), (R * .86, H * .9), (0, H * .9)]
        lathe(B, prof, mat_stone_grey(), 48)
    elif kind == 'jute basket':
        prof = [(0, 0), (R * .88, 0), (R * .93, .015), (R, H * .5), (R * .98, H * .96), (R * 1.03, H), (R * .92, H), (R * .9, H * .9), (0, H * .9)]
        lathe(B, prof, mat_jute(), 56, ribs=60, rib_amp=0.008, rib_from=0.0)
    elif kind == 'terracotta pot':
        prof = [(0, 0), (R * .7, 0), (R * .74, .02), (R * .88, H * .8), (R * .9, H * .82), (R, H * .84), (R, H), (R * .9, H), (R * .86, H * .9), (0, H * .9)]
        lathe(B, prof, mat_terracotta_pale(), 56)
    elif kind == 'celadon bowl':
        prof = [(0, 0), (R * .55, 0), (R * .6, .01), (R * .92, H * .55), (R, H), (R * .93, H), (R * .88, H * .82), (0, H * .82)]
        lathe(B, prof, mat_celadon(), 56)
        return H * 0.82                                # soil high in the bowl so the rosettes sit proud of the rim
    elif kind == 'stone bowl':
        prof = [(0, 0), (R * .6, 0), (R * .65, .01), (R * .95, H * .6), (R, H), (R * .9, H), (R * .82, H * .7), (0, H * .7)]
        lathe(B, prof, mat_stone_grey(), 48)
        return H * 0.7
    return H * 0.9

def soil(B, R, z):
    lathe(B, [(0, z + 0.004), (R, z + 0.0)], mat_soil(), 32)

# ---------------------------------------------------------------------------------------------------------------- plants
def areca(B, R, H, z0, rng, n=14):
    """areca (golden cane) palm: a clump of canes, each ending in an arching pinnate frond that spreads out over the pot"""
    m1 = leaf_mat('areca leaf', '#4d7a35', 0.5, 0.3, var='#6b9444'); ms = M('areca cane', '#8c8a45', 0.5, var=('#5f6d32', 12))
    Ht = H - z0
    for i in range(n):
        az = 2 * math.pi * i / n + rng.uniform(-.25, .25); out = rng.uniform(0.45, 1.0)
        cane_h = Ht * rng.uniform(0.08, 0.42) * (1.15 - 0.5 * out)
        base = Vector((rng.uniform(-.03, .03), rng.uniform(-.03, .03), z0))
        dirv = Vector((math.cos(az), math.sin(az), 0))
        cane_top = base + dirv * (0.04 * out) + Vector((0, 0, cane_h))
        tube(B, [base.lerp(cane_top, t / 4) for t in range(5)], [0.010 - 0.002 * t / 4 for t in range(5)], ms, 5)
        # rachis: rises then arches outward and down, reach ~ out * R * 0.62
        reach = R * 0.85 * out; rise = (Ht - cane_h) * (0.92 - 0.4 * out)
        pts = []
        for k in range(12):
            t = k / 11
            pts.append(cane_top + dirv * (reach * t) + Vector((0, 0, rise * math.sin(t * math.pi * 0.62) - 0.35 * rise * out * t ** 3)))
        tube(B, pts, [0.006 * (1 - 0.7 * k / 11) for k in range(12)], ms, 4)
        for k in range(2, 12):
            p0, p1 = pts[k - 1], pts[k]; d = (p1 - p0).normalized(); s, u = frame_of(d)
            for j in range(3):
                p = p0.lerp(p1, j / 3); f = (k - 2) / 9
                ll = R * 0.30 * (1 - 0.55 * f) * (0.6 if k < 4 else 1.0) * rng.uniform(.85, 1.1)
                for sg in (-1, 1):
                    ld = (d * 0.45 + s * sg * 0.85 + Vector((0, 0, -0.2))).normalized()
                    blade(B, p, ld, d, ll, 0.016, m1, 4, droop=ll * .3, fold=.3)

def zz_plant(B, R, H, z0, rng, n=9):
    """ZZ plant: upright arching stems with paired glossy oval leaflets"""
    ml = leaf_mat('zz leaf', '#1d3a1e', 0.22, 0.12, var='#2c4f27'); ms = M('zz stem', '#3e5a2a', 0.4, var=('#5b6e34', 20))
    Ht = H - z0
    for i in range(n):
        az = 2 * math.pi * i / n + rng.uniform(-.3, .3); out = rng.uniform(.15, .5); L = Ht * rng.uniform(.6, 1.0)
        dirv = Vector((math.cos(az), math.sin(az), 0)); base = Vector((0.02 * math.cos(az), 0.02 * math.sin(az), z0 - .01))
        pts = [base + dirv * (R * out * (k / 9) ** 1.5) + Vector((0, 0, L * k / 9)) for k in range(10)]
        tube(B, pts, [0.009 - 0.006 * k / 9 for k in range(10)], ms, 5)
        for k in range(3, 10):
            p = pts[k]; d = (pts[min(k + 1, 9)] - pts[k - 1]).normalized(); s, u = frame_of(d)
            ll = 0.095 * (1.1 - 0.3 * k / 9)
            for sg in (-1, 1):
                ld = (s * sg + d * 0.5).normalized()
                blade(B, p, ld, d, ll, ll * 0.5, ml, 4, droop=ll * .1, fold=.15, shape='oval')
        blade(B, pts[-1], d, s, 0.06, 0.03, ml, 4, fold=.15, shape='oval')

def jade(B, R, H, z0, rng):
    """jade plant (crassula): a stout little tree, forked branches densely clad in fleshy oval leaves in opposite pairs"""
    ml = leaf_mat('jade leaf', '#4f7a3c', 0.35, 0.1, var='#7d8d45'); mt = M('jade trunk', '#6b5a3c', 0.7, var=('#857452', 25))
    Ht = H - z0
    trunk_top = Vector((0.005, 0, z0 + Ht * .22))
    tube(B, [Vector((0, 0, z0 - .01)), trunk_top], [0.02, 0.016], mt, 8)
    def leafy(p0, p1, r0):
        tube(B, [p0, p0.lerp(p1, .5), p1], [r0, r0 * .8, r0 * .6], mt, 5)
        d = (p1 - p0).normalized(); s, u = frame_of(d); L = (p1 - p0).length; n = max(2, int(L / 0.022))
        for k in range(n):
            t = 0.35 + 0.65 * k / max(n - 1, 1); p = p0.lerp(p1, t); rot = k * math.pi / 2
            sd = s * math.cos(rot) + u * math.sin(rot)
            for sg in (-1, 1):
                ld = (d * 0.55 + sd * sg).normalized(); ll = rng.uniform(.03, .042) * (0.75 if k == n - 1 else 1.0)
                blade(B, p, ld, frame_of(ld)[0], ll, ll * 0.62, ml, 4, fold=.55, shape='oval', curl=ll * .15)
    for i in range(6):
        a = 2 * math.pi * i / 6 + rng.uniform(-.3, .3)
        mid = trunk_top + Vector((R * .3 * math.cos(a), R * .3 * math.sin(a), Ht * rng.uniform(.18, .3)))
        tube(B, [trunk_top, mid], [0.011, 0.009], mt, 6)
        for j in range(2):
            b2 = a + (j - 0.5) * 0.9
            end = mid + Vector((R * .35 * math.cos(b2), R * .35 * math.sin(b2), Ht * rng.uniform(.18, .4)))
            leafy(mid, end, 0.008)

def grass(B, R, H, z0, rng, n=34):
    """ornamental grass clump (fine arching blades, green to straw tips)"""
    ml = leaf_mat('grass blade', '#7c8f4a', 0.55, 0.3, var='#b5a66a')
    for i in range(n):
        a = rng.uniform(0, 2 * math.pi); el = rng.uniform(0.9, 1.45); L = (H - z0) * rng.uniform(.8, 1.5)
        d = Vector((math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el)))
        blade(B, Vector((rng.gauss(0, .015), rng.gauss(0, .015), z0)), d, Vector((-math.sin(a), math.cos(a), 0)), L, 0.008, ml, 6,
              droop=L * rng.uniform(.3, .6), fold=.3, shape='lance')

def lantana(B, R, H, z0, rng):
    """low mounding lantana with orange/yellow flower heads"""
    ml = leaf_mat('lantana leaf', '#3f6330', 0.55, 0.25, var='#58783d')
    mf = M('lantana flower', '#e08a2c', 0.6, var=('#f2c84b', 30.0))
    Ht = H - z0
    for i in range(140):
        u = rng.uniform(0, 2 * math.pi); v = rng.uniform(0.05, 1.0)
        p = Vector((R * .85 * math.cos(u) * math.sqrt(v), R * .85 * math.sin(u) * math.sqrt(v), z0 + Ht * (1 - v) ** 0.5 * rng.uniform(.75, 1.0)))
        d = Vector((math.cos(u), math.sin(u), rng.uniform(0.2, 1.0))).normalized()
        blade(B, p, d, frame_of(d)[0], rng.uniform(.035, .05), 0.025, ml, 3, droop=.008, fold=.25, shape='oval')
    for i in range(12):                                          # flat umbels of tiny florets, not balls
        u = rng.uniform(0, 2 * math.pi); v = rng.uniform(0.0, 0.7)
        p = Vector((R * .7 * math.cos(u) * math.sqrt(v), R * .7 * math.sin(u) * math.sqrt(v), z0 + Ht * (1 - v) ** 0.5 + 0.004))
        for j in range(7):
            a = 2 * math.pi * j / 7; rr = 0.0 if j == 0 else 0.007
            ellipsoid(B, (p.x + rr * math.cos(a), p.y + rr * math.sin(a), p.z + (0.002 if j == 0 else 0)), (0.0045, 0.0045, 0.002), mf, 6, 3)

def dracaena(B, R, H, z0, rng):
    """dracaena marginata: three slender curving canes of staggered height, each crowned by a starburst of fine red-edged leaves"""
    ml = leaf_mat('dracaena leaf', '#3d6e2f', 0.4, 0.3, var='#5f7d36')
    tc = M('dracaena cane', '#7d6b55', 0.7, var=('#5e4f3e', 60.0), bump=(160.0, 0.5))
    Ht = H - z0
    for ci, fr in enumerate((1.0, 0.8, 0.62)):
        a = 2 * math.pi * ci / 3 + rng.uniform(-.4, .4); lean = rng.uniform(.06, .16)
        base = Vector((0.025 * math.cos(a), 0.025 * math.sin(a), z0 - .01)); hh = Ht * fr - 0.12
        pts = [base + Vector((lean * hh * math.cos(a) * math.sin(t / 8 * 1.6), lean * hh * math.sin(a) * math.sin(t / 8 * 1.6), hh * t / 8)) for t in range(9)]
        tube(B, pts, [0.011 - 0.004 * t / 8 for t in range(9)], tc, 6)
        top = pts[-1]
        for k in range(56):
            la = k * 2.39996 + rng.uniform(-.1, .1); el = 1.35 - 1.9 * (k / 55) ** 0.8      # upright young leaves -> drooping old ones
            d = Vector((math.cos(la) * math.cos(el), math.sin(la) * math.cos(el), math.sin(el)))
            L = rng.uniform(.16, .25) * (0.7 if k < 8 else 1.0)
            blade(B, top + Vector((0, 0, -0.004 * (k / 55) * 6)), d, Vector((-math.sin(la), math.cos(la), 0)), L, 0.013, ml, 6,
                  droop=L * (0.1 + 0.35 * k / 55), fold=.3, shape='lance')

def monstera(B, R, H, z0, rng, n=9):
    """monstera deliciosa: long arching petioles, big leaves split into finger-like lobes either side of the midrib"""
    ml = leaf_mat('monstera leaf', '#1f4424', 0.3, 0.18, var='#2f5a2d'); ms = M('monstera petiole', '#4f6a35', 0.45)
    Ht = H - z0
    for i in range(n):
        a = 2 * math.pi * i / n + rng.uniform(-.3, .3); out = rng.uniform(.2, .6)
        dirv = Vector((math.cos(a), math.sin(a), 0)); L = rng.uniform(.3, .38)
        ph = Ht * rng.uniform(.5, .85) - L * .35
        base = Vector((0.02 * math.cos(a), 0.02 * math.sin(a), z0 - .01))
        pts = [base + dirv * (R * .45 * out * (k / 6) ** 1.5) + Vector((0, 0, ph * math.sin(k / 6 * math.pi * .5))) for k in range(7)]
        tube(B, pts, [0.009 - 0.003 * k / 6 for k in range(7)], ms, 6)
        d = ((pts[-1] - pts[-2]).normalized() * 0.55 + dirv * 0.7 + Vector((0, 0, 0.05))).normalized()
        side = Vector((-math.sin(a), math.cos(a), 0)); up = side.cross(d).normalized()
        if up.z < 0: up = -up
        p0 = pts[-1]
        blade(B, p0, d, side, L, L * 0.16, ml, 8, droop=L * .25, fold=.05, shape='strap')   # midrib strip
        for k in range(7):                               # lobes either side; the gaps between them read as the fenestration slits
            t = 0.1 + 0.85 * k / 6; c = p0 + d * (L * t) + Vector((0, 0, -L * .25 * t * t))
            w = L * 0.5 * math.sin(math.pi * min(t * 1.05, .98)) ** 0.6
            for sg in (-1, 1):
                ld = (side * sg + d * (0.25 + 0.2 * t)).normalized()
                blade(B, c, ld, d, w, L * 0.155, ml, 4, droop=w * .2, fold=.04, shape='strap')

def olive(B, R, H, z0, rng):
    """small olive tree: twisted grey trunk, a few branches, an airy canopy of narrow silver-green leaves"""
    ml = leaf_mat('olive leaf', '#6e7b55', 0.55, 0.2, var='#a3a98a'); mt = M('olive bark', '#6f6a5e', 0.8, var=('#8d877a', 30.0), bump=(120.0, 0.6))
    Ht = H - z0; top = Vector((0.02, 0.01, z0 + Ht * .42))
    pts = [Vector((0, 0, z0 - .01)).lerp(top, t / 5) + Vector((0.015 * math.sin(t * 1.7), 0.012 * math.cos(t * 2.3), 0)) for t in range(6)]
    tube(B, pts, [0.022 - 0.006 * t / 5 for t in range(6)], mt, 7)
    for i in range(6):
        a = 2 * math.pi * i / 6 + rng.uniform(-.3, .3)
        end = top + Vector((R * .55 * math.cos(a), R * .55 * math.sin(a), Ht * rng.uniform(.3, .55)))
        bp = [top.lerp(end, t / 4) + Vector((0, 0, 0.03 * math.sin(t / 4 * math.pi))) for t in range(5)]
        tube(B, bp, [0.011 - 0.006 * t / 4 for t in range(5)], mt, 5)
        for k in range(2, 5):
            for j in range(48):
                q = bp[k] + Vector((rng.gauss(0, R * .14), rng.gauss(0, R * .14), rng.gauss(0, Ht * .07)))
                if q.z > H: q.z = H - .01
                d = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-.5, .8))).normalized()
                blade(B, q, d, frame_of(d)[0], rng.uniform(.055, .075), 0.014, ml, 3, droop=.008, fold=.2, shape='lance')

def fiddle_leaf(B, R, H, z0, rng):
    """fiddle-leaf fig as a standard: a straight trunk with large violin-shaped glossy leaves spiralling up the top half"""
    ml = leaf_mat('fiddle leaf', '#2a4a22', 0.3, 0.15, var='#3d5f2c'); mt = M('fig trunk', '#7a6a55', 0.7, var=('#8e7f69', 40.0))
    Ht = H - z0; top = Vector((0.01, 0, z0 + Ht * .9))
    pts = [Vector((0, 0, z0 - .01)).lerp(top, t / 7) for t in range(8)]
    tube(B, pts, [0.018 - 0.01 * t / 7 for t in range(8)], mt, 6)
    nl = 26
    for k in range(nl):
        f = k / (nl - 1); p = Vector((0, 0, z0 - .01)).lerp(top, 0.38 + 0.62 * f)
        la = k * 2.39996; el = 0.15 + 0.6 * f
        d = Vector((math.cos(la) * math.cos(el), math.sin(la) * math.cos(el), math.sin(el)))
        L = (0.3 - 0.1 * f) * rng.uniform(.9, 1.08)
        tube(B, [p, p + d * 0.025], 0.003, mt, 4)
        blade(B, p + d * 0.025, d, Vector((-math.sin(la), math.cos(la), 0)), L, L * 0.62, ml, 10, droop=L * (.3 - .15 * f), fold=.12,
              shape='paddle', curl=L * rng.uniform(-.08, .08))

def barrel_cactus(B, R, H, z0, rng):
    """golden barrel cactus: a ribbed globe with a woolly crown"""
    mc = M('cactus skin', '#3f6b35', 0.5, var=('#5d8a45', 12.0), bump=(160.0, 0.5)); mw = M('cactus wool', '#d9c27a', 0.9)
    r = min(R * 0.75, (H - z0) * 0.55)
    prof = [(0, z0 - .005)] + [(r * math.sin(math.pi * i / 12) * (1.0 if i < 12 else 0), z0 + r * (1 - math.cos(math.pi * i / 12)) * 0.9) for i in range(1, 12)] + [(0, z0 + r * 1.8)]
    lathe(B, prof, mc, 72, ribs=18, rib_amp=0.1, rib_from=z0)
    ma = M('cactus areole', '#e8d9a8', 0.9)
    for k in range(18):                                  # areoles with short golden spines along each rib crest
        a = 2 * math.pi * k / 18
        for j in range(2, 11, 2):
            th = math.pi * j / 12; rr = r * math.sin(th) * 1.1; zz = z0 + r * (1 - math.cos(th)) * 0.9
            p = Vector((rr * math.cos(a), rr * math.sin(a), zz))
            ellipsoid(B, p, (0.003, 0.003, 0.003), ma, 5, 3)
            for sp in (-0.4, 0.4):
                d = Vector((math.cos(a + sp), math.sin(a + sp), 0.3)).normalized()
                tube(B, [p, p + d * 0.012], 0.0006, ma, 3)
    lathe(B, [(0, z0 + r * 1.8), (r * .25, z0 + r * 1.76), (r * .2, z0 + r * 1.84), (0, z0 + r * 1.86)], mw, 24)

def kalanchoe(B, R, H, z0, rng):
    """kalanchoe: glossy scalloped leaves in a low mound, held up by a dome of small flame-orange flower clusters"""
    ml = leaf_mat('kalanchoe leaf', '#2f5a2a', 0.3, 0.15, var='#467233'); mf = M('kalanchoe flower', '#e8562a', 0.6, var=('#f28c2c', 40.0))
    Ht = H - z0
    for i in range(24):
        a = i * 2.39996; el = rng.uniform(0.15, 0.8)
        d = Vector((math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el)))
        L = rng.uniform(.055, .075)
        blade(B, Vector((0, 0, z0 + 0.01)), d, Vector((-math.sin(a), math.cos(a), 0)), L, L * 0.7, ml, 5, droop=L * .2, fold=.25, shape='oval')
    for i in range(9):
        u = rng.uniform(0, 2 * math.pi); v = rng.uniform(0, 0.6)
        c = Vector((R * .55 * math.cos(u) * math.sqrt(v), R * .55 * math.sin(u) * math.sqrt(v), z0 + Ht * (0.75 + 0.25 * (1 - v))))
        tube(B, [Vector((c.x * .3, c.y * .3, z0 + .02)), c], 0.002, mat_stem(), 4)
        for j in range(8):
            q = c + Vector((rng.gauss(0, .012), rng.gauss(0, .012), rng.gauss(0, .006)))
            ellipsoid(B, q, (0.006, 0.006, 0.004), mf, 6, 4)

def peperomia(B, R, H, z0, rng):
    """peperomia: a dense low mound of round, glossy, slightly cupped leaves on short red stalks"""
    ml = leaf_mat('peperomia leaf', '#2c5a2c', 0.25, 0.15, var='#4a7a3a'); ms = M('peperomia stalk', '#8a3a3a', 0.5)
    Ht = H - z0
    for i in range(34):
        a = i * 2.39996 + rng.uniform(-.2, .2); v = rng.uniform(0, 1)
        top = Vector((R * .6 * math.cos(a) * v, R * .6 * math.sin(a) * v, z0 + Ht * (1 - .55 * v) * rng.uniform(.75, 1.0)))
        tube(B, [Vector((0, 0, z0)), top], 0.0018, ms, 4)
        d = Vector((math.cos(a) * .6, math.sin(a) * .6, 0.5)).normalized(); L = rng.uniform(.045, .06)
        blade(B, top, d, Vector((-math.sin(a), math.cos(a), 0)), L, L * 0.9, ml, 5, fold=.25, shape='oval', curl=-L * .15)

def rubber(B, R, H, z0, rng):
    """rubber plant (ficus elastica): three canes of staggered height, large glossy oval leaves held out horizontally, red sheath tips"""
    ml = leaf_mat('rubber leaf', '#1c2f1b', 0.25, 0.12, var='#2f4527'); ms = M('rubber stem', '#5b4a35', 0.6)
    msh = leaf_mat('rubber sheath', '#9a3b2c', 0.4, 0.3, var='#b85a3c')
    Ht = H - z0
    for sx, fr in enumerate((1.0, 0.8, 0.62, 0.45)):
        az = 2 * math.pi * sx / 4 + rng.uniform(-.3, .3)
        base = Vector((0.025 * math.cos(az), 0.025 * math.sin(az), z0 - 0.01))
        top = base + Vector((0.05 * math.cos(az), 0.05 * math.sin(az), Ht * fr * 0.93))
        pts = [base.lerp(top, t / 7) for t in range(8)]
        tube(B, pts, [0.012 - 0.006 * t / 7 for t in range(8)], ms, 6)
        nl = 12 if fr > 0.5 else 8
        for k in range(nl):
            t = 0.12 + 0.88 * k / (nl - 1); p = base.lerp(top, t)
            la = az + k * 2.4 + rng.uniform(-.25, .25); f = k / (nl - 1)
            L = (0.24 - 0.08 * f) * rng.uniform(.9, 1.08)
            el = 0.05 + 0.55 * f                                       # lower leaves near horizontal, young leaves upright
            d = Vector((math.cos(la) * math.cos(el), math.sin(la) * math.cos(el), math.sin(el))).normalized()
            pet = p + d * 0.03; tube(B, [p, pet], 0.003, ms, 4)          # short petiole
            blade(B, pet, d, Vector((-math.sin(la), math.cos(la), 0)), L, L * 0.5, ml, 10, droop=L * (.32 - .2 * f), fold=.1, shape='oval')
        blade(B, top, Vector((0.05, 0, 1)), Vector((1, 0, 0)), 0.06, 0.016, msh, 4, fold=.6, shape='lance')   # new-leaf sheath

def snake(B, R, H, z0, rng, n=15):
    m = snake_mat()
    for i in range(n):
        r = R * rng.uniform(0, .7); a = rng.uniform(0, 2 * math.pi)
        base = Vector((r * math.cos(a), r * math.sin(a), z0 - 0.01))
        tilt = Vector((math.cos(a), math.sin(a), 0)) * rng.uniform(0.05, 0.22)
        d = (Vector((0, 0, 1)) + tilt).normalized()
        L = (H - z0) * rng.uniform(0.55, 1.0)
        side = Vector((-math.sin(a + 1.0), math.cos(a + 1.0), 0))
        blade(B, base, d, side, L, rng.uniform(0.05, 0.075), m, 10, droop=0.0, fold=0.35, shape='strap', twist=rng.uniform(-.8, .8))

def bougainvillea(B, R, H, z0, rng):
    """bougainvillea trained as a loose bush: many arching canes, foliage along their upper two-thirds, magenta bract clusters at the tips"""
    ml = leaf_mat('bougainvillea leaf', '#3d6a2c', 0.5, 0.25, var='#55813a')
    mb = leaf_mat('bougainvillea bract', '#b8226e', 0.55, 0.45, var='#d14a8c'); mt = mat_twig()
    Ht = H - z0
    for i in range(11):
        a = 2 * math.pi * i / 11 + rng.uniform(-.3, .3); top = Ht * rng.uniform(.55, 1.0); out = rng.uniform(.5, 1.0)
        base = Vector((rng.gauss(0, .02), rng.gauss(0, .02), z0)); pts = []
        for k in range(10):
            t = k / 9; rr = R * out * (t ** 1.2)
            pts.append(base + Vector((rr * math.cos(a + t * .5), rr * math.sin(a + t * .5), top * math.sin(t * math.pi * 0.55) / math.sin(math.pi * 0.55))))
        tube(B, pts, [0.009 * (1 - .7 * k / 9) for k in range(10)], mt, 5)
        for k in range(3, 10):
            p = pts[k]; f = k / 9
            for j in range(6):
                q = p + Vector((rng.gauss(0, .045), rng.gauss(0, .045), rng.gauss(0, .035)))
                if math.hypot(q.x, q.y) > R: q.x, q.y = q.x * R / math.hypot(q.x, q.y), q.y * R / math.hypot(q.x, q.y)
                if q.z > H: q.z = H - 0.01
                d = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-.2, .7))).normalized(); s, u = frame_of(d)
                if rng.random() < 0.15 + 0.55 * f:
                    for bb in range(3):           # papery bract triad
                        bd = (d + s * math.cos(bb * 2.1) * .8 + u * math.sin(bb * 2.1) * .8).normalized()
                        blade(B, q, bd, frame_of(bd)[0], 0.034, 0.028, mb, 3, fold=.5, shape='oval')
                else:
                    blade(B, q, d, s, rng.uniform(.045, .065), 0.032, ml, 3, droop=.012, fold=.2, shape='oval')

def strelitzia(B, R, H, z0, rng, n=12):
    """bird of paradise: fan of long arching petioles, big folded paddle blades with a pale midrib, a few split edges"""
    ml = leaf_mat('strelitzia leaf', '#2f5a37', 0.4, 0.25, var='#4c7448'); ms = M('strelitzia petiole', '#6a7d48', 0.5, var=('#4f6338', 15))
    Ht = H - z0
    for i in range(n):
        a = math.pi * (i / (n - 1) - 0.5) * 1.6 + rng.uniform(-.15, .15)      # leaves fan out in one plane, like the real plant
        a += math.pi * (i % 2)                                                 # alternate sides of the fan
        lean = rng.uniform(0.06, 0.26); L = Ht * rng.uniform(.36, .6)
        base = Vector((0.015 * math.cos(a), 0.015 * math.sin(a), z0 - .01))
        dirv = Vector((math.cos(a), math.sin(a), 0))
        pts = [base + dirv * (L * lean * (k / 6) ** 1.4) + Vector((0, 0, L * k / 6)) for k in range(7)]
        tube(B, pts, [0.010 - 0.004 * k / 6 for k in range(7)], ms, 6)
        bl = min((H - pts[-1].z) * .95, 0.46) * rng.uniform(.8, 1.0)
        if bl < 0.12: continue
        bd = ((pts[-1] - pts[-2]).normalized() + dirv * 0.15).normalized()
        blade(B, pts[-1], bd, Vector((-math.sin(a), math.cos(a), 0)), bl, bl * 0.38, ml, 14, droop=bl * .22,
              fold=.32, shape='paddle', twist=rng.uniform(-.35, .35), curl=bl * rng.uniform(-.12, .12))

def echeveria(B, R, z0, rng, rosettes=((0, 0, 1.0),)):
    ml = leaf_mat('echeveria leaf', '#7f9c84', 0.55, 0.2, var='#c49aa0')
    for (cx, cy, s) in rosettes:
        c = Vector((cx, cy, z0))
        for ring in range(4):
            nl = 6 + ring * 2; L = R * s * (0.75 - 0.15 * ring); el = 0.15 + ring * 0.35
            for k in range(nl):
                a = 2 * math.pi * k / nl + ring * 0.4
                d = Vector((math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el)))
                blade(B, c + Vector((0, 0, 0.004 * ring)), d, Vector((-math.sin(a), math.cos(a), 0)), L, L * .55, ml, 4, fold=.35, shape='oval', curl=-L * .2)

def aloe(B, R, H, z0, rng, n=12):
    ml = leaf_mat('aloe leaf', '#6f8f5b', 0.45, 0.25, var='#8aa572')
    for i in range(n):
        a = 2 * math.pi * i / n * 1.618 * 3; el = rng.uniform(0.6, 1.2)
        d = Vector((math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el)))
        L = (H - z0) * rng.uniform(.7, 1.05) / max(math.sin(el), .5)
        blade(B, Vector((0, 0, z0 - .005)), d, Vector((-math.sin(a), math.cos(a), 0)), min(L, R * 2.3), 0.045, ml, 6, droop=L * .15, fold=.6, shape='lance')

# ---------------------------------------------------------------------------------------------------------------- scene helpers
def world_bb(objs):
    lo = Vector((1e9,) * 3); hi = Vector((-1e9,) * 3); ok = False
    for o in objs:
        if o.type != 'MESH': continue
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c); lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w)); ok = True
    return (lo, hi) if ok else (None, None)

def get_root(name):
    o = bpy.data.objects.get(name)
    if o is None: LOG['skipped'].append(name + ' (missing)'); return None
    if o.name.startswith(('v7', 'v8')): LOG['skipped'].append(name + ' (v7/v8 owned)'); return None
    return o

def remove_tree(o):
    objs = [o] + list(o.children_recursive)
    for k in reversed(objs):
        LOG['removed'].append(k.name); bpy.data.objects.remove(k, do_unlink=True)

def cols_of(r):
    cols = list(r.users_collection)
    for k in r.children_recursive:
        if k.type == 'MESH': cols = cols or list(k.users_collection)
    return cols

def link(o, cols):
    for c in (cols or [bpy.context.scene.collection]): c.objects.link(o)

def _tag_src(o):
    if LOG['removed']: o['v8_replaces'] = LOG['removed'][-1]

def place(o, lo, hi, like, keep_h=True, max_h=None, fit='xy', margin=0.0, stretch=1.0, soft=False):
    """scale o (built around origin, standing on z=0) to fit the [lo,hi] footprint, centre it there, bottom at lo.z + 1 mm"""
    bpy.context.view_layer.update()
    blo, bhi = Vector(map(min, *[Vector(c) for c in o.bound_box])), Vector(map(max, *[Vector(c) for c in o.bound_box]))
    w, d, h = bhi - blo
    tw, td, th = (hi.x - lo.x) - margin, (hi.y - lo.y) - margin, (hi.z - lo.z)
    s = min(tw / max(w, 1e-4), td / max(d, 1e-4), 1.0e3)
    if max_h: s = min(s, max_h / max(h, 1e-4))
    s = min(s, 1.0)                              # never enlarge: built at the intended size, shrink only to fit
    sz = s
    if stretch > 1.0 and max_h: sz = min(s * stretch, max_h / max(h, 1e-4), 1.0)   # plants: let height recover up to `stretch` x
    o.scale = (s, s, sz)
    cx, cy = (lo.x + hi.x) / 2, (lo.y + hi.y) / 2
    zs = support_z(cx, cy, s * w * 0.5, s * d * 0.5, lo.z, lowest=soft)   # a soft cushion straddling a rug edge settles onto the lower surface
    o.location = (cx - s * (blo.x + bhi.x) / 2, cy - s * (blo.y + bhi.y) / 2, zs + 0.001 - sz * blo.z)
    link(o, like); LOG['created'].append(o.name); _tag_src(o); return o

VEG = ('Shrub', 'fern', 'leaves', 'Plant', 'plant', 'grass', 'lantana')
def support_z(cx, cy, rx, ry, z_hint, lowest=False):
    """top of whatever is under the footprint (floor, rug, console top...): highest hit of 5 downward rays started 6 cm above the old base.
    Foliage (ferns, leaves) is not a support: rays pass through it."""
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); best = None
    for fx, fy in ((0, 0), (.6, 0), (-.6, 0), (0, .6), (0, -.6)):
        org = Vector((cx + fx * rx, cy + fy * ry, z_hint + 0.06))
        for _ in range(8):
            ok, loc, nrm, idx, ob, mw = bpy.context.scene.ray_cast(dg, org, Vector((0, 0, -1)), distance=0.5)
            if not ok: break
            if any(k in ob.name for k in VEG) or (ob.parent and any(k in ob.parent.name for k in VEG)):
                org = loc - Vector((0, 0, 1e-4)); continue
            if best is None or (loc.z < best if lowest else loc.z > best): best = loc.z
            break
    return z_hint if best is None else best

# room rectangles (x0, y0, x1, y1) from tour/rooms.json; a replacement is kept >= 4 cm inside its room's walls
ROOMS = {'Foyer': (1.04, 3.5, 3.38, 5.69),   # foyer opens to the living room on its south side (no wall at y = 4.02)
         'Living': (1.03, -0.49, 4.49, 4.02), 'Dining': (-3.47, -0.41, 1.03, 4.02),
         'Family Lounge': (-3.47, -5.36, 1.03, -0.41), 'Master Bedroom': (-4.82, -9.11, 1.03, -5.46), 'Bedroom 2': (-7.87, -5.36, -3.57, -2.01),
         'Bedroom 3': (4.59, -0.49, 9.55, 4.02), 'Deck & Terrace Garden': (1.15, -5.8, 9.0, -0.6), 'West Balcony': (-9.6, -7.7, -8.07, 8.9)}
def clamp_to_room(src, lo, hi, m=0.04):
    room = src.split(' – ')[0]; r = ROOMS.get(room)
    if not r: return lo, hi
    lo, hi = lo.copy(), hi.copy()
    for ax, (a, b) in ((0, (r[0], r[2])), (1, (r[1], r[3]))):
        if lo[ax] < a + m: d = a + m - lo[ax]; lo[ax] += d; hi[ax] = max(hi[ax], lo[ax] + 0.1)
        if hi[ax] > b - m: d = hi[ax] - (b - m); hi[ax] -= d; lo[ax] = min(lo[ax], hi[ax] - 0.1)
    return lo, hi

def _bvh(o, dg):
    bm = bmesh.new(); bm.from_object(o, dg); bm.transform(o.matrix_world); t = BVHTree.FromBMesh(bm); bm.free(); return t
def clashes(o, ignore=()):
    """mesh objects (other than o, its support band and foliage) that o's geometry overlaps"""
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    ps = [o.matrix_world @ Vector(c) for c in o.bound_box]; lo = Vector(map(min, *ps)); hi = Vector(map(max, *ps))
    tb = None; out = []
    for k in bpy.context.scene.objects:
        if k is o or k.type != 'MESH' or k.hide_render or k.name in ignore: continue
        if any(v in k.name for v in VEG) or (k.parent and any(v in k.parent.name for v in VEG)): continue
        qs = [k.matrix_world @ Vector(c) for c in k.bound_box]; klo = Vector(map(min, *qs)); khi = Vector(map(max, *qs))
        if any(klo[i] > hi[i] or khi[i] < lo[i] for i in range(3)): continue
        if khi.z < lo.z + 0.008: continue                          # the support itself (floor / rug / table top)
        tb = tb or _bvh(o, dg)
        if tb.overlap(_bvh(k, dg)): out.append(k.name)
    return out

def resolve(o, room_src):
    """nudge towards the room centre, then shrink, until o clears walls / curtains / furniture (max 25 cm, 3 shrinks)"""
    r = ROOMS.get(room_src.split(' – ')[0])
    hit = clashes(o)
    if not hit: return
    c0 = o.location.copy(); ctr = Vector(((r[0] + r[2]) / 2, (r[1] + r[3]) / 2, 0)) if r else None
    for step in range(1, 6):
        if ctr is None: break
        d = (ctr - Vector((c0.x, c0.y, 0))); d.z = 0
        if d.length < 1e-6: break
        o.location = c0 + d.normalized() * 0.05 * step
        if not clashes(o): LOG['moved'].append(f'{o.name}: nudged {5 * step} cm towards the room centre to clear {hit[:3]}'); return
    o.location = c0
    for k in range(3):
        sc = o.scale.copy(); bz = o.matrix_world.translation.z
        o.scale = (sc.x * 0.9, sc.y * 0.9, sc.z * 0.95)
        if not clashes(o): LOG['moved'].append(f'{o.name}: scaled down to clear {hit[:3]}'); return
    LOG['skipped'].append(f'{o.name}: still touches {clashes(o)[:3]}')

def already(tag): return bpy.data.objects.get(PFX + tag) is not None

# ---------------------------------------------------------------------------------------------------------------- swaps
def swap_floor_plant(src, tag, species, potkind, seed, pot_r=None, pot_h=None, adjust=None):
    if already(tag): return
    r = get_root(src)
    if r is None: return
    lo, hi = world_bb([r] + list(r.children_recursive)); like = cols_of(r)
    if adjust:                                   # (dx0, dy0, dx1, dy1): pull the footprint off a wall / curtain the old piece clipped into
        lo = lo + Vector((adjust[0], adjust[1], 0)); hi = hi + Vector((adjust[2], adjust[3], 0))
        LOG['moved'].append(f'{tag}: footprint adjusted by {adjust} vs {src} to clear the wall/curtain it clipped')
    lo, hi = clamp_to_room(src, lo, hi)
    W = min(hi.x - lo.x, hi.y - lo.y); Hh = hi.z - lo.z
    rng = random.Random(seed); B = Builder()
    R = pot_r or W * 0.36; PH = pot_h or Hh * 0.3
    if potkind: zs = pot(B, potkind, R, PH); soil(B, R * 0.9, zs)
    else: zs = 0.0
    hp = Hh * 1.0
    if species == 'zz': hp = min(Hh, 0.85)
    if species == 'kalanchoe': hp = min(Hh, 0.34)
    if species == 'peperomia': hp = min(Hh, 0.32)
    if species == 'jade': hp = min(Hh, 0.55)                       # ZZ stays knee-high; a 1.4 m ZZ reads as a stick bundle
    if species == 'areca': areca(B, W * 0.5, hp, zs, rng)
    elif species == 'rubber': rubber(B, W * 0.5, hp, zs, rng)
    elif species == 'snake': snake(B, R * 0.85, hp, zs, rng)
    elif species == 'bougainvillea': bougainvillea(B, W * 0.45, hp, zs, rng)
    elif species == 'strelitzia': strelitzia(B, W * 0.3, hp, zs, rng)
    elif species == 'echeveria': echeveria(B, R * 1.05, zs, rng, ((-R * .3, -R * .15, 1.0), (R * .38, R * .2, 0.8), (-R * .05, R * .45, 0.65)))
    elif species == 'aloe': aloe(B, R, hp, zs, rng)
    elif species == 'cactus': barrel_cactus(B, R, hp, zs, rng)
    elif species == 'kalanchoe': kalanchoe(B, R * 1.1, hp, zs, rng)
    elif species == 'peperomia': peperomia(B, R * 1.1, hp, zs, rng)
    elif species == 'monstera': monstera(B, W * 0.5, hp, zs, rng)
    elif species == 'olive': olive(B, W * 0.5, hp, zs, rng)
    elif species == 'fiddle': fiddle_leaf(B, W * 0.5, hp, zs, rng)
    elif species == 'dracaena': dracaena(B, W * 0.5, hp, zs, rng)
    elif species == 'zz': zz_plant(B, W * 0.4, hp, zs, rng)
    elif species == 'jade': jade(B, R * 1.3, hp, zs, rng)
    elif species == 'grass': grass(B, W * 0.5, hp, zs, rng)
    elif species == 'lantana': lantana(B, W * 0.5, hp, zs, rng)
    o = B.emit(tag); remove_tree(r)
    small = species in ('cactus', 'kalanchoe', 'peperomia', 'jade', 'echeveria', 'aloe')
    if small:                                    # little pots: never stretch tall-and-thin; allow 6 cm more footprint each side
        place(o, lo - Vector((0.06, 0.06, 0)), hi + Vector((0.06, 0.06, 0)), like, max_h=Hh * 1.2)
    else:
        place(o, lo, hi, like, max_h=Hh * 1.05, stretch=1.3)
    resolve(o, src)

def swap_foyer_vase():
    tag = 'Foyer matka with dried grass'
    if already(tag): return
    r = get_root('Foyer – Vase #4')
    if r is None: return
    lo, hi = world_bb([r] + list(r.children_recursive)); like = cols_of(r)
    rng = random.Random(4); B = Builder(); R = 0.085; H = 0.17
    prof = [(0, 0), (R * .5, 0), (R * .85, H * .18), (R, H * .5), (R * .88, H * .8), (R * .5, H * .93), (R * .55, H), (R * .45, H), (R * .42, H * .9), (0, H * .88)]
    lathe(B, chaikin(prof), mat_terracotta(), 64, ribs=30, rib_amp=0.02, rib_from=H * 0.12)
    md = mat_dry()
    for i in range(9):
        a = rng.uniform(0, 2 * math.pi); lean = rng.uniform(.05, .3)
        d = Vector((lean * math.cos(a), lean * math.sin(a), 1)).normalized(); L = rng.uniform(.26, .36)
        base = Vector((0.01 * math.cos(a), 0.01 * math.sin(a), H * .85))
        pts = [base + d * (L * t / 6) + Vector((0, 0, -0.03 * (t / 6) ** 2)) for t in range(7)]
        tube(B, pts, 0.0018, md, 4)
        tip = pts[-1]; ellipsoid(B, tip + d * 0.045, (0.011, 0.011, 0.05), md, 8, 6)
    o = B.emit(tag); remove_tree(r); place(o, lo, hi + Vector((0.03, 0.03, 0)), like)

def swap_dining_vase():
    tag = 'Dining celadon vase with tuberose'
    if already(tag): return
    r = get_root('Dining – Vase #36')
    if r is None: return
    lo, hi = world_bb([r] + list(r.children_recursive)); like = cols_of(r)
    rng = random.Random(36); B = Builder(); R = 0.065; H = 0.24
    prof = [(0, 0), (R * .6, 0), (R * .65, .006), (R, H * .3), (R * .9, H * .55), (R * .32, H * .8), (R * .26, H * .93), (R * .34, H), (R * .26, H), (R * .2, H * .9), (0, H * .85)]
    lathe(B, chaikin(prof), mat_celadon(), 56)
    mw = leaf_mat('tuberose bud', '#f3efe3', 0.6, 0.35); ms = mat_stem()
    for i in range(5):
        a = 2 * math.pi * i / 5 + rng.uniform(-.3, .3); lean = rng.uniform(.06, .22)
        d = Vector((lean * math.cos(a), lean * math.sin(a), 1)).normalized(); L = rng.uniform(.2, .3)
        base = Vector((0, 0, H * .9)); tip = base + d * L
        tube(B, [base.lerp(tip, t / 4) for t in range(5)], 0.0025, ms, 4)
        for k in range(9):               # buds spiralling along the top third
            t = 0.62 + 0.38 * k / 8; p = base.lerp(tip, t); ba = k * 2.4
            off = Vector((math.cos(ba), math.sin(ba), 0)) * 0.008
            ellipsoid(B, p + off, (0.0065, 0.0065, 0.014 * (1 - 0.4 * k / 8)), mw, 6, 5)
    o = B.emit(tag); remove_tree(r); place(o, lo, hi + Vector((0.02, 0.02, 0)), like)

def swap_dining_bowl():
    tag = 'Dining mango-wood bowl with pomegranates'
    if already(tag): return
    r = get_root('Dining – Urli #35')
    if r is None: return
    lo, hi = world_bb([r] + list(r.children_recursive)); like = cols_of(r)
    rng = random.Random(35); B = Builder(); R = 0.15; H = 0.075
    prof = [(0, 0), (R * .45, 0), (R * .5, .008), (R * .88, H * .55), (R, H), (R * .93, H), (R * .82, H * .55), (R * .4, H * .25), (0, H * .25)]
    lathe(B, prof, mat_mango(), 64)
    mp = mat_pomegranate(); mc = M('pomegranate crown', '#6e2a20', 0.6)
    for (x, y, s) in ((-0.045, -0.02, 1.0), (0.05, -0.03, 0.95), (0.0, 0.05, 1.05), (0.07, 0.055, 0.85)):
        rr = 0.036 * s; z = H * .25 + rr * 0.92 + (0.012 if abs(x) > 0.06 else 0.0)
        ellipsoid(B, (x, y, z), (rr, rr, rr * .92), mp, 16, 10)
        lathe(B, [(0, z + rr * .85), (rr * .22, z + rr * .9), (rr * .18, z + rr * 1.12), (rr * .12, z + rr * 1.12), (0, z + rr * 1.0)], mc, 6)
    o = B.emit(tag); remove_tree(r); place(o, lo, hi + Vector((0.02, 0.02, 0)), like)

def swap_dining_console_urli():
    tag = 'Dining brass candle stands'
    if already(tag): return
    r = get_root('Dining – Urli #45')
    if r is None: return
    lo, hi = world_bb([r] + list(r.children_recursive)); like = cols_of(r)
    B = Builder(); mb = mat_brass(); mw = mat_wax(); mk = mat_wick(); mf = flame_mat()
    for (y, hgt, rb) in ((-0.1, 0.30, 0.058), (0.1, 0.21, 0.052)):
        prof = [(0, 0), (rb, 0), (rb, .008), (rb * .8, .016), (rb * .35, .03), (rb * .3, .05), (rb * .55, .06), (rb * .3, .07), (rb * .2, hgt * .55),
                (rb * .45, hgt * .6), (rb * .2, hgt * .65), (rb * .2, hgt - .025), (rb * .8, hgt - .012), (rb * .85, hgt), (0, hgt)]
        lathe(B, prof, mb, 40, cy=y)
        ch = 0.09 if hgt > .2 else 0.07; cr = 0.026
        lathe(B, [(0, hgt), (cr, hgt), (cr, hgt + ch), (cr * .85, hgt + ch + .004), (0, hgt + ch + .002)], mw, 32, cy=y)
        lathe(B, [(0, hgt + ch), (0.0012, hgt + ch), (0.0012, hgt + ch + .012), (0, hgt + ch + .012)], mk, 6, cy=y)
        z = hgt + ch + 0.008
        lathe(B, [(0, z), (0.0045, z + .006), (0.005, z + .012), (0.003, z + .022), (0, z + .032)], mf, 12, cy=y)
    o = B.emit(tag); remove_tree(r)
    # footprint: keep the urli's x (console depth) and widen along the console (y) to hold two stands
    c = (lo + hi) / 2; place(o, Vector((c.x - 0.07, c.y - 0.2, lo.z)), Vector((c.x + 0.07, c.y + 0.2, hi.z)), like)

def swap_foyer_mirror():
    tag = 'Foyer carved teak arched mirror'
    if already(tag): return
    r = get_root('Foyer – Mirror #2')
    if r is None: return
    lo, hi = world_bb([r] + list(r.children_recursive)); like = cols_of(r)
    B = Builder(); mt = mat_teak(); mg = mat_mirror(); mb = mat_brass()
    W = 0.62; Hm = 0.86; T = 0.035; fw = 0.07                 # built in X-Z plane, back face at y=0, facing -Y
    def arch(w, h, n=24):                                          # outline (x, z) of a round-headed arch, bottom at z=0
        rr = w / 2; pts = [(-rr, 0.0), (-rr, h - rr)]
        pts += [(-rr * math.cos(math.pi * i / n), h - rr + rr * math.sin(math.pi * i / n)) for i in range(1, n)]
        pts += [(rr, h - rr), (rr, 0.0)]; return pts
    def ring(outer, inner, y0, y1, m):                             # extrude the band between two arch outlines of equal point count
        vo0 = [B.v((x, y0, z)) for x, z in outer]; vo1 = [B.v((x, y1, z)) for x, z in outer]
        vi0 = [B.v((x, y0, z)) for x, z in inner]; vi1 = [B.v((x, y1, z)) for x, z in inner]
        n = len(outer)
        for i in range(n - 1):
            B.face([vo1[i], vo1[i + 1], vi1[i + 1], vi1[i]], m)    # front
            B.face([vo0[i + 1], vo0[i], vi0[i], vi0[i + 1]], m)    # back
            B.face([vo0[i], vo0[i + 1], vo1[i + 1], vo1[i]], m)    # outer edge
            B.face([vi0[i + 1], vi0[i], vi1[i], vi1[i + 1]], m)    # inner edge
        B.face([vo0[0], vo1[0], vi1[0], vi0[0]], m); B.face([vo1[-1], vo0[-1], vi0[-1], vi1[-1]], m)
    outer = arch(W, Hm); inner = arch(W - 2 * fw, Hm - fw)
    inner = [(x, max(z, fw)) for x, z in inner]; outer = [(x, max(z, fw)) for x, z in outer]   # sides start on top of the bottom rail
    # bottom rail closes the frame
    ring(outer, inner, 0.0, -T, mt)
    rbox(B, (-W / 2, -T, 0), (W / 2, 0, fw), mt)
    mid = [(x, max(z, fw)) for x, z in arch(W - fw, Hm - fw / 2)]; mid_in = [(x, max(z, fw)) for x, z in arch(W - fw - 0.016, Hm - fw / 2 - 0.008)]
    ring(mid, mid_in, -T, -T - 0.008, mt)                          # raised carved bead
    for i in range(0, len(mid) - 1, 1):                            # brass studs along the bead
        x, z = mid[i]
        if z < fw: continue
        ellipsoid(B, (x * 0.985, -T - 0.009, z - 0.004), (0.006, 0.004, 0.006), mb, 8, 4)
    # mirror glass just behind the frame front
    gl = arch(W - 2 * fw + 0.02, Hm - fw + 0.01); gl = [(x, max(z, fw - 0.01)) for x, z in gl]
    vs = [B.v((x, -0.018, z)) for x, z in gl]; B.face(list(reversed(vs)), mg)        # glass, facing -Y (into the room)
    bk = arch(W - 0.01, Hm - 0.005); bk = [(x, max(z, 0.005)) for x, z in bk]
    vb = [B.v((x, -0.004, z)) for x, z in bk]; B.face(list(reversed(vb)), mt)        # arch-shaped backing board
    o = B.emit(tag, bevel=0.0025)
    # orient: find the wall side. The thin axis of the old mirror's bb is the wall normal; the wall is on the side nearer the room edge.
    dx, dy = hi.x - lo.x, hi.y - lo.y; c = (lo + hi) / 2
    if dx < dy:          # wall plane is X = const; mirror faces +X if the wall is at lo.x
        o.rotation_euler = (0, 0, math.radians(90)); wall = lo.x
        o.location = (wall + 0.003, c.y, c.z - Hm / 2)
    else:
        wall = hi.y; o.location = (c.x, wall - 0.003, c.z - Hm / 2)
    link(o, like); LOG['created'].append(o.name); remove_tree(r)

def pillow(B, c, size, m, n=16, e=0.25):
    """superellipsoid cushion (pillowy box): size = full (x, y, z)"""
    sx, sy, sz = size[0] / 2, size[1] / 2, size[2] / 2
    sgn = lambda v, p: math.copysign(abs(v) ** p, v)
    rows = []
    for i in range(n + 1):
        th = -math.pi / 2 + math.pi * i / n; row = []
        for j in range(2 * n):
            ph = -math.pi + math.pi * j / n
            x = sgn(math.cos(th), e) * sgn(math.cos(ph), e); y = sgn(math.cos(th), e) * sgn(math.sin(ph), e); z = sgn(math.sin(th), 1.0)
            row.append(B.v((c[0] + sx * x, c[1] + sy * y, c[2] + sz * z)))
        rows.append(row)
    for i in range(n):
        for j in range(2 * n):
            q = [rows[i][j], rows[i][(j + 1) % (2 * n)], rows[i + 1][(j + 1) % (2 * n)], rows[i + 1][j]]
            if len({id(v) for v in q}) == 4: B.face(q, m)

def swap_pouf(src, tag, kind, seed):
    if already(tag): return
    r = get_root(src)
    if r is None: return
    lo, hi = world_bb([r] + list(r.children_recursive)); like = cols_of(r)
    B = Builder(); rng = random.Random(seed)
    if kind == 'kilim cushion':                      # deck: a fat kilim floor cushion, moved 7 cm so it sits wholly on the dhurrie (the pouf hung off its edge)
        lo = lo + Vector((0.1, 0, 0)); hi = hi + Vector((0.1, 0, 0)); LOG['moved'].append(f'{tag}: 10 cm +X vs {src} so it sits fully on the rug')
        mk = textile_mat('kilim'); mt = M('wool tassel', '#243a7a', 0.9)
        w = 0.56; h = 0.2
        pillow(B, (0, 0, h / 2), (w, w, h), mk, 18, 0.2)
        o = B.emit(tag)
    else:                                            # family fallback (only if the family package has not replaced #134): plain solid-teak bajot
        mt = mat_teak(); top = 0.40; th = 0.045; legh = top - th
        rbox(B, (-0.21, -0.21, legh), (0.21, 0.21, top), mt)
        rbox(B, (-0.18, -0.18, legh - 0.06), (0.18, 0.18, legh), mt)                       # apron
        for sx in (-1, 1):
            for sy in (-1, 1):
                prof = [(0, 0), (0.02, 0), (0.024, 0.02), (0.017, 0.06), (0.022, 0.1), (0.016, 0.16), (0.02, legh - 0.03), (0.024, legh), (0, legh)]
                lathe(B, chaikin(prof, 1), mt, 20, cx=sx * 0.165, cy=sy * 0.165)
        o = B.emit(tag, bevel=0.0025)
    remove_tree(r); place(o, lo - Vector((0.03, 0.03, 0)), hi + Vector((0.03, 0.03, 0)), like)

def swap_tabletop(src, tag, kind, seed):
    """coffee-table urlis (audit #25: the same urli 6x) -> a different object in the same spot"""
    if already(tag): return
    r = get_root(src)
    if r is None: return
    lo, hi = world_bb([r] + list(r.children_recursive)); like = cols_of(r)
    B = Builder(); rng = random.Random(seed)
    if kind == 'glazed bowl':                         # wide hand-thrown bowl, peacock glaze inside, raw rust clay foot
        R = 0.15; H = 0.085
        prof = [(0, 0), (R * .4, 0), (R * .45, .008), (R * .85, H * .6), (R, H), (R * .94, H), (R * .8, H * .62), (R * .35, H * .2), (0, H * .2)]
        lathe(B, chaikin(prof, 1), glaze_mat('#16707a'), 64)
        lathe(B, [(0, -0.0005), (R * .42, -0.0005), (R * .42, 0.008), (0, 0.008)], glaze_mat('#a63c22'), 48)
    else:                                             # stacked art books (varied spines) + a small antique-brass bowl
        cols = (('#c79a1e', 0.30, 0.23, 0.032), ('#16707a', 0.27, 0.21, 0.026), ('#c43c6e', 0.24, 0.18, 0.022))
        z = 0.0; mp = M('book pages', '#efe7d6', 0.8)
        for i, (c, w, d, t) in enumerate(cols):
            a = rng.uniform(-.12, .12); mc = M('book cloth ' + c, c, 0.7, var=(c, 30.0), bump=(200.0, 0.3))
            vs = []
            for (x0, y0, x1, y1, m, zz0, zz1) in ((-w / 2, -d / 2, w / 2, d / 2, mc, z, z + 0.003), (-w / 2 + .004, -d / 2 + .004, w / 2 - .004, d / 2, mp, z + .003, z + t - .003),
                                                  (-w / 2, -d / 2, w / 2, d / 2, mc, z + t - .003, z + t), (-w / 2, d / 2 - .004, w / 2, d / 2, mc, z, z + t)):
                n0 = len(B.bm.verts); rbox(B, (x0, y0, zz0), (x1, y1, zz1), m)
                B.bm.verts.ensure_lookup_table()
                for v in B.bm.verts[n0:]: v.co = Matrix.Rotation(a, 3, 'Z') @ v.co
            z += t
        R = 0.065; Hb = 0.045
        lathe(B, chaikin([(0, z), (R * .5, z), (R * .9, z + Hb * .6), (R, z + Hb), (R * .92, z + Hb), (R * .8, z + Hb * .62), (0, z + Hb * .25)], 1), mat_brass(), 48, cx=0.04, cy=0.0)
    o = B.emit(tag, bevel=0.0015 if kind != 'glazed bowl' else 0.0); remove_tree(r)
    place(o, lo - Vector((0.05, 0.05, 0)), hi + Vector((0.05, 0.05, 0)), like)

def swap_walkin_basket():
    tag = 'Walk-in teak lidded box'
    if already(tag): return
    r = get_root('Master Walk-in – basket 2')
    if r is None: return
    lo, hi = world_bb([r] + list(r.children_recursive)); like = cols_of(r)
    B = Builder(); ms = mat_teak(); ml = mat_brass()                 # solid teak box, brass rim + pull (client: no new woven pieces)
    w, d, h = (hi.x - lo.x) - 0.01, (hi.y - lo.y) - 0.01, (hi.z - lo.z) + 0.02
    t = 0.008
    rbox(B, (-w / 2, -d / 2, 0), (w / 2, d / 2, t), ms)
    rbox(B, (-w / 2, -d / 2, 0), (w / 2, -d / 2 + t, h), ms); rbox(B, (-w / 2, d / 2 - t, 0), (w / 2, d / 2, h), ms)
    rbox(B, (-w / 2, -d / 2, 0), (-w / 2 + t, d / 2, h), ms); rbox(B, (w / 2 - t, -d / 2, 0), (w / 2, d / 2, h), ms)
    rbox(B, (-w / 2 - .003, -d / 2 - .003, h - 0.014), (w / 2 + .003, d / 2 + .003, h), ms)          # overhanging teak lid
    # pull on the side facing into the walk-in (+X: the unit sits on the west wall, the aisle is east)
    rbox(B, (w / 2, -0.03, h * 0.5), (w / 2 + 0.008, 0.03, h * 0.5 + 0.012), ml)                      # antique brass pull
    o = B.emit(tag, bevel=0.0025); remove_tree(r); place(o, lo - Vector((0.004, 0.004, 0)), hi + Vector((0.004, 0.004, 0)), like)

def retexture(obj_name, kind):
    o = bpy.data.objects.get(obj_name)
    if o is None or o.name.startswith(('v7', 'v8')): LOG['skipped'].append(obj_name + ' (missing)'); return
    m = textile_mat(kind)
    for s in o.material_slots: s.material = m
    LOG['modified'].append(f'{obj_name}: material -> {m.name}')

def vary_shrubs():
    rng = random.Random(196)
    for i in range(196, 215):
        o = bpy.data.objects.get(f'West Balcony – Shrub #{i}')
        if o is None or o.get('v8_decor_varied'): continue
        bpy.context.view_layer.update()
        lo, hi = world_bb([o] + list(o.children_recursive)); c = (lo + hi) / 2
        s = rng.uniform(0.88, 1.0); yaw = rng.uniform(0, 2 * math.pi)
        # rotate + scale about the footprint centre, keep the base on its support
        piv = Vector((c.x, c.y, lo.z))
        Mt = Matrix.Translation(piv) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Scale(s, 4) @ Matrix.Translation(-piv)
        o.matrix_world = Mt @ o.matrix_world; o['v8_decor_varied'] = 1
        LOG['moved'].append(f'{o.name}: yaw {math.degrees(yaw):.0f} deg, scale {s:.2f} about its base centre')

# ---------------------------------------------------------------------------------------------------------------- inventory
DECOR_PAT = ('Pouf', 'Urli', 'Vase', 'Mirror', 'mirror', 'Plant', 'Pot plant', 'Candle', 'Books', 'basket', 'cushion', 'bolster', 'Shrub')
def inventory():
    """identity of a decor piece = sorted mesh-datablock names + materials of its parts (instances of one asset share them)"""
    import collections
    groups = collections.defaultdict(list)
    for o in bpy.data.objects:
        if o.parent is not None and not any(k in o.name for k in ('cushion', 'bolster')): continue
        if not any(k in o.name for k in DECOR_PAT) and not o.name.startswith(PFX): continue
        if o.type == 'LIGHT': continue
        parts = [o] + list(o.children_recursive); meshes = [p for p in parts if p.type == 'MESH']
        if not meshes: continue
        if any(k in o.name for k in ('cushion', 'bolster')):
            key = ('cushion/bolster', round(max(o.dimensions), 1), tuple(sorted(s.material.name.split(' – ')[-1] + '|' + ','.join(
                n.image.name for n in s.material.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image)[:40] for s in o.material_slots if s.material)))
        elif o.name.startswith(PFX): key = (o.name,)
        else:
            # generated decor (decor.py) has per-instance mesh names; identify it by its kind + material set
            kind = o.name.split(' – ')[-1].split(' #')[0]
            key = (kind, tuple(sorted({s.material.name for p in meshes for s in p.material_slots if s.material and 'glaze' not in s.material.name})))
        groups[key].append(o.name)
    return groups

def apply():
    for k in LOG: LOG[k].clear()
    before = inventory()
    swap_foyer_vase(); swap_foyer_mirror()
    swap_floor_plant('Foyer – Plant #9', 'Foyer dracaena', 'dracaena', 'brass hammered', 9, pot_r=0.15, pot_h=0.30, adjust=(0.02, -0.16, -0.03, -0.16))
    swap_dining_bowl(); swap_dining_vase(); swap_dining_console_urli()
    retexture('Bedroom 2 – Bed #95 bolster', 'dabu indigo')
    swap_floor_plant('Bedroom 3 – Plant #147', 'Bedroom 3 rubber plant', 'rubber', 'glazed #c99a22', 147, pot_r=0.13, pot_h=0.27, adjust=(-0.10, -0.04, -0.12, 0.04))
    retexture('Bedroom 3 – Bed #140 cushion 1', 'ikat rust'); retexture('Bedroom 3 – Bed #140 cushion 2', 'kantha ochre')
    swap_floor_plant('Master Bedroom – Plant #122', 'Master snake plant', 'snake', 'glazed #2b3f78', 122, adjust=(0.0, 0.24, 0.0, 0.06))
    swap_floor_plant('Master Balcony – Plant #216', 'Master Balcony bougainvillea', 'bougainvillea', 'terracotta pot', 216, pot_r=0.14, pot_h=0.26)
    swap_walkin_basket()
    swap_floor_plant('West Balcony – Plant #190', 'West Balcony bird of paradise', 'strelitzia', 'ribbed terracotta', 190, pot_r=0.17, pot_h=0.30)
    swap_floor_plant('West Balcony – Plant #192', 'West Balcony areca palm', 'areca', 'stone grey', 192, pot_r=0.17, pot_h=0.32)
    swap_floor_plant('West Balcony – Pot plant #194', 'West Balcony echeveria bowl', 'echeveria', 'celadon bowl', 194)
    swap_floor_plant('West Balcony – Pot plant #195', 'West Balcony aloe bowl', 'aloe', 'stone bowl', 195)
    swap_floor_plant('West Balcony – Plant #191', 'West Balcony ZZ plant', 'zz', 'matka terracotta', 191, pot_r=0.16, pot_h=0.30)
    swap_floor_plant('West Balcony – Pot plant #193', 'West Balcony jade plant', 'jade', 'terracotta pot', 193)
    for i in (198, 201, 204, 207, 210, 213):
        swap_floor_plant(f'West Balcony – Shrub #{i}', f'West Balcony grass clump #{i}', 'grass', None, i)
    for i in (197, 200, 203, 206, 209, 212):
        swap_floor_plant(f'West Balcony – Shrub #{i}', f'West Balcony lantana #{i}', 'lantana', None, i)
    vary_shrubs()
    # coordinator request (settle-package review): urn plant at most 2x (deck #160 + bedroom 1 remain), pumpkin pouf only as the living pair
    swap_floor_plant('Family Lounge – Plant #136', 'Family Lounge monstera', 'monstera', 'glazed #16707a', 136, pot_r=0.17, pot_h=0.34)
    swap_floor_plant('Family Lounge – Plant #137', 'Family Lounge olive tree', 'olive', 'glazed #a63c22', 137, pot_r=0.15, pot_h=0.32)
    # Living #22 sits wedged behind the corner side table + lamp + curtain: a replacement only reads as a pot peeking out, so the corner is
    # left clear instead (calm = uncluttered; decor count goes down by one)
    r = get_root('Living – Plant #22')
    if r is not None and not r.get('v8_decor_cleared'):
        remove_tree(r); LOG['modified'].append('Living – Plant #22: removed (cramped corner behind side table #19 / lamp / curtain)')
    swap_floor_plant('Deck & Terrace Garden – Plant #161', 'Deck areca palm', 'areca', 'glazed #e0951c', 161, pot_r=0.19, pot_h=0.38)
    swap_tabletop('Family Lounge – Urli #132', 'Family Lounge glazed bowl', 'glazed bowl', 132)
    swap_tabletop('Living – Urli #17', 'Living books and brass bowl', 'books', 17)
    # haworthia pot (potted_plant_04) was 10x: keep deck #166 + kitchen #57, vary the rest (deck hero colours saffron / indigo)
    swap_floor_plant('Deck & Terrace Garden – Pot plant #167', 'Deck barrel cactus', 'cactus', 'glazed #243a7a', 167)
    swap_floor_plant('Deck & Terrace Garden – Pot plant #168', 'Deck kalanchoe', 'kalanchoe', 'glazed #e0951c', 168)
    swap_floor_plant('Deck & Terrace Garden – Pot plant #183', 'Deck peperomia', 'peperomia', 'terracotta pot', 183)
    swap_floor_plant('Deck & Terrace Garden – Pot plant #184', 'Deck jade plant', 'jade', 'glazed #243a7a', 184)
    swap_floor_plant('Deck & Terrace Garden – Pot plant #185', 'Deck echeveria bowl', 'echeveria', 'glazed #e0951c', 185)
    swap_pouf('Family Lounge – Pouf #134', 'Family Lounge teak bajot stool', 'teak stool', 134)
    swap_pouf('Deck & Terrace Garden – Pouf #159', 'Deck kilim floor cushion', 'kilim cushion', 159)
    bpy.context.view_layer.update()
    after = inventory()
    def table(g): return {(' / '.join(k[:1]) if len(k) == 1 else f'{k[0]} [{"; ".join(map(str, k[1:]))[:90]}]'): len(v) for k, v in g.items()}
    tb, ta = table(before), table(after)
    LOG['duplication'] = {k: {'before': tb.get(k, 0), 'after': ta.get(k, 0)} for k in sorted(set(tb) | set(ta), key=lambda k: -tb.get(k, 0))}
    LOG['decor_count'] = {'before': sum(tb.values()), 'after': sum(ta.values())}
    return LOG

if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    src, dst = argv[0], argv[1]
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(src))
    log = apply()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(dst), compress=True)
    json.dump(log, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'v8_decor.json'), 'w'), indent=1, ensure_ascii=False)
    print(json.dumps({k: (len(v) if isinstance(v, list) else v) for k, v in log.items() if k != 'duplication'}, indent=1))
