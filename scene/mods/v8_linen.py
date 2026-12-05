"""v8_linen -- Passage & Linen: built-in linen cupboard + library, passage lighting (audit #30, review round 2).

Replaces the pale pine 'Passage & Linen – Wardrobe #87' with a built-in, wall-to-wall, floor-to-ceiling unit in one
'old teak' finish (golden to mid brown, fine straight grain, board-to-board variation, satin oil, darker in recesses)
against the west wall of the passage (x -5.34..-3.47, y -1.91..-0.38):
  * 0 .. ~0.97 m : linen cupboard, three inset shaker doors, antique brass knobs and hinges, recessed teak plinth.
                   The middle door stands 50 deg ajar; the bays are lined in cream limewash and lit by concealed 2700 K strips
                   behind 20 mm teak lips (plus two pucks); they hold waffle cotton (oat / indigo / saffron), terry towels, a
                   saffron-banded stack of Bagru napkins and a coiled seagrass basket with rope handles. Door centre panels
                   carry a crown-cut figure (nested arches, random offset per door); stiles and rails are straight grain.
                   100 mm old-teak skirting returns run on the S and N walls from the plinth to the door linings.
  * 0.97 m .. ceiling : open library, 3 bays x 5 rows. Books 18-32 cm tall with rounded cloth/leather spines, varied depth and
                   set-back, a few faded, varied or no bands; 1-2 flat stacks per bay, gaps. Curated objects: one pair of heavy
                   antique-brass bookends per bay, one brass bowl, one framed miniature leaning on books, one terracotta vase,
                   one trailing plant, one lidded brass box. LED strips recessed in a channel behind a 15 mm lip with an opal
                   diffuser, even intensity, 2700 K.
  * a teak cornice meeting the ceiling, a slim antique-brass library rail and a teak hook ladder with brass hooks and feet,
    parked at the north end of the rail (lean limited so the walkway stays >= 0.9 m).
  * passage fittings: the white dome ceiling light becomes a small antique-brass semi-flush with ribbed glass; the bulbous
    white-shade sconce becomes a slim antique-brass library arm (moved clear of the 0.15 m reserved for the arch).
  * the passage door architraves (linings) are retoned to the same old teak (object-level material slot; the leaves are untouched).

Usage:  apply() on the open blend (idempotent: removes previous 'v8_linen ' objects first)
        python3 v8_linen.py in.blend out.blend      (also writes v8_linen.json next to this file)
"""
import bpy, bmesh, math, random, json, os, sys
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

PKG = 'linen'
PFX = 'v8_linen '
PX0, PY0, PX1, PY1 = -5.339, -1.913, -3.469, -0.383      # passage rect (plan)
CEIL = 2.900
GAP = 0.002                                              # clearance to side / back walls
OLD = ['Passage & Linen – Wardrobe #87']
OLD_CEIL = 'Passage & Linen – Light fixture'
OLD_SCONCE = 'Passage & Linen – Wall sconce #89'
CEIL_LIGHT = 'Passage & Linen – Light'
SCONCE_LIGHT = 'Lamp 17'
LININGS = ['Door Bed 1 – Passage & Linen lining', 'Door Passage & Linen – Bed 2 lining']
OPENING_KEEP = 0.15                                      # keep the first 0.15 m from the opening (x = PX1) free
WALKWAY = 0.90
STRIP_W = 1.0                                            # W per concealed cupboard strip (2700 K)
LED_SCALE = 0.70                                         # library LED power (-30% vs r11)
BAY_FILL_W = 0.11                                         # W per lower library row (petrol back fill)
LED_LIP = 0.028                                          # library shelf lip depth
STRIP_TOP = 0.30                                         # upper-compartment strip scale (saffron top V0.75-0.82)
STRIP_LOW = 0.25                                         # lower-compartment strip scale (terry towels sit right under it)
FACE_FILL_W = 3.5                                        # W, light-linked fill on the folded linens only (passage bounce through the open door)

# ================================================================ materials
def _srgb(h):
    h = h.lstrip('#'); v = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in v)

def _coll():
    c = bpy.data.collections.get('v8_linen')
    if c is None:
        c = bpy.data.collections.new('v8_linen'); bpy.context.scene.collection.children.link(c)
    return c

def _P(m): return next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')

def _new_mat(name):
    m = bpy.data.materials.get(name)
    if m: return m, False
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    return m, True

def _inp(node, *names):
    for n in names:
        if n in node.inputs: return node.inputs[n]
    return None

def mat_teak(obj_coords=False):
    """one procedural 'old teak': fine straight grain along U (UV in metres) or along Z (object coords), board variation, AO darkening"""
    name = PFX + ('old teak (object)' if obj_coords else 'old teak')
    m, new = _new_mat(name)
    if not new: return m
    nt = m.node_tree; p = _P(m); L = nt.links.new; N = nt.nodes.new
    tc = N('ShaderNodeTexCoord')
    if obj_coords:   # grain along z: u = z, v = x + y
        sp = N('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], sp.inputs[0])
        ad = N('ShaderNodeMath'); ad.operation = 'ADD'; L(sp.outputs[0], ad.inputs[0]); L(sp.outputs[1], ad.inputs[1])
        cb = N('ShaderNodeCombineXYZ'); L(sp.outputs[2], cb.inputs[0]); L(ad.outputs[0], cb.inputs[1]); vec = cb.outputs[0]
    else:
        vec = tc.outputs['UV']
    def scaled(sx, sy):
        vm = N('ShaderNodeVectorMath'); vm.operation = 'MULTIPLY'; vm.inputs[1].default_value = (sx, sy, 1.0); L(vec, vm.inputs[0]); return vm.outputs[0]
    # fine straight grain
    n1 = N('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = 1.0; n1.inputs['Detail'].default_value = 8.0; n1.inputs['Roughness'].default_value = 0.6
    L(scaled(1.5, 70.0), n1.inputs['Vector'])
    # wider growth bands, gently wavy
    w1 = N('ShaderNodeTexWave'); w1.wave_type = 'BANDS'; w1.bands_direction = 'Y'; w1.inputs['Scale'].default_value = 1.0
    w1.inputs['Distortion'].default_value = 1.5; w1.inputs['Detail'].default_value = 3.0; L(scaled(0.25, 2.2), w1.inputs['Vector'])
    # board-to-board tone (UV offsets differ per board)
    n3 = N('ShaderNodeTexNoise'); n3.inputs['Scale'].default_value = 0.6; n3.inputs['Detail'].default_value = 0.5; L(scaled(0.25, 0.25), n3.inputs['Vector'])
    r1 = N('ShaderNodeValToRGB'); r1.color_ramp.elements[0].position = 0.35; r1.color_ramp.elements[1].position = 0.65
    r1.color_ramp.elements[0].color = (*_srgb('#6f4a2c'), 1); r1.color_ramp.elements[1].color = (*_srgb('#8c5e38'), 1)   # mean ~#7a5030 (true old teak); L(n1.outputs['Fac'], r1.inputs[0])
    mb = N('ShaderNodeMix'); mb.data_type = 'RGBA'; mb.blend_type = 'MULTIPLY'
    mf = N('ShaderNodeMath'); mf.operation = 'MULTIPLY'; mf.inputs[1].default_value = 0.22; L(w1.outputs['Fac'], mf.inputs[0]); L(mf.outputs[0], mb.inputs[0])
    L(r1.outputs[0], mb.inputs[6]); mb.inputs[7].default_value = (*_srgb('#5a3a1e'), 1)
    hs = N('ShaderNodeHueSaturation'); L(mb.outputs[2], hs.inputs['Color'])
    hs.inputs['Hue'].default_value = 0.515; hs.inputs['Saturation'].default_value = 0.95   # measured albedo ~#7a5236 (true #7a5030, -12% sat; emission check), no render pre-compensation
    mr = N('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 0.95; mr.inputs['To Max'].default_value = 1.05
    mr.inputs['From Min'].default_value = 0.3; mr.inputs['From Max'].default_value = 0.7; L(n3.outputs['Fac'], mr.inputs['Value']); L(mr.outputs[0], hs.inputs['Value'])
    ao = N('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = 0.08; ao.samples = 8
    ar = N('ShaderNodeMapRange'); ar.inputs['To Min'].default_value = 0.84; ar.inputs['To Max'].default_value = 1.0; L(ao.outputs['AO'], ar.inputs['Value'])
    ma = N('ShaderNodeMix'); ma.data_type = 'RGBA'; ma.blend_type = 'MULTIPLY'; ma.inputs[0].default_value = 1.0
    cm = N('ShaderNodeCombineColor'); L(ar.outputs[0], cm.inputs[0]); L(ar.outputs[0], cm.inputs[1]); L(ar.outputs[0], cm.inputs[2])
    L(hs.outputs[0], ma.inputs[6]); L(cm.outputs[0], ma.inputs[7]); L(ma.outputs[2], p.inputs['Base Color'])
    rr = N('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.40; rr.inputs['To Max'].default_value = 0.55; L(n1.outputs['Fac'], rr.inputs['Value']); L(rr.outputs[0], p.inputs['Roughness'])
    bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.05; bp.inputs['Distance'].default_value = 0.0005; L(n1.outputs['Fac'], bp.inputs['Height']); L(bp.outputs[0], p.inputs['Normal'])
    cw = _inp(p, 'Coat Weight', 'Clearcoat')
    if cw: cw.default_value = 0.04
    cr = _inp(p, 'Coat Roughness', 'Clearcoat Roughness')
    if cr: cr.default_value = 0.35
    return m

def mat_crown(base, name, yc, phase, a=22.0, period=0.055):
    """crown-cut (cathedral) figure for a door centre panel, in the door object's own space (y across, z up):
    nested arches z = f - a*(y-yc)^2 spaced `period` apart, every third arch stronger; straight grain kept underneath"""
    m = bpy.data.materials.get(name)
    if m: bpy.data.materials.remove(m)
    m = base.copy(); m.name = name
    nt = m.node_tree; L = nt.links.new; N = nt.nodes.new; p = _P(m)
    src = p.inputs['Base Color'].links[0].from_socket
    tc = N('ShaderNodeTexCoord'); sp = N('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], sp.inputs[0])
    dy = N('ShaderNodeMath'); dy.operation = 'SUBTRACT'; L(sp.outputs[1], dy.inputs[0]); dy.inputs[1].default_value = yc
    sq = N('ShaderNodeMath'); sq.operation = 'MULTIPLY'; L(dy.outputs[0], sq.inputs[0]); L(dy.outputs[0], sq.inputs[1])
    nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 9.0; nz.inputs['Detail'].default_value = 2.0; L(tc.outputs['Object'], nz.inputs['Vector'])
    wob = N('ShaderNodeMath'); wob.operation = 'MULTIPLY_ADD'; L(nz.outputs['Fac'], wob.inputs[0]); wob.inputs[1].default_value = 0.018; L(sp.outputs[2], wob.inputs[2])
    f = N('ShaderNodeMath'); f.operation = 'MULTIPLY_ADD'; L(sq.outputs[0], f.inputs[0]); f.inputs[1].default_value = a; L(wob.outputs[0], f.inputs[2])
    cv = N('ShaderNodeCombineXYZ'); L(f.outputs[0], cv.inputs[0])
    def band(scale, ph):
        w = N('ShaderNodeTexWave'); w.wave_type = 'BANDS'; w.bands_direction = 'X'; w.wave_profile = 'SIN'
        w.inputs['Scale'].default_value = scale; w.inputs['Distortion'].default_value = 0.0; w.inputs['Phase Offset'].default_value = ph
        L(cv.outputs[0], w.inputs['Vector']); return w.outputs['Fac']
    fine = band(0.314 / period, phase); dom = band(0.314 / (3 * period), phase / 3.0)
    ln = N('ShaderNodeMapRange'); ln.inputs['From Min'].default_value = 0.74; ln.inputs['From Max'].default_value = 1.0; L(fine, ln.inputs['Value'])     # thin late-wood lines
    dw = N('ShaderNodeMapRange'); dw.inputs['From Min'].default_value = 0.2; dw.inputs['From Max'].default_value = 1.0
    dw.inputs['To Min'].default_value = 0.35; dw.inputs['To Max'].default_value = 1.0; L(dom, dw.inputs['Value'])
    k = N('ShaderNodeMath'); k.operation = 'MULTIPLY'; L(ln.outputs[0], k.inputs[0]); L(dw.outputs[0], k.inputs[1])
    dk = N('ShaderNodeMapRange'); dk.inputs['To Min'].default_value = 1.0; dk.inputs['To Max'].default_value = 0.68; L(k.outputs[0], dk.inputs['Value'])
    cm = N('ShaderNodeCombineColor'); [L(dk.outputs[0], cm.inputs[i]) for i in range(3)]
    mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1.0
    L(src, mx.inputs[6]); L(cm.outputs[0], mx.inputs[7]); L(mx.outputs[2], p.inputs['Base Color'])
    return m

def mat_plain(name, hexc, rough=0.6, metallic=0.0, bump=0.0, bump_scale=300.0, emission=0.0, detail=3.0):
    m, new = _new_mat(PFX + name)
    if not new: return m
    p = _P(m); c = _srgb(hexc)
    p.inputs['Base Color'].default_value = (*c, 1); p.inputs['Roughness'].default_value = rough; p.inputs['Metallic'].default_value = metallic
    if emission > 0:
        p.inputs['Emission Color'].default_value = (*c, 1); p.inputs['Emission Strength'].default_value = emission
    if bump > 0:
        nt = m.node_tree; tc = nt.nodes.new('ShaderNodeTexCoord'); n = nt.nodes.new('ShaderNodeTexNoise')
        n.inputs['Scale'].default_value = bump_scale; n.inputs['Detail'].default_value = detail
        b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = bump; b.inputs['Distance'].default_value = 0.002
        nt.links.new(tc.outputs['Object'], n.inputs['Vector']); nt.links.new(n.outputs[0], b.inputs['Height']); nt.links.new(b.outputs['Normal'], p.inputs['Normal'])
    return m

def mat_brass():
    """shared 'Antique brass' (STYLE.md): ~#8f6d34, roughness 0.45-0.5 with variation, darker patina in crevices"""
    m, new = _new_mat('Antique brass')
    if not new: return m
    nt = m.node_tree; p = _P(m); L = nt.links.new; N = nt.nodes.new
    p.inputs['Metallic'].default_value = 1.0
    tc = N('ShaderNodeTexCoord'); n = N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 60.0; n.inputs['Detail'].default_value = 6.0
    L(tc.outputs['Object'], n.inputs['Vector'])
    ao = N('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = 0.004; ao.samples = 8
    r = N('ShaderNodeValToRGB'); r.color_ramp.elements[0].color = (*_srgb('#5a4526'), 1); r.color_ramp.elements[1].color = (*_srgb('#a8853f'), 1)   # true antique brass   # yellow-shifted albedo: renders antique gold under 2700 K
    r.color_ramp.elements[0].position = 0.55; r.color_ramp.elements[1].position = 0.95
    mm = N('ShaderNodeMath'); mm.operation = 'MULTIPLY_ADD'; mm.inputs[1].default_value = 0.25; L(n.outputs['Fac'], mm.inputs[0]); L(ao.outputs['AO'], mm.inputs[2])
    L(mm.outputs[0], r.inputs[0]); L(r.outputs[0], p.inputs['Base Color'])
    rr = N('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.32; rr.inputs['To Max'].default_value = 0.42; L(n.outputs['Fac'], rr.inputs['Value']); L(rr.outputs[0], p.inputs['Roughness'])
    b = N('ShaderNodeBump'); b.inputs['Strength'].default_value = 0.08; b.inputs['Distance'].default_value = 0.0005; L(n.outputs['Fac'], b.inputs['Height']); L(b.outputs[0], p.inputs['Normal'])
    return m

def mat_opal(name, hexc='#f4ead8', emission=0.0):
    """opal / ribbed glass that passes light (transparent shadows), warm milky body"""
    m, new = _new_mat(PFX + name)
    if not new: return m
    nt = m.node_tree; L = nt.links.new; N = nt.nodes.new
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); p = _P(m)
    p.inputs['Base Color'].default_value = (*_srgb(hexc), 1); p.inputs['Roughness'].default_value = 0.35
    if emission > 0: p.inputs['Emission Color'].default_value = (*_srgb('#ffcf96'), 1); p.inputs['Emission Strength'].default_value = emission
    tr = N('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value = (*_srgb('#fff2dc'), 1)
    tl = N('ShaderNodeBsdfTranslucent'); tl.inputs[0].default_value = (*_srgb(hexc), 1)
    m1 = N('ShaderNodeMixShader'); m1.inputs[0].default_value = 0.6; L(tr.outputs[0], m1.inputs[1]); L(tl.outputs[0], m1.inputs[2])
    m2 = N('ShaderNodeMixShader'); m2.inputs[0].default_value = 0.35; L(m1.outputs[0], m2.inputs[1]); L(p.outputs[0], m2.inputs[2])
    L(m2.outputs[0], out.inputs['Surface'])
    return m

def mat_glass_pane():
    m, new = _new_mat(PFX + 'picture glass')
    if not new: return m
    nt = m.node_tree; L = nt.links.new; N = nt.nodes.new
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    tr = N('ShaderNodeBsdfTransparent'); gl = N('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.03
    mx = N('ShaderNodeMixShader'); mx.inputs[0].default_value = 0.05   # constant 5% gloss (a Fresnel mix turns the thin pane's back face into a mirror)
    L(tr.outputs[0], mx.inputs[1]); L(gl.outputs[0], mx.inputs[2]); L(mx.outputs[0], out.inputs['Surface'])
    return m

def mat_image(name, img, scale=1.0):
    m, new = _new_mat(PFX + name)
    if not new: return m
    nt = m.node_tree; p = _P(m); L = nt.links.new
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = img
    if scale != 1.0:
        tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (scale, scale, 1)
        L(tc.outputs['UV'], mp.inputs['Vector']); L(mp.outputs[0], t.inputs['Vector'])
        n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1800.0; L(tc.outputs['Object'], n.inputs['Vector'])
        b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = 0.4; b.inputs['Distance'].default_value = 0.0015
        L(n.outputs['Fac'], b.inputs['Height']); L(b.outputs[0], p.inputs['Normal']); p.inputs['Roughness'].default_value = 0.9
    else:
        p.inputs['Roughness'].default_value = 0.6
    L(t.outputs[0], p.inputs['Base Color'])
    return m

def _pack(name, rgb):
    import numpy as np
    H_, W_ = rgb.shape[:2]; a = np.concatenate([np.clip(rgb, 0, 1) ** 2.2, np.ones((H_, W_, 1))], -1)
    img = bpy.data.images.new(name, W_, H_, alpha=False); img.pixels.foreach_set(a[::-1].astype(np.float32).ravel()); img.update()
    try: img.pack()
    except Exception: pass
    return img

def _c(h): h = h.lstrip('#'); return [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]

def bagru_tile(name=PFX + 'bagru tile', N_=512):
    """one 75 mm repeat of a Bagru-style hand-block print on unbleached cream #e9dfc8: four small buta florals (~35 mm) in madder
    #8a2e1e with black #1b1712 outline blocks printed slightly out of register, black leaf sprigs, 5-10% print-density noise"""
    img = bpy.data.images.get(name)
    if img: return img
    import numpy as np
    from PIL import Image as _I, ImageDraw as _D, ImageFilter as _F
    S = N_ * 2; red = _I.new('L', (S, S), 0); blk = _I.new('L', (S, S), 0); dr, db = _D.Draw(red), _D.Draw(blk)
    rr = random.Random(7)
    def flower(cx, cy, r):
        for k in range(6):                                   # six rounded petals
            a = k * math.pi / 3 + 0.2; px, py = cx + r * 0.55 * math.cos(a), cy + r * 0.55 * math.sin(a); q = r * 0.36
            dr.ellipse((px - q, py - q, px + q, py + q), fill=255)
        q = r * 0.22; dr.ellipse((cx - q, cy - q, cx + q, cy + q), fill=0)
        ox, oy = rr.uniform(-0.012, 0.012) * S, rr.uniform(-0.012, 0.012) * S      # outline block out of register
        for k in range(6):
            a = k * math.pi / 3 + 0.2; px, py = cx + ox + r * 0.55 * math.cos(a), cy + oy + r * 0.55 * math.sin(a); q = r * 0.36
            db.ellipse((px - q, py - q, px + q, py + q), outline=255, width=max(2, int(S * 0.006)))
        q = r * 0.12; db.ellipse((cx + ox - q, cy + oy - q, cx + ox + q, cy + oy + q), fill=255)
        for sgn in (-1, 1):                                  # two leaf sprigs
            lx, ly = cx + sgn * r * 1.15, cy + r * 0.9
            db.ellipse((lx - r * 0.28, ly - r * 0.12, lx + r * 0.28, ly + r * 0.12), fill=255)
    R_ = 0.115 * S
    for cx, cy in ((0.25, 0.25), (0.75, 0.75), (0.75, -0.25), (-0.25, 0.75), (0.75, 1.25), (1.25, 0.75), (0.25, 1.25), (1.25, 0.25)):
        flower(cx * S, cy * S, R_)
    for cx, cy in ((0.75, 0.25), (0.25, 0.75)):           # small black dot sprigs between
        for k in range(5):
            a = k * 2 * math.pi / 5; x, y = (cx + 0.035 * math.cos(a)) * S, (cy + 0.035 * math.sin(a)) * S; q = 0.011 * S
            db.ellipse((x - q, y - q, x + q, y + q), fill=255)
    red = red.filter(_F.GaussianBlur(1.2)).resize((N_, N_), _I.LANCZOS); blk = blk.filter(_F.GaussianBlur(0.8)).resize((N_, N_), _I.LANCZOS)
    a_r = np.asarray(red).astype(np.float32) / 255.0; a_b = np.asarray(blk).astype(np.float32) / 255.0
    rs = np.random.RandomState(3); nz = rs.rand(N_ // 16 + 1, N_ // 16 + 1)
    nz = np.kron(nz, np.ones((16, 16)))[:N_, :N_]; dens = 0.90 + 0.10 * nz          # 0-10% lighter print patches
    out = np.ones((N_, N_, 3)) * np.array(_c('#e9dfc8'))
    for a_, col in ((a_r * dens, '#8a2e1e'), (a_b * dens, '#1b1712')):
        out = out * (1 - a_[..., None]) + np.array(_c(col)) * a_[..., None]
    return _pack(name, out)

def bagru_border(name=PFX + 'bagru border', N_=256):
    """border band for the folded edge: madder ground with black rules and a row of cream dots"""
    img = bpy.data.images.get(name)
    if img: return img
    import numpy as np
    yy, xx = np.mgrid[0:N_, 0:N_] / N_
    out = np.ones((N_, N_, 3)) * np.array(_c('#a8432a'))
    for y0, y1 in ((0.0, 0.08), (0.42, 0.50), (0.92, 1.0)): out[(yy % 1 >= y0) & (yy % 1 < y1)] = _c('#1f1a17')
    dots = (((xx * 4) % 1 - 0.5) ** 2 + ((yy - 0.25) * 4) ** 2 < 0.06) | (((xx * 4 + 0.5) % 1 - 0.5) ** 2 + ((yy - 0.71) * 4) ** 2 < 0.06)
    out[dots] = _c('#e9dfc8')
    return _pack(name, out)

def sepia_photo(name=PFX + 'sepia photo', W_=200, H_=256, seed=11):
    """a small procedural sepia landscape photograph (hills, a banyan tree, a little shrine), packed into the blend"""
    img = bpy.data.images.get(name)
    if img: return img
    import numpy as np
    r = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:H_, 0:W_].astype(np.float32); u = xx / W_; v = 1.0 - yy / H_      # v: 0 bottom .. 1 top
    lum = 0.80 + 0.15 * v                                                   # sky
    h1 = 0.42 + 0.05 * np.sin(u * 7.0 + 1.0) + 0.03 * np.sin(u * 17.0); lum = np.where(v < h1, 0.55 + 0.1 * v, lum)   # far hills
    h2 = 0.30 + 0.04 * np.sin(u * 5.0 + 2.5); lum = np.where(v < h2, 0.40 + 0.2 * (v / 0.3), lum)                   # near field
    tx, ty = 0.32, 0.30                                                     # banyan: trunk + canopy blobs
    lum = np.where((abs(u - tx) < 0.022) & (v > ty) & (v < ty + 0.22), 0.07, lum)
    for k in range(7):
        cx, cy, rr = tx + r.uniform(-0.14, 0.14), ty + 0.24 + r.uniform(-0.03, 0.07), r.uniform(0.06, 0.1)
        lum = np.where(((u - cx) / 1.0) ** 2 + ((v - cy) * H_ / W_) ** 2 < rr ** 2, 0.09 + 0.04 * r.random(), lum)
    sx = 0.72                                                               # small shrine with a dome
    lum = np.where((abs(u - sx) < 0.05) & (v > h2 - 0.01) & (v < h2 + 0.09), 0.14, lum)
    lum = np.where(((u - sx) ** 2 + ((v - h2 - 0.09) * H_ / W_) ** 2 < 0.045 ** 2) & (v > h2 + 0.09), 0.14, lum)
    lum = lum + r.normal(0, 0.025, lum.shape)                               # grain
    vig = 1.0 - 0.45 * (((u - 0.5) * 1.6) ** 2 + ((v - 0.5) * 1.4) ** 2); lum = np.clip(lum * vig, 0, 1)
    sep = np.stack([lum * 1.0, lum * 0.86, lum * 0.66, np.ones_like(lum)], -1)
    sep = np.clip(sep * 0.92 + np.array([0.06, 0.05, 0.03, 0.0]), 0, 1) ** 2.2   # to linear
    img = bpy.data.images.new(name, W_, H_, alpha=False); img.pixels.foreach_set(sep[::-1].astype(np.float32).ravel()); img.update()
    try: img.pack()
    except Exception: pass
    return img

def mat_weave(name, hexc, scale=140.0, rough=0.85):
    """basket / jute weave: crossed bands for colour and bump"""
    m, new = _new_mat(PFX + name)
    if not new: return m
    nt = m.node_tree; p = _P(m); L = nt.links.new; N = nt.nodes.new
    tc = N('ShaderNodeTexCoord'); wa = N('ShaderNodeTexWave'); wb = N('ShaderNodeTexWave')
    for w, d, sc_ in ((wa, 'DIAGONAL', scale * 0.6), (wb, 'Z', scale)):   # vertical stakes (x+y) and horizontal rows (z)
        w.wave_type = 'BANDS'; w.bands_direction = d; w.inputs['Scale'].default_value = sc_; w.inputs['Distortion'].default_value = 0.6
        w.inputs['Detail'].default_value = 1.0; L(tc.outputs['Object'], w.inputs['Vector'])
    mx = N('ShaderNodeMath'); mx.operation = 'MAXIMUM'; L(wa.outputs['Fac'], mx.inputs[0]); L(wb.outputs['Fac'], mx.inputs[1])
    r = N('ShaderNodeValToRGB'); r.color_ramp.elements[0].color = (*[c * 0.35 for c in _srgb(hexc)], 1); r.color_ramp.elements[0].position = 0.3; r.color_ramp.elements[1].color = (*_srgb(hexc), 1)
    L(mx.outputs[0], r.inputs[0]); L(r.outputs[0], p.inputs['Base Color']); p.inputs['Roughness'].default_value = rough
    b = N('ShaderNodeBump'); b.inputs['Strength'].default_value = 0.5; b.inputs['Distance'].default_value = 0.002; L(mx.outputs[0], b.inputs['Height']); L(b.outputs[0], p.inputs['Normal'])
    return m

def mat_paint(name, hexc):
    """eggshell paint (roughness ~0.55) with a faint vertical brush texture"""
    m, new = _new_mat(PFX + name)
    if not new: return m
    nt = m.node_tree; p = _P(m); L = nt.links.new; N = nt.nodes.new
    p.inputs['Base Color'].default_value = (*_srgb(hexc), 1); p.inputs['Roughness'].default_value = 0.6
    tc = N('ShaderNodeTexCoord'); vm = N('ShaderNodeVectorMath'); vm.operation = 'MULTIPLY'; vm.inputs[1].default_value = (60.0, 60.0, 3.0)
    L(tc.outputs['Object'], vm.inputs[0]); n = N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1.0; n.inputs['Detail'].default_value = 6.0; L(vm.outputs[0], n.inputs['Vector'])
    b = N('ShaderNodeBump'); b.inputs['Strength'].default_value = 0.06; b.inputs['Distance'].default_value = 0.001; L(n.outputs['Fac'], b.inputs['Height']); L(b.outputs[0], p.inputs['Normal'])
    return m

def mat_cotton(name, hexc, terry=False):
    """dyed cotton: waffle/plain weave normal (~1.5 mm) that reads at preview scale, colour streaking along the fold, sheen;
    terry=True: looped pile (strong fine bump, full roughness)"""
    m, new = _new_mat(PFX + name)
    if not new: return m
    nt = m.node_tree; p = _P(m); L = nt.links.new; N = nt.nodes.new
    tc = N('ShaderNodeTexCoord'); c = _srgb(hexc)
    vs = N('ShaderNodeVectorMath'); vs.operation = 'MULTIPLY'; vs.inputs[1].default_value = (8.0, 8.0, 8.0); L(tc.outputs['Object'], vs.inputs[0])
    n2 = N('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 1.0; n2.inputs['Detail'].default_value = 3.0; L(vs.outputs[0], n2.inputs['Vector'])
    mr = N('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 0.88; mr.inputs['To Max'].default_value = 1.06; L(n2.outputs['Fac'], mr.inputs['Value'])
    hs = N('ShaderNodeHueSaturation'); hs.inputs['Color'].default_value = (*c, 1); L(mr.outputs[0], hs.inputs['Value']); L(hs.outputs[0], p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 1.0 if terry else 0.9
    sp_ = _inp(p, 'Specular IOR Level', 'Specular')
    if sp_: sp_.default_value = 0.25   # matte cotton: weak specular keeps dye saturation at grazing angles
    sh = _inp(p, 'Sheen Weight', 'Sheen')
    if sh: sh.default_value = 0.6 if terry else 0.12   # low sheen on waffle so dyed colours keep their saturation
    if terry:
        n = N('ShaderNodeTexVoronoi'); n.inputs['Scale'].default_value = 250.0
        L(tc.outputs['Object'], n.inputs['Vector']); h_ = n.outputs['Distance']; st = 1.0; dist = 0.004
    else:
        wa = N('ShaderNodeTexWave'); wb = N('ShaderNodeTexWave')
        for w_, d_ in ((wa, 'X'), (wb, 'Y')):
            w_.wave_type = 'BANDS'; w_.bands_direction = d_; w_.inputs['Scale'].default_value = 63.0; w_.inputs['Distortion'].default_value = 0.0; w_.wave_profile = 'SIN'   # 5 mm waffle cells; L(tc.outputs['Object'], w_.inputs['Vector'])
        mu = N('ShaderNodeMath'); mu.operation = 'MINIMUM'; L(wa.outputs['Fac'], mu.inputs[0]); L(wb.outputs['Fac'], mu.inputs[1]); h_ = mu.outputs[0]; st = 1.0; dist = 0.004
    b = N('ShaderNodeBump'); b.inputs['Strength'].default_value = st; b.inputs['Distance'].default_value = dist; L(h_, b.inputs['Height']); L(b.outputs[0], p.inputs['Normal'])
    gm = N('ShaderNodeMapRange'); gm.inputs['To Min'].default_value = 0.55; gm.inputs['To Max'].default_value = 1.0; L(h_, gm.inputs['Value'])   # grooves read darker
    mx = N('ShaderNodeMath'); mx.operation = 'MULTIPLY'; L(mr.outputs[0], mx.inputs[0]); L(gm.outputs[0], mx.inputs[1]); L(mx.outputs[0], hs.inputs['Value'])
    return m

def mat_rope(name, hexc):
    """coiled seagrass / jute rope: horizontal twisted coils (bands along z with a twist), straw colour, strong bump"""
    m, new = _new_mat(PFX + name)
    if not new: return m
    nt = m.node_tree; p = _P(m); L = nt.links.new; N = nt.nodes.new
    tc = N('ShaderNodeTexCoord'); w = N('ShaderNodeTexWave'); w.wave_type = 'BANDS'; w.bands_direction = 'Z'; w.inputs['Scale'].default_value = 60.0
    w.inputs['Distortion'].default_value = 1.2; w.inputs['Detail'].default_value = 2.0; L(tc.outputs['Object'], w.inputs['Vector'])
    t2 = N('ShaderNodeTexWave'); t2.wave_type = 'BANDS'; t2.bands_direction = 'DIAGONAL'; t2.inputs['Scale'].default_value = 260.0; L(tc.outputs['Object'], t2.inputs['Vector'])
    mx = N('ShaderNodeMath'); mx.operation = 'MULTIPLY'; L(w.outputs['Fac'], mx.inputs[0]); L(t2.outputs['Fac'], mx.inputs[1])
    r = N('ShaderNodeValToRGB'); r.color_ramp.elements[0].color = (*[c * 0.55 for c in _srgb(hexc)], 1); r.color_ramp.elements[1].color = (*_srgb(hexc), 1)
    L(w.outputs['Fac'], r.inputs[0]); L(r.outputs[0], p.inputs['Base Color']); p.inputs['Roughness'].default_value = 0.92
    b = N('ShaderNodeBump'); b.inputs['Strength'].default_value = 0.8; b.inputs['Distance'].default_value = 0.004; L(mx.outputs[0], b.inputs['Height']); L(b.outputs[0], p.inputs['Normal'])
    return m

def mat_stripe(name, a, b, scale=14.0):
    m, new = _new_mat(PFX + name)
    if not new: return m
    nt = m.node_tree; p = _P(m); L = nt.links.new; N = nt.nodes.new
    tc = N('ShaderNodeTexCoord'); w = N('ShaderNodeTexWave'); w.wave_type = 'BANDS'; w.bands_direction = 'X'; w.inputs['Scale'].default_value = scale
    L(tc.outputs['Object'], w.inputs['Vector']); r = N('ShaderNodeValToRGB'); r.color_ramp.interpolation = 'CONSTANT'
    r.color_ramp.elements[0].color = (*_srgb(a), 1); r.color_ramp.elements[1].color = (*_srgb(b), 1); r.color_ramp.elements[1].position = 0.62
    L(w.outputs['Fac'], r.inputs[0]); L(r.outputs[0], p.inputs['Base Color']); p.inputs['Roughness'].default_value = 0.9
    n = N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1600; bb = N('ShaderNodeBump'); bb.inputs['Strength'].default_value = 0.5; bb.inputs['Distance'].default_value = 0.002
    L(tc.outputs['Object'], n.inputs['Vector']); L(n.outputs[0], bb.inputs['Height']); L(bb.outputs[0], p.inputs['Normal'])
    return m

def mat_blockprint(name):
    """hand-block Bagru print: madder-rust buta with a black outline and a saffron eye on an unbleached cream ground,
    ~22 mm repeat, weave bump"""
    m, new = _new_mat(PFX + name)
    if not new: return m
    nt = m.node_tree; p = _P(m); L = nt.links.new; N = nt.nodes.new
    tc = N('ShaderNodeTexCoord'); v1 = N('ShaderNodeTexVoronoi'); v1.inputs['Scale'].default_value = 45.0; v1.inputs['Randomness'].default_value = 0.1
    L(tc.outputs['Object'], v1.inputs['Vector'])
    def lt(x):
        c = N('ShaderNodeMath'); c.operation = 'LESS_THAN'; c.inputs[1].default_value = x; L(v1.outputs['Distance'], c.inputs[0]); return c.outputs[0]
    col = (*_srgb('#e9dfc8'), 1)
    m_ = None
    for thr, hexc in ((0.36, '#1f1a17'), (0.29, '#a8432a'), (0.10, '#d6a31c')):     # outline ring, rust buta, saffron eye
        mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; L(lt(thr), mx.inputs[0])
        if m_ is None: mx.inputs[6].default_value = col
        else: L(m_, mx.inputs[6])
        mx.inputs[7].default_value = (*_srgb(hexc), 1); m_ = mx.outputs[2]
    L(m_, p.inputs['Base Color']); p.inputs['Roughness'].default_value = 0.88
    n = N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1500; b = N('ShaderNodeBump'); b.inputs['Strength'].default_value = 0.4; b.inputs['Distance'].default_value = 0.002
    L(tc.outputs['Object'], n.inputs['Vector']); L(n.outputs[0], b.inputs['Height']); L(b.outputs[0], p.inputs['Normal'])
    return m

def mat_miniature():
    """a small warm 'miniature painting': soft noise patches in ochre / vermilion / sage / ivory"""
    m, new = _new_mat(PFX + 'miniature painting')
    if not new: return m
    nt = m.node_tree; p = _P(m); L = nt.links.new; N = nt.nodes.new
    tc = N('ShaderNodeTexCoord'); n = N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 28.0; n.inputs['Detail'].default_value = 4.0; n.inputs['Distortion'].default_value = 1.2
    L(tc.outputs['Object'], n.inputs['Vector']); r = N('ShaderNodeValToRGB'); cr = r.color_ramp
    cols = ['#2f4a3a', '#b0402a', '#d8a54a', '#e9dcc0', '#5f7a52']
    cr.elements[0].color = (*_srgb(cols[0]), 1); cr.elements[1].color = (*_srgb(cols[-1]), 1); cr.elements[1].position = 1.0
    for i, c in enumerate(cols[1:-1]): e = cr.elements.new(0.3 + 0.16 * i); e.color = (*_srgb(c), 1)
    cr.interpolation = 'CONSTANT'; L(n.outputs['Fac'], r.inputs[0]); L(r.outputs[0], p.inputs['Base Color']); p.inputs['Roughness'].default_value = 0.7
    return m

def mat_glass_ribbed():
    """ribbed glass that lets light through (transparent shadows) with a soft warm translucent body"""
    m, new = _new_mat(PFX + 'ribbed glass')
    if not new: return m
    nt = m.node_tree; L = nt.links.new; N = nt.nodes.new
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); p = _P(m)
    p.inputs['Base Color'].default_value = (*_srgb('#f3e6cc'), 1); p.inputs['Roughness'].default_value = 0.12
    tw = _inp(p, 'Transmission Weight', 'Transmission'); tw.default_value = 1.0
    tr = N('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value = (*_srgb('#fff4e0'), 1)
    tl = N('ShaderNodeBsdfTranslucent'); tl.inputs[0].default_value = (*_srgb('#f6e3c2'), 1)
    m1 = N('ShaderNodeMixShader'); m1.inputs[0].default_value = 0.35; L(tr.outputs[0], m1.inputs[1]); L(tl.outputs[0], m1.inputs[2])
    m2 = N('ShaderNodeMixShader'); m2.inputs[0].default_value = 0.25; L(m1.outputs[0], m2.inputs[1]); L(p.outputs[0], m2.inputs[2])
    L(m2.outputs[0], out.inputs['Surface'])
    return m

# ================================================================ geometry accumulator
class Acc:
    """accumulates parts per material into one bmesh, with metre-scaled UVs along a grain axis"""
    def __init__(self):
        self.bm = bmesh.new(); self.uv = self.bm.loops.layers.uv.new('UVMap'); self.mats = []; self.matidx = {}; self.seed = 0
    def _mi(self, m):
        if m.name not in self.matidx: self.matidx[m.name] = len(self.mats); self.mats.append(m)
        return self.matidx[m.name]
    def _finish(self, verts, faces, m, grain, M, seed=None):
        self.seed += 1
        mi = self._mi(m); rnd = random.Random(self.seed * 7919 if seed is None else seed); off = (rnd.random() * 3, rnd.random() * 3)
        ang = rnd.uniform(-0.07, 0.07); ca, sa = math.cos(ang), math.sin(ang); scl = rnd.uniform(0.9, 1.12)
        nv = [self.bm.verts.new(M @ Vector(v)) for v in verts]
        g = 'xyz'.index(grain)
        for f in faces:
            try: bf = self.bm.faces.new([nv[i] for i in f])
            except ValueError: continue
            bf.material_index = mi
            ln = Vector((0, 0, 0)); pts = [Vector(verts[i]) for i in f]
            for k in range(len(pts)): ln += pts[k].cross(pts[(k + 1) % len(pts)])
            ax = max(range(3), key=lambda i: abs(ln[i])); tang = [i for i in range(3) if i != ax]
            if g in tang: ua, va = g, [t for t in tang if t != g][0]
            else: ua, va = tang
            for lp, i in zip(bf.loops, f):
                u_, v_ = verts[i][ua] * scl, verts[i][va] * scl
                lp[self.uv].uv = (u_ * ca - v_ * sa + off[0], u_ * sa + v_ * ca + off[1])
    def box(self, m, x0, x1, y0, y1, z0, z1, grain='z', M=Matrix(), bevel=0.0025, seg=2):
        vs = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
        fs = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        bev = min(bevel, 0.45 * min(x1 - x0, y1 - y0, z1 - z0)) if bevel > 0 else 0
        if bev < 0.0003:
            self._finish(vs, fs, m, grain, M); return
        tb = bmesh.new(); tv = [tb.verts.new(v) for v in vs]
        for f in fs: tb.faces.new([tv[i] for i in f])
        bmesh.ops.bevel(tb, geom=list(tb.edges), offset=bev, segments=seg, profile=0.5, affect='EDGES', clamp_overlap=True)
        self._bm_in(tb, m, grain, M)
    def _bm_in(self, tb, m, grain, M):
        tb.verts.index_update(); vv = [tuple(v.co) for v in tb.verts]; ff = [tuple(v.index for v in f.verts) for f in tb.faces]; tb.free()
        self._finish(vv, ff, m, grain, M)
    def prism(self, m, pts, z0, z1, grain='z', M=Matrix(), bevel=0.0):
        """extrude the polygon pts [(x,y)...] from z0 to z1"""
        a = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
        if a < 0: pts = list(reversed(pts))
        n = len(pts); vs = [(x, y, z0) for x, y in pts] + [(x, y, z1) for x, y in pts]
        fs = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        if bevel > 0:
            tb = bmesh.new(); tv = [tb.verts.new(v) for v in vs]
            for f in fs: tb.faces.new([tv[i] for i in f])
            cap = [e for e in tb.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-9]
            bmesh.ops.bevel(tb, geom=cap, offset=bevel, segments=2, profile=0.5, affect='EDGES', clamp_overlap=True)
            self._bm_in(tb, m, grain, M); return
        self._finish(vs, fs, m, grain, M)
    def mesh(self, m, verts, faces, grain='z', M=Matrix()):
        self._finish(verts, faces, m, grain, M)
    def cyl(self, m, r, z0, z1, M=Matrix(), seg=24, r_top=None, grain='z', bevel=0.0):
        rt = r if r_top is None else r_top
        vs = [(r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg), z0) for i in range(seg)] + \
             [(rt * math.cos(2 * math.pi * i / seg), rt * math.sin(2 * math.pi * i / seg), z1) for i in range(seg)]
        fs = [tuple(range(seg - 1, -1, -1)), tuple(range(seg, 2 * seg))] + [(i, (i + 1) % seg, seg + (i + 1) % seg, seg + i) for i in range(seg)]
        if bevel > 0:
            tb = bmesh.new(); tv = [tb.verts.new(v) for v in vs]
            for f in fs: tb.faces.new([tv[i] for i in f])
            cap = [e for e in tb.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-9]
            bmesh.ops.bevel(tb, geom=cap, offset=min(bevel, 0.45 * min(r, abs(z1 - z0))), segments=3, profile=0.5, affect='EDGES', clamp_overlap=True)
            self._bm_in(tb, m, grain, M); return
        self._finish(vs, fs, m, grain, M)
    def lathe(self, m, prof, M=Matrix(), seg=32, ribs=0, rib_amp=0.0, caps=True):
        """prof: (r, z) list; optional vertical ribs (radius modulation)"""
        n = len(prof); vs = []
        for i in range(seg):
            a = 2 * math.pi * i / seg; k = 1.0 + (rib_amp * abs(math.cos(ribs * a / 2)) if ribs else 0.0)
            vs += [(r * k * math.cos(a), r * k * math.sin(a), z) for r, z in prof]
        fs = []
        for i in range(seg):
            j = (i + 1) % seg
            for q in range(n - 1): fs.append((i * n + q, j * n + q, j * n + q + 1, i * n + q + 1))
        if caps:
            if prof[0][0] > 1e-6: fs.append(tuple(i * n for i in range(seg - 1, -1, -1)))
            if prof[-1][0] > 1e-6: fs.append(tuple(i * n + n - 1 for i in range(seg)))
        self._finish(vs, fs, m, 'z', M)
    def rounded(self, m, w, d, t, rad, M=Matrix(), sag=0.0, cuts=6, grain='y'):
        """soft rounded block (folded cloth): x in [-d/2,d/2], y in [-w/2,w/2], z in [0,t]; the top sags by `sag` in the middle"""
        tb = bmesh.new(); bmesh.ops.create_cube(tb, size=1.0)
        bmesh.ops.subdivide_edges(tb, edges=list(tb.edges), cuts=cuts, use_grid_fill=True)
        half = Vector((d / 2, w / 2, t / 2)); rad = min(rad, 0.49 * t, 0.49 * w, 0.49 * d)
        for v in tb.verts:
            q = Vector((v.co.x * d, v.co.y * w, v.co.z * t))
            inner = Vector(tuple(max(-half[i] + rad, min(half[i] - rad, q[i])) for i in range(3)))
            dv = q - inner
            if dv.length > 1e-9: q = inner + dv.normalized() * rad
            q.z += t / 2
            if sag and q.z > t * 0.5:
                q.z -= sag * (1 - (2 * q.y / w) ** 2) * (1 - (2 * q.x / d) ** 2) * ((q.z - t * 0.5) / (t * 0.5))
            v.co = q
        self._bm_in(tb, m, grain, M)
    def tube(self, m, pts, r, M=Matrix(), seg=8, closed=False, twist=0.0):
        """sweep a circle of radius r along the polyline pts (rope coils, handles, headcaps)"""
        P = [Vector(q) for q in pts]; n = len(P); vs = []
        for i in range(n):
            a_ = P[(i - 1) % n] if (closed or i > 0) else P[i]; b_ = P[(i + 1) % n] if (closed or i < n - 1) else P[i]
            t_ = (b_ - a_).normalized(); up = Vector((0, 0, 1)) if abs(t_.z) < 0.9 else Vector((1, 0, 0))
            u_ = t_.cross(up).normalized(); v_ = t_.cross(u_)
            for k in range(seg):
                ang = 2 * math.pi * k / seg + twist * i
                vs.append(tuple(P[i] + r * (math.cos(ang) * u_ + math.sin(ang) * v_)))
        fs = []
        for i in range(n if closed else n - 1):
            j = (i + 1) % n
            for k in range(seg): fs.append((i * seg + k, i * seg + (k + 1) % seg, j * seg + (k + 1) % seg, j * seg + k))
        if not closed:
            fs.append(tuple(range(seg - 1, -1, -1))); fs.append(tuple((n - 1) * seg + k for k in range(seg)))
        self._finish(vs, fs, m, 'x', M)
    def quad_uv(self, m, vs, M=Matrix()):
        """one quad with a 0..1 UV (for images)"""
        mi = self._mi(m); nv = [self.bm.verts.new(M @ Vector(v)) for v in vs]; f = self.bm.faces.new(nv); f.material_index = mi
        for lp, uv in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): lp[self.uv].uv = uv
    def fold(self, m, w, d, t, M=Matrix(), sag=0.0, segs=8, m_edge=None):
        """folded cloth: crisp rounded fold along the +x front edge (radius t/2), small radius at the back, extruded along y,
        top sagging by `sag` in the middle. x in [-d/2, d/2], y in [-w/2, w/2], z in [0, t]"""
        ro = min(0.003, t * 0.15); rf = min(0.009, t * 0.32); prof = []
        for k in range(4): a = -math.pi / 2 + (math.pi / 2) * k / 3; prof.append((d / 2 - rf + rf * math.cos(a), rf + rf * math.sin(a)))      # front fold, lower bend
        for k in range(4): a = (math.pi / 2) * k / 3; prof.append((d / 2 - rf + rf * math.cos(a), t - rf + rf * math.sin(a)))                  # upper bend (crisp, flat face between)
        for k in range(4): a = math.pi / 2 + (math.pi / 2) * k / 3; prof.append((-d / 2 + ro + ro * math.cos(a), t - ro + ro * math.sin(a)))
        for k in range(4): a = math.pi + (math.pi / 2) * k / 3; prof.append((-d / 2 + ro + ro * math.cos(a), ro + ro * math.sin(a)))
        n = len(prof); vs = []
        for j in range(segs + 1):
            y = -w / 2 + w * j / segs; f_ = 1 - (2 * y / w) ** 2
            for x, z in prof:
                zz = z - (sag * f_ * (z / t) if z > t * 0.5 else 0.0)
                vs.append((x, y * (1 - 0.004 * math.sin(math.pi * z / t)), zz))
        fs = []
        for j in range(segs):
            for i in range(n):
                a_, b_ = j * n + i, j * n + (i + 1) % n; fs.append((a_, b_, b_ + n, a_ + n))
        fs.append(tuple(range(n - 1, -1, -1))); fs.append(tuple(range(segs * n, segs * n + n)))
        if m_edge is None: self._finish(vs, fs, m, 'y', M); return
        front = [f for f in fs if len(f) == 4 and all(vs[i][0] > d / 2 - rf - 1e-6 for i in f)]
        rest = [f for f in fs if f not in front]
        self._finish(vs, rest, m, 'y', M); self._finish(vs, front, m_edge, 'y', M)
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
def _Ry(a): return Matrix.Rotation(a, 4, 'Y')

def _light(name, kind, loc, energy, size=0.02, size_y=None, rot=(0, 0, 0), parent=None):
    ld = bpy.data.lights.new(name, kind); ld.energy = energy; ld.color = (1, 1, 1)
    if hasattr(ld, 'use_temperature'): ld.use_temperature = True; ld.temperature = 2700
    else: ld.color = (1.0, 0.63, 0.32)
    if kind == 'AREA':
        ld.shape = 'RECTANGLE'; ld.size = size; ld.size_y = size_y if size_y else size
    else:
        ld.shadow_soft_size = size
    o = bpy.data.objects.new(name, ld); _coll().objects.link(o); o.location = loc; o.rotation_euler = rot
    if parent: o.parent = parent
    try: o.visible_camera = False; o.visible_glossy = False      # only the glow shows, never the emitter
    except Exception: pass
    return o

def _warm(light_obj, size=None):
    d = light_obj.data
    if hasattr(d, 'use_temperature'): d.use_temperature = True; d.temperature = 2700; d.color = (1, 1, 1)
    if size is not None and hasattr(d, 'shadow_soft_size'): d.shadow_soft_size = size

# ================================================================ scene probing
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
    """wall planes of the passage (west/north/south) and the ceiling underside, sanity-clamped to plan values"""
    cy = (PY0 + PY1) / 2
    def pick(v, default): return v if v is not None and abs(v - default) < 0.06 else default
    hits = {}
    for key, d, axis, default in (('W', (-1, 0, 0), 0, PX0), ('N', (0, 1, 0), 1, PY1), ('S', (0, -1, 0), 1, PY0)):
        vals = []
        for z in (0.5, 1.5, 2.5):
            h = _ray(((PX0 + PX1) / 2 if key == 'W' else -5.0, cy, z), d)
            if h is not None: vals.append(h[axis])
        v = (max(vals) if d[axis] < 0 else min(vals)) if vals else None
        hits[key] = pick(v, default)
    cz = []
    for x, y in ((-5.1, cy - 0.4), (-5.1, cy + 0.4), (-4.9, cy)):
        h = _ray((x, y, 1.5), (0, 0, 1))
        if h is not None: cz.append(h.z)
    hits['C'] = pick(min(cz) if cz else None, CEIL)
    return hits

def _get(n):
    """object lookup that survives v8_wallfix, which rebuilds changed openings as 'v8_wallfix <name>'"""
    return bpy.data.objects.get(n) or bpy.data.objects.get('v8_wallfix ' + n)

def _delete_tree(o, removed):
    for ch in list(o.children): _delete_tree(ch, removed)
    removed.append(o.name); bpy.data.objects.remove(o, do_unlink=True)

# ================================================================ build
PLACED = []          # (kind, x, y, z_bottom) of every free-standing item, for the floating check

def apply(seed=30):
    """defensive entry point: never raises into the integration chain; on error the report carries 'error' + traceback"""
    try:
        return _apply(seed)
    except Exception as e:
        import traceback
        tb = traceback.format_exc(); print('v8_linen: apply failed (chain continues):', e); print(tb)
        return {'package': PKG, 'error': repr(e), 'traceback': tb, 'created': sorted(o.name for o in bpy.data.objects if o.name.startswith(PFX))}

def _apply(seed=30):
    PLACED.clear()
    rep = {'package': PKG, 'removed': [], 'moved': [], 'modified': [], 'created': [], 'warnings': []}
    for o in [o for o in bpy.data.objects if o.name.startswith(PFX)]:
        if o.name in bpy.data.objects: bpy.data.objects.remove(o, do_unlink=True)
    for n in OLD + [OLD_CEIL]:          # the passage wall sconce (#89 / Lamp 17) belongs to v8_lighting (helper B): not touched here
        o = bpy.data.objects.get(n)
        if o: _delete_tree(o, rep['removed'])
    for o in list(bpy.data.objects):
        if o.name not in bpy.data.objects or o.parent is not None: continue
        nm = o.name.lower()
        if 'passage' in nm and ('wardrobe' in nm or 'linen cupboard' in nm):
            _delete_tree(o, rep['removed'])
    bpy.context.view_layer.update()
    W = _probe(); rep['walls'] = {k: round(v, 4) for k, v in W.items()}
    XB = W['W'] + GAP; Y0 = W['S'] + GAP; Y1 = W['N'] - GAP; ZT = W['C'] - 0.0005     # cornice meets the ceiling
    rnd = random.Random(seed)

    # ---- dimensions
    BACK = 0.016; ES = 0.060; UPR = 0.025          # 60 mm end stiles carry the rail's 52 mm wall plates
    DL = 0.560; DU = 0.340
    XL = XB + DL; XU = XB + DU
    PL = 0.100; PLR = 0.050                       # plinth height (level with the 100 mm skirting) / set-back
    BOT = (PL, PL + 0.02); TOP = (0.900, 0.930); LEDGE = (0.930, 0.966)
    FASCIA = ZT - 0.10
    inner0, inner1 = Y0 + ES, Y1 - ES
    PZ = 0.400                                    # ladder-parking zone at the north end (closed panel above, open basket bay below)
    bw = (inner1 - inner0 - PZ - 2 * UPR) / 2
    bays = [(inner0, inner0 + bw), (inner0 + bw + UPR, inner0 + 2 * bw + UPR), (inner1 - PZ, inner1)]   # S, M library bays + parking zone
    lib = bays[:2]
    uprights = [(b[1], b[1] + UPR) for b in bays[:2]]
    SH_T = 0.028; LIP = 0.0
    shelf_bot = [1.330, 1.700, 2.070, 2.440]
    rows = [(LEDGE[1], shelf_bot[0])] + [(shelf_bot[i] + SH_T, shelf_bot[i + 1]) for i in range(3)] + [(shelf_bot[3] + SH_T, FASCIA)]
    rep['dims'] = {'x_back': round(XB, 3), 'x_front_lower': round(XL, 3), 'x_front_library': round(XU, 3),
                   'y': [round(Y0, 3), round(Y1, 3)], 'top': round(ZT, 4), 'ceiling': round(W['C'], 4)}

    teak = mat_teak(); brass = mat_brass()
    shadow = mat_plain('shadow', '#0b0907', 0.9)
    opal = mat_plain('LED opal diffuser', '#e9d3b4', 0.6, emission=0.06)
    puck_lens = mat_plain('puck lens', '#ffd9a8', 0.4, emission=1.2)
    root = bpy.data.objects.new(PFX + 'Linen library (root)', None); _coll().objects.link(root); root.empty_display_size = 0.2

    # ---- carcass
    A = Acc(); bx = A.box
    bx(teak, XB, XB + BACK, Y0, Y1, 0.001, ZT - 0.0005, grain='z', bevel=0)                     # back panel
    bx(shadow, XB + BACK, XL - PLR - 0.018, Y0 + 0.002, Y1 - 0.002, 0.001, PL, grain='y', bevel=0)  # void behind plinth
    bx(teak, XL - PLR - 0.018, XL - PLR, Y0 + 0.001, Y1 - 0.001, 0.001, PL, grain='y')           # recessed teak plinth board
    for ya, yb in ((Y0, Y0 + ES), (Y1 - ES, Y1)):
        bx(teak, XB + BACK, XL, ya, yb, PL, LEDGE[0], grain='z')                                  # lower end stiles
        bx(teak, XB + BACK, XU, ya, yb, LEDGE[1], FASCIA, grain='z')                              # library end stiles
    bx(teak, XB + BACK, XL, inner0, inner1, BOT[0], BOT[1], grain='y')
    bx(teak, XB + BACK, XL, inner0, inner1, TOP[0], TOP[1], grain='y')
    bx(teak, XB + BACK, XL + 0.016, Y0 + 0.002, Y1 - 0.002, LEDGE[0], LEDGE[1], grain='y', bevel=0.009, seg=4)   # ledge, softened nose
    for ya, yb in uprights:
        bx(teak, XB + BACK, XL, ya, yb, BOT[1], TOP[0], grain='z')
        bx(teak, XB + BACK, XU, ya, yb, LEDGE[1], FASCIA, grain='z')
    for b0, b1 in bays:
        bx(teak, XB + BACK, XL - 0.03, b0, b1, 0.500, 0.520, grain='y')                          # linen shelf
    limewash = mat_paint('cream limewash', '#e6dac4')     # linen bays: cream limewash back + sides so the cloth colours read
    for b0, b1 in bays[:2]:
        bx(limewash, XB + BACK, XB + BACK + 0.003, b0 + 0.001, b1 - 0.001, BOT[1] + 0.001, TOP[0] - 0.001, grain='z', bevel=0)
        for ys_ in ((b0 + 0.0005, b0 + 0.0025), (b1 - 0.0025, b1 - 0.0005)):
            bx(limewash, XB + BACK + 0.003, XL - 0.03, ys_[0], ys_[1], BOT[1] + 0.001, 0.4995, grain='z', bevel=0)
            bx(limewash, XB + BACK + 0.003, XL - 0.03, ys_[0], ys_[1], 0.5205, TOP[0] - 0.001, grain='z', bevel=0)
        bx(teak, XL - 0.048, XL - 0.030, b0 + 0.001, b1 - 0.001, 0.480, 0.500, grain='y', bevel=0.002)          # 20 mm lip hiding the shelf strip
        bx(teak, XL - 0.046, XL - 0.028, b0 + 0.001, b1 - 0.001, TOP[0] - 0.020, TOP[0], grain='y', bevel=0.002)  # 20 mm lip under the top
    peacock = mat_paint('peacock petrol eggshell', '#0f5a60')   # true DESIGN petrol (#0b4a63-#0d5068); previews use the 3500 K grade
    for b0, b1 in lib:
        for zb in shelf_bot:      # one solid 28 mm teak shelf with an eased front edge
            bx(teak, XB + BACK, XU - 0.004, b0 + 0.0015, b1 - 0.0015, zb, zb + SH_T, grain='y', bevel=0.005, seg=3)
        bx(peacock, XB + BACK, XB + BACK + 0.003, b0 + 0.001, b1 - 0.001, LEDGE[1] + 0.001, FASCIA - 0.001, grain='z', bevel=0)   # painted back
    # parking zone above the ledge: a closed shaker panel the ladder rests in front of
    z0p, z1p = LEDGE[1] + 0.001, FASCIA - 0.041; p0, p1 = bays[2]; fr = 0.07
    bx(teak, XU - 0.030, XU - 0.020, p0 + 0.001, p1 - 0.001, z0p, z1p, grain='z', bevel=0)
    for ya, yb, za, zb_ in ((p0, p0 + fr, z0p, z1p), (p1 - fr, p1, z0p, z1p)):
        bx(teak, XU - 0.022, XU, ya + 0.0005, yb - 0.0005, za, zb_, grain='z', bevel=0.003)
    for za, zb_ in ((z0p, z0p + fr), (z1p - fr, z1p), ((z0p + z1p) / 2 - 0.035, (z0p + z1p) / 2 + 0.035)):
        bx(teak, XU - 0.022, XU, p0 + fr - 0.001, p1 - fr + 0.001, za, zb_, grain='y', bevel=0.003)
    z0q, z1q = BOT[1] + 0.001, TOP[0] - 0.001                                                     # lower parking zone: fixed panel, no door
    bx(teak, XL - 0.030, XL - 0.020, p0 + 0.001, p1 - 0.001, z0q, z1q, grain='z', bevel=0)
    for ya, yb in ((p0, p0 + fr), (p1 - fr, p1)):
        bx(teak, XL - 0.022, XL, ya + 0.0005, yb - 0.0005, z0q, z1q, grain='z', bevel=0.003)
    for za, zb_ in ((z0q, z0q + fr), (z1q - fr, z1q)):
        bx(teak, XL - 0.022, XL, p0 + fr - 0.001, p1 - fr + 0.001, za, zb_, grain='y', bevel=0.003)
    bx(teak, XB + BACK, XU, Y0 + 0.001, Y1 - 0.001, FASCIA, ZT - 0.0005, grain='y')              # fascia box
    bx(teak, XU - 0.018, XU + 0.003, Y0 + 0.001, Y1 - 0.001, FASCIA - 0.040, FASCIA + 0.001, grain='y', bevel=0.004)   # 40 mm downstand, 3 mm proud
    # LED: each library shelf carries a 28 mm teak lip at its front; the strip sits a further 20 mm back (95 mm behind the front) above an
    # opal diffuser, so no source or hot line shows from below. Emitters are invisible to camera / glossy rays. Washes on alternate rows only.
    opal_d = mat_opal('LED opal strip diffuser', '#f2e6d2')
    for b0, b1 in lib:
        for zb in shelf_bot:
            bx(teak, XU - 0.022, XU - 0.004, b0 + 0.0015, b1 - 0.0015, zb - LED_LIP, zb + 0.0005, grain='y', bevel=0.003)          # 28 mm lip
            bx(teak, XU - 0.117, XU - 0.115, b0 + 0.004, b1 - 0.004, zb - 0.016, zb + 0.0005, grain='y', bevel=0)                  # channel back
    led_lights = []
    for li, zb in enumerate(shelf_bot + [FASCIA]):
        for bi, (b0, b1) in enumerate(lib):
            if li == 4:      # top bay: a dim strip behind the 40 mm downstand aimed forward at the book fronts, off the petrol back
                lo_ = _light(PFX + 'shelf fill %d-%d' % (li, bi), 'AREA', (XU - 0.040, (b0 + b1) / 2, zb - 0.030), 0.7 * LED_SCALE * 0.5 * 1.15,
                             size=0.012, size_y=b1 - b0 - 0.06, rot=(0, math.radians(-30), 0), parent=root)
            elif li in (1, 3):   # faint fill so these rows read deep petrol, not black
                lo_ = _light(PFX + 'shelf fill %d-%d' % (li, bi), 'AREA', (XU - 0.095, (b0 + b1) / 2, zb - 0.018), 0.7 * LED_SCALE * 1.15,
                             size=0.012, size_y=b1 - b0 - 0.06, rot=(0, math.radians(30), 0), parent=root)
            else:
                lo_ = _light(PFX + 'shelf LED %d-%d' % (li, bi), 'AREA', (XU - 0.095, (b0 + b1) / 2, zb - 0.018), 0.29 * LED_SCALE,
                             size=0.012, size_y=b1 - b0 - 0.06, rot=(0, math.radians(30), 0), parent=root)
            try: lo_.data.spread = math.radians(60)     # narrow beam: never grazes the shelf underside behind the lip
            except Exception: pass
            led_lights.append(lo_)
    # weak bay fill for the two lower library rows: a soft panel just inside each shelf front facing the petrol back, so the lower
    # bays sit at V0.15-0.25 instead of crushing to navy (invisible to camera / glossy)
    bay_fills = []
    for bi, (b0, b1) in enumerate(lib):
        for ri, (za, zb_) in enumerate(rows):     # every row, equal power; behind the books, 45 mm off the back, light-linked to the carcass only (no book hot spots)
            bay_fills.append(_light(PFX + 'bay fill %d-%d' % (ri, bi), 'AREA', (XB + BACK + 0.048, (b0 + b1) / 2, (za + zb_) / 2), BAY_FILL_W,
                   size=(zb_ - za) * 0.8, size_y=b1 - b0 - 0.04, rot=(0, math.radians(90), 0), parent=root))
    # cornice meeting the ceiling (profile in x/z, extruded along y)
    prof = [(XU - 0.001, -(ZT - 0.075)), (XU + 0.008, -(ZT - 0.075)), (XU + 0.013, -(ZT - 0.062)), (XU + 0.024, -(ZT - 0.040)),
            (XU + 0.032, -(ZT - 0.018)), (XU + 0.034, -(ZT - 0.006)), (XU + 0.034, -ZT), (XU - 0.001, -ZT)]
    A.prism(teak, prof, Y0 + 0.001, Y1 - 0.001, grain='z', M=_Rx(-math.pi / 2))
    carc = A.build(PFX + 'carcass', smooth_angle=35, parent=root)
    try:
        rcb = bpy.data.collections.get(PFX + 'bay fill receivers') or bpy.data.collections.new(PFX + 'bay fill receivers')
        for o_ in list(rcb.objects): rcb.objects.unlink(o_)
        rcb.objects.link(carc)
        for lf_ in bay_fills:
            lf_.light_linking.receiver_collection = rcb
            if hasattr(lf_.data, 'use_temperature'): lf_.data.use_temperature = False
            lf_.data.color = (0.90, 0.90, 0.86)     # neutral bounce: between the warm teak and the petrol back
    except Exception as e: rep['warnings'].append('bay fill linking: %s' % e)

    # ---- doors (inset shaker); middle door ajar
    knob_side = ['N', 'S']          # knobs mirrored on the meeting stiles (door M hinged north; its leaf clears the parked ladder at 90 deg)
    door_open = math.radians(50)
    for i, (b0, b1) in enumerate(bays[:2]):      # the parking zone below the ladder is an open basket bay
        y0d, y1d = b0 + 0.003, b1 - 0.003; z0d, z1d = BOT[1] + 0.003, TOP[0] - 0.003; T = 0.022
        Dd = Acc(); w = y1d - y0d; h = z1d - z0d; fr = 0.065
        Dd.box(teak, 0, T, 0, fr, 0, h, grain='z', bevel=0.003)
        Dd.box(teak, 0, T, w - fr, w, 0, h, grain='z', bevel=0.003)
        Dd.box(teak, 0, T, fr - 0.001, w - fr + 0.001, 0, fr + 0.01, grain='y', bevel=0.003)
        Dd.box(teak, 0, T, fr - 0.001, w - fr + 0.001, h - fr, h, grain='y', bevel=0.003)
        rc = random.Random(seed * 31 + i)
        crown_i = mat_crown(teak, PFX + 'old teak crown %s' % 'SMN'[i], yc=w / 2 + rc.uniform(-0.045, 0.045), phase=rc.uniform(0, 6.28),
                             a=rc.uniform(15.0, 30.0), period=rc.uniform(0.045, 0.068))   # every leaf differs   # random grain offset per door
        Dd.box(crown_i, 0.004, T - 0.008, fr - 0.002, w - fr + 0.002, fr + 0.008, h - fr + 0.002, grain='z', bevel=0.005)
        kz = h - 0.09; ky = (w - 0.045) if knob_side[i] == 'N' else 0.045
        Dd.cyl(brass, 0.007, 0, 0.020, M=_T(T, ky, kz) @ _Ry(math.pi / 2), seg=16)
        Dd.lathe(brass, [(0.0, 0.018), (0.012, 0.019), (0.017, 0.026), (0.016, 0.033), (0.010, 0.037), (0.0, 0.0375)],
                 M=_T(T, ky, kz) @ _Ry(math.pi / 2), seg=24)
        hinge_y = y0d if knob_side[i] == 'N' else y1d
        Mw = _T(XL - T, y0d, z0d)
        if i == 1:
            piv = Vector((XL, y1d, 0)); Mw = _T(piv.x, piv.y, 0) @ _Rz(door_open) @ _T(-piv.x, -piv.y, 0) @ Mw
        dv = teak.copy(); dv.name = PFX + 'old teak door %s' % 'SMN'[i]
        for nd in dv.node_tree.nodes:
            if nd.type == 'HUE_SAT': nd.inputs['Hue'].default_value += (-0.008, 0.008)[i % 2]; nd.inputs['Saturation'].default_value *= (0.96, 1.04)[i % 2]
            if nd.type == 'VECTOR_MATH' and nd.operation == 'MULTIPLY': nd.inputs[1].default_value[1] *= (0.82, 1.21)[i % 2]
            if nd.type == 'TEX_NOISE': nd.noise_dimensions = '4D'; nd.inputs['W'].default_value = 3.7 + 5.1 * i
            if nd.type == 'TEX_WAVE': nd.inputs['Phase Offset'].default_value = 1.3 + 2.2 * i
        for k_, mm_ in enumerate(Dd.mats):
            if mm_ == teak: Dd.mats[k_] = dv
        o = Dd.build(PFX + 'door %s' % 'SMN'[i], smooth_angle=35, parent=root); o.matrix_world = Mw
        H = Acc()
        for hz in (0.08, h - 0.14):
            H.cyl(brass, 0.0055, hz, hz + 0.06, M=_T(XL, hinge_y, z0d), seg=12)
        H.build(PFX + 'hinges %s' % 'SMN'[i], smooth_angle=60, parent=root)

    # concealed 2700 K strips behind the 20 mm lips, aimed down and back at the stacks (emitters invisible to camera / glossy)
    for bi, (b0, b1) in enumerate(bays[:2]):
        for tag, zs in (('shelf', 0.478), ('top', TOP[0] - 0.022)):
            ls_ = _light(PFX + 'cupboard strip %s %d' % (tag, bi), 'AREA', (XL - 0.058, (b0 + b1) / 2, zs), STRIP_W * (STRIP_LOW if tag == 'shelf' else STRIP_TOP),
                         size=0.012, size_y=b1 - b0 - 0.04, rot=(0, math.radians(35), 0), parent=root)
            try: ls_.data.spread = math.radians(100)
            except Exception: pass
    # small warm fill in front of the lower doors so the antique-brass knobs read (invisible to camera / glossy)
    _light(PFX + 'knob fill', 'POINT', (XL + 0.22, (bays[0][1] + bays[1][0]) / 2, TOP[0] - 0.02), 0.6, size=0.05, parent=root)

    # ---- inside the ajar bay: pucks, linens, ribbon stack, basket
    b0, b1 = bays[1]; cyb = (b0 + b1) / 2
    Pk = Acc(); pucks = []
    for tag, zt_, yy in (('M top', TOP[0], cyb), ('M shelf', 0.500, cyb)):
        Pk.cyl(brass, 0.026, zt_ - 0.008, zt_ - 0.0002, M=_T(XB + 0.30, yy, 0), seg=24, bevel=0.002)
        Pk.cyl(puck_lens, 0.020, zt_ - 0.0095, zt_ - 0.0079, M=_T(XB + 0.30, yy, 0), seg=24)
        pucks.append(_light(PFX + 'cupboard puck %s' % tag, 'POINT', (XB + 0.30, yy, zt_ - 0.014), 0.45, size=0.02, parent=root))
    Pk.build(PFX + 'cupboard pucks', smooth_angle=50, parent=root)
    def terry(name, hexc): return mat_cotton(name, hexc)
    terry_sand = mat_cotton('terry towel sand', '#d2bc93', terry=True); terry_white = mat_cotton('terry towel white', '#e2dccf', terry=True)
    white = terry('linen white', '#f1ece2'); cream = terry('linen cream', '#e6dac0')
    indigo = mat_cotton('waffle indigo', '#2d3f6b')
    saffron = mat_plain('saffron cotton towel', '#d08a1e', 0.9, bump=0.18, bump_scale=900)   # true saffron h36 S0.75, weave bump
    oat = mat_cotton('waffle oatmeal', '#d8ccb4')
    bagru = mat_image('bagru hand-block print', bagru_tile(), scale=1.0 / 0.075); bagru_edge = mat_image('bagru border', bagru_border(), scale=1.0 / 0.040)
    saffron_rib = mat_plain('ribbon saffron cotton', '#d6a31c', 0.6, bump=0.15, bump_scale=1800)
    rust = mat_cotton('cotton rust', '#a4502e')
    sand = mat_cotton('cotton sand', '#d2bc93')
    ribbon = mat_plain('ribbon ochre', '#b07a2a', 0.55, bump=0.1, bump_scale=2000)
    jute = mat_rope('seagrass rope coil', '#b89a6a')
    Ln = Acc(); Tw = Acc()          # Tw: terry towels, kept out of the linen face fill
    def stack(sy0, sy1, zbase, mats, xc=XB + 0.30, tie=False, tmin=0.015, tmax=0.035, depth=0.33, tie_mat=None, fan=0.0, edge=None, soft=False, acc=None, top_fwd=0.0):
        """folded cloth stack: tight 3-5 mm fold radius facing out, 1-2 mm sag, per-layer offsets 3-8 mm and 1-2 deg rotation;
        fan > 0 pushes each higher layer that much further forward; tie='band' adds one loose cotton band over the top and down front/back"""
        A_ = acc or Ln
        z = zbase + (0.0022 if tie else 0.0005); w = sy1 - sy0 - 0.010; fronts, backs = [], []
        for k, m in enumerate(mats):
            t = rnd.uniform(tmin, tmax); dy = rnd.uniform(-0.008, 0.008); dx = rnd.choice([-1, 1]) * rnd.uniform(0.004, 0.010) + fan * k
            if tie or tmax < 0.01: dy = rnd.choice([-1, 1]) * rnd.uniform(0.003, 0.004); dx = rnd.choice([-1, 1]) * rnd.uniform(0.003, 0.004); rz = math.radians(rnd.choice([-1, 1]) * rnd.uniform(1.0, 2.0))   # thin cloths: 3-4 mm offsets, 1-2 deg yaw
            if (fan or tie) and k == len(mats) - 1: dx += 0.012            # top item fanned 12 mm forward so the border shows
            if top_fwd and k == len(mats) - 1: dx += top_fwd
            wk = w * rnd.uniform(0.92, 1.0); dk = depth * rnd.uniform(0.93, 1.0); rz = math.radians(rnd.choice([-1, 1]) * rnd.uniform(1.2, 2.8))
            cx, cy = xc + dx, (sy0 + sy1) / 2 + dy
            sag = 0.0015 if (tie and k == len(mats) - 1) else rnd.uniform(0.002, 0.004)
            comp = 1.0 - 0.15 * (1 - k / max(1, len(mats) - 1)); t = t * comp                       # lower items compressed ~15%
            if soft:     # soft folded waffle item: all top edges rounded 9 mm, top sags, two separated cloth layers at the open back edge
                A_.rounded(m, wk, dk - 0.012, t, rad=min(0.008, t * 0.49), M=_T(cx + 0.006, cy, z) @ _Rz(rz), sag=min(sag, t * 0.3), cuts=8)
                for j, (zz, th) in enumerate(((0.0, t * 0.46), (t * 0.54, t * 0.44))):
                    A_.rounded(m, wk - 0.004 - 0.004 * j, 0.03, th, rad=th * 0.45, M=_T(cx - dk / 2 + 0.012 - 0.003 * j, cy, z + zz) @ _Rz(rz), cuts=4)
            else:
                A_.fold(m, wk, dk, t, M=_T(cx, cy, z) @ _Rz(rz), sag=sag, m_edge=edge)
                A_.fold(m, wk - 0.006, 0.05, t * 0.42, M=_T(cx - dk / 2 + 0.024, cy, z + t * 0.29) @ _Rz(rz), sag=0.0)   # open double edge at the back
            if soft and top_fwd and k == len(mats) - 1:     # soft 9 mm drape of the top napkin over the front edge
                A_.rounded(m, wk - 0.004, 0.006, 0.009 + t, rad=0.0028, M=_T(cx + (dk - 0.012) / 2 + 0.006 + 0.002, cy, z - 0.009) @ _Rz(rz), cuts=4)
            PLACED.append(('linen', cx - dk * 0.3, cy, z)); z += t + (0.001 if tmax < 0.01 else 0.0006)   # 1 mm shadow gap between thin napkins
            fronts.append(cx + dk / 2 + abs(math.sin(rz)) * wk / 2); backs.append(cx - dk / 2 - abs(math.sin(rz)) * wk / 2)
        if tie:   # one saffron cotton band as a closed loop, tight to the stack (top, front, bottom, back), slightly askew
            cy = (sy0 + sy1) / 2 + 0.02; zt_ = z - 0.0006; xf, xb_ = max(fronts[:-1]) + 0.0004, min(backs) - 0.0004; tb = 0.0015
            cxm = (xf + xb_) / 2; Mb = _T(cxm, cy, 0) @ _Rz(math.radians(3)) @ _T(-cxm, -cy, 0)
            tm = tie_mat or ribbon; TW_ = 0.004     # 8 mm cloth tie, 1.5 mm thick
            A_.box(tm, xb_ - tb, xf + tb, cy - TW_, cy + TW_, zt_ + 0.0002, zt_ + 0.0002 + tb, grain='x', M=Mb, bevel=0.0007)
            A_.box(tm, xb_ - tb, xf + tb, cy - TW_, cy + TW_, zbase + 0.0005, zbase + 0.0005 + tb, grain='x', M=Mb, bevel=0.0007)   # under the stack
            A_.box(tm, xf, xf + tb, cy - TW_, cy + TW_, zbase + 0.0005, zt_ + 0.0002 + tb, grain='z', M=Mb, bevel=0.0007)
            A_.box(tm, xb_ - tb, xb_, cy - TW_, cy + TW_, zbase + 0.0005, zt_ + 0.0002 + tb, grain='z', M=Mb, bevel=0.0007)
        return z
    sw = 0.205
    # bay M (behind the ajar door): sand-stripe + white towels below; ribbon-tied cream/white set + indigo set above
    # bay M (behind the ajar door): jute basket of rolled towels + sand-stripe set below;
    # a saffron-tied stack of hand-block Bagru napkins (front, south) + a saffron / rust / cream set above
    bx0, bx1 = b1 - 0.012 - 0.235, b1 - 0.012; bcx = XB + 0.31; bd = 0.36; bh = 0.20; z0b = BOT[1] + 0.0005; wt = 0.011
    Ln.box(jute, bcx - bd / 2 + 0.004, bcx + bd / 2 - 0.004, bx0 + 0.004, bx1 - 0.004, z0b, z0b + wt, grain='x', bevel=0.004)   # coiled base
    rc_ = wt / 2; cr_ = 0.028                         # coil radius / plan corner radius
    def rrect(hx, hy, rad, nc=6):
        pts_ = []
        for cx_, cy_, a0 in ((hx - rad, hy - rad, 0), (-hx + rad, hy - rad, 90), (-hx + rad, -hy + rad, 180), (hx - rad, -hy + rad, 270)):
            pts_ += [(cx_ + rad * math.cos(math.radians(a0 + 90 * k / nc)), cy_ + rad * math.sin(math.radians(a0 + 90 * k / nc))) for k in range(nc + 1)]
        return pts_
    ring = rrect(bd / 2 - rc_, (bx1 - bx0) / 2 - rc_, cr_)
    ycb = (bx0 + bx1) / 2; nring = int((bh - wt) / (2 * rc_ * 0.92))
    for k in range(nring):
        zk = z0b + wt + rc_ + k * 2 * rc_ * 0.92
        Ln.tube(jute, [(bcx + x_, ycb + y_, zk) for x_, y_ in ring], rc_, seg=8, closed=True, twist=0.9)
    ztop = z0b + wt + rc_ + (nring - 1) * 2 * rc_ * 0.92
    for sx in (1, -1):                                 # twisted rope handles on the long faces, hanging in a soft U
        xh = bcx + sx * (bd / 2 + 0.004)
        Ln.tube(jute, [(xh + sx * 0.010 * math.sin(math.pi * k / 12), ycb + 0.048 * math.cos(math.pi * k / 12), ztop - 0.004 - 0.026 * math.sin(math.pi * k / 12)) for k in range(13)],
                0.0045, seg=8, twist=1.3)
    PLACED.append(('basket', bcx, (bx0 + bx1) / 2, z0b))
    rr = (bx1 - bx0 - 2 * wt) / 6 - 0.002     # rolls clear the coils
    for k in range(3):
        yc = bx0 + wt + rr + 0.004 + k * (2 * rr + 0.001)
        Tw.lathe([terry_white, terry_sand, terry_white][k], [(0.0, -0.14), (rr * 0.75, -0.14), (rr * 0.97, -0.125), (rr, -0.10), (rr, 0.10), (rr * 0.97, 0.125), (rr * 0.75, 0.14), (0.0, 0.14)],
                 M=_T(bcx, yc, z0b + wt + rr * 1.06 + 0.0005) @ _Ry(math.pi / 2) @ _Rz(rnd.uniform(0, 3)), seg=36, ribs=14, rib_amp=0.06)   # fluffy rolled towel
        PLACED.append(('rolled towel', bcx, yc, z0b + wt + 0.0005))
    stack(b0 + 0.012, b0 + 0.012 + sw - 0.012, BOT[1], [terry_sand, terry_white, terry_sand, terry_white, terry_sand], tmin=0.034, tmax=0.042, fan=0.003, acc=Tw)
    stack(b1 - 0.014 - 0.20, b1 - 0.014, 0.520, [bagru] * 6, tie=False, tmin=0.0045, tmax=0.0055, depth=0.22, xc=XB + 0.40, tie_mat=saffron_rib, soft=True, top_fwd=0.014,
          fan=0.0, edge=bagru_edge)   # top napkin 14 mm forward + front drape (top_fwd)
    zt_w = stack(b0 + 0.012, b0 + 0.012 + sw, 0.520, [oat, indigo, oat], tmin=0.032, tmax=0.040, soft=True)
    stack(b0 + 0.012, b0 + 0.012 + sw, zt_w - 0.0004, [saffron] * 3, tmin=0.0055, tmax=0.0065, soft=True, top_fwd=0.006)   # soft front drape   # saffron towel folded in thirds   # waffle cotton in linen tones
    Ln.build(PFX + 'folded linens', smooth_angle=50, parent=root)
    Tw.build(PFX + 'terry towels', smooth_angle=50, parent=root)
    # the folded fronts face the open door, 45 mm from the door plane, so the cupboard strips only graze them: a soft area fill in front
    # of the open bay stands in for passage light through the door; light-linked to the folded linens only, invisible to camera/glossy
    try:
        lin_o = bpy.data.objects.get(PFX + 'folded linens')
        rc_ = bpy.data.collections.get(PFX + 'linen fill receivers') or bpy.data.collections.new(PFX + 'linen fill receivers')
        for o_ in list(rc_.objects): rc_.objects.unlink(o_)
        if lin_o: rc_.objects.link(lin_o)
        ff = _light(PFX + 'linen face fill', 'AREA', (XL + 0.40, (b0 + b1) / 2, 0.62), FACE_FILL_W, size=0.30, size_y=0.40,
                    rot=(0, math.pi / 2, 0), parent=root)
        ff.light_linking.receiver_collection = rc_
    except Exception as e: rep['warnings'].append('linen face fill: %s' % e)

    # ---- books
    cloth_cols = ['#8c2e14', '#8a3018', '#7e2c14', '#c98f26', '#d6a31c', '#cf9a22', '#0e2560', '#10296a', '#0c2258', '#e8dcc4', '#b89a6a']   # deep rust (S>=0.8) / saffron / indigo / cream / sand
    cloths = [mat_plain('book cloth ' + c.lstrip('#'), c, 0.65 if c in ('#0e2560', '#10296a', '#0c2258') else 0.8, bump=0.35, bump_scale=1400, detail=2) for c in cloth_cols]
    leathers = [mat_plain('book leather ' + c.lstrip('#'), c, 0.7, bump=0.28, bump_scale=160, detail=6) for c in ('#5a2a1e', '#4a2416', '#3a2418', '#5c2414')]   # deep, matte (no coral sheen)
    def fade(c):     # sun-faded toward old paper tan (never pink)
        r_, g_, b_ = [int(c[i:i + 2], 16) for i in (1, 3, 5)]
        return '#%02x%02x%02x' % tuple(int(min(255, v * 0.6 + t * 0.4)) for v, t in zip((r_, g_, b_), (0xc4, 0xa8, 0x7c)))
    faded = [mat_plain('book faded ' + fade(c).lstrip('#'), fade(c), 0.85, bump=0.18, bump_scale=1400, detail=2) for c in ('#c98f26', '#d6a31c')]   # faded saffron only (faded rust / kraft read pink)
    pages = mat_plain('book pages', '#e2d6bd', 0.9, bump=0.35, bump_scale=2200)
    pagesv = [pages, mat_plain('book pages ivory', '#d8ccb0', 0.9, bump=0.35, bump_scale=2200), mat_plain('book pages aged', '#c9b996', 0.9, bump=0.4, bump_scale=2200),
              mat_plain('book pages grey', '#cfc9bb', 0.9, bump=0.35, bump_scale=2200)]
    label = mat_plain('book label cream', '#e3d8bd', 0.7)
    lab_black = mat_plain('book label black', '#1d1915', 0.55)
    gilt = brass
    def pick_cover():
        r = rnd.random()
        if r < 0.16: return rnd.choice(leathers)
        if r < 0.36: return rnd.choice(faded)
        return rnd.choice(cloths)
    clusters = [[mat_plain('book cloth ' + c.lstrip('#'), c, 0.8, bump=0.35, bump_scale=1400, detail=2) for c in fam]
                for fam in (('#d6a31c', '#c4901a', '#e2b846'), ('#8c2e14', '#8a3018', '#7e2c14'), ('#0e2560', '#10296a', '#0c2258'))]
    Bk = Acc(); LBL = {'prev': None}
    def worn(m0):
        mw = bpy.data.materials.get(m0.name + ' worn')
        if mw: return mw
        mw = m0.copy(); mw.name = m0.name + ' worn'; nt = mw.node_tree; p = _P(mw); base = tuple(p.inputs['Base Color'].default_value)
        ao = nt.nodes.new('ShaderNodeAmbientOcclusion'); ao.inside = True; ao.inputs['Distance'].default_value = 0.006; ao.samples = 6
        inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; nt.links.new(ao.outputs['AO'], inv.inputs[1])
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; nt.links.new(inv.outputs[0], mx.inputs[0])
        mx.inputs[6].default_value = base; mx.inputs[7].default_value = tuple(min(1.0, c * 2.4 + 0.12) for c in base[:3]) + (1,)
        nt.links.new(mx.outputs[2], p.inputs['Base Color']); return mw

    def book(y, z, t, h, d, m, xfront, lean=0.0, flat=False, paper=False):
        """spine faces +X at xfront; y = south face (or the south end for a flat book whose length is h along y)"""
        sb = 0.0008 if paper else min(0.010, max(0.005, t * 0.34)); c = 0.0006 if paper else min(0.0028, t * 0.12); n = 9      # clearly rounded back
        outer = [(-d, 0.0), (-sb, 0.0)] + [(-sb + sb * math.sin(math.pi * k / n), t / 2 - (t / 2) * math.cos(math.pi * k / n)) for k in range(1, n)] + [(-sb, t), (-d, t)]
        # inner arc runs from y = t-c back to y = c
        inner = [(-d, t - c), (-sb, t - c)] + [(-sb + (sb - c * 0.7) * math.sin(math.pi * k / n), t / 2 - (t / 2 - c) * math.cos(math.pi * k / n)) for k in range(n - 1, 0, -1)] + [(-sb, c), (-d, c)]
        poly = outer + inner
        if flat: M = _T(xfront, y + h, z) @ _Rx(math.pi / 2)
        else: M = _T(xfront, y, z) @ _Rx(lean)
        bc_ = tuple(_P(m).inputs['Base Color'].default_value)[:3] if m.node_tree else (0, 0, 0)
        if not paper and rnd.random() < 0.2 and bc_[1] > 0.6 * bc_[0] and bc_[2] <= bc_[0]: m = worn(m)      # edge wear only on saffron / sand / cream (worn rust reads coral, worn indigo lilac)
        Bk.prism(m, poly, 0.0, h, grain='z', M=M, bevel=0.0 if paper else 0.0011)
        Bk.box(rnd.choice(pagesv), -d + 0.003, -sb - 0.0004, c + 0.0002, t - c - 0.0002, 0.0035, h - 0.0035, grain='z', M=M, bevel=0)
        if not paper:     # headcaps: the spine cloth rolled over at head and tail
            for zz in (0.0018, h - 0.0018):
                rh = min(0.0017, 0.08 * t); zc = rh + 0.0003 if zz < h / 2 else h - rh - 0.0003
                arc_ = [(-sb + sb * math.sin(math.pi * k / 10), t / 2 - (t / 2) * math.cos(math.pi * k / 10), zc) for k in range(2, 9)]
                Bk.tube(m, arc_, rh, M=M, seg=8)
        # spine decoration: ~40% plain; otherwise twin gilt rules, a top band, a mid band, a black leather title block or a small
        # cream label, at varied heights and sizes -- never the same type on two neighbouring books
        def band(mat_, z0_, hh, inset=0.22):
            Bk.box(mat_, -sb * 0.3, 0.0004, t * inset, t * (1 - inset), z0_, min(h - 0.004, z0_ + hh), grain='y', M=M, bevel=0)
        kinds = ['none'] * 8 + ['rules'] * 4 + ['top'] * 3 + ['mid'] * 3 + ['black'] * 1 + ['cream'] * 1
        if LBL.get('cluster'): kinds = ['none'] * 2 + ['rules'] * 4 + ['top'] * 3 + ['mid'] * 3 + ['black'] * 1 + ['cream'] * 1
        kind = 'none' if paper else rnd.choice(kinds)
        while kind != 'none' and kind in (LBL['prev'], LBL.get('prev2')): kind = rnd.choice(kinds)
        LBL['prev2'] = LBL['prev']; LBL['prev'] = kind
        if kind == 'rules':
            zt0 = rnd.uniform(0.82, 0.94) * h; band(gilt, zt0, 0.0016); band(gilt, zt0 + rnd.uniform(0.004, 0.010), 0.0016)
            if rnd.random() < 0.5: zb0 = rnd.uniform(0.04, 0.10) * h; band(gilt, zb0, 0.0016); band(gilt, zb0 + rnd.uniform(0.004, 0.008), 0.0016)
        elif kind == 'top': band(gilt, rnd.uniform(0.78, 0.92) * h, rnd.uniform(0.003, 0.009))
        elif kind == 'mid': band(gilt, rnd.uniform(0.35, 0.62) * h, rnd.uniform(0.002, 0.006), inset=0.12)
        elif kind == 'black': band(lab_black, rnd.uniform(0.60, 0.86) * h, rnd.uniform(0.022, 0.045), inset=rnd.uniform(0.10, 0.2))
        elif kind == 'cream' and t > 0.02: band(label, rnd.uniform(0.45, 0.80) * h, rnd.uniform(0.012, 0.024), inset=rnd.uniform(0.15, 0.28))
        if flat: PLACED.append(('book flat', xfront - d / 2, y + h / 2, z))
        else: PLACED.append(('book', xfront - d / 2, y + (0.002 if lean else t / 2), z))

    Dc = Acc()   # shelf decor
    terracotta = mat_plain('terracotta', '#b0603a', 0.85, bump=0.25, bump_scale=300)
    leaf_a = mat_plain('pothos leaf', '#3d6a2c', 0.45, bump=0.08, bump_scale=200)
    leaf_b = mat_plain('pothos leaf light', '#5d8a3a', 0.45, bump=0.08, bump_scale=200)
    stem_m = mat_plain('pothos stem', '#4f6b2a', 0.6)
    soil = mat_plain('potting soil', '#2b2018', 0.95, bump=0.4, bump_scale=400)
    frame_m = mat_teak(); photo_m = mat_image('sepia photo', sepia_photo()); pane_m = mat_glass_pane(); mat_cream = mat_plain('mount cream', '#eadfc6', 0.8)
    counts = {'lidded box': 0}

    def bookend(y, z, xf, side, style=0):
        """heavy cast-brass bookend, three different designs (one pair of each in the flat); side=+1: books to the north of it.
        occupies 0.058 in y. returns y after it"""
        x0 = xf - 0.115; slab = 0.014; base = 0.058
        ys0 = (y + base - slab) if side > 0 else y; yb0 = y
        if style == 0:     # stepped block with a turned finial
            Dc.box(brass, x0, x0 + 0.10, yb0, yb0 + base, z + 0.0005, z + 0.0125, grain='x', bevel=0.003)
            Dc.box(brass, x0 + 0.004, x0 + 0.096, ys0, ys0 + slab, z + 0.0125, z + 0.150, grain='z', bevel=0.003)
            Dc.box(brass, x0 + 0.012, x0 + 0.088, ys0 - 0.002, ys0 + slab + 0.002, z + 0.150, z + 0.160, grain='z', bevel=0.003)
            Dc.lathe(brass, [(0.0, 0.0), (0.012, 0.0), (0.016, 0.008), (0.012, 0.018), (0.005, 0.022), (0.009, 0.027), (0.0, 0.034)],
                     M=_T(x0 + 0.05, ys0 + slab / 2, z + 0.160), seg=20)
        elif style == 1:   # half-moon disc on a low plinth
            Dc.box(brass, x0 + 0.005, x0 + 0.095, yb0, yb0 + base, z + 0.0005, z + 0.010, grain='x', bevel=0.003)
            R = 0.062; cx, cz = x0 + 0.05, z + 0.010
            pts = [(cx + R * math.cos(math.pi * k / 24), -(cz + R * 1.6 * math.sin(math.pi * k / 24))) for k in range(25)]
            Dc.prism(brass, pts, ys0, ys0 + slab, grain='z', M=_Rx(-math.pi / 2), bevel=0.0025)
        else:              # turned column on a square plinth
            Dc.box(brass, x0 + 0.02, x0 + 0.08, yb0, yb0 + base, z + 0.0005, z + 0.016, grain='x', bevel=0.003)
            Dc.lathe(brass, [(0.0, 0.0), (0.024, 0.0), (0.024, 0.010), (0.016, 0.018), (0.014, 0.060), (0.019, 0.085), (0.013, 0.120),
                             (0.018, 0.135), (0.018, 0.142), (0.008, 0.150), (0.012, 0.158), (0.0, 0.166)],
                     M=_T(x0 + 0.05, yb0 + base / 2, z + 0.016), seg=32)
        PLACED.append(('bookend', x0 + 0.05, yb0 + base / 2, z + 0.0005))
        return y + base + 0.012

    def bowl(y, z, x):
        prof = [(0.0, 0.0), (0.035, 0.0), (0.040, 0.004), (0.060, 0.020), (0.074, 0.040), (0.080, 0.052), (0.079, 0.056),
                (0.074, 0.054), (0.068, 0.040), (0.054, 0.022), (0.030, 0.009), (0.0, 0.008)]
        Dc.lathe(brass, prof, M=_T(x, y, z + 0.0005), seg=48, caps=False); PLACED.append(('brass bowl', x + 0.05, y, z + 0.0005))
        return 0.08

    def lidded_box(y, z, x):
        if counts['lidded box'] >= 1: return
        counts['lidded box'] += 1
        Dc.box(brass, x - 0.045, x + 0.045, y - 0.035, y + 0.035, z + 0.0005, z + 0.038, grain='x', bevel=0.004)
        Dc.box(brass, x - 0.048, x + 0.048, y - 0.038, y + 0.038, z + 0.0385, z + 0.048, grain='x', bevel=0.004)
        Dc.lathe(brass, [(0.0, 0.048), (0.008, 0.048), (0.006, 0.056), (0.009, 0.062), (0.0, 0.066)], M=_T(x, y, z + 0.0005), seg=16)
        PLACED.append(('lidded brass box', x, y, z + 0.0005))

    def terra(y, z, x):
        prof = [(0.0, 0.0), (0.032, 0.0), (0.040, 0.008), (0.056, 0.050), (0.058, 0.080), (0.046, 0.125), (0.026, 0.160), (0.022, 0.178),
                (0.030, 0.190), (0.032, 0.196), (0.026, 0.197), (0.018, 0.185), (0.0, 0.180)]
        Dc.lathe(terracotta, prof, M=_T(x, y, z + 0.0005), seg=40); PLACED.append(('terracotta vase', x, y, z + 0.0005))

    def plant(y, z, x, shelf_front, hang_to, ylo, yhi):
        """terracotta pot with a trailing pothos draping over the shelf front"""
        prof = [(0.0, 0.0), (0.040, 0.0), (0.044, 0.006), (0.055, 0.090), (0.060, 0.095), (0.060, 0.105), (0.052, 0.105), (0.050, 0.098), (0.0, 0.098)]
        Dc.lathe(terracotta, prof, M=_T(x, y, z + 0.0005), seg=36); PLACED.append(('plant pot', x, y, z + 0.0005))
        Dc.cyl(soil, 0.049, 0.0, 0.004, M=_T(x, y, z + 0.093), seg=24)
        prnd = random.Random(7)
        def leaf(p, nrm_y, s, m):
            # heart-ish leaf in the plane facing +x, tilted
            vs = [(0, 0, 0), (0.0, 0.55 * s, 0.35 * s), (0.0, 0.42 * s, 0.85 * s), (0.0, 0.0, 1.15 * s), (0.0, -0.42 * s, 0.85 * s), (0.0, -0.55 * s, 0.35 * s)]
            vs = vs + [(0.002, 0, 0.55 * s)]
            fs = [(0, 1, 6), (1, 2, 6), (2, 3, 6), (3, 4, 6), (4, 5, 6), (5, 0, 6)]
            M = _T(*p) @ _Rz(nrm_y) @ _Ry(prnd.uniform(-0.5, 0.5)) @ _Rx(prnd.uniform(-2.6, 2.6))
            Dc.mesh(m, vs, fs, grain='z', M=M)
        sx = shelf_front + 0.035
        for k in range(6):
            ang = -0.9 + k * 0.36; L_ = prnd.uniform(0.18, hang_to)
            p0 = Vector((x + 0.03 * math.cos(ang), y + 0.045 * math.sin(ang), z + 0.10))
            p1 = Vector((sx, max(ylo, min(yhi, y + 0.09 * math.sin(ang) + prnd.uniform(-0.02, 0.02))), z + 0.03))
            p2 = Vector((sx + prnd.uniform(0.0, 0.01), max(ylo, min(yhi, p1.y + prnd.uniform(-0.04, 0.04))), z - L_))
            pts = [p0.lerp(p1, s_ / 4) + Vector((0, 0, 0.02 * math.sin(math.pi * s_ / 4))) for s_ in range(5)] + [p1.lerp(p2, s_ / 7) for s_ in range(1, 8)]
            for a_, b_ in zip(pts[:-1], pts[1:]):
                v = b_ - a_; l = v.length; q = v.to_track_quat('Z', 'Y').to_matrix().to_4x4()
                Dc.cyl(stem_m, 0.0015, 0, l, M=_T(*a_) @ q, seg=5)
            for j, pt in enumerate(pts[2:]):
                if j % 1 == 0:
                    leaf(pt + Vector((0.004, 0, 0)), prnd.uniform(-0.5, 0.5), prnd.uniform(0.022, 0.034), leaf_a if prnd.random() < 0.6 else leaf_b)
        for k in range(5):   # a few upright leaves at the pot
            a = k * 1.25; leaf((x + 0.025 * math.cos(a), y + 0.025 * math.sin(a), z + 0.10), a, 0.035, leaf_a)

    def miniature(y, z, x_spines, w=0.150, h=0.200, T=0.016, theta=math.radians(12)):
        xp = x_spines + 0.003 + h * math.sin(theta)
        M = _T(xp, y, z + 0.0005) @ _Ry(-theta) @ _T(T, 0, 0)       # local: back face at x=-T, front at 0
        fw = 0.018
        Dc.box(frame_m, -T, 0, 0, fw, 0, h, grain='z', M=M, bevel=0.002)
        Dc.box(frame_m, -T, 0, w - fw, w, 0, h, grain='z', M=M, bevel=0.002)
        Dc.box(frame_m, -T, 0, fw - 0.001, w - fw + 0.001, 0, fw, grain='y', M=M, bevel=0.002)
        Dc.box(frame_m, -T, 0, fw - 0.001, w - fw + 0.001, h - fw, h, grain='y', M=M, bevel=0.002)
        g_ = 0.004     # thin gilt slip: a ring just inside the frame opening
        for ya_, yb_, za_, zb_ in ((fw - 0.002, fw - 0.002 + g_, fw - 0.002, h - fw + 0.002), (w - fw + 0.002 - g_, w - fw + 0.002, fw - 0.002, h - fw + 0.002),
                                   (fw - 0.002, w - fw + 0.002, fw - 0.002, fw - 0.002 + g_), (fw - 0.002, w - fw + 0.002, h - fw + 0.002 - g_, h - fw + 0.002)):
            Dc.box(gilt, -0.004, -0.002, ya_, yb_, za_, zb_, grain='y', M=M, bevel=0)
        Dc.box(mat_cream, -0.006, -0.0035, fw, w - fw, fw, h - fw, grain='y', M=M, bevel=0)                      # cream mount
        y0i, y1i, z0i, z1i = fw + 0.014, w - fw - 0.014, fw + 0.016, h - fw - 0.016
        Dc.quad_uv(photo_m, [(-0.0033, y1i, z0i), (-0.0033, y0i, z0i), (-0.0033, y0i, z1i), (-0.0033, y1i, z1i)], M=M)   # sepia photograph
        Dc.box(pane_m, -0.0029, -0.0021, fw - 0.001, w - fw + 0.001, fw - 0.001, h - fw + 0.001, grain='y', M=M, bevel=0) # thin glass
        PLACED.append(('miniature', xp + 0.003, y + w / 2, z + 0.0005))
        return w

    # ---- rows
    GRP = {'n': 0}
    def row(b0, b1, z0, clear, spec, front, bi=0):
        y = b0 + 0.006; end = b1 - 0.006; zb = z0 + 0.0005; span = end - y
        hmax = min(0.32, clear - 0.02 - LED_LIP); state = {'last': None}
        def group(frac, push=0.0, reserve=0.0):
            nonlocal y
            lim = min(end - reserve, y + min(0.95, frac * 1.15) * span); base = rnd.uniform(0.21, 0.29)
            cpal = rnd.choice(clusters) if rnd.random() < 0.5 else None      # saffron / rust / emerald clusters
            GRP['n'] += 1; gpush = rnd.uniform(0.012, 0.022) if GRP['n'] % 2 == 0 else 0.0     # alternate groups sit back
            while True:
                paper = rnd.random() < 0.12
                t = rnd.uniform(0.012, 0.017) if paper else rnd.choice([0.020, 0.024, 0.028, 0.034, 0.040, 0.045] if cpal else [0.014, 0.018, 0.022, 0.026, 0.030, 0.036, 0.042, 0.050, 0.060])
                h = rnd.uniform(0.178, 0.20) if paper else max(0.18, min(hmax, rnd.gauss(base, 0.035)))
                if y + t > lim: break
                pb = push + gpush + (rnd.uniform(0.008, 0.020) if rnd.random() < 0.45 else rnd.uniform(0.0, 0.004))
                d = 0.11 if paper else min(DU - BACK - 0.035 - pb, 0.115 + (h - 0.18) * 0.55 + rnd.uniform(-0.015, 0.035))
                use_c = bool(cpal) and rnd.random() < 0.6 and LBL.get('crun', 0) < 3
                m_ = rnd.choice(cpal) if use_c else pick_cover(); LBL['cluster'] = use_c; LBL['crun'] = LBL.get('crun', 0) + 1 if use_c else 0
                book(y, zb, t, h, d, m_, front - pb, paper=paper); state['last'] = (y, t, h); y += t + rnd.uniform(0.0003, 0.0015)
        def lean():
            nonlocal y
            if not state['last']: return
            yn, tn, hn = state['last']; t = rnd.choice([0.02, 0.026, 0.034]); h = max(0.18, min(hmax, hn * rnd.uniform(0.85, 1.05)))
            d = min(DU - BACK - 0.04, 0.12 + (h - 0.18) * 0.5); phi = math.radians(12.0)
            zc = min(hn, h * math.cos(phi)) - 0.01; s_ = zc / math.cos(phi); yp = yn + tn + s_ * math.sin(phi) + 0.001
            if yp + t * math.cos(phi) > end: return
            book(yp, zb, t, h, d, pick_cover(), front - 0.006, lean=phi); y = yp + t * math.cos(phi) + 0.002
        def flat(top_obj=None):
            nonlocal y
            n = rnd.randint(2, 4); L = rnd.uniform(0.19, 0.25); zz = zb; ys = y + 0.012
            if ys + L > end: return
            for k in range(n):
                t = rnd.choice([0.018, 0.024, 0.030, 0.036, 0.044]); Lk = L - k * rnd.uniform(0.0, 0.018); d = rnd.uniform(0.15, 0.21) - k * 0.01
                if (zz - z0) + t > clear - 0.08: break
                book(ys + (L - Lk) / 2 + rnd.uniform(-0.004, 0.004), zz, t, Lk, d, pick_cover(), front - 0.010 - rnd.uniform(0, 0.012), flat=True); zz += t + 0.0004
            if top_obj == 'box': lidded_box(ys + L / 2, zz - 0.0004, front - 0.10)
            y = ys + L + 0.012
        RES = {'F': 0.05, 'BE>': 0.075, 'L': 0.08, 'S': 0.27, 'S+box': 0.27, 'gap': 0.06, 'terra': 0.14, 'bowl': 0.18, 'plant': 0.15}
        for ti, tok in enumerate(spec):
            reserve = sum(RES.get(t_, 0.0) for t_ in spec[ti + 1:])
            if tok.startswith('B.'): group(float(tok[1:]), reserve=reserve)
            elif tok == 'L': lean()
            elif tok == 'F':      # one tall folio
                t = 0.040; h = min(hmax, 0.32); d = min(DU - BACK - 0.04, 0.27)
                book(y + 0.004, zb, t, h, d, rnd.choice(leathers), front - 0.004); state['last'] = (y + 0.004, t, h); y += t + 0.006
            elif tok == 'S': flat()
            elif tok == 'S+box': flat('box')
            elif tok == 'gap': y += rnd.uniform(0.05, 0.09)
            elif tok == 'BE<': y = bookend(y, zb, front, +1, style=bi)
            elif tok == 'BE>': bookend(min(y + 0.011, end - 0.058), zb, front, -1, style=bi); y += 0.07
            elif tok == 'bowl': y += 0.012; bowl(y + 0.08, zb, front - 0.13); y += 0.172
            elif tok == 'terra': y += 0.012; terra(y + 0.06, zb, front - 0.12); y += 0.13
            elif tok == 'plant': y += 0.012; plant(y + 0.062, zb, front - 0.10, XU, 0.33, b0 + 0.04, b1 - 0.04); y += 0.14
            elif tok == 'mini':
                ys = y + 0.01; y = ys
                group(0.48, push=0.075); yend = y
                miniature(ys + max(0.0, (yend - ys - 0.150) / 2), zb, front - 0.075)
    layout = [   # rows bottom -> top; library bays S, M (curated: S = plant + terracotta, M = bowl + framed photo; one bookend pair each)
        [['S', 'B.5', 'L'],               ['bowl', 'B.45', 'L']],
        [['BE<', 'B.55', 'L', 'BE>'],     ['B.3', 'mini', 'S']],
        [['terra', 'F', 'B.45', 'L'],     ['BE<', 'B.6', 'L', 'BE>']],
        [['S', 'B.55', 'gap'],            ['F', 'B.45', 'L', 'gap', 'S']],
        [['plant', 'B.45', 'L'],          ['B.5', 'S', 'gap']],
    ]
    for ri, (z0, z1) in enumerate(rows):
        for bi, (b0, b1) in enumerate(lib):
            row(b0, b1, z0, z1 - z0 - (0.042 if ri == 4 else 0.045), layout[ri][bi], XU - 0.016, bi)
    Bk.build(PFX + 'books', smooth_angle=50, parent=root)
    Dc.build(PFX + 'shelf decor', smooth_angle=50, parent=root)

    # ---- library rail + hook ladder (parked at the north end of the rail)
    Rl = Acc(); RZ = ZT - 0.19; RX = XU + 0.070; RR = 0.0125; ry0, ry1 = Y0 + ES / 2, Y1 - ES / 2   # rail ends over the end stiles
    RB = 0.030                         # bend radius of the 90 deg returns
    Rl.cyl(brass, RR, ry0 + RB, ry1 - RB, M=_T(RX, 0, RZ) @ _Rx(-math.pi / 2), seg=24)
    for yy, sg in ((ry0, -1), (ry1, 1)):   # bent tube elbow, then a short straight return onto a 50 mm round wall plate on the end stile
        cxb, cyb_ = RX - RB, yy - sg * RB; pts = []
        for k in range(9):
            a_ = math.radians(90 * k / 8); pts.append(Vector((cxb + RB * math.cos(a_), cyb_ + sg * RB * math.sin(a_), RZ)))
        for p_, q_ in zip(pts[:-1], pts[1:]):
            v_ = q_ - p_; Rl.cyl(brass, RR, -0.0006, v_.length + 0.0006, M=_T(*p_) @ v_.to_track_quat('Z', 'Y').to_matrix().to_4x4(), seg=24)
        Rl.cyl(brass, RR, -cxb, -(XU + 0.008), M=_T(0, yy, RZ) @ _Ry(-math.pi / 2), seg=24)
        Rl.cyl(brass, 0.026, -(XU + 0.009), -(XU + 0.0005), M=_T(0, yy, RZ) @ _Ry(-math.pi / 2), seg=32, bevel=0.002)   # 52 mm round wall plate
    for yy in [(u0 + u1) / 2 for u0, u1 in uprights]:
        Rl.cyl(brass, 0.006, -RX, -(XU + 0.004), M=_T(0, yy, RZ) @ _Ry(-math.pi / 2), seg=12)
        Rl.cyl(brass, 0.016, -(XU + 0.0085), -(XU + 0.0005), M=_T(0, yy, RZ) @ _Ry(-math.pi / 2), seg=20, bevel=0.002)
    zs = bays[2][0] - UPR / 2          # brass stop collar: the ladder can only park over the closed zone, never over a book bay
    Rl.cyl(brass, 0.019, zs + 0.016, zs + 0.028, M=_T(RX, 0, RZ) @ _Rx(-math.pi / 2), seg=24, bevel=0.003)
    Rl.build(PFX + 'library rail', smooth_angle=50, parent=root)
    card = mat_plain('rail reflection card', '#fff4e2', 1.0, emission=1.5)
    Cd = Acc(); Cd.box(card, XU + 0.004, XU + 0.14, ry0 + 0.04, ry1 - 0.04, FASCIA - 0.045, FASCIA - 0.043, grain='y', bevel=0)
    co_ = Cd.build(PFX + 'rail reflection card', parent=root)
    for attr in ('visible_camera', 'visible_diffuse', 'visible_transmission', 'visible_volume_scatter', 'visible_shadow'):
        try: setattr(co_, attr, False)
        except Exception: pass
    Lad = Acc(); SD = 0.045; SW = 0.034; FOOT = 0.022
    ztop = RZ + RR + 0.030; xb_top = RX + RR + 0.002
    foot_front_max = PX1 - WALKWAY - 0.01
    for o in bpy.data.objects:     # keep the ladder feet off any passage rug (both feet must stand on the same surface)
        if o.type == 'MESH' and 'rug' in o.name.lower() and not o.name.startswith(PFX):
            bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
            if min(v.x for v in bb) > XL and min(v.x for v in bb) < PX1 and max(v.y for v in bb) > Y0 and min(v.y for v in bb) < Y1:
                foot_front_max = min(foot_front_max, min(v.x for v in bb) - 0.008); rep['warnings'].append('ladder lean limited by %r' % o.name)
    run_max = foot_front_max - SD - xb_top
    lean = min(math.radians(15), math.atan2(run_max, ztop)); run = ztop * math.tan(lean); xb_foot = xb_top + run
    rep['ladder_lean_deg'] = round(math.degrees(lean), 1)
    lw = 0.34; lyc = (bays[2][0] + bays[2][1]) / 2 + 0.004   # parked over the closed parking zone, clear of both book bays
    def xb_at(z): return xb_top + (xb_foot - xb_top) * (1 - z / ztop)
    for yc in (lyc - lw / 2, lyc + lw / 2):
        y0s, y1s = yc - SW / 2, yc + SW / 2; zb_, zt_ = FOOT + 0.0003, ztop
        vs = [(xb_at(zb_), y0s, zb_), (xb_at(zb_) + SD, y0s, zb_), (xb_at(zt_) + SD, y0s, zt_), (xb_at(zt_), y0s, zt_),
              (xb_at(zb_), y1s, zb_), (xb_at(zb_) + SD, y1s, zb_), (xb_at(zt_) + SD, y1s, zt_), (xb_at(zt_), y1s, zt_)]
        fs = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (3, 7, 6, 2), (0, 4, 7, 3), (1, 2, 6, 5)]
        tb = bmesh.new(); tv = [tb.verts.new(v) for v in vs]
        for f in fs: tb.faces.new([tv[i] for i in f])
        bmesh.ops.bevel(tb, geom=list(tb.edges), offset=0.003, segments=2, profile=0.5, affect='EDGES', clamp_overlap=True)
        Lad._bm_in(tb, teak, 'z', Matrix())
        xf0 = xb_at(FOOT) - 0.002
        Lad.box(brass, xf0 - 0.002, xf0 + SD + 0.006, y0s - 0.004, y1s + 0.004, 0.0005, FOOT + 0.003, grain='x', bevel=0.003)   # brass shoe
        Lad.box(brass, xf0 + 0.004, xf0 + SD, y0s - 0.0045, y1s + 0.0045, FOOT + 0.003, FOOT + 0.045, grain='z', bevel=0.002)  # shoe collar
        PLACED.append(('ladder foot', xf0 + SD / 2, yc, 0.0005))
        # brass hook: plate on the stile, bar over the rail, drop behind it
        hx1 = xb_at(ztop - 0.03) + SD * 0.6
        Lad.box(brass, xb_at(ztop - 0.06) - 0.001, xb_at(ztop - 0.06) + 0.004, yc - 0.011, yc + 0.011, ztop - 0.10, ztop - 0.008, grain='z', bevel=0.002)
        Lad.box(brass, RX - RR - 0.016, hx1, yc - 0.010, yc + 0.010, RZ + RR + 0.0008, RZ + RR + 0.014, grain='x', bevel=0.003)
        Lad.box(brass, RX - RR - 0.016, RX - RR - 0.005, yc - 0.010, yc + 0.010, RZ - 0.030, RZ + RR + 0.014, grain='z', bevel=0.003)
    z = 0.30
    while z < ztop - 0.15:
        xc = xb_at(z) + SD / 2
        Lad.cyl(teak, 0.016, lyc - lw / 2 + SW / 2 - 0.004, lyc + lw / 2 - SW / 2 + 0.004, M=_T(xc, 0, z) @ _Rx(-math.pi / 2), seg=16, grain='z')
        z += 0.27
    Lad.build(PFX + 'library ladder', smooth_angle=40, parent=root)
    rep['walkway_m'] = round(PX1 - (xb_foot + SD + 0.002), 3)
    rep['ladder_y'] = [round(lyc - lw / 2 - SW / 2, 3), round(lyc + lw / 2 + SW / 2, 3)]

    # ---- passage ceiling light: small antique-brass semi-flush with ribbed glass
    cl = bpy.data.objects.get(CEIL_LIGHT)
    cx_, cy_ = (-3.95, cl.matrix_world.translation.y) if cl else (-3.95, -1.143)   # ~0.32 m toward the opening, clear of the arch reserve
    zc = W['C']; glass = mat_opal('ribbed opal glass', '#f4ead8', emission=0.6); bulb = mat_plain('warm bulb', '#ffcf8a', 0.3, emission=8.0)
    Cf = Acc(); M0 = _T(cx_, cy_, 0)
    Cf.cyl(brass, 0.075, zc - 0.014, zc - 0.0005, M=M0, seg=40, bevel=0.004)                       # canopy
    Cf.cyl(brass, 0.009, zc - 0.070, zc - 0.014, M=M0, seg=16)                                     # stem
    Cf.lathe(brass, [(0.0, -0.080), (0.060, -0.080), (0.068, -0.074), (0.068, -0.068), (0.045, -0.064), (0.012, -0.066), (0.0, -0.066)],
             M=_T(cx_, cy_, zc), seg=40)                                                           # gallery
    shade = [(0.062, -0.082), (0.10, -0.10), (0.128, -0.14), (0.132, -0.17), (0.118, -0.20), (0.085, -0.225), (0.040, -0.238), (0.0, -0.240)]
    Cf.lathe(glass, shade + [(0.0, -0.236), (0.038, -0.234), (0.082, -0.221), (0.114, -0.197), (0.127, -0.17), (0.123, -0.14), (0.096, -0.103), (0.060, -0.086)],
             M=_T(cx_, cy_, zc), seg=64, ribs=24, rib_amp=0.03, caps=False)
    Cf.lathe(brass, [(0.0, -0.236), (0.012, -0.240), (0.010, -0.252), (0.004, -0.262), (0.0, -0.266)], M=_T(cx_, cy_, zc), seg=16)   # finial
    Cf.cyl(brass, 0.012, zc - 0.100, zc - 0.080, M=M0, seg=16)
    Cf.build(PFX + 'passage semi-flush', smooth_angle=50, parent=root)
    if cl:
        old = tuple(round(v, 3) for v in cl.location); cl.location = (cx_, cy_, zc - 0.150); _warm(cl, 0.05)
        e0 = cl.data.energy; cl.data.energy = min(e0, 18.0)
        rep['moved'].append({'name': cl.name, 'from': old, 'to': tuple(round(v, 3) for v in cl.location), 'note': 'into the new semi-flush, 2700 K, energy %.0f -> %.0f W' % (e0, cl.data.energy)})

    # ---- the passage wall sconce is owned by v8_lighting (placed after v8_wallfix on the passage wall stub); this package leaves
    #      'Passage & Linen – Wall sconce #89' and 'Lamp 17' untouched so the two modules never fight
    rep['sconce'] = 'not handled here (owned by v8_lighting)'

    # ---- passage door architraves -> same old teak (object-level slot, leaves untouched)
    teak_obj = mat_teak(obj_coords=True)
    for n in LININGS:
        o = _get(n)
        if not o or not o.material_slots: continue
        for sl_ in o.material_slots:
            if sl_.material and 'teak' in sl_.material.name.lower() and sl_.link == 'DATA':
                prev = sl_.material.name; sl_.link = 'OBJECT'; sl_.material = teak_obj
                rep['modified'].append({'name': o.name, 'change': 'material slot %r -> %r (object link)' % (prev, teak_obj.name)})

    # ---- light-leak guard: lights just behind the west wall near the ceiling (Bathroom 2 wall washer) leak through the wall/ceiling
    #      seam and painted a hot 'puck' on the cornice; exclude the linen unit from them with Cycles light linking
    guard = bpy.data.collections.get(PFX + 'leak guard') or bpy.data.collections.new(PFX + 'leak guard')
    for o in list(guard.objects): guard.objects.unlink(o)
    for o in bpy.data.objects:
        if o.name.startswith(PFX) and o.type == 'MESH': guard.objects.link(o)
    for co_ in guard.collection_objects: co_.light_linking.link_state = 'EXCLUDE'
    for o in bpy.data.objects:
        if o.type != 'LIGHT' or o.name.startswith(PFX): continue
        p_ = o.matrix_world.translation
        if W['W'] - 0.5 < p_.x < W['W'] and Y0 - 0.1 < p_.y < Y1 + 0.1 and p_.z > 2.3:
            try:
                o.light_linking.receiver_collection = guard
                rep['modified'].append({'name': o.name, 'change': 'light linking: excludes the v8_linen unit (light leaked through the wall/ceiling seam)'})
            except Exception as e: rep['warnings'].append('light linking failed for %r: %s' % (o.name, e))

    # ---- skirting returns: old-teak 100 mm skirting on the short S and N wall returns between the plinth face and the door linings
    try:
        Sk = Acc(); TS = 0.014
        for wall, lname in (('S', LININGS[1]), ('N', LININGS[0])):
            lo_ = _get(lname); x_end = PX1 - 0.9
            if lo_:
                x_end = min((lo_.matrix_world @ Vector(c)).x for c in lo_.bound_box) - 0.0005
            x_st = XL - PLR + 0.0005
            if x_end - x_st < 0.02: continue
            yw = W[wall]; ya, yb = (yw + 0.0005, yw + TS) if wall == 'S' else (yw - TS, yw - 0.0005)
            Sk.box(teak, x_st, x_end, ya, yb, 0.0005, PL - 0.0005, grain='x', bevel=0.0025, seg=3)
            rep['skirting_return_%s' % wall] = [round(x_st, 3), round(x_end, 3)]
        if Sk.mats: Sk.build(PFX + 'skirting returns', smooth_angle=35, parent=root)
    except Exception as e: rep['warnings'].append('skirting returns: %s' % e)

    # ---- skirting from other packages inside our footprint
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

# ================================================================ checks
def _bvh(o):
    dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); me = oe.to_mesh()
    bm = bmesh.new(); bm.from_mesh(me); bm.transform(o.matrix_world); t = BVHTree.FromBMesh(bm); oe.to_mesh_clear()
    return t, bm

def check(rep=None, tol=0.01):
    """intersections of our objects with walls / other objects and between our parts; floating items (support within tol below)"""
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
    def n_ov(a, b): return len(trees[a.name][0].overlap(trees[b.name][0]))
    for a in mine:
        for b in others:
            n = n_ov(a, b)
            if n: out['intersections'].append((a.name, b.name, n))
    for i, a in enumerate(mine):
        for b in mine[i + 1:]:
            pair = a.name + '|' + b.name
            if 'hinges' in pair: continue      # hinge knuckles straddle door and carcass by design
            if PFX + 'carcass' in (a.name, b.name) and ('LED diffusers' in pair or 'cupboard pucks' in pair): continue   # set into the carcass
            n = n_ov(a, b)
            if n: out['intersections'].append((a.name, b.name, n))
    dg = bpy.context.evaluated_depsgraph_get()
    for kind, x, y, z in PLACED:
        hit = bpy.context.scene.ray_cast(dg, Vector((x, y, z - 0.0002)), Vector((0, 0, -1)), distance=tol)
        if not hit[0]: out['floating'].append((kind, round(x, 3), round(y, 3), round(z, 4)))
        else:
            out.setdefault('supports', {}).setdefault(hit[4].name, 0); out['supports'][hit[4].name] += 1
    out['placed_items'] = len(PLACED)
    for t, bm in trees.values(): bm.free()
    return out

# ================================================================ CLI
def main(argv):
    argv = argv[argv.index('--') + 1:] if '--' in argv else argv[1:]
    if len(argv) < 2:
        print('usage: python3 v8_linen.py in.blend out.blend'); return 2
    src, dst = argv[0], argv[1]
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(src))
    rep = apply()
    try: rep['check'] = check(rep)
    except Exception as e: rep['check'] = {'error': repr(e)}
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(dst), compress=False)
    js = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'v8_linen.json')
    with open(js, 'w') as f: json.dump(rep, f, indent=1)
    print(json.dumps({k: v for k, v in rep.items() if k != 'created'}, indent=1)); print('created', len(rep['created']), 'objects')
    return 0

if __name__ == '__main__':
    sys.exit(main(sys.argv))
