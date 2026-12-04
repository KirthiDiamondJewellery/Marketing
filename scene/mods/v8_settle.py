"""v8 SETTLE: generic physical-plausibility pass. Run it AFTER every other v7/v8 mod.

    python3 mods/v8_settle.py <in.blend> <out.blend> [--report path.json]   # opens in.blend, apply(), saves out.blend
    import v8_settle; rep = v8_settle.apply(log=print)                     # on whatever blend is open; returns the report dict

Nothing is hand-placed. Every free-standing furniture/decor root (an un-parented Empty or Mesh with mesh descendants) is classified
by name and collection, then three passes run in this order:

  1. WALLS   (run again after OVERLAP, since a nudge can unblock a push) For each movable root whose geometry intersects a wall solid ('Walls' plus wall-like cladding, partitions and piers),
             search the smallest axis-aligned push (+-X, +-Y) that clears the wall. If the penetration is 5 mm .. 20 cm, push it out
             so it clears by 1 cm, but only when the pushed copy creates no new overlap (>1 cm) with walls, doors or other pieces.
             Otherwise it is logged as 'blocked'.
  2. OVERLAP Furniture-furniture interpenetration (BVH overlap, depth measured as the smallest clearing push, > 1 cm). Every pair is
             logged. A pair is fixed only when it is simple: the smaller piece is movable, the push is <= 15 cm and clears it without a new
             collision.
  3. SUPPORT Lowest pieces first. Contact points (vertices within 1 cm of the piece's bottom) are ray-cast down and up against floors,
             rugs, built-ins and other pieces. Gap 3 mm .. 15 cm -> drop onto the support. Sunk > 3 mm (up to 15 cm) below an upward
             facing support surface -> raise. Rugs/mats are soft: sinking into the pile is allowed and they only move when > 1 cm off.

A piece that moves carries what rests on it (contact points that land on it) and any un-parented light inside its bounding box (bedside
lamp bulbs). Names starting 'v7'/'v8' only ever move in the SUPPORT pass when they float. Doors, built-ins, kitchen cabinets, bathroom
fixtures, wall-mounted items, lights, curtains and structure are never moved (some are still checked and logged).
Review fixes (targeted(), round 1): Bedroom 1 armchair hidden + nightstand 2 cm off the bed; dining rug sized 0.65 m past the table;
master plant re-potted (35 cm) on the window-wall side clear of the curtains; family plant #137 removed; living pouf 12 cm clear of the chair.
Rug pile: a piece fully on a rug sits 1.5 mm into it; a piece straddling a rug edge is logged.
Log-only checks: fixtures/built-ins inside walls, pieces overlapping an opening, and doors whose 0.6 m approach leaves < min(0.8 m, opening-0.1 m) clear passage.
apply() is idempotent: after one run every residual is below the thresholds, so a second run moves nothing.
"""
import bpy, json, math, os, re, sys, time, traceback
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

LOG = print
ERRORS = []
EPS_FLOAT = 0.003      # gap / sink tolerance
MAX_DROP = 0.15        # largest float we close
MAX_SINK = 0.15
WALL_MIN, WALL_MAX = 0.005, 0.20
CLEAR = 0.01           # clearance after a wall push / nudge
OVL_MIN = 0.01         # furniture interpenetration that matters
NUDGE_MAX = 0.15
CONTACT_BAND = 0.01
SOFT_MOVE = 0.01       # rugs only move when more than this off
RUG_PILE = 0.0015      # furniture on a rug sinks this far into the pile

W = lambda s: re.compile(r'(?<![a-z0-9])(' + s + r')(?![a-z0-9])', re.I)
RE_WALLMOUNT = W(r'wall|wall-hung|hung|mounted|mirror|sconce|shelf|art|gallery|frame|picture|textile|relief|miniature|clock|tv|'
                 r'towel|roll holder|hook|rails?|curtains?|blinds?|chik|pendant|fan|light|fixture|downlight|strip|track|spot|chandelier|lantern pendant')
RE_STRUCT = W(r'beam|rafter|plate|skirting|arch|architrave|lining|pier|spandrel|partition|return wall|panel|mosaic|cove|graze|ceiling|ceilings|'
              r'door|doors|window|vent|threshold|balustrade|railing|swing|jhoola|root|drain|walls|slab|openings|camera|sun|world')
RE_BUILTIN = W(r'built-in|builtin|fitout|island|waterfall|counter|worktop|cabinets?|wardrobe|shelves|drawers|window seat|decor|bar')
RE_FIXTURE = W(r'wc|bidet|shower|screen|vanity|washstand|basin|vessel|spout|mixer|tub|bathtub|sink|hob|oven|fridge')
RE_BATH_LOOSE = W(r'mat|bin|basket|plant|stool|vase|candle|tray|brush holder|olive|branches|pot|stool')
RE_SOFT = W(r'rug|dhurrie|mat|runner|carpet')
RE_PLANTED = W(r'shrub')
RE_FOLIAGE = re.compile(r'leaf|leaves|fern|foliage|frond|stem|branch|grass|twig|flower|petal|bloom', re.I)
RE_NOCOLLIDE = W(r'skirting')
RE_CURTAIN = W(r'curtains?|blinds?|chik')
RE_WALLSOLID = W(r'brick tv wall|accent wall|return wall|partition( east| west| north| south)?|arch pier( north| south| east| west)?|arch spandrel')


def _short(n): return n


def _coll(o):
    return o.users_collection[0].name if o.users_collection else ''


def _meshes(root):
    out = []
    for o in [root] + list(root.children_recursive):
        if o.type == 'MESH' and not o.hide_render and not o.hide_get():
            out.append(o)
    return out


def classify(o):
    """-> (kind, why). kinds: wall, floor, door, light, movable, soft, static, ignore"""
    n = o.name; low = n.lower(); col = _coll(o)
    if o.type == 'LIGHT': return 'light', 'light'
    if o.type not in ('EMPTY', 'MESH'): return 'ignore', o.type.lower()
    if n == 'Walls' or RE_WALLSOLID.search(n):
        return 'wall', 'wall solid'
    if n.startswith('Floor') and col == 'Structure': return 'floor', 'floor'
    if n == 'Openings' or (o.parent is None and col == 'Structure'): return 'static', 'structure'
    if not _meshes(o): return 'ignore', 'no geometry'
    if n.startswith('v8_') and not n.startswith('v8_settle'): return 'static', 'built by another v8 package (obstacle, never moved)'
    if o.parent is None and o.location.length < 1e-6 and o.type == 'EMPTY' or (o.type == 'MESH' and o.location.length < 1e-6):
        return 'static', 'world-assembled (origin at 0,0,0)'
    if RE_STRUCT.search(n): return 'static', 'structure/door/beam/ceiling'
    if RE_WALLMOUNT.search(n): return 'static', 'wall-mounted/hung/light'
    if RE_SOFT.search(n): return 'soft', 'floor covering'
    if RE_FIXTURE.search(n): return 'static', 'bathroom/kitchen fixture'
    if ('Bath' in col or 'Powder' in col) and not RE_BATH_LOOSE.search(n): return 'static', 'bathroom fixture'
    if RE_BUILTIN.search(n): return 'static', 'built-in'
    if RE_PLANTED.search(n): return 'static', 'planted in bed'
    return 'movable', 'free-standing'


class Item:
    def __init__(self, root, kind, why, dg):
        self.root = root; self.name = root.name; self.kind = kind; self.why = why
        self.vn = root.name.startswith(('v7', 'v8'))
        vs, ts, fol, off = [], [], [], 0
        for o in _meshes(root):
            eo = o.evaluated_get(dg)
            try: me = eo.to_mesh()
            except RuntimeError: continue
            n = len(me.vertices)
            if n:
                co = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', co)
                M = np.array(o.matrix_world, dtype=np.float64); co = co.reshape(-1, 3).astype(np.float64) @ M[:3, :3].T + M[:3, 3]
                me.calc_loop_triangles(); lt = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', lt)
                vs.append(co); ts.append(lt.reshape(-1, 3) + off); off += n
                f = bool(RE_FOLIAGE.search(o.name) or any(m and RE_FOLIAGE.search(m.name) for m in o.data.materials))
                fol.append(np.full(len(lt) // 3, f))
            eo.to_mesh_clear()
        self.v = np.concatenate(vs) if vs else np.zeros((0, 3)); self.t = np.concatenate(ts) if ts else np.zeros((0, 3), np.int32)
        self.fol = np.concatenate(fol) if fol else np.zeros(0, bool)
        self.moved = Vector((0, 0, 0)); self._tree = None
        self._aabb()

    def _aabb(self):
        if len(self.v): self.mn, self.mx = self.v.min(0), self.v.max(0)
        else: self.mn = self.mx = np.zeros(3)

    def tree(self, shift=None):
        if shift is None:
            if self._tree is None: self._tree = BVHTree.FromPolygons(self.v.tolist(), self.t.tolist(), all_triangles=True, epsilon=0.0)
            return self._tree
        return BVHTree.FromPolygons((self.v + np.asarray(shift)).tolist(), self.t.tolist(), all_triangles=True, epsilon=0.0)

    def solid(self):
        """the same piece without foliage (leaves may brush a wall; the pot/body decides the penetration class)"""
        if not self.fol.any() or self.fol.all(): return self
        s = Item.__new__(Item); s.__dict__.update(self.__dict__); s.t = self.t[~self.fol]; s.fol = np.zeros(len(s.t), bool); s._tree = None
        used = np.unique(s.t); s.mn, s.mx = s.v[used].min(0), s.v[used].max(0); return s

    def shift(self, d):
        d = Vector(d); self.root.location += d; self.v = self.v + np.asarray(d); self._tree = None; self.moved += d; self._aabb()

    @property
    def vol(self): e = np.maximum(self.mx - self.mn, 0.01); return float(e[0] * e[1] * e[2])

    @property
    def flat(self): return (self.mx[2] - self.mn[2]) < 0.035


def _aabb_hit(a, b, pad=0.0, shift=(0, 0, 0)):
    s = np.asarray(shift)
    return bool(np.all(a.mn + s - pad <= b.mx) and np.all(b.mn - pad <= a.mx + s))


def _hits(ta, tb):
    return len(ta.overlap(tb)) > 0


DIRS = [Vector((1, 0, 0)), Vector((-1, 0, 0)), Vector((0, 1, 0)), Vector((0, -1, 0))]
STEPS = [0.005, 0.01, 0.02, 0.035, 0.05, 0.075, 0.1, 0.13, 0.16, 0.2, 0.25, 0.3]


def _clear_push(it, others, max_d=0.3, every=False):
    """smallest axis push that removes every overlap of `it` with the Items in `others`.
    -> (depth, dir) with depth refined to ~1 mm (None when nothing clears within max_d); every=True -> {dir index: depth or None}"""
    res = {}
    for k, d in enumerate(DIRS):
        lo = 0.0; hi = None
        for s in STEPS:
            if s > max_d: break
            sh = d * s; t = it.tree(sh)
            if not any(_aabb_hit(it, o, 0.002, sh) and _hits(t, o.tree()) for o in others): hi = s; break
            lo = s
        if hi is not None:
            for _ in range(5):
                m = (lo + hi) / 2; sh = d * m; t = it.tree(sh)
                if any(_aabb_hit(it, o, 0.002, sh) and _hits(t, o.tree()) for o in others): lo = m
                else: hi = m
        res[k] = hi
    if every: return res
    ok = [(v, k) for k, v in res.items() if v is not None]
    if not ok: return (None, None)
    v, k = min(ok); return (v, DIRS[k].copy())


class Scene:
    def __init__(self):
        dg = bpy.context.evaluated_depsgraph_get()
        self.items = []; self.walls = []; self.floors = []; self.doors = []; self.lights = []; self.checked = []
        for o in bpy.data.objects:
            if o.parent is not None: continue
            if o.name not in bpy.context.scene.objects: continue
            if o.hide_render and o.hide_viewport: continue
            kind, why = classify(o)
            if kind == 'light': self.lights.append(o); continue
            if kind == 'ignore': continue
            it = Item(o, kind, why, dg)
            if not len(it.t): continue
            if kind == 'wall': self.walls.append(it)
            elif kind == 'floor': self.floors.append(it)
            elif o.name == 'Openings':
                for c in o.children:   # each opening (door, window, balustrade) as its own obstacle
                    ci = Item(c, 'door', 'opening', dg)
                    if len(ci.t): self.doors.append(ci)
            else: self.items.append(it)
        self.by_name = {i.name: i for i in self.items}
        self.log = {}; self.hidden = []; self.removed = []; self.created = []

    # --- helpers -------------------------------------------------------------------------------------------------------------------
    def rec(self, it, **kw):
        r = self.log.setdefault(it.name, {'name': it.name, 'kind': it.kind, 'class': it.why, 'actions': []})
        if 'action' in kw: r['actions'].append({k: v for k, v in kw.items()})
        return r

    def supports_for(self, it):
        return [o for o in self.items + self.floors if o is not it]

    def _ray(self, it, p, d, maxd, pool):
        best = None
        for o in pool:
            if o is it: continue
            if not (o.mn[0] - 1e-4 <= p[0] <= o.mx[0] + 1e-4 and o.mn[1] - 1e-4 <= p[1] <= o.mx[1] + 1e-4): continue
            h = o.tree().ray_cast(p, d, maxd)
            if h[0] is not None and (best is None or h[3] < best[3]): best = (h[0], h[1], o, h[3])
        return best

    def contacts(self, it, n=160):
        v = it.v; z0 = it.mn[2]; c = v[v[:, 2] <= z0 + CONTACT_BAND]
        if len(c) > n:
            # spread: keep extremes of the footprint plus a uniform sample
            idx = set(np.argmin(c, 0)[:2].tolist() + np.argmax(c, 0)[:2].tolist())
            idx |= set(np.linspace(0, len(c) - 1, n).astype(int).tolist()); c = c[sorted(idx)]
        return c

    def support_of(self, it):
        """-> dict(gap, sink, sup) gap: smallest clearance down to a support (None = nothing within 0.5 m)."""
        pool = self.supports_for(it)
        gaps, sinks, sups, soft = [], [], {}, []
        softpool = [o for o in pool if o.kind == 'soft']
        for p in self.contacts(it):
            p = Vector(p)
            h = self._ray(it, p + Vector((0, 0, EPS_FLOAT)), Vector((0, 0, -1)), 0.5, pool)
            if h:
                g = p.z - h[0].z; gaps.append(g); sups[h[2].name] = sups.get(h[2].name, 0) + 1
            u = self._ray(it, p - Vector((0, 0, 0.0005)), Vector((0, 0, 1)), MAX_SINK + 0.02,
                          [o for o in pool if o.kind != 'soft'])
            if u and u[1].z > 0.3: sinks.append(u[0].z - p.z)
            if it.kind != 'soft':   # how deep this contact point sits in a rug's pile (None = not on a rug)
                w = self._ray(it, p - Vector((0, 0, 0.0005)), Vector((0, 0, 1)), 0.05, softpool)
                soft.append((w[0].z - p.z, w[2].name) if w and w[1].z > 0.3 else None)
        sup = max(sups, key=sups.get) if sups else None
        return {'gap': min(gaps) if gaps else None, 'sink': max(sinks) if sinks else 0.0, 'sup': sup, 'soft': soft}

    def dependents(self, it, seen=None):
        """movable/soft items whose contact points land on `it` (things resting on it), recursively."""
        seen = seen if seen is not None else {it.name}
        out = []
        for o in self.items:
            if o.name in seen or o.kind == 'static': continue
            if not _aabb_hit(o, it, 0.02): continue
            if o.mn[2] < it.mx[2] - 0.25 and not o.flat: continue  # must sit in the top region of `it`
            c = self.contacts(o, 40); onit = 0
            for p in c:
                h = self._ray(o, Vector(p) + Vector((0, 0, EPS_FLOAT)), Vector((0, 0, -1)), 0.05, self.supports_for(o))
                if h and h[2] is it: onit += 1
            if onit >= max(1, len(c) // 3):
                seen.add(o.name); out.append(o); out += self.dependents(o, seen)
        return out

    def lights_in(self, its):
        out = []
        for L in self.lights:
            p = np.array(L.matrix_world.translation)
            for it in its:
                if np.all(p >= it.mn - 0.02) and np.all(p <= it.mx + 0.02): out.append(L); break
        return out

    def move(self, it, d, why, carry=True):
        group = [it] + (self.dependents(it) if carry else [])
        lights = self.lights_in(group)
        for g in group:
            g.shift(d); self.rec(g, action=why if g is it else f'carried ({why} of {it.name})', dx=round(d.x, 4), dy=round(d.y, 4), dz=round(d.z, 4),
                                 dist=round(d.length, 4))
        for L in lights:
            L.location += d
            self.log.setdefault(L.name, {'name': L.name, 'kind': 'light', 'class': 'light', 'actions': []})['actions'].append(
                {'action': f'carried with {it.name}', 'dx': round(d.x, 4), 'dy': round(d.y, 4), 'dz': round(d.z, 4), 'dist': round(d.length, 4)})
        return group

    def colliders(self, it, exclude=()):
        """everything `it` must not newly intersect: walls, openings, other non-soft items."""
        ex = set(exclude) | {it.name}
        return self.walls + self.doors + [o for o in self.items if o.name not in ex and o.kind != 'soft' and not o.flat and not RE_NOCOLLIDE.search(o.name)]

    def _overlapping(self, it, pool, shift=(0, 0, 0)):
        t = it.tree(shift) if any(shift) else it.tree()
        return [o for o in pool if _aabb_hit(it, o, 0.002, shift) and _hits(t, o.tree())]

    def _stacked(self, a, b):
        """pairs where one rests on the other, or z-ranges barely overlap: not interpenetration"""
        zo = min(a.mx[2], b.mx[2]) - max(a.mn[2], b.mn[2])
        if zo < 0.02: return True
        for x, y in ((a, b), (b, a)):
            if abs(x.mn[2] - y.mx[2]) < 0.02 or x.mn[2] >= y.mx[2] - 0.06 and x.vol < y.vol: return True
        return False

    # --- passes ----------------------------------------------------------------------------------------------------------------------
    def new_hits(self, it, push):
        """colliders `it` would newly hit after `push`. Leaves brushing a curtain do not count (fabric)."""
        before = set(o.name for o in self._overlapping(it, self.colliders(it)))
        new = [o for o in self._overlapping(it, self.colliders(it), tuple(push)) if o.name not in before]
        sol = it.solid()
        if sol is not it:
            new = [o for o in new if not (RE_CURTAIN.search(o.name) and not self._overlapping(sol, [o], tuple(push)))]
        return [o.name for o in new]

    def pass_walls(self):
        for it in self.items:
            if it.kind != 'movable': continue
            hit = self._overlapping(it, self.walls)
            if not hit: continue
            full = _clear_push(it, hit, WALL_MAX + 0.12, every=True)
            sol = it.solid()
            if sol is not it:   # foliage piece: classify by the pot/body, push by the whole plant (leaves at most 10 cm deeper)
                shit = self._overlapping(sol, self.walls)
                body = _clear_push(sol, shit, WALL_MAX + 0.05, every=True) if shit else {k: 0.0 for k in full}
            else: body = full
            opts = []
            for k in full:
                ds, df = body[k], full[k]
                if ds is None or ds > WALL_MAX: continue
                dep = df if df is not None and df <= ds + 0.10 else ds
                opts.append((dep, k))
            opts.sort()
            r = self.rec(it)
            if not opts:
                r['actions'].append({'action': 'wall penetration > 20 cm, not moved (log only)', 'walls': [h.name for h in hit]}); continue
            if opts[0][0] < WALL_MIN: continue
            if it.vn:
                r['actions'].append({'action': 'wall penetration (v7/v8 piece, log only)', 'depth': round(opts[0][0], 4)}); continue
            tried = []
            for dep, k in opts:
                if dep > opts[0][0] + 0.10: break   # never take a detour much longer than the real penetration
                push = DIRS[k] * (dep + CLEAR); new = self.new_hits(it, push)
                if not new:
                    self.move(it, push, f'pushed out of wall ({dep * 100:.1f} cm deep, +1 cm clearance)'); break
                tried.append({'dir': list(DIRS[k]), 'depth': round(dep, 4), 'blocked_by': new})
            else:
                r['actions'].append({'action': 'wall push blocked (would collide), log only', 'tried': tried})

    def pass_overlap(self):
        pool = [o for o in self.items if o.kind != 'soft' and not o.flat and not RE_NOCOLLIDE.search(o.name)
                and not (o.kind == 'static' and o.why.startswith('wall-mounted') and RE_CURTAIN.search(o.name))]
        self.embedded = set()
        pairs = []
        for i, a in enumerate(pool):
            for b in pool[i + 1:]:
                if a.kind == 'static' and b.kind == 'static': continue
                if not _aabb_hit(a, b, 0.0) or self._stacked(a, b): continue
                if _hits(a.tree(), b.tree()):
                    # resting contact, not interpenetration: lifting the smaller (movable) piece 4 mm clears it (e.g. a vase standing on a
                    # worktop that is part of one big fit-out object). Any sink is handled by the support pass.
                    up, dn = (a, b) if (b.kind == 'static' or (a.vol <= b.vol and a.kind != 'static')) else (b, a)
                    if not _hits(up.tree((0, 0, 0.004)), dn.tree()): continue
                    pairs.append((a, b))
        self.pairs = []
        cnt = {}
        for a, b in pairs: cnt[a.name] = cnt.get(a.name, 0) + 1; cnt[b.name] = cnt.get(b.name, 0) + 1
        for a, b in pairs:
            small, big = (a, b) if (a.vol <= b.vol and a.kind != 'static') or b.kind == 'static' else (b, a)
            depth, d = _clear_push(small, [big], 0.3)
            entry = {'a': a.name, 'b': b.name, 'depth': None if depth is None else round(depth, 4), 'action': 'log'}
            self.pairs.append(entry)
            if depth is not None and depth <= OVL_MIN: entry['action'] = 'ok (<= 1 cm)'; continue
            if big.kind == 'static' and (depth is None or depth > NUDGE_MAX): self.embedded.add(small.name)
            sup = self.support_of(small)['sup']
            if sup in self.by_name and self.by_name[sup].kind != 'static':
                entry['action'] = f'logged, {small.name} rests on {sup} (moves only with it)'
                self.rec(small, action='interpenetration logged', other=big.name, depth=entry['depth']); continue
            simple = (depth is not None and depth <= NUDGE_MAX and small.kind == 'movable' and not small.vn and cnt[small.name] == 1)
            if not simple:
                entry['action'] = 'logged, not simple (' + ('depth > 15 cm' if depth is None or depth > NUDGE_MAX else
                                                            'smaller piece not movable' if small.kind != 'movable' or small.vn else 'multiple overlaps') + ')'
                self.rec(small, action='interpenetration logged', other=big.name, depth=entry['depth']); continue
            push = d * (depth + CLEAR)
            new = self.new_hits(small, push)
            if new:
                entry['action'] = 'logged, nudge blocked by ' + ', '.join(new)
                self.rec(small, action='interpenetration logged (nudge blocked)', other=big.name, depth=entry['depth']); continue
            self.move(small, push, f'nudged clear of {big.name} ({depth * 100:.1f} cm overlap, +1 cm)')
            entry['action'] = f'nudged {small.name} by {round(depth + CLEAR, 4)} m'

    def pass_support(self):
        order = sorted([o for o in self.items if o.kind in ('movable', 'soft')], key=lambda o: (o.kind != 'soft', o.mn[2]))
        for it in order:
            s = self.support_of(it); r = self.rec(it)
            r['support'] = s['sup']; r['gap'] = None if s['gap'] is None else round(s['gap'], 4); r['sink'] = round(s['sink'], 4)
            tol = SOFT_MOVE if it.kind == 'soft' else EPS_FLOAT
            if it.name in self.embedded and (s['sink'] > tol or (s['gap'] or 0) > tol):
                r['actions'].append({'action': 'embedded in a built-in/fixture, support not adjusted (log only)', 'sink': round(s['sink'], 4)}); continue
            if s['sink'] > tol:
                if s['sink'] <= MAX_SINK and not it.vn:
                    self.move(it, Vector((0, 0, s['sink'])), f'raised out of {s["sup"] or "support"} ({s["sink"] * 100:.1f} cm sunk)')
                else:
                    r['actions'].append({'action': 'sunk, not moved (log only)', 'sink': round(s['sink'], 4)})
                continue
            # rug pile: a piece fully on a rug sits RUG_PILE into it (contact shadow, no buried feet); a piece straddling the rug edge is logged
            sp = s.get('soft') or []
            on = [x for x in sp if x is not None]
            if on and len(on) == len(sp):
                d = min(x[0] for x in on) - RUG_PILE
                if d > EPS_FLOAT and not it.vn:
                    self.move(it, Vector((0, 0, d)), f'seated {RUG_PILE * 1000:.1f} mm into the pile of {on[0][1]} (was {(d + RUG_PILE) * 100:.1f} cm deep)'); continue
            elif on and len(on) < len(sp) and max(x[0] for x in on) > EPS_FLOAT:
                rg = self.by_name.get(on[0][1]); cov = None
                if rg is not None and re.search(r'\bbed\b', it.name, re.I):
                    rmn, rmx = _body_bb(rg)    # along the bed (the rug is wider than the bed across it): the smaller per-axis cover
                    cov = min(max(0.0, min(it.mx[ax], rmx[ax]) - max(it.mn[ax], rmn[ax])) / (it.mx[ax] - it.mn[ax]) for ax in (0, 1))
                if cov is not None and cov >= 0.66:
                    r['actions'].append({'action': f'bed: rug runs under the lower {cov * 100:.0f}% (foot legs on, head legs off by design)', 'rug': on[0][1], 'on': len(on), 'of': len(sp)})
                else:
                    r['actions'].append({'action': 'straddles a rug edge (some feet on the rug, some off), log only' + (f' (rug under {cov * 100:.0f}% of the bed)' if cov is not None else ''), 'rug': on[0][1], 'on': len(on), 'of': len(sp)})
            g = s['gap']
            if g is not None and tol < g <= MAX_DROP:
                self.move(it, Vector((0, 0, -g)), f'dropped onto {s["sup"]} ({g * 100:.1f} cm gap)')
            elif g is not None and g > MAX_DROP and g < 0.5:
                r['actions'].append({'action': 'floats > 15 cm, not moved (log only)', 'gap': round(g, 4)})

    def check_static(self):
        """log-only checks of fixtures/built-ins against walls (e.g. a WC in the wall)."""
        for it in self.items:
            if it.kind != 'static' or it.why not in ('bathroom/kitchen fixture', 'bathroom fixture', 'built-in'): continue
            hit = self._overlapping(it, self.walls)
            if not hit: continue
            depth, _ = _clear_push(it, hit, 0.25)
            if depth is None or depth >= WALL_MIN:
                self.rec(it, action='fixture/built-in in wall (log only, never moved)', depth=None if depth is None else round(depth, 4))

    def check_doorways(self):
        """log-only: a door is 'blocked' when, within 0.6 m in front of its threshold on either side, pieces leave no clear passage
        as wide as min(0.8 m, opening - 0.1 m). Uses the threshold/sill child (doors are modelled standing open)."""
        self.doorways = []; self.doorways_ext = []
        for op in bpy.data.objects.get('Openings').children if bpy.data.objects.get('Openings') else []:
            if not re.match(r'(sliding )?door', re.sub(r'^v8_wallfix ', '', op.name), re.I): continue
            th = [c for c in op.children_recursive if c.type == 'MESH' and re.search(r'threshold|sill', c.name, re.I)]
            if not th: continue
            ws = np.array([list(th[0].matrix_world @ Vector(b)) for b in th[0].bound_box]); mn, mx = ws.min(0), ws.max(0)
            e = mx - mn; ax = 0 if e[0] < e[1] else 1; wa = 1 - ax; width = float(e[wa])
            need = min(0.8, width - 0.1)
            for side, (z0, z1) in (('a', (mn[ax] - 0.6, mn[ax])), ('b', (mx[ax], mx[ax] + 0.6))):
                lo = np.array([0.0, 0.0, 0.05]); hi = np.array([0.0, 0.0, 1.9])
                lo[ax], hi[ax] = z0, z1; lo[wa], hi[wa] = mn[wa], mx[wa]
                blocks = []
                for it in self.items:
                    if it.kind == 'soft' or it.flat or RE_CURTAIN.search(it.name) or (it.kind == 'static' and it.why.startswith(('world', 'structure'))): continue
                    if not (np.all(it.mn <= hi) and np.all(it.mx >= lo)): continue
                    pv = it.v[np.all((it.v >= lo) & (it.v <= hi), axis=1)]
                    if len(pv) < 3: continue
                    blocks.append((float(pv[:, wa].min()), float(pv[:, wa].max()), it))
                if not blocks: continue
                blocks.sort(key=lambda b: b[0]); free, cur = 0.0, mn[wa]
                for b0, b1, _ in blocks: free = max(free, b0 - cur); cur = max(cur, b1)
                free = max(free, mx[wa] - cur)
                if free < need:
                    names = sorted({b[2].name for b in blocks})
                    ext = all(n.startswith('v8_') and not n.startswith('v8_settle') for n in names)      # built by another v8 package
                    (self.doorways_ext if ext else self.doorways).append({'door': op.name, 'side': side, 'opening_m': round(width, 3), 'clear_m': round(float(free), 3), 'pieces': names})
                    for b in blocks:
                        self.rec(b[2], action=f'blocks door approach (clear {free:.2f} m of {width:.2f} m), log only', other=op.name)

    def check_doors(self):
        for it in self.items:
            if it.kind not in ('movable',): continue
            for o in self._overlapping(it, self.doors):
                self.rec(it, action='overlaps opening/door (log only)', other=o.name)



# ----------------------------------------------------------------------------------------------------------------------------------
# Review fixes (round 1). Each finds its pieces by name, skips anything missing and is written so a second run changes nothing.
def _xy_clear(a, b, zmax=0.6):
    """smallest plan distance between the low parts (z < zmax above each base) of two items (0 when they overlap in plan)"""
    from scipy.spatial import cKDTree
    pa = a.v[a.v[:, 2] < a.mn[2] + zmax][:, :2]; pb = b.v[b.v[:, 2] < b.mn[2] + zmax][:, :2]
    if not len(pa) or not len(pb): return 9.0
    return float(cKDTree(pb).query(pa, k=1)[0].min())


def _scale_item(S, it, f, about=None):
    """uniform-in-plan scale of a root (and its cached geometry) about its origin"""
    c = np.array(it.root.location) if about is None else np.asarray(about)
    fx, fy = (f, f) if np.isscalar(f) else f
    it.root.scale = (it.root.scale.x * fx, it.root.scale.y * fy, it.root.scale.z)
    it.v = it.v.copy(); it.v[:, 0] = c[0] + (it.v[:, 0] - c[0]) * fx; it.v[:, 1] = c[1] + (it.v[:, 1] - c[1]) * fy
    it._tree = None; it._aabb()


def _hide(S, name, why):
    o = bpy.data.objects.get(name)
    if not o: return
    for x in [o] + list(o.children_recursive): x.hide_render = True; x.hide_viewport = True
    it = S.by_name.pop(name, None)
    if it in S.items: S.items.remove(it)
    S.log[name] = {'name': name, 'kind': 'movable', 'class': 'free-standing', 'actions': [{'action': 'hidden (kept in file): ' + why}], 'dist': 0, 'hidden': True}
    S.hidden.append(name)


def _remove(S, name, why):
    o = bpy.data.objects.get(name)
    if not o: return
    for x in list(o.children_recursive)[::-1] + [o]: bpy.data.objects.remove(x, do_unlink=True)
    it = S.by_name.pop(name, None)
    if it in S.items: S.items.remove(it)
    S.log[name] = {'name': name, 'kind': 'movable', 'class': 'free-standing', 'actions': [{'action': 'removed: ' + why}], 'dist': 0}
    S.removed.append(name)


def targeted(S):
    I = S.by_name.get
    # 1. Bedroom 1: the cane armchair sat in the bedside slot, through Nightstand #78 and in the Bath 1 door approach. The room has no other
    #    spot that keeps 0.9 m walkways (west strip = only route to the bath, south strip = route from the entry door, 0.28 m east gap),
    #    so it is hidden (kept in the file for v8_cane / the nursery package). The nightstand then sits 2 cm off the bed, door passage clear.
    if I('Bedroom 1 – Armchair #84'): _hide(S, 'Bedroom 1 – Armchair #84', 'no free spot in Bedroom 1 with 0.9 m walkways; was in the bedside slot and the Bath 1 door approach')
    ns, bed = I('Bedroom 1 – Nightstand #78'), I('Bedroom 1 – Bed #77')
    if ns and bed:
        band = bed.v[(bed.v[:, 1] > ns.mn[1]) & (bed.v[:, 1] < ns.mx[1]) & (bed.v[:, 2] < ns.mx[2] + 0.1)]
        if len(band):
            side = 1 if band[:, 0].mean() > ns.mx[0] else -1
            gap = (band[:, 0].min() - ns.mx[0]) if side > 0 else (ns.mn[0] - band[:, 0].max())
            if abs(gap - 0.02) > 0.002: S.move(ns, Vector((side * (gap - 0.02), 0, 0)), f'set 2 cm off the bed (was {gap * 100:.1f} cm)')
    # 2. Dining rug: grow it so it runs 0.65 m past the table top on every side (chairs pulled out stay on the rug, no legs on the fringe)
    rug, tab = I('Dining – Rug #27'), I('Dining – Table #28')
    if rug and tab:   # round 4: rebuilt at true size (2.6 x 3.4 m, 0.79 m past the long sides, 0.59 m past the ends), never object-scaled
        top = tab.v[tab.v[:, 2] > tab.mx[2] - 0.03]; tmn, tmx = top.min(0), top.max(0); c = (tmn + tmx) / 2
        _rug_resize(S, 'Dining – Rug #27', (c[0] - 1.3, c[1] - 1.7), (c[0] + 1.3, c[1] + 1.7), 'rebuilt at 2.6 x 3.4 m centred on the table')
    # 3a. v8_wallfix re-lays the master bedroom (bed head on the south window wall, nightstands + sconces either side, bench at the foot):
    #     the plant's corner between Nightstand E and the slider curtains shrinks below a pot width, the west side is the walk-in walkway
    #     and the north wall holds the entry door, the arch approach and the carved panel -> no calm spot left: hidden (kept in the file).
    pl, cu, ne = I('Master Bedroom – Plant #122'), I('Master Bedroom – Curtains #123'), I('Master Bedroom – Nightstand E')
    if pl and cu and ne and ne.mx[1] > pl.mn[1] - 0.2 and ne.mn[1] < pl.mx[1] + 0.2 and cu.mn[0] - ne.mx[0] < (pl.mx[0] - pl.mn[0]) + 0.06:
        _hide(S, 'Master Bedroom – Plant #122', f'master re-laid by v8_wallfix: corner between Nightstand E and the curtains is {(cu.mn[0] - ne.mx[0]) * 100:.0f} cm '
              '(plant 48 cm); west side is the walk-in walkway, north wall holds the entry door, arch approach and carved panel')
    # 3. Master bedroom plant: smaller pot (35 cm), on the window-wall side of the corner, 4 cm off the wall, 8 cm clear of the curtain stack
    pl, cu = I('Master Bedroom – Plant #122'), I('Master Bedroom – Curtains #123')
    if pl and cu:
        sol = pl.solid(); u = np.unique(sol.t); pmn, pmx = sol.v[u].min(0), sol.v[u].max(0); pw = max(pmx[0] - pmn[0], pmx[1] - pmn[1])
        if pw > 0.355: _scale_item(S, pl, 0.35 / pw); S.rec(pl, action=f'pot reduced to 35 cm (was {pw * 100:.0f} cm)')
        sol = pl.solid(); u = np.unique(sol.t); pmn = sol.v[u].min(0)
        c = Vector(((pl.mn[0] + pl.mx[0]) / 2, (pl.mn[1] + pl.mx[1]) / 2, 0.3))
        wh = [w.tree().ray_cast(c, Vector((0, -1, 0)), 3.0) for w in S.walls]; wh = [h for h in wh if h[0] is not None]
        if wh:
            wy = min(wh, key=lambda h: h[3])[0].y
            dy = max(wy + 0.04 - pmn[1], wy + 0.015 - pl.mn[1])
            dx = (cu.mn[0] - 0.18) - pl.mx[0]
            if abs(dx) > 0.003 or abs(dy) > 0.003: S.move(pl, Vector((dx, dy, 0)), 'placed on the window-wall side of the corner, 4 cm off the wall, leaves 18 cm clear of the curtain stack')
    # 4. Family lounge plant wedged between the TV unit, the brick return and the lounge chair: removed, the corner stays calm
    if I('Family Lounge – Plant #137'): _remove(S, 'Family Lounge – Plant #137', 'wedged between TV unit #125, the brick return and the lounge chair (review: leave the corner empty)')
    # 5. Living pouf #24 (round 2 review): with Pouf #23 kept where it is, no spot on the rug gives >=15 cm to the chair legs, 8-45 cm to the
    #    coffee table and >=12 cm to everything else (best is 10-13 cm in the north gap). The group carries 2 chairs, sofa, 2 tables, 2 poufs on a
    #    2.0 x 2.7 m rug, so the second (identical) pouf leaves the group: hidden (kept in the file), the rug front stays an open approach.
    if I('Living – Pouf #24'): _hide(S, 'Living – Pouf #24', 'no spot on the rug 15 cm off the chairs and 8-45 cm off the coffee table with Pouf #23 kept; declutters the seating group (twin of #23)')
    _safe('round3', round3, S)
    _safe('round4', round4, S)
    _safe('leaves off walls', round4_leaves, S)
    _safe('round5', round5, S)


def _wall_hit(S, p, d, maxd=3.0):
    hs = [w.tree().ray_cast(Vector(p), Vector(d), maxd) for w in S.walls]; hs = [h for h in hs if h[0] is not None]
    return min(hs, key=lambda h: h[3])[0] if hs else None


def _scale_world(S, it, f, axis):
    """scale a root (and its cached verts) by f along a WORLD axis (0 = x, 1 = y) about its bbox centre; safe for 90-degree rotations"""
    c = (it.mn + it.mx) / 2; sv = [1.0, 1.0, 1.0]; sv[axis] = f
    M = Matrix.Translation(Vector(c)) @ Matrix.Diagonal(Vector(sv + [1.0])) @ Matrix.Translation(Vector(-c))
    it.root.matrix_world = M @ it.root.matrix_world
    it.v = it.v.copy(); it.v[:, axis] = c[axis] + (it.v[:, axis] - c[axis]) * f; it._tree = None; it._aabb()


def _turn(S, it, ang):
    """rotate a root (and its cached verts) about the world z axis through its bbox centre"""
    c = (it.mn + it.mx) / 2
    M = Matrix.Translation(Vector(c)) @ Matrix.Rotation(ang, 4, 'Z') @ Matrix.Translation(Vector(-c))
    it.root.matrix_world = M @ it.root.matrix_world
    ca, sa = math.cos(ang), math.sin(ang); x, y = it.v[:, 0] - c[0], it.v[:, 1] - c[1]
    it.v = it.v.copy(); it.v[:, 0] = c[0] + ca * x - sa * y; it.v[:, 1] = c[1] + sa * x + ca * y; it._tree = None; it._aabb()


def _opening(name):
    """v5 opening by name, or its v8_wallfix rebuild (wallfix runs first in the shipped chain)"""
    return bpy.data.objects.get(name) or bpy.data.objects.get('v8_wallfix ' + name)


def _threshold(name):
    op = _opening(name)
    th = [c for c in op.children_recursive if c.type == 'MESH' and re.search(r'threshold|sill', c.name, re.I)] if op else []
    if not th: return None
    ws = np.array([list(th[0].matrix_world @ Vector(b)) for b in th[0].bound_box]); return ws.min(0), ws.max(0)


def _try_move(S, it, d, why):
    """move only when it creates no new collision; else log"""
    d = Vector(d)
    if d.length < 0.003: return False
    hits = S.new_hits(it, d)
    if hits: S.rec(it, action=f'{why}: blocked by {", ".join(hits)} (log only)'); return False
    S.move(it, d, why); return True


def _relocate(S, it, why, ztop, max_r=0.6, step=0.03, clear_of=None, min_clear=0.10):
    """nearest spot (within max_r in plan) where every base point lands on one flat surface (<=4 mm spread) and the piece hits nothing"""
    pool = S.supports_for(it); base = S.contacts(it, 40)
    if not len(base): return False
    cols = S.colliders(it)
    cands = sorted(((dx, dy) for dx in np.arange(-max_r, max_r + 1e-6, step) for dy in np.arange(-max_r, max_r + 1e-6, step)), key=lambda t: np.hypot(*t))
    for dx, dy in cands:
        if np.hypot(dx, dy) > max_r: continue
        zs = []
        for p in base:
            h = S._ray(it, Vector((p[0] + dx, p[1] + dy, ztop)), Vector((0, 0, -1)), ztop + 0.2, pool)
            if not h: break
            zs.append(h[0].z)
        if len(zs) < len(base) or max(zs) - min(zs) > 0.004: continue
        dz = max(zs) - it.mn[2]
        if S._overlapping(it, cols, (dx, dy, dz + 0.003)): continue
        if clear_of is not None:
            it.v = it.v + np.array([dx, dy, dz]); ok = _xy_clear(it, clear_of) >= min_clear; it.v = it.v - np.array([dx, dy, dz])
            if not ok: continue
        S.move(it, Vector((dx, dy, dz)), why); return True
    S.rec(it, action=f'{why}: no free spot within {max_r} m (log only)'); return False


def round3(S):
    I = S.by_name.get
    # 6. Maid's room (2.75 x 1.61 m): bed to a 0.95 m single along the solid north wall, quilt 2.5 cm off it; writing table narrowed so it stays
    #    clear of the utility door opening; the maid's-bath towel shelf re-hung on the bath's free east wall, out of the door approach.
    bed, tab = I("Maid's Room – Bed #61"), I("Maid's Room – Table #62")
    if bed:
        w = bed.mx[1] - bed.mn[1]
        if w > 0.96: _scale_world(S, bed, 0.95 / w, 1); S.rec(bed, action=f'made a 0.95 m single (was {w:.2f} m wide)')
        c = (bed.mn + bed.mx) / 2; h = _wall_hit(S, (c[0], c[1], 0.5), (0, 1, 0))
        if h is not None and abs((h.y - 0.025) - bed.mx[1]) > 0.003: S.move(bed, Vector((0, (h.y - 0.025) - bed.mx[1], 0)), 'quilt set 2.5 cm off the north wall')
    th = _threshold("Door Maid's Room – Utility / Drying")
    if tab and th is not None:
        xmax = th[0][0] - 0.03
        if tab.mx[0] > xmax + 0.003 and tab.mn[0] < th[0][0]:
            f = (xmax - tab.mn[0]) / (tab.mx[0] - tab.mn[0]); x0 = tab.mn[0]
            _scale_world(S, tab, f, 0); S.move(tab, Vector((x0 - tab.mn[0], 0, 0)), f'narrowed to {tab.mx[0] - tab.mn[0]:.2f} m so it stays 3 cm outside the utility door opening')
    sh = I("Maid's Bathroom – brass towel shelf")
    if sh and (sh.mx[0] - sh.mn[0]) > (sh.mx[1] - sh.mn[1]):     # still on the south wall beside the door
        _turn(S, sh, math.pi / 2)
        h = _wall_hit(S, (sh.mx[0], 8.6, 1.0), (1, 0, 0))
        if h is not None:
            c = (sh.mn + sh.mx) / 2
            S.move(sh, Vector((h.x - 0.002 - sh.mx[0], 8.60 - c[1], 0)), 'turned 90 deg and re-hung on the maid bath east wall (between vanity and bidet spray), out of the door approach')
    # 7. Bedroom 2 pouf #102 out of the Bath 2 door approach: to the foot of the bed, on the rug, on the east side (desk chair stays free)
    pf, bd = I('Bedroom 2 – Pouf #102'), I('Bedroom 2 – Bed #95')
    if pf and bd:
        c = (pf.mn + pf.mx) / 2; tx, ty_min = bd.mx[0] - 0.05 - (pf.mx[0] - pf.mn[0]) / 2, bd.mx[1] + 0.05
        d = Vector((tx - c[0], ty_min - pf.mn[1], 0))
        if d.length > 0.003: _try_move(S, pf, d, 'moved to the foot of the bed (5 cm off it), out of the Bath 2 door approach')
    # 8. Bedroom 1 plant #85 in the passage door approach: the only route from that door to Bath 1 and the balcony runs along the bed foot,
    #    so there is no spot that keeps 0.9 m (same as Armchair #84) -> hidden (kept for the nursery package)
    if I('Bedroom 1 – Plant #85'): _hide(S, 'Bedroom 1 – Plant #85', 'in the passage door approach; no spot in Bedroom 1 keeps the 0.9 m route to Bath 1 and the balcony')
    # 9. West balcony: chairs pair to the sides of each slider (5 cm past the opening), pots moved to make room
    for door, north, south, fix in (('Sliding door West Balcony – Bed 1', 'West Balcony – Chair #186', 'West Balcony – Chair #187', []),
                                    ('Sliding door West Balcony – Bed 2', 'West Balcony – Chair #188', 'West Balcony – Chair #189',
                                     [('West Balcony – Pot plant #195', 'n'), ('West Balcony – Plant #192', 's')])):
        th = _threshold(door)
        if th is None: continue
        y0, y1 = th[0][1], th[1][1]
        cn, cs = I(north), I(south)
        if cn and cn.mn[1] < y1 + 0.045:
            for nm, side in fix:     # clear the pot first
                pt = I(nm)
                if pt and side == 'n' and pt.mn[1] < y1 + 0.05 + (cn.mx[1] - cn.mn[1]) + 0.2:
                    _try_move(S, pt, Vector((0, (y1 + 0.05 + (cn.mx[1] - cn.mn[1]) + 0.2) - pt.mn[1], 0)), 'moved along the balcony to make room for the chair')
            _try_move(S, cn, Vector((0, y1 + 0.05 - cn.mn[1], 0)), 'moved to the north side of the slider (0.9 m+ clear in front of the opening)')
        if cs and cs.mx[1] > y0 - 0.045:
            for nm, side in fix:
                pt = I(nm)
                if pt and side == 's' and pt.mx[1] > y0 - 0.05 - (cs.mx[1] - cs.mn[1]) - 0.08:
                    _try_move(S, pt, Vector((0, (y0 - 0.05 - (cs.mx[1] - cs.mn[1]) - 0.08) - pt.mx[1], 0)), 'moved along the balcony to make room for the chair')
            _try_move(S, cs, Vector((0, y0 - 0.05 - cs.mx[1], 0)), 'moved to the south side of the slider (0.9 m+ clear in front of the opening)')
    # 10. Deep penetrations: decor sitting inside cabinetry / on a planted bed -> nearest free spot on a real flat surface
    #     Kitchen pot plant #57 stood inside the base cabinets; the only free worktop spot within reach is beside the fit-out's own terracotta
    #     herb pot (two plants touching), so it is removed instead.
    p57, kf = I('Kitchen – Pot plant #57'), I('Kitchen fitout')
    if p57 and kf and S._overlapping(p57, [kf], (0, 0, 0.004)):
        _remove(S, 'Kitchen – Pot plant #57', 'stood inside the base cabinets; the free worktop spot would sit against the fit-out terracotta herb pot')
    for nm, host, ztop, kw in (('Kitchen – Vase #58', 'Kitchen fitout', 1.2, {}),
                               ('Powder Room – olive branches', 'Powder Room – marble vanity', 1.0, {'max_r': 0.5, 'step': 0.02})):
        it, ho = I(nm), I(host)
        if not (it and ho): continue
        co = I(kw.pop('clear_of')) if 'clear_of' in kw else None
        bad = bool(S._overlapping(it, [ho], (0, 0, 0.004))) if co is None else _xy_clear(it, co) < 0.10   # 4 mm lift: ignore resting contact
        if bad:
            _relocate(S, it, f'moved out of {host} to the nearest free flat spot', ztop, clear_of=co, **kw)

# ----------------------------------------------------------------------------------------------------------------------------------
# Round 4. Rugs are re-sized by moving mesh vertices (edge roll kept), never by object scale, and the UVs are rebuilt at the ORIGINAL
# texel density: whole-rug images (EXTEND) are mirror-mapped about the rug centre so the end bands stay at true size on both ends;
# tiling textures get linear UVs. Fringes are regenerated: 6-8 cm tassels, 3-4 mm wide, random length / angle / bend, drooping flat.
FRINGE_PITCH, FRINGE_LEN, FRINGE_W = 0.012, (0.06, 0.08), (0.003, 0.004)


def _refresh(S, it):
    """re-read an item's geometry after its mesh data changed"""
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    n = Item(it.root, it.kind, it.why, dg); it.v, it.t, it.fol = n.v, n.t, n.fol; it._tree = None; it._aabb()


def _rug_parts(rug):
    body = [c for c in rug.root.children if c.type == 'MESH' and c.name.endswith('_body')]
    fr = [c for c in rug.root.children if c.type == 'MESH' and c.name.endswith('_fringe')]
    return (body[0] if body else None), (fr[0] if fr else None)


def _local_bbox(o):
    co = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    return co, co.min(0), co.max(0)


def _image_dims_m(mat):
    m = re.search(r'(\d{2,3})x(\d{2,3})', mat.name if mat else '')
    return (int(m.group(1)) / 100.0, int(m.group(2)) / 100.0) if m else None


def _whole_image(mat):
    if not (mat and mat.node_tree): return None
    for n in mat.node_tree.nodes:
        if n.type == 'TEX_IMAGE' and n.image and n.extension == 'EXTEND' and not n.image.name.endswith('_h.png'): return n.image
    return None


def _mirror_centre(img, axis, c0):
    """pick a mirror line near c0 (fraction of the image, +-3%) where the pattern is most symmetric (rows for axis 1, columns for axis 0)"""
    w, h = img.size
    px = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(h, w, 4)[:, :, :3].mean(2)
    prof = px if axis == 1 else px.T           # prof[i] = row i (axis 1: along v) / column i (axis 0: along u)
    n = prof.shape[0]; best = (9e9, c0)
    for c in np.linspace(c0 * 0.97, min(c0 * 1.03, 0.99), 61):
        i = int(round(c * (n - 1))); d = max(4, int(0.02 * n))
        if i - d < 0 or i + d >= n: continue
        err = float(np.mean([np.abs(prof[i - k] - prof[i + k]).mean() for k in range(1, d)]))
        if err < best[0]: best = (err, c)
    return best[1]


def _rebuild_body(o, new_mn, new_mx, roll=0.03):
    """move body verts to the new local extents (x, y), keeping a `roll` band at each edge rigid; rebuild UVs at the original density"""
    me = o.data; co, mn, mx = _local_bbox(o)
    uv = np.empty(len(me.loops) * 2); me.uv_layers.active.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
    lv = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', lv)
    # current UV <-> local position fit (orientation and density of the original mapping)
    A = np.c_[co[lv, 0], co[lv, 1], np.ones(len(lv))]
    cu = np.linalg.lstsq(A, uv[:, 0], rcond=None)[0]; cv = np.linalg.lstsq(A, uv[:, 1], rcond=None)[0]
    new = co.copy()
    for a in (0, 1):
        x = co[:, a]; lo, hi, nlo, nhi = mn[a], mx[a], new_mn[a], new_mx[a]
        t = (x - (lo + roll)) / max(1e-6, (hi - roll) - (lo + roll))
        mid = (nlo + roll) + t * ((nhi - roll) - (nlo + roll))
        new[:, a] = np.where(x - lo < roll, nlo + (x - lo), np.where(hi - x < roll, nhi - (hi - x), mid))
    me.vertices.foreach_set('co', new.ravel()); me.update()
    mat = me.materials[0] if me.materials else None; img = _whole_image(mat); dims = _image_dims_m(mat)
    p = new[lv]
    if img is not None and dims:
        # which local axis carries u: the larger |coefficient|
        ua = 0 if abs(cu[0]) >= abs(cu[1]) else 1; va = 1 - ua
        Wu, Wv = dims                      # image width carries u, image height carries v
        span_u, span_v = new_mx[ua] - new_mn[ua], new_mx[va] - new_mn[va]
        su = (_mirror_centre(img, 0, span_u / 2 / Wu) / (span_u / 2 / Wu)) if span_u / 2 / Wu < 0.98 else (2 * Wu * 0.98 / span_u)
        sv = (_mirror_centre(img, 1, span_v / 2 / Wv) / (span_v / 2 / Wv)) if span_v / 2 / Wv < 0.98 else (2 * Wv * 0.98 / span_v)
        U = su * np.minimum(p[:, ua] - new_mn[ua], new_mx[ua] - p[:, ua]) / Wu
        Vv = sv * np.minimum(p[:, va] - new_mn[va], new_mx[va] - p[:, va]) / Wv
        out = np.c_[U, Vv]; how = f'mirror-mapped about the centre at the image\'s real {dims[0]:.2f} x {dims[1]:.2f} m scale (x{su:.3f}/x{sv:.3f} to land the mirror on a symmetric row)'
    else:   # tiling texture: same linear density
        out = np.c_[cu[0] * p[:, 0] + cu[1] * p[:, 1] + cu[2], cv[0] * p[:, 0] + cv[1] * p[:, 1] + cv[2]]; how = 'tiling texture, linear UVs at the original density'
    me.uv_layers.active.data.foreach_set('uv', out.ravel()); me.update()
    return how


def _fringe_ends(o, body):
    """(axis along the end edge, outward axis, sign) for each fringed end: where the fringe reaches past the body"""
    _, bmn, bmx = _local_bbox(body); _, fmn, fmx = _local_bbox(o); ends = []
    for a in (0, 1):
        if fmx[a] > bmx[a] + 0.02: ends.append((1 - a, a, +1))
        if fmn[a] < bmn[a] - 0.02: ends.append((1 - a, a, -1))
    return ends


FRINGE_V = 2


def _fringe_mat():
    """one cotton material for every regenerated fringe: base colour = per-strand 'Col' (#e6dcc6 +- value), roughness 0.85, soft sheen"""
    m = bpy.data.materials.get('v8_settle fringe cotton')
    if m: return m
    m = bpy.data.materials.new('v8_settle fringe cotton'); m.use_nodes = True; nt = m.node_tree
    bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'Col'
    nt.links.new(at.outputs['Color'], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = 0.85
    for nm, v in (('Sheen Weight', 0.4), ('Sheen Roughness', 0.6)):
        if nm in bs.inputs: bs.inputs[nm].default_value = v
    return m


def _fringe_regen(o, body, floor_z, seed, ends=None):
    """v2: knotted cotton tassels. Bundles every 1.6-2.0 cm, each a knot 1.2 cm out from the bound edge and 2-3 strands (~4 mm) below it;
    strand length 5-7 cm +- 1.2 cm, bundle yaw +-10 deg, strands splay +-6 deg; a short curve down from the edge, then the last 2/3 lies flat
    on the floor (+1 mm). Colour #e6dcc6 with per-strand value variation, darker at the root."""
    rng = np.random.default_rng(seed)
    _, bmn, bmx = _local_bbox(body)
    Mb = o.matrix_local.inverted() @ body.matrix_local
    ends = _fringe_ends(o, body) if ends is None else ends
    if not ends: return 0
    inv = o.matrix_world.inverted()
    verts, faces, uvs, cols = [], [], [], []
    base = np.array([0.791, 0.716, 0.565])                       # #e6dcc6 in linear
    def strand(rootl, d, side, L, w, zr, zf, c):
        K = 8; r0 = len(verts)
        for k in range(K):
            t = k / (K - 1); q = np.zeros(3); q[:2] = rootl; q = q + d * (L * t)
            q[2] = zf + (zr - zf) * (1 - min(1.0, t * 3)) ** 2       # curve down over the first third, flat after
            sh = 0.82 + 0.18 * min(1.0, t * 4)                        # darker root
            for sx, sz in ((-0.5, 0.0), (0.5, 0.0), (0.0, 0.55)):
                verts.append((q[0] + side[0] * sx * w, q[1] + side[1] * sx * w, q[2] + sz * w)); cols.append(c * sh)
        for k in range(K - 1):
            for j in range(3):
                a0 = r0 + k * 3 + j; a1 = r0 + k * 3 + (j + 1) % 3
                faces.append((a0, a1, a1 + 3, a0 + 3)); uvs.append([(j / 3, k / (K - 1)), ((j + 1) / 3, k / (K - 1)), ((j + 1) / 3, (k + 1) / (K - 1)), (j / 3, (k + 1) / (K - 1))])
    def knot(cl, z, r, c):
        r0 = len(verts); N = 6
        for zz, rr in ((z - r * 0.7, r * 0.55), (z, r), (z + r * 0.7, r * 0.55)):
            for i in range(N):
                a = 2 * math.pi * i / N; verts.append((cl[0] + rr * math.cos(a), cl[1] + rr * math.sin(a), zz)); cols.append(c * 0.9)
        for ring in range(2):
            for i in range(N):
                a0 = r0 + ring * N + i; a1 = r0 + ring * N + (i + 1) % N
                faces.append((a0, a1, a1 + N, a0 + N)); uvs.append([(0, 0), (1, 0), (1, 1), (0, 1)])
    nb = 0
    for along, out, sg in ends:
        lo, hi = bmn[along] + 0.012, bmx[along] - 0.012
        edge = bmx[out] if sg > 0 else bmn[out]
        s = lo + rng.uniform(0, 0.018)
        while s < hi:
            root = np.zeros(3); root[along] = s; root[out] = edge - sg * 0.003
            wr = o.matrix_world @ (Mb @ Vector((root[0], root[1], (bmn[2] + bmx[2]) / 2)))
            zr = (inv @ wr).z; zf = (inv @ Vector((wr.x, wr.y, floor_z + 0.001))).z
            yaw = math.radians(rng.uniform(-10, 10))
            d0 = np.zeros(3); d0[out] = sg * math.cos(yaw); d0[along] = math.sin(yaw)
            rootl = np.array(Mb @ Vector((root[0], root[1], 0)))[:2]
            kl = rootl + d0[:2] * 0.012; zk = zf + (zr - zf) * (1 - 0.012 / 0.02) ** 2 if False else zf + (zr - zf) * 0.36
            c = base * rng.uniform(0.92, 1.05)
            knot(kl, zk + 0.002, 0.0035, c)
            n = 2 if rng.random() < 0.5 else 3
            for i in range(n):
                spl = math.radians((i - (n - 1) / 2) * 6 + rng.normal(0, 2)); ca, sa = math.cos(spl), math.sin(spl)
                d = np.zeros(3); d[0] = d0[0] * ca - d0[1] * sa; d[1] = d0[0] * sa + d0[1] * ca
                side = np.array([-d[1], d[0], 0.0])
                L = rng.uniform(0.05, 0.07) + rng.uniform(-0.012, 0.012)
                w = rng.uniform(0.0035, 0.0042)
                strand(rootl + side[:2] * (i - (n - 1) / 2) * 0.0035, d, side, L, w, zr, zf, c * rng.uniform(0.95, 1.05))
            nb += 1; s += rng.uniform(0.016, 0.020)
    old = o.data; me = bpy.data.meshes.new(old.name.split('_v8')[0] + '_v8f2')
    me.from_pydata(verts, [], faces); me.update(); me.materials.append(_fringe_mat())
    uv = me.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv', np.array(uvs, np.float32).ravel())
    ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); ca.data.foreach_set('color', np.c_[np.array(cols), np.ones(len(cols))].astype(np.float32).ravel())
    for p in me.polygons: p.use_smooth = True
    o.data = me; me['v8_settle_fringe'] = FRINGE_V
    if old.users == 0: bpy.data.meshes.remove(old)
    return nb


def _rug_resize(S, name, mn_xy, mx_xy, why):
    """resize a rug (world-axis-aligned, unrotated root) to the world plan extents of its BODY; regenerate its fringe"""
    rug = S.by_name.get(name)
    if not rug: return
    body, fr = _rug_parts(rug)
    if body is None: return
    rz = rug.root.matrix_world.to_euler().z
    if abs(math.remainder(rz, math.pi / 2)) > 0.01: S.rec(rug, action='rotated rug (not a right angle), resize skipped (log only)'); return
    bw = np.array([list(body.matrix_world @ Vector(b)) for b in body.bound_box]); cmn, cmx = bw.min(0), bw.max(0)
    if np.all(np.abs(cmn[:2] - mn_xy) < 0.004) and np.all(np.abs(cmx[:2] - mx_xy) < 0.004): return
    Mi = body.matrix_world.inverted(); ends = _fringe_ends(fr, body) if fr is not None else []
    lmn = Mi @ Vector((mn_xy[0], mn_xy[1], 0)); lmx = Mi @ Vector((mx_xy[0], mx_xy[1], 0))
    how = _rebuild_body(body, (min(lmn.x, lmx.x), min(lmn.y, lmx.y)), (max(lmn.x, lmx.x), max(lmn.y, lmx.y)))
    n = _fringe_regen(fr, body, _floor_z(S, rug), _seed(name), ends) if fr is not None else 0
    _refresh(S, rug)
    S.rec(rug, action=f'{why}: body {cmx[0] - cmn[0]:.2f} x {cmx[1] - cmn[1]:.2f} -> {mx_xy[0] - mn_xy[0]:.2f} x {mx_xy[1] - mn_xy[1]:.2f} m by moving vertices '
                      f'(not object scale); {how}; fringe regenerated ({n} knotted bundles, 5-7 cm cotton, flat on the floor)')


def _seed(name): return sum(ord(ch) * (i + 1) for i, ch in enumerate(name)) % 99991     # stable across runs (no hash randomisation)


def _floor_z(S, it):
    c = (it.mn + it.mx) / 2; best = None
    for f in S.floors:
        h = f.tree().ray_cast(Vector((c[0], c[1], it.mx[2] + 0.5)), Vector((0, 0, -1)), 3.0)
        if h[0] is not None and (best is None or h[0].z > best): best = h[0].z
    return best if best is not None else float(it.mn[2])


def _fringes_all(S, skip=r'^Bedroom 1 '):
    """same fringe on every rug (consistency), except rooms another package replaces"""
    for it in list(S.items):
        if it.kind != 'soft' or re.search(skip, it.name): continue
        body, fr = _rug_parts(it)
        if body is None or fr is None or fr.data.get('v8_settle_fringe', 0) >= FRINGE_V: continue
        n = _fringe_regen(fr, body, _floor_z(S, it), _seed(it.name)); _refresh(S, it)
        S.rec(it, action=f'fringe regenerated v2 ({n} knotted bundles of 2-3 strands, 5-7 cm +-1.2 cm, ~4 mm, yaw +-10 deg, last 2/3 flat at floor +1 mm, cotton #e6dcc6)')


def _body_bb(rug):
    body, _ = _rug_parts(rug)
    if body is None: return rug.mn, rug.mx
    bw = np.array([list(body.matrix_world @ Vector(b)) for b in body.bound_box]); return bw.min(0), bw.max(0)


def _small_off_rug_edges(S, vol_max=0.03, skip=r'^Bedroom 1 |^Family Lounge – Armchair #133'):
    """small loose decor (lanterns, pots) standing across a rug edge -> the shorter move fully off (3 cm past) or fully on (5 cm in)"""
    rugs = [o for o in S.items if o.kind == 'soft' and _rug_parts(o)[0] is not None]
    for it in list(S.items):
        if it.kind != 'movable' or it.vol > vol_max or re.search(skip, it.name): continue
        foot = it.v[it.v[:, 2] < it.mn[2] + 0.03][:, :2]
        if not len(foot): continue
        fmn, fmx = foot.min(0), foot.max(0)
        for rg in rugs:
            rmn, rmx = rg.mn[:2], rg.mx[:2]
            if np.any(fmx <= rmn) or np.any(fmn >= rmx): continue          # no plan overlap
            if np.all(fmn >= rmn + 0.05) and np.all(fmx <= rmx - 0.05): continue  # fully on
            opts = []
            for a in (0, 1):
                opts += [(rmx[a] + 0.03 - fmn[a], a), (rmn[a] - 0.03 - fmx[a], a)]                 # fully off
            d0 = min(opts, key=lambda t: abs(t[0])); d = Vector((0, 0, 0)); d[d0[1]] = d0[0]
            if _try_move(S, it, d, f'moved fully off the edge of {rg.name} ({abs(d0[0]) * 100:.0f} cm), no foot on the fringe'): break


def _set_pos(S, it, d, why):
    d = Vector(d)
    if d.length > 0.003: S.move(it, d, why)


def round4(S):
    I = S.by_name.get
    # R4-5. rugs at true size (dining rebuilt in targeted step 2); straddles: every leg on or off, beds with the rug under >= 2/3
    lr, ch13 = I('Living – Rug #11'), I('Living – Armchair #13')
    if lr and ch13:
        body, _ = _rug_parts(lr); bw = np.array([list(body.matrix_world @ Vector(b)) for b in body.bound_box]); bmn, bmx = bw.min(0), bw.max(0)
        feet = min(I(n).mn[0] for n in ('Living – Armchair #13', 'Living – Armchair #14') if I(n))
        if bmn[0] > feet - 0.10:
            _rug_resize(S, 'Living – Rug #11', (feet - 0.10, bmn[1]), (bmx[0], bmx[1]), 'extended 10 cm past the lounge-chair back legs so all four legs stand on the jute')
    r3, b3 = I('Bedroom 3 – Rug #139'), I('Bedroom 3 – Bed #140')
    if r3 and b3:
        body, _ = _rug_parts(r3); bw = np.array([list(body.matrix_world @ Vector(b)) for b in body.bound_box]); bmn, bmx = bw.min(0), bw.max(0)
        L = b3.mx[0] - b3.mn[0]; want_lo = b3.mx[0] - L * 0.68; wall = min([o.mn[0] for o in S.items if o.name.startswith('Bedroom 3 – Wardrobe')] + [9.5])
        hi = min(bmx[0], wall - 0.05)
        if bmn[0] > want_lo + 0.005: _rug_resize(S, 'Bedroom 3 – Rug #139', (want_lo, bmn[1]), (hi, bmx[1]), 'runs under the lower 2/3 of the bed (foot legs on, head legs and nightstands off)')
    r2, b2, c100 = I('Bedroom 2 – Rug #94'), I('Bedroom 2 – Bed #95'), I('Bedroom 2 – Chair #100')
    if r2 and b2 and c100:
        dy = (c100.mn[1] - 0.05) - _body_bb(r2)[1][1]
        if dy < -0.003: _set_pos(S, r2, (0, dy, 0), 'slid toward the bed head: under the lower 2/3 of the bed, desk and chair fully off it')
    rm, bm = I('Master Bedroom – Jaipur rug'), I('Master Bedroom – King bed (antique teak)')
    if rm and bm:
        _safe('master rug', _rug_under_bed, S, rm, bm, [I(n) for n in ('Master Bedroom – Nightstand E', 'Master Bedroom – Nightstand W') if I(n)])
    _fringes_all(S)
    _small_off_rug_edges(S)
    # R4-1. deck plant #161: on the grass against the parapet, 40 cm pot, >=15 cm off Shrub #177, clear of the family slider approach
    pl, sh = I('Deck & Terrace Garden – Plant #161'), I('Deck & Terrace Garden – Shrub #177')
    sl = _threshold('Sliding door Family Lounge – Deck & Terrace Garden')
    if pl and sh and sl is not None:
        sol = pl.solid(); u = np.unique(sol.t); pv = sol.v[u]; pw = max(np.ptp(pv[:, 0]), np.ptp(pv[:, 1]))
        if pw > 0.42:
            c = (pv.min(0) + pv.max(0)) / 2; f = 0.40 / pw
            M = Matrix.Translation(Vector(c)) @ Matrix.Scale(f, 4) @ Matrix.Translation(Vector(-c)); pl.root.matrix_world = M @ pl.root.matrix_world
            pl.v = c + (pl.v - c) * f; pl._tree = None; pl._aabb(); S.rec(pl, action=f'pot reduced to 40 cm (was {pw * 100:.0f} cm), plant scaled with it')
        sol = pl.solid(); u = np.unique(sol.t); pv = sol.v[u]; pmn, pmx = pv.min(0), pv.max(0); c = (pmn + pmx) / 2
        par = _wall_hit(S, (c[0], c[1], 0.6), (0, -1, 0))
        if par is not None:
            ty_max = min(sh.mn[1] - 0.15, sl[0][1] - 0.10)          # 15 cm off the shrub, south of the slider's end
            ty_min = par.y + 0.045
            tx_min = sl[1][0] + 0.12                               # clear of the slider frame
            d = Vector((max(tx_min, pmn[0]) - pmn[0], ty_min - pmn[1], 0))
            if pmx[1] + d.y > ty_max + 0.003: S.rec(pl, action='no spot on the grass between parapet and shrub (log only)')
            elif d.length > 0.003: S.move(pl, d, 'back on the grass bed against the parapet (4.5 cm off), 15 cm+ off Shrub #177, outside the family slider approach')
    # R4-2. Bedroom 2 pouf: the desk knee space beside the chair is 41 cm, the pouf 41 cm -> no tuck; every other spot is in a walkway
    if I('Bedroom 2 – Pouf #102'): _hide(S, 'Bedroom 2 – Pouf #102', 'desk knee space beside the chair is 41 cm (pouf 41 cm); every other spot narrows the aisle or the wardrobe doors')
    # R4-3. maid's room: bed to the far (west) wall, >= 0.6 m landing at the maid-bath door; Table #62 swapped for a 45 cm bedside table at the bed head
    bed = I("Maid's Room – Bed #61"); th = _threshold("Door Maid's Room – Maid's Bath")
    if bed and th is not None:
        c = (bed.mn + bed.mx) / 2; h = _wall_hit(S, (c[0], c[1], 1.3), (-1, 0, 0))
        if h is not None and bed.mn[0] - (h.x + 0.01) > 0.003: S.move(bed, Vector(((h.x + 0.01) - bed.mn[0], 0, 0)), 'pushed to the far (west) wall, 1 cm off')
        S.rec(bed, action=f'landing in front of the maid-bath threshold: {th[0][0] - bed.mx[0]:.2f} m')
    tab = I("Maid's Room – Table #62")
    if tab and bed:
        _hide(S, "Maid's Room – Table #62", 'swapped for a 45 cm bedside table at the bed head (console was in the walkway between the two doors)')
    src = bpy.data.objects.get('Bedroom 3 – Nightstand #142'); nm = "Maid's Room – Bedside table (v8_settle)"
    if bed and src and not bpy.data.objects.get(nm):
        new = src.copy(); new.name = nm; bpy.context.scene.collection.objects.link(new)
        for ch in src.children:
            if 'lamp' in ch.name.lower(): continue
            cc = ch.copy(); cc.parent = new; bpy.context.scene.collection.objects.link(cc); cc.matrix_parent_inverse = ch.matrix_parent_inverse.copy()
        bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
        it = Item(new, 'movable', 'free-standing', dg); S.items.append(it); S.by_name[nm] = it
        h = _wall_hit(S, ((bed.mn[0] + bed.mx[0]) / 2, bed.mn[1] - 0.3, 0.3), (-1, 0, 0))
        wx = h.x if h is not None else bed.mn[0] - 0.01
        it.shift(Vector((wx + 0.01 - it.mn[0], (bed.mn[1] - 0.04) - it.mx[1], 0 - it.mn[2])))
        it.moved = Vector((0, 0, 0)); S.created.append(nm); S.rec(it, action='created: 45 cm bedside table (copy of the Bedroom 3 nightstand, no lamp) at the bed head, 4 cm off the bed, 1 cm off the wall')
    # R4-6. living side table #15 between the lounge chairs: sampled 3D clearance (log); nudge only if under 5 cm
    t15 = I('Living – Round table #15')
    if t15:
        for cn in ('Living – Armchair #13', 'Living – Armchair #14'):
            ch = I(cn)
            if ch: S.rec(t15, action=f'clearance to {cn}: {_min3d(t15, ch) * 100:.1f} cm (3D mesh, sampled)')
    # R4-7. lows
    p23, tb, rg = I('Living – Pouf #23'), I('Living – Round table #16'), I('Living – Rug #11')
    if p23 and tb:
        tc = (tb.mn + tb.mx) / 2; c = (p23.mn + p23.mx) / 2; r = (p23.mx[1] - p23.mn[1]) / 2
        target = Vector((tc[0], tb.mx[1] + 0.425, 0)); d = Vector((target.x - c[0], target.y - c[1], 0))
        if d.length > 0.003: S.move(p23, d, 'centred on the coffee-table axis, centre 42.5 cm off the table edge (20 cm edge to edge)')
    for nm, why in (('Living – Plant #22', 'in the living slider approach; the corner beside it holds side table #19 + lamp and the sofa, no spot 15 cm clear of the opening'),):
        if I(nm): _hide(S, nm, why)
    p160 = I('Deck & Terrace Garden – Plant #160'); sl2 = _threshold('Sliding door Living – Deck & Terrace Garden')
    if p160 and sl2 is not None:
        dy = (sl2[0][1] - 0.15) - p160.mx[1]
        if dy < -0.003: _try_move(S, p160, Vector((0, dy, 0)), 'moved 15 cm clear of the living slider opening')
    p122, cu = I('Master Bedroom – Plant #122'), I('Master Bedroom – Curtains #123')
    if p122 and cu:
        gap = cu.mn[0] - p122.mx[0]
        if gap > 0.115: S.move(p122, Vector((gap - 0.11, 0, 0)), f'pulled back toward the corner: leaves 11 cm off the sheer (was {gap * 100:.0f} cm)')
        _saucer(S, p122)


def round4_leaves(S):
    # R4-8. (dining-wall helper) no leaf through a wall face: every visible plant pulled until its leaves clear each wall by >= 2 cm
    for it in [o for o in S.items if re.search(r' – (Potted )?[Pp]lant #', o.name) and not o.root.hide_render and 'saucer' not in o.name]:
        _safe('leaves ' + it.name, _leaves_off_walls, S, it)


def _safe(label, fn, *a):
    """never fail the whole apply: log the step's error and carry on"""
    try: return fn(*a)
    except Exception as e:
        LOG(f'v8 settle: step {label!r} skipped: {type(e).__name__}: {e}'); LOG(traceback.format_exc(limit=3)); ERRORS.append(f'{label}: {type(e).__name__}: {e}')


def _leaves_off_walls(S, it, gap=0.02):
    c = (it.mn + it.mx) / 2; d = Vector((0, 0, 0)); faces = {}
    for z in np.linspace(it.mn[2] + 0.15, it.mx[2] - 0.05, 5):
        for a, sgn in ((0, -1), (0, 1), (1, -1), (1, 1)):
            v = [0, 0, 0]; v[a] = sgn; h = _wall_hit(S, (c[0], c[1], z), v, 1.2)
            if h is None: continue
            f = h[a]; k = (a, sgn)
            faces[k] = min(faces.get(k, f), f) if sgn > 0 else max(faces.get(k, f), f)
    for (a, sgn), f in faces.items():
        ext = it.mx[a] if sgn > 0 else it.mn[a]
        need = (ext - (f - gap)) if sgn > 0 else ((f + gap) - ext)
        if need > 0.003: d[a] += -need if sgn > 0 else need
    if d.length > 0.003:
        if _try_move(S, it, d, f'pulled {d.length * 100:.1f} cm out so no leaf passes a wall face (2 cm clear)'):
            pass
    for (a, sgn), f in faces.items():
        ext = it.mx[a] if sgn > 0 else it.mn[a]
        cl = (f - ext) if sgn > 0 else (ext - f)
        if cl < 0.30: S.rec(it, action=f'leaf/pot clearance to the {"xy"[a]}{"+" if sgn > 0 else "-"} wall face ({f:.3f}): {cl * 100:.1f} cm')


def _group_move(S, plan, why):
    """plan: {name: delta}. Moves each piece to start + delta exactly (pieces carried along by an earlier move are not moved twice)"""
    start = {n: S.by_name[n].mn.copy() for n in plan if S.by_name.get(n)}
    for n, d in plan.items():
        it = S.by_name.get(n)
        if not it: continue
        rem = Vector(np.array(d) - (it.mn - start[n]))
        if rem.length > 0.002: S.move(it, rem, why)


def _search_move(S, it, cands, why, ok=None):
    """first candidate offset (in order) that creates no new collision and passes ok(); returns the offset or None"""
    for d in cands:
        d = Vector(d)
        if S.new_hits(it, d): continue
        if ok is not None:
            it.v = it.v + np.array(d); good = ok(it); it.v = it.v - np.array(d)
            if not good: continue
        S.move(it, d, why); return d
    return None


def _drop_islands(S, name, lo, hi, why):
    """delete the loose parts of a world-assembled mesh whose plan bbox enters the box lo..hi (x, y); keeps the rest of the piece"""
    import bmesh
    o = bpy.data.objects.get(name)
    if not o or o.type != 'MESH': return 0
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); M = o.matrix_world; seen = set(); kill = []; dims = []
    for v in bm.verts:
        if v.index in seen: continue
        st = [v]; comp = []; seen.add(v.index)
        while st:
            x = st.pop(); comp.append(x)
            for e in x.link_edges:
                y = e.other_vert(x)
                if y.index not in seen: seen.add(y.index); st.append(y)
        P = np.array([list(M @ x.co) for x in comp]); pmn, pmx = P.min(0), P.max(0)
        if pmn[0] < hi[0] and pmx[0] > lo[0] and pmn[1] < hi[1] and pmx[1] > lo[1]: kill += comp; dims.append(pmx - pmn)
    if not kill: bm.free(); return 0
    bmesh.ops.delete(bm, geom=kill, context='VERTS'); me = o.data.copy(); bm.to_mesh(me); bm.free(); o.data = me
    it = S.by_name.get(name)
    if it: _refresh(S, it); S.rec(it, action=f'{why}: {len(dims)} loose parts removed (the rest of the piece kept)')
    return len(dims)


def round5(S):
    """round-4 review (reviews/v8/settle_r4.md)"""
    I = S.by_name.get
    # H1. Bedroom 3: v8_wallfix M11 RCC pier (projects 19 cm along the head wall) clips the bed, Nightstand #142 and its lamp ->
    #     bed + far nightstand slide along the head wall until the bed clears the pier by 2 cm; #142 stands in front of the pier face
    pier = [o for o in S.items if o.name.startswith('v8_wallfix M11 RCC pier')]
    bed = I('Bedroom 3 – Bed #140')
    if pier and bed:
        pmn = np.min([o.mn for o in pier], 0); pmx = np.max([o.mx for o in pier], 0)
        if bed.mn[1] < pmx[1] + 0.02 and bed.mn[0] < pmx[0]:
            dy = (pmx[1] + 0.02) - bed.mn[1]; plan = {}
            for n in ('Bedroom 3 – Bed #140', 'Bedroom 3 – Nightstand #141', 'Bedroom 3 – Nightstand #141 lamp'): plan[n] = (0, dy, 0)
            ns = I('Bedroom 3 – Nightstand #142')
            if ns:
                d = ((pmx[0] + 0.02) - ns.mn[0], (bed.mn[1] + dy - 0.02) - ns.mx[1], 0)
                plan['Bedroom 3 – Nightstand #142'] = d; plan['Bedroom 3 – Nightstand #142 lamp'] = d
            _group_move(S, plan, f'bed + nightstand #141 slid {dy * 100:.0f} cm along the head wall (bed clears the wallfix M11 pier by 2 cm); '
                                 'nightstand #142 stands in front of the pier face, 2 cm off it and off the bed')
        ch = I('Bedroom 3 – Chair #145'); tb = I('Bedroom 3 – Table #144')
        if ch and tb and ch.mn[1] - I('Bedroom 3 – Bed #140').mx[1] < 0.40:   # desk chair tucked toward the desk: more room beside the bed
            _search_move(S, ch, [(0, k * 0.02, 0) for k in range(14, 0, -1)], 'tucked toward the desk (aisle beside the moved bed)')
        rg = I('Bedroom 3 – Rug #139')
        if rg:
            wd = [o for o in S.items if o.name.startswith('Bedroom 3 – Wardrobe')]
            x0 = max([o.mx[0] for o in (I('Bedroom 3 – Nightstand #141'), I('Bedroom 3 – Nightstand #142')) if o] + [bed.mn[0] + 0.40]) + 0.03
            x1 = min([bed.mx[0] + 0.55] + [o.mn[0] - 0.03 for o in wd])
            y0 = bed.mn[1] - 0.45
            y1 = min(bed.mx[1] + 0.45, (ch.mn[1] - 0.05) if ch else 9e9)
            _rug_resize(S, 'Bedroom 3 – Rug #139', (x0, y0), (x1, y1), 'resized around the moved bed (sides/foot as far as the desk chair and wardrobe allow, nightstands off)')
    # M3. Bedroom 2: the bed group slides toward the window wall (wardrobe access); the desk becomes a 30 cm deep writing shelf
    #     so the strip from the foot rail to the desk is >= 0.9 m; the chair (cannot tuck under a 30 cm desk) leaves the room
    b2 = I('Bedroom 2 – Bed #95')     # no slide west: that wall is the West Balcony slider and the bed group already sits at its 0.6 m approach
    t99 = I('Bedroom 2 – Table #99')
    if t99 and b2 and (t99.mx[1] - t99.mn[1]) > 0.32:
        wall = t99.mx[1]; f = 0.30 / (t99.mx[1] - t99.mn[1]); _scale_world(S, t99, f, 1)
        S.move(t99, Vector((0, wall - t99.mx[1], 0)), 'kept on the wall'); S.rec(t99, action='made a 30 cm deep writing shelf (was 51 cm), against the wall')
        if I('Bedroom 2 – Chair #100'): _hide(S, 'Bedroom 2 – Chair #100', 'a 57 cm chair cannot tuck under the 30 cm writing shelf; the foot-rail walkway needs the room')
        lp = I('Bedroom 2 – Table lamp #101')
        if lp: S.move(lp, Vector((0, (wall - 0.01) - lp.mx[1], 0)), 'back against the wall on the slimmer desk')
    if t99 and b2: S.rec(b2, action=f'foot rail to desk front: {(t99.mn[1] - b2.mx[1]):.2f} m')
    n97, w98 = I('Bedroom 2 – Nightstand #97'), I('Bedroom 2 – Wardrobe #98')
    if n97 and w98 and b2 and n97.mx[0] > w98.mn[0] - 0.015:
        gap = w98.mn[0] - b2.mx[0]; w = n97.mx[0] - n97.mn[0]
        if w > gap - 0.03:                                       # 42 cm stand in a 33 cm gap between bed and wardrobe -> a 30 cm stand
            _scale_world(S, n97, (gap - 0.03) / w, 0); S.rec(n97, action=f'narrowed to {(gap - 0.03) * 100:.0f} cm (was {w * 100:.0f} cm): fits the {gap * 100:.0f} cm gap between bed and wardrobe')
        c = (b2.mx[0] + w98.mn[0]) / 2 - (n97.mn[0] + n97.mx[0]) / 2; lp = I('Bedroom 2 – Nightstand #97 lamp')
        S.move(n97, Vector((c, 0, 0)), 'centred between bed and wardrobe (1.5 cm each side)')
        if lp: S.move(lp, Vector(((n97.mn[0] + n97.mx[0]) / 2 - (lp.mn[0] + lp.mx[0]) / 2, 0, 0)), 'centred on the narrowed nightstand')
    r94 = I('Bedroom 2 – Rug #94')
    if r94 and b2 and w98 and t99:                              # wider rug: ~45 cm past the window side, to the wardrobe, ~50 cm past the foot
        rmn, rmx = _body_bb(r94)
        _rug_resize(S, 'Bedroom 2 – Rug #94', (b2.mn[0] - 0.45, rmn[1]), (min(b2.mx[0] + 0.45, w98.mn[0] - 0.05), min(b2.mx[1] + 0.50, t99.mn[1] - 0.35)),
                    'widened around the bed (window side 45 cm, wardrobe side to 5 cm off it, 50 cm past the foot), desk off it')
    # M5. Family Lounge Armchair #133: all four feet >= 10 cm inside the kilim (or fully off it)
    ac, kr = I('Family Lounge – Armchair #133'), I('Family Lounge – Rug #124')
    if ac and kr:
        rmn, rmx = _body_bb(kr)
        def inside(it):
            f = it.v[it.v[:, 2] < it.mn[2] + 0.03][:, :2]
            return len(f) and np.all(f.min(0) >= rmn[:2] + 0.10) and np.all(f.max(0) <= rmx[:2] - 0.10)
        def inside_tol(it):
            f = it.v[it.v[:, 2] < it.mn[2] + 0.03][:, :2]
            return len(f) and np.all(f.min(0) >= rmn[:2] + 0.095) and np.all(f.max(0) <= rmx[:2] - 0.095)
        if not inside_tol(ac):
            fmn = ac.v[ac.v[:, 2] < ac.mn[2] + 0.03][:, :2].min(0)
            dx0 = (rmn[0] + 0.10) - fmn[0]
            c = sorted(((dx0 + i * 0.02, j * 0.03, 0) for i in range(0, 20) for j in range(-8, 9)), key=lambda t: abs(t[0] - dx0) + abs(t[1]))
            if _search_move(S, ac, c, 'onto the kilim: all four feet >= 10 cm inside', ok=inside) is None:
                S.rec(ac, action='no spot with all feet 10 cm inside the kilim (log only)')
    # M6a. Maid's Room -> Utility door: the drying rack of 'Utility / Drying – Decor' stands across the door approach -> removed from it
    th = _threshold("Door Maid's Room – Utility / Drying")
    if th is not None:
        lo = (th[0][0] - 0.05, th[0][1] - 0.62); hi = (th[1][0] + 0.05, th[0][1] + 0.01)
        _drop_islands(S, 'Utility / Drying – Decor', lo, hi, 'drying rack stood across the maid/utility door approach')
    # M7. West Balcony plants inside the wallfix NW-5/M2 duct box and ledge -> moved >= 2 cm clear, else hidden
    duct = [o for o in S.items if o.name.startswith('v8_wallfix NW-5/M2')]
    if duct:
        dmn = np.min([o.mn for o in duct], 0); dmx = np.max([o.mx for o in duct], 0)
        for nm in ('West Balcony – Pot plant #194', 'West Balcony – Plant #191'):
            it = I(nm)
            if not it or not (it.mn[0] < dmx[0] and it.mx[0] > dmn[0] and it.mn[1] < dmx[1] and it.mx[1] > dmn[1]): continue
            up = (dmx[1] + 0.02) - it.mn[1]; dn = (dmn[1] - 0.02) - it.mx[1]
            cands = sorted([(0, up + k * 0.03, 0) for k in range(12)] + [(0, dn - k * 0.03, 0) for k in range(12)], key=lambda t: abs(t[1]))
            if _search_move(S, it, cands, 'moved clear of the wallfix NW-5/M2 duct box and ledge (2 cm+)') is None:
                _hide(S, nm, 'sits in the wallfix NW-5/M2 duct box / ledge; no clear spot on the balcony')
    # Lows. Living: Pouf #23 40 cm off the coffee-table rim on its axis; brass tray table #18 to the sofa's free (north) arm
    p23, t16 = I('Living – Pouf #23'), I('Living – Round table #16')
    if p23 and t16 and I('Living – Rug #11'):                    # the rug grows north so the pouf stands >= 6 cm inside it
        rmn, rmx = _body_bb(I('Living – Rug #11')); want = t16.mx[1] + 0.40 + (p23.mx[1] - p23.mn[1]) + 0.06
        if rmx[1] < want - 0.003: _rug_resize(S, 'Living – Rug #11', (rmn[0], rmn[1]), (rmx[0], want), 'extended north so Pouf #23 (40 cm off the table) stands fully on it')
    if p23 and t16:
        dy = (t16.mx[1] + 0.40) - p23.mn[1]
        if abs(dy) > 0.003: _try_move(S, p23, Vector((0, dy, 0)), 'slid out to 40 cm off the coffee-table rim (on its axis)')
    # (brass tray #18 stays: the sofa's free arm is the Living -> Bed 3 door approach, measured 0.75 m clear with it there)
    # Lows. Deck Plant #160: turned so its foliage keeps >= 5 cm off the living slider glazing
    p160 = I('Deck & Terrace Garden – Plant #160'); sl = [o for o in S.doors if o.name.endswith('Sliding door Living – Deck & Terrace Garden')]
    if p160 and sl:
        best = None
        for deg in (0, 45, 90, 135, 180, 225, 270, 315):
            if deg: _turn(S, p160, math.radians(45))
            cl = _xy_clear(p160, sl[0], zmax=3.0)
            if best is None or cl > best[0] + 0.005: best = (cl, deg)
        _turn(S, p160, math.radians(45))            # back to 0 after the full turn
        if best[1]: _turn(S, p160, math.radians(best[1]))
        S.rec(p160, action=f'turned {best[1]} deg: leaves {best[0] * 100:.1f} cm off the slider frame/glass (plan)')
        if best[0] < 0.05:
            d = Vector(((p160.mn[0] + p160.mx[0]) / 2 - (sl[0].mn[0] + sl[0].mx[0]) / 2, (p160.mn[1] + p160.mx[1]) / 2 - (sl[0].mn[1] + sl[0].mx[1]) / 2, 0))
            d = d.normalized() * (0.05 - best[0] + 0.005); _try_move(S, p160, d, 'stepped out so the leaves stay 5 cm off the glazing')


def round5_post(S):
    """after the support pass: deck urn #161 sunk 4 mm into the grass (contact, no pasted-on look)"""
    p = S.by_name.get('Deck & Terrace Garden – Plant #161')
    if p:
        dz = (_floor_z(S, p) - 0.004) - p.mn[2]
        if abs(dz) > 0.0005: S.move(p, Vector((0, 0, dz)), 'sunk 4 mm into the grass bed (contact)')


def _rug_under_bed(S, rug, bed, stands, cover=0.68, gap=0.03):
    """orientation-aware (v8_wallfix may re-lay the room): head = the bed end nearer the nightstands. The rug runs under >= 2/3 of the
    bed from the foot, and stops >= 3 cm short of the nightstands so their legs stay off it."""
    a = 0 if (bed.mx[0] - bed.mn[0]) > (bed.mx[1] - bed.mn[1]) * 1.15 else 1            # long axis (king is near square: default y)
    bc = (bed.mn[a] + bed.mx[a]) / 2
    sc = np.mean([(s.mn[a] + s.mx[a]) / 2 for s in stands]) if stands else bed.mx[a]
    head = 1 if sc > bc else -1; L = bed.mx[a] - bed.mn[a]
    rmn, rmx = _body_bb(rug)
    if head > 0:
        lim = min([s.mn[a] for s in stands] + [9e9]) - gap; e = rmx[a]; e = max(e, bed.mn[a] + L * cover); e = min(e, lim); d = e - rmx[a]
    else:
        lim = max([s.mx[a] for s in stands] + [-9e9]) + gap; e = rmn[a]; e = min(e, bed.mx[a] - L * cover); e = max(e, lim); d = e - rmn[a]
    if abs(d) > 0.003:
        v = [0, 0, 0]; v[a] = d; _set_pos(S, rug, v, f'slid {abs(d) * 100:.0f} cm: under >= 2/3 of the bed from the foot, nightstand legs fully off it')
    bpy.context.view_layer.update(); rmn, rmx = _body_bb(rug)
    cov = (min(rmx[a], bed.mx[a]) - max(rmn[a], bed.mn[a])) / L
    S.rec(rug, action=f'bed coverage {cov * 100:.0f}% from the foot; head {"+-"[head < 0]}{"xy"[a]}; nightstand gap ' +
          ', '.join(f'{((s.mn[a] - rmx[a]) if head > 0 else (rmn[a] - s.mx[a])) * 100:.1f} cm' for s in stands))


def _min3d(a, b):
    tb = b.tree(); d = 9.0
    for p in a.v[::max(1, len(a.v) // 3000)]:
        n = tb.find_nearest(Vector(p))
        if n[0] is not None: d = min(d, n[3])
    return d


def _saucer(S, it, h=0.022, base=0.008):
    """terracotta saucer under a pot (created once); the pot is lifted onto its base"""
    nm = it.name + ' saucer (v8_settle)'
    if bpy.data.objects.get(nm): return
    sol = it.solid(); u = np.unique(sol.t); pv = sol.v[u]; foot = pv[pv[:, 2] < pv[:, 2].min() + 0.02]
    c = (foot.min(0) + foot.max(0)) / 2; R = max(np.ptp(foot[:, 0]), np.ptp(foot[:, 1])) / 2 + 0.03
    prof = [(0.0, 0.0), (R - 0.004, 0.0), (R, 0.004), (R + 0.004, h), (R - 0.002, h), (R - 0.006, base + 0.002), (R - 0.012, base), (0.0, base)]
    N = 48; verts = []; faces = []
    for i in range(N):
        a = 2 * math.pi * i / N
        for r, z in prof: verts.append((r * math.cos(a), r * math.sin(a), z))
    P = len(prof)
    for i in range(N):
        j = (i + 1) % N
        for k in range(P - 1): faces.append((i * P + k, j * P + k, j * P + k + 1, i * P + k + 1))
    me = bpy.data.meshes.new(nm); me.from_pydata(verts, [], faces); me.update()
    for p in me.polygons: p.use_smooth = True
    pot = [o for o in _meshes(it.root) if 'pot' in o.name.lower() or any(m and re.search('terracotta|clay|pot', m.name, re.I) for m in o.data.materials)]
    if pot and pot[0].data.materials: me.materials.append(pot[0].data.materials[0])
    ob = bpy.data.objects.new(nm, me); bpy.context.scene.collection.objects.link(ob); ob.location = (c[0], c[1], float(pv[:, 2].min()))
    bpy.context.view_layer.update(); si = Item(ob, 'static', 'saucer (created)', bpy.context.evaluated_depsgraph_get()); S.items.append(si); S.by_name[nm] = si
    S.move(it, Vector((0, 0, base)), 'set into a 2 cm terracotta saucer (grounds the foot)')
    S.created.append(nm); S.rec(it, action=f'created saucer {R * 200:.0f} cm dia under the pot')


def apply(log=print, report_path=None):
    global LOG, ERRORS; LOG = log; ERRORS = []
    t0 = time.time()
    bpy.context.view_layer.update()
    try: S = Scene()
    except Exception as e:                                   # never break the chain: report and leave the scene untouched
        LOG(f'v8 settle: scene scan failed, nothing changed: {type(e).__name__}: {e}'); LOG(traceback.format_exc(limit=3))
        rep = {'pkg': 'v8_settle', 'errors': [f'scan: {type(e).__name__}: {e}'], 'moved': [], 'hidden': [], 'removed': [], 'created': []}
        if report_path:
            with open(report_path, 'w') as f: json.dump(rep, f, indent=1)
        return rep
    LOG(f'v8 settle: {len(S.items)} roots ({sum(i.kind == "movable" for i in S.items)} movable), {len(S.walls)} wall solids, '
        f'{len(S.floors)} floors, {len(S.doors)} openings')
    for label, fn in (('review fixes', targeted), ('walls', Scene.pass_walls), ('overlap', Scene.pass_overlap), ('walls (2nd, after nudges)', Scene.pass_walls),
                      ('support', Scene.pass_support), ('static check', Scene.check_static), ('door check', Scene.check_doors), ('doorway check', Scene.check_doorways)):
        _safe(label, fn, S); LOG(f'v8 settle: {label} done', round(time.time() - t0, 1))
        if label == 'support': _safe('round5 post-support', round5_post, S)
    for it in S.items:
        r = S.rec(it)
        r['moved'] = [round(it.moved.x, 4), round(it.moved.y, 4), round(it.moved.z, 4)]; r['dist'] = round(it.moved.length, 4)
        if not r['actions']: r['actions'].append({'action': 'ok' if it.kind in ('movable', 'soft') else 'checked (not movable)'})
    moved = sorted([r for r in S.log.values() if r.get('dist', 0) > 0 or any('carried' in a['action'] for a in r['actions'] if r['kind'] == 'light')],
                   key=lambda r: -r.get('dist', 0))
    rep = {'pkg': 'v8_settle', 'objects_checked': len(S.items), 'moved': [r['name'] for r in moved], 'hidden': S.hidden, 'removed': S.removed, 'created': S.created, 'errors': ERRORS,
           'objects': sorted(S.log.values(), key=lambda r: (-r.get('dist', 0), r['name'])), 'overlap_pairs': S.pairs, 'doorway_blockers': S.doorways, 'doorway_blockers_external': getattr(S, 'doorways_ext', []),
           'thresholds': {'float_gap': [EPS_FLOAT, MAX_DROP], 'sink': [EPS_FLOAT, MAX_SINK], 'wall': [WALL_MIN, WALL_MAX], 'clearance': CLEAR,
                          'overlap_min': OVL_MIN, 'nudge_max': NUDGE_MAX}}
    LOG(f'v8 settle: moved {len(moved)} objects in {time.time() - t0:.1f}s')
    if report_path:
        with open(report_path, 'w') as f: json.dump(rep, f, indent=1)
    return rep


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    rp = None
    if '--report' in a: i = a.index('--report'); rp = a[i + 1]; del a[i:i + 2]
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a[0]))
    rep = apply(report_path=rp or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'v8_settle_report.json'))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a[1]), compress=True)
