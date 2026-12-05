"""v8 MASTER WALK-IN, OPTION A2d (client decision 5 Dec: "implement walk-in option A2d everywhere")

    import v8_master_walkin_a2d as A2D; A2D.apply()               # on the open FINAL blend (A2b already applied by v8_master_walkin_a2)
    python3 v8_master_walkin_a2d.py in.blend out.blend           # CLI (never overwrites in.blend)

Design: plans/master-suite-v8/a2d/DESIGN_A2D.md rev 1 + FEASIBILITY_A2D.md P1 (bed west strip 869 / seated 419) + draw_a2d.py constants.
Converts the built A2b walk-in into A2d:
  * partition P moved 230 W to x -3.099..-2.999 (steel pocket frame, 63 cavity, SAME 35 teak / reeded-glass pocket leaf, O1 899 clear,
    pocket zone y -7.5425..-6.5425); notch fill shortened to x -3.469..-3.099;
  * west run 550 full length WA / WB / WC (to the S wall), east run 350 on P: EA (4 drawers, worktop, shelves), EB (shoes, end-on hang),
    EN (closed fielded teak back of the dressing niche, 2.10 shelf over), EC (3 drawers + shelves); 800 straight passage, W2 0 % blocked;
    sliding top-band doors 2.404-2.815 to the ceiling both sides; 90 x 40 batten on the new axis x -3.849 with 7 spots S1-S7;
  * the dressing niche in P's solid zone, open to the bedroom: clear y -7.6605..-8.5605 x 2000 high, 450 deep incl. P, teak top 900 x 424 at
    0.76 flush with the bedroom face, 2 small drawers, mirror 860 x 1100 in a teak bead + brass fillet, teak architrave 65 + 8 brass fillet,
    LN1 jamb strips + LN2 head strip (2700 K), SWN / SON plates on the south lining; teak bi-fold shutters S1 shown OPEN (folded back on P);
    backless teak stool 440 x 320, seat 450, tucked under the top;
  * the A2b dressing alcove (table, swing mirror + LED, modesty panel, walk-in stool, pachira, S6 spur, S7 / S8 face lights) is removed;
    the W2 TDBU linen blind and the lime-washed reveal are KEPT (DESIGN_A2D sec. 1 "kept from A2b without change");
  * skirting (walk-in + bedroom), block skim, lime-wash skins, O1 liners / architrave refitted to the new P; bed (axis -1.04), nightstands,
    the flat column mirror on MZ-12, D1 and its stop, door D and its stop are not touched.
Reuses the A2b module's materials and construction helpers (Acc per-board UVs, old-teak r4, pale ash liner, Antique brass, reeded glass,
_panel / _shelf / _top_band / _spot / pocket_leaf / garments ...) so the quality is identical.  Every object created is named
'v8_walkin_a2d ...' (collection 'v8_walkin_a2d'); removed / moved / created and the checks are logged to mods/v8_master_walkin_a2d.json.
Idempotent: a second apply() removes its own objects first; the A2b-only objects are removed on the first run only (they are gone after)."""
import bpy, bmesh, math, os, sys, json, random
import numpy as np
from mathutils import Vector, Matrix

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path: sys.path.insert(0, _HERE)
for _d in (os.path.join(os.path.dirname(_HERE), 'tools'), os.path.join(os.path.dirname(_HERE), 'assets', 'tools')):
    if os.path.isdir(_d) and _d not in sys.path: sys.path.append(_d)          # pbr.py lives in scene/tools in this checkout
import v8_master_walkin_a2 as A2

PFX = 'v8_walkin_a2d '
COLL = 'v8_walkin_a2d'
A2_PFX = 'v8_walkin_a2 '
LOGF = os.path.join(_HERE, 'v8_master_walkin_a2d.json')
ROOM, WIN = A2.ROOM, A2.WIN
LOG = {'package': 'v8_walkin_a2d', 'removed': [], 'moved': [], 'created': [], 'notes': [], 'checks': {}, 'probe': {}}

# ------------------------------------------------------------------------------------------------ A2d geometry (scene metres, DESIGN_A2D sec. 11)
YN, YS = A2.YN, A2.YS
XE, XC, NIB = A2.XE, A2.XC, A2.NIB
BLKX, BLKY, SKIM = A2.BLKX, A2.BLKY, A2.SKIM
OY0, OY1, LIN, OH = A2.OY0, A2.OY1, A2.LIN, A2.OH
POCK = A2.POCK                                    # pocket mouth -6.5425, pocket end -7.4925, end stud -7.5425
SK, T, ZB, SH = A2.SK, A2.T, A2.ZB, A2.SH
PX0, PX1 = -3.099, -2.999                         # P walk-in face / bedroom face (A2b -2.869 / -2.769): 230 W
PX0_A2B, PX1_A2B = A2.PX0, A2.PX1
JB, JF = -4.799, -4.249                           # west run 550 (back on 20 battens), front 30 W of W2's west jamb
EBK, EF = -3.105, -3.449                          # east run 344 + 6 off P (= niche protrusion)
JY0, EY0, YEND = -6.510, -6.5425, -9.0925         # run starts / run ends (+ 20 scribe to the S wall)
W_PANELS = [(-6.510, -6.532), (-7.300, -7.322), (-8.0905, -8.1125), (-9.0705, -9.0925)]
W_BAYS = [(-6.532, -7.300), (-7.322, -8.0905), (-8.1125, -9.0705)]                 # WA long hang | WB double hang | WC long hang (new)
E_PANELS = [(-6.5425, -6.5645), (-7.0815, -7.1035), (-7.6205, -7.6425), (-8.5785, -8.6005), (-9.0705, -9.0925)]
E_BAYS = [(-6.5645, -7.0815), (-7.1035, -7.6205), (-7.6425, -8.5785), (-8.6005, -9.0705)]   # EA drawers | EB shoes | EN niche box | EC drawers
NICHE_BOX = (-3.449, -2.999, -8.5785, -7.6425, 0.0, 2.06)     # outer incl. linings (x0 x1 y0 y1 z0 z1)
NICHE_CLR = (-3.423, -2.999, -8.5605, -7.6605, 0.0, 2.00)     # mirror face -> P bedroom face
NICHE_TRIM = [(-7.5925, -7.6425), (-8.5785, -8.6285)]         # steel-stud trimmers in P
XBACK = (-3.449, -3.431)                                      # 18 box back (teak-faced to the walk-in = EN)
TOP = (-3.423, -2.999, -8.5605, -7.6605, 0.73, 0.76)
DRAWERS_N = [(-8.5605, -8.1205), (-8.1005, -7.6605)]          # z 0.65-0.73, 380 deep
MIRROR_N = (-3.423, -8.5405, -7.6805, 0.80, 1.90)             # glass 860 x 1100, face x -3.423
ARCH_N = dict(w=0.065, p=0.020, fil=0.008)                    # bedroom-face architrave 65 x 20, 8 brass fillet on the inner edge
STOOL_TUCK = (-3.339, -3.019, -8.3305, -7.8905)               # backless teak stool 320 (x) x 440 (y), seat 0.450
SHUT = dict(leaf=0.257, t=0.022, z0=0.03, z1=2.03, N=(-7.5955, -7.3385), S=(-8.6255, -8.8825))   # S1 bi-fold packs, folded OPEN on P
SO3_Y = -8.97
XAX = (JF + EF) / 2                               # batten / passage axis -3.849 (A2b -3.744)
SPOTS = ((-6.10, '0'), (-6.80, 'W'), (-7.10, 'E'), (-7.40, 'E'), (-7.80, 'W'), (-8.35, 'W'), (-8.85, 'E'))   # S1-S7 (DESIGN_A2D sec. 7)
SPOT_AIM, SPOT_BEAM = 27.0, 36.0
FILL = A2.FILL                                    # 70 teak scribe filler at the S end of both bands
W2X, W2Z = A2.W2X, A2.W2Z
BX = A2.BX                                        # bed axis -1.04: NOT moved
D1Y, DOORD = A2.D1Y, A2.DOORD
SEAT_ENV = -2.549                                 # seated envelope (450 behind the table front)
NS_W_DESIGN = 0.505
GEOM = dict(PX0=PX0, PX1=PX1, JB=JB, JF=JF, EBK=EBK, EF=EF, JY0=JY0, EY0=EY0, YE=YEND, W_PANELS=W_PANELS, W_BAYS=W_BAYS,
            E_PANELS=E_PANELS, E_BAYS=E_BAYS, XAX=XAX, SPOTS=SPOTS, SPOT_AIM=SPOT_AIM, SPOT_BEAM=SPOT_BEAM)

# ------------------------------------------------------------------------------------------------ A2b-module reuse (patched to the A2d prefix / geometry)
_ORIG_NEW_MAT = getattr(A2, '_a2d_orig_new_mat', None) or A2._new_mat
A2._a2d_orig_new_mat = _ORIG_NEW_MAT

def _new_mat_shared(name):
    """A2d materials ARE the A2b materials: a name with the A2d prefix resolves to the existing A2b material of the same recipe"""
    if name.startswith(PFX):
        m = bpy.data.materials.get(A2_PFX + name[len(PFX):])
        if m is not None: return m, False
    return _ORIG_NEW_MAT(name)

def _patch():
    A2.PFX = PFX; A2.COLL = COLL; A2.LOG = LOG; A2._new_mat = _new_mat_shared
    for k, v in GEOM.items(): setattr(A2, k, v)
    A2.STRIPS.clear(); A2.LED_EXTRA.clear(); A2.DOORS.clear()

def log(*a):
    s = ' '.join(str(x) for x in a); print('v8_walkin_a2d:', s, flush=True)
_T, _Rz, _Rx, _Ry = A2._T, A2._Rz, A2._Rx, A2._Ry
_own, _family, _alive, _wbox, _fam_box = A2._own, A2._family, A2._alive, A2._wbox, A2._fam_box

def _remove_family(root, why):
    fam = _family(root)
    for o in reversed(fam):
        LOG['removed'].append(f'{o.name}  [{why}]'); bpy.data.objects.remove(o, do_unlink=True)
    return len(fam)

# ================================================================================================ 1. clear: own objects + the A2b-only parts
A2B_KILL = ('Master Walk-in – ', f'{ROOM} – O1 teak architrave', f'{ROOM} – Plant', f'{ROOM} – teak skirting')
A2B_KEEP = ('Master Walk-in – D1 brass wall door stop', 'Master Walk-in – W2 pleated linen blind', 'Master Walk-in – W2 reveal lime-wash')
A2B_WHY = {'partition P': 'P moved 230 W (rebuilt at x -3.099..-2.999)', 'pocket door leaf': 'same leaf, rebuilt in the moved pocket',
           'notch fill': 'notch fill shortened to the new P', 'O1 teak': 'O1 rebuilt in the moved P', 'teak storage run': 'A2b runs -> A2d runs',
           'dressing table': 'A2b dressing alcove removed (A2d: niche in P)', 'swing mirror': 'A2b dressing alcove removed',
           'dressing stool': 'A2b walk-in stool removed (A2d stool in the niche)', 'Plant': 'pachira dropped (DESIGN_A2D 4.3)',
           'ceiling': 'batten moved to x -3.849, 7 spots', 'spot': 'A2b spot / face light removed', 'skirting': 'skirting refitted to the new P',
           'lime': 'skins refitted to A2d', 'garments': 'rebuilt for WA / WB / WC / EB', 'shoes': 'rebuilt', 'styling': 'rebuilt',
           'runner': 'runner re-centred on the new passage', 'strip': 'A2b bay strips (rebuilt with the A2d bays)', 'LED': 'swing-mirror LED removed'}

def _why(n):
    return next((v for k, v in A2B_WHY.items() if k in n), 'A2b-only part (A2d replaces it)')

def clear():
    n = 0
    for o in list(bpy.data.objects):
        if not _alive(o): continue
        if o.name.startswith(PFX) and (o.parent is None or not o.parent.name.startswith(PFX)):
            n += _remove_family(o, 'previous A2d run')
    for o in list(bpy.data.objects):
        if not _alive(o) or not o.name.startswith(A2_PFX): continue
        rest = o.name[len(A2_PFX):]
        if not rest.startswith(A2B_KILL) or rest.startswith(A2B_KEEP): continue
        if o.parent is not None and o.parent.name.startswith(A2_PFX) and o.parent.name[len(A2_PFX):].startswith(A2B_KILL): continue
        n += _remove_family(o, _why(rest))
    for m in [m for m in bpy.data.materials if m.name.startswith(PFX) and m.users == 0]: bpy.data.materials.remove(m)
    bpy.context.view_layer.update(); log('cleared', n, 'objects')

# ================================================================================================ 2. architecture: P with the niche opening, notch, O1
def architecture(M):
    import common as C
    H = A2.H; sand, teak, mt = M['sand'], M['teak'], M['mteak']; out = []
    def wbox(name, x0, x1, y0, y1, z0, z1):
        o = C.box(PFX + name, (x1 - x0, abs(y1 - y0), z1 - z0), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), sand, bevel=0.0015); return _own(o)
    ny, sy = NICHE_BOX[3], NICHE_BOX[2]
    out.append(wbox(f'{WIN} – partition P (solid south, niche S trimmer)', PX0, PX1, YS, sy, 0, H))
    out.append(wbox(f'{WIN} – partition P (solid, niche N trimmer + 100 solid to the pocket end stud)', PX0, PX1, ny, POCK[2], 0, H))
    out.append(wbox(f'{WIN} – partition P over the niche (box header 2.06-2.12 + board)', PX0, PX1, sy, ny, NICHE_BOX[5], H))
    out.append(wbox(f'{WIN} – partition P pocket skin passage side', PX0, PX0 + SK, POCK[2], OY0, 0, H))
    out.append(wbox(f'{WIN} – partition P pocket skin bedroom side', PX1 - SK, PX1, POCK[2], OY0, 0, H))
    out.append(wbox(f'{WIN} – partition P pocket head', PX0 + SK, PX1 - SK, POCK[2], OY0, OH + 0.03, H))
    out.append(wbox(f'{WIN} – partition P north', PX0, PX1, OY1, YN, 0, H))
    out.append(wbox(f'{WIN} – partition P head over O1', PX0, PX1, OY0, OY1, OH + LIN, H))
    out.append(wbox(f'{WIN} – notch fill (continues the RCC block face)', BLKX, PX0, BLKY, YN, 0, H))
    A = A2.Acc(11)
    A.box(teak, PX0, PX1, OY1 - LIN, OY1, 0, OH + LIN, grain='z', bevel=0.002)
    A.box(teak, PX0, PX1, OY0, OY1, OH, OH + LIN, grain='y', bevel=0.002)
    A.box(teak, PX0, PX0 + SK, OY0, OY0 + LIN, 0, OH, grain='z', bevel=0.002)
    A.box(teak, PX1 - SK, PX1, OY0, OY0 + LIN, 0, OH, grain='z', bevel=0.002)
    out.append(A.build(PFX + f'{WIN} – O1 teak liners'))
    B = A2.Acc(12); aw, ap = 0.070, 0.020
    B.box(mt, PX1, PX1 + ap, OY1 - LIN, OY1 - LIN + aw, 0, OH + LIN + aw, grain='z', bevel=0.004)
    B.box(mt, PX1, PX1 + ap, OY0 + LIN - aw, OY0 + LIN, 0, OH + LIN + aw, grain='z', bevel=0.004)
    B.box(mt, PX1, PX1 + ap, OY0 + LIN - aw, OY1 - LIN + aw, OH + LIN, OH + LIN + aw, grain='y', bevel=0.004)
    out.append(B.build(PFX + f'{ROOM} – O1 teak architrave (bedroom face)'))
    LOG['moved'].append(f'partition P: x {PX0_A2B}..{PX1_A2B} -> {PX0}..{PX1} (230 W); niche opening y {sy}..{ny} x z 0..{NICHE_BOX[5]} framed in the solid zone')
    LOG['moved'].append(f'notch fill: x {BLKX}..{PX0_A2B} -> {BLKX}..{PX0} (370 long); O1 liners + bedroom architrave on the new P (O1 y unchanged)')
    return out

# ================================================================================================ 3. the dressing niche (bedroom side of P)
def niche(M):
    """teak box in P's framed opening: 18 linings (sides / head) from the bedroom face to the 18 box back, 30 teak top housed into the
    linings (flush with P's face), two 440 drawers on a 20 muntin, mirror 860 x 1100 bonded to the back in a 12 teak bead + 8 brass fillet,
    40 teak ledge at the back of the top; LN1 grooves in the side linings and LN2 in the head lining (opal diffusers); teak architrave 65 x 20
    with an 8 antique-brass fillet on the bedroom face; SWN dimmer + SON twin socket plates on the south lining (z 0.90, 150 behind the front)"""
    teak, brass, mt, sh = M['teak'], M['brass'], M['mteak'], M['shadow']; A = A2.Acc(301)
    bx0, bx1, by0, by1, bz0, bz1 = NICHE_BOX; cx0, cx1, cy0, cy1, cz0, cz1 = NICHE_CLR; f = PX1
    zs = 2.036                                                                                         # box sides / back stop under the 2.10 shelf lip
    A.box(teak, bx0, f, cy1, by1, 0.0, zs, grain='z', bevel=0.0015)                                    # north lining (outer side = P's N trimmer)
    A.box(teak, bx0, f, by0, cy0, 0.0, zs, grain='z', bevel=0.0015)                                    # south lining
    A.box(teak, XBACK[1], f, cy0, cy1, cz1, cz1 + 0.018, grain='x', bevel=0.0015)                      # head lining (soffit 2.000)
    A.box(M['liner'], XBACK[0] + 0.008, f - 0.001, cy0, cy1, cz1 + 0.018, zs, grain='x', bevel=0)      # box top (under the header)
    A.box(teak, XBACK[0] + 0.008, XBACK[1], cy0, cy1, 0.0, zs, grain='z', bevel=0.001)              # 18 box back (teak face to the bedroom)
    # top 30, 3 arris, flush with P's bedroom face; 4 mm brass inlay line 20 in from the front edge
    A.box(teak, TOP[0], TOP[1], TOP[2] + 0.0005, TOP[3] - 0.0005, TOP[4], TOP[5], grain='y', bevel=0.003)
    A.box(brass, f - 0.024, f - 0.020, cy0 + 0.020, cy1 - 0.020, TOP[5] - 0.0015, TOP[5] + 0.0003, grain='y', bevel=0)
    A.box(teak, XBACK[1], XBACK[1] + 0.020, cy0 + 0.0005, cy1 - 0.0005, TOP[5], MIRROR_N[3], grain='y', bevel=0.003)   # 40 ledge at the back
    # apron: drawer-box underside board 0.650 (thigh room to a 0.450 seat = 200), 20 centre muntin, two 440 drawer fronts with finger pulls
    A.box(teak, XBACK[1], f - 0.021, cy0 + 0.0005, cy1 - 0.0005, 0.650, 0.662, grain='y', bevel=0.002)
    A.box(teak, -3.379, f, DRAWERS_N[0][1], DRAWERS_N[1][0], 0.650, TOP[4], grain='z', bevel=0.002)
    for (ya, yb) in DRAWERS_N:
        A.box(teak, f - 0.020, f - 0.0005, ya + 0.0015, yb - 0.0015, 0.6515, 0.7285, grain='y', bevel=0.003)
        A.box(sh, f - 0.021, f - 0.020, ya + 0.001, yb - 0.001, 0.651, 0.729, grain='y', bevel=0)
        A2._flush_pull(A, M, f - 0.0005, (ya + yb) / 2, 0.704, s=1)
    # mirror: glass 860 x 1100 (face -3.423), 8 brass fillet + 12 teak bead round it (sides + head; the ledge is the bottom bead)
    gx0, gy0, gy1, gz0, gz1 = MIRROR_N[0] - 0.006, MIRROR_N[1], MIRROR_N[2], MIRROR_N[3], MIRROR_N[4]
    A.box(M['mirror'], gx0, MIRROR_N[0], gy0, gy1, gz0 + 0.0005, gz1, grain='z', bevel=0)
    for (ya, yb) in ((gy1, gy1 + 0.008), (gy0 - 0.008, gy0)):
        A.box(brass, XBACK[1], MIRROR_N[0] + 0.004, ya, yb, gz0, gz1 + 0.008, grain='z', bevel=0.0008)
    A.box(brass, XBACK[1], MIRROR_N[0] + 0.004, gy0 - 0.008, gy1 + 0.008, gz1, gz1 + 0.008, grain='y', bevel=0.0008)
    for (ya, yb) in ((gy1 + 0.008, cy1), (cy0, gy0 - 0.008)):
        A.box(teak, XBACK[1], MIRROR_N[0] + 0.007, ya, yb, gz0, gz1 + 0.020, grain='z', bevel=0.002)
    A.box(teak, XBACK[1], MIRROR_N[0] + 0.007, cy0, cy1, gz1 + 0.008, gz1 + 0.020, grain='y', bevel=0.002)
    # LN1 / LN2: 10 x 6 grooves routed into the linings 30 behind the front, opal diffusers (lit), dark anodised lips
    gx = f - 0.030
    for (yy, sy) in ((cy1, -1), (cy0, 1)):
        A.box(sh, gx - 0.007, gx + 0.007, yy + sy * 0.0003, yy + sy * 0.0010, MIRROR_N[3] - 0.004, MIRROR_N[4] + 0.004, grain='z', bevel=0)
        A.box(M['ln_opal'], gx - 0.005, gx + 0.005, yy + sy * 0.0008, yy + sy * 0.0016, MIRROR_N[3], MIRROR_N[4], grain='z', bevel=0)
    A.box(sh, gx - 0.007, gx + 0.007, gy0 - 0.004, gy1 + 0.004, cz1 - 0.0010, cz1 - 0.0003, grain='y', bevel=0)
    A.box(M['ln_opal'], gx - 0.005, gx + 0.005, gy0, gy1, cz1 - 0.0016, cz1 - 0.0008, grain='y', bevel=0)
    # SWN dimmer + SON twin 6/16 A + USB-C on one antique-brass plate on the south lining, z 0.90, centred 150 behind the front
    pc = f - 0.150; yp = cy0
    A.box(brass, pc - 0.073, pc + 0.073, yp, yp + 0.004, 0.857, 0.943, grain='x', bevel=0.0015)
    A.cyl(brass, 0.011, 0.0, 0.014, M=_T(pc + 0.045, yp + 0.004, 0.900) @ _Rx(-math.pi / 2), seg=24, bevel=0.002)     # dimmer knob
    for dx in (-0.045, 0.002):
        A.box(sh, pc + dx - 0.019, pc + dx + 0.019, yp + 0.0035, yp + 0.0045, 0.881, 0.919, grain='x', bevel=0.003)   # socket faces
    o = A.build(PFX + f'{ROOM} – dressing niche in P (teak box, top, drawers, mirror 860 x 1100)', 30)
    o['spec'] = 'clear y -7.6605..-8.5605 (900) x z 0..2.000, mirror face x -3.423 (424 top), 450 deep incl. P; top 0.73-0.76 flush with P (x -2.999)'
    # architrave 65 x 20 (old teak, as O1's) on the bedroom face, 8 antique-brass fillet on the inner edge (sides + head)
    B = A2.Acc(302); w, p, fl = ARCH_N['w'], ARCH_N['p'], ARCH_N['fil']; zh = cz1
    B.box(mt, f, f + p, cy1 + fl, cy1 + w, 0.0, zh + w, grain='z', bevel=0.004)
    B.box(mt, f, f + p, cy0 - w, cy0 - fl, 0.0, zh + w, grain='z', bevel=0.004)
    B.box(mt, f, f + p, cy0 - fl, cy1 + fl, zh + fl, zh + w, grain='y', bevel=0.004)
    for (ya, yb, za, zb, g) in ((cy1, cy1 + fl, 0.0, zh + fl, 'z'), (cy0 - fl, cy0, 0.0, zh + fl, 'z'), (cy0 - fl, cy1 + fl, zh, zh + fl, 'y')):
        B.box(brass, f, f + p - 0.004, ya, yb, za, zb, grain=g, bevel=0.001)
    # SO3: general socket on P's bedroom face at y -8.97, z 0.30 (solid zone, 87 S of the open S1 pack)
    B.box(brass, f, f + 0.006, SO3_Y - 0.043, SO3_Y + 0.043, 0.257, 0.343, grain='z', bevel=0.0015)
    B.box(sh, f + 0.0055, f + 0.0065, SO3_Y - 0.019, SO3_Y + 0.019, 0.281, 0.319, grain='z', bevel=0.003)
    a = B.build(PFX + f'{ROOM} – dressing niche architrave (teak 65 + brass fillet) + SO3', 30)
    return [o, a]

def _leaf(A, M, x0, ya, yb, z0, z1):
    """S1 bi-fold leaf 257 x 2000 x 22, old teak: 55 stiles, 70 top / 100 bottom / 80 lock rail at ~1.03, two fielded panels set back 8 (front
    face x0 + 0.022 faces +x, into the bedroom)"""
    teak = M['teak']; t = SHUT['t']; st = 0.055; xf = x0 + t; y0, y1 = sorted((ya, yb))
    A.box(teak, x0, xf, y0, y0 + st, z0, z1, grain='z', bevel=0.0025)
    A.box(teak, x0, xf, y1 - st, y1, z0, z1, grain='z', bevel=0.0025)
    for (za, zb) in ((z0, z0 + 0.100), (1.03 - 0.040, 1.03 + 0.040), (z1 - 0.070, z1)):
        A.box(teak, x0, xf, y0 + st - 0.001, y1 - st + 0.001, za, zb, grain='y', bevel=0.0025)
    for (za, zb) in ((z0 + 0.100, 1.03 - 0.040), (1.03 + 0.040, z1 - 0.070)):
        A.box(teak, x0 + 0.003, xf - 0.008, y0 + st, y1 - st, za, zb, grain='z', bevel=0.006, seg=3)

def shutters(M):
    """S1 (RANKING sec. d / DESIGN_A2D 5.4): two packs of 2 x 257 x 22 bi-fold old-teak leaves on 180-deg antique-brass friction hinges fixed
    to the architrave only; shown OPEN: each pack folded flat on P's face beside the architrave (N over y -7.5955..-7.3385, resting loose
    in front of the pocket-zone face, no fixing; S over -8.6255..-8.8825, 87 N of SO3); projection 65 from P"""
    A = A2.Acc(303); brass = M['brass']; t = SHUT['t']; z0, z1 = SHUT['z0'], SHUT['z1']
    xa = PX1 + ARCH_N['p'] + 0.001; xb = xa + t + 0.001                                    # leaf A in front of the architrave plane, leaf B folded on A
    for tag, (yh, yf) in (('N', SHUT['N']), ('S', SHUT['S'])):
        _leaf(A, M, xa, yh, yf, z0, z1); _leaf(A, M, xb, yh, yf, z0, z1)
        sg = 1 if yf > yh else -1
        for zc in (0.25, 1.03, 1.81):
            A.cyl(brass, 0.0055, zc - 0.040, zc + 0.040, M=_T(xa - 0.0005, yh, 0), seg=16, bevel=0.0015)           # architrave -> A knuckle
            A.cyl(brass, 0.0055, zc - 0.040, zc + 0.040, M=_T(xb - 0.0005, yf, 0), seg=16, bevel=0.0015)           # A -> B knuckle
        kx = xb + t; ky = yh + sg * 0.045                                                    # flat brass turn-pull on B's free edge (folded back)
        A.lathe(brass, [(0.0, 0.0), (0.016, 0.0), (0.016, 0.002), (0.012, 0.004), (0.0, 0.004)], M=_T(kx, ky, 1.03) @ _Ry(math.pi / 2), seg=24)   # low brass turn-pull, 4 proud (keeps open projection ~70)
    o = A.build(PFX + f'{ROOM} – S1 teak bi-fold shutters (open, folded back on P)', 30)
    o['spec'] = 'S1: 2 packs x 2 leaves 257 x 2000 x 22 (z 0.03-2.03), 180-deg brass friction hinges on the architrave; open'
    return [o]

def niche_stool(M):
    """the A2b dressing stool recipe (turned teak legs, brass sabots, H-stretcher, indigo block-print cushion, seat 0.450), turned 90 deg:
    440 along y x 320 along x, tucked under the top at x -3.339..-3.019, y -8.3305..-7.8905"""
    cx = (STOOL_TUCK[0] + STOOL_TUCK[1]) / 2; cy = (STOOL_TUCK[2] + STOOL_TUCK[3]) / 2
    w2c, syc = A2.W2C, A2.STOOL_YC
    A2.W2C, A2.STOOL_YC = 0.0, 0.0
    try: objs = A2.stool(M)
    finally: A2.W2C, A2.STOOL_YC = w2c, syc
    names = [f'{ROOM} – niche stool frame (teak, brass sabots, tucked)', f'{ROOM} – niche stool cushion (indigo block print)']
    for o, nm in zip(objs, names):
        old = o.name; o.name = PFX + nm; o.data.name = o.name
        if old in LOG['created']: LOG['created'][LOG['created'].index(old)] = o.name
        o.matrix_world = _T(cx, cy, 0) @ _Rz(math.pi / 2) @ o.matrix_world
    return objs

def niche_lights(M, lights):
    """LN1: two vertical 2700 K strips in the side linings (key light, facing diagonally out to the sitter); LN2: head strip aimed down-out
    (fill). Hidden area lights; the opal diffusers carry a low lit emission so the strips read on"""
    f = PX1; gx = f - 0.032; cy0, cy1 = NICHE_CLR[2], NICHE_CLR[3]; zc = (MIRROR_N[3] + MIRROR_N[4]) / 2; Lz = MIRROR_N[4] - MIRROR_N[3]
    sitter = Vector((-2.78, -8.11, 1.18))
    for tag, yy, sg in (('N', cy1 - 0.004, -1), ('S', cy0 + 0.004, 1)):
        d = (sitter - Vector((gx, yy, zc))); d.z = 0.0; d = d.normalized()
        lights.append(A2._light(PFX + f'{ROOM} – niche LN1 jamb strip {tag} (2700 K)', 'AREA', (gx, yy, zc), 2.2, sx=0.010, sy=Lz, rot=A2._rot_from(d, (0, 0, 1))))
    d2 = Vector((0.45, 0.0, -0.89)).normalized()
    lights.append(A2._light(PFX + f'{ROOM} – niche LN2 head strip (2700 K)', 'AREA', (gx, (cy0 + cy1) / 2, NICHE_CLR[5] - 0.004), 1.6, sx=0.010,
                            sy=MIRROR_N[2] - MIRROR_N[1], rot=A2._rot_from(d2, (0, 1, 0))))

# ================================================================================================ 4. walk-in joinery
def joinery_west(M):
    teak, brass, sh = M['teak'], M['brass'], M['shadow']; XW, H = A2.XW, A2.H
    A = A2.Acc(31); xb, xf = JB, JF; bt = 0.012
    A.box(M['liner'], xb, xb + bt, YEND + 0.001, JY0 - 0.001, 0.10, ZB, grain='z', bevel=0)
    for i, (ya, yb) in enumerate(W_PANELS):
        z0 = 0.0 if i in (0, len(W_PANELS) - 1) else 0.10
        A2._panel(A, M, xb, xf, yb, ya, z0, ZB, 1, outer=(1 if i == 0 else (-1 if i == len(W_PANELS) - 1 else 0)))
    for (ya, yb) in (W_PANELS[0], W_PANELS[-1]):
        A.box(teak, XW + 0.001, xb + 0.001, yb, ya, 0.0, ZB, grain='z', bevel=0.0015)
    A.box(teak, xf - 0.022, xf, YS + 0.0005, YEND - 0.0005, 0.0, ZB, grain='z', bevel=0.002)          # 20 scribe filler to the S wall
    yi0, yi1 = W_PANELS[0][1], W_PANELS[-1][0]
    A.box(teak, xb + bt, xf - 0.050, yi1, yi0, 0.0, 0.10, grain='y', bevel=0.002)
    A.box(sh, xf - 0.051, xf - 0.049, yi1, yi0, 0.0, 0.004, grain='y', bevel=0)
    for i, (ya, yb) in enumerate(W_BAYS):
        A.box(M['liner'], xb + bt, xf - 0.022, yb, ya, 0.10, 0.122, grain='y', bevel=0.002)
        A.box(teak, xf - 0.022, xf, yb + 0.0005, ya - 0.0005, 0.10, 0.122, grain='y', bevel=0.002)
        A2._shelf(A, M, xb + bt, xf, yb, ya, SH, 1, strip=f'west {"ABC"[i]} z2.10')
        A2._stile_strips(A, M, xf, ya, yb, 0.15, 1.95, 1, f'west {"ABC"[i]} stile')
    xr = (xb + xf) / 2 + 0.01
    A2._rail(A, brass, xr, W_BAYS[0][0], W_BAYS[0][1], 1.98)                                          # WA long hang
    A2._rail(A, brass, xr, W_BAYS[1][0], W_BAYS[1][1], 1.98); A2._rail(A, brass, xr, W_BAYS[1][0], W_BAYS[1][1], 1.03)   # WB double hang
    A2._rail(A, brass, xr, W_BAYS[2][0], W_BAYS[2][1], 1.98)                                          # WC long hang (958 span)
    ym = (W_BAYS[2][0] + W_BAYS[2][1]) / 2                                                            # centre drop bracket from the 2.10 shelf
    A.box(brass, xr - 0.006, xr + 0.006, ym - 0.006, ym + 0.006, 1.985, SH - 0.022, grain='z', bevel=0.002)
    A.cyl(brass, 0.016, SH - 0.026, SH - 0.022, M=_T(xr, ym, 0), seg=20, bevel=0.001)
    mids = [(a + b) / 2 for a, b in W_PANELS]
    secs = A2._top_band(A, M, xb, xf, BLKY - SKIM, YS, mids[:-1], 1, JY0, fill=FILL, side='W', land=mids[0])
    for yv in (-6.95, -7.70, -8.60):
        A.box(brass, xf - 0.052, xf - 0.049, yv - 0.15, yv + 0.15, 0.03, 0.07, grain='y', bevel=0.001)
    o = A.build(PFX + f'{WIN} – teak storage run (west wall, WA / WB / WC, 550)'); o['band_sections'] = [round(v, 4) for v in secs]
    return [o]

def _drawers(A, M, xf, ya, yb, zs, s=-1):
    teak, sh = M['teak'], M['shadow']
    for (za, zb) in zs:
        A.box(teak, xf, xf - s * 0.020, yb + 0.003, ya - 0.003, za + 0.0015, zb - 0.0015, grain='y', bevel=0.003)
        A.box(sh, xf - s * 0.020, xf - s * 0.021, yb + 0.003, ya - 0.003, za, zb, grain='y', bevel=0)
        A2._flush_pull(A, M, xf, (ya + yb) / 2, za + (zb - za) * 0.62, s)

def joinery_east(M):
    """350 run on P (344 carcass incl. a 12 screw-removable back + 6 off P): EA | EB | EN (niche box back, fielded teak panel to the floor,
    flush kick, 2.10 shelf over) | EC; fixed to the floor, the band, the niche box and P's solid zone only (nothing into the pocket zone)"""
    teak, brass, sh = M['teak'], M['brass'], M['shadow']; H = A2.H
    A = A2.Acc(32); xb, xf = EBK, EF; bt = 0.012; s = -1; xi = xb - bt
    nN, nS = NICHE_BOX[3], NICHE_BOX[2]
    A.box(M['liner'], xi, xb, nN + 0.0005, EY0 - 0.001, 0.0, ZB, grain='z', bevel=0)                      # own back, N of the niche box
    A.box(M['liner'], xi, xb, YEND + 0.001, nS - 0.0005, 0.0, ZB, grain='z', bevel=0)                      # S of the niche box
    A.box(M['liner'], xi, xb, nS - 0.0005, nN + 0.0005, NICHE_BOX[5], ZB, grain='z', bevel=0)              # over the box
    for i, (ya, yb) in enumerate(E_PANELS):
        z0 = 0.0 if i in (0, 2, 3, len(E_PANELS) - 1) else 0.10                                          # the panels beside EN run to the floor
        A2._panel(A, M, xi, xf, yb, ya, z0, ZB, s, outer=(1 if i == 0 else (-1 if i == len(E_PANELS) - 1 else 0)))
    A.box(teak, xf, xf + 0.022, YS + 0.0005, YEND - 0.0005, 0.0, ZB, grain='z', bevel=0.002)               # 20 scribe filler to the S wall
    for (y0, y1) in ((E_PANELS[2][0], E_PANELS[0][1]), (E_PANELS[4][0], E_PANELS[3][1])):                 # recessed plinth (not under EN)
        A.box(teak, xf + 0.050, xi, y0, y1, 0.0, 0.10, grain='y', bevel=0.002)
        A.box(sh, xf + 0.049, xf + 0.051, y0, y1, 0.0, 0.004, grain='y', bevel=0)
    # ---- EA: 4 flush drawers 4 x 200 (z 0.10-0.90), rail, teak worktop 0.93-0.96, open shelves 1.32 / 1.71 / 2.10
    (ya, yb) = E_BAYS[0]
    A.box(M['liner'], xf + 0.022, xi, yb, ya, 0.10, 0.112, grain='y', bevel=0.002)
    _drawers(A, M, xf, ya, yb, ((0.10, 0.30), (0.30, 0.50), (0.50, 0.70), (0.70, 0.90)))
    A.box(teak, xf + 0.020, xi, yb + 0.0005, ya - 0.0005, 0.900, 0.930, grain='y', bevel=0.002)
    A.box(teak, xf, xi, yb + 0.0005, ya - 0.0005, 0.930, 0.960, grain='y', bevel=0.006, seg=3)
    for zt in (1.32, 1.71, SH): A2._shelf(A, M, xi, xf, yb, ya, zt, s, strip=f'east A z{zt:.2f}')
    A2._stile_strips(A, M, xf, ya, yb, 0.97, 1.95, s, 'east A stile')
    # ---- EB: 5 shoe levels 0.122 / 0.29 / 0.46 / 0.63 / 0.80 on brass heel rods (2 pairs per level), shelf 1.00, end-on rail 1.98, shelf 2.10
    (ya, yb) = E_BAYS[1]
    A.box(M['liner'], xf + 0.022, xi, yb, ya, 0.10, 0.122, grain='y', bevel=0.002)
    A.box(teak, xf, xf + 0.022, yb + 0.0005, ya - 0.0005, 0.10, 0.122, grain='y', bevel=0.002)
    for zt in (0.29, 0.46, 0.63, 0.80):
        A.box(M['liner'], xf + 0.003, xi, yb + 0.0005, ya - 0.0005, zt - 0.018, zt, grain='y', bevel=0.002)
    for zt in (0.122, 0.29, 0.46, 0.63, 0.80):
        A.cyl(brass, 0.005, -(ya - yb) / 2 + 0.0005, (ya - yb) / 2 - 0.0005, M=_T(xf + 0.016, (ya + yb) / 2, zt + 0.030) @ _Rx(math.pi / 2), seg=12)
    A2._shelf(A, M, xi, xf, yb, ya, 1.00, s, strip='east B z1.00')
    A2._shelf(A, M, xi, xf, yb, ya, SH, s, strip='east B z2.10')
    A2._stile_strips(A, M, xf, ya, yb, 0.15, 1.95, s, 'east B stile')
    yc = (ya + yb) / 2
    for xd in (xf + 0.058, xi - 0.025):
        A.box(brass, xd - 0.006, xd + 0.006, yc - 0.006, yc + 0.006, 1.975, SH - 0.022, grain='z', bevel=0.002)
    A.cyl(brass, 0.0095, 0, (xi - 0.025) - (xf + 0.050), M=_T(xf + 0.050, yc, 1.98) @ _Ry(math.pi / 2), seg=16, bevel=0.002)
    # ---- EN: the niche box back seen from the walk-in: closed old-teak fielded panel on the run line, flush kick 0-0.10, 2.10 shelf over
    (ya, yb) = E_BAYS[2]; cy0, cy1 = NICHE_CLR[2], NICHE_CLR[3]; xe0, xe1 = XBACK[0], XBACK[0] + 0.008; zt = 2.036; st, rl = 0.070, 0.090
    A.box(teak, xe0, xe1, cy0, cy1, 0.0, 0.100, grain='y', bevel=0.002)                                    # flush kick strip
    A.box(sh, xe0 - 0.0002, xe1 - 0.006, cy0 + 0.002, cy1 - 0.002, 0.099, 0.101, grain='y', bevel=0)
    A.box(teak, xe0, xe1, cy1 - st, cy1, 0.100, zt, grain='z', bevel=0.0025)
    A.box(teak, xe0, xe1, cy0, cy0 + st, 0.100, zt, grain='z', bevel=0.0025)
    zl = 1.03
    for (za, zb) in ((0.100, 0.100 + rl), (zl - 0.045, zl + 0.045), (zt - rl, zt)):
        A.box(teak, xe0, xe1, cy0 + st - 0.001, cy1 - st + 0.001, za, zb, grain='y', bevel=0.0025)
    for (za, zb) in ((0.100 + rl, zl - 0.045), (zl + 0.045, zt - rl)):
        A.box(teak, xe0 + 0.002, xe1, cy0 + st, cy1 - st, za, zb, grain='z', bevel=0.006, seg=3)
    A2._shelf(A, M, xi, xf, yb, ya, SH, s, strip='east N z2.10')
    # ---- EC: 3 drawers 0.10-0.30 / 0.30-0.50 / 0.50-0.70, top board 0.70, open shelves 1.00 / 1.40 / 1.75 / 2.10
    (ya, yb) = E_BAYS[3]
    A.box(M['liner'], xf + 0.022, xi, yb, ya, 0.10, 0.112, grain='y', bevel=0.002)
    _drawers(A, M, xf, ya, yb, ((0.10, 0.30), (0.30, 0.50), (0.50, 0.70)))
    A.box(M['liner'], xf + 0.020, xi, yb, ya, 0.700, 0.722, grain='y', bevel=0.002)
    A.box(teak, xf, xf + 0.022, yb + 0.0005, ya - 0.0005, 0.703, 0.722, grain='y', bevel=0.002)
    for zt in (1.00, 1.40, 1.75, SH): A2._shelf(A, M, xi, xf, yb, ya, zt, s, strip=f'east C z{zt:.2f}')
    A2._stile_strips(A, M, xf, ya, yb, 0.75, 1.95, s, 'east C stile')
    mids = [(a + b) / 2 for a, b in E_PANELS]
    secs = A2._top_band(A, M, xb, xf, BLKY - SKIM, YS, mids[:-1], s, BLKY - SKIM, fill=FILL, side='E')
    o = A.build(PFX + f'{WIN} – teak storage run (east on P, EA / EB / EN / EC, 350)'); o['band_sections'] = [round(v, 4) for v in secs]
    return [o]

# ================================================================================================ 5. garments (WA / WB / EB from the A2b recipe + WC), shoes, styling
def garments(M, rs):
    out = A2.garments(M, rs)                                                     # WA, WB, EB on the A2d bays (A2b recipe, same palette)
    o = out[0]; xr = (JB + JF) / 2 + 0.01; n = 0
    for v in o.data.vertices:                                                    # the hanging run is 550 (A2b 580): west pieces 5 % slimmer
        if v.co.x < -3.95: v.co.x = xr + (v.co.x - xr) * 0.95; n += 1
    o.data.update(); o.name = PFX + f'{WIN} – garments (WA, WB, EB)'
    import v5_master as VM
    mats = [M['teak'], M['brass'], M['zari'], M['muslin'], A2.mat_fabric('#e9e1cf', 'button')]; idx = {}
    def mi(hexc, kind='cotton'):
        k = (hexc, kind)
        if k not in idx: idx[k] = len(mats); mats.append(A2.mat_fabric(hexc, kind))
        return idx[k]
    mb = VM.MB()
    def put(parts, Mx):
        for bm_, role in parts: mb.add_bm(bm_, {'teak': 0, 'brass': 1}[role], Mx)
    def garment(kind, hexc, fab, y, zr, W, L, Tk):
        Mx = _T(xr, y, zr - 0.045) @ _Rz(rs.normal(0, 0.035))
        cb, bb = A2._shirt_bm(kind, W, L, Tk, rs); mb.add_bm(cb, mi(hexc, fab), Mx); mb.add_bm(bb, 4, Mx)
        put(A2._hanger_parts(W), Mx)
    def saree(hx, y, zr, W, L):
        bm, border = A2._saree_bm(W, L, rs); bmb = bm.copy()
        bmesh.ops.delete(bm, geom=[f for f, b in zip(bm.faces, border) if b], context='FACES')
        bmesh.ops.delete(bmb, geom=[f for f, b in zip(bmb.faces, border) if not b], context='FACES')
        Mx = _T(xr, y, zr - 0.045) @ _Rz(rs.normal(0, 0.03))
        mb.add_bm(bm, mi(hx, 'silk'), Mx @ _T(0, 0, -0.005)); mb.add_bm(bmb, 2, Mx @ _T(0, 0, -0.005))
        put(A2._hanger_parts(W, arms=False, bar=True), Mx)
    # WC (958, long hang, centre drop bracket at mid): 2 lehenga covers, 2 long kurtas | bracket | 1 anarkali, 3 sarees
    (ya, yb) = W_BAYS[2]; ym = (ya + yb) / 2; y = ya - 0.075
    for k in range(2):
        W = rs.uniform(0.46, 0.49); Mx = _T(xr, y, 1.98 - 0.045) @ _Rz(rs.normal(0, 0.03))
        mb.add_bm(VM._garment_bm('kurta', W, rs.uniform(1.20, 1.30), rs.uniform(0.07, 0.085), rs.randint(1 << 20)), 3, Mx)
        put(A2._hanger_parts(0.42), Mx); y -= 0.125
    for hx, fab in ((A2.OLIVE, 'silk'), (A2.IVORY, 'cotton')):
        garment('kurta', hx, fab, y, 1.98, rs.uniform(0.42, 0.45), rs.uniform(1.02, 1.12), rs.uniform(0.030, 0.036)); y -= 0.115
    y = ym - 0.060
    garment('kurta', A2.MADDER, 'silk', y, 1.98, 0.44, rs.uniform(1.10, 1.18), 0.034); y -= 0.125
    for hx in (A2.INDIGO, A2.ECRU, A2.OLIVE2):
        saree(hx, y, 1.98, 0.40, rs.uniform(0.55, 0.65)); y -= rs.uniform(0.085, 0.095)
        if y < yb + 0.06: break
    wc = mb.build(PFX + f'{WIN} – garments (WC long hang)', mats, angle=50); _own(wc)
    sm = wc.modifiers.new('soften', 'SUBSURF'); sm.levels = 1; sm.render_levels = 1
    LOG['notes'].append(f'garments: A2b recipe on WA / WB / EB ({n} west verts 5 % slimmer for the 550 run) + WC long hang')
    return [o, wc]

SHOE_SETS = None
def shoes(M, rs):
    A = A2.Acc(71); tan, ox, ind, dk, ins = M['leather'], M['oxblood'], M['indigo_leather'], M['leather_dark'], M['insole']
    sets = {'mojari_ox': ('jutti', 0.260, 0.086, {'sole': dk, 'upper': ox, 'insole': ins, 'trim': M['zari']}),
            'mojari_tan': ('jutti', 0.255, 0.084, {'sole': dk, 'upper': tan, 'insole': ins, 'trim': M['zari']}),
            'mojari_ind': ('jutti', 0.255, 0.084, {'sole': dk, 'upper': ind, 'insole': ins, 'trim': M['zari']}),
            'loafer_tan': ('loafer', 0.265, 0.094, {'sole': dk, 'upper': tan, 'insole': ins, 'trim': M['brass']}),
            'loafer_ox': ('loafer', 0.260, 0.092, {'sole': dk, 'upper': ox, 'insole': ins, 'trim': M['brass']}),
            'kolhapuri': ('kolhapuri', 0.255, 0.092, {'sole': tan, 'upper': tan, 'insole': dk, 'trim': M['brass']}),
            'heel_ox': ('heel', 0.240, 0.080, {'sole': dk, 'upper': ox, 'insole': ins, 'trim': M['brass']}),
            'heel_tan': ('heel', 0.240, 0.080, {'sole': dk, 'upper': tan, 'insole': ins, 'trim': M['brass']})}
    def pair(key, x_toe, y, z, toe_dir):
        k, L, Wd, mm = sets[key]
        for s_ in (-1, 1):
            Mx = _T(x_toe - toe_dir * (L / 2 + 0.01) + rs.normal(0, 0.003), y + s_ * (Wd / 2 + 0.006), z) @ _Rz((0 if toe_dir > 0 else math.pi) + rs.normal(0, 0.03))
            for bm, role in A2._shoe_bm(k, L, Wd, s_, rs): A.add_bm(bm, mm[role], 'x', Mx)
    for (ya, yb), keys, y0, dy in ((W_BAYS[0], ('mojari_ox', 'kolhapuri', 'mojari_tan'), 0.14, 0.24), (W_BAYS[2], ('mojari_ind', 'loafer_tan', 'mojari_ox', 'kolhapuri'), 0.12, 0.225)):
        y = ya - y0
        for key in keys: pair(key, JF - 0.04, y, 0.122, +1); y -= dy
    (ya, yb) = E_BAYS[1]; xt = EF + 0.035
    layout = {0.122: ['loafer_tan', 'loafer_ox'], 0.29: ['mojari_ox', 'mojari_ind'], 0.46: ['heel_ox', 'heel_tan'], 0.63: ['kolhapuri', 'mojari_tan'],
              0.80: ['mojari_ind', 'mojari_ox']}
    for z, keys in layout.items():
        n = len(keys); pw = 0.205; gap = ((ya - yb) - n * pw) / (n + 1)
        for i, key in enumerate(keys): pair(key, xt, ya - gap - pw / 2 - i * (pw + gap), z, -1)
    return [A.build(PFX + f'{WIN} – shoes (WA + WC mojari rows, EB 10 pairs)', 40)]

def shelf_styling(M, rs):
    import v5_master as VM
    A = A2.Acc(81); xc = (EF + EBK) / 2 - 0.01
    def stack(x, yc, z0, cols, w=0.30, d=0.28):
        zz = z0
        for (hx, fb) in cols:
            th = rs.uniform(0.025, 0.040)
            bm = A2._folded_piece_bm(w + rs.uniform(-0.012, 0.008), d + rs.uniform(-0.015, 0.01), th, rs)
            A.add_bm(bm, A2.mat_fabric(hx, fb), 'x', _T(x + rs.normal(0, 0.006), yc + rs.normal(0, 0.007), zz + th / 2) @ _Rz(rs.normal(0, 0.025)))
            zz += th
    IV, OA, OL, EC_, IN, IN2, OL2, MD = A2.IVORY, A2.OAT, A2.OLIVE, A2.ECRU, A2.INDIGO, A2.INDIGO2, A2.OLIVE2, A2.MADDER
    ea = E_BAYS[0]; eam = (ea[0] + ea[1]) / 2
    stack(xc, eam, 1.32, [(IV, 'cotton'), (OA, 'cotton'), (OL, 'cotton'), (EC_, 'cotton')])
    cx, cy, z = xc, eam, 1.71                                                       # lidded antique teak box with brass straps
    A.box(M['teak'], cx - 0.12, cx + 0.12, cy - 0.14, cy + 0.14, z, z + 0.11, grain='y', bevel=0.004)
    A.box(M['teak'], cx - 0.125, cx + 0.125, cy - 0.145, cy + 0.145, z + 0.11, z + 0.135, grain='y', bevel=0.006)
    for dy in (-0.10, 0.10):
        A.box(M['brass'], cx - 0.127, cx + 0.127, cy + dy - 0.009, cy + dy + 0.009, z + 0.002, z + 0.137, grain='z', bevel=0.002)
    cx, cy, z = EF + 0.17, eam, 0.960                                               # worktop: leather valet tray, silk scarf, brass bowl
    A.box(M['leather_dark'], cx - 0.12, cx + 0.12, cy - 0.17, cy + 0.17, z, z + 0.006, grain='y', bevel=0.003)
    for (x0, x1, y0, y1) in ((cx - 0.12, cx + 0.12, cy - 0.17, cy - 0.158), (cx - 0.12, cx + 0.12, cy + 0.158, cy + 0.17), (cx - 0.12, cx - 0.108, cy - 0.17, cy + 0.17), (cx + 0.108, cx + 0.12, cy - 0.17, cy + 0.17)):
        A.box(M['leather_dark'], x0, x1, y0, y1, z, z + 0.035, grain='y', bevel=0.003)
    A.add_bm(VM._folded_bm(0.16, 0.20, 0.012, 77), A2.mat_fabric(IN, 'silk'), 'x', _T(cx + 0.0, cy - 0.07, z + 0.012) @ _Rz(math.pi / 2))
    A.lathe(M['brass'], [(0.0, 0.0), (0.045, 0.0), (0.058, 0.012), (0.062, 0.028), (0.056, 0.029), (0.052, 0.014), (0.0, 0.006)], M=_T(cx, cy + 0.085, z + 0.006), seg=28)
    eb = E_BAYS[1]
    stack((EF + EBK) / 2 - 0.02, (eb[0] + eb[1]) / 2, 1.00, [(MD, 'cotton'), (IN, 'cotton'), (IV, 'silk'), (OL, 'cotton')])
    ec = E_BAYS[3]; ecm = (ec[0] + ec[1]) / 2
    stack(xc, ecm, 1.00, [(MD, 'silk'), (IV, 'silk'), (IN2, 'silk'), (OL2, 'silk')])            # folded sarees
    stack(xc, ecm, 1.40, [(OA, 'cotton'), (IN, 'cotton'), (EC_, 'cotton'), (OL, 'cotton')])      # knits
    stack(xc, ecm, 1.75, [(IV, 'cotton'), (MD, 'cotton'), (IN2, 'cotton')])
    xw = (JB + JF) / 2 + 0.03
    def canvas_box(cx, cy, z, w=0.34, d=0.30):
        A.box(M['canvas'], cx - w / 2, cx + w / 2, cy - d / 2, cy + d / 2, z, z + 0.20, grain='y', bevel=0.012, seg=3)
        A.box(M['canvas'], cx - w / 2 - 0.005, cx + w / 2 + 0.005, cy - d / 2 - 0.005, cy + d / 2 + 0.005, z + 0.18, z + 0.215, grain='y', bevel=0.010, seg=3)
        sx = 1 if cx < -3.8 else -1
        A.box(M['leather_dark'], cx + sx * (w / 2 + 0.005), cx + sx * (w / 2 + 0.011), cy - 0.04, cy + 0.04, z + 0.17, z + 0.19, grain='y', bevel=0.002)
    (ya, yb) = W_BAYS[0]; cx, cy, z = xw - 0.03, ya - 0.30, SH                       # WA: structured tan bag
    A.box(M['leather'], cx - 0.08, cx + 0.08, cy - 0.17, cy + 0.17, z, z + 0.21, grain='y', bevel=0.025, seg=3)
    A.torus(M['leather'], 0.06, 0.007, M=_T(cx, cy, z + 0.205) @ _Rz(math.pi / 2) @ _Rx(math.pi / 2), seg=20, seg2=8, arc=math.pi)
    canvas_box(xw - 0.04, W_BAYS[1][1] + 0.24, SH)
    canvas_box(xw - 0.04, W_BAYS[2][0] - 0.26, SH); canvas_box(xw - 0.04, W_BAYS[2][1] + 0.24, SH, w=0.30, d=0.26)
    en = E_BAYS[2]
    canvas_box((EF + EBK) / 2 - 0.01, en[0] - 0.24, SH, w=0.28, d=0.30); canvas_box((EF + EBK) / 2 - 0.01, en[1] + 0.24, SH, w=0.28, d=0.30)
    return [A.build(PFX + f'{WIN} – shelf styling (sparse)', 45)]

# ================================================================================================ 6. lights on top, skins, skirting, runner
def ceiling_lights(M, lights):
    """the A2b 90 x 40 teak batten (bedroom-beam timber, C1 rebates) on the new axis x -3.849, block skim -> S wall; S1 straight down on the
    landing, S2-S7 aimed 27 deg across the 800 passage (W / E / E / W / W / E: WA, EA-EB, EB shoes, WB, WC, EC); C1 glow both sides"""
    H = A2.H; A = A2.Acc(131); w, d = A2.BATTEN; mat = M['brass']
    y0, y1 = YS + 0.050, BLKY - SKIM - 0.050; zb = H - d; rb = 0.020
    def _bat(xa, xb_, ztop):
        ch = min(d, ztop - zb)
        A2._prism_profile(A, M['beam'], [(y0, ztop), (y1, ztop), (y1 - ch, zb), (y0 + ch, zb)], xa, xb_, axis='x', grain='y', bevel=0.003)
    _bat(XAX - w / 2 + rb, XAX + w / 2 - rb, H)
    for sx in (-1, 1):
        xa, xb_ = sorted((XAX + sx * (w / 2 - rb), XAX + sx * w / 2)); _bat(xa, xb_, H - rb)
        xa, xb_ = sorted((XAX + sx * (w / 2 - rb + 0.001), XAX + sx * (w / 2 - 0.002)))
        A.box(M['opal_plain'], xa, xb_, y0 + rb + 0.01, y1 - rb - 0.01, H - 0.015 - 0.003, H - 0.015, grain='y', bevel=0)
        A.box(M['shadow'], xa, xb_, y0 + rb + 0.01, y1 - rb - 0.01, H - rb, H - rb + 0.001, grain='y', bevel=0)
    for k, (ys, side) in enumerate(SPOTS):
        ty = 0.0 if side == '0' else math.radians(SPOT_AIM) * (1 if side == 'W' else -1)
        p = A2._spot(A, M, XAX, ys, zb, ty, mat)
        lights.append(A2._light(PFX + f'{WIN} – ceiling spot S{k + 1} light', 'SPOT', tuple(p), 10.0 if side == '0' else 14.0, size=0.015,
                                rot=(0, ty, 0), spot=(SPOT_BEAM, 0.35)))
    for sx in (-1, 1):
        dv = (sx * math.sin(math.radians(55)), 0.0, math.cos(math.radians(55)))
        lights.append(A2._light(PFX + f'{WIN} – batten ceiling glow C1 {"WE"[sx > 0]}', 'AREA', (XAX + sx * (w / 2 + 0.060), (y0 + y1) / 2, H - 0.060), 0.15,
                                sx=0.100, sy=(y1 - y0) - 0.10, rot=A2._rot_from(dv, (0, 1, 0))))
    LOG['moved'].append(f'ceiling batten: axis x {A2_XAX_OLD:.3f} -> {XAX:.3f}; spots S1-S7 at y {[s[0] for s in SPOTS]} (A2b S6 spur / S7 / S8 face lights removed)')
    return [A.build(PFX + f'{WIN} – ceiling batten + brass cylinder spots S1-S7', 40)]
A2_XAX_OLD = A2.XAX

def limewash_skins(M):
    """2 mm ivory lime-wash on the S wall round W2 at the passage end (the runs now cover the rest of the walk-in walls)"""
    H = A2.H; XW = A2.XW; A = A2.Acc(181); lw = M['limewash']; t = 0.002
    for (x0, x1, z0, z1) in ((XW, W2X[0], 0.0, H), (W2X[1], PX0, 0.0, H), (W2X[0], W2X[1], 0.0, W2Z[0]), (W2X[0], W2X[1], W2Z[1], H)):
        A.box(lw, x0, x1, YS, YS + t, z0, z1, grain='z', bevel=0)
    return [A.build(PFX + f'{WIN} – ivory lime-wash skin (S wall round W2)', 0)]

def runner(M):
    try:
        import soft
        rn = soft.make_rug(PFX + f'{WIN} – dhurrie runner', 0.60, 1.80, pattern='dhurrie', colors=['#e6d8bf', '#9a4a32', '#6b7a4a', '#c9a46a'], thickness=0.008, fringe=0.035, seed=17)
        rn.location = (XAX, -7.75, 0.0); return [_own(rn)]
    except Exception as e:
        LOG['notes'].append('runner ' + repr(e)[:150]); return []

def skirting(M):
    """walk-in: old teak 90 x 12 on the landing N wall (D1's parked leaf -> P), the landing W wall (D1 jamb -> west run) and the S wall between
    the run fronts; bedroom: the wall-fix profile (Master teak) regenerated for the new P, broken at the O1 and niche architraves"""
    XW = A2.XW; A = A2.Acc(121); teak = M['teak']; Hs, Ts = 0.090, 0.012
    d1 = next((o for o in bpy.data.objects if A2._is_d1(o)), None); xleaf = -4.0
    if d1:
        for q in _family(d1):
            if q.name.endswith(' leaf'): xleaf = _wbox(q)[1].x
    yN = BLKY - SKIM
    runs = [('x', yN, -1, max(xleaf, -4.10) + 0.012, PX0), ('y', XW, 1, D1Y[0] - 0.002, JY0), ('x', YS + 0.0005, 1, JF, EF)]
    for ax, c, s, u0, u1 in runs:
        u0, u1 = sorted((u0, u1))
        if u1 - u0 < 0.03: continue
        if ax == 'x': A.box(teak, u0, u1, c + s * Ts if s < 0 else c, c if s < 0 else c + Ts, 0, Hs, grain='x', bevel=0.003)
        else: A.box(teak, c + s * Ts if s < 0 else c, c if s < 0 else c + Ts, u0, u1, 0, Hs, grain='y', bevel=0.003)
    out = [A.build(PFX + f'{WIN} – teak skirting')]
    import v8_wallfix as WF
    xp0, xp1 = BX - 1.435, BX + 1.435; ao0, ao1 = OY0 + LIN - 0.070, OY1 - LIN + 0.070
    ns0, ns1 = NICHE_CLR[2] - ARCH_N['w'], NICHE_CLR[3] + ARCH_N['w']                       # niche architrave outer edges -8.6255 / -7.5955
    runs_b = [('x', YN, -1, PX1, DOORD[0]), ('y', XC, -1, YN, -6.95), ('x', -6.95, -1, XC, XE), ('y', XE, -1, -8.9625, NIB[1]), ('x', NIB[1], 1, NIB[0], XE),
              ('y', NIB[0], -1, NIB[1], YS), ('x', YS, 1, xp1 + 0.016, NIB[0]), ('x', YS, 1, PX1, xp0 - 0.016),
              ('y', PX1, 1, YS, ns0), ('y', PX1, 1, ns1, ao0), ('y', PX1, 1, ao1, YN)]
    o = WF._skirting({'teak': M['mteak']}, A2._coll(), runs_b, PFX + f'{ROOM} – teak skirting'); out.append(_own(o))
    LOG['moved'].append(f'skirting: bedroom P run x {PX1_A2B} -> {PX1}, broken at the niche architrave y {ns0:.4f}..{ns1:.4f}; walk-in S wall between the run fronts')
    return out

def bedroom_mirror_flat(M):
    """the MZ-12 column mirror stays as built if it hangs flat (normal -x); otherwise it is rebuilt flat with the A2b recipe"""
    o = bpy.data.objects.get(A2_PFX + f'{ROOM} – full-length mirror (old teak, brass fillet)')
    nrm = Vector(o['normal']) if (o is not None and 'normal' in o.keys()) else None
    if o is not None and nrm is not None and abs(nrm.y) < 1e-3 and nrm.x < -0.999:
        LOG['notes'].append(f'bedroom mirror on MZ-12 already hung flat (normal {tuple(round(v, 4) for v in nrm)}): kept'); return o
    if o is not None: _remove_family(o, 'column mirror re-hung FLAT (0 deg)')
    A2.MIRB['turn'] = 0.0; r = A2.bedroom_mirror(M)[0]; LOG['moved'].append(f'{r.name}: rebuilt hung flat'); return r

# ================================================================================================ checks
def _hits(o, d, dist=6.0, skip=('rug', 'runner')):
    dg = bpy.context.evaluated_depsgraph_get(); o = Vector(o); o0 = o.copy(); d = Vector(d).normalized(); out = []
    for _ in range(30):
        h, l, n, i, ob, mw = bpy.context.scene.ray_cast(dg, o, d, distance=dist)
        if not h: break
        if not any(k in ob.name.lower() for k in skip): out.append((round((l - o0).length, 4), ob.name, tuple(round(v, 4) for v in l)))
        o = l + d * 1e-4
    return out

def checks():
    bpy.context.view_layer.update(); H, XW = A2.H, A2.XW; cl = {}; issues = []; asserts = {}
    def A_(name, val, ok, want):
        asserts[name] = dict(value=val, want=want, ok=bool(ok))
        if not ok: issues.append(('ASSERT', name, val, want))
    get = lambda n: _fam_box(bpy.data.objects[n]) if n in bpy.data.objects else None
    ray = A2._ray_d
    # ---------------- P and walk-in width (measured on the built partition)
    pb = get(PFX + f'{WIN} – partition P (solid south, niche S trimmer)')
    A_('P x walk-in / bedroom face', [round(pb[0].x, 4), round(pb[1].x, 4)], abs(pb[0].x - PX0) < 1e-3 and abs(pb[1].x - PX1) < 1e-3, [PX0, PX1])
    a, na = ray((-4.0, -7.0, 1.20), (-1, 0, 0), skip=('rug', 'runner', 'v8_walkin_a2d')); b, nb = ray((-4.0, -7.0, 1.20), (1, 0, 0), skip=('rug', 'runner', 'storage run', 'garments', 'shoes', 'styling'))
    wi = round(a + b, 4) if a and b else None
    A_('walk-in width bath-wall face -> P walk-in face (rays at y -7.0, z 1.2)', [wi, na, nb], wi is not None and abs(wi - 1.720) < 0.004, 1.720)
    cl['bedroom width P bedroom face -> E wall'] = round(XE - PX1, 3); cl['bedroom area (4.030 x 3.650)'] = round((XE - PX1) * (YN - YS), 3)
    # ---------------- passage 800 at z 0.11 / 1.00 / 1.80 along the whole run (incl. behind the niche box)
    ys_ = (-6.62, -6.95, -7.31, -7.50, -7.70, -8.00, -8.30, -8.60, -8.90, -9.05)
    for z in (0.11, 1.00, 1.80):
        vals = []
        for y in ys_:
            a, _ = ray((XAX, y, z), (-1, 0, 0)); b, _ = ray((XAX, y, z), (1, 0, 0))
            if a is not None and b is not None: vals.append(round(a + b, 4))
        A_(f'passage clear at z {z:.2f} (min / max over y -6.62..-9.05)', [min(vals), max(vals)] if vals else None, bool(vals) and min(vals) >= 0.797, '>= 0.800')
    # ---------------- O1, landing, D1
    a, _ = ray((PX0 + 0.05, -6.0, 1.0), (0, 1, 0)); b, _ = ray((PX0 + 0.05, -6.0, 1.0), (0, -1, 0))
    A_('O1 clear width (pocket leaf stowed)', round(a + b, 4) if a and b else None, a and b and abs(a + b - 0.899) < 0.003, 0.899)
    cl['landing depth W / E (block skim -> run starts)'] = [round(BLKY - SKIM - JY0, 3), round(BLKY - SKIM - EY0, 3)]
    d1 = next((o for o in bpy.data.objects if A2._is_d1(o)), None); pv = bpy.data.objects.get(A2_PFX + 'D1 leaf pivot')
    if d1 and pv:
        lf = next(q for q in _family(d1) if q.name.endswith(' leaf')); px_, py_ = pv.matrix_world.translation.x, pv.matrix_world.translation.y
        R = max(math.hypot((lf.matrix_world @ Vector(c)).x - px_, (lf.matrix_world @ Vector(c)).y - py_) for c in lf.bound_box)
        pts_ = [(px_ + R * math.sin(t), py_ - R * math.cos(t)) for t in np.linspace(0, math.radians(A2.D1_PARK), 85)]
        arc = min([y_ - JY0 for x_, y_ in pts_ if x_ > JB - 0.001] or [9.0]); arcP = PX0 - max(x_ for x_, y_ in pts_)
        A_('D1 arc -> west run start (y -6.51)', round(arc, 3), arc > 0, '> 0 (0.124)')
        A_('D1 arc -> P walk-in face', round(arcP, 3), arcP > 0, '> 0 (0.954)')
        lo, hi = _wbox(lf); cl['D1 leaf top -> west band underside over the landing (>= 0.040)'] = round(ZB + A2.LAND_RAISE - hi.z, 3)
        if ZB + A2.LAND_RAISE - hi.z < 0.040: issues.append(('D1 leaf top too close to the band', round(ZB + A2.LAND_RAISE - hi.z, 3)))
    else: issues.append(('D1 not found',))
    # ---------------- nothing in the pocket zone
    inside = []; face = []
    pz = (POCK[2], OY0)
    for o in bpy.data.objects:
        if o.type != 'MESH' or not _alive(o) or o.hide_render: continue
        lo, hi = _wbox(o)
        if hi.y <= pz[0] + 0.0005 or lo.y >= pz[1] - 0.0005 or hi.z < 0.001 or lo.z > H: continue
        if (hi.x - lo.x) > 3.0 and (hi.y - lo.y) > 3.0: continue                           # building-wide floor / ceiling meshes
        if lo.x < PX1 - 0.0005 and hi.x > PX0 + 0.0005:
            if not any(k in o.name for k in ('partition P pocket', 'pocket door leaf', 'O1 teak liners', 'partition P (solid, niche N')): inside.append(o.name)
        elif PX1 - 0.0005 <= lo.x < PX1 + 0.004: face.append(o.name)
    # the N-trimmer piece abuts the end stud at y -7.5425 (touching only): confirm by its box
    A_('anything inside P in the pocket zone y -7.5425..-6.5425 (other than skins / leaf / head)', inside, not inside, '[]')
    cl['objects touching P bedroom face in the pocket zone (skirting only expected; S1 N pack rests in front, not fixed)'] = face
    bad = [n for n in face if 'skirting' not in n and 'O1 teak architrave' not in n]          # O1's south architrave leg laps 55 over it, as in A2b
    if bad: issues.append(('fixing on P bedroom face in the pocket zone', bad))
    sh = get(PFX + f'{ROOM} – S1 teak bi-fold shutters (open, folded back on P)')
    nb_ = get(PFX + f'{ROOM} – dressing niche in P (teak box, top, drawers, mirror 860 x 1100)')
    if nb_: cl['niche box N lining -> pocket end stud face (-7.5425)'] = round(POCK[2] - nb_[1].y, 4)
    ar = get(PFX + f'{ROOM} – dressing niche architrave (teak 65 + brass fillet) + SO3')
    if ar: cl['niche architrave N edge -> pocket zone (53)'] = round(POCK[2] - ar[1].y, 4)
    # ---------------- niche geometry (rays)
    cyc = (NICHE_CLR[2] + NICHE_CLR[3]) / 2
    a, na = ray((-3.20, cyc, 1.30), (0, 1, 0)); b, nb = ray((-3.20, cyc, 1.30), (0, -1, 0))
    A_('niche clear width (lining -> lining, z 1.30)', round(a + b, 4) if a and b else None, a and b and abs(a + b - 0.900) < 0.002, 0.900)
    a, na = ray((-3.20, cyc - 0.02, 1.30), (0, 0, 1))
    A_('niche clear head (z)', round(1.30 + a, 4) if a else None, a and abs(1.30 + a - 2.000) < 0.002, 2.000)
    a, na = ray((PX1 + 0.30, cyc - 0.02, 1.30), (-1, 0, 0), skip=('rug', 'runner', 'shutters'))
    A_('mirror face x (424 from the bedroom face)', [round(PX1 + 0.30 - a, 4), round(a - 0.30, 4), na], a and abs(a - 0.30 - 0.424) < 0.002, '-3.423 / 0.424')
    a, na = ray((-3.20, cyc - 0.02, 1.30), (0, 0, -1))
    A_('niche top z (stool / chair tuck under)', round(1.30 - a, 4) if a else None, a and abs(1.30 - a - 0.760) < 0.002, 0.760)
    a, na = ray((PX1 + 0.30, cyc - 0.25, 0.745), (-1, 0, 0), skip=('rug', 'runner', 'shutters'))
    A_('top front edge flush with P bedroom face (x)', round(PX1 + 0.30 - a, 4) if a else None, a and abs(PX1 + 0.30 - a - PX1) < 0.002, PX1)
    a, na = ray((-3.30, cyc - 0.25, 0.40), (0, 0, 1), skip=('rug', 'runner', 'cushion', 'stool'))
    cl['niche apron underside z (drawers)'] = round(0.40 + a, 4) if a else None
    a, na = ray((XAX, cyc, 1.03), (1, 0, 0)); cl['walk-in face of EN (niche box back) x'] = round(XAX + a, 4) if a else None
    A_('niche depth incl. P (EN walk-in face -> P bedroom face)', round(PX1 - (XAX + a), 4) if a else None, a and abs(PX1 - (XAX + a) - 0.450) < 0.002, 0.450)
    A_('mirror glass 860 x 1100 (design)', [round(MIRROR_N[2] - MIRROR_N[1], 4), round(MIRROR_N[4] - MIRROR_N[3], 4)], True, [0.860, 1.100])
    st = get(PFX + f'{ROOM} – niche stool frame (teak, brass sabots, tucked)'); cu = get(PFX + f'{ROOM} – niche stool cushion (indigo block print)')
    if st and cu:
        lo = Vector((min(st[0].x, cu[0].x), min(st[0].y, cu[0].y), 0)); hi = Vector((max(st[1].x, cu[1].x), max(st[1].y, cu[1].y), cu[1].z))
        cl['stool box x / y / seat z'] = [round(lo.x, 4), round(hi.x, 4), round(lo.y, 4), round(hi.y, 4), round(hi.z, 4)]
        A_('stool tucked fully under the top (x inside the front, y inside the linings)', [round(PX1 - hi.x, 4), round(lo.x - XBACK[1], 4), round(lo.y - NICHE_CLR[2], 4), round(NICHE_CLR[3] - hi.y, 4)],
           hi.x <= PX1 - 0.015 and lo.x >= XBACK[1] and lo.y >= NICHE_CLR[2] and hi.y <= NICHE_CLR[3], 'front >= 0.020 inside, 0.092 to back, 0.230 to linings')
        A_('stool seat 0.450 / thigh room to the 0.650 apron', [round(hi.z, 4), round(0.650 - hi.z, 4)], abs(hi.z - 0.450) < 0.003 and 0.650 - hi.z >= 0.195, [0.450, 0.200])
    else: issues.append(('stool missing',))
    if sh:
        cl['S1 shutter packs (open) box'] = [round(v, 4) for v in (sh[0].x, sh[0].y, sh[0].z, sh[1].x, sh[1].y, sh[1].z)]
        A_('S1 open: projection from P bedroom face (~0.065) / S pack end -> SO3 (y -8.97)', [round(sh[1].x - PX1, 4), round(sh[0].y - SO3_Y, 4)],
           sh[1].x - PX1 < 0.075 and sh[0].y - SO3_Y > 0.08, '<= 0.075 / >= 0.080')
    # ---------------- bedroom (bed untouched, strip 869, nightstand 505, mirror flat)
    bed = get(f'{ROOM} – King bed (antique teak)')
    sc = bpy.context.scene
    A_('bed axis kept (scene v8_walkin_a2_bx / bed centre x)', [float(sc.get('v8_walkin_a2_bx', 0)), round((bed[0].x + bed[1].x) / 2, 3)],
       abs(float(sc.get('v8_walkin_a2_bx', 0)) - BX) < 1e-6, BX)
    A_('bed west strip P bedroom face -> bed posts (869)', round(bed[0].x - PX1, 4), abs(bed[0].x - PX1 - 0.869) < 0.003, 0.869)
    A_('seated envelope (-2.549) -> bed posts (419)', round(bed[0].x - SEAT_ENV, 4), abs(bed[0].x - SEAT_ENV - 0.419) < 0.003, 0.419)
    cl['bed east side -> east wall'] = round(XE - bed[1].x, 3)
    if XE - bed[1].x < 0.895: issues.append(('clearance', 'bed east side < 0.90'))
    ns = get(f'{ROOM} – Nightstand W')
    if ns:
        cl['nightstand W box (x0 y0 z0 x1 y1 z1)'] = [round(v, 4) for v in (ns[0].x, ns[0].y, ns[0].z, ns[1].x, ns[1].y, ns[1].z)]
        A_('nightstand W -> P bedroom face (design 0.505; the built nightstand is 14 narrower than drawn)', round(ns[0].x - PX1, 4), ns[0].x - PX1 >= NS_W_DESIGN - 0.002, '>= 0.505')
        clash = []
        for nm in (f'{ROOM} – dressing niche in P (teak box, top, drawers, mirror 860 x 1100)', f'{ROOM} – dressing niche architrave (teak 65 + brass fillet) + SO3',
                   f'{ROOM} – niche stool frame (teak, brass sabots, tucked)', f'{ROOM} – S1 teak bi-fold shutters (open, folded back on P)'):
            b = get(PFX + nm)
            if b and all(min(ns[1][k], b[1][k]) - max(ns[0][k], b[0][k]) > 0 for k in range(3)): clash.append(nm)
        A_('nightstand W clear of the niche / architrave / stool / shutters (box overlap)', clash, not clash, '[]')
        cl['nightstand W N edge -> niche S architrave edge (y) / -> stool zone'] = [round(ns[1].y - (NICHE_CLR[2] - ARCH_N['w']), 4), round(STOOL_TUCK[2] - ns[1].y, 4)]
    bench = get(f'v8_wallfix {ROOM} – end-of-bed bench')
    if bench: cl['bench -> north wall (>= 0.90)'] = round(YN - bench[1].y, 3)
    mo = bpy.data.objects.get(A2_PFX + f'{ROOM} – full-length mirror (old teak, brass fillet)')
    if mo is None: mo = bpy.data.objects.get(PFX + f'{ROOM} – full-length mirror (old teak, brass fillet)')
    if mo:
        lo, hi = _wbox(mo); nrm = Vector(mo['normal']) if 'normal' in mo.keys() else None
        A_('bedroom mirror on MZ-12 hung FLAT (normal, box x0 x1)', [tuple(round(v, 4) for v in nrm) if nrm else None, round(lo.x, 4), round(hi.x, 4)],
           nrm is not None and abs(nrm.y) < 1e-3 and abs(hi.x - XC) < 0.003 and hi.x - lo.x < 0.04, '(-1,0,0), on the column face')
        cl['bed foot -> mirror face (>= 0.90)'] = round(lo.x - bed[1].x, 3)
    # ---------------- W2 unobstructed (rays from the passage end to the glass; the blind is the kept TDBU blind, not joinery)
    blk = {}; tot = 0
    for x in np.linspace(W2X[0] + 0.03, W2X[1] - 0.03, 7):
        for z in np.linspace(W2Z[0] + 0.05, W2Z[1] - 0.05, 9):
            hs = _hits((x, -8.80, z), (0, -1, 0), 1.0, skip=('rug', 'runner', 'blind'))
            tot += 1
            if hs and hs[0][1].startswith(PFX): blk[hs[0][1][:60]] = blk.get(hs[0][1][:60], 0) + 1
    A_('W2 glazing blocked by joinery (rays of 63, x across the glass, z sill -> head)', blk, not blk, '{}')
    a, _ = ray((JF + 0.01, -8.9, 1.0), (1, 0, 0)); cl['W2 jambs: west run front -> W2 W jamb / east run front -> W2 E jamb'] = [round(W2X[0] - JF, 3), round(EF - W2X[1], 3)]
    # ---------------- top bands / batten / spots
    worst = 9.0
    for (ys, sd) in SPOTS:
        off = 0.0 if sd == '0' else 0.135 * math.sin(math.radians(SPOT_AIM)) * (-1 if sd == 'W' else 1)
        for side in ('W', 'E'):
            for (yn_, ys2, xp) in A2.DOORS.get(side, []):
                if not (min(yn_, ys2) - 0.05 <= ys <= max(yn_, ys2) + 0.05): continue
                worst = min(worst, abs(XAX + off - xp) - 0.034)
    A_('sliding band doors: door planes -> nearest spot body (horizontal)', round(worst, 3), worst >= 0.040, '>= 0.040')
    cl['band door top -> batten underside'] = round((H - A2.BATTEN[1]) - A2.DOOR_TOP, 3)
    for side, nm in (('W', f'{WIN} – teak storage run (west wall, WA / WB / WC, 550)'), ('E', f'{WIN} – teak storage run (east on P, EA / EB / EN / EC, 350)')):
        b = get(PFX + nm)
        A_(f'{side} run + band to the ceiling (top z) / to the S wall (min y)', [round(b[1].z, 4), round(b[0].y, 4)], abs(b[1].z - H) < 0.004 and b[0].y <= YS + 0.001, [round(H, 4), YS])
        cl[f'{side} band leaves (sliding: y north, y south, plane x)'] = A2.DOORS.get(side)
    bt = get(PFX + f'{WIN} – ceiling batten + brass cylinder spots S1-S7')
    A_('batten axis x / 7 spots', [round((bt[0].x + bt[1].x) / 2, 3) if bt else None, len(SPOTS)], len(SPOTS) == 7 and abs(XAX + 3.849) < 1e-6, [-3.849, 7])
    # ---------------- continuity: floor / ceiling across the old P line, skirting on the new P, nothing left at the A2b line
    cont = {}
    for x in (PX1 + 0.05, (PX1 + PX1_A2B) / 2, PX1_A2B + 0.001, PX1_A2B - 0.05):
        for y in (-6.0, -7.0, -8.9):
            dn = _hits((x, y, 1.0), (0, 0, -1), 1.2); up = _hits((x, y, 1.0), (0, 0, 1), 2.5, skip=('rug', 'runner', 'light'))
            cont[f'x {x:.3f} y {y}'] = [dn[0][1][:28] + f' z {dn[0][2][2]:.3f}' if dn else None, up[0][1][:28] + f' z {up[0][2][2]:.3f}' if up else None]
            if not dn or dn[0][1] != 'Floor Master Bedroom' or abs(dn[0][2][2]) > 0.002: issues.append(('floor not continuous', x, y, dn[:1]))
            if not up or up[0][1] != 'Ceilings' or abs(up[0][2][2] - H) > 0.006: issues.append(('ceiling not continuous', x, y, up[:1]))
    cl['floor / ceiling first hits across the moved P strip'] = cont
    sk = {}
    for y in (-9.05, -8.95, -7.20, -6.95, -6.70, -5.53):
        hs = _hits((PX1 + 0.40, y, 0.05), (-1, 0, 0), 1.0)
        sk[f'y {y}'] = [(h[1][:40], h[2][0]) for h in hs[:2]]
        if not hs or 'skirting' not in hs[0][1] or abs(hs[0][2][0] - (PX1 + 0.012)) > 0.002:
            if not (hs and 'architrave' in hs[0][1]): issues.append(('bedroom skirting not on the new P', y, hs[:1]))
    hs = _hits((PX1 + 0.40, cyc, 0.05), (-1, 0, 0), 1.0); sk['niche floor (no skirting inside the niche)'] = [(h[1][:40], h[2][0]) for h in hs[:2]]
    cl['bedroom skirting rays at z 0.05 toward P'] = sk
    old = []
    for o in bpy.data.objects:
        if o.type != 'MESH' or not _alive(o): continue
        lo, hi = _wbox(o)
        if (hi.x - lo.x) > 3.0 and (hi.y - lo.y) > 3.0: continue
        if lo.x < PX1_A2B + 0.001 and hi.x > PX1_A2B - 0.001 and hi.x - lo.x < 0.06 and hi.y - lo.y > 0.3 and lo.y < YN and hi.y > YS and hi.z > 0.02:
            old.append(o.name)
    A_('nothing left standing on the A2b P bedroom-face line x -2.769 (thin, long objects)', old, not old, '[]')
    a, na = ray((PX1 + 0.12, -6.0, 1.2), (0, 1, 0), 1.0, skip=())
    cl['bedroom north wall face over the old P strip (x -2.88): ray -> y / object'] = [round(-6.0 + a, 4) if a else None, na]
    if not a or -6.0 + a > YN + 0.03: issues.append(('north wall gap over the old P strip', a, na))
    nf = get(PFX + f'{WIN} – notch fill (continues the RCC block face)'); pn = get(PFX + f'{WIN} – partition P north')
    A_('notch fill x -3.469..P walk-in face; P north reaches the N wall', [round(nf[0].x, 4), round(nf[1].x, 4), round(pn[1].y, 4)],
       abs(nf[0].x - BLKX) < 1e-3 and abs(nf[1].x - PX0) < 1e-3 and pn[1].y >= YN - 0.001, [BLKX, PX0, YN])
    # ---------------- supports, walls, collisions (A2b method: bbox prefilter, exact BVH triangle overlap with 1.5 mm island shrink)
    roots = []
    for o in bpy.data.objects:
        if o.parent is not None or o.type not in ('MESH', 'EMPTY'): continue
        if not (o.name.startswith(PFX) or o.name.startswith(A2_PFX) or o.name.startswith(ROOM) or o.name.startswith('v8_wallfix ' + ROOM)): continue
        b = _fam_box(o)
        if b and b[1].x > XW - 0.2 and b[0].x < XE + 0.2 and b[1].y > YS - 0.2 and b[0].y < YN + 0.2: roots.append((o, b))
    sup = {}
    for o, (lo, hi) in roots:
        if o.name.startswith(PFX) and any(k in o.name for k in ('storage run', 'stool frame', 'niche in P')): sup[o.name[len(PFX):][:50]] = round(lo.z, 4)
    cl['floor-standing lowest z'] = sup
    for n, z in sup.items():
        if abs(z) > 0.003: issues.append(('floats/sinks', n, z))
    arch_k = ('partition', 'notch', 'liner', 'architrave', 'skim', 'pocket door leaf', 'D1', 'Door', 'skirting', 'Decor', 'Curtains', 'niche in P', 'lime-wash')
    for o, (lo, hi) in roots:
        n = o.name
        if any(k in n for k in arch_k) or A2._is_d1(o): continue
        if (n.startswith(PFX + WIN)):
            if hi.x > PX0 + 0.003: issues.append(('into P (passage face)', n, round(hi.x - PX0, 4)))
            if lo.x < XW - 0.003: issues.append(('into the west wall', n, round(XW - lo.x, 4)))
        elif not n.startswith(A2_PFX + WIN):
            if lo.x < PX1 - 0.003 and hi.x > PX1 and 'stool' not in n: issues.append(('into P (bedroom face)', n, round(PX1 - lo.x, 4)))
        if lo.y < YS - 0.003 and 'blind' not in n and 'reveal' not in n: issues.append(('into the south wall', n, round(YS - lo.y, 4)))
        if hi.z > H + 0.004: issues.append(('into the ceiling', n, round(hi.z - H, 4)))
    soft_k = ('rug', 'runner', 'skirting', 'light')
    roots_c = [(o, bb) for (o, bb) in roots if 'lime-wash' not in o.name]
    bv = {}; hits = []
    for i in range(len(roots_c)):
        for j in range(i + 1, len(roots_c)):
            (o1, (a1, b1)), (o2, (a2, b2)) = roots_c[i], roots_c[j]; n1, n2 = o1.name, o2.name
            if not (n1.startswith(PFX) or n2.startswith(PFX)): continue
            ov = [min(b1[k], b2[k]) - max(a1[k], a2[k]) for k in range(3)]
            if min(ov) <= 0.0005: continue
            if any(k in n1.lower() for k in soft_k) or any(k in n2.lower() for k in soft_k): continue
            for o in (o1, o2):
                if o.name not in bv: bv[o.name] = A2._bvh(o)
            nt = sum(len(t1.overlap(t2)) for t1 in bv[n1] for t2 in bv[n2])
            if nt: hits.append((n1[:60], n2[:60], nt, [round(v, 3) for v in ov]))
    cl['triangle collisions checked (families)'] = len(bv)
    for h in hits: issues.append(('collision',) + h)
    cane = []
    for o, b in roots:
        for q in _family(o):
            if q.type != 'MESH': continue
            for sl in q.material_slots:
                if sl.material and any(k in sl.material.name.lower() for k in ('cane', 'rattan', 'wicker', 'straw')): cane.append((q.name, sl.material.name))
    A_('no cane in the suite / near the walk-in', cane, not cane, '[]')
    LOG['checks'] = dict(asserts=asserts, clearances=cl, issues=issues)
    log('asserts', json.dumps({k: (v['ok'], v['value']) for k, v in asserts.items()}, default=str)); log('issues', issues)
    return issues

# ================================================================================================ apply
_STUBS = []
def _guard_pbr():
    """C.pbr get-or-create: the v8 blend no longer holds some unused base materials (e.g. 'Master antique teak base', whose AO copy
    'Master antique teak carved' is what is used).  If the texture set is not in this checkout, return a plain stand-in and log it;
    apply() fails the checks if any stand-in ends up on an object."""
    C = A2.C
    if getattr(C.pbr, '_a2d_guard', False): return
    real = C.pbr
    def pbr(name, tex_id, tile=1.0, tint=None, **kw):
        m = bpy.data.materials.get(name)
        if m: return m
        try: return real(name, tex_id, tile=tile, tint=tint, **kw)
        except (FileNotFoundError, OSError):
            m = bpy.data.materials.new(name); m.use_nodes = True; _STUBS.append(m); return m
    pbr._a2d_guard = True; C.pbr = pbr
    for mod in list(sys.modules.values()):                                       # modules that did 'from common import pbr'
        if getattr(mod, 'pbr', None) is real and mod is not C: mod.pbr = pbr

def apply():
    sc = bpy.context.scene
    if sc.get('v8_walkin_a2_applied') != 'A2b' and not sc.get('v8_walkin_a2d_applied'):
        LOG['notes'].append(f"WARNING: scene flag v8_walkin_a2_applied = {sc.get('v8_walkin_a2_applied')!r} (expected 'A2b')")
    LOG.clear(); LOG.update({'package': 'v8_walkin_a2d', 'removed': [], 'moved': [], 'created': [], 'notes': [], 'checks': {}, 'probe': {}})
    _patch(); rs = np.random.RandomState(42)
    _guard_pbr()
    imgs0 = set(bpy.data.images)
    clear()
    A2.probe(); LOG['probe'] = dict(LOG['probe'])
    M = A2.materials(); A2.M_cache.update(M)
    M['ln_opal'] = A2.mat_glow('niche LN opal diffuser (lit, 2700 K)', 1.6, '#fbf1df')
    lights = []
    architecture(M); A2.pocket_leaf(M, 0.0)
    niche(M); shutters(M); niche_stool(M); niche_lights(M, lights)
    joinery_west(M); joinery_east(M); garments(M, rs); shoes(M, rs); shelf_styling(M, rs)
    ceiling_lights(M, lights); A2.block_skim(M); limewash_skins(M); A2.strips(lights); runner(M); skirting(M)
    bedroom_mirror_flat(M)
    try: A2.brass_shared()
    except Exception as e: LOG['notes'].append('brass_shared ' + repr(e)[:150])
    LOG['notes'].append('kept from A2b unchanged: D1 (re-hung, opens out) + pivot + flush pulls + brass wall stop; W2 TDBU linen blind + reveal '
                        'lime-wash (DESIGN_A2D sec. 1); door D park + stop; column mirror (flat); bed set at -1.04; textile; fan; FD1 sheer')
    LOG['notes'].append('seat: the backless teak stool 440 x 320 (task brief); DESIGN_A2D recommends a low-back chair 480 x 400 (back <= 0.62) as the alternative')
    checks()
    stub_used = [m.name for m in _STUBS if m.users]
    if stub_used: LOG['checks'].setdefault('issues', []).append(('texture set missing, plain stand-in material in use', stub_used))
    LOG['notes'].append(f'pbr stand-ins created (unused, purged on save): {[m.name for m in _STUBS if not m.users]}')
    for im in set(bpy.data.images) - imgs0:                                      # the final blends pack their textures: pack any new image too
        if im.packed_file is None and im.filepath and os.path.exists(bpy.path.abspath(im.filepath)):
            try: im.pack()
            except Exception as e: LOG['notes'].append('pack ' + im.name + ' ' + repr(e)[:80])
    sc['v8_walkin_a2d_applied'] = 'A2d'; sc['v8_walkin_option'] = 'A2d'
    json.dump(LOG, open(LOGF, 'w'), indent=1, default=str)
    log('removed', len(LOG['removed']), 'created', len(LOG['created']), 'moved', len(LOG['moved']), '->', LOGF)
    return LOG

if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    src, dst = args[0], args[1]
    if os.path.abspath(src) == os.path.abspath(dst) or (os.path.exists(dst) and os.path.samefile(src, dst)): raise SystemExit('refusing to overwrite the input blend')
    bpy.ops.wm.open_mainfile(filepath=src)
    apply()
    bpy.ops.wm.save_as_mainfile(filepath=dst, compress=True)            # same as the input (459 MB); uncompressed is ~910 MB
    print('SAVED', dst, flush=True)
