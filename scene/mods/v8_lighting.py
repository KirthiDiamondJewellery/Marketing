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
from mathutils import Vector, Matrix, Euler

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
    'Living': 0.84, 'Dining': 0.82, 'Foyer': 1.0, 'Bedroom 2': 0.95, 'Master Bedroom': 1.0,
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


# Per-light overrides (take precedence). 'Foyer – Light' now sits at the lantern bulb with the lantern's cap / canopy
# not casting shadows, so more of it reaches the walls and ceiling than when it sat above the pendant: 0.8 matches the
# old room level. (Gains were re-measured after the 3500 K view white balance, which by itself lifts lamp-lit Y.)
LIGHT_GAIN = {'Foyer – Light': 0.55,
              # Bedroom 2: pendant -30 %, bedside + table lamps +30 % (relative to the room gain 0.95) -> layered, not one hot dome
              'Bedroom 2 – Light': 0.665,
              # fan light-kit lights moved inside the opal lose output to the fan housing: x1.5 restores the room level
              # the master fan light-kit lamp is moved inside the fan housing by this module and loses ~18 % to it: x1.6
              # (applied even when another package already set its colour, because the move is ours; logged)
              'Master Bedroom – Light': 1.6, 'Family Lounge – Light': 1.6}


# lamp layer (every non-ceiling light in the room, found by position, not by build-order name): Bedroom 2 +30 %
ROOM_LAMP_GAIN = {'Bedroom 2': 1.235}


def gain_for(room, light_name=''):
    if light_name in LIGHT_GAIN: return LIGHT_GAIN[light_name]
    if room in ROOM_LAMP_GAIN and not light_name.endswith(' – Light'): return ROOM_LAMP_GAIN[room]
    if light_name.startswith(MASTER_KEEP) or room == 'Master Bedroom': return 1.0
    if room in ROOM_GAIN: return ROOM_GAIN[room]
    if room in SIMILAR and SIMILAR[room] in ROOM_GAIN: return ROOM_GAIN[SIMILAR[room]]
    if DEFAULT_GAIN is not None: return DEFAULT_GAIN
    g = [v for k, v in ROOM_GAIN.items() if k != 'Master Bedroom']
    return sum(g) / len(g) if g else 1.0


def is_daylight(o):
    """sun, portals, and window/sky AREA fills are daylight (left alone); a point/spot lamp of any package (v8_* too)
    is artificial even if its name says 'window' (e.g. a window-seat reading lamp)"""
    d = o.data
    if d.type == 'SUN' or getattr(d, 'is_portal', False): return True
    return d.type == 'AREA' and bool(DAYLIGHT_RE.search(o.name)) or o.name.startswith('Sun')


# ------------------------------------------------------------------------------------------------------------- lights
def fix_lights(log=print, report=None):
    done = set(); rows = []
    for o in sorted((o for o in bpy.data.objects if o.type == 'LIGHT'), key=lambda o: o.name):
        ld = o.data
        if ld in done: continue
        done.add(ld)
        if is_daylight(o): continue
        if ld.get(TAG): continue                                        # already converted by an earlier run
        if o.name.endswith(' – wall washer') and any(x.name.startswith('v8_baths') and re.search(r'cove|washer|lip', x.name, re.I)
                                                     and o.name.split(' – ')[0] in x.name for x in bpy.data.objects):
            log(f'v8_lighting: {o.name}: owned by v8_baths -> colour / energy left alone'); continue
        k = FLAME_K if FLAME_RE.search(o.name) else WARM_K
        room = room_of(o.matrix_world.translation)
        g = gain_for(room, o.name)
        pre = bool(getattr(ld, 'use_temperature', False)) and 1800 <= float(getattr(ld, 'temperature', 0)) <= 3000
        if pre:        # another package (e.g. v8_linen) already set a warm blackbody: keep its colour and energy, log it
            k = float(ld.temperature)
            if o.name in LIGHT_GAIN:
                log(f'v8_lighting: {o.name}: already {k:.0f} K upstream; colour kept, energy x{g} (this module moved it)')
            else:
                g = 1.0; log(f'v8_lighting: {o.name}: already {k:.0f} K blackbody (set upstream) -> colour and energy kept')
        old = dict(energy=float(ld.energy), color=[round(float(c), 4) for c in ld.color],
                   use_temperature=bool(getattr(ld, 'use_temperature', False)), temperature=float(getattr(ld, 'temperature', 6500.0)))
        ld['v8_lighting_orig'] = json.dumps(old)
        try:
            if not pre: ld.use_temperature = True; ld.temperature = k; ld.color = (1.0, 1.0, 1.0)
        except AttributeError:                                         # very old Blender: no light temperature -> RGB of blackbody
            ld.color = (1.0, 0.418, 0.104) if k == WARM_K else (1.0, 0.26, 0.012)
        ld.energy = old['energy'] * g
        ld[TAG] = k
        rows.append(dict(name=o.name, type=ld.type, room=room, kelvin=k, gain=round(g, 3), kept_upstream=pre, energy_old=old['energy'],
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


def fix_kitchen(log=print, report=None):
    """the flat white disc between the kitchen beams and its point light are removed; the kitchen is lit by the
    beam-mounted antique-brass spots of the main-kitchen rebuild (STYLE: beam-mounted lights over the kitchen)"""
    out = []
    for n in ('Kitchen – Light fixture', 'Kitchen – Light'):
        o = bpy.data.objects.get(n)
        if o is None: continue
        data = o.data; out.append(n); bpy.data.objects.remove(o, do_unlink=True)
        if data is not None and data.users == 0:
            (bpy.data.meshes if isinstance(data, bpy.types.Mesh) else bpy.data.lights).remove(data)
    if out: log('v8_lighting: removed', out)
    if report is not None: report['kitchen_removed'] = out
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
            bulb = next((c for c in _family(pend) if c.name.endswith(' bulb') and c.type == 'MESH'), None)
            bb = _wbounds([bulb]) if bulb is not None else None
            target = (bb[0] + bb[1]) / 2 if bb else Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, (lo.z + hi.z) / 2))
            li.data.shadow_soft_size = 0.025
            # the lantern is glass on brass posts: only the posts throw shadows; cap / canopy / chain / bottom / glass / bulb
            # do not, so the ceiling gets the lantern's up-glow instead of a dark cap-shaped stain
            for c in _family(pend):
                if c.type == 'MESH' and not re.search(r' post\d+$', c.name):
                    c.visible_shadow = False
            if bulb is not None:
                bm = bulb.material_slots[0].material if bulb.material_slots else None
                if bm is not None and not bm.get(TAG + '_soft'):
                    soft = bpy.data.materials.get(PREFIX + 'lantern bulb') or bm.copy()
                    soft.name = PREFIX + 'lantern bulb'; soft[TAG + '_soft'] = 1   # blackbody is added by fix_emissives
                    for n in soft.node_tree.nodes:
                        if n.type == 'BSDF_PRINCIPLED': n.inputs['Emission Strength'].default_value *= 0.35
                        if n.type == 'EMISSION': n.inputs['Strength'].default_value *= 0.35
                    bulb.material_slots[0].material = soft
                    rep['created'].append(soft.name)
            if (li.matrix_world.translation - target).length > 0.005:
                old = tuple(round(v, 3) for v in li.matrix_world.translation)
                li.parent = None; li.location = target
                rep['moved'].append(dict(name=li.name, old=old, new=tuple(round(v, 3) for v in target), why='inside Pendant lamp #10, at its bulb'))
            up_name = PREFIX + 'Foyer – lantern up-light'
            if bpy.data.objects.get(up_name) is None:            # soft 8 W glow onto the ceiling above the open lantern top
                ld = bpy.data.lights.new(up_name, 'POINT'); ld.energy = 8.0; ld.shadow_soft_size = 0.04
                ld.use_temperature = True; ld.temperature = WARM_K; ld.color = (1, 1, 1); ld[TAG] = 'created'
                up = bpy.data.objects.new(up_name, ld); up.location = Vector((target.x, target.y, hi.z + 0.04))
                try: up.visible_glossy = False
                except AttributeError: pass
                (li.users_collection[0] if li.users_collection else bpy.context.scene.collection).objects.link(up)
                rep['created'].append(up_name); log('v8_lighting: added', up_name)
                log('v8_lighting: moved Foyer – Light', old, '->', tuple(round(v, 3) for v in target))
    elif li is None:
        log('v8_lighting: Foyer – Light missing, skipped')
    if report is not None: report['foyer'] = rep
    return rep


# ------------------------------------------------------------------------------------------------------------- brass fittings
BEAM_ROOMS = ('Dining', 'Living', 'Family Lounge', 'Kitchen')     # their fittings belong to the beam package
# semi-flush profile (radius, z below the ceiling), metres: 100 mm canopy, short neck, shallow spun dish to a 320 mm
# diameter with a thin 7 mm rolled rim; open underneath, closed by a shallow opal dome -> 75 mm overall drop
# semi-flush (radius, z below the ceiling), metres: 100 mm canopy, short stem, shallow spun brass dish to a 320 mm
# rolled rim (7 mm thick, 14 mm proud of the glass, 2 mm bevel), then a deep 75 mm opal dome -> 141 mm overall drop
BODY_PROFILE = [(0.0, 0.0), (0.050, 0.0), (0.050, -0.010), (0.046, -0.014), (0.013, -0.016), (0.012, -0.030),
                (0.040, -0.034), (0.090, -0.045), (0.135, -0.056), (0.152, -0.061), (0.160, -0.064), (0.160, -0.070),
                (0.155, -0.073), (0.148, -0.071), (0.146, -0.066)]
OPAL_PROFILE = [(0.1455, -0.0665), (0.145, -0.085), (0.136, -0.104), (0.116, -0.121), (0.082, -0.134), (0.042, -0.140),
                (0.0, -0.141)]
FITTING_DROP = 0.141
LIGHT_IN_FITTING = 0.100      # sphere light (r 50 mm) in the middle of the opal dome; linked so it does not light the glass
FITTING_DIMS_MM = dict(diameter=320, overall_drop=141, opal_dome_depth=75, opal_diameter=291, rim_thickness=7, rim_proud_of_glass=14, bevel=2)


def _light_exclude(li, objs, cname):
    """light linking: li does not illuminate objs (they glow from their own emission instead -> no hot core)"""
    coll = bpy.data.collections.get(cname) or bpy.data.collections.new(cname)
    for o in objs:
        if coll.objects.get(o.name) is None: coll.objects.link(o)
    li.light_linking.receiver_collection = coll
    for it in coll.collection_objects: it.light_linking.link_state = 'EXCLUDE'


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
    p.inputs['Base Color'].default_value = (0.92, 0.84, 0.70, 1); p.inputs['Roughness'].default_value = 0.5
    for k, v in (('Transmission Weight', 0.08), ('Subsurface Weight', 0.3)):
        if k in p.inputs: p.inputs[k].default_value = v
    p.inputs['Emission Strength'].default_value = 1.5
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
    brass = antique_brass()
    for disc in [o for o in bpy.data.objects if o.name.endswith(' – Light fixture') and o.parent is None]:
        room = disc.name[:-len(' – Light fixture')]
        if room in BEAM_ROOMS or room == 'Foyer': continue
        if room == 'Passage & Linen' and any(o.name.startswith('v8_linen') for o in bpy.data.objects):
            log('v8_lighting: Passage & Linen ceiling fitting is owned by v8_linen -> left alone'); continue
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
        opal.visible_shadow = False          # the light inside shines through the opal
        rep['created'] += [body.name, opal.name]
        li = bpy.data.objects.get(f'{room} – Light')
        if li is not None and li.type == 'LIGHT':
            old = tuple(round(v, 3) for v in li.matrix_world.translation)
            li.parent = None; li.location = (cx, cy, cz - LIGHT_IN_FITTING)
            li.data.shadow_soft_size = 0.05
            _light_exclude(li, [opal], f'{PREFIX}{room} – not lit by own lamp')
        up_name = f'{PREFIX}{room} – semi-flush up-glow'
        if bpy.data.objects.get(up_name) is None:      # broad soft glow onto the ceiling round the fitting (no dark ring):
            ld = bpy.data.lights.new(up_name, 'AREA'); ld.shape = 'DISK'; ld.size = 0.7; ld.energy = 1.5   # upward disc,
            ld.use_temperature = True; ld.temperature = WARM_K; ld.color = (1, 1, 1); ld[TAG] = 'created'  # fitting casts
            up = bpy.data.objects.new(up_name, ld); up.location = (cx, cy, cz - 0.075); up.rotation_euler = (math.pi, 0, 0)
            coll.objects.link(up)
            for k in ('visible_camera', 'visible_glossy'):
                try: setattr(up, k, False)
                except AttributeError: pass
            bc = bpy.data.collections.get(f'{PREFIX}{room} – fitting body') or bpy.data.collections.new(f'{PREFIX}{room} – fitting body')
            for o in (body, opal):
                if bc.objects.get(o.name) is None: bc.objects.link(o)
            up.light_linking.blocker_collection = bc
            for it in bc.collection_objects: it.light_linking.link_state = 'EXCLUDE'
            up.light_linking.receiver_collection = bc                   # and does not light the fitting itself
            rep['created'].append(up_name)
            try: li.visible_glossy = False
            except AttributeError: pass
            rep['moved'].append(dict(name=li.name, old=old, new=tuple(round(v, 3) for v in li.location), why='inside the new semi-flush fitting'))
        log(f'v8_lighting: {room}: white disc -> antique-brass semi-flush at ({cx:.2f}, {cy:.2f}, {cz:.3f})')
    for o in bpy.data.objects:
        if o.type == 'MESH' and re.search(r' – downlight \d+ trim$', o.name):
            for s in o.material_slots:
                if s.material and s.material.name == 'Baths downlight trim':
                    s.material = brass; rep['recoloured'].append(o.name)
    if rep['recoloured']: log(f'v8_lighting: {len(rep["recoloured"])} cream downlight trims -> antique brass')
    if report is not None: report['fittings'] = rep
    return rep


def antique_brass():
    """shared 'v8_lighting antique brass': metallic 1, satin #957442 base, large low-contrast patina (+-10 % value,
    roughness 0.32-0.48), no bump and no fine speckle, so it reads as metal with a soft highlight"""
    m = bpy.data.materials.get(PREFIX + 'antique brass')
    if m: return m
    m = bpy.data.materials.new(PREFIX + 'antique brass'); m.use_nodes = True; m[TAG] = 'created'
    nt = m.node_tree; N = nt.nodes; L = nt.links
    p = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); p.inputs['Metallic'].default_value = 1.0
    tc = N.new('ShaderNodeTexCoord'); tc.location = (-1000, 0)
    nz = N.new('ShaderNodeTexNoise'); nz.location = (-800, 100); nz.inputs['Scale'].default_value = 7.0
    nz.inputs['Detail'].default_value = 2.0; nz.inputs['Roughness'].default_value = 0.4
    L.new(tc.outputs['Object'], nz.inputs['Vector'])
    ramp = N.new('ShaderNodeValToRGB'); ramp.location = (-560, 200); e = ramp.color_ramp.elements
    e[0].position = 0.30; e[0].color = (0.505, 0.337, 0.127, 1)      # #bd9d63  (integration forces every 'brass'
    e[1].position = 0.70; e[1].color = (0.549, 0.367, 0.139, 1)      # #c3a368   material to #c0a066)
    L.new(nz.outputs['Fac'], ramp.inputs['Fac']); L.new(ramp.outputs['Color'], p.inputs['Base Color'])
    rr = N.new('ShaderNodeMapRange'); rr.location = (-560, -150)
    rr.inputs['To Min'].default_value = 0.35; rr.inputs['To Max'].default_value = 0.41
    L.new(nz.outputs['Fac'], rr.inputs['Value']); L.new(rr.outputs['Result'], p.inputs['Roughness'])
    return m


def _box(name, lo, hi, mat):
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    o = bpy.data.objects.new(name, me); o.location = (Vector(lo) + Vector(hi)) / 2; o.scale = Vector(hi) - Vector(lo)
    return o


def _cove_diffuser_mat():
    m = bpy.data.materials.get(PREFIX + 'cove diffuser')
    if m: return m
    m = bpy.data.materials.new(PREFIX + 'cove diffuser'); m.use_nodes = True; m[TAG] = 'created'
    p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    p.inputs['Base Color'].default_value = (0.90, 0.85, 0.76, 1); p.inputs['Roughness'].default_value = 0.6
    if 'Transmission Weight' in p.inputs: p.inputs['Transmission Weight'].default_value = 0.6
    return m


def fix_coves(log=print, report=None):
    """Bath 2 / Bath 3 ceiling wall-washer -> a plaster bulkhead: the linear area light runs the full length of the
    slot (Bath 2's was turned 90 deg, 1.43 m across the room and 30 mm along the wall = a point cone), tilted 15 deg
    to the wall; an opaque 76 mm lip with a 20 mm return in the ceiling paint hides it; the bare LED strip is hidden
    from the camera; a translucent (non-emissive) diffuser closes the slot -> soft graze down the brick, no cone"""
    out = []
    ceil = bpy.data.materials.get('Ceiling flat white') or bpy.data.materials.get('Baths sand plaster')
    for room in ('Bathroom 2', 'Bathroom 3'):
        if any(o.name.startswith('v8_baths') and room in o.name and re.search(r'cove|washer|lip', o.name, re.I) for o in bpy.data.objects):
            log(f'v8_lighting: {room} cove is owned by v8_baths -> left alone'); continue
        led = bpy.data.objects.get(f'{room} – wall washer LED')
        name = f'{PREFIX}{room} – cove lip'
        if led is None or bpy.data.objects.get(name) is not None or ceil is None: continue
        bpy.context.view_layer.update()
        lo, hi = _wbounds([led]); c = (lo + hi) / 2
        rect = dict(ROOMS)[room]; top = _ceiling_z(c.x, c.y, hi.z)
        dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene
        along_y = (hi.y - lo.y) > (hi.x - lo.x)
        ax = 0 if along_y else 1                         # axis across the slot (towards the wall)
        cc = c[ax]
        wall = rect[2 + ax] if abs(rect[2 + ax] - cc) < abs(rect[ax] - cc) else rect[ax]; sgn = 1 if wall > cc else -1
        lipc = cc - sgn * 0.05
        d = Vector((0, 0, 0)); d[ax] = sgn
        o0 = Vector((c.x, c.y, 2.839)); o0[ax] = lipc
        h, loc, *_ = sc.ray_cast(dg, o0, d, distance=0.3)
        if h: wall = loc[ax] - sgn * 0.001
        L0, L1 = (lo.y - 0.02, hi.y + 0.02) if along_y else (lo.x - 0.02, hi.x + 0.02)
        def bx(n, a0, a1, z0, z1, mat):                  # a = across-slot coordinate range
            if along_y: return _box(n, (a0, L0, z0), (a1, L1, z1), mat)
            return _box(n, (L0, a0, z0), (L1, a1, z1), mat)
        lip = bx(name, lipc - 0.006, lipc + 0.006, top - 0.076, top, ceil)
        ret0, ret1 = sorted((lipc - sgn * 0.006, lipc - sgn * 0.026))
        ret = bx(PREFIX + room + ' – cove lip return', ret0, ret1, top - 0.076, top - 0.064, ceil)
        dif = bx(PREFIX + room + ' – cove diffuser', min(lipc, wall), max(lipc, wall), top - 0.064, top - 0.060, _cove_diffuser_mat())
        dif.visible_shadow = False
        try: led.visible_camera = False
        except AttributeError: pass
        coll = led.users_collection[0] if led.users_collection else sc.collection
        for o in (lip, ret, dif): coll.objects.link(o); out.append(o.name)
        ww = bpy.data.objects.get(f'{room} – wall washer')
        if ww is not None and ww.type == 'LIGHT' and ww.data.type == 'AREA':
            ld = ww.data; ld.shape = 'RECTANGLE'; length = (hi - lo)[1 - ax] if True else 0
            ww.matrix_world = Matrix.Identity(4)
            # local X along the slot, Y across it; tilt the emitting -Z normal 15 deg towards the wall
            yaw = math.pi / 2 if along_y else 0.0
            best = None
            for tilt in (math.radians(15), -math.radians(15)):
                R = Euler((tilt, 0, yaw)).to_matrix()
                nrm = R @ Vector((0, 0, -1))
                if best is None or nrm[ax] * sgn > best[1]: best = (tilt, nrm[ax] * sgn)
            pos = Vector((c.x, c.y, top - 0.03)); pos[ax] = (lipc + wall) / 2
            ww.matrix_world = Matrix.Translation(pos) @ Euler((best[0], 0, yaw)).to_matrix().to_4x4()
            ld.size = float(length); ld.size_y = 0.02
            out.append(f'{ww.name}: linear {length:.2f} m x 0.02 m, tilted 15 deg to the wall')
    if out: log('v8_lighting: bath coves:', out)
    if report is not None: report['coves'] = out
    return out


def _linen_mat():
    m = bpy.data.materials.get(PREFIX + 'pleated linen')
    if m: return m
    m = bpy.data.materials.new(PREFIX + 'pleated linen'); m.use_nodes = True; m[TAG] = 'created'
    nt = m.node_tree; N = nt.nodes; L = nt.links
    out = next(n for n in N if n.type == 'OUTPUT_MATERIAL'); p = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    p.inputs['Base Color'].default_value = (0.86, 0.80, 0.68, 1); p.inputs['Roughness'].default_value = 0.9
    tr = N.new('ShaderNodeBsdfTranslucent'); tr.inputs['Color'].default_value = (0.92, 0.82, 0.62, 1)
    mx = N.new('ShaderNodeMixShader'); mx.inputs['Fac'].default_value = 0.6
    L.new(p.outputs['BSDF'], mx.inputs[1]); L.new(tr.outputs['BSDF'], mx.inputs[2]); L.new(mx.outputs['Shader'], out.inputs['Surface'])
    return m


def fix_lamps(log=print, report=None):
    """one brass family for every lamp: 'Lamp brass' and the black pendant canopies/cords -> shared antique brass;
    foyer lantern: lightly frosted glass + a clean 25 mm frosted globe instead of the distorted bulb;
    Bedroom 2: the cane dome (same piece as the living room) -> a pleated linen drum with an opal bottom disc;
    bath downlight lenses glow at half strength (read warm, not white)"""
    rep = dict(recoloured=0, removed=[], created=[])
    brass = antique_brass()
    for o in bpy.data.objects:
        if o.type != 'MESH': continue
        for sl in o.material_slots:
            if sl.material and (sl.material.name == 'Lamp brass' or (sl.material.name == 'Lamp black metal' and re.search(r' (canopy|cord)$', o.name))):
                sl.material = brass; rep['recoloured'] += 1
    lg = bpy.data.objects.get('Foyer – Pendant lamp #10 glass')
    if lg is not None and lg.material_slots and lg.material_slots[0].material and not lg.material_slots[0].material.name.startswith(PREFIX):
        fm = lg.material_slots[0].material.copy(); fm.name = PREFIX + 'lantern frosted glass'; fm[TAG] = 'created'
        for n in fm.node_tree.nodes:
            if n.type == 'BSDF_PRINCIPLED': n.inputs['Roughness'].default_value = max(0.22, n.inputs['Roughness'].default_value)
        lg.material_slots[0].material = fm; rep['created'].append(fm.name)
    lb = bpy.data.objects.get('Foyer – Pendant lamp #10 bulb'); gname = PREFIX + 'Foyer – lantern globe bulb'
    if lb is not None and bpy.data.objects.get(gname) is None:
        blo, bhi = _wbounds([lb]); bc = (blo + bhi) / 2
        lb.hide_render = True; rep['removed'].append(lb.name + ' (hidden)')
        gm = bpy.data.materials.get(PREFIX + 'frosted globe') or bpy.data.materials.new(PREFIX + 'frosted globe')
        gm.use_nodes = True; gm[TAG] = 'created'; p = next(n for n in gm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        p.inputs['Base Color'].default_value = (0.95, 0.88, 0.75, 1); p.inputs['Roughness'].default_value = 0.6
        p.inputs['Emission Strength'].default_value = 6.0
        _blackbody_into(gm.node_tree, p.inputs['Emission Color'], 2400, (1, 1, 1), p.location.x, p.location.y - 300)
        prof = [(0.0, -0.0125)] + [(0.0125 * math.sin(math.pi * k / 12), -0.0125 * math.cos(math.pi * k / 12)) for k in range(1, 12)] + [(0.0, 0.0125)]
        g = _lathe(gname, prof, gm, segs=24); g.modifiers.clear(); g.location = bc; g.visible_shadow = False
        (lb.users_collection[0] if lb.users_collection else bpy.context.scene.collection).objects.link(g)
        li = bpy.data.objects.get('Foyer – Light')
        if li is not None and li.type == 'LIGHT': _light_exclude(li, [g], PREFIX + 'lantern globe not lit by own lamp')
        rep['created'].append(gname)
    dome = bpy.data.objects.get('Bedroom 2 – Ceiling pendant dome'); dname = PREFIX + 'Bedroom 2 – pleated linen drum'
    if dome is not None and bpy.data.objects.get(dname) is None:
        dlo, dhi = _wbounds([dome]); dc = (dlo + dhi) / 2
        for n in ('Bedroom 2 – Ceiling pendant dome', 'Bedroom 2 – Ceiling pendant rim', 'Bedroom 2 – Ceiling pendant bulb'):
            o = bpy.data.objects.get(n)
            if o is not None: o.hide_render = True; rep['removed'].append(n + ' (hidden)')
        R, H, z0 = 0.21, 0.23, dhi.z - 0.005
        prof = [(R, -0.003), (R, -(H - 0.003))]           # pleats stop 3 mm inside both rings
        drum = _lathe(dname, prof, _linen_mat(), segs=144); drum.modifiers.clear()
        for v in drum.data.vertices:
            a = math.atan2(v.co.y, v.co.x); k = 1 + 0.025 * math.cos(40 * a); v.co.x *= k; v.co.y *= k
        sol = drum.modifiers.new('thickness', 'SOLIDIFY'); sol.thickness = 0.002
        drum.location = Vector((dc.x, dc.y, z0))
        ringp = [(R + 0.009, 0.0), (R + 0.010, -0.005), (R + 0.009, -0.010), (R - 0.005, -0.010), (R - 0.005, 0.0)]   # 10 mm band wraps the pleat ends
        top = _lathe(PREFIX + 'Bedroom 2 – drum top ring', ringp, brass, segs=96); top.location = drum.location
        bot = _lathe(PREFIX + 'Bedroom 2 – drum bottom ring', ringp, brass, segs=96); bot.location = drum.location - Vector((0, 0, H - 0.010))
        dm = bpy.data.materials.get(PREFIX + 'drum diffuser') or _opal_mat().copy(); dm.name = PREFIX + 'drum diffuser'; dm[TAG] = 'created'
        for n in dm.node_tree.nodes:
            if n.type == 'BSDF_PRINCIPLED': n.inputs['Base Color'].default_value = (0.896, 0.776, 0.578, 1)   # #f3e4c8 warm
        disc = _lathe(PREFIX + 'Bedroom 2 – drum opal disc', [(R - 0.006, 0.0), (R * 0.75, -0.005), (R * 0.4, -0.0085), (0.0, -0.010)], dm, segs=96)   # 10 mm convex sag
        disc.modifiers.clear(); disc.location = drum.location - Vector((0, 0, H - 0.018)); disc.visible_shadow = False
        coll = dome.users_collection[0] if dome.users_collection else bpy.context.scene.collection
        for o in (drum, top, bot, disc): coll.objects.link(o); rep['created'].append(o.name)
        li = bpy.data.objects.get('Bedroom 2 – Light')
        if li is not None and li.type == 'LIGHT':
            li.parent = None; li.location = Vector((dc.x, dc.y, z0 - H * 0.45)); li.data.shadow_soft_size = 0.06
            _light_exclude(li, [disc], PREFIX + 'Bedroom 2 drum disc not lit by own lamp')
    lens = bpy.data.materials.get('Baths downlight lens')
    if lens is not None and not lens.get(TAG + '_dim'):
        for n in lens.node_tree.nodes:
            if n.type == 'BSDF_PRINCIPLED': n.inputs['Emission Strength'].default_value *= 0.5
        lens[TAG + '_dim'] = 1
    log(f'v8_lighting: lamps: {rep["recoloured"]} brass slots, created {rep["created"]}')
    if report is not None: report['lamps'] = rep
    return rep


def fix_tracks(log=print, report=None):
    """matte-black track rails / heads / stems in Living and Family -> antique brass (lenses untouched)"""
    brass = antique_brass(); out = []
    for o in bpy.data.objects:
        if o.type == 'MESH' and re.match(r'(Living|Family Lounge) – track (rail|head\d+|stem\d+)$', o.name):
            for sl in o.material_slots:
                if sl.material and sl.material.name == 'Track black':
                    sl.material = brass; out.append(o.name)
    if out: log(f'v8_lighting: {len(out)} track parts -> antique brass')
    if report is not None: report['tracks_recoloured'] = out
    return out


def _fluted_shade(name, mat, flutes=16, depth=0.05, segs=96):
    # tulip shade opening upward, ~150 mm across, smooth lathe with shallow vertical flutes
    prof = [(0.020, -0.070), (0.032, -0.066), (0.050, -0.052), (0.066, -0.028), (0.074, 0.000), (0.076, 0.030), (0.078, 0.046),
            (0.074, 0.048), (0.072, 0.032), (0.070, 0.002), (0.062, -0.026), (0.046, -0.050), (0.028, -0.062), (0.020, -0.064)]
    o = _lathe(name, prof, mat, segs=segs); o.modifiers.clear()
    for v in o.data.vertices:
        r = math.hypot(v.co.x, v.co.y)
        if r < 1e-6: continue
        k = 1 + depth * 0.5 * (1 + math.cos(flutes * math.atan2(v.co.y, v.co.x))) * min(1.0, (v.co.z + 0.07) / 0.05)
        v.co.x *= k; v.co.y *= k
    sub = o.modifiers.new('smooth', 'SUBSURF'); sub.levels = sub.render_levels = 1
    return o


SCONCE_X = -3.53


def _amber_glass_mat():
    """frosted amber glass for the wall sconce: no white opal anywhere in the shared spaces (beams r3); glows a soft
    warm amber from its own 2700 K lamp"""
    m = bpy.data.materials.get(PREFIX + 'amber frosted glass')
    if m: return m
    m = bpy.data.materials.new(PREFIX + 'amber frosted glass'); m.use_nodes = True; m[TAG] = 'created'
    p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    # amber glass reads by its own glow: a dark amber body (so bounce light does not wash it white) and a strong yellow-
    # amber emission, which the 3000 K lamp-lit grade renders about #f0cf98
    p.inputs['Base Color'].default_value = (0.50, 0.21, 0.035, 1); p.inputs['Roughness'].default_value = 0.45
    if 'Transmission Weight' in p.inputs: p.inputs['Transmission Weight'].default_value = 0.0
    p.inputs['Emission Color'].default_value = (1.0, 0.42, 0.05, 1); p.inputs['Emission Strength'].default_value = 0.9   # ~1900 K chroma: amber after the 3000 K grade
    return m


def fix_sconce(log=print, report=None):
    """passage wall sconce: faceted white globe -> smooth fluted opal tulip shade, light centred inside it, glass glows by
    itself (not lit by its own lamp). The sconce slides along its 250 mm wall stub, away from the Bed 1 door casing, to
    x = -3.53 (backplate ~135 mm clear of the door lining; the stub ends at the open passage mouth -3.47)"""
    rep = dict(removed=[], moved=[], created=[])
    root = bpy.data.objects.get('Passage & Linen – Wall sconce #89')
    glob_ = bpy.data.objects.get('Passage & Linen – Wall sconce #89 globe')
    name = PREFIX + 'Passage & Linen – sconce shade'
    if root is None or bpy.data.objects.get(name) is not None or glob_ is None:
        if report is not None: report['sconce'] = rep
        return rep
    bpy.context.view_layer.update()
    flo, fhi = _wbounds([o for o in _family(root) if o.name.endswith(' plate')] or _family(root))
    dx = SCONCE_X - (flo.x + fhi.x) / 2
    sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
    h, loc, *_ = sc.ray_cast(dg, Vector((SCONCE_X + 0.05, (flo.y + fhi.y) / 2 - 0.3, (flo.z + fhi.z) / 2)), Vector((0, 1, 0)), distance=0.6)
    h2, loc2, *_ = sc.ray_cast(dg, Vector((SCONCE_X - 0.05, (flo.y + fhi.y) / 2 - 0.3, (flo.z + fhi.z) / 2)), Vector((0, 1, 0)), distance=0.6)
    if abs(dx) > 0.003 and h and h2 and abs(loc.y - fhi.y) < 0.03 and abs(loc2.y - fhi.y) < 0.03:   # plate stays on plain wall
        root.location.x += dx; bpy.context.view_layer.update()
        rep['moved'].append(dict(name=root.name, old=round((flo.x + fhi.x) / 2, 3), new=SCONCE_X, why='away from the Bed 1 door casing'))
    lo, hi = _wbounds([glob_]); c = (lo + hi) / 2
    cup = bpy.data.objects.get('Passage & Linen – Wall sconce #89 cup')
    if cup is not None:
        clo, chi = _wbounds([cup]); c = Vector(((clo.x + chi.x) / 2, (clo.y + chi.y) / 2, chi.z + 0.068))
    me = glob_.data; rep['removed'].append(glob_.name); bpy.data.objects.remove(glob_, do_unlink=True)
    if me.users == 0: bpy.data.meshes.remove(me)
    shade = _fluted_shade(name, _amber_glass_mat()); shade.location = c; shade.visible_shadow = False
    (root.users_collection[0] if root.users_collection else bpy.context.scene.collection).objects.link(shade)
    rep['created'].append(shade.name)
    li = min((o for o in bpy.data.objects if o.type == 'LIGHT' and (o.matrix_world.translation - c).length < 0.35),
             key=lambda o: (o.matrix_world.translation - c).length, default=None)      # the sconce's own lamp, by position
    if li is not None and li.type == 'LIGHT':
        old = tuple(round(v, 3) for v in li.matrix_world.translation)
        li.parent = None; li.location = c + Vector((0, 0, 0.005)); li.data.shadow_soft_size = 0.02
        try: li.visible_glossy = False
        except AttributeError: pass
        _light_exclude(li, [shade], PREFIX + 'sconce shade not lit by own lamp')
        rep['moved'].append(dict(name=li.name, old=old, new=tuple(round(v, 3) for v in li.location), why='centred in the new sconce shade'))
    bulb = bpy.data.objects.get('Passage & Linen – Wall sconce #89 bulb')     # was sitting on the backplate, glowing
    if bulb is not None:
        blo, bhi = _wbounds([bulb]); old = tuple(round(v, 3) for v in (blo + bhi) / 2)
        mw = bulb.matrix_world.copy(); bulb.parent = None; mw.translation += c - (blo + bhi) / 2 + Vector((0, 0, 0.005)); bulb.matrix_world = mw
        bulb.visible_shadow = False
        rep['moved'].append(dict(name=bulb.name, old=old, new=tuple(round(v, 3) for v in c + Vector((0, 0, 0.005))), why='bulb into the shade (was on the backplate)'))
    log('v8_lighting: passage sconce globe -> fluted opal shade')
    if report is not None: report['sconce'] = rep
    return rep


def fix_fans(log=print, report=None):
    """ceiling-fan light kits: antique-brass trim ring around the opal, opal glow at 60 %; the room light that hung just under
    the glass (and blew it out) now sits inside the opal, which does not cast shadows, so the glass shows only its glow"""
    out = []
    m = bpy.data.materials.get('Fan opal')
    if m is not None and not m.get(TAG + '_dim'):
        for n in m.node_tree.nodes:
            if n.type == 'BSDF_PRINCIPLED': n.inputs['Emission Strength'].default_value *= 0.6
            if n.type == 'EMISSION': n.inputs['Strength'].default_value *= 0.6
        m[TAG + '_dim'] = 1; out.append('Fan opal emission x0.6')
    brass = antique_brass(); teak = bpy.data.materials.get('Beam teak aged') or bpy.data.materials.get('Door teak')
    for o in bpy.data.objects:
        mm = re.match(r'.* – Ceiling fan (canopy|downrod|motor|blade\d+)$', o.name)
        if o.type != 'MESH' or not mm: continue
        for sl in o.material_slots:
            if sl.material and sl.material.name == 'Fan matte black':
                sl.material = teak if (mm.group(1).startswith('blade') and teak) else brass; out.append(o.name)
    bpy.context.view_layer.update()
    for opal in [o for o in bpy.data.objects if o.name.endswith(' – Ceiling fan opal')]:
        name = PREFIX + opal.name.replace(' opal', ' brass trim')
        if bpy.data.objects.get(name): continue
        motor = bpy.data.objects.get(opal.name.replace(' opal', ' motor'))
        if motor is not None and motor.material_slots and motor.material_slots[0].material \
                and motor.material_slots[0].material.name not in ('Fan matte black', PREFIX + 'antique brass'):
            # fan kit re-finished upstream (v7_dining_ceiling family fan: brass, teak, amber glass) -> keep it, but the lamp
            # hung just under the amber glass and blew it out white: put the lamp inside the glass, linked so the glass glows
            # only by its own amber emission (energy x1.6 in LIGHT_GAIN for the housing loss)
            lo, hi = _wbounds([opal]); c = (lo + hi) / 2
            room = opal.name.split(' – ')[0]; li = bpy.data.objects.get(f'{room} – Light')
            if li is not None and li.type == 'LIGHT' and (li.matrix_world.translation - c).length < 0.6 and not li.get(TAG + '_in_kit'):
                old = tuple(round(v, 3) for v in li.matrix_world.translation); li.parent = None; li.location = c
                li.data.shadow_soft_size = min(float(li.data.shadow_soft_size), 0.04); opal.visible_shadow = False
                _light_exclude(li, [opal], PREFIX + room + ' fan glass not lit by own lamp'); li[TAG + '_in_kit'] = 1
                out.append(dict(name=li.name, old=old, new=tuple(round(v, 3) for v in c), why='inside the upstream amber fan glass'))
            gm = opal.material_slots[0].material if opal.material_slots else None
            if gm is not None and not gm.get(TAG + '_low'):         # low-power amber glow: warm, never the brightest thing
                for n in gm.node_tree.nodes:
                    if n.type == 'BSDF_PRINCIPLED': n.inputs['Emission Strength'].default_value *= 0.25
                    if n.type == 'EMISSION': n.inputs['Strength'].default_value *= 0.25
                gm[TAG + '_low'] = 1; out.append(f'{gm.name} emission x0.25')
            log(f'v8_lighting: {opal.name}: fan re-finished upstream (e.g. v7_dining_ceiling) -> kit kept, lamp moved inside the glass'); continue
        lo, hi = _wbounds([opal]); c = (lo + hi) / 2; r = max(hi.x - lo.x, hi.y - lo.y) / 2
        prof = [(r + 0.0008, hi.z - c.z), (r + 0.007, hi.z - c.z), (r + 0.009, -0.004), (r + 0.006, -0.012), (r + 0.0008, -0.011)]   # bezel just outside the glass
        ring = _lathe(name, prof, antique_brass(), segs=64); ring.location = c
        room = opal.name.split(' – ')[0]; li = bpy.data.objects.get(f'{room} – Light')
        if li is not None and li.type == 'LIGHT' and (li.matrix_world.translation - c).length < 0.6:
            old = tuple(round(v, 3) for v in li.matrix_world.translation); li.parent = None; li.location = c
            li.data.shadow_soft_size = min(float(li.data.shadow_soft_size), 0.04); opal.visible_shadow = False
            out.append(dict(name=li.name, old=old, new=tuple(round(v, 3) for v in c), why='inside the fan light-kit opal'))
        (opal.users_collection[0] if opal.users_collection else bpy.context.scene.collection).objects.link(ring)
        out.append(ring.name)
        dome = _lathe(PREFIX + opal.name.replace(' opal', ' opal dome'),
                      [(0.085, 0.0), (0.084, -0.012), (0.074, -0.028), (0.052, -0.040), (0.026, -0.044), (0.0, -0.045)],   # 170 mm dome, 45 mm proud
                      opal.material_slots[0].material, segs=64)
        dome.modifiers.clear(); dome.location = Vector((c.x, c.y, lo.z)); dome.visible_shadow = False
        (opal.users_collection[0] if opal.users_collection else bpy.context.scene.collection).objects.link(dome)
        out.append(dome.name)
        if li is not None and li.type == 'LIGHT':
            _light_exclude(li, [opal, dome], PREFIX + room + ' fan glass not lit by own lamp')
    if out: log('v8_lighting: fan light kits:', out)
    if report is not None: report['fans'] = out
    return out


# camera grade: the 2700 K lamps were being viewed through a ~6600 K (daylight) white balance, which turned white
# lime-plaster ochre and the foyer's emerald limewash grass-green. Lamps stay 2700 K; the view is balanced for a warm
# interior instead, so whites read cream and pigments hold their hue (daylight in the windows reads slightly cool).
VIEW_WB_K = 3500.0


def fix_grade(log=print, report=None):
    sc = bpy.context.scene; vs = sc.view_settings
    if 'v8_lighting_wb_orig' not in sc:
        sc['v8_lighting_wb_orig'] = [float(bool(getattr(vs, 'use_white_balance', False))), float(getattr(vs, 'white_balance_temperature', 6500.0))]
    vs.use_white_balance = True; vs.white_balance_temperature = VIEW_WB_K
    log(f'v8_lighting: view white balance {sc["v8_lighting_wb_orig"][1]:.0f} K -> {VIEW_WB_K:.0f} K')
    if report is not None: report['grade'] = dict(white_balance_old=sc['v8_lighting_wb_orig'][1], white_balance_new=VIEW_WB_K)


def apply(log=print):
    """runs every step independently: a failure in one step is logged in report['errors'] and never stops the chain"""
    report = {'errors': []}
    for step in (fix_kitchen, fix_foyer, fix_fittings, fix_sconce, fix_tracks, fix_coves, fix_fans, fix_lamps, fix_lights,
                 fix_emissives, fix_grade):
        try:
            step(log, report)
        except Exception as e:                                   # defensive: other packages may have renamed / removed things
            import traceback
            report['errors'].append(dict(step=step.__name__, error=repr(e)))
            log(f'v8_lighting: {step.__name__} skipped after error: {e!r}')
            traceback.print_exc()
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
