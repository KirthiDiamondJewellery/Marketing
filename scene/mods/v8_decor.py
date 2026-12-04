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
  Round 2 (reviews/v8/decor_r1.md):
  - fern_02 x30 (deck + W. balcony) -> 2 kept; the rest regrouped into odd-numbered drifts of 9 different low plantings: scanned
    (Poly Haven, CC0, cached in scene/mods/ph_cache/) periwinkle, crystalline iceplant, wood sorrel, anthurium, calathea + modelled
    mondo grass, rain lily, two lantana mounds (orange/yellow, pink/yellow) and a river-stone + terracotta saucer group.
  - white gourd table lamp x3 -> dining pair kept; Family #128 -> rust stoneware + pleated mustard shade; Living #20 -> turned teak
    + rani-pink/leaf-green block-print shade (their room lights move into the new bulbs).
  - foyer: thrown matka (throwing rings, fire blush, irregular lip), 18 mixed pampas/bunny-tail/wheat stems; mirror rebuilt as a carved
    old-teak jharokha (cusped arch, carved spandrel rosettes, turned pilasters, dentil course + chhajja canopy, kalash finial, sill on 2
    S-corbels, recess dirt / worn high points); dracaena: 5 canes, dense heads, hammered-brass planter.
  - dining: scanned pomegranates settled in a spalted mango-wood bowl; crackle celadon with darker foot pooling; waxy tuberose florets
    with green buds; the lone taper (Candle #37) removed.
  - plants: fenestrated monstera leaves on a moss pole (reactive peacock->brown pot); snake plant with thickness, mottled banding and gold
    margins (burnt-orange reactive pot); bougainvillea with a twisted trunk and translucent two-tone bracts in a scanned clay pot on a
    saucer; rubber plant 3 canes / large oxblood-to-green leaves (mustard reactive pot, 16 cm off the curtain); areca with yellow-green
    culms and long leaflets; ZZ with swollen petioles; jade with red margins; cactus with irregular ribs; deck #183 -> scanned syngonium.
  - W. balcony pots regrouped into two clusters on the soil strip by the parapet (tiles stay 1.0 m clear), hero glazes saffron / indigo
    / peacock; family coffee table: 34 cm peacock-to-rust bowl + scanned brass pot; prints: dabu (indigo, crackle, ochre/ivory buti) on the
    bed 2 bolster, soft teal/mustard/rust ikat in bed 3, the deck floor cushion is now solid saffron with indigo piping.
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

def leaf_mat2(name, base, var=None, edge=None, edge_w=0.35, old=None, old_frac=0.0, tip=None, rough=0.4, trans=0.25, coat=0.0, bands=False):
    """leaf with per-leaf / per-vertex variation from the 'leafvc' attribute: edge colour on the margins (R), a tip/base gradient
    colour (G), and a fraction of older leaves in another colour (B = per-leaf random)"""
    full = PFX + name
    m = bpy.data.materials.get(full)
    if m: return m
    m, nt, p = _new_mat(full)
    _set(p, 'Roughness', rough); _set(p, 'Specular IOR Level', 0.45); _set(p, 'Coat Weight', coat)
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'leafvc'
    sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(at.outputs['Color'], sp.inputs[0])
    tc = nt.nodes.new('ShaderNodeTexCoord'); nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 30.0
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    def mix(a_sock, b_col, fac_sock):
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
        nt.links.new(fac_sock, mx.inputs['Factor'])
        if isinstance(a_sock, tuple): mx.inputs['A'].default_value = (*a_sock, 1)
        else: nt.links.new(a_sock, mx.inputs['A'])
        mx.inputs['B'].default_value = (*col(b_col), 1); return mx.outputs['Result']
    if 'snake' in name:                                   # irregular mottled cross-banding (distorted waves broken by noise)
        w = nt.nodes.new('ShaderNodeTexWave'); w.bands_direction = 'Z'; w.inputs['Scale'].default_value = 11.0
        w.inputs['Distortion'].default_value = 14.0; w.inputs['Detail'].default_value = 6.0; w.inputs['Detail Roughness'].default_value = 0.7
        nt.links.new(tc.outputs['Object'], w.inputs['Vector'])
        mm_ = nt.nodes.new('ShaderNodeMath'); mm_.operation = 'MULTIPLY'; nt.links.new(w.outputs['Fac'], mm_.inputs[0]); nt.links.new(nz.outputs[0], mm_.inputs[1])
        rr = nt.nodes.new('ShaderNodeMapRange'); rr.inputs['From Min'].default_value = 0.15; rr.inputs['From Max'].default_value = 0.45
        nt.links.new(mm_.outputs[0], rr.inputs['Value']); c = mix(col(base), var or base, rr.outputs['Result'])
    else:
        c = mix(col(base), var or base, nz.outputs[0])
    if tip:
        c = mix(c, tip, sp.outputs['Green'])
    if old and old_frac > 0:
        gt = nt.nodes.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 1.0 - old_frac
        nt.links.new(sp.outputs['Blue'], gt.inputs[0]); c = mix(c, old, gt.outputs[0])
    if edge:
        ew = nt.nodes.new('ShaderNodeMapRange'); ew.inputs['From Min'].default_value = 1.0 - edge_w; ew.inputs['From Max'].default_value = 1.0
        nt.links.new(sp.outputs['Red'], ew.inputs['Value']); c = mix(c, edge, ew.outputs['Result'])
    nt.links.new(c, p.inputs['Base Color'])
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    tr = nt.nodes.new('ShaderNodeBsdfTranslucent'); nt.links.new(c, tr.inputs['Color'])
    mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs['Fac'].default_value = trans
    nt.links.new(p.outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs['Surface'])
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

TEX_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tex')
def tex_mat(name, png, scale=(1.0, 1.0), rough=0.85, sheen=0.35, glow=False):
    """fabric from a generated print (scene/mods/tex/<png>.png, packed into the blend) on the mesh UVs"""
    full = PFX + 'print ' + name
    m = bpy.data.materials.get(full)
    if m: return m
    m, nt, p = _new_mat(full)
    img = bpy.data.images.load(os.path.join(TEX_DIR, png + '.png'), check_existing=True)
    try: img.pack()
    except Exception: pass
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (scale[0], scale[1], 1)
    ti = nt.nodes.new('ShaderNodeTexImage'); ti.image = img
    nt.links.new(tc.outputs['UV'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], ti.inputs['Vector'])
    nt.links.new(ti.outputs['Color'], p.inputs['Base Color']); _set(p, 'Roughness', rough); _set(p, 'Sheen Weight', sheen)
    _noise_bump(nt, p, 300.0, 0.2, 0.001)
    if glow:                                              # lamp shade: let the bulb glow through the printed cotton
        out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
        tr = nt.nodes.new('ShaderNodeBsdfTranslucent'); nt.links.new(ti.outputs['Color'], tr.inputs['Color'])
        mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs['Fac'].default_value = 0.55
        nt.links.new(p.outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs['Surface'])
    return m

def reactive_glaze(c1, c2, rim_z0, rim_z1, name=None):
    """reactive glaze: c1 body breaking to c2 towards the rim (object Z rim_z0..rim_z1) with mottled pooling"""
    full = PFX + (name or f'reactive {c1} {c2}')
    m = bpy.data.materials.get(full)
    if m: return m
    m, nt, p = _new_mat(full)
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sep.inputs[0])
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 9.0; nz.inputs['Detail'].default_value = 6.0
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    ad = nt.nodes.new('ShaderNodeMath'); ad.operation = 'MULTIPLY_ADD'; ad.inputs[1].default_value = 0.04
    nt.links.new(nz.outputs[0], ad.inputs[0]); nt.links.new(sep.outputs['Z'], ad.inputs[2])
    rim = nt.nodes.new('ShaderNodeMapRange'); rim.inputs['From Min'].default_value = rim_z0; rim.inputs['From Max'].default_value = rim_z1
    nt.links.new(ad.outputs[0], rim.inputs['Value'])
    mot = nt.nodes.new('ShaderNodeValToRGB'); e = mot.color_ramp.elements
    e[0].position = 0.3; e[0].color = (*[x * 0.55 for x in col(c1)], 1); e[1].position = 0.7; e[1].color = (*col(c1), 1)
    nt.links.new(nz.outputs[0], mot.inputs['Fac'])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs['B'].default_value = (*col(c2), 1)
    nt.links.new(rim.outputs['Result'], mx.inputs['Factor']); nt.links.new(mot.outputs['Color'], mx.inputs['A'])
    nt.links.new(mx.outputs['Result'], p.inputs['Base Color'])
    _set(p, 'Roughness', 0.15); _set(p, 'Coat Weight', 0.6); _set(p, 'Coat Roughness', 0.05); _noise_bump(nt, p, 25.0, 0.1, 0.002)
    return m

def mat_hammered_brass():
    full = PFX + 'hammered brass'
    m = bpy.data.materials.get(full)
    if m: return m
    m, nt, p = _new_mat(full)
    tc = nt.nodes.new('ShaderNodeTexCoord'); v = nt.nodes.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = 55.0
    nt.links.new(tc.outputs['Object'], v.inputs['Vector'])
    b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = 0.6; b.inputs['Distance'].default_value = 0.002
    nt.links.new(v.outputs['Distance'], b.inputs['Height']); nt.links.new(b.outputs['Normal'], p.inputs['Normal'])
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 6.0; nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    r = nt.nodes.new('ShaderNodeValToRGB'); e = r.color_ramp.elements
    e[0].position = 0.35; e[0].color = (*col('#6b5323'), 1); e[1].position = 0.7; e[1].color = (*col('#b8913f'), 1)
    nt.links.new(nz.outputs[0], r.inputs['Fac']); nt.links.new(r.outputs['Color'], p.inputs['Base Color'])
    _set(p, 'Metallic', 1.0); _set(p, 'Roughness', 0.38)
    return m

def mat_brass(): return existing('Decor brass aged', lambda: M('brass', '#b08a3e', 0.35, 1.0))
def mat_mirror(): return existing('Decor mirror glass', lambda: M('mirror', '#e6ebe8', 0.02, 1.0))
def mat_wax(): return existing('Decor wax', lambda: M('wax', '#f2e6cc', 0.42))
def mat_wick(): return existing('Decor wick', lambda: M('wick', '#1a1714', 0.9))
def mat_terracotta(): return M('terracotta', '#a85a3a', 0.85, var=('#c47a52', 6.0), bump=(40.0, 0.2))
def mat_terracotta_pale(): return M('terracotta pale', '#c08562', 0.88, var=('#d7a585', 5.0), bump=(40.0, 0.2))
def mat_celadon():
    """crackle celadon: sea-green glaze with fine dark crackle, darker pooling towards the foot, subsurface tint"""
    full = PFX + 'crackle celadon'
    m = bpy.data.materials.get(full)
    if m: return m
    m, nt, p = _new_mat(full)
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sep.inputs[0])
    pool = nt.nodes.new('ShaderNodeMapRange'); pool.inputs['From Min'].default_value = 0.0; pool.inputs['From Max'].default_value = 0.08
    nt.links.new(sep.outputs['Z'], pool.inputs['Value'])
    base = nt.nodes.new('ShaderNodeMix'); base.data_type = 'RGBA'; base.inputs['A'].default_value = (*col('#6f8f78'), 1); base.inputs['B'].default_value = (*col('#a9c2ad'), 1)
    nt.links.new(pool.outputs['Result'], base.inputs['Factor'])
    v = nt.nodes.new('ShaderNodeTexVoronoi'); v.feature = 'DISTANCE_TO_EDGE'; v.inputs['Scale'].default_value = 60.0; v.inputs['Randomness'].default_value = 1.0
    nt.links.new(tc.outputs['Object'], v.inputs['Vector'])
    v2 = nt.nodes.new('ShaderNodeTexVoronoi'); v2.feature = 'DISTANCE_TO_EDGE'; v2.inputs['Scale'].default_value = 150.0
    nt.links.new(tc.outputs['Object'], v2.inputs['Vector'])
    mn = nt.nodes.new('ShaderNodeMath'); mn.operation = 'MINIMUM'; nt.links.new(v.outputs['Distance'], mn.inputs[0]); nt.links.new(v2.outputs['Distance'], mn.inputs[1])
    cr = nt.nodes.new('ShaderNodeMath'); cr.operation = 'LESS_THAN'; cr.inputs[1].default_value = 0.018; nt.links.new(mn.outputs[0], cr.inputs[0])
    crm = nt.nodes.new('ShaderNodeMath'); crm.operation = 'MULTIPLY'; crm.inputs[1].default_value = 0.55; nt.links.new(cr.outputs[0], crm.inputs[0])
    fin = nt.nodes.new('ShaderNodeMix'); fin.data_type = 'RGBA'; fin.inputs['B'].default_value = (*col('#3d4a3c'), 1)
    nt.links.new(crm.outputs[0], fin.inputs['Factor']); nt.links.new(base.outputs['Result'], fin.inputs['A'])
    nt.links.new(fin.outputs['Result'], p.inputs['Base Color'])
    _set(p, 'Roughness', 0.22); _set(p, 'Subsurface Weight', 0.15); _set(p, 'Subsurface Radius', (0.02, 0.03, 0.02)); _set(p, 'Coat Weight', 0.5)
    return m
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
    _ramp_mix(nt, p, w.outputs['Fac'], '#6b4423', '#7e5230', (0.3, 0.8))
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 30.0; nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 0.38; mr.inputs['To Max'].default_value = 0.55
    nt.links.new(n.outputs[0], mr.inputs['Value']); nt.links.new(mr.outputs['Result'], p.inputs['Roughness'])
    _noise_bump(nt, p, 400.0, 0.15, 0.0008)
    return m
def mat_mango():
    """turned mango wood: strong ring grain plus thin dark spalting lines"""
    full = PFX + 'spalted mango'
    m = bpy.data.materials.get(full)
    if m: return m
    m, nt, p = _new_mat(full)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    w = nt.nodes.new('ShaderNodeTexWave'); w.wave_type = 'RINGS'; w.inputs['Scale'].default_value = 14.0; w.inputs['Distortion'].default_value = 6.0; w.inputs['Detail'].default_value = 3.0
    nt.links.new(tc.outputs['Object'], w.inputs['Vector'])
    r = nt.nodes.new('ShaderNodeValToRGB'); e = r.color_ramp.elements
    e[0].position = 0.2; e[0].color = (*col('#8a5a34'), 1); e[1].position = 0.9; e[1].color = (*col('#a87148'), 1)
    nt.links.new(w.outputs['Fac'], r.inputs['Fac'])
    sp = nt.nodes.new('ShaderNodeTexNoise'); sp.inputs['Scale'].default_value = 4.0; sp.inputs['Detail'].default_value = 8.0
    nt.links.new(tc.outputs['Object'], sp.inputs['Vector'])
    ln = nt.nodes.new('ShaderNodeMapRange'); ln.inputs['From Min'].default_value = 0.495; ln.inputs['From Max'].default_value = 0.5; ln.interpolation_type = 'LINEAR'
    nt.links.new(sp.outputs[0], ln.inputs['Value'])
    ln2 = nt.nodes.new('ShaderNodeMapRange'); ln2.inputs['From Min'].default_value = 0.5; ln2.inputs['From Max'].default_value = 0.505
    ln2.inputs['To Min'].default_value = 1.0; ln2.inputs['To Max'].default_value = 0.0; nt.links.new(sp.outputs[0], ln2.inputs['Value'])
    band = nt.nodes.new('ShaderNodeMath'); band.operation = 'MINIMUM'; nt.links.new(ln.outputs['Result'], band.inputs[0]); nt.links.new(ln2.outputs['Result'], band.inputs[1])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs['B'].default_value = (*col('#2b1a10'), 1)
    nt.links.new(band.outputs[0], mx.inputs['Factor']); nt.links.new(r.outputs['Color'], mx.inputs['A'])
    nt.links.new(mx.outputs['Result'], p.inputs['Base Color']); _set(p, 'Roughness', 0.45)
    _noise_bump(nt, p, 200.0, 0.2, 0.0008)
    return m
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
    """accumulates faces per material into one bmesh; emits one mesh object.
    vc: per-vertex leaf data (edge 0..1, along-leaf t 0..1, per-leaf random 0..1) written to the 'leafvc' colour attribute."""
    def __init__(self): self.bm = bmesh.new(); self.mats = []; self.vc = {}; self.leaf_rng = random.Random(1)
    def mi(self, m):
        if m not in self.mats: self.mats.append(m)
        return self.mats.index(m)
    def face(self, vs, m):
        f = self.bm.faces.new(vs); f.material_index = self.mi(m); f.smooth = True; return f
    def v(self, co): return self.bm.verts.new(co)
    def emit(self, name, smooth_angle=40, bevel=0.0, solidify=0.0):
        me = bpy.data.meshes.new(PFX + name); self.bm.normal_update(); self.bm.verts.index_update()
        vals = None
        if self.vc:
            vals = [0.0] * (4 * len(self.bm.verts))
            for v, (e, t, r) in self.vc.items():
                if v.is_valid: i = v.index * 4; vals[i:i + 4] = (e, t, r, 1.0)
        self.bm.to_mesh(me); self.bm.free()
        if vals is not None:
            a = me.color_attributes.new('leafvc', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', vals)
        for m in self.mats: me.materials.append(m)
        o = bpy.data.objects.new(PFX + name, me)
        if solidify:                              # real leaf / blade thickness
            sm = o.modifiers.new('thickness', 'SOLIDIFY'); sm.thickness = solidify; sm.offset = 0.0
        if bevel:                                 # 2-3 mm micro bevel on hard edges (quality bar #1)
            b = o.modifiers.new('micro bevel', 'BEVEL'); b.width = bevel; b.segments = 2; b.limit_method = 'ANGLE'
            b.angle_limit = math.radians(35); b.harden_normals = False
        return o

def lathe(B, prof, m, segs=48, ribs=0, rib_amp=0.0, rib_from=0.0, cx=0.0, cy=0.0, z0=0.0, rot=0.0, uv=False):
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
            for i in range(segs):
                f = B.face([r0[i], r1[i], r1[(i + 1) % segs], r0[(i + 1) % segs]], m)
                if uv:                                   # u around (3 repeats), v along the profile height
                    lay = B.bm.loops.layers.uv.verify(); zs = [z for r_, z in prof]; zmin, zmax = min(zs), max(zs) + 1e-9
                    for lp, ii in zip(f.loops, (i, i, i + 1, i + 1)):
                        lp[lay].uv = (ii / segs * 3.0, (lp.vert.co.z - z0 - zmin) / (zmax - zmin))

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
    prev = None; lr = B.leaf_rng.random()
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
        B.vc[l] = (1.0, t, lr); B.vc[r] = (1.0, t, lr); B.vc[mid] = (0.0, t, lr)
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
        lathe(B, prof, mat_hammered_brass(), 64)
    elif kind.startswith('reactive '):              # 'reactive <body> <rim>': flared-belly stoneware, glaze breaking at the rim
        c1, c2 = kind.split()[1:3]
        prof = [(0, 0), (R * .7, 0), (R * .75, .012), (R * .95, H * .25), (R, H * .5), (R * .9, H * .82), (R * .92, H * .92), (R * 1.0, H), (R * .9, H), (R * .86, H * .9), (0, H * .9)]
        lathe(B, chaikin(prof, 1), reactive_glaze(c1, c2, H * .7, H * 1.0), 64)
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
    m1 = leaf_mat2('areca leaflet', '#4d7a35', var='#6b9444', tip='#8aa04a', rough=0.45, trans=0.3)
    ms = M('areca culm', '#b5a53e', 0.45, var=('#8c9a3a', 14.0), bump=(60.0, 0.3))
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
                ll = 0.3 * (1 - 0.6 * f) * (0.55 if k < 4 else 1.0) * rng.uniform(.85, 1.1)
                for sg in (-1, 1):
                    ld = (d * 0.55 + s * sg * 0.8 + Vector((0, 0, -0.15))).normalized()
                    blade(B, p, ld, d, ll, 0.013, m1, 6, droop=ll * .35, fold=.35, shape='lance')

def zz_plant(B, R, H, z0, rng, n=9):
    """ZZ plant: upright arching stems with paired glossy oval leaflets"""
    ml = leaf_mat2('zz leaflet', '#1b361c', var='#2a4c25', edge='#2f5428', edge_w=0.2, rough=0.15, trans=0.08, coat=0.6)
    ms = M('zz petiole', '#3e5a2a', 0.35, var=('#6a7a3a', 20.0))
    Ht = H - z0
    for i in range(n):
        az = 2 * math.pi * i / n + rng.uniform(-.3, .3); out = rng.uniform(.15, .5); L = Ht * rng.uniform(.6, 1.0)
        dirv = Vector((math.cos(az), math.sin(az), 0)); base = Vector((0.02 * math.cos(az), 0.02 * math.sin(az), z0 - .01))
        pts = [base + dirv * (R * out * (k / 9) ** 1.5) + Vector((0, 0, L * k / 9)) for k in range(10)]
        tube(B, pts, [0.016 * (1 - 0.75 * (k / 9) ** 0.6) for k in range(10)], ms, 7)       # swollen at the base
        for k in range(3, 10):
            p = pts[k]; d = (pts[min(k + 1, 9)] - pts[k - 1]).normalized(); s, u = frame_of(d)
            ll = 0.095 * (1.1 - 0.3 * k / 9)
            for sg in (-1, 1):
                ld = (s * sg + d * 0.5).normalized()
                blade(B, p, ld, d, ll, ll * 0.5, ml, 4, droop=ll * .1, fold=.15, shape='oval')
        blade(B, pts[-1], d, s, 0.06, 0.03, ml, 4, fold=.15, shape='oval')

def jade(B, R, H, z0, rng):
    """jade plant (crassula): a stout little tree, forked branches densely clad in fleshy oval leaves in opposite pairs"""
    ml = leaf_mat2('jade leaf', '#4f7a3c', var='#6f8a45', edge='#a8372a', edge_w=0.25, rough=0.3, trans=0.1, coat=0.3)
    mt = M('jade trunk', '#6b5a3c', 0.7, var=('#857452', 25))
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
    for ci, fr in enumerate((1.0, 0.86, 0.72, 0.58, 0.45)):
        a = 2 * math.pi * ci / 5 + rng.uniform(-.4, .4); lean = rng.uniform(.06, .16)
        base = Vector((0.025 * math.cos(a), 0.025 * math.sin(a), z0 - .01)); hh = Ht * fr - 0.12
        pts = [base + Vector((lean * hh * math.cos(a) * math.sin(t / 8 * 1.6), lean * hh * math.sin(a) * math.sin(t / 8 * 1.6), hh * t / 8)) for t in range(9)]
        tube(B, pts, [0.011 - 0.004 * t / 8 for t in range(9)], tc, 6)
        top = pts[-1]
        for k in range(64):
            la = k * 2.39996 + rng.uniform(-.1, .1); el = 1.35 - 1.9 * (k / 63) ** 0.8      # upright young leaves -> drooping old ones
            d = Vector((math.cos(la) * math.cos(el), math.sin(la) * math.cos(el), math.sin(el)))
            L = rng.uniform(.16, .25) * (0.7 if k < 8 else 1.0)
            blade(B, top + Vector((0, 0, -0.004 * (k / 63) * 6)), d, Vector((-math.sin(la), math.cos(la), 0)), L, 0.013, ml, 6,
                  droop=L * (0.1 + 0.35 * k / 63), fold=.3, shape='lance')

def monstera_leaf(B, base, d, side, L, m, rng, cup=0.12, droop=0.25):
    """fenestrated split leaf on a (u along midrib, v across) grid; faces inside the slits / holes are left out"""
    d = Vector(d).normalized(); side = Vector(side).normalized(); nrm = side.cross(d).normalized()
    if nrm.z < 0: nrm = -nrm
    NU, NV = 36, 14; lr = B.leaf_rng.random()
    slits = sorted(rng.uniform(.18, .9) for _ in range(rng.randint(5, 7)))
    holes = [(rng.uniform(.25, .75), rng.choice((-1, 1)) * rng.uniform(.22, .32)) for _ in range(rng.randint(2, 4))]
    grid = []
    for i in range(NU + 1):
        u = i / NU; w = L * 0.47 * math.sin(math.pi * (0.06 + 0.94 * u)) ** 0.55
        row = []
        for j in range(NV + 1):
            v = -1 + 2 * j / NV
            c = base + d * (L * u) + side * (v * w) + nrm * (cup * w * v * v) + Vector((0, 0, -droop * L * u * u))
            vv = B.v(c); B.vc[vv] = (abs(v), u, lr); row.append(vv)
        grid.append(row)
    for i in range(NU):
        for j in range(NV):
            u = (i + .5) / NU; v = -1 + 2 * (j + .5) / NV
            cut = False
            for us in slits:                                  # slits run from the margin in towards the midrib, angled to the tip
                if abs(v) > 0.42 and abs(u - (us + 0.1 * (abs(v) - 0.42))) < 0.018: cut = True
            for (uh, vh) in holes:
                if ((u - uh) / 0.035) ** 2 + ((v - vh) / 0.08) ** 2 < 1: cut = True
            if not cut: B.face([grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]], m)

def monstera(B, R, H, z0, rng, n=10):
    """Monstera deliciosa on a moss pole: 10 split, fenestrated leaves of 25-45 cm on arching petioles, 1-2 older yellowing leaves"""
    ml = leaf_mat2('monstera leaf', '#1d4a25', var='#2a5a2c', old='#a6a542', old_frac=0.15, edge='#264f27', edge_w=0.2, rough=0.3, trans=0.15, coat=0.2)
    ms = M('monstera petiole', '#4f6a35', 0.45, var=('#6b7f45', 20.0))
    mm = M('moss pole', '#4c4a2c', 0.95, var=('#6a6a3a', 30.0), bump=(120.0, 0.8))
    Ht = H - z0
    tube(B, [Vector((0, 0.01, z0 - .02)), Vector((0, 0.01, z0 + Ht * .78))], 0.03, mm, 10)
    for i in range(n):
        a = 2 * math.pi * i / n * 1.3 + rng.uniform(-.25, .25); f = i / (n - 1)
        L = rng.uniform(.25, .45); h = Ht * (0.35 + 0.55 * f) * rng.uniform(.9, 1.05)
        dirv = Vector((math.cos(a), math.sin(a), 0)); reach = R * rng.uniform(.12, .3)
        base = Vector((0.02 * math.cos(a), 0.02 * math.sin(a), z0 - .01))
        pts = [base + dirv * (reach * (k / 6) ** 1.6) + Vector((0, 0, h * math.sin(k / 6 * math.pi * .5))) for k in range(7)]
        tube(B, pts, [0.009 - 0.003 * k / 6 for k in range(7)], ms, 6)
        d = (dirv * 0.75 + Vector((0, 0, rng.uniform(.25, .65)))).normalized()
        monstera_leaf(B, pts[-1], d, Vector((-math.sin(a), math.cos(a), 0)), L, ml, rng, cup=0.1, droop=rng.uniform(.1, .3))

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
    n0 = len(B.bm.verts); lathe(B, prof, mc, 72, ribs=17, rib_amp=0.1, rib_from=z0)
    B.bm.verts.ensure_lookup_table()
    for v in B.bm.verts[n0:]:                            # irregular, slightly lopsided ribs
        a = math.atan2(v.co.y, v.co.x); f = 1 + 0.03 * math.sin(3 * a + 0.7) + 0.02 * math.sin(7 * a + 2.1) + 0.015 * math.sin(v.co.z * 40)
        v.co.x *= f; v.co.y *= f
    ma = M('cactus areole', '#e8d9a8', 0.9)
    for k in range(18):                                  # areoles with short golden spines along each rib crest
        a = 2 * math.pi * k / 18
        for j in range(2, 11, 2):
            th = math.pi * j / 12 + rng.uniform(-.06, .06); rr = r * math.sin(th) * 1.1; zz = z0 + r * (1 - math.cos(th)) * 0.9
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
    """Ficus elastica: 3 canes (1.2 m), 11-12 large glossy leaves each 20-30 cm, oxblood young leaves greening with age, red sheaths"""
    ml = leaf_mat2('rubber leaf', '#1a2e1a', var='#253a20', tip='#3b1a1a', old='#4a1f22', old_frac=0.3, rough=0.22, trans=0.1, coat=0.35)
    ms = M('rubber stem', '#5b4a35', 0.6); msh = leaf_mat2('rubber sheath', '#a2332a', var='#c2553a', rough=0.35, trans=0.4)
    Ht = H - z0
    for sx, fr in enumerate((1.0, 0.82, 0.62)):
        az = 2 * math.pi * sx / 3 + rng.uniform(-.3, .3)
        base = Vector((0.03 * math.cos(az), 0.03 * math.sin(az), z0 - 0.01))
        top = base + Vector((0.06 * math.cos(az), 0.06 * math.sin(az), Ht * fr * 0.92))
        tube(B, [base.lerp(top, t / 7) for t in range(8)], [0.013 - 0.006 * t / 7 for t in range(8)], ms, 6)
        nl = 12 if fr > .7 else 9
        for k in range(nl):
            t = 0.2 + 0.8 * k / (nl - 1); p = base.lerp(top, t); f = k / (nl - 1)
            la = az + k * 2.39996 + rng.uniform(-.2, .2); L = rng.uniform(.22, .3) * (1 - 0.25 * f)
            el = 0.3 + 0.5 * f
            d = Vector((math.cos(la) * math.cos(el), math.sin(la) * math.cos(el), math.sin(el))).normalized()
            pet = p + d * 0.035; tube(B, [p, pet], 0.0035, ms, 4)
            blade(B, pet, d, Vector((-math.sin(la), math.cos(la), 0)), L, L * 0.48, ml, 12, droop=L * (.3 - .2 * f), fold=.1, shape='oval',
                  curl=L * rng.uniform(-.05, .05))
        blade(B, top, Vector((0.05, 0, 1)), Vector((1, 0, 0)), 0.08, 0.02, msh, 5, fold=.6, shape='lance')

def snake(B, R, H, z0, rng, n=13):
    """Sansevieria: 13 thick sword leaves (40-90 cm), slight twist, irregular mottled banding, gold margins on some"""
    m = leaf_mat2('snake leaf', '#22402a', var='#5f7a4f', edge='#c9b44a', edge_w=0.12, rough=0.35, trans=0.08)
    plain = leaf_mat2('snake leaf plain', '#22402a', var='#5f7a4f', rough=0.35, trans=0.08)
    for i in range(n):
        r = R * rng.uniform(0, .6); a = rng.uniform(0, 2 * math.pi)
        base = Vector((r * math.cos(a), r * math.sin(a), z0 - 0.01))
        tilt = Vector((math.cos(a), math.sin(a), 0)) * rng.uniform(0.03, 0.2)
        d = (Vector((0, 0, 1)) + tilt).normalized()
        L = min((H - z0), rng.uniform(.4, .9)); side = Vector((-math.sin(a + 1.0), math.cos(a + 1.0), 0))
        blade(B, base, d, side, L, rng.uniform(0.055, 0.08), m if rng.random() < .45 else plain, 12, droop=0.0, fold=0.4, shape='strap',
              twist=rng.uniform(-.9, .9), curl=rng.uniform(-.03, .03))

def bougainvillea(B, R, H, z0, rng):
    """bougainvillea standard: a twisted woody trunk, arching canes, foliage + papery two-tone translucent bract clusters"""
    ml = leaf_mat2('bougainvillea leaf', '#3d6a2c', var='#55813a', rough=0.5, trans=0.25)
    mb = leaf_mat2('bougainvillea bract', '#b8226e', var='#d64a92', tip='#e98ab8', old='#8e1a5a', old_frac=0.35, rough=0.55, trans=0.6)
    mt = M('bougainvillea bark', '#5a4632', 0.85, var=('#76604a', 30.0), bump=(140.0, 0.6))
    Ht = H - z0; trunk_top = Vector((0.0, 0.0, z0 + Ht * 0.4))
    tp = [Vector((0.02 * math.sin(k * 1.3), 0.02 * math.cos(k * 1.7), z0 - 0.01 + (trunk_top.z - z0) * k / 6)) for k in range(7)]
    tube(B, tp, [0.022 - 0.007 * k / 6 for k in range(7)], mt, 8)
    for i in range(3):                                       # three twisted stems wound round the trunk
        tube(B, [tp[k] + Vector((0.017 * math.cos(k * 1.1 + i * 2.1), 0.017 * math.sin(k * 1.1 + i * 2.1), 0)) for k in range(7)], 0.007, mt, 5)
    tips = []
    for i in range(12):
        a = 2 * math.pi * i / 12 + rng.uniform(-.3, .3); top = (H - trunk_top.z) * rng.uniform(.5, 1.0); out = rng.uniform(.5, 1.0)
        pts = [trunk_top + Vector((R * out * (k / 9) ** 1.1 * math.cos(a + k * .05), R * out * (k / 9) ** 1.1 * math.sin(a + k * .05),
                                  top * math.sin(k / 9 * math.pi * .6) / math.sin(math.pi * .6) - 0.05 * (k / 9) ** 3)) for k in range(10)]
        tube(B, pts, [0.008 * (1 - .7 * k / 9) for k in range(10)], mt, 5); tips += pts[2:]
    for p in tips:
        f = (p.z - trunk_top.z) / max(H - trunk_top.z, 1e-3)
        for j in range(5):
            q = p + Vector((rng.gauss(0, .045), rng.gauss(0, .045), rng.gauss(0, .03)))
            q.z = min(q.z, H - .01)
            d = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-.2, .7))).normalized(); s_, u = frame_of(d)
            if rng.random() < 0.25 + 0.5 * f:
                for bb in range(3):
                    bd = (d + s_ * math.cos(bb * 2.1) * .8 + u * math.sin(bb * 2.1) * .8).normalized()
                    blade(B, q, bd, frame_of(bd)[0], 0.036, 0.03, mb, 4, fold=.5, shape='oval', curl=0.004)
            else:
                blade(B, q, d, s_, rng.uniform(.045, .065), 0.032, ml, 3, droop=.012, fold=.2, shape='oval')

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
        if k is o or k.type != 'MESH' or k.hide_render or k.name in ignore or k.name.startswith('Floor'): continue
        if k.parent is o: continue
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
def swap_floor_plant(src, tag, species, potkind, seed, pot_r=None, pot_h=None, adjust=None, at=None, grow=0.0):
    if already(tag): return
    r = get_root(src)
    if r is None: return
    lo, hi = world_bb([r] + list(r.children_recursive)); like = cols_of(r)
    if adjust:                                   # (dx0, dy0, dx1, dy1): pull the footprint off a wall / curtain the old piece clipped into
        lo = lo + Vector((adjust[0], adjust[1], 0)); hi = hi + Vector((adjust[2], adjust[3], 0))
        LOG['moved'].append(f'{tag}: footprint adjusted by {adjust} vs {src} to clear the wall/curtain it clipped')
    if at:                                       # (x, y, half-size): regroup into a planned cluster
        Hh0 = hi.z - lo.z; lo = Vector((at[0] - at[2], at[1] - at[2], lo.z)); hi = Vector((at[0] + at[2], at[1] + at[2], lo.z + Hh0))
        LOG['moved'].append(f'{tag}: regrouped to ({at[0]:.2f}, {at[1]:.2f}) vs {src} (pot cluster on the soil, tiled path kept clear)')
    if grow:                                     # a little more room for a full canopy; walls/curtains are re-checked below
        lo = lo - Vector((grow, grow, 0)); hi = hi + Vector((grow, grow, 0))
    lo, hi = clamp_to_room(src, lo, hi)
    W = min(hi.x - lo.x, hi.y - lo.y) - 2 * grow; Hh = hi.z - lo.z
    rng = random.Random(seed); B = Builder()
    R = pot_r or W * 0.36; PH = pot_h or Hh * 0.3
    clay = None
    if potkind == 'ph clay':                      # scanned hand-thrown terracotta pot (rolled rim, salt bloom) on a terracotta saucer
        k = 2 * R / 0.27; PH = 0.22 * k
        lathe(B, chaikin([(0, 0), (R * .95, 0), (R * 1.1, 0.025), (R * 1.14, 0.03), (R * 1.08, 0.03), (R * .95, 0.008), (0, 0.008)], 1),
              M('saucer terracotta', '#a8603c', 0.85, var=('#c9b29a', 4.0), bump=(40.0, 0.25)), 48)
        zs = 0.012 + PH * 0.8; soil(B, R * 0.8, zs); clay = (k, 0.012)
    elif potkind: zs = pot(B, potkind, R, PH); soil(B, R * 0.9, zs)
    else: zs = 0.0
    hp = Hh * 1.0
    if species == 'zz': hp = min(Hh, 0.85)
    if species == 'kalanchoe': hp = min(Hh, 0.34)
    if species == 'monstera': hp = min(Hh, 1.25)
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
    o = B.emit(tag, solidify={'snake': 0.005, 'jade': 0.004, 'zz': 0.0025, 'echeveria': 0.004, 'aloe': 0.005}.get(species, 0.0)); remove_tree(r)
    small = species in ('cactus', 'kalanchoe', 'peperomia', 'jade', 'echeveria', 'aloe')
    if small:                                    # little pots: never stretch tall-and-thin; allow 6 cm more footprint each side
        place(o, lo - Vector((0.06, 0.06, 0)), hi + Vector((0.06, 0.06, 0)), like, max_h=Hh * 1.2)
    else:
        place(o, lo, hi, like, max_h=Hh * 1.05, stretch=1.3)
    resolve(o, src)
    if clay:                                       # the scanned pot follows the plant's final placement and scale
        k, z0c = clay; sc = o.scale.x
        root, parts, dims = ph_copy('planter_pot_clay', ['planter_pot_clay'], PFX + tag + ' pot', like, o.matrix_world @ Vector((0, 0, z0c)), 0.0, k * sc)
        root.parent = o; root.matrix_parent_inverse = o.matrix_world.inverted()

def mat_fired_clay():
    """unglazed fired terracotta: roughness 0.78, darker fire-blush patches, faint lime bloom"""
    full = PFX + 'fired clay'
    m = bpy.data.materials.get(full)
    if m: return m
    m, nt, p = _new_mat(full)
    tc = nt.nodes.new('ShaderNodeTexCoord'); n1 = nt.nodes.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = 3.0; n1.inputs['Detail'].default_value = 4.0
    nt.links.new(tc.outputs['Object'], n1.inputs['Vector'])
    r = nt.nodes.new('ShaderNodeValToRGB'); e = r.color_ramp.elements
    e[0].position = 0.38; e[0].color = (*col('#5e2e1c'), 1); e[1].position = 0.62; e[1].color = (*col('#b8693f'), 1)
    el = e.new(0.75); el.color = (*col('#c98a62'), 1)
    nt.links.new(n1.outputs[0], r.inputs['Fac']); nt.links.new(r.outputs['Color'], p.inputs['Base Color'])
    n2 = nt.nodes.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 40.0; nt.links.new(tc.outputs['Object'], n2.inputs['Vector'])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 0.7; mr.inputs['To Max'].default_value = 0.88
    nt.links.new(n2.outputs[0], mr.inputs['Value']); nt.links.new(mr.outputs['Result'], p.inputs['Roughness'])
    _noise_bump(nt, p, 90.0, 0.25, 0.001)
    return m

def thrown_profile(prof, pitch=0.008, depth=0.0025, z_from=0.02, z_to=None):
    """add horizontal throwing rings to the outer wall of a lathe profile (outer points = before the rim turn-over)"""
    dense = []
    for a_, b_ in zip(prof[:-1], prof[1:]):
        n = max(1, int(abs(b_[1] - a_[1]) / (pitch / 4)))
        for k in range(n): t = k / n; dense.append((a_[0] + (b_[0] - a_[0]) * t, a_[1] + (b_[1] - a_[1]) * t))
    dense.append(prof[-1])
    top = max(z for r, z in prof); z_to = z_to if z_to is not None else top * 0.9; out = []; rising = True
    for i, (r, z) in enumerate(dense):
        if i and z < dense[i - 1][1] - 1e-6: rising = False
        if rising and r > 1e-6 and z_from < z < z_to: r += depth * math.sin(2 * math.pi * z / pitch)
        out.append((r, z))
    return out

def swap_foyer_vase():
    tag = 'Foyer matka with dried grass'
    if already(tag): return
    r = get_root('Foyer – Vase #4')
    if r is None: return
    lo, hi = world_bb([r] + list(r.children_recursive)); like = cols_of(r)
    rng = random.Random(4); B = Builder(); R = 0.085; H = 0.17
    prof = [(0, 0), (R * .5, 0), (R * .52, .004), (R * .85, H * .18), (R, H * .5), (R * .88, H * .8), (R * .5, H * .93), (R * .55, H),
            (R * .45, H), (R * .42, H * .9), (0, H * .88)]
    prof = thrown_profile(chaikin(prof, 2), 0.008, 0.0012)
    n0 = len(B.bm.verts)
    lathe(B, prof, mat_fired_clay(), 72)
    B.bm.verts.ensure_lookup_table()
    for v in B.bm.verts[n0:]:                                  # hand-thrown: slightly irregular lip and an off-true body
        a = math.atan2(v.co.y, v.co.x); k = max(0.0, (v.co.z - H * .85) / (H * .15))
        v.co.x *= 1 + 0.012 * math.sin(3 * a + 1.3) + 0.02 * k * math.sin(5 * a)
        v.co.y *= 1 + 0.012 * math.sin(3 * a + 1.3) + 0.02 * k * math.sin(5 * a)
        v.co.z += 0.003 * k * math.sin(4 * a + .7)
    md = mat_dry(); mp = M('pampas plume', '#e4d3b4', 0.9, var=('#cbb48c', 25.0)); mw = M('wheat ear', '#c9a463', 0.7)
    for i in range(18):                                        # pampas, bunny-tail and wheat: mixed length, curve, head
        a = rng.uniform(0, 2 * math.pi) if i else 0.3; lean = rng.uniform(.05, .38); kind = ('pampas', 'bunny', 'wheat')[i % 3]
        L = rng.uniform(.22, .42) * (1.15 if kind == 'pampas' else 1.0)
        d = Vector((lean * math.cos(a) + 0.12, lean * math.sin(a), 1)).normalized()     # fanned asymmetrically to one side
        base = Vector((0.012 * math.cos(a), 0.012 * math.sin(a), H * .85)); bend = rng.uniform(.02, .07)
        pts = [base + d * (L * t / 7) + Vector((bend * (t / 7) ** 2 * math.cos(a), bend * (t / 7) ** 2 * math.sin(a), 0)) for t in range(8)]
        tube(B, pts, 0.0015, md, 4); tip = pts[-1]; dd = (pts[-1] - pts[-2]).normalized()
        if kind == 'pampas':
            for k in range(14):
                q = tip + dd * (k * 0.007) + Vector((rng.gauss(0, .006), rng.gauss(0, .006), 0))
                ellipsoid(B, q, (0.007, 0.007, 0.016), mp, 6, 4)
        elif kind == 'bunny':
            ellipsoid(B, tip + dd * 0.018, (0.009, 0.009, 0.022) if rng.random() < .5 else (0.007, 0.007, 0.016), mp, 8, 6)
        else:
            for k in range(9):
                q = tip + dd * (k * 0.006)
                for sg in (-1, 1):
                    ellipsoid(B, q + frame_of(dd)[0] * sg * 0.003, (0.0028, 0.0028, 0.006), mw, 5, 3)
    o = B.emit(tag); remove_tree(r); place(o, lo, hi + Vector((0.06, 0.06, 0)), like)

def swap_dining_vase():
    tag = 'Dining celadon vase with tuberose'
    if already(tag): return
    r = get_root('Dining – Vase #36')
    if r is None: return
    lo, hi = world_bb([r] + list(r.children_recursive)); like = cols_of(r)
    rng = random.Random(36); B = Builder(); R = 0.065; H = 0.24
    prof = [(0, 0), (R * .6, 0), (R * .65, .006), (R, H * .3), (R * .9, H * .55), (R * .32, H * .8), (R * .26, H * .93), (R * .34, H), (R * .26, H), (R * .2, H * .9), (0, H * .85)]
    lathe(B, chaikin(prof), mat_celadon(), 64)
    mw = M('tuberose wax', '#f6f1e6', 0.35, Subsurface_Weight=0.4); mb = leaf_mat2('tuberose bud', '#8ea865', tip='#c9d6a8', rough=0.45, trans=0.3)
    ms = mat_stem()
    for i, Ls in enumerate((0.27, 0.33, 0.22, 0.3)):
        a = 2 * math.pi * i / 4 + rng.uniform(-.3, .3); lean = rng.uniform(.06, .2)
        d = Vector((lean * math.cos(a), lean * math.sin(a), 1)).normalized()
        base = Vector((0, 0, H * .9)); tip = base + d * Ls
        tube(B, [base.lerp(tip, t / 4) for t in range(5)], 0.0025, ms, 5)
        for k in range(11):                                    # open florets low on the spike, buds (green, tight) towards the tip
            t = 0.55 + 0.45 * k / 10; p = base.lerp(tip, t); ba = k * 2.2; out = Vector((math.cos(ba), math.sin(ba), 0.6)).normalized()
            if k < 6:
                q = p + out * 0.006
                lathe_pts = [(0, 0), (0.002, 0.0), (0.0025, 0.012), (0.004, 0.018), (0, 0.018)]
                n0 = len(B.bm.verts); lathe(B, lathe_pts, mw, 8)
                B.bm.verts.ensure_lookup_table(); Rm = out.to_track_quat('Z', 'Y').to_matrix()
                for v in B.bm.verts[n0:]: v.co = q + Rm @ v.co
                for pt in range(6):                             # six waxy tepals flaring at the mouth
                    pa = 2 * math.pi * pt / 6; dd = (Rm @ Vector((math.cos(pa), math.sin(pa), 0.5))).normalized()
                    blade(B, q + out * 0.018, dd, frame_of(dd)[0], 0.009, 0.006, mw, 3, fold=.3, shape='oval')
            else:
                ellipsoid(B, p + out * 0.004, (0.0035, 0.0035, 0.009 * (1 - 0.3 * (k - 6) / 4)), mb, 6, 4)
    o = B.emit(tag); remove_tree(r); place(o, lo, hi + Vector((0.03, 0.03, 0)), like)

def settle(p, x, y, z_top, others, step=0.002):
    """lower p (bottom of its bbox) from z_top until it touches any of `others` (BVH overlap) - fruit resting in a bowl / on each other"""
    dg = bpy.context.evaluated_depsgraph_get()
    def bvh_of(o):
        bpy.context.view_layer.update(); bm = bmesh.new(); bm.from_object(o, bpy.context.evaluated_depsgraph_get()); bm.transform(o.matrix_world)
        t = BVHTree.FromBMesh(bm); bm.free(); return t
    trees = [bvh_of(o) for o in others]
    lo_z = min((p.matrix_world @ Vector(c)).z for c in p.bound_box) - p.location.z if True else 0
    z = z_top
    while z > z_top - 0.5:
        p.location = (x, y, z); tp = bvh_of(p)
        if any(tp.overlap(t) for t in trees): p.location = (x, y, z + step); return
        z -= step

def swap_dining_bowl():
    tag = 'Dining mango-wood bowl with pomegranates'
    if already(tag): return
    r = get_root('Dining – Urli #35')
    if r is None: return
    lo, hi = world_bb([r] + list(r.children_recursive)); like = cols_of(r)
    rng = random.Random(35); B = Builder(); R = 0.16; H = 0.075
    prof = [(0, 0), (R * .45, 0), (R * .5, .008), (R * .88, H * .55), (R, H), (R * .94, H), (R * .82, H * .55), (R * .4, H * .25), (0, H * .25)]
    lathe(B, chaikin(prof, 1), mat_mango(), 72)
    o = B.emit(tag, bevel=0.0015); c = (lo + hi) / 2; remove_tree(r); link(o, like)
    zt = support_z(c.x, c.y, 0.05, 0.05, lo.z); o.location = (c.x, c.y, zt + 0.001); LOG['created'].append(o.name); _tag_src(o)
    src = ph_objects('food_pomegranate_01')[0]
    placed = [o]
    for i, (x, y, s_, rx) in enumerate(((-0.05, -0.03, 0.9, 0.3), (0.055, -0.03, 0.78, -0.5), (0.0, 0.06, 0.95, 0.9), (0.01, 0.0, 0.72, 2.0))):
        p = bpy.data.objects.new(f'{PFX}Dining pomegranate {i + 1}', src.data); link(p, like)
        p.rotation_euler = (rng.uniform(-.4, .4), rng.uniform(-.4, .4), rx); p.scale = (s_,) * 3
        settle(p, c.x + x, c.y + y, zt + 0.25, placed); placed.append(p)
        LOG['created'].append(p.name)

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

def mat_teak_carved():
    """old teak for carving: the shared grain plus recess dirt (AO) and worn, lighter high points (pointiness)"""
    full = PFX + 'old teak carved'
    m = bpy.data.materials.get(full)
    if m: return m
    base = mat_teak(); m = base.copy(); m.name = full; nt = m.node_tree; p = P_(m)
    src = p.inputs['Base Color'].links[0].from_socket
    ao = nt.nodes.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = 0.02
    nt.links.new(src, ao.inputs['Color'])
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    pr = nt.nodes.new('ShaderNodeMapRange'); pr.inputs['From Min'].default_value = 0.5; pr.inputs['From Max'].default_value = 0.56
    pr.inputs['To Min'].default_value = 0.0; pr.inputs['To Max'].default_value = 0.35; nt.links.new(geo.outputs['Pointiness'], pr.inputs['Value'])
    dirt = nt.nodes.new('ShaderNodeMix'); dirt.data_type = 'RGBA'; dirt.inputs['B'].default_value = (*col('#2a170b'), 1)
    inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; nt.links.new(ao.outputs['AO'], inv.inputs[1])
    nt.links.new(inv.outputs[0], dirt.inputs['Factor']); nt.links.new(src, dirt.inputs['A'])
    wear = nt.nodes.new('ShaderNodeMix'); wear.data_type = 'RGBA'; wear.inputs['B'].default_value = (*col('#a87446'), 1)
    nt.links.new(pr.outputs['Result'], wear.inputs['Factor']); nt.links.new(dirt.outputs['Result'], wear.inputs['A'])
    nt.links.new(wear.outputs['Result'], p.inputs['Base Color'])
    return m

def P_(m): return next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')

def extrude_profile(B, pts2d, x0, x1, m):
    """prism: a closed (y, z) profile extruded along X from x0 to x1"""
    a = [B.v((x0, y, z)) for y, z in pts2d]; b = [B.v((x1, y, z)) for y, z in pts2d]; n = len(pts2d)
    for i in range(n): B.face([a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]], m)
    B.face(list(reversed(a)), m); B.face(b, m)

def swap_foyer_mirror():
    tag = 'Foyer carved teak jharokha mirror'
    if already(tag): return
    r = get_root('Foyer – Mirror #2')
    if r is None: return
    lo, hi = world_bb([r] + list(r.children_recursive)); like = cols_of(r)
    B = Builder(); mt = mat_teak_carved(); mg = mat_mirror(); mb = mat_brass()
    W = 0.6; T = 0.045; zb, zt = 0.13, 0.86                     # frame board; built in X-Z, back at y=0, facing -Y
    # cusped (multifoil) arch opening: straight jambs, 5 lobes over the springing line
    xs, z_sp, z_bot, apex = 0.19, 0.55, 0.2, 0.79
    inner = [(-xs, z_bot), (-xs, z_sp)]
    lobes = 5
    for k in range(lobes):                                       # lobes along a pointed-arch path, each bulging inward
        t0, t1 = k / lobes, (k + 1) / lobes
        for j in range(1, 9):
            t = t0 + (t1 - t0) * j / 8; ang = math.pi * (1 - t)
            x = xs * math.cos(ang); z = z_sp + (apex - z_sp) * math.sin(ang) ** 0.85
            bulge = 0.022 * math.sin(math.pi * j / 8)
            x -= bulge * math.cos(ang); z -= bulge * math.sin(ang)
            inner.append((x, z))
    inner += [(xs, z_sp), (xs, z_bot)]
    cx, cz = 0.0, (z_bot + apex) / 2 - 0.05
    def to_rect(px, pz):                                         # radial projection of an inner point onto the outer rectangle
        dx, dz = px - cx, pz - cz; tmax = 1e9
        for lim, dd in ((W / 2, dx), (-W / 2, dx)):
            if abs(dd) > 1e-9 and (lim - cx) / dd > 0: tmax = min(tmax, (lim - cx) / dd)
        for lim, dd in ((zt, dz), (zb, dz)):
            if abs(dd) > 1e-9 and (lim - cz) / dd > 0: tmax = min(tmax, (lim - cz) / dd)
        return (cx + dx * tmax, cz + dz * tmax)
    outer = [to_rect(x, z) for x, z in inner]
    outer[0] = (-W / 2, zb); outer[-1] = (W / 2, zb)
    vo0 = [B.v((x, 0, z)) for x, z in outer]; vo1 = [B.v((x, -T, z)) for x, z in outer]
    vi0 = [B.v((x, 0, z)) for x, z in inner]; vi1 = [B.v((x, -T, z)) for x, z in inner]
    n = len(inner)
    for i in range(n - 1):
        B.face([vo1[i], vo1[i + 1], vi1[i + 1], vi1[i]], mt); B.face([vo0[i + 1], vo0[i], vi0[i], vi0[i + 1]], mt)
        B.face([vi0[i + 1], vi0[i], vi1[i], vi1[i + 1]], mt)
    B.face([vo0[0], vo1[0], vi1[0], vi0[0]], mt); B.face([vo1[-1], vo0[-1], vi0[-1], vi1[-1]], mt)
    rbox(B, (-W / 2, -T, zb), (-W / 2 + .001, 0, zt), mt); rbox(B, (W / 2 - .001, -T, zb), (W / 2, 0, zt), mt)
    rbox(B, (-W / 2, -T, zt - .001), (W / 2, 0, zt), mt); rbox(B, (-xs, -T, zb), (xs, 0, z_bot), mt)
    # raised bead moulding following the cusped arch
    bead = [(x * 1.06, z_bot + (z - z_bot) * 1.02) for x, z in inner]
    tube(B, [Vector((x, -T - .004, z)) for x, z in bead], 0.006, mt, 6)
    # turned pilasters flanking the opening
    for sx in (-1, 1):
        prof = [(0, 0), (.02, 0), (.02, .02), (.014, .03), (.016, .06), (.012, .25), (.016, .3), (.02, .33), (.02, .35), (0, .35)]
        n0 = len(B.bm.verts); lathe(B, prof, mt, 16)
        B.bm.verts.ensure_lookup_table()
        for v in B.bm.verts[n0:]: v.co = Vector((v.co.x + sx * 0.235, v.co.y * 0.6 - T - 0.004, v.co.z + z_bot))
    # carved spandrel rosettes (petalled relief) in the two upper corners + one at the apex
    for (px, pz, rr) in ((-0.225, 0.78, 0.04), (0.225, 0.78, 0.04), (0.0, 0.83, 0.022)):
        for k in range(8):
            a = 2 * math.pi * k / 8
            ellipsoid(B, (px + rr * .55 * math.cos(a), -T - .006, pz + rr * .55 * math.sin(a)), (rr * .38, .007, rr * .2), mt, 8, 5)
        ellipsoid(B, (px, -T - .009, pz), (rr * .3, .009, rr * .3), mb, 10, 6)
    # chhajja: sloped projecting canopy on a dentil course, with a small brass kalash finial
    rbox(B, (-W / 2 - .02, -T - .03, zt), (W / 2 + .02, 0, zt + .025), mt)
    for k in range(13):
        x = -W / 2 + .02 + k * (W - .04) / 12; rbox(B, (x - .011, -T - .028, zt - .018), (x + .011, -T, zt), mt)
    extrude_profile(B, [(0, zt + .025), (-T - .1, zt + .045), (-T - .1, zt + .06), (0, zt + .11)], -W / 2 - .05, W / 2 + .05, mt)
    lathe(B, chaikin([(0, zt + .1), (.02, zt + .1), (.028, zt + .13), (.015, zt + .16), (.008, zt + .175), (0, zt + .19)], 1), mb, 20, cy=-0.035)
    # sill + two S-bracket corbels
    rbox(B, (-W / 2 - .015, -T - .035, zb - .035), (W / 2 + .015, 0, zb), mt)
    for sx in (-1, 1):
        extrude_profile(B, [(0, 0), (0, zb - .035), (-.07, zb - .035), (-.07, zb - .05), (-.04, .05), (-.025, .02), (-.012, 0)],
                        sx * 0.22 - .022, sx * 0.22 + .022, mt)
    # mirror glass behind the opening, backing board
    gl = [(x * 1.04, z) for x, z in inner]
    vs = [B.v((x, -0.016, z)) for x, z in gl]; B.face(list(reversed(vs)), mg)
    vb = [B.v((x, -0.003, z)) for x, z in gl]; B.face(list(reversed(vb)), mt)
    o = B.emit(tag, bevel=0.002)
    Hm = zt + .19; dx, dy = hi.x - lo.x, hi.y - lo.y; c = (lo + hi) / 2
    if dx < dy:
        o.rotation_euler = (0, 0, math.radians(90)); o.location = (lo.x + 0.003, c.y, c.z - Hm / 2 - 0.05)
    else:
        o.location = (c.x, hi.y - 0.003, c.z - Hm / 2 - 0.05)
    link(o, like); LOG['created'].append(o.name); remove_tree(r); _tag_src(o)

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
        mk = M('saffron cotton', '#e0951c', 0.85, var=('#d0841a', 40.0), bump=(300.0, 0.25), Sheen_Weight=0.4); mi = M('indigo piping', '#243a7a', 0.8)
        w = 0.56; h = 0.2
        pillow(B, (0, 0, h / 2), (w, w, h), mk, 18, 0.2)
        pts = []                                                 # indigo piping round the seam
        for k in range(65):
            a = 2 * math.pi * k / 64; ca, sa = math.cos(a), math.sin(a)
            pts.append(Vector((math.copysign(abs(ca) ** 0.2, ca) * w / 2, math.copysign(abs(sa) ** 0.2, sa) * w / 2, h * 0.5)))
        tube(B, pts, 0.006, mi, 6)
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
    m = {'dabu indigo': lambda: tex_mat('dabu indigo', 'dabu_indigo', (2.0, 1.0)),
         'ikat rust': lambda: tex_mat('ikat teal mustard', 'ikat_teal_mustard', (1.4, 1.4))}.get(kind, lambda: textile_mat(kind))()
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

# ================================================================================================================ ROUND 2 (decor_r1 review)
PH_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ph_cache')
def ph_objects(asset):
    """objects of a Poly Haven model (CC0), appended once from ph_cache/<asset>/<asset>_1k.blend (downloaded if missing).
    Returned objects are NOT linked; callers copy them."""
    key = 'v8_ph_' + asset
    have = [o for o in bpy.data.objects if o.get(key)]
    if have: return have
    path = os.path.join(PH_DIR, asset, f'{asset}_1k.blend')
    if not os.path.exists(path):
        import urllib.request
        info = json.loads(urllib.request.urlopen(f'https://api.polyhaven.com/files/{asset}', timeout=60).read())['blend']['1k']['blend']
        os.makedirs(os.path.dirname(path), exist_ok=True); urllib.request.urlretrieve(info['url'], path)
        for rel, inc in info.get('include', {}).items():
            p = os.path.join(PH_DIR, asset, rel); os.makedirs(os.path.dirname(p), exist_ok=True); urllib.request.urlretrieve(inc['url'], p)
    with bpy.data.libraries.load(path, link=False) as (src, dst): dst.objects = list(src.objects)
    objs = [o for o in dst.objects if o]
    for o in objs:
        o[key] = 1
        if o.type == 'MESH':
            for sl in o.material_slots:
                if sl.material:
                    for n in sl.material.node_tree.nodes:
                        if n.type == 'TEX_IMAGE' and n.image and not n.image.packed_file:
                            try: n.image.pack()
                            except Exception: pass
    return objs

def ph_copy(asset, names, root_name, cols, loc, yaw=0.0, scale=1.0, base_z=None):
    """copy the named source objects (mesh data shared) under a new root empty at loc; the group's lowest point lands on loc.z"""
    src = {o.name: o for o in ph_objects(asset)}
    root = bpy.data.objects.new(root_name, None); root.empty_display_size = 0.1
    for c in (cols or [bpy.context.scene.collection]): c.objects.link(root)
    parts = []
    for n in names:
        so = src.get(n)
        if so is None or so.type != 'MESH': continue
        o = bpy.data.objects.new(root_name + ' ' + n.split('_')[-1], so.data)
        o.matrix_world = so.matrix_world.copy()
        for c in (cols or [bpy.context.scene.collection]): c.objects.link(o)
        o.parent = root; parts.append(o)
    bpy.context.view_layer.update()
    ps = [o.matrix_world @ Vector(c) for o in parts for c in o.bound_box]
    lo = Vector(map(min, *ps)); hi = Vector(map(max, *ps)); ctr = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
    for o in parts: o.matrix_world = Matrix.Translation(-ctr) @ o.matrix_world
    root.location = loc; root.rotation_euler = (0, 0, yaw); root.scale = (scale, scale, scale)
    LOG['created'].append(root.name); return root, parts, (hi - lo) * scale

def ph_variants(asset, lod=None):
    """distinct plant variants in an asset: name -> [object names] (one LOD only)"""
    import re, collections
    g = collections.defaultdict(list)
    for o in ph_objects(asset):
        if o.type != 'MESH': continue
        m = re.match(r'(.*?)(?:_LOD(\d+))?$', o.name); base, l = m.group(1), m.group(2)
        if lod is not None and l is not None and int(l) != lod: continue
        g[base].append(o.name)
    return dict(g)

# ---------------------------------------------------------------- procedural low plantings (mondo grass, rain lily, lantana mound, stones)
def mondo(B, rng, h=0.22, n=70):
    ml = leaf_mat2('mondo blade', '#1d3a1f', var='#2c4a25', tip='#3a5a2a', rough=0.35, trans=0.2)
    for i in range(n):
        a = rng.uniform(0, 2 * math.pi); el = rng.uniform(1.0, 1.5); L = h * rng.uniform(.6, 1.25)
        d = Vector((math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el)))
        blade(B, Vector((rng.gauss(0, .025), rng.gauss(0, .025), 0)), d, Vector((-math.sin(a), math.cos(a), 0)), L, 0.006, ml, 6,
              droop=L * rng.uniform(.35, .7), fold=.3, shape='lance')

def rain_lily(B, rng, h=0.25):
    mondo_like = leaf_mat2('rain lily blade', '#3d6a2c', var='#4f7a36', rough=0.4, trans=0.25)
    for i in range(30):
        a = rng.uniform(0, 2 * math.pi); el = rng.uniform(1.1, 1.5); L = h * rng.uniform(.6, 1.0)
        d = Vector((math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el)))
        blade(B, Vector((rng.gauss(0, .02), rng.gauss(0, .02), 0)), d, Vector((-math.sin(a), math.cos(a), 0)), L, 0.005, mondo_like, 5,
              droop=L * .4, fold=.3, shape='lance')
    mp = leaf_mat2('rain lily petal', '#f4eef0', var='#f7d9e4', tip='#f7f3ee', rough=0.5, trans=0.5)
    ms = mat_stem(); my = M('rain lily anther', '#e6b521', 0.6)
    for k in range(rng.randint(4, 6)):
        a = rng.uniform(0, 2 * math.pi); r = rng.uniform(0, .05)
        base = Vector((r * math.cos(a), r * math.sin(a), 0)); top = base + Vector((rng.gauss(0, .02), rng.gauss(0, .02), h * rng.uniform(1.0, 1.3)))
        tube(B, [base, base.lerp(top, .5), top], 0.0018, ms, 4)
        for p in range(6):                                # six-tepal crocus-like cup facing up
            pa = 2 * math.pi * p / 6 + rng.uniform(-.1, .1)
            d = Vector((math.cos(pa) * .55, math.sin(pa) * .55, 0.85)).normalized()
            blade(B, top, d, Vector((-math.sin(pa), math.cos(pa), 0)), 0.03, 0.013, mp, 4, fold=.35, shape='oval', curl=-0.006)
        ellipsoid(B, top + Vector((0, 0, .012)), (0.003, 0.003, 0.006), my, 6, 3)

def lantana_mound(B, rng, h=0.4, r=0.21, cols=('#e8742a', '#f2c84b')):
    ml = leaf_mat2('lantana leaf', '#35582a', var='#4a6e34', edge='#2b4a22', rough=0.55, trans=0.2)
    mf1 = M('lantana floret ' + cols[0], cols[0], 0.55); mf2 = M('lantana floret ' + cols[1], cols[1], 0.55)
    mt = mat_twig()
    tips = []
    for i in range(9):
        a = 2 * math.pi * i / 9 + rng.uniform(-.3, .3); top = h * rng.uniform(.6, .95)
        pts = [Vector((r * .9 * (k / 5) ** 1.1 * math.cos(a), r * .9 * (k / 5) ** 1.1 * math.sin(a), top * math.sin(k / 5 * math.pi * .55) / math.sin(math.pi * .55))) for k in range(6)]
        tube(B, pts, [0.006 - 0.004 * k / 5 for k in range(6)], mt, 4); tips += pts[1:]
    for p in tips:
        for j in range(12):
            q = p + Vector((rng.gauss(0, .05), rng.gauss(0, .05), rng.gauss(0, .035)))
            rr = math.hypot(q.x, q.y); mz = h * max(0.15, 1 - (rr / r) ** 2) ** 0.5
            q.z = min(max(q.z, 0.03), mz)
            d = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-.1, .8))).normalized()
            blade(B, q, d, frame_of(d)[0], rng.uniform(.035, .05), 0.022, ml, 3, droop=.008, fold=.3, shape='oval')
    for i in range(16):                                   # flat umbels: outer ring one colour, centre the other
        u = rng.uniform(0, 2 * math.pi); v = rng.uniform(0, .8); rr = r * .8 * math.sqrt(v)
        c = Vector((rr * math.cos(u), rr * math.sin(u), h * max(0.2, 1 - (rr / r) ** 2) ** 0.5 + 0.01))
        for j in range(12):
            a = 2 * math.pi * j / 12; ring = 0.013 if j % 2 else 0.007
            ellipsoid(B, (c.x + ring * math.cos(a), c.y + ring * math.sin(a), c.z + (0.002 if ring < .01 else 0)), (0.004, 0.004, 0.0025),
                      mf1 if ring > .01 else mf2, 6, 3)

def stones(B, rng, n=7):
    ms = M('river stone', '#8d877c', 0.55, var=('#b2aa9a', 6.0), bump=(60.0, 0.25))
    for i in range(n):
        a = rng.uniform(0, 2 * math.pi); r = rng.uniform(0, .18); s = rng.uniform(.035, .07)
        ellipsoid(B, (r * math.cos(a), r * math.sin(a), s * .32), (s, s * rng.uniform(.6, .85), s * .38), ms, 14, 8)
    mt = M('saucer terracotta', '#a8603c', 0.85, var=('#c9b29a', 4.0), bump=(40.0, 0.25))
    cx, cy = rng.uniform(.15, .22), rng.uniform(-.1, .1)
    lathe(B, chaikin([(0, 0), (0.11, 0), (0.13, 0.025), (0.14, 0.03), (0.128, 0.03), (0.11, 0.008), (0, 0.008)], 1), mt, 40, cx=cx, cy=cy)

# ---------------------------------------------------------------- ground drifts replacing the repeated fern_02 clumps
def _root_pos(n):
    o = bpy.data.objects.get(n)
    return (o, o.matrix_world.translation.copy()) if o else (None, None)

def make_clump(kind, tag, cols, loc, rng):
    """one clump of a drift; returns the root object"""
    yaw = rng.uniform(0, 2 * math.pi)
    if kind in ('periwinkle', 'iceplant', 'sorrel', 'anthurium', 'calathea'):
        asset = {'periwinkle': 'periwinkle_plant', 'iceplant': 'crystalline_iceplant', 'sorrel': 'shrub_sorrel_01',
                 'anthurium': 'anthurium_botany_01', 'calathea': 'calathea_orbifolia_01'}[kind]
        var = ph_variants(asset, lod=1 if kind in ('periwinkle', 'iceplant') else None)
        keys = sorted(var); pick = keys[rng.randrange(len(keys))]
        names = var[pick]
        if kind == 'sorrel':                                  # sorrel sprigs are tiny: three sprigs make one clump
            names = sum((var[keys[(keys.index(pick) + k) % len(keys)]] for k in range(3)), [])
        root, parts, dims = ph_copy(asset, names, PFX + tag, cols, loc, yaw, 1.0)
        if kind == 'sorrel':                                  # spread the three sprigs into a small mat
            for k, o in enumerate(parts):
                a = 2 * math.pi * k / max(len(parts), 1)
                o.location += Vector((0.06 * math.cos(a), 0.06 * math.sin(a), 0))
        return root
    B = Builder(); B.leaf_rng = random.Random(rng.random())
    if kind == 'mondo': mondo(B, rng)
    elif kind == 'rain lily': rain_lily(B, rng)
    elif kind == 'lantana orange': lantana_mound(B, rng, cols=('#e8742a', '#f2c84b'))
    elif kind == 'lantana pink': lantana_mound(B, rng, cols=('#d6497c', '#f2c84b'))
    elif kind == 'stones': stones(B, rng)
    o = B.emit(tag); o.location = loc; o.rotation_euler = (0, 0, yaw)
    for c in (cols or [bpy.context.scene.collection]): c.objects.link(o)
    LOG['created'].append(o.name); return o

def ground_drifts():
    """fern_02 x30 (11 deck + 19 W. balcony) -> 2 ferns kept + odd-numbered drifts of 8 different low plantings"""
    if bpy.data.objects.get(PFX + 'W. Balcony drift periwinkle 1'): return
    rng = random.Random(2024)
    plan = [  # (area, keep fern, delete, [(kind, anchor shrub ids, along-axis)])
        ('Deck & Terrace Garden', 176, [177], [('anthurium', (172, 181), 'y'), ('calathea', (173, 182, 175), 'y'), ('sorrel', (174, 180, 179), 'x'),
                                               ('stones', (178,), 'x')]),
        ('West Balcony', 204, [], [('periwinkle', (207, 208, 209), 'y'), ('lantana orange', (210, 211, 196), 'y'), ('mondo', (197, 198, 199), 'y'),
                                   ('rain lily', (200, 201, 202), 'y'), ('iceplant', (203, 205, 206), 'y'), ('lantana pink', (212, 213, 214), 'y')]),
    ]
    for area, keep, delete, drifts in plan:
        for i in delete:
            o, p = _root_pos(f'{area} – Shrub #{i}')
            if o: remove_tree(o)
        for kind, ids, axis in drifts:
            objs = [_root_pos(f'{area} – Shrub #{i}') for i in ids]
            objs = [(o, p) for o, p in objs if o]
            if not objs: LOG['skipped'].append(f'drift {kind}: anchors missing'); continue
            cols = cols_of(objs[0][0]); ctr = sum((p for o, p in objs), Vector()) / len(objs)
            if area == 'West Balcony' and -5.4 < ctr.y < 4.75: ctr.x = -9.27          # the 0.42 m soil strip along the parapet
            for o, p in objs: remove_tree(o)
            n = 1 if kind == 'stones' else 3
            for k in range(n):                            # a tight odd-numbered drift: one clump + two satellites
                sp_ = 0.48 if kind.startswith('lantana') else 0.32
                a_, c_ = [(0, 0), (sp_, 0.05), (-sp_ * 0.85, -0.06)][k]       # (along, across) offsets
                pos = Vector((ctr.x + c_, ctr.y + a_, 0)) if axis == 'y' else Vector((ctr.x + a_, ctr.y + c_, 0))
                pos.z = support_z(pos.x, pos.y, 0.05, 0.05, ctr.z)
                make_clump(kind, f'{area.split(" ")[0] if area.startswith("Deck") else "W. Balcony"} drift {kind} {k + 1}', cols, pos, rng)
            LOG['modified'].append(f'{area}: ferns {list(ids)} -> {n} x {kind} drift at ({ctr.x:.2f}, {ctr.y:.2f})')
        LOG['modified'].append(f'{area}: fern #{keep} kept (fern_02 now 2 flat-wide)')
    # the W. balcony stone group replaces nothing: it sits at the south end with the pot cluster

# ---------------------------------------------------------------- table lamps (white gourd lamp x4 -> dining pair kept)
def shade_mat(name, base, kind=None):
    """lamp shade: glowing translucent fabric; kind 'pleat' (mustard silk) or 'block' (Sanganeri block print)"""
    full = PFX + 'shade ' + name
    m = bpy.data.materials.get(full)
    if m: return m
    m, nt, p = _new_mat(full)
    _set(p, 'Roughness', 0.8); _set(p, 'Sheen Weight', 0.3)
    tc = nt.nodes.new('ShaderNodeTexCoord'); c = None
    if kind == 'block':                                      # rani-pink buti + leaf-green sprig on cream cotton, irregular hand-print
        v = nt.nodes.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = 28.0; v.inputs['Randomness'].default_value = 0.35
        nt.links.new(tc.outputs['Object'], v.inputs['Vector'])
        nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 220.0; nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
        ad = nt.nodes.new('ShaderNodeMath'); ad.operation = 'MULTIPLY_ADD'; ad.inputs[1].default_value = 0.06
        nt.links.new(nz.outputs[0], ad.inputs[0]); nt.links.new(v.outputs['Distance'], ad.inputs[2])
        r = nt.nodes.new('ShaderNodeValToRGB'); e = r.color_ramp.elements; r.color_ramp.interpolation = 'LINEAR'
        e[0].position = 0.0; e[0].color = (*col('#c43c6e'), 1); e[1].position = 1.0; e[1].color = (*col('#f1e7d4'), 1)
        for pos, cc in ((0.16, '#c43c6e'), (0.2, '#4f7a3c'), (0.24, '#4f7a3c'), (0.29, '#f1e7d4')):
            el = e.new(pos); el.color = (*col(cc), 1)
        nt.links.new(ad.outputs[0], r.inputs['Fac']); c = r.outputs['Color']
    else:
        rgb = nt.nodes.new('ShaderNodeRGB'); rgb.outputs[0].default_value = (*col(base), 1); c = rgb.outputs[0]
    nt.links.new(c, p.inputs['Base Color'])
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    tr = nt.nodes.new('ShaderNodeBsdfTranslucent'); nt.links.new(c, tr.inputs['Color'])
    mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs['Fac'].default_value = 0.55
    nt.links.new(p.outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs['Surface'])
    return m

def lamp_body(B, kind):
    """built standing on z=0; returns shade (bottom z, top z); bulb sits at mid-shade"""
    mb = mat_brass()
    if kind == 'rust stoneware':                              # ovoid rust-glazed stoneware base, antique-brass neck, pleated mustard shade
        prof = [(0, 0), (0.07, 0), (0.075, 0.008), (0.1, 0.06), (0.115, 0.15), (0.1, 0.24), (0.05, 0.29), (0.03, 0.3), (0, 0.3)]
        lathe(B, chaikin(prof, 2), glaze_mat('#a63c22'), 64)
        lathe(B, [(0, 0.3), (0.022, 0.3), (0.016, 0.33), (0.012, 0.42), (0, 0.42)], mb, 24)
        z0, z1, r0, r1 = 0.38, 0.6, 0.2, 0.13
        lathe(B, [(r0, z0), (r1, z1), (r1 - 0.002, z1), (r0 - 0.002, z0)], shade_mat('mustard pleat', '#d49a2a'), 96, ribs=48, rib_amp=0.035, rib_from=0)
    else:                                                     # hand-turned teak column, brass collar, block-print drum shade
        prof = [(0, 0), (0.08, 0), (0.08, 0.02), (0.06, 0.035), (0.045, 0.06), (0.06, 0.1), (0.035, 0.16), (0.03, 0.22), (0.05, 0.26),
                (0.03, 0.3), (0.025, 0.33), (0, 0.33)]
        lathe(B, chaikin(prof, 1), mat_teak(), 48)
        lathe(B, [(0, 0.33), (0.03, 0.33), (0.03, 0.345), (0.012, 0.35), (0.012, 0.43), (0, 0.43)], mb, 24)
        z0, z1, r0, r1 = 0.39, 0.61, 0.17, 0.15
        lathe(B, [(r0, z0), (r1, z1)], tex_mat('block print shade', 'block_print_rani', glow=True), 72, uv=True)
        lathe(B, [(r1 - 0.002, z1), (r0 - 0.002, z0)], tex_mat('block print shade', 'block_print_rani', glow=True), 72, uv=True)
        lathe(B, [(r0 + .001, z0 - .002), (r0 + .003, z0 - .002), (r0 + .003, z0 + .008), (r0 + .001, z0 + .008)], M('shade trim rani', '#c43c6e', 0.6), 64)
    lathe(B, [(0, 0.44), (0.012, 0.44), (0.016, 0.47), (0.012, 0.51), (0, 0.51)], existing('Lamp bulb', lambda: M('bulb', '#fff4e0', 0.2)), 16)
    return z0, z1

def swap_lamp(src, tag, kind, light_name):
    if already(tag): return
    r = get_root(src)
    if r is None: return
    lo, hi = world_bb([r] + list(r.children_recursive)); like = cols_of(r)
    B = Builder(); lamp_body(B, kind); o = B.emit(tag, bevel=0.0015)
    c = (lo + hi) / 2; remove_tree(r); link(o, like)
    o.location = (c.x, c.y, support_z(c.x, c.y, 0.05, 0.05, lo.z) + 0.001); LOG['created'].append(o.name); _tag_src(o)
    L = bpy.data.objects.get(light_name)
    if L and L.type == 'LIGHT':                               # the room's lamp light moves into the new bulb
        L.location = (c.x, c.y, o.location.z + 0.475); LOG['moved'].append(f'{light_name}: into the bulb of {o.name}')

def swap_ph_plant(src, tag, asset, target_h):
    """a whole scanned potted plant (Poly Haven, CC0) in the old footprint, scaled to target height"""
    if bpy.data.objects.get(PFX + tag): return
    r = get_root(src)
    if r is None: return
    lo, hi = world_bb([r] + list(r.children_recursive)); like = cols_of(r); c = (lo + hi) / 2
    names = [o.name for o in ph_objects(asset) if o.type == 'MESH']
    remove_tree(r)
    root, parts, dims = ph_copy(asset, names, PFX + tag, like, Vector((c.x, c.y, 0)), random.Random(7).uniform(0, 6.28), 1.0)
    k = target_h / max(dims.z, 1e-3); root.scale = (k, k, k)
    root.location.z = support_z(c.x, c.y, 0.05, 0.05, lo.z) + 0.001; _tag_src(root)

def style_family_table():
    """family coffee table: the peacock bowl scaled up to 34 cm, paired with a scanned antique brass lota pot, offset to a third"""
    b = bpy.data.objects.get(PFX + 'Family Lounge glazed bowl')
    if b is None or b.get('v8_styled'): return
    b['v8_styled'] = 1; bpy.context.view_layer.update()
    ps = [b.matrix_world @ Vector(c_) for c_ in b.bound_box]; w = max(p.x for p in ps) - min(p.x for p in ps)
    k = 0.34 / max(w, 1e-3); b.scale = tuple(v * k for v in b.scale)
    for sl in b.material_slots:
        if sl.material and 'glaze' in sl.material.name and '16707a' in sl.material.name: sl.material = reactive_glaze('#16707a', '#a63c22', 0.05, 0.085, 'bowl peacock-rust')
    bpy.context.view_layer.update(); c = b.matrix_world.translation
    for dx in (0.26, -0.26, 0.0):                            # brass pot a third along the table, on whichever side the top continues
        zt = support_z(c.x + dx, c.y + 0.12, 0.02, 0.02, c.z - 0.05)
        if abs(zt - c.z) < 0.03: break
    root, parts, dims = ph_copy('brass_pot_01', ['brass_pot_01', 'brass_pot_01_lid'], PFX + 'Family Lounge brass lota pot', cols_of(b),
                                Vector((c.x + dx, c.y + 0.12, zt + 0.001)), 0.6, 0.5)
    b.location.x -= dx * 0.25
    LOG['modified'].append('Family Lounge glazed bowl: 34 cm, peacock glaze breaking to rust at the rim; paired with a brass lota pot')

def apply():
    for k in LOG: LOG[k].clear()
    before = inventory()
    swap_foyer_vase(); swap_foyer_mirror()
    swap_floor_plant('Foyer – Plant #9', 'Foyer dracaena', 'dracaena', 'brass hammered', 9, pot_r=0.15, pot_h=0.30, adjust=(0.02, -0.16, -0.03, -0.16), grow=0.05)
    swap_dining_bowl(); swap_dining_vase(); swap_dining_console_urli()
    r = get_root('Dining – Candle #37')                    # review: a lone unlit taper on the long table looks forgotten -> removed
    if r is not None: remove_tree(r); LOG['modified'].append('Dining – Candle #37: removed (lone unlit taper)')
    retexture('Bedroom 2 – Bed #95 bolster', 'dabu indigo')
    swap_floor_plant('Bedroom 3 – Plant #147', 'Bedroom 3 rubber plant', 'rubber', 'reactive #c99a22 #6b4a1e', 147, pot_r=0.14, pot_h=0.28, adjust=(-0.16, -0.04, -0.2, 0.04), grow=0.06)
    retexture('Bedroom 3 – Bed #140 cushion 1', 'ikat rust'); retexture('Bedroom 3 – Bed #140 cushion 2', 'kantha ochre')
    swap_floor_plant('Master Bedroom – Plant #122', 'Master snake plant', 'snake', 'reactive #b4532a #5e3a20', 122, adjust=(0.0, 0.24, 0.0, 0.06))
    swap_floor_plant('Master Balcony – Plant #216', 'Master Balcony bougainvillea', 'bougainvillea', 'ph clay', 216, pot_r=0.15)
    swap_walkin_basket()
    swap_floor_plant('West Balcony – Plant #190', 'West Balcony bird of paradise', 'strelitzia', 'reactive #e0951c #6b3a1a', 190, pot_r=0.17, pot_h=0.32, at=(-9.27, 4.35, 0.27))
    swap_floor_plant('West Balcony – Plant #192', 'West Balcony areca palm', 'areca', 'reactive #243a7a #b8862a', 192, pot_r=0.18, pot_h=0.34, at=(-9.15, -5.75, 0.3))
    swap_floor_plant('West Balcony – Pot plant #194', 'West Balcony echeveria bowl', 'echeveria', 'celadon bowl', 194, at=(-9.27, -5.2, 0.17))
    swap_floor_plant('West Balcony – Pot plant #195', 'West Balcony aloe bowl', 'aloe', 'glazed #e0951c', 195, at=(-9.27, -4.8, 0.17))
    swap_floor_plant('West Balcony – Plant #191', 'West Balcony ZZ plant', 'zz', 'glazed #16707a', 191, pot_r=0.15, pot_h=0.3, at=(-9.27, 3.85, 0.2))
    swap_floor_plant('West Balcony – Pot plant #193', 'West Balcony jade plant', 'jade', 'glazed #243a7a', 193, at=(-9.27, 3.42, 0.16))
    swap_lamp('Family Lounge – Table lamp #128', 'Family Lounge rust stoneware lamp', 'rust stoneware', 'Lamp 27')
    swap_lamp('Living – Table lamp #20', 'Living teak lamp with block-print shade', 'teak block print', 'Lamp 2')
    ground_drifts()                               # round 2: fern_02 x30 -> 2 + drifts of 8 different low plantings
    # coordinator request (settle-package review): urn plant at most 2x (deck #160 + bedroom 1 remain), pumpkin pouf only as the living pair
    swap_floor_plant('Family Lounge – Plant #136', 'Family Lounge monstera', 'monstera', 'reactive #16707a #6b3a1e', 136, pot_r=0.18, pot_h=0.34, grow=0.1)
    swap_floor_plant('Family Lounge – Plant #137', 'Family Lounge olive tree', 'olive', 'glazed #a63c22', 137, pot_r=0.15, pot_h=0.32)
    # Living #22 sits wedged behind the corner side table + lamp + curtain: a replacement only reads as a pot peeking out, so the corner is
    # left clear instead (calm = uncluttered; decor count goes down by one)
    r = get_root('Living – Plant #22')
    if r is not None and not r.get('v8_decor_cleared'):
        remove_tree(r); LOG['modified'].append('Living – Plant #22: removed (cramped corner behind side table #19 / lamp / curtain)')
    swap_floor_plant('Deck & Terrace Garden – Plant #161', 'Deck areca palm', 'areca', 'glazed #e0951c', 161, pot_r=0.19, pot_h=0.38)
    swap_tabletop('Family Lounge – Urli #132', 'Family Lounge glazed bowl', 'glazed bowl', 132)
    swap_tabletop('Living – Urli #17', 'Living books and brass bowl', 'books', 17)
    style_family_table()
    # haworthia pot (potted_plant_04) was 10x: keep deck #166 + kitchen #57, vary the rest (deck hero colours saffron / indigo)
    swap_floor_plant('Deck & Terrace Garden – Pot plant #167', 'Deck barrel cactus', 'cactus', 'glazed #243a7a', 167)
    swap_floor_plant('Deck & Terrace Garden – Pot plant #168', 'Deck kalanchoe', 'kalanchoe', 'glazed #e0951c', 168)
    swap_ph_plant('Deck & Terrace Garden – Pot plant #183', 'Deck syngonium (scanned)', 'potted_plant_02', 0.42)
    swap_floor_plant('Deck & Terrace Garden – Pot plant #184', 'Deck jade plant', 'jade', 'glazed #243a7a', 184)
    swap_floor_plant('Deck & Terrace Garden – Pot plant #185', 'Deck echeveria bowl', 'echeveria', 'glazed #e0951c', 185, at=(6.3, -3.93, 0.13))
    swap_pouf('Family Lounge – Pouf #134', 'Family Lounge teak bajot stool', 'teak stool', 134)
    swap_pouf('Deck & Terrace Garden – Pouf #159', 'Deck saffron floor cushion', 'kilim cushion', 159)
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
