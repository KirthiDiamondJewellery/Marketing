"""v8 FULL-HEIGHT FITTINGS (round 2): storage carried up to the ceiling as proper two-stage antique pieces.

Client (flat-wide rule): "All fittings such as cupboards, wall fittings and kitchen cupboards should be extended to the ceiling".
Review round 1 fixes: moulding hierarchy (waist bead at the loft line, the full crown at the ceiling), one shared old-teak
material with real-scale straight grain, per-board variation and wear, the two bedroom wardrobes differentiated, the maid's
flat-pack slab almirah re-made as a framed teak almirah, the utility tower re-made as a sage painted shaker cupboard.

Units (found at run time, never by fixed coordinates; the measured originals are stored on the unit ('v8fh_spec' /
'v8fh_cut') so a re-run rebuilds the same thing after the originals were replaced):
  * Bedroom 2 – Wardrobe #* (storage.py antique almirah): re-fronted in old teak, raised-and-FIELDED frame-and-panel leaves,
    carved (dentil) frieze, bracket feet, antique-brass drop-ring pulls and escutcheons.
  * Bedroom 3 – Wardrobe #*: (r8) the SAME detail set as Bed 2 (raised fields, plain stiles, dentil crown, drop rings, concealed
    hinges, bracket feet); earlier rounds: plain CHAMFERED frame-and-panel leaves, exposed brass butterfly hinges,
    ring pulls on plates; square feet kept (re-materialled).
    Both: the old mid cornice + frieze are replaced by a 35 mm waist bead at the loft line; a loft with the SAME leaf
    construction sits on it, aligned with the leaves below; the crown (frieze, bed mould, cornice, 15 mm scribe fillet) sits
    at the ceiling and returns on free ends only. One pull per leaf on its meeting stile at the same heights in every tier.
  * the maid's room almirah (a loose oak box + dark grip line inside "Maid's Room – Decor"): those loose parts are cut out of
    the Decor mesh and the almirah is rebuilt at the same footprint as a framed teak almirah: 100 mm recessed plinth, 2 leaves
    on one split line, waist bead at the old 2.0 m top, 2-leaf loft, 60 mm crown scribed to the ceiling, a brass knob per leaf.
  * the utility tall unit (a loose 0.97 x 0.36 x 2.2 m plaster box inside "Utility / Drying – Decor"; plan.json and the build
    scripts have no duct, shaft or column there and it is cupboard depth, so it is storage): cut out and rebuilt as a sage
    (#9caf94) painted shaker broom cupboard, 2 leaves on a vertical split with 3 mm reveals, loft split at the old 2.2 m line,
    recessed plinth, crown with scribe, antique-brass knobs.
EXCLUDED: the master walk-in (package A2), kitchens, the passage linen/library unit, Bedroom 1, bathroom vanities, v7*/v8*
objects, low free-standing furniture.

Every created object is prefixed 'v8_fullheight ' and parented to its unit (maid / utility: a new 'v8_fullheight ...' empty) and
linked into the unit's room collection(s). Re-running deletes all 'v8_fullheight ' objects first and rebuilds (idempotent).

    python3 mods/v8_fullheight.py <in.blend> <out.blend>        # also writes mods/v8_fullheight.json
    import v8_fullheight; rep = v8_fullheight.apply(log=print); v8_fullheight.check()
"""
import bpy, bmesh, math, os, re, sys, json
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

PREFIX = 'v8_fullheight '
GAP = 0.001
KW = re.compile(r'wardrobe|cupboard|cabinet|almirah|storage|shoe|linen|wall unit|closet|\bloft\b', re.I)
EXCL_NAME = re.compile(r'^(v7|v8)|Bedroom 1|Kitchen|Passage|nursery|vanity|washstand|basin|walk-?in', re.I)
LOW = re.compile(r'sideboard|console|tv unit|\btv\b|dresser|chest|nightstand|bedside|mandir|vanity|washstand|bench|desk|table', re.I)
EXCL_COLL = re.compile(r'^(Bedroom 1|Kitchen|Wet Kitchen|Passage & Linen)$')
STRUCT = re.compile(r'wall|ceiling|beam|rafter|plate|header|ledger|roof|soffit|column|slab', re.I)
SOFT_MAT = re.compile(r'glass|steel|metal|chrome|leaf|trunk|fabric|linen|cotton|velvet|water|ceramic|mirror|brass', re.I)
ROT90 = math.pi / 2


def _lin(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


# ------------------------------------------------------------------------------------------------------------ materials
def _nodes(m):
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); return nt, nt.nodes.new, nt.links.new


def _math(N, L, op, a, b=None):
    n = N('ShaderNodeMath'); n.operation = op
    for i, x in enumerate((a, b)):
        if x is None: continue
        if isinstance(x, (int, float)): n.inputs[i].default_value = x
        else: L(x, n.inputs[i])
    return n.outputs[0]


def _board_coords(N, L, jitter=(13.1, 7.7, 5.3), base=0.0, wobble=0.0):
    """object coords rotated by the object's 'v8_grain_rot' + base (+- wobble per board, about local Y = the front normal), plus a
    per-object offset"""
    tc = N('ShaderNodeTexCoord'); oi = N('ShaderNodeObjectInfo')
    at = N('ShaderNodeAttribute'); at.attribute_type = 'OBJECT'; at.attribute_name = 'v8_grain_rot'
    vr = N('ShaderNodeVectorRotate'); vr.rotation_type = 'Y_AXIS'; L(tc.outputs['Object'], vr.inputs['Vector'])
    ang = _math(N, L, 'ADD', at.outputs['Fac'], base)
    if wobble: ang = _math(N, L, 'ADD', ang, _math(N, L, 'MULTIPLY', _math(N, L, 'SUBTRACT', _math(N, L, 'FRACT', _math(N, L, 'MULTIPLY', oi.outputs['Random'], 7.13)), 0.5), 2 * wobble))
    L(ang, vr.inputs['Angle'])
    cr = N('ShaderNodeCombineXYZ')
    for i in range(3): L(oi.outputs['Random'], cr.inputs[i])
    off = N('ShaderNodeVectorMath'); off.operation = 'MULTIPLY'; off.inputs[1].default_value = jitter; L(cr.outputs[0], off.inputs[0])
    ad = N('ShaderNodeVectorMath'); ad.operation = 'ADD'; L(vr.outputs[0], ad.inputs[0]); L(off.outputs[0], ad.inputs[1])
    return ad.outputs[0], oi.outputs['Random']


def _teak_procedural(n='v8 old teak'):
    """fallback procedural old teak: straight real-scale grain along local Z (rails rotated), per-board offset and tone (+-3 % hue),
    satin roughness 0.44-0.62, slightly darker / drier in recesses (AO), fine pore bump"""
    m = bpy.data.materials.new(n); nt, N, L = _nodes(m)
    out = N('ShaderNodeOutputMaterial'); bs = N('ShaderNodeBsdfPrincipled'); L(bs.outputs[0], out.inputs[0])
    p, rnd = _board_coords(N, L)
    def vmul(v, k):
        n_ = N('ShaderNodeVectorMath'); n_.operation = 'MULTIPLY'; n_.inputs[1].default_value = k; L(v, n_.inputs[0]); return n_.outputs[0]
    # low-frequency warp so the grain wanders like sawn timber, never ruler-straight
    wn = N('ShaderNodeTexNoise'); wn.inputs['Scale'].default_value = 3.5; wn.inputs['Detail'].default_value = 2.0; L(vmul(p, (1.0, 1.0, 0.15)), wn.inputs['Vector'])
    wsub = N('ShaderNodeVectorMath'); wsub.operation = 'SUBTRACT'; L(wn.outputs['Color'], wsub.inputs[0]); wsub.inputs[1].default_value = (0.5, 0.5, 0.5)
    p2n = N('ShaderNodeVectorMath'); p2n.operation = 'ADD'; L(p, p2n.inputs[0]); L(vmul(wsub.outputs[0], (0.06, 0.06, 0.0)), p2n.inputs[1]); p2 = p2n.outputs[0]
    # grain: fine irregular streaks 2-6 mm apart (noise stretched along the grain, warped), low contrast; one faint figure wave
    sk2 = N('ShaderNodeTexNoise'); sk2.inputs['Scale'].default_value = 210.0; sk2.inputs['Detail'].default_value = 3.0
    sk2.inputs['Roughness'].default_value = 0.55; L(vmul(p2, (1.0, 1.0, 0.012)), sk2.inputs['Vector'])
    sk3 = N('ShaderNodeTexNoise'); sk3.inputs['Scale'].default_value = 70.0; sk3.inputs['Detail'].default_value = 2.0; L(vmul(p2, (1.0, 1.0, 0.02)), sk3.inputs['Vector'])
    fw = N('ShaderNodeTexWave'); fw.wave_type = 'BANDS'; fw.bands_direction = 'X'; fw.inputs['Scale'].default_value = 3.0
    fw.inputs['Distortion'].default_value = 12.0; fw.inputs['Detail'].default_value = 4.0; L(vmul(p2, (1.0, 1.0, 0.04)), fw.inputs['Vector'])
    gl = _math(N, L, 'ADD', _math(N, L, 'MULTIPLY', _math(N, L, 'POWER', sk2.outputs['Fac'], 2.0), 0.9),
               _math(N, L, 'ADD', _math(N, L, 'MULTIPLY', sk3.outputs['Fac'], 0.25), _math(N, L, 'MULTIPLY', fw.outputs['Fac'], 0.12)))
    sk = N('ShaderNodeTexNoise'); sk.inputs['Scale'].default_value = 7.0; sk.inputs['Detail'].default_value = 4.0
    sk.inputs['Roughness'].default_value = 0.5; L(vmul(p2, (1.0, 1.0, 0.06)), sk.inputs['Vector'])           # soft tonal streaks
    fn = N('ShaderNodeTexNoise'); fn.inputs['Scale'].default_value = 520.0; fn.inputs['Detail'].default_value = 1.0; L(vmul(p, (1.0, 1.0, 0.01)), fn.inputs['Vector'])
    bn = N('ShaderNodeTexNoise'); bn.inputs['Scale'].default_value = 1.6; bn.inputs['Detail'].default_value = 1.0; L(p, bn.inputs['Vector'])
    wr = N('ShaderNodeValToRGB'); r = wr.color_ramp; r.interpolation = 'EASE'
    r.elements[0].position = 0.0; r.elements[0].color = (*_lin('#614024'), 1)
    r.elements[1].position = 0.45; r.elements[1].color = (*_lin('#744b2e'), 1)
    e = r.elements.new(0.8); e.color = (*_lin('#885d36'), 1)
    fine = _math(N, L, 'MULTIPLY', _math(N, L, 'SUBTRACT', fn.outputs['Fac'], 0.5), 0.10)
    tone = _math(N, L, 'ADD', _math(N, L, 'MULTIPLY', sk.outputs['Fac'], 0.55), 0.30)                         # ~0.47-0.85
    tone = _math(N, L, 'ADD', tone, _math(N, L, 'MULTIPLY', _math(N, L, 'SUBTRACT', bn.outputs['Fac'], 0.5), 0.25))
    tot = _math(N, L, 'SUBTRACT', _math(N, L, 'ADD', tone, fine), _math(N, L, 'MULTIPLY', gl, 0.2))
    L(tot, wr.inputs['Fac'])
    hs = N('ShaderNodeHueSaturation'); L(wr.outputs['Color'], hs.inputs['Color'])
    r2 = _math(N, L, 'FRACT', _math(N, L, 'MULTIPLY', rnd, 17.31))
    L(_math(N, L, 'ADD', _math(N, L, 'MULTIPLY', _math(N, L, 'SUBTRACT', r2, 0.5), 0.03), 0.5), hs.inputs['Hue'])
    L(_math(N, L, 'ADD', _math(N, L, 'MULTIPLY', _math(N, L, 'SUBTRACT', rnd, 0.5), 0.10), 1.0), hs.inputs['Value'])
    ao = N('ShaderNodeAmbientOcclusion'); ao.only_local = True; ao.inputs['Distance'].default_value = 0.025
    grime = N('ShaderNodeMix'); grime.data_type = 'RGBA'; grime.blend_type = 'MULTIPLY'
    L(_math(N, L, 'SUBTRACT', 1.0, ao.outputs['AO']), grime.inputs['Factor'])
    L(hs.outputs['Color'], grime.inputs['A']); grime.inputs['B'].default_value = (0.62, 0.55, 0.48, 1)
    L(grime.outputs['Result'], bs.inputs['Base Color'])
    rn = N('ShaderNodeTexNoise'); rn.inputs['Scale'].default_value = 9.0; L(p, rn.inputs['Vector'])
    rough = _math(N, L, 'ADD', _math(N, L, 'MULTIPLY', rn.outputs['Fac'], 0.13), 0.44)
    rough = _math(N, L, 'ADD', rough, _math(N, L, 'MULTIPLY', _math(N, L, 'SUBTRACT', 1.0, ao.outputs['AO']), 0.08))
    L(_math(N, L, 'MINIMUM', rough, 0.62), bs.inputs['Roughness'])
    bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.08; bp.inputs['Distance'].default_value = 0.0004
    L(_math(N, L, 'SUBTRACT', fine, _math(N, L, 'MULTIPLY', gl, 0.3)), bp.inputs['Height']); L(bp.outputs[0], bs.inputs['Normal'])
    return m


def _veneer_images():
    """the teak veneer image set already used by the flat's doors ('Door teak' / 'Master teak'), if present in the blend"""
    out = {}
    for m in (bpy.data.materials.get('Door teak'), bpy.data.materials.get('Master teak')):
        if not m or not m.use_nodes: continue
        for nd in m.node_tree.nodes:
            if nd.type == 'TEX_IMAGE' and nd.image:
                nn = nd.image.name.lower()
                k = 'diff' if 'diff' in nn else 'rough' if 'rough' in nn else 'nor' if 'nor' in nn else None
                if k and k not in out: out[k] = nd.image
        if 'diff' in out: break
    return out


def teak():
    """the one shared old teak. Uses the flat's real teak-veneer images (same species and grain as the doors), box-projected on
    per-board coordinates: every board gets its own patch of the veneer (Object Info random offset), rails turned 90 deg, +-3 % hue and
    +-6 % value per board, saturation x0.9, roughness from the veneer map (0.45-0.6), slightly darker in recesses (AO).
    Falls back to the procedural grain when the images are not in the blend."""
    n = 'v8 old teak'; m = bpy.data.materials.get(n)
    if m: return m
    imgs = _veneer_images()
    if 'diff' not in imgs: return _teak_procedural(n)
    m = bpy.data.materials.new(n); nt, N, L = _nodes(m)
    out = N('ShaderNodeOutputMaterial'); bs = N('ShaderNodeBsdfPrincipled'); L(bs.outputs[0], out.inputs[0])
    # the veneer image's grain runs along its U: turn it 90 deg so it runs up stiles / panels and lengthwise on rails / crown
    # (rails carry v8_grain_rot = 90 deg), +-2 deg per board, and stretch 2.5x along the grain so the flat-sawn cathedral figure
    # reads as straight quarter-sawn streaks
    p0, rnd = _board_coords(N, L, jitter=(3.1, 2.3, 4.7), base=ROT90, wobble=math.radians(2.0))
    mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (0.25, 1.0, 1.0); L(p0, mp.inputs['Vector'])
    # across the grain (box-projection V = Z on vertical faces, Y on horizontal ones) the coordinate ping-pongs inside the scan's
    # straightest band (rows v 0.424-0.570: no knots, no cathedral loops), i.e. book-matched straight-grain flitches
    sx = N('ShaderNodeSeparateXYZ'); L(mp.outputs['Vector'], sx.inputs[0]); cx = N('ShaderNodeCombineXYZ'); L(sx.outputs[0], cx.inputs[0])
    for i in (1, 2): L(_math(N, L, 'ADD', _math(N, L, 'PINGPONG', sx.outputs[i], 0.146), 0.424), cx.inputs[i])
    p = cx.outputs[0]
    def tex(img, cs):
        t = N('ShaderNodeTexImage'); t.image = img; t.projection = 'BOX'; t.projection_blend = 0.15
        L(p, t.inputs['Vector']); return t
    d = tex(imgs['diff'], 'sRGB')
    hs = N('ShaderNodeHueSaturation'); L(d.outputs['Color'], hs.inputs['Color']); hs.inputs['Saturation'].default_value = 1.0
    r2 = _math(N, L, 'FRACT', _math(N, L, 'MULTIPLY', rnd, 17.31))
    L(_math(N, L, 'ADD', _math(N, L, 'MULTIPLY', _math(N, L, 'SUBTRACT', r2, 0.5), 0.03), 0.5), hs.inputs['Hue'])
    L(_math(N, L, 'ADD', _math(N, L, 'MULTIPLY', _math(N, L, 'SUBTRACT', rnd, 0.5), 0.12), 1.0), hs.inputs['Value'])
    ao = N('ShaderNodeAmbientOcclusion'); ao.only_local = True; ao.inputs['Distance'].default_value = 0.025
    grime = N('ShaderNodeMix'); grime.data_type = 'RGBA'; grime.blend_type = 'MULTIPLY'
    L(_math(N, L, 'SUBTRACT', 1.0, ao.outputs['AO']), grime.inputs['Factor'])
    tint = N('ShaderNodeMix'); tint.data_type = 'RGBA'; tint.blend_type = 'MULTIPLY'; tint.inputs['Factor'].default_value = 1.0
    # tint calibrated so the straight band's mean albedo = STYLE's old teak #8a5a30 (true colour, top of the #6b4428-#8a5a30 range)
    L(hs.outputs['Color'], tint.inputs['A']); tint.inputs['B'].default_value = (0.592, 0.457, 0.322, 1)
    # fine straight dark streaks along the grain at ~12 %: quarter-sawn teak's mineral lines
    sm = N('ShaderNodeMapping'); sm.inputs['Scale'].default_value = (1.5, 160.0, 160.0); L(p0, sm.inputs['Vector'])
    sn = N('ShaderNodeTexNoise'); sn.inputs['Scale'].default_value = 1.0; sn.inputs['Detail'].default_value = 2.0; L(sm.outputs['Vector'], sn.inputs['Vector'])
    sr = N('ShaderNodeMapRange'); sr.inputs['From Min'].default_value = 0.56; sr.inputs['From Max'].default_value = 0.72; L(sn.outputs['Fac'], sr.inputs['Value'])
    st = N('ShaderNodeMix'); st.data_type = 'RGBA'; st.blend_type = 'MULTIPLY'; L(_math(N, L, 'MULTIPLY', sr.outputs['Result'], 0.13), st.inputs['Factor'])
    L(tint.outputs['Result'], st.inputs['A']); st.inputs['B'].default_value = (0.36, 0.27, 0.2, 1)
    L(st.outputs['Result'], grime.inputs['A']); grime.inputs['B'].default_value = (0.62, 0.55, 0.48, 1)
    L(grime.outputs['Result'], bs.inputs['Base Color'])
    try: bs.inputs['Coat Weight'].default_value = 0.05; bs.inputs['Coat Roughness'].default_value = 0.35      # satin oil, not lacquer
    except Exception: pass
    if 'rough' in imgs:
        rt = tex(imgs['rough'], 'Non-Color')
        L(_math(N, L, 'ADD', _math(N, L, 'MULTIPLY', rt.outputs['Color'], 0.10), 0.45), bs.inputs['Roughness'])
    else: bs.inputs['Roughness'].default_value = 0.52
    if 'nor' in imgs:
        nm_ = tex(imgs['nor'], 'Non-Color'); nmap = N('ShaderNodeNormalMap'); nmap.inputs['Strength'].default_value = 0.6
        L(nm_.outputs['Color'], nmap.inputs['Color']); L(nmap.outputs['Normal'], bs.inputs['Normal'])
    return m


def darker(m, k=0.28):
    """copy of material m with its base colour multiplied by k (scribe fillets: a readable shadow line at the ceiling)"""
    n = m.name + ' (fillet)'; d = bpy.data.materials.get(n)
    if d: return d
    d = m.copy(); d.name = n; nt = d.node_tree
    bs = next(x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED'); lk = bs.inputs['Base Color'].links
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1.0
    mx.inputs['B'].default_value = (k, k, k, 1)
    if lk: nt.links.new(lk[0].from_socket, mx.inputs['A'])
    else: mx.inputs['A'].default_value = bs.inputs['Base Color'].default_value
    nt.links.new(mx.outputs['Result'], bs.inputs['Base Color']); return d


def brass():
    """antique brass with patina variation, darker in recesses, not mirror gold"""
    n = 'v8 antique brass'; m = bpy.data.materials.get(n)
    if m: return m
    m = bpy.data.materials.new(n); nt, N, L = _nodes(m)
    out = N('ShaderNodeOutputMaterial'); bs = N('ShaderNodeBsdfPrincipled'); L(bs.outputs[0], out.inputs[0])
    tc = N('ShaderNodeTexCoord'); nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 70.0; nz.inputs['Detail'].default_value = 6.0
    L(tc.outputs['Object'], nz.inputs['Vector'])
    ao = N('ShaderNodeAmbientOcclusion'); ao.only_local = True; ao.inputs['Distance'].default_value = 0.006
    cr = N('ShaderNodeValToRGB'); r = cr.color_ramp
    r.elements[0].position = 0.30; r.elements[0].color = (*_lin('#7a5c34'), 1)
    r.elements[1].position = 0.70; r.elements[1].color = (*_lin('#b8924f'), 1)
    L(_math(N, L, 'MULTIPLY', nz.outputs['Fac'], ao.outputs['AO']), cr.inputs['Fac'])
    L(cr.outputs['Color'], bs.inputs['Base Color']); bs.inputs['Metallic'].default_value = 1.0
    L(_math(N, L, 'ADD', _math(N, L, 'MULTIPLY', _math(N, L, 'SUBTRACT', 1.0, nz.outputs['Fac']), 0.12), 0.29), bs.inputs['Roughness'])
    return m


def paint(hexc, name, rough=(0.35, 0.5)):
    """satin painted joinery, faint brush streaks along the board, slightly darker in recesses, per-board +-2 % value"""
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); nt, N, L = _nodes(m)
    out = N('ShaderNodeOutputMaterial'); bs = N('ShaderNodeBsdfPrincipled'); L(bs.outputs[0], out.inputs[0])
    p, rnd = _board_coords(N, L)
    st = N('ShaderNodeVectorMath'); st.operation = 'MULTIPLY'; st.inputs[1].default_value = (1.0, 1.0, 0.05); L(p, st.inputs[0])
    nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 90.0; L(st.outputs[0], nz.inputs['Vector'])
    ao = N('ShaderNodeAmbientOcclusion'); ao.only_local = True; ao.inputs['Distance'].default_value = 0.02
    mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
    L(_math(N, L, 'SUBTRACT', 1.0, ao.outputs['AO']), mx.inputs['Factor']); mx.inputs['A'].default_value = (*_lin(hexc), 1)
    mx.inputs['B'].default_value = (0.7, 0.68, 0.62, 1)
    hs = N('ShaderNodeHueSaturation'); L(mx.outputs['Result'], hs.inputs['Color'])
    L(_math(N, L, 'ADD', _math(N, L, 'MULTIPLY', _math(N, L, 'SUBTRACT', rnd, 0.5), 0.04), 1.0), hs.inputs['Value'])
    L(hs.outputs['Color'], bs.inputs['Base Color'])
    L(_math(N, L, 'ADD', _math(N, L, 'MULTIPLY', nz.outputs['Fac'], rough[1] - rough[0]), rough[0]), bs.inputs['Roughness'])
    bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.03; bp.inputs['Distance'].default_value = 0.0003
    L(nz.outputs['Fac'], bp.inputs['Height']); L(bp.outputs[0], bs.inputs['Normal'])
    return m


def shadow():
    m = bpy.data.materials.get('v8 plinth shadow')
    if m: return m
    m = bpy.data.materials.new('v8 plinth shadow'); m.use_nodes = True
    p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); p.inputs['Base Color'].default_value = (*_lin('#2b241e'), 1)
    p.inputs['Roughness'].default_value = 0.8; return m


# ----------------------------------------------------------------------------------------------------------------- helpers
def _coll_of(o):
    return [c for c in o.users_collection] or [bpy.context.scene.collection]


def _rooms_of(o):
    r = o
    while r.parent: r = r.parent
    return [c.name for c in r.users_collection]


def _excluded(o):
    r = o
    while r.parent: r = r.parent
    if EXCL_NAME.search(o.name) or EXCL_NAME.search(r.name): return 'excluded package / room'
    if any(EXCL_COLL.match(c) for c in _rooms_of(o)): return 'excluded room'
    return None


def _wbbox(objs):
    lo = Vector((1e9,) * 3); hi = Vector((-1e9,) * 3)
    for o in objs:
        if o.type != 'MESH': continue
        for c in o.bound_box:
            p = o.matrix_world @ Vector(c); lo = Vector(map(min, lo, p)); hi = Vector(map(max, hi, p))
    return lo, hi


def _lbbox(o, Finv):
    M = Finv @ o.matrix_world; ps = [M @ v.co for v in o.data.vertices]
    return [min(p[i] for p in ps) for i in range(3)], [max(p[i] for p in ps) for i in range(3)]


def _frame(center, front):
    th = math.atan2(front.x, -front.y)
    return Matrix.Translation(center) @ Matrix.Rotation(th, 4, 'Z')


class Builder:
    """geometry in a unit frame F (x = width, front = -Y, z = world up); objects parented to host, verts in host-local coords"""
    def __init__(self, unit_name, host, F, coll_host=None):
        self.name = unit_name; self.host = host; self.F = F; self.coll = coll_host or host
        self.M = host.matrix_world.inverted() @ F; self.objs = []

    def _obj(self, part, bm, mat, rot=0.0):
        bmesh.ops.transform(bm, matrix=self.M, verts=bm.verts)
        nm = f'{PREFIX}{self.name} {part}'
        me = bpy.data.meshes.new(nm); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new(nm, me)
        if mat: me.materials.append(mat)
        for p in me.polygons: p.use_smooth = True
        try: me.set_sharp_from_angle(angle=math.radians(35))
        except Exception: pass
        for c in _coll_of(self.coll): c.objects.link(o)
        o.parent = self.host; o.matrix_parent_inverse = Matrix.Identity(4); o.matrix_basis = Matrix.Identity(4)
        if rot: o['v8_grain_rot'] = rot
        self.objs.append(o); return o

    def box(self, part, xr, yr, zr, mat, bevel=0.0025, segments=3, rot=0.0):
        sx, sy, sz = xr[1] - xr[0], yr[1] - yr[0], zr[1] - zr[0]
        if min(sx, sy, sz) <= 1e-5: return None
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
        if bevel > 0:
            bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(bevel, min(sx, sy, sz) * 0.45), segments=segments, profile=0.5,
                            affect='EDGES', clamp_overlap=True)
        bmesh.ops.translate(bm, vec=((xr[0] + xr[1]) / 2, (yr[0] + yr[1]) / 2, (zr[0] + zr[1]) / 2), verts=bm.verts)
        return self._obj(part, bm, mat, rot)

    def disc(self, part, x, y_face, z, r, depth, mat, segs=24):
        bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r, radius2=r, depth=depth)
        edges = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > 0.6]
        bmesh.ops.bevel(bm, geom=edges, offset=min(0.0018, depth * 0.4), segments=3, profile=0.5, affect='EDGES', clamp_overlap=True)
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(ROT90, 3, 'X'), verts=bm.verts)
        bmesh.ops.translate(bm, vec=(x, y_face - depth / 2 - 0.0003, z), verts=bm.verts)
        return self._obj(part, bm, mat)

    def knob(self, part, x, y_face, z, mat):
        """mushroom knob on a small rose: neck + domed head, ~30 mm"""
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=20, radius1=0.013, radius2=0.013, depth=0.002, matrix=Matrix.Translation((0, 0, 0.001)))
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=20, radius1=0.007, radius2=0.009, depth=0.014, matrix=Matrix.Translation((0, 0, 0.009)))
        bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=10, radius=0.015, matrix=Matrix.Translation((0, 0, 0.022)) @ Matrix.Diagonal((1, 1, 0.55, 1)))
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(ROT90, 3, 'X'), verts=bm.verts)        # +Z -> -Y
        bmesh.ops.translate(bm, vec=(x, y_face - 0.0003, z), verts=bm.verts)
        return self._obj(part, bm, mat)

    def ring(self, part, x, y_face, z, R, r, mat, tilt=-10):
        """pull ring hanging from its top point in front of a face, bottom tipped out by tilt degrees"""
        bm = bmesh.new(); seg, rs = 28, 8; rings = []
        for i in range(seg):
            t = 2 * math.pi * i / seg; c = Vector((R * math.cos(t), 0, R * math.sin(t))); radial = Vector((math.cos(t), 0, math.sin(t)))
            rings.append([bm.verts.new(c + radial * r * math.cos(2 * math.pi * j / rs) + Vector((0, r * math.sin(2 * math.pi * j / rs), 0))) for j in range(rs)])
        for i in range(seg):
            A, Bn = rings[i], rings[(i + 1) % seg]
            for j in range(rs): bm.faces.new((A[j], A[(j + 1) % rs], Bn[(j + 1) % rs], Bn[j]))
        bmesh.ops.translate(bm, vec=(0, 0, -R), verts=bm.verts)
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(tilt), 3, 'X'), verts=bm.verts)
        bmesh.ops.translate(bm, vec=(x, y_face - r - 0.0035, z), verts=bm.verts)
        return self._obj(part, bm, mat)

    def butterfly(self, part, x, y_face, z, mat, s=1.0):
        """exposed butterfly hinge plate (2 mm) centred on x, with a knuckle"""
        pts = [(-0.034, -0.024), (-0.004, -0.011), (0.004, -0.011), (0.034, -0.024), (0.034, 0.024), (0.004, 0.011), (-0.004, 0.011), (-0.034, 0.024)]
        bm = bmesh.new(); vs = [bm.verts.new((px * s, 0, pz * s)) for px, pz in pts]; f = bm.faces.new(vs)
        ex = bmesh.ops.extrude_face_region(bm, geom=[f]); nv = [g for g in ex['geom'] if isinstance(g, bmesh.types.BMVert)]
        bmesh.ops.translate(bm, vec=(0, -0.002, 0), verts=nv)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0006, segments=1, affect='EDGES', clamp_overlap=True)
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=12, radius1=0.0032, radius2=0.0032, depth=0.026 * s,
                              matrix=Matrix.Translation((0, -0.0028, 0)))
        bmesh.ops.translate(bm, vec=(x, y_face - 0.0003, z), verts=bm.verts)
        return self._obj(part, bm, mat)


# ---------------------------------------------------------------------------------------------------------- ray probing
def _ray_up(sc, dg, p, skip, dist=3.0):
    d = Vector((0, 0, 1)); t = Vector(p); obs = []
    for _ in range(12):
        h, loc, n, i, o, m = sc.ray_cast(dg, t, d, distance=dist)
        if not h: return None, None, obs
        if STRUCT.search(o.name) and not o.name.startswith(PREFIX): return loc.z, o.name, obs
        if o.name not in skip and not o.name.startswith(PREFIX): obs.append((o.name, round(loc.z, 3)))
        t = loc + d * 1e-4
    return None, None, obs


def _ceiling(sc, dg, F, xr, yr, z_from, skip):
    zs, names, obs = [], set(), []
    for i in range(4):
        for j in range(4):
            x = xr[0] + 0.02 + (xr[1] - xr[0] - 0.04) * i / 3; y = yr[0] + 0.02 + (yr[1] - yr[0] - 0.04) * j / 3
            z, n, ob = _ray_up(sc, dg, F @ Vector((x, y, z_from)), skip)
            obs += ob
            if z is not None: zs.append(z); names.add(n)
    if not zs: return None, None, [], []
    return min(zs), max(zs), sorted(names), sorted(set(obs))


def _clear(sc, dg, F, p_local, d_local, dist, skip):
    p = F @ Vector(p_local); d = (F.to_3x3() @ Vector(d_local)).normalized(); t = p.copy()
    for _ in range(8):
        h, loc, n, i, o, m = sc.ray_cast(dg, t, d, distance=dist)
        if not h: return None
        if o.name not in skip and not o.name.startswith(PREFIX): return (loc - p).dot(d)
        t = loc + d * 1e-4
    return None


def _wall_limits(sc, dg, F, xr, yr, zs, skip, reach=0.06):
    """distance from each side (L = -x, R = +x, B = back) of the frame footprint to whatever is beyond it, None if > reach"""
    out = {}; cx, cy = (xr[0] + xr[1]) / 2, (yr[0] + yr[1]) / 2
    for side, p, d, span in (('L', (xr[0] + 0.012, cy, 0), (-1, 0, 0), 'y'), ('R', (xr[1] - 0.012, cy, 0), (1, 0, 0), 'y'),
                             ('B', (cx, yr[1] - 0.012, 0), (0, 1, 0), 'x')):
        best = None
        for z in zs:
            for f in (-0.48, -0.25, 0, 0.25, 0.48):        # full depth / width: a column may cover only the back of an end
                q = list(p); q[2] = z
                if span == 'y': q[1] = cy + f * (yr[1] - yr[0])
                else: q[0] = cx + f * (xr[1] - xr[0])
                r = _clear(sc, dg, F, q, d, reach + 0.012, skip)
                if r is not None:
                    r -= 0.012; best = r if best is None else min(best, r)
        out[side] = best
    return out


def _side_fill(sc, dg, F, xr, yr, zs, skip, reach=0.35):
    """per end (L / R): a wall / column / pier alongside it within reach. out[side] = distance if it runs alongside most of the
    end (>= 60 % of the probes), else None; out[side + '_part'] = (distance, frame-y where the cover starts) when it covers only
    the back of the end (e.g. a shallow alcove return)"""
    out = {}; cy = (yr[0] + yr[1]) / 2; dep = yr[1] - yr[0]; fs = [-0.45, -0.3, -0.15, 0.0, 0.15, 0.3, 0.45]
    for side, x, d in (('L', xr[0] + 0.012, (-1, 0, 0)), ('R', xr[1] - 0.012, (1, 0, 0))):
        ds = []
        for z in zs:
            for f in fs:
                p = F @ Vector((x, cy + f * dep, z)); dd = (F.to_3x3() @ Vector(d)).normalized(); t = p.copy(); hit = None
                for _ in range(8):
                    h, loc, n, i, o, m = sc.ray_cast(dg, t, dd, distance=reach + 0.012)
                    if not h: break
                    if o.name in skip or o.name.startswith(PREFIX): t = loc + dd * 1e-4; continue
                    hit = ((loc - p).dot(dd) - 0.012, o.name, f); break
                ds.append(hit)
        hs = [h for h in ds if h is not None and STRUCT.search(h[1])]
        dmin = min(h[0] for h in hs) if hs else None
        full = bool(hs) and len(hs) >= math.ceil(0.6 * len(ds)) and dmin > 0.004
        out[side] = dmin if full else None
        out[side + '_part'] = (dmin, cy + (min(h[2] for h in hs) - 0.075) * dep) if (hs and not full and dmin > 0.004) else None
    return out


def _fill_free(sc, dg, F, xa, xb, yr, ztop, skip):
    """True if nothing (furniture etc.) intersects the filler volume x [xa, xb] x yr x [0, ztop] (frame coords); BVH overlap test"""
    if xb - xa < 0.003: return True
    cs = [F @ Vector((x, y, z)) for x in (xa, xb) for y in yr for z in (0.002, ztop - 0.002)]
    vs = cs; faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    bt = BVHTree.FromPolygons(vs, faces)
    lo = Vector([min(v[i] for v in cs) for i in range(3)]); hi = Vector([max(v[i] for v in cs) for i in range(3)])
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.name in skip or o.name.startswith(PREFIX) or STRUCT.search(o.name) or not o.visible_get(): continue
        olo, ohi = _wbbox([o])
        if any(olo[i] > hi[i] or ohi[i] < lo[i] for i in range(3)): continue
        b2 = _bvh_world(o, dg)
        if b2 is not None and bt.overlap(b2): return False
        # fully inside the volume (no surface crossing)?
        if all(lo[i] <= olo[i] and ohi[i] <= hi[i] for i in range(3)): return False
    return True


def _vol_hits(F, xr, yr, zr, skip):
    """names of non-structural objects intersecting the frame box xr x yr x zr (door-swing test)"""
    cs = [F @ Vector((x, y, z)) for x in xr for y in yr for z in zr]
    faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    bt = BVHTree.FromPolygons(cs, faces); dg = bpy.context.evaluated_depsgraph_get(); out = []
    lo = Vector([min(v[i] for v in cs) for i in range(3)]); hi = Vector([max(v[i] for v in cs) for i in range(3)])
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.name in skip or o.name.startswith(PREFIX) or STRUCT.search(o.name) or not o.visible_get(): continue
        olo, ohi = _wbbox([o])
        if any(olo[i] > hi[i] or ohi[i] < lo[i] for i in range(3)): continue
        b2 = _bvh_world(o, dg)
        if (b2 is not None and bt.overlap(b2)) or all(lo[i] <= olo[i] and ohi[i] <= hi[i] for i in range(3)):
            r = o
            while r.parent: r = r.parent
            if r.name not in out: out.append(r.name)
    return out


def _inset(lo, hi, walls):
    """footprint kept 1 mm off adjacent walls; returns xl, xh, exposedL, exposedR"""
    xl = lo if walls['L'] is None or walls['L'] >= GAP else lo - walls['L'] + GAP
    xh = hi if walls['R'] is None or walls['R'] >= GAP else hi + walls['R'] - GAP
    return xl, xh, (walls['L'] is None or walls['L'] > 0.05), (walls['R'] is None or walls['R'] > 0.05)


# ---------------------------------------------------------------------------------------------------------- loose parts
def _loose_parts(o):
    me = o.data; bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); seen = set(); parts = []; mw = o.matrix_world
    for v in bm.verts:
        if v.index in seen: continue
        st = [v]; seen.add(v.index); vs = []
        while st:
            x = st.pop(); vs.append(x)
            for e in x.link_edges:
                y = e.other_vert(x)
                if y.index not in seen: seen.add(y.index); st.append(y)
        ps = [mw @ x.co for x in vs]
        lo = Vector([min(p[i] for p in ps) for i in range(3)]); hi = Vector([max(p[i] for p in ps) for i in range(3)])
        mi = {}
        for x in vs:
            for f in x.link_faces: mi[f.material_index] = mi.get(f.material_index, 0) + 1
        m = max(mi, key=mi.get) if mi else 0
        parts.append(dict(lo=lo, hi=hi, mat=me.materials[m] if m < len(me.materials) else None, nv=len(vs), idx=[x.index for x in vs]))
    bm.free(); return parts


def _cut_parts(o, boxes):
    """delete the loose parts of mesh o whose world bbox matches one of boxes ((lo, hi) lists) within 2 mm"""
    kill = set()
    for p in _loose_parts(o):
        for lo, hi in boxes:
            if all(abs(p['lo'][i] - lo[i]) < 0.002 and abs(p['hi'][i] - hi[i]) < 0.002 for i in range(3)): kill.update(p['idx'])
    if not kill: return 0
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.verts[i] for i in kill], context='VERTS'); bm.to_mesh(o.data); bm.free(); o.data.update()
    return len(kill)


def _front_from_walls(sc, dg, lo, hi, skip):
    c = (lo + hi) / 2; c.z = min(1.0, (lo.z + hi.z) / 2)
    ax = 0 if (hi.x - lo.x) < (hi.y - lo.y) else 1
    dists = {}; wa = 1 - ax
    for s in (-1, 1):
        d = Vector((0, 0, 0)); d[ax] = s; rs = []
        for f in (-0.3, 0.0, 0.3):                         # a wall is hit at every offset, a grip line or knob only at one
            p = c.copy(); p[ax] = (hi[ax] if s > 0 else lo[ax]) + s * 0.002; p[wa] += f * (hi[wa] - lo[wa])
            r = _clear(sc, dg, Matrix.Identity(4), p, d, 0.5, skip); rs.append(r if r is not None else 9)
        dists[s] = max(rs)
    back = -1 if dists[-1] < dists[1] else 1
    f = Vector((0, 0, 0)); f[ax] = -back; return f, min(dists.values())


# ---------------------------------------------------------------------------------------------------------- discovery
def discover(log=print):
    sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
    units, skipped = [], []
    for r in bpy.data.objects:                                         # A) storage.py almirahs (root empties, front = local -Y)
        if r.parent or r.name.startswith(PREFIX) or not KW.search(r.name): continue
        kids = [o for o in [r] + list(r.children_recursive) if o.type == 'MESH']
        if not kids: continue
        lo, hi = _wbbox(kids)
        why = _excluded(r) or (LOW.search(r.name) and 'low furniture by design') or ((hi.z - lo.z) < 1.2 and lo.z < 0.3 and 'low furniture by design')
        if why: skipped.append((r.name, why, round(hi.z, 3))); continue
        if not ('v8fh_spec' in r or any(o.name.endswith(' carcass') for o in kids)): skipped.append((r.name, 'no carcass', None)); continue
        units.append(dict(kind='almirah', name=r.name, host=r, parts=kids))
    for o in bpy.data.objects:                                         # B) tall boxes inside merged '<room> – Decor' meshes
        if o.type != 'MESH' or o.parent or not re.search(r'–\s*Decor$', o.name) or _excluded(o): continue
        done = json.loads(o.get('v8fh_cut', '[]'))
        for spec in done: units.append(dict(kind='decor', name=spec['unit'], host=o, spec=spec))
        if done: continue
        parts = _loose_parts(o)
        for k, p in enumerate(parts):
            lo, hi = p['lo'], p['hi']; dx, dy, dz = hi - lo
            if dz < 1.6 or lo.z > 0.05 or not (0.25 <= min(dx, dy) <= 0.8) or max(dx, dy) > 1.6 or p['nv'] > 240: continue
            if p['mat'] is None or SOFT_MAT.search(p['mat'].name): continue
            front, wd = _front_from_walls(sc, dg, lo, hi, set())
            if wd > 0.08: skipped.append((f'{o.name} part{k}', 'tall box not against a wall', round(hi.z, 3))); continue
            c = (lo + hi) / 2; c.z = 0; Fi = _frame(c, front).inverted()
            b = [Fi @ Vector((x, y, z)) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]
            by0 = min(v[1] for v in b)
            cut = [[list(lo), list(hi)]]; split = False
            for q in parts:                                            # the dark grip / split line standing on its front
                if q is p or q['mat'] is None: continue
                a = [Fi @ Vector((x, y, z)) for x in (q['lo'].x, q['hi'].x) for y in (q['lo'].y, q['hi'].y) for z in (q['lo'].z, q['hi'].z)]
                a0 = [min(v[i] for v in a) for i in range(3)]; a1 = [max(v[i] for v in a) for i in range(3)]
                if a1[0] - a0[0] < 0.03 and a1[2] - a0[2] > 1.0 and abs(a1[1] - by0) < 0.02 and lo.z - 0.01 <= q['lo'].z and q['hi'].z <= hi.z + 0.01:
                    cut.append([list(q['lo']), list(q['hi'])]); split = True
            room = re.sub(r'\s*–\s*Decor$', '', o.name)
            kind = 'maid' if (split or 'oak' in p['mat'].name.lower()) else 'sage'
            spec = dict(unit=f"{room} {'almirah' if kind == 'maid' else 'tall cupboard'}", style=kind, lo=list(lo), hi=list(hi),
                        front=list(front), cut=cut, source=f"{o.name}: loose part ({p['mat'].name}, {dx:.2f} x {dy:.2f} x {dz:.2f} m)")
            units.append(dict(kind='decor', name=spec['unit'], host=o, spec=spec, fresh=True))
    return units, skipped


# --------------------------------------------------------------------------------------------------------- leaves
def leaf(B, tag, x0, x1, z0, z1, yf, yb, style, wood):
    """frame-and-panel leaf, front face at yf (-Y side), back at yb. style: 'fielded' | 'chamfer' | 'shaker'"""
    w, h = x1 - x0, z1 - z0
    sw = min(0.062, w * 0.2); tr = min(0.062, h * 0.18); br = min(0.08, h * 0.2)
    if h < 0.6: tr = br = min(0.058, h * 0.16)
    bev, seg = (0.006, 1) if style == 'chamfer' else (0.0025, 2)
    B.box(f'{tag} stile L', (x0, x0 + sw), (yf, yb), (z0, z1), wood, bevel=bev, segments=seg)
    B.box(f'{tag} stile R', (x1 - sw, x1), (yf, yb), (z0, z1), wood, bevel=bev, segments=seg)
    B.box(f'{tag} rail T', (x0 + sw - 0.001, x1 - sw + 0.001), (yf, yb), (z1 - tr, z1), wood, bevel=bev, segments=seg, rot=ROT90)
    B.box(f'{tag} rail B', (x0 + sw - 0.001, x1 - sw + 0.001), (yf, yb), (z0, z0 + br), wood, bevel=bev, segments=seg, rot=ROT90)
    px0, px1, pz0, pz1 = x0 + sw - 0.006, x1 - sw + 0.006, z0 + br - 0.006, z1 - tr + 0.006
    B.box(f'{tag} panel', (px0, px1), (yf + 0.009, yb - 0.003), (pz0, pz1), wood, bevel=0.002)
    if style == 'fielded':                                  # raised & fielded: a chamfered field standing proud of the panel
        B.box(f'{tag} field', (px0 + 0.028, px1 - 0.028), (yf + 0.002, yf + 0.0095), (pz0 + 0.028, pz1 - 0.028), wood, bevel=0.0065, segments=1)
    return dict(x0=x0, x1=x1, z0=z0, z1=z1, sw=sw, br=br, tr=tr)


# --------------------------------------------------------------------------------------------------------- almirahs
def _spec_almirah(r, kids):
    if 'v8fh_spec' in r: return json.loads(r['v8fh_spec'])
    F = r.matrix_world.normalized(); Fi = F.inverted(); base = r.name
    bb = {o.name: _lbbox(o, Fi) for o in kids}
    leaves = []
    for o in kids:
        m = re.search(r' (door|drawer)(\d+)$', o.name)
        if m: lo, hi = bb[o.name]; leaves.append(dict(row=m.group(1), i=int(m.group(2)), x0=lo[0], x1=hi[0], z0=lo[2], z1=hi[2], yf=lo[1], yb=hi[1]))
    spec = dict(carcass=bb.get(f'{base} carcass'), leaves=sorted(leaves, key=lambda l: (l['z0'], l['x0'])), old_top=max(bb[o.name][1][2] for o in kids),
                feet=[bb[o.name] for o in kids if re.search(r' foot(\.\d+)?$', o.name)])
    r['v8fh_spec'] = json.dumps(spec)
    return spec


def build_almirah(u, sc, dg, log, removed, modified):
    r = u['host']; kids = u['parts']; base = r.name
    spec = _spec_almirah(r, kids)
    style = 'fielded'                                   # one detail set for both bedroom almirahs (r8): Bed 2's
    F = r.matrix_world.normalized()
    clo, chi = Vector(spec['carcass'][0]), Vector(spec['carcass'][1]); ct = chi.z
    wood = teak(); br = brass()
    # 1. originals the new design replaces: fronts, old cornice / frieze (mid band), hardware, (Bed 2) square feet
    kill = [o for o in kids if re.search(r' (door|drawer)\d+( panel)?$| (knob|dknob|pull)\d+$| cornice$| frieze$', o.name)
            or re.search(r' foot(\.\d+)?$', o.name)]
    for o in kill:
        removed.append(o.name); me = o.data; bpy.data.objects.remove(o, do_unlink=True)
        if me.users == 0: bpy.data.meshes.remove(me)
    kids = [o for o in [r] + list(r.children_recursive) if o.type == 'MESH' and not o.name.startswith(PREFIX)]
    for o in kids:                                                   # kept carcass, skirt, feet -> the shared old teak
        if o.data.materials and o.data.materials[0] != wood:
            modified.append(f'{o.name}: material {o.data.materials[0].name} -> {wood.name}'); o.data.materials[0] = wood
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    skip = {o.name for o in kids}
    zc, zmax, cn, obs = _ceiling(sc, dg, F, (clo.x, chi.x), (clo.y, chi.y), ct + 0.002, skip)
    if zc is None: return None, 'no ceiling found'
    top = zc - GAP
    walls = _wall_limits(sc, dg, F, (clo.x, chi.x), (clo.y, chi.y), (ct - 0.15, (ct + top) / 2), skip)
    fill = _side_fill(sc, dg, F, (clo.x, chi.x), (clo.y, chi.y), (1.0, ct - 0.1), skip)
    blocked = {}
    for sd in ('L', 'R'):
        if fill[sd]:
            a0, a1 = (clo.x - fill[sd] + GAP, clo.x) if sd == 'L' else (chi.x, chi.x + fill[sd] - GAP)
            if not _fill_free(sc, dg, F, a0, a1, (min(l['yf'] for l in spec['leaves']) - 0.012, chi.y), top, skip): blocked[sd] = fill[sd]; fill[sd] = None
    xl, xh, exL, exR = _inset(clo.x, chi.x, walls)
    if fill['L']: exL = False
    if fill['R']: exR = False
    cap = {sd: (fill[sd + '_part'][0] - GAP if fill.get(sd + '_part') else 9.0) for sd in 'LR'}
    if fill.get('L_part'): exL = True
    if fill.get('R_part'): exR = True
    xL = xl - fill['L'] + GAP if fill['L'] else xl                    # outer extent incl. scribed fillers
    xR = xh + fill['R'] - GAP if fill['R'] else xh
    yb = chi.y if walls['B'] is None else min(chi.y, chi.y + walls['B'] - GAP)
    B = Builder(re.sub(r'\s+', ' ', base), r, F)
    doors = [dict(l) for l in sorted([l for l in spec['leaves'] if l['row'] == 'door'], key=lambda l: l['x0'])]
    drawers = [dict(l) for l in sorted([l for l in spec['leaves'] if l['row'] == 'drawer'], key=lambda l: l['x0'])]
    yf = min(l['yf'] for l in doors)
    pil = None
    if style == 'chamfer' and len(doors) == 4:                            # Bed 3: 2 + 2 leaves either side of a fixed 100 mm centre pilaster
        mid = (doors[1]['x1'] + doors[2]['x0']) / 2; pil = (mid - 0.05, mid + 0.05)
        for ls in (doors, drawers):
            if len(ls) == 4:
                ls[1]['x1'] = pil[0] - 0.0015; ls[2]['x0'] = pil[1] + 0.0015
                ls[0]['x1'] -= 0.012; ls[1]['x0'] -= 0.012; ls[3]['x0'] += 0.012; ls[2]['x1'] += 0.012     # re-balance the pairs
                ls[0]['x1'] = ls[1]['x0'] - 0.003; ls[3]['x0'] = ls[2]['x1'] + 0.003
    crown = ([('frieze', 0.045, 0.000, 0.012), ('bed mould', 0.012, 0.012, 0.024), ('cornice', 0.035, 0.030, 0.042)] if style == 'fielded' else
             [('frieze', 0.030, 0.000, 0.010), ('cavetto 1', 0.012, 0.007, 0.017), ('cavetto 2', 0.012, 0.015, 0.025), ('cavetto 3', 0.012, 0.026, 0.036)])
    FIL = 0.010                                                             # visible scribe-fillet reveal under the ceiling (10 mm)
    crown_h = sum(c[1] for c in crown) + FIL; bead_h = 0.035
    sideL = exL and not fill['L']; sideR = exR and not fill['R']           # exposed ends get panelled (applied 10 mm frames)
    SP = 0.010; SPF = 0.018                                              # applied end frames 10 mm, raised fields 18 mm proud
    info = {}
    # 2. rebuilt fronts, lower two tiers, on the original leaf lines
    for tier, ls in (('lower', drawers), ('door', doors)):
        for k, l in enumerate(ls):
            info[(tier, k)] = leaf(B, f'{tier} leaf{k}', l['x0'], l['x1'], l['z0'], l['z1'], l['yf'], l['yb'], style, wood)
    if drawers:                                                         # mid rail closing the slot between the lower and door tiers
        mz0, mz1 = max(l['z1'] for l in drawers) + 0.0015, min(l['z0'] for l in doors) - 0.0015
        if mz1 - mz0 > 0.004:
            B.box('mid rail', (xl, xh), (yf + 0.002, doors[0]['yb']), (mz0, mz1), wood, bevel=0.0015, rot=ROT90)
    # 3. waist bead at the loft line, loft carcass, loft leaves on the same lines as the doors below
    bpL = min(0.012 + (SPF if sideL else 0), cap['L']); bpR = min(0.012 + (SPF if sideR else 0), cap['R'])
    B.box('waist bead', (xL - (bpL if exL else 0), xR + (bpR if exR else 0)), (yf - 0.012, yb), (ct + 0.0005, ct + bead_h), wood, bevel=0.011, segments=4, rot=ROT90)
    lz0, lz1 = ct + bead_h + 0.003, top - crown_h - 0.003
    B.box('loft carcass', (xl, xh), (clo.y, yb), (ct + bead_h + 0.0005, top - crown_h), wood, bevel=0.004)
    for k, l in enumerate(doors):
        info[('loft', k)] = leaf(B, f'loft leaf{k}', l['x0'], l['x1'], lz0, lz1, l['yf'], l['yb'], style, wood)
    if pil:                                                                 # fluted pilaster: plinth block, shaft, capital (body + loft)
        z0b = drawers[0]['z0'] if drawers else doors[0]['z0']; ylb = doors[0]['yb']
        for tier, za, zb in (('body', z0b, doors[0]['z1']), ('loft', lz0, lz1)):
            blk = 0.10 if tier == 'body' else 0.0
            B.box(f'{tier} pilaster shaft', pil, (yf - 0.003, ylb), (za, zb), wood, bevel=0.003, segments=1)
            for i in range(4):                                              # 4 reeds = 3 flutes between them
                fx = pil[0] + 0.014 + i * 0.024
                B.box(f'{tier} pilaster reed{i}', (fx - 0.005, fx + 0.005), (yf - 0.009, yf - 0.0025), (za + blk + 0.04, zb - 0.05), wood, bevel=0.0025, segments=2)
            if blk: B.box(f'{tier} pilaster plinth block', (pil[0] - 0.006, pil[1] + 0.006), (yf - 0.014, ylb), (za, za + blk), wood, bevel=0.004, segments=1)
            B.box(f'{tier} pilaster capital', (pil[0] - 0.008, pil[1] + 0.008), (yf - 0.016, ylb), (zb - 0.035, zb), wood, bevel=0.005, segments=2, rot=ROT90)
    # scribed fillers to a wall / column alongside an end (no dust slot), flush with the leaf faces
    for side, (a0, a1) in (('L', (xL, xl - 0.0005)), ('R', (xh + 0.0005, xR))):
        if fill[side] and a1 - a0 > 0.003:
            B.box(f'filler {side}', (a0, a1), (yf, yb), (0.0005, top - crown_h), wood, bevel=0.002)
    for side in 'LR':
        pt = fill.get(side + '_part')
        if pt:
            a0, a1 = (xl - pt[0] + GAP, xl - 0.0005 - (SP if (side == 'L' and sideL) else 0)) if side == 'L' else (xh + 0.0005 + (SP if sideR else 0), xh + pt[0] - GAP)
            if a1 - a0 > 0.003:
                B.box(f'scribe strip {side}', (a0, a1), (yf, yb), (0.0005, ct), wood, bevel=0.002)          # r9: full depth, no wedge
                B.box(f'loft scribe strip {side}', (a0, a1), (yf, yb), (ct + bead_h + 0.0005, top - crown_h), wood, bevel=0.002)
    # exposed ends: applied frame-and-panel, split at the waist bead (same panel profile as the front)
    for side, on in (('L', sideL), ('R', sideR)):
        if not on: continue
        sx = -1 if side == 'L' else 1; xf = xl if side == 'L' else xh         # carcass side face
        X = lambda a, b: (xf + sx * a, xf + sx * b) if sx > 0 else (xf + sx * b, xf + sx * a)
        ya, yb2 = yf + 0.004, yb - 0.004
        zmid = ((drawers[0]['z1'] + doors[0]['z0']) / 2) if drawers else 0.9
        for tier, za, zb in (('lower', 0.142, zmid - 0.0005), ('body', zmid + 0.0005, ct - 0.0005), ('loft', ct + bead_h + 0.001, top - crown_h - 0.001)):
            w_ = 0.06; tr_ = 0.06
            B.box(f'end {side} {tier} stile F', X(0.0005, SP), (ya, ya + w_), (za, zb), wood, bevel=0.0025, segments=2)
            B.box(f'end {side} {tier} stile B', X(0.0005, SP), (yb2 - w_, yb2), (za, zb), wood, bevel=0.0025, segments=2)
            B.box(f'end {side} {tier} rail T', X(0.0005, SP), (ya + w_ - 0.001, yb2 - w_ + 0.001), (zb - tr_, zb), wood, bevel=0.0025, segments=2)
            B.box(f'end {side} {tier} rail B', X(0.0005, SP), (ya + w_ - 0.001, yb2 - w_ + 0.001), (za, za + tr_ + 0.015), wood, bevel=0.0025, segments=2)
            B.box(f'end {side} {tier} panel', X(0.0005, 0.004), (ya + w_ - 0.006, yb2 - w_ + 0.006), (za + tr_ + 0.009, zb - tr_ + 0.006), wood, bevel=0.0015)
            if style == 'fielded':
                B.box(f'end {side} {tier} field', X(0.003, 0.0095), (ya + w_ + 0.022, yb2 - w_ - 0.022), (za + tr_ + 0.03, zb - tr_ - 0.016), wood, bevel=0.0065, segments=1)
    # 4. crown at the ceiling (Bed 2: frieze + carved dentils, bed mould, cornice; Bed 3: plain frieze + stepped cavetto), returns on free
    #    ends only, then a darker scribe fillet set 9 mm back from the nose: a 4 mm shadow reveal reads along the ceiling
    z = top - crown_h; ps_last = pf_last = 0
    for nm, hh, pf, ps in crown:
        ps2 = ps + (SPF if nm != 'frieze' else 0.008)
        B.box(f'crown {nm}', (xL - (min(ps2 if sideL else ps, cap['L']) if exL else 0), xR + (min(ps2 if sideR else ps, cap['R']) if exR else 0)), (yf - pf, yb), (z + 0.0003, z + hh),
              wood, bevel=0.012 if nm == 'cornice' else 0.004 if nm.startswith('cavetto') else 0.003, segments=4 if nm == 'cornice' else 2, rot=ROT90)
        if nm == 'frieze' and style == 'fielded':
            n = int((xh - xl - 0.04) / 0.05); x0 = (xl + xh) / 2 - (n - 1) * 0.025
            for i in range(n):
                B.box(f'crown dentil{i}', (x0 + i * 0.05 - 0.009, x0 + i * 0.05 + 0.009), (yf - 0.012, yf - 0.0003), (z + 0.006, z + 0.036), wood, bevel=0.001, segments=1)
        z += hh; ps_last, pf_last = (ps2 if (sideL or sideR) else ps), pf
    fl = max(0.0, ps_last - 0.010)
    B.box('crown scribe fillet', (xL - (min(fl, cap['L']) if exL else 0), xR + (min(fl, cap['R']) if exR else 0)), (yf - (pf_last - 0.010), yb), (z - 0.010, top),
          paint('#2a1a10', 'v8 fillet shadow', rough=(0.6, 0.7)), bevel=0.0015, segments=1, rot=ROT90)
    swing = _vol_hits(F, (xl, xh), (yf - 0.45, yf - 0.03), (0.15, 2.0), skip)
    # 5. hardware: antique brass, one pull per leaf on its meeting stile, same heights in every tier; Bed 3 butterfly hinges on
    #    the hinge-side stile face (inside the leaf, never past the carcass): 2 per tall leaf, 1 per loft leaf
    hp = []; n = len(doors); rehinged = []
    for (tier, k), g in info.items():
        meet_right = (k % 2 == 0) if n % 2 == 0 else (k < n // 2)
        if k in (0, n - 1):                                             # end leaf hinged at the carcass end: does its 90 deg swing hit a
            w_ = g['x1'] - g['x0']                                      # wall fixture (sconce, switch...)? then hinge it on its inner side
            ex0, ex1 = ((g['x0'] - 0.0, g['x0'] + 0.12) if (k == 0 and meet_right) else (g['x1'] - 0.12, xR + 0.03) if (k == n - 1 and not meet_right) else (None, None))
            if k == 0 and meet_right: ex0, ex1 = xL - 0.03, g['x0'] + 0.12
            if ex0 is not None:
                hits = _vol_hits(F, (ex0, ex1), (yf - w_ - 0.10, yf - 0.01), (g['z0'] + 0.02, g['z1'] - 0.02), skip)   # +60 mm: hand / shade clearance
                if hits: meet_right = not meet_right; rehinged.append((tier, k, hits))
        x = g['x1'] - g['sw'] / 2 if meet_right else g['x0'] + g['sw'] / 2
        zz = {'lower': g['z1'] - g['tr'] - 0.10, 'door': 1.10, 'loft': g['z0'] + g['br'] / 2}[tier]
        if style == 'fielded':
            B.disc(f'{tier} pull{k} rosette', x, yf, zz, 0.016, 0.005, br)
            B.ring(f'{tier} pull{k} ring', x, yf - 0.005, zz, 0.021 if tier != 'loft' else 0.016, 0.0028, br)
            if tier == 'door' and not meet_right:
                B.box(f'door escutcheon{k}', (x - 0.011, x + 0.011), (yf - 0.0025, yf - 0.0003), (0.975, 1.025), br, bevel=0.0015)
                B.box(f'door keyhole{k}', (x - 0.0025, x + 0.0025), (yf - 0.0030, yf - 0.0024), (0.990, 1.008), shadow(), bevel=0.0)
        else:
            B.box(f'{tier} pull{k} plate', (x - 0.014, x + 0.014), (yf - 0.0025, yf - 0.0003), (zz - 0.016, zz + 0.012), br, bevel=0.0015)
            B.ring(f'{tier} pull{k} ring', x, yf - 0.0025, zz, 0.018 if tier != 'loft' else 0.014, 0.0028, br)
            hx = g['x0'] + g['sw'] / 2 if meet_right else g['x1'] - g['sw'] / 2      # on the hinge-side stile
            for hz in ((g['z0'] + 0.12, g['z1'] - 0.12) if tier != 'loft' else ((g['z0'] + g['z1']) / 2,)):
                B.butterfly(f'{tier} leaf{k} hinge{hz:.2f}', hx, yf, hz, br, s=min(0.85, (g['sw'] - 0.004) / 0.068))
        hp.append((tier, k, round(zz, 3)))
    # 6. a 90 mm recessed teak plinth tight to the floor under the skirt (no floor gap: reads built-in); Bed 2 adds bracket feet
    #    at the corners in front of it
    fz0 = 0.0005; fzt = (min(f[1][2] for f in spec['feet']) if spec['feet'] else 0.14) - 0.0505
    inset = 0.027 if style == 'fielded' else 0.0
    B.box('plinth', (clo.x + inset + 0.001, chi.x - inset - 0.001), (clo.y + 0.03, yb - 0.002), (fz0, fzt), wood, bevel=0.002, rot=ROT90)
    if style == 'fielded':
        fz = min(f[0][2] for f in spec['feet']) if spec['feet'] else 0.0
        fh = (max(f[1][2] for f in spec['feet']) if spec['feet'] else 0.14) - 0.0505                 # just under the skirt
        for sx, x0 in ((-1, clo.x), (1, chi.x)):
            xa, xb = (x0, x0 + 0.13) if sx < 0 else (x0 - 0.13, x0)
            B.box(f'bracket foot front{sx:+d}', (xa, xb), (clo.y - 0.004, clo.y + 0.022), (fz + 0.0005, fh), wood, bevel=0.006, segments=2, rot=ROT90)
            xs = (x0, x0 + 0.026) if sx < 0 else (x0 - 0.026, x0)
            B.box(f'bracket foot side{sx:+d}', xs, (clo.y + 0.022, clo.y + 0.13), (fz + 0.0005, fh), wood, bevel=0.006, segments=2)
            B.box(f'bracket foot back{sx:+d}', xs, (yb - 0.08, yb - 0.002), (fz + 0.0005, fh), wood, bevel=0.004)
    return dict(unit=base, kind=('two-stage antique almirah: raised-and-fielded, dentil frieze, bracket feet, drop rings, escutcheons' if style == 'fielded'
                                 else 'two-stage antique almirah: 2+2 leaves either side of a centre pilaster, flat panels, 6 mm chamfered frames, cavetto crown, butterfly hinges, ring pulls'),
                rooms=_rooms_of(r), old_top=round(spec['old_top'], 4), ceiling=round(zc, 4), ceiling_by=cn, beam=(zmax - zc) > 0.005,
                new_top=round(top, 4), leaves=len(info), hardware_heights=hp, walls=walls, fillers=fill, filler_blocked_by_furniture=blocked, door_swing_blocked_by=swing, rehinged_for_wall_fixture=rehinged, obstructions=obs,
                created=[o.name for o in B.objs]), None


# --------------------------------------------------------------------------------------------------------- decor units
def build_decor(u, sc, dg, log, removed, modified):
    o = u['host']; spec = u['spec']
    if u.get('fresh'):
        _cut_parts(o, spec['cut'])
        o['v8fh_cut'] = json.dumps(json.loads(o.get('v8fh_cut', '[]')) + [spec])
        bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    modified.append(f"{o.name}: loose part(s) removed - {spec['source']}" + (' + dark grip line' if len(spec['cut']) > 1 else ''))
    lo, hi, front = Vector(spec['lo']), Vector(spec['hi']), Vector(spec['front'])
    c = (lo + hi) / 2; c.z = 0; F = _frame(c, front); Fi = F.inverted()
    ps = [Fi @ Vector((x, y, z)) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]
    flo = Vector([min(q[i] for q in ps) for i in range(3)]); fhi = Vector([max(q[i] for q in ps) for i in range(3)])
    old_top = fhi.z
    zc, zmax, cn, obs = _ceiling(sc, dg, F, (flo.x, fhi.x), (flo.y, fhi.y), 0.5, {o.name})
    if zc is None: return None, 'no ceiling found'
    top = zc - GAP
    # function fix: if a loose part of the room's Decor mesh (e.g. the washer) stands in the leaves' swing, narrow the unit from that
    # end so every leaf swings clear (min 0.6 m wide); the unit still goes to the ceiling
    narrowed = None
    if spec['style'] != 'maid':
        sw = min(0.45, (fhi.x - flo.x) / 2) + 0.03
        for q in _loose_parts(o):
            a_ = [Fi @ Vector((x, y, z)) for x in (q['lo'].x, q['hi'].x) for y in (q['lo'].y, q['hi'].y) for z in (q['lo'].z, q['hi'].z)]
            q0 = Vector([min(v[i] for v in a_) for i in range(3)]); q1 = Vector([max(v[i] for v in a_) for i in range(3)])
            if q1.z < 0.15 or q0.y > flo.y or q1.y < flo.y - sw or q1.x < flo.x or q0.x > fhi.x: continue
            if (q0.x + q1.x) / 2 < (flo.x + fhi.x) / 2 and q1.x + 0.03 < fhi.x - 0.6: flo.x = q1.x + 0.03; narrowed = ('L', round(q1.x + 0.03, 3))
            elif q0.x - 0.03 > flo.x + 0.6: fhi.x = q0.x - 0.03; narrowed = ('R', round(q0.x - 0.03, 3))
    # a room door hinged within 0.3 m of an end (utility <-> wet kitchen): a 70 mm scribed filler at that end so the end leaf's
    # 90 deg arc stops well short of the door's hinge, jamb and leaf
    door_filler = None
    if spec['style'] != 'maid':
        for dl in bpy.data.objects:
            if dl.type != 'MESH' or not re.search(r'Door .* lining$', dl.name): continue
            dlo, dhi = _wbbox([dl]); cs = [Fi @ Vector((x, y, 0)) for x in (dlo.x, dhi.x) for y in (dlo.y, dhi.y)]
            fx0, fx1 = min(c.x for c in cs), max(c.x for c in cs); fy0, fy1 = min(c.y for c in cs), max(c.y for c in cs)
            if fy1 > flo.y - 1.2 and fy0 < fhi.y + 0.3:
                if fx1 > fhi.x - 0.05 and fx0 < fhi.x + 0.3 and fhi.x - flo.x > 0.62: fhi.x -= 0.07; door_filler = ('R', 0.07, dl.name); break
                if fx0 < flo.x + 0.05 and fx1 > flo.x - 0.3 and fhi.x - flo.x > 0.62: flo.x += 0.07; door_filler = ('L', 0.07, dl.name); break
    walls = _wall_limits(sc, dg, F, (flo.x, fhi.x), (flo.y, fhi.y), (1.2, 2.5), {o.name})
    fill = _side_fill(sc, dg, F, (flo.x, fhi.x), (flo.y, fhi.y), (1.0, 1.8), {o.name})
    if door_filler and not fill[door_filler[0]]: fill[door_filler[0]] = 0.07 + GAP
    blocked = {}
    for sd in ('L', 'R'):
        if fill[sd]:
            a0, a1 = (flo.x - fill[sd] + GAP, flo.x) if sd == 'L' else (fhi.x, fhi.x + fill[sd] - GAP)
            if not _fill_free(sc, dg, F, a0, a1, (flo.y, fhi.y), top, {o.name}): blocked[sd] = fill[sd]; fill[sd] = None
    xl, xh, exL, exR = _inset(flo.x, fhi.x, walls)
    if fill['L']: exL = False
    if fill['R']: exR = False
    cap = {sd: (fill[sd + '_part'][0] - GAP if fill.get(sd + '_part') else 9.0) for sd in 'LR'}
    if fill.get('L_part'): exL = True
    if fill.get('R_part'): exR = True
    xL = xl - fill['L'] + GAP if fill['L'] else xl
    xR = xh + fill['R'] - GAP if fill['R'] else xh
    yb = fhi.y if walls['B'] is None else min(fhi.y, fhi.y + walls['B'] - GAP)
    root = bpy.data.objects.new(f"{PREFIX}{spec['unit']}", None); root.empty_display_size = 0.2
    for cl in _coll_of(o): cl.objects.link(root)
    root.matrix_world = F
    B = Builder(spec['unit'], root, F, coll_host=o)
    maid = spec['style'] == 'maid'
    mat = paint('#0f6f74', 'v8 peacock teal paint', rough=(0.4, 0.5)) if maid else (bpy.data.materials.get('Sage paint') or paint('#9caf94', 'Sage paint'))
    br = brass()
    yf = flo.y; t = 0.022; cy0 = yf + t                                   # leaves in the old front plane, carcass behind them
    plinth = 0.10
    crown = [('frieze', 0.020, 0.000, 0.008), ('cavetto 1', 0.012, 0.007, 0.015), ('cavetto 2', 0.012, 0.015, 0.023),
             ('cavetto 3', 0.012, 0.026, 0.034)]
    FIL = 0.005
    crown_h = sum(c_[1] for c_ in crown) + FIL; bead_h = 0.035 if maid else 0.034
    if spec['style'] == 'maid': B.box('plinth', (xl + 0.03, xh - 0.03), (yf + 0.03, yb - 0.002), (0.0005, plinth), mat, bevel=0.002, rot=ROT90)
    else: B.box('plinth', (xL + 0.0005, xR - 0.0005), (yf + 0.065, yb - 0.002), (0.0005, plinth), mat, bevel=0.002, rot=ROT90)   # r9: one run, 65 mm recess
    B.box('carcass', (xl, xh), (cy0, yb), (plinth, top - crown_h), mat, bevel=0.003)
    mid = (xl + xh) / 2; rv = 0.0015                                       # 3 mm reveal on the split
    split_z = old_top
    tiers = [('body', plinth + 0.003, split_z - 0.002), ('loft', split_z + bead_h + 0.003, top - crown_h - 0.003)]
    if maid:
        B.box('waist bead', (xL - (min(0.012, cap['L']) if exL else 0), xR + (min(0.012, cap['R']) if exR else 0)), (yf - 0.012, yb), (split_z, split_z + bead_h), mat, bevel=0.011, segments=4, rot=ROT90)
    else:                                                                   # flat 28 mm bead over a 6 mm quirk (set back), not a roll
        B.box('waist quirk', (xL - (min(0.004, cap['L']) if exL else 0), xR + (min(0.004, cap['R']) if exR else 0)), (yf - 0.004, yb), (split_z, split_z + 0.006), darker(mat, 0.8), bevel=0.001, rot=ROT90)
        B.box('waist bead', (xL - (min(0.011, cap['L']) if exL else 0), xR + (min(0.011, cap['R']) if exR else 0)), (yf - 0.011, yb), (split_z + 0.006, split_z + bead_h), mat, bevel=0.002, segments=2, rot=ROT90)
    for side, (a0, a1) in (('L', (xL, xl - 0.0005)), ('R', (xh + 0.0005, xR))):
        if fill[side] and a1 - a0 > 0.12:                              # wide gap: a fixed shaker bay (frames, field, recessed plinth)
            B.box(f'fixed bay {side} carcass', (a0, a1), (cy0, yb), (plinth, top - crown_h), mat, bevel=0.003)
            for tier, z0, z1 in tiers:                                   # r9: matching (dummy) knobs on the stile beside the main leaves
                g = leaf(B, f'fixed bay {side} {tier}', a0 + 0.0015, a1 - 0.0015, z0, z1, yf, cy0, 'shaker', mat)
                kx = (a0 + 0.0015 + g['sw'] / 2) if side == 'R' else (a1 - 0.0015 - g['sw'] / 2)
                B.knob(f'fixed bay {side} {tier} knob', kx, yf, 1.05 if tier == 'body' else z0 + g['br'] / 2, br)
        elif fill[side] and a1 - a0 > 0.003:
            B.box(f'filler {side}', (a0, a1), (yf, yb), (plinth if not maid else 0.0005, top - crown_h), mat, bevel=0.002)
    for side in 'LR':
        pt = fill.get(side + '_part')
        if pt:
            a0, a1 = (xl - pt[0] + GAP, xl - 0.0005) if side == 'L' else (xh + 0.0005, xh + pt[0] - GAP)
            B.box(f'scribe strip {side}', (a0, a1), (max(yf, pt[1]), yb), (0.0005, split_z), mat, bevel=0.002)
            B.box(f'loft scribe strip {side}', (a0, a1), (max(yf, pt[1]), yb), (split_z + bead_h + 0.0005, top - crown_h), mat, bevel=0.002)
    hp = []
    # a room door close to one end (e.g. the utility / wet-kitchen door): that end leaf hinges on its inner side, so the pair opens
    # away from the door and both can be used (knob moves to the outer stile)
    flip = set(); near_doors = []
    for dl in bpy.data.objects:
        if dl.type != 'MESH' or not re.search(r'Door .* lining$', dl.name): continue
        dlo, dhi = _wbbox([dl]); cs = [Fi @ Vector((x, y, 0)) for x in (dlo.x, dhi.x) for y in (dlo.y, dhi.y)]
        fx0, fx1 = min(c.x for c in cs), max(c.x for c in cs); fy0, fy1 = min(c.y for c in cs), max(c.y for c in cs)
        if fy1 > yf - 1.2 and fy0 < yb + 0.3:
            if fx1 > xh - 0.05 and fx0 < xh + 0.6: flip.add(1); near_doors.append(dl.name)
            if fx0 < xl + 0.05 and fx1 > xl - 0.6: flip.add(0); near_doors.append(dl.name)
    wall_filler = []
    for k in sorted(flip):                                              # r9: knob on the outer stile beside a wall -> 45 mm scribed
        sd = 'R' if k == 1 else 'L'                                     # filler so the knob has >= 25 mm finger clearance
        if fill.get(sd) and fill[sd] < 0.03:
            if sd == 'R': B.box('wall filler R', (xh - 0.045 + 0.0005, xh), (yf, cy0), (plinth, top - crown_h), mat, bevel=0.002); xh -= 0.045
            else: B.box('wall filler L', (xl, xl + 0.045 - 0.0005), (yf, cy0), (plinth, top - crown_h), mat, bevel=0.002); xl += 0.045
            wall_filler.append(sd)
    mid = (xl + xh) / 2
    for tier, z0, z1 in tiers:
        for k, (x0, x1) in enumerate(((xl + 0.0015, mid - rv), (mid + rv, xh - 0.0015))):
            g = leaf(B, f'{tier} leaf{k}', x0, x1, z0, z1, yf, cy0, 'shaker', mat)
            x = (x1 - g['sw'] / 2) if k == 0 else (x0 + g['sw'] / 2)
            if k in flip: x = (x0 + g['sw'] / 2) if k == 0 else (x1 - g['sw'] / 2)
            zz = 1.05 if tier == 'body' else z0 + g['br'] / 2
            B.knob(f'{tier} knob{k}', x, yf, zz, br); hp.append((tier, k, round(zz, 3)))
    z = top - crown_h
    for nm, hh, pf, ps_ in crown:
        B.box(f'crown {nm}', (xL - (min(ps_, cap['L']) if exL else 0), xR + (min(ps_, cap['R']) if exR else 0)), (yf - pf, yb), (z + 0.0003, z + hh), mat,
              bevel=0.004 if nm.startswith('cavetto') else 0.003, segments=2, rot=ROT90)
        z += hh; pl, sl = pf, ps_
    fl = max(0.0, sl - 0.010)
    B.box('crown scribe fillet', (xL - (min(fl, cap['L']) if exL else 0), xR + (min(fl, cap['R']) if exR else 0)), (yf - (pl - 0.010), yb), (z - 0.010, top),
          darker(mat), bevel=0.0015, segments=1, rot=ROT90)
    swing = _vol_hits(F, (xl, xh), (yf - min(0.45, (xh - xl) / 2), yf - 0.03), (plinth + 0.02, 2.0), set())   # the Decor mesh's other parts are real furniture
    return dict(unit=spec['unit'], kind='peacock-teal painted shaker almirah (re-made, same footprint)' if maid else "'Sage paint' shaker tall cupboard (re-made, same footprint)",
                source=spec['source'], rooms=_rooms_of(o), old_top=round(old_top, 4), ceiling=round(zc, 4), ceiling_by=cn,
                beam=(zmax - zc) > 0.005, new_top=round(top, 4), leaves=4, hardware_heights=hp, walls=walls, fillers=fill, filler_blocked_by_furniture=blocked, door_swing_blocked_by=swing, rehinged_for_room_door=sorted(set(near_doors)) if flip else [], narrowed_for_swing=narrowed, door_end_filler=door_filler, knob_side_wall_filler=wall_filler, width=round(fhi.x - flo.x, 3), obstructions=obs,
                created=[root.name] + [x.name for x in B.objs]), None


# ------------------------------------------------------------------------------------------------ utility door clearance
def utility_door_clearance(log=print, need=0.90):
    """Function fix (client: utility side only has to work): the drying rack inside 'Utility / Drying – Decor' stood across the
    maid's-room -> utility door (0.12 m clear). Keep >= need m clear in front of every door opening into the utility room by
    shortening the rack to end beside the opening: rails cut back, the post moved onto the new rail end, hanging garments
    re-hung along the shortened rails. Edits only loose parts of that Decor mesh; logged. Idempotent (nothing to do once clear)."""
    deco = bpy.data.objects.get('Utility / Drying – Decor'); flo = bpy.data.objects.get('Floor Utility / Drying')
    if not deco or not flo: return []
    rlo, rhi = _wbbox([flo]); out = []
    doors = [o for o in bpy.data.objects if o.type == 'MESH' and re.search(r'Door .*Utility / Drying.* lining$', o.name)]
    for dl in doors:
        dlo, dhi = _wbbox([dl])
        if abs(dlo.y - rhi.y) < 0.15: zone = (dlo.x, dhi.x, rhi.y - need, rhi.y)        # door in the north wall
        elif abs(dhi.y - rlo.y) < 0.15: zone = (dlo.x, dhi.x, rlo.y, rlo.y + need)    # south wall
        else: continue
        parts = _loose_parts(deco); mw = deco.matrix_world; mi = mw.inverted()
        hit = [p for p in parts if p['hi'].x > zone[0] and p['lo'].x < zone[1] and p['hi'].y > zone[2] and p['lo'].y < zone[3] and p['hi'].z > 0.02]
        if not hit: out.append(f'{dl.name}: already {need:.2f} m clear'); continue
        west = zone[0] - 0.025                                              # new east end of the rack, 25 mm beside the opening
        rails = [p for p in hit if (p['hi'].x - p['lo'].x) > 0.6 and (p['hi'].z - p['lo'].z) < 0.05]
        posts = [p for p in hit if (p['hi'].z - p['lo'].z) > 1.0 and (p['hi'].x - p['lo'].x) < 0.05]
        hang = [p for p in parts if p['mat'] is not None and 'fabric' in p['mat'].name.lower() and p['lo'].z > 0.5 and
                p['hi'].y > zone[2] - 0.5 and p['lo'].y < zone[3]]
        bm = bmesh.new(); bm.from_mesh(deco.data); bm.verts.ensure_lookup_table()
        def xform(p, f):
            for i in p['idx']:
                v = bm.verts[i]; w = mw @ v.co; v.co = mi @ f(w)
        x0r = min(p['lo'].x for p in rails) if rails else west - 0.6
        for p in rails:                                                     # cut back: scale x about the west end
            k = (west - p['lo'].x) / (p['hi'].x - p['lo'].x); a = p['lo'].x
            xform(p, lambda w, k=k, a=a: Vector((a + (w.x - a) * k, w.y, w.z)))
        for p in posts:
            dx = west - p['hi'].x; xform(p, lambda w, dx=dx: Vector((w.x + dx, w.y, w.z)))
        # re-hang the garments along the shortened rails, side by side from the west post, one per rail where possible
        ys = sorted({round((p['lo'].y + p['hi'].y) / 2, 3) for p in rails}) or [None]
        x = x0r + 0.04; slots = []
        for j, p in enumerate(sorted(hang, key=lambda p: p['lo'].x)):
            w_ = p['hi'].x - p['lo'].x
            if x + w_ > west - 0.02: x = x0r + 0.04 + 0.06 * j               # overlap gently on another rail if the run is full
            ry = ys[j % len(ys)]
            dx = x - p['lo'].x; dy = (ry - (p['lo'].y + p['hi'].y) / 2) if ry is not None else 0
            xform(p, lambda w, dx=dx, dy=dy: Vector((w.x + dx, w.y + dy, w.z))); slots.append(round(x, 3)); x += w_ + 0.03
        bm.to_mesh(deco.data); bm.free(); deco.data.update()
        out.append(f'{dl.name}: drying rack shortened to end at x {west:.3f} ({len(rails)} rails cut, {len(posts)} post moved, '
                   f'{len(hang)} garments re-hung) -> zone x {zone[0]:.3f}..{zone[1]:.3f}, y {zone[2]:.3f}..{zone[3]:.3f} clear')
        log('v8_fullheight: ' + out[-1])
    return out


def park_utility_door(log=print, angle=0.0):
    """r8: the utility <-> wet-kitchen door leaf (+ its lever) is parked CLOSED (was 72 deg open on its floor stop), so the plan,
    previews and film show it clear of the tall cupboard's leaves. Rotates leaf + handle about the leaf's own hinge origin.
    Idempotent; returns a log line or None."""
    root = bpy.data.objects.get('Door Utility / Drying – Wet Kitchen') or bpy.data.objects.get('v8_wallfix Door Utility / Drying – Wet Kitchen')
    if not root: return None
    lf = next((o for o in root.children if o.name.endswith(' leaf')), None)
    if lf is None: return None
    cur = math.degrees(lf.rotation_euler.z)
    if abs(cur - angle) < 0.05: return None
    piv = lf.matrix_world.translation.copy()
    R = Matrix.Translation(piv) @ Matrix.Rotation(math.radians(angle - cur), 4, 'Z') @ Matrix.Translation(-piv)
    for o in [lf] + [c for c in root.children if c.name.endswith(' handle') or c.name.endswith(' lever')]:
        o.matrix_world = R @ o.matrix_world
    bpy.context.view_layer.update()
    msg = f'{lf.name}: parked {cur:.0f} deg -> {angle:.0f} deg (closed) about its hinge {tuple(round(v, 3) for v in piv[:2])}'
    log('v8_fullheight: ' + msg); return msg


# --------------------------------------------------------------------------------------------------------------- apply
def clear(log=print):
    n = 0
    for o in [o for o in bpy.data.objects if o.name.startswith(PREFIX)]:
        me = o.data if o.type == 'MESH' else None
        bpy.data.objects.remove(o, do_unlink=True); n += 1
        if me is not None and me.users == 0: bpy.data.meshes.remove(me)
    return n


def apply(log=print):
    removed_prev = clear(log)
    bpy.context.view_layer.update()
    sc = bpy.context.scene
    units, skipped = discover(log)
    done, notdone, removed, modified = [], [], [], []
    try:
        msg = park_utility_door(log)
        if msg: modified.append(msg)
    except Exception as e:                                             # never fail the whole apply
        import traceback; traceback.print_exc(); modified.append(f'utility door parking skipped: {e!r}')
    for u in units:
        dg = bpy.context.evaluated_depsgraph_get()
        fn = build_almirah if u['kind'] == 'almirah' else build_decor
        try: rep, why = fn(u, sc, dg, log, removed, modified)
        except Exception as e:
            import traceback; traceback.print_exc(); rep, why = None, f'error: {e}'
        if rep: done.append(rep); log(f"v8_fullheight: {rep['unit']}: top {rep['old_top']:.3f} -> {rep['new_top']:.3f} (ceiling {rep['ceiling']:.3f}) +{len(rep['created'])} objs")
        else: notdone.append((u['name'], why)); log(f"v8_fullheight: {u['name']}: skipped ({why})")
        bpy.context.view_layer.update()
    for s in skipped: log(f'v8_fullheight: not extended: {s[0]} ({s[1]})')
    try:
        for msg in utility_door_clearance(log): modified.append(f'Utility / Drying – Decor: {msg}')
    except Exception as e:                                             # never fail the whole apply (runs in one chain with every package)
        import traceback; traceback.print_exc(); modified.append(f'utility door clearance skipped: {e!r}')
    return dict(extended=done, removed=removed, modified=modified,
                not_extended=[dict(unit=a, reason=b) for a, b in notdone] + [dict(unit=a, reason=b, top=c) for a, b, c in skipped],
                removed_previous_v8_objects=removed_prev)


# --------------------------------------------------------------------------------------------------------------- check
def _bvh_world(o, dg):
    oe = o.evaluated_get(dg); me = oe.to_mesh(); mw = o.matrix_world
    vs = [mw @ v.co for v in me.vertices]; ps = [tuple(p.vertices) for p in me.polygons]; oe.to_mesh_clear()
    return BVHTree.FromPolygons(vs, ps) if ps else None


def _unit_root(o):
    while o.parent and o.parent.name.startswith(PREFIX): o = o.parent
    return o.parent.name if o.parent else o.name


def check(rep=None, log=print):
    """each unit's top within 5 mm of the ceiling / soffit above it; no new part intersects anything outside its unit, nor the
    unit's own kept carcass / skirt / feet"""
    bpy.context.view_layer.update(); sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
    new = [o for o in bpy.data.objects if o.name.startswith(PREFIX) and o.type == 'MESH']
    groups = {}
    for o in new: groups.setdefault(_unit_root(o), []).append(o)
    out = dict(units=[], clashes=[])
    others = [o for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith(PREFIX) and o.visible_get()]
    obb = {o.name: _wbbox([o]) for o in others}; cache = {}
    bv = {o.name: _bvh_world(o, dg) for o in new}
    for host, objs in groups.items():
        lo, hi = _wbbox(objs); gaps = []
        for o in objs:
            olo, ohi = _wbbox([o])
            if ohi.z < hi.z - 0.002: continue
            for fx in (0.2, 0.5, 0.8):
                for fy in (0.2, 0.5, 0.8):
                    z, n, _ = _ray_up(sc, dg, Vector((olo.x + (ohi.x - olo.x) * fx, olo.y + (ohi.y - olo.y) * fy, ohi.z - 0.0005)), set())
                    if z is not None: gaps.append(z - ohi.z)
        for o in objs:
            bo = bv[o.name]; olo, ohi = _wbbox([o])
            if bo is None: continue
            for t in others:
                tlo, thi = obb[t.name]
                if any(olo[i] > thi[i] + 1e-4 or ohi[i] < tlo[i] - 1e-4 for i in range(3)): continue
                if t.name not in cache: cache[t.name] = _bvh_world(t, dg)
                if cache[t.name] is not None and bo.overlap(cache[t.name]): out['clashes'].append((o.name, t.name))
        out['units'].append(dict(host=host, top=round(hi.z, 4), max_gap=round(max(gaps), 4) if gaps else None,
                                 min_gap=round(min(gaps), 4) if gaps else None, ok=bool(gaps) and max(gaps) <= 0.005 and min(gaps) >= 0))
    keys = list(groups)
    for i, a in enumerate(keys):
        for b in keys[i + 1:]:
            for x in groups[a]:
                for y in groups[b]:
                    if bv[x.name] and bv[y.name] and bv[x.name].overlap(bv[y.name]): out['clashes'].append((x.name, y.name))
    out['all_ok'] = all(u['ok'] for u in out['units']) and not out['clashes']
    for u in out['units']: log(f"check: {u['host']}: top {u['top']:.4f}, gap to ceiling {u['min_gap']}..{u['max_gap']} {'OK' if u['ok'] else 'FAIL'}")
    log(f"check: clashes: {len(out['clashes'])} {out['clashes'][:12]}")
    return out


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    src, dst = args[0], args[1]
    bpy.ops.wm.open_mainfile(filepath=src)
    rep = apply()
    chk = check(rep)
    bpy.ops.wm.save_as_mainfile(filepath=dst, compress=True)
    created = [dict(name=n, unit=u['unit']) for u in rep['extended'] for n in u['created']]
    js = dict(module='v8_fullheight', round=2,
              rule='All fittings such as cupboards, wall fittings and kitchen cupboards should be extended to the ceiling',
              source=os.path.basename(src), removed=rep['removed'], moved=[], modified=rep['modified'], created=created,
              units=rep['extended'], not_extended=rep['not_extended'],
              notes=['Bedroom 2: the bed foot and Nightstand #97 stand in front of the lower leaves of Wardrobe #98 (audit #19) - for the rooms package; furniture not moved here.',
                     'Master walk-in units are handled by package A2 (not by this module).',
                     'Utility tall unit: no duct / shaft / column at that position in plan.json walls/rooms or the build scripts; 0.36 m deep = cupboard depth -> treated as storage.'],
              check=dict(all_ok=chk['all_ok'], units=chk['units'], clashes=chk['clashes']))
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'v8_fullheight.json'), 'w') as f:
        json.dump(js, f, indent=1, default=str)
    print('saved', dst, 'check ok:', chk['all_ok'], 'units:', len(rep['extended']), 'clashes:', len(chk['clashes']))
