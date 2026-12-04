"""v7 DINING CEILING: the exposed teak beam ceiling over the dining room, extended over the whole dining footprint as one framed system.

Client: "The wooden ceiling features in the dining room ends abruptly it should extend to that entire space".
In v5 (restyle_v5a.py) the rafters stopped in mid-air on the open (living) side and the two edge plates ran parallel to the
rafters, floating over the open family-lounge / kitchen edges. This module removes those 9 objects and rebuilds:

  * perimeter frame (every member ends on a wall face or on another member):
      - SOUTH header  0.22 x 0.28  along the open dining / family-lounge edge, west end on the west wall (in v7 the wall over the
                                   passage arch), east end on the end of the deck wall (x 1.031)
      - EAST header   0.22 x 0.28  along the open dining / living edge (outer face on the x 1.031 wall line), from the south header
                                   to the kitchen east wall stub (v5, y 4.017) / the kitchen-arch east return (v7, y 3.948)
      - WEST plate    0.14 x 0.18  wall plate on the west wall, between the south header and the north member
      - NORTH member  0.14 x 0.18  ledger on the kitchen-arch wall when that wall exists (v7_kitchen.py), else a 0.22 x 0.28 header
                                   whose north face sits on the arch line (y 3.946), so the arch wall can be added later without a clash
  * MAIN BEAM     0.22 x 0.28  N-S at x -1.22 carrying the 3 pendants, south header -> arch wall face (or north header)
  * RAFTERS       0.10 x 0.14  six, E-W, at an even clear spacing over the full depth, west wall plate -> east header
  (same 'Beam teak aged' material, bevel and sizes as restyle_v5a; plate/rafter sizes unchanged, headers use the main-beam size)
  * pendants: canopies moved to the main beam's underside and the rods shortened to match (shades stay at the same height)
  * the flush 'Dining – Light fixture' that sat buried inside the main beam (and stuck out of both its sides) is removed.

    python3 mods/v7_dining_ceiling.py <in.blend> <out.blend>
    import v7_dining_ceiling; v7_dining_ceiling.apply(log=print)      # on whatever blend is open; returns a report dict
"""
import bpy, bmesh, math, os, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path: sys.path.insert(0, _HERE)

DX0, DY0, DX1, DY1 = -3.47, -0.41, 1.03, 4.02                     # tour/rooms.json 'Dining'
MAIN_X = -1.22
HDR_W, HDR_D = 0.22, 0.28                                           # main beam / open-edge header
PLT_W, PLT_D = 0.14, 0.18                                           # wall plate / ledger
RAF_W, RAF_D = 0.10, 0.14                                           # rafter
N_RAF = 6
SOUTH_YC = -0.45                                                    # south header centre (y -0.56..-0.34): bears on both wall ends
EAST_XO = 1.031                                                     # east header outer face = west face of the deck/lounge wall
ARCH_Y = 3.948                                                      # dining face of the v7 kitchen-arch wall
BEVEL = 0.012
OLD_PREFIX = ('Dining – beam', 'Dining – rafter')
NEW_PREFIX = 'Dining – ceiling'
LOG = print


def _is_struct(o):
    n = o.name
    return 'Wall' in n or ' wall' in n


def _ray_struct(sc, dg, p, d, dist):
    """nearest hit on a wall-type object along d (skips furniture, lights, other beams...)"""
    p = Vector(p); d = Vector(d).normalized(); t = 0.0
    while t < dist:
        h, loc, n, i, o, m = sc.ray_cast(dg, p + d * t, d, distance=dist - t)
        if not h: return None
        if _is_struct(o): return (loc - p).dot(d), o.name
        t = (loc - p).dot(d) + 1e-4
    return None


def _wall_end(sc, dg, origin_pts, d, nominal, tol=0.16):
    """distance along d from the origin line to the nearest wall face, or None if no wall within nominal +- tol"""
    best = None
    for p in origin_pts:
        r = _ray_struct(sc, dg, p, d, nominal + 2.0)
        if r and abs(r[0] - nominal) <= tol and (best is None or r[0] < best[0]): best = r
    return best


def _coll(name):
    c = bpy.data.collections.get(name)
    if not c: c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c)
    return c


def _beam(name, a, b, w, d, top, mat, coll):
    """box beam from plan point a to plan point b (end faces exactly at a / b), top face at z=top; returns (obj, spec)"""
    a, b = Vector((a[0], a[1], 0)), Vector((b[0], b[1], 0)); L = (b - a).length; m = (a + b) / 2
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=(L, w, d), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(BEVEL, min(L, w, d) * 0.45), segments=3, profile=0.5, affect='EDGES', clamp_overlap=True)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    o = bpy.data.objects.new(name, me); coll.objects.link(o)
    for p in me.polygons: p.use_smooth = True
    try: me.set_sharp_from_angle(angle=math.radians(40))
    except Exception: pass
    o.location = (m.x, m.y, top - d / 2); o.rotation_euler = (0, 0, math.atan2(b.y - a.y, b.x - a.x))
    o['v7_dining_ceiling'] = 1
    return o, dict(name=name, a=a, b=b, w=w, d=d, top=top)


def _ceiling_z(sc, dg):
    zs = []
    for x, y in ((-2.6, 0.6), (-0.3, 0.6), (-2.6, 3.2), (-0.3, 3.2), (0.6, 1.9)):
        p = Vector((x, y, 2.3)); t = 0.0
        while t < 1.5:
            h, loc, n, i, o, m = sc.ray_cast(dg, p + Vector((0, 0, t)), Vector((0, 0, 1)), distance=1.5 - t)
            if not h: break
            if 'Ceiling' in o.name and 'fan' not in o.name.lower(): zs.append(loc.z); break
            t = loc.z - p.z + 1e-4
    return (sorted(zs)[len(zs) // 2] if zs else 2.9)


def apply(log=print):
    global LOG; LOG = log
    sc = bpy.context.scene
    mat = bpy.data.materials.get('Beam teak aged')
    if mat is None: raise RuntimeError('material "Beam teak aged" not found')
    coll = _coll('Dining')
    # ---- remove the v5 dining beams (and anything a previous run of this module made) + the buried flush fitting
    gone = []
    for o in list(bpy.data.objects):
        if o.type == 'MESH' and (o.name.startswith(OLD_PREFIX) or o.name.startswith(NEW_PREFIX) or o.get('v7_dining_ceiling')):
            gone.append(o.name); me = o.data; bpy.data.objects.remove(o)
            if me.users == 0: bpy.data.meshes.remove(me)
    fx = bpy.data.objects.get('Dining – Light fixture')
    if fx and abs(fx.matrix_world.translation.x - MAIN_X) < 0.25 and fx.matrix_world.translation.z > 2.7:
        gone.append(fx.name); me = fx.data; bpy.data.objects.remove(fx)
        if me.users == 0: bpy.data.meshes.remove(me)
    LOG('v7 dining ceiling: removed', len(gone), gone)
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    ceil = _ceiling_z(sc, dg); TOP = round(ceil + 0.004, 4)               # tuck 4 mm into the ceiling slab (no light leak line)
    LOG('v7 dining ceiling: ceiling z %.3f, beam tops %.3f' % (ceil, TOP))
    zq = TOP - 0.09                                                     # probe height inside every member's depth

    # ---- north edge: is the kitchen-arch wall there?
    hits = [_ray_struct(sc, dg, (x, 3.0, zq), (0, 1, 0), 2.0) for x in (-3.2, -2.4, -1.2, -0.2, 0.6)]
    arch = all(h and abs(3.0 + h[0] - ARCH_Y) < 0.03 for h in hits)
    north_face = (3.0 + min(h[0] for h in hits)) if arch else ARCH_Y - 0.002
    N_W, N_D = (PLT_W, PLT_D) if arch else (HDR_W, HDR_D)
    LOG('v7 dining ceiling: north edge', 'kitchen-arch wall at y %.3f -> ledger' % north_face if arch else 'open to the kitchen -> header on the arch line')
    ys_in = SOUTH_YC + HDR_W / 2                                        # south header north face
    yn_in = north_face - N_W                                            # north member south face
    ex_in = EAST_XO - HDR_W                                             # east header west face

    def west_face(ys):
        r = _wall_end(sc, dg, [(-2.0, y, zq) for y in ys], (-1, 0, 0), -2.0 - DX0)
        return (-2.0 - r[0]) if r else DX0

    specs = []; objs = []
    def add(*a):
        o, s = _beam(*a, mat=mat, coll=coll); objs.append(o); specs.append(s); return s
    # south header: west wall -> wall at the end of the deck wall
    sy = (SOUTH_YC - HDR_W * 0.4, SOUTH_YC, SOUTH_YC + HDR_W * 0.4)
    xw = west_face(sy)
    r = _wall_end(sc, dg, [(0.0, y, zq) for y in sy], (1, 0, 0), EAST_XO)
    xe = r[0] if r else EAST_XO
    add(NEW_PREFIX + ' header south', (xw, SOUTH_YC), (xe, SOUTH_YC), HDR_W, HDR_D, TOP)
    # east header: south header -> kitchen wall stub / arch return
    exc = EAST_XO - HDR_W / 2
    r = _wall_end(sc, dg, [(x, 3.0, zq) for x in (exc - HDR_W * 0.4, exc, exc + HDR_W * 0.4)], (0, 1, 0), DY1 - 3.0, tol=0.12)
    ye = 3.0 + r[0] if r else north_face
    add(NEW_PREFIX + ' header east', (exc, ys_in), (exc, ye), HDR_W, HDR_D, TOP)
    # north member: west wall -> east header
    nyc = north_face - N_W / 2
    xw_n = west_face((nyc - N_W * 0.4, nyc, nyc + N_W * 0.4))
    add(NEW_PREFIX + (' ledger north' if arch else ' header north'), (xw_n, nyc), (ex_in, nyc), N_W, N_D, TOP)
    # west wall plate
    ys = [ys_in + (yn_in - ys_in) * k / 8 for k in range(9)]
    xw_p = min(west_face([y]) for y in ys)                              # back face on the bare wall (2.5 cm into the finish layer where there is one)
    add(NEW_PREFIX + ' plate west', (xw_p + PLT_W / 2, ys_in), (xw_p + PLT_W / 2, yn_in), PLT_W, PLT_D, TOP)
    # main beam carrying the pendants: south header -> arch wall (ledger is buried in it) / north header
    yb = north_face if arch else yn_in
    main = add(NEW_PREFIX + ' main beam', (MAIN_X, ys_in), (MAIN_X, yb), HDR_W, HDR_D, TOP)
    # rafters: even clear bays between the south header and the north member, wall plate -> east header
    bay = ((yn_in - ys_in) - N_RAF * RAF_W) / (N_RAF + 1)
    raf_y = [ys_in + bay * (k + 1) + RAF_W * (k + 0.5) for k in range(N_RAF)]
    for k, y in enumerate(raf_y):
        add(NEW_PREFIX + ' rafter %02d' % (k + 1), (xw_p + PLT_W, y), (ex_in, y), RAF_W, RAF_D, TOP)
    LOG('v7 dining ceiling: rafters at y', [round(y, 3) for y in raf_y], 'c/c %.3f' % (raf_y[1] - raf_y[0]))

    # ---- pendants hang from the main beam's underside
    zb = TOP - HDR_D; pend = []
    for e in bpy.data.objects:
        if e.type != 'EMPTY' or not e.name.startswith('Dining – Pendant lamp'): continue
        w = e.matrix_world.translation
        if abs(w.x - MAIN_X) > HDR_W / 2 or not (ys_in < w.y < yb): continue
        dz = zb - 0.001 - w.z                                           # parent-space z (no scale on these empties)
        if abs(e.matrix_world.to_scale().z - 1) > 1e-3: dz /= e.matrix_world.to_scale().z
        for ch in e.children:
            if ch.name.endswith('canopy'):
                ch.location.z = dz if abs(ch.location.z - dz) > 1e-5 else ch.location.z
            elif ch.name.endswith('rod'):
                if ch.data.users > 1: ch.data = ch.data.copy()
                vz = [v.co.z for v in ch.data.vertices]; top = max(vz)
                if abs(top - (dz - 0.005)) > 1e-4:
                    for v in ch.data.vertices:
                        if v.co.z > top - 1e-4: v.co.z = dz - 0.005
                    ch.data.update()
        pend.append((e.name, round(w.z + dz, 3)))
    LOG('v7 dining ceiling: pendants hung from beam underside z %.3f:' % zb, pend)
    bpy.context.view_layer.update()
    rep = check(specs)
    rep.update(removed=gone, arch=arch, top=TOP, rafters_y=raf_y, pendants=pend, objects=[o.name for o in objs])
    return rep


# ------------------------------------------------------------------------------------------------ verification
def _bvh(o, dg):
    oe = o.evaluated_get(dg); me = oe.to_mesh(); mw = o.matrix_world
    verts = [mw @ v.co for v in me.vertices]; polys = [tuple(p.vertices) for p in me.polygons]
    oe.to_mesh_clear(); return BVHTree.FromPolygons(verts, polys) if polys else None


def check(specs=None):
    """every beam end within 2 cm of a wall face or a supporting beam (rays from 3x3 points of each end face), plus clash test of the
    new members against everything else in the dining ceiling zone (walls / ceilings / other beams excluded = intended contact)"""
    sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
    beams = [o for o in bpy.data.objects if o.get('v7_dining_ceiling')]
    if specs is None:
        specs = []
        for o in beams:
            d = o.dimensions; ax = o.matrix_world.to_3x3() @ Vector((1, 0, 0)); c = o.matrix_world.translation
            specs.append(dict(name=o.name, a=Vector((*(c - ax * d.x / 2).xy, 0)), b=Vector((*(c + ax * d.x / 2).xy, 0)), w=d.y, d=d.z, top=c.z + d.z / 2))
    names = {o.name for o in beams}
    walls = [o for o in bpy.data.objects if o.type == 'MESH' and _is_struct(o)]
    wtrees = [(o.name, _bvh(o, dg)) for o in walls]
    boxes = []
    for s in specs:
        ax = (s['b'] - s['a']).normalized()
        boxes.append((s['name'], (s['a'] + s['b']) / 2, ax, Vector((-ax.y, ax.x, 0)), (s['b'] - s['a']).length, s['w'], s['top'] - s['d'] / 2, s['d']))
    def in_box(p, bx, eps=0.001):
        nm, c, ax, lat, L, w, zc, d = bx; v = Vector((p.x - c.x, p.y - c.y, 0))
        return abs(v.dot(ax)) <= L / 2 + eps and abs(v.dot(lat)) <= w / 2 + eps and abs(p.z - zc) <= d / 2 + eps
    ends = []; ok_all = True
    for s in specs:
        ax = (s['b'] - s['a']).normalized(); lat = Vector((-ax.y, ax.x, 0))
        for tag, P, dirv in (('a', s['a'], -ax), ('b', s['b'], ax)):
            hit_n = 0; tot = 0; what = set(); best = 9
            for u in (-0.35, 0, 0.35):
                for v in (-0.3, 0, 0.3):
                    tot += 1; found = None
                    q = Vector((P.x, P.y, s['top'] - s['d'] / 2 + v * s['d'])) + lat * (u * s['w'])
                    for gap in (0.002, 0.005, 0.01, 0.015, 0.02):          # another member right beyond the end face?
                        bx = next((b for b in boxes if b[0] != s['name'] and in_box(q + dirv * gap, b)), None)
                        if bx: found = (bx[0], max(gap - 0.002, 0)); break
                    if not found:                                           # a wall face straight ahead within 2 cm?
                        for wn, t in wtrees:
                            if not t: continue
                            co, n, i, dist = t.find_nearest(q, 0.03)
                            if co is None: continue
                            dv = co - q; along = dv.dot(dirv); lat_d = (dv - dirv * along).length
                            if -0.005 <= along <= 0.02 and lat_d <= 0.003: found = (wn, max(along, 0)); break
                    if found:
                        hit_n += 1; what.add(found[0]); best = min(best, found[1])
            ok = hit_n > 0; ok_all &= ok
            ends.append(dict(beam=s['name'], end=tag, xy=(round(P.x, 3), round(P.y, 3)), contact='%d/%d' % (hit_n, tot),
                             gap_cm=round(best * 100, 1) if ok else None, on=sorted(what), ok=ok))
    # clash test
    zone_lo, zone_hi = Vector((DX0 - 0.3, DY0 - 0.4, 2.3)), Vector((DX1 + 0.3, DY1 + 0.3, 3.2))
    trees = {o.name: _bvh(o, dg) for o in beams}
    clashes = []
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.name in names or _is_struct(o) or 'Ceiling' in o.name and 'fan' not in o.name.lower() or o.hide_render: continue
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
        lo = Vector([min(p[i] for p in bb) for i in range(3)]); hi = Vector([max(p[i] for p in bb) for i in range(3)])
        if any(hi[i] < zone_lo[i] or lo[i] > zone_hi[i] for i in range(3)): continue
        t = _bvh(o, dg)
        if not t: continue
        for bn, bt in trees.items():
            if bt and bt.overlap(t): clashes.append((bn, o.name))
    # clearance of the north member to the kitchen arch soffit (when the arch exists)
    arch_gap = None
    if bpy.data.objects.get('Kitchen arch wall'):
        nm = next((s for s in specs if 'north' in s['name']), None)
        if nm:
            gaps = []
            for k in range(41):
                p = nm['a'].lerp(nm['b'], k / 40); q = Vector((p.x, p.y + nm['w'] / 2 + 0.01, nm['top'] - nm['d'] - 0.001))
                for yy in (0.0, 0.05, 0.09, 0.14):
                    h, loc, n, i, o, m = sc.ray_cast(dg, q + Vector((0, yy, 0)), Vector((0, 0, -1)), distance=1.5)
                    if h and o.name == 'Kitchen arch wall': gaps.append(q.z - loc.z)
            mb = next((s for s in specs if 'main beam' in s['name']), None)       # main beam end landing on the wall over the arch
            if mb and abs(mb['b'].y - ARCH_Y) < 0.03:
                for dx in (-0.1, 0, 0.1):
                    q = Vector((mb['b'].x + dx, mb['b'].y + 0.01, mb['top'] - mb['d'] - 0.001))
                    h, loc, n, i, o, m = sc.ray_cast(dg, q, Vector((0, 0, -1)), distance=1.5)
                    if h and o.name == 'Kitchen arch wall': gaps.append(q.z - loc.z)
            arch_gap = round(min(gaps), 3) if gaps else None
    rep = dict(ends=ends, all_ends_ok=ok_all, clashes=clashes, arch_soffit_gap=arch_gap)
    LOG('v7 dining ceiling CHECK: %d beam ends, all supported: %s; clashes: %s; north member -> kitchen-arch soffit gap: %s'
        % (len(ends), ok_all, clashes or 'none', arch_gap))
    for e in ends:
        LOG('   %-36s %s %-16s contact %-4s gap %-5s on %s' % (e['beam'], e['end'], e['xy'], e['contact'], e['gap_cm'], ', '.join(e['on'])))
    return rep


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    if len(args) != 2: sys.exit('usage: python3 mods/v7_dining_ceiling.py <in.blend> <out.blend>')
    src, dst = (os.path.abspath(a) for a in args)
    if src == dst: sys.exit('refusing to overwrite the input blend')
    bpy.ops.wm.open_mainfile(filepath=src)
    rep = apply(log=print)
    bpy.ops.wm.save_as_mainfile(filepath=dst, compress=True)
    print('saved', dst, 'ends ok:', rep['all_ends_ok'], 'clashes:', len(rep['clashes']))
