"""PREVIEW-ONLY overlay for the baths r7 review (the video blend is frozen at v8_baths d971e15; this file is NOT part of the module chain):
python3 v8_baths_r7_preview.py in.blend out.blend
 - master vanity carcass: shared 'Master teak' (grained) + 2 mm bevel
 - master shower: one verde (walls, floor, bench, vanity top) = 'v8_baths verde marble v7'; glass panel slid +50 mm clear of the louvre reveal
 - Bath 1 sconces: opal globe -> faceted (fluted) opal cylinder shade
 - powder room: brass hoop towel shelf -> old-teak ledge carrying the jar and soap
 - Bath 3 towels: ring towel teal waffle #0f6f74, rolled towels turmeric waffle
 - smalti pads retinted to #4f7a63 / #6a8f72 (preview texture copy)"""
import bpy, sys, os, math
_HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, _HERE); sys.path.insert(0, os.path.join(_HERE, '..', 'tools'))
from mathutils import Vector, Matrix
import common as C
from common import bounds
import v8_baths as VB8
PFX = 'v8_baths r7 '
LOG = []

def o_(n): return bpy.data.objects.get(n) or bpy.data.objects.get('v8_wallfix ' + n)

def carcass():
    car = o_('Master Bathroom – walnut vanity carcass'); mt = bpy.data.materials.get('Master teak')
    if car and mt:
        for i in range(len(car.data.materials)): car.data.materials[i] = mt
        b = car.modifiers.new('r7 bevel', 'BEVEL'); b.width = 0.002; b.segments = 2; b.limit_method = 'ANGLE'
        LOG.append('master carcass -> Master teak + 2 mm bevel')

def verde():
    w = bpy.data.materials.get('v8_baths verde marble v7'); n = 0
    for o in bpy.data.objects:
        if o.type != 'MESH': continue
        for i, m in enumerate(o.data.materials):
            if m and m.name in ('v8_baths verde marble honed v7', 'v8_baths verde slab v7'): o.data.materials[i] = w; n += 1
    LOG.append(f'one verde in the master bath ({n} slots)')

def glass():
    d = 0.05; mv = []
    for n in ('Master Bathroom – shower return glass', 'v8_baths Master Bathroom – screen edge cap', 'v8_baths Master Bathroom – stabiliser clamp plate 0', 'v8_baths Master Bathroom – stabiliser clamp plate 1'):
        o = o_(n)
        if o: o.matrix_world = Matrix.Translation((d, 0, 0)) @ o.matrix_world; mv.append(n)
    bar = o_('v8_baths Master Bathroom – stabiliser bar')
    if bar:
        bpy.context.view_layer.update(); lo, hi = bounds([bar]); L = hi.x - lo.x; s = (L + d) / L
        bar.matrix_world = Matrix.Translation((lo.x, 0, 0)) @ Matrix.Diagonal((s, 1, 1, 1)) @ Matrix.Translation((-lo.x, 0, 0)) @ bar.matrix_world
    LOG.append('master glass panel +50 mm clear of the louvre reveal (bar stretched)')

def sconce1():
    g = o_('Bathroom 1 – black sconce globe')
    if not g: return
    bpy.context.view_layer.update(); lo, hi = bounds([g]); c = (lo + hi) / 2
    g.hide_render = True
    cy = C.cyl(PFX + 'Bathroom 1 – fluted shade', 0.05, 0.16, (c.x, c.y, c.z + 0.01), g.data.materials[0], segments=18)
    for p in cy.data.polygons: p.use_smooth = False
    bpy.context.scene.collection.objects.link(cy) if cy.name not in bpy.context.scene.collection.objects else None
    LOG.append('Bath 1 sconce: opal globe -> fluted opal cylinder shade')

def powder():
    root = o_('Powder Room – brass towel shelf')
    if not root: return
    keep = ('jar', 'soap', 'pump')
    fam = [root] + list(root.children_recursive); bpy.context.view_layer.update()
    lo, hi = bounds([o for o in fam if o.type == 'MESH'])
    ot = bpy.data.materials.get('v8_baths old teak') or bpy.data.materials.get('Master teak')
    top = 1.10; led = C.box(PFX + 'Powder Room – teak ledge', (0.62, 0.13, 0.03), ((lo.x + hi.x) / 2, lo.y + 0.065, top - 0.015), ot, bevel=0.003)
    for o in fam:
        if o.type != 'MESH': continue
        if any(k in o.name for k in keep): continue
        o.hide_render = True
    items = [o for o in fam if o.type == 'MESH' and any(k in o.name for k in keep)]
    for grp in ('jar', 'soap'):
        g = [o for o in items if (grp in o.name) or (grp == 'soap' and 'pump' in o.name)]   # the pump belongs to the soap bottle
        if not g: continue
        glo, ghi = bounds(g); t = Matrix.Translation((0, (lo.y + 0.07) - (glo.y + ghi.y) / 2, top - glo.z))
        for o in g: o.matrix_world = t @ o.matrix_world
    LOG.append('powder: brass hoop shelf -> old-teak ledge carrying the indigo jar and mustard soap')

def towels3():
    t = VB8.m_print('v8_baths r7 teal waffle', '#0f6f74', '#0f6f74', 'flat'); tu = bpy.data.materials.get('v8_baths turmeric waffle')
    o = o_('v8_baths Bathroom 3 – towel ring towel')
    if o:
        for i in range(len(o.data.materials)): o.data.materials[i] = t
    for k in range(3):
        r = o_(f'v8_baths Bathroom 3 – rolled towel {k}')
        if r and tu:
            for i in range(len(r.data.materials)): r.data.materials[i] = tu
    LOG.append('Bath 3: ring towel teal waffle, rolled towels turmeric waffle')

def pads(tmpdir):
    import numpy as np
    from PIL import Image
    m = bpy.data.materials.get('v8_baths smalti lotus andamento c')
    if not m: return
    node = next((n for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image and 'albedo' in n.image.name), None)
    if not node: return
    a = np.asarray(Image.open(os.path.join(_HERE, 'v8_baths_tex', 'v8_smalti3c_2830x1650_albedo.png')).convert('RGB')).astype(np.float32) / 255
    mx = a.max(2); mn = a.min(2); d = mx - mn + 1e-6; r, g, b = a[..., 0], a[..., 1], a[..., 2]
    h = np.where(mx == g, 60 * ((b - r) / d) + 120, np.where(mx == r, (60 * ((g - b) / d)) % 360, 60 * ((r - g) / d) + 240))
    sat = d / (mx + 1e-6); mask = (h > 95) & (h < 200) & (sat > 0.12) & (mx > 0.18)
    lum = (0.3 * r + 0.59 * g + 0.11 * b); lo_, hi_ = np.array(C.col('#4f7a63')), np.array(C.col('#6a8f72'))
    lo_s = np.array([0x4f, 0x7a, 0x63]) / 255; hi_s = np.array([0x6a, 0x8f, 0x72]) / 255
    t = np.clip((lum - 0.25) / 0.35, 0, 1)[..., None]; new = lo_s * (1 - t) + hi_s * t
    a[mask] = new[mask]
    p = os.path.join(tmpdir, 'v8_smalti3c_r7_albedo.png'); Image.fromarray((a * 255).astype(np.uint8)).save(p)
    img = bpy.data.images.load(p); img.colorspace_settings.name = node.image.colorspace_settings.name; node.image = img
    LOG.append(f'smalti pads retinted #4f7a63/#6a8f72 ({int(mask.sum())} px)')

def wash():
    """pads render mint because the smalti wash grazes them hard: halve it again (preview overlay)"""
    k = 0
    for o in bpy.data.objects:
        if 'Master Bathroom' not in o.name or 'smalti' not in o.name: continue
        if o.type == 'LIGHT': o.data.energy *= 0.5; k += 1
        elif o.type == 'MESH' and 'LED' in o.name and o.data.materials and o.data.materials[0]:
            for q in o.data.materials[0].node_tree.nodes:
                if q.type == 'BSDF_PRINCIPLED': q.inputs['Emission Strength'].default_value *= 0.5
            k += 1
    LOG.append(f'smalti wash x0.5 ({k} emitters)')

def backings():
    """sky leaked round the louvre backings (blue patch in the Bath 1 zellige): enlarge each outer backing 25 % in plan width and height"""
    k = 0
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.name.startswith('v8_baths ') and o.name.endswith(' backing'):
            o.scale = (o.scale.x * (1.25 if o.dimensions.x > 0.05 else 1), o.scale.y * (1.25 if o.dimensions.y > 0.05 else 1), o.scale.z * 1.25); k += 1
    LOG.append(f'louvre backings enlarged 25 % ({k})')

# ---------------------------------------------------------------- r8 (final review): preview-only
def r8_pads():
    """pads still read mint under the wash: darker TRUE sage-verde tesserae #3f6050 / #557562 (preview texture copy)"""
    import numpy as np
    from PIL import Image
    m = bpy.data.materials.get('v8_baths smalti lotus andamento c')
    node = next((n for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image and 'albedo' in n.image.name), None) if m else None
    if not node: return
    a = np.asarray(Image.open(os.path.join(_HERE, 'v8_baths_tex', 'v8_smalti3c_2830x1650_albedo.png')).convert('RGB')).astype(np.float32) / 255
    mx = a.max(2); mn = a.min(2); d = mx - mn + 1e-6; r, g, b = a[..., 0], a[..., 1], a[..., 2]
    h = np.where(mx == g, 60 * ((b - r) / d) + 120, np.where(mx == r, (60 * ((g - b) / d)) % 360, 60 * ((r - g) / d) + 240))
    mask = (h > 95) & (h < 200) & (d / (mx + 1e-6) > 0.10) & (mx > 0.15)
    lum = 0.3 * r + 0.59 * g + 0.11 * b; t = np.clip((lum - 0.25) / 0.35, 0, 1)[..., None]
    new = np.array([0x3f, 0x60, 0x50]) / 255 * (1 - t) + np.array([0x55, 0x75, 0x62]) / 255 * t
    a[mask] = new[mask]
    p = os.path.join(TMP, 'v8_smalti3c_r8_albedo.png'); Image.fromarray((a * 255).astype(np.uint8)).save(p)
    img = bpy.data.images.load(p); img.colorspace_settings.name = node.image.colorspace_settings.name; node.image = img
    LOG.append(f'r8 pads -> #3f6050/#557562 ({int(mask.sum())} px)')

def m_qsawn():
    """quarter-sawn old teak #8a5a30 -> #6b4428: fine straight vertical rays, per-object grain offset, no cathedral / knots"""
    m = bpy.data.materials.get('r8 quarter-sawn teak')
    if m: return m
    m = bpy.data.materials.new('r8 quarter-sawn teak'); m.use_nodes = True; nt = m.node_tree; L = nt.links.new
    p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); p.inputs['Roughness'].default_value = 0.42
    tc = nt.nodes.new('ShaderNodeTexCoord'); oi = nt.nodes.new('ShaderNodeObjectInfo')
    add = nt.nodes.new('ShaderNodeVectorMath'); add.operation = 'ADD'
    sc = nt.nodes.new('ShaderNodeVectorMath'); sc.operation = 'SCALE'; sc.inputs['Scale'].default_value = 7.0
    L(oi.outputs['Random'], sc.inputs[0]); L(tc.outputs['Object'], add.inputs[0]); L(sc.outputs[0], add.inputs[1])
    wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'X'; wv.inputs['Scale'].default_value = 38.0
    wv.inputs['Distortion'].default_value = 1.2; wv.inputs['Detail'].default_value = 3.0; wv.inputs['Detail Scale'].default_value = 0.6
    L(add.outputs[0], wv.inputs['Vector'])
    ns = nt.nodes.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 3.0; L(add.outputs[0], ns.inputs['Vector'])
    mixf = nt.nodes.new('ShaderNodeMath'); mixf.operation = 'MULTIPLY_ADD'; L(wv.outputs['Fac'], mixf.inputs[0]); mixf.inputs[1].default_value = 0.6; L(ns.outputs['Fac'], mixf.inputs[2])
    rp = nt.nodes.new('ShaderNodeValToRGB'); e = rp.color_ramp.elements
    e[0].position = 0.25; e[0].color = (*C.col('#6b4428'), 1); e[1].position = 0.95; e[1].color = (*C.col('#8a5a30'), 1)
    L(mixf.outputs[0], rp.inputs['Fac']); L(rp.outputs['Color'], p.inputs['Base Color'])
    return m

def r8_teak():
    q = m_qsawn(); n = 0
    names = ('Master teak', 'Door teak', 'v8_baths old teak')
    for o in bpy.data.objects:
        if o.type != 'MESH': continue
        for i, mm in enumerate(o.data.materials):
            if mm and mm.name in names and (o.name.startswith(('Master Bathroom', 'Bathroom', 'Powder', 'v8_baths', 'v8_wallfix Door'))): o.data.materials[i] = q; n += 1
    LOG.append(f'r8 quarter-sawn teak #8a5a30-#6b4428 on carcass / door leaves / mirror frames / ledges ({n} slots)')

def r8_master():
    r = o_('Master Bathroom – brass towel shelf')
    if r: r.matrix_world = Matrix.Translation((0, -0.10, 0)) @ r.matrix_world
    g = bpy.data.materials.get('v8_baths low-iron glass thin')
    if g:
        for q in g.node_tree.nodes:
            if q.type == 'BSDF_TRANSPARENT': q.inputs['Color'].default_value = (*C.col('#f2efe8'), 1)
    for nm in ('v8_baths louvre blade warm',):
        m = bpy.data.materials.get(nm)
        if m:
            for q in m.node_tree.nodes:
                if q.type == 'BSDF_PRINCIPLED': q.inputs['Roughness'].default_value = 0.85
    import v5_baths as VB5
    for pre in ('v8_wallfix Door Master Bath – Master Bed', 'Door Master Bath – Master Bed'):
        if o_(pre + ' leaf') if not pre.startswith('v8_wallfix') else bpy.data.objects.get(pre + ' leaf'):
            VB5._door_ajar(pre, 90.0); break
    LOG.append('r8 master: hoop shelf -100 mm off the post, neutral glass tint #f2efe8, louvre blades R 0.85 (no sky glints), bath door swung fully open clear of the mosaic')

TMP = '/tmp'
def main(a):
    src, dst = a[0], a[1]
    bpy.ops.wm.open_mainfile(filepath=src); VB8._imports() if hasattr(VB8, '_imports') else None
    for fn in (carcass, verde, glass, sconce1, powder, towels3, wash, backings, r8_teak, r8_master):
        try: fn()
        except Exception as e: LOG.append(f'SKIP {fn.__name__}: {e!r}')
    global TMP; TMP = os.path.dirname(os.path.abspath(dst))
    try: pads(TMP); r8_pads()
    except Exception as e: LOG.append(f'SKIP pads: {e!r}')
    bpy.context.view_layer.update(); bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=dst)
    for l in LOG: print('R7', l)

if __name__ == '__main__':
    main(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:])
