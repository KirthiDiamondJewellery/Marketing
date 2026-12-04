"""v8 FULL-HEIGHT FITTINGS: every cupboard / wardrobe / built-in storage unit is carried up to the ceiling (no dust-collecting tops).

Client (flat-wide rule): "All fittings such as cupboards, wall fittings and kitchen cupboards should be extended to the ceiling".

What it does, on whatever blend is open (other v7/v8 mods may already have run):
  * finds the units at run time, by name AND by geometry (never by fixed coordinates):
      - root hierarchies built by mods/storage.py & co. whose name says wardrobe / cupboard / cabinet / almirah / storage /
        shoe / linen / wall unit / closet / loft (keyed on the objects wherever they stand, so a moved wardrobe is followed)
      - the master walk-in's open shelving and hanging-rail units ('Master Walk-in – shelves and drawers' / '– hanging rails')
      - tall boxes standing against a wall inside the merged '<room> – Decor' meshes (e.g. the maid's room almirah and the
        utility's tall plaster unit), found as loose parts by size / position / material
  * measures the real ceiling above each unit by upward ray casts over its footprint (ceilings differ: 2.900 .. 2.909) and
    stops under a beam / plate soffit if one crosses the footprint
  * builds a matching top box ("loft") on the unit, in the host object's own frame so object-mapped wood grain continues:
      antique wardrobes  carcass + raised-panel doors aligned with the doors below + brass knobs, the old cornice stays as a
                         transom band, and a frieze + cornice (same profile) is repeated at the top, scribed to the ceiling
      modern / shaker    carcass + doors in the same style + a scribe fillet
      open shelving      hollow loft: side panels and dividers carried up, top panel, overlay teak doors (2 per bay) with
                         aged-brass knobs, scribe strip; what already sat on the top shelf ends up inside the loft
      slab almirah       box + continued door split line + a dark joint reveal + scribe strip (same oak / plaster)
  * crown / cornice projections are dropped on sides that are against a wall; faces next to a wall stay 1 mm off it.
EXCLUDED (owned by other packages or low by design): main kitchen and wet kitchen, the passage linen/library unit, everything in
Bedroom 1 (nursery), bathroom vanities / washstands, anything named v7* / v8*, and free-standing low furniture (sideboards,
consoles, TV units, dressers, chests, nightstands, the dining console, the mandir).

Every created object is prefixed 'v8_fullheight ' and parented to (and linked into the collections of) the unit it extends.
Re-running first deletes all 'v8_fullheight ' objects, so the module is idempotent.  Nothing existing is moved or removed.

    python3 mods/v8_fullheight.py <in.blend> <out.blend>        # also writes mods/v8_fullheight.json
    import v8_fullheight; rep = v8_fullheight.apply(log=print); v8_fullheight.check()
"""
import bpy, bmesh, math, os, re, sys, json
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

PREFIX = 'v8_fullheight '
GAP = 0.001                       # clearance kept to the ceiling and to walls
KW = re.compile(r'wardrobe|cupboard|cabinet|almirah|storage|shoe|linen|wall unit|closet|\bloft\b', re.I)
WALKIN = re.compile(r'walk-?in\s*[–-]\s*(shelves|hanging|wardrobe|shelving|rails)', re.I)
EXCL_NAME = re.compile(r'^(v7|v8)|Bedroom 1|Kitchen|Passage|nursery|vanity|washstand|basin', re.I)
LOW = re.compile(r'sideboard|console|tv unit|\btv\b|dresser|chest|nightstand|bedside|mandir|vanity|washstand|bench|desk|table', re.I)
EXCL_COLL = re.compile(r'^(Bedroom 1|Kitchen|Wet Kitchen|Passage & Linen)$')
STRUCT = re.compile(r'wall|ceiling|beam|rafter|plate|header|ledger|roof|soffit|column|slab', re.I)
SOFT_MAT = re.compile(r'glass|steel|metal|chrome|leaf|trunk|fabric|linen|cotton|velvet|water|ceramic|mirror|brass', re.I)


# ----------------------------------------------------------------------------------------------------------------- helpers
def _coll_of(o):
    return [c for c in o.users_collection] or [bpy.context.scene.collection]


def _rooms_of(o):
    r = o
    while r.parent: r = r.parent
    return [c.name for c in r.users_collection]


def _excluded(o):
    r = o
    while r.parent: r = r.parent
    if EXCL_NAME.search(o.name) or EXCL_NAME.search(r.name): return 'excluded package / room'
    if any(EXCL_COLL.match(c) for c in _rooms_of(o)): return 'excluded room'
    return None


def _wbbox(objs):
    lo = Vector((1e9,) * 3); hi = Vector((-1e9,) * 3)
    for o in objs:
        if o.type != 'MESH': continue
        for c in o.bound_box:
            p = o.matrix_world @ Vector(c); lo = Vector(map(min, lo, p)); hi = Vector(map(max, hi, p))
    return lo, hi


def _lbbox(o, Finv):
    """bbox of object o's vertices in frame F (Finv = F.inverted())"""
    M = Finv @ o.matrix_world; ps = [M @ v.co for v in o.data.vertices]
    return Vector([min(p[i] for p in ps) for i in range(3)]), Vector([max(p[i] for p in ps) for i in range(3)])


def _frame(center, front):
    """frame with origin at center, local -Y = world front direction (horizontal), Z up"""
    th = math.atan2(front.x, -front.y)
    return Matrix.Translation(center) @ Matrix.Rotation(th, 4, 'Z')


def _grain_offset(name):
    """deterministic per-board offset (host-local metres) so object-mapped wood grain differs board to board"""
    import hashlib
    h = hashlib.md5(name.encode()).digest()
    return Vector((0.35 + 1.3 * h[0] / 255, 0.35 + 1.3 * h[1] / 255, 0.35 + 1.3 * h[2] / 255))


def _mkobj(name, bm, mat, host, M, grain=False):
    """bm verts are in unit-frame coords; M maps frame -> host local. object sits at host.matrix_world, parented to host.
    grain=True: the mesh is stored shifted by a per-object offset (and the object moved back by it), so the texture
    (Object-coordinate mapped) samples a different board while the geometry stays exactly where it is."""
    off = _grain_offset(name) if grain else Vector((0, 0, 0))
    bmesh.ops.transform(bm, matrix=Matrix.Translation(off) @ M, verts=bm.verts)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    if mat: me.materials.append(mat)
    for p in me.polygons: p.use_smooth = True
    try: me.set_sharp_from_angle(angle=math.radians(40))
    except Exception: pass
    o = bpy.data.objects.new(name, me)
    for c in _coll_of(host): c.objects.link(o)
    o.parent = host; o.matrix_parent_inverse = Matrix.Identity(4); o.matrix_basis = Matrix.Translation(-off)
    return o


class Builder:
    def __init__(self, unit_name, host, F):
        self.name = unit_name; self.host = host; self.F = F
        self.M = host.matrix_world.inverted() @ F; self.objs = []

    def box(self, part, xr, yr, zr, mat, bevel=0.0025, segments=3, grain=False):
        sx, sy, sz = xr[1] - xr[0], yr[1] - yr[0], zr[1] - zr[0]
        if min(sx, sy, sz) <= 1e-5: return None
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
        if bevel > 0:
            bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(bevel, min(sx, sy, sz) * 0.45), segments=segments, profile=0.5,
                            affect='EDGES', clamp_overlap=True)
        bmesh.ops.translate(bm, vec=((xr[0] + xr[1]) / 2, (yr[0] + yr[1]) / 2, (zr[0] + zr[1]) / 2), verts=bm.verts)
        o = _mkobj(f'{PREFIX}{self.name} {part}', bm, mat, self.host, self.M, grain); self.objs.append(o); return o

    def knob(self, part, x, y_face, z, r, depth, mat):
        """round knob on a face at y=y_face (front = -Y), sticking out by depth"""
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=20, radius1=r, radius2=r, depth=depth)
        edges = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > 0.6]
        bmesh.ops.bevel(bm, geom=edges, offset=min(0.005, r * 0.3), segments=3, profile=0.5, affect='EDGES', clamp_overlap=True)
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90), 3, 'X'), verts=bm.verts)
        bmesh.ops.translate(bm, vec=(x, y_face - depth / 2 - 0.0005, z), verts=bm.verts)
        o = _mkobj(f'{PREFIX}{self.name} {part}', bm, mat, self.host, self.M); self.objs.append(o); return o


# ---------------------------------------------------------------------------------------------------------- ray probing
def _ray_up(sc, dg, p, skip, dist=3.0):
    """first structural hit straight up from p; returns (z, name, obstructions[list of names])"""
    d = Vector((0, 0, 1)); t = Vector(p); obs = []
    for _ in range(12):
        h, loc, n, i, o, m = sc.ray_cast(dg, t, d, distance=dist)
        if not h: return None, None, obs
        if STRUCT.search(o.name) and not o.name.startswith(PREFIX): return loc.z, o.name, obs
        if o.name not in skip and not o.name.startswith(PREFIX): obs.append((o.name, round(loc.z, 3)))
        t = loc + d * 1e-4
    return None, None, obs


def _ceiling(sc, dg, F, xr, yr, z_from, skip):
    """min / max structural ceiling z over a 4x4 grid of the frame-footprint; obstructions found under it"""
    zs, names, obs = [], set(), []
    for i in range(4):
        for j in range(4):
            x = xr[0] + 0.02 + (xr[1] - xr[0] - 0.04) * i / 3; y = yr[0] + 0.02 + (yr[1] - yr[0] - 0.04) * j / 3
            z, n, ob = _ray_up(sc, dg, F @ Vector((x, y, z_from)), skip)
            obs += ob
            if z is not None: zs.append(z); names.add(n)
    if not zs: return None, None, [], []
    return min(zs), max(zs), sorted(names), sorted(set(obs))


def _clear(sc, dg, F, p_local, d_local, dist, skip):
    """distance from frame point along frame direction to the first non-skipped surface (None if > dist)"""
    p = F @ Vector(p_local); d = (F.to_3x3() @ Vector(d_local)).normalized(); t = p.copy()
    for _ in range(8):
        h, loc, n, i, o, m = sc.ray_cast(dg, t, d, distance=dist)
        if not h: return None
        if o.name not in skip and not o.name.startswith(PREFIX): return (loc - p).dot(d)
        t = loc + d * 1e-4
    return None


def _wall_limits(sc, dg, F, xr, yr, zs, skip, reach=0.06):
    """for each side of the frame footprint: distance to whatever is beyond it (wall, neighbour) within reach, else None"""
    out = {}
    cx, cy = (xr[0] + xr[1]) / 2, (yr[0] + yr[1]) / 2
    for side, p, d, span in (('L', (xr[0] + 0.012, cy, 0), (-1, 0, 0), 'y'), ('R', (xr[1] - 0.012, cy, 0), (1, 0, 0), 'y'),
                             ('B', (cx, yr[1] - 0.012, 0), (0, 1, 0), 'x')):
        best = None
        for z in zs:
            for f in (-0.35, 0, 0.35):
                q = list(p); q[2] = z
                if span == 'y': q[1] = cy + f * (yr[1] - yr[0])
                else: q[0] = cx + f * (xr[1] - xr[0])
                r = _clear(sc, dg, F, q, d, reach + 0.012, skip)
                if r is not None:
                    r -= 0.012
                    best = r if best is None else min(best, r)
        out[side] = best
    return out


# ---------------------------------------------------------------------------------------------------------- discovery
def _family(root):
    return [root] + list(root.children_recursive)


def _loose_parts(o):
    me = o.data; bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); seen = set(); parts = []
    mw = o.matrix_world
    for v in bm.verts:
        if v.index in seen: continue
        st = [v]; seen.add(v.index); vs = []
        while st:
            x = st.pop(); vs.append(x)
            for e in x.link_edges:
                y = e.other_vert(x)
                if y.index not in seen: seen.add(y.index); st.append(y)
        ps = [mw @ x.co for x in vs]
        lo = Vector([min(p[i] for p in ps) for i in range(3)]); hi = Vector([max(p[i] for p in ps) for i in range(3)])
        mi = {}
        for x in vs:
            for f in x.link_faces: mi[f.material_index] = mi.get(f.material_index, 0) + 1
        m = max(mi, key=mi.get) if mi else 0
        parts.append(dict(lo=lo, hi=hi, mat=me.materials[m] if m < len(me.materials) else None, nv=len(vs)))
    bm.free(); return parts


def _front_from_walls(sc, dg, lo, hi, skip):
    """depth axis = shorter horizontal side; back = the end with a wall closer; returns world front unit vector"""
    c = (lo + hi) / 2; c.z = min(1.0, (lo.z + hi.z) / 2)
    ax = 0 if (hi.x - lo.x) < (hi.y - lo.y) else 1
    dists = {}
    for s in (-1, 1):
        d = Vector((0, 0, 0)); d[ax] = s
        p = c.copy(); p[ax] = (hi[ax] if s > 0 else lo[ax]) - s * 0.004
        r = _clear(sc, dg, Matrix.Identity(4), p, d, 0.5, skip)
        dists[s] = r if r is not None else 9
    back = -1 if dists[-1] < dists[1] else 1
    f = Vector((0, 0, 0)); f[ax] = -back; return f, min(dists.values())


def discover(log=print):
    sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
    units, skipped = [], []
    # A) storage.py-style root hierarchies (front = local -Y of the root)
    for r in bpy.data.objects:
        if r.parent or r.name.startswith(PREFIX): continue
        kids = [o for o in _family(r) if o.type == 'MESH']
        if not kids: continue
        names = ' '.join(o.name for o in _family(r)[:4])
        if not (KW.search(r.name) or (r.type == 'EMPTY' and any(re.search(r' door\d', o.name) for o in kids) and not LOW.search(r.name))):
            continue
        lo, hi = _wbbox(kids)
        why = _excluded(r) or (LOW.search(r.name) and 'low furniture by design') or \
            ((hi.z - lo.z) < 1.2 and lo.z < 0.3 and 'low furniture by design') or None
        if why: skipped.append((r.name, why, round(hi.z, 3))); continue
        units.append(dict(kind='case', name=r.name, host=r, parts=kids))
    # B) the master walk-in's open units (single meshes)
    for o in bpy.data.objects:
        if o.type == 'MESH' and not o.parent and WALKIN.search(o.name) and not o.name.startswith(PREFIX):
            why = _excluded(o)
            if why: skipped.append((o.name, why, None)); continue
            units.append(dict(kind='open', name=o.name, host=o))
    # C) tall boxes against a wall inside merged '<room> – Decor' meshes
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.parent or not re.search(r'–\s*Decor$', o.name): continue
        if _excluded(o): continue
        for k, p in enumerate(_loose_parts(o)):
            lo, hi = p['lo'], p['hi']; dx, dy, dz = hi - lo
            if dz < 1.6 or lo.z > 0.05 or not (0.25 <= min(dx, dy) <= 0.8) or max(dx, dy) > 1.6 or p['nv'] > 240: continue
            if p['mat'] is None or SOFT_MAT.search(p['mat'].name): continue
            front, wd = _front_from_walls(sc, dg, lo, hi, set())
            if wd > 0.08: skipped.append((f'{o.name} part{k}', 'tall box not against a wall', round(hi.z, 3))); continue
            units.append(dict(kind='slab', name=f'{o.name} part{k}', host=o, part=p, front=front))
    return units, skipped


# --------------------------------------------------------------------------------------------------------- builders
def _rid(name):
    return re.sub(r'\s+', ' ', name).strip()


def build_case(u, sc, dg, log):
    """storage.py hierarchy (wardrobe / cupboard): local frame of the root, front -Y"""
    r = u['host']; F = r.matrix_world.normalized(); Fi = F.inverted(); kids = u['parts']
    bb = {o.name: _lbbox(o, Fi) for o in kids}
    base = r.name
    def part(suffix):
        return next((o for o in kids if o.name == f'{base} {suffix}'), None)
    car = part('carcass') or max(kids, key=lambda o: (lambda a: (a[1] - a[0]).x * (a[1] - a[0]).y * (a[1] - a[0]).z)(bb[o.name]))
    clo, chi = bb[car.name]
    old_top = max(bb[o.name][1].z for o in kids)
    leaves = sorted([o for o in kids if re.search(r' door\d+$', o.name)], key=lambda o: bb[o.name][0].x)
    if not leaves:
        leaves = sorted([o for o in kids if re.search(r' (door|drawer)\d+$', o.name)], key=lambda o: -bb[o.name][1].z)
        top_row = bb[leaves[0].name][1].z if leaves else None
        leaves = sorted([o for o in leaves if abs(bb[o.name][1].z - top_row) < 0.01], key=lambda o: bb[o.name][0].x)
    wood = car.data.materials[0] if car.data.materials else None
    skip = {o.name for o in kids}
    # ceiling
    xr, yr = (clo.x, chi.x), (clo.y, chi.y)
    zc, zmax, cn, obs = _ceiling(sc, dg, F, xr, yr, old_top + 0.002, skip)
    if zc is None: return None, 'no ceiling found above'
    beam = (zmax - zc) > 0.005 or any(re.search(r'beam|rafter|plate|header|ledger', n, re.I) for n in cn)
    top = zc - GAP
    if top - old_top < 0.06: return None, f'already at ceiling (gap {top - old_top:.3f})'
    walls = _wall_limits(sc, dg, F, xr, yr, (old_top - 0.15, (old_top + top) / 2), skip)
    B = Builder(_rid(base), r, F)
    # sides against a wall: keep 1 mm off it, no projections there
    xl = clo.x if walls['L'] is None else clo.x - walls['L'] + GAP if walls['L'] < GAP else clo.x
    xh = chi.x if walls['R'] is None else chi.x + walls['R'] - GAP if walls['R'] < GAP else chi.x
    yb = chi.y if walls['B'] is None else min(chi.y, chi.y + walls['B'] - GAP)
    expL = walls['L'] is None or walls['L'] > 0.05
    expR = walls['R'] is None or walls['R'] > 0.05
    cor, fri = part('cornice'), part('frieze')
    z0 = old_top + GAP
    if cor is not None:
        clo2, chi2 = bb[cor.name]; ch = chi2.z - clo2.z
        fh = (bb[fri.name][1].z - bb[fri.name][0].z) if fri is not None else 0.0
        top_h = ch + fh; zb = top - top_h
        pc = (clo.x - clo2.x, chi2.x - chi.x, clo.y - clo2.y)                   # cornice projections L, R, front
        pf = ((clo.x - bb[fri.name][0].x, bb[fri.name][1].x - chi.x, clo.y - bb[fri.name][0].y) if fri is not None else (0, 0, 0))
        B.box('loft carcass', (xl, xh), (clo.y, yb), (z0, zb), wood, bevel=0.006)
        if fri is not None:
            B.box('loft frieze', (xl - (pf[0] if expL else 0), xh + (pf[1] if expR else 0)), (clo.y - pf[2], yb), (zb, zb + fh), wood, bevel=0.008)
        B.box('loft cornice', (xl - (pc[0] if expL else 0), xh + (pc[1] if expR else 0)), (clo.y - pc[2], yb), (zb + fh, top), wood, bevel=0.012)
        dz1 = zb
    else:
        sh = 0.04; zb = top - sh
        fy = min(bb[o.name][0].y for o in leaves) if leaves else clo.y
        B.box('loft carcass', (xl, xh), (clo.y, yb), (z0, zb), wood, bevel=0.006)
        B.box('loft scribe', (xl - (0.012 if expL else 0), xh + (0.012 if expR else 0)), (fy - 0.012, yb), (zb, top), wood, bevel=0.006)
        dz1 = zb
    # doors aligned with the leaves below, same construction (raised panel / insert / slab), knobs from the unit's hardware
    hw = next((o for o in kids if re.search(r' dknob\d*$', o.name)), None) or next((o for o in kids if re.search(r' (knob|pull)\d*$', o.name)), None)
    dz0 = z0 + 0.002; dz1 -= 0.003
    for i, lf in enumerate(leaves):
        llo, lhi = bb[lf.name]; lm = lf.data.materials[0] if lf.data.materials else wood
        h = dz1 - dz0
        B.box(f'loft door{i}', (llo.x, lhi.x), (llo.y, lhi.y), (dz0, dz1), lm, bevel=0.004, grain=True)
        pan = part(f'{lf.name[len(base) + 1:]} panel'); ins = part(f'{lf.name[len(base) + 1:]} insert'); kz = dz0 + 0.05
        if pan is not None:
            plo, phi = bb[pan.name]; mx = ((plo.x - llo.x) + (lhi.x - phi.x)) / 2; mz = min(mx, h * 0.2)
            B.box(f'loft door{i} panel', (plo.x, phi.x), (plo.y, phi.y), (dz0 + mz, dz1 - mz), lm, bevel=0.01, segments=2, grain=True)
            kz = dz0 + mz / 2                                                       # knob centred on the bottom rail
        elif ins is not None:
            ilo, ihi = bb[ins.name]; mx = ((ilo.x - llo.x) + (lhi.x - ihi.x)) / 2; mz = min(mx, h * 0.2)
            B.box(f'loft door{i} insert', (ilo.x, ihi.x), (ilo.y, ihi.y), (dz0 + mz, dz1 - mz), ins.data.materials[0], bevel=0.002, grain=True)
            ry = (ilo.y - 0.006, ilo.y + 0.006); kz = dz0 + (mz - 0.023) / 2
            for zz in (dz0 + mz - 0.008, dz1 - mz + 0.008):
                B.box(f'loft door{i} rail', (ilo.x - 0.015, ihi.x + 0.015), ry, (zz - 0.015, zz + 0.015), lm, bevel=0.004, grain=True)
            for xx in (ilo.x - 0.008, ihi.x + 0.008):
                B.box(f'loft door{i} stile', (xx - 0.015, xx + 0.015), ry, (dz0 + mz - 0.023, dz1 - mz + 0.023), lm, bevel=0.004, grain=True)
        if hw is not None:
            hlo, hhi = bb[hw.name]; rad = max(0.008, min(hhi.x - hlo.x, hhi.z - hlo.z) / 2); dep = max(0.015, hhi.y - hlo.y) if hhi.y - hlo.y < 0.06 else 0.025
            B.knob(f'loft knob{i}', (llo.x + lhi.x) / 2, llo.y, kz, min(rad, 0.016, (kz - dz0) * 0.8), dep, hw.data.materials[0])
    return dict(unit=base, kind='wardrobe/cupboard', rooms=_rooms_of(r), old_top=round(old_top, 4), ceiling=round(zc, 4),
                ceiling_by=cn, beam=beam, new_top=round(top, 4), doors=len(leaves), walls=walls, obstructions=obs,
                created=[o.name for o in B.objs]), None


def build_open(u, sc, dg, log):
    """walk-in open shelving / hanging unit (one mesh): hollow loft with dividers carried up, overlay doors, scribe strip"""
    o = u['host']; parts = _loose_parts(o)
    car = [p for p in parts if p['mat'] is not None and not SOFT_MAT.search(p['mat'].name) and 'shadow' not in p['mat'].name.lower()
           and 'led' not in p['mat'].name.lower()]
    lo = Vector([min(p['lo'][i] for p in car) for i in range(3)]); hi = Vector([max(p['hi'][i] for p in car) for i in range(3)])
    front, _ = _front_from_walls(sc, dg, lo, hi, {o.name})
    c = (lo + hi) / 2; c.z = 0; F = _frame(c, front); Fi = F.inverted()
    def fb(a, b):
        ps = [Fi @ Vector((x, y, z)) for x in (a.x, b.x) for y in (a.y, b.y) for z in (a.z, b.z)]
        return Vector([min(p[i] for p in ps) for i in range(3)]), Vector([max(p[i] for p in ps) for i in range(3)])
    flo, fhi = fb(lo, hi); old_top = fhi.z
    wood = max(car, key=lambda p: (p['hi'] - p['lo']).z)['mat']
    brass = next((m for m in o.data.materials if m and 'brass' in m.name.lower()), None)
    # vertical panels (ends + dividers): tall and thin across the width axis
    panels = []
    for p in car:
        a, b = fb(p['lo'], p['hi'])
        if (b.z - a.z) > 1.5 and (b.x - a.x) < 0.04: panels.append((a.x, b.x))
    panels = sorted(set((round(a, 4), round(b, 4)) for a, b in panels))
    stuff_top = max(p['hi'].z for p in parts)
    skip = {o.name}
    xr, yr = (flo.x, fhi.x), (flo.y, fhi.y)
    zc, zmax, cn, obs = _ceiling(sc, dg, F, xr, yr, max(old_top, stuff_top) + 0.002, skip)
    if zc is None: return None, 'no ceiling found above'
    beam = (zmax - zc) > 0.005 or any(re.search(r'beam|rafter|plate|header|ledger', n, re.I) for n in cn)
    top = zc - GAP
    if top - old_top < 0.06: return None, 'already at ceiling'
    walls = _wall_limits(sc, dg, F, xr, yr, (old_top - 0.15, (old_top + top) / 2), skip)
    yb = fhi.y if walls['B'] is None else min(fhi.y, fhi.y + walls['B'] - GAP)
    xl = flo.x if walls['L'] is None or walls['L'] >= GAP else flo.x - walls['L'] + GAP
    xh = fhi.x if walls['R'] is None or walls['R'] >= GAP else fhi.x + walls['R'] - GAP
    panels = [(max(a, xl), min(b, xh)) for a, b in panels]
    B = Builder(_rid(o.name), o, F)
    t = 0.018; sh = 0.05; z0 = old_top + GAP
    for k, (a, b) in enumerate(panels):
        B.box(f'loft side{k}', (a, b), (flo.y, yb), (z0, top - t - 0.0005), wood, bevel=0.0025)
    B.box('loft top', (xl, xh), (flo.y, yb), (top - t, top), wood, bevel=0.0025)
    # overlay doors: 2 per bay, split at the divider centre lines, 3 mm joints
    cuts = [xl] + [(a + b) / 2 for a, b in panels[1:-1]] + [xh]
    dy0, dy1 = flo.y - 0.021, flo.y - 0.001
    dz0, dz1 = z0 + 0.002, top - sh - 0.003
    k = 0
    for a, b in zip(cuts[:-1], cuts[1:]):
        m = (a + b) / 2
        for x0, x1 in ((a, m), (m, b)):
            B.box(f'loft door{k}', (x0 + 0.0015, x1 - 0.0015), (dy0, dy1), (dz0, dz1), wood, bevel=0.003, grain=True)
            if brass: B.knob(f'loft knob{k}', (x0 + x1) / 2, dy0, dz0 + 0.06, 0.012, 0.022, brass)
            k += 1
    exL = walls['L'] is None or walls['L'] > 0.05; exR = walls['R'] is None or walls['R'] > 0.05
    B.box('loft scribe', (xl - (0.01 if exL else 0), xh + (0.01 if exR else 0)),
          (dy0 - 0.012, dy1), (top - sh, top), wood, bevel=0.004)
    return dict(unit=o.name, kind='walk-in open unit', rooms=_rooms_of(o), old_top=round(old_top, 4), contents_top=round(stuff_top, 4),
                ceiling=round(zc, 4), ceiling_by=cn, beam=beam, new_top=round(top, 4), doors=k, bays=len(cuts) - 1, walls=walls,
                obstructions=obs, created=[x.name for x in B.objs]), None


def build_slab(u, sc, dg, log):
    """tall plain box inside a merged Decor mesh (slab almirah / utility tower)"""
    o = u['host']; p = u['part']; lo, hi = p['lo'], p['hi']; front = u['front']
    c = (lo + hi) / 2; c.z = 0; F = _frame(c, front); Fi = F.inverted()
    ps = [Fi @ Vector((x, y, z)) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]
    flo = Vector([min(q[i] for q in ps) for i in range(3)]); fhi = Vector([max(q[i] for q in ps) for i in range(3)])
    old_top = fhi.z; mat = p['mat']; skip = {o.name}
    # door split lines: thin dark verticals standing just proud of the front face
    splits, dark = [], None
    for q in _loose_parts(o):
        a = [Fi @ Vector((x, y, z)) for x in (q['lo'].x, q['hi'].x) for y in (q['lo'].y, q['hi'].y) for z in (q['lo'].z, q['hi'].z)]
        a0 = Vector([min(v[i] for v in a) for i in range(3)]); a1 = Vector([max(v[i] for v in a) for i in range(3)])
        if q is p or q['mat'] is None: continue
        if (a1.x - a0.x) < 0.03 and flo.x < a0.x and a1.x < fhi.x and a1.y <= flo.y + 0.005 and a0.y > flo.y - 0.03 and (a1.z - a0.z) > 1.0:
            splits.append((a0.x, a1.x, a0.y, a1.y)); dark = q['mat']
    xr, yr = (flo.x, fhi.x), (flo.y, fhi.y)
    zc, zmax, cn, obs = _ceiling(sc, dg, F, xr, yr, old_top + 0.002, skip)
    if zc is None: return None, 'no ceiling found above'
    beam = (zmax - zc) > 0.005 or any(re.search(r'beam|rafter|plate|header|ledger', n, re.I) for n in cn)
    top = zc - GAP
    if top - old_top < 0.06: return None, 'already at ceiling'
    walls = _wall_limits(sc, dg, F, xr, yr, (old_top - 0.15, (old_top + top) / 2), skip)
    xl = flo.x if walls['L'] is None or walls['L'] >= GAP else flo.x - walls['L'] + GAP
    xh = fhi.x if walls['R'] is None or walls['R'] >= GAP else fhi.x + walls['R'] - GAP
    yb = fhi.y if walls['B'] is None else min(fhi.y, fhi.y + walls['B'] - GAP)
    exL = walls['L'] is None or walls['L'] > 0.05; exR = walls['R'] is None or walls['R'] > 0.05
    room = _rooms_of(o)[0] if _rooms_of(o) else ''
    nm = re.sub(r'\s*–\s*Decor$', '', o.name) + (' almirah' if splits else ' tall unit')
    B = Builder(_rid(nm), o, F)
    sh = 0.04; z0 = old_top + GAP
    B.box('loft', (xl, xh), (flo.y, yb), (z0, top - sh), mat, bevel=0.004)
    B.box('loft scribe', (xl - (0.01 if exL else 0), xh + (0.01 if exR else 0)), (flo.y - 0.012, yb), (top - sh, top), mat, bevel=0.004)
    for k, (a0, a1, b0, b1) in enumerate(splits):
        B.box(f'loft split{k}', (a0, a1), (b0, b1), (z0 + 0.0065, top - sh - 0.001), dark, bevel=0.001)
    if dark is not None:
        B.box('loft joint reveal', (xl + 0.002, xh - 0.002), (flo.y - 0.006, flo.y - 0.0005), (z0, z0 + 0.006), dark, bevel=0.001)
    return dict(unit=nm, source=f"{o.name} (loose part, {p['mat'].name}, {fhi.x - flo.x:.2f} x {fhi.y - flo.y:.2f} x {old_top:.2f} m)",
                kind='slab almirah' if splits else 'tall plain unit', rooms=_rooms_of(o), old_top=round(old_top, 4),
                ceiling=round(zc, 4), ceiling_by=cn, beam=beam, new_top=round(top, 4), doors=len(splits) + 1 if splits else 0,
                walls=walls, obstructions=obs, created=[x.name for x in B.objs]), None


# --------------------------------------------------------------------------------------------------------------- apply
def clear(log=print):
    n = 0
    for o in [o for o in bpy.data.objects if o.name.startswith(PREFIX)]:
        me = o.data if o.type == 'MESH' else None
        bpy.data.objects.remove(o, do_unlink=True); n += 1
        if me is not None and me.users == 0: bpy.data.meshes.remove(me)
    return n


def apply(log=print):
    removed_prev = clear(log)
    bpy.context.view_layer.update()
    sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
    units, skipped = discover(log)
    done, notdone = [], []
    for u in units:
        fn = {'case': build_case, 'open': build_open, 'slab': build_slab}[u['kind']]
        try:
            rep, why = fn(u, sc, dg, log)
        except Exception as e:
            import traceback; traceback.print_exc(); rep, why = None, f'error: {e}'
        if rep: done.append(rep); log(f"v8_fullheight: {rep['unit']}: top {rep['old_top']:.3f} -> {rep['new_top']:.3f} (ceiling {rep['ceiling']:.3f} {rep['ceiling_by']}) +{len(rep['created'])} objs")
        else: notdone.append((u['name'], why)); log(f"v8_fullheight: {u['name']}: skipped ({why})")
    for s in skipped: log(f'v8_fullheight: not extended: {s[0]} ({s[1]})')
    bpy.context.view_layer.update()
    return dict(extended=done, not_extended=[dict(unit=a, reason=b) for a, b in notdone] +
                [dict(unit=a, reason=b, top=c) for a, b, c in skipped], removed_previous_v8_objects=removed_prev)


# --------------------------------------------------------------------------------------------------------------- check
def _bvh_world(o, dg):
    oe = o.evaluated_get(dg); me = oe.to_mesh(); mw = o.matrix_world
    vs = [mw @ v.co for v in me.vertices]; ps = [tuple(p.vertices) for p in me.polygons]; oe.to_mesh_clear()
    return BVHTree.FromPolygons(vs, ps) if ps else None


def check(rep=None, log=print):
    """every extended unit's top within 5 mm of the ceiling / soffit (re-probed), and no new part intersects anything"""
    bpy.context.view_layer.update(); sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
    new = [o for o in bpy.data.objects if o.name.startswith(PREFIX) and o.type == 'MESH']
    groups = {}
    for o in new: groups.setdefault(o.parent.name if o.parent else '', []).append(o)
    out = dict(units=[], clashes=[])
    others = [o for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith(PREFIX) and o.visible_get()]
    obb = {o.name: _wbbox([o]) for o in others}
    cache = {}
    for host, objs in groups.items():
        lo, hi = _wbbox(objs)
        # top gap: rays from inside the top-most parts up to the first structural hit
        gaps = []
        for o in objs:
            olo, ohi = _wbbox([o])
            if ohi.z < hi.z - 0.002: continue
            for fx in (0.2, 0.5, 0.8):
                for fy in (0.2, 0.5, 0.8):
                    p = Vector((olo.x + (ohi.x - olo.x) * fx, olo.y + (ohi.y - olo.y) * fy, ohi.z - 0.0005))
                    z, n, _ = _ray_up(sc, dg, p, set())
                    if z is not None: gaps.append(z - ohi.z)
        for o in objs:
            bo = _bvh_world(o, dg); olo, ohi = _wbbox([o])
            if bo is None: continue
            for t in others:
                tlo, thi = obb[t.name]
                if any(olo[i] > thi[i] + 1e-4 or ohi[i] < tlo[i] - 1e-4 for i in range(3)): continue
                if t.name not in cache: cache[t.name] = _bvh_world(t, dg)
                bt = cache[t.name]
                if bt is not None and bo.overlap(bt): out['clashes'].append((o.name, t.name))
        out['units'].append(dict(host=host, top=round(hi.z, 4), max_gap_to_ceiling=round(max(gaps), 4) if gaps else None,
                                 min_gap=round(min(gaps), 4) if gaps else None, ok=bool(gaps) and max(gaps) <= 0.005 and min(gaps) >= 0))
    # new-vs-new between different units
    bv = {o.name: _bvh_world(o, dg) for o in new}
    for i, a in enumerate(new):
        for b in new[i + 1:]:
            if a.parent == b.parent: continue
            if bv[a.name] and bv[b.name] and bv[a.name].overlap(bv[b.name]): out['clashes'].append((a.name, b.name))
    out['all_ok'] = all(u['ok'] for u in out['units']) and not out['clashes']
    for u in out['units']: log(f"check: {u['host']}: top {u['top']:.4f}, gap to ceiling {u['min_gap']}..{u['max_gap_to_ceiling']} {'OK' if u['ok'] else 'FAIL'}")
    log(f"check: clashes: {len(out['clashes'])} {out['clashes'][:10]}")
    return out


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    src, dst = args[0], args[1]
    bpy.ops.wm.open_mainfile(filepath=src)
    rep = apply()
    chk = check(rep)
    bpy.ops.wm.save_as_mainfile(filepath=dst, compress=True)
    created = [dict(name=n, unit=u['unit']) for u in rep['extended'] for n in u['created']]
    js = dict(module='v8_fullheight', rule='All fittings such as cupboards, wall fittings and kitchen cupboards should be extended to the ceiling',
              source=os.path.basename(src), removed=[], moved=[], created=created, units=rep['extended'], not_extended=rep['not_extended'],
              check=dict(all_ok=chk['all_ok'], units=chk['units'], clashes=chk['clashes']))
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'v8_fullheight.json'), 'w') as f:
        json.dump(js, f, indent=1, default=str)
    print('saved', dst, 'check ok:', chk['all_ok'], 'units:', len(rep['extended']), 'clashes:', len(chk['clashes']))
