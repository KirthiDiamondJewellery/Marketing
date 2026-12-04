"""v6 walkthrough access tweaks, applied at render time on top of out/v5.blend (the blend itself is never modified).
   import v6_doors; v6_doors.apply()
1. Bathroom 1 door: the leaf (+ handle) stood almost closed (15 deg); it is swung fully open (90 deg, into the bathroom, against the
   west wall, the same pose as the mirrored Bathroom 2 door) about its hinge axis, as restyle.py 6d did for the foyer door.
2. Bedroom 2: the desk chair is pushed in under the desk and the pouf that stood in front of the Bathroom 2 door moves to the window
   corner beside the bed, so the camera can walk from the bedroom door to the bathroom door.
3. Bedroom 1: the desk chair (which blocked the walk along the foot of the bed to the window side) turns 90 deg to stand at the east end
   of the desk, and the floor plant by the door moves 0.85 m west along the south wall, so the camera can reach the Bathroom 1 door.
Both are idempotent (guarded by a custom property on the scene)."""
import bpy, math
from mathutils import Matrix, Vector


def _rotate_leaf(door, angle, log):
    leaf = bpy.data.objects.get(f'{door} leaf')
    if not leaf: log('v6_doors: no leaf for', door); return
    bpy.context.view_layer.update()
    hg = bpy.data.objects.get(f'{door} hinge 1')                    # pivot = hinge knuckle axis (as v5_baths._door_ajar used)
    hp = (hg or leaf).matrix_world.translation.copy(); hp.z = 0.0
    R = Matrix.Translation(hp) @ Matrix.Rotation(angle, 4, 'Z') @ Matrix.Translation(-hp)
    moved = []
    for o in bpy.data.objects:
        if o.name.startswith(door) and o.parent and o.parent.name == door and any(k in o.name for k in ('leaf', 'handle')):
            o.matrix_world = R @ o.matrix_world; moved.append(o.name)
    log('v6_doors:', door, 'rotated', round(math.degrees(angle), 1), 'deg:', moved)


def _move_root(name, dxy, log):
    o = bpy.data.objects.get(name)
    if not o: log('v6_doors: missing', name); return
    o.matrix_world = Matrix.Translation(Vector((dxy[0], dxy[1], 0))) @ o.matrix_world
    log('v6_doors: moved', name, 'by', dxy)


def _turn_move_root(name, angle, centre_xy, log):
    """rotate a furniture root about its footprint centre and put that centre at centre_xy"""
    import common as C
    o = bpy.data.objects.get(name)
    if not o: log('v6_doors: missing', name); return
    lo, hi = C.bounds([q for q in C.family(o) if q.type == 'MESH']); c = (lo + hi) / 2
    M = Matrix.Translation(Vector((centre_xy[0], centre_xy[1], 0))) @ Matrix.Rotation(angle, 4, 'Z') @ Matrix.Translation(Vector((-c.x, -c.y, 0)))
    o.matrix_world = M @ o.matrix_world
    log('v6_doors: turned', name, round(math.degrees(angle)), 'deg, centre', tuple(round(v, 2) for v in c[:2]), '->', centre_xy)


def apply(log=print):
    sc = bpy.context.scene
    if sc.get('v6_doors_applied'): log('v6_doors: already applied'); return
    # 1. Bathroom 1 door: 15 deg -> 90 deg open (leaf z-rotation 0.262 -> pi/2, i.e. +75 deg about the hinge)
    leaf = bpy.data.objects.get('Door Bath 1 – Bed 1 leaf')
    if leaf:
        bpy.context.view_layer.update()
        cur = leaf.matrix_world.to_euler().z
        _rotate_leaf('Door Bath 1 – Bed 1', math.pi / 2 - cur, log)
    # 2. Bedroom 2 furniture nudges (clear the route bedroom door -> bathroom 2 door)
    _move_root('Bedroom 2 – Chair #100', (0.0, 0.38), log)          # tucked under the desk (seat goes under the top)
    _move_root('Bedroom 2 – Pouf #102', (0.0, -1.05), log)          # to the window corner beside the bed
    # 3. Bedroom 1 (clear the route bedroom door -> foot of the bed -> window side -> bathroom 1 door)
    _turn_move_root('Bedroom 1 – Chair #82', -math.pi / 2, (-6.06, 0.0), log)
    _move_root('Bedroom 1 – Plant #85', (-0.85, 0.0), log)
    bpy.context.view_layer.update()
    sc['v6_doors_applied'] = 1
