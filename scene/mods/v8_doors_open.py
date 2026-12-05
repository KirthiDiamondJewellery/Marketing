"""v8 DOORS OPEN: swing the Bath 2 and Powder Room door leaves wide open (camera-path clearance, 5 Dec)

    import v8_doors_open as DO; DO.apply()                      # on the open FINAL blend
    python3 v8_doors_open.py in.blend out.blend                 # CLI (never overwrites in.blend)

Why: the camera clearance study (campath verify, 5 Dec) found
  * 'v8_wallfix Door Bath 2 – Bed 2 leaf' ajar 20 deg into Bath 2: the walkthrough camera passes THROUGH it (frames ~1114-1156);
  * 'v8_wallfix Door Powder Room – Dining leaf' ajar 34 deg into the powder room: it fills 60-90 % of the frame in the powder hold
    (frames ~1645-1690).
What: each leaf is swung, with ALL its hardware (leaf, lever handle pair + roses, the three butt hinges; kick plates / stops / roses are
searched for by name prefix, hierarchy and proximity and would move too - there are none in this scene), about its TRUE hinge axis:
the hinge-pin axis = the common barrel centre of the hinge meshes (r 6.5 mm knuckles, 4.9-7 mm proud of the lining on the swing side,
10-17 mm beyond the leaf's hinge stile = the leaf edge at the lining).  The scene modeller had rotated the leaf + handle about the leaf
origin (the stile centre) and left the hinge flaps at 0 deg; here the 'closed' pose is recovered (leaf / handle rotated back about the
leaf origin, hinges as built) and every part is rotated by the open angle about the pin, so the hinge flaps now ride on the leaf.
  * Bath 2: ANGLE['bath2'] = 87.2 deg about the pin, towards the W wall of Bath 2 (target 90 deg; at 90 the wall-side lever is ~20 mm
    INSIDE the wall, so the leaf parks where the lever stands 9 mm off the plaster; leaf face 37 mm off the wall; camera clearance 0.31 m);
  * Powder: ANGLE['powder'] = 87.0 deg about the pin, towards the S wall of the powder room (the only way the butts allow), clear of the
    WC / vanity / towel shelf: the closest point of the swinging assembly (the wall-side lever) stands 8 mm (GAP_TARGET 5-10 mm) off the
    plaster; the leaf face itself is 35 mm off the plaster / 23 mm off the skirting (the 55 mm lever projection sets the stop).
Nothing is created or deleted; only the matrix (location / rotation) of the door parts changes.  The closed pose of each part is stored
on the part (custom property 'v8_doors_open_closed', written on the first run only) so a second apply() recomputes the same matrices = no-op.
Checks (asserted, logged to mods/v8_doors_open.json): leaf angle about the pin; no BVH overlap of any moved part with any wall, fixture,
furniture or other renderable mesh (and the clearance to them); the leaf + parts inside the room's floor rectangle; idempotent (second
apply = no matrix change); nothing else changed (all other objects' world matrices, visibility, parenting, data, object / mesh counts)."""
import bpy, math, os, sys, json
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

_HERE = os.path.dirname(os.path.abspath(__file__))
LOGF = os.path.join(_HERE, 'v8_doors_open.json')
PROP = 'v8_doors_open_closed'
DOORS = {   # key: (door root empty, room floor the leaf must stay in, target angle deg about the pin)
    'bath2': dict(root='v8_wallfix Door Bath 2 – Bed 2', floor='Floor Bathroom 2'),
    'powder': dict(root='v8_wallfix Door Powder Room – Dining', floor='Floor Powder Room'),
}
ANGLE = {'bath2': 87.2, 'powder': 87.0}          # deg about the pin from closed: the swing-side lever stops ~8 mm off the wall plaster
#   (swing scan, 0.1 deg steps: the lever touches 'Walls' at ~88.0 (bath2) / ~87.8 (powder); at 90 deg it is 18-20 mm INSIDE the wall)
GAP_MIN, GAP_TARGET = 0.005, (0.005, 0.010)      # m: hard minimum clearance to anything / powder: wall gap window
FRAME_PARTS = ('lining', 'threshold')            # the fixed frame of the opening: never moved
HW_WORDS = ('leaf', 'handle', 'lever', 'hinge', 'kick', 'rose', 'stop', 'plate', 'escutcheon', 'pull', 'latch', 'knob')
LOG = {'package': 'v8_doors_open', 'moved': [], 'notes': [], 'checks': {}, 'doors': {}}

def log(*a): print('[v8_doors_open]', *a, flush=True)

# ------------------------------------------------------------------------------------------------ geometry helpers
def _wbb(o, M=None):
    M = o.matrix_world if M is None else M
    P = np.array([list(M @ Vector(c)) for c in o.bound_box]); return P.min(0), P.max(0)

def _rz(a):
    return Matrix.Rotation(a, 4, 'Z')

def parts(key):
    """the leaf and every part that swings with it: name prefix + hierarchy (children of the door root, recursively) + proximity
    (any other object with a hardware word in its name whose bbox touches the leaf's swept disc); the lining / threshold are the frame."""
    R = bpy.data.objects[DOORS[key]['root']]; leaf = bpy.data.objects[R.name + ' leaf']
    out = []
    for o in R.children_recursive:
        tail = o.name[len(R.name):].strip().lower() if o.name.startswith(R.name) else o.name.lower()
        if any(w in tail for w in FRAME_PARTS): continue
        out.append(o)
    for o in bpy.data.objects:                                   # prefix (not parented)
        if o.name.startswith(R.name + ' ') and o not in out and o is not R and not any(w in o.name.lower() for w in FRAME_PARTS):
            out.append(o)
    pin = pin_axis(key, out)
    prox = []
    for o in bpy.data.objects:                                   # proximity: hardware near the swing that is not in the door hierarchy
        if o in out or o is R or o.type not in ('MESH', 'CURVE') or not any(w in o.name.lower() for w in HW_WORDS): continue
        if o.name.startswith(R.name): continue
        lo, hi = _wbb(o)
        if hi[2] < 0 or lo[2] > 2.45: continue
        d = math.hypot(max(lo[0] - pin.x, 0, pin.x - hi[0]), max(lo[1] - pin.y, 0, pin.y - hi[1]))
        if d < 0.02 and (hi - lo).max() < 0.5: prox.append(o)        # touching the pin itself (a stop / plate on the leaf edge)
    LOG['doors'].setdefault(key, {})['proximity_candidates'] = [o.name for o in prox]
    return [leaf] + sorted([o for o in out if o is not leaf] + prox, key=lambda o: o.name)

def pin_axis(key, ps=None):
    """hinge-pin axis (world xy) = mean pin centre of the hinge meshes (the vertex ring within 4.5 mm of the knuckle axis); asserted coaxial."""
    R = bpy.data.objects[DOORS[key]['root']]
    hs = [o for o in R.children if 'hinge' in o.name.lower() and o.type == 'MESH']
    assert hs, f'{key}: no hinge meshes'
    C = []
    for h in hs:
        V = np.array([v.co[:] for v in h.data.vertices]); m = np.hypot(V[:, 0], V[:, 1]) < 0.0045
        c = V[m, :2].max(0) * 0.5 + V[m, :2].min(0) * 0.5           # pin (the r 3.4 mm pin / finial ring inside the r 6.5 mm knuckle), local
        Mc = (_closed_parent_local(h) if h.get(PROP) else h.matrix_basis)
        w = R.matrix_world @ Mc @ Vector((c[0], c[1], 0))
        C.append((w.x, w.y))
    C = np.array(C); assert np.ptp(C, axis=0).max() < 1e-4, f'{key}: hinge barrels not coaxial {C}'
    return Vector((C[:, 0].mean(), C[:, 1].mean(), 0.0))

def _closed_parent_local(o):
    return Matrix([list(o[PROP][i * 4:(i + 1) * 4]) for i in range(4)])

def closed_pose(key, P):
    """closed matrix_basis of every part (stored on the first run): leaf + parts turned like it rotated back about the leaf origin."""
    leaf = P[0]; a0 = leaf.rotation_euler.z; L0 = leaf.matrix_basis.translation.copy()
    out = {}
    for o in P:
        if o.get(PROP) is not None: out[o.name] = _closed_parent_local(o); continue
        assert abs(o.rotation_euler.x) < 1e-6 and abs(o.rotation_euler.y) < 1e-6, f'{o.name}: tilted part'
        assert o.parent == leaf.parent, f'{o.name}: unexpected parent {o.parent}'
        if abs(o.rotation_euler.z - a0) < 1e-4:                        # turned with the leaf about the leaf origin
            B = Matrix.Translation(L0) @ _rz(-a0) @ Matrix.Translation(-L0) @ o.matrix_basis
        else:
            assert abs(o.rotation_euler.z) < 1e-6, f'{o.name}: rot {o.rotation_euler.z} neither leaf angle nor 0'
            B = o.matrix_basis.copy()
        out[o.name] = B
    return out

def open_pose(key, P, C, ang_deg):
    """matrix_basis of every part at ang_deg about the pin (pin expressed in the door root's space)."""
    R = P[0].parent
    pin_w = pin_axis(key); pin_l = R.matrix_world.inverted() @ pin_w
    T = Matrix.Translation(Vector((pin_l.x, pin_l.y, 0))) @ _rz(math.radians(ang_deg)) @ Matrix.Translation(Vector((-pin_l.x, -pin_l.y, 0)))
    return {o.name: T @ C[o.name] for o in P}

# ------------------------------------------------------------------------------------------------ obstacles / clearance
def _mesh_world(o, M=None, dg=None):
    oe = o.evaluated_get(dg) if dg else o
    me = oe.to_mesh(); M = o.matrix_world if M is None else M
    V = [M @ v.co for v in me.vertices]; F = [tuple(p.vertices) for p in me.polygons]
    E = [(V[e.vertices[0]] + V[e.vertices[1]]) * 0.5 for e in me.edges]
    oe.to_mesh_clear(); return V, F, E

def obstacles(key, P, region=1.3):
    """BVHs of every renderable mesh (walls, fixtures, furniture, floors, other doors' frames ...) within `region` m of the pin,
    excluding the moving parts themselves."""
    dg = bpy.context.evaluated_depsgraph_get(); pin = pin_axis(key)
    names = {o.name for o in P}; out = []
    for inst in dg.object_instances:
        ob = inst.object
        if ob.type not in ('MESH', 'CURVE', 'SURFACE', 'FONT', 'META'): continue
        src = ob.original
        if src.name in names or src.hide_render: continue
        M = inst.matrix_world.copy()
        P8 = np.array([list(M @ Vector(c)) for c in ob.bound_box]); lo, hi = P8.min(0), P8.max(0)
        if lo[0] > pin.x + region or hi[0] < pin.x - region or lo[1] > pin.y + region or hi[1] < pin.y - region or lo[2] > 2.5: continue
        try: me = ob.to_mesh()
        except Exception: continue
        if me is None or not len(me.polygons): ob.to_mesh_clear(); continue
        V = [M @ v.co for v in me.vertices]; F = [tuple(p.vertices) for p in me.polygons]
        ob.to_mesh_clear()
        nm = src.name if not inst.is_instance else f'{inst.parent.original.name}>{src.name}'
        out.append(dict(name=nm, lo=lo, hi=hi, V=V, bvh=BVHTree.FromPolygons(V, F, all_triangles=False, epsilon=0.0)))
    return out

def clearance(P, mats, OB, floors=()):
    """(overlaps, min gap, nearest obstacle, per-part gaps) for the parts placed at `mats` (world matrices)"""
    R = P[0].parent; ov = []; best = (9.0, None, None); per = {}
    for o in P:
        Mw = R.matrix_world @ mats[o.name]
        V, F, E = _mesh_world(o, Mw); bv = BVHTree.FromPolygons(V, F, all_triangles=False, epsilon=0.0)
        lo = np.array(V).min(0) - 0.05; hi = np.array(V).max(0) + 0.05; pb = (9.0, None)
        for ob in OB:
            if (ob['lo'] > hi).any() or (ob['hi'] < lo).any(): continue
            if bv.overlap(ob['bvh']): ov.append((o.name, ob['name']))
            if ob['name'] in floors: continue
            if 'hinge' in o.name and (ob['name'] == R.name + ' lining' or 'door casing' in ob['name']): continue
            # ^ the butts sit on the lining / against the architrave by construction (0.5 / 1.7-2.7 mm, the same at every angle)
            d = min((ob['bvh'].find_nearest(p)[3] for p in V + E), default=9.0)
            d2 = min((bv.find_nearest(p)[3] for p in ob['V'] if (lo <= np.array(p)).all() and (np.array(p) <= hi).all()), default=9.0)
            d = min(d, d2)
            if d < pb[0]: pb = (d, ob['name'])
        per[o.name] = (round(pb[0], 4), pb[1])
        if pb[0] < best[0]: best = (pb[0], o.name, pb[1])
    return ov, best, per

def scan(key, lo=60.0, hi=100.0, step=0.5):
    """swing scan: clearance of the door at every angle (for choosing ANGLE; logged)"""
    P = parts(key); C = closed_pose(key, P); OB = obstacles(key, P); fl = (DOORS[key]['floor'],)
    rows = []; a = lo
    while a <= hi + 1e-9:
        ov, best, _ = clearance(P, open_pose(key, P, C, a), OB, fl)
        rows.append((a, len(ov), round(best[0], 4), best[1], best[2])); a += step
    return rows

# ------------------------------------------------------------------------------------------------ snapshot (nothing else changed)
def snapshot():
    S = {}
    for o in bpy.data.objects:
        S[o.name] = (tuple(round(v, 7) for r in o.matrix_world for v in r), o.hide_render, o.hide_viewport, o.parent.name if o.parent else None,
                     o.data.name if o.data else None, tuple(sorted(c.name for c in o.users_collection)))
    S['__counts__'] = (len(bpy.data.objects), len(bpy.data.meshes), len(bpy.data.materials), len(bpy.data.collections), len(bpy.data.images))
    return S

def _angle_about_pin(key, P, C):
    leaf = P[0]; R = leaf.parent
    pin_l = R.matrix_world.inverted() @ pin_axis(key)
    d0 = (C[leaf.name] @ Vector((1, 0, 0, 0))).to_3d(); d1 = (leaf.matrix_basis @ Vector((1, 0, 0, 0))).to_3d()
    a = math.degrees(math.atan2(d0.x * d1.y - d0.y * d1.x, d0.x * d1.x + d0.y * d1.y))
    # the pin must be a fixed point of the closed -> open transform of the leaf
    T = leaf.matrix_basis @ C[leaf.name].inverted(); fp = (T @ Vector((pin_l.x, pin_l.y, 0)) - Vector((pin_l.x, pin_l.y, 0))).length
    return a, fp

def _door(key, pre):
    P = parts(key); C = closed_pose(key, P); LOG['doors'].setdefault(key, {})
    L = LOG['doors'][key]; leaf = P[0]
    L['parts'] = [o.name for o in P]; L['pin_world'] = [round(v, 4) for v in pin_axis(key)[:2]]
    if 'before' not in L:                                              # first pass only (apply() re-runs _door for the idempotence check)
        L['before'] = {o.name: [round(v, 6) for v in list(o.location) + [math.degrees(o.rotation_euler.z)]] for o in P}
        L['before_world'] = {o.name: [round(v, 7) for r in o.matrix_world for v in r] for o in P}
        a_before, _ = _angle_about_pin(key, P, C); L['angle_before_deg_about_pin'] = round(a_before, 2)
        L['angle_before_deg_rotation_euler'] = round(math.degrees(leaf.rotation_euler.z), 2)
    M = open_pose(key, P, C, ANGLE[key]); changed = 0
    for o in P:
        if o.get(PROP) is None: o[PROP] = [v for r in C[o.name] for v in r]
        old = o.matrix_basis.copy()
        if max(abs(a - b) for ra, rb in zip(old, M[o.name]) for a, b in zip(ra, rb)) > 1e-6:      # float32 matrix_basis
            o.matrix_basis = M[o.name]; changed += 1
            LOG['moved'].append(f'{o.name}: loc {tuple(round(v, 4) for v in old.translation)} rotz {math.degrees(old.to_euler().z):.2f} -> '
                                f'loc {tuple(round(v, 4) for v in o.location)} rotz {math.degrees(o.rotation_euler.z):.2f}')
    L['changed_parts'] = changed
    return P, C

def checks(pre, Ps):
    bpy.context.view_layer.update()
    A = {}; issues = []
    for key, (P, C) in Ps.items():
        L = LOG['doors'][key]; leaf = P[0]
        a, fp = _angle_about_pin(key, P, C)
        A[f'{key}_angle'] = dict(ok=abs(a - ANGLE[key]) < 0.01 and fp < 1e-6, value=(round(a, 3), f'pin fixed-point err {fp:.1e}'))
        OB = obstacles(key, P); fl = (DOORS[key]['floor'],)
        mats = {o.name: o.matrix_basis.copy() for o in P}
        ov, best, per = clearance(P, mats, OB, fl)
        L['clearance'] = per; L['min_gap'] = (round(best[0], 4), best[1], best[2])
        A[f'{key}_no_overlap'] = dict(ok=not ov, value=ov[:10])
        A[f'{key}_gap>=5mm'] = dict(ok=best[0] >= GAP_MIN, value=L['min_gap'])
        sw = min((v for n, v in per.items() if 'hinge' not in n), key=lambda v: v[0])         # the swinging leaf + lever (not the butts)
        L['swing_gap'] = sw
        A[f'{key}_swing_gap_5_10mm'] = dict(ok=GAP_TARGET[0] <= sw[0] <= GAP_TARGET[1], value=sw)
        if key == 'powder':
            # the leaf face itself to the S wall plaster / skirting
            lv = [leaf.matrix_world @ v.co for v in leaf.data.vertices]; L['leaf_face_y_min'] = round(min(v.y for v in lv), 4)
        F = bpy.data.objects[DOORS[key]['floor']]; flo, fhi = _wbb(F); inside = []
        for o in P:
            lo, hi = _wbb(o)
            if lo[0] < flo[0] - 1e-4 or hi[0] > fhi[0] + 1e-4 or lo[1] < flo[1] - 1e-4 or hi[1] > fhi[1] + 1e-4: inside.append((o.name, lo[:2].round(4).tolist(), hi[:2].round(4).tolist()))
        A[f'{key}_in_room'] = dict(ok=not inside, value=inside or f'all parts in {F.name} x {flo[0]:.3f}..{fhi[0]:.3f} y {flo[1]:.3f}..{fhi[1]:.3f}')
        lo, hi = _wbb(leaf); L['leaf_bbox_after'] = [lo.round(4).tolist(), hi.round(4).tolist()]
    post = snapshot(); moved = {o.name for P, C in Ps.values() for o in P}
    diff = [k for k in pre if k != '__counts__' and k not in moved and pre[k] != post.get(k)]
    diff += [k for k in post if k not in pre]
    cnt = pre['__counts__'] == post['__counts__']
    A['nothing_else_changed'] = dict(ok=not diff and cnt, value=(diff[:10], pre['__counts__'], post['__counts__']))
    return A, issues

def apply(_second=True):
    pre = snapshot(); Ps = {}
    for key in DOORS: Ps[key] = _door(key, pre)
    bpy.context.view_layer.update()
    A, issues = checks(pre, Ps)
    if _second:                                                        # idempotence: a second apply must not move anything
        s1 = snapshot(); n_moved = len(LOG['moved'])
        for key in DOORS: _door(key, s1)
        bpy.context.view_layer.update(); s2 = snapshot()
        d = [k for k in s1 if s1[k] != s2.get(k)]
        A['idempotent'] = dict(ok=not d and len(LOG['moved']) == n_moved, value=d[:10] or 'second apply: 0 matrices changed')
        del LOG['moved'][n_moved:]
    LOG['checks'] = dict(asserts=A, issues=issues)
    log('asserts', json.dumps({k: (v['ok'], v['value']) for k, v in A.items()}, default=str))
    json.dump(LOG, open(LOGF, 'w'), indent=1, default=str)
    bad = [k for k, v in A.items() if not v['ok']]
    assert not bad, f'v8_doors_open asserts failed: {bad}'
    bpy.context.scene['v8_doors_open_applied'] = json.dumps(ANGLE)
    log('moved', len(LOG['moved']), '->', LOGF)
    return LOG

if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    src, dst = args[0], args[1]
    if os.path.abspath(src) == os.path.abspath(dst) or (os.path.exists(dst) and os.path.samefile(src, dst)): raise SystemExit('refusing to overwrite the input blend')
    bpy.ops.wm.open_mainfile(filepath=src)
    apply()
    bpy.ops.wm.save_as_mainfile(filepath=dst, compress=True)
    print('SAVED', dst, flush=True)
