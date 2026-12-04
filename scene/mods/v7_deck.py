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
   - backbar x 4.60..6.00 against the north wall: reclaimed-teak carcass on a recessed plinth, teak-framed glass-door wine cooler (lit,
     bottles racked), two fluted (reeded) teak doors with brass knobs, 4 cm cream terrazzo top; vertical teak slat panel to z 1.80 (stays under
     the vent); two chunky floating teak shelves on brass brackets (z 1.30 / 1.62) with a few bottles, glasses, a trailing pothos; warm LED
     under the shelves; two aged-brass opal-globe sconces at z 2.0 either side of the vent;
   - bar counter returning along the deck's EAST edge x 6.00..6.34, y -0.69..-2.98: fluted teak front, terrazzo bar top at 1.06 with a 0.28 m
     knee overhang, brass foot rail; THREE cane-seat teak bar stools on its west side face EAST across the garden to the river bend, so people
     at the bar look out (a ledge on the railing was rejected: it would have to stand on the lawn 1.7-3.2 m past the deck edge);
   - brass tray with a decanter and tumblers, a snake plant in terracotta on the counter.
2. RE-ORIENTED LOUNGE (all seats face the open SOUTH edge / river): jhoola moved west (centre x 3.55, posts y -2.12; faces S), the two
   armchairs turned from W to S (toed in 15 deg) flanking a coffee table centred in front of the jhoola (0.44 m swing clearance), dhurrie
   re-centred under the group, pouf beside the east chair, lanterns regrouped at the SW corner / bar end; the 2.5 m tree planter that stood
   dead-centre in the south view moved to the SW lawn corner, the tall plant to the SE lawn; the east-lawn tree moved south out of the bar's
   sight line.  Walkways: north strip living slider -> bar 0.98 m, family slider entry 1.16 m.
3. BALUSTRADE: the 1.1 m solid plaster parapet hid the river from anyone seated (eye 1.15 m) -> cut to a 0.30 m upstand carrying clear glass
   panels between slim black steel posts with a teak handrail at 1.10 m (same height, same line).
4. RIVER VIEW: the camera-ray world (what windows show) = the scene's own sky + a float panorama band (lat -60..+10 deg) of a procedural 3D
   river landscape rendered once with mods/v7_river.py (same sun lamp, same sky, cached in S/assets/river/); it replaces the old kloofendal
   ground + the beige horizon haze band. Lighting rays still see the unchanged sky HDRI, so interior lighting is unchanged.
"""
import bpy, bmesh, math, os, sys, random, subprocess
from mathutils import Vector, Matrix

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path: sys.path.insert(0, _HERE)
import common as C
from common import mat, col, P, obj_from_bm, smooth, new_root, adopt, box, cyl
import decor, lamps, seating
import v5_baths as VB
from decor import _N, _math, _mixc, _ramp, _noise, _bump

S = C.S
LOG = print
ROOM = 'Deck & Terrace Garden'
PFX = ROOM + ' – '
WALL_Y = -0.6925; WALL_Y2 = -0.5125; WALL_STEP_X = 6.221
FLOOR_Z = -0.02
DECK = (1.231, -4.303, 6.341, -0.7125)
PANO_DIR = os.path.join(S, 'assets', 'river'); PANO = os.path.join(PANO_DIR, 'river_pano_v1.exr')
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

LAYOUT = [  # name, bbox centre x, y, rotation (deg, None = keep)
    ('Jhoola swing #154', 3.55, -2.12, None),            # faces S already; posts on y -2.12, seat y -1.80..-2.45
    ('Round table #157', 3.55, -3.27, None),
    ('Urli #158', 3.55, -3.27, None),
    ('Armchair #155', 2.30, -3.50, 15.0),                # front (-Y) toed in towards the S-SE
    ('Armchair #156', 4.76, -3.50, -15.0),
    ('Rug #153', 3.55, -3.02, None),
    ('Pouf #159', 4.10, -3.97, None),
    ('Lantern #162', 1.45, -4.08, None), ('Lantern #163', 1.70, -4.16, None), ('Lantern #164', 1.96, -4.10, None),
    ('Lantern #165', 6.17, -3.24, None),
    ('Tree #170 planter', 1.90, -5.36, None),            # was dead centre of the south view
    ('Shrub #177', 3.71, -5.30, None),
    ('Plant #161', 6.00, -5.52, None),
    ('Tree #169 planter', 8.28, -4.58, None),            # out of the bar's east sight line
]

def relayout():
    moved = []
    for name, x, y, r in LAYOUT:
        o = _place(name, x, y, r)
        if o: moved.append(name)
    LOG('v7 deck: re-laid', len(moved), 'pieces')
    return moved

# ================================================================================================ materials
def m_teak():
    m = bpy.data.materials.get('V7 deck reclaimed teak')
    if m: return m
    base = VB.m_wood('teak'); m = base.copy(); m.name = 'V7 deck reclaimed teak'
    p = P(m)
    # deeper, oiled, slightly uneven reclaimed tone
    nt = m.node_tree; L = nt.links.new
    src = p.inputs['Base Color'].links[0].from_socket if p.inputs['Base Color'].is_linked else None
    if src:
        hsv = nt.nodes.new('ShaderNodeHueSaturation'); hsv.inputs['Saturation'].default_value = 1.05; hsv.inputs['Value'].default_value = 0.72
        L(src, hsv.inputs['Color']); L(hsv.outputs[0], p.inputs['Base Color'])
    p.inputs['Coat Weight'].default_value = 0.08
    return m

def m_terrazzo():
    m = bpy.data.materials.get('V7 deck terrazzo')
    if m: return m
    m, nt, p = VB._new('V7 deck terrazzo'); L = nt.links.new; vec = VB._wpos(nt)
    c = (*col('#e6dfd2'),)
    c = _mixc(nt, _math(nt, 'MULTIPLY', _noise(nt, vec, 4.0, 3.0), 0.25), c, col('#d9cfbf'))
    for sc, thr, pal, seed in ((95.0, 0.20, ['#8c8a86', '#a5603e', '#a89580', '#4f4a46'], 1.7), (330.0, 0.17, ['#9a948c', '#7a6552', '#c2b6a4', '#b8764e'], 4.3)):
        vo = _N(nt, 'TexVoronoi', Scale=sc, Randomness=1.0); L(VB._vadd(nt, vec, (seed, seed * 0.7, seed * 1.3)), vo.inputs['Vector'])
        wn = _N(nt, 'TexWhiteNoise', _noise_dimensions='3D'); L(vo.outputs['Position'], wn.inputs['Vector'])
        chip = _math(nt, 'MULTIPLY', _math(nt, 'SMOOTHSTEP', thr, thr - 0.04, vo.outputs['Distance']), _math(nt, 'GREATER_THAN', wn.outputs['Value'], 0.45))
        cc = _ramp(nt, _math(nt, 'FRACT', _math(nt, 'MULTIPLY', wn.outputs['Value'], 7.0)), [(0.0, col(pal[0])), (0.33, col(pal[1])), (0.66, col(pal[2])), (1.0, col(pal[3]))], 'CONSTANT')
        c = _mixc(nt, chip, c, cc)
    L(c, p.inputs['Base Color']); L(_math(nt, 'MULTIPLY_ADD', _noise(nt, vec, 30.0, 2.0), 0.08, 0.34), p.inputs['Roughness'])
    p.inputs['Coat Weight'].default_value = 0.08; p.inputs['Coat Roughness'].default_value = 0.3
    L(_bump(nt, _noise(nt, vec, 300.0, 2.0), 0.03, 0.0003), p.inputs['Normal']); return m

def m_bottle(name, tint, dens=1.0):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.remove(P(m)); out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    tr = _N(nt, 'BsdfTransparent'); tr.inputs['Color'].default_value = (*col(tint), 1); gl = _N(nt, 'BsdfGlossy', Roughness=0.04); fr = _N(nt, 'Fresnel', IOR=1.5)
    df = _N(nt, 'BsdfDiffuse'); df.inputs['Color'].default_value = (*[c * 0.5 for c in col(tint)], 1)
    m1 = _N(nt, 'MixShader'); m1.inputs[0].default_value = 0.25 * dens; nt.links.new(tr.outputs[0], m1.inputs[1]); nt.links.new(df.outputs[0], m1.inputs[2])
    mx = _N(nt, 'MixShader'); nt.links.new(_math(nt, 'MULTIPLY', fr.outputs[0], 1.6, clamp=True), mx.inputs[0]); nt.links.new(m1.outputs[0], mx.inputs[1]); nt.links.new(gl.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs['Surface']); return m

def m_black_steel(): return mat('V7 deck black steel', '#141312', 0.42, 0.85)
def m_cooler_glow(): return mat('V7 deck cooler glow', '#ffe2b8', 0.5, 0.0, Emission_Color='#ffc98c', Emission_Strength=3.0)
def m_led(): return mat('V7 deck LED', '#fff0dc', 0.4, 0.0, Emission_Color='#ffc68a', Emission_Strength=10.0)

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
    else:  # squat decanter
        prof = [(0, 0), (0.05, 0), (0.07, 0.04), (0.07, 0.12), (0.045, 0.17), (0.02, 0.19), (0.02, 0.22), (0, 0.22)]
    o = _lathe(name, prof, m, 36); top = prof[-2][1]
    c = cyl(name + ' cap', prof[-2][0] + 0.002, 0.03, (0, 0, top - 0.012), cap, segments=16, bevel=0.002); c.parent = o
    return o

def _tumbler(name, m, h=0.095, r=0.036):
    return _lathe(name, [(0, 0), (r * 0.92, 0), (r, h), (r - 0.003, h), (r * 0.92 - 0.003, 0.008), (0, 0.008)], m, 32)

# ================================================================================================ 1. bar
XB0, XB1 = 4.60, 6.00          # backbar
YF = WALL_Y - 0.42             # backbar carcass face -1.1125
XP0, XP1 = 6.00, 6.341         # counter body (east edge of the deck)
YP1 = -2.98                    # counter south end
TOP_B = (0.88, 0.92); TOP_P = (1.01, 1.06); PL = 0.10
STOOLS_Y = (-1.52, -2.12, -2.72); STOOL_X = 5.47

def build_bar():
    coll = _coll(ROOM); teak = m_teak(); tz = m_terrazzo(); brass = VB.m_brass(); steel = m_black_steel()
    dark = mat('V7 deck plinth', '#2b2119', 0.7); parts = []; rng = random.Random(7)
    A = parts.append
    # ---------------------------------------------------------------- backbar carcass
    A(_box('Bar backbar plinth', XB0 + 0.02, XB1, WALL_Y - 0.37, WALL_Y, FLOOR_Z, PL, dark, 0.003))
    A(_box('Bar backbar carcass', XB0, XB1, YF + 0.02, WALL_Y, PL, TOP_B[0], teak, 0.004))
    A(_box('Bar backbar top', XB0 - 0.015, XB1, YF - 0.03, WALL_Y, TOP_B[0], TOP_B[1], tz, 0.006))
    # wine cooler bay x 4.62..5.22: teak frame + glass + lit interior with racked bottles (ends showing)
    cx0, cx1, cz0, cz1 = XB0 + 0.02, XB0 + 0.62, PL + 0.02, TOP_B[0] - 0.02
    fr = 0.045
    for nm, (a0, a1, b0, b1) in {'l': (cx0, cx0 + fr, cz0, cz1), 'r': (cx1 - fr, cx1, cz0, cz1), 'b': (cx0, cx1, cz0, cz0 + fr), 't': (cx0, cx1, cz1 - fr, cz1)}.items():
        A(_box('Bar cooler frame ' + nm, a0, a1, YF - 0.002, YF + 0.02, b0, b1, teak, 0.004))
    gl = decor._m_glass(); A(_box('Bar cooler glass', cx0 + fr, cx1 - fr, YF + 0.006, YF + 0.012, cz0 + fr, cz1 - fr, gl, 0.0))
    A(_box('Bar cooler interior back', cx0 + fr, cx1 - fr, WALL_Y - 0.04, WALL_Y - 0.02, cz0 + fr, cz1 - fr, mat('V7 deck cooler interior', '#2a1d14', 0.6), 0.0))
    A(_box('Bar cooler light', cx0 + fr + 0.01, cx1 - fr - 0.01, YF + 0.05, YF + 0.07, cz1 - fr - 0.012, cz1 - fr - 0.004, m_cooler_glow(), 0.0))
    # cooler side walls + interior floor so it reads as a lit box
    A(_box('Bar cooler cavity', cx0 + fr - 0.01, cx1 - fr + 0.01, WALL_Y - 0.36, WALL_Y - 0.02, cz0 + fr - 0.01, cz0 + fr, mat('V7 deck cooler interior', '#2a1d14', 0.6), 0.0))
    bot_m = [m_bottle('V7 deck bottle green', '#2f4a2a', 2.0), m_bottle('V7 deck bottle amber', '#6b3a12', 2.0), m_bottle('V7 deck bottle smoke', '#3a3530', 2.2)]
    for row in range(4):
        z = cz0 + fr + 0.055 + row * 0.13
        A(_box(f'Bar cooler rack {row}', cx0 + fr, cx1 - fr, WALL_Y - 0.36, YF + 0.03, z - 0.044, z - 0.036, brass, 0.0))
        for k in range(5):
            b = cyl(f'Bar cooler bottle {row}{k}', 0.036, 0.30, (cx0 + fr + 0.055 + k * 0.094, YF + 0.20, z), rng.choice(bot_m), segments=20, axis='Y')
            A(b)
            A(cyl(f'Bar cooler bottle neck {row}{k}', 0.015, 0.06, (cx0 + fr + 0.055 + k * 0.094, YF + 0.03, z), b.data.materials[0], segments=12, axis='Y'))
    # two fluted doors x 5.22..6.00 (reeds on a door panel), brass knobs
    d0 = XB0 + 0.62 + 0.003
    for i in range(2):
        a0 = d0 + i * (XB1 - d0) / 2 + 0.002; a1 = d0 + (i + 1) * (XB1 - d0) / 2 - 0.002
        A(_box(f'Bar door {i}', a0, a1, YF - 0.006, YF + 0.012, PL + 0.004, TOP_B[0] - 0.004, teak, 0.003))
        A(_reeds(f'Bar door flutes {i}', 'x', a0 + 0.012, a1 - 0.012, YF - 0.006, PL + 0.03, TOP_B[0] - 0.03, teak, -1))
        kx = a1 - 0.04 if i == 0 else a0 + 0.04
        A(cyl(f'Bar door knob {i}', 0.013, 0.024, (kx, YF - 0.026, TOP_B[0] - 0.12), brass, segments=20, axis='Y', bevel=0.003))
    # ---------------------------------------------------------------- slat panel + shelves + sconces
    sx0, sx1 = XB0, WALL_STEP_X; n = int((sx1 - sx0) / 0.05)
    A(_box('Bar slat backing', sx0, sx1, WALL_Y - 0.008, WALL_Y, TOP_B[1], 1.80, dark, 0.0))
    for i in range(n):
        x = sx0 + (i + 0.5) * (sx1 - sx0) / n
        A(_box(f'Bar slat {i}', x - 0.019, x + 0.019, WALL_Y - 0.028, WALL_Y - 0.008, TOP_B[1], 1.80, teak, 0.004))
    for k, z in enumerate((1.30, 1.62)):
        A(_box(f'Bar shelf {k}', XB0 + 0.08, XB1 - 0.06, WALL_Y - 0.27, WALL_Y - 0.028, z, z + 0.05, teak, 0.008))
        for bx in (XB0 + 0.22, XB1 - 0.22):
            A(_box(f'Bar shelf bracket {k}{bx:.1f}', bx - 0.012, bx + 0.012, WALL_Y - 0.22, WALL_Y - 0.028, z - 0.012, z, brass, 0.002))
            A(_box(f'Bar shelf bracket upright {k}{bx:.1f}', bx - 0.012, bx + 0.012, WALL_Y - 0.036, WALL_Y - 0.028, z - 0.14, z, brass, 0.002))
        A(_box(f'Bar shelf LED {k}', XB0 + 0.12, XB1 - 0.10, WALL_Y - 0.25, WALL_Y - 0.235, z - 0.004, z - 0.001, m_led(), 0.0))
    # shelf styling: lower shelf -> 4 bottles + pothos; upper -> 5 glasses + small brass bowl
    z1 = 1.35; xs = [XB0 + 0.30, XB0 + 0.40, XB0 + 0.49, XB0 + 0.60]
    for k, (x, kind, mm) in enumerate(zip(xs, ('wine', 'spirit', 'wine', 'spirit'), (bot_m[0], m_bottle('V7 deck bottle clear', '#e8efe8', 0.6), bot_m[1], bot_m[2]))):
        o = _bottle(f'Bar bottle {k}', kind, mm, brass if k % 2 else dark); o.location = (x, WALL_Y - 0.15, z1); A(o)
    pot = decor.make_planter(PFX + 'Bar shelf pothos pot', radius=0.075, height=0.12, style='terracotta')
    pot.location = (XB1 - 0.32, WALL_Y - 0.15, z1); A(pot)
    pth = VB._pothos(PFX + 'Bar shelf pothos', (XB1 - 0.32, WALL_Y - 0.15, z1 + 0.11), random.Random(3), vines=((-0.3, 0.30), (0.15, 0.42), (0.45, 0.22)), edge_y=WALL_Y - 0.27, edge_z=1.35)
    A(pth)
    clear = VB.m_clear_glass('V7 deck glassware', '#f3f7f4', 0.01, 1.5)
    for k in range(5):
        o = _tumbler(f'Bar shelf glass {k}', clear); o.location = (XB0 + 0.25 + k * 0.085, WALL_Y - 0.14, 1.67); A(o)
    bowl = _lathe('Bar shelf brass bowl', [(0, 0), (0.05, 0), (0.09, 0.04), (0.095, 0.05), (0.088, 0.05), (0.045, 0.006), (0, 0.006)], brass, 40); bowl.location = (XB1 - 0.30, WALL_Y - 0.14, 1.67); A(bowl)
    for k, x in enumerate((XB0 + 0.18, 5.92)):
        sc = VB.make_globe_sconce(PFX + f'Bar sconce {k}', brass); sc.matrix_world = _T(x, WALL_Y, 2.00) @ _RZ(0); A(sc)
    # ---------------------------------------------------------------- counter return along the east edge
    A(_box('Bar counter plinth', XP0 + 0.05, XP1, YP1 + 0.05, WALL_Y, FLOOR_Z, PL, dark, 0.003))
    A(_box('Bar counter plinth recess', XP0 + 0.05, XP1, YP1, YP1 + 0.05, FLOOR_Z, PL, dark, 0.003))
    A(_box('Bar counter body', XP0, XP1, YP1, WALL_Y, PL, TOP_P[0], teak, 0.004))
    A(_box('Bar counter recess filler', WALL_STEP_X - 0.01, XP1, WALL_Y - 0.01, WALL_Y2, FLOOR_Z, TOP_P[1], teak, 0.003))
    A(_reeds('Bar counter flutes', 'y', YP1 + 0.02, YF - 0.05, XP0, PL + 0.02, TOP_P[0] - 0.02, teak, -1))
    A(_box('Bar counter top', XP0 - 0.28, XP1 + 0.025, YP1 - 0.03, WALL_Y, TOP_P[0], TOP_P[1], tz, 0.008))
    # brass foot rail on stand-offs along the guest side
    rail = VB._tube(PFX + 'Bar foot rail', [(XP0 - 0.09, YF - 0.08, 0.22), (XP0 - 0.09, YP1 + 0.08, 0.22)], 0.019, brass, 16); A(rail)
    for y in (YF - 0.12, (YF + YP1) / 2, YP1 + 0.12):
        A(cyl(f'Bar foot rail post {y:.2f}', 0.012, 0.09, (XP0 - 0.045, y, 0.22), brass, segments=12, axis='X'))
    # counter styling: brass tray + decanter + 2 tumblers, snake plant at the south end
    tray = _lathe('Bar tray', [(0, 0), (0.17, 0), (0.18, 0.02), (0.175, 0.02), (0.165, 0.004), (0, 0.004)], brass, 48); tray.location = (XP0 - 0.02, -1.62, TOP_P[1]); A(tray)
    dec = _bottle('Bar decanter', 'decanter', m_bottle('V7 deck decanter', '#d8b37a', 0.8), brass); dec.location = (XP0 - 0.05, -1.58, TOP_P[1] + 0.004); A(dec)
    for k, (dx, dy) in enumerate(((0.06, -0.05), (0.04, 0.07))):
        o = _tumbler(f'Bar tumbler {k}', clear); o.location = (XP0 - 0.02 + dx, -1.62 + dy, TOP_P[1] + 0.004); A(o)
    sp = decor.make_planter(PFX + 'Bar snake plant', radius=0.09, height=0.16, style='terracotta'); sp.location = (XP0 + 0.17, YP1 + 0.16, TOP_P[1]); A(sp)
    leafm = mat('V7 deck sansevieria', '#3f5a2c', 0.45); b = decor._B()
    for k in range(9):
        a = 2 * math.pi * k / 9 + rng.uniform(-0.2, 0.2); h = rng.uniform(0.28, 0.42); base = Vector((XP0 + 0.17 + 0.03 * math.cos(a), YP1 + 0.16 + 0.03 * math.sin(a), TOP_P[1] + 0.14))
        ax = Vector((0.18 * math.cos(a), 0.18 * math.sin(a), 1)).normalized(); b.leaf(base, ax, Vector((math.cos(a), math.sin(a), 0)), h, 0.045, leafm, fold=0.3, bend=0.05)
    A(b.obj(PFX + 'Bar snake plant leaves', angle=60))
    # ---------------------------------------------------------------- lights
    for k, x in enumerate((XB0 + 0.6, XB1 - 0.45)):
        A(VB._light(PFX + f'Bar shelf glow {k}', 'AREA', (x, WALL_Y - 0.2, 1.29), 6.0, aim=(x, WALL_Y - 0.2, 0.0), shape='RECTANGLE', sx=0.5, sy=0.05))
    A(VB._light(PFX + 'Bar cooler lamp', 'POINT', ((cx0 + cx1) / 2, YF + 0.12, cz1 - 0.08), 3.0, size=0.04, color=(1.0, 0.8, 0.6)))
    for p_ in parts:
        if p_.name.startswith('Bar '): p_.name = PFX + p_.name
    root = new_root(PFX + 'Bar'); adopt(root, *[q for q in parts if q.parent is None]); root['dims'] = (XP1 - XB0, WALL_Y - YP1, TOP_P[1])
    _link(root, coll)
    # ---------------------------------------------------------------- stools
    stools = []
    for k, y in enumerate(STOOLS_Y):
        s = seating.make_stool(PFX + f'Bar stool {k + 1}', height=0.76, wood='#6a4326', seat_color='cane')
        s.location = (STOOL_X, y, FLOOR_Z + 0.02); s.rotation_euler = (0, 0, math.radians(90 + 45)); _link(s, coll); stools.append(s)
    LOG('v7 deck: bar built: backbar x %.2f..%.2f (face y %.3f), counter x %.2f..%.2f y %.2f..%.2f top %.2f, %d stools facing east'
        % (XB0, XB1, YF, XP0, XP1, WALL_Y, YP1, TOP_P[1], len(stools)))
    return root, stools

# ================================================================================================ 3. balustrade
RAIL = [(1.231, -6.02), (8.52, -6.02), (9.07, -5.858), (9.45, -5.497), (9.61, -5.035), (9.61, -0.5125)]
UPSTAND = 0.30; RAIL_H = 1.10

def build_balustrade():
    o = bpy.data.objects['Walls']; M = o.matrix_world; Mi = M.inverted(); me = o.data; n = 0
    for v in me.vertices:
        p = M @ v.co
        if abs(p.z - 1.1) < 1e-3 and p.x > 1.2 and p.y < -0.5 and p.y > -6.2 and p.x < 9.8:
            v.co = Mi @ Vector((p.x, p.y, UPSTAND)); n += 1
    me.update(); LOG('v7 deck: parapet lowered to', UPSTAND, 'm (', n, 'verts)')
    coll = _coll(ROOM); steel = m_black_steel(); teak = m_teak(); glass = decor._m_glass(); parts = []
    for i, (a, b) in enumerate(zip(RAIL[:-1], RAIL[1:])):
        a, b = Vector((*a, 0)), Vector((*b, 0)); d = b - a; L = d.length; t = d.normalized(); ang = math.degrees(math.atan2(t.y, t.x))
        npan = max(1, math.ceil(L / 1.45)); pw = L / npan
        for k in range(npan + 1):
            p = a + t * (pw * k); parts.append(box(f'Balustrade post {i}.{k}', (0.04, 0.04, RAIL_H - UPSTAND - 0.04), (p.x, p.y, (UPSTAND + RAIL_H - 0.04) / 2), steel, bevel=0.004))
        for k in range(npan):
            p = a + t * (pw * (k + 0.5)); g = box(f'Balustrade glass {i}.{k}', (pw - 0.06, 0.012, RAIL_H - UPSTAND - 0.10), (0, 0, 0), glass, bevel=0.002)
            g.location = (p.x, p.y, UPSTAND + 0.04 + (RAIL_H - UPSTAND - 0.10) / 2); g.rotation_euler = (0, 0, math.radians(ang)); parts.append(g)
        sh = box(f'Balustrade shoe {i}', (L + 0.02, 0.05, 0.04), (0, 0, 0), steel, bevel=0.004); sh.location = ((a + b) / 2 + Vector((0, 0, UPSTAND + 0.02))); sh.rotation_euler = (0, 0, math.radians(ang)); parts.append(sh)
        hr = box(f'Balustrade teak handrail {i}', (L + 0.07, 0.085, 0.045), (0, 0, 0), teak, bevel=0.012); hr.location = ((a + b) / 2 + Vector((0, 0, RAIL_H - 0.0225))); hr.rotation_euler = (0, 0, math.radians(ang)); parts.append(hr)
        cap = box(f'Balustrade rail channel {i}', (L + 0.02, 0.03, 0.03), (0, 0, 0), steel, bevel=0.003); cap.location = ((a + b) / 2 + Vector((0, 0, RAIL_H - 0.06))); cap.rotation_euler = (0, 0, math.radians(ang)); parts.append(cap)
    for p_ in parts: p_.name = PFX + p_.name
    root = new_root(PFX + 'Glass balustrade'); adopt(root, *parts); _link(root, coll)
    LOG('v7 deck: glass balustrade', len(parts), 'parts along', len(RAIL) - 1, 'runs')
    return root

# ================================================================================================ 4. river view
def ensure_pano(log=print):
    if os.path.exists(PANO): return PANO
    os.makedirs(PANO_DIR, exist_ok=True)
    src = bpy.data.filepath
    if not src or bpy.data.is_dirty:
        src = os.path.join(PANO_DIR, '_src.blend'); bpy.ops.wm.save_as_mainfile(filepath=src, copy=True)
    log('v7 deck: rendering the river panorama (once) ->', PANO)
    subprocess.run([sys.executable, os.path.join(_HERE, 'v7_river.py'), src, PANO, '6144', '32'], check=True)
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
    img = bpy.data.images.get('river_pano_v1') or bpy.data.images.load(path); img.name = 'river_pano_v1'; img.alpha_mode = 'CHANNEL_PACKED'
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
    inv = M('SUBTRACT', 1.0, it.outputs['Alpha'])
    sc_ = nt.nodes.new('ShaderNodeVectorMath'); sc_.operation = 'SCALE'; L(skyc, sc_.inputs[0]); L(inv, sc_.inputs['Scale'])
    add = nt.nodes.new('ShaderNodeVectorMath'); add.operation = 'ADD'; L(sc_.outputs[0], add.inputs[0]); L(it.outputs['Color'], add.inputs[1])
    L(add.outputs[0], target)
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
    relayout(); build_balustrade(); build_bar(); river_world(log)
    bpy.context.view_layer.update(); sc['v7_deck_applied'] = 1

if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if x.endswith('.blend')]
    src = a[0] if a else os.path.join(S, 'out', 'v5.blend'); dst = a[1] if len(a) > 1 else os.path.join(S, 'out', 'v7_deck_test.blend')
    assert os.path.abspath(src) != os.path.abspath(dst), 'refusing to overwrite the input'
    bpy.ops.wm.open_mainfile(filepath=src)
    apply()
    bpy.ops.wm.save_as_mainfile(filepath=dst, copy=True)
    print('saved', dst)
