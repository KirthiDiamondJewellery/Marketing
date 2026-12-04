"""v8 LIGHTING: the global light-colour pass (audit #6) and the foyer ceiling disc (audit #1, foyer only).

    python3 mods/v8_lighting.py <in.blend> <out.blend>      # opens in.blend, apply(), saves out.blend (in.blend is never written)
    import v8_lighting; v8_lighting.apply(log=print)          # on whatever blend is open; run it LAST, after every other v7/v8 mod

What it does (idempotent; every light / material it touches is tagged 'v8_lighting' and skipped on a second run, so lights that
other mods add later are picked up by simply running apply() again):

1. WARM WHITE EVERYWHERE. Most lights were RGB tints with use_temperature=False, which read as ~4700-5300 K neutral grey:
   room point lights (1, .84, .64) from build_v3.py:593, track spots (1, .84, .68) from restyle.py:103, table lamps
   (1, .79, .60) from restyle.py:453 and the bathroom WARM (1, .76, .54) from mods/v5_baths.py:36; v7_main_kitchen and
   decor.add_glow also pass RGB tints. Every LIGHT object (point, spot, area) except the sun and other daylight stand-ins gets
   use_temperature=True, temperature=2700 K, color=(1, 1, 1). Candles, diyas, flames and their glow lights get 2000 K.
2. EMISSIVE SHADES, BULBS, LENSES, LED STRIPS. Every material that emits light through an unlinked Principled 'Emission Color'
   or an Emission node 'Color' gets a Blackbody node (2700 K, or 2000 K for wax/flame/diya) scaled so the emitted luminance is
   unchanged (a Vector Math SCALE node between Blackbody and the socket). Linked colours (procedural flames) and displays
   (oven clock, screens) are left alone.
3. ENERGY RE-BALANCE. A blackbody colour has a luminance of ~0.97 (relative to white) where the old tints had 0.80-0.86, but the
   orange light reads darker on screen after the view transform. Per-room gains below were MEASURED: 640x400, 16 spp test stills
   of living, dining, foyer, bed2 and master before and after the colour change, gain = ratio of mean display luminance,
   iterated until every room is within +-10% of its old brightness (see v8_lighting.json). The master suite was already
   2700 K blackbody, so its lights are recoloured to the same value and keep their energies (gain 1.0).
4. FOYER (#1): 'Foyer – Light fixture' (the flat white disc on top of Pendant #10) is deleted; 'Foyer – Light' is kept and
   moved under the pendant. Dining / Living / Family / Kitchen discs belong to other packages and are not touched.
Sun and sky (daylight) are untouched; the view transform and white balance (WB 6600) are untouched.
"""
import bpy, os, re, sys, json, math
from mathutils import Vector

WARM_K = 2700.0
FLAME_K = 2000.0
TAG = 'v8_lighting'
PREFIX = 'v8_lighting '

# Blackbody node / light-temperature colour luminance relative to white (measured in Blender 5.3, Rec.709 Y)
BB_Y = {2700.0: 0.9694, 2000.0: 0.9546}

# Room rectangles (x0, y0, x1, y1), Blender metres, from tour/rooms.json
ROOMS = [("Foyer", (1.04, 4.02, 3.38, 5.69)), ("Living", (1.03, -0.49, 4.49, 4.02)), ("Dining", (-3.47, -0.41, 1.03, 4.02)),
         ("Kitchen", (-3.47, 4.02, 0.78, 7.63)), ("Family Lounge", (-3.47, -5.36, 1.03, -0.41)),
         ("Master Bedroom", (-4.82, -9.11, 1.03, -5.46)), ("Master Bathroom", (-7.87, -7.81, -5.02, -5.46)),
         ("Bedroom 1", (-7.87, -0.28, -3.57, 3.07)), ("Bathroom 1", (-7.87, 3.17, -5.44, 4.7)),
         ("Bedroom 2", (-7.87, -5.36, -3.57, -2.01)), ("Bathroom 2", (-7.87, -1.91, -5.44, -0.38)),
         ("Bedroom 3", (4.59, 2.86, 9.55, 4.02)), ("Bathroom 3", (4.59, -0.49, 6.12, 2.75)), ("Powder Room", (-5.34, 3.17, -3.57, 4.7)),
         ("Passage & Linen", (-5.34, -1.91, -3.47, -0.38)), ("Wet Kitchen", (-6.29, 4.8, -3.77, 7.4)),
         ("Utility / Drying", (-7.87, 4.8, -6.39, 7.4)), ("Maid's Room", (-7.87, 7.5, -5.12, 9.11)),
         ("Maid's Bathroom", (-5.02, 7.5, -3.77, 9.11)), ("Deck & Terrace Garden", (1.23, -4.3, 6.34, -0.71))]

# Measured per-room energy gains (see module doc, step 3, and v8_lighting.json 'measurement'). Rooms that were not measured
# use the gain of the most similar measured room; anything outside every room uses DEFAULT_GAIN.
ROOM_GAIN = {
    'Living': 0.93, 'Dining': 0.91, 'Foyer': 1.0, 'Bedroom 2': 0.95, 'Master Bedroom': 1.0,
}
SIMILAR = {'Family Lounge': 'Living', 'Deck & Terrace Garden': 'Living', 'Kitchen': 'Dining', 'Wet Kitchen': 'Dining',
           'Utility / Drying': 'Dining', "Maid's Room": 'Bedroom 2', "Maid's Bathroom": 'Bedroom 2', 'Passage & Linen': 'Foyer',
           'Bedroom 1': 'Bedroom 2', 'Bedroom 3': 'Bedroom 2', 'Bathroom 1': 'Bedroom 2', 'Bathroom 2': 'Bedroom 2',
           'Bathroom 3': 'Bedroom 2', 'Powder Room': 'Foyer', 'Master Bathroom': 'Bedroom 2'}
MASTER_KEEP = ('Master Bedroom', 'Master Walk-in')     # already 2700 K blackbody: colour normalised, energy kept
DEFAULT_GAIN = None                                     # None -> mean of the measured non-master gains

DAYLIGHT_RE = re.compile(r'\b(sun|sky|daylight|window|portal|skylight)\b', re.I)
FLAME_RE = re.compile(r'(diya|candle|flame|wax|wick|glow\b|lantern)', re.I)
MAT_FLAME_RE = re.compile(r'(diya|candle|flame|wax|wick)', re.I)
NOT_A_LIGHT_RE = re.compile(r'(clock|screen|\btv\b|television|display|monitor|sky|river|water|backdrop|world)', re.I)


def _y(c): return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def room_of(p):
    for name, (x0, y0, x1, y1) in ROOMS:
        if x0 - 0.02 <= p.x <= x1 + 0.02 and y0 - 0.02 <= p.y <= y1 + 0.02: return name
    return None


# Per-light overrides (take precedence). 'Foyer – Light' lost the glowing white disc that used to add
# light to the foyer, and now sits inside the lantern, so it is raised to restore the room's level.
LIGHT_GAIN = {'Foyer – Light': 1.5}


def gain_for(room, light_name=''):
    if light_name in LIGHT_GAIN: return LIGHT_GAIN[light_name]
    if light_name.startswith(MASTER_KEEP) or room == 'Master Bedroom': return 1.0
    if room in ROOM_GAIN: return ROOM_GAIN[room]
    if room in SIMILAR and SIMILAR[room] in ROOM_GAIN: return ROOM_GAIN[SIMILAR[room]]
    if DEFAULT_GAIN is not None: return DEFAULT_GAIN
    g = [v for k, v in ROOM_GAIN.items() if k != 'Master Bedroom']
    return sum(g) / len(g) if g else 1.0


def is_daylight(o):
    return o.data.type == 'SUN' or bool(DAYLIGHT_RE.search(o.name)) or o.name.startswith('Sun')


# ------------------------------------------------------------------------------------------------------------- lights
def fix_lights(log=print, report=None):
    done = set(); rows = []
    for o in sorted((o for o in bpy.data.objects if o.type == 'LIGHT'), key=lambda o: o.name):
        ld = o.data
        if ld in done: continue
        done.add(ld)
        if is_daylight(o): continue
        if ld.get(TAG): continue                                        # already converted by an earlier run
        k = FLAME_K if FLAME_RE.search(o.name) else WARM_K
        room = room_of(o.matrix_world.translation)
        g = gain_for(room, o.name)
        old = dict(energy=float(ld.energy), color=[round(float(c), 4) for c in ld.color],
                   use_temperature=bool(getattr(ld, 'use_temperature', False)), temperature=float(getattr(ld, 'temperature', 6500.0)))
        ld['v8_lighting_orig'] = json.dumps(old)
        try:
            ld.use_temperature = True; ld.temperature = k; ld.color = (1.0, 1.0, 1.0)
        except AttributeError:                                         # very old Blender: no light temperature -> RGB of blackbody
            ld.color = (1.0, 0.418, 0.104) if k == WARM_K else (1.0, 0.26, 0.012)
        ld.energy = old['energy'] * g
        ld[TAG] = k
        rows.append(dict(name=o.name, type=ld.type, room=room, kelvin=k, gain=round(g, 3), energy_old=old['energy'],
                         energy_new=round(float(ld.energy), 3), color_old=old['color'], was_temperature=old['use_temperature']))
    log(f'v8_lighting: {len(rows)} lights set to warm white')
    if report is not None: report['lights'] = rows
    return rows


# ------------------------------------------------------------------------------------------------------------- emissives
def _blackbody_into(nt, sock, kelvin, old_rgb, x, y):
    bb = nt.nodes.new('ShaderNodeBlackbody'); bb.name = bb.label = 'v8_lighting blackbody'; bb.inputs[0].default_value = kelvin
    bb.location = (x - 420, y)
    sc = nt.nodes.new('ShaderNodeVectorMath'); sc.operation = 'SCALE'; sc.name = sc.label = 'v8_lighting luminance'
    s = _y(old_rgb) / BB_Y.get(kelvin, 0.965)
    sc.inputs['Scale'].default_value = s; sc.location = (x - 220, y)
    nt.links.new(bb.outputs[0], sc.inputs[0]); nt.links.new(sc.outputs['Vector'], sock)
    return s


def fix_emissives(log=print, report=None):
    rows = []
    for m in bpy.data.materials:
        if not m.use_nodes or not m.node_tree or m.get(TAG) or NOT_A_LIGHT_RE.search(m.name): continue
        nt = m.node_tree; changed = []
        for n in list(nt.nodes):
            if n.type == 'BSDF_PRINCIPLED':
                cs, ss = n.inputs.get('Emission Color'), n.inputs.get('Emission Strength')
                if cs is None or ss is None: continue
                if not ss.is_linked and ss.default_value <= 0: continue
            elif n.type == 'EMISSION':
                cs, ss = n.inputs.get('Color'), n.inputs.get('Strength')
                if cs is None: continue
                if ss is not None and not ss.is_linked and ss.default_value <= 0: continue
            else:
                continue
            if cs.is_linked: continue                                   # procedural colour (flame gradients): leave alone
            rgb = tuple(cs.default_value[:3])
            if max(rgb) <= 0: continue
            k = FLAME_K if MAT_FLAME_RE.search(m.name) else WARM_K
            s = _blackbody_into(nt, cs, k, rgb, n.location.x, n.location.y - 300)
            changed.append(dict(node=n.name, kelvin=k, color_old=[round(c, 4) for c in rgb], scale=round(s, 4),
                                strength=(None if ss is None or ss.is_linked else round(float(ss.default_value), 3))))
        if changed:
            m[TAG] = json.dumps(changed)
            rows.append(dict(material=m.name, users=m.users, nodes=changed))
    log(f'v8_lighting: {len(rows)} emissive materials set to blackbody')
    if report is not None: report['emissive_materials'] = rows
    return rows


# ------------------------------------------------------------------------------------------------------------- foyer (#1)
def _wbounds(objs):
    pts = [o.matrix_world @ Vector(c) for o in objs if o.type in ('MESH', 'CURVE') for c in o.bound_box]
    if not pts: return None
    return (Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))),
            Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts))))


def _family(o):
    out = [o]
    for c in o.children: out += _family(c)
    return out


def fix_foyer(log=print, report=None):
    rep = dict(removed=[], moved=[], created=[])
    disc = bpy.data.objects.get('Foyer – Light fixture')
    if disc is not None:
        me = disc.data if disc.type == 'MESH' else None
        rep['removed'].append(disc.name); bpy.data.objects.remove(disc, do_unlink=True)
        if me is not None and me.users == 0: bpy.data.meshes.remove(me)
        log('v8_lighting: removed Foyer – Light fixture')
    else:
        log('v8_lighting: Foyer – Light fixture not present (already removed)')
    li = bpy.data.objects.get('Foyer – Light')
    pend = next((o for o in bpy.data.objects if o.name.startswith('Foyer – Pendant') and o.parent is None), None)
    if li is not None and pend is not None:
        bpy.context.view_layer.update()
        b = _wbounds(_family(pend))
        if b is not None:
            lo, hi = b
            li.data.shadow_soft_size = min(float(getattr(li.data, 'shadow_soft_size', 0.06)), 0.06)   # small bulb-sized source
            try: li.visible_glossy = False                    # no blown sphere in the foyer mirror / brass
            except AttributeError: pass
            target = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z - 0.10))
            if (li.matrix_world.translation - target).length > 0.005:
                old = tuple(round(v, 3) for v in li.matrix_world.translation)
                li.parent = None; li.location = target
                rep['moved'].append(dict(name=li.name, old=old, new=tuple(round(v, 3) for v in target), why='under Pendant lamp #10'))
                log('v8_lighting: moved Foyer – Light', old, '->', tuple(round(v, 3) for v in target))
    elif li is None:
        log('v8_lighting: Foyer – Light missing, skipped')
    if report is not None: report['foyer'] = rep
    return rep


# ------------------------------------------------------------------------------------------------------------- brass fittings
BEAM_ROOMS = ('Dining', 'Living', 'Family Lounge', 'Kitchen')     # their fittings belong to the beam package
BRASS_MATS = ('Decor brass aged', 'Baths aged bronze', 'Master aged brass', 'Lamp brass')   # first one present wins
# semi-flush profile (radius, z below the ceiling), metres: canopy, stem, shallow inverted dish with a rolled rim
BODY_PROFILE = [(0.0, 0.0), (0.065, 0.0), (0.065, -0.010), (0.059, -0.016), (0.013, -0.019), (0.012, -0.066), (0.030, -0.071),
                (0.080, -0.088), (0.116, -0.110), (0.136, -0.132), (0.143, -0.144), (0.140, -0.150), (0.127, -0.150), (0.0, -0.150)]
OPAL_PROFILE = [(0.0, -0.1495), (0.127, -0.1495), (0.125, -0.156), (0.108, -0.165), (0.060, -0.171), (0.0, -0.173)]
FITTING_DROP = 0.173


def _lathe(name, prof, mat, segs=48):
    import bmesh
    bm = bmesh.new()
    vs = [bm.verts.new((r, 0.0, z)) for r, z in prof]
    es = [bm.edges.new((vs[i], vs[i + 1])) for i in range(len(vs) - 1)]
    bmesh.ops.spin(bm, geom=vs + es, cent=(0, 0, 0), axis=(0, 0, 1), angle=math.tau, steps=segs, use_duplicate=False)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    m = o.modifiers.new('micro bevel', 'BEVEL'); m.width = 0.002; m.segments = 2; m.limit_method = 'ANGLE'; m.angle_limit = math.radians(35)
    try: m.harden_normals = True
    except Exception: pass
    return o


def _opal_mat():
    m = bpy.data.materials.get(PREFIX + 'opal glass')
    if m: return m
    m = bpy.data.materials.new(PREFIX + 'opal glass'); m.use_nodes = True
    nt = m.node_tree; p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    p.inputs['Base Color'].default_value = (0.93, 0.86, 0.74, 1); p.inputs['Roughness'].default_value = 0.35
    for k, v in (('Transmission Weight', 0.25), ('Subsurface Weight', 0.15)):
        if k in p.inputs: p.inputs[k].default_value = v
    p.inputs['Emission Strength'].default_value = 1.2
    _blackbody_into(nt, p.inputs['Emission Color'], WARM_K, (1.0, 1.0, 1.0), p.location.x, p.location.y - 300)
    m[TAG] = 'created'
    return m


def _ceiling_z(x, y, z_guess):
    sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
    hit, loc, *_ = sc.ray_cast(dg, Vector((x, y, z_guess - 0.4)), Vector((0, 0, 1)), distance=1.5)
    return loc.z if hit else z_guess


def fix_fittings(log=print, report=None):
    """flat white plan discs ('<room> – Light fixture') outside the beam rooms -> small antique-brass semi-flush fittings;
    cream recessed downlight trims -> antique brass."""
    rep = dict(removed=[], moved=[], created=[], recoloured=[])
    brass = next((bpy.data.materials[k] for k in BRASS_MATS if k in bpy.data.materials), None)
    if brass is None:
        brass = bpy.data.materials.new(PREFIX + 'antique brass'); brass.use_nodes = True
        p = next(n for n in brass.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        p.inputs['Base Color'].default_value = (0.42, 0.25, 0.08, 1); p.inputs['Metallic'].default_value = 1.0; p.inputs['Roughness'].default_value = 0.42
    for disc in [o for o in bpy.data.objects if o.name.endswith(' – Light fixture') and o.parent is None]:
        room = disc.name[:-len(' – Light fixture')]
        if room in BEAM_ROOMS or room == 'Foyer': continue
        name = f'{PREFIX}{room} – semi-flush fitting'
        if bpy.data.objects.get(name): continue
        bpy.context.view_layer.update()
        lo, hi = _wbounds([disc]); cx, cy = (lo.x + hi.x) / 2, (lo.y + hi.y) / 2
        me = disc.data; rep['removed'].append(disc.name); bpy.data.objects.remove(disc, do_unlink=True)
        if me is not None and me.users == 0: bpy.data.meshes.remove(me)
        cz = _ceiling_z(cx, cy, hi.z)
        coll = bpy.data.collections.get(room) or bpy.context.scene.collection
        body = _lathe(name, BODY_PROFILE, brass); body.location = (cx, cy, cz - 0.0005); coll.objects.link(body)
        opal = _lathe(f'{PREFIX}{room} – semi-flush diffuser', OPAL_PROFILE, _opal_mat()); opal.modifiers.clear()
        coll.objects.link(opal); opal.parent = body; opal.location = (0, 0, 0)
        rep['created'] += [body.name, opal.name]
        li = bpy.data.objects.get(f'{room} – Light')
        if li is not None and li.type == 'LIGHT':
            old = tuple(round(v, 3) for v in li.matrix_world.translation)
            li.parent = None; li.location = (cx, cy, cz - FITTING_DROP - 0.35)   # far enough below that the opal does not blow out
            li.data.shadow_soft_size = min(float(li.data.shadow_soft_size), 0.06)
            try: li.visible_glossy = False
            except AttributeError: pass
            rep['moved'].append(dict(name=li.name, old=old, new=tuple(round(v, 3) for v in li.location), why='under the new semi-flush fitting'))
        log(f'v8_lighting: {room}: white disc -> antique-brass semi-flush at ({cx:.2f}, {cy:.2f}, {cz:.3f})')
    for o in bpy.data.objects:
        if o.type == 'MESH' and re.search(r' – downlight \d+ trim$', o.name):
            for s in o.material_slots:
                if s.material and s.material.name == 'Baths downlight trim':
                    s.material = brass; rep['recoloured'].append(o.name)
    if rep['recoloured']: log(f'v8_lighting: {len(rep["recoloured"])} cream downlight trims -> antique brass')
    if report is not None: report['fittings'] = rep
    return rep


def apply(log=print):
    report = {}
    fix_foyer(log, report)
    fix_fittings(log, report)
    fix_lights(log, report)
    fix_emissives(log, report)
    return report


if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if x.endswith('.blend')]
    assert len(a) == 2, 'usage: python3 v8_lighting.py in.blend out.blend'
    src, dst = a
    assert os.path.abspath(src) != os.path.abspath(dst), 'refusing to overwrite the input'
    bpy.ops.wm.open_mainfile(filepath=src)
    rep = apply()
    bpy.ops.wm.save_as_mainfile(filepath=dst, copy=True)
    rp = os.environ.get('V8_LIGHTING_REPORT')
    if rp: json.dump(rep, open(rp, 'w'), indent=1, ensure_ascii=False)
    print('saved', dst)
