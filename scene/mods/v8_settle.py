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
import bpy, json, math, os, re, sys, time
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

LOG = print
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
        self.log = {}; self.hidden = []; self.removed = []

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
                r['actions'].append({'action': 'straddles a rug edge (some feet on the rug, some off), log only', 'rug': on[0][1], 'on': len(on), 'of': len(sp)})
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
        self.doorways = []
        for op in bpy.data.objects.get('Openings').children if bpy.data.objects.get('Openings') else []:
            if not re.match(r'(sliding )?door', op.name, re.I): continue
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
                    self.doorways.append({'door': op.name, 'side': side, 'opening_m': round(width, 3), 'clear_m': round(float(free), 3), 'pieces': names})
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
    if rug and tab:
        top = tab.v[tab.v[:, 2] > tab.mx[2] - 0.03]; tmn, tmx = top.min(0), top.max(0)
        body = [c for c in rug.root.children if 'body' in c.name.lower()]
        bmn, bmx = rug.mn, rug.mx
        if body:
            bw = np.array([list(body[0].matrix_world @ Vector(b)) for b in body[0].bound_box]); bmn, bmx = bw.min(0), bw.max(0)
        want = (tmx - tmn)[:2] + 2 * 0.65; have = (bmx - bmn)[:2]; f = want / have
        if np.any(np.abs(f - 1) > 0.005):
            _scale_item(S, rug, (float(f[0]), float(f[1])))
            ctr = (tmn + tmx)[:2] / 2; rc = np.array(rug.root.location)[:2]; d = ctr - rc
            rug.shift(Vector((d[0], d[1], 0)))
            S.rec(rug, action=f'resized to run 0.65 m past the table on every side (x{f[0]:.3f}, y{f[1]:.3f}) and centred on it', dist=round(float(np.hypot(*d)), 4))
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
    round3(S)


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


def _threshold(name):
    op = bpy.data.objects.get(name)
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
                               ('Powder Room – olive branches', 'Powder Room – marble vanity', 1.0, {'max_r': 0.5, 'step': 0.02}),
                               ('Deck & Terrace Garden – Plant #161', 'Deck & Terrace Garden – Shrub #177', 0.6, {'clear_of': 'Deck & Terrace Garden – Shrub #177', 'max_r': 1.2, 'step': 0.05})):
        it, ho = I(nm), I(host)
        if not (it and ho): continue
        co = I(kw.pop('clear_of')) if 'clear_of' in kw else None
        bad = bool(S._overlapping(it, [ho], (0, 0, 0.004))) if co is None else _xy_clear(it, co) < 0.10   # 4 mm lift: ignore resting contact
        if bad:
            _relocate(S, it, f'moved out of {host} to the nearest free flat spot', ztop, clear_of=co, **kw)

def apply(log=print, report_path=None):
    global LOG; LOG = log
    t0 = time.time()
    bpy.context.view_layer.update()
    S = Scene()
    LOG(f'v8 settle: {len(S.items)} roots ({sum(i.kind == "movable" for i in S.items)} movable), {len(S.walls)} wall solids, '
        f'{len(S.floors)} floors, {len(S.doors)} openings')
    targeted(S); LOG('v8 settle: review fixes done', round(time.time() - t0, 1))
    S.pass_walls(); LOG('v8 settle: walls done', round(time.time() - t0, 1))
    S.pass_overlap(); LOG('v8 settle: overlap done', round(time.time() - t0, 1))
    S.pass_walls(); LOG('v8 settle: walls (2nd, after nudges) done', round(time.time() - t0, 1))
    S.pass_support(); LOG('v8 settle: support done', round(time.time() - t0, 1))
    S.check_static(); S.check_doors(); S.check_doorways()
    for it in S.items:
        r = S.rec(it)
        r['moved'] = [round(it.moved.x, 4), round(it.moved.y, 4), round(it.moved.z, 4)]; r['dist'] = round(it.moved.length, 4)
        if not r['actions']: r['actions'].append({'action': 'ok' if it.kind in ('movable', 'soft') else 'checked (not movable)'})
    moved = sorted([r for r in S.log.values() if r.get('dist', 0) > 0 or any('carried' in a['action'] for a in r['actions'] if r['kind'] == 'light')],
                   key=lambda r: -r.get('dist', 0))
    rep = {'pkg': 'v8_settle', 'objects_checked': len(S.items), 'moved': [r['name'] for r in moved], 'hidden': S.hidden, 'removed': S.removed,
           'objects': sorted(S.log.values(), key=lambda r: (-r.get('dist', 0), r['name'])), 'overlap_pairs': S.pairs, 'doorway_blockers': S.doorways,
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
