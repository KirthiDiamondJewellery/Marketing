"""Cross-package checks on the integrated v8.blend -> audit/integration_report.md (+ audit/integration_checks.json).

    python3.13 tools/integration_checks.py [--blend ~/w/out/v8.blend] [--workdir ~/w] [--only a,b,c,...]

Reads <workdir>/out/integration/build_log.json (object owner map, per-module timing / status / diffs), reports/<module>.json and the
packages' committed json logs (<workdir>/stage/committed/). Owner of an object = the module whose apply() created it ('v5' = base scene).
  (a) modules that raised; modules that skipped work / logged missing targets; names a package's committed log removed or moved in its own
      test chain that were already gone here (and which earlier module removed them)
  (b) objects created by one package and removed / moved / re-materialled by a later one
  (c) BVH intersections between meshes of DIFFERENT packages, and package meshes against 'Walls' (penetration depth by inside-vertex test)
  (d) floating objects: object families (roots) with no other geometry within 10 mm of any of their vertices
  (e) duplicates: two roots of similar size within 6 cm of each other, of different owners (two packages building the same thing)
  (f) 'Walls' horizontal faces with z between 1.9 and 2.39 m inside a door-lining footprint (soffit leftovers after the 2.40 head raise)
  (g) lights and emissive materials not at 2700 K (candles / oil flames 1900-2200 K listed separately)
  (h) materials with the same name (X, X.001 ...) but a different albedo (Cycles diffuse-colour bake)
  (j) finish families (antique brass, teak, sage, terrazzo, oak, lime) made separately by packages: albedo spread
  (i) Utility door (moved by v8_walkin_pantry): leaf swing sweep obstacles, washer front clearance, 0.9 m approach both sides of the maid's door
"""
import bpy, bmesh, os, sys, json, math, re, time, argparse, collections
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from integrate import bake_albedo, _lin2hex   # noqa: E402

ARCH = ('Walls', 'Ceilings', 'Structure')


def args():
    ap = argparse.ArgumentParser(); ap.add_argument('--blend', default='~/w/out/v8.blend'); ap.add_argument('--workdir', default='~/w')
    ap.add_argument('--only', default='abcdefghij'); ap.add_argument('--md', default=os.path.join(REPO, 'audit', 'integration_report.md')); ap.add_argument('--idir', default='')
    ap.add_argument('--json', default=os.path.join(REPO, 'audit', 'integration_checks.json'))
    return ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:])


GROUP_EMPTIES = ('Openings',)          # every door / window empty is parented here: a door is its own family


def root(o):
    while o.parent is not None and o.parent.name not in GROUP_EMPTIES: o = o.parent
    return o


def family(r): return [r] + list(r.children_recursive)


def world_tris(o, dg):
    """world-space vertices (np) and triangles of an evaluated mesh object"""
    oe = o.evaluated_get(dg)
    try: me = oe.to_mesh()
    except Exception: return None, None
    if me is None: return None, None
    me.calc_loop_triangles()
    n = len(me.vertices)
    if n == 0 or not len(me.loop_triangles): oe.to_mesh_clear(); return None, None
    co = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    tr = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', tr); tr = tr.reshape(-1, 3)
    oe.to_mesh_clear()
    M = np.array(o.matrix_world, np.float64)
    co = (co @ M[:3, :3].T + M[:3, 3]).astype(np.float64)
    return co, tr


class Geo:
    """per-object world triangles, bounds and BVH (lazy)"""
    def __init__(self, dg, max_tris=400000):
        self.dg = dg; self.c = {}; self.max_tris = max_tris

    def get(self, o):
        if o.name in self.c: return self.c[o.name]
        co, tr = world_tris(o, self.dg)
        if co is None: self.c[o.name] = None; return None
        g = dict(co=co, tr=tr, lo=co.min(0), hi=co.max(0), bvh=None, big=len(tr) > self.max_tris)
        self.c[o.name] = g; return g

    def bvh(self, o):
        g = self.get(o)
        if g is None: return None
        if g['bvh'] is None: g['bvh'] = BVHTree.FromPolygons([Vector(v) for v in g['co']], [tuple(t) for t in g['tr']], epsilon=0.0)
        return g['bvh']


def inside_depth(points, bvh, lo, hi, cap=1500):
    """max depth (m) of points inside the closed mesh of bvh (parity test along +x and +y, both must agree)."""
    pts = points[(points[:, 0] > lo[0]) & (points[:, 0] < hi[0]) & (points[:, 1] > lo[1]) & (points[:, 1] < hi[1]) & (points[:, 2] > lo[2]) & (points[:, 2] < hi[2])]
    if len(pts) > cap: pts = pts[np.random.default_rng(0).choice(len(pts), cap, replace=False)]
    best = 0.0
    for p in pts:
        v = Vector(p); ok = True
        for d in (Vector((1, 0.0013, 0.0007)).normalized(), Vector((0.0011, 1, 0.0009)).normalized()):
            n = 0; q = v.copy()
            for _ in range(64):
                h = bvh.ray_cast(q, d)
                if h[0] is None: break
                n += 1; q = h[0] + d * 1e-5
            if n % 2 == 0: ok = False; break
        if ok:
            nn = bvh.find_nearest(v)
            if nn[0] is not None: best = max(best, nn[3])
    return best


def owner_pkg(owner, n): return owner.get(n, 'v5')


# =============================================================================================== (a) (b)
def check_ab(B, rdir, cdir):
    a = dict(raised=[], skipped=[], expected_missing=[]); b = []
    removed_by = {}; moved_by = collections.defaultdict(list)
    reps = {}
    for r in B['modules']:
        p = os.path.join(rdir, r['module'] + '.json')
        reps[r['module']] = json.load(open(p)) if os.path.exists(p) else {}
    for r in B['modules']:
        m = r['module']; rep = reps[m]
        if r.get('status') == 'raised': a['raised'].append(dict(module=m, exception=r.get('exception'), where=(r.get('traceback') or '').strip().split('\n')[-3:]))
        ret = rep.get('apply_return') or {}
        sk = []
        if isinstance(ret, dict):
            for k in ('skipped', 'warnings', 'not_extended', 'missing', 'errors'):
                v = ret.get(k)
                if v: sk += [f'{k}: {x}' for x in (v if isinstance(v, list) else [v])]
        sk += [f'log: {s}' for s in r.get('log_flags', [])]
        if sk: a['skipped'].append(dict(module=m, items=sk[:40], n=len(sk)))
        d = rep.get('diff', {})
        for e in d.get('removed', []):
            removed_by[e['name']] = m
            if e['owner'] not in ('v5', m): b.append(dict(kind='removed', name=e['name'], created_by=e['owner'], by=m))
        for e in d.get('moved', []):
            moved_by[e['name']].append(m)
            if e['owner'] not in ('v5', m) and e.get('root', True): b.append(dict(kind='moved', name=e['name'], created_by=e['owner'], by=m, d=e['d']))
        for e in d.get('rematerialled', []):
            if e['owner'] not in ('v5', m): b.append(dict(kind='re-materialled', name=e['name'], created_by=e['owner'], by=m))
    # names the package's own committed log removed / moved in its test chain that were gone before it ran here
    names_now = set(bpy.data.objects.keys())
    for r in B['modules']:
        m = r['module']; cj = os.path.join(cdir, m + '.json')
        if not os.path.exists(cj): continue
        try: J = json.load(open(cj))
        except Exception: continue
        want = set()
        def harvest(v):
            if isinstance(v, str): want.add(v.split(' (')[0])
            elif isinstance(v, dict) and isinstance(v.get('name'), str): want.add(v['name'])
        for k in ('removed', 'moved', 'modified', 'changed'):
            for v in (J.get(k) or []) if isinstance(J.get(k), list) else []: harvest(v)
        here = set(e['name'] for e in reps[m].get('diff', {}).get('removed', [])) | set(e['name'] for e in reps[m].get('diff', {}).get('moved', [])) \
            | set(e['name'] for e in reps[m].get('diff', {}).get('rematerialled', []))
        for n in sorted(want):
            if n in here or n in names_now: continue
            by = removed_by.get(n)
            if by and by != m and [x['module'] for x in B['modules']].index(by) < [x['module'] for x in B['modules']].index(m):
                a['expected_missing'].append(dict(module=m, name=n, removed_earlier_by=by))
    multi = {n: ms for n, ms in moved_by.items() if len(set(ms)) > 1}
    return a, b, multi


# =============================================================================================== (c)
def check_c(owner, geo, min_depth=0.004):
    walls = bpy.data.objects.get('Walls')
    meshes = [o for o in bpy.data.objects if o.type == 'MESH' and o.visible_get() and not o.hide_render]
    pk = [o for o in meshes if owner_pkg(owner, o.name) != 'v5']
    out_pp, out_w = [], []
    items = []
    for o in pk:
        g = geo.get(o)
        if g is None or g['big']: continue
        items.append((o, g))
    lo = np.array([g['lo'] for _, g in items]); hi = np.array([g['hi'] for _, g in items])
    own = [owner_pkg(owner, o.name) for o, _ in items]
    for i, (o, g) in enumerate(items):
        m = (lo[:, 0] < g['hi'][0] - 0.002) & (hi[:, 0] > g['lo'][0] + 0.002) & (lo[:, 1] < g['hi'][1] - 0.002) & (hi[:, 1] > g['lo'][1] + 0.002) \
            & (lo[:, 2] < g['hi'][2] - 0.002) & (hi[:, 2] > g['lo'][2] + 0.002)
        for j in np.nonzero(m)[0]:
            if j <= i or own[j] == own[i]: continue
            p, gp = items[j]
            ov = geo.bvh(o).overlap(geo.bvh(p))
            if not ov: continue
            dep = max(inside_depth(g['co'], geo.bvh(p), gp['lo'], gp['hi']), inside_depth(gp['co'], geo.bvh(o), g['lo'], g['hi']))
            if dep >= min_depth or len(ov) > 50:
                out_pp.append(dict(a=o.name, a_pkg=own[i], b=p.name, b_pkg=own[j], tri_pairs=len(ov), depth_mm=round(dep * 1000, 1),
                                   at=[round(float(v), 2) for v in (np.maximum(g['lo'], gp['lo']) + np.minimum(g['hi'], gp['hi'])) / 2]))
    if walls is not None:
        gw = geo.get(walls); bw = geo.bvh(walls)
        for o, g in items:
            if not (g['lo'] < gw['hi']).all() or not (g['hi'] > gw['lo']).all(): continue
            ov = bw.overlap(geo.bvh(o))
            if not ov: continue
            dep = inside_depth(g['co'], bw, gw['lo'], gw['hi'])
            if dep >= min_depth:
                out_w.append(dict(obj=o.name, pkg=owner_pkg(owner, o.name), tri_pairs=len(ov), depth_mm=round(dep * 1000, 1),
                                  at=[round(float(v), 2) for v in (g['lo'] + g['hi']) / 2]))
    return sorted(out_pp, key=lambda d: -d['depth_mm']), sorted(out_w, key=lambda d: -d['depth_mm'])


# =============================================================================================== (d) (e)
def scene_bvh(geo, objs):
    V, T, idx = [], [], []; off = 0
    for k, o in enumerate(objs):
        g = geo.get(o)
        if g is None: continue
        V.append(g['co']); T.append(g['tr'] + off); idx.append(np.full(len(g['tr']), k, np.int32)); off += len(g['co'])
    V = np.concatenate(V); T = np.concatenate(T); idx = np.concatenate(idx)
    return BVHTree.FromPolygons([Vector(v) for v in V], [tuple(t) for t in T], epsilon=0.0), idx


def check_d(owner, geo, gap=0.010):
    meshes = [o for o in bpy.data.objects if o.type == 'MESH' and o.visible_get() and not o.hide_render]
    t = time.time(); bvh, idx = scene_bvh(geo, meshes); print('scene bvh', round(time.time() - t, 1), 's', len(idx), 'tris', flush=True)
    oi = {o.name: k for k, o in enumerate(meshes)}
    roots = {}
    for o in meshes: roots.setdefault(root(o).name, []).append(o)
    out = []
    for rn, fam in roots.items():
        if rn in ARCH or rn.startswith(('Floor', 'Ceiling', 'Walls', 'RV ')): continue
        mine = {oi[o.name] for o in fam}
        pts = np.concatenate([geo.get(o)['co'] for o in fam if geo.get(o) is not None]) if any(geo.get(o) is not None for o in fam) else None
        if pts is None: continue
        if len(pts) > 600: pts = pts[np.random.default_rng(1).choice(len(pts), 600, replace=False)]
        supported = False; best = 9.0
        for p in pts:
            hits = bvh.find_nearest_range(Vector(p), gap)
            if any(idx[h[2]] not in mine for h in hits): supported = True; break
        if supported: continue
        for p in pts[:120]:
            n = bvh.find_nearest_range(Vector(p), 0.5)
            for h in n:
                if idx[h[2]] not in mine: best = min(best, h[3])
        lo = pts.min(0); hi = pts.max(0)
        out.append(dict(root=rn, pkg=owner_pkg(owner, rn), nearest_mm=round(best * 1000) if best < 9 else None,
                        z_min=round(float(lo[2]), 3), at=[round(float(v), 2) for v in (lo + hi) / 2]))
    return sorted(out, key=lambda d: (d['pkg'] == 'v5', d['pkg'], d['root']))


def check_e(owner, geo, dist=0.06):
    rs = []
    for o in bpy.data.objects:
        if o.parent is not None or o.name in ARCH or o.name.startswith(('Floor', 'Ceiling')): continue
        fam = [c for c in family(o) if c.type == 'MESH' and geo.get(c) is not None]
        if not fam: continue
        lo = np.min([geo.get(c)['lo'] for c in fam], 0); hi = np.max([geo.get(c)['hi'] for c in fam], 0)
        size = hi - lo
        if size.max() > 3.5 or size.max() < 0.03: continue
        own = collections.Counter(owner_pkg(owner, c.name) for c in fam).most_common(1)[0][0]
        rs.append((o.name, own, (lo + hi) / 2, size))
    out = []
    for i in range(len(rs)):
        for j in range(i + 1, len(rs)):
            a, b = rs[i], rs[j]
            if a[1] == b[1]: continue
            if np.linalg.norm(a[2] - b[2]) > dist: continue
            if np.max(np.abs(a[3] - b[3]) / np.maximum(np.maximum(a[3], b[3]), 0.05)) > 0.35: continue
            out.append(dict(a=a[0], a_pkg=a[1], b=b[0], b_pkg=b[1], centre_dist_mm=round(float(np.linalg.norm(a[2] - b[2])) * 1000),
                            size_a=[round(float(v), 2) for v in a[3]], size_b=[round(float(v), 2) for v in b[3]], at=[round(float(v), 2) for v in a[2]]))
    return out


# =============================================================================================== (f)
def check_f(geo):
    w = bpy.data.objects.get('Walls'); out = []
    if w is None: return out
    me = w.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); M = w.matrix_world; N3 = M.to_3x3().inverted().transposed()
    lin = []
    for o in bpy.data.objects:
        if o.type == 'MESH' and 'lining' in o.name.lower():
            g = geo.get(o)
            if g is not None: lin.append((o.name, g['lo'], g['hi']))
    for p in me.polygons:
        n = (N3 @ p.normal).normalized()
        if abs(n.z) < 0.9: continue
        c = M @ p.center
        if not (1.9 <= c.z <= 2.39): continue
        for nm, lo, hi in lin:
            if lo[0] - 0.02 <= c.x <= hi[0] + 0.02 and lo[1] - 0.02 <= c.y <= hi[1] + 0.02:
                out.append(dict(lining=nm, z=round(c.z, 3), at=[round(c.x, 3), round(c.y, 3)], area_cm2=round(p.area * 1e4, 1),
                                facing='down' if n.z < 0 else 'up')); break
    w.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh_clear()
    return out


# =============================================================================================== (g)
def _bb_rgb(T):
    """linear Rec.709 chromaticity of a blackbody (Planck + CIE 1931 Wyman fit), normalised to max 1"""
    def g(x, mu, s1, s2): s = s1 if x < mu else s2; return math.exp(-0.5 * ((x - mu) / s) ** 2)
    X = Y = Z = 0.0
    for l in range(380, 781, 5):
        B = 1.0 / (l * 1e-9) ** 5 / (math.exp(1.4388e-2 / (l * 1e-9 * T)) - 1)
        X += B * (1.056 * g(l, 599.8, 37.9, 31.0) + 0.362 * g(l, 442.0, 16.0, 26.7) - 0.065 * g(l, 501.1, 20.4, 26.2))
        Y += B * (0.821 * g(l, 568.8, 46.9, 40.5) + 0.286 * g(l, 530.9, 16.3, 31.1))
        Z += B * (1.217 * g(l, 437.0, 11.8, 36.0) + 0.681 * g(l, 459.0, 26.0, 13.8))
    r = 3.2406 * X - 1.5372 * Y - 0.4986 * Z; gg = -0.9689 * X + 1.8758 * Y + 0.0415 * Z; b = 0.0557 * X - 0.2040 * Y + 1.0570 * Z
    m = max(r, gg, b); return [max(0, r / m), max(0, gg / m), max(0, b / m)]


BB = {T: _bb_rgb(T) for T in range(1500, 7001, 50)}


def est_K(rgb):
    m = max(rgb[:3])
    if m <= 0: return None, 1.0
    c = [v / m for v in rgb[:3]]
    T, e = min(((T, sum((a - b) ** 2 for a, b in zip(c, ref)) ** 0.5) for T, ref in BB.items()), key=lambda x: x[1])
    return T, e


CANDLE = ('candle', 'diya', 'flame', 'kuthuvilakku', 'oil lamp', 'wick', 'lantern flame', 'tealight', 'fire')


def _upstream_blackbody(sock, depth=0):
    if not sock.is_linked or depth > 6: return None
    n = sock.links[0].from_node
    if n.type == 'BLACKBODY':
        return n.inputs['Temperature'].default_value if not n.inputs['Temperature'].is_linked else 'linked'
    for i in n.inputs:
        r = _upstream_blackbody(i, depth + 1)
        if r is not None: return r
    return None


def _color_K(sock):
    """(kelvin, how) of a colour socket: blackbody node temperature, or the nearest blackbody to a flat colour"""
    bb = _upstream_blackbody(sock)
    if bb is not None: return bb, 'blackbody node'
    if sock.is_linked: return None, 'textured/linked colour'
    T, e = est_K(list(sock.default_value)); return (T if e < 0.06 else None), f'flat colour (nearest blackbody {T} K, err {e:.3f})'


def check_g():
    lights, emis = [], []
    for o in bpy.data.objects:
        if o.type != 'LIGHT' or o.hide_render: continue
        L = o.data; T = None; how = ''
        if L.use_nodes and L.node_tree:
            em = next((n for n in L.node_tree.nodes if n.type == 'EMISSION'), None)
            if em: T, how = _color_K(em.inputs['Color'])
        tint = list(L.color)
        if getattr(L, 'use_temperature', False): T = L.temperature; how = 'light temperature'
        elif T is None or how.startswith('textured'):
            Tc, e = est_K(tint); T = Tc if e < 0.06 else None; how = f'light colour {tuple(round(v, 3) for v in tint)} (nearest {Tc} K, err {e:.3f})'
        elif max(tint) - min(tint) > 0.02:
            how += f' x tint {tuple(round(v, 3) for v in tint)}'
        candle = any(w in o.name.lower() for w in CANDLE)
        ok = (T == 2700 if not isinstance(T, str) and T is not None else False) and 'tint' not in how
        if candle: ok = T is not None and not isinstance(T, str) and 1850 <= T <= 2250
        if not ok: lights.append(dict(light=o.name, kelvin=T, how=how, candle=candle, energy=round(L.energy, 2)))
    for m in bpy.data.materials:
        if not m.use_nodes or not m.users: continue
        for n in m.node_tree.nodes:
            if n.type == 'EMISSION': cs, ss = n.inputs['Color'], n.inputs['Strength']
            elif n.type == 'BSDF_PRINCIPLED': cs, ss = n.inputs['Emission Color'], n.inputs['Emission Strength']
            else: continue
            if not ss.is_linked and ss.default_value <= 0: continue
            if not cs.is_linked and max(cs.default_value[:3]) <= 0.001: continue
            T, how = _color_K(cs)
            candle = any(w in m.name.lower() for w in CANDLE)
            ok = (T == 2700 or (isinstance(T, (int, float)) and abs(T - 2700) <= 50)) if not candle else (isinstance(T, (int, float)) and 1850 <= T <= 2250)
            if how.startswith('textured'): ok = None
            if ok is not True:
                users = [o.name for o in bpy.data.objects if o.type == 'MESH' and any(s.material == m for s in o.material_slots)][:3]
                emis.append(dict(material=m.name, kelvin=T, how=how, candle=candle, strength=None if ss.is_linked else round(ss.default_value, 2),
                                 unverified=ok is None, used_by=users))
    return lights, emis


# =============================================================================================== (h)
def check_h(tol=10):
    groups = collections.defaultdict(list)
    for m in bpy.data.materials:
        if m.users: groups[re.sub(r'\.\d{3}$', '', m.name)].append(m)
    groups = {k: v for k, v in groups.items() if len(v) > 1}
    alb = bake_albedo([m for v in groups.values() for m in v], res=32)
    out = []
    for k, ms in sorted(groups.items()):
        hx = {m.name: _lin2hex(alb[m.name]) if alb.get(m.name) else None for m in ms}
        vals = [tuple(int(h[i:i + 2], 16) for i in (1, 3, 5)) for h in hx.values() if h]
        spread = max((max(abs(a[c] - b[c]) for c in range(3)) for a in vals for b in vals), default=0)
        if spread > tol:
            out.append(dict(name=k, variants=hx, spread_8bit=spread,
                            users={m.name: sorted({o.name.split(' – ')[0].split(' ')[0] for o in bpy.data.objects if o.type == 'MESH' and any(s.material == m for s in o.material_slots)})[:6] for m in ms}))
    return sorted(out, key=lambda d: -d['spread_8bit'])


FAMILIES = {'antique brass': ('antique brass', 'aged brass', 'brass'), 'old teak': ('teak',), 'sage paint': ('sage',), 'terrazzo': ('terrazzo',),
            'oak': ('oak',), 'lime plaster': ('lime', 'limewash')}


def check_h_families(owner, tol=24):
    """materials of one finish family made by different packages (names differ, so Blender never merged them): mean albedo per material;
    STYLE.md wants ONE shared material per family - spread over tol (8-bit) is reported with the outliers"""
    out = []; jobs = []
    for fam, keys in FAMILIES.items():
        ms = [m for m in bpy.data.materials if m.users and m.use_nodes and any(k in m.name.lower() for k in keys)
              and not any(x in m.name.lower() for x in ('bulb', 'glow', 'emit', 'light', 'cover', 'fabric', 'cushion', 'groove'))]
        if len(ms) < 2: continue
        jobs.append((fam, ms[:60]))
    # who uses what, then empty the scene IN MEMORY (never saved) so each Cycles bake syncs only the bake plane, not the 6 GB flat
    users = collections.defaultdict(set)
    for o in bpy.data.objects:
        if o.type == 'MESH':
            for sl in o.material_slots:
                if sl.material: users[sl.material.name].add(owner_pkg(owner, o.name))
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    bpy.context.view_layer.update()
    alb = bake_albedo([m for _, ms in jobs for m in ms], res=24)
    for fam, ms in jobs:
        rows = []
        for m in ms:
            c = alb.get(m.name)
            if not c: continue
            rows.append(dict(material=m.name, hex=_lin2hex(c), packages=sorted(users[m.name])))
        if len(rows) < 2: continue
        rgb = np.array([[int(r['hex'][i:i + 2], 16) for i in (1, 3, 5)] for r in rows]); med = np.median(rgb, 0)
        for r, v in zip(rows, rgb): r['dev'] = int(np.max(np.abs(v - med)))
        spread = int((rgb.max(0) - rgb.min(0)).max())
        out.append(dict(family=fam, n=len(rows), spread_8bit=spread, median='#%02x%02x%02x' % tuple(int(x) for x in med),
                        outliers=sorted([r for r in rows if r['dev'] > tol], key=lambda r: -r['dev'])[:15], all=rows))
    return out



# =============================================================================================== (i) utility door after the pantry move
FLOORISH = ('Floor', 'Walls', 'Ceilings', 'rug', 'runner', 'dhurrie', 'mat', 'skirting', 'threshold')


def _door_parts(pat):
    """door roots (EMPTY, usually parented to 'Openings', any package prefix) whose name matches pat; lining / leaf by name"""
    out = []
    for r in bpy.data.objects:
        if r.type == 'EMPTY' and re.search(pat, r.name):
            fam = [r] + list(r.children_recursive)
            lin = next((o for o in fam if o.type == 'MESH' and o.name.endswith('lining')), None)
            leaf = next((o for o in fam if o.type == 'MESH' and o.name.endswith('leaf')), None)
            out.append((r, lin, leaf, fam))
    return out


def _appliances(geo):
    """washer / dryer: the 'V7 appliance enamel' loose parts of the merged 'Utility / Drying – Decor' mesh (v7_kitchen re-materials them)"""
    o = bpy.data.objects.get('Utility / Drying – Decor'); out = []
    if o is None: return out
    me = o.data; mw = o.matrix_world
    slots = {i for i, sl in enumerate(o.material_slots) if sl.material and 'appliance enamel' in sl.material.name.lower()}
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); seen = set()
    for f in bm.faces:
        if f.index in seen or f.material_index not in slots: continue
        stack = [f]; part = []
        while stack:
            g = stack.pop()
            if g.index in seen: continue
            seen.add(g.index); part.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen and h.material_index in slots: stack.append(h)
        pts = np.array([tuple(mw @ v.co) for g in part for v in g.verts])
        if len(pts): out.append((pts.min(0), pts.max(0)))
    bm.free()
    # merge overlapping boxes (one appliance = several loose parts)
    merged = []
    for lo, hi in sorted(out, key=lambda b: -np.prod(b[1] - b[0])):
        for k, (a, b) in enumerate(merged):
            if (lo[:2] < b[:2] + 0.02).all() and (hi[:2] > a[:2] - 0.02).all(): merged[k] = (np.minimum(a, lo), np.maximum(b, hi)); break
        else: merged.append((lo, hi))
    return [(lo, hi) for lo, hi in merged if (hi - lo)[2] > 0.5]


def _intruders(geo, inside, exclude, zlo=0.03, zhi=2.0):
    """roots with any vertex (z in zlo..zhi) for which inside(x, y) is true"""
    hits = {}
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.hide_render or o.name in exclude: continue
        rn = root(o).name
        if rn in exclude or any(w.lower() in o.name.lower() for w in FLOORISH): continue
        g = geo.get(o)
        if g is None: continue
        co = g['co']; co = co[(co[:, 2] > zlo) & (co[:, 2] < zhi)]
        if not len(co): continue
        m = inside(co[:, 0], co[:, 1])
        if m.any(): hits[rn] = max(hits.get(rn, 0), int(m.sum()))
    return sorted(hits.items(), key=lambda kv: -kv[1])


def check_i(owner, geo):
    res = dict(doors=[], washer=[], maid_door=[])
    for r, lin, leaf, fam in _door_parts(r'Door Utility / Drying – Wet Kitchen$'):
        if lin is None or leaf is None: res['doors'].append(dict(door=r.name, error='lining or leaf not found')); continue
        gl, gf = geo.get(lin), geo.get(leaf)
        hx, hy = leaf.matrix_world.translation.x, leaf.matrix_world.translation.y          # leaf origin = hinge axis
        d = np.hypot(gf['co'][:, 0] - hx, gf['co'][:, 1] - hy); R = float(d.max())
        c = gf['co'].mean(0); ang = math.degrees(math.atan2(c[1] - hy, c[0] - hx))
        thin_x = (gl['hi'][0] - gl['lo'][0]) < (gl['hi'][1] - gl['lo'][1])               # lining in a wall running along y
        wall_mid = (gl['lo'] + gl['hi']) / 2
        side = (np.sign(c[0] - wall_mid[0]) if thin_x else np.sign(c[1] - wall_mid[1])) or 1.0
        room_side = ('west (Utility)' if side < 0 else 'east (Wet Kitchen)') if thin_x else ('south' if side < 0 else 'north')
        def inside(x, y, hx=hx, hy=hy, R=R, side=side, thin_x=thin_x, wm=wall_mid):
            rr = np.hypot(x - hx, y - hy) < R - 0.005
            beyond = ((x - wm[0]) * side > 0.06) if thin_x else ((y - wm[1]) * side > 0.06)
            return rr & beyond
        hits = _intruders(geo, inside, {r.name} | {o.name for o in fam})
        res['doors'].append(dict(door=r.name, owner=owner_pkg(owner, r.name), lining=[[round(float(v), 3) for v in gl['lo'][:2]], [round(float(v), 3) for v in gl['hi'][:2]]],
                                 hinge=[round(hx, 3), round(hy, 3)], leaf_radius=round(R, 3), leaf_angle_deg=round(ang, 1), swings_into=room_side,
                                 swing_sweep_obstacles=[dict(root=n, verts=k, pkg=owner_pkg(owner, n)) for n, k in hits[:15]],
                                 ok=not hits))
    fl = bpy.data.objects.get('Floor Utility / Drying')
    rc = ((np.array(geo.get(fl)['lo']) + np.array(geo.get(fl)['hi'])) / 2) if fl is not None and geo.get(fl) is not None else None
    deco = bpy.data.objects.get('Utility / Drying – Decor')
    for k, (lo, hi) in enumerate(_appliances(geo)):
        cx, cy = ((lo + hi) / 2)[:2]
        if rc is None: rc = np.array([cx, cy, 0])
        if abs(rc[0] - cx) / max(hi[0] - lo[0], 1e-3) > abs(rc[1] - cy) / max(hi[1] - lo[1], 1e-3): ax, s_ = 0, np.sign(rc[0] - cx) or 1
        else: ax, s_ = 1, np.sign(rc[1] - cy) or 1
        face = hi[ax] if s_ > 0 else lo[ax]; other = 1 - ax
        def inside(x, y, ax=ax, s_=s_, face=face, lo=lo, hi=hi, other=other):
            a = x if ax == 0 else y; b = y if ax == 0 else x
            return ((a - face) * s_ > 0.002) & ((a - face) * s_ < 0.90) & (b > lo[other]) & (b < hi[other])
        hits = _intruders(geo, inside, {deco.name} if deco else set(), zlo=0.03, zhi=1.0)
        near = []
        for n, _k in hits:
            ff = [c for c in family(bpy.data.objects[n]) if c.type == 'MESH' and geo.get(c) is not None]
            pts = np.concatenate([geo.get(c)['co'] for c in ff]); pts = pts[(pts[:, 2] > 0.03) & (pts[:, 2] < 1.0)]; pts = pts[inside(pts[:, 0], pts[:, 1])]
            if len(pts): near.append(dict(root=n, pkg=owner_pkg(owner, n), clear_m=round(float(np.min(np.abs(pts[:, ax] - face))), 3)))
        # the Utility door leaf sweep against the appliance front zone
        res['washer'].append(dict(appliance=f'Utility / Drying – Decor appliance {k + 1} (V7 appliance enamel)', box=[[round(float(v), 3) for v in lo], [round(float(v), 3) for v in hi]],
                                  front=('+' if s_ > 0 else '-') + 'xy'[ax], front_face=round(float(face), 3),
                                  obstacles_within_0_9m=sorted(near, key=lambda d: d['clear_m'])[:10], front_clear_m=min([d['clear_m'] for d in near], default=0.9)))
    for r, lin, leaf, fam in _door_parts(r"Door Maid's Room – Utility / Drying$"):
        if lin is None: continue
        gl = geo.get(lin); lo, hi = gl['lo'], gl['hi']
        along = 0 if (hi[0] - lo[0]) > (hi[1] - lo[1]) else 1
        for sgn in (-1, 1):
            if along == 0: zone = (lo[0], hi[0], (lo[1] - 0.9, lo[1]) if sgn < 0 else (hi[1], hi[1] + 0.9))
            else: zone = ((lo[0] - 0.9, lo[0]) if sgn < 0 else (hi[0], hi[0] + 0.9), lo[1], hi[1])
            if along == 0:
                x0, x1, (y0, y1) = zone
            else:
                (x0, x1), y0, y1 = zone
            def inside(x, y, x0=x0, x1=x1, y0=y0, y1=y1): return (x > x0 + 0.03) & (x < x1 - 0.03) & (y > y0) & (y < y1)
            hits = _intruders(geo, inside, {r.name} | {o.name for o in fam}, zhi=1.9)
            res['maid_door'].append(dict(door=r.name, side=('-' if sgn < 0 else '+') + 'xy'[1 - along], zone=[round(float(v), 3) for v in (x0, y0, x1, y1)],
                                         obstacles=[dict(root=n, verts=k, pkg=owner_pkg(owner, n)) for n, k in hits[:10]], clear_0_9m=not hits))
    return res

# =============================================================================================== report
def md_table(rows, cols, limit=60):
    if not rows: return '_none_\n'
    s = '| ' + ' | '.join(cols) + ' |\n|' + '---|' * len(cols) + '\n'
    for r in rows[:limit]: s += '| ' + ' | '.join(str(r.get(c, '')).replace('|', '/') for c in cols) + ' |\n'
    if len(rows) > limit: s += f'\n... {len(rows) - limit} more in audit/integration_checks.json\n'
    return s


def main():
    a = args(); work = os.path.expanduser(a.workdir); idir = os.path.expanduser(a.idir) if a.idir else os.path.join(work, 'out', 'integration')
    B = json.load(open(os.path.join(idir, 'build_log.json'))); owner = B['owner']
    t = time.time(); bpy.ops.wm.open_mainfile(filepath=os.path.expanduser(a.blend)); print('opened', round(time.time() - t, 1), flush=True)
    dg = bpy.context.evaluated_depsgraph_get(); geo = Geo(dg)
    R = {}; T = {}
    if a.only != 'abcdefghij' and os.path.exists(a.json):          # partial run: keep the other checks' results
        R = {k: v for k, v in json.load(open(a.json)).items() if k != 'timings' and not (k.endswith('_error') and k[0] in a.only)}
    def run(k, f):
        if k not in a.only: return
        t = time.time()
        try: R[k] = f()
        except Exception:
            import traceback; tb = traceback.format_exc(); print(tb, flush=True); R[k + '_error'] = tb.strip().split('\n')[-3:]
        T[k] = round(time.time() - t, 1); print(f'check {k}: {T[k]}s', flush=True)
        json.dump(R, open(a.json, 'w'), indent=1, ensure_ascii=False, default=str)
    run('a', lambda: None)
    ab = check_ab(B, os.path.join(idir, 'reports'), os.path.join(work, 'stage', 'committed')) if ('a' in a.only or 'b' in a.only) else (None, None, None)
    if ab[0] is not None: R['a'], R['b'], R['b_multi'] = ab
    run('c', lambda: check_c(owner, geo)); run('d', lambda: check_d(owner, geo)); run('e', lambda: check_e(owner, geo))
    run('f', lambda: check_f(geo)); run('g', check_g); run('h', check_h); run('i', lambda: check_i(owner, geo)); run('j', lambda: check_h_families(owner))   # j empties the scene: last
    R['timings'] = T
    for k in [k for k in R if k.endswith('_error')]: print('CHECK ERROR', k, R[k], flush=True)
    json.dump(R, open(a.json, 'w'), indent=1, ensure_ascii=False, default=str)
    write_md(a.md, B, R)


def write_md(path, B, R):
    errs = {k: v for k, v in R.items() if k.endswith('_error')}
    L = ['# Integration report: v5 + every v7/v8 package -> v8.blend\n',
         f"Built {B.get('finished', '?')} by tools/integrate.py from tools/integration_manifest.json. Module time {B.get('module_seconds')} s, "
         f"total build {B.get('total_seconds')} s. Checks: tools/integration_checks.py (raw data: audit/integration_checks.json).\n",
         ''.join(f'\n> **check {k[0]} failed:** `{" / ".join(v)}`\n' for k, v in errs.items()),
         '## Build\n', md_table([dict(i=r['index'], module=r['module'], commit=(r.get('sha') or '')[:9], status=r.get('status'), s=r.get('seconds'),
                                      created=r.get('created'), removed=r.get('removed'), moved=r.get('moved')) for r in B['modules']],
                                ['i', 'module', 'commit', 'status', 's', 'created', 'removed', 'moved']),
         '\n### Global steps\n```\n' + json.dumps(B.get('global', {}), indent=1)[:3000] + '\n```\n']
    a = R.get('a') or {}
    L.append('## (a) Modules that raised / skipped work\n')
    for x in a.get('raised', []): L.append(f"- **{x['module']} RAISED** `{x['exception']}`\n  ```\n  " + '\n  '.join(x['where']) + '\n  ```\n')
    for x in a.get('skipped', []): L.append(f"- {x['module']} ({x['n']} flags): " + '; '.join(i[:160] for i in x['items'][:12]) + '\n')
    L.append('\n**Targets a package expected (from its committed log) that an earlier module had already removed:**\n\n')
    L.append(md_table(a.get('expected_missing', []), ['module', 'name', 'removed_earlier_by']))
    L.append('\n## (b) Objects created by one package and removed / moved / re-materialled by a later one\n\n')
    L.append(md_table(R.get('b') or [], ['kind', 'name', 'created_by', 'by', 'd'], 120))
    mm = R.get('b_multi') or {}
    L.append(f'\n**Base objects moved by more than one package** ({len(mm)}):\n\n' + md_table([dict(name=k, modules=', '.join(v)) for k, v in sorted(mm.items())], ['name', 'modules'], 80))
    if 'c' in R:
        pp, ww = R['c']
        L.append(f'\n## (c) Intersections\n\n### Between packages ({len(pp)}; depth = deepest vertex of one inside the other)\n\n' + md_table(pp, ['a', 'a_pkg', 'b', 'b_pkg', 'depth_mm', 'tri_pairs', 'at'], 120))
        L.append(f'\n### Package meshes into Walls ({len(ww)}, depth >= 4 mm)\n\n' + md_table(ww, ['obj', 'pkg', 'depth_mm', 'tri_pairs', 'at'], 120))
    if 'd' in R: L.append(f"\n## (d) Floating objects ({len(R['d'])}: no other geometry within 10 mm)\n\n" + md_table(R['d'], ['root', 'pkg', 'nearest_mm', 'z_min', 'at'], 120))
    if 'e' in R: L.append(f"\n## (e) Duplicates in the same spot ({len(R['e'])})\n\n" + md_table(R['e'], ['a', 'a_pkg', 'b', 'b_pkg', 'centre_dist_mm', 'size_a', 'size_b', 'at']))
    if 'f' in R: L.append(f"\n## (f) Walls horizontal faces z 1.90-2.39 inside a door-lining footprint ({len(R['f'])})\n\n" + md_table(R['f'], ['lining', 'z', 'facing', 'at', 'area_cm2'], 120))
    if 'g' in R:
        li, em = R['g']
        L.append(f'\n## (g) Lights / emissives not at 2700 K\n\n### Lights ({len(li)})\n\n' + md_table(li, ['light', 'kelvin', 'how', 'candle', 'energy'], 120))
        L.append(f'\n### Emissive materials ({len(em)}; unverified = textured colour)\n\n' + md_table(em, ['material', 'kelvin', 'how', 'candle', 'strength', 'unverified', 'used_by'], 120))
    if 'h' in R: L.append(f"\n## (h) Same-name materials with different colours ({len(R['h'])})\n\n" + md_table(R['h'], ['name', 'spread_8bit', 'variants', 'users'], 80))
    if 'j' in R:
        L.append('\n### Finish families across packages (different names, same finish; STYLE.md: one shared material per family)\n\n')
        for f in R['j']:
            L.append(f"- **{f['family']}**: {f['n']} materials, median {f['median']}, spread {f['spread_8bit']}/255; outliers (> 24 from median):\n")
            for o in f['outliers']: L.append(f"  - `{o['material']}` {o['hex']} (dev {o['dev']}) used by {', '.join(o['packages'][:4])}\n")
    if 'i' in R:
        I = R['i']
        L.append('\n## (i) Utility door after v8_walkin_pantry moved it 0.371 m south (wallfix SWING_FLIP, C utility tall cupboard)\n\n### Door swing\n\n')
        for d in I['doors']: L.append('- ' + json.dumps(d, ensure_ascii=False) + '\n')
        L.append('\n### Washer front clearance (0.9 m zone)\n\n' + (''.join('- ' + json.dumps(d, ensure_ascii=False) + '\n' for d in I['washer']) or '_no washer object found_\n'))
        L.append("\n### Maid's door: 0.9 m clear approach each side\n\n" + (''.join('- ' + json.dumps(d, ensure_ascii=False) + '\n' for d in I['maid_door']) or "_no maid's door found_\n"))
    open(path, 'w').write(''.join(L)); print('wrote', path)


if __name__ == '__main__':
    main()
