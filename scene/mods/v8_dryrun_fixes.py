"""v8 DRY-RUN FIXES: the scene (geometry / material / light) fixes confirmed by the dry-run audit of the collected frames and panos (5 Dec)

    import v8_dryrun_fixes as DF; DF.apply()                     # on the open FINAL blend (after v8_doors_open); run it LAST
    python3 v8_dryrun_fixes.py in.blend out.blend                # CLI (never overwrites in.blend)

One finding id per fix (ids from the dry-run report).  Only scene data changes here: camera-path, pano-position, render-setting and
grade items are NOT in this module (see the .json 'not_here' list).
Rules kept: the brief (no timber ceiling features, white lime plaster, 2700 K, antique brass #c0a066, teak joinery, no new wall recess,
Bath 2 / Powder leaves open); nothing is deleted from the scene - an object is at most render-hidden; every object created is named
'v8_dry ...' (collection 'v8_dry', prop v8_dry_built) and rebuilt on every run; every edited object keeps its ORIGINAL state in the
custom property 'v8_dry_orig' (written on the first run only), and the edit is recomputed from that original, so a second apply() is a
no-op (asserted).  Checks are asserted and logged to mods/v8_dryrun_fixes.json; nothing else in the scene may change (asserted).
FLAGS (owner decisions): MASTER_FAN_BRASS (PM-02 / B3: the brief's only timber-ceiling exception is the living-room fan, which is the
Family Lounge fan; the master fan blades go antique brass) and NIGHTSTAND_CANE (PM-10 / B7: restore the cane fronts the A2 module removed;
off until the client confirms), BED3_RELIGHT (P7: off, only when Bedroom 3 is re-rendered anyway)."""
import bpy, bmesh, math, os, sys, json
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path: sys.path.insert(0, _HERE)

PFX, COLL = 'v8_dry ', 'v8_dry'
BUILT, ORIG = 'v8_dry_built', 'v8_dry_orig'
LOGF = os.path.join(_HERE, 'v8_dryrun_fixes.json')
FLAGS = dict(MASTER_FAN_BRASS=False, NIGHTSTAND_CANE=False, BED3_RELIGHT=False)
LOG = {}
TOUCHED = set()          # names of pre-existing objects this module edits (excluded from the nothing-else-changed check)


def log(*a): print('[v8_dryrun_fixes]', *a, flush=True)


def note(fid, msg):
    LOG['fixes'].setdefault(fid, {'done': [], 'checks': {}})['done'].append(msg)


def check(fid, name, ok, value):
    LOG['fixes'].setdefault(fid, {'done': [], 'checks': {}})['checks'][name] = dict(ok=bool(ok), value=value)


# ------------------------------------------------------------------------------------------------ helpers
def O(name, required=True):
    o = bpy.data.objects.get(name)
    assert o or not required, f'missing object {name!r}'
    return o


def _coll():
    c = bpy.data.collections.get(COLL)
    if not c:
        c = bpy.data.collections.new(COLL); bpy.context.scene.collection.children.link(c)
    return c


def own(o):
    for u in list(o.users_collection): u.objects.unlink(o)
    _coll().objects.link(o); o[BUILT] = 1; LOG['created'].append(o.name); return o


def clear():
    n = 0
    for o in list(bpy.data.objects):
        if o.get(BUILT):
            me = o.data if o.type == 'MESH' else None
            bpy.data.objects.remove(o, do_unlink=True); n += 1
            if me is not None and me.users == 0: bpy.data.meshes.remove(me)
    for L in list(bpy.data.lights):
        if L.users == 0 and L.name.startswith(PFX): bpy.data.lights.remove(L)
    return n


def wbb(o):
    P = np.array([list(o.matrix_world @ Vector(c)) for c in o.bound_box]); return P.min(0), P.max(0)


def orig(o, key, cur):
    """original value of `key` on object o (stored on the first run, JSON)"""
    d = json.loads(o.get(ORIG, '{}'))
    if key not in d:
        d[key] = cur; o[ORIG] = json.dumps(d)
    TOUCHED.add(o.name)
    return d[key]


def _mat_list(M): return [v for r in M for v in r]
def _list_mat(L): return Matrix([L[i * 4:(i + 1) * 4] for i in range(4)])


def move_world(o, delta=(0, 0, 0), rot_z_about=None):
    """o.matrix_world = T(delta) @ [Rz(a) about p] @ ORIGINAL matrix_world  (idempotent)"""
    M0 = _list_mat(orig(o, 'matrix_world', _mat_list(o.matrix_world)))
    T = Matrix.Translation(Vector(delta))
    if rot_z_about:
        a, p = rot_z_about; p = Vector((p[0], p[1], 0))
        T = T @ Matrix.Translation(p) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Translation(-p)
    o.matrix_world = T @ M0
    return o


def set_slot(o, i, m):
    """object-level material override of slot i (keeps the shared mesh untouched); original recorded"""
    sl = o.material_slots[i]
    orig(o, f'slot{i}', [sl.link, sl.material.name if sl.material else None])
    if sl.link != 'OBJECT': sl.link = 'OBJECT'
    if sl.material != m: sl.material = m


def set_energy(L, value):
    orig(L, 'energy', L.data.energy)
    if L.data.users > 1: L.data = L.data.copy()
    L.data.energy = value


def hide_render(o, flag=True):
    orig(o, 'hide_render', o.hide_render); o.hide_render = flag


def mat_copy(src, name):
    m = bpy.data.materials.get(name)
    if m: return m
    m = src.copy(); m.name = name; return m


def principled(m): return next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')


def srgb(h):
    h = h.lstrip('#'); v = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in v)


def plain_mat(name, hexc, rough=0.6, **kw):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; p = principled(m)
    p.inputs['Base Color'].default_value = (*srgb(hexc), 1); p.inputs['Roughness'].default_value = rough
    for k, v in kw.items():
        k = k.replace('_', ' ')
        p.inputs[k].default_value = (*srgb(v), 1) if 'Color' in k and isinstance(v, str) else v
    return m


def box_obj(name, lo, hi, m, parent=None):
    lo, hi = Vector(lo), Vector(hi); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=hi - lo, verts=bm.verts); bmesh.ops.translate(bm, vec=(lo + hi) / 2, verts=bm.verts)
    me = bpy.data.meshes.new(PFX + name); bm.to_mesh(me); bm.free(); me.materials.append(m)
    o = bpy.data.objects.new(PFX + name, me); own(o)
    if parent is not None:
        o.parent = parent; o.matrix_parent_inverse = parent.matrix_world.inverted()
    return o


def point_light(name, loc, energy, radius=0.03, kelvin=2700):
    L = bpy.data.lights.new(PFX + name, 'POINT'); L.energy = energy; L.shadow_soft_size = radius
    try: L.use_temperature = True; L.temperature = kelvin
    except Exception: L.color = (1.0, 0.78, 0.56)
    o = bpy.data.objects.new(PFX + name, L); o.location = loc; own(o); return o


def bvh_world(o):
    dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); me = oe.to_mesh()
    V = [o.matrix_world @ v.co for v in me.vertices]; F = [tuple(p.vertices) for p in me.polygons]; oe.to_mesh_clear()
    return BVHTree.FromPolygons(V, F, all_triangles=False, epsilon=0.0), V


def overlaps(o, names):
    b, _ = bvh_world(o); out = []
    for n in names:
        q = bpy.data.objects.get(n)
        if q is None or q.type != 'MESH': continue
        if b.overlap(bvh_world(q)[0]): out.append(n)
    return out


def snapshot():
    S = {}
    for o in bpy.data.objects:
        S[o.name] = (tuple(round(v, 6) for r in o.matrix_world for v in r), o.hide_render, o.parent.name if o.parent else None,
                     o.data.name if o.data else None, tuple(s.material.name if s.material else '' for s in getattr(o, 'material_slots', [])),
                     round(o.data.energy, 4) if o.type == 'LIGHT' else None)
    S['__counts__'] = (len(bpy.data.objects), len(bpy.data.meshes), len(bpy.data.lights))
    return S


# ================================================================================================ fixes
#   each fix: def f_xxx(): ... ; registered in FIXES with its finding ids
FIXES = []
def fix(*ids):
    def deco(f): FIXES.append((ids, f)); return f
    return deco


# ------------------------------------------------------------------------------------------------ V0-03 / V1698-01 / PF-03: close the entry leaf
ENTRY = 'v8_wallfix Door Foyer – outside'
@fix('V0-03', 'V1698-01', 'PF-03')
def f_entry_closed():
    """The Chettinad main door (doors.make_door(entry=True)) is built standing OPEN at 90 deg, parked along the foyer north wall, and
    shows the unbuilt exterior (sky / river / bare slab).  The leaf and its brass hardware are turned back about the hinge-pin axis
    (common centre of the three butt hinges) into the opening: leaf face flush with the lining face on the swing side (= the foyer
    face, where the rebate is), latch edge in the rebate.  Hinges / lining / threshold stay (they are the fixed frame)."""
    fid = 'V0-03'
    R = O(ENTRY); leaf = O(ENTRY + ' leaf'); brass = O(ENTRY + ' brass'); lin = O(ENTRY + ' lining')
    hs = [O(ENTRY + f' hinge {i}') for i in (1, 2, 3)]
    pins = []
    for h in hs:
        lo, hi = wbb(h); pins.append(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2))
    pins = np.array(pins); assert np.ptp(pins, axis=0).max() < 1e-3, f'entry hinges not coaxial {pins}'
    pin = pins.mean(0)
    llo, lhi = wbb(lin)
    # the opening runs along the axis where the lining is long; the wall is the short axis
    along = 1 if (lhi[1] - llo[1]) > (lhi[0] - llo[0]) else 0; across = 1 - along
    oc = (llo[along] + lhi[along]) / 2
    best = None
    for a in (math.pi / 2, -math.pi / 2):
        for o in (leaf, brass): move_world(o, (0, 0, 0), (a, pin))
        bpy.context.view_layer.update(); lo, hi = wbb(leaf)
        d = abs((lo[along] + hi[along]) / 2 - oc)
        if best is None or d < best[0]: best = (d, a)
    a = best[1]
    for o in (leaf, brass): move_world(o, (0, 0, 0), (a, pin))
    bpy.context.view_layer.update(); lo, hi = wbb(leaf)
    # flush: the leaf's room face on the lining's room face (the swing side = the side the pin is on)
    side_lo = abs(pin[across] - llo[across]) < abs(pin[across] - lhi[across])
    face = llo[across] if side_lo else lhi[across]
    shift = (face - lo[across]) if side_lo else (face - hi[across])
    dv = [0.0, 0.0, 0.0]; dv[across] = shift
    for o in (leaf, brass): move_world(o, tuple(dv), (a, pin))
    bpy.context.view_layer.update(); lo, hi = wbb(leaf)
    note(fid, f'entry leaf + brass turned {math.degrees(a):+.1f} deg about the hinge pin ({pin[0]:.4f}, {pin[1]:.4f}), '
              f'then {shift * 1000:+.1f} mm across the wall to sit flush in the rebate; leaf now '
              f'{"xy"[along]} {lo[along]:.3f}..{hi[along]:.3f}, {"xy"[across]} {lo[across]:.3f}..{hi[across]:.3f}')
    inside = lo[along] >= llo[along] - 1e-4 and hi[along] <= lhi[along] + 1e-4
    check(fid, 'leaf_within_opening', inside, [round(float(lo[along]), 4), round(float(hi[along]), 4), round(float(llo[along]), 4), round(float(lhi[along]), 4)])
    cover = (hi[along] - lo[along]) / (lhi[along] - llo[along])
    check(fid, 'leaf_covers_opening>=0.9', cover >= 0.9, round(float(cover), 3))
    check(fid, 'leaf_in_wall_band', llo[across] - 0.02 <= lo[across] and hi[across] <= lhi[across] + 0.02,
          [round(float(lo[across]), 4), round(float(hi[across]), 4)])
    ov = overlaps(leaf, ['Walls'])
    check(fid, 'leaf_no_overlap(walls)', not ov, ov)
    note(fid, f'leaf touches (rebate / hinge knuckles, as any closed leaf): {overlaps(leaf, [lin.name] + [h.name for h in hs])}')


# ------------------------------------------------------------------------------------------------ PM-02 / B3: master fan blades (flag)
@fix('PM-02', 'B3')
def f_master_fan():
    fid = 'PM-02'
    if not FLAGS['MASTER_FAN_BRASS']:
        note(fid, 'skipped: MASTER_FAN_BRASS = False (owner kept the teak blades)'); return
    brass = bpy.data.materials.get('Antique brass'); assert brass, 'material Antique brass missing'
    n = 0
    for i in range(3):
        b = O(f'Master Bedroom – Ceiling fan blade{i}')
        for k, sl in enumerate(b.material_slots):
            cur = json.loads(b.get(ORIG, '{}')).get(f'slot{k}', [None, sl.material.name if sl.material else None])[1]
            if cur == 'Beam teak aged': set_slot(b, k, brass); n += 1
    note(fid, f'Master Bedroom ceiling fan blade0-2: Beam teak aged -> Antique brass #c0a066 ({n} slots); Family Lounge fan (the brief\'s kept fan) untouched')
    bad = [s.material.name for i in range(3) for s in O(f'Master Bedroom – Ceiling fan blade{i}').material_slots if s.material and 'teak' in s.material.name.lower()]
    check(fid, 'no_teak_on_master_fan', not bad, bad)
    fam = [s.material.name for i in range(3) for s in O(f'Family Lounge – Ceiling fan blade{i}').material_slots]
    check(fid, 'family_fan_unchanged', all(m == 'Beam teak aged' for m in fam), fam)


# ------------------------------------------------------------------------------------------------ PM-10 / B7: master nightstand cane (flag)
@fix('PM-10', 'B7')
def f_nightstand_cane():
    fid = 'B7'
    if not FLAGS['NIGHTSTAND_CANE']:
        note(fid, 'skipped: NIGHTSTAND_CANE = False (needs the client: brief says cane ONLY on the master nightstands + chik blinds; '
                  'v8_master_walkin_a2 made them plain teak). Set True to restore cg_cane_d9b77e on the drawer-front slot.'); return
    cane = bpy.data.materials.get('cg_cane_d9b77e'); assert cane, 'cg_cane_d9b77e missing'
    for s in 'EW':
        o = O(f'Master Bedroom – Nightstand {s} mesh')
        # the A2 swap put teak veneer in BOTH wood slots (0 body, 2 = the former cane drawer panels)
        set_slot(o, 2, cane)
    note(fid, 'Master Bedroom Nightstand E/W mesh: slot 2 (drawer-front panels) -> cg_cane_d9b77e')


# ------------------------------------------------------------------------------------------------ B6: dining pendants read switched off
# ------------------------------------------------------------------------------------------------ V1698-09: sideboard lamps dimmed for the old teal wall
# DISABLED by coordinator (critic: no visible gain)
#@fix('V1698-09')
def f_sideboard_lamps():
    fid = 'V1698-09'
    for nm in ('Lamp 7', 'Lamp 8'):
        L = O(nm); assert L.type == 'LIGHT'
        e0 = orig(L, 'energy', L.data.energy)
        set_energy(L, SIDEBOARD_W)
        note(fid, f'{nm} (Dining – Table lamp #43/#44 on the sideboard): {e0:.2f} W -> {SIDEBOARD_W} W (the dimming for the dark teal wall undone; '
                  'the other table lamps run 18 W)')
    check(fid, 'energies', all(abs(O(n).data.energy - SIDEBOARD_W) < 1e-6 for n in ('Lamp 7', 'Lamp 8')), SIDEBOARD_W)
SIDEBOARD_W = 12.0


# ------------------------------------------------------------------------------------------------ PF-05: foyer lantern seen from below
@fix('PF-05')
def f_foyer_lantern():
    """the hexagonal lantern 'Foyer – Pendant lamp #10' has a solid antique-brass 'bottom' plate: from the pano camera right below it reads
    as a dark brown box.  The plate gets the lantern's own frosted glass (the 2700 K globe bulb inside now shows through as a glow);
    the brass ring around it stays.  Light objects unchanged."""
    fid = 'PF-05'
    b = O('Foyer – Pendant lamp #10 bottom'); g = bpy.data.materials.get('v8_lighting lantern frosted glass'); assert g
    for i, sl in enumerate(b.material_slots): set_slot(b, i, g)
    note(fid, "'Foyer – Pendant lamp #10 bottom': v8_lighting antique brass -> v8_lighting lantern frosted glass (opal underside)")
    check(fid, 'bottom_frosted', all(s.material == g for s in b.material_slots), [s.material.name for s in b.material_slots])


# ------------------------------------------------------------------------------------------------ bath3-underexposed + bath3-ceiling-light-pool
@fix('bath3-underexposed', 'bath3-ceiling-light-pool')
def f_bath3_light():
    fid = 'bath3-underexposed'
    for i in (0, 1):
        L = O(f'Bathroom 3 – downlight {i} spot'); e0 = orig(L, 'energy', L.data.energy)
        set_energy(L, round(e0 * 1.6, 3))
        note(fid, f'Bathroom 3 downlight {i}: {e0:.2f} -> {e0 * 1.6:.2f} W (x1.6, about +0.7 EV); wall washer unchanged')
    fid2 = 'bath3-ceiling-light-pool'
    for i in (0, 1):
        L = O(f'v8_baths Bathroom 3 – cylinder sconce {i} uplight'); e0 = orig(L, 'energy', L.data.energy)
        s0 = orig(L, 'shadow_soft_size', L.data.shadow_soft_size)
        set_energy(L, round(e0 * 0.6, 3)); L.data.shadow_soft_size = 0.07
        if L.data.type == 'SPOT':
            b0 = orig(L, 'spot_blend', L.data.spot_blend); L.data.spot_blend = 1.0
        note(fid2, f'Bathroom 3 sconce {i} uplight: {e0:.2f} -> {e0 * 0.6:.2f} W, radius {s0:.3f} -> 0.07 m, spot blend 1.0 (soft-edged pool)')


# ------------------------------------------------------------------------------------------------ B4: Bath 1 (the nursery en-suite) soft goods off pink
def hue_shift_copy(src, name, hue, sat=1.0, val=1.0):
    """copy of `src` with a Hue/Saturation node in front of the Principled Base Color (hue: node value, 0.5 = unchanged)"""
    m = bpy.data.materials.get(name)
    if m: return m
    m = src.copy(); m.name = name; nt = m.node_tree; p = principled(m); bc = p.inputs['Base Color']
    hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.name = 'v8_dry hue'
    hs.inputs['Hue'].default_value = hue; hs.inputs['Saturation'].default_value = sat; hs.inputs['Value'].default_value = val
    if bc.links:
        frm = bc.links[0].from_socket; nt.links.remove(bc.links[0]); nt.links.new(frm, hs.inputs['Color'])
    else:
        hs.inputs['Color'].default_value = bc.default_value
    nt.links.new(hs.outputs['Color'], bc)
    return m

B1_PINK = {   # material -> (hue node value, saturation): rani pink / magenta (hue ~330 deg) -> sage (~100 deg) / ochre
    'v8_baths 1 towel pink s': (0.86, 0.55), 'v8_baths 1 mat bagru': (0.86, 0.6), 'v8_baths 1 hand towel dabu': (0.86, 0.6),
    'v8_baths rani pink glass': (0.86, 0.5)}
@fix('B4')
def f_bath1_pink():
    fid = 'B4'; n = 0
    for o in bpy.data.objects:
        if o.type != 'MESH' or not (o.name.startswith('Bathroom 1 –') or o.name.startswith('v8_baths Bathroom 1 –')): continue
        for i, sl in enumerate(o.material_slots):
            cur = json.loads(o.get(ORIG, '{}')).get(f'slot{i}', [None, sl.material.name if sl.material else None])[1]
            if cur in B1_PINK:
                h, s = B1_PINK[cur]; m = hue_shift_copy(bpy.data.materials[cur], PFX + cur + ' (sage)', h, s)
                set_slot(o, i, m); n += 1; note(fid, f'{o.name} slot {i}: {cur} -> {m.name}')
    check(fid, 'slots_recoloured>=4', n >= 4, n)


def _bulb_centre(o, matname):
    """world centroid of the vertices of the faces in material `matname` (the emissive bulb inside a lamp mesh)"""
    mi = [i for i, s in enumerate(o.material_slots) if s.material and s.material.name == matname]
    assert mi, f'{o.name}: no {matname} slot'
    vs = {v for p in o.data.polygons if p.material_index in mi for v in p.vertices}
    P = np.array([list(o.matrix_world @ o.data.vertices[v].co) for v in vs]); return Vector(P.mean(0))


# ------------------------------------------------------------------------------------------------ V0-07: Bedroom 3 desk lamp is off
@fix('V0-07')
def f_bed3_desk_lamp():
    """'v8_decor Bedroom 3 indigo ceramic desk lamp' (the blue-base lamp seen through the Living - Bed 3 door) has an emissive bulb but
    no light: a 2700 K 10 W point (the scene's table lamps run 12-18 W) at the bulb centre, radius 2.5 cm (inside the khadi drum)."""
    fid = 'V0-07'; lamp = O('v8_decor Bedroom 3 indigo ceramic desk lamp')
    c = _bulb_centre(lamp, 'v8_decor bulb 2700K'); L = point_light('Bedroom 3 indigo desk lamp light', c, 10.0, 0.025)
    lo, hi = wbb(lamp)
    check(fid, 'light_inside_lamp', (np.array(c) > lo).all() and (np.array(c) < hi).all(), [round(v, 3) for v in c])
    note(fid, f'{L.name}: POINT 10 W 2700 K at {tuple(round(v, 3) for v in c)}')


# ------------------------------------------------------------------------------------------------ P7 (flag): Bedroom 3 light level
@fix('P7')
def f_bed3_relight():
    fid = 'P7'
    if not FLAGS['BED3_RELIGHT']:
        note(fid, 'skipped: BED3_RELIGHT = False (upgrade only; costs every Bedroom 3 frame + all bed3 bands)'); return
    L = O('Bedroom 3 – Light'); e0 = orig(L, 'energy', L.data.energy); set_energy(L, e0 * 2.0)
    for s in 'NS':
        lamp = O(f'v8_decor Bedroom 3 brass candlestick lamp {s}')
        point_light(f'Bedroom 3 candlestick lamp {s} light', _bulb_centre(lamp, 'v8_decor bulb 2700K'), 12.0, 0.025)
    note(fid, f'Bedroom 3 – Light {e0:.0f} -> {e0 * 2:.0f} W (+1 stop); 12 W 2700 K points in both candlestick lamps')


# ------------------------------------------------------------------------------------------------ V1415-06: niche cabinet glass reads milky
@fix('V1415-06')
def f_niche_glass():
    fid = 'V1415-06'; o = O('v8_diningwall cabinet door glass')
    src = bpy.data.materials['v8_diningwall cabinet glass']; m = bpy.data.materials.get(PFX + 'low-reflection cabinet glass')
    if m is None:
        m = src.copy(); m.name = PFX + 'low-reflection cabinet glass'; p = principled(m)
        if 'Specular IOR Level' in p.inputs: p.inputs['Specular IOR Level'].default_value = 0.15
        p.inputs['IOR'].default_value = 1.2; p.inputs['Roughness'].default_value = 0.0
    for i in range(len(o.material_slots)): set_slot(o, i, m)
    note(fid, f'{o.name}: {src.name} -> {m.name} (IOR 1.2, specular level 0.15: clear low-iron look, sky reflection about 1/3)')


# ------------------------------------------------------------------------------------------------ V283-02 / V566-07 / P4-B5 / V0-05: black squares on teak
def bump_copy(src, uv_to_object=False):
    """copy of a teak material whose TANGENT-space Normal Map is replaced by a Bump node fed by the diffuse image (luminance):
    the original normal maps need UV tangents, and on meshes with no UV layer (or zero-area UV faces at mitres / bevel corners) the
    tangent is undefined -> the shading normal flips away from the camera -> pure black squares.  uv_to_object: the image textures are
    also re-fed from Object coordinates with BOX projection (blend 0.15, as 'Master teak') - for meshes that have no UV layer at all."""
    name = PFX + src.name + ' (bump)'
    m = bpy.data.materials.get(name)
    if m: return m
    m = src.copy(); m.name = name; nt = m.node_tree
    diff = next(n for n in nt.nodes if n.type == 'TEX_IMAGE' and n.image and 'diff' in n.image.name.lower())
    nms = [n for n in nt.nodes if n.type == 'NORMAL_MAP']; assert nms, f'{src.name}: no Normal Map node'
    for nm in nms:
        outs = [l.to_socket for l in nm.outputs['Normal'].links]
        bw = nt.nodes.new('ShaderNodeRGBToBW'); bw.name = 'v8_dry height'
        nt.links.new(diff.outputs['Color'], bw.inputs['Color'])
        b = nt.nodes.new('ShaderNodeBump'); b.name = 'v8_dry bump'
        b.inputs['Strength'].default_value = 0.15; b.inputs['Distance'].default_value = 0.0005
        nt.links.new(bw.outputs[0], b.inputs['Height'])
        for s in outs: nt.links.new(b.outputs['Normal'], s)
        nt.nodes.remove(nm)
    if uv_to_object:
        for tc in [n for n in nt.nodes if n.type == 'TEX_COORD']:
            for l in list(tc.outputs['UV'].links):
                to = l.to_socket; nt.links.remove(l); nt.links.new(tc.outputs['Object'], to)
        for n in nt.nodes:
            if n.type == 'TEX_IMAGE': n.projection = 'BOX'; n.projection_blend = 0.15
        # the per-door tint multiply reads a mesh colour attribute that these meshes do not have (-> 0 -> black base colour)
        for n in nt.nodes:
            if n.type == 'MIX' and any(i.is_linked and i.links[0].from_node.type == 'ATTRIBUTE' for i in n.inputs):
                n.inputs[0].default_value = 0.0; m['v8_dry_attr_mix_off'] = n.name
    return m

TEAK_NOUV = {   # object -> uv_to_object : no UV layer, tangent-space normal-mapped teak -> (bump) copy
    'v8_baths Bathroom 2 – door casing E': True,          # P4 / B5 Bath 2 black strip: no UV and no tint attribute -> Object/BOX, tint off
    'v8_baths Bathroom 2 – door casing head': True,
    'v8_baths Bathroom 2 – door casing W': True,
    'v8_decor Foyer carved teak jharokha mirror': False,   # V0-05 black spots on the carving (frame 4: 30 black px -> 0)
    'v8_decor Deck carved teak chowki': False,             # same material, same mesh kit, no UV layer
}
TEAK_NM = ('Door teak', 'v8_decor old teak r5')
@fix('P4', 'B5', 'V0-05')
def f_teak_tangent():
    fid = 'V0-05'; n = 0
    for on, u2o in TEAK_NOUV.items():
        o = O(on); assert len(o.data.uv_layers) == 0, f'{on} has a UV layer now'
        if u2o:
            an = [n.attribute_name for n in bpy.data.materials['Door teak'].node_tree.nodes if n.type == 'ATTRIBUTE']
            check(fid, f'{on[-14:]}: no colour attribute {an}', all(a not in o.data.attributes for a in an), [a for a in an if a in o.data.attributes])
        for i, sl in enumerate(o.material_slots):
            cur = json.loads(o.get(ORIG, '{}')).get(f'slot{i}', [None, sl.material.name if sl.material else None])[1]
            if cur in TEAK_NM:
                m = bump_copy(bpy.data.materials[cur], uv_to_object=u2o and cur == 'Door teak')
                set_slot(o, i, m); n += 1; note(fid, f'{on} slot {i}: {cur} -> {m.name}')
    left = [(on, s.material.name) for on in TEAK_NOUV for s in O(on).material_slots if s.material and
            any(nd.type == 'NORMAL_MAP' and nd.space == 'TANGENT' for nd in s.material.node_tree.nodes)]
    check(fid, 'no_tangent_normal_map_left_on_listed_objects', not left, left)
    check(fid, 'slots_swapped>=5', n >= 5, n)


def _coplanar_pairs(me, tol=2e-5):
    """pairs of axis-aligned faces of `me` lying in the same plane, facing the same way and overlapping (> 0.1 mm both ways)"""
    F = []
    for p in me.polygons:
        ax = max(range(3), key=lambda k: abs(p.normal[k]))
        if abs(p.normal[ax]) < 0.999: continue
        P = np.array([list(me.vertices[v].co) for v in p.vertices]); F.append((ax, np.sign(p.normal[ax]), P[:, ax].mean(), P.min(0), P.max(0)))
    out = 0
    for i in range(len(F)):
        for j in range(i + 1, len(F)):
            a, b = F[i], F[j]
            if a[0] != b[0] or a[1] != b[1] or abs(a[2] - b[2]) > tol: continue
            o = [k for k in range(3) if k != a[0]]
            if all(min(a[4][k], b[4][k]) - max(a[3][k], b[3][k]) > 1e-4 for k in o): out += 1
    return out


def shrink_islands(me, base=4e-5):
    """loose part k shrunk about its own bbox centre by (k+1) x 0.04 mm per side (unique per part), so touching parts no longer share
    coincident coplanar faces (coincident faces shadow each other in Cycles -> pure-black patches)"""
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); seen = set(); k = 0
    for f in bm.faces:
        if f.index in seen: continue
        st, isl = [f], set()
        while st:
            g = st.pop()
            if g.index in isl: continue
            isl.add(g.index); st.extend(h for e in g.edges for h in e.link_faces if h.index not in isl)
        seen |= isl; vs = {v for i in isl for v in bm.faces[i].verts}
        P = np.array([list(v.co) for v in vs]); c = (P.min(0) + P.max(0)) / 2; sz = P.max(0) - P.min(0); d = base * (1 + k)
        sc = np.where(sz > 4 * d, (sz - 2 * d) / np.maximum(sz, 1e-9), 1.0)
        for v in vs: v.co = Vector(c + (np.array(v.co) - c) * sc)
        k += 1
    bm.to_mesh(me); bm.free(); return k


HEADBOARD = 'v8_wallfix Master Bedroom – teak and cane headboard panel'
@fix('V283-02')
def f_headboard_corners():
    """the master headboard frame is one mesh of 16 touching boxes (rails, stiles, corner blocks, cap); at the top corner blocks two
    parts share coincident coplanar faces, which shadow each other in Cycles -> the pure-black squares (frame 510).  On a private copy
    of the mesh every loose part is shrunk 0.04-0.7 mm per side about its own centre (invisible), which separates the coincident faces.
    Verified: the corner block renders as teak.  (Not a texture / tangent problem: flat shading and a bump-only teak did not change it.)"""
    fid = 'V283-02'; o = O(HEADBOARD)
    me0 = bpy.data.meshes[orig(o, 'mesh', o.data.name)]; name = PFX + me0.name + ' (parts apart)'
    me = bpy.data.meshes.get(name)
    if me is None:
        me = me0.copy(); me.name = name; k = shrink_islands(me); note(fid, f'{o.name}: {k} loose parts shrunk 0.04 x (k+1) mm per side')
    if o.data != me: o.data = me
    c0, c1 = _coplanar_pairs(me0), _coplanar_pairs(me)
    note(fid, f'{o.name}: mesh -> {me.name}; coincident coplanar face pairs {c0} -> {c1}')
    check(fid, 'coincident_faces_removed', c0 > 0 and c1 == 0, [c0, c1])
    lo0 = np.array([list(v.co) for v in me0.vertices]); lo1 = np.array([list(v.co) for v in me.vertices])
    check(fid, 'max_vertex_move<1.2mm', float(np.abs(lo1 - lo0).max()) < 1.2e-3, round(float(np.abs(lo1 - lo0).max()) * 1000, 3))


# ------------------------------------------------------------------------------------------------ GARMENT (V283-05 / V566-05 / V566-11): navy garment by the walk-in entrance
GARMENTS = 'v8_walkin_a2d Master Walk-in – garments (WA, WB, EB)'
@fix('GARMENT')
def f_walkin_navy_garment():
    """the navy garment at the entrance end of the WA rail (world y -6.78..-6.69) hangs in shadow 0.55 m from the lens and reads as a
    black band at frames ~733-741.  Its faces (on a private mesh copy) go to an ochre copy of the same cloth material, which still
    reads as cloth in shadow.  Geometry, the other navy garments and the camera path are unchanged."""
    fid = 'GARMENT'; o = O(GARMENTS)
    me0 = bpy.data.meshes[orig(o, 'mesh', o.data.name)]; name = PFX + me0.name + ' (ochre end garment)'
    src = me0.materials[5]; ochre = mat_copy(src, PFX + src.name + ' ochre')
    b = principled(ochre); bc = b.inputs['Base Color']
    for l in list(bc.links): ochre.node_tree.links.remove(l)
    bc.default_value = (*srgb('#c9a25a'), 1.0)
    me = bpy.data.meshes.get(name)
    if me is None:
        me = me0.copy(); me.name = name; me.materials.append(ochre)
        slot = len(me.materials) - 1; mw = o.matrix_world; n = 0
        for f in me.polygons:
            if f.material_index != 5: continue
            y = (mw @ f.center).y
            if -6.80 < y < -6.68: f.material_index = slot; n += 1
        me.update(); note(fid, f'{o.name}: {n} navy faces at y -6.80..-6.68 -> {ochre.name}')
        check(fid, 'faces_recoloured', 900 < n < 1300, n)
    if o.data != me: o.data = me
    TOUCHED.add(o.name)


# ------------------------------------------------------------------------------------------------ V283-03: console end panels read as flat grey
# DISABLED by coordinator (critic: before/after identical)
#@fix('V283-03')
def f_console_ends():
    """'Family Lounge – Console #127 mesh': the whole carcass is in 'v8_family old teak X' (grain along X: noise scaled 2 in x, 38 in
    y/z).  On the two end panels (normals +-X) the grain runs straight into the face, so the noise averages to a flat grey-beige plane.
    The +-X faces of the X-grain slot go to the mesh's own 'v8_family old teak Z' slot (vertical grain on the ends), on a private copy of
    the mesh (original mesh kept, recorded)."""
    fid = 'V283-03'; o = O('Family Lounge – Console #127 mesh')
    me0 = bpy.data.meshes[orig(o, 'mesh', o.data.name)]
    name = PFX + me0.name + ' (end grain)'
    me = bpy.data.meshes.get(name)
    if me is None:
        me = me0.copy(); me.name = name
    if o.data != me: o.data = me
    sx = [i for i, s in enumerate(o.material_slots) if s.material and s.material.name == 'v8_family old teak X']
    sz = [i for i, s in enumerate(o.material_slots) if s.material and s.material.name == 'v8_family old teak Z']
    assert len(sx) == 1 and len(sz) == 1, f'console slots {[s.material.name if s.material else None for s in o.material_slots]}'
    n = 0
    for p0, p in zip(me0.polygons, me.polygons):
        mi = p0.material_index
        if mi == sx[0] and abs(p0.normal.x) > 0.9: mi = sz[0]; n += 1
        p.material_index = mi
    note(fid, f'{o.name}: mesh -> {me.name}; {n} end faces (|n.x|>0.9) X-grain -> Z-grain slot')
    check(fid, 'end_faces_swapped>=2', n >= 2, n)


# ------------------------------------------------------------------------------------------------ V849-02: black seam in the passage wall
SEAM_COL = 'v8_wallfix M6/M3z 250 RCC column beside the bed2 door, fam 1'
@fix('V849-02')
def f_passage_seam():
    """'Walls' ends at x = -3.569 with its two plaster faces (y -1.9125 passage side, y -2.0125 on the RCC column) and NO return face;
    'Passage arch wall' starts at x = -3.569 with a 12 mm bullnose on its passage corner.  Where the bullnose curls away from the
    Walls face a wedge opens into the hollow wall pocket and the camera sees the unlit column 10 cm behind: a full-height black line
    (frame ~1015).  A plaster filler block closes the end of the pocket (x -3.580..-3.5692, inside the 100 mm cavity, 0.2 mm clear of
    every face) - only its end face shows through the wedge, in the passage plaster."""
    fid = 'V849-02'; sc = bpy.context.scene
    col = O(SEAM_COL); aw = O('Passage arch wall'); W = O('Walls')
    clo, chi = wbb(col); alo, ahi = wbb(aw)
    assert abs(alo[0] + 3.569) < 1e-3 and abs(chi[1] + 2.013) < 1e-3 and abs(chi[0] + 3.569) < 1e-3, \
        f'passage pocket geometry changed: arch wall x0 {alo[0]:.4f}, column hi {chi[:2]}'
    def column_hits():
        dg = bpy.context.evaluated_depsgraph_get(); eye = Vector((-3.215, -1.144, 1.48)); n = 0; t = 0
        for zi in range(20, 280, 10):
            for xi in range(-3620, -3568, 2):
                tgt = Vector((xi / 1000, -2.0124, zi / 100)); d = tgt - eye
                ok, loc, nrm, idx, ob, M = sc.ray_cast(dg, eye, d.normalized(), distance=d.length + 0.01); t += 1
                if ok and ob.name == col.name: n += 1
        return n, t
    n0, t = column_hits()
    m = bpy.data.materials['Plaster Paint Passage & Linen']
    s = box_obj('passage pocket end filler', (-3.580, -2.0122, 0.001), (-3.5692, -1.9128, 2.899), m)
    bpy.context.view_layer.update()
    n, t = column_hits()
    note(fid, f'{s.name}: x -3.580..-3.5692, y -2.0122..-1.9128, z 0.001..2.899, {m.name}; column visible from the frame-1015 eye: {n0} -> {n} of {t} rays')
    check(fid, 'column_not_visible_through_seam', n == 0 and n0 > 0, [n0, n, t])
    ov = overlaps(s, [W.name, aw.name, col.name])
    check(fid, 'filler_no_overlap', not ov, ov)


# ------------------------------------------------------------------------------------------------ V1981-03: mulch patches through the deck
@fix('V1981-03')
def f_deck_mulch():
    """the 'v8_decor Deck mulch mound *' discs sit at deck level under the long planter beds and z-fight with the planter bases /
    deck boards -> dark brown patches along the planters.  Every deck mound whose footprint overlaps a planter bed is render-hidden."""
    fid = 'V1981-03'
    beds = [wbb(O(n)) for n in ('Deck & Terrace Garden – Planter bed', 'Deck & Terrace Garden – Planter bed 2')]
    hid = []
    for o in bpy.data.objects:
        if not o.name.startswith('v8_decor Deck mulch mound'): continue
        lo, hi = wbb(o)
        if any(lo[0] < bh[0] and hi[0] > bl[0] and lo[1] < bh[1] and hi[1] > bl[1] for bl, bh in beds):
            hide_render(o, True); hid.append(o.name)
    note(fid, f'render-hidden {len(hid)} deck mulch mounds under the planter beds: {hid}')
    check(fid, 'mounds_hidden>=4', len(hid) >= 4, len(hid))


# ------------------------------------------------------------------------------------------------ V1132-02: nursery door left ajar
B1D = 'v8_wallfix Door Bath 1 – Bed 1'
# DISABLED by coordinator (critic: film would hold ~4 s on a closed door (1321-1365))
#@fix('V1132-02')
def f_bath1_door_closed():
    """'v8_wallfix Door Bath 1 – Bed 1 leaf' (+ handle) stands ~20 deg ajar into the nursery: from the low camera the white relief wall
    of Bath 1 shows over and beside the leaf (the white patch).  Leaf + handle are turned back about the leaf origin (the v8_doors_open
    closed-pose rule: both carry the same local rot z); hinges / lining stay."""
    fid = 'V1132-02'; leaf = O(B1D + ' leaf'); hd = O(B1D + ' handle'); lin = O(B1D + ' lining')
    B0 = _list_mat(orig(leaf, 'matrix_basis', _mat_list(leaf.matrix_basis)))
    H0 = _list_mat(orig(hd, 'matrix_basis', _mat_list(hd.matrix_basis)))
    a0 = B0.to_euler().z
    assert abs(H0.to_euler().z - a0) < 1e-4 and hd.parent == leaf.parent, 'handle not turned with the leaf'
    L0 = B0.translation.copy()
    T = Matrix.Translation(L0) @ Matrix.Rotation(-a0, 4, 'Z') @ Matrix.Translation(-L0)
    leaf.matrix_basis = T @ B0; hd.matrix_basis = T @ H0
    bpy.context.view_layer.update()
    lo, hi = wbb(leaf); llo, lhi = wbb(lin)
    note(fid, f'leaf + handle rot z {math.degrees(a0):.1f} -> 0 deg about the leaf origin; leaf now x {lo[0]:.3f}..{hi[0]:.3f}, y {lo[1]:.3f}..{hi[1]:.3f}')
    check(fid, 'leaf_within_opening_x', lo[0] >= llo[0] - 0.002 and hi[0] <= lhi[0] + 0.002, [round(float(v), 4) for v in (lo[0], hi[0], llo[0], lhi[0])])
    check(fid, 'leaf_thin_in_y(<0.06)', hi[1] - lo[1] < 0.06, round(float(hi[1] - lo[1]), 4))
    ov = overlaps(leaf, ['Walls'])
    check(fid, 'leaf_no_overlap(walls)', not ov, ov)
    hlo, hhi = wbb(hd)
    check(fid, 'handle_on_leaf', hlo[0] < hi[0] and hhi[0] > lo[0], [round(float(hlo[0]), 3), round(float(hhi[0]), 3)])


# ------------------------------------------------------------------------------------------------ V1698-08: pillow flange sliver
@fix('V1698-08')
def f_pillow_flange():
    """'v8_rooms Bedroom 3 – Bed #140 pillow 2 flange' is a 4 mm ivory plate standing proud of the pillow on its -X side: from the bed-3
    camera it reads as a bright floating sliver.  Render-hidden (the pillow keeps its own piped edge)."""
    fid = 'V1698-08'; o = O('v8_rooms Bedroom 3 – Bed #140 pillow 2 flange'); hide_render(o, True)
    note(fid, f'{o.name}: render-hidden')

# ================================================================================================ run
UNRESOLVED = {   # scene findings investigated here and NOT fixed (evidence in the dry-run notes)
    'B6': 'dining cone mouths render pure black: not the rim gallery (a 4 mm ring), not the linen transmission (set to 0: still black), '
          'not the hidden bulb (shown: still black); cause not found - left for a lighting pass',
    'V566-07': 'O1 top corner / pocket slot black: no coincident faces, bump-only limewash and teak and flat shading do not change it; '
               'the pocket band is the leaf edge inside the unlit pocket cavity (physical)',
}
NOT_HERE = {   # confirmed findings that are NOT scene-module work (owner: campath / pano / render / grade stages)
    'V0-02': 'camera path', 'V283-06': 'camera path', 'V283-08': 'camera path', 'V566-02': 'camera path', 'V566-03': 'camera path',
    'V566-10': 'camera aim (campath)', 'V849-04': 'camera path', 'V1132-05': 'camera path', 'V1132-07': 'camera path',
    'V1415-01': 'camera path', 'V1415-02': 'camera path', 'V1981-04': 'camera path', 'V1981-05': 'camera path',
    'PF-07': 'pano camera position', 'PM-08': 'pano camera position', 'PM-01': 'pano sampling (render setting)',
    'V0-08': 'global sun (would change every exterior-lit frame)', 'V1415-05': 'global sun',
    'V849-06': 'physical hinge-side gap of an open leaf; grade_frames post fallback',
    'V849-09': 'Bath 2 is only 1.53 m deep: moving roll holder / ring / spray 0.25 m puts them into the north wall',
    'V849-03': 'moving Plant #136 off the passage-arch pilaster (+0.25 m x, tested) puts it in front of the lounge side-table lamp '
                'in the dining -> lounge frames (~1698): needs a placement call',
    'V0-10': 'living dome pendant is centred on the rug; moving or dropping it is a styling call',
    'V283-05': 'walk-in garments: parallel garment stage', 'V566-05': 'walk-in garments: parallel garment stage',
    'V566-11': 'walk-in garments: parallel garment stage',
}


def _run_all():
    LOG['created'] = []; n = clear(); LOG['cleared_previous'] = n
    for ids, f in FIXES:
        try:
            f()
        except AssertionError as e:
            LOG['fixes'].setdefault(ids[0], {'done': [], 'checks': {}})['checks']['precondition'] = dict(ok=False, value=str(e)); raise
    bpy.context.view_layer.update()


def apply(_second=True):
    sc = bpy.context.scene
    LOG.clear(); LOG.update({'package': 'v8_dryrun_fixes', 'flags': dict(FLAGS), 'fixes': {}, 'created': [], 'not_here': NOT_HERE, 'unresolved': UNRESOLVED, 'checks': {}})
    if not sc.get('v8_doors_open_applied'): LOG['warning'] = 'v8_doors_open not applied on this blend (Bath 2 / Powder leaves ajar)'
    pre = snapshot(); TOUCHED.clear()
    _run_all()
    post = snapshot(); created = {o.name for o in bpy.data.objects if o.get(BUILT)}
    diff = [k for k in pre if k != '__counts__' and k not in TOUCHED and pre[k] != post.get(k)]
    gone = [k for k in pre if k != '__counts__' and k not in post]
    newo = [k for k in post if k != '__counts__' and k not in pre and k not in created]
    A = LOG['checks']
    A['nothing_else_changed'] = dict(ok=not diff and not gone and not newo, value=dict(changed=diff[:10], removed=gone[:10], new_unowned=newo[:10]))
    if _second:
        s1 = snapshot(); fx = json.dumps(LOG['fixes'], sort_keys=True, default=str); cr = list(LOG['created'])
        _run_all(); s2 = snapshot()
        d = [k for k in set(s1) | set(s2) if s1.get(k) != s2.get(k)]
        A['idempotent'] = dict(ok=not d, value=d[:10] or 'second apply: no object, matrix, material, visibility or energy change')
        LOG['created'] = cr
        LOG['fixes'] = json.loads(fx)
    bad = [f'{fid}.{k}' for fid, r in LOG['fixes'].items() for k, v in r['checks'].items() if not v['ok']]
    bad += [k for k, v in A.items() if not v['ok']]
    LOG['failed'] = bad
    json.dump(LOG, open(LOGF, 'w'), indent=1, default=str)
    log('fixes', len(LOG['fixes']), 'created', len(LOG['created']), 'failed', bad, '->', LOGF)
    assert not bad, f'v8_dryrun_fixes asserts failed: {bad}'
    sc['v8_dryrun_fixes_applied'] = json.dumps(sorted(LOG['fixes']))
    return LOG


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    src, dst = args[0], args[1]
    if os.path.abspath(src) == os.path.abspath(dst) or (os.path.exists(dst) and os.path.samefile(src, dst)): raise SystemExit('refusing to overwrite the input blend')
    bpy.ops.wm.open_mainfile(filepath=src)
    apply()
    bpy.ops.wm.save_as_mainfile(filepath=dst, compress=True)
    print('SAVED', dst, flush=True)
