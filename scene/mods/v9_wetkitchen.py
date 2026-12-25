"""v9 WET KITCHEN finishes (client, Dec 25: "make the wet kitchen match the main kitchen"; "there is too much wood i dont want a wood colour kitchen as well")

    import v9_kitchen as KN; KN.apply(way)
    import v9_wetkitchen as WK; WK.apply(way)          # way: argument, else the colourway of the applied main kitchen, else KIT_COLOUR, else C (deep olive, the owner's choice)
    python3.13 mods/v9_wetkitchen.py <in.blend> [--nosave | <out.blend>]      (applies the main kitchen first, never overwrites the input)

LAYOUT UNCHANGED (scullery run south, larder wall north, no hob).  Finishes only, every material built by v9_kitchen's own functions:
  fronts     same slim shaker front as the main kitchen, bank finish; brass bars on base units and tall leaves, routed finger pulls above
  glazed     the two landing cupboards get the main kitchen's fluted glass (was small-paned clear glass)
  open racks and painted interiors: ivory, the main kitchen's interior / west-cabinet paint; oak stays only behind the solid larder leaves
  worktop    honed veined marble, one solid section with the drainer grooves; low marble upstand and marble side returns
  tile       one zellige field on the sink wall between upstand and cupboards
  brass      the main kitchen's aged brass on fittings; butt-hinge knuckles stay
  light      opal pendant like the main kitchen's instead of the closed brass bell; a 2700 K strip in each open plate rack
  crockery   on show: plain ivory
  cornices   removed, flat ceiling scribe only, as on the main bank; toe-kicks in the bank's plinth colour
Stays: fireclay sink, stone floor + its skirting, teak utility door, crockery and larder contents.
Reversible: the original mesh, material and light values are kept (fake user + custom properties); revert() puts them back.  apply() always
starts from the originals, so it is idempotent and colourways can be swapped.  Shared materials are never edited, only replaced on this room's slots."""
import bpy, bmesh, math, os, sys, json, hashlib, random
import numpy as np
from mathutils import Vector, Matrix
_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path: sys.path.insert(0, _HERE)
import common as C
import kitchen as K
import v9_kitchen as KN

PFX = 'v9_wetkitchen '; SC = 'v8_scullery '; LOGF = os.path.join(_HERE, 'v9_wetkitchen.json')
ROOT = SC + 'Scullery + north-wall larder (root)'
WX0, WX1, WY0, WY1 = -6.289, -3.769, 4.797, 7.397; CZ = 2.903
YF, YT, YU, NF = 5.417, 5.437, 5.117, 6.7975                    # base fronts, worktop front, wall-unit fronts, larder fronts
T0, T1 = 0.87, 0.91; SX1 = -5.531                               # worktop; E end of the sink cut-out
UP = 1.05; ZS = 1.45                                            # marble upstand top; underside of the wall units
GR = 0.0035                                                     # drainer groove depth
SHARED = ('Sage paint', 'Terrazzo worktop', 'Antique brass', 'Decor brass aged', 'PBR Floor terra', 'V7 cabinet glass thin')
BANNED = ('Sage paint', 'Terrazzo worktop')
G = 0.003
FS = K._frame(WX1, WY0, 180)                                    # north-facing fronts: local x = WX1 - x, face at local y = WY0 - y
LEAVES = {'tall W': (-6.269, -5.649, 'E'), 'larder W': (-5.609, -5.0305, 'W'), 'larder E': (-5.0275, -4.449, 'E'), 'tall E': (-4.409, -3.789, 'W')}
LOG = {}
def log(*a): print('v9_wetkitchen:', *a, flush=True)
def ob(n): return bpy.data.objects.get(n)
def ours():
    """this room's fitted objects and fittings; the teak utility door is left out on purpose"""
    return [o for o in bpy.data.objects if o.name.startswith((SC, 'Wet Kitchen')) and ' Door Utility' not in o.name]

# ================================================================================================ materials
def materials(way):
    """v9_kitchen's own material set for this colourway, built under this module's prefix: same functions and parameters, but a later
    re-run of v9_kitchen (which deletes and rebuilds its materials) cannot empty the wet kitchen's slots"""
    old = KN.PFX; KN.LOG.setdefault('notes', []); KN.LOG.setdefault('modified', [])
    try: KN.PFX = PFX; M = KN.materials(way)
    finally: KN.PFX = old
    miss = [k for k in ('bank', 'west', 'plinth', 'shadow', 'opal', 'marble', 'tile', 'grout', 'brass', 'fluted', 'ivory') if k not in M]; assert not miss, f'v9_kitchen.materials() no longer gives {miss}'
    M['interior'] = M.get('interior') or M.get('inside') or M['west']
    return M
def _purge():
    for m in [m for m in bpy.data.materials if m.name.startswith(PFX) and m.users == 0]: bpy.data.materials.remove(m)
    for i in [i for i in bpy.data.images if i.name.startswith(PFX) and i.users == 0]: bpy.data.images.remove(i)

# ================================================================================================ originals
def revert():
    for o in [o for o in bpy.data.objects if o.name.startswith(PFX)]:
        me = o.data; bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0: (bpy.data.lights if isinstance(me, bpy.types.Light) else bpy.data.meshes).remove(me)
    for o in ours():
        n = o.get('v9wk_mesh')
        if n:
            me = bpy.data.meshes[n]; cur = o.data; o.data = me; me.use_fake_user = False; del o['v9wk_mesh']
            if cur is not me and cur.users == 0: bpy.data.meshes.remove(cur)
        n = o.get('v9wk_mats')
        if n:
            for i, q in enumerate(json.loads(n)): o.data.materials[i] = bpy.data.materials.get(q) if q else None
            del o['v9wk_mats']
        if 'v9wk_shadow' in o: o.visible_shadow = bool(o['v9wk_shadow']); del o['v9wk_shadow']
        if 'v9wk_energy' in o: o.data.energy = o['v9wk_energy']; del o['v9wk_energy']
    _purge()
def _keep(o):
    if 'v9wk_mesh' not in o: o['v9wk_mesh'] = o.data.name; o.data.use_fake_user = True
def _paint(o, table):
    """swap material slots by name; originals remembered"""
    names = [m.name if m else '' for m in o.data.materials]; hit = [i for i, n in enumerate(names) if n in table]
    if not hit: return
    if o.data.users - int(o.data.use_fake_user) > 1:
        _keep(o); o.data = o.data.copy()                        # mesh shared with something else: give this object its own
    if 'v9wk_mesh' not in o: o['v9wk_mats'] = json.dumps(names)
    for i in hit: o.data.materials[i] = table[names[i]]
    LOG['repainted'].append(f'{o.name}: ' + ', '.join(f'{names[i]} -> {table[names[i]].name}' for i in hit))

# ================================================================================================ mesh editing
class Part:
    """edit one of the room's joined meshes: drop connected parts by world bounds, add new parts, give every part its own paint tone"""
    def __init__(s, name, again=False):
        s.o = ob(name); assert s.o, 'missing ' + name
        assert again or 'v9wk_mesh' not in s.o, 'edited twice: ' + name
        _keep(s.o); s.mw = s.o.matrix_world.copy(); s.bm = bmesh.new(); s.bm.from_mesh(s.o.data); s.n0 = len(s.bm.verts); s.removed = 0
        s.uv = s.bm.loops.layers.uv.get('UVMap') or s.bm.loops.layers.uv.new('UVMap'); s.tn = s.bm.loops.layers.float_color.get('tone') or s.bm.loops.layers.float_color.new('tone')
        s.r = random.Random('v9wk' + name)
        for vs, _, _ in s.comps():
            t = (s.r.random(), s.r.random(), 0, 1); ou, ov = s.r.uniform(0, 7), s.r.uniform(0, 7)
            for v in vs:
                for l in v.link_loops: l[s.tn] = t
    def comps(s):
        s.bm.verts.ensure_lookup_table(); seen = set(); out = []
        for v in s.bm.verts:
            if v in seen: continue
            st, vs = [v], []; seen.add(v)
            while st:
                q = st.pop(); vs.append(q)
                for e in q.link_edges:
                    w = e.other_vert(q)
                    if w not in seen: seen.add(w); st.append(w)
            ps = [s.mw @ q.co for q in vs]; out.append((vs, [min(p[i] for p in ps) for i in range(3)], [max(p[i] for p in ps) for i in range(3)]))
        return out
    def drop(s, test, expect, what):
        hit = [vs for vs, lo, hi in s.comps() if test(lo, hi)]; assert len(hit) == expect if isinstance(expect, int) else len(hit) in expect, f'{s.o.name}: {what}: {len(hit)} parts found, expected {expect}'
        bmesh.ops.delete(s.bm, geom=[v for vs in hit for v in vs], context='VERTS'); s.removed += len(hit); LOG['geometry'].append(f'{s.o.name}: {len(hit)} x {what} removed')
    def drop_front(s, x0, x1, z0, z1, yf, expect=1, sgn=1):
        """a door or drawer front: every part lying inside its 20 mm slab (sgn +1 = face looks north, -1 = south)"""
        ya, yb = (yf - 0.0206, yf + 0.0006) if sgn > 0 else (yf - 0.0006, yf + 0.0206); e = 0.0008
        s.drop(lambda lo, hi: lo[0] > x0 - e and hi[0] < x1 + e and lo[2] > z0 - e and hi[2] < z1 + e and lo[1] > ya and hi[1] < yb, expect, f'old front {x0:.3f}..{x1:.3f} z {z0:.3f}')
    def take(s, B, key):
        """move the parts batched under `key` (world coordinates) into this mesh"""
        if key not in B.parts: return
        src, uv, tn = B.parts.pop(key); inv = s.mw.inverted(); m = {v: s.bm.verts.new(inv @ v.co) for v in src.verts}
        for f in src.faces:
            nf = s.bm.faces.new([m[l.vert] for l in f.loops])
            for a, b in zip(nf.loops, f.loops): a[s.uv].uv = b[uv].uv; a[s.tn] = b[tn]
        src.free()
    def done(s, material):
        o = s.o
        for n in ('custom_normal',):
            for grp in (s.bm.loops.layers.float_vector, s.bm.loops.layers.float_color):
                if n in grp: grp.remove(grp[n])
        s.bm.normal_update(); me = bpy.data.meshes.new(o['v9wk_mesh'] + ' v9wk'); s.bm.to_mesh(me); s.bm.free(); me.materials.append(material)
        if 'custom_normal' in me.attributes: me.attributes.remove(me.attributes['custom_normal'])
        me.polygons.foreach_set('material_index', [0] * len(me.polygons)); old = o.data; o.data = me; _shade(o); o.data.name = o['v9wk_mesh'] + ' v9wk'
        if old.users == 0: bpy.data.meshes.remove(old)
def _shade(o):
    C.smooth(o, 40); md = o.modifiers.new('wn', 'WEIGHTED_NORMAL'); md.mode = 'FACE_AREA'; md.weight = 100; md.keep_sharp = True; C.finish(o)

def _front(B, xa, xb, z0, z1, yf, pull=None, name='', glass=False):
    """main-kitchen front on the south run (world x), same outline as the old one: v9_kitchen.front takes half a gap off every edge"""
    KN.front(B, 'bank', FS, WX1 - xb, WX1 - xa, z0 - G / 2, z1 + G / 2, pull, yf=WY0 - yf, name=name, glass=glass)

# ================================================================================================ build
def south(M):
    F0, F1, zd = K.F0, K.F1, K.F1 - K.DRAWER; hm = (zd - G - F0 - G) / 2; mid = (F0 + F1) / 2; B = KN.Bat('Wet kitchen south')
    # ---- base fronts: bin pull-out under the sink, three drawers, two deep drawers
    P = Part(SC + 'S run.sage'); BR = Part(SC + 'S run.bronze')
    base = [(WX0, -5.529, F0, 0.648, 'bin pull-out'), (-4.929, -4.349, zd, F1, 'drawer A1'), (-4.929, -4.349, F0 + hm + G, zd - G, 'drawer A2'), (-4.929, -4.349, F0, F0 + hm, 'drawer A3'),
            (-4.349, -3.787, mid + G / 2, F1, 'drawer B1'), (-4.349, -3.787, F0, mid - G / 2, 'drawer B2')]
    for a, b, c, d, n in base: P.drop_front(a, b, c, d, YF); _front(B, a, b, c, d, YF, ('h', 0.160), n)
    BR.drop(lambda lo, hi: lo[1] > YF - 0.002, range(6, 40), 'cup-pull part'); P.take(B, 'bank'); BR.take(B, 'brass'); P.done(M['bank']); BR.done(M['brass'])
    D, DB = Part(SC + 'dishwasher door.sage'), Part(SC + 'dishwasher door.bronze'); D.drop(lambda lo, hi: True, 1, 'old front'); DB.drop(lambda lo, hi: True, range(1, 9), 'cup-pull part')
    _front(B, -5.526, -4.932, 0.12, 0.84, YF, ('h', 0.160), 'dishwasher panel'); D.take(B, 'bank'); DB.take(B, 'brass'); D.done(M['bank']); DB.done(M['brass'])
    # ---- worktop: one solid section per side of the drainer end, so no board joints show in the stone; 2 mm eased front edge
    W = Part(SC + 'S run.terrazzo'); W.drop(lambda lo, hi: hi[2] < T1 + 1e-3 and lo[0] > SX1 - 0.002, range(5, 14), 'worktop board')
    W.drop(lambda lo, hi: lo[2] > T1 - 1e-3 and hi[0] - lo[0] > 2.0, 1, 'full-height back splash')
    gx = -5.065; gz = [4.95 + 0.06 * i for i in range(6)]; e = 0.002
    for xa, xb, grooves in ((SX1, gx, gz), (gx, WX1, [])):
        pr = [(WY0, T0), (YT - e, T0), (YT - 0.3 * e, T0 + 0.3 * e), (YT, T0 + e), (YT, T1 - e), (YT - 0.3 * e, T1 - 0.3 * e), (YT - e, T1)]
        for g in reversed(grooves): pr += [(g + 0.0080, T1), (g + 0.0065, T1 - GR), (g + 0.0015, T1 - GR), (g, T1)]
        pr.append((WY0, T1)); bm = bmesh.new(); r0 = [bm.verts.new((xa, y, z)) for y, z in pr]; r1 = [bm.verts.new((xb, y, z)) for y, z in pr]
        bm.faces.new(r0[::-1]); bm.faces.new(r1)
        for i in range(len(pr)): j = (i + 1) % len(pr); bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); B.add('marble', bm, None, None, 'worktop', 'mesh', e)
    B.box('marble', WX0 + 0.015, WX1 - 0.015, WY0, WY0 + 0.015, T1, UP, 'x', bevel=0.0015, name='upstand')
    W.take(B, 'marble'); W.done(M['marble'])
    # ---- zellige field on the sink wall, same 100 mm tile, joint and hand-set wobble as the main kitchen's
    x0, x1 = WX0 + 0.015, WX1 - 0.015; nx, nz, jt = 25, 4, 0.0016; px, pz = (x1 - x0) / nx, (ZS - UP) / nz; r = B.rng
    B.box('grout', x0, x1, WY0 + 0.0002, WY0 + 0.0095, UP, ZS, None, bevel=0.0, name='tile bed')
    for j in range(nz):
        for i in range(nx):
            a, b, c, d = x0 + i * px + jt / 2, x0 + (i + 1) * px - jt / 2, UP + j * pz + jt / 2, UP + (j + 1) * pz - jt / 2
            bm = K._box(-(b - a) / 2, (b - a) / 2, 0, 0.010, -(d - c) / 2, (d - c) / 2, bevel=0.0016, seg=2)
            tl = KN._RX(r.uniform(-0.35, 0.35)) @ KN._RZ(r.uniform(-0.35, 0.35)); B.add('tile', bm, KN._T((a + b) / 2, WY0 + 0.0020 + r.uniform(-0.0005, 0.0004), (c + d) / 2) @ tl, None, 'zellige', 'tile', 0.0016, r.triangular(0, 1, 0.5))
    # ---- wall units: finger-pull lockers, fluted glass, flat scribe
    U, UB, PN = Part(SC + 'uppers.sage'), Part(SC + 'uppers.bronze'), Part(SC + 'uppers.pane'); PN.drop(lambda lo, hi: True, 4, 'clear pane')
    bays = [(-6.271, -5.538), (-5.520, -4.938), (-4.920, -4.358), (-4.340, -3.787)]; zl0, zl1 = 2.133, CZ - 0.061
    for a, b in bays:
        m = (a + b) / 2
        for c, d in ((a, m), (m, b)): U.drop_front(c, d, zl0, zl1, YU); _front(B, c, d, zl0, zl1, YU, ('nb',), 'locker')
    for a, b in bays[2:]:
        m = (a + b) / 2
        for c, d in ((a, m), (m, b)): U.drop_front(c, d, ZS + 0.018, 2.097, YU, 7); _front(B, c, d, ZS + 0.018, 2.097, YU, ('nb',), 'glazed door', glass=True)
    UB.drop(lambda lo, hi: hi[1] > YU + 0.002, range(12, 60), 'knob part')
    U.drop(lambda lo, hi: lo[2] > CZ - 0.0605, 2, 'crown / cornice part'); B.box('bank', WX0, WX1, WY0, YU, CZ - 0.058, CZ + 0.001, 'x', name='ceiling scribe')
    for a, b in ((-5.5365, -5.5215), (-4.9365, -4.9215), (-4.3565, -4.3415)):      # stiles between the locker pairs, in line with the dividers below
        B.box('bank', a, b, YU - 0.020, YU, 2.1315, CZ - 0.0595, 'z', name='locker stile')
    I = Part(SC + 'uppers.sage_in'); I.drop(lambda lo, hi: lo[2] > 2.12, 1, 'locker carcass'); I.done(M['interior'])
    B.box('shadow', WX0 + 0.018, WX1 - 0.018, WY0 + 0.0002, YU - K.DT - 0.002, 2.1305, CZ - 0.060, None, bevel=0.0, name='locker carcass')   # dark behind the finger pulls and gaps, as in the main kitchen
    B.box('plinth', WX0, WX0 + 0.008, YF - 0.052, YF, 0.0, 0.0995, 'y', name='toe-kick return')                            # bare plaster used to show in the kick recess
    U.take(B, 'bank'); PN.take(B, 'fluted'); U.done(M['bank']); UB.done(M['brass']); PN.done(M['fluted'])
    objs = B.flush(ob(ROOT), M); assert {o.name.rsplit('.', 1)[-1] for o in objs} == {'tile', 'grout', 'shadow', 'plinth'}, [o.name for o in objs]
    for o in objs:
        o.name = PFX + {'tile': 'zellige field.tile', 'grout': 'zellige field.grout', 'shadow': 'locker carcass', 'plinth': 'toe-kick return'}[o.name.rsplit('.', 1)[-1]]; o.data.name = o.name
        for u in list(o.users_collection): u.objects.unlink(o)
        ob(ROOT).users_collection[0].objects.link(o); LOG['created'].append(o.name)

def north(M):
    P = Part(SC + 'N larder wall.sage'); P.drop(lambda lo, hi: lo[1] < NF - 0.001, range(5, 9), 'cornice / pilaster part'); P.done(M['bank'])
    F = K._frame(0, NF, 0); B = KN.Bat('Wet kitchen north')
    for n, (a, b, hg) in LEAVES.items():
        for tier, z0, z1 in (('lower', 0.103, 2.377), ('upper', 2.413, 2.842)):
            nm = f'{SC}{n} leaf {tier}'; S, H = Part(nm + '.sage'), Part(nm + '.bronze'); hx = ob(nm).matrix_world.translation.x
            S.drop_front(a, b, z0, z1, NF, 1, -1); H.drop(lambda lo, hi: hi[1] < NF + 0.002 and abs((lo[0] + hi[0]) / 2 - hx) > 0.1, range(1, 6), 'knob part')
            KN.front(B, 'bank', F, a - G / 2, b + G / 2, z0 - G / 2, z1 + G / 2, ('v', 1 if hg == 'W' else -1, 1.10, 0.300) if tier == 'lower' else ('nb',), name=nm)
            S.take(B, 'bank'); H.take(B, 'brass'); S.done(M['bank']); H.done(M['brass'])
    assert not B.parts, list(B.parts)

def repaint(M):
    for n in ('N larder wall.sage_in', 'uppers.oak', 'uppers.oakx'): Part(SC + n).done(M['interior'])
    Part(SC + 'S run.sage_in').done(M['shadow'])                                         # closed base carcasses: only ever seen through the 3 mm gaps
    for n in ('S run.skirt', 'N larder wall.skirt'): _paint(ob(SC + n), {'PBR Floor terra': M['plinth']})
    for o in ours():                                            # crockery on show: plain ivory stacks, as behind the main kitchen's fluted glass
        if o.type == 'MESH' and o.name.startswith((SC + 'rack ', SC + 'landing bowls', SC + 'landing cup', SC + 'landing katori')): _paint(o, {SC + 'sage stoneware': M['ivory'], SC + 'indigo stoneware': M['ivory'], SC + 'cream stoneware': M['ivory']})
    for n in ('sink brush handle',): _paint(ob(SC + n), {SC + 'light oak Z': M['ivory']})
    for o in ours():
        if o.type == 'MESH': _paint(o, {'Antique brass': M['brass'], 'Decor brass aged': M['brass'], 'Beam spot brass patina': M['brass']})

PD = 'Wet Kitchen – copper bell pendant'; DZ = 0.38              # the main kitchen's opal capsule, hung higher: glass bottom 2.10 (walkway)
GLOW = 44.0; RACK = 1.8; TOE = 7.0                                         # W, pendant glow (main kitchen 20 each) and each plate-rack strip
LIGHTS = {PD + ' lamp': 0.35}                                   # name -> factor on the original energy
def _light(name, kind, loc, energy, sx=0.0, tilt=0.0):
    li = bpy.data.lights.new(PFX + name, kind); li.energy = energy; li.use_temperature = True; li.temperature = 2700.0; li.color = (1, 1, 1)
    if kind == 'AREA': li.shape = 'RECTANGLE'; li.size = sx; li.size_y = 0.02
    else: li.shadow_soft_size = 0.07
    o = bpy.data.objects.new(PFX + name, li); ob(ROOT).users_collection[0].objects.link(o); o.location = loc; o.rotation_euler = (math.radians(tilt), 0, 0); o.visible_camera = False; C.adopt(ob(ROOT), o); LOG['created'].append(o.name); LOG['lights'].append(f'{name}: new, {energy} W, 2700 K')
def lights(M):
    """deep olive on both walls of a 2.5 m room needs light from all sides: the closed brass bell becomes the main kitchen's opal pendant on the
    same ceiling point, and the open plate racks get the same strip the glazed cupboards beside them already have"""
    x, y = ob(PD + ' rod').matrix_world.translation.xy; b = _bb(ob(PD + ' rod')); x, y = float(b[0][0] + b[1][0]) / 2, float(b[0][1] + b[1][1]) / 2; cap = lambda lo, hi: lo[2] > 1.9 + DZ and hi[2] < 2.1 + DZ
    def pend():
        B, O = KN.Bat('Wet pendant'), KN.Bat('Wet pendant glass'); KN._pendant(B, O, x, y)
        for q in (B, O):
            for bm, _, _ in q.parts.values():
                for v in bm.verts:
                    if v.co.z < 2.2: v.co.z += DZ
        return B, O
    (B1, O1), (B2, _) = pend(), pend()
    P = Part(PD + ' shade'); P.drop(lambda lo, hi: True, range(1, 5), 'brass bell'); P.take(O1, 'opal'); P.done(M['opal']); o = ob(PD + ' shade'); o['v9wk_shadow'] = o.visible_shadow; o.visible_shadow = False
    P = Part(PD + ' opal diffuser'); P.drop(lambda lo, hi: True, range(1, 5), 'diffuser disc'); P.take(B1, 'brass'); P.drop(lambda lo, hi: not cap(lo, hi), 2, 'spare rod / rose'); P.done(M['brass'])
    P = Part(PD + ' rod'); P.drop(lambda lo, hi: True, 1, 'old rod'); P.take(B2, 'brass'); P.drop(lambda lo, hi: cap(lo, hi) or hi[0] - lo[0] > 0.03, 2, 'spare cap / rose'); P.done(M['brass'])
    _light('pendant glow', 'POINT', (x, y, 1.85 + DZ), GLOW)
    B = KN.Bat('Wet rack strips'); yl = YU - 0.050
    for i, (a, b) in enumerate(((-6.271, -5.538), (-5.520, -4.938))):
        B.box('brass', a + 0.03, b - 0.03, yl - 0.009, yl + 0.009, 2.093, 2.100, None, bevel=0.0, name='channel'); B.box('led', a + 0.034, b - 0.034, yl - 0.006, yl + 0.006, 2.091, 2.093, None, bevel=0.0, name='diffuser')
        _light(f'plate rack LED {i}', 'AREA', ((a + b) / 2, yl, 2.089), RACK, b - a - 0.08)
    P = Part(SC + 'uppers.led'); m = P.o.data.materials[0]; P.take(B, 'led'); P.done(m); P = Part(SC + 'uppers.bronze', again=True); P.take(B, 'brass'); P.done(M['brass'])
    # larder toe-kick strip, tucked up behind the door bottoms: washes the dark base fronts across the aisle, unseen from standing height
    me = bpy.data.meshes.new(PFX + 'larder toe strip'); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co = Vector((v.co.x * (WX1 - WX0 - 0.20), v.co.y * 0.012, v.co.z * 0.004))
    bm.to_mesh(me); bm.free(); me.materials.append(m); o = bpy.data.objects.new(me.name, me); ob(ROOT).users_collection[0].objects.link(o); o.location = ((WX0 + WX1) / 2, NF + 0.036, 0.0975); C.adopt(ob(ROOT), o); LOG['created'].append(o.name)
    _light('larder toe light', 'AREA', ((WX0 + WX1) / 2, NF + 0.036, 0.080), TOE, WX1 - WX0 - 0.22, -97.0)
    for n, k in LIGHTS.items():
        o = ob(n); o['v9wk_energy'] = o.data.energy; o.data.energy *= k; LOG['lights'].append(f'{n}: x{k}')

# ================================================================================================ checks
def _h(a): return hashlib.blake2b(np.ascontiguousarray(a).tobytes(), digest_size=8).hexdigest()
def _sig_mat(m):
    out = []
    for n in m.node_tree.nodes: out.append((n.bl_idname, tuple(tuple(round(x, 6) for x in i.default_value) if hasattr(i.default_value, '__len__') and not isinstance(i.default_value, str) else i.default_value for i in n.inputs if hasattr(i, 'default_value') and i.type in ('VALUE', 'RGBA', 'VECTOR', 'INT', 'BOOLEAN'))))
    return hashlib.blake2b(repr((out, len(m.node_tree.links))).encode(), digest_size=8).hexdigest()
def fingerprint():
    bpy.context.view_layer.update(); out = {}
    for o in bpy.data.objects:
        d = None
        if o.type == 'MESH':
            me = o.data; a = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', a); b = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', b); t = me.attributes.get('tone'); c = ''
            if t and t.domain == 'CORNER' and t.data_type == 'FLOAT_COLOR': q = np.empty(len(t.data) * 4, np.float32); t.data.foreach_get('color', q); c = _h(q)
            d = (_h(a), _h(b), c, tuple(m.name if m else '' for m in me.materials))
        elif o.type == 'LIGHT': d = (round(o.data.energy, 4), round(o.data.temperature, 1), tuple(round(v, 4) for v in o.data.color))
        out[o.name] = (o.type, tuple(round(v, 5) for r in o.matrix_world for v in r), d, o.hide_render, o.parent.name if o.parent else '')
    return out
def _bb(o):
    a = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', a); a = a.reshape(-1, 3) @ np.array(o.matrix_world.to_3x3()).T + np.array(o.matrix_world.translation); return a.min(0), a.max(0)

def checks(fp0, sig0, M, way):
    A = {}
    def chk(n, ok, v): A[n] = {'ok': bool(ok), 'value': v}
    bpy.context.view_layer.update(); W = [o for o in ours() if o.type == 'MESH'] + [o for o in bpy.data.objects if o.name.startswith(PFX) and o.type == 'MESH']
    slots = {(o.name, m.name if m else None) for o in W for m in o.data.materials}
    bad = [s for s in slots if s[1] in BANNED or s[1] is None]; chk('no_sage_or_terrazzo_left', not bad, bad)
    bad = [s for s in slots if s[1] in ('Antique brass', 'Decor brass aged')]; chk('one_brass', not bad, bad)
    wood = [s for s in slots if s[1] and ('oak' in s[1].lower() or 'walnut' in s[1].lower() or 'teak' in s[1].lower())]; y = {n: _bb(ob(n)) for n, _ in wood}
    out = [n for n, (lo, hi) in y.items() if lo[1] < NF + 0.0195]; chk('oak_only_behind_closed_leaves', not out, out or f'{len(y)} oak objects, all behind the larder leaves')
    rot = [f'{n} leaf {t}' for n in LEAVES for t in ('lower', 'upper') if abs(ob(f'{SC}{n} leaf {t}').matrix_world.to_euler().z) > 1e-4]; chk('larder_leaves_closed', not rot, rot)
    fp1 = fingerprint(); mine = {o.name for o in ours()}
    ch = [k for k in fp0 if k not in mine and not k.startswith(PFX) and fp0[k] != fp1.get(k)]; new = [k for k in fp1 if k not in fp0 and not k.startswith(PFX)]; chk('everything_else_unchanged', not ch and not new, {'changed': ch[:8], 'new': new[:8], 'compared': len(fp0) - len(mine)})
    mv = [k for k in mine if fp0[k][1] != fp1[k][1] or fp0[k][4] != fp1[k][4]]; chk('nothing_moved', not mv, mv)
    sig = {n: _sig_mat(bpy.data.materials[n]) for n in SHARED if n in bpy.data.materials}; chk('shared_materials_unedited', sig == sig0, sig)
    # the run envelopes are the old ones; only the cornices, pilasters and pulls may differ
    env = {}
    for o in W:
        n = o.get('v9wk_mesh')
        if not n: continue
        cur = o.data; lo, hi = _bb(o); o.data = bpy.data.meshes[n]; l0, h0 = _bb(o); o.data = cur; d = float(max(np.abs(lo - l0).max(), np.abs(hi - h0).max()))
        if d > 0.0015: env[o.name] = {'old': [round(float(v), 3) for v in (*l0, *h0)], 'new': [round(float(v), 3) for v in (*lo, *hi)]}
    okn = lambda n: n.endswith('.bronze') or n.startswith(PD) or n in (SC + 'N larder wall.sage', SC + 'uppers.sage', SC + 'uppers.sage_in', SC + 'uppers.pane'); chk('outlines_kept', all(okn(n) for n in env), env)
    lo = np.min([_bb(o)[0] for o in W if o.name.startswith((SC, PFX))], 0); hi = np.max([_bb(o)[1] for o in W if o.name.startswith((SC, PFX))], 0)
    chk('inside_room', lo[0] > WX0 - 0.0015 and hi[0] < WX1 + 0.0015 and lo[1] > WY0 - 0.0015 and hi[1] < WY1 + 0.0015 and hi[2] < CZ + 0.002, [round(float(v), 4) for v in (*lo, *hi)])
    s = min(_bb(o)[0][1] for o in W if ' leaf ' in o.name) - max(_bb(o)[1][1] for o in W if o.name.startswith((SC + 'S run', SC + 'dishwasher'))); chk('aisle_between_pulls', s >= 1.05, round(float(s), 3))
    sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get(); hits = []
    for z in (0.3, 1.0, 1.9):
        for y_ in (5.80, 6.25, 6.70):
            h = sc.ray_cast(dg, Vector((-3.2, y_, z)), Vector((-1, 0, 0)), distance=1.5)
            if h[0]: hits.append((y_, z, h[4].name))
    chk('opening_clear', not hits, hits); z = float(_bb(ob(PD + ' shade'))[0][2]); chk('pendant_headroom', z >= 2.09, round(z, 3))
    lt = {o.name: o.data.temperature for o in bpy.data.objects if o.type == 'LIGHT' and (o.name.startswith(PFX) or o in ours())}; chk('lights_2700K', all(abs(v - 2700) < 1 for v in lt.values()), lt)
    live = {k: bpy.data.materials.get(KN.PFX + M[k].name[len(PFX):]) for k in ('bank', 'marble', 'tile', 'brass', 'plinth')}; diff = [k for k, m in live.items() if m and _sig_mat(m) != _sig_mat(M[k])]
    chk('same_as_main_kitchen_materials', not diff, diff or {k: (m.name if m else 'main kitchen not applied') for k, m in live.items()})
    pw = bpy.context.scene.get('v9_kitchen_applied'); chk('same_colourway_as_main_kitchen', pw in (None, way), (pw, way))
    return A

# ================================================================================================ apply
def apply(way=None, save_log=True, strict=True):
    way = (way or bpy.context.scene.get('v9_kitchen_applied') or os.environ.get('KIT_COLOUR', 'C')).upper(); assert way in KN.COLOUR
    LOG.clear(); LOG.update({'package': 'v9_wetkitchen', 'colourway': way, 'geometry': [], 'repainted': [], 'created': [], 'lights': [], 'asserts': {}})
    revert(); fp0 = fingerprint(); sig0 = {n: _sig_mat(bpy.data.materials[n]) for n in SHARED if n in bpy.data.materials}; np0 = len(KN.PARTS)
    M = materials(way)
    try: south(M); north(M); repaint(M); lights(M)
    finally: del KN.PARTS[np0:]
    LOG['asserts'] = checks(fp0, sig0, M, way); _purge(); bpy.context.scene['v9_wetkitchen_applied'] = way
    LOG['summary'] = {k: v['ok'] for k, v in LOG['asserts'].items()}
    if save_log: json.dump(LOG, open(LOGF, 'w'), indent=1, default=str)
    log('colourway', way, '| repainted', len(LOG['repainted']), '| checks', json.dumps(LOG['summary'])); bad = {k: v['value'] for k, v in LOG['asserts'].items() if not v['ok']}
    if bad: log('FAILED', json.dumps(bad, default=str)[:4000])
    if strict: assert not bad, 'v9_wetkitchen checks failed: ' + ', '.join(bad)
    return LOG

def selftest(way=None, strict=True):
    """apply twice (second run must change nothing), then revert (must give the first state back), then apply again"""
    revert(); f0 = fingerprint(); apply(way, False, strict); f1 = fingerprint(); n1 = (len(bpy.data.meshes), len(bpy.data.materials), len(bpy.data.images)); apply(way, False, strict); f2 = fingerprint(); n2 = (len(bpy.data.meshes), len(bpy.data.materials), len(bpy.data.images))
    revert(); f3 = fingerprint(); L = apply(way, False, strict)
    for k, a, b in (('second_apply_is_a_no_op', f1, f2), ('revert_restores_the_original', f0, f3)):
        df = [q for q in set(a) | set(b) if a.get(q) != b.get(q)]; L['asserts'][k] = {'ok': not df and n1 == n2, 'value': {'diff': df[:10], 'datablocks': (n1, n2)}}; L['summary'][k] = L['asserts'][k]['ok']
    json.dump(L, open(LOGF, 'w'), indent=1, default=str); log('SELFTEST', json.dumps(L['summary'])); assert not strict or all(L['summary'].values()), {k: L['asserts'][k] for k, v in L['summary'].items() if not v}
    return L

if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]; nosave = '--nosave' in sys.argv
    if len(args) > 1 and (os.path.abspath(args[0]) == os.path.abspath(args[1]) or (os.path.exists(args[1]) and os.path.samefile(args[0], args[1]))): sys.exit('refusing to overwrite the input blend')
    bpy.ops.wm.open_mainfile(filepath=args[0])
    if 'v9_kitchen_applied' not in bpy.context.scene: KN.apply(save_log=False)
    selftest()
    if not nosave and len(args) > 1: bpy.ops.wm.save_as_mainfile(filepath=args[1], compress=True); print('SAVED', args[1])
