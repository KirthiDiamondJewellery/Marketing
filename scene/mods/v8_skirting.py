"""v8 package: skirting boards in every room (audit #9, #10).

apply() works on whatever blend is open. All skirting is generated at run time from the then-current wall geometry:

- Source walls: every MESH object named 'Walls*' (evaluated, so boolean/arch modifiers added by other packages, e.g.
  v8_wallfix, count). A wall face qualifies when it is vertical and present at both z = 0.5 cm and z = 9.5 cm, so doorways,
  arches, floor-to-ceiling glazing and sliders (no wall face at floor level) are gaps automatically.
- Room of a face: the 'Floor <Room>' polygon that contains a point 5 cm in front of it (fallback: tour/rooms.json rects).
- A run STOPS (square, 2 mm clear; 0.5 mm against joinery) only at fixed things: door / window / glazing parts and linings,
  architraves, built-in joinery (wardrobes, linen unit, kitchen units and plinths, vanities, showers, counters), wall
  finishes (brick, cladding, tile, panels) and services. Thresholds and sills flush with the floor never stop a run.
- LOOSE furniture (beds, nightstands, sofas, TV units on legs, curtains, plant pots ...) never cuts a run: the whole furniture
  group (root + everything carrying the same '#N' tag) is pushed straight off the wall by the few mm needed, and logged as
  moved. Anything needing more than 6 cm is treated as a stop instead.
- Corners are mitred (inner and outer, any angle). Where a run would end with its end grain at the plaster arris of an
  opening that has no lining, it stops into a 20 mm stop block (flush with the reveal, 6 mm prouder and 12 mm taller).
- Main entrance ('Door * – outside'): its leaf is set back inside the lining and a 70 x 20 mm architrave, mitred at the head,
  is added on both faces; the skirting stops square against the architrave foot.
- Timber rooms: 100 x 14 mm teak skirting with a 4 mm rounded top arris and 1.5 mm arrises on every visible edge; 'Master
  teak' veneer mapped by the board's own UVs (grain along the board, every board on its own patch, value/hue varied per board,
  satin), toned one step darker than the door linings. Wet rooms: 100 x 12 mm honed skirting (3 mm top chamfer) cut from the room's own floor tile/stone,
  only on plaster faces (fully tiled bathrooms get none); a dark tile is lifted to read at the floor's value. A stand-alone
  threshold slab into a wet room takes that room's floor material.
- Skipped: rooms that already have skirting or a wainscot base (master suite, powder room, Bathroom 1), Bedroom 1 / nursery
  (its own sage wainscot base), outdoor rooms. Existing skirting that crosses a door lining / threshold is cut back (#10).

Every created object is named 'v8_skirting ...'. CLI:  python3 v8_skirting.py in.blend out.blend [report.json]
"""
import bpy, bmesh, math, os, sys, json
from mathutils import Vector, Matrix

PKG = 'v8_skirting'
TIMBER = dict(kind='timber', H=0.100, T=0.014, c=0.003)   # c = radius of the rounded top arris
STONE = dict(kind='stone', H=0.100, T=0.012, c=0.003)   # STYLE.md: 100 x 12 honed stone, 3 mm chamfer
GAP_WALL = 0.0003      # back of the board off the wall face (no coplanar faces)
LIFT = 0.0005          # bottom of the board above the finished floor
CLEAR = 0.002          # clearance to any obstacle along the run
MIN_RUN = 0.06         # shortest free-standing piece
MIN_RUN_JOINED = 0.025 # shortest piece when one end is a mitred corner
STONE_ROOM_WORDS = ('bath', 'powder', 'wet kitchen')
OUTDOOR_WORDS = ('deck', 'balcony', 'terrace', 'garden')
TILED_WORDS = ('marble', 'stone wall', 'tile', 'zellige', 'brick', 'cladding', 'panorama', 'terrazzo', 'mosaic')
NON_BLOCKERS = ('rug', 'carpet', 'dhurrie', 'durrie', 'mat ')
JOINERY_WORDS = ('kitchen fitout', 'wardrobe', 'vanity', 'linen', 'cupboard', 'almirah', 'bar unit', 'wall bar', 'built-in',
                 'counter', 'cabinet', 'plinth', 'shower', 'bathtub', 'bath tub', 'pantry', 'tall unit', 'base unit', 'joinery', 'niche',
                 'architrave')
# fixed things that stop a run (besides joinery): door / window / glazing parts, wall finishes, services
STOP_WORDS = ('door', 'lining', 'jamb', 'frame', 'sliding', 'window', 'glazing', 'glass', 'column', 'pillar', 'pier', 'radiator',
              'pipe', 'riser', 'screen', 'channel', 'brick', 'cladding', 'panel', 'marble', 'tile', 'stone wall', 'wainscot', 'skirting')
STOP_PREFIX = ('Door ', 'Sliding door', 'Window', 'Opening', 'Arch', 'Threshold', 'Glazing')
FLOOR_LEVEL = ('threshold', 'sill')    # flush with the floor: a board may sit on them, they never stop a run
MAX_PUSH = 0.06        # loose furniture is pushed off the wall by up to 6 cm so the board runs on behind it
SKIP_ROOMS = ('Bedroom 1',)            # the nursery keeps its own sage wainscot base (orchestrator, round 1)
SKIP_ROOM_WORDS = ('nursery',)
# rooms whose wall base is fully concealed by joinery/decor (no camera can see a skirting there) - coordinator r4
CONCEALED_ROOMS = {'Utility / Drying': "fully concealed by 'Utility / Drying – Decor' (floor-to-2.2 m plaster lining, cabinets, washer); run dropped (coordinator r4)"}
EXISTING_WORDS = ('skirting', 'wainscot')
CLEAR_JOINERY = 0.0005  # boards butt into joinery side panels
JOINERY_REACH = 0.07   # built-in joinery standing up to 7 cm off the wall still stops the skirting (no hidden boards behind it)
HERE = os.path.dirname(os.path.abspath(__file__))


def log(*a):
    print('[v8_skirting]', *a, flush=True)


# ------------------------------------------------------------------------------------------------ helpers
def _world_mesh(obj, dg):
    """(verts Nx3 world, polys [(idx...)] , mat names per poly) of the evaluated object"""
    ev = obj.evaluated_get(dg); me = ev.to_mesh()
    M = obj.matrix_world
    V = [M @ v.co for v in me.vertices]
    mats = [m.name if m else '' for m in me.materials]
    P = [(tuple(p.vertices), mats[p.material_index] if p.material_index < len(mats) else '') for p in me.polygons]
    ev.to_mesh_clear(); return V, P


def _pip(x, y, poly):
    ins = False; n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]; x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1: ins = not ins
    return ins


def _rooms(dg):
    """room name -> dict(polys=[[(x,y)..]], z=floor top, mat=floor material)"""
    R = {}
    for o in bpy.data.objects:
        if o.type != 'MESH' or not o.name.startswith('Floor ') or o.name == 'Floor slab': continue
        name = o.name[6:]
        V, P = _world_mesh(o, dg)
        if not P: continue
        polys = [[(V[i].x, V[i].y) for i in p] for p, _ in P]
        zs = [v.z for v in V]
        R[name] = dict(polys=polys, z=max(zs), mat=o.data.materials[0] if o.data.materials else None,
                       outdoor=any(w in name.lower() for w in OUTDOOR_WORDS))
    if not R:   # fallback: tour/rooms.json rectangles
        for p in (os.path.join(HERE, '..', '..', 'tour', 'rooms.json'), os.path.join(HERE, '..', 'rooms.json')):
            try:
                for r in json.load(open(p)):
                    if 'r' in r:
                        x0, y0, x1, y1 = r['r']
                        R[r['name']] = dict(polys=[[(x0, y0), (x1, y0), (x1, y1), (x0, y1)]], z=0.0, mat=None,
                                            outdoor=any(w in r['name'].lower() for w in OUTDOOR_WORDS))
                break
            except Exception: pass
    return R


def _room_at(R, x, y):
    best = None
    for name, r in R.items():
        for poly in r['polys']:
            if _pip(x, y, poly):
                xs = [p[0] for p in poly]; ys = [p[1] for p in poly]; area = (max(xs) - min(xs)) * (max(ys) - min(ys))
                if best is None or area < best[1]: best = (name, area)
    return best[0] if best else None


def _interval_at_z(pts_u, pts_z, z):
    """u-interval where the (planar) polygon crosses height z, or None"""
    us = []; n = len(pts_u)
    for i in range(n):
        u1, z1, u2, z2 = pts_u[i], pts_z[i], pts_u[(i + 1) % n], pts_z[(i + 1) % n]
        if (z1 - z) * (z2 - z) < 0 or (z1 == z and z2 != z):
            t = (z - z1) / (z2 - z1); us.append(u1 + t * (u2 - u1))
        elif z1 == z and z2 == z: us += [u1, u2]
    if len(us) < 2: return None
    return min(us), max(us)


def _subtract(segs, a, b):
    out = []
    for s0, s1 in segs:
        if b <= s0 or a >= s1: out.append((s0, s1)); continue
        if a > s0: out.append((s0, a))
        if b < s1: out.append((b, s1))
    return out


# ------------------------------------------------------------------------------------------------ wall faces -> lines
def _wall_faces(dg, R, zs):
    """list of face records: dict(room, n(2d), d(2d), off, u0, u1, mat)"""
    F = []
    for o in bpy.data.objects:
        if o.hide_render or not _is_wall(o): continue
        V, P = _world_mesh(o, dg)
        for idx, mname in P:
            pts = [V[i] for i in idx]
            if len(pts) < 3: continue
            nrm = (pts[1] - pts[0]).cross(pts[2] - pts[0])
            k = 2
            while nrm.length < 1e-9 and k + 1 < len(pts):
                nrm = (pts[1] - pts[0]).cross(pts[k + 1] - pts[0]); k += 1
            if nrm.length < 1e-9: continue
            nrm.normalize()
            if abs(nrm.z) > 0.02: continue
            n2 = Vector((nrm.x, nrm.y)).normalized(); d2 = Vector((-n2.y, n2.x))
            off = n2.dot(Vector((pts[0].x, pts[0].y)))
            pu = [d2.dot(Vector((p.x, p.y))) for p in pts]; pz = [p.z for p in pts]
            ivs = [_interval_at_z(pu, pz, z) for z in zs]
            got = [j for j in ivs if j]
            if not got: continue
            um = (min(j[0] for j in got) + max(j[1] for j in got)) / 2; P2 = d2 * um + n2 * off + n2 * 0.05
            F.append(dict(n=n2, d=d2, off=off, ivs=ivs, mat=mname, probe=(P2.x, P2.y)))
    return F


def _union(iv):
    iv = sorted(iv); out = []
    for a, b in iv:
        if out and a <= out[-1][1] + 0.001: out[-1] = (out[-1][0], max(out[-1][1], b))
        else: out.append((a, b))
    return out


def _intersect(A, B):
    out = []
    for a0, a1 in A:
        for b0, b1 in B:
            lo, hi = max(a0, b0), min(a1, b1)
            if hi - lo > 0.001: out.append((lo, hi))
    return out


def _merge_lines(F, nz):
    """group coplanar faces (same normal, plane offset within 3 mm, same room and finish); the wall exists where the union of
    its faces covers BOTH sample heights (faces are triangulated, so each triangle alone covers only part of a height)"""
    groups = {}
    for f in F:
        groups.setdefault((round(f['n'].x, 2), round(f['n'].y, 2), f['room'], f['tiled']), []).append(f)
    lines = []
    for (nx, ny, room, tiled), fs in groups.items():
        fs.sort(key=lambda f: f['off'])
        clusters = []
        for f in fs:
            if clusters and f['off'] - clusters[-1][-1]['off'] <= 0.003: clusters[-1].append(f)
            else: clusters.append([f])
        for cl in clusters:
            per_z = [_union([f['ivs'][k] for f in cl if f['ivs'][k]]) for k in range(nz)]
            iv = per_z[0]
            for k in range(1, nz): iv = _intersect(iv, per_z[k])
            off = sum(f['off'] for f in cl) / len(cl)
            mats = sorted(set(f['mat'] for f in cl))
            for u0, u1 in iv:
                if u1 - u0 < 0.005: continue
                lines.append(dict(n=cl[0]['n'], d=cl[0]['d'], off=off, u0=u0, u1=u1, room=room, tiled=tiled, mat='/'.join(mats)))
    return lines


def _occlude(lines, all_lines, T=TIMBER['T']):
    """remove the parts of a wall line that are covered by thin wall-mesh solids:
    - a parallel face 1-80 mm in front of it (wallpaper panels, cladding): the board belongs on the front face instead;
    - a non-parallel face whose solid (up to 5 cm behind it) the board's strip would enter, e.g. the side wall's skirting
      running into the edge of a 26 mm wallpaper panel - it is trimmed to the panel face (and then mitres with the panel's board)."""
    for L in lines:
        segs = [(L['u0'], L['u1'])]
        for Q in all_lines:
            if Q is L: continue
            c = Q['n'].dot(L['n'])
            if c > 0.999:
                dz = Q['off'] - L['off']
                if 0.001 < dz < 0.08: segs = _subtract(segs, Q['u0'], Q['u1'])
                continue
            if abs(c) > 0.98: continue
            # strip footprint of L across its thickness, measured along Q's u
            qa = [Q['d'].dot(L['d'] * u + L['n'] * (L['off'] + dd)) for u in (L['u0'], L['u1']) for dd in (GAP_WALL, GAP_WALL + T)]
            if min(max(qa), Q['u1']) - max(min(qa), Q['u0']) < 0.001: continue
            # Q.n . p - Q.off along L:  s(u) = k*u + m ; solid where -0.05 < s < -0.0005  (behind Q)
            k = Q['n'].dot(L['d'])
            if abs(k) < 1e-6: continue
            ms = [Q['n'].dot(L['n'] * (L['off'] + dd)) - Q['off'] for dd in (GAP_WALL, GAP_WALL + T)]
            # the solid behind Q is only as deep as the nearest opposite face behind it (a 25 mm wallpaper panel's back
            # face lies on the plaster: its 'solid' is the panel, not 5 cm of wall)
            depth = 0.05
            for Q2 in all_lines:
                if Q2['n'].dot(Q['n']) > -0.999: continue
                t = Q['off'] + Q2['off']
                if not (0.001 < t < depth): continue
                um = (-(t / 2) - ms[0]) / k
                X = L['d'] * um + L['n'] * (L['off'] + GAP_WALL + T / 2)
                if Q2['u0'] - 0.01 <= Q2['d'].dot(X) <= Q2['u1'] + 0.01: depth = t
            lo_u, hi_u = [], []
            for m in ms:
                ua, ub = (-depth - m) / k, (-0.0005 - m) / k
                lo_u.append(min(ua, ub)); hi_u.append(max(ua, ub))
            a, b = min(lo_u), max(hi_u)
            # only Q faces whose u-range really contains this strip at the trimmed place
            segs = _subtract(segs, a, b)
        L['segs0'] = segs


# ------------------------------------------------------------------------------------------------ obstacles
def _root(o):
    while o.parent is not None: o = o.parent
    return o


def _blockers(dg, skip_names, floor_z=0.0):
    """visible meshes near the floor that could meet a board. Each is classified:
    - stop:    door / window / glazing parts, wall finishes and services, built-in joinery (joinery=True) -> the run is cut;
    - loose:   furniture, plants, curtains ... -> the run continues and the piece is pushed off the wall (see _push_loose);
    - ignored: rugs, and thresholds / sills that are flush with the floor (a board may sit on them)."""
    B = []
    for inst in dg.object_instances:
        ob = inst.object
        if ob.type != 'MESH': continue
        orig = ob.original
        nm = orig.name
        if nm in skip_names or _is_wall(orig) or nm.startswith('Floor') or nm == 'Ceilings': continue
        if nm.startswith(PKG) and 'architrave' not in nm: continue
        if orig.hide_render: continue
        low = nm.lower()
        if any(w in low for w in NON_BLOCKERS): continue
        M = inst.matrix_world.copy()
        bb = [M @ Vector(c) for c in ob.bound_box]
        lo = Vector((min(v.x for v in bb), min(v.y for v in bb), min(v.z for v in bb)))
        hi = Vector((max(v.x for v in bb), max(v.y for v in bb), max(v.z for v in bb)))
        if lo.z > 0.2: continue
        own = low.split(' – ', 1)[1] if ' – ' in low else low          # judge by the object's own name, not its room prefix
        floor_level = any(w in own for w in FLOOR_LEVEL)
        joinery = any(w in own for w in JOINERY_WORDS)
        stop = joinery or _v5(nm).startswith(STOP_PREFIX) or any(w in own for w in STOP_WORDS) or inst.is_instance
        B.append(dict(name=nm, lo=lo, hi=hi, ob=ob, M=M, verts=None, polys=None, joinery=joinery, stop=stop, floor_level=floor_level,
                      root=None if (stop or inst.is_instance) else _root(orig)))
        r = B[-1]['root']
        if r is not None and r is not orig and not _tag(r.name):     # parented to a structural empty: never move it
            B[-1]['stop'] = True; B[-1]['root'] = None
    return B


def _geom(b):
    """world vertices + polygons of a blocker (evaluated mesh of the instance)"""
    if b['verts'] is None:
        M = b['M']
        try:
            me = b['ob'].to_mesh()        # evaluated (modifiers, cloth, subdivision) - what renders
            b['verts'] = [M @ v.co for v in me.vertices]; b['polys'] = [tuple(p.vertices) for p in me.polygons]
            b['ob'].to_mesh_clear()
        except Exception:
            try:
                me = b['ob'].data
                b['verts'] = [M @ v.co for v in me.vertices]; b['polys'] = [tuple(p.vertices) for p in me.polygons]
            except Exception:
                b['verts'] = []; b['polys'] = []
    return b['verts'], b['polys']


def _clip(poly, planes):
    """Sutherland-Hodgman: keep the part of a polygon where f(p) >= 0 for every plane function f"""
    for f in planes:
        if not poly: return poly
        out = []; n = len(poly)
        for i in range(n):
            P, Q = poly[i], poly[(i + 1) % n]; fp, fq = f(P), f(Q)
            if fp >= 0: out.append(P)
            if (fp >= 0) != (fq >= 0):
                t = fp / (fp - fq); out.append(P + (Q - P) * t)
        poly = out
    return poly


def _cut_by_blockers(run, B, spec, hits):
    """subtract from run['segs'] the exact footprint (along the run) of every blocker polygon that enters the skirting volume"""
    n, d, off = run['n'], run['d'], run['off']
    H, T = spec['H'], spec['T']
    zlo, zhi = run['z0'] - 0.002, run['z0'] + H + 0.002
    dlo, dhi0 = -0.03, GAP_WALL + T + 0.003
    corners = [d * u + n * (off + dd) for u in (run['u0'] - 0.01, run['u1'] + 0.01) for dd in (dlo, JOINERY_REACH)]
    sx0, sx1 = min(c.x for c in corners), max(c.x for c in corners); sy0, sy1 = min(c.y for c in corners), max(c.y for c in corners)
    for b in B:
        if not b['stop']: continue
        lo, hi = b['lo'], b['hi']
        if b.get('floor_level') and hi.z <= run['z0'] + 0.0015: continue      # flush threshold / sill: the board sits on it
        if hi.x < sx0 or lo.x > sx1 or hi.y < sy0 or lo.y > sy1 or hi.z < zlo or lo.z > zhi: continue
        reach = JOINERY_REACH if b['joinery'] else dhi0
        V, P = _geom(b)
        dist = [n.x * v.x + n.y * v.y - off for v in V]
        planes = (lambda p: (n.x * p.x + n.y * p.y - off) - dlo, lambda p: reach - (n.x * p.x + n.y * p.y - off),
                  lambda p: p.z - zlo, lambda p: zhi - p.z)
        umin, umax = None, None
        for poly in P:
            ds = [dist[i] for i in poly]
            if max(ds) < dlo or min(ds) > reach: continue
            zs = [V[i].z for i in poly]
            if max(zs) < zlo or min(zs) > zhi: continue
            cp = _clip([V[i] for i in poly], planes)
            for q in cp:
                u = d.x * q.x + d.y * q.y
                umin = u if umin is None else min(umin, u); umax = u if umax is None else max(umax, u)
        if umin is None or umax < run['u0'] - 0.01 or umin > run['u1'] + 0.01: continue
        cl = CLEAR_JOINERY if b['joinery'] else CLEAR
        before = run['segs']; run['segs'] = _subtract(run['segs'], umin - cl, umax + cl)
        if run['segs'] != before: hits.setdefault(run['room'], set()).add(b['name'])


def _tag(name):
    import re
    m = re.search(r'#\d+(?!\d)', name)
    return m.group(0) if m else None


def _push_loose(pieces, B, report):
    """loose furniture whose geometry enters a board's volume is moved straight off that wall (whole furniture group: the
    root object and every other root carrying the same '#N' tag, e.g. a nightstand and its lamp), so the board runs on
    behind it. Anything that would need more than MAX_PUSH is treated as a stop instead (returns those blockers)."""
    import re
    need = {}     # group key -> {normal key: (normal, shift)}
    too_far = []
    for b in B:
        if b['stop'] or b['root'] is None: continue
        V, P = _geom(b)
        if not V: continue
        lo, hi = b['lo'], b['hi']
        for pc in pieces:
            n, d, off, H, T = pc['n'], pc['d'], pc['off'], pc['spec']['H'], pc['spec']['T']
            zlo, zhi = pc['z0'] - 0.002, pc['z0'] + H + 0.002
            if hi.z < zlo or lo.z > zhi: continue
            reach = GAP_WALL + T + 0.0015
            corners = [d * u + n * (off + dd) for u in (pc['a'], pc['b']) for dd in (-0.03, reach)]
            if hi.x < min(c.x for c in corners) or lo.x > max(c.x for c in corners) or hi.y < min(c.y for c in corners) or lo.y > max(c.y for c in corners): continue
            a, bb_ = pc['a'] - 0.002, pc['b'] + 0.002
            planes = (lambda p: (n.x * p.x + n.y * p.y - off) + 0.03, lambda p: reach - (n.x * p.x + n.y * p.y - off),
                      lambda p: p.z - zlo, lambda p: zhi - p.z,
                      lambda p: (d.x * p.x + d.y * p.y) - a, lambda p: bb_ - (d.x * p.x + d.y * p.y))
            dmin = None
            for poly in P:
                cp = _clip([V[i] for i in poly], planes)
                for q in cp:
                    dq = n.x * q.x + n.y * q.y - off
                    dmin = dq if dmin is None else min(dmin, dq)
            if dmin is None: continue
            shift = reach - dmin
            if shift > MAX_PUSH: too_far.append(b); break
            key = _tag(b['root'].name) or b['root'].name
            nk = (round(n.x, 2), round(n.y, 2))
            cur = need.setdefault(key, {}).get(nk)
            if cur is None or shift > cur[1]: need[key][nk] = (n.copy(), shift)
    if need:
        roots = [o for o in bpy.data.objects if o.parent is None]
        for key, per_n in need.items():
            delta = Vector((0.0, 0.0))
            for n, sh in per_n.values(): delta += n * sh
            members = [o for o in roots if (_tag(o.name) == key if key.startswith('#') else o.name == key)]
            for o in members:
                o.location.x += delta.x; o.location.y += delta.y
            report['moved'].append(dict(group=key, objects=sorted(o.name for o in members)[:6], delta_m=[round(delta.x, 4), round(delta.y, 4)],
                                        why='pushed off the wall so the skirting runs on behind it'))
            log('moved', key, 'by', round(delta.x, 4), round(delta.y, 4))
    return too_far


# ------------------------------------------------------------------------------------------------ joins / mitres
def _line_isect(p, r, q, s):
    den = r.x * s.y - r.y * s.x
    if abs(den) < 1e-9: return None
    t = ((q.x - p.x) * s.y - (q.y - p.y) * s.x) / den
    return p + r * t


def _compute_joins(pieces, tol=0.008):
    for pc in pieces: pc['join'] = [None, None]
    ends = []
    for i, pc in enumerate(pieces):
        for e, u in ((0, pc['a']), (1, pc['b'])):
            P = pc['d'] * u + pc['n'] * pc['off']; ends.append((i, e, P))
    for i, e, P in ends:
        pc = pieces[i]
        for j, f, Q in ends:
            if j == i or (P - Q).length > tol: continue
            qc = pieces[j]
            if abs(pc['d'].x * qc['d'].y - pc['d'].y * qc['d'].x) < 0.1: continue
            pc['join'][e] = j; break
    for pc in pieces:
        a, b = pc['a'] + GAP_WALL, pc['b'] - GAP_WALL     # square ends never touch the face they stop at
        pc['ub'] = [a, b]; pc['uf'] = [a, b]; pc['outer'] = [False, False]
        for e in (0, 1):
            j = pc['join'][e]
            if j is None: continue
            qc = pieces[j]
            ub = _line_isect(pc['n'] * (pc['off'] + GAP_WALL), pc['d'], qc['n'] * (qc['off'] + GAP_WALL), qc['d'])
            uf = _line_isect(pc['n'] * (pc['off'] + GAP_WALL + pc['T']), pc['d'], qc['n'] * (qc['off'] + GAP_WALL + qc['T']), qc['d'])
            if ub is None or uf is None: pc['join'][e] = None; continue
            ubu, ufu = pc['d'].dot(ub), pc['d'].dot(uf)
            uend = pc['a'] if e == 0 else pc['b']
            if abs(ubu - uend) > 0.05 or abs(ufu - uend) > 0.05: pc['join'][e] = None; continue
            pc['ub'][e] = ubu; pc['uf'][e] = ufu
            pc['outer'][e] = (ufu > ubu) if e == 1 else (ufu < ubu)


BLOCK_W = 0.020         # stop block at a lining-less arris: 20 mm wide, 6 mm proud of the board, 12 mm taller


def _has_partner(L, all_lines):
    """L is an opening reveal: across the opening (0.5 - 2.6 m) stands the opposite, equally room-less reveal"""
    Pm = L['d'] * ((L['u0'] + L['u1']) / 2) + L['n'] * L['off']
    for Q in all_lines:
        if Q is L or Q['room'] or Q['u1'] - Q['u0'] > 0.6 or Q['n'].dot(L['n']) > -0.99: continue
        dist = (Q['n'] * Q['off'] - Pm).dot(L['n'])
        if 0.5 < dist < 2.6 and Q['u0'] - 0.02 <= Q['d'].dot(Pm) <= Q['u1'] + 0.02: return True
    return False


def _arris_blocks(pieces, all_lines, B):
    """A run that ends square at the arris of an opening without a lining would show its end grain. There the board
    stops into a small stop block (20 mm wide, flush with the reveal), like a plinth block at a casing. Ends that stop
    at a lining, frame, architrave or joinery keep their plain square stop."""
    hard = [b for b in B if b['stop'] and not b.get('floor_level') and
            (b['joinery'] or any(w in b['name'].lower() for w in ('lining', 'frame', 'architrave', 'jamb', 'glass', 'glazing')))]
    for pc in pieces:
        pc['block'] = [False, False]
        for e in (0, 1):
            if pc['join'][e] is not None: continue
            u_end = pc['a'] if e == 0 else pc['b']
            P = pc['d'] * u_end + pc['n'] * pc['off']
            outward = pc['d'] * (-1.0 if e == 0 else 1.0)
            if any(b['lo'].x - 0.01 <= P.x <= b['hi'].x + 0.01 and b['lo'].y - 0.01 <= P.y <= b['hi'].y + 0.01 for b in hard): continue
            arris = False
            for Q in all_lines:
                if abs(Q['n'].dot(pc['n'])) > 0.1 or Q['n'].dot(outward) < 0.9: continue
                for uq, uo in ((Q['u0'], Q['u1']), (Q['u1'], Q['u0'])):
                    Pq = Q['d'] * uq + Q['n'] * Q['off']; Po = Q['d'] * uo + Q['n'] * Q['off']
                    # a real opening reveal: no room of its own in front, at least 6 cm deep (a wallpaper / cladding panel
                    # edge is only a few cm and keeps its square stop)
                    if (Pq - P).length <= 0.005 and (Po - P).dot(pc['n']) < -0.06 and not Q['room'] and _has_partner(Q, all_lines):
                        arris = True; break
                if arris: break
            if not arris or pc['b'] - pc['a'] < BLOCK_W + 0.03: continue
            pc['block'][e] = True
            if e == 0: pc['a'] += BLOCK_W
            else: pc['b'] -= BLOCK_W


# ------------------------------------------------------------------------------------------------ geometry
def _profile(spec, segs=None):
    """board section (distance from wall, height): square bottom, rounded top front arris of radius c"""
    H, T, c = spec['H'], spec['T'], spec['c']
    if segs is None: segs = 1 if spec['kind'] == 'stone' else 5      # stone: 3 mm chamfer; teak: rounded arris
    pts = [(0.0, 0.0), (T, 0.0)]
    for i in range(segs + 1):
        a = (math.pi / 2) * i / segs
        pts.append((T - c + c * math.cos(a), H - c + c * math.sin(a)))
    pts.append((0.0, H))
    return pts


_VOFF = {}


def _stone_voff(material, spec):
    """the board shows only a ~110 mm band of the floor's tile texture: pick the band whose mean colour is closest to the
    tile body (median colour of the texture) (a fixed band could land on a warm vein or a grout edge and read as another stone)"""
    key = material.name if material else None
    if key in _VOFF: return _VOFF[key]
    best = 0.11
    try:
        import numpy as np
        nt = material.node_tree
        im = next(n.image for n in nt.nodes if n.type == 'TEX_IMAGE' and n.image and n.outputs['Color'].links and
                  any(l.to_node.type in ('HUE_SAT', 'BSDF_PRINCIPLED', 'MIX') for l in n.outputs['Color'].links))
        mp = next((n for n in nt.nodes if n.type == 'MAPPING'), None)
        sv = mp.inputs['Scale'].default_value[1] if mp else 1.0
        w, h = im.size; px = np.empty(w * h * im.channels, dtype=np.float32); im.pixels.foreach_get(px)
        rows = px.reshape(h, w, im.channels)[:, :, :3].mean(1)          # mean colour per image row
        flat = px.reshape(-1, im.channels)[::97, :3]
        mean = np.median(flat, 0); band = max(1, int((spec['H'] + 0.012) * sv * h))   # median: the tile body, not the grout
        csum = np.vstack([np.zeros(3), np.cumsum(np.vstack([rows, rows[:band]]), 0)])
        means = (csum[band:band + h] - csum[:h]) / band                     # band means, wrapping
        i = int(np.argmin(((means - mean) ** 2).sum(1)))
        best = (i / h) / sv
    except Exception as e:
        log('stone band: default offset (%s)' % e)
    _VOFF[key] = best
    return best


def _build(name, pieces, spec, material):
    """one mesh per room: every piece is a closed extrusion of the profile between its two (mitred or square) end cuts,
    with 2 mm micro bevels on every visible edge, a world-length UV and a per-board random 'v8_var' (face attribute)."""
    import random
    rnd = random.Random(hash(name) & 0xffff)
    prof = _profile(spec); k = len(prof)
    out = bmesh.new()
    for pc in pieces:
        bm = bmesh.new()
        n, d, off, z0 = pc['n'], pc['d'], pc['off'], pc['z0']
        rings = []
        for e in (0, 1):
            ub, uf = pc['ub'][e], pc['uf'][e]
            ring = []
            for dd, zz in prof:
                u = ub + (uf - ub) * (dd / spec['T'])
                p2 = d * u + n * (off + GAP_WALL + dd)
                ring.append(bm.verts.new((p2.x, p2.y, z0 + zz)))
            rings.append(ring)
        A, Bv = rings
        for i in range(k):
            j = (i + 1) % k
            bm.faces.new((A[i], A[j], Bv[j], Bv[i]))
        bm.faces.new(A[::-1]); bm.faces.new(Bv)
        # stop blocks at lining-less arrises (see _arris_blocks)
        for e in (0, 1):
            if not pc.get('block', [False, False])[e]: continue
            u_in = pc['a'] if e == 0 else pc['b']
            u_out = u_in - BLOCK_W if e == 0 else u_in + BLOCK_W
            ua, ub_ = sorted((u_in, u_out))
            corners = []
            for uu in (ua, ub_):
                for dd in (0.0, spec['T'] + 0.008):
                    p2 = d * uu + n * (off + GAP_WALL + dd); corners.append((p2.x, p2.y))
            zt = z0 + spec['H'] + 0.015          # block 20 W x 115 H, 8 mm proud of the board
            vb = [bm.verts.new((x, y, z0)) for x, y in corners]; vt = [bm.verts.new((x, y, zt)) for x, y in corners]
            order = (0, 1, 3, 2)
            bm.faces.new([vb[i] for i in order]); bm.faces.new([vt[i] for i in order[::-1]])
            for k in range(4):
                i, j = order[k], order[(k + 1) % 4]
                bm.faces.new((vb[i], vb[j], vt[j], vt[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        # micro bevel: every edge not lying in the wall-side plane or on the floor
        edges = []
        for ed in bm.edges:
            mids = [(n.dot(Vector((v.co.x, v.co.y))) - off - GAP_WALL, v.co.z - z0) for v in ed.verts]
            if all(abs(m[0]) < 1e-4 for m in mids) or all(abs(m[1]) < 1e-4 for m in mids): continue
            if len(ed.link_faces) == 2 and ed.calc_face_angle(0) > 0.6: edges.append(ed)
        if edges:
            bmesh.ops.bevel(bm, geom=edges, offset=0.002, segments=3, profile=0.5, affect='EDGES', clamp_overlap=True)
        var = rnd.random()
        uoff = rnd.random() * 2.0
        voff = (_stone_voff(material, spec) if spec['kind'] == 'stone' else rnd.random() * 0.8)
        me_t = bpy.data.meshes.new('tmp'); bm.to_mesh(me_t); bm.free()
        nf0 = len(out.faces); out.from_mesh(me_t); bpy.data.meshes.remove(me_t)
        lay = out.faces.layers.float.get('v8_var') or out.faces.layers.float.new('v8_var')
        uvl = out.loops.layers.uv.get('UVMap') or out.loops.layers.uv.new('UVMap')
        out.faces.ensure_lookup_table()
        for f in out.faces[nf0:]:
            f[lay] = var
            for l in f.loops:
                co = l.vert.co
                # length along the board x height (+ distance from the wall on the top), each board on its own patch of veneer
                along = d.x * co.x + d.y * co.y
                across = (co.z - z0) + max(0.0, (n.x * co.x + n.y * co.y) - off - GAP_WALL) * (1.0 if abs(f.normal.z) > 0.5 else 0.0)
                # the veneer's grain runs along the image's U axis (measured: texel change 0.0097 along U vs 0.0208 along V),
                # so the board length goes on U for timber and stone alike: grain along the run
                l[uvl].uv = (along + uoff, across + voff)
    for f in out.faces: f.smooth = True
    me = bpy.data.meshes.new(name); out.to_mesh(me); out.free()
    try: me.set_sharpness_by_angle(angle=math.radians(40))
    except Exception: pass
    if material: me.materials.append(material)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    o['v8_pkg'] = 'skirting'
    return o


def _vary(src, name, value=(0.88, 1.06), hue=0.012, rough=None, uv=True):
    """copy of a material whose base colour is varied per board by the face attribute 'v8_var' (value and slight hue),
    optionally re-tuned in roughness (satin). uv=True maps its textures by the board's own UVs (length x height) instead
    of object / generated coordinates, which on a vertical board would smear one texel row along the whole run."""
    m = bpy.data.materials.get(name)
    if m: return m
    m = src.copy(); m.name = name
    nt = m.node_tree; p = next((x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED'), None)
    if p is None: return m
    if uv:
        for tc in [x for x in nt.nodes if x.type == 'TEX_COORD']:
            for ln in list(tc.outputs['Object'].links) + list(tc.outputs['Generated'].links):
                nt.links.new(tc.outputs['UV'], ln.to_socket)
    bc = p.inputs['Base Color']
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_type = 'GEOMETRY'; at.attribute_name = 'v8_var'
    hs = nt.nodes.new('ShaderNodeHueSaturation')
    mv = nt.nodes.new('ShaderNodeMapRange'); mv.inputs['To Min'].default_value = value[0]; mv.inputs['To Max'].default_value = value[1]
    mh = nt.nodes.new('ShaderNodeMapRange'); mh.inputs['To Min'].default_value = 0.5 - hue; mh.inputs['To Max'].default_value = 0.5 + hue
    nt.links.new(at.outputs['Fac'], mv.inputs['Value']); nt.links.new(at.outputs['Fac'], mh.inputs['Value'])
    nt.links.new(mv.outputs['Result'], hs.inputs['Value']); nt.links.new(mh.outputs['Result'], hs.inputs['Hue'])
    if bc.links:
        nt.links.new(bc.links[0].from_socket, hs.inputs['Color'])
    else:
        hs.inputs['Color'].default_value = bc.default_value
    nt.links.new(hs.outputs['Color'], bc)
    if rough is not None:
        r = p.inputs['Roughness']
        if r.links:
            mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = rough[0]; mr.inputs['To Max'].default_value = rough[1]
            nt.links.new(r.links[0].from_socket, mr.inputs['Value']); src_r = mr.outputs['Result']
        else:
            vv = nt.nodes.new('ShaderNodeValue'); vv.outputs[0].default_value = sum(rough) / 2; src_r = vv.outputs[0]
        # per-board roughness jitter (+-8 %) from the same per-board random as the colour
        mj = nt.nodes.new('ShaderNodeMapRange'); mj.inputs['To Min'].default_value = 0.92; mj.inputs['To Max'].default_value = 1.08
        nt.links.new(at.outputs['Fac'], mj.inputs['Value'])
        mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'
        nt.links.new(src_r, mul.inputs[0]); nt.links.new(mj.outputs['Result'], mul.inputs[1]); nt.links.new(mul.outputs[0], r)
    return m


def _timber_material():
    """old teak (#8a5a30-#6b4423), satin, board-to-board variation; built from the scene's teak veneer so it matches the
    master-suite skirting and the door joinery"""
    m = bpy.data.materials.get(PKG + ' teak')
    if m: return m
    for nm in ('Master teak', 'Door teak', 'Kitchen teak'):
        src = bpy.data.materials.get(nm)
        if src:
            m = _vary(src, PKG + ' teak', value=(0.92, 1.05), hue=0.015, rough=(0.36, 0.52))
            # old teak ~#7a4f2c with ~17 % less red saturation: measured albedo #825a3d h25 s0.53 (emission-albedo render)
            for nd in m.node_tree.nodes:
                if nd.type == 'MIX' and getattr(nd, 'blend_type', '') == 'MULTIPLY':
                    b = next((sk for sk in nd.inputs if sk.name == 'B' and sk.enabled and not sk.links and hasattr(sk.default_value, '__len__') and len(sk.default_value) == 4), None)
                    if b is not None: b.default_value = (0.46, 0.38, 0.42, 1.0)
                if nd.type == 'HUE_SAT' and not nd.inputs['Value'].links: nd.inputs['Saturation'].default_value = 0.55
            return m
    m = bpy.data.materials.new(PKG + ' teak'); m.use_nodes = True
    nt = m.node_tree; p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    p.inputs['Roughness'].default_value = 0.45
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.0, 1.0, 40.0)
    w = nt.nodes.new('ShaderNodeTexWave'); w.inputs['Scale'].default_value = 3.0; w.inputs['Distortion'].default_value = 6.0
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (0.11, 0.055, 0.022, 1); cr.color_ramp.elements[1].color = (0.25, 0.10, 0.03, 1)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], w.inputs['Vector'])
    nt.links.new(w.outputs['Fac'], cr.inputs['Fac']); nt.links.new(cr.outputs['Color'], p.inputs['Base Color'])
    return m


def _image_value(mat):
    """mean sRGB value of the material's diffuse image (sparse sample), or None"""
    try:
        im = next(n.image for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image and 'diff' in n.image.name.lower())
        px = im.pixels[:]; ch = im.channels; step = max(1, len(px) // ch // 4000) * ch
        vals = [max(px[i], px[i + 1], px[i + 2]) for i in range(0, len(px) - ch, step)]
        lin = sum(vals) / len(vals)
        return lin ** (1 / 2.2) if lin > 0 else 0.0
    except Exception:
        return None


def _stone_material(floor_mat):
    """the room's own floor material cut as a 100 x 12 mm honed skirting, gentle per-piece variation. Albedo stays the
    floor's true albedo (STYLE.md: no pre-compensation); the only change is the honed finish: matte (roughness 0.60-0.72
    instead of the floor's polish) and, for a dark polished stone (granite / kota), the honed face's lighter tone (x1.25,
    within half a step of the tile's albedo)."""
    if floor_mat is None: return None
    m = _vary(floor_mat, PKG + ' ' + floor_mat.name, value=(0.97, 1.02), hue=0.003, rough=(0.45, 0.55))
    p = next((x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'), None)
    if p is not None:   # honed: no metal, no clear coat, plain dielectric
        for nm_, v_ in (('Metallic', 0.0), ('Coat Weight', 0.0), ('Specular IOR Level', 0.5)):
            sk = p.inputs.get(nm_)
            if sk is not None:
                for ln in list(sk.links): m.node_tree.links.remove(ln)
                sk.default_value = v_
    return m


# ------------------------------------------------------------------------------------------------ entrance door: lining + architrave
ARCH_W, ARCH_T = 0.070, 0.020


def _entrance_doors(R, report):
    """The main entrance door ('Door * – outside') has its leaf proud of the wall face and no architrave, so a board would
    run into the leaf. Set the leaf (and its hinges / hardware) back inside the lining, and add a 70 x 20 mm architrave,
    mitred at the head, on both faces; the skirting then stops square against the architrave foot."""
    made = []
    for door in [o for o in bpy.data.objects if _v5(o.name).startswith('Door ') and o.name.endswith('– outside') and o.type in ('EMPTY', 'MESH')]:
        kids = list(door.children)
        lining = next((k for k in kids if k.name.endswith(' lining') and k.type == 'MESH'), None)
        leaf = next((k for k in kids if k.name.endswith(' leaf') and k.type == 'MESH'), None)
        if lining is None or leaf is None: continue
        def bbox(o):
            b = [o.matrix_world @ Vector(c) for c in o.bound_box]
            return Vector([min(v[i] for v in b) for i in range(3)]), Vector([max(v[i] for v in b) for i in range(3)])
        llo, lhi = bbox(lining); flo, fhi = bbox(leaf)
        ax = 0 if (lhi.x - llo.x) < (lhi.y - llo.y) else 1          # wall-normal axis
        ua = 1 - ax
        L0, L1 = llo[ax], lhi[ax]
        shift = 0.0
        if flo[ax] < L0 - 1e-4: shift = (L0 - flo[ax]) + 0.004
        elif fhi[ax] > L1 + 1e-4: shift = (L1 - fhi[ax]) - 0.004
        if abs(shift) > 1e-5 and abs(shift) < 0.08:
            movers = [k for k in kids if k is not lining and not k.name.endswith(' threshold')]
            for k in movers:
                mw = k.matrix_world.copy(); mw.translation[ax] += shift; k.matrix_world = mw
            report['moved'].append(dict(group=door.name, objects=sorted(k.name for k in movers), delta_m=[round(shift, 4) if ax == 0 else 0.0, round(shift, 4) if ax == 1 else 0.0],
                                        why='door leaf set back inside its lining (it stood proud of the wall face)'))
            log('entrance leaf moved into lining by', round(shift, 4))
        mat = _architrave_material(lining.data.materials[0] if lining.data.materials else None)
        u0, u1, h = llo[ua], lhi[ua], lhi.z
        for face, sgn in ((L0, -1), (L1, 1)):
            c = Vector((0.0, 0.0, 0.0)); c[ax] = face + sgn * 0.2; c[ua] = (u0 + u1) / 2
            rn = _room_at(R, c.x, c.y)
            # foot of the architrave: the finished floor / landing under that face (ray cast), else the lining's foot
            zf = R[rn]['z'] if rn else llo.z
            if not rn:      # outside (no room floor): the highest floor mesh (landing / slab) under both legs
                o2 = Vector(c); o2[ax] = face + sgn * 0.035
                zs = []
                for du in (u0 - 0.035, u1 + 0.035):
                    o2[ua] = du
                    z = _floor_z_at(o2.x, o2.y)
                    if z is not None: zs.append(z)
                if zs: zf = min(zs)
            nm = f'{PKG} {rn or "outside"} – entrance architrave'
            made.append(_build_architrave(nm, ax, face, sgn, u0, u1, h, mat, zf))
            report['created'].append(made[-1].name)
    return made


def _architrave_material(src):
    """the lining's own timber, minus its per-vertex colour-attribute tint (the architrave mesh has no such attribute and
    would render black)"""
    if src is None: return None
    nm = PKG + ' ' + src.name
    m = bpy.data.materials.get(nm)
    if m: return m
    m = src.copy(); m.name = nm
    nt = m.node_tree
    for nd in list(nt.nodes):
        if nd.type == 'ATTRIBUTE':
            for ln in list(nd.outputs['Color'].links) + list(nd.outputs['Fac'].links):
                to = ln.to_node
                if to.type == 'MIX':          # Mix(A = timber, B = attribute): pass the timber straight through
                    a = next((sk for sk in to.inputs if sk.name == 'A' and sk.enabled and sk.links), None)
                    out = next((sk for sk in to.outputs if sk.enabled and sk.links), None)
                    if a and out:
                        src_sock = a.links[0].from_socket
                        for l2 in list(out.links): nt.links.new(src_sock, l2.to_socket)
                nt.links.remove(ln)
    if src.name == 'Door teak antique':
        # coordinator r6: move to the shared old-teak albedo (~#7a4e2c). Measured (emission-albedo pass, lit half of the
        # architrave face) #4f2f1d -> linear gain (2.49, 2.68, 2.05) on the base colour.
        p = next((x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED'), None)
        bc = p.inputs['Base Color'] if p is not None else None
        if bc is not None:
            g = nt.nodes.new('ShaderNodeVectorMath'); g.operation = 'MULTIPLY'; g.name = g.label = 'v8 old-teak gain'
            g.inputs[1].default_value = (2.49, 2.68, 2.05)
            if bc.links:
                nt.links.new(bc.links[0].from_socket, g.inputs[0])
            else:
                g.inputs[0].default_value = tuple(bc.default_value[:3])
            nt.links.new(g.outputs['Vector'], bc)
    return m


_FLOOR_BVH = []


def _floor_z_at(x, y):
    """top of the highest 'Floor*' mesh (rooms, landing, slab) at (x, y) below 0.3 m, or None"""
    from mathutils.bvhtree import BVHTree
    if not _FLOOR_BVH:
        dg = bpy.context.evaluated_depsgraph_get()
        for o in bpy.data.objects:
            if o.type == 'MESH' and (o.name == 'Floor' or o.name.startswith('Floor ')) and 'lamp' not in o.name.lower():
                V, P = _world_mesh(o, dg)
                if P: _FLOOR_BVH.append(BVHTree.FromPolygons(V, [p for p, _ in P]))
    best = None
    for t in _FLOOR_BVH:
        hit = t.ray_cast(Vector((x, y, 0.3)), Vector((0, 0, -1)), 1.0)
        if hit[0] is not None and (best is None or hit[0].z > best): best = hit[0].z
    return best


def _build_architrave(name, ax, face, sgn, u0, u1, h, mat, zf=0.0):
    """three mitred members (two legs, head), each a 20 mm extrusion of its face outline, with 2 mm arrises"""
    W, T = ARCH_W, ARCH_T
    zf += LIFT
    outlines = [[(u0 - W, zf), (u0, zf), (u0, h), (u0 - W, h + W)],                # leg at u0
                [(u1, zf), (u1 + W, zf), (u1 + W, h + W), (u1, h)],                # leg at u1
                [(u0, h), (u1, h), (u1 + W, h + W), (u0 - W, h + W)]]              # head
    out = bmesh.new()
    for ol in outlines:
        bm = bmesh.new()
        def P(u, z, t):
            v = [0.0, 0.0, z]; v[ax] = face + sgn * (GAP_WALL + t); v[1 - ax] = u
            return bm.verts.new(v)
        A = [P(u, z, 0.0) for u, z in ol]; Bv = [P(u, z, T) for u, z in ol]
        bm.faces.new(A); bm.faces.new(Bv[::-1])
        for i in range(4):
            j = (i + 1) % 4; bm.faces.new((A[i], Bv[i], Bv[j], A[j]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        edges = [e for e in bm.edges if not all(abs(v.co[ax] - (face + sgn * GAP_WALL)) < 1e-5 for v in e.verts)
                 and not all(abs(v.co.z - zf) < 1e-5 for v in e.verts)]
        bmesh.ops.bevel(bm, geom=edges, offset=0.002, segments=2, profile=0.5, affect='EDGES', clamp_overlap=True)
        me_t = bpy.data.meshes.new('tmp'); bm.to_mesh(me_t); bm.free(); out.from_mesh(me_t); bpy.data.meshes.remove(me_t)
    uvl = out.loops.layers.uv.new('UVMap')
    for f in out.faces:
        for l in f.loops:
            co = l.vert.co
            head = f.calc_center_median().z > h - 0.001
            l[uvl].uv = (co[1 - ax], co.z) if head else (co.z, co[1 - ax] + co[ax])   # grain along each member
    me = bpy.data.meshes.new(name); out.to_mesh(me); out.free()
    if mat: me.materials.append(mat)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o['v8_pkg'] = 'skirting'
    return o


# ------------------------------------------------------------------------------------------------ audit #10: existing skirting across doorways
def _components(bm):
    """list of vertex-index sets, one per connected (loose) part"""
    seen = set(); comps = []
    for v in bm.verts:
        if v.index in seen: continue
        stack = [v]; comp = set()
        while stack:
            x = stack.pop()
            if x.index in comp: continue
            comp.add(x.index)
            for e in x.link_edges:
                y = e.other_vert(x)
                if y.index not in comp: stack.append(y)
        seen |= comp; comps.append(comp)
    return comps


def _fix_existing_across_doors(report):
    """cut every loose part of an existing (non-v8) skirting mesh back to the door lining / threshold it runs across"""
    bpy.context.view_layer.update()
    doors = []
    for o in bpy.data.objects:
        if o.type == 'MESH' and _v5(o.name).startswith('Door ') and (o.name.endswith(' lining') or o.name.endswith(' threshold')):
            bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
            doors.append((o.name.rsplit(' ', 1)[0], min(v.x for v in bb), min(v.y for v in bb), max(v.x for v in bb), max(v.y for v in bb)))
    for o in list(bpy.data.objects):
        if o.type != 'MESH' or 'skirting' not in o.name.lower() or o.name.startswith(PKG): continue
        Mw = o.matrix_world; Mi = Mw.inverted()
        src = bmesh.new(); src.from_mesh(o.data); src.verts.ensure_lookup_table()
        out = bmesh.new(); changed = False
        for comp in _components(src):
            part = src.copy(); part.verts.ensure_lookup_table()
            bmesh.ops.delete(part, geom=[v for v in part.verts if v.index not in comp], context='VERTS')
            ws = [Mw @ v.co for v in part.verts]
            x0, y0, x1, y1 = min(w.x for w in ws), min(w.y for w in ws), max(w.x for w in ws), max(w.y for w in ws)
            ax = 0 if (x1 - x0) >= (y1 - y0) else 1
            cuts = []
            if min(w.z for w in ws) < 0.15:
                for dn, dx0, dy0, dx1, dy1 in doors:
                    if dx1 < x0 - 0.005 or dx0 > x1 + 0.005 or dy1 < y0 - 0.005 or dy0 > y1 + 0.005: continue
                    a, b = (dx0, dx1) if ax == 0 else (dy0, dy1)
                    lo, hi = (x0, x1) if ax == 0 else (y0, y1)
                    a, b = max(a, lo), min(b, hi)
                    if b - a < 0.3: continue            # only a real opening crossed by this part
                    if cuts and a <= cuts[-1][1] and cuts[-1][2] == dn: continue
                    cuts.append((a, b, dn))
            axis = Vector((1, 0, 0)) if ax == 0 else Vector((0, 1, 0))
            for a, b, dn in cuts:
                keep = []
                for plane, side in ((a, -1), (b, 1)):
                    c = part.copy()
                    co = Mi @ (axis * plane); no = (Mi.to_3x3() @ axis).normalized()
                    res = bmesh.ops.bisect_plane(c, geom=c.verts[:] + c.edges[:] + c.faces[:], plane_co=co, plane_no=no,
                                                 clear_outer=(side < 0), clear_inner=(side > 0))
                    cut_edges = [e for e in res['geom_cut'] if isinstance(e, bmesh.types.BMEdge)]
                    if cut_edges: bmesh.ops.holes_fill(c, edges=cut_edges, sides=0)
                    if c.verts:
                        us = [(Mw @ v.co) @ axis for v in c.verts]
                        if max(us) - min(us) >= 0.02: keep.append(c); continue
                    c.free()
                part.free(); part = bmesh.new()
                for c in keep:
                    me_t = bpy.data.meshes.new('tmp'); c.to_mesh(me_t); c.free(); part.from_mesh(me_t); bpy.data.meshes.remove(me_t)
                changed = True
                report['modified'].append(dict(name=o.name, change='removed the part crossing the doorway', door=dn,
                                               axis='xy'[ax], span=[round(a, 3), round(b, 3)]))
                log('cut existing', o.name, 'across', dn, 'span', round(a, 3), round(b, 3))
            me_t = bpy.data.meshes.new('tmp'); part.to_mesh(me_t); part.free(); out.from_mesh(me_t); bpy.data.meshes.remove(me_t)
        src.free()
        if changed: out.to_mesh(o.data); o.data.update()
        out.free()


def _flush_thresholds(R, specs, report):
    """a door threshold between two timber rooms stands 4 mm proud in teak and reads as a stray strip across the floor:
    set it flush with the finished floor (still exactly the lining's width and depth)"""
    for o in bpy.data.objects:
        nm = _v5(o.name)
        if o.type != 'MESH' or not nm.startswith('Door ') or not nm.endswith(' threshold'): continue
        body = nm[5:-10]
        rooms = [rn for rn in R if rn in body or rn.replace('Bedroom ', 'Bed ') in body.split(' – ')]
        if len(rooms) < 2 or any(specs.get(rn) is not TIMBER for rn in rooms): continue
        zt = max((o.matrix_world @ v.co).z for v in o.data.vertices)
        zf = max(R[rn]['z'] for rn in rooms)
        dz = zt - zf
        if dz <= 0.0005: continue
        mw = o.matrix_world.copy(); mw.translation.z -= dz; o.matrix_world = mw
        report['modified'].append(dict(name=o.name, change='set flush with the floor (was %.1f mm proud)' % (dz * 1000)))


def _same_floor_thresholds(R, report):
    """a door threshold between two rooms on the SAME floor material (Utility / Wet Kitchen, both kota) is laid in that
    floor material, flush with the floor, still exactly the lining's width and depth"""
    for o in bpy.data.objects:
        nm = _v5(o.name)
        if o.type != 'MESH' or not nm.startswith('Door ') or not nm.endswith(' threshold'): continue
        body = nm[5:-10]
        rooms = [rn for rn in R if rn in body.split(' – ')]
        mats = {R[rn]['mat'].name if R[rn]['mat'] else None for rn in rooms}
        if len(rooms) < 2 or len(mats) != 1 or None in mats: continue
        fm = R[rooms[0]]['mat']; old = [m.name for m in o.data.materials if m]
        if old != [fm.name]:
            o.data.materials.clear(); o.data.materials.append(fm)
            report['modified'].append(dict(name=o.name, change='material %s -> %s (floor of %s)' % ('/'.join(old), fm.name, ' and '.join(rooms))))
        zt = max((o.matrix_world @ v.co).z for v in o.data.vertices); dz = zt - max(R[rn]['z'] for rn in rooms)
        if dz > 0.0005:
            mw = o.matrix_world.copy(); mw.translation.z -= dz; o.matrix_world = mw
            report['modified'].append(dict(name=o.name, change='set flush with the floor (was %.1f mm proud)' % (dz * 1000)))


def _door_line_thresholds(R, specs, report):
    """a door between a timber room and a wet room (bath / powder) that swings INTO the wet room has its door line on the
    wet-side face of the lining (where the hinges are): the timber floor runs through the lining to that line and the
    wet room's stone starts there. Such a threshold is laid in the timber room's own floor material, in that floor's
    own mapping (continuous grain), flush with the floor - no cream stone patch on the timber side of the door."""
    for o in bpy.data.objects:
        nm = _v5(o.name)
        if o.type != 'MESH' or not nm.startswith('Door ') or not nm.endswith(' threshold'): continue
        body = nm[5:-10]
        short = lambda rn: rn.replace('Bedroom ', 'Bed ').replace('Bathroom ', 'Bath ')
        rooms = [rn for rn in R if rn in body.split(' – ') or short(rn) in body.split(' – ')]
        timber = [rn for rn in rooms if specs.get(rn) is TIMBER]; wet = [rn for rn in rooms if specs.get(rn) is STONE]
        if len(timber) != 1 or len(wet) != 1: continue
        hinges = [h for h in bpy.data.objects if h.name.startswith(o.name[:-len('threshold')] + 'hinge')]
        F = bpy.data.objects.get('Floor ' + timber[0]); fm = R[timber[0]]['mat']
        if not hinges or F is None or fm is None: continue
        W = [o.matrix_world @ v.co for v in o.data.vertices]
        lo = Vector([min(v[i] for v in W) for i in range(3)]); hi = Vector([max(v[i] for v in W) for i in range(3)])
        ax = 0 if hi.x - lo.x < hi.y - lo.y else 1                     # lining depth axis
        hc = sum((h.matrix_world @ (sum((Vector(c) for c in h.bound_box), Vector()) / 8))[ax] for h in hinges) / len(hinges)
        mid = [(lo[i] + hi[i]) / 2 for i in range(2)]
        def side_room(c):
            q = list(mid); q[ax] = c; return _room_at(R, q[0], q[1])
        wet_face = lo[ax] if abs(hc - lo[ax]) < abs(hc - hi[ax]) else hi[ax]
        out = wet_face + (-0.05 if wet_face == lo[ax] else 0.05)
        if abs(hc - wet_face) > 0.02 or side_room(out) != wet[0]: continue   # hinges not on the wet-side face
        Finv = F.matrix_world.inverted(); zf = R[timber[0]]['z']; zt = max(v.z for v in W)
        me = o.data.copy(); me.name = o.data.name + ' (timber)'
        for v, w in zip(me.vertices, W):
            v.co = Finv @ Vector((w.x, w.y, w.z - (zt - zf)))
        me.materials.clear(); me.materials.append(fm)
        old = [m.name for m in o.data.materials if m]
        o.data = me; o.matrix_world = F.matrix_world.copy()
        report['modified'].append(dict(name=o.name, change='door swings into %s (hinges on its lining face): laid in %s (%s floor, its own mapping), flush; was %s %.1f mm proud' % (wet[0], fm.name, timber[0], '/'.join(old), (zt - zf) * 1000)))


def _rematerial_thresholds(R, specs, report):
    """a stand-alone threshold slab between a timber room and a stone room takes the stone room's floor material, so the
    floor change reads as one stone (not a third, unrelated cream stone)"""
    for o in bpy.data.objects:
        if o.type != 'MESH' or not _v5(o.name).startswith('Threshold '): continue
        stone_rooms = [rn for rn in R if rn in o.name and specs.get(rn) is STONE and R[rn]['mat'] is not None]
        if not stone_rooms: continue
        fm = R[stone_rooms[0]]['mat']
        old = [m.name for m in o.data.materials if m]
        if old == [fm.name]: continue
        o.data.materials.clear(); o.data.materials.append(fm)
        report['modified'].append(dict(name=o.name, change='material %s -> %s (floor of %s)' % ('/'.join(old), fm.name, stone_rooms[0])))
        log('threshold', o.name, '->', fm.name)


# ------------------------------------------------------------------------------------------------ main
def _v5(name):
    """v8_wallfix (first in the shipped chain) rebuilds changed openings as 'v8_wallfix <v5 name>': match by the v5 name"""
    return name[len('v8_wallfix '):] if name.startswith('v8_wallfix ') else name


WALL_MAT_WORDS = ('plaster', 'limewash', 'wallpaper', 'paint')
STRUCT_WORDS = ('column', 'pier', 'stub', 'nib', 'rcc')
NOT_WALL_WORDS = ('door', 'window', 'vent', 'sliding', 'lining', 'architrave', 'frame', 'run', 'panel', 'headboard', 'skirting',
                  'grille', 'bench', 'curtain', 'sheer', 'rug', 'runner')


def _is_wall(o):
    """the master 'Walls*' meshes, plus storey-high plastered solids that v8_wallfix adds (piers, columns, stubs, nibs,
    alcove walls, partitions): their faces get skirting like any wall and they are never pushed or cut around"""
    if o.type != 'MESH': return False
    if o.name.startswith('Walls'): return True
    if not o.name.startswith('v8_wallfix '): return False
    low = o.name.lower()
    # a structural solid keeps its wall status even when its name mentions a neighbour, e.g. 'v8_wallfix M6/M3z 250 RCC
    # column beside the bed2 door' (the word filter used to drop it, so the column got no skirting)
    if any(w in low for w in NOT_WALL_WORDS) and not any(w in low for w in STRUCT_WORDS): return False
    if not any(m and any(w in m.name.lower() for w in WALL_MAT_WORDS) for m in o.data.materials): return False
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return min(v.z for v in bb) <= 0.03 and max(v.z for v in bb) >= 2.4


def _wall_bvhs(dg):
    """BVH (world space) of every wall solid: v8_wallfix piers / columns / stubs overlap the master walls, so a master
    wall face can lie inside one of them"""
    from mathutils.bvhtree import BVHTree
    out = []
    for o in bpy.data.objects:
        if o.hide_render or not _is_wall(o): continue
        V, P = _world_mesh(o, dg)
        if P: out.append(BVHTree.FromPolygons(V, [p for p, _ in P]))
    return out


def _outside_solids(WB, L, a, b, z, step=0.02, probe=0.015):
    """split [a, b] of line L into the parts whose air in front of the face (probe m out) is not inside a wall solid"""
    if not WB or b - a < 1e-4: return [(a, b)]
    n3 = Vector((L['n'].x, L['n'].y, 0.0))
    def inside(u):
        p = L['d'] * u + L['n'] * (L['off'] + probe); P = Vector((p.x, p.y, z))
        for bvh in WB:
            loc, nrm, _i, dist = bvh.find_nearest(P, 0.5)
            if loc is not None and dist > 1e-5 and (P - loc).dot(nrm) < 0 and dist < 0.45: return True
        return False
    k = max(2, int((b - a) / step) + 1)
    us = [a + (b - a) * i / (k - 1) for i in range(k)]
    out = []; cur = None
    for i, u in enumerate(us):
        if not inside(min(max(u, a + 0.003), b - 0.003)):
            if cur is None: cur = u if i == 0 else (us[i - 1] + u) / 2
        elif cur is not None:
            out.append((cur, (us[i - 1] + u) / 2)); cur = None
    if cur is not None: out.append((cur, b))
    return out


def _safe(report, label, fn, *a, **k):
    """run one optional step; a failure is logged in the report and never stops the chain"""
    try:
        return fn(*a, **k)
    except Exception as e:
        import traceback
        report.setdefault('errors', []).append(dict(step=label, error=repr(e), trace=traceback.format_exc()[-1500:]))
        log('step failed (continuing):', label, repr(e))
        return None


def apply(report_path=None):
    """defensive entry point: runs in one chain with every package, so it never raises. Whatever went wrong is in
    report['errors']; any skirting built before a failure stays in the scene."""
    report = dict(package=PKG, created=[], removed=[], moved=[], modified=[], skipped_rooms={}, length_m={}, pieces={}, stops={})
    try:
        _apply(report)
    except Exception as e:
        import traceback
        report.setdefault('errors', []).append(dict(step='apply', error=repr(e), trace=traceback.format_exc()[-3000:]))
        log('v8_skirting failed (scene left as far as it got):', repr(e))
    report['total_length_m'] = round(sum(report['length_m'].values()), 2)
    if report_path:
        try: json.dump(report, open(report_path, 'w'), indent=1, ensure_ascii=False)
        except Exception as e: log('report not written:', repr(e))
    return report


def _apply(report):
    # idempotent: drop skirting from an earlier run of this package
    for o in list(bpy.data.objects):
        if o.name.startswith(PKG + ' '):
            report['removed'].append(o.name); bpy.data.objects.remove(o, do_unlink=True)
    _safe(report, 'fix existing skirting across doors', _fix_existing_across_doors, report)
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    R = _rooms(dg)
    # rooms that already have skirting from earlier mods
    existing = {}
    for o in bpy.data.objects:
        if o.type == 'MESH' and any(w in o.name.lower() for w in EXISTING_WORDS) and not o.name.startswith(PKG):
            bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
            cx = sum(v.x for v in bb) / 8; cy = sum(v.y for v in bb) / 8
            rn = _room_at(R, cx, cy)
            if rn: existing.setdefault(rn, []).append(o.name)
    for rn, names in existing.items(): report['skipped_rooms'][rn] = 'already has skirting: ' + ', '.join(sorted(names)[:4])
    for rn, r in R.items():
        if r['outdoor']: report['skipped_rooms'][rn] = 'outdoor'
        elif rn in SKIP_ROOMS or any(w in rn.lower() for w in SKIP_ROOM_WORDS):
            report['skipped_rooms'][rn] = 'own base detail (nursery sage wainscot) - left to its package'
        elif rn in CONCEALED_ROOMS:
            report['skipped_rooms'][rn] = CONCEALED_ROOMS[rn]; report.setdefault('dropped', []).append({'room': rn, 'why': CONCEALED_ROOMS[rn]})
    _safe(report, 'entrance door architrave', _entrance_doors, R, report)
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()

    specs = {}
    for rn in R:
        specs[rn] = STONE if any(w in rn.lower() for w in STONE_ROOM_WORDS) else TIMBER
    Hmax = max(s['H'] for s in specs.values()) if specs else TIMBER['H']
    ZS = (0.005, TIMBER['H'] - 0.005)
    F = _wall_faces(dg, R, ZS)
    for f in F:
        f['room'] = _room_at(R, *f['probe'])
        low = f['mat'].lower()
        f['tiled'] = any(w in low for w in TILED_WORDS)
    all_lines = _merge_lines(F, len(ZS))   # every wall line (reveal detection, occlusion)
    lines = [L for L in all_lines if L['room'] and L['room'] not in report['skipped_rooms']]
    _occlude(lines, all_lines)
    B = _blockers(dg, set(), floor_z=min((r['z'] for r in R.values()), default=0.0))
    hits = {}
    pieces = []
    WB = _safe(report, 'wall solids', _wall_bvhs, dg) or []
    for L in lines:
        rn = L['room']; spec = specs[rn]
        if L['tiled'] or not L['segs0']: continue
        # the face must also exist at this room's board height
        run = dict(L, z0=R[rn]['z'] + LIFT, segs=list(L['segs0']))
        _cut_by_blockers(run, B, spec, hits)
        for a0, b0 in run['segs']:
            for a, b in _outside_solids(WB, L, a0, b0, run['z0'] + 0.05):
                if b - a < MIN_RUN_JOINED: continue
                pieces.append(dict(n=L['n'], d=L['d'], off=L['off'], a=a, b=b, room=rn, z0=run['z0'], T=spec['T'], spec=spec,
                                   reveal=L.get('reveal', False)))
    # joins and short-piece cleanup (iterate until stable). Reveals of lining-less openings are kept: the board returns
    # round the arris (see _returns); lined openings have no reveal face left after the lining cut.
    def settle(pieces):
        for _ in range(4):
            _compute_joins(pieces)
            drop = set(i for i, pc in enumerate(pieces) if pc['b'] - pc['a'] < MIN_RUN and pc['join'] == [None, None])
            # a reveal return exists only to turn a room run round the arris: it must mitre with one
            drop |= set(i for i, pc in enumerate(pieces) if pc.get('reveal') and not any(pc['outer']))
            if not drop: break
            pieces = [pc for i, pc in enumerate(pieces) if i not in drop]
        _compute_joins(pieces)
        return pieces
    pieces = settle(pieces)
    _safe(report, 'stop blocks', _arris_blocks, pieces, all_lines, B)
    _compute_joins(pieces)
    # loose furniture is moved off the wall, not cut around; anything too deep in the wall becomes a stop.
    # Stop blocks stand 6 mm prouder and 12 mm taller than the board: their envelope is checked too.
    env = list(pieces)
    for pc in pieces:
        for e in (0, 1):
            if pc['block'][e]:
                u = pc['a'] if e == 0 else pc['b']
                a, b = sorted((u, u - BLOCK_W if e == 0 else u + BLOCK_W))
                env.append(dict(pc, a=a, b=b, spec=dict(pc['spec'], H=pc['spec']['H'] + 0.012, T=pc['spec']['T'] + 0.008)))
    far = _safe(report, 'push loose furniture', _push_loose, env, B, report) or []
    if far:
        names = set(b['name'] for b in far)
        for b in B:
            if b['name'] in names: b['stop'] = True
        log('treated as stops (too deep to push):', sorted(names))
        pieces = [pc for pc in pieces]
        cut = []
        for pc in pieces:
            run = dict(n=pc['n'], d=pc['d'], off=pc['off'], u0=pc['a'], u1=pc['b'], room=pc['room'], z0=pc['z0'], segs=[(pc['a'], pc['b'])])
            _cut_by_blockers(run, [b for b in B if b['name'] in names], pc['spec'], hits)
            for a, b in run['segs']:
                if b - a >= MIN_RUN_JOINED: cut.append(dict(pc, a=a, b=b))
        pieces = settle(cut)
        _safe(report, 'stop blocks', _arris_blocks, pieces, all_lines, B)
        _compute_joins(pieces)
    _safe(report, 'threshold materials', _rematerial_thresholds, R, specs, report)
    _safe(report, 'flush thresholds', _flush_thresholds, R, specs, report)
    _safe(report, 'same-floor thresholds', _same_floor_thresholds, R, report)
    _safe(report, 'door-line thresholds', _door_line_thresholds, R, specs, report)
    report['runs'] = [dict(room=pc['room'], n=[round(pc['n'].x, 3), round(pc['n'].y, 3)], d=[round(pc['d'].x, 3), round(pc['d'].y, 3)],
                              off=round(pc['off'], 4), a=round(pc['a'], 4), b=round(pc['b'], 4),
                              ends=['outer' if pc['outer'][e] else ('inner' if pc['join'][e] is not None else ('stop block' if pc.get('block', [0, 0])[e] else 'square')) for e in (0, 1)])
                         for pc in pieces]
    # build one object per room
    tim = _timber_material()
    by_room = {}
    for pc in pieces: by_room.setdefault(pc['room'], []).append(pc)
    for rn in sorted(by_room):
        ps = by_room[rn]; spec = specs[rn]
        if spec['kind'] == 'timber':
            m = tim; nm = f'{PKG} {rn} – teak skirting'
        else:
            m = _stone_material(R[rn]['mat']) or bpy.data.materials.get('Baths sand plaster') or tim; nm = f'{PKG} {rn} – stone skirting'
        o = _safe(report, 'build ' + rn, _build, nm, ps, spec, m)
        if o is None: continue
        report['created'].append(o.name)
        report['length_m'][rn] = round(sum(pc['b'] - pc['a'] for pc in ps), 2)
        report['pieces'][rn] = len(ps)
        report['stops'][rn] = sorted(hits.get(rn, []))[:60]
        log(f'{rn:24s} {spec["kind"]:6s} {len(ps):3d} pieces {report["length_m"][rn]:6.2f} m')
    report['spec'] = dict(timber=dict(TIMBER, material=tim.name), stone=dict(STONE, material='floor material of the room'))
    log('total', round(sum(report['length_m'].values()), 2), 'm in', len(report['created']), 'objects; skipped', report['skipped_rooms'])


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    if len(args) < 2:
        print('usage: python3 v8_skirting.py in.blend out.blend [report.json]'); sys.exit(2)
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(args[0]))
    rep = apply(args[2] if len(args) > 2 else os.path.join(HERE, PKG + '.json'))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(args[1]), compress=True)
    log('saved', args[1])
