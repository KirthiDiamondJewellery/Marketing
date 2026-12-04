"""v8 package: skirting boards in every room (audit #9, #10).

apply() works on whatever blend is open. All skirting is generated at run time from the then-current wall geometry:

- Source walls: every MESH object named 'Walls*' (evaluated, so boolean/arch modifiers added by other packages count).
  A wall face qualifies when it is vertical and present at both z = 0.5 cm and z = skirting height (so doorways, arches,
  floor-to-ceiling glazing and sliders - which have no wall face at floor level - are gaps automatically).
- Room of a face: the 'Floor <Room>' polygon that contains a point 5 cm in front of the face (falls back to tour/rooms.json rects).
- Runs are cut wherever any other visible mesh occupies the skirting volume (door linings, thresholds, wardrobes, kitchen
  units and plinths, vanities, linen cupboards, cladding, brick panels, plant pots, existing skirting ...), with 2 mm clearance.
- Short runs that are the reveals of an opening (both ends outer corners, a facing reveal across the gap) are dropped,
  so skirting never wraps into an arch or a doorway.
- Ends that meet another run at a corner are mitred (inner and outer corners, any angle); all other ends are square.
- Timber rooms: 100 x 14 mm teak skirting with a 5 mm top chamfer ('Master teak', same as the master suite).
  Bathrooms and the wet kitchen: 80 x 12 mm stone skirting in the room's own floor material, only on plaster faces
  (tiled / stone / marble / brick faces get none).
- Rooms that already carry skirting from earlier mods (master suite, powder room, Bathroom 1) are left alone, except that
  any existing skirting crossing a door lining / threshold is cut back to the lining (powder room doorway, audit #10).

Every created object is named 'v8_skirting ...'. CLI:  python3 v8_skirting.py in.blend out.blend [report.json]
"""
import bpy, bmesh, math, os, sys, json
from mathutils import Vector, Matrix

PKG = 'v8_skirting'
TIMBER = dict(kind='timber', H=0.100, T=0.014, c=0.005)
STONE = dict(kind='stone', H=0.080, T=0.012, c=0.003)
GAP_WALL = 0.0003      # back of the board off the wall face (no coplanar faces)
LIFT = 0.0005          # bottom of the board above the finished floor
CLEAR = 0.002          # clearance to any obstacle along the run
MIN_RUN = 0.06         # shortest free-standing piece
MIN_RUN_JOINED = 0.025 # shortest piece when one end is a mitred corner
STONE_ROOM_WORDS = ('bath', 'powder', 'wet kitchen')
OUTDOOR_WORDS = ('deck', 'balcony', 'terrace', 'garden')
TILED_WORDS = ('marble', 'stone wall', 'tile', 'zellige', 'brick', 'cladding', 'panorama', 'terrazzo', 'mosaic')
NON_BLOCKERS = ('rug', 'carpet', 'dhurrie', 'durrie', 'mat ')
JOINERY_WORDS = ('kitchen fitout', 'wardrobe', 'vanity', 'linen', 'cupboard', 'almirah', 'bar unit', 'wall bar', 'tv unit', 'built-in',
                 'counter', 'cabinet', 'plinth', 'shower', 'bathtub', 'bath tub', 'pantry', 'tall unit', 'base unit', 'joinery', 'niche')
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
        if o.type != 'MESH' or not o.name.startswith('Walls') or o.hide_render: continue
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
            lo_u, hi_u = [], []
            for m in ms:
                ua, ub = (-0.05 - m) / k, (-0.0005 - m) / k
                lo_u.append(min(ua, ub)); hi_u.append(max(ua, ub))
            a, b = min(lo_u), max(hi_u)
            # only Q faces whose u-range really contains this strip at the trimmed place
            segs = _subtract(segs, a, b)
        L['segs0'] = segs


# ------------------------------------------------------------------------------------------------ obstacles
def _blockers(dg, skip_names):
    """list of (name, bbox lo, bbox hi, world verts list-getter) for visible meshes that can block skirting"""
    B = []
    for inst in dg.object_instances:
        ob = inst.object
        if ob.type != 'MESH': continue
        orig = ob.original
        nm = orig.name
        if nm in skip_names or nm.startswith(PKG) or nm.startswith('Walls') or nm.startswith('Floor') or nm == 'Ceilings': continue
        if orig.hide_render: continue
        low = nm.lower()
        if any(w in low for w in NON_BLOCKERS): continue
        M = inst.matrix_world.copy()
        bb = [M @ Vector(c) for c in ob.bound_box]
        lo = Vector((min(v.x for v in bb), min(v.y for v in bb), min(v.z for v in bb)))
        hi = Vector((max(v.x for v in bb), max(v.y for v in bb), max(v.z for v in bb)))
        if lo.z > 0.2: continue
        own = low.split(' – ', 1)[1] if ' – ' in low else low          # judge by the object's own name, not its room prefix
        B.append(dict(name=nm, lo=lo, hi=hi, ob=ob, M=M, verts=None, polys=None, joinery=any(w in own for w in JOINERY_WORDS)))
    return B


def _geom(b):
    """world vertices + polygons of a blocker (evaluated mesh of the instance)"""
    if b['verts'] is None:
        M = b['M']; me = b['ob'].data
        try:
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
        lo, hi = b['lo'], b['hi']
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


# ------------------------------------------------------------------------------------------------ joins / mitres
def _line_isect(p, r, q, s):
    den = r.x * s.y - r.y * s.x
    if abs(den) < 1e-9: return None
    t = ((q.x - p.x) * s.y - (q.y - p.y) * s.x) / den
    return p + r * t


def _compute_joins(pieces, tol=0.004):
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


def _is_reveal(pc, all_lines):
    """short piece between two outer corners with a facing parallel wall face across the gap -> opening reveal"""
    if pc['b'] - pc['a'] > 0.32 or not (pc['outer'][0] and pc['outer'][1]): return False
    um = (pc['a'] + pc['b']) / 2; P = pc['d'] * um + pc['n'] * pc['off']
    for L in all_lines:
        if L['n'].dot(pc['n']) > -0.99: continue
        dist = -(L['n'].dot(P) - L['off'])   # distance from P along pc.n to plane L
        if not (0.3 < dist < 1.9): continue
        uq = L['d'].dot(P)
        if L['u0'] - 0.02 <= uq <= L['u1'] + 0.02: return True
    return False


# ------------------------------------------------------------------------------------------------ geometry
def _profile(spec):
    H, T, c = spec['H'], spec['T'], spec['c']
    return [(0.0, 0.0), (T, 0.0), (T, H - c), (T - c, H), (0.0, H)]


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
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        # micro bevel: every edge not lying in the wall-side plane or on the floor
        edges = []
        for ed in bm.edges:
            mids = [(n.dot(Vector((v.co.x, v.co.y))) - off - GAP_WALL, v.co.z - z0) for v in ed.verts]
            if all(abs(m[0]) < 1e-4 for m in mids) or all(abs(m[1]) < 1e-4 for m in mids): continue
            if len(ed.link_faces) == 2 and ed.calc_face_angle(0) > 0.35: edges.append(ed)
        if edges:
            bmesh.ops.bevel(bm, geom=edges, offset=0.002, segments=2, profile=0.5, affect='EDGES', clamp_overlap=True)
        var = rnd.random()
        me_t = bpy.data.meshes.new('tmp'); bm.to_mesh(me_t); bm.free()
        nf0 = len(out.faces); out.from_mesh(me_t); bpy.data.meshes.remove(me_t)
        lay = out.faces.layers.float.get('v8_var') or out.faces.layers.float.new('v8_var')
        out.faces.ensure_lookup_table()
        for f in out.faces[nf0:]: f[lay] = var
    uvl = out.loops.layers.uv.get('UVMap') or out.loops.layers.uv.new('UVMap')
    for f in out.faces:
        nx, ny = f.normal.x, f.normal.y
        for l in f.loops:
            co = l.vert.co
            # length along the board (dominant horizontal axis) x height
            l[uvl].uv = ((co.x if abs(ny) >= abs(nx) else co.y), co.z)
    for f in out.faces: f.smooth = False
    me = bpy.data.meshes.new(name); out.to_mesh(me); out.free()
    if material: me.materials.append(material)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    o['v8_pkg'] = 'skirting'
    return o


def _vary(src, name, value=(0.88, 1.06), hue=0.012, rough=None):
    """copy of a material whose base colour is varied per board by the face attribute 'v8_var' (value and slight hue),
    optionally re-tuned in roughness (satin)"""
    m = bpy.data.materials.get(name)
    if m: return m
    m = src.copy(); m.name = name
    nt = m.node_tree; p = next((x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED'), None)
    if p is None: return m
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
            nt.links.new(r.links[0].from_socket, mr.inputs['Value']); nt.links.new(mr.outputs['Result'], r)
        else:
            r.default_value = sum(rough) / 2
    return m


def _timber_material():
    """old teak (#8a5a30-#6b4423), satin, board-to-board variation; built from the scene's teak veneer so it matches the
    master-suite skirting and the door joinery"""
    m = bpy.data.materials.get(PKG + ' teak')
    if m: return m
    for nm in ('Master teak', 'Door teak', 'Kitchen teak'):
        src = bpy.data.materials.get(nm)
        if src: return _vary(src, PKG + ' teak', value=(0.84, 1.0), hue=0.01, rough=(0.38, 0.55))
    m = bpy.data.materials.new(PKG + ' teak'); m.use_nodes = True
    nt = m.node_tree; p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    p.inputs['Roughness'].default_value = 0.45
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.0, 1.0, 40.0)
    w = nt.nodes.new('ShaderNodeTexWave'); w.inputs['Scale'].default_value = 3.0; w.inputs['Distortion'].default_value = 6.0
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (0.11, 0.055, 0.022, 1); cr.color_ramp.elements[1].color = (0.25, 0.10, 0.03, 1)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], w.inputs['Vector'])
    nt.links.new(w.outputs['Fac'], cr.inputs['Fac']); nt.links.new(cr.outputs['Color'], p.inputs['Base Color'])
    return m


def _stone_material(floor_mat):
    """the room's own floor material with a gentle per-piece variation (honed stone skirting)"""
    if floor_mat is None: return None
    return _vary(floor_mat, PKG + ' ' + floor_mat.name, value=(0.94, 1.03), hue=0.004)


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
        if o.type == 'MESH' and o.name.startswith('Door ') and (o.name.endswith(' lining') or o.name.endswith(' threshold')):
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


# ------------------------------------------------------------------------------------------------ main
def apply(report_path=None):
    report = dict(package=PKG, created=[], removed=[], moved=[], modified=[], skipped_rooms={}, length_m={}, pieces={}, stops={})
    # idempotent: drop skirting from an earlier run of this package
    for o in list(bpy.data.objects):
        if o.name.startswith(PKG + ' '):
            report['removed'].append(o.name); bpy.data.objects.remove(o, do_unlink=True)
    _fix_existing_across_doors(report)
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    R = _rooms(dg)
    # rooms that already have skirting from earlier mods
    existing = {}
    for o in bpy.data.objects:
        if o.type == 'MESH' and 'skirting' in o.name.lower() and not o.name.startswith(PKG):
            bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
            cx = sum(v.x for v in bb) / 8; cy = sum(v.y for v in bb) / 8
            rn = _room_at(R, cx, cy)
            if rn: existing.setdefault(rn, []).append(o.name)
    for rn, names in existing.items(): report['skipped_rooms'][rn] = 'already has skirting: ' + ', '.join(sorted(names)[:4])
    for rn, r in R.items():
        if r['outdoor']: report['skipped_rooms'][rn] = 'outdoor'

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
    B = _blockers(dg, set())
    hits = {}
    pieces = []
    for L in lines:
        rn = L['room']; spec = specs[rn]
        if L['tiled'] or not L['segs0']: continue
        # the face must also exist at this room's board height
        run = dict(L, z0=R[rn]['z'] + LIFT, segs=list(L['segs0']))
        _cut_by_blockers(run, B, spec, hits)
        for a, b in run['segs']:
            if b - a < MIN_RUN_JOINED: continue
            pieces.append(dict(n=L['n'], d=L['d'], off=L['off'], a=a, b=b, room=rn, z0=run['z0'], T=spec['T'], spec=spec))
    # joins, reveal removal, short-piece cleanup (iterate until stable)
    for _ in range(4):
        _compute_joins(pieces)
        drop = set(i for i, pc in enumerate(pieces) if _is_reveal(pc, all_lines))
        drop |= set(i for i, pc in enumerate(pieces) if pc['b'] - pc['a'] < MIN_RUN and pc['join'] == [None, None])
        if not drop: break
        pieces = [pc for i, pc in enumerate(pieces) if i not in drop]
    _compute_joins(pieces)
    report['_pieces'] = [dict(room=pc['room'], n=[round(pc['n'].x, 3), round(pc['n'].y, 3)], d=[round(pc['d'].x, 3), round(pc['d'].y, 3)],
                              off=round(pc['off'], 4), a=round(pc['a'], 4), b=round(pc['b'], 4),
                              ends=['outer' if pc['outer'][e] else ('inner' if pc['join'][e] is not None else 'square') for e in (0, 1)])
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
        o = _build(nm, ps, spec, m)
        report['created'].append(o.name)
        report['length_m'][rn] = round(sum(pc['b'] - pc['a'] for pc in ps), 2)
        report['pieces'][rn] = len(ps)
        report['stops'][rn] = sorted(hits.get(rn, []))[:60]
        log(f'{rn:24s} {spec["kind"]:6s} {len(ps):3d} pieces {report["length_m"][rn]:6.2f} m')
    report['total_length_m'] = round(sum(report['length_m'].values()), 2)
    report['spec'] = dict(timber=dict(TIMBER, material=tim.name), stone=dict(STONE, material='floor material of the room'))
    log('total', report['total_length_m'], 'm in', len(report['created']), 'objects; skipped', report['skipped_rooms'])
    if report_path:
        json.dump(report, open(report_path, 'w'), indent=1, ensure_ascii=False)
    return report


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    if len(args) < 2:
        print('usage: python3 v8_skirting.py in.blend out.blend [report.json]'); sys.exit(2)
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(args[0]))
    rep = apply(args[2] if len(args) > 2 else os.path.join(HERE, PKG + '.json'))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(args[1]), compress=True)
    log('saved', args[1])
