"""v7 DECK: built-in wall bar, every deck seat turned to the view, a glass balustrade, and a river view out of every window.

    python3 mods/v7_deck.py <in.blend> <out.blend>        # opens in.blend, apply(), saves out.blend (in.blend is never written)
    import v7_deck; v7_deck.apply(log=print)               # on whatever blend is open

Deck & Terrace Garden (Blender metres): timber deck x 1.231..6.341, y -4.303..-0.712; lawn/soil terrace garden round it to the south
(y -6.02) and east (x 9.55).
  BUILDING sides: NORTH wall (face y -0.6925; the Living slider x 1.21..4.44 and the Bathroom-3 vent x 5.13..5.64 at z 1.85..2.30; east of
  x 6.221 the wall steps back to face y -0.5125 with the Bedroom-3 slider x 7.59..9.50) and WEST wall (x 1.231, the Family Lounge slider runs
  almost its full length y -0.81..-5.26).  OPEN sides: SOUTH (parapet y -6.08..-5.96) and EAST (parapet x 9.55..9.66) with three chamfers.
  The only blank building wall on the deck is the north wall x 4.44..6.22 -> the bar goes there.

1. BUILT-IN WALL BAR ('Deck & Terrace Garden – Bar', L-shaped, anchored to the north wall, plinth to the deck, no gaps):
   - backbar x 4.60..6.00 against the north wall: old-teak ('V7 teak joinery') carcass on a recessed plinth, under-counter wine cooler with a
     teak-framed smoked-glass door + antique-brass bar pull (lit 2700 K, 6 different bottles racked), two fluted teak doors, 4 cm
     'Terrazzo worktop' top; full-height teak slat wall from the worktop to the 2.9 m wall head with end trims + top trim (the bath vent sits
     behind the slats); two floating teak shelves (hidden 2700 K LED channel behind a teak lip) - 3 bottles + a carafe / 2 wine glasses +
     an antique-brass bowl; two antique-brass globe sconces on the slat wall at 1.9 m;
   - counter return along the old deck's EAST edge x 6.00..6.34, y -0.69..-3.60 (fluted on all three faces), terrazzo top at 1.06 with a
     0.28 m knee overhang, antique-brass foot rail on three brackets; THREE teak stools with saffron cotton pads face EAST to the river bend
     (a ledge on the railing was rejected: guests would stand on the planter bed / turn their backs to the bar);
   - antique-brass tray with a decanter and two different glasses, a sansevieria in a teal-dyed jute basket.
2. RE-ORIENTED LOUNGE (all seats face the open SOUTH edge / river), the whole terrace decked: the soil ring round the deck becomes the same
   decking; a 0.42 m teak planter bed runs along the south balustrade (ferns, fountain grass, mondo grass, sansevieria in drifts, all
   < 0.6 m so the view stays open); jhoola 0.6 m nearer the view, armchairs face south in a shallow V, table + urli in front, dhurrie
   re-centred, pouf by the bar; hero colours teal / saffron / rani pink (swing cushions, armchair seats, pouf, stool pads, a pink glazed
   pot), one print (the dhurrie); swing chains rebuilt with 3.2 cm antique-brass links; max 2 of any pot / lantern.
3. BALUSTRADE: the 1.1 m solid plaster parapet hid the river from anyone seated (eye 1.15 m) -> cut to a 0.30 m upstand carrying clear glass
   panels between slim black steel posts with a teak handrail at 1.10 m (same height, same line).
4. RIVER VIEW: the camera-ray world (what windows show) = the scene's own sky + a float panorama band (lat -60..+10 deg) of a procedural 3D
   river landscape rendered once with mods/v7_river.py (same sun lamp, same sky, cached in S/assets/river/); it replaces the old kloofendal
   ground + the beige horizon haze band. Lighting rays still see the unchanged sky HDRI, so interior lighting is unchanged.
5. ROUND 3 (review v8 deck r2): bar joinery, planter bed, handrails and jhoola frame on 'V7 deck old teak' (the flat's packed teak-veneer
   scan graded to #6b4428-#8a5a30, per-object offset and +-5 % value variation, AO in the flutes / slat gaps); one black-stained backer
   behind the slats (the bath vent no longer reads through); concealed floating-shelf fixings (no brass straps); 2700 K blackbody
   everywhere: LED channels at 12 W/m + an under-shelf wash, up/down scallop spots at each globe sconce, cooler lamp; the world's 'deck
   dusk' switch (blue-hour gradient sky + dimmed landscape for camera rays) and a softer, hazier day sky; camera rays that pass straight
   through refractive glass see the same plate as above the handrail; pano v5 (planted riverbank, v7_river.py); jhoola / table / chairs
   shifted to open a clear sight line to the bar for the hero shot, pouf beside the jhoola; Master Balcony glass gets a teak handrail +
   corner posts; every free-standing piece settled onto the deck boards (-0.02) or the dhurrie (thinned to 5 mm).
"""
import bpy, bmesh, math, os, sys, random, subprocess
from mathutils import Vector, Matrix

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path: sys.path.insert(0, _HERE)
import common as C
from common import mat, col, P, obj_from_bm, smooth, new_root, adopt, box, cyl
import decor, lamps, seating
import kitchen as K
import v7_main_kitchen as MK
import v5_baths as VB
from decor import _N, _math, _mixc, _ramp, _noise, _bump

S = C.S
LOG = print
ROOM = 'Deck & Terrace Garden'
PFX = ROOM + ' – '
WALL_Y = -0.6925; WALL_Y2 = -0.5125; WALL_STEP_X = 6.221
FLOOR_Z = -0.02
DECK = (1.231, -4.303, 6.341, -0.7125)
PANO_DIR = os.path.join(S, 'assets', 'river'); PANO = os.environ.get('DECK_PANO') or os.path.join(PANO_DIR, 'river_pano_v5.exr')
LAT0, LAT1 = -60.0, 10.0
WARM = (1.0, 0.76, 0.54)

def _T(x=0, y=0, z=0): return Matrix.Translation((x, y, z))
def _RZ(d): return Matrix.Rotation(math.radians(d), 4, 'Z')
def _coll(name):
    c = bpy.data.collections.get(name)
    if not c: c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c)
    return c
def _link(o, c):
    for u in list(o.users_collection): u.objects.unlink(o)
    c.objects.link(o)
    for ch in o.children: _link(ch, c)

# ================================================================================================ 2. layout
def _bbox(root):
    objs = [o for o in C.family(root) if o.type == 'MESH']
    if not objs: return None
    lo, hi = C.bounds(objs); return lo, hi

def _place(name, cx, cy, rot=None):
    """move a root so the centre of its bounding box lands on (cx, cy); rot = new z rotation in degrees about the box centre"""
    o = bpy.data.objects.get(PFX + name)
    if not o: LOG('v7 deck: (missing)', name); return None
    bb = _bbox(o)
    if rot is not None and bb:
        c = (bb[0] + bb[1]) / 2; piv = Vector((c.x, c.y, 0)); d = math.radians(rot) - o.rotation_euler.z
        o.matrix_world = _T(*piv) @ _RZ(math.degrees(d)) @ _T(*(-piv)) @ o.matrix_world
        bpy.context.view_layer.update(); bb = _bbox(o)
    if bb:
        c = (bb[0] + bb[1]) / 2; o.location.x += cx - c.x; o.location.y += cy - c.y
    else:
        o.location.x, o.location.y = cx, cy
    bpy.context.view_layer.update(); return o

LAYOUT = [  # name, bbox centre x, y, rotation (deg, None = keep)  -- the whole terrace is decked now (see deck_garden())
    ('Jhoola swing #154', 2.45, -2.70, None),            # faces S; 0.6 m nearer the balustrade; west of the bar hero sight line
    ('Round table #157', 2.57, -3.85, None),
    ('Urli #158', 2.63, -3.85, None),
    ('Armchair #155', 1.75, -4.25, 10.0),                # front (-Y) faces the river, a shallow V either side of the table
    ('Armchair #156', 3.40, -4.25, -10.0),
    ('Rug #153', 2.58, -3.50, None),
    ('Pouf #159', 1.80, -3.43, None),                    # with the seating group: between the jhoola and the west armchair
    ('Lantern #162', 6.17, -3.25, None),                 # onto the bar return near its south end (lifted in relayout, 2200 K candle light)
    ('Lantern #165', 6.80, -0.78, None),
    ('Tree #170 planter', 7.20, -4.74, None),            # the two big tree pots stand south of the bar's sight line east to the river bend
    ('Tree #169 planter', 8.85, -4.40, None),
    ('Tulsi planter #171', 1.60, -1.25, None),           # north-west corner by the family slider: out of the bar, seat and outward views
]

DROP = ['Lantern #163', 'Lantern #164', 'Pot plant #168', 'Pot plant #183', 'Pot plant #184', 'Pot plant #185', 'Plant #161',
        'Plant #160', 'Pot plant #166', 'Pot plant #167']   # max 2 of any decor piece; the urn by the family slider + the white pots at the living threshold go

def relayout():
    for n in DROP:
        o = bpy.data.objects.get(PFX + n)
        if o:
            for q in C.family(o)[::-1]: bpy.data.objects.remove(q, do_unlink=True)
            LOG('v7 deck: removed', n)
    moved = []
    for name, x, y, r in LAYOUT:
        o = _place(name, x, y, r)
        if o: moved.append(name)
    lan = bpy.data.objects.get(PFX + 'Lantern #162'); tab = bpy.data.objects.get(PFX + 'Round table #157')
    if lan and tab:
        bpy.context.view_layer.update(); lan.location.z += TOP_P[1] + 0.0005 - _bbox(lan)[0].z; bpy.context.view_layer.update()
        lo, hi = _bbox(lan); c = (lo + hi) / 2
        li = VB._light(PFX + 'Lantern #162 candle', 'POINT', (c.x, c.y, lo.z + (hi.z - lo.z) * 0.35), 2.5, size=0.015)
        li.data.temperature = 2100.0
        li.data.color = (1, 1, 1); li.data.use_temperature = True; li.data.temperature = 2200.0
        mw = li.matrix_world.copy(); li.parent = lan; li.matrix_world = mw
    tl = bpy.data.objects.get(PFX + 'Tulsi planter #171')               # the painted red pedestal becomes a plain terracotta urn (3 hero colours only)
    if tl:
        terra = mat('V7 deck terracotta', '#a8583a', 0.8)
        for q in C.family(tl):
            if q.type == 'MESH':
                for sl in q.material_slots:
                    if sl.material and not any(k in sl.material.name.lower() for k in ('leaf', 'leaves', 'stem', 'soil', 'plant', 'tulsi_l', 'green', 'pebble')): sl.material = terra
    LOG('v7 deck: re-laid', len(moved), 'pieces')
    return moved

SETTLE_FIRST = ['Rug #153']
def settle(log=print):
    """the deck boards are at FLOOR_Z (-0.02); v5 furniture stands at 0.0 -> every free-standing deck piece is dropped onto whatever is
    under it (the deck, or the dhurrie for pieces standing on it).  The dhurrie is first thinned to a 5 mm flat-weave."""
    sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
    rug = bpy.data.objects.get(PFX + 'Rug #153')
    if rug:
        ms = [q for q in C.family(rug) if q.type == 'MESH']; lo, hi = C.bounds(ms); t = hi.z - lo.z
        if t > 0.006: rug.scale.z *= 0.005 / t; bpy.context.view_layer.update()
        rug.location.z += FLOOR_Z + 0.0005 - C.bounds(ms)[0].z; bpy.context.view_layer.update()       # flat on the deck boards
    roots = [o for o in bpy.data.objects if o.parent is None and o.name.startswith(PFX) and o.name not in (PFX + 'Bar', PFX + 'Rug #153') and not any(k in o.name for k in
             ('Glass balustrade', 'Planter bed', 'Shrub'))]
    roots.sort(key=lambda o: (0 if any(o.name.endswith(n) for n in SETTLE_FIRST) else 1, C.bounds([q for q in C.family(o) if q.type == 'MESH'] or [o])[0].z if any(q.type == 'MESH' for q in C.family(o)) else 9))
    n = 0
    for r in roots:
        fam = C.family(r); ms = [q for q in fam if q.type == 'MESH']
        if not ms: continue
        z0 = C.bounds(ms)[0].z
        hide = [q for q in ms if not q.hide_viewport]
        for q in hide: q.hide_viewport = True
        bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); best = None
        for q in ms:
            M = q.matrix_world
            for v in q.data.vertices:
                p = M @ v.co
                if p.z > z0 + 0.012: continue
                hit, loc, *_ = sc.ray_cast(dg, p + Vector((0, 0, 0.0005 if r == rug else 0.006)), Vector((0, 0, -1)), distance=0.3)
                if hit: best = loc.z if best is None else max(best, loc.z)
        for q in hide: q.hide_viewport = False
        if best is not None and abs(best - z0) > 1e-4:
            r.location.z += best - z0 + 0.0005; n += 1
        bpy.context.view_layer.update()
    log('v7 deck: settled', n, 'free-standing pieces onto the deck boards / dhurrie')

# ================================================================================================ materials
TEAK_LO, TEAK_HI = '#6b4428', '#8a5a30'          # STYLE.md old-teak range
TEAK_AVG = '#82582c'                             # graded albedo average of the deck old teak
def m_teak():
    """deck old teak: the flat's own teak veneer scan (the packed 'teak_veneer' set used by 'Door teak' / 'Baths teak'), graded into the
    STYLE old-teak range #6b4428-#8a5a30, satin.  Grain runs up the uprights (slats, flutes, posts) and along X on level faces; every
    object gets its own texture offset and a +-5 % value / small hue shift (board-to-board variation); an AO term darkens the flute valleys,
    the slat gaps and the shelf undersides."""
    name = 'V7 deck old teak'
    m = bpy.data.materials.get(name)
    if m: return m
    imgs = {k: bpy.data.images.get(f'teak_veneer_{k}_2k.jpg') for k in ('diff', 'rough', 'nor_gl')}
    if imgs['diff'] is None:                             # no scan available: the procedural old-teak fallback
        return K.wood_material(name, 'wood_teak', ['teak_veneer'], '#7b4f2c', tile=0.9, rough_mul=0.95, rough_add=0.1)
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; p = P(m); L = nt.links.new
    tc = _N(nt, 'TexCoord'); geo = _N(nt, 'NewGeometry'); oi = _N(nt, 'ObjectInfo')
    sep = _N(nt, 'SeparateXYZ'); L(geo.outputs['Normal'], sep.inputs[0])
    lvl = _math(nt, 'GREATER_THAN', _math(nt, 'ABSOLUTE', sep.outputs['Z']), 0.7)
    so = _N(nt, 'SeparateXYZ'); L(tc.outputs['Object'], so.inputs[0])
    up = _N(nt, 'CombineXYZ'); L(so.outputs['Z'], up.inputs[0]); L(_math(nt, 'ADD', so.outputs['X'], so.outputs['Y']), up.inputs[1])
    fl = _N(nt, 'CombineXYZ'); L(so.outputs['X'], fl.inputs[0]); L(so.outputs['Y'], fl.inputs[1])
    mv = _N(nt, 'Mix'); mv.data_type = 'VECTOR'; L(lvl, mv.inputs[0]); L(up.outputs[0], mv.inputs[4]); L(fl.outputs[0], mv.inputs[5])
    off = _N(nt, 'CombineXYZ'); L(_math(nt, 'MULTIPLY', oi.outputs['Random'], 7.31), off.inputs[0]); L(_math(nt, 'MULTIPLY', oi.outputs['Random'], 3.17), off.inputs[1])
    va = _N(nt, 'VectorMath'); va.operation = 'MULTIPLY_ADD'; L(mv.outputs[1], va.inputs[0]); va.inputs[1].default_value = (0.85, 0.85, 0.85); L(off.outputs[0], va.inputs[2])
    tex = {}
    for k, im in imgs.items():
        if im is None: continue
        t = _N(nt, 'TexImage'); t.image = im; L(va.outputs[0], t.inputs['Vector']); tex[k] = t
        if k != 'diff':
            try: im.colorspace_settings.name = 'Non-Color'
            except Exception: pass
    # grade: scan mean (0.7016, 0.5044, 0.3460) linear -> TEAK_AVG.  Measured: graded scan average = #82582c sRGB, hue 30.7 deg, sat 0.66
    # (hue held a few degrees above #7b4f2c because sky fill pulls rendered teak towards red; review r3 asked for 26-30 deg in render)
    tgt = col(TEAK_AVG); gain = (tgt[0] / 0.7016, tgt[1] / 0.5044, tgt[2] / 0.3460)
    g = _N(nt, 'Mix'); g.data_type = 'RGBA'; g.blend_type = 'MULTIPLY'; g.inputs[0].default_value = 1.0; L(tex['diff'].outputs['Color'], g.inputs[6]); g.inputs[7].default_value = (*gain, 1)
    hsv = _N(nt, 'HueSaturation'); L(g.outputs[2], hsv.inputs['Color'])
    L(_math(nt, 'ADD', 0.494, _math(nt, 'MULTIPLY', oi.outputs['Random'], 0.012)), hsv.inputs['Hue'])            # +-2 deg per board
    L(_math(nt, 'ADD', 0.95, _math(nt, 'MULTIPLY', oi.outputs['Random'], 0.10)), hsv.inputs['Value'])
    ao = _N(nt, 'AmbientOcclusion'); ao.samples = 8; ao.inputs['Distance'].default_value = 0.012; ao.only_local = True     # only the flute valleys / slat gaps
    aom = _N(nt, 'MapRange'); L(ao.outputs['AO'], aom.inputs[0]); aom.inputs[3].default_value = 0.82; aom.inputs[4].default_value = 1.0
    dk = _N(nt, 'Mix'); dk.data_type = 'RGBA'; dk.blend_type = 'MULTIPLY'; dk.inputs[0].default_value = 1.0; L(hsv.outputs[0], dk.inputs[6])
    cm = _N(nt, 'CombineColor'); [L(aom.outputs[0], cm.inputs[i]) for i in range(3)]; L(cm.outputs[0], dk.inputs[7])
    L(dk.outputs[2], p.inputs['Base Color'])
    if 'rough' in tex:
        rr = _N(nt, 'MapRange'); L(tex['rough'].outputs['Color'], rr.inputs[0]); rr.inputs[3].default_value = 0.45; rr.inputs[4].default_value = 0.55; L(rr.outputs[0], p.inputs['Roughness'])
    else: p.inputs['Roughness'].default_value = 0.5
    if 'nor_gl' in tex:
        nm = _N(nt, 'NormalMap'); nm.inputs['Strength'].default_value = 0.35; L(tex['nor_gl'].outputs['Color'], nm.inputs['Color']); L(nm.outputs[0], p.inputs['Normal'])
    try: p.inputs['Specular IOR Level'].default_value = 0.30         # oiled satin, no coat: low sky reflection (it read mauve)
    except Exception: pass
    return m

TZ_BASE = '#e8dfcc'
TZ_CHIPS = [(0.00, '#8f877c'), (0.22, '#b98a4a'), (0.40, '#a35a3a'), (0.56, '#6e4e36'), (0.70, '#c8b89a'), (0.84, '#9b958d'), (0.95, '#2f3a30')]
TZ_LAYERS = ((300.0, 0.30, 0.80), (120.0, 0.30, 0.70), (60.0, 0.28, 0.60), (30.0, 0.22, 0.45))   # (voronoi scale /m, radius, keep) -> 2, 5, 9, 15 mm chips
def m_terrazzo():
    """shared 'Terrazzo worktop', r4 spec (built here, or rebuilt in place if another module made it first): warm cream base #e4dccb with a
    faint binder cloud, dense multi-size chips 2-15 mm (warm grey, ochre, terracotta, brown, beige, grey, a little green-black), honed
    roughness 0.40-0.45, specular 0.3 so the shaded top does not mirror the blue sky"""
    m = bpy.data.materials.get('Terrazzo worktop')
    if m and m.get('deck_r4'): return m
    if not m: m = bpy.data.materials.new('Terrazzo worktop'); m.use_nodes = True
    nt = m.node_tree; L = nt.links.new
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial'); p = nt.nodes.new('ShaderNodeBsdfPrincipled'); L(p.outputs[0], out.inputs['Surface'])
    vec = _N(nt, 'TexCoord').outputs['Object']
    c = col(TZ_BASE); base = _ramp(nt, _noise(nt, vec, 2.5, 4.0), [(0.3, tuple(v * 0.965 for v in c)), (0.7, c)])
    for scale, thr, keep in TZ_LAYERS:
        v = _N(nt, 'TexVoronoi', Scale=scale, Randomness=1.0); L(vec, v.inputs['Vector'])
        sep = _N(nt, 'SeparateColor'); L(v.outputs['Color'], sep.inputs[0])
        mk = _math(nt, 'MULTIPLY', _math(nt, 'LESS_THAN', v.outputs['Distance'], thr), _math(nt, 'LESS_THAN', sep.outputs[1], keep))
        chip = _ramp(nt, sep.outputs[0], [(pos, col(h)) for pos, h in TZ_CHIPS], interp='CONSTANT')
        base = _mixc(nt, mk, base, chip)
    L(base, p.inputs['Base Color'])
    rr = _N(nt, 'MapRange'); L(_noise(nt, vec, 6.0, 2.0), rr.inputs[0]); rr.inputs[3].default_value = 0.48; rr.inputs[4].default_value = 0.52; L(rr.outputs[0], p.inputs['Roughness'])
    p.inputs['Specular IOR Level'].default_value = 0.20
    L(_bump(nt, _noise(nt, vec, 900.0, 1.0), 0.03, 0.0002), p.inputs['Normal'])
    m['deck_r4'] = 1
    return m
def m_brass(): return MK.antique_brass()               # shared 'Antique brass'

def m_fabric(name, hexc, sheen=0.35):
    m = bpy.data.materials.get(name)
    if m: return m
    m, nt, p = VB._new(name); L = nt.links.new; vec = VB._wpos(nt)
    c = col(hexc); L(_mixc(nt, _math(nt, 'MULTIPLY', _noise(nt, vec, 9.0, 3.0), 0.5), c, tuple(v * 0.82 for v in c)), p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.88; p.inputs['Sheen Weight'].default_value = sheen; p.inputs['Sheen Tint'].default_value = (*c, 1)
    L(_bump(nt, _noise(nt, vec, 900.0, 1.0), 0.12, 0.0004), p.inputs['Normal']); return m

HERO = {'teal': '#1d6b68', 'saffron': '#e2962a', 'pink': '#c7346f'}     # deck hero colours, each used 3+ times
def m_hero(k): return m_fabric('V7 deck cotton ' + k, HERO[k], sheen=0.08)          # low sheen: true colour, not washed out

def m_bottle(name, tint, dens=1.0):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.remove(P(m)); out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    tr = _N(nt, 'BsdfTransparent'); tr.inputs['Color'].default_value = (*col(tint), 1); gl = _N(nt, 'BsdfGlossy', Roughness=0.04); fr = _N(nt, 'Fresnel', IOR=1.5)
    df = _N(nt, 'BsdfDiffuse'); df.inputs['Color'].default_value = (*[c * 0.5 for c in col(tint)], 1)
    m1 = _N(nt, 'MixShader'); m1.inputs[0].default_value = 0.25 * dens; nt.links.new(tr.outputs[0], m1.inputs[1]); nt.links.new(df.outputs[0], m1.inputs[2])
    mx = _N(nt, 'MixShader'); nt.links.new(_math(nt, 'MULTIPLY', fr.outputs[0], 1.6, clamp=True), mx.inputs[0]); nt.links.new(m1.outputs[0], mx.inputs[1]); nt.links.new(gl.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs['Surface']); return m

def m_balustrade_glass():
    """low-iron balustrade glass with an anti-reflective feel: transparent + a weak Fresnel gloss (so interior lamps / the room do not mirror
    across the river plate)"""
    m = bpy.data.materials.get('V7 deck balustrade glass')
    if m: return m
    m = bpy.data.materials.new('V7 deck balustrade glass'); m.use_nodes = True; nt = m.node_tree; nt.nodes.remove(P(m)); out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    tr = _N(nt, 'BsdfTransparent'); tr.inputs['Color'].default_value = (0.95, 0.97, 0.96, 1); gl = _N(nt, 'BsdfGlossy', Roughness=0.02); fr = _N(nt, 'Fresnel', IOR=1.5)
    mx = _N(nt, 'MixShader'); nt.links.new(_math(nt, 'MULTIPLY', fr.outputs[0], 0.22, clamp=True), mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(gl.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs['Surface']); return m
def m_deck_opal():
    """deck sconce globe: opal glass whose 2700 K glow falls off from the centre to the rim (keeps its form, never a flat clipped disc);
    'sconce level' (material value node) scales the glow -- the preview script drops it to 10 % in daylight views"""
    m = bpy.data.materials.get('V7 deck opal globe')
    if m: return m
    m = bpy.data.materials.new('V7 deck opal globe'); m.use_nodes = True; nt = m.node_tree; p = P(m); L = nt.links.new
    p.inputs['Base Color'].default_value = (*col('#f4eee4'), 1); p.inputs['Roughness'].default_value = 0.35; p.inputs['Subsurface Weight'].default_value = 0.3
    bb = _N(nt, 'Blackbody'); bb.inputs['Temperature'].default_value = 2700.0; L(bb.outputs[0], p.inputs['Emission Color'])
    lv = _N(nt, 'Value'); lv.name = lv.label = 'sconce level'; lv.outputs[0].default_value = 1.0
    lw = _N(nt, 'LayerWeight', Blend=0.6)
    fall = _math(nt, 'POWER', _math(nt, 'SUBTRACT', 1.0, lw.outputs['Facing']), 1.6)                  # 1 at the centre -> 0 at the rim
    L(_math(nt, 'MULTIPLY', _math(nt, 'MULTIPLY_ADD', fall, 0.75, 0.11), lv.outputs[0]), p.inputs['Emission Strength'])   # -40 % (r6)
    return m
def m_black_steel(): return mat('V7 deck black steel', '#141312', 0.42, 0.85)
def m_smoked_glass(): return mat('V7 deck smoked glass', '#6a5a48', 0.03, 0.0, Transmission_Weight=0.92, IOR=1.5)
def _m_bb(name, strength):
    """diffuser / lamp emission at 2700 K blackbody"""
    m = bpy.data.materials.get(name)
    if m: return m
    m = mat(name, '#fff0dc', 0.4, 0.0, Emission_Strength=strength); nt = m.node_tree
    bb = nt.nodes.new('ShaderNodeBlackbody'); bb.inputs['Temperature'].default_value = 2700.0; nt.links.new(bb.outputs[0], P(m).inputs['Emission Color'])
    return m
def m_cooler_glow(): return _m_bb('V7 deck cooler glow', 14.0)
def m_led(): return _m_bb('V7 deck LED', 14.0)

# ================================================================================================ geometry helpers
def _box(name, x0, x1, y0, y1, z0, z1, m, bevel=0.004):
    return box(name, (x1 - x0, y1 - y0, z1 - z0), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), m, bevel=bevel)

def _reeds(name, axis, a0, a1, fixed, z0, z1, m, face_sign, r=0.0115, pitch=0.023):
    """vertical reeds (half-round flutes) along x (axis='x', face at y=fixed) or y (axis='y', face at x=fixed), bulging to face_sign"""
    b = decor._B(); n = max(2, int((a1 - a0) / pitch)); step = (a1 - a0) / n; seg = 10
    for i in range(n):
        c = a0 + step * (i + 0.5); rr = step / 2 * 1.02
        ring = []
        for j in range(seg + 1):
            t = math.pi * j / seg; u = -math.cos(t) * rr; w = math.sin(t) * rr * 0.75 * face_sign
            ring.append((c + u, fixed + w) if axis == 'x' else (fixed + w, c + u))
        lo = [b.v((p[0], p[1], z0)) for p in ring]; hi = [b.v((p[0], p[1], z1)) for p in ring]
        for j in range(seg):
            f = b.face((lo[j], lo[j + 1], hi[j + 1], hi[j]), m)
    o = b.obj(name, angle=80); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    # make normals point outwards (towards face_sign)
    for f in bm.faces:
        nrm = f.normal.y if axis == 'x' else f.normal.x
        if nrm * face_sign < -0.2: f.normal_flip()
    bm.to_mesh(o.data); bm.free()
    for pl in o.data.polygons: pl.use_smooth = True
    return o

def _lathe(name, prof, m, seg=32):
    b = decor._B(); b.lathe(prof, m, seg=seg); o = b.obj(name, angle=60)
    for pl in o.data.polygons: pl.use_smooth = True
    return o

def _bottle(name, kind, m, cap):
    if kind == 'wine':
        prof = [(0, 0), (0.037, 0), (0.038, 0.01), (0.038, 0.2), (0.033, 0.23), (0.016, 0.26), (0.014, 0.31), (0, 0.31)]
    elif kind == 'spirit':
        prof = [(0, 0), (0.042, 0), (0.044, 0.01), (0.044, 0.17), (0.038, 0.19), (0.018, 0.205), (0.016, 0.24), (0, 0.24)]
    elif kind == 'gin':
        prof = [(0, 0), (0.034, 0), (0.036, 0.01), (0.036, 0.25), (0.03, 0.27), (0.014, 0.29), (0.013, 0.33), (0, 0.33)]
    elif kind == 'flask':
        prof = [(0, 0), (0.05, 0), (0.052, 0.012), (0.05, 0.12), (0.03, 0.15), (0.017, 0.16), (0.017, 0.19), (0, 0.19)]
    else:  # squat decanter
        prof = [(0, 0), (0.05, 0), (0.07, 0.04), (0.07, 0.12), (0.045, 0.17), (0.02, 0.19), (0.02, 0.22), (0, 0.22)]
    o = _lathe(name, prof, m, 36); top = prof[-2][1]
    c = cyl(name + ' cap', prof[-2][0] + 0.002, 0.03, (0, 0, top - 0.012), cap, segments=16, bevel=0.002); c.parent = o
    return o

def _wineglass(name, m):
    return _lathe(name, [(0, 0), (0.035, 0), (0.035, 0.003), (0.005, 0.006), (0.004, 0.09), (0.03, 0.12), (0.042, 0.17), (0.036, 0.21), (0.034, 0.21),
                         (0.04, 0.17), (0.028, 0.124), (0, 0.105)], m, 36)

def _tumbler(name, m, h=0.095, r=0.036):
    return _lathe(name, [(0, 0), (r * 0.92, 0), (r, h), (r - 0.003, h), (r * 0.92 - 0.003, 0.008), (0, 0.008)], m, 32)

# ================================================================================================ 1. bar
XB0, XB1 = 4.60, 6.00          # backbar
YF = WALL_Y - 0.42             # backbar carcass face -1.1125
XP0, XP1 = 6.00, 6.341         # counter body (east edge of the old deck)
YP1 = -3.60                    # counter south end
TOP_B = (0.88, 0.92); TOP_P = (1.02, 1.06); PL = 0.10
STOOLS_Y = (-2.66, -3.28); STOOL_X = 5.47   # two stools: 1.29 m clear between the backbar door fronts (y -1.107) and stool 1 (edge y -2.40)
SLAT_TOP = 2.86                # under the 2.9 m wall head / coping
SH0, SH1 = 4.92, 5.68          # floating shelves (between the sconces)
SCONCE_X = (4.78, 5.82); SCONCE_Z = 1.90
VENT = (5.10, 5.67, 1.83, 2.32)

def build_bar():
    coll = _coll(ROOM); teak = m_teak(); tz = m_terrazzo(); brass = m_brass(); steel = m_black_steel()
    dark = mat('V7 deck plinth', '#2b2119', 0.7); parts = []; rng = random.Random(7)
    A = parts.append
    # ---------------------------------------------------------------- backbar carcass
    A(_box('Bar backbar plinth', XB0 + 0.02, XB1, WALL_Y - 0.37, WALL_Y - 0.001, FLOOR_Z + 0.001, PL, dark, 0.003))
    A(_box('Bar backbar top', XB0 - 0.015, XB1, YF - 0.03, WALL_Y, TOP_B[0], TOP_B[1], tz, 0.003))
    cx0, cx1, cz0, cz1 = XB0 + 0.02, XB0 + 0.62, PL + 0.02, TOP_B[0] - 0.02
    fr = 0.045
    A(_box('Bar backbar carcass', cx1, XB1, YF + 0.02, WALL_Y, PL, TOP_B[0], teak, 0.004))
    A(_box('Bar backbar end panel', XB0, cx0 + 0.01, YF - 0.02, WALL_Y, PL, TOP_B[0], teak, 0.004))
    A(_box('Bar cooler top panel', cx0, cx1, YF + 0.02, WALL_Y, cz1, TOP_B[0], teak, 0.003))
    A(_box('Bar cooler floor', cx0, cx1, YF + 0.02, WALL_Y, PL, cz0, teak, 0.003))
    A(_box('Bar cooler side', cx1 - 0.012, cx1, YF + 0.02, WALL_Y, PL, TOP_B[0], teak, 0.003))
    A(_box('Bar cooler interior back', cx0, cx1, WALL_Y - 0.04, WALL_Y - 0.02, cz0, cz1, mat('V7 deck cooler back', '#8a8178', 0.6), 0.0))   # warm-grey back panel
    # glass door: teak frame proud of the carcass with a 3 mm shadow reveal, smoked glass, antique-brass bar pull
    dx0, dx1, dz0, dz1 = cx0 + 0.003, cx1 - 0.003, cz0 + 0.003, cz1 - 0.003; yd0, yd1 = YF - 0.022, YF + 0.0
    for nm, (a0, a1, b0, b1) in {'l': (dx0, dx0 + fr, dz0, dz1), 'r': (dx1 - fr, dx1, dz0, dz1), 'b': (dx0 + fr, dx1 - fr, dz0, dz0 + fr), 't': (dx0 + fr, dx1 - fr, dz1 - fr, dz1)}.items():
        A(_box('Bar cooler door frame ' + nm, a0, a1, yd0, yd1, b0, b1, teak, 0.003))
    A(_box('Bar cooler door glass', dx0 + fr - 0.004, dx1 - fr + 0.004, yd0 + 0.008, yd0 + 0.014, dz0 + fr - 0.004, dz1 - fr + 0.004, m_smoked_glass(), 0.0))
    px = dx1 - fr / 2
    A(cyl('Bar cooler door pull', 0.007, 0.30, (px, yd0 - 0.032, (dz0 + dz1) / 2), brass, segments=16, bevel=0.002))
    for dz in (-0.12, 0.12):
        A(cyl(f'Bar cooler door pull post {dz:+.2f}', 0.005, 0.032, (px, yd0 - 0.016, (dz0 + dz1) / 2 + dz), brass, segments=12, axis='Y'))
    A(_box('Bar cooler light', cx0 + 0.03, cx1 - 0.03, YF + 0.05, YF + 0.07, cz1 - 0.02, cz1 - 0.008, m_cooler_glow(), 0.0))
    A(_box('Bar cooler lip', cx0 + 0.01, cx1 - 0.01, YF + 0.02, YF + 0.035, cz1 - 0.045, cz1, teak, 0.002))
    bot_m = [m_bottle('V7 deck bottle green', '#2f4a2a', 2.0), m_bottle('V7 deck bottle amber', '#6b3a12', 2.0), m_bottle('V7 deck bottle smoke', '#3a3530', 2.2),
             m_bottle('V7 deck bottle olive', '#4a4a22', 2.0), m_bottle('V7 deck bottle ruby', '#4a1418', 2.2), m_bottle('V7 deck bottle flint', '#c9d2c4', 0.8)]
    foil = [mat('V7 deck foil burgundy', '#5a1a1e', 0.35, 0.6), mat('V7 deck foil gold', '#9a7a3a', 0.3, 0.9), mat('V7 deck foil cream', '#e6dcc6', 0.5), mat('V7 deck foil black', '#1a1816', 0.4, 0.5), mat('V7 deck cork', '#a8845a', 0.8)]
    for row in range(2):
        z = cz0 + 0.09 + row * 0.22
        A(_box(f'Bar cooler rack {row}', cx0 + 0.01, cx1 - 0.02, WALL_Y - 0.36, YF + 0.06, z - 0.05, z - 0.042, teak, 0.002))
        for k in range(3):
            rad = rng.uniform(0.034, 0.042); ln = rng.uniform(0.25, 0.30); x = cx0 + 0.13 + k * 0.155 + rng.uniform(-0.012, 0.012)
            A(cyl(f'Bar cooler bottle {row}{k}', rad, ln, (x, YF + 0.11 + ln / 2, z - 0.042 + rad), bot_m[row * 3 + k], segments=24, axis='Y', bevel=0.006))
            A(cyl(f'Bar cooler bottle neck {row}{k}', 0.0145, 0.06, (x, YF + 0.082, z - 0.042 + rad), foil[(row * 2 + k) % 5], segments=14, axis='Y', bevel=0.003))
    d0 = cx1 + 0.003
    for i in range(2):
        a0 = d0 + i * (XB1 - d0) / 2 + 0.002; a1 = d0 + (i + 1) * (XB1 - d0) / 2 - 0.002
        A(_box(f'Bar door {i}', a0, a1, YF - 0.006, YF + 0.012, PL + 0.004, TOP_B[0] - 0.004, teak, 0.003))
        A(_reeds(f'Bar door flutes {i}', 'x', a0 + 0.012, a1 - 0.012, YF - 0.006, PL + 0.03, TOP_B[0] - 0.03, teak, -1))
        kx = a1 - 0.04 if i == 0 else a0 + 0.04
        A(cyl(f'Bar door knob {i}', 0.013, 0.024, (kx, YF - 0.026, TOP_B[0] - 0.12), brass, segments=20, axis='Y', bevel=0.003))
    # ---------------------------------------------------------------- full-height slat wall: counter -> wall head, end trims, vent behind the slats
    sx0, sx1 = XB0, WALL_STEP_X; n = int((sx1 - sx0) / 0.05)
    vx0, vx1, vz0, vz1 = VENT
    backer = mat('V7 deck black-stained backer', '#121010', 0.8)
    A(_box('Bar slat backer', sx0, sx1, WALL_Y - 0.010, WALL_Y - 0.001, TOP_B[1], SLAT_TOP, backer, 0.0))
    for i in range(n):
        x = sx0 + (i + 0.5) * (sx1 - sx0) / n; z0 = TOP_P[1] if x > XP0 - 0.025 else TOP_B[1]
        A(_box(f'Bar slat {i}', x - 0.019, x + 0.019, WALL_Y - 0.028, WALL_Y - 0.008, z0, SLAT_TOP, teak, 0.003))
    A(_box('Bar slat trim w', sx0 - 0.032, sx0, WALL_Y - 0.045, WALL_Y, TOP_B[1], SLAT_TOP + 0.02, teak, 0.004))
    A(_box('Bar slat trim e', sx1 - 0.002, sx1 + 0.03, WALL_Y - 0.045, WALL_Y, TOP_P[1], SLAT_TOP + 0.02, teak, 0.004))
    A(_box('Bar slat trim top', sx0 - 0.032, sx1 + 0.03, WALL_Y - 0.05, WALL_Y, SLAT_TOP, SLAT_TOP + 0.04, teak, 0.004))
    for k, z in enumerate((1.30, 1.62)):
        A(_box(f'Bar shelf {k}', SH0, SH1, WALL_Y - 0.27, WALL_Y - 0.028, z, z + 0.05, teak, 0.006))
        # concealed floating-shelf fixings: steel rods drilled into the shelf core (not modelled, nothing shows)
        A(_box(f'Bar shelf lip {k}', SH0, SH1, WALL_Y - 0.27, WALL_Y - 0.255, z - 0.028, z + 0.002, teak, 0.002))
        A(_box(f'Bar shelf LED {k}', SH0 + 0.04, SH1 - 0.04, WALL_Y - 0.25, WALL_Y - 0.238, z - 0.006, z - 0.002, m_led(), 0.0))
    # lower shelf: 3 bottles + a carafe; upper shelf: 2 wine glasses + a small antique-brass bowl
    z1 = 1.35
    clear = VB.m_clear_glass('V7 deck glassware', '#f3f7f4', 0.01, 1.5)
    for k, (x, kind, mm, cap) in enumerate(((SH0 + 0.10, 'wine', bot_m[0], foil[0]), (SH0 + 0.21, 'gin', bot_m[5], brass), (SH0 + 0.33, 'spirit', bot_m[1], dark))):
        o = _bottle(f'Bar bottle {k}', kind, mm, cap); o.location = (x, WALL_Y - 0.15, z1); A(o)
    car = _lathe('Bar carafe', [(0, 0), (0.045, 0), (0.05, 0.02), (0.052, 0.11), (0.03, 0.17), (0.026, 0.23), (0.031, 0.25), (0.027, 0.25), (0.022, 0.23), (0.026, 0.17), (0.047, 0.11), (0.045, 0.024), (0, 0.006)], clear, 40)
    car.location = (SH1 - 0.16, WALL_Y - 0.15, z1); A(car)
    for k, (x, h, r) in enumerate(((SH0 + 0.12, 0.10, 0.036), (SH0 + 0.23, 0.085, 0.042))):      # two tumblers (stemmed glasses read as floating bowls from below)
        o = _tumbler(f'Bar shelf tumbler {k}', clear, h=h, r=r); o.location = (x, WALL_Y - 0.14, 1.67 + 0.0005); A(o)
    bowl = _lathe('Bar shelf brass bowl', [(0, 0), (0.05, 0), (0.09, 0.04), (0.095, 0.05), (0.088, 0.05), (0.045, 0.006), (0, 0.006)], brass, 40); bowl.location = (SH1 - 0.17, WALL_Y - 0.14, 1.67); A(bowl)
    for k, x in enumerate(SCONCE_X):
        sc = VB.make_globe_sconce(PFX + f'Bar sconce {k}', brass); sc.matrix_world = _T(x, WALL_Y - 0.028, SCONCE_Z) @ _RZ(0); A(sc)
        for q in C.family(sc):
            if q.type == 'MESH' and q.name.endswith('globe'): q.data.materials.clear(); q.data.materials.append(m_deck_opal())
    # ---------------------------------------------------------------- counter return along the east edge (fluted west, south and east faces)
    A(_box('Bar counter plinth', XP0 + 0.05, XP1 - 0.05, YP1 + 0.05, WALL_Y - 0.001, FLOOR_Z + 0.001, PL, dark, 0.003))
    A(_box('Bar counter body', XP0, XP1, YP1, WALL_Y, PL, TOP_P[0], teak, 0.004))
    A(_box('Bar counter recess filler', WALL_STEP_X + 0.001, XP1, WALL_Y - 0.01, WALL_Y2 - 0.001, 0.001, TOP_P[1], teak, 0.003))   # stands on the building floor (z 0) in the wall recess
    A(_reeds('Bar counter flutes', 'y', YP1 + 0.02, YF - 0.05, XP0, PL + 0.02, TOP_P[0] - 0.02, teak, -1))
    A(_reeds('Bar counter end flutes', 'x', XP0 + 0.015, XP1 - 0.015, YP1, PL + 0.02, TOP_P[0] - 0.02, teak, -1))
    A(_reeds('Bar counter east flutes', 'y', YP1 + 0.02, WALL_Y - 0.02, XP1, PL + 0.02, TOP_P[0] - 0.02, teak, 1))
    A(_box('Bar counter top', XP0 - 0.28, XP1 + 0.03, YP1 - 0.03, WALL_Y, TOP_P[0], TOP_P[1], tz, 0.003))
    # antique-brass foot rail lifted on three brackets, 0.22 m out from the fluted face
    rx, rz = XP0 - 0.22, 0.21
    A(VB._tube(PFX + 'Bar foot rail', [(rx, YF - 0.10, rz), (rx, YP1 + 0.10, rz)], 0.019, brass, 16))
    for y in (YF - 0.14, (YF + YP1) / 2, YP1 + 0.14):
        A(_box(f'Bar foot rail bracket {y:.2f}', rx, XP0 - 0.02, y - 0.012, y + 0.012, rz - 0.008, rz + 0.008, brass, 0.002))
        A(_box(f'Bar foot rail plate {y:.2f}', XP0 - 0.022, XP0 + 0.004, y - 0.03, y + 0.03, rz - 0.04, rz + 0.04, brass, 0.002))
    for y in (YF - 0.10, YP1 + 0.10):
        A(VB._tube(PFX + f'Bar foot rail end {y:.2f}', [(rx, y, rz), (rx, y, FLOOR_Z + 0.02)], 0.012, brass, 12))
    # counter styling: antique-brass tray + decanter + 2 different glasses; a sansevieria in a jute basket at the south end
    tray = _lathe('Bar tray', [(0, 0), (0.17, 0), (0.18, 0.02), (0.175, 0.02), (0.165, 0.004), (0, 0.004)], brass, 48); tray.location = (XP0 - 0.02, -1.62, TOP_P[1]); A(tray)
    dec = _bottle('Bar decanter', 'decanter', m_bottle('V7 deck decanter', '#d8b37a', 0.8), brass); dec.location = (XP0 - 0.05, -1.58, TOP_P[1] + 0.004); A(dec)
    o = _tumbler('Bar tumbler', clear); o.location = (XP0 + 0.04, -1.67, TOP_P[1] + 0.004); A(o)
    o = _tumbler('Bar rocks glass', clear, h=0.075, r=0.043); o.location = (XP0 + 0.02, -1.55, TOP_P[1] + 0.004); A(o)
    SPX, SPY, SPZ = XB0 + 0.16, WALL_Y - 0.24, TOP_B[1]
    sp = decor.make_planter(PFX + 'Bar snake plant', radius=0.10, height=0.17, style='basket', color='#1d6b68'); sp.location = (SPX, SPY, SPZ); A(sp)
    leafm = mat('V7 deck sansevieria', '#3f5a2c', 0.45); b = decor._B()
    for k in range(9):
        a = 2 * math.pi * k / 9 + rng.uniform(-0.2, 0.2); h = rng.uniform(0.28, 0.42); base = Vector((SPX + 0.03 * math.cos(a), SPY + 0.03 * math.sin(a), SPZ + 0.15))
        ax = Vector((0.18 * math.cos(a), 0.18 * math.sin(a), 1)).normalized(); b.leaf(base, ax, Vector((math.cos(a), math.sin(a), 0)), h, 0.045, leafm, fold=0.3, bend=0.05)
    A(b.obj(PFX + 'Bar snake plant leaves', angle=60))
    # ---------------------------------------------------------------- lights (all 2700 K, hidden from the camera)
    led_w = 12.0 * (SH1 - SH0 - 0.08)                     # 12 W per metre of LED channel
    for k, z in enumerate((1.285, 1.605)):
        A(VB._light(PFX + f'Bar shelf glow {k}', 'AREA', ((SH0 + SH1) / 2, WALL_Y - 0.2, z), led_w, aim=((SH0 + SH1) / 2, WALL_Y - 0.12, 0.0), shape='RECTANGLE', sx=SH1 - SH0 - 0.08, sy=0.02, spread=120))
    # the bottom shelf channel also washes the worktop / backsplash slats below the lower shelf
    A(VB._light(PFX + 'Bar under-shelf wash', 'AREA', ((SH0 + SH1) / 2, WALL_Y - 0.06, 1.27), led_w * 0.6, aim=((SH0 + SH1) / 2, WALL_Y - 0.03, 0.9), shape='RECTANGLE', sx=SH1 - SH0 - 0.08, sy=0.02, spread=100))
    # globe sconces: a scallop up and down the slats from each (narrow spots grazing the slat face) + the globe's own glow
    for k, x in enumerate(SCONCE_X):
        for dz, nm in ((1, 'up'), (-1, 'down')):
            A(VB._light(PFX + f'Bar sconce {k} scallop {nm}', 'SPOT', (x, WALL_Y - 0.075, SCONCE_Z + 0.08 * dz), 2.9, aim=(x, WALL_Y - 0.03, SCONCE_Z + 1.0 * dz), size=0.02, spot=58, blend=0.35))
    A(VB._light(PFX + 'Bar cooler lamp', 'AREA', ((cx0 + cx1) / 2, YF + 0.12, cz1 - 0.012), 14.0, aim=((cx0 + cx1) / 2, YF + 0.16, cz0), shape='RECTANGLE', sx=cx1 - cx0 - 0.08, sy=0.02, spread=150))
    # worktop-lip LED channels (2700 K, ~9 W/m): under the return's knee overhang and under the backbar worktop front -> warm pools on deck + fluting
    A(VB._light(PFX + 'Bar wall grazer', 'SPOT', (6.95, WALL_Y2 - 0.12, 0.45), 18.0, aim=(6.95, WALL_Y2 - 0.02, 2.8), size=0.02, spot=40, blend=0.6))   # 2700 K grazing uplight from the planter onto the render wall
    A(VB._light(PFX + 'Bar return warm fill', 'AREA', ((XP0 + XP1) / 2 - 0.1, (YP1 + YF) / 2, 2.6), 30.0, aim=((XP0 + XP1) / 2 - 0.1, (YP1 + YF) / 2, 0.0), shape='RECTANGLE', sx=0.6, sy=YF - YP1, spread=90))
    A(VB._light(PFX + 'Bar return lip LED', 'AREA', (XP0 - 0.25, (YP1 + YF) / 2, TOP_P[0] - 0.004), 9.0 * (YF - YP1), aim=(XP0 - 0.25, (YP1 + YF) / 2, 0.0), shape='RECTANGLE', sx=0.02, sy=YF - YP1 - 0.1, spread=140))
    A(VB._light(PFX + 'Bar backbar lip LED', 'AREA', ((XB0 + XB1) / 2, YF - 0.012, TOP_B[0] - 0.004), 9.0 * (XB1 - XB0), aim=((XB0 + XB1) / 2, YF - 0.012, 0.0), shape='RECTANGLE', sx=XB1 - XB0 - 0.1, sy=0.02, spread=140))
    for p_ in parts:
        if p_.name.startswith('Bar '): p_.name = PFX + p_.name
    for q in parts:
        for o in C.family(q):
            if o.type == 'LIGHT':
                o.data.color = (1, 1, 1)
                try: o.data.use_temperature = True; o.data.temperature = 2700.0
                except Exception: o.data.color = WARM
                try: o.visible_camera = False
                except Exception: pass
                if 'sconce' in o.name and o.data.type == 'POINT': o.data.energy = 2.5      # the globe lamp (-30 % vs r3)
    for q in parts:                               # one teak: per-part saturation trim so lit flutes / doors / slats all sample ~#8a5a30-#94613a
        if q.type != 'MESH': continue
        f = 0.75 if ('flutes' in q.name or 'Bar door' in q.name or 'counter body' in q.name) else (1.15 if 'Bar slat ' in q.name else None)
        if f is None: continue
        for sl in q.material_slots:
            if sl.material and sl.material.name == 'V7 deck old teak':
                nm = 'V7 deck old teak sat %.2f' % f; mm = bpy.data.materials.get(nm)
                if not mm:
                    mm = sl.material.copy(); mm.name = nm
                    for nd in mm.node_tree.nodes:
                        if nd.type == 'HUE_SAT': nd.inputs['Saturation'].default_value = f
                sl.material = mm
    root = new_root(PFX + 'Bar'); adopt(root, *[q for q in parts if q.parent is None]); root['dims'] = (XP1 - XB0, WALL_Y - YP1, TOP_P[1])
    _link(root, coll)
    # ---------------------------------------------------------------- stools: saffron cotton upholstered pads (no cane, no leather), antique-brass foot rings
    stools = []
    for k, y in enumerate(STOOLS_Y):
        s = seating.make_stool(PFX + f'Bar stool {k + 1}', height=0.76, wood='#6a4326', seat_color=HERO['saffron'])
        s.location = (STOOL_X, y, FLOOR_Z + 0.02); s.rotation_euler = (0, 0, math.radians(90 + 45)); _link(s, coll); stools.append(s)
        for o in C.family(s):
            if o.type == 'MESH':
                for sl in o.material_slots:
                    if sl.material and 'brass' in sl.material.name.lower(): sl.material = brass
                    elif sl.material and 'leather' in sl.material.name.lower(): sl.material = m_hero('saffron')     # cotton pad, no leather
                    elif sl.material and 'wood' in sl.material.name.lower(): sl.material = teak                    # ONE old teak on the deck
    LOG('v7 deck: bar built: backbar x %.2f..%.2f (face y %.3f), counter x %.2f..%.2f y %.2f..%.2f top %.2f, %d stools facing east'
        % (XB0, XB1, YF, XP0, XP1, WALL_Y, YP1, TOP_P[1], len(stools)))
    return root, stools

# ================================================================================================ 2b. decked terrace, planter bed, soft furnishings
BED = [(1.25, -5.96), (8.50, -5.96), (9.02, -5.81), (9.39, -5.46), (9.55, -5.00), (9.55, -4.85), (8.70, -5.40), (1.25, -5.40)]
BED_H = 0.42

def deck_floor():
    """the soil/turf ring round the timber deck becomes the same timber decking (one level), so the lounge and the bar stand on deck"""
    o = bpy.data.objects['Floor Deck & Terrace Garden']; me = o.data; M = o.matrix_world; Mi = M.inverted()
    deck_loops = [(li, me.vertices[me.loops[li].vertex_index].co) for p in me.polygons if p.material_index == 0 for li in p.loop_indices]
    uvl = me.uv_layers.active
    if uvl and len(deck_loops) >= 3:
        import numpy as np
        X = np.array([[(M @ co).x, (M @ co).y, 1.0] for _, co in deck_loops]); U = np.array([tuple(uvl.data[li].uv) for li, _ in deck_loops])
        A_, *_ = np.linalg.lstsq(X, U, rcond=None)
    for p in me.polygons: p.material_index = 0
    for v in me.vertices:
        w = M @ v.co; w.z = FLOOR_Z; v.co = Mi @ w
    if uvl and len(deck_loops) >= 3:
        for li in range(len(me.loops)):
            w = M @ me.vertices[me.loops[li].vertex_index].co; uvl.data[li].uv = tuple(np.array([w.x, w.y, 1.0]) @ A_)
    me.update(); LOG('v7 deck: terrace soil ring re-surfaced as timber decking')

def _blades(b, base, n, h, spread, m, rng, w=0.012, arch=0.25):
    """a clump of grass blades (thin curved strips) standing at base"""
    for k in range(n):
        a = rng.uniform(0, 2 * math.pi); r0 = rng.uniform(0, spread * 0.35); hh = h * rng.uniform(0.6, 1.1); lean = rng.uniform(0.15, 0.6) * spread
        d = Vector((math.cos(a), math.sin(a), 0)); side = Vector((-d.y, d.x, 0)) * w * rng.uniform(0.7, 1.2)
        p0 = Vector(base) + d * r0; prev = None
        for i in range(5):
            t = i / 4; p = p0 + Vector((0, 0, hh * t)) + d * (lean * t * t) - Vector((0, 0, arch * hh * t ** 3)); ww = side * (1 - t * 0.9)
            row = (b.v(tuple(p - ww)), b.v(tuple(p + ww)))
            if prev: b.face((prev[0], prev[1], row[1], row[0]), m)
            prev = row

def _offset_poly(pts, d):
    """offset a simple 2D polygon inwards by d (mitred corners)"""
    import numpy as np
    P_ = np.array(pts, float); n = len(P_); area = 0.5 * sum(P_[i, 0] * P_[(i + 1) % n, 1] - P_[(i + 1) % n, 0] * P_[i, 1] for i in range(n)); s = 1 if area > 0 else -1
    out = []
    for i in range(n):
        a, b, c = P_[i - 1], P_[i], P_[(i + 1) % n]
        e1 = (b - a) / np.linalg.norm(b - a); e2 = (c - b) / np.linalg.norm(c - b)
        n1 = s * np.array((-e1[1], e1[0])); n2 = s * np.array((-e2[1], e2[0])); m = n1 + n2; m /= np.linalg.norm(m)
        out.append(tuple(b + m * d / max(0.2, float(np.dot(m, n1)))))
    return out

def build_beds():
    coll = _coll(ROOM); teak = m_teak(); parts = []
    mulch = mat('V7 deck soil mulch', '#3a2a1c', 0.9)
    # WD-04 (v8_wallfix): a 740 mm structural column stands on the terrace edge -> the bed is built in two runs either side of it
    cols = []
    for o in bpy.data.objects:
        if o.type == 'MESH' and 'structural column' in o.name:
            lo, hi = C.bounds([o])
            if lo.y < -5.40 and hi.y > -5.96 and hi.x > 1.25 and lo.x < 8.7: cols.append((lo.x, hi.x))
    polys = [BED]
    if cols:
        c0, c1 = min(c[0] for c in cols), max(c[1] for c in cols)
        polys = [[(1.25, -5.96), (c0, -5.96), (c0, -5.40), (1.25, -5.40)], [(c1, -5.96)] + BED[1:-1] + [(c1, -5.40)]]
    for bi, poly in enumerate(polys):
        bm = bmesh.new(); vs = [bm.verts.new((x, y, FLOOR_Z + 0.001)) for x, y in _offset_poly(poly, 0.004)]; f = bm.faces.new(vs)   # 4 mm clear of parapet / walls / column
        if f.normal.z < 0: f.normal_flip()
        ex = bmesh.ops.extrude_face_region(bm, geom=[f]); top = [g for g in ex['geom'] if isinstance(g, bmesh.types.BMFace)][0]
        bmesh.ops.translate(bm, vec=(0, 0, BED_H), verts=top.verts)
        ins = bmesh.ops.inset_region(bm, faces=[top], thickness=0.045, depth=0.0)
        bmesh.ops.translate(bm, vec=(0, 0, -0.03), verts=top.verts)
        nm = PFX + 'Planter bed' + ('' if bi == 0 else f' {bi + 1}')
        me = bpy.data.meshes.new(nm); bm.to_mesh(me); bm.free(); me.materials.append(teak); me.materials.append(mulch)
        for p in me.polygons: p.material_index = 1 if (p.normal.z > 0.9 and p.center.z < FLOOR_Z + BED_H - 0.01) else 0
        bed = bpy.data.objects.new(nm, me); coll.objects.link(bed); parts.append(bed)
        if bi == 0: bed0 = bed
        bev = bed.modifiers.new('bevel', 'BEVEL'); bev.width = 0.004; bev.segments = 2; bev.limit_method = 'ANGLE'
    gaps = [(c[0] - 0.28, c[1] + 0.28) for c in cols]
    # planting: irregular drifts of 4 species (ferns re-used from the old lawn, fountain grass, mondo grass, sansevieria), all < 0.6 m
    zs = FLOOR_Z + BED_H - 0.03; rng = random.Random(11)
    ferns = [bpy.data.objects.get(PFX + f'Shrub #{n}') for n in range(172, 183)]; ferns = [q for q in ferns if q]
    grass_m = mat('V7 deck fountain grass', '#8f8a52', 0.6); mondo_m = mat('V7 deck mondo grass', '#24331c', 0.5); sans_m = mat('V7 deck sansevieria', '#3f5a2c', 0.45)
    gb = decor._B(); lb = decor._B()
    # r4 planting: irregular drifts at mixed heights over a continuous ground cover (no soil shows), randomised +-0.15 m / 0.7-1.3x / rotation:
    # fountain grass clumps 0.4-0.9 m, broad-leaf alocasia masses, ferns, sansevieria, one bird-of-paradise accent, and two trailing species
    # (creeping jenny lime, creeping fig dark) spilling 0.2-0.6 m over the deck-side lip
    jenny_m = mat('V7 deck creeping jenny', '#7f9a3a', 0.5); fig_m = mat('V7 deck creeping fig', '#2f4a24', 0.45); cover_m = mat('V7 deck ground cover', '#4f7a2e', 0.5)
    plume_m = mat('V7 deck grass plume', '#d6c79a', 0.8); grass_m = mat('V7 deck fountain grass r5', '#a3965a', 0.6)
    alo_m = mat('V7 deck alocasia', '#2c4a26', 0.35); bop_m = mat('V7 deck strelitzia leaf', '#3d5f34', 0.42); stem_m = mat('V7 deck strelitzia stem', '#5d6e3a', 0.6)
    runs = [(1.50, gaps[0][0] if gaps else 8.45)] + ([(gaps[0][1], 8.45)] if gaps else [])
    def in_bed(x): return any(r0 + 0.08 < x < r1 - 0.08 for r0, r1 in runs) or x > 8.45
    # 1. ground cover carpet (mondo) on a jittered 0.11 m grid over the whole bed
    x = 1.52
    while x < 9.25:
        for y in (-5.88, -5.77, -5.66, -5.55, -5.46):
            xx, yy = x + rng.uniform(-0.04, 0.04), y + rng.uniform(-0.03, 0.03)
            if x > 8.45 and (yy > -5.40 - (x - 8.5) * 0.9 or yy < -5.80 + (x - 8.45) * 0.6): continue   # inside the chamfered east end
            if in_bed(xx):                               # mound of small round leaves (soleirolia / dichondra-like), 6-10 cm high
                for q in range(rng.randint(10, 16)):
                    a_ = rng.uniform(0, 2 * math.pi); r_ = rng.uniform(0, 0.06); b0 = Vector((xx + r_ * math.cos(a_), yy + r_ * math.sin(a_), zs + rng.uniform(0.01, 0.06)))
                    lb.leaf(b0, Vector((math.cos(a_) * 0.8, math.sin(a_) * 0.8, rng.uniform(0.1, 0.6))).normalized(), Vector((0, 0, 1)), rng.uniform(0.03, 0.05), 0.03, cover_m, fold=0.1, bend=0.05)
        x += 0.11
    # 2. drifts along the bed: species changes every 0.5-1.4 m, plants placed at random within the drift
    kinds_ = ['grass', 'alocasia', 'fern', 'grass', 'sans', 'alocasia', 'grass', 'fern']; ki = 0; x = 1.55; drifts = []
    while x < 9.1:
        L_ = rng.uniform(0.5, 1.4); drifts.append((x, min(9.15, x + L_), kinds_[ki % len(kinds_)])); ki += 1; x += L_
    nf = 0; spots = []
    for d0, d1, kd in drifts:
        n = max(2, int((d1 - d0) / rng.uniform(0.22, 0.32)))
        for k in range(n):
            xx = rng.uniform(d0, d1); yy = rng.uniform(-5.78, -5.54) if xx < 8.5 else rng.uniform(-5.62 + (xx - 8.5) * 0.4, -5.46 + (xx - 8.5) * 0.3)
            if not in_bed(xx): continue
            if 4.25 < xx < 5.15 and kd in ('grass', 'alocasia', 'sans'): kd = 'mondo'   # low planting under the bar-hero standpoint
            sc_ = rng.uniform(0.7, 1.3); spots.append((xx, yy))
            if kd == 'grass':
                hh = rng.uniform(0.45, 0.90) * (0.85 + 0.15 * sc_)
                _blades(gb, (xx, yy, zs), rng.randint(90, 130), hh, 0.10 * sc_, grass_m, rng, w=0.009, arch=0.30)
                for q in range(rng.randint(6, 10)):        # arching plumes
                    a_ = rng.uniform(0.2, math.pi - 0.2); t0 = Vector((xx + 0.04 * math.cos(a_), yy + 0.03 * math.sin(a_), zs + hh * rng.uniform(0.75, 1.0)))
                    lb.leaf(t0, Vector((math.cos(a_) * 0.6, math.sin(a_) * 0.4, 0.7)).normalized(), Vector((-math.sin(a_), math.cos(a_), 0)), rng.uniform(0.12, 0.18), 0.03, plume_m, fold=0.3, bend=0.25)
            elif kd == 'fern' and nf < min(6, len(ferns)) and any(r0 + 0.26 < xx < r1 - 0.26 for r0, r1 in runs):
                o = ferns[nf]; nf += 1; bb = _bbox(o); w0 = max(bb[1].x - bb[0].x, bb[1].y - bb[0].y)
                s_ = rng.uniform(0.30, 0.40) * sc_ ** 0.3 / w0
                o.rotation_euler = (0, 0, o.rotation_euler.z + rng.uniform(0, 2 * math.pi)); o.scale = tuple(v * s_ for v in o.scale); bpy.context.view_layer.update()
                bb = _bbox(o); c = (bb[0] + bb[1]) / 2; o.location.x += xx - c.x; o.location.y += max(-5.72, min(-5.58, yy)) - c.y; o.location.z += zs - bb[0].z + 0.01
            elif kd == 'mondo':
                _blades(gb, (xx, yy, zs), rng.randint(40, 60), rng.uniform(0.14, 0.22), 0.10, mondo_m, rng, w=0.004, arch=0.4)
            elif kd in ('alocasia', 'fern'):
                for q in range(rng.randint(4, 6)):                       # arrow leaves on stems, 0.35-0.6 m
                    a_ = rng.uniform(0.15, math.pi - 0.15); h = rng.uniform(0.25, 0.42) * sc_; tilt = rng.uniform(0.2, 0.5)   # leaves lean to the deck side (+y), never into the glass
                    dv = Vector((math.cos(a_) * tilt, math.sin(a_) * tilt * 0.6, 1)).normalized(); b0 = Vector((xx, yy, zs)); b1 = b0 + dv * h
                    b1.y = max(-5.86, min(-5.47, b1.y))
                    parts.append(VB._tube(PFX + f'Planter alocasia stem {len(parts)}', [tuple(b0), tuple(b1)], 0.005, stem_m, 6))
                    ax = (Vector((math.cos(a_), math.sin(a_) * 0.5, -0.35))).normalized()
                    lb.leaf(b1, ax, Vector((-math.sin(a_), math.cos(a_), 0.4)).normalized(), rng.uniform(0.30, 0.42) * sc_, 0.22 * sc_, alo_m, fold=0.15, bend=0.12)
            else:
                for q in range(rng.randint(5, 8)):
                    a_ = rng.uniform(0, 2 * math.pi); h = rng.uniform(0.32, 0.55) * sc_; base = Vector((xx + 0.04 * math.cos(a_), yy + 0.04 * math.sin(a_), zs))
                    ax = Vector((0.2 * math.cos(a_), 0.2 * math.sin(a_), 1)).normalized(); lb.leaf(base, ax, Vector((math.cos(a_), math.sin(a_), 0)), h, 0.05, sans_m, fold=0.3, bend=0.06)
    # 3. one bird-of-paradise accent (~1.1 m) in the east run
    bx, by = (gaps[0][1] + 0.15, -5.62) if gaps else (7.45, -5.62)     # beside the column (east run), 1.5-2 m
    for k in range(11):
        a_ = -0.3 + (math.pi + 0.6) * k / 10 + rng.uniform(-0.12, 0.12); tilt = rng.uniform(0.05, 0.14); L_ = rng.uniform(1.0, 1.45)
        dv = Vector((math.cos(a_) * tilt, math.sin(a_) * tilt * 0.5, 1)).normalized(); b0 = Vector((bx + 0.03 * math.cos(a_), by + 0.02 * math.sin(a_), zs)); b1 = b0 + dv * L_
        parts.append(VB._tube(PFX + f'Planter strelitzia stem {k}', [tuple(b0), tuple(b1)], 0.007, stem_m, 8))
        lb.leaf(b1, (dv + Vector((math.cos(a_), math.sin(a_) * 0.4, 0)) * 0.25).normalized(), Vector((math.cos(a_ + 1.57), math.sin(a_ + 1.57), 0)), rng.uniform(0.42, 0.55), 0.14, bop_m, fold=0.15, bend=0.12)
    # 4. trailing species over the deck-side lip, varied 0.2-0.6 m, at irregular intervals (11 mm off the bed face)
    x = 1.6
    while x < 8.4:
        x += rng.uniform(0.15, 0.55)
        if not in_bed(x): continue
        m_ = jenny_m if rng.random() < 0.55 else fig_m
        for k in range(rng.randint(3, 7)):
            xs = x + rng.uniform(-0.10, 0.10); drop = rng.uniform(0.16, 0.34); y0 = rng.uniform(-5.56, -5.47); pts_ = []   # <= 0.34 m: the box is 0.42 m tall
            for t in [i / 12 for i in range(13)]:
                if t < 0.3: pts_.append(Vector((xs, y0 + (-5.384 - y0) * t / 0.3, zs + 0.025 + 0.02 * t)))
                else: pts_.append(Vector((xs + 0.03 * math.sin(6 * t + k), -5.384 + 0.004 * (t - 0.3), FLOOR_Z + BED_H + 0.012 - drop * (t - 0.3) / 0.7)))
            for p0, p1 in zip(pts_[:-1], pts_[1:]):
                d = (p1 - p0).normalized(); side = Vector((1, 0, 0))
                for sg in (-1, 1):
                    if rng.random() < 0.8:
                        lb.leaf(p0, (d + side * sg * rng.uniform(0.6, 1.1) + Vector((0, -0.4, 0))).normalized(), side, rng.uniform(0.018, 0.032), 0.016, m_, fold=0.1, bend=0.02)
    # 5. teak coping: a 50 mm cap flush with the outer face, 40 mm proud of the rim
    for bi, poly in enumerate(polys):
        bm = bmesh.new(); vs = [bm.verts.new((x_, y_, FLOOR_Z + 0.001 + BED_H + 0.0005)) for x_, y_ in _offset_poly(poly, 0.004)]; f = bm.faces.new(vs)
        if f.normal.z < 0: f.normal_flip()
        ins = bmesh.ops.inset_region(bm, faces=[f], thickness=0.05, depth=0.0)
        bmesh.ops.delete(bm, geom=[f], context='FACES')
        ring = list(bm.faces); ex = bmesh.ops.extrude_face_region(bm, geom=ring)
        bmesh.ops.translate(bm, vec=(0, 0, 0.04), verts=[g for g in ex['geom'] if isinstance(g, bmesh.types.BMVert)])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new(PFX + f'Planter coping {bi + 1}'); bm.to_mesh(me); bm.free(); me.materials.append(teak)
        cp = bpy.data.objects.new(PFX + f'Planter coping {bi + 1}', me); coll.objects.link(cp); parts.append(cp)
        bv = cp.modifiers.new('bevel', 'BEVEL'); bv.width = 0.003; bv.segments = 2; bv.limit_method = 'ANGLE'
    for i in range(nf, len(ferns)):                                  # spare ferns: delete (never more than the bed needs)
        for q in C.family(ferns[i])[::-1]: bpy.data.objects.remove(q, do_unlink=True)
    g = gb.obj(PFX + 'Planter bed grasses', angle=70); l = lb.obj(PFX + 'Planter bed sansevieria', angle=60)
    for q in (g, l):
        for pl in q.data.polygons: pl.use_smooth = True
    adopt(bed0, g, l, *[q for q in parts if q is not bed0]); _link(bed0, coll)   # planting, coping, second run: one family with the bed
    LOG('v7 deck: planter bed along the balustrade, %d planting spots (%d ferns re-used)' % (len(spots), nf))
    return bed

GP = (6.86, -1.78)
def glazed_planter():
    """replaces the 3rd identical white pot (removed by the living slider): beside the bar return, a tall rani-pink glazed pot with a bird-of-paradise style plant"""
    coll = _coll(ROOM); rng = random.Random(5)
    pot = decor.make_planter(PFX + 'Glazed planter', radius=0.17, height=0.42, style='ceramic', color=HERO['pink']); pot.location = (GP[0], GP[1], FLOOR_Z + 0.02); _link(pot, coll)
    leafm = mat('V7 deck strelitzia leaf', '#3d5f34', 0.42); stem = mat('V7 deck strelitzia stem', '#5d6e3a', 0.6); lb = decor._B(); zs = FLOOR_Z + 0.02 + 0.39
    tubes = []
    for k in range(8):
        a = 2 * math.pi * k / 8 + rng.uniform(-0.3, 0.3); tilt = rng.uniform(0.08, 0.26); L_ = rng.uniform(0.45, 0.85)
        d = Vector((math.cos(a) * tilt, math.sin(a) * tilt, 1)).normalized(); b0 = Vector((GP[0] + 0.03 * math.cos(a), GP[1] + 0.03 * math.sin(a), zs)); b1 = b0 + d * L_
        tubes.append(VB._tube(PFX + f'Glazed planter stem {k}', [tuple(b0), tuple(b1)], 0.007, stem, 8))
        lb.leaf(b1, (d + Vector((math.cos(a), math.sin(a), 0)) * 0.25).normalized(), Vector((math.cos(a + 1.57), math.sin(a + 1.57), 0)), rng.uniform(0.36, 0.48), 0.13, leafm, fold=0.15, bend=0.12)
    lv = lb.obj(PFX + 'Glazed planter leaves', angle=60)
    for pl in lv.data.polygons: pl.use_smooth = True
    root = new_root(PFX + 'Glazed planter plant'); adopt(root, lv, *tubes); adopt(pot, root); _link(pot, coll)        # the plant belongs to its pot

def soft_furnishing():
    """hero colours teal / saffron / rani pink (each 3+ times), one print only (the dhurrie), antique brass on the swing chains + table"""
    teal, saff, pink = m_hero('teal'), m_hero('saffron'), m_hero('pink'); brass = m_brass(); teak = m_teak()
    J = PFX + 'Jhoola swing #154'
    for part, m in (('mattress', saff), ('cushion0', pink), ('cushion1', teal), ('cushion2', pink)):
        o = bpy.data.objects.get(J + ' ' + part)
        if o:
            o.data = o.data.copy()
            for sl in o.material_slots: sl.material = m
    for o in C.family(bpy.data.objects[J]) if bpy.data.objects.get(J) else []:
        if o.type == 'MESH':
            for sl in o.material_slots:
                if sl.material and sl.material.name == 'Pergola teak': sl.material = teak
                elif sl.material and sl.material.name == 'Swing chain': sl.material = brass
    for nm in ('Armchair #155', 'Armchair #156'):
        for o in C.family(bpy.data.objects[PFX + nm]):
            if o.type == 'MESH':
                for sl in o.material_slots:
                    if sl.material and sl.material.name.startswith('seat_canvas'): sl.material = teal
                    elif sl.material and 'wood' in sl.material.name.lower(): sl.material = teak      # ONE old teak on the deck
    for o in C.family(bpy.data.objects[PFX + 'Pouf #159']):
        if o.type == 'MESH':
            for sl in o.material_slots: sl.material = saff
    for o in C.family(bpy.data.objects[PFX + 'Round table #157']):
        if o.type == 'MESH':
            for sl in o.material_slots:
                if sl.material and 'brass' in sl.material.name: sl.material = brass
    rebuild_chains()

def rebuild_chains(a=0.0135, b=0.0072, r=0.0026, pitch=0.0205):
    """the swing's chains with 3.2 cm antique-brass links (were 4.7 cm, chunky): four strands hook -> seat corners"""
    import numpy as np
    o = bpy.data.objects.get(PFX + 'Jhoola swing #154 chains')
    if not o: return
    M = o.matrix_world; P_ = np.array([tuple(M @ v.co) for v in o.data.vertices]); xm = P_[:, 0].mean(); strands = []
    for side in (P_[:, 0] < xm, P_[:, 0] >= xm):
        Q = P_[side]; zt, zb = Q[:, 2].max(), Q[:, 2].min(); T = Q[Q[:, 2] > zt - 0.03]; B = Q[Q[:, 2] < zb + 0.03]
        top = Vector((T[:, 0].mean(), T[:, 1].mean(), zt - 0.012)); ym = B[:, 1].mean()
        for sel in (B[:, 1] < ym, B[:, 1] >= ym):
            strands.append((top, Vector((B[sel, 0].mean(), B[sel, 1].mean(), zb + 0.012))))
    bm = bmesh.new(); nu, nv = 14, 6
    for p0, p1 in strands:
        d = p1 - p0; Ln = d.length; t = d.normalized(); u0 = t.cross(Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))).normalized(); w0 = t.cross(u0)
        nl = int(Ln / pitch)
        for k in range(nl):
            c = p0 + t * (pitch * (k + 0.5) * Ln / (nl * pitch)); u = u0 if k % 2 == 0 else w0; w = t.cross(u)
            ring = []
            for i in range(nu):
                th = 2 * math.pi * i / nu; cc = c + t * (a * math.cos(th)) + u * (b * math.sin(th))
                tg = (t * (-a * math.sin(th)) + u * (b * math.cos(th))).normalized(); nn = tg.cross(w).normalized()
                ring.append([bm.verts.new(cc + (nn * math.cos(2 * math.pi * j / nv) + w * math.sin(2 * math.pi * j / nv)) * r) for j in range(nv)])
            for i in range(nu):
                for j in range(nv):
                    bm.faces.new((ring[i][j], ring[(i + 1) % nu][j], ring[(i + 1) % nu][(j + 1) % nv], ring[i][(j + 1) % nv]))
    Mi = M.inverted()
    for v in bm.verts: v.co = Mi @ v.co
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(o.data.name + ' fine'); bm.to_mesh(me); bm.free(); me.materials.append(m_brass())
    for pl in me.polygons: pl.use_smooth = True
    old = o.data; o.data = me
    if old.users == 0: bpy.data.meshes.remove(old)
    LOG('v7 deck: swing chains rebuilt (%d strands, %.1f cm antique-brass links)' % (len(strands), 2 * (a + r) * 100))

# ================================================================================================ 3. balustrade
RAIL = [(1.261, -6.02), (8.52, -6.02), (9.07, -5.858), (9.45, -5.497), (9.61, -5.035), (9.61, -0.5425)]   # ends 30 mm off the building
UPSTAND = 0.30; RAIL_H = 1.10

def build_balustrade():
    o = bpy.data.objects['Walls']; M = o.matrix_world; Mi = M.inverted(); me = o.data; n = 0
    for v in me.vertices:
        p = M @ v.co
        if abs(p.z - 1.1) < 1e-3 and p.x > 1.2 and p.y < -0.5 and p.y > -6.2 and p.x < 9.8:
            v.co = Mi @ Vector((p.x, p.y, UPSTAND)); n += 1
    me.update(); LOG('v7 deck: parapet lowered to', UPSTAND, 'm (', n, 'verts)')
    coll = _coll(ROOM); steel = m_black_steel(); teak = m_teak(); glass = m_balustrade_glass(); parts = []
    for i, (a, b) in enumerate(zip(RAIL[:-1], RAIL[1:])):
        a, b = Vector((*a, 0)), Vector((*b, 0)); d = b - a; L = d.length; t = d.normalized(); ang = math.degrees(math.atan2(t.y, t.x))
        npan = max(1, math.ceil(L / 1.45)); pw = L / npan
        for k in range(npan + 1):
            p = a + t * (pw * k); pz0, pz1 = UPSTAND + 0.0415, RAIL_H - 0.0655; parts.append(box(f'Balustrade post {i}.{k}', (0.04, 0.04, pz1 - pz0), (p.x, p.y, (pz0 + pz1) / 2), steel, bevel=0.004))   # on the shoe, under the rail channel
        for k in range(npan):
            p = a + t * (pw * (k + 0.5)); gz0, gz1 = UPSTAND + 0.0415, RAIL_H - 0.0655; g = box(f'Balustrade glass {i}.{k}', (pw - 0.06, 0.012, gz1 - gz0), (0, 0, 0), glass, bevel=0.002)   # between shoe and rail channel
            g.location = (p.x, p.y, (gz0 + gz1) / 2); g.rotation_euler = (0, 0, math.radians(ang)); parts.append(g)
        sh = box(f'Balustrade shoe {i}', (L + 0.02, 0.05, 0.04), (0, 0, 0), steel, bevel=0.004); sh.location = ((a + b) / 2 + Vector((0, 0, UPSTAND + 0.0205))); sh.rotation_euler = (0, 0, math.radians(ang)); parts.append(sh)
        hr = box(f'Balustrade teak handrail {i}', (L + 0.05, 0.05, 0.04), (0, 0, 0), teak, bevel=0.008); hr.location = ((a + b) / 2 + Vector((0, 0, RAIL_H - 0.02))); hr.rotation_euler = (0, 0, math.radians(ang)); parts.append(hr)
        cap = box(f'Balustrade rail channel {i}', (L + 0.02, 0.026, 0.024), (0, 0, 0), steel, bevel=0.003); cap.location = ((a + b) / 2 + Vector((0, 0, RAIL_H - 0.052))); cap.rotation_euler = (0, 0, math.radians(ang)); parts.append(cap)
    for p_ in parts: p_.name = PFX + p_.name
    root = new_root(PFX + 'Glass balustrade'); adopt(root, *parts); _link(root, coll)
    LOG('v7 deck: glass balustrade', len(parts), 'parts along', len(RAIL) - 1, 'runs')
    return root

MB_RAIL = [(1.262, -6.945), (2.435, -6.945), (2.435, -9.245), (1.87, -9.245)]      # stops at the WD-04 RCC block (x <= 1.84)      # Master Balcony frameless glass, seen from the deck
def master_balcony_rail():
    """the Master Balcony's frameless glass (seen beside the deck) gets the deck's teak handrail on 40 mm black steel posts, so it reads
    as a finished balustrade return instead of a glass cubicle"""
    if not bpy.data.objects.get('Balustrade Master Balcony glass and rail'): return
    coll = _coll('Master Balcony'); teak = m_teak(); steel = m_black_steel(); parts = []
    gr = bpy.data.objects['Balustrade Master Balcony glass and rail']; me = gr.data; M = gr.matrix_world
    si = [i for i, sl in enumerate(gr.material_slots) if sl.material and 'Steel' in sl.material.name]
    if si:                                                                 # the pale brushed-steel top rail -> replaced by the teak one
        bm = bmesh.new(); bm.from_mesh(me)
        dead = [f for f in bm.faces if f.material_index in si and min((M @ v.co).z for v in f.verts) > 0.95]
        bmesh.ops.delete(bm, geom=dead, context='FACES'); bm.to_mesh(me); bm.free(); me.update()
    for i, (a, b) in enumerate(zip(MB_RAIL[:-1], MB_RAIL[1:])):
        a, b = Vector((*a, 0)), Vector((*b, 0)); d = b - a; L = d.length; ang = math.degrees(math.atan2(d.y, d.x))
        hr = box(f'Master Balcony – teak handrail {i}', (L + 0.05, 0.05, 0.04), (0, 0, 0), teak, bevel=0.008)
        hr.location = (a + b) / 2 + Vector((0, 0, 1.122)); hr.rotation_euler = (0, 0, math.radians(ang)); parts.append(hr)
    for k, (x, y) in enumerate(((2.385, -6.99), (2.385, -9.20))):              # inside the two outer corners, just clear of the glass
        parts.append(box(f'Master Balcony – rail post {k}', (0.04, 0.04, 1.117), (x, y, -0.019 + 1.117 / 2), steel, bevel=0.004))
    root = new_root('Master Balcony – teak handrail'); adopt(root, *parts); _link(root, coll)
    LOG('v7 deck: Master Balcony glass finished with a teak handrail + 2 corner posts')

def m_lime_plaster():
    """warm-white lime render (#ece3d3) with trowel marks: broad soft swirls + fine pitting in the bump, slight value cloud"""
    m = bpy.data.materials.get('V7 deck lime plaster')
    if m: return m
    m = bpy.data.materials.new('V7 deck lime plaster'); m.use_nodes = True; nt = m.node_tree; p = P(m); L = nt.links.new
    vec = _N(nt, 'TexCoord').outputs['Object']; c = col('#e6dccb')
    L(_ramp(nt, _noise(nt, vec, 1.6, 4.0), [(0.3, tuple(v * 0.93 for v in c)), (0.7, c)]), p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.85
    trowel = _noise(nt, vec, 2.0, 3.0, 0.55, 2.5, stretch=(1.0, 1.0, 1.6))                  # 0.3-0.8 m trowel sweeps
    L(_bump(nt, _noise(nt, vec, 260.0, 2.0), 0.06, 0.0006, _bump(nt, trowel, 0.07, 0.03)), p.inputs['Normal'])
    return m

def column_jasmine():
    """WD-04 terrace column as a finished feature: lime render with trowel marks; antique-brass cable trellis (2 mm cables at 150 mm between
    top and bottom brass rails on 40 mm stand-offs) on the WEST face and the eastern part of the deck (north) face -- the faces the deck
    cameras see; climbing jasmine (dark glossy leaves, white star flowers) from a teak trough on the north face and from the bed on the west"""
    cols = [o for o in bpy.data.objects if o.type == 'MESH' and 'structural column' in o.name]
    if not cols: return
    lime = m_lime_plaster()
    for o in cols:
        o.data.materials.clear(); o.data.materials.append(lime)
    lo, hi = C.bounds(cols)
    coll = _coll(ROOM); teak = m_teak(); brass = mat('V7 deck trellis brass', '#a07a45', 0.3, 1.0); rng = random.Random(23); parts = []
    leaf = mat('V7 deck jasmine leaf', '#24401f', 0.38); stem = mat('V7 deck jasmine stem', '#4a5a2c', 0.7); flower = mat('V7 deck jasmine flower', '#f6f3ea', 0.5)
    lb = decor._B(); fb = decor._B()
    tz1 = FLOOR_Z + 0.001 + 0.40
    # faces: (name, fixed coord, axis along, a0, a1, outward normal, ground z)
    nx0 = lo.x + 0.17
    faces = [('north', hi.y, 'x', nx0, hi.x - 0.03, Vector((0, 1, 0)), tz1),
             ('west', lo.x, 'y', lo.y + 0.06, hi.y - 0.04, Vector((-1, 0, 0)), FLOOR_Z + 0.001 + BED_H - 0.03)]
    parts.append(_box('Column jasmine trough', nx0, hi.x - 0.03, hi.y + 0.004, hi.y + 0.26, FLOOR_Z + 0.001, tz1, teak, 0.004))
    parts.append(_box('Column jasmine trough mulch', nx0 + 0.015, hi.x - 0.045, hi.y + 0.019, hi.y + 0.245, tz1, tz1 + 0.004, mat('V7 deck soil mulch', '#3a2a1c', 0.9), 0.0))
    def P_(fc, a, off, z):                        # point on face fc at along-coordinate a, offset off from the face, height z
        nm, fixed, ax, a0, a1, n, zg = fc
        return Vector((a, fixed, z)) + n * off if ax == 'x' else Vector((fixed, a, z)) + n * off
    for fc in faces:
        nm, fixed, ax, a0, a1, n, zg = fc
        zr0, zr1 = zg + 0.12, 2.62
        ncab = max(2, int((a1 - a0) / 0.15) + 1); cab = [a0 + i * (a1 - a0) / (ncab - 1) for i in range(ncab)]
        for z in (zr0, zr1):                          # top / bottom brass rails (30 x 6 mm flats) 40 mm off the render
            q0, q1 = P_(fc, a0 - 0.02, 0.04, z), P_(fc, a1 + 0.02, 0.04, z)
            parts.append(VB._tube(PFX + f'Column trellis rail {nm} {z:.2f}', [tuple(q0), tuple(q1)], 0.006, brass, 10))
            for a in (a0, (a0 + a1) / 2, a1):
                parts.append(VB._tube(PFX + f'Column trellis standoff {nm} {a:.2f} {z:.2f}', [tuple(P_(fc, a, 0.001, z)), tuple(P_(fc, a, 0.034, z))], 0.006, brass, 10))
        for i, a in enumerate(cab):
            parts.append(VB._tube(PFX + f'Column trellis cable {nm} {i}', [tuple(P_(fc, a, 0.04, zr0)), tuple(P_(fc, a, 0.04, zr1))], 0.0015, brass, 8))
        # jasmine: a vine up most cables, wandering, denser low, flowers in the upper half
        for i, a in enumerate(cab):
            if rng.random() < 0.15 or (nm == 'west' and a > -5.42): continue      # west vines root in the bed only
            top = zg + rng.uniform(0.6, 1.8) + 0.3; pts = []; z = zg + 0.01; aa = a; drift = rng.choice((-1, 1)) * rng.uniform(0.01, 0.025)
            while z < top:
                pts.append(tuple(P_(fc, aa, 0.045 + 0.008 * math.sin(z * 9), z))); z += 0.06
                aa = min(a1, max(a0, aa + drift + rng.uniform(-0.015, 0.015)))      # trained diagonally
            if len(pts) < 2: continue
            parts.append(VB._tube(PFX + f'Column jasmine stem {nm} {i}', pts, 0.0028, stem, 6))
            side = Vector((1, 0, 0)) if ax == 'x' else Vector((0, 1, 0))
            for p in pts[1:]:
                p = Vector(p); dens = 1.0 - 0.4 * (p.z / 2.6)
                for sg in (-1, 1, -1, 1):                  # two leaf pairs per node: a full, glossy climber
                    if rng.random() > dens + 0.35: continue
                    axv = (side * sg * rng.uniform(0.5, 1.0) + n * rng.uniform(0.35, 0.7) + Vector((0, 0, rng.uniform(-0.4, 0.6)))).normalized()
                    ls_ = rng.uniform(0.7, 1.3); lb.leaf(p + n * 0.004 + Vector((0, 0, rng.uniform(-0.02, 0.02))), axv, n, 0.06 * ls_, 0.028 * ls_, leaf, fold=0.2, bend=0.05)
                if p.z > 0.7 and rng.random() < 0.55:
                    c = p + n * 0.03 + side * rng.uniform(-0.03, 0.03)
                    for q in range(5):
                        ang = 2 * math.pi * q / 5; d = (side * math.cos(ang) + Vector((0, 0, math.sin(ang))) + n * 0.25).normalized()
                        fb.leaf(c, d, n, 0.016, 0.008, flower, fold=0.0, bend=0.0)
    lv = lb.obj(PFX + 'Column jasmine leaves', angle=60); fl = fb.obj(PFX + 'Column jasmine flowers', angle=60)
    for q in (lv, fl):
        for pl in q.data.polygons: pl.use_smooth = True
    for p_ in parts:
        if p_.name.startswith('Column'): p_.name = PFX + p_.name
    root = new_root(PFX + 'Column jasmine'); adopt(root, lv, fl, *parts); _link(root, coll)
    LOG('v7 deck: column in lime render; brass cable trellis + jasmine on the west face and the deck face')

# ================================================================================================ 4. river view
def ensure_pano(log=print):
    if os.path.exists(PANO): return PANO
    os.makedirs(PANO_DIR, exist_ok=True)
    src = bpy.data.filepath
    if not src or bpy.data.is_dirty:
        src = os.path.join(PANO_DIR, '_src.blend'); bpy.ops.wm.save_as_mainfile(filepath=src, copy=True)
    log('v7 deck: rendering the river panorama (once) ->', PANO)
    subprocess.run([sys.executable, os.path.join(_HERE, 'v7_river.py'), src, PANO, '6144', '32'], check=True)   # ~25 min on 4 cores
    return PANO

def river_world(log=print):
    path = ensure_pano(log)
    sc = bpy.context.scene; w = sc.world; nt = w.node_tree; L = nt.links.new
    lp = next(n for n in nt.nodes if n.type == 'LIGHT_PATH')
    camx = next(l.to_node for l in lp.outputs['Is Camera Ray'].links)                 # camera ray ? B : A
    view_in = camx.inputs[7]; src_node = view_in.links[0].from_node if view_in.is_linked else None
    tint = src_node if (src_node is not None and src_node.type == 'MIX' and src_node.blend_type == 'MULTIPLY') else None
    target = tint.inputs[6] if tint else view_in
    envs = [n for n in nt.nodes if n.type == 'TEX_ENVIRONMENT']
    sky = next(n for n in envs if n.image and n.image.name.startswith('sky')); view = next((n for n in envs if n.image and n.image.name.startswith('view')), None)
    img = bpy.data.images.get(os.path.basename(path)) or bpy.data.images.load(path); img.name = os.path.basename(path); img.alpha_mode = 'CHANNEL_PACKED'
    try: img.colorspace_settings.name = 'Linear Rec.709'
    except Exception: pass
    if not img.packed_file: img.pack()
    H_ = img.size[1]
    tc = nt.nodes.new('ShaderNodeTexCoord'); tc.label = 'river dir'
    nrm = nt.nodes.new('ShaderNodeVectorMath'); nrm.operation = 'NORMALIZE'; L(tc.outputs['Generated'], nrm.inputs[0])
    sp = nt.nodes.new('ShaderNodeSeparateXYZ'); L(nrm.outputs[0], sp.inputs[0])
    def M(op, a, b=None, clamp=False):
        n = nt.nodes.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
        for s, v in zip(n.inputs, (a, b)):
            if v is None: continue
            if isinstance(v, (int, float)): s.default_value = v
            else: L(v, s)
        return n.outputs[0]
    u = M('SUBTRACT', 0.5, M('DIVIDE', M('ARCTAN2', sp.outputs['Y'], sp.outputs['X']), 2 * math.pi))
    el = M('ARCSINE', sp.outputs['Z'])
    v = M('DIVIDE', M('SUBTRACT', el, math.radians(LAT0)), math.radians(LAT1 - LAT0))
    v = M('MINIMUM', M('MAXIMUM', v, 0.5 / H_), 1.0 - 0.5 / H_)
    cb = nt.nodes.new('ShaderNodeCombineXYZ'); L(u, cb.inputs[0]); L(v, cb.inputs[1])
    it = nt.nodes.new('ShaderNodeTexImage'); it.image = img; it.extension = 'REPEAT'; it.interpolation = 'Linear'; it.label = 'river panorama'; L(cb.outputs[0], it.inputs['Vector'])
    # sky behind the landscape: the 4k view sky above +6 deg (as before), the ground-free sky HDRI below +3 deg (hides the old HDRI's hills)
    skyc = sky.outputs['Color']
    if view is not None:
        f = nt.nodes.new('ShaderNodeMapRange'); f.interpolation_type = 'SMOOTHSTEP'; L(el, f.inputs[0]); f.inputs[1].default_value = math.radians(3.0); f.inputs[2].default_value = math.radians(6.5)
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; L(f.outputs[0], mx.inputs[0]); L(sky.outputs['Color'], mx.inputs[6]); L(view.outputs['Color'], mx.inputs[7]); skyc = mx.outputs[2]
    # daylight: a softer, hazier sky behind the landscape (less saturated, lifted towards the horizon haze)
    hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = 0.72; L(skyc, hs.inputs['Color'])
    hz = nt.nodes.new('ShaderNodeMapRange'); hz.interpolation_type = 'SMOOTHSTEP'; L(el, hz.inputs[0]); hz.inputs[1].default_value = math.radians(2.0); hz.inputs[2].default_value = math.radians(22.0)
    hz.inputs[3].default_value = 0.35; hz.inputs[4].default_value = 0.0
    hm = nt.nodes.new('ShaderNodeMix'); hm.data_type = 'RGBA'; L(hz.outputs[0], hm.inputs[0]); L(hs.outputs[0], hm.inputs[6]); hm.inputs[7].default_value = (0.78, 0.80, 0.80, 1)
    skyc = hm.outputs[2]
    # dusk (blue hour) for the camera rays: a warm horizon glow under a deep blue sky, the landscape dimmed to a blue-grey silhouette.
    # 'deck dusk' = 0 (day) / 1 (dusk) is set by the preview / render scripts; the lighting rays keep the scene sky.
    dv = nt.nodes.new('ShaderNodeValue'); dv.name = dv.label = 'deck dusk'; dv.outputs[0].default_value = 0.0
    dg = nt.nodes.new('ShaderNodeMapRange'); L(el, dg.inputs[0]); dg.inputs[1].default_value = 0.0; dg.inputs[2].default_value = math.radians(60.0)
    rp = nt.nodes.new('ShaderNodeValToRGB'); L(dg.outputs[0], rp.inputs[0]); els = rp.color_ramp.elements
    for i, (pos, c) in enumerate(((0.0, (1.00, 0.50, 0.24)), (0.05, (0.62, 0.40, 0.42)), (0.16, (0.22, 0.25, 0.42)), (0.45, (0.07, 0.09, 0.22)), (1.0, (0.03, 0.05, 0.16)))):
        e = els[i] if i < 2 else els.new(pos); e.position = pos; e.color = (*c, 1)
    dsk = nt.nodes.new('ShaderNodeVectorMath'); dsk.operation = 'SCALE'; L(rp.outputs[0], dsk.inputs[0]); dsk.inputs['Scale'].default_value = 2.0; dsk.label = 'dusk sky level'   # x0.05 lighting sky, +1.3 EV in the dusk grade
    sky_mix = nt.nodes.new('ShaderNodeMix'); sky_mix.data_type = 'RGBA'; L(dv.outputs[0], sky_mix.inputs[0]); L(skyc, sky_mix.inputs[6]); L(dsk.outputs[0], sky_mix.inputs[7])
    land_t = nt.nodes.new('ShaderNodeMix'); land_t.data_type = 'RGBA'; land_t.blend_type = 'MULTIPLY'; L(dv.outputs[0], land_t.inputs[0]); L(it.outputs['Color'], land_t.inputs[6])
    land_t.inputs[7].default_value = (0.70, 0.85, 1.35, 1); land_t.label = 'dusk landscape tint'
    inv = M('SUBTRACT', 1.0, it.outputs['Alpha'])
    sc_ = nt.nodes.new('ShaderNodeVectorMath'); sc_.operation = 'SCALE'; L(sky_mix.outputs[2], sc_.inputs[0]); L(inv, sc_.inputs['Scale'])
    add = nt.nodes.new('ShaderNodeVectorMath'); add.operation = 'ADD'; L(sc_.outputs[0], add.inputs[0]); L(land_t.outputs[2], add.inputs[1])
    res = add.outputs[0]
    lpath = path.replace('.exr', '_lights.exr')                       # village windows + ghat diyas and their reflections (lights-only pass)
    if os.path.exists(lpath):
        li = bpy.data.images.get(os.path.basename(lpath)) or bpy.data.images.load(lpath); li.name = os.path.basename(lpath)
        try: li.colorspace_settings.name = 'Linear Rec.709'
        except Exception: pass
        if not li.packed_file: li.pack()
        lt = nt.nodes.new('ShaderNodeTexImage'); lt.image = li; lt.extension = 'REPEAT'; lt.interpolation = 'Linear'; lt.label = 'river lights'; L(cb.outputs[0], lt.inputs['Vector'])
        lg = nt.nodes.new('ShaderNodeValue'); lg.name = lg.label = 'dusk lights gain'; lg.outputs[0].default_value = 15.0
        ls = nt.nodes.new('ShaderNodeVectorMath'); ls.operation = 'SCALE'; L(lt.outputs['Color'], ls.inputs[0]); L(M('MULTIPLY', dv.outputs[0], lg.outputs[0]), ls.inputs['Scale'])
        a2 = nt.nodes.new('ShaderNodeVectorMath'); a2.operation = 'ADD'; L(res, a2.inputs[0]); L(ls.outputs[0], a2.inputs[1]); res = a2.outputs[0]
    L(res, target)
    # what counts as 'the view': camera rays, and camera rays that went straight through refractive glass (no diffuse / glossy bounce),
    # so the plate seen through a balustrade or window pane is the same plate seen above it (no seam at the handrail)
    fac_in = next((l.to_socket for l in lp.outputs['Is Camera Ray'].links), None)
    if fac_in is not None:
        # view = not a diffuse / glossy / shadow ray (camera rays, and rays that only passed transparent or refractive panes)
        bounced = M('MAXIMUM', M('MAXIMUM', lp.outputs['Is Diffuse Ray'], lp.outputs['Is Glossy Ray']), lp.outputs['Is Shadow Ray'])
        bounced = M('MAXIMUM', bounced, M('GREATER_THAN', M('ADD', lp.outputs['Diffuse Depth'], lp.outputs['Glossy Depth']), 0.5))
        L(M('SUBTRACT', 1.0, bounced), fac_in)
    # drop the old horizon haze chain (beige band below the horizon; nothing else reads it)
    for nm in ('Mix', 'Map Range', 'Separate XYZ', 'Texture Coordinate.001'):
        n = nt.nodes.get(nm)
        if n is not None and n not in (tint, camx): nt.nodes.remove(n)
    sc['river_view'] = os.path.basename(path)
    log('v7 deck: river panorama wired into the camera-ray world (', img.size[0], 'x', img.size[1], ')')

# ================================================================================================ entry
def apply(log=print):
    global LOG; LOG = log
    sc = bpy.context.scene
    if sc.get('v7_deck_applied'): log('v7 deck: already applied'); return
    deck_floor(); relayout(); soft_furnishing(); glazed_planter(); build_balustrade(); master_balcony_rail(); build_beds(); column_jasmine(); build_bar(); settle(log); river_world(log)
    bpy.context.view_layer.update(); sc['v7_deck_applied'] = 1

if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if x.endswith('.blend')]
    src = a[0] if a else os.path.join(S, 'out', 'v5.blend'); dst = a[1] if len(a) > 1 else os.path.join(S, 'out', 'v7_deck_test.blend')
    assert os.path.abspath(src) != os.path.abspath(dst), 'refusing to overwrite the input'
    bpy.ops.wm.open_mainfile(filepath=src)
    apply()
    bpy.ops.wm.save_as_mainfile(filepath=dst, copy=True)
    print('saved', dst)
