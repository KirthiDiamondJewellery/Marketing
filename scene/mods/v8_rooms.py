"""v8 package 'rooms': placement, design-rule and material fixes in Bedroom 2, Bedroom 3, the Master Bedroom/balcony, the Maid's room/bath,
the West Balcony (seen through the utility window) and the curtains flat-wide (audit findings #7 #13 #16 #17 #19 #21 #36 #40 #42 #43 #45).

    import v8_rooms; report = v8_rooms.apply()          # on whatever blend is open (idempotent, guarded by scene['v8_rooms_applied'])
    python3 v8_rooms.py in.blend out.blend               # CLI; also writes v8_rooms.json next to this file

Every object this module creates is named 'v8_rooms ...'. Objects are found by name; anything missing is skipped and logged, so the module can
run before or after the other v7/v8 mods.

Render-time consistency with mods/v6_doors.py (walk3.py applies it at render time): v6 nudges 'Bedroom 2 – Chair #100' and
'Bedroom 2 – Pouf #102'. Both are removed here (Bedroom 2 is re-planned for 0.9 m walkways), so v6 just logs them as missing and nothing in
Bedroom 2 moves after this module. If v6_doors.py ever gains a Bedroom 2 bed-group nudge it must be dropped: the bed group is already
re-planned here (scene['v8_rooms_bed2_replanned'] = 1). The v6 Bathroom 1 door and Bedroom 1 nudges are untouched.
"""
import bpy, bmesh, math, os, sys, json
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__)); S = os.path.dirname(HERE)
for _p in (HERE, os.path.join(S, 'tools')):
    if _p not in sys.path: sys.path.insert(0, _p)

P = 'v8_rooms '
WALL_GAP = 0.025                        # curtain rods / stacks stop 2-3 cm off the side walls

R = {'removed': [], 'moved': [], 'created': [], 'modified': [], 'skipped': [], 'notes': []}
_log = print


# ---------------------------------------------------------------- helpers
def get(name):
    o = bpy.data.objects.get(name)
    if o: return o
    for q in bpy.data.objects:                                # tolerate '.001' suffixes from appends
        if q.name.startswith(name + '.') and q.name[len(name) + 1:].isdigit(): return q
    if not name.startswith('v8_wallfix '):                    # openings rebuilt by v8_wallfix (runs before this package)
        return bpy.data.objects.get('v8_wallfix ' + name)
    return None

def wallfix(): return bool(bpy.context.scene.get('v8_wallfix_applied')) or any(o.name.startswith('v8_wallfix ') for o in bpy.data.objects)

def need(name, why):
    o = get(name)
    if not o: R['skipped'].append(f'{name}: missing ({why})'); _log('v8_rooms: missing', name, '-', why)
    return o

def fam(o): return [o] + list(o.children_recursive)
def meshes(o): return [q for q in fam(o) if q.type == 'MESH']

def upd(): bpy.context.view_layer.update()

def bounds(objs):
    lo = Vector((1e9,) * 3); hi = Vector((-1e9,) * 3)
    for q in objs:
        if q.type != 'MESH': continue
        for c in q.bound_box:
            w = q.matrix_world @ Vector(c)
            lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
    return lo, hi

def fb(o): return bounds(meshes(o))
def r3(v): return [round(x, 3) for x in v]

def move(o, d, why):
    d = Vector(d)
    if d.length < 1e-6: return
    o.matrix_world = Matrix.Translation(d) @ o.matrix_world; upd()
    R['moved'].append({'name': o.name, 'delta': r3(d), 'why': why})
    _log('v8_rooms: moved', o.name, r3(d), '-', why)

def delete(o, why):
    names = [q.name for q in fam(o)]
    for q in reversed(fam(o)): bpy.data.objects.remove(q, do_unlink=True)
    R['removed'].append({'name': names[0], 'parts': names[1:], 'why': why}); _log('v8_rooms: removed', names[0], '-', why)

def link(o):
    bpy.context.scene.collection.objects.link(o); return o

def created(o, why):
    R['created'].append({'name': o.name, 'why': why}); _log('v8_rooms: created', o.name)

_BVH = {}
def walls_bvh():
    if 'w' in _BVH: return _BVH['w']
    w = get('Walls')
    if not w: _BVH['w'] = None; return None
    dg = bpy.context.evaluated_depsgraph_get(); ev = w.evaluated_get(dg); me = ev.to_mesh()
    vs = [w.matrix_world @ v.co for v in me.vertices]; ps = [tuple(p.vertices) for p in me.polygons]
    ev.to_mesh_clear(); _BVH['w'] = BVHTree.FromPolygons(vs, ps); return _BVH['w']

def wall_dist(origin, direction, maxd=12.0):
    b = walls_bvh()
    if not b: return None
    hit = b.ray_cast(Vector(origin), Vector(direction).normalized(), maxd)
    return hit[3] if hit[0] is not None else None

def ground_z(x, y, exclude=()):
    """highest surface under (x, y) among floor-like objects (raycast down from 1.5 m)"""
    dg = bpy.context.evaluated_depsgraph_get(); best = None
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.name in exclude or not (o.name.startswith('Floor') or 'soil' in o.name.lower()): continue
        hit, loc, *_ = o.evaluated_get(dg).ray_cast(o.matrix_world.inverted() @ Vector((x, y, 1.5)), o.matrix_world.inverted().to_3x3() @ Vector((0, 0, -1)))
        if hit:
            z = (o.matrix_world @ loc).z
            if best is None or z > best: best = z
    return best

def copy_mat(src_name, new_name):
    m = bpy.data.materials.get(new_name)
    if m: return m
    src = bpy.data.materials.get(src_name)
    if not src: return None
    m = src.copy(); m.name = new_name; R['created'].append({'name': 'material ' + new_name, 'why': f'copy of {src_name}'}); return m

def swap_mat(o, old, new, why):
    n = 0
    for q in meshes(o):
        if new and q.data.users > 1 and any(s.material and s.material.name == old and s.link == 'DATA' for s in q.material_slots):
            q.data = q.data.copy()                                             # never recolour another room's shared mesh
        for s in q.material_slots:
            if s.material and s.material.name == old and new:
                s.material = new; n += 1
    if n: R['modified'].append({'name': o.name, 'change': f'material {old} -> {new.name}', 'why': why}); _log('v8_rooms:', o.name, old, '->', new.name)
    return n

def drop_to_floor(o, extra=(), why='#40 floating', floor=0.0):
    lo, _ = fb(o); dz = floor - lo.z
    if abs(dz) < 0.002: return 0.0
    for q in (o, *extra):
        if q: move(q, (0, 0, dz), why)
    return dz


# ---------------------------------------------------------------- Bedroom 2  (#16, #19, #40, #45)
BED2_PATH = 0.90        # walkway beside the bed to the open (south) half of the balcony slider, and along the bed foot
BED2_QUEEN = 1.75       # frame width: the 2.10 m king frame cannot leave 0.9 m walkways in a 4.30 x 3.35 m room with a 0.71 m wardrobe

def bedroom2():
    """Re-plan. Constraints in the 4.30 x 3.35 m room: wardrobe on the east wall (front x=-4.357), slider to the balcony on the west wall
    (open half y -5.0..-4.1), doors to the passage and Bathroom 2 in the north wall. King frame 2.10 + 0.9 m path to the slider + 0.75 m in
    front of the wardrobe does not fit (3.75 > 3.51), so the frame becomes a queen (1.75 m, scaled about its centre). Bed head stays on the
    south wall: 0.90 m clear to the west curtains, >= 0.75 m in front of the wardrobe. Bed foot -> north wall leaves 1.23 m, so the 0.50 m
    oak desk + chair (which left 0.26 m) become a slim 0.32 m teak writing desk with a cane stool tucked under it: 0.9 m along the bed foot.
    East nightstand (blocked wardrobe drawer 3) -> wall-hung teak ledge + brass sconce south of the wardrobe; pouf removed (no free spot)."""
    bed = need('Bedroom 2 – Bed #95', 'bed 2 re-plan'); wr = need('Bedroom 2 – Wardrobe #98', 'bed 2 re-plan')
    if not (bed and wr): return
    ns_w, ns_wl = get('Bedroom 2 – Nightstand #96'), get('Bedroom 2 – Nightstand #96 lamp')
    rug = get('Bedroom 2 – Rug #94'); cur = get('Bedroom 2 – Curtains #103')
    for n, w in (('Bedroom 2 – Nightstand #97 lamp', 'lamp of the removed nightstand'),
                 ('Bedroom 2 – Nightstand #97', '#19 stood in front of wardrobe drawer 3; no room east of the re-planned bed'),
                 ('Bedroom 2 – Pouf #102', 'no free spot once the 0.9 m walkways are kept (calm, uncluttered)'),
                 ('Bedroom 2 – Chair #100', '#16 replaced by a cane stool that tucks fully under the slim desk'),
                 ('Bedroom 2 – Table #99', '#16 replaced by a 0.32 m deep teak writing desk (0.9 m walkway along the bed foot)')):
        o = get(n)
        if o: delete(o, w)
    if ns_w: drop_to_floor(ns_w, (ns_wl,))                                     # #40
    # corrected walls (WD-04 M6): a 250 RCC column projects 150 into Bed 2 at the NE (x > -3.719, y > -3.12) and the widened passage
    # door's leaf parks along it. Slide the wardrobe south until it clears both (it then just fits against the south wall).
    obst = [o for o in bpy.data.objects if o.parent is None and o.name.startswith('v8_wallfix M6')]
    leaf = get('Door Passage & Linen – Bed 2 leaf')
    wlo, whi = fb(wr)
    lim = min([bounds([o])[0].y for o in obst if bounds([o])[0].x < whi.x] + ([fb(leaf)[0].y] if leaf and fb(leaf)[0].x < whi.x + 0.1 else []) + [whi.y + 1])
    if lim < whi.y + 1 and whi.y > lim - 0.0015:
        sw2 = wall_dist(((wlo.x + whi.x) / 2, (wlo.y + whi.y) / 2, 1.2), (0, -1, 0))
        floor_y = (wlo.y + whi.y) / 2 - sw2 if sw2 else wlo.y - 0.3
        dy = (lim - 0.0015) - whi.y
        span = (lim - 0.0015) - (floor_y + 0.001)
        if span < whi.y - wlo.y:                                              # a touch too long: trim its length (about 1 %)
            k = span / (whi.y - wlo.y); cy = (wlo.y + whi.y) / 2
            wr.matrix_world = Matrix.Translation((0, cy, 0)) @ Matrix.Diagonal((1, k, 1, 1)) @ Matrix.Translation((0, -cy, 0)) @ wr.matrix_world; upd()
            R['modified'].append({'name': wr.name, 'change': f'length {whi.y - wlo.y:.3f} -> {span:.3f} m', 'why': 'fit between the south wall and the M6 column'})
            wlo, whi = fb(wr)
        move(wr, (0, (lim - 0.0015) - whi.y, 0), 'corrected walls: clear of the M6 RCC column and the rebuilt passage-door leaf')
    wlo, whi = fb(wr); front = wlo.x
    blo, bhi = fb(bed); W = bhi.x - blo.x
    if W > BED2_QUEEN + 0.01:                                                  # king -> queen about the bed centre
        cx = (blo.x + bhi.x) / 2; k = BED2_QUEEN / W
        bed.matrix_world = Matrix.Translation((cx, 0, 0)) @ Matrix.Diagonal((k, 1, 1, 1)) @ Matrix.Translation((-cx, 0, 0)) @ bed.matrix_world; upd()
        R['modified'].append({'name': bed.name, 'change': f'frame width {W:.3f} -> {BED2_QUEEN:.3f} m (king -> queen, scaled in x about its centre)', 'why': '#19 0.9 m walkways'})
        blo, bhi = fb(bed)
    cxw = fb(cur)[1].x if cur else -7.763
    x0 = cxw + BED2_PATH                                                       # bed west edge
    dx = x0 - blo.x
    nlo, nhi = fb(ns_w) if ns_w else (None, None)
    for o in (bed, rug):
        if o: move(o, (dx, 0, 0), '#19 bed: 0.9 m path to the balcony slider on the west, >= 0.75 m in front of the wardrobe on the east')
    blo, bhi = fb(bed)
    if rug:                                                                    # rug centred on the bed
        rlo, rhi = fb(rug); move(rug, ((blo.x + bhi.x) / 2 - (rlo.x + rhi.x) / 2, 0, 0), 'rug centred under the re-planned bed')
    if ns_w:
        nlo, nhi = fb(ns_w); d = Vector(((blo.x - 0.03) - nhi.x, 0, 0))
        for o in (ns_w, ns_wl):
            if o: move(o, d, 'west nightstand beside the re-planned bed head')
    R['notes'].append(f'Bedroom 2: bed x {blo.x:.3f}..{bhi.x:.3f}; path to the west curtains {blo.x - cxw:.3f} m; clear in front of the wardrobe {front - bhi.x:.3f} m')
    # ledge + sconce east of the bed head, south of the wardrobe footprint (its doors and drawers still open)
    sw = wall_dist((bhi.x + 0.2, blo.y + 0.5, 1.0), (0, -1, 0))
    wall_y = (blo.y + 0.5 - sw) if sw else blo.y - 0.04
    lx0, lx1 = bhi.x + 0.05, bhi.x + 0.33
    depth = min(0.20, (wlo.y - 0.03) - wall_y)
    teak = bpy.data.materials.get('cg_wood_8a5a33_teak_veneer')
    # the wardrobe now reaches the south wall (M6 column), so the east side keeps only a wall sconce, clear of the wardrobe doors' swing
    if True:
        try:
            import lamps
            sc = lamps.make_sconce(P + 'Bedroom 2 sconce', 'shade')
            sx = min(bhi.x + 0.10, front - 0.54 - 0.115)              # door leaf 0.54 m swings to front-0.54; sconce half-width 0.10
            sc.matrix_world = Matrix.Translation((sx, wall_y + 0.001, 1.22)) @ Matrix.Rotation(math.pi, 4, 'Z')
            created(sc, '#19 antique-brass wall sconce beside the bed head (reading light), outside the wardrobe door swing')
        except Exception as e: R['skipped'].append(f'Bedroom 2 sconce: {e}')
    # slim writing desk + cane stool on the north wall between the two doors
    nw = wall_dist(((blo.x + bhi.x) / 2, bhi.y + 0.3, 1.0), (0, 1, 0))
    north = (bhi.y + 0.3 + nw) if nw else -2.013
    DD = max(0.30, min(0.34, (north - bhi.y) - BED2_PATH - 0.005))
    try:
        import casegoods, seating
        dk = casegoods.make_table(P + 'Bedroom 2 writing desk', 1.10, DD, 0.76, 'desk', '#8a5a33')
        dcx = -5.95
        dk.matrix_world = Matrix.Translation((dcx, north - 0.005 - DD / 2, 0)); upd()
        for q in meshes(dk):
            for s in q.material_slots:
                if s.material and s.material.name.startswith('cg_wood_') and s.material.name.endswith('_gen'):
                    s.material = _desk_teak()
        created(dk, f'#16 slim teak writing desk 1.10 x {DD:.2f} m (front {north - 0.005 - DD:.3f}; bed foot {bhi.y:.3f})')
        st = seating.make_stool(P + 'Bedroom 2 desk stool', 0.46, '#8a5a33', None); upd()
        slo, shi = fb(st); ks = min(1.0, (DD - 0.012) / (shi.y - slo.y))          # fits fully under the desk top
        st.matrix_world = Matrix.Diagonal((ks, ks, ks, 1)) @ st.matrix_world; upd(); slo, shi = fb(st)
        st.matrix_world = Matrix.Translation((dcx + 0.12 - (slo.x + shi.x) / 2, (north - 0.008) - shi.y, 0)) @ st.matrix_world; upd()
        # stool front must not reach into the walkway
        slo, shi = fb(st); over = slo.y - (bhi.y + BED2_PATH)
        created(st, f'#16 teak and cane stool tucked under the desk (front y {slo.y:.3f}, walkway {slo.y - bhi.y:.3f} m)')
        lamp = get('Bedroom 2 – Table lamp #101')
        if lamp:
            llo, lhi = fb(lamp); dlo, dhi = fb(dk)
            move(lamp, ((dlo.x + 0.22) - (llo.x + lhi.x) / 2, (north - 0.015) - lhi.y, dhi.z - llo.z), 'onto the west end of the new desk (shade 1.5 cm off the wall)')
        import decor
        bk = decor.make_books(P + 'Bedroom 2 desk books', 3, 0.21); blo2, bhi2 = fb(bk); dlo, dhi = fb(dk)
        bk.matrix_world = Matrix.Translation(((dhi.x - 0.2) - (blo2.x + bhi2.x) / 2, (dlo.y + dhi.y) / 2 + 0.01 - (blo2.y + bhi2.y) / 2, dhi.z - blo2.z)) @ Matrix.Rotation(math.radians(-7), 4, 'Z') @ bk.matrix_world
        upd(); created(bk, 'styling: a short stack of cloth-bound books on the desk')
        art = decor.make_art(P + 'Bedroom 2 desk art', 0.56, 0.76, 'miniature', 'teak', 0)  # Pichwai teal lotus pond with cows (walk-in uses the night pond) over the desk (calm, Indian; leaf mural is on the bed wall)
        art.matrix_world = Matrix.Translation(((dlo.x + dhi.x) / 2 + 0.13, north - 0.002, 1.68)); upd()   # wall at +Y already; clear of the lamp shade
        created(art, 'styling: one framed warm abstract over the desk, teak frame')
    except Exception as e:
        import traceback; traceback.print_exc(); R['skipped'].append(f'Bedroom 2 desk: {e!r}')
    bpy.context.scene['v8_rooms_bed2_replanned'] = 1


def _desk_teak():
    m = copy_mat('cg_wood_8a5a33_teak_veneer', P + 'desk teak')
    mp = next((n for n in m.node_tree.nodes if n.type == 'MAPPING'), None) if m else None
    if mp: mp.inputs['Rotation'].default_value[2] = math.pi / 2               # grain along the desk length, as on the oak desks
    return m


def _teak_box(name, size, loc, material, bevel=0.003):
    bm = bmesh.new(); bm.loops.layers.uv.new('UVMap'); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, profile=0.5, affect='EDGES', clamp_overlap=True)
    uv = bm.loops.layers.uv.active                                             # world-size UVs (1 UV unit = 1 m) so the grain is not stretched
    for f in bm.faces:
        nx, ny, nz = (abs(c) for c in f.normal)
        for l in f.loops:
            co = l.vert.co
            l[uv].uv = (co.x, co.y) if nz >= max(nx, ny) else ((co.x, co.z) if ny >= nx else (co.y, co.z))
    import random; rng = random.Random(name)
    cg = bm.loops.layers.float_color.new('cg')                                 # casegoods convention: R = board tone, G = wear in recesses
    for f in bm.faces:
        tone = rng.uniform(0.9, 1.02)
        for l in f.loops: l[cg] = (tone, 0.0, 0.0, 1.0)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    if material: me.materials.append(material)
    o = link(bpy.data.objects.new(name, me)); o.location = loc; return o


def wood_swaps(desk, chair, room):
    if desk:
        m = copy_mat('cg_wood_8a5a33_teak_veneer', P + 'desk teak')
        if m:
            mp = next((n for n in m.node_tree.nodes if n.type == 'MAPPING'), None)
            if mp: mp.inputs['Rotation'].default_value[2] = math.pi / 2     # same grain direction as the oak desk material
            swap_mat(desk, 'cg_wood_c7a274_oak_veneer_01', m, '#45 desk teak, not blonde oak')
    if chair:
        m = bpy.data.materials.get(P + 'chair teak')
        if not m:
            m = copy_mat('seat_wood_c7a274', P + 'chair teak')
            if m:
                nt = m.node_tree
                for n in nt.nodes:
                    if n.type == 'TEX_IMAGE' and n.image and 'oak_veneer_01' in n.image.name:
                        im = bpy.data.images.get(n.image.name.replace('oak_veneer_01', 'teak_veneer'))
                        if im: n.image = im
                mx = [n for n in nt.nodes if n.type == 'MIX']
                for n in mx:
                    if n.name == 'Mix': n.inputs['B'].default_value = (0.587, 0.456, 0.348, 1.0)        # as cg teak veneer
                    if n.name == 'Mix.001': n.inputs['A'].default_value = (0.433, 0.224, 0.095, 1.0)
        swap_mat(chair, 'seat_wood_c7a274', m, '#45 desk chair teak, not blonde oak')


# ---------------------------------------------------------------- Bedroom 3  (#17, #40, #45)
def bedroom3():
    """Re-plan on the corrected walls (WD-04 M10-M13, coordinator-approved option E):
    wardrobe -> built into the new M10 north alcove (x 7.383-9.551, back on y 4.3075, 9 mm scribes), turned to face south;
    bed (queen) -> headboard on the M11 pier face (x 6.411), x 6.43-8.63, y 0.43-2.18; a low teak panel fills the 19 cm recess behind its
    north half (bath wall at x 6.221) so the bed face is continuous and the paisley wall shows above; nightstands 0.45 m both sides;
    desk, desk chair and desk lamp removed (no room for one without losing the 0.9 m paths); the botanical hangs on the E wall by the bed foot.
    Checks: foot -> E wall 0.92 m (path to the FD1A open half x 8.666-9.551), entry strip -> room >= 0.9 m, 0.75 m clear in front of the
    wardrobe, no headboard on glass. Falls back to a minimal fix (nightstands, plant) when the bed or wardrobe is missing."""
    bed = need('Bedroom 3 – Bed #140', 'bed 3 re-plan'); wr = need('Bedroom 3 – Wardrobe #143', 'bed 3 re-plan')
    ns = [get('Bedroom 3 – Nightstand #142'), get('Bedroom 3 – Nightstand #141')]     # south, north
    nl = [get('Bedroom 3 – Nightstand #142 lamp'), get('Bedroom 3 – Nightstand #141 lamp')]
    for o, l in zip(ns, nl):
        if o: drop_to_floor(o, (l,))
    pl = need('Bedroom 3 – Plant #147', '#17')
    if pl:
        lo, hi = fb(pl); c = (lo + hi) / 2
        move(pl, (7.14 - c.x, -0.05 - c.y, 0), '#17 out of the open half of the balcony slider, into the corner west of the curtain rod')
    if not (bed and wr): return
    # --- desk, chair, lamp go
    for n, w in (('Bedroom 3 – Table lamp #146', 'desk removed in the re-plan'), ('Bedroom 3 – Chair #145', 'desk removed in the re-plan'),
                 ('Bedroom 3 – Table #144', 'desk removed: the wardrobe takes the north alcove and the 0.9 m paths leave no wall for it')):
        o = get(n)
        if o: delete(o, w)
    # --- wardrobe into the alcove, facing south (front was -x; +90 deg about z turns it to -y)
    AX0, AX1, AY = 7.383, 9.551, 4.3075; SCRIBE = 0.009
    lo, hi = fb(wr); c = (lo + hi) / 2
    wr.matrix_world = Matrix.Translation((c.x, c.y, 0)) @ Matrix.Rotation(math.pi / 2, 4, 'Z') @ Matrix.Translation((-c.x, -c.y, 0)) @ wr.matrix_world; upd()
    lo, hi = fb(wr); L = hi.x - lo.x; W = (AX1 - AX0) - 2 * SCRIBE
    if L > W:
        k = W / L; cx = (lo.x + hi.x) / 2
        wr.matrix_world = Matrix.Translation((cx, 0, 0)) @ Matrix.Diagonal((k, 1, 1, 1)) @ Matrix.Translation((-cx, 0, 0)) @ wr.matrix_world; upd()
        R['modified'].append({'name': wr.name, 'change': f'length {L:.3f} -> {W:.3f} m (four modules, 9 mm scribe each side)', 'why': 'built into the M10 alcove'})
        lo, hi = fb(wr)
    d = Vector((AX0 + SCRIBE - lo.x, (AY - 0.002) - hi.y, 0))
    wr.matrix_world = Matrix.Translation(d) @ wr.matrix_world; upd(); lo, hi = fb(wr)
    R['moved'].append({'name': wr.name, 'delta': 'rotated +90 deg about z and moved', 'why': 'Bed 3 re-plan: built into the M10 north alcove, facing south',
                       'final_bounds': [r3(lo), r3(hi)]})
    wfront = lo.y
    # --- bed: queen, head on the pier face
    BX0, BY0, BW = 6.431, 0.43, 1.75
    lo, hi = fb(bed); Wb = hi.y - lo.y
    if Wb > BW + 0.01:
        cy = (lo.y + hi.y) / 2; k = BW / Wb
        bed.matrix_world = Matrix.Translation((0, cy, 0)) @ Matrix.Diagonal((1, k, 1, 1)) @ Matrix.Translation((0, -cy, 0)) @ bed.matrix_world; upd()
        R['modified'].append({'name': bed.name, 'change': f'frame width {Wb:.3f} -> {BW:.3f} m (queen)', 'why': 'Bed 3 re-plan'}); lo, hi = fb(bed)
    move(bed, (BX0 - lo.x, BY0 - lo.y, 0), 'Bed 3 re-plan: headboard on the M11 pier face, 0.92 m from the foot to the E wall')
    blo, bhi = fb(bed)
    rug = get('Bedroom 3 – Rug #139')
    if rug:                                                                    # rug turned with the bed, under its lower two-thirds
        lo, hi = fb(rug); c = (lo + hi) / 2
        rug.matrix_world = Matrix.Translation((c.x, c.y, 0)) @ Matrix.Rotation(math.pi / 2, 4, 'Z') @ Matrix.Translation((-c.x, -c.y, 0)) @ rug.matrix_world; upd()
        lo, hi = fb(rug); c = (lo + hi) / 2
        move(rug, ((blo.x + (bhi.x - blo.x) * 0.62) - c.x, (blo.y + bhi.y) / 2 - c.y, 0), 'rug turned with the bed, under its lower two-thirds')
    for o, l, side in zip(ns, nl, ('S', 'N')):
        if not o: continue
        lo, hi = fb(o); ty = (blo.y - 0.03 - hi.y) if side == 'S' else (bhi.y + 0.03 - lo.y)
        for q in (o, l):
            if q: move(q, (blo.x + 0.01 - lo.x, ty, 0), f'{side} nightstand beside the re-planned bed head')
    # --- low teak panel in the recess behind the bed's north half (bath wall x 6.221 behind the pier line x 6.411)
    pier_x = 6.411
    rd = wall_dist((pier_x - 0.01, 1.8, 0.6), (-1, 0, 0))                       # actual face behind the recess (paisley panel is 37.5 mm proud)
    recess_x = pier_x - 0.01 - rd if rd and rd < 0.4 else 6.221
    nlo, nhi = fb(ns[1]) if ns[1] else (blo, bhi)
    y0, y1 = 0.943, max(bhi.y, nhi.y) + 0.02                                  # pier ends at y 0.94
    hz = min(1.10, bhi.z)
    teak = bpy.data.materials.get('cg_wood_8a5a33_teak_veneer')
    pn = _teak_box(P + 'Bedroom 3 headboard panel', (pier_x - recess_x - 0.004, y1 - y0, hz), ((pier_x + recess_x) / 2 + 0.001, (y0 + y1) / 2, hz / 2), teak)
    created(pn, f'low teak panel filling the 19 cm recess behind the bed head (y {y0:.2f}-{y1:.2f}, h {hz:.2f}); flush with the pier face')
    cap = _teak_box(P + 'Bedroom 3 headboard panel cap', (pier_x - recess_x + 0.016, y1 - y0 + 0.01, 0.03), ((pier_x + recess_x) / 2 + 0.01, (y0 + y1) / 2 + 0.005, hz + 0.0155), teak)
    created(cap, 'teak cap on the headboard panel (2 cm proud of the pier line)')
    # --- botanical on the E wall beside the bed foot (out of the paths)
    if not get(P + 'Bedroom 3 art'):
        try:
            import decor
            ew = wall_dist((bhi.x + 0.3, (blo.y + bhi.y) / 2, 1.5), (1, 0, 0))
            if ew:
                art = decor.make_art(P + 'Bedroom 3 art', 0.52, 0.70, 'botanical', 'brass', 1)
                art.matrix_world = Matrix.Translation((bhi.x + 0.3 + ew - 0.002, (blo.y + bhi.y) / 2, 1.50)) @ Matrix.Rotation(-math.pi / 2, 4, 'Z'); upd()
                created(art, 'styling: framed areca-frond botanical (antique-brass frame) on the E wall facing the bed')
        except Exception as e: R['skipped'].append(f'Bedroom 3 art: {e!r}')
    R['notes'].append(f'Bedroom 3: bed x {blo.x:.3f}..{bhi.x:.3f} y {blo.y:.3f}..{bhi.y:.3f}; foot -> E wall {9.551 - bhi.x:.3f}; wardrobe front y {wfront:.3f} '
                      f'(clear to the north nightstand {wfront - (fb(ns[1])[1].y if ns[1] else bhi.y):.3f})')
    bpy.context.scene['v8_rooms_bed3_replanned'] = 1


# ---------------------------------------------------------------- Master  (#7, #21, #36, #40)
def master_door():
    tname, dname = 'Door Living – Bed 3', 'Door Family Lounge – Master Bed'
    if get(P + 'Master door'): return
    if get(dname + ' leaf'): R['skipped'].append('#7 master door: a leaf already exists'); return
    lin = need(dname + ' lining', '#7'); tl = need(tname + ' lining', '#7 template'); th = get(tname + ' hinge 1')
    if not (lin and tl and th): return
    tlo, thi = bounds([tl]); hlo, hhi = bounds([th]); H1 = (hlo + hhi) / 2
    llo, lhi = bounds([lin])
    # template: hinge at the north end of an x-facing lining, leaf open 90 deg along +x (into Bedroom 3).
    # target : lining along x on the master's north wall; hinge at its WEST end, leaf open 90 deg along -y into the master
    #          (clear of Nightstand E and the camera path at x ~ 0.6). Mirror map  x' = H2x - (y - H1y), y' = H2y - (x - H1x).
    H2 = Vector((llo.x + (thi.y - H1.y), llo.y - (H1.x - thi.x), 0))
    M = Matrix(((0, -1, 0, H2.x + H1.y), (-1, 0, 0, H2.y + H1.x), (0, 0, 1, 0), (0, 0, 0, 1)))
    k = (lhi.x - llo.x) / (thi.y - tlo.y)                       # narrower opening: shorten the leaf
    root = link(bpy.data.objects.new(P + 'Master door', None)); root.empty_display_size = 0.2; root.location = H2; upd()
    created(root, '#7 master-bedroom door (teak leaf, brass hinges and handle copied from the Bedroom 3 door), opened 90 deg into the master')
    for part in ('leaf', 'handle', 'hinge 1', 'hinge 2', 'hinge 3'):
        t = get(f'{tname} {part}')
        if not t: R['skipped'].append(f'#7 template part {part} missing'); continue
        A = t.matrix_world.copy()
        if part == 'leaf':
            A = Matrix.Translation((H1.x, 0, 0)) @ Matrix.Diagonal((k, 1, 1, 1)) @ Matrix.Translation((-H1.x, 0, 0)) @ A
        elif part == 'handle':
            lo, hi = bounds([t]); vc = (lo.x + hi.x) / 2 - H1.x
            A = Matrix.Translation(((k - 1) * vc, 0, 0)) @ A
        me = t.data.copy(); me.name = f'{P}Master door {part}'
        me.transform(Matrix.Translation(-H2) @ M @ A)
        if (M @ A).determinant() < 0: me.flip_normals()
        me.update()
        o = bpy.data.objects.new(f'{P}Master door {part}', me); link(o); o.parent = root; o.matrix_parent_inverse = Matrix.Identity(4)
        created(o, f'#7 master door {part}')
    upd()


def master():
    wf = wallfix()
    if wf: R['notes'].append('master: v8_wallfix present -> door D, Plant #122, nightstands and curtains #123 are left to its master re-plan')
    else: master_door()
    bal = get('Balustrade Master Balcony glass and rail')
    if bal:
        m = copy_mat('Baths aged bronze', P + 'antique bronze rail')
        if not m: m = bpy.data.materials.get(P + 'antique bronze rail')
        ab = _antique_brass()
        if not swap_mat(bal, 'Steel brushed', ab, '#21 / cane review: no stainless - Antique brass handrail and standoffs'):
            R['skipped'].append('#21: balustrade has no Steel brushed slot (already recoloured?)')
        swap_mat(bal, 'Glazing gasket', ab, 'cane review: glass shoe channel / clamps in Antique brass, not black or steel')
    else: R['skipped'].append('#21: Balustrade Master Balcony glass and rail missing')
    pl = None if wf else need('Master Bedroom – Plant #122', '#36')
    if pl:
        lo, hi = fb(pl); c = (lo + hi) / 2
        cur = get('Master Bedroom – Curtains #123'); tx = 0.71
        if cur: tx = min(tx, fb(cur)[0].x - 0.03 - (hi.x - lo.x) / 2)        # leaves clear of the curtain stack
        move(pl, (tx - c.x, -8.80 - c.y, 0), '#36 out of the south wall and window seat, clear of the curtains')
    bp = get('Master Balcony – Plant #216')                                    # same potted_plant_01 as Plant #122 one metre away: vary it
    if bp and not get(P + 'Master Balcony frangipani'):
        lo, hi = fb(bp); c = (lo + hi) / 2; delete(bp, 'repetition: identical to Master Plant #122 in the same view; replaced by a small frangipani')
        t = make_frangipani(P + 'Master Balcony frangipani', seed=3, height=1.15, pot_r=0.21, pot_h=0.34)
        z = ground_z(c.x, c.y); t.matrix_world = Matrix.Translation((c.x - 0.05, c.y + 0.12, 0.0 if z is None else z)) @ Matrix.Rotation(2.2, 4, 'Z'); upd()
        bal = get('Balustrade Master Balcony glass and rail'); fr = get('Sliding door Master Bed – outside frame')
        if bal:                                                                # crown inside the glass line and off the facade
            blo, bhi = bounds([bal]); x0 = (bounds([fr])[1].x if fr else blo.x) + 0.06
            y0 = blo.y + 0.06
            for o in bpy.data.objects:                                         # WD-04 SE RCC block / nib reaches into the balcony
                if o.parent is None and o.name.startswith('v8_wallfix MZ-03'):
                    olo, ohi = bounds([o])
                    if olo.x < bhi.x and ohi.x > x0 and ohi.y < -8.0: y0 = max(y0, ohi.y + 0.05)
            _fit_xy(t, x0, bhi.x - 0.06, y0, -7.95)
        created(t, 'varied balcony planting: small potted frangipani (procedural) instead of a second potted_plant_01')
    for n in (() if wf else ('Master Bedroom – Nightstand E', 'Master Bedroom – Nightstand W')):
        o = get(n)
        if o:
            lo, _ = fb(o)
            if lo.z > 0.005: drop_to_floor(o, ())
            else: R['notes'].append(f'{n}: already on the floor (z={lo.z:.3f}), unchanged')


# ---------------------------------------------------------------- Maid's room and bath  (#42)
def maid():
    fl = get("Floor Maid's Bathroom"); wc = need("Maid's Bathroom – WC #64", '#42'); sh = get("Maid's Bathroom – Shower #66")
    if wc and fl:
        flo, fhi = bounds([fl]); lo, hi = fb(wc)
        dx = ((bounds(meshes(sh))[1].x + 0.02) - lo.x) if sh else 0.03
        move(wc, (max(dx, 0), (fhi.y - 0.005) - hi.y, -lo.z), '#42 WC out of the wall, off the shower, onto the floor')
    fl = get("Floor Maid's Room")
    bed = need("Maid's Room – Bed #61", '#42')
    if bed and fl:
        flo, fhi = bounds([fl]); lo, hi = fb(bed)
        if hi.y > fhi.y - 0.005: move(bed, (0, (fhi.y - 0.005) - hi.y, 0), '#42 bed out of the north wall')
    tb = need("Maid's Room – Table #62", '#42'); ln = get("Door Maid's Room – Utility / Drying lining")
    if tb and ln:
        lo, hi = fb(tb); llo, _ = bounds([ln]); flo, _ = bounds([fl])
        x0, x1 = flo.x + 0.004, llo.x - 0.003                 # between the west wall and the door lining
        if hi.x > x1:
            w = hi.x - lo.x
            if w > x1 - x0:                                    # 4 mm too wide for the gap: trim the top/frame width a touch
                k = (x1 - x0) / w; cx = (lo.x + hi.x) / 2
                M = Matrix.Translation((cx, 0, 0)) @ Matrix.Diagonal((k, 1, 1, 1)) @ Matrix.Translation((-cx, 0, 0))
                for q in meshes(tb): q.matrix_world = M @ q.matrix_world
                upd(); R['modified'].append({'name': tb.name, 'change': f'width {w:.3f} -> {x1 - x0:.3f} m', 'why': '#42 fit between the wall and the utility door'})
                lo, hi = fb(tb)
            move(tb, (x1 - hi.x, 0, 0), '#42 table clear of the utility door (and of the west wall)')


def maid_almirah():
    """fullheight review (helper C): the bed stood 40-50 mm in front of the maid almirah ('Maid's Room – Decor', NE corner, doors facing
    west into the bed), so its doors could not open. The 2.75 x 1.61 m room cannot hold a 2.04 m bed + 0.53 m almirah + 0.6 m in line, so:
    the almirah turns 90 deg to face SOUTH in the NE corner (doors open over the clear floor by the bath door), and the bed becomes a
    0.95 x 1.95 m single against the north and west walls. Almirah: >= 0.6 m clear in front; the corridor door -> bath door widens."""
    al = get("Maid's Room – Decor"); bed = get("Maid's Room – Bed #61"); fl = get("Floor Maid's Room")
    if not (al and bed and fl) or bpy.context.scene.get('v8_rooms_maid_almirah'): return
    flo, fhi = bounds([fl]); lo, hi = fb(al); c = (lo + hi) / 2
    al.matrix_world = Matrix.Translation((c.x, c.y, 0)) @ Matrix.Rotation(math.pi / 2, 4, 'Z') @ Matrix.Translation((-c.x, -c.y, 0)) @ al.matrix_world; upd()
    lo, hi = fb(al)
    ew = wall_dist(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, 1.0), (1, 0, 0)); nw = wall_dist(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, 1.0), (0, 1, 0))
    ex = (lo.x + hi.x) / 2 + ew if ew else fhi.x; ny = (lo.y + hi.y) / 2 + nw if nw else fhi.y
    move(al, ((ex - 0.005) - hi.x, (ny - 0.005) - hi.y, 0), 'helper C review: almirah turned to face south in the NE corner (doors clear of the bed)')
    alo, ahi = fb(al)
    R['notes'].append(f"Maid's almirah: footprint x {alo.x:.3f}..{ahi.x:.3f} y {alo.y:.3f}..{ahi.y:.3f}, front faces south at y {alo.y:.3f}; clear to the S wall {alo.y - flo.y:.3f} m")
    # bed -> single, against the N and W walls, foot clear of the almirah
    blo, bhi = fb(bed); W0, L0 = bhi.y - blo.y, bhi.x - blo.x
    ky, kx = min(1.0, 0.95 / W0), min(1.0, 1.95 / L0, ((alo.x - 0.02) - (flo.x + 0.005)) / L0)
    cx, cy = (blo.x + bhi.x) / 2, (blo.y + bhi.y) / 2
    bed.matrix_world = Matrix.Translation((cx, cy, 0)) @ Matrix.Diagonal((kx, ky, 1, 1)) @ Matrix.Translation((-cx, -cy, 0)) @ bed.matrix_world; upd()
    blo, bhi = fb(bed)
    move(bed, ((flo.x + 0.005) - blo.x, (ahi.y if False else (fhi.y - 0.005)) - bhi.y, 0), 'helper C review: single bed against the N and W walls, clear of the almirah')
    blo, bhi = fb(bed)
    R['modified'].append({'name': bed.name, 'change': f'{L0:.2f} x {W0:.2f} -> {bhi.x - blo.x:.2f} x {bhi.y - blo.y:.2f} m single', 'why': 'almirah doors need 0.6 m'})
    rug = get("Maid's Room – Rug #63")
    if rug:
        rlo, rhi = fb(rug); move(rug, (0, (blo.y - 0.02) - rhi.y, 0), 'rug beside the bed, off the almirah front')
    R['notes'].append(f"Maid's room: bed x {blo.x:.3f}..{bhi.x:.3f}; almirah front zone y {alo.y - 0.6:.3f}..{alo.y:.3f} at x {alo.x:.3f}..{ahi.x:.3f} is clear; corridor S wall -> bed {blo.y - flo.y:.3f} m")
    bpy.context.scene['v8_rooms_maid_almirah'] = 1


def maid_finish():
    """quality bar: the maid's room bed and table were pale blonde oak (CG-looking, off-family): same teak family as the bedrooms,
    plus one small framed block-print over the bed (bare walls)."""
    bed = get("Maid's Room – Bed #61"); tb = get("Maid's Room – Table #62")
    bw = bpy.data.materials.get('bed wood #8a5a33')
    if bed and bw: swap_mat(bed, 'bed wood #c7a274', bw, 'teak family (no blonde oak)')
    if tb: swap_mat(tb, 'cg_wood_c7a274_oak_veneer_01', _desk_teak(), 'teak family (no blonde oak)')
    ud = get('Utility / Drying – Decor')                                     # stainless appliance tower seen from the kitchen: warm enamel
    if ud:
        en = bpy.data.materials.get(P + 'appliance enamel')
        if not en:
            import common; en = common.mat(P + 'appliance enamel', '#e6e0d3', 0.32, 0.0, Coat_Weight=0.4)
        swap_mat(ud, 'steel', en, 'STYLE: no stainless visible; warm white enamel appliance fronts')
    br = bpy.data.materials.get('Baths aged bronze')                          # STYLE: antique brass/bronze fittings, no matte black
    for n in ("Maid's Bathroom – Shower #66", "Maid's Bathroom – Vanity #65", "Maid's Bathroom – bidet spray"):
        o = get(n)
        if o and br: swap_mat(o, 'Baths matte black metal', br, 'fittings in aged bronze like the other bathrooms')
    if bed and not get(P + "Maid's Room art"):
        try:
            import decor
            lo, hi = fb(bed); nw = wall_dist(((lo.x + hi.x) / 2, lo.y + 0.2, 1.4), (0, 1, 0))
            if nw:
                art = decor.make_art(P + "Maid's Room art", 0.42, 0.56, 'textile', 'teak', 3)
                art.matrix_world = Matrix.Translation(((lo.x + hi.x) / 2 + 0.25, lo.y + 0.2 + nw - 0.002, 1.45)); upd()
                created(art, 'styling: one small framed block-print over the bed')
        except Exception as e: R['skipped'].append(f'maid art: {e!r}')


# ---------------------------------------------------------------- colour story (client, Dec 4): 2-3 clashing hero colours per bedroom,
# each repeated at least twice; at most ONE printed furniture/bedding accent per room, a different print per room; no new cane.
def _lin(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]

def _set_mix_b(mname, hexcol, gain):
    m = bpy.data.materials.get(mname)
    mx = next((n for n in m.node_tree.nodes if n.type == 'MIX' and n.blend_type == 'MULTIPLY'), None) if m else None
    if not mx: R['skipped'].append(f'colour: {mname} has no multiply tint'); return False
    mx.inputs['B'].default_value = (*[v * gain for v in _lin(hexcol)], 1.0); return True

def _ikat(mname, cols, gain=1.35, S=3.6):
    """hand-dyed double-ikat diamond lattice on the bedspread: diamonds with feathered, thread-jagged edges (bleed along the warp)"""
    m = bpy.data.materials.get(mname)
    if not m or m.get('v8_ikat'): return
    nt = m.node_tree; mx = next((n for n in nt.nodes if n.type == 'MIX' and n.blend_type == 'MULTIPLY'), None)
    if not mx: return
    N = nt.nodes.new; L = nt.links.new
    tc = N('ShaderNodeTexCoord'); sp = N('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], sp.inputs[0])
    def math(op, a, b=None, v=None):
        n = N('ShaderNodeMath'); n.operation = op
        for i, x in enumerate((a, b)):
            if x is None: continue
            if isinstance(x, (int, float)): n.inputs[i].default_value = x
            else: L(x, n.inputs[i])
        return n.outputs[0]
    cx = N('ShaderNodeCombineXYZ'); L(math('MULTIPLY', sp.outputs['X'], 70.0), cx.inputs['X']); L(math('MULTIPLY', sp.outputs['Y'], 1.5), cx.inputs['Y'])
    nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.0; nz.inputs['Detail'].default_value = 3.0; L(cx.outputs[0], nz.inputs['Vector'])
    jag = math('MULTIPLY', math('SUBTRACT', nz.outputs['Fac'], 0.5), 0.07)
    vj = math('ADD', sp.outputs['Y'], jag)
    a = math('ABSOLUTE', math('SUBTRACT', math('FRACT', math('MULTIPLY', sp.outputs['X'], S)), 0.5))
    b = math('ABSOLUTE', math('SUBTRACT', math('FRACT', math('MULTIPLY', vj, S * 0.62)), 0.5))
    nz2 = N('ShaderNodeTexNoise'); nz2.inputs['Scale'].default_value = 30.0; L(tc.outputs['Object'], nz2.inputs['Vector'])
    d = math('ADD', math('ADD', a, b), math('MULTIPLY', math('SUBTRACT', nz2.outputs['Fac'], 0.5), 0.05))
    rp = N('ShaderNodeValToRGB'); rp.color_ramp.interpolation = 'CONSTANT'; L(d, rp.inputs['Fac'])
    els = rp.color_ramp.elements
    stops = [(0.0, cols[1]), (0.11, cols[3]), (0.17, cols[2]), (0.29, cols[3]), (0.35, cols[0])]
    while len(els) < len(stops): els.new(0.5)
    for e, (pos, hx) in zip(els, stops): e.position = pos; e.color = (*[v * gain for v in _lin(hx)], 1)
    L(rp.outputs['Color'], mx.inputs['B']); m['v8_ikat'] = 1

def colour_story():
    TEAL, SAFFRON, TERRA, IVORY, RANI = '#1f6f6a', '#e39b26', '#b5532f', '#efe6d2', '#c2306f'
    # Bedroom 2 - teal / saffron / terracotta. Print accent: double-ikat foot throw (the bed itself stays solid teal).
    #   teal: bedspread, Pichwai art, kilim, ikat | saffron: velvet bolster, ceramic lamp, niwar stool seat, ikat | terracotta: ikat throw ground, kilim
    if get('Bedroom 2 – Bed #95'):
        _set_mix_b('Bedroom 2 – Bed #95 cover', TEAL, 1.45)                 # STYLE: big pieces stay solid
        _ikat('Bedroom 2 – Bed #95 runner', (TERRA, SAFFRON, TEAL, IVORY), gain=1.25)
        R['modified'].append({'name': 'Bedroom 2 – Bed #95', 'change': 'bedspread -> solid teal; foot throw -> hand-dyed double ikat (terracotta ground, saffron/teal/ivory diamonds)', 'why': 'client colour story; the throw is the room\'s one print (beds stay solid)'})
    st = get(P + 'Bedroom 2 desk stool')
    if st:
        nw = copy_mat('soft_cotton_b45a36', P + 'niwar saffron')
        rgb = next((n for n in nw.node_tree.nodes if n.type == 'RGB'), None) if nw else None
        if rgb: rgb.outputs[0].default_value = (*_lin(SAFFRON), 1)
        swap_mat(st, 'seat_cane', nw, 'no new cane (client): woven niwar cotton-tape seat in saffron')
    # Bedroom 3 - teal / mustard / rani pink. Its one print is the existing paisley feature wall, so no printed furniture here.
    #   teal: wall ground, ceramic lamp bases, throw | mustard: paisleys, cushions, brass | rani pink: bedspread, both lamp shades
    if get('Bedroom 3 – Bed #140'):
        _set_mix_b('Bedroom 3 – Bed #140 cover', RANI, 1.9)
        R['modified'].append({'name': 'Bedroom 3 – Bed #140', 'change': 'bedspread cream -> rani pink cotton (turn-down stays ivory)', 'why': 'client colour story: clash with the teal/mustard paisley'})
    pm = bpy.data.materials.get(P + 'shade rani linen')
    if not pm and bpy.data.materials.get('Lamp shade #f2eadb'):
        pm = copy_mat('Lamp shade #f2eadb', P + 'shade rani linen')
        for n in pm.node_tree.nodes:
            if n.type == 'BSDF_DIFFUSE': n.inputs['Color'].default_value = (*_lin('#c94a7f'), 1)
            if n.type == 'BSDF_TRANSLUCENT': n.inputs['Color'].default_value = (*_lin('#f0a2c0'), 1)
    for n in ('Bedroom 3 – Nightstand #141 lamp', 'Bedroom 3 – Nightstand #142 lamp'):
        o = get(n)
        if o and pm: swap_mat(o, 'Lamp shade #f2eadb', pm, 'rani pink linen shades repeat the bedspread (teal ceramic bases stay)')
    ch = get('Bedroom 3 – Chair #145')
    if ch:
        m = copy_mat('seat_linen_8f9c7c', P + 'seat linen rani')
        vm = next((n for n in m.node_tree.nodes if n.type == 'VECT_MATH' and n.operation == 'SCALE' and not n.inputs[0].links), None) if m else None
        if vm: vm.inputs[0].default_value = _lin(RANI)
        swap_mat(ch, 'seat_linen_8f9c7c', m, 'rani pink seat repeats the bedspread')


# ---------------------------------------------------------------- round 2 (review r1): solid rugs, paired bedsides, real desk, maid suite finish
def _solid_rug(rug, hexcol, name):
    """flat-weave in one solid colour: copy the rug material, replace the printed image by a colour (weave texture and fringe stay)"""
    if not rug: return
    for q in meshes(rug):
        for s in q.material_slots:
            m = s.material
            if not m or not m.name.startswith('soft_rug_'): continue
            nm = copy_mat(m.name, P + name)
            nt = nm.node_tree
            img = next((n for n in nt.nodes if n.type == 'TEX_IMAGE' and n.image and n.image.name.startswith('rug_') and not n.image.name.endswith('_h.png')), None)
            hgt = next((n for n in nt.nodes if n.type == 'TEX_IMAGE' and n.image and n.image.name.endswith('_h.png')), None)
            if img:
                rgb = nt.nodes.new('ShaderNodeRGB'); rgb.outputs[0].default_value = (*_lin(hexcol), 1)
                for l in list(img.outputs['Color'].links): nt.links.new(rgb.outputs[0], l.to_socket)
            if hgt:
                for l in list(hgt.outputs['Color'].links): nt.links.remove(l)
            if q.data.users > 1: q.data = q.data.copy()
            s.material = nm
            R['modified'].append({'name': rug.name, 'change': f'{m.name} -> solid {hexcol} flat-weave ({nm.name})', 'why': 'review r1: one print per room'})

def _antique_brass():
    m = bpy.data.materials.get('Antique brass')                                # STYLE.md shared name
    return m or copy_mat('Brass door hardware', 'Antique brass')

def _tile_mat():
    """handmade terracotta-glazed 100 mm tile, stack bond, world-aligned on x- and y-facing walls, tone varied per tile, 3 mm cream grout"""
    m = bpy.data.materials.get(P + 'glazed terracotta tile')
    if m: return m
    m = bpy.data.materials.new(P + 'glazed terracotta tile'); m.use_nodes = True; nt = m.node_tree; p = nt.nodes['Principled BSDF']; N = nt.nodes.new; L = nt.links.new
    geo = N('ShaderNodeNewGeometry'); sp = N('ShaderNodeSeparateXYZ'); L(geo.outputs['Position'], sp.inputs[0])
    sn = N('ShaderNodeSeparateXYZ'); L(geo.outputs['Normal'], sn.inputs[0])
    ab = N('ShaderNodeMath'); ab.operation = 'ABSOLUTE'; L(sn.outputs['X'], ab.inputs[0])
    gt = N('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0.5; L(ab.outputs[0], gt.inputs[0])
    ua = N('ShaderNodeMix'); ua.data_type = 'FLOAT'; L(gt.outputs[0], ua.inputs['Factor']); L(sp.outputs['X'], ua.inputs['A']); L(sp.outputs['Y'], ua.inputs['B'])
    cv = N('ShaderNodeCombineXYZ'); L(ua.outputs['Result'], cv.inputs['X']); L(sp.outputs['Z'], cv.inputs['Y'])
    br = N('ShaderNodeTexBrick'); br.offset = 0.0; br.squash = 1.0
    br.inputs['Scale'].default_value = 1.0; br.inputs['Brick Width'].default_value = 0.1; br.inputs['Row Height'].default_value = 0.1; br.inputs['Mortar Size'].default_value = 0.0022
    br.inputs['Mortar Smooth'].default_value = 0.2; br.inputs['Bias'].default_value = 0.0
    br.inputs['Color1'].default_value = (*_lin('#a4573a'), 1); br.inputs['Color2'].default_value = (*_lin('#b8714a'), 1); br.inputs['Mortar'].default_value = (*_lin('#c9b9a2'), 1)
    L(cv.outputs[0], br.inputs['Vector'])
    nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 40; L(cv.outputs[0], nz.inputs['Vector'])
    mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 0.45
    L(br.outputs['Color'], mx.inputs['A']); L(nz.outputs['Color'], mx.inputs['B']); L(mx.outputs['Result'], p.inputs['Base Color'])
    rg = N('ShaderNodeMapRange'); L(br.outputs['Fac'], rg.inputs['Value']); rg.inputs['To Min'].default_value = 0.22; rg.inputs['To Max'].default_value = 0.8
    L(rg.outputs['Result'], p.inputs['Roughness'])
    bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.4; bp.inputs['Distance'].default_value = 0.002; L(br.outputs['Fac'], bp.inputs['Height']); L(bp.outputs['Normal'], p.inputs['Normal'])
    p.inputs['Coat Weight'].default_value = 0.35
    return m

def _box(name, lo, hi, mat):
    o = _teak_box(name, tuple(hi[i] - lo[i] for i in range(3)), tuple((hi[i] + lo[i]) / 2 for i in range(3)), mat, bevel=0.0015)
    return o

def bedroom2_r2():
    bed = get('Bedroom 2 – Bed #95')
    if not bed: return
    TEAL, SAFFRON, TERRA = '#1f6f6a', '#e39b26', '#b5532f'
    _solid_rug(get('Bedroom 2 – Rug #94'), TERRA, 'flatweave terracotta')
    blo, bhi = fb(bed)
    # paired bedsides: matching antique-brass sconces at the same height either side; the saffron ceramic lamp moves to the desk
    sc_e = get(P + 'Bedroom 2 sconce')
    if sc_e and not get(P + 'Bedroom 2 sconce W'):
        import lamps
        e = sc_e.matrix_world.translation; off = e.x - bhi.x
        sw = lamps.make_sconce(P + 'Bedroom 2 sconce W', 'shade')
        sw.matrix_world = Matrix.Translation((blo.x - off, e.y, e.z)) @ Matrix.Rotation(math.pi, 4, 'Z'); upd()
        created(sw, 'review r1: bedside sconces paired (same height and offset from the bed edge on both sides)')
    nl = get('Bedroom 2 – Nightstand #96 lamp'); old = get('Bedroom 2 – Table lamp #101'); dk = get(P + 'Bedroom 2 writing desk')
    if dk:                                                                     # spindly console -> wall-hung solid teak writing desk
        dlo, dhi = fb(dk); delete(dk, 'review r1: read as a spindly hall console')
        teak = _desk_teak(); top_z = 0.75; D = dhi.y - dlo.y; north = dhi.y + 0.005; Wd = 1.20; cx = (dlo.x + dhi.x) / 2
        top = _box(P + 'Bedroom 2 wall desk top', (cx - Wd / 2, north - 0.005 - D, top_z - 0.045), (cx + Wd / 2, north - 0.005, top_z), teak)
        drw = _box(P + 'Bedroom 2 wall desk drawer box', (cx - 0.42, north - 0.005 - D + 0.02, top_z - 0.045 - 0.13), (cx + 0.42, north - 0.005, top_z - 0.045), teak)
        root = link(bpy.data.objects.new(P + 'Bedroom 2 wall desk', None))
        for o in (top, drw): o.parent = root
        try:
            br = _antique_brass()
            for k, x in enumerate((cx - 0.21, cx + 0.21)):
                kn = _box(P + f'Bedroom 2 wall desk pull {k}', (x - 0.05, north - 0.005 - D + 0.008, top_z - 0.125), (x + 0.05, north - 0.005 - D + 0.02, top_z - 0.105), br); kn.parent = root
        except Exception: pass
        upd(); created(root, f'review r1: wall-hung solid teak writing desk 1.20 x {D:.2f} m, 45 mm top, drawer box with antique-brass pulls (0.9 m walkway kept)')
        bk = get(P + 'Bedroom 2 desk books')
        if bk:
            lo, hi = fb(bk); move(bk, ((cx + 0.38) - (lo.x + hi.x) / 2, 0, top_z - lo.z), 'books onto the new desk')
        st = get(P + 'Bedroom 2 desk stool')
        if st:
            lo, hi = fb(st); move(st, (cx + 0.05 - (lo.x + hi.x) / 2, 0, 0), 'stool centred under the new desk')
        if nl:
            lo, hi = fb(nl); move(nl, ((cx - 0.40) - (lo.x + hi.x) / 2, (north - 0.005 - D / 2 - 0.01) - (lo.y + hi.y) / 2, top_z - lo.z), 'saffron ceramic lamp onto the desk (bedsides now lit by paired sconces)')
        if old: delete(old, 'brass desk lamp replaced by the saffron ceramic lamp')
        art = get(P + 'Bedroom 2 desk art')
        if art: art.matrix_world = Matrix.Translation((cx - art.matrix_world.translation.x, 0, 0)) @ art.matrix_world; upd()
    ns = get('Bedroom 2 – Nightstand #96')
    if ns and not get(P + 'Bedroom 2 nightstand books'):
        try:
            import decor
            lo, hi = fb(ns); b = decor.make_books(P + 'Bedroom 2 nightstand books', 2, 0.2); bl, bh = fb(b)
            b.matrix_world = Matrix.Translation(((lo.x + hi.x) / 2 - (bl.x + bh.x) / 2, (lo.y + hi.y) / 2 - (bl.y + bh.y) / 2, hi.z - bl.z)) @ b.matrix_world; upd()
            created(b, 'styling: two books on the nightstand')
        except Exception as e: R['skipped'].append(f'nightstand books: {e!r}')

def bedroom3_r2():
    _solid_rug(get('Bedroom 3 – Rug #139'), '#c2306f', 'flatweave rani')
    bed = get('Bedroom 3 – Bed #140')
    if bed:                                                                    # no cane: the webbed headboard panel becomes mustard velvet
        src = bpy.data.materials.get('Bedroom 2 – Bed #95 accent')
        mv = bpy.data.materials.get(P + 'headboard mustard velvet') or (copy_mat(src.name, P + 'headboard mustard velvet') if src else None)
        if mv:
            mx = next((n for n in mv.node_tree.nodes if n.type == 'MIX' and n.blend_type == 'MULTIPLY'), None)
            if mx: mx.inputs['B'].default_value = (*[v * 1.6 for v in _lin('#c9971f')], 1)
            swap_mat(bed, 'bed cane webbing', mv, 'review r1 / client: no cane - upholstered mustard velvet headboard panel')

def maid_r2():
    SAFFRON, INDIGO, TERRA = '#e39b26', '#2b3f63', '#b5532f'
    if get("Maid's Room – Bed #61"):
        _set_mix_b("Maid's Room – Bed #61 cover", SAFFRON, 1.8)
        R['modified'].append({'name': "Maid's Room – Bed #61", 'change': 'bedcover -> solid saffron cotton', 'why': 'review r1: hero colours'})
    _solid_rug(get("Maid's Room – Rug #63"), INDIGO, 'flatweave indigo')
    tb = get("Maid's Room – Table #62")
    if tb and not get(P + "Maid's Room lamp"):
        try:
            import lamps
            lp = lamps.make_table_lamp(P + "Maid's Room lamp", 0.42, 'ceramic', TERRA, '#f2eadb'); lo, hi = fb(lp); tlo, thi = fb(tb)
            lp.matrix_world = Matrix.Translation(((tlo.x + 0.2) - (lo.x + hi.x) / 2, (tlo.y + thi.y) / 2 - (lo.y + hi.y) / 2, thi.z - lo.z)) @ lp.matrix_world; upd()
            created(lp, 'review r1: terracotta ceramic table lamp (warm bulb) on the table')
        except Exception as e: R['skipped'].append(f'maid lamp: {e!r}')
    # ---- maid bath: tiled wainscot to 1.2 m with a stone pencil cap, boxed-in cistern with a brass flush plate, saffron towels, brass sconce
    fl = get("Floor Maid's Bathroom")
    if not fl or get(P + "Maid's Bath wainscot N"): return
    flo, fhi = bounds([fl]); c = Vector(((flo.x + fhi.x) / 2, (flo.y + fhi.y) / 2, 0.6))
    face = {}
    for k, dv in (('W', (-1, 0, 0)), ('E', (1, 0, 0)), ('S', (0, -1, 0)), ('N', (0, 1, 0))):
        d = wall_dist(c, dv); face[k] = (c.x + dv[0] * d) if dv[0] else (c.y + dv[1] * d)
    T, H = 0.008, 1.20; tile = _tile_mat(); stone = bpy.data.materials.get('Stone stone')
    for k in face: face[k] += {'W': 0.001, 'E': -0.001, 'S': 0.001, 'N': -0.001}[k]     # 1 mm off the plaster (no coplanar faces)
    door = get("Door Maid's Room – Maid's Bath lining")
    dlo, dhi = fb(door) if door else (None, None)
    segs = {'N': [(face['W'], face['E'])], 'S': [(face['W'], face['E'])], 'E': [(face['S'], face['N'])],
            'W': [(face['S'], dlo.y - 0.005), (dhi.y + 0.005, face['N'])] if door else [(face['S'], face['N'])]}
    for k, runs in segs.items():
        for j, (a, b) in enumerate(runs):
            if b - a < 0.05: continue
            if k in ('N', 'S'):
                y0 = face[k] - T if k == 'N' else face[k]; lo, hi = (a, y0, 0.0), (b, y0 + T, H)
                clo, chi = (a, (y0 - 0.012) if k == 'N' else y0, H), (b, (y0 + T) if k == 'N' else (y0 + T + 0.012), H + 0.02)
            else:
                x0 = face[k] - T if k == 'E' else face[k]; lo, hi = (x0, a, 0.0), (x0 + T, b, H)
                clo, chi = ((x0 - 0.012) if k == 'E' else x0, a, H), ((x0 + T) if k == 'E' else (x0 + T + 0.012), b, H + 0.02)
            o = _box(P + f"Maid's Bath wainscot {k}{j or ''}", lo, hi, tile); created(o, f'review r1: glazed terracotta tile wainscot to {H} m ({k} wall)')
            if stone: o2 = _box(P + f"Maid's Bath wainscot cap {k}{j or ''}", clo, chi, stone); created(o2, 'stone pencil cap on the wainscot')
    # fittings that sat on the bare walls step out by the tile thickness
    for n, d in (("Maid's Bathroom – WC #64", (0, -0.012, 0)), ("Maid's Bathroom – bidet spray", (0, -0.009, 0)), ("Maid's Bathroom – brass towel shelf", (0, 0.009, 0))):
        o = get(n)
        if o: move(o, d, 'clear of the new tile wainscot')
    wc = get("Maid's Bathroom – WC #64")
    if wc:                                                                     # concealed cistern: tiled ledge box, stone top, brass flush plate
        lo, hi = fb(wc); vs = [wc.matrix_world @ v.co for v in wc.data.vertices] if wc.type == 'MESH' else []
        cy = min((v.y for v in vs if v.z > 0.5), default=hi.y - 0.18)
        shw = get("Maid's Bathroom – Shower #66"); xl = lo.x - 0.06
        if shw: xl = max(xl, fb(shw)[1].x + 0.012)                                # stop short of the shower screen
        blo_, bhi_ = (xl, cy - 0.025, 0.0), (hi.x + 0.06, face['N'] - T, hi.z + 0.04)
        bx = _box(P + "Maid's Bath cistern box", blo_, bhi_, tile); created(bx, 'review r1: tiled box conceals the white cistern')
        if stone: created(_box(P + "Maid's Bath cistern box top", (blo_[0], blo_[1] - 0.012, bhi_[2]), (bhi_[0] + 0.01, bhi_[1], bhi_[2] + 0.025), stone), 'stone ledge top')
        mx_ = (lo.x + hi.x) / 2
        created(_box(P + "Maid's Bath flush plate", (mx_ - 0.085, blo_[1] - 0.006, bhi_[2] - 0.17), (mx_ + 0.085, blo_[1], bhi_[2] - 0.065), _antique_brass()), 'antique-brass flush plate')
    br = _antique_brass()
    shw = get("Maid's Bathroom – Shower #66")
    if shw and shw.type == 'MESH' and not get(P + "Maid's Bath shower mixer"):   # the riser ended mid-wall: give it its mixer valve
        vs = [shw.matrix_world @ v.co for v in shw.data.vertices]
        rs = [v for v in vs if v.z > 0.95 and v.y > face['N'] - 0.06 and v.x < -4.7]
        if rs:
            import common as Cm
            rx = sum(v.x for v in rs) / len(rs); rz = min(v.z for v in rs)
            pl = Cm.cyl(P + "Maid's Bath shower mixer", 0.065, 0.012, (rx, face['N'] - T - 0.006, rz - 0.02), br, segments=40, axis='Y', bevel=0.003)
            lv = Cm.cyl(P + "Maid's Bath shower mixer lever", 0.009, 0.11, (rx + 0.05, face['N'] - T - 0.04, rz - 0.02), br, segments=12, axis='X')
            hub = Cm.cyl(P + "Maid's Bath shower mixer hub", 0.02, 0.05, (rx, face['N'] - T - 0.035, rz - 0.02), br, segments=24, axis='Y', bevel=0.003)
            for o in (lv, hub): o.parent = pl; o.matrix_parent_inverse = pl.matrix_world.inverted()
            upd(); created(pl, 'review r1: antique-brass shower mixer at the foot of the riser (it ended mid-wall)')
    for n in ("Maid's Bathroom – Shower #66", "Maid's Bathroom – Vanity #65", "Maid's Bathroom – bidet spray"):
        o = get(n)
        if o:
            for old in ('Baths matte black metal', 'Baths aged bronze'): swap_mat(o, old, br, 'STYLE: antique brass fittings')
    sh = get("Maid's Bathroom – brass towel shelf")
    if sh:
        tw = bpy.data.materials.get(P + 'towel saffron') or copy_mat('Baths waffle towel', P + 'towel saffron')
        if tw:
            pr = next((n for n in tw.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
            mx = next((n for n in tw.node_tree.nodes if n.type == 'MIX' and n.blend_type == 'MULTIPLY'), None)
            if mx: mx.inputs['B'].default_value = (*[v * 1.4 for v in _lin(SAFFRON)], 1)
            elif pr and not pr.inputs['Base Color'].links: pr.inputs['Base Color'].default_value = (*_lin(SAFFRON), 1)
            swap_mat(sh, 'Baths waffle towel', tw, 'review r1: saffron towels (hero colour)')
    va = get("Maid's Bathroom – Vanity #65")
    if va and not get(P + "Maid's Bath sconce"):
        try:
            import lamps
            vlo, vhi = fb(va); s = lamps.make_sconce(P + "Maid's Bath sconce", 'brass_globe')
            s.matrix_world = Matrix.Translation((face['E'] - T, (vlo.y + vhi.y) / 2, vhi.z + 0.17)) @ Matrix.Rotation(-math.pi / 2, 4, 'Z'); upd()
            for q in meshes(s):
                for sl in q.material_slots:
                    if sl.material and sl.material.name == 'Lamp brass': sl.material = br
            created(s, 'review r1: antique-brass globe sconce over the mirror (warm)')
        except Exception as e: R['skipped'].append(f'maid sconce: {e!r}')


def curtain_rings_tidy():
    """review r1: brass rings hanging on bare rod (no fabric under them) are removed; each stack keeps its own rings"""
    for name in ('Living – Curtains #26', 'Family Lounge – Curtains #138', 'Bedroom 3 – Curtains #148', 'Master Bedroom – Curtains #123', 'Bedroom 2 – Curtains #103'):
        root = get(name)
        if not root: continue
        parts = meshes(root); rings = next((q for q in parts if q.name.endswith('_rings')), None)
        cl = [bounds([q]) for q in parts if '_cloth' in q.name]
        if not rings or not cl: continue
        rlo, rhi = bounds([rings]); ax = 0 if (rhi.x - rlo.x) > (rhi.y - rlo.y) else 1
        spans = [(lo[ax] - 0.02, hi[ax] + 0.02) for lo, hi in cl]
        me = rings.data
        if me.users > 1: me = rings.data = me.copy()
        bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); mw = rings.matrix_world
        seen = set(); dead = []
        for v in bm.verts:
            if v.index in seen: continue
            comp = []; st = [v]; seen.add(v.index)
            while st:
                u = st.pop(); comp.append(u)
                for e in u.link_edges:
                    w = e.other_vert(u)
                    if w.index not in seen: seen.add(w.index); st.append(w)
            cc = sum(((mw @ u.co)[ax] for u in comp)) / len(comp)
            if not any(a <= cc <= b for a, b in spans): dead += comp
        if dead:
            n0 = len(bm.verts); bmesh.ops.delete(bm, geom=dead, context='VERTS'); bm.to_mesh(me); me.update()
            R['modified'].append({'name': rings.name, 'change': f'removed {len(dead)} verts of rings with no fabric under them', 'why': 'review r1: empty rings on bare rod'})
        bm.free()


def soffit_leftovers():
    """review r2 [high]: a thin pale 'plank' floated in the door openings ~0.3 m under the head. It is the OLD 2.10 m door-head soffit:
    after v8_wallfix cut the heads up to 2.40 m, flat downward-facing faces of the Walls mesh stayed at z 2.10 inside the openings.
    Delete Walls faces that are horizontal, between 1.9 and 2.39 m, and whose centre lies inside a rebuilt door/slider footprint."""
    w = get('Walls')
    if not w or w.type != 'MESH': return
    boxes = []
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.name.startswith('v8_wallfix ') and (o.name.endswith(' lining') or o.name.endswith(' frame')):
            lo, hi = bounds([o]); boxes.append((lo, hi))
    if not boxes: return
    me = w.data
    if me.users > 1: me = w.data = me.copy()
    bm = bmesh.new(); bm.from_mesh(me); mw = w.matrix_world; dead = []
    for f in bm.faces:
        vs = [mw @ v.co for v in f.verts]; zs = [v.z for v in vs]
        if max(zs) - min(zs) > 0.003 or not (1.9 < zs[0] < 2.39): continue
        c = sum(vs, Vector()) / len(vs)
        if any(lo.x - 0.005 < c.x < hi.x + 0.005 and lo.y - 0.005 < c.y < hi.y + 0.005 and zs[0] < hi.z - 0.01 for lo, hi in boxes): dead.append(f)
    if dead:
        bmesh.ops.delete(bm, geom=dead, context='FACES_ONLY'); bm.to_mesh(me); me.update()
        R['modified'].append({'name': 'Walls', 'change': f'removed {len(dead)} leftover old door-head soffit faces (z 2.10) inside the raised openings', 'why': 'review r2: floating pale plank in door openings (v8_wallfix head cut leftover)'})
    bm.free(); _BVH.clear()


# ---------------------------------------------------------------- round 3 (review r2)
def _clad(name, lo, hi, mat, like):
    """box with the SAME object space as `like` (so Object-coordinate textures such as the wallpapers continue seamlessly)"""
    o = _box(name, lo, hi, mat); upd(); M = like.matrix_world.copy()
    o.data.transform(M.inverted() @ o.matrix_world); o.matrix_world = M; upd(); return o

def bedroom2_r3():
    TERRA, SAFFRON, TEAL = '#b5532f', '#e39b26', '#1f6f6a'
    bed = get('Bedroom 2 – Bed #95')
    if not bed: return
    # the botanical wall is the room's ONE print: the foot throw becomes solid terracotta wool
    m = bpy.data.materials.get('Bedroom 2 – Bed #95 runner')
    if m:
        mx = next((n for n in m.node_tree.nodes if n.type == 'MIX' and n.blend_type == 'MULTIPLY'), None)
        if mx:
            for l in list(mx.inputs['B'].links): m.node_tree.links.remove(l)
            mx.inputs['B'].default_value = (*[v * 1.3 for v in _lin(TERRA)], 1)
            R['modified'].append({'name': bed.name, 'change': 'foot throw ikat -> solid terracotta wool', 'why': 'review r2: the botanical wall is the one print'})
    blo, bhi = fb(bed); wr = get('Bedroom 2 – Wardrobe #98'); sc = get(P + 'Bedroom 2 sconce')
    if sc and wr and not get(P + 'Bedroom 2 bedside ledge E'):         # pair the bedsides: teak ledge under the east sconce
        wlo, _ = fb(wr); front = wlo.x; slo, shi = fb(sc)
        x0, x1 = bhi.x + 0.012, min(front - 0.50 - 0.005, bhi.x + 0.26)   # stays clear of drawer pull-out (0.50 m)
        sw = wall_dist(((x0 + x1) / 2, blo.y + 0.4, 0.55), (0, -1, 0)); wy = blo.y + 0.4 - sw if sw else slo.y
        led = _teak_box(P + 'Bedroom 2 bedside ledge E', (x1 - x0, 0.30, 0.035), ((x0 + x1) / 2, wy + 0.15 + 0.001, 0.535), _desk_teak())
        created(led, f'review r2: wall-hung teak bedside ledge {x1 - x0:.2f} x 0.30 m under the east sconce (clear of the wardrobe drawers)')
        sc.matrix_world = Matrix.Translation(((x0 + x1) / 2 - sc.matrix_world.translation.x, 0, 0)) @ sc.matrix_world; upd()
        try:
            import decor
            vs = decor.make_vase(P + 'Bedroom 2 ledge ceramic', 0.17, 'ceramic', SAFFRON); vl, vh = fb(vs)
            vs.matrix_world = Matrix.Translation(((x0 + x1) / 2 - (vl.x + vh.x) / 2, wy + 0.16 - (vl.y + vh.y) / 2, 0.5525 - vl.z)) @ vs.matrix_world; upd()
            created(vs, 'styling: saffron ceramic on the ledge (mirrors the west side)')
        except Exception as e: R['skipped'].append(f'ledge ceramic: {e!r}')
    st = get(P + 'Bedroom 2 desk stool'); top = get(P + 'Bedroom 2 wall desk top')
    if st and top:                                                     # backless stool -> teak writing chair, solid terracotta seat
        slo, shi = fb(st); tlo, thi = fb(top); delete(st, 'review r2: replaced by a teak writing chair')
        try:
            import seating
            ch = seating.make_dining_chair(P + 'Bedroom 2 writing chair', 'desk', '#8a5a33', TERRA); upd()
            ch.matrix_world = Matrix.Rotation(math.pi, 4, 'Z') @ ch.matrix_world; upd(); lo, hi = fb(ch)   # face the desk (north)
            move(ch, (((tlo.x + thi.x) / 2 + 0.05) - (lo.x + hi.x) / 2, (tlo.y + 0.12) - hi.y, 0), 'seat front tucked under the desk top')
            lo, hi = fb(ch)
            created(ch, f'review r2: teak writing chair, solid terracotta seat; back at y {lo.y:.3f} (bed foot {bhi.y:.3f}: {lo.y - bhi.y:.2f} m clear behind it)')
        except Exception as e: R['skipped'].append(f'writing chair: {e!r}')
        try:
            import decor
            lamp = get('Bedroom 2 – Nightstand #96 lamp'); llo, lhi = fb(lamp) if lamp else (tlo, tlo)
            vs = decor.make_vase(P + 'Bedroom 2 desk ceramic', 0.2, 'ceramic', TEAL); vl, vh = fb(vs)
            vs.matrix_world = Matrix.Translation((lhi.x + 0.09 - vl.x, (tlo.y + thi.y) / 2 - (vl.y + vh.y) / 2, thi.z - vl.z)) @ vs.matrix_world; upd()
            created(vs, 'review r2: teal glazed ceramic beside the lamp (teal on the desk wall)')
        except Exception as e: R['skipped'].append(f'desk ceramic: {e!r}')

def bedroom3_r3():
    """review r2: centre the bed and nightstands on ONE feature field. The paisley + low teak panel wrap across the M11 pier face and its
    north return, so the field runs corner to corner (S wall y -0.338 .. bath wall end y 2.755) and the paisley stops on real corners."""
    bed = get('Bedroom 3 – Bed #140'); pn = get(P + 'Bedroom 3 headboard panel'); w = get('Walls')
    pier = [o for o in bpy.data.objects if o.parent is None and o.name.startswith('v8_wallfix M11')]
    if not (bed and pn and w) or get(P + 'Bedroom 3 pier paisley'): return
    plo, phi = bounds(pier) if pier else (Vector((6.121, -0.4925, 0)), Vector((6.411, 0.94, 2.9)))
    px, py1 = phi.x, phi.y                                              # pier face x, its north end y
    sw = wall_dist((px + 0.3, 0.5, 1.2), (0, -1, 0)); ys = (0.5 - sw) if sw else -0.338     # south wall face
    nlo, nhi = fb(pn); recess = nlo.x - 0.001; yN = 2.7547 - 0.002
    teak = _desk_teak(); wp = bpy.data.materials.get('Wallpaper buta_teal')
    ceil = 2.9; cz = wall_dist((px + 0.3, 0.5, 2.0), (0, 0, 1)); ceil = 2.0 + cz if cz else ceil
    hz = nhi.z
    # teak panel: carry it across the pier face and to the bath-wall corner in the recess
    created(_box(P + 'Bedroom 3 pier panel', (px + 0.0005, ys + 0.001, 0.0), (px + 0.018, py1 + 0.004, hz), teak), 'teak panel across the M11 pier face')
    created(_box(P + 'Bedroom 3 panel N extension', (recess, nhi.y, 0.0), (nhi.x, yN, hz), teak), 'recess panel carried to the corner')
    created(_box(P + 'Bedroom 3 pier panel cap', (px + 0.0005, ys + 0.001, hz), (px + 0.03, py1 + 0.004, hz + 0.03), teak), 'teak cap continuous over the pier')
    cap = get(P + 'Bedroom 3 headboard panel cap')
    if cap:
        clo, chi = fb(cap); created(_box(P + 'Bedroom 3 panel cap N extension', (clo.x, chi.y, clo.z), (chi.x, yN, chi.z), teak), 'cap carried to the corner')
    if wp:                                                              # paisley wraps the pier face and its north return above the panel
        created(_clad(P + 'Bedroom 3 pier paisley', (px + 0.0005, ys + 0.001, hz + 0.03), (px + 0.004, py1 + 0.004, ceil - 0.002), wp, w), 'paisley carried onto the pier face (same pattern space as the wall)')
        created(_clad(P + 'Bedroom 3 pier return paisley', (recess, py1 + 0.0005, hz + 0.03), (px + 0.004, py1 + 0.004, ceil - 0.002), wp, w), 'paisley wrapped round the pier return: the print ends on real corners')
    # bed + nightstands centred on the field
    blo, bhi = fb(bed); cy = (ys + yN) / 2; dy = cy - (blo.y + bhi.y) / 2; dx = (px + 0.02) - blo.x
    for n in ('Bedroom 3 – Bed #140', 'Bedroom 3 – Rug #139', 'Bedroom 3 – Nightstand #141', 'Bedroom 3 – Nightstand #141 lamp', 'Bedroom 3 – Nightstand #142', 'Bedroom 3 – Nightstand #142 lamp'):
        o = get(n)
        if o: move(o, (dx, dy, 0), 'review r2: bed + nightstands centred on the paisley/teak field')
    blo, bhi = fb(bed)
    R['notes'].append(f'Bedroom 3 r3: field y {ys:.3f}..{yN:.3f} (centre {cy:.3f}); bed y {blo.y:.3f}..{bhi.y:.3f}; the S side is a bedside (nightstand), not a route')

def maid_r3():
    INDIGO, TERRA = '#2b3f63', '#b5532f'
    bed = get("Maid's Room – Bed #61")
    if bed:
        _set_mix_b("Maid's Room – Bed #61 cover reverse", TERRA, 1.25)
        R['modified'].append({'name': bed.name, 'change': 'turn-down (white throw) -> terracotta', 'why': 'review r2: hero colours'})
        if not get(P + "Maid's Room cushion"):
            try:
                import soft
                c = soft.make_cushion(P + "Maid's Room cushion", 0.42, 0.40, INDIGO, pattern='block', fabric='cotton'); lo, hi = fb(c); blo, bhi = fb(bed)
                cx_, cy_ = blo.x + 0.75, bhi.y - 0.18
                dg = bpy.context.evaluated_depsgraph_get(); top = None
                for q in meshes(bed):
                    inv = q.matrix_world.inverted(); h, loc, *_ = q.evaluated_get(dg).ray_cast(inv @ Vector((cx_, cy_, 1.5)), inv.to_3x3() @ Vector((0, 0, -1)))
                    if h: z = (q.matrix_world @ loc).z; top = z if top is None or z > top else top
                c.matrix_world = Matrix.Translation((cx_ - (lo.x + hi.x) / 2, (bhi.y - 0.06) - hi.y, ((top or 0.55) - 0.01) - lo.z)) @ c.matrix_world; upd()
                created(c, 'review r2: indigo hand-block-print cushion against the wall (the room\'s one print)')
            except Exception as e: R['skipped'].append(f'maid cushion: {e!r}')
    lp = get(P + "Maid's Room lamp")
    if lp and not get(P + "Maid's Room lamp light"):
        lo, hi = fb(lp); ld = bpy.data.lights.new(P + "Maid's Room lamp light", 'POINT'); ld.energy = 22; ld.color = (1.0, 0.68, 0.36); ld.shadow_soft_size = 0.04
        lo_ = link(bpy.data.objects.new(P + "Maid's Room lamp light", ld)); lo_.location = ((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z + (hi.z - lo.z) * 0.72)
        lo_.parent = lp; lo_.matrix_parent_inverse = lp.matrix_world.inverted(); created(lo_, 'review r2: the lamp is lit (2700 K point light in the shade)')
    # maid bath: teak plinth vanity + honed stone vessel basin + round teak mirror; flush plate on the wall; jittered glazed tile
    va = get("Maid's Bathroom – Vanity #65"); fl = get("Floor Maid's Bathroom")
    if va and fl and not get(P + "Maid's Bath vanity top"):
        vlo, vhi = fb(va); delete(va, 'review r2: white box vanity -> teak plinth vanity with a stone vessel basin and a round teak mirror')
        ex = wall_dist(((vlo.x + vhi.x) / 2, (vlo.y + vhi.y) / 2, 0.9), (1, 0, 0)); face = (vlo.x + vhi.x) / 2 + ex if ex else vhi.x
        face -= 0.009                                                   # tile wainscot
        cyv = (vlo.y + vhi.y) / 2; teak = _desk_teak(); stone = bpy.data.materials.get('Stone stone'); br = _antique_brass()
        D, Wv = 0.44, 0.58
        created(_box(P + "Maid's Bath vanity top", (face - D, cyv - Wv / 2, 0.80), (face, cyv + Wv / 2, 0.845), teak), 'teak vanity top')
        created(_box(P + "Maid's Bath vanity drawer", (face - D + 0.03, cyv - Wv / 2 + 0.02, 0.62), (face, cyv + Wv / 2 - 0.02, 0.80), teak), 'teak drawer box (wall-hung)')
        created(_box(P + "Maid's Bath vanity pull", (face - D + 0.022, cyv - 0.06, 0.70), (face - D + 0.03, cyv + 0.06, 0.715), br), 'antique-brass pull')
        import common as Cm
        try:
            import lamps
            bs = lamps.lathe(P + "Maid's Bath basin", [(0.0, 0.0), (0.09, 0.002), (0.17, 0.04), (0.19, 0.12), (0.185, 0.125)], stone, segs=48, thick=0.012)
            bs.location = (face - D / 2 - 0.02, cyv, 0.845); upd(); created(bs, 'honed stone vessel basin')
        except Exception as e: R['skipped'].append(f'basin: {e!r}')
        sp = Cm.cyl(P + "Maid's Bath tap", 0.012, 0.16, (face - 0.08, cyv, 1.03), br, segments=16, axis='X'); created(sp, 'antique-brass wall spout')
        mr = Cm.cyl(P + "Maid's Bath mirror frame", 0.30, 0.028, (face - 0.014, cyv, 1.50), bpy.data.materials.get('bed wood #8a5a33') or teak, segments=64, axis='X', bevel=0.006)
        mg = bpy.data.materials.get('Decor mirror glass') or Cm.mat(P + 'mirror', '#dfe3e2', 0.02, 1.0)
        gl = Cm.cyl(P + "Maid's Bath mirror glass", 0.255, 0.006, (face - 0.031, cyv, 1.50), mg, segments=64, axis='X'); gl.parent = mr; gl.matrix_parent_inverse = mr.matrix_world.inverted()
        created(mr, 'round teak-framed mirror (0.60 m) over the basin')
        s = get(P + "Maid's Bath sconce")
        if s: s.matrix_world = Matrix.Translation((0, cyv - s.matrix_world.translation.y, 1.92 - s.matrix_world.translation.z)) @ s.matrix_world; upd()
    fp = get(P + "Maid's Bath flush plate"); bx = get(P + "Maid's Bath cistern box top")
    if fp and bx and fp.get('v8_on_wall') is None:
        blo_, bhi_ = fb(bx); flo_, fhi_ = fb(fp); cx = (flo_.x + fhi_.x) / 2; delete(fp, 'moved to the wall above the ledge')
        n = _box(P + "Maid's Bath flush plate", (cx - 0.075, bhi_.y - 0.006, bhi_.z + 0.08), (cx + 0.075, bhi_.y, bhi_.z + 0.30), _aged_brass())
        n['v8_on_wall'] = 1; created(n, 'review r2: 150 x 220 mm aged-brass flush plate on the tiled wall above the ledge')
    _tile_jitter()

def _aged_brass():
    m = bpy.data.materials.get(P + 'aged brass satin')
    if m: return m
    m = copy_mat('Brass door hardware', P + 'aged brass satin')
    p = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if p: p.inputs['Roughness'].default_value = 0.55
    return m

def _tile_jitter():
    """per-tile value/hue jitter (+-8 %), glaze roughness variation and softer (bevelled) joints on the glazed terracotta tile"""
    m = bpy.data.materials.get(P + 'glazed terracotta tile')
    if not m or m.get('v8_jitter'): return
    nt = m.node_tree; N = nt.nodes.new; L = nt.links.new
    br = next(n for n in nt.nodes if n.type == 'TEX_BRICK'); cv = br.inputs['Vector'].links[0].from_node
    p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); mx = next(n for n in nt.nodes if n.type == 'MIX' and n.data_type == 'RGBA')
    sep = N('ShaderNodeSeparateXYZ'); L(cv.outputs[0], sep.inputs[0])
    def fl(s):
        a = N('ShaderNodeMath'); a.operation = 'MULTIPLY'; a.inputs[1].default_value = 10.0; L(s, a.inputs[0])
        b = N('ShaderNodeMath'); b.operation = 'FLOOR'; L(a.outputs[0], b.inputs[0]); return b.outputs[0]
    cid = N('ShaderNodeCombineXYZ'); L(fl(sep.outputs['X']), cid.inputs['X']); L(fl(sep.outputs['Y']), cid.inputs['Y'])
    wn = N('ShaderNodeTexWhiteNoise'); wn.noise_dimensions = '3D'; L(cid.outputs[0], wn.inputs['Vector'])
    hs = N('ShaderNodeHueSaturation'); L(mx.outputs['Result'], hs.inputs['Color'])
    hr = N('ShaderNodeMapRange'); L(wn.outputs['Value'], hr.inputs['Value']); hr.inputs['To Min'].default_value = 0.485; hr.inputs['To Max'].default_value = 0.515
    vr = N('ShaderNodeMapRange'); L(wn.outputs['Color'], vr.inputs['Value']); vr.inputs['To Min'].default_value = 0.92; vr.inputs['To Max'].default_value = 1.08
    L(hr.outputs['Result'], hs.inputs['Hue']); L(vr.outputs['Result'], hs.inputs['Value'])
    L(hs.outputs['Color'], p.inputs['Base Color'])
    rr = N('ShaderNodeMapRange'); L(wn.outputs['Value'], rr.inputs['Value']); rr.inputs['To Min'].default_value = 0.14; rr.inputs['To Max'].default_value = 0.32
    rm = N('ShaderNodeMath'); rm.operation = 'MAXIMUM'
    old = p.inputs['Roughness'].links[0].from_node if p.inputs['Roughness'].links else None
    if old: L(old.outputs['Result'], rm.inputs[0])
    L(rr.outputs['Result'], rm.inputs[1]); L(rm.outputs[0], p.inputs['Roughness'])
    br.inputs['Mortar Smooth'].default_value = 0.6
    m['v8_jitter'] = 1; R['modified'].append({'name': m.name, 'change': 'per-tile hue/value jitter +-8 %, glaze roughness 0.14-0.32, softened (bevelled) joints', 'why': 'review r2'})

def balustrade_r3():
    bal = get('Balustrade Master Balcony glass and rail')
    if not bal or get(P + 'Master balcony shoe channel 0'): return
    ge = bpy.data.materials.get(P + 'glass edge neutral') or copy_mat('Glass edge', P + 'glass edge neutral')
    if ge:
        pr = next((n for n in ge.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if pr and not pr.inputs['Base Color'].links: pr.inputs['Base Color'].default_value = (*_lin('#a9b2a8'), 1)
        swap_mat(bal, 'Glass edge', ge, 'review r2: neutral low-tint glass edge (no cyan line)')
    gi = next((i for i, s in enumerate(bal.material_slots) if s.material and s.material.name == 'Glass pane'), None)
    if gi is None: return
    mw = bal.matrix_world; me = bal.data; runs = {}
    for p in me.polygons:                                               # big glass faces only, clustered by plane (5 cm bins)
        if p.material_index != gi or p.area < 0.05: continue
        n = (mw.to_3x3() @ p.normal).normalized(); c = mw @ p.center
        if abs(n.x) > 0.9: key = ('x', round(c.x / 0.05))
        elif abs(n.y) > 0.9: key = ('y', round(c.y / 0.05))
        else: continue
        for v in p.vertices:
            w = mw @ me.vertices[v].co; r = runs.setdefault(key, [Vector((1e9,) * 3), Vector((-1e9,) * 3)])
            r[0] = Vector(map(min, r[0], w)); r[1] = Vector(map(max, r[1], w))
    merged = {}
    for (ax_, b), (lo, hi) in runs.items():                             # the two faces of one pane -> one run
        k2 = next((k for k in merged if k[0] == ax_ and abs(k[1] - b) <= 1), (ax_, b))
        if k2 in merged: merged[k2] = [Vector(map(min, merged[k2][0], lo)), Vector(map(max, merged[k2][1], hi))]
        else: merged[k2] = [lo, hi]
    runs = {k[0] + str(i): v for i, (k, v) in enumerate(merged.items())}
    ab = _antique_brass()
    for k, (key, (lo, hi)) in enumerate(runs.items()):
        gz = ground_z((lo.x + hi.x) / 2, (lo.y + hi.y) / 2); z0 = min(lo.z - 0.005, gz if gz is not None else lo.z)
        if key.startswith('y'): c = (lo.y + hi.y) / 2; a, b = (lo.x, c - 0.022, z0), (hi.x, c + 0.022, lo.z + 0.09)
        else: c = (lo.x + hi.x) / 2; a, b = (c - 0.022, lo.y, z0), (c + 0.022, hi.y, lo.z + 0.09)
        created(_box(P + f'Master balcony shoe channel {k}', a, b, ab), 'review r2: continuous 44 mm antique-brass shoe channel along the glass base (replaces the lone spigot block look)')

def curtain_rods_r3(extra=0.15):
    """review r2: rods ran ~0.5 m past the curtain stack with nothing on them; each rod end now stops `extra` past its outermost stack,
    finial and bracket brought in with it"""
    for name in ('Living – Curtains #26', 'Family Lounge – Curtains #138', 'Bedroom 3 – Curtains #148', 'Bedroom 2 – Curtains #103'):
        root = get(name)
        if not root: continue
        parts = meshes(root); rod = next((q for q in parts if q.name.endswith('_rod')), None)
        cl = [bounds([q]) for q in parts if '_cloth' in q.name]
        if not rod or not cl: continue
        rlo, rhi = bounds([rod]); ax = Vector((1, 0, 0)) if (rhi.x - rlo.x) > (rhi.y - rlo.y) else Vector((0, 1, 0))
        for sign in (1, -1):
            a = ax * sign; alo, ahi = bounds(parts); ext = max(ahi.dot(a), alo.dot(a))
            cmax = max(max(lo.dot(a), hi.dot(a)) for lo, hi in cl)
            rod_end = max(rlo.dot(a), rhi.dot(a))
            if rod_end - cmax <= extra + 0.05: continue
            delta = (cmax + extra) - rod_end
            for q in parts:
                if q is rod:
                    me = q.data; inv = q.matrix_world.inverted()
                    for v in me.vertices:
                        w = q.matrix_world @ v.co
                        if w.dot(a) > cmax + extra: v.co = inv @ (w + a * ((cmax + extra) - w.dot(a)))
                    me.update()
                elif '_cloth' not in q.name and not q.name.endswith('_rings'):
                    lo, hi = bounds([q]); c = (lo + hi) / 2
                    if c.dot(a) > cmax + 0.02: q.matrix_world = Matrix.Translation(a * delta) @ q.matrix_world
            upd(); R['modified'].append({'name': name, 'change': f"rod {'+' if sign > 0 else '-'}{'x' if ax.x else 'y'} end shortened by {-delta:.2f} m to {extra:.2f} m past the stack, finial/bracket moved in", 'why': 'review r2: bare rod past the curtain'})


def no_cane_r4():
    """STYLE.md: no cane anywhere except the master nightstands. The v5 cane-dome pendants in Bedrooms 2 and 3 become antique-brass
    pendants (a different model in each room, dropped to 2.25 m so they sit higher in the frame), the room light moves to the new bulb;
    the cane back panels of the West and Master balcony chairs become solid walnut."""
    try:
        import lamps
    except Exception as e:
        R['skipped'].append(f'no_cane_r4: {e!r}'); return
    for room, style, rad in (('Bedroom 2', 'brass_cone', 0.21), ('Bedroom 3', 'brass_lantern', 0.17)):
        old = get(f'{room} – Ceiling pendant')
        if not old or get(P + f'{room} pendant'): continue
        lo, hi = fb(old); top = old.matrix_world.translation.copy(); top.x, top.y = (lo.x + hi.x) / 2, (lo.y + hi.y) / 2; top.z = hi.z
        delete(old, 'STYLE: no cane - cane dome pendant replaced by an antique-brass pendant')
        pd = lamps.make_pendant(P + f'{room} pendant', style, rad, 0.65)
        pd.matrix_world = Matrix.Translation(top); upd()
        for q in meshes(pd):
            for sl in q.material_slots:
                if sl.material and sl.material.name == 'Lamp brass': sl.material = _antique_brass()
        b = pd.get('bulb'); lt = get(f'{room} – Light')
        if lt and b is not None: lt.matrix_world = Matrix.Translation(top + Vector(b)); upd()
        created(pd, f'{style} pendant in Antique brass (drop 0.65 m), the room light moved to its bulb')
    # West Balcony chairs #186-189 are owned by helper V (v8_cane, runs after this package) - not touched here
    o = get('Master Balcony – Chair #215'); tk = _old_teak()
    if o:
        for src in ('seat_cane', 'seat_wood_5a3620'):
            swap_mat(o, src, tk, 'STYLE: no cane; frame in the same oiled old teak as helper V\'s West Balcony chairs (#7A4F2C, oiled satin)')


def _old_teak():
    m = bpy.data.materials.get(P + 'old teak oiled')
    if m: return m
    m = bpy.data.materials.new(P + 'old teak oiled'); m.use_nodes = True
    pr = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    pr.inputs['Base Color'].default_value = (*_lin('#7a4f2c'), 1); pr.inputs['Roughness'].default_value = 0.45
    return m


# ---------------------------------------------------------------- round 4 (review r3)
def _set_mix_tint(mname, hexcol, which='last_mix', gain=1.0):
    m = bpy.data.materials.get(mname)
    if not m: return False
    mixes = [n for n in m.node_tree.nodes if n.type == 'MIX' and not n.inputs['B'].links]
    if not mixes: return False
    tgt = mixes[-1] if which == 'last_mix' else next((n for n in mixes if n.blend_type == 'MULTIPLY'), mixes[0])
    tgt.inputs['B'].default_value = (*[v * gain for v in _lin(hexcol)], 1); return True

def r4_fixes():
    WARM = '#e9dfcf'
    # walls: warm lime, not sage/grey (Bed 2) or peach/mauve (Bed 3)
    for mn in ('Plaster Paint Bedroom 2', 'Plaster Paint Bedroom 3'):
        if _set_mix_tint(mn, WARM, 'last_mix'):
            R['modified'].append({'name': mn, 'change': f'tint -> warm lime {WARM}', 'why': 'review r3: walls read blue-grey / mauve'})
    # bedding: ivory linen in Bed 2 and Bed 3 (copies, other rooms untouched)
    for room, bn in (('Bedroom 2', 'Bedroom 2 – Bed #95'), ('Bedroom 3', 'Bedroom 3 – Bed #140')):
        bed = get(bn)
        if not bed: continue
        for src in ('bed sheet', 'bed pillow'):
            nm = bpy.data.materials.get(P + f'{src} ivory') or copy_mat(src, P + f'{src} ivory')
            if nm:
                mx = next((n for n in nm.node_tree.nodes if n.type == 'MIX' and n.blend_type == 'MULTIPLY' and not n.inputs['B'].links), None)
                if mx: mx.inputs['B'].default_value = (*[v * 1.82 for v in _lin('#efe8da')], 1)
                swap_mat(bed, src, nm, 'review r3: ivory linen bedding (#efe8da), not stark white')
    # Bed 2 mural: hue-keyed remap baked into a packed copy (sage -> teal, olive -> ochre, blush -> terracotta, cream ground kept)
    wp = bpy.data.materials.get('Wallpaper leaf_light')
    if wp and not wp.get('v8_recol'):
        nt = wp.node_tree; img = next((n for n in nt.nodes if n.type == 'TEX_IMAGE' and n.image and 'paper_grain' not in n.image.name), None)
        if img:
            import numpy as np
            src = img.image; Wd, Ht = src.size; px = np.empty(Wd * Ht * 4, np.float32); src.pixels.foreach_get(px); px = px.reshape(-1, 4)
            rgb = np.clip(px[:, :3], 0, 1); mx = rgb.max(1); mn = rgb.min(1); d = mx - mn; V = mx; S = np.where(mx > 0, d / np.maximum(mx, 1e-6), 0)
            r, g, b = rgb.T; dd = np.maximum(d, 1e-6)
            H = np.where(mx == r, ((g - b) / dd) % 6, np.where(mx == g, (b - r) / dd + 2, (r - g) / dd + 4)) / 6; H = np.where(d == 0, 0, H)
            pw = lambda x, c: np.interp(x, *zip(*c))
            H = pw(H, [(0, 0.035), (0.06, 0.045), (0.10, 0.075), (0.13, 0.10), (0.150, 0.11), (0.158, 0.45), (0.40, 0.49), (0.85, 0.50), (0.92, 0.03), (1, 0.035)])
            S = pw(S, [(0, 0), (0.125, 0.125), (0.16, 0.32), (0.22, 0.52), (0.35, 0.72), (1, 1)])
            V = pw(V, [(0, 0), (0.80, 0.62), (0.90, 0.82), (0.93, 0.93), (1, 1)])
            i = np.floor(H * 6).astype(int) % 6; f = H * 6 - np.floor(H * 6); p_ = V * (1 - S); q = V * (1 - f * S); t = V * (1 - (1 - f) * S)
            out = np.select([(i == k)[:, None] for k in range(6)], [np.stack(c, 1) for c in ((V, t, p_), (q, V, p_), (p_, V, t), (p_, q, V), (t, p_, V), (V, p_, q))])
            ni = bpy.data.images.new('leaf_light_hero', Wd, Ht); ni.colorspace_settings.name = src.colorspace_settings.name
            ni.pixels.foreach_set(np.concatenate([out, px[:, 3:]], 1).astype(np.float32).ravel()); ni.pack()
            img.image = ni; wp['v8_recol'] = 1
            hs = next((n for n in nt.nodes if n.type == 'HUE_SAT'), None)
            if hs: hs.inputs['Hue'].default_value = 0.5; hs.inputs['Saturation'].default_value = 1.0; hs.inputs['Value'].default_value = 1.0
            R['modified'].append({'name': wp.name, 'change': 'print recoloured (baked, packed leaf_light_hero): sage -> teal, olive -> ochre, blush -> terracotta on the cream ground', 'why': 'review r3: the one print shares the hero colours'})
    # Bed 2 bedsides: a matched pair of wall-hung teak ledge-drawers under the paired sconces
    if not get(P + 'Bedroom 2 bedside drawer E'):
        for n in (P + 'Bedroom 2 bedside ledge E', P + 'Bedroom 2 ledge ceramic', 'Bedroom 2 – Nightstand #96', P + 'Bedroom 2 nightstand books'):
            o = get(n)
            if o: delete(o, 'review r3: bedsides rebuilt as a matched pair of ledge-drawers')
        teak = _desk_teak(); br = _antique_brass(); bed = get('Bedroom 2 – Bed #95')
        if bed:
            blo, bhi = fb(bed)
            for side, sn in (('E', P + 'Bedroom 2 sconce'), ('W', P + 'Bedroom 2 sconce W')):
                sc = get(sn)
                if not sc: continue
                slo, shi = fb(sc); cx = (slo.x + shi.x) / 2; Wd = 0.24
                sw = wall_dist((cx, blo.y + 0.4, 0.55), (0, -1, 0)); wy = (blo.y + 0.4 - sw) if sw else slo.y
                if side == 'E': cx = min(cx, bhi.x + 0.012 + Wd / 2)
                else: cx = max(cx, blo.x - 0.012 - Wd / 2)
                sc.matrix_world = Matrix.Translation((cx - (slo.x + shi.x) / 2, 0, 0)) @ sc.matrix_world
                body = _teak_box(P + f'Bedroom 2 bedside drawer {side}', (Wd, 0.30, 0.12), (cx, wy + 0.151, 0.55), teak)
                upd()
                created(body, 'review r3: wall-hung teak ledge-drawer 0.24 x 0.30 x 0.12 m (width set by the wardrobe-door swing on the E side; the W side matches)')
                grv = _box(P + f'Bedroom 2 bedside drawer {side} reveal', (cx - Wd / 2 + 0.012, wy + 0.299, 0.505), (cx + Wd / 2 - 0.012, wy + 0.3025, 0.508), bpy.data.materials.get('cg_shadow') or teak)
                grv.parent = body; grv.matrix_parent_inverse = body.matrix_world.inverted()
                kn = _box(P + f'Bedroom 2 bedside drawer {side} pull', (cx - 0.035, wy + 0.301, 0.535), (cx + 0.035, wy + 0.312, 0.547), br)
                kn.parent = body; kn.matrix_parent_inverse = body.matrix_world.inverted()
                try:
                    import decor
                    bk = decor.make_books(P + f'Bedroom 2 bedside books {side}', 1 if side == 'E' else 2, 0.17); bl, bh = fb(bk)
                    bk.matrix_world = Matrix.Translation((cx - (bl.x + bh.x) / 2, wy + 0.15 - (bl.y + bh.y) / 2, 0.61 - bl.z)) @ bk.matrix_world; upd()
                    created(bk, 'styling: book(s) on the ledge-drawer')
                    if side == 'E':
                        bl, bh = fb(bk); vs = decor.make_vase(P + 'Bedroom 2 ledge ceramic', 0.15, 'ceramic', '#e39b26'); vl, vh = fb(vs)
                        vs.matrix_world = Matrix.Translation((cx + 0.04 - (vl.x + vh.x) / 2, wy + 0.17 - (vl.y + vh.y) / 2, bh.z - vl.z)) @ vs.matrix_world; upd()
                        created(vs, 'saffron ceramic on the book')
                    else:
                        vs = decor.make_vase(P + 'Bedroom 2 ledge ceramic W', 0.13, 'ceramic', '#1f6f6a'); vl, vh = fb(vs); bl, bh = fb(bk)
                        vs.matrix_world = Matrix.Translation((cx + 0.05 - (vl.x + vh.x) / 2, wy + 0.17 - (vl.y + vh.y) / 2, bh.z - vl.z)) @ vs.matrix_world; upd()
                        created(vs, 'teal ceramic on the books (pair, hero colours)')
                except Exception as e: R['skipped'].append(f'ledge styling {side}: {e!r}')
    # throw: true terracotta, no sheen haze
    m = bpy.data.materials.get('Bedroom 2 – Bed #95 runner')
    if m:
        mx = next((n for n in m.node_tree.nodes if n.type == 'MIX' and n.blend_type == 'MULTIPLY'), None); pr = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if mx and not mx.inputs['B'].links: mx.inputs['B'].default_value = (*[v * 1.0 for v in _lin('#a9461c')], 1)
        if pr: pr.inputs['Sheen Weight'].default_value = 0.05
    # Bed 3: ONE paisley plane, corner to corner, flush with the pier face (build-out over the recess)
    w = get('Walls'); wpb = bpy.data.materials.get('Wallpaper buta_teal'); pn = get(P + 'Bedroom 3 headboard panel')
    if w and wpb and pn and not get(P + 'Bedroom 3 paisley build-out'):
        for n in (P + 'Bedroom 3 pier paisley', P + 'Bedroom 3 pier return paisley'):
            o = get(n)
            if o: delete(o, 'review r3: replaced by one paisley build-out plane (no seam)')
        pier = [o for o in bpy.data.objects if o.parent is None and o.name.startswith('v8_wallfix M11')]
        plo, phi = bounds(pier) if pier else (Vector((6.121, -0.4925, 0)), Vector((6.411, 0.94, 2.9)))
        nlo, nhi = fb(pn); recess = nlo.x - 0.001; px = phi.x
        sw = wall_dist((px + 0.3, 0.5, 1.2), (0, -1, 0)); ys = (0.5 - sw) if sw else -0.338
        cz = wall_dist((px + 0.3, 0.5, 2.0), (0, 0, 1)); ceil = 2.0 + cz if cz else 2.9
        hz = nhi.z + 0.03
        created(_clad(P + 'Bedroom 3 paisley build-out', (recess, ys + 0.001, hz), (px + 0.004, 2.7547 - 0.002, ceil - 0.0005), wpb, w),
                'review r3: paisley on ONE plane flush with the pier face, corner to corner (one object, no seam), ends on the same line as the teak panel')
    # Bed 3: richer rani cotton, lamps lit
    if get('Bedroom 3 – Bed #140'):
        _set_mix_b('Bedroom 3 – Bed #140 cover', '#9e2258', 1.15)
        m = bpy.data.materials.get('Bedroom 3 – Bed #140 cover'); pr = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None) if m else None
        if pr: pr.inputs['Sheen Weight'].default_value = 0.35
    for n in ('Bedroom 3 – Nightstand #141 lamp', 'Bedroom 3 – Nightstand #142 lamp'):
        lp = get(n)
        if lp and not get(P + n + ' light'):
            lo, hi = fb(lp); ld = bpy.data.lights.new(P + n + ' light', 'POINT'); ld.energy = 18; ld.color = (1.0, 0.68, 0.36); ld.shadow_soft_size = 0.04
            lo_ = link(bpy.data.objects.new(P + n + ' light', ld)); lo_.location = ((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z + (hi.z - lo.z) * 0.72)
            lo_.parent = lp; lo_.matrix_parent_inverse = lp.matrix_world.inverted(); created(lo_, 'review r3: lamp lit (2700 K) so the pink linen shade glows')
    # balcony chairs: slatted old-teak backs (4 horizontal slats) in place of the cane panel
    oak = _old_teak()
    for n in ('Master Balcony – Chair #215',):                 # West Balcony #186-189: helper V (v8_cane)
        ch = get(n)
        if not ch or get(P + n + ' slat 0'): continue
        cane = next((q for q in meshes(ch) if q.name.endswith('_cane')), None)
        if not cane: continue
        lo, hi = bounds([cane]); delete(cane, 'STYLE CANE: balcony chair back -> slatted old teak')
        H = hi.z - lo.z; g = 0.012; sh = (H - 3 * g) / 4
        for k in range(4):
            z0 = lo.z + k * (sh + g)
            s = _box(P + n + f' slat {k}', (lo.x, lo.y, z0), (hi.x, hi.y, z0 + sh), oak); s.parent = ch; s.matrix_parent_inverse = ch.matrix_world.inverted()
        R['created'].append({'name': P + n + ' slat 0..3', 'why': 'STYLE CANE: 4 horizontal slats in oiled old teak #7A4F2C (matches helper V), 12 mm gaps'})


# ---------------------------------------------------------------- round 5 (review r4)
def _nt(m):
    nt = m.node_tree; return nt, nt.nodes.new, nt.links.new


def _jitter(m, colour_hex, amp=0.04, scale=60.0, stretch=None):
    """base colour = true albedo x (1 +- amp) object-space noise (optionally stretched = slub)"""
    nt, N, L = _nt(m); pr = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    for l in list(pr.inputs['Base Color'].links): nt.links.remove(l)
    tc = N('ShaderNodeTexCoord'); nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 3.0
    if stretch:
        vm = N('ShaderNodeVectorMath'); vm.operation = 'MULTIPLY'; vm.inputs[1].default_value = stretch; L(tc.outputs['Object'], vm.inputs[0]); L(vm.outputs[0], nz.inputs['Vector'])
    else: L(tc.outputs['Object'], nz.inputs['Vector'])
    mr = N('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 1 - amp; mr.inputs['To Max'].default_value = 1 + amp
    mr.inputs['From Min'].default_value = 0.3; mr.inputs['From Max'].default_value = 0.7; L(nz.outputs['Fac'], mr.inputs['Value'])
    mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1.0
    mx.inputs['A'].default_value = (*_lin(colour_hex), 1); L(mr.outputs['Result'], mx.inputs['B']); L(mx.outputs['Result'], pr.inputs['Base Color'])
    return nt, N, L, pr, tc


def _bump(m, pr, tc, kind, scale, strength, distance=0.002, extra=None):
    nt, N, L = _nt(m)
    if kind == 'weave':                                        # two orthogonal fine band sets = plain weave
        a = N('ShaderNodeTexWave'); a.wave_type = 'BANDS'; a.bands_direction = 'X'; a.inputs['Scale'].default_value = scale
        b = N('ShaderNodeTexWave'); b.wave_type = 'BANDS'; b.bands_direction = 'Y'; b.inputs['Scale'].default_value = scale
        for w in (a, b): L(tc.outputs['Object'], w.inputs['Vector'])
        h = N('ShaderNodeMath'); h.operation = 'MULTIPLY'; L(a.outputs['Fac'], h.inputs[0]); L(b.outputs['Fac'], h.inputs[1]); hs = h.outputs[0]
    else:                                                      # slub / crease noise
        nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 4.0; L(tc.outputs['Object'], nz.inputs['Vector']); hs = nz.outputs['Fac']
    if extra is not None:
        ad = N('ShaderNodeMath'); ad.operation = 'ADD'; L(hs, ad.inputs[0]); L(extra, ad.inputs[1]); hs = ad.outputs[0]
    bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = strength; bp.inputs['Distance'].default_value = distance; L(hs, bp.inputs['Height'])
    old = pr.inputs['Normal'].links[0].from_socket if pr.inputs['Normal'].links else None
    if old: L(old, bp.inputs['Normal'])
    L(bp.outputs['Normal'], pr.inputs['Normal']); return bp


def _fabric(name, hexcol, rough, amp=0.04, sheen=0.0):
    m = bpy.data.materials.get(name)
    if m: return m, None
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt, N, L, pr, tc = _jitter(m, hexcol, amp, 45.0)
    pr.inputs['Roughness'].default_value = rough; pr.inputs['Specular IOR Level'].default_value = 0.3
    pr.inputs['Sheen Weight'].default_value = sheen; pr.inputs['Sheen Tint'].default_value = (*_lin(hexcol), 1)
    try: pr.inputs['Coat Weight'].default_value = 0.0
    except Exception: pass
    m.diffuse_color = (*_lin(hexcol), 1); return m, tc


def _slot_set(o, mat, why, only=None):
    if not o or o.type != 'MESH': return
    if o.data.users > 1: o.data = o.data.copy()
    for i, s in enumerate(o.material_slots):
        if only is None or i in only: s.material = mat
    R['modified'].append({'name': o.name, 'change': f'material -> {mat.name}', 'why': why})


def _frame_flange(o, mat, w=0.010, t=0.004):
    """10 mm flat flange around a pillow's outline in its two largest local dims, at mid-thickness (parented)"""
    lo = Vector([min(c[i] for c in o.bound_box) for i in range(3)]); hi = Vector([max(c[i] for c in o.bound_box) for i in range(3)])
    d = hi - lo; ax = sorted(range(3), key=lambda i: -d[i]); a, b, c = ax; mid = (lo[c] + hi[c]) / 2
    bm = bmesh.new()
    def V(u, v, z):
        p = [0, 0, 0]; p[a] = u; p[b] = v; p[c] = z; return bm.verts.new(p)
    # the cushion edge sits ~25 mm inside its bbox; flange runs from 30 mm inside to 10 mm outside
    ins = 0.10                                                 # inner edge buried 100 mm inside the cushion: only the outer lip shows, no hollow-frame gap
    O = [(lo[a] - w, lo[b] - w), (hi[a] + w, lo[b] - w), (hi[a] + w, hi[b] + w), (lo[a] - w, hi[b] + w)]
    I = [(lo[a] + ins, lo[b] + ins), (hi[a] - ins, lo[b] + ins), (hi[a] - ins, hi[b] - ins), (lo[a] + ins, hi[b] - ins)]
    for z in (mid - t / 2, mid + t / 2):
        ov = [V(u, v, z) for u, v in O]; iv = [V(u, v, z) for u, v in I]
        for k in range(4): bm.faces.new((ov[k], ov[(k + 1) % 4], iv[(k + 1) % 4], iv[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(o.name + ' flange'); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    f = link(bpy.data.objects.new(P + o.name + ' flange', me)); f.parent = o; f.matrix_parent_inverse.identity(); f.matrix_basis.identity(); return f


def _fringe(o, mat, length=0.06, pitch=0.012):
    """knotted fringe along the lowest boundary edges (the hanging ends) of a draped textile"""
    dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg); me = ev.to_mesh(); mw = o.matrix_world
    bm = bmesh.new(); bm.from_mesh(me); ev.to_mesh_clear()
    bnd = [e for e in bm.edges if e.is_boundary]
    zs = sorted((mw @ v.co).z for e in bnd for v in e.verts); zmin = zs[0] if zs else 0
    low = [((mw @ e.verts[0].co), (mw @ e.verts[1].co)) for e in bnd if max((mw @ v.co).z for v in e.verts) < zmin + 0.03]
    bm.free()
    out = bmesh.new(); n = 0
    cen = sum((mw @ Vector(c) for c in o.bound_box), Vector()) / 8
    def box(c, sx, sy, sz):
        r = bmesh.ops.create_cube(out, size=1.0)['verts']; bmesh.ops.scale(out, vec=(sx, sy, sz), verts=r); bmesh.ops.translate(out, vec=c, verts=r)
    for p0, p1 in low:
        L_ = (p1 - p0).length; k = max(1, int(L_ / pitch))
        for i in range(k):
            p = p0.lerp(p1, (i + 0.5) / k); ln = length * (0.9 + 0.2 * ((n * 7919) % 13) / 13)
            od = Vector((p.x - cen.x, p.y - cen.y, 0)); od = (od / od.length * 0.012) if od.length > 1e-6 else Vector(); p = p + od
            box(p + Vector((0, 0, -ln / 2)), 0.0035, 0.0035, ln); n += 1
            if n % 4 == 0: box(p + Vector((0, 0, -0.014)), 0.012, 0.012, 0.009)
    if not n: out.free(); return None
    m2 = bpy.data.meshes.new(o.name + ' fringe'); out.to_mesh(m2); out.free(); m2.materials.append(mat)
    f = link(bpy.data.objects.new(P + o.name + ' fringe', m2)); return f


def _translucent_shade(m, amount=0.3):
    if not m or m.get('v8_transl'): return
    nt, N, L = _nt(m); pr = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None); out = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None)
    if not pr or not out: return
    tr = N('ShaderNodeBsdfTranslucent')
    if pr.inputs['Base Color'].links: L(pr.inputs['Base Color'].links[0].from_socket, tr.inputs['Color'])
    else: tr.inputs['Color'].default_value = pr.inputs['Base Color'].default_value
    mx = N('ShaderNodeMixShader'); mx.inputs[0].default_value = amount; L(pr.outputs[0], mx.inputs[1]); L(tr.outputs[0], mx.inputs[2]); L(mx.outputs[0], out.inputs['Surface'])
    m['v8_transl'] = 1


def _aged_pot(pot):
    """unglazed aged terracotta: true #a65a3c, salt bloom (whitish, noise-masked, stronger near the rim), roughness 0.9"""
    m = bpy.data.materials.get(P + 'aged terracotta')
    if not m:
        m = bpy.data.materials.new(P + 'aged terracotta'); m.use_nodes = True
        nt, N, L, pr, tc = _jitter(m, '#a65a3c', 0.06, 18.0)
        mx = pr.inputs['Base Color'].links[0].from_node
        nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 9.0; nz.inputs['Detail'].default_value = 6.0; L(tc.outputs['Object'], nz.inputs['Vector'])
        sep = N('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], sep.inputs[0])
        ad = N('ShaderNodeMath'); ad.operation = 'ADD'; L(nz.outputs['Fac'], ad.inputs[0]); L(sep.outputs['Z'], ad.inputs[1])
        rp = N('ShaderNodeMapRange'); rp.inputs['From Min'].default_value = 0.92; rp.inputs['From Max'].default_value = 1.08; rp.inputs['To Max'].default_value = 0.35; L(ad.outputs[0], rp.inputs['Value'])
        bl = N('ShaderNodeMix'); bl.data_type = 'RGBA'; L(rp.outputs['Result'], bl.inputs[0]); L(mx.outputs['Result'], bl.inputs['A'])
        bl.inputs['B'].default_value = (*_lin('#d9d2c3'), 1); L(bl.outputs['Result'], pr.inputs['Base Color'])
        pr.inputs['Roughness'].default_value = 0.92; pr.inputs['Specular IOR Level'].default_value = 0.25
        _bump(m, pr, tc, 'noise', 40.0, 0.25)
    for q in [pot] + list(pot.children_recursive):
        if q.type == 'MESH' and q.material_slots:
            if q.data.users > 1: q.data = q.data.copy()
            names = [s.material.name.lower() if s.material else '' for s in q.material_slots]
            for i, s in enumerate(q.material_slots):
                if 'soil' not in names[i] and 'earth' not in names[i] and 'mulch' not in names[i]: s.material = m


def r5_fixes():
    WARM = '#e9dfcf'
    # 1. walls: TRUE warm lime albedo on every plaster slot of these rooms, plaster roughness 0.88, keep the plaster normal
    for mn in ('Plaster Paint Bedroom 2', 'Plaster Paint Bedroom 3', 'Plaster Paint Family Lounge', 'Plaster Paint Living', "Plaster Paint Maid's Room"):
        m = bpy.data.materials.get(mn)
        if not m or m.get('v8_r5'): continue
        nt, N, L, pr, tc = _jitter(m, WARM, 0.025, 6.0)
        for l in list(pr.inputs['Roughness'].links): nt.links.remove(l)
        pr.inputs['Roughness'].default_value = 0.88; m['v8_r5'] = 1; m.diffuse_color = (*_lin(WARM), 1)
        R['modified'].append({'name': mn, 'change': f'base colour = TRUE albedo {WARM} x (1 +- 2.5 %) noise (old 4-stage tint chain bypassed), roughness 0.88, plaster normal kept', 'why': 'review r4: walls read lavender'})
    # 2. bedding: one ivory linen with slub, roughness 0.8, light creases; 10 mm flange on the shams
    ivory, tc = _fabric(P + 'ivory linen', '#efe8da', 0.8, 0.03, sheen=0.15)
    if tc is not None:
        nt, N, L = _nt(ivory); pr = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        cr = N('ShaderNodeTexNoise'); cr.inputs['Scale'].default_value = 3.0; cr.inputs['Detail'].default_value = 2.0; L(tc.outputs['Object'], cr.inputs['Vector'])
        crm = N('ShaderNodeMath'); crm.operation = 'MULTIPLY'; crm.inputs[1].default_value = 3.0; L(cr.outputs['Fac'], crm.inputs[0])
        _bump(ivory, pr, tc, 'noise', 260.0, 0.18, 0.003, extra=crm.outputs[0])
        # slub: stretch the colour noise along X
        cn = next(n for n in nt.nodes if n.type == 'TEX_NOISE' and n.inputs['Scale'].default_value == 45.0)
        vm = N('ShaderNodeVectorMath'); vm.operation = 'MULTIPLY'; vm.inputs[1].default_value = (1.0, 12.0, 12.0); L(tc.outputs['Object'], vm.inputs[0]); L(vm.outputs[0], cn.inputs['Vector'])
    for bn in ('Bedroom 2 – Bed #95', 'Bedroom 3 – Bed #140'):
        for part in ('pillow 1', 'pillow 2', 'sheet'):
            o = get(f'{bn} {part}')
            if not o: continue
            _slot_set(o, ivory, 'review r4: ivory linen #efe8da (true albedo, slub, roughness 0.8)')
            if part.startswith('pillow') and not get(P + o.name + ' flange'):
                created(_frame_flange(o, ivory), '10 mm flange (Oxford sham) at mid-thickness')
    # 3. Bed 2 throw: true terracotta handloom, waffle weave, 6 mm thick, 60 mm knotted fringe at both hanging ends
    th = get('Bedroom 2 – Bed #95 runner')
    if th:
        tm, tc = _fabric(P + 'terracotta handloom', '#b5562f', 0.85, 0.04)
        if tc is not None:
            pr = next(n for n in tm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); _bump(tm, pr, tc, 'weave', 160.0, 0.35, 0.002)
        _slot_set(th, tm, 'review r4: throw #b5562f, roughness 0.85, no sheen/coat, waffle weave')
        if not get(P + th.name + ' fringe'):
            fr = _fringe(th, tm)
            if fr: created(fr, '60 mm knotted fringe along both hanging ends')
            else: R['skipped'].append('throw fringe: no hanging boundary edges found')
        if not th.modifiers.get('v8 thickness'):
            md = th.modifiers.new('v8 thickness', 'SOLIDIFY'); md.thickness = 0.006; md.offset = 1.0
    # 4. Bed 3 rani bedspread: khadi weave, kantha running stitch every 40 mm, 9 mm thick at the drop
    dv = get('Bedroom 3 – Bed #140 duvet')
    if dv:
        km, tc = _fabric(P + 'rani khadi kantha', '#b8306e', 0.8, 0.04)
        if tc is not None:
            nt, N, L = _nt(km); pr = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
            rv = N('ShaderNodeTexNoise'); rv.inputs['Scale'].default_value = 25.0; L(tc.outputs['Object'], rv.inputs['Vector'])
            rr = N('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.74; rr.inputs['To Max'].default_value = 0.86; L(rv.outputs['Fac'], rr.inputs['Value']); L(rr.outputs['Result'], pr.inputs['Roughness'])
            st = N('ShaderNodeTexWave'); st.wave_type = 'BANDS'; st.bands_direction = 'Y'; st.wave_profile = 'SAW'; st.inputs['Scale'].default_value = 1.0 / 0.032
            L(tc.outputs['Object'], st.inputs['Vector'])
            dash = N('ShaderNodeTexWave'); dash.wave_type = 'BANDS'; dash.bands_direction = 'X'; dash.wave_profile = 'SAW'; dash.inputs['Scale'].default_value = 1.0 / 0.008; L(tc.outputs['Object'], dash.inputs['Vector'])
            g1 = N('ShaderNodeMath'); g1.operation = 'GREATER_THAN'; g1.inputs[1].default_value = 0.90; L(st.outputs['Fac'], g1.inputs[0])
            g2 = N('ShaderNodeMath'); g2.operation = 'GREATER_THAN'; g2.inputs[1].default_value = 0.45; L(dash.outputs['Fac'], g2.inputs[0])
            sm = N('ShaderNodeMath'); sm.operation = 'MULTIPLY'; L(g1.outputs[0], sm.inputs[0]); L(g2.outputs[0], sm.inputs[1])
            base = pr.inputs['Base Color'].links[0].from_socket
            sc_ = N('ShaderNodeMix'); sc_.data_type = 'RGBA'; L(sm.outputs[0], sc_.inputs[0]); L(base, sc_.inputs['A']); sc_.inputs['B'].default_value = (*_lin('#dc7ea4'), 1)
            L(sc_.outputs['Result'], pr.inputs['Base Color'])
            neg = N('ShaderNodeMath'); neg.operation = 'MULTIPLY'; neg.inputs[1].default_value = -1.6; L(sm.outputs[0], neg.inputs[0])
            _bump(km, pr, tc, 'weave', 420.0, 0.3, 0.0015, extra=neg.outputs[0])
        _slot_set(dv, km, 'review r4: rani khadi #b8306e (true albedo), weave, kantha stitch lines at 40 mm')
        if not dv.modifiers.get('v8 thickness'):
            md = dv.modifiers.new('v8 thickness', 'SOLIDIFY'); md.thickness = 0.009; md.offset = -1.0
    # 5. Bed 3 lamps: remove the r4 panel lights; 2700 K bulb inside each shade; shade translucency 0.3
    for n in ('Bedroom 3 – Nightstand #141 lamp', 'Bedroom 3 – Nightstand #142 lamp'):
        old = get(P + n + ' light')
        if old: delete(old, 'review r4: separate panel hotspot light removed')
        lp = get(n); sh = get(n + ' shade'); bl = get(n + ' bulb')
        if not lp or not sh: continue
        _translucent_shade(sh.active_material, 0.3)
        if not get(P + n + ' bulb light'):
            slo, shi = fb(sh); c = ((slo + shi) / 2) if not bl else sum(fb(bl), Vector()) / 2
            c.z = max(c.z, slo.z + 0.35 * (shi.z - slo.z))
            ld = bpy.data.lights.new(P + n + ' bulb light', 'POINT'); ld.energy = 14; ld.color = (1.0, 0.655, 0.34); ld.shadow_soft_size = 0.06
            lo_ = link(bpy.data.objects.new(P + n + ' bulb light', ld)); lo_.location = c; lo_.parent = lp; lo_.matrix_parent_inverse = lp.matrix_world.inverted()
            created(lo_, '2700 K bulb inside the shade (shade linen translucency 0.3)')
    # 6. Bed 2: the shared old teak (helper C's 'v8 old teak') on the bed, ledges and desk
    try:
        import importlib, v8_fullheight as fh
        tk = None
        for fn in ('teak', '_old_teak', 'old_teak'):
            if hasattr(fh, fn): tk = getattr(fh, fn)(); break
    except Exception as e:
        tk = None; R['skipped'].append(f'old teak import: {e!r}')
    if tk:
        for n in ('Bedroom 2 – Bed #95 wood X', 'Bedroom 2 – Bed #95 wood Y', 'Bedroom 2 – Bed #95 wood Z'):
            _slot_set(get(n), tk, 'review r4: shared old teak (v8 old teak) on the Bed 2 bed')
        for o in [q for q in bpy.data.objects if q.name.startswith(P + 'Bedroom 2') and ('drawer' in q.name or 'desk' in q.name) and q.type == 'MESH']:
            for i, s in enumerate(o.material_slots):
                if s.material and 'teak' in s.material.name: s.material = tk
            R['modified'].append({'name': o.name, 'change': 'teak slots -> v8 old teak', 'why': 'review r4: one shared old teak'})
    # 7. Bed 3 corner plant out of the hero headboard frame
    o = get('Bedroom 3 – Plant #147')
    if o: delete(o, 'review r4: plant cut by the headboard frame - dropped (the room keeps the botanical print for green)')
    # 8. Family curtain: 2x fullness - each stack widened to 0.65 m from its outer edge; rings re-spaced over the new stack
    for nm, outer_sign in (('Family Lounge – Curtains #138_cloth1', -1), ('Family Lounge – Curtains #138_cloth0', 1)):
        cl = get(nm)
        if not cl or cl.get('v8_full'): continue
        lo, hi = fb(cl); w0 = hi.y - lo.y; y0 = lo.y if outer_sign < 0 else hi.y; k = 0.65 / w0
        if cl.data.users > 1: cl.data = cl.data.copy()
        mw = cl.matrix_world; mi = mw.inverted()
        for v in cl.data.vertices:
            p = mw @ v.co; p.y = y0 + (p.y - y0) * k; v.co = mi @ p
        cl['v8_full'] = 1
        R['modified'].append({'name': nm, 'change': f'stack {w0:.2f} -> 0.65 m (about 2x fullness), outer edge fixed', 'why': 'review r4: skimpy panel'})
        rg = get('Family Lounge – Curtains #138_rings')
        if rg:
            if rg.data.users > 1: rg.data = rg.data.copy()
            bm = bmesh.new(); bm.from_mesh(rg.data); rmw = rg.matrix_world
            seen = set(); isl = []
            for v in bm.verts:
                if v in seen: continue
                st = [v]; comp = []
                while st:
                    q = st.pop()
                    if q in seen: continue
                    seen.add(q); comp.append(q); st.extend(e.other_vert(q) for e in q.link_edges)
                isl.append(comp)
            for comp in isl:
                cy = sum((rmw @ q.co).y for q in comp) / len(comp)
                if (outer_sign < 0 and cy < y0 + w0 + 0.03) or (outer_sign > 0 and cy > y0 - w0 - 0.03):
                    dy = (y0 + (cy - y0) * k) - cy
                    for q in comp:
                        p = rmw @ q.co; p.y += dy; q.co = rmw.inverted() @ p
            bm.to_mesh(rg.data); bm.free()
    # 9. frangipani: richer crown + aged unglazed pot (West Balcony); master balcony gets a different species (tulsi)
    wf = get(P + 'West Balcony frangipani')
    if wf and not wf.get('v8_r5'):
        for q in list(wf.children):
            if q.name.endswith(' pot'): _aged_pot(q)
        wf['v8_r5'] = 1
    mf = get(P + 'Master Balcony frangipani')
    if mf and not get(P + 'Master Balcony tulsi'):
        lo, hi = fb(mf); pot = next((q for q in mf.children if q.name.endswith(' pot')), None); plo, phi = fb(pot) if pot else (lo, hi)
        c = (plo + phi) / 2
        try:
            import decor
            tu = decor.make_tulsi(P + 'Master Balcony tulsi', 0.95); tl, th_ = fb(tu); tc_ = (tl + th_) / 2
            tu.matrix_world = Matrix.Translation((c.x - tc_.x, c.y - tc_.y, plo.z - tl.z)) @ tu.matrix_world; upd()
            delete(mf, 'review r4 (max 2 rule): master balcony gets a different species')
            created(tu, 'tulsi in a planter in place of the second frangipani')
            pt = next((q for q in [tu] + list(tu.children_recursive) if 'pot' in q.name.lower() or 'planter' in q.name.lower()), None)
            if pt: _aged_pot(pt)
        except Exception as e: R['skipped'].append(f'master tulsi: {e!r}')
    # 10. stray table-lamp lights: v5 'Lamp N' point lights stay where their lamp WAS (moved / removed lamps) -> hotspots on walls/panels.
    #     In Bed 2 / Bed 3 delete every v5 table-lamp light and give each remaining table lamp one 2700 K bulb inside its shade.
    ROOMS = {'Bedroom 2': ((-7.95, -5.45), (-3.55, -1.45)), 'Bedroom 3': ((6.15, -0.55), (9.65, 4.45))}
    def _in(p, r): (x0, y0), (x1, y1) = r; return x0 <= p.x <= x1 and y0 <= p.y <= y1
    for o in [q for q in bpy.data.objects if q.type == 'LIGHT' and q.data.type == 'POINT' and q.name.startswith('Lamp ')]:
        p = o.matrix_world.translation
        if p.z < 1.35 and any(_in(p, r) for r in ROOMS.values()):
            delete(o, f'review r4: stray v5 table-lamp light at ({p.x:.2f}, {p.y:.2f}, {p.z:.2f}) left behind by a moved/removed lamp (wall/panel hotspot)')
    for sh in [q for q in bpy.data.objects if q.type == 'MESH' and q.name.endswith('lamp shade') and any(_in(q.matrix_world.translation, r) for r in ROOMS.values())]:
        base = sh.name[:-len(' shade')]; lp = get(base) or sh.parent
        if get(P + base + ' bulb light'): continue
        slo, shi = fb(sh); bl = get(base + ' bulb'); c = (sum(fb(bl), Vector()) / 2) if bl else (slo + shi) / 2
        c.z = max(c.z, slo.z + 0.35 * (shi.z - slo.z))
        ld = bpy.data.lights.new(P + base + ' bulb light', 'POINT'); ld.energy = 14; ld.color = (1.0, 0.655, 0.34); ld.shadow_soft_size = 0.06
        lo_ = link(bpy.data.objects.new(P + base + ' bulb light', ld)); lo_.location = c
        if lp: lo_.parent = lp; lo_.matrix_parent_inverse = lp.matrix_world.inverted()
        _translucent_shade(sh.active_material, 0.3)
        created(lo_, '2700 K bulb inside the shade (replaces the stray v5 light)')
    R['notes'] = R.get('notes', []) + [
        'Living curtain-end "bar" behind the sheer = Deck & Terrace Garden - Jhoola swing #154 beam (Pergola teak) on the deck at y -1.5..-1.65, seen through the sheer: real geometry, not a stray head plank (not this package).',
        'Bed 2 ledge-drawers stay 0.24 m wide: the E one sits between the bed (x -5.113) and the hinged wardrobe leaf whose swing reaches x -4.87; 0.45 m would block the door. W matches E as a pair.',
        'Family rod runs the full 4.5 m window head because the window is dressed with two stacks (N and S ends) that draw across it; each stack is now 0.65 m.']


# ---------------------------------------------------------------- round 6 (review r5)
def _soft_pillow(name, W, H, T, fl=0.05, slump=0.02, mat=None, nu=30, nv=22):
    """closed soft pillow in local XY (face) x Z (thickness): crowned body, 50 mm stitched flange (4 mm thick) with corner ears,
    slight slump of the top edge; origin at the bottom-centre of the face (y = 0 is the lower edge)."""
    bm = bmesh.new(); X0, X1 = -W / 2 - fl, W / 2 + fl; Y0, Y1 = -fl, H + fl
    def crown(x, y):
        u = min(1.0, abs(x) / (W / 2)); v = min(1.0, abs(y - H / 2) / (H / 2))
        if abs(x) > W / 2 or y < 0 or y > H: return 0.002
        c = ((1 - u ** 2.6) * (1 - v ** 2.6)) ** 0.55
        return max(0.002, T / 2 * c)
    top, bot = [], []
    for j in range(nv + 1):
        rt, rb = [], []
        for i in range(nu + 1):
            x = X0 + (X1 - X0) * i / nu; y = Y0 + (Y1 - Y0) * j / nv; t = crown(x, y)
            ys = y - slump * max(0.0, 1 - (2 * x / (W + 2 * fl)) ** 2) * max(0.0, (y - H * 0.5) / (H * 0.5 + fl))
            rt.append(bm.verts.new((x, ys, t))); rb.append(bm.verts.new((x, ys, -t * 0.92)))
        top.append(rt); bot.append(rb)
    for j in range(nv):
        for i in range(nu):
            bm.faces.new((top[j][i], top[j][i + 1], top[j + 1][i + 1], top[j + 1][i]))
            bm.faces.new((bot[j][i], bot[j + 1][i], bot[j + 1][i + 1], bot[j][i + 1]))
    ring = [(0, i) for i in range(nu)] + [(j, nu) for j in range(nv)] + [(nv, i) for i in range(nu, 0, -1)] + [(j, 0) for j in range(nv, 0, -1)]
    for k in range(len(ring)):
        (a, b), (c, d) = ring[k], ring[(k + 1) % len(ring)]
        bm.faces.new((top[a][b], bot[a][b], bot[c][d], top[c][d]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    if mat: me.materials.append(mat)
    o = link(bpy.data.objects.new(name, me)); sd = o.modifiers.new('soft', 'SUBSURF'); sd.levels = 1; sd.render_levels = 2
    return o


def _block_print(name, ground, ink, scale=22.0):
    """hand block print: mustard ground, teal buta grid (ring + dot per half-drop cell), slight ink bleed; cotton weave bump"""
    m = bpy.data.materials.get(name)
    if m: return m
    m, tc = _fabric(name, ground, 0.82, 0.03)
    nt, N, L = _nt(m); pr = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); base = pr.inputs['Base Color'].links[0].from_socket
    vo = N('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = scale; vo.voronoi_dimensions = '3D'
    try: vo.inputs['Randomness'].default_value = 0.0
    except Exception: pass
    L(tc.outputs['Object'], vo.inputs['Vector'])
    nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 180.0; L(tc.outputs['Object'], nz.inputs['Vector'])
    jit = N('ShaderNodeMath'); jit.operation = 'MULTIPLY_ADD'; jit.inputs[1].default_value = 0.06; jit.inputs[2].default_value = -0.03; L(nz.outputs['Fac'], jit.inputs[0])
    d = N('ShaderNodeMath'); d.operation = 'ADD'; L(vo.outputs['Distance'], d.inputs[0]); L(jit.outputs[0], d.inputs[1])
    ring = N('ShaderNodeValToRGB'); ring.color_ramp.interpolation = 'CONSTANT'; el = ring.color_ramp.elements
    el[0].position = 0.0; el[0].color = (1, 1, 1, 1); el[1].position = 0.12; el[1].color = (0, 0, 0, 1)
    e3 = el.new(0.26); e3.color = (1, 1, 1, 1); e4 = el.new(0.34); e4.color = (0, 0, 0, 1)
    L(d.outputs[0], ring.inputs['Fac'])
    mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; L(ring.outputs['Color'], mx.inputs[0]); L(base, mx.inputs['A']); mx.inputs['B'].default_value = (*_lin(ink), 1)
    L(mx.outputs['Result'], pr.inputs['Base Color'])
    _bump(m, pr, tc, 'weave', 380.0, 0.3, 0.0015)
    return m


def r6_fixes():
    TEAL, SAFFRON, TERRA, IVORY, MUSTARD = '#1f6f6a', '#e39b26', '#b5532f', '#efe8da', '#d4a22a'
    # M1. Bed 2 hero: teal-ground double ikat bedspread (saffron + ivory diamonds, terracotta accent), weave, 9 mm at the drop
    dv = get('Bedroom 2 – Bed #95 duvet')
    if dv and not bpy.data.materials.get(P + 'ikat teal saffron'):
        im = bpy.data.materials.new(P + 'ikat teal saffron'); im.use_nodes = True
        nt, N, L = _nt(im); pr = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1.0; mx.inputs['A'].default_value = (1, 1, 1, 1)
        L(mx.outputs['Result'], pr.inputs['Base Color']); pr.inputs['Roughness'].default_value = 0.8; pr.inputs['Specular IOR Level'].default_value = 0.3
        _ikat(im.name, (TEAL, SAFFRON, TERRA, IVORY), gain=1.0, S=4.5)
        tc = N('ShaderNodeTexCoord'); _bump(im, pr, tc, 'weave', 400.0, 0.3, 0.0015)
        im.diffuse_color = (*_lin(TEAL), 1)
        _slot_set(dv, im, 'review r5 M1: Bed 2 hero textile = teal-ground double ikat (saffron/ivory diamonds, terracotta accent), cotton weave, roughness 0.8')
        if not dv.modifiers.get('v8 thickness'):
            md = dv.modifiers.new('v8 thickness', 'SOLIDIFY'); md.thickness = 0.009; md.offset = -1.0
    # M2. Bed 3: kantha reads (r5 material strengthened at creation) + 35 mm mustard hem border by object-space height; block-print cushion pair
    dv3 = get('Bedroom 3 – Bed #140 duvet'); km = bpy.data.materials.get(P + 'rani khadi kantha')
    if dv3 and km and not km.get('v8_border'):
        zmin = min(v.co.z for v in dv3.data.vertices)
        nt, N, L = _nt(km); pr = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); base = pr.inputs['Base Color'].links[0].from_socket
        tc = N('ShaderNodeTexCoord'); sp = N('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], sp.inputs[0])
        lt = N('ShaderNodeMath'); lt.operation = 'LESS_THAN'; lt.inputs[1].default_value = zmin + 0.035; L(sp.outputs['Z'], lt.inputs[0])
        bd = N('ShaderNodeMix'); bd.data_type = 'RGBA'; L(lt.outputs[0], bd.inputs[0]); L(base, bd.inputs['A']); bd.inputs['B'].default_value = (*_lin(MUSTARD), 1)
        L(bd.outputs['Result'], pr.inputs['Base Color']); km['v8_border'] = 1
        R['modified'].append({'name': km.name, 'change': f'35 mm mustard {MUSTARD} hem border (object z < {zmin + 0.035:.3f}) along the drop', 'why': 'review r5 M2'})
    bp = _block_print(P + 'block print mustard teal', MUSTARD, TEAL)
    for n in ('Bedroom 3 – Bed #140 cushion 1', 'Bedroom 3 – Bed #140 cushion 2'):
        c = get(n)
        if not c: continue
        _slot_set(c, bp, 'review r5 M2: the patterned piece = mustard/teal hand-block-print cushion pair (weave)')
    # M3. Bed 2 pillows: soft crowned volumes with 50 mm stitched flanges; two sleeping pillows flat, one upright pair leaning in front
    old = [get(f'Bedroom 2 – Bed #95 pillow {k}') for k in (1, 2)]
    if all(old) and not get(P + 'Bedroom 2 sleeping pillow L'):
        lo = Vector((min(fb(o)[0].x for o in old), min(fb(o)[0].y for o in old), min(fb(o)[0].z for o in old)))
        hi = Vector((max(fb(o)[1].x for o in old), max(fb(o)[1].y for o in old), max(fb(o)[1].z for o in old)))
        ivory = bpy.data.materials.get(P + 'ivory linen'); cx = (lo.x + hi.x) / 2; hy = lo.y; z0 = lo.z
        for o in old:
            for q in [q for q in bpy.data.objects if q.parent is o]: delete(q, 'review r5 M3: replaced with soft pillows')
            delete(o, 'review r5 M3: flat-board pillow replaced by soft crowned pillows')
        made = []
        for side, sx in (('L', -1), ('R', 1)):                    # sleeping pillows, flat on the sheet, 10 mm off the headboard
            p = _soft_pillow(P + f'Bedroom 2 sleeping pillow {side}', 0.70, 0.46, 0.14, 0.04, 0.0, ivory)
            p.matrix_world = Matrix.Translation((cx + sx * 0.395, hy + 0.05, z0 + 0.066)) @ Matrix.Rotation(sx * 0.03, 4, 'Z')
            made.append(p)
        for side, sx, tilt, lean in (('L', -1, 0.09, 17), ('R', 1, -0.07, 25)):   # upright pair, each leaning and twisted differently, 60 mm apart
            p = _soft_pillow(P + f'Bedroom 2 sham {side}', 0.56, 0.48, 0.24, 0.05, 0.035, ivory)
            p.matrix_world = (Matrix.Translation((cx + sx * 0.37, hy + 0.64, z0 + 0.092)) @ Matrix.Rotation(tilt, 4, 'Z')
                              @ Matrix.Rotation(math.radians(lean), 4, 'X') @ Matrix.Rotation(math.pi, 4, 'Z') @ Matrix.Rotation(math.pi / 2, 4, 'X'))
            made.append(p)
        upd()
        for p in made: created(p, 'review r5 M3: soft pillow (crowned, slumped top, corner ears, 50 mm stitched flange with thickness)')
        bo = get('Bedroom 2 – Bed #95 bolster')
        if bo:
            sl, sh = fb(get(P + 'Bedroom 2 sham L')); bl, bh = fb(bo)
            dy = max(0.0, sh.y + 0.01 - bl.y)
            move(bo, (0, dy, 0), 'review r5 M3: bolster forward, in front of the upright sham pair')
    # M4. frangipani: richer pot (mottle, salt bloom near the rim, damp band at the foot) - the crown is rebuilt in make_frangipani (r6 structure)
    m = bpy.data.materials.get(P + 'aged terracotta')
    if m and not m.get('v8_r6'):
        nt, N, L = _nt(m); pr = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        for n_ in nt.nodes:
            if n_.type == 'MAP_RANGE' and abs(n_.inputs['To Max'].default_value - 0.35) < 1e-6: n_.inputs['To Max'].default_value = 0.55; n_.inputs['From Min'].default_value = 0.86
            if n_.type == 'MAP_RANGE' and abs(n_.inputs['To Min'].default_value - 0.94) < 1e-6: n_.inputs['To Min'].default_value = 0.84; n_.inputs['To Max'].default_value = 1.12
        src = pr.inputs['Base Color'].links[0].from_socket
        tc = N('ShaderNodeTexCoord'); sp = N('ShaderNodeSeparateXYZ'); L(tc.outputs['Generated'], sp.inputs[0])
        dm = N('ShaderNodeMapRange'); dm.inputs['From Min'].default_value = 0.16; dm.inputs['From Max'].default_value = 0.02; L(sp.outputs['Z'], dm.inputs['Value'])
        dk = N('ShaderNodeMix'); dk.data_type = 'RGBA'; L(dm.outputs['Result'], dk.inputs[0]); L(src, dk.inputs['A']); dk.inputs['B'].default_value = (*_lin('#6e3a26'), 1)
        L(dk.outputs['Result'], pr.inputs['Base Color']); m['v8_r6'] = 1
        R['modified'].append({'name': m.name, 'change': 'stronger mottle (+-14 %), salt bloom up to 55 % near the rim, damp darker band over the bottom 16 %', 'why': 'review r5 M4'})
    #     West Balcony parapet + walls inside the balcony: warm exterior plaster (true #e9dfcf) on those faces only
    w = get('Walls'); fr = get(P + 'West Balcony frangipani')
    if w and fr and not bpy.data.materials.get(P + 'balcony plaster warm'):
        src = bpy.data.materials.get('Plaster ext')
        wm = src.copy() if src else bpy.data.materials.new(P + 'balcony plaster warm'); wm.name = P + 'balcony plaster warm'
        if not wm.use_nodes: wm.use_nodes = True
        _jitter(wm, '#e9dfcf', 0.03, 5.0); wm.diffuse_color = (*_lin('#e9dfcf'), 1)
        flo, fhi = fb(fr); x0, x1, y0, y1 = flo.x - 0.45, fhi.x + 0.35, flo.y - 0.45, fhi.y + 0.45
        if w.data.users > 1: w.data = w.data.copy()
        w.data.materials.append(wm); si = len(w.data.materials) - 1; ext = [i for i, s in enumerate(w.material_slots) if s.material and s.material.name == 'Plaster ext']
        mw = w.matrix_world; k = 0
        for p in w.data.polygons:
            if p.material_index in ext:
                c = mw @ p.center
                if x0 <= c.x <= x1 and y0 <= c.y <= y1 and -0.1 <= c.z <= 3.2: p.material_index = si; k += 1
        R['modified'].append({'name': 'Walls', 'change': f'{k} West Balcony parapet / balcony-wall faces: Plaster ext -> warm exterior plaster (true #e9dfcf)', 'why': 'review r5 M4: parapet read blue-grey'})
    # linen review: Bed 3 headboard infill read as cane webbing from the passage (velour grain inside the bentwood frame) ->
    #   plain upholstered mustard panel: flat true albedo #c9961c, velvet sheen, no image grain
    hb = get('Bedroom 3 – Bed #140 cane')
    if hb and not bpy.data.materials.get(P + 'headboard mustard upholstery'):
        um, tc = _fabric(P + 'headboard mustard upholstery', '#c9961c', 0.62, 0.02, sheen=0.6)
        pr = next(n for n in um.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); _bump(um, pr, tc, 'noise', 900.0, 0.08, 0.0008)
        _slot_set(hb, um, 'linen review: no cane anywhere in Bed 3 - headboard infill is a plain upholstered mustard panel (flat albedo, velvet sheen, no woven grain)')
    # LOW: throw weave bump x2; rani shades get an ivory liner (warm-white transmitted light) and matte linen
    tm = bpy.data.materials.get(P + 'terracotta handloom')
    if tm:
        for n_ in tm.node_tree.nodes:
            if n_.type == 'BUMP': n_.inputs['Strength'].default_value = 0.7
    sm = bpy.data.materials.get(P + 'shade rani linen')
    if sm:
        for n_ in sm.node_tree.nodes:
            if n_.type == 'BSDF_TRANSLUCENT':
                for l in list(n_.inputs['Color'].links): sm.node_tree.links.remove(l)
                n_.inputs['Color'].default_value = (*_lin('#f2e6cf'), 1)
            if n_.type == 'BSDF_PRINCIPLED': n_.inputs['Roughness'].default_value = 0.95; n_.inputs['Specular IOR Level'].default_value = 0.15
        R['modified'].append({'name': sm.name, 'change': 'ivory liner (transmitted colour #f2e6cf), matte linen 0.95', 'why': 'review r5 low: pink spill'})
    # walkway (review r5): the wall desk front is 0.900 m from the footboard, so the seat must tuck fully under the desk ->
    #   backless old-teak stool 0.40 x 0.28 x 0.44 m with a terracotta cushion replaces the writing chair
    dk = get(P + 'Bedroom 2 wall desk'); chr_ = get(P + 'Bedroom 2 writing chair')
    if dk and chr_ and not get(P + 'Bedroom 2 tuck stool'):
        dlo, dhi = fb(dk); delete(chr_, 'review r5 walkway: chair could not tuck under a 0.32 m wall desk (0.448 m left at the footboard)')
        tk = bpy.data.materials.get('v8 old teak') or _desk_teak(); cu = _fabric(P + 'stool cushion terracotta', '#b5562f', 0.85, 0.04)[0]
        cx_, y1 = (dlo.x + dhi.x) / 2, dhi.y - 0.03; y0 = y1 - 0.28; x0, x1 = cx_ - 0.20, cx_ + 0.20
        root = link(bpy.data.objects.new(P + 'Bedroom 2 tuck stool', None)); parts = []
        for (ax, ay) in ((x0, y0), (x1 - 0.032, y0), (x0, y1 - 0.032), (x1 - 0.032, y1 - 0.032)):
            parts.append(_teak_box(P + 'Bedroom 2 tuck stool leg', (0.032, 0.032, 0.375), (ax + 0.016, ay + 0.016, 0.1875), tk))
        for (lo_, hi_) in (((x0, y0, 0.325), (x1, y0 + 0.02, 0.375)), ((x0, y1 - 0.02, 0.325), (x1, y1, 0.375)), ((x0, y0, 0.325), (x0 + 0.02, y1, 0.375)), ((x1 - 0.02, y0, 0.325), (x1, y1, 0.375))):
            c = Vector(((lo_[0] + hi_[0]) / 2, (lo_[1] + hi_[1]) / 2, (lo_[2] + hi_[2]) / 2)); sz = Vector(hi_) - Vector(lo_)
            parts.append(_teak_box(P + 'Bedroom 2 tuck stool rail', tuple(sz), tuple(c), tk))
        parts.append(_teak_box(P + 'Bedroom 2 tuck stool top', (0.40, 0.28, 0.022), (cx_, (y0 + y1) / 2, 0.386), tk))
        cs = _soft_pillow(P + 'Bedroom 2 tuck stool cushion', 0.37, 0.25, 0.05, 0.004, 0.0, cu)
        cs.matrix_world = Matrix.Translation((cx_, y0 + 0.015 + 0.004, 0.397 + 0.024)); parts.append(cs)
        for q in parts: q.parent = root; q.matrix_parent_inverse = root.matrix_world.inverted()
        upd(); created(root, 'review r5 walkway: backless old-teak stool with terracotta cushion, fully tucked under the wall desk')
    # LOW: walkway numbers on this build
    bed = get('Bedroom 2 – Bed #95'); st = get(P + 'Bedroom 2 tuck stool')
    if bed and st and dk:
        blo, bhi = fb(bed); slo, shi = fb(st); dlo, dhi = fb(dk)
        R['notes'].append(f'Bedroom 2 walkway (plan check): footboard y {bhi.y:.3f}; desk front y {dlo.y:.3f}; stool y {slo.y:.3f}..{shi.y:.3f} (inside the desk footprint); '
                          f'clear foot -> desk/stool {min(dlo.y, slo.y) - bhi.y:.3f} m with the stool at rest; a stool drawn out to sit on occupies that zone only while in use')


# ---------------------------------------------------------------- round 7 (review r6: changes too subtle / parapet faces missed)
def _edge_dist_attr(o, name='hem_d'):
    """per-vertex geodesic distance (m) to the open boundary, as a POINT float attribute (Dijkstra over edges)"""
    import heapq
    me = o.data; bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    D = [1e9] * len(bm.verts); h = []
    for e in bm.edges:
        if e.is_boundary:
            for v in e.verts:
                if D[v.index] > 0: D[v.index] = 0.0; heapq.heappush(h, (0.0, v.index))
    while h:
        d, i = heapq.heappop(h)
        if d > D[i] or d > 0.2: continue
        v = bm.verts[i]
        for e in v.link_edges:
            j = e.other_vert(v).index; nd = d + e.calc_length()
            if nd < D[j]: D[j] = nd; heapq.heappush(h, (nd, j))
    bm.free()
    a = me.attributes.get(name) or me.attributes.new(name, 'FLOAT', 'POINT')
    a.data.foreach_set('value', [min(x, 1.0) for x in D]); return a


def r7_fixes():
    # 1. Bed 2 shams: 27 % crown, 12-15 deg lean, crease displacement; sleeping pillows keep 134 mm loft
    for side, lean in (('L', 12), ('R', 15)):
        o = get(P + f'Bedroom 2 sham {side}')
        if not o or o.get('v8_r7'): continue
        for v in o.data.vertices: v.co.z *= 0.13 / 0.24                        # crown 0.24 -> 0.13 m on a 0.48 m face (27 %)
        e = o.matrix_world.to_euler(); loc = o.matrix_world.translation.copy()
        o.matrix_world = Matrix.Translation(loc) @ Matrix.Rotation(e.z, 4, 'Z') @ Matrix.Rotation(math.radians(lean), 4, 'X') @ Matrix.Rotation(math.pi, 4, 'Z') @ Matrix.Rotation(math.pi / 2, 4, 'X')
        tx = bpy.data.textures.get(P + 'linen crease') or bpy.data.textures.new(P + 'linen crease', 'CLOUDS'); tx.noise_scale = 0.06
        dm = o.modifiers.new('crease', 'DISPLACE'); dm.texture = tx; dm.strength = 0.012; dm.mid_level = 0.5; dm.texture_coords = 'LOCAL'
        o['v8_r7'] = 1; upd()
        R['modified'].append({'name': o.name, 'change': f'crown 27 %, lean {lean} deg, crease displacement 12 mm', 'why': 'review r6 M1'})
    for side in ('L', 'R'):                                                    # stitched groove: flange line reads as a seam
        o = get(P + f'Bedroom 2 sham {side}')
        if o and not o.get('v8_groove'):
            for v in o.data.vertices:
                x, y = v.co.x, v.co.y
                if abs(abs(x) - 0.28) < 0.012 and -0.01 < y < 0.49 or abs(y - 0.0) < 0.012 or abs(y - 0.48) < 0.012: v.co.z *= 0.55
            o['v8_groove'] = 1
    # 2. Bed 3 spread: hem on EVERY drop/fold edge (geodesic distance to the cloth boundary), visible kantha, deeper rani, softer rib
    dv3 = get('Bedroom 3 – Bed #140 duvet'); km = bpy.data.materials.get(P + 'rani khadi kantha')
    if dv3 and km and not km.get('v8_r7'):
        _edge_dist_attr(dv3)
        nt, N, L = _nt(km); pr = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        for n_ in nt.nodes:
            if n_.type == 'MIX' and n_.blend_type == 'MULTIPLY' and not n_.inputs['A'].links: n_.inputs['A'].default_value = (*_lin('#9d2a5c'), 1)
            if n_.type == 'BUMP' and abs(n_.inputs['Distance'].default_value - 0.0015) < 1e-6: n_.inputs['Strength'].default_value = 0.12
            if n_.type == 'TEX_WAVE' and n_.bands_direction == 'Y': n_.inputs['Scale'].default_value = 1.0 / 0.030
            if n_.type == 'TEX_WAVE' and n_.bands_direction == 'X': n_.inputs['Scale'].default_value = 1.0 / 0.008
            if n_.type == 'MATH' and n_.operation == 'GREATER_THAN' and abs(n_.inputs[1].default_value - 0.90) < 1e-6: n_.inputs[1].default_value = 0.92
            if n_.type == 'MIX' and n_.data_type == 'RGBA' and not n_.inputs['B'].links and abs(n_.inputs['B'].default_value[0] - _lin('#dc7ea4')[0]) < 1e-4:
                n_.inputs['B'].default_value = (*_lin('#e8b4c8'), 1)
        rr = next((n_ for n_ in nt.nodes if n_.type == 'MAP_RANGE' and abs(n_.inputs['To Min'].default_value - 0.74) < 1e-6), None)
        if rr: rr.inputs['To Min'].default_value = 0.82; rr.inputs['To Max'].default_value = 0.88
        # hem: replace the z-threshold with the geodesic attribute (0..35 mm from any edge -> mustard #c9961c)
        at = N('ShaderNodeAttribute'); at.attribute_name = 'hem_d'; at.attribute_type = 'GEOMETRY'
        lt = N('ShaderNodeMath'); lt.operation = 'LESS_THAN'; lt.inputs[1].default_value = 0.035; L(at.outputs['Fac'], lt.inputs[0])
        old = next((n_ for n_ in nt.nodes if n_.type == 'MATH' and n_.operation == 'LESS_THAN' and n_ is not lt and n_.inputs[0].links and n_.inputs[0].links[0].from_node.type == 'SEPXYZ'), None)
        if old:
            mx = old.outputs[0].links[0].to_node; L(lt.outputs[0], mx.inputs[0]); mx.inputs['B'].default_value = (*_lin('#c9961c'), 1)
        km['v8_r7'] = 1
        R['modified'].append({'name': km.name, 'change': 'hem = geodesic 35 mm band on every cloth edge (drop + fold), #c9961c; kantha 4 mm dashes / 30 mm rows, thread #e8b4c8; ground #9d2a5c; weave bump 0.12; roughness 0.82-0.88', 'why': 'review r6 M2'})
    # 3. West Balcony parapet + returns: ANY Plaster ext face touching the balcony volume (r6 tested face centres -> 14 faces only)
    w = get('Walls'); wm = bpy.data.materials.get(P + 'balcony plaster warm')
    sh = [o for o in bpy.data.objects if o.name.startswith('West Balcony – Shrub') or o.name.startswith('West Balcony – Plant') or o.name == P + 'West Balcony frangipani']
    if w and wm and sh and not w.get('v8_r7_parapet'):
        bb_ = [fb(o) for o in sh]; lo = Vector((min(b[0].x for b in bb_), min(b[0].y for b in bb_), 0)); hi = Vector((max(b[1].x for b in bb_), max(b[1].y for b in bb_), 0))   # roots are EMPTYs: hierarchy mesh bounds
        x0, x1, y0, y1 = lo.x - 0.6, hi.x + 0.6, lo.y - 0.6, hi.y + 0.6
        si = next(i for i, s in enumerate(w.material_slots) if s.material is wm)
        ext = {i for i, s in enumerate(w.material_slots) if s.material and s.material.name == 'Plaster ext'}
        mw = w.matrix_world; vs = w.data.vertices; k = 0
        for p in w.data.polygons:
            if p.material_index in ext:
                pts = [mw @ vs[i].co for i in p.vertices]
                fx0, fx1 = min(q.x for q in pts), max(q.x for q in pts); fy0, fy1 = min(q.y for q in pts), max(q.y for q in pts)
                if min(q.z for q in pts) < 1.4 and fx1 >= x0 and fx0 <= x1 and fy1 >= y0 and fy0 <= y1: p.material_index = si; k += 1   # face bounds overlap (long parapet tris)
        w['v8_r7_parapet'] = 1
        R['modified'].append({'name': 'Walls', 'change': f'+{k} more West Balcony parapet / return faces -> warm plaster (any vertex inside the balcony volume, below 1.4 m)', 'why': 'review r6 M4'})
    # 4. pot: clearer ageing (salt bloom up to 70 % on the upper third, damp band darker); floor clumps near the tree potted out
    m = bpy.data.materials.get(P + 'aged terracotta')
    if m and not m.get('v8_r7'):
        for n_ in m.node_tree.nodes:
            if n_.type == 'MAP_RANGE' and abs(n_.inputs['To Max'].default_value - 0.55) < 1e-6: n_.inputs['To Max'].default_value = 0.7; n_.inputs['From Min'].default_value = 0.72; n_.inputs['From Max'].default_value = 0.95
            if n_.type == 'MAP_RANGE' and abs(n_.inputs['From Min'].default_value - 0.16) < 1e-6: n_.inputs['From Min'].default_value = 0.22
        m['v8_r7'] = 1
    fr = get(P + 'West Balcony frangipani')
    if fr:
        flo, fhi = fb(fr)
        for o in [q for q in bpy.data.objects if q.parent is None and q.name.startswith('West Balcony – Shrub')]:
            lo, hi = fb(o)
            if hi.y > flo.y - 1.6 and lo.y < fhi.y + 0.5: delete(o, 'review r6 M3: loose floor clump beside the frangipani removed (pot it or remove it)')


# ---------------------------------------------------------------- round 8 (review r7, freeze)
def r8_fixes():
    # 1. parapet: coping tops, return walls and faces above 1.4 m too (no z filter) + a low 2700 K warm fill over the balcony
    w = get('Walls'); wm = bpy.data.materials.get(P + 'balcony plaster warm')
    sh = [o for o in bpy.data.objects if o.name.startswith('West Balcony – Shrub') or o.name.startswith('West Balcony – Plant') or o.name == P + 'West Balcony frangipani']
    if w and wm and not w.get('v8_r8_parapet'):
        bb_ = [fb(o) for o in sh] or [(Vector((-9.6, -4.6, 0)), Vector((-8.0, 7.5, 1)))]
        x0, x1 = min(b[0].x for b in bb_) - 0.6, max(b[1].x for b in bb_) + 0.6; y0, y1 = min(b[0].y for b in bb_) - 0.6, max(b[1].y for b in bb_) + 0.6
        si = next(i for i, s in enumerate(w.material_slots) if s.material is wm)
        ext = {i for i, s in enumerate(w.material_slots) if s.material and s.material.name in ('Plaster ext', 'Plaster neutral')}
        mw = w.matrix_world; vs = w.data.vertices; k = 0
        for p in w.data.polygons:
            if p.material_index in ext:
                pts = [mw @ vs[i].co for i in p.vertices]
                if max(q.x for q in pts) >= x0 and min(q.x for q in pts) <= x1 and max(q.y for q in pts) >= y0 and min(q.y for q in pts) <= y1 and min(q.z for q in pts) < 3.2:
                    p.material_index = si; k += 1
        w['v8_r8_parapet'] = 1
        R['modified'].append({'name': 'Walls', 'change': f'+{k} West Balcony coping / return / upper faces -> warm plaster (no z filter)', 'why': 'review r7 #1'})
        fr = get(P + 'West Balcony frangipani')
        if fr and not get(P + 'West Balcony warm fill'):
            flo, fhi = fb(fr); c = (flo + fhi) / 2
            ld = bpy.data.lights.new(P + 'West Balcony warm fill', 'AREA'); ld.shape = 'RECTANGLE'; ld.size = 1.0; ld.size_y = 3.0; ld.energy = 45
            if hasattr(ld, 'use_temperature'): ld.color = (1, 1, 1); ld.use_temperature = True; ld.temperature = 2700
            else: ld.color = (1.0, 0.655, 0.34)
            try: ld.cycles.is_caustics_light = False
            except Exception: pass
            lo_ = link(bpy.data.objects.new(P + 'West Balcony warm fill', ld)); lo_.location = (c.x, c.y - 1.0, 2.55)
            lo_.visible_camera = False; lo_.visible_glossy = False
            created(lo_, 'review r7 #1: low 2700 K bounce fill over the balcony (invisible to camera) so the shaded parapet face is not sky-blue')
    # 2. frangipani: delete every unpotted foliage clump on the balcony floor near it
    fr = get(P + 'West Balcony frangipani')
    if fr:
        flo, fhi = fb(fr)
        for o in [q for q in bpy.data.objects if q.parent is None and (q.name.startswith('West Balcony – Shrub') or q.name.startswith('West Balcony – Plant'))]:
            lo, hi = fb(o)
            if hi.y > flo.y - 3.2: delete(o, 'review r7 #2: unpotted foliage clump near the frangipani removed')
    # 3. Bed 3 kantha: dashes that resolve at 1280 px (8 mm on / 6 mm off, 30 mm rows, +-1 mm wobble), softer thread lift; hem also on seam to the reverse
    km = bpy.data.materials.get(P + 'rani khadi kantha')
    if km and not km.get('v8_r8'):
        nt, N, L = _nt(km)
        for n_ in nt.nodes:
            if n_.type == 'TEX_WAVE' and n_.bands_direction == 'X': n_.inputs['Scale'].default_value = 1.0 / 0.014; n_.inputs['Distortion'].default_value = 0.6
            if n_.type == 'MATH' and n_.operation == 'GREATER_THAN' and abs(n_.inputs[1].default_value - 0.45) < 1e-6: n_.inputs[1].default_value = 0.43
            if n_.type == 'MIX' and n_.data_type == 'RGBA' and not n_.inputs['B'].links and abs(n_.inputs['B'].default_value[0] - _lin('#e8b4c8')[0]) < 1e-4:
                n_.inputs['B'].default_value = (*_lin('#c9759a'), 1)
        km['v8_r8'] = 1
    dv3 = get('Bedroom 3 – Bed #140 duvet')
    if dv3 and not dv3.get('v8_r8'):
        import heapq
        me = dv3.data; bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); D = [1e9] * len(bm.verts); h = []
        for v in bm.verts:
            if any(e.is_boundary for e in v.link_edges) or len({f.material_index for f in v.link_faces}) > 1:
                D[v.index] = 0.0; heapq.heappush(h, (0.0, v.index))
        while h:
            d, i = heapq.heappop(h)
            if d > D[i] or d > 0.2: continue
            v = bm.verts[i]
            for e in v.link_edges:
                j = e.other_vert(v).index; nd = d + e.calc_length()
                if nd < D[j]: D[j] = nd; heapq.heappush(h, (nd, j))
        bm.free(); a = me.attributes.get('hem_d') or me.attributes.new('hem_d', 'FLOAT', 'POINT'); a.data.foreach_set('value', [min(x, 1.0) for x in D])
        dv3['v8_r8'] = 1
        R['modified'].append({'name': dv3.name, 'change': f'hem distance re-seeded from open edges AND the cover/reverse seam ({sum(1 for x in D if x == 0)} seed verts): band on foot + side drops', 'why': 'review r7 #3'})
    # 4. shams: 7 mm flange, 2 mm stitch groove
    for side in ('L', 'R'):
        o = get(P + f'Bedroom 2 sham {side}')
        if o and not o.get('v8_r8'):
            for v in o.data.vertices:
                if abs(v.co.z) < 0.0035: v.co.z = 0.0035 if v.co.z >= 0 else -0.0035
            o['v8_r8'] = 1
    # 5. Bed 3 shades: opaque ivory liner on the inside (backfacing) -> no magenta glow
    sm = bpy.data.materials.get(P + 'shade rani linen')
    if sm and not sm.get('v8_liner'):
        nt, N, L = _nt(sm); out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); src = out.inputs['Surface'].links[0].from_socket
        geo = N('ShaderNodeNewGeometry'); lin = N('ShaderNodeBsdfDiffuse'); lin.inputs['Color'].default_value = (*_lin('#f2e9d8'), 1)
        mx = N('ShaderNodeMixShader'); L(geo.outputs['Backfacing'], mx.inputs[0]); L(src, mx.inputs[1]); L(lin.outputs[0], mx.inputs[2]); L(mx.outputs[0], out.inputs['Surface'])
        for n_ in nt.nodes:
            if n_.type == 'MIX_SHADER' and n_ is not mx and abs(n_.inputs[0].default_value - 0.3) < 1e-6: n_.inputs[0].default_value = 0.12
        sm['v8_liner'] = 1
        R['modified'].append({'name': sm.name, 'change': 'opaque ivory #f2e9d8 liner on the inside (backfacing), outer rani translucency 0.12', 'why': 'review r7 #5'})


def r9_fixes():
    # review r8 #1: no pink through the shade - outer rani translucency 0, the ivory liner alone lights the opening
    sm = bpy.data.materials.get(P + 'shade rani linen')
    if sm:
        for n_ in sm.node_tree.nodes:
            if n_.type == 'MIX_SHADER' and abs(n_.inputs[0].default_value - 0.12) < 1e-6: n_.inputs[0].default_value = 0.0
    # review r8 #2: every low exterior parapet / coping face (all vertices below 1.3 m) -> warm plaster (Bed 3 + all balconies)
    w = get('Walls'); wm = bpy.data.materials.get(P + 'balcony plaster warm')
    if w and wm and not w.get('v8_r9'):
        si = next(i for i, s in enumerate(w.material_slots) if s.material is wm)
        ext = {i for i, s in enumerate(w.material_slots) if s.material and s.material.name in ('Plaster ext', 'Plaster neutral')}
        mw = w.matrix_world; vs = w.data.vertices; k = 0
        for p in w.data.polygons:
            if p.material_index in ext and max((mw @ vs[i].co).z for i in p.vertices) <= 1.3: p.material_index = si; k += 1
        w['v8_r9'] = 1
        R['modified'].append({'name': 'Walls', 'change': f'{k} low exterior parapet / coping faces (z <= 1.3 m) -> warm plaster', 'why': 'review r8 #2'})


# ---------------------------------------------------------------- West Balcony tree  (#13)
def _bark_mat():
    m = bpy.data.materials.get(P + 'frangipani bark')
    if m: return m
    m = bpy.data.materials.new(P + 'frangipani bark'); m.use_nodes = True; nt = m.node_tree; p = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 60; n.inputs['Detail'].default_value = 6
    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = (0.055, 0.047, 0.038, 1); ramp.color_ramp.elements[1].color = (0.16, 0.145, 0.12, 1)
    bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.35; bump.inputs['Distance'].default_value = 0.002
    nt.links.new(tc.outputs['Object'], n.inputs['Vector']); nt.links.new(n.outputs['Fac'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], p.inputs['Base Color'])
    nt.links.new(n.outputs['Fac'], bump.inputs['Height']); nt.links.new(bump.outputs['Normal'], p.inputs['Normal']); p.inputs['Roughness'].default_value = 0.85
    return m

def _vc_mat(name, rough, sss=0.0, transl=0.0):
    """Principled driven by the 'tint' colour attribute, optionally mixed with a little translucency (leaves)"""
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; p = nt.nodes['Principled BSDF']; out = nt.nodes['Material Output']
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'tint'; at.attribute_type = 'GEOMETRY'
    nt.links.new(at.outputs['Color'], p.inputs['Base Color']); p.inputs['Roughness'].default_value = rough
    if sss: p.inputs['Subsurface Weight'].default_value = sss
    if transl:
        tr = nt.nodes.new('ShaderNodeBsdfTranslucent'); mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs['Fac'].default_value = transl
        nt.links.new(at.outputs['Color'], tr.inputs['Color']); nt.links.new(p.outputs['BSDF'], mx.inputs[1]); nt.links.new(tr.outputs['BSDF'], mx.inputs[2])
        nt.links.new(mx.outputs['Shader'], out.inputs['Surface'])
    return m

def make_frangipani(name, seed=7, height=1.55, pot_r=0.25, pot_h=0.40):
    """Potted frangipani (Plumeria) on z=0: aged terracotta pot (decor.make_planter), a short grey bark trunk forking into candelabra
    branches, rosettes of long drooping leaves at the branch tips and a few cream-yellow flower clusters. ~25k triangles."""
    import random
    rng = random.Random(seed)
    root = link(bpy.data.objects.new(name, None)); root.empty_display_size = 0.2
    try:
        import decor
        pot = decor.make_planter(name + ' pot', pot_r, pot_h, 'terracotta'); soil = pot.get('soil_z', pot_h - 0.03)
        pot.parent = root
    except Exception as e:
        R['skipped'].append(f'frangipani pot: {e!r}'); soil = 0.0
    bark = bmesh.new(); leaves = bmesh.new(); flowers = bmesh.new()
    lt = leaves.loops.layers.color.new('tint'); ft = flowers.loops.layers.color.new('tint')
    def tube(pts, r0, r1, seg=9):
        rings = []
        for i, p in enumerate(pts):
            t = i / (len(pts) - 1); r = r0 + (r1 - r0) * t
            d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            a = d.orthogonal().normalized(); b = d.cross(a)
            rings.append([bark.verts.new(p + (a * math.cos(2 * math.pi * k / seg) + b * math.sin(2 * math.pi * k / seg)) * r * (1 + 0.08 * rng.random())) for k in range(seg)])
        for r0_, r1_ in zip(rings, rings[1:]):
            for k in range(seg): bark.faces.new((r0_[k], r0_[(k + 1) % seg], r1_[(k + 1) % seg], r1_[k]))
        bark.faces.new(rings[-1][::-1])
    def branch(p0, d, L, r0, r1, n=6, bend=0.25):
        pts = [p0]; dd = d.copy()
        for i in range(1, n + 1):
            dd = (dd + Vector((rng.uniform(-1, 1) * 0.12, rng.uniform(-1, 1) * 0.12, bend / n))).normalized()
            pts.append(pts[-1] + dd * (L / n))
        tube(pts, r0, r1); return pts[-1], dd
    def leaf(base, az, el, L, W):
        d = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el))); side = Vector((-math.sin(az), math.cos(az), 0))
        up = side.cross(d).normalized(); n = 7; g = Vector((rng.uniform(0.20, 0.30), rng.uniform(0.36, 0.46), rng.uniform(0.08, 0.13)))
        prev = None                                        # byte colour layer: sRGB values
        for i in range(n + 1):
            t = i / n; w = W * (math.sin(math.pi * min(1, t * 1.08)) ** 0.7) * (1 - 0.25 * t) + 0.002
            c = base + d * (L * t) + Vector((0, 0, -0.8 * L * t * t)); fold = up * (0.18 * w)
            row = [leaves.verts.new(c - side * w + fold), leaves.verts.new(c), leaves.verts.new(c + side * w + fold)]
            if prev:
                for a_, b_ in ((0, 1), (1, 2)):
                    f = leaves.faces.new((prev[a_], prev[b_], row[b_], row[a_]))
                    for l in f.loops: l[lt] = (*(g * (0.85 + 0.3 * rng.random() if l.vert in row else 1.0)), 1)
            prev = row
    def flower(c, d):
        side = d.orthogonal().normalized(); up = d.cross(side)
        for k in range(5):
            a = 2 * math.pi * k / 5 + rng.uniform(-0.1, 0.1); r = Vector(side * math.cos(a) + up * math.sin(a))
            tip = c + r * 0.05 + d * 0.016; mid = c + r * 0.027 + d * 0.016 + r.cross(d) * 0.018
            vs = [flowers.verts.new(c), flowers.verts.new(mid), flowers.verts.new(tip), flowers.verts.new(c + r * 0.02 - r.cross(d) * 0.006 + d * 0.008)]
            f = flowers.faces.new(vs)
            for l in f.loops: l[ft] = (0.85, 0.55, 0.08, 1) if l.vert is vs[0] else (0.92, 0.88, 0.74, 1)
    # short trunk, then 3 levels of candelabra forks -> 10-14 leafy tips forming a rounded crown
    z0 = soil; trunk_h = height * 0.32
    top, d = branch(Vector((0, 0, z0 - 0.02)), Vector((0.04, 0.02, 1)).normalized(), trunk_h, 0.042, 0.036, n=5, bend=0.0)
    tips = []; nodes = []
    def fork(p, az, level, r):
        n = rng.choice((3, 4)) if level == 0 else 2
        for i in range(n):
            a = az + (2 * math.pi * i / n if level == 0 else (i - 0.5) * rng.uniform(0.9, 1.4)) + rng.uniform(-0.35, 0.35)
            spread = (1.7, 0.9)[level] * rng.uniform(0.8, 1.25)
            dd = Vector((math.cos(a) * spread, math.sin(a) * spread, 1)).normalized()
            L = height * (0.17, 0.12)[level] * rng.uniform(0.6, 1.45)
            q, dq = branch(p, dd, L, r, r * 0.82, n=4, bend=0.22)
            if level == 0 and rng.random() < 0.6 and len(tips) + (n - i) < 7:
                nodes.append((q, dq, r * 0.82)); fork(q, a, 1, r * 0.75)
            else: tips.append((q, dq))
    fork(top, rng.uniform(0, 6.28), 0, 0.034); nodes.append((top, d, 0.036))
    while len(tips) < 6:                                                       # always 6-8 rosettes
        q, dq = tips.pop(0); a = math.atan2(dq.y, dq.x)
        for s_ in (-1, 1):
            dd = Vector((math.cos(a + s_ * 0.6) * 0.6, math.sin(a + s_ * 0.6) * 0.6, 1)).normalized(); tips.append(branch(q, dd, height * 0.09, 0.02, 0.016, n=3, bend=0.2))
        nodes.append((q, dq, 0.024))
    for q, dq, r in nodes:                                                     # thickened fork nodes
        tube([q - dq * 0.05, q, q + dq * 0.05], r * 1.12, r * 1.02)
    fl_tips = set(rng.sample(range(len(tips)), min(len(tips), rng.choice((3, 4)))))
    for k, (p, dd) in enumerate(tips):
        nl = rng.randint(12, 17); sc_ = rng.uniform(0.85, 1.15)                # rosettes of long 25-35 cm leaves
        for m in range(nl):
            az = 2 * math.pi * m / nl + rng.uniform(-0.2, 0.2)
            leaf(p + dd * 0.01, az, math.radians(rng.uniform(15, 65)), sc_ * rng.uniform(0.28, 0.35), sc_ * rng.uniform(0.032, 0.042))
        if k in fl_tips:
            for f in range(rng.randint(4, 6)):
                a = rng.uniform(0, 2 * math.pi); off = Vector((math.cos(a), math.sin(a), 0)) * rng.uniform(0.02, 0.05)
                flower(p + dd * rng.uniform(0.08, 0.14) + off, (dd + off * 4).normalized())
    objs = []
    for bm, nm, mt in ((bark, 'trunk', _bark_mat()), (leaves, 'leaves', _vc_mat(P + 'frangipani leaf', 0.42, transl=0.4)), (flowers, 'flowers', _vc_mat(P + 'frangipani flower', 0.5, sss=0.15))):
        me = bpy.data.meshes.new(f'{name} {nm}'); bm.to_mesh(me); bm.free(); me.materials.append(mt)
        for p in me.polygons: p.use_smooth = True
        o = link(bpy.data.objects.new(f'{name} {nm}', me)); o.parent = root; objs.append(o)
    upd(); return root


def _fit_xy(t, x0, x1, y0, y1):
    """shrink a plant's crown in plan (about its pot centre) to fit the box, then slide it inside"""
    lo, hi = fb(t); pot = next((q for q in t.children if q.name.endswith(' pot')), None)
    plo, phi = fb(pot) if pot else (lo, hi); c = (plo + phi) / 2
    k = min(1.0, (x1 - x0) / (hi.x - lo.x), (y1 - y0) / (hi.y - lo.y))
    if k < 1.0:
        t.matrix_world = Matrix.Translation((c.x, c.y, 0)) @ Matrix.Diagonal((k, k, 1, 1)) @ Matrix.Translation((-c.x, -c.y, 0)) @ t.matrix_world; upd()
        lo, hi = fb(t)
    d = Vector((max(0, x0 - lo.x) + min(0, x1 - hi.x), max(0, y0 - lo.y) + min(0, y1 - hi.y), 0))
    if d.length: t.matrix_world = Matrix.Translation(d) @ t.matrix_world; upd()


def balcony_tree():
    dec = get('West Balcony – Decor')
    if dec and dec.type == 'MESH':
        me = dec.data
        idx = {i for i, s in enumerate(dec.material_slots) if s.material and s.material.name in ('leaf', 'leaf2', 'Wood trunk')}
        if idx:
            if me.users > 1: me = dec.data = me.copy()
            bm = bmesh.new(); bm.from_mesh(me)
            dead = [f for f in bm.faces if f.material_index in idx]
            n = len(dead); bmesh.ops.delete(bm, geom=dead, context='FACES'); bm.to_mesh(me); bm.free(); me.update()
            R['modified'].append({'name': dec.name, 'change': f'removed the cartoon blob tree ({n} faces: trunk, leaf, leaf2); brass lanterns kept', 'why': '#13'})
    else: R['skipped'].append('#13: West Balcony – Decor missing')
    if get(P + 'West Balcony frangipani'): return
    x, y = -8.62, 6.75
    z = ground_z(x, y); z = 0.0 if z is None else z
    t = make_frangipani(P + 'West Balcony frangipani')
    t.matrix_world = Matrix.Translation((x, y, z)) @ Matrix.Rotation(0.6, 4, 'Z'); upd()
    lo, hi = fb(t)
    wd = wall_dist((x, y, 0.5), (1, 0, 0))                                     # keep the canopy 12 cm off the utility wall / window
    if wd is not None and hi.x > x + wd - 0.12: t.matrix_world = Matrix.Translation((x + wd - 0.12 - hi.x, 0, 0)) @ t.matrix_world; upd()
    fl = get('Floor West Balcony'); flo = bounds([fl])[0] if fl else Vector((-9.52, 0, 0))
    _fit_xy(t, flo.x + 0.07, x + (wd if wd else 0.6) - 0.12, 5.75, 7.40)        # crown inside the parapet and off the utility wall
    lo, hi = fb(t)
    pot = next((q for q in t.children if q.name.endswith(' pot')), None)       # ground-cover ferns step aside for the pot
    if pot:
        plo, phi = fb(pot)
        for o in [q for q in bpy.data.objects if q.parent is None and q.name.startswith('West Balcony – Shrub')]:
            slo, shi = fb(o)
            if slo.x < phi.x and shi.x > plo.x and slo.y < phi.y and shi.y > plo.y:
                c = ((slo.y + shi.y) / 2) < ((plo.y + phi.y) / 2)
                move(o, (0.04, (plo.y - 0.04 - shi.y) if c else (phi.y + 0.04 - slo.y), 0), '#13 fern clump clear of the new frangipani pot (and 4 cm off the parapet it clipped)')
    created(t, f'#13 believable potted frangipani (procedural, terracotta pot, {hi.z - lo.z:.2f} m) instead of the cartoon blob tree; not another copy of potted_plant_01')


# ---------------------------------------------------------------- curtains  (#43)
def _remap_end(objs_v, objs_t, axis, sign, p, E, L):
    """compress coordinates beyond p (towards the end E, along axis*sign) so that E lands on L. objs_v: vertices remapped, objs_t: translated."""
    a = Vector(axis) * sign
    def f(s): return s if s <= p else p + (s - p) * (L - p) / (E - p)
    for o in objs_v:
        me = o.data; mw = o.matrix_world; inv = mw.inverted()
        for v in me.vertices:
            w = mw @ v.co; s = w.dot(a)
            if s > p: v.co = inv @ (w + a * (f(s) - s))
        me.update()
    for o in objs_t:
        lo, hi = bounds([o]); c = (lo + hi) / 2; s = c.dot(a)
        if s > p: o.matrix_world = Matrix.Translation(a * (f(s) - s)) @ o.matrix_world
    upd()

def curtains():
    for name in ('Living – Curtains #26', 'Family Lounge – Curtains #138', 'Bedroom 3 – Curtains #148') + (() if wallfix() else ('Master Bedroom – Curtains #123',)):
        root = need(name, '#43')
        if not root: continue
        parts = meshes(root); rod = next((q for q in parts if q.name.endswith('_rod')), None)
        if not rod: R['skipped'].append(f'{name}: no rod'); continue
        rlo, rhi = bounds([rod]); ax = Vector((1, 0, 0)) if (rhi.x - rlo.x) > (rhi.y - rlo.y) else Vector((0, 1, 0))
        rc = (rlo + rhi) / 2; alo, ahi = bounds(parts)
        changed = []
        for sign in (1, -1):
            a = ax * sign
            d = wall_dist(rc, a)
            ext = max(ahi.dot(a), alo.dot(a))                    # outermost point at this end (finial)
            if d is None or d > (ext - rc.dot(a)) + 0.6: continue  # no side wall at this end
            L = rc.dot(a) + d - WALL_GAP
            if ext <= L + 1e-4: continue
            cloths = [q for q in parts if '_cloth' in q.name]
            endc = max(cloths, key=lambda q: ((bounds([q])[0] + bounds([q])[1]) / 2).dot(a)) if cloths else None
            clo, chi = bounds([endc]) if endc else (rc, rc)
            p = min(clo.dot(a), chi.dot(a))                      # inner edge of the stack at this end
            p = min(p, L - 0.25)
            vobjs = [q for q in parts if q.name.endswith('_rod') or q.name.endswith('_rings') or q is endc]
            tobjs = [q for q in parts if q not in vobjs and q is not endc and not ('_cloth' in q.name)]
            _remap_end(vobjs, tobjs, ax, sign, p, ext, L)
            changed.append(f"{'+' if sign > 0 else '-'}{'x' if ax.x else 'y'} end {ext:.3f} -> {L:.3f} (wall at {rc.dot(a) + d:.3f})")
        if changed:
            R['modified'].append({'name': name, 'change': '; '.join(changed), 'why': '#43 rod, finial and stack stop 2.5 cm off the side wall'})
            _log('v8_rooms:', name, changed)
        else: R['notes'].append(f'{name}: no side-wall overlap found')
    _gather_bed3_stack()


def _gather_bed3_stack(width=0.24):
    """#17 follow-up: the Bedroom 3 east sheer stack hangs inside the open half of the slider (x 8.66-9.50); gather it tighter against the
    wall end (stack width -> 0.24 m, like a tied-back panel) so the opening is clear. Only the cloth and its rings change."""
    root = get('Bedroom 3 – Curtains #148')
    if not root: return
    parts = meshes(root); cloths = [q for q in parts if '_cloth' in q.name]; rings = next((q for q in parts if q.name.endswith('_rings')), None)
    if not cloths: return
    endc = max(cloths, key=lambda q: bounds([q])[1].x); lo, hi = bounds([endc]); W = hi.x - lo.x
    if W <= width + 0.01: return
    p0, L = lo.x - 0.005, hi.x
    for o in [endc] + ([rings] if rings else []):
        me = o.data; mw = o.matrix_world; inv = mw.inverted()
        for v in me.vertices:
            w = mw @ v.co
            if w.x > p0: v.co = inv @ Vector((L - (L - w.x) * width / (L - p0), w.y, w.z))
        me.update()
    upd(); R['modified'].append({'name': endc.name, 'change': f'east sheer stack gathered {W:.2f} -> {width:.2f} m against the wall end', 'why': '#17 slider opening clear'})


# ---------------------------------------------------------------- entry points
def apply(log=print):
    global _log; _log = log
    for k in list(R): R[k] = []
    _BVH.clear()
    sc = bpy.context.scene
    if sc.get('v8_rooms_applied'): log('v8_rooms: already applied'); return R
    upd()
    for step in (soffit_leftovers, bedroom2, bedroom3, master, maid, maid_almirah, maid_finish, balcony_tree, curtains, colour_story, bedroom2_r2, bedroom3_r2, maid_r2, curtain_rings_tidy, bedroom2_r3, bedroom3_r3, maid_r3, balustrade_r3, curtain_rods_r3, no_cane_r4, r4_fixes, r5_fixes, r6_fixes, r7_fixes, r8_fixes, r9_fixes):
        try: step()
        except Exception as e:
            import traceback; traceback.print_exc(); R['skipped'].append(f'{step.__name__}: ERROR {e!r}')
    upd()
    for im in bpy.data.images:                                                 # images generated by the builders live in assets/gen: pack them
        if im.packed_file is None and im.filepath and 'assets' in im.filepath and os.path.exists(bpy.path.abspath(im.filepath)) and im.users:
            try: im.pack(); R['notes'].append(f'packed generated image {im.name}')
            except Exception as e: R['skipped'].append(f'pack {im.name}: {e}')
    R['wardrobes'] = []                                       # for v8_fullheight: wardrobes in this package's rooms (not moved here)
    for n in ('Bedroom 2 – Wardrobe #98', 'Bedroom 3 – Wardrobe #143'):
        o = get(n)
        if o:
            lo, hi = fb(o); R['wardrobes'].append({'name': o.name, 'moved': any(m['name'] == o.name for m in R['moved']), 'root_location': r3(o.matrix_world.translation), 'bounds_min': r3(lo), 'bounds_max': r3(hi)})
    sc['v8_rooms_applied'] = 1
    return R


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    src, dst = argv[0], argv[1]
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(src))
    rep = apply()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(dst), compress=True)
    out = {'package': 'rooms', 'prefix': P, 'source': os.path.basename(src), **rep}
    with open(os.path.join(HERE, 'v8_rooms.json'), 'w') as fh: json.dump(out, fh, indent=1, ensure_ascii=False)
    print('v8_rooms: saved', dst, '| removed', len(rep['removed']), 'moved', len(rep['moved']), 'created', len(rep['created']), 'skipped', rep['skipped'])
