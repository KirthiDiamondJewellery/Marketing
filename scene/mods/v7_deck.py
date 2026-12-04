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
PANO_DIR = os.path.join(S, 'assets', 'river'); PANO = os.path.join(PANO_DIR, 'river_pano_v4.exr')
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
    ('Jhoola swing #154', 3.55, -2.70, None),            # faces S; moved 0.6 m nearer the balustrade
    ('Round table #157', 3.55, -3.85, None),
    ('Urli #158', 3.55, -3.85, None),
    ('Armchair #155', 2.35, -4.25, 10.0),                # front (-Y) faces the river, a shallow V either side of the table
    ('Armchair #156', 4.75, -4.25, -10.0),
    ('Rug #153', 3.55, -3.50, None),
    ('Pouf #159', 5.55, -4.55, None),
    ('Lantern #162', 1.52, -5.12, None),
    ('Lantern #165', 6.80, -0.78, None),
    ('Tree #170 planter', 7.20, -4.74, None),            # the two big tree pots stand south of the bar's sight line east to the river bend
    ('Tree #169 planter', 8.85, -4.40, None),
]

DROP = ['Lantern #163', 'Lantern #164', 'Pot plant #168', 'Pot plant #183', 'Pot plant #184', 'Pot plant #185', 'Plant #161']   # max 2 of any decor piece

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
    LOG('v7 deck: re-laid', len(moved), 'pieces')
    return moved

# ================================================================================================ materials
def m_teak():
    """the flat's old-teak joinery family (shared name with the kitchens / wardrobes)"""
    return K.wood_material('V7 teak joinery', 'wood_oak_mid', ['oak_veneer_01', 'oak_veneer_03'], '#7e5230', tile=0.9, rough_mul=0.95, rough_add=0.14)

def m_terrazzo(): return MK.terrazzo()                 # shared 'Terrazzo worktop'
def m_brass(): return MK.antique_brass()               # shared 'Antique brass'

def m_fabric(name, hexc, sheen=0.35):
    m = bpy.data.materials.get(name)
    if m: return m
    m, nt, p = VB._new(name); L = nt.links.new; vec = VB._wpos(nt)
    c = col(hexc); L(_mixc(nt, _math(nt, 'MULTIPLY', _noise(nt, vec, 9.0, 3.0), 0.5), c, tuple(v * 0.82 for v in c)), p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.88; p.inputs['Sheen Weight'].default_value = sheen; p.inputs['Sheen Tint'].default_value = (*c, 1)
    L(_bump(nt, _noise(nt, vec, 900.0, 1.0), 0.12, 0.0004), p.inputs['Normal']); return m

HERO = {'teal': '#1d6b68', 'saffron': '#e2962a', 'pink': '#c7346f'}     # deck hero colours, each used 3+ times
def m_hero(k): return m_fabric('V7 deck cotton ' + k, HERO[k])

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
def m_smoked_glass(): return mat('V7 deck smoked glass', '#3a3127', 0.03, 0.0, Transmission_Weight=0.85, IOR=1.5)
def m_cooler_glow(): return mat('V7 deck cooler glow', '#ffe2b8', 0.5, 0.0, Emission_Color='#ffc98c', Emission_Strength=6.0)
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
STOOLS_Y = (-2.20, -2.78, -3.36); STOOL_X = 5.47
SLAT_TOP = 2.86                # under the 2.9 m wall head / coping
SH0, SH1 = 4.92, 5.68          # floating shelves (between the sconces)
SCONCE_X = (4.78, 5.82); SCONCE_Z = 1.90
VENT = (5.10, 5.67, 1.83, 2.32)

def build_bar():
    coll = _coll(ROOM); teak = m_teak(); tz = m_terrazzo(); brass = m_brass(); steel = m_black_steel()
    dark = mat('V7 deck plinth', '#2b2119', 0.7); parts = []; rng = random.Random(7)
    A = parts.append
    # ---------------------------------------------------------------- backbar carcass
    A(_box('Bar backbar plinth', XB0 + 0.02, XB1, WALL_Y - 0.37, WALL_Y, FLOOR_Z, PL, dark, 0.003))
    A(_box('Bar backbar top', XB0 - 0.015, XB1, YF - 0.03, WALL_Y, TOP_B[0], TOP_B[1], tz, 0.003))
    cx0, cx1, cz0, cz1 = XB0 + 0.02, XB0 + 0.62, PL + 0.02, TOP_B[0] - 0.02
    fr = 0.045
    A(_box('Bar backbar carcass', cx1, XB1, YF + 0.02, WALL_Y, PL, TOP_B[0], teak, 0.004))
    A(_box('Bar backbar end panel', XB0, cx0 + 0.01, YF - 0.02, WALL_Y, PL, TOP_B[0], teak, 0.004))
    A(_box('Bar cooler top panel', cx0, cx1, YF + 0.02, WALL_Y, cz1, TOP_B[0], teak, 0.003))
    A(_box('Bar cooler floor', cx0, cx1, YF + 0.02, WALL_Y, PL, cz0, teak, 0.003))
    A(_box('Bar cooler side', cx1 - 0.012, cx1, YF + 0.02, WALL_Y, PL, TOP_B[0], teak, 0.003))
    A(_box('Bar cooler interior back', cx0, cx1, WALL_Y - 0.04, WALL_Y - 0.02, cz0, cz1, teak, 0.0))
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
    for nm, (a0, a1, b0, b1) in {'w': (sx0, vx0, TOP_B[1], SLAT_TOP), 'e': (vx1, sx1, TOP_B[1], SLAT_TOP), 'lo': (vx0, vx1, TOP_B[1], vz0), 'hi': (vx0, vx1, vz1, SLAT_TOP)}.items():
        A(_box(f'Bar slat backing {nm}', a0, a1, WALL_Y - 0.008, WALL_Y, b0, b1, dark, 0.0))
    for i in range(n):
        x = sx0 + (i + 0.5) * (sx1 - sx0) / n; z0 = TOP_P[1] if x > XP0 - 0.025 else TOP_B[1]
        A(_box(f'Bar slat {i}', x - 0.019, x + 0.019, WALL_Y - 0.028, WALL_Y - 0.008, z0, SLAT_TOP, teak, 0.003))
    A(_box('Bar slat trim w', sx0 - 0.032, sx0, WALL_Y - 0.045, WALL_Y, TOP_B[1], SLAT_TOP + 0.02, teak, 0.004))
    A(_box('Bar slat trim e', sx1 - 0.002, sx1 + 0.03, WALL_Y - 0.045, WALL_Y, TOP_P[1], SLAT_TOP + 0.02, teak, 0.004))
    A(_box('Bar slat trim top', sx0 - 0.032, sx1 + 0.03, WALL_Y - 0.05, WALL_Y, SLAT_TOP, SLAT_TOP + 0.04, teak, 0.004))
    for k, z in enumerate((1.30, 1.62)):
        A(_box(f'Bar shelf {k}', SH0, SH1, WALL_Y - 0.27, WALL_Y - 0.028, z, z + 0.05, teak, 0.006))
        for bx in (SH0 + 0.12, SH1 - 0.12):
            A(_box(f'Bar shelf bracket {k}{bx:.2f}', bx - 0.012, bx + 0.012, WALL_Y - 0.22, WALL_Y - 0.028, z - 0.012, z, brass, 0.002))
            A(_box(f'Bar shelf bracket upright {k}{bx:.2f}', bx - 0.012, bx + 0.012, WALL_Y - 0.036, WALL_Y - 0.028, z - 0.14, z, brass, 0.002))
        A(_box(f'Bar shelf lip {k}', SH0, SH1, WALL_Y - 0.27, WALL_Y - 0.255, z - 0.028, z + 0.002, teak, 0.002))
        A(_box(f'Bar shelf LED {k}', SH0 + 0.04, SH1 - 0.04, WALL_Y - 0.25, WALL_Y - 0.238, z - 0.006, z - 0.002, m_led(), 0.0))
    # lower shelf: 3 bottles + a carafe; upper shelf: 2 wine glasses + a small antique-brass bowl
    z1 = 1.35
    clear = VB.m_clear_glass('V7 deck glassware', '#f3f7f4', 0.01, 1.5)
    for k, (x, kind, mm, cap) in enumerate(((SH0 + 0.10, 'wine', bot_m[0], foil[0]), (SH0 + 0.21, 'gin', bot_m[5], brass), (SH0 + 0.33, 'spirit', bot_m[1], dark))):
        o = _bottle(f'Bar bottle {k}', kind, mm, cap); o.location = (x, WALL_Y - 0.15, z1); A(o)
    car = _lathe('Bar carafe', [(0, 0), (0.045, 0), (0.05, 0.02), (0.052, 0.11), (0.03, 0.17), (0.026, 0.23), (0.031, 0.25), (0.027, 0.25), (0.022, 0.23), (0.026, 0.17), (0.047, 0.11), (0.045, 0.024), (0, 0.006)], clear, 40)
    car.location = (SH1 - 0.16, WALL_Y - 0.15, z1); A(car)
    for k, x in enumerate((SH0 + 0.12, SH0 + 0.23)):
        o = _wineglass(f'Bar shelf wine glass {k}', clear); o.location = (x, WALL_Y - 0.14, 1.67); A(o)
    bowl = _lathe('Bar shelf brass bowl', [(0, 0), (0.05, 0), (0.09, 0.04), (0.095, 0.05), (0.088, 0.05), (0.045, 0.006), (0, 0.006)], brass, 40); bowl.location = (SH1 - 0.17, WALL_Y - 0.14, 1.67); A(bowl)
    for k, x in enumerate(SCONCE_X):
        sc = VB.make_globe_sconce(PFX + f'Bar sconce {k}', brass); sc.matrix_world = _T(x, WALL_Y - 0.028, SCONCE_Z) @ _RZ(0); A(sc)
    # ---------------------------------------------------------------- counter return along the east edge (fluted west, south and east faces)
    A(_box('Bar counter plinth', XP0 + 0.05, XP1 - 0.05, YP1 + 0.05, WALL_Y, FLOOR_Z, PL, dark, 0.003))
    A(_box('Bar counter body', XP0, XP1, YP1, WALL_Y, PL, TOP_P[0], teak, 0.004))
    A(_box('Bar counter recess filler', WALL_STEP_X - 0.01, XP1, WALL_Y - 0.01, WALL_Y2, FLOOR_Z, TOP_P[1], teak, 0.003))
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
    sp = decor.make_planter(PFX + 'Bar snake plant', radius=0.10, height=0.17, style='basket', color='#1d6b68'); sp.location = (XP0 + 0.17, YP1 + 0.17, TOP_P[1]); A(sp)
    leafm = mat('V7 deck sansevieria', '#3f5a2c', 0.45); b = decor._B()
    for k in range(9):
        a = 2 * math.pi * k / 9 + rng.uniform(-0.2, 0.2); h = rng.uniform(0.28, 0.42); base = Vector((XP0 + 0.17 + 0.03 * math.cos(a), YP1 + 0.17 + 0.03 * math.sin(a), TOP_P[1] + 0.15))
        ax = Vector((0.18 * math.cos(a), 0.18 * math.sin(a), 1)).normalized(); b.leaf(base, ax, Vector((math.cos(a), math.sin(a), 0)), h, 0.045, leafm, fold=0.3, bend=0.05)
    A(b.obj(PFX + 'Bar snake plant leaves', angle=60))
    # ---------------------------------------------------------------- lights (all 2700 K, hidden from the camera)
    for k, z in enumerate((1.285, 1.605)):
        A(VB._light(PFX + f'Bar shelf glow {k}', 'AREA', ((SH0 + SH1) / 2, WALL_Y - 0.2, z), 5.0, aim=((SH0 + SH1) / 2, WALL_Y - 0.2, 0.0), shape='RECTANGLE', sx=SH1 - SH0 - 0.1, sy=0.03))
    A(VB._light(PFX + 'Bar cooler lamp', 'POINT', ((cx0 + cx1) / 2, YF + 0.14, cz1 - 0.08), 8.0, size=0.04, color=WARM))
    for p_ in parts:
        if p_.name.startswith('Bar '): p_.name = PFX + p_.name
    for q in parts:
        for o in C.family(q):
            if o.type == 'LIGHT':
                o.data.color = WARM
                try: o.visible_camera = False
                except Exception: pass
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

def build_beds():
    coll = _coll(ROOM); teak = m_teak(); parts = []
    mulch = mat('V7 deck bed mulch', '#3a2e24', 0.95)
    bm = bmesh.new(); vs = [bm.verts.new((x, y, FLOOR_Z)) for x, y in BED]; f = bm.faces.new(vs)
    if f.normal.z < 0: f.normal_flip()
    ex = bmesh.ops.extrude_face_region(bm, geom=[f]); top = [g for g in ex['geom'] if isinstance(g, bmesh.types.BMFace)][0]
    bmesh.ops.translate(bm, vec=(0, 0, BED_H), verts=top.verts)
    ins = bmesh.ops.inset_region(bm, faces=[top], thickness=0.045, depth=0.0)
    bmesh.ops.translate(bm, vec=(0, 0, -0.03), verts=top.verts)
    me = bpy.data.meshes.new(PFX + 'Planter bed'); bm.to_mesh(me); bm.free(); me.materials.append(teak); me.materials.append(mulch)
    for p in me.polygons: p.material_index = 1 if (p.normal.z > 0.9 and p.center.z < FLOOR_Z + BED_H - 0.01) else 0
    bed = bpy.data.objects.new(PFX + 'Planter bed', me); coll.objects.link(bed); parts.append(bed)
    bev = bed.modifiers.new('bevel', 'BEVEL'); bev.width = 0.004; bev.segments = 2; bev.limit_method = 'ANGLE'
    # planting: irregular drifts of 4 species (ferns re-used from the old lawn, fountain grass, mondo grass, sansevieria), all < 0.6 m
    zs = FLOOR_Z + BED_H - 0.03; rng = random.Random(11)
    ferns = [bpy.data.objects.get(PFX + f'Shrub #{n}') for n in range(172, 183)]; ferns = [q for q in ferns if q]
    grass_m = mat('V7 deck fountain grass', '#8f8a52', 0.6); mondo_m = mat('V7 deck mondo grass', '#24331c', 0.5); sans_m = mat('V7 deck sansevieria', '#3f5a2c', 0.45)
    gb = decor._B(); lb = decor._B()
    path = [(x, -5.68) for x in [1.45 + 0.0 * i for i in range(1)]]
    x = 1.45; spots = []
    while x < 8.55:
        spots.append((x, -5.67 + rng.uniform(-0.05, 0.05))); x += rng.uniform(0.30, 0.48)
    for c in ((8.85, -5.62), (9.08, -5.42), (9.22, -5.20)): spots.append(c)
    kinds = []; order = ['fern', 'grass', 'mondo', 'sans', 'grass', 'fern', 'mondo']; oi = 0
    while len(kinds) < len(spots):
        kinds += [order[oi % len(order)]] * rng.randint(2, 4); oi += 1
    nf = 0
    for (x, y), kd in zip(spots, kinds):
        if kd == 'fern' and nf < len(ferns):
            o = ferns[nf]; nf += 1; bb = _bbox(o); w0 = max(bb[1].x - bb[0].x, bb[1].y - bb[0].y)
            s = rng.uniform(0.48, 0.6) / w0                                   # fern footprint 0.45..0.58 m -> fits the 0.56 m bed
            o.rotation_euler = (0, 0, o.rotation_euler.z + rng.uniform(0, 2 * math.pi)); o.scale = tuple(v * s for v in o.scale); bpy.context.view_layer.update()
            bb = _bbox(o); c = (bb[0] + bb[1]) / 2; o.location.x += x - c.x; o.location.y += y - c.y; o.location.z += zs - bb[0].z + 0.01
        elif kd in ('grass', 'fern'):
            _blades(gb, (x, y, zs), rng.randint(40, 60), rng.uniform(0.42, 0.58), 0.30, grass_m, rng, w=0.006, arch=0.35)
        elif kd == 'mondo':
            _blades(gb, (x, y, zs), rng.randint(45, 65), rng.uniform(0.17, 0.24), 0.26, mondo_m, rng, w=0.004, arch=0.5)
        else:
            for k in range(rng.randint(5, 8)):
                a = rng.uniform(0, 2 * math.pi); h = rng.uniform(0.32, 0.5); base = Vector((x + 0.05 * math.cos(a), y + 0.05 * math.sin(a), zs))
                ax = Vector((0.2 * math.cos(a), 0.2 * math.sin(a), 1)).normalized(); lb.leaf(base, ax, Vector((math.cos(a), math.sin(a), 0)), h, 0.05, sans_m, fold=0.3, bend=0.06)
    for i in range(nf, len(ferns)):                                  # spare ferns: delete (never more than the bed needs)
        for q in C.family(ferns[i])[::-1]: bpy.data.objects.remove(q, do_unlink=True)
    g = gb.obj(PFX + 'Planter bed grasses', angle=70); l = lb.obj(PFX + 'Planter bed sansevieria', angle=60)
    for q in (g, l):
        for pl in q.data.polygons: pl.use_smooth = True
        _link(q, coll)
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
    root = new_root(PFX + 'Glazed planter plant'); adopt(root, lv, *tubes); _link(root, coll)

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
        hr = box(f'Balustrade teak handrail {i}', (L + 0.05, 0.05, 0.04), (0, 0, 0), teak, bevel=0.008); hr.location = ((a + b) / 2 + Vector((0, 0, RAIL_H - 0.02))); hr.rotation_euler = (0, 0, math.radians(ang)); parts.append(hr)
        cap = box(f'Balustrade rail channel {i}', (L + 0.02, 0.026, 0.024), (0, 0, 0), steel, bevel=0.003); cap.location = ((a + b) / 2 + Vector((0, 0, RAIL_H - 0.052))); cap.rotation_euler = (0, 0, math.radians(ang)); parts.append(cap)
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
    deck_floor(); relayout(); soft_furnishing(); glazed_planter(); build_balustrade(); build_beds(); build_bar(); river_world(log)
    bpy.context.view_layer.update(); sc['v7_deck_applied'] = 1

if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if x.endswith('.blend')]
    src = a[0] if a else os.path.join(S, 'out', 'v5.blend'); dst = a[1] if len(a) > 1 else os.path.join(S, 'out', 'v7_deck_test.blend')
    assert os.path.abspath(src) != os.path.abspath(dst), 'refusing to overwrite the input'
    bpy.ops.wm.open_mainfile(filepath=src)
    apply()
    bpy.ops.wm.save_as_mainfile(filepath=dst, copy=True)
    print('saved', dst)
