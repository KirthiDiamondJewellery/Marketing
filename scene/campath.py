"""Walkthrough camera for Apartment 13C (v4): timed key poses (camera point + look-at point, plan pixels), smoothed with
Catmull-Rom splines in time.  API: DURATION, LENGTH, pose(t) -> (loc, rot), apply(cam, t), LENS, SENSOR_W."""
import os, sys, math
import bpy  # noqa: F401  (makes mathutils importable with the pip bpy module)
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, 'mods'))
from common import plan_xy
LENS, SENSOR_W, CAM_H, LOOK_H, SHIFT_Y = 20.0, 36.0, 1.48, 1.48, -0.12
# (camera plan px, look-at plan px, hold seconds before moving on)
KEYS = [((1310, 585), (1190, 600), 0.6), ((1285, 650), (1215, 800), 0), ((1185, 730), (1460, 880), 1.0), ((1150, 880), (1480, 930), 0),
        ((1145, 1030), (1420, 800), 0.4), ((1110, 960), (860, 930), 0), ((1075, 800), (760, 960), 1.0), ((1000, 728), (900, 520), 1.0),
        ((905, 738), (1010, 430), 1.2), ((1060, 775), (1100, 1150), 0), ((1110, 1170), (900, 1300), 0.8), ((1108, 1350), (850, 1565), 0),
        ((1115, 1530), (1110, 1750), 0), ((1112, 1625), (1096, 1830), 0), ((1096, 1700), (907, 1717), 0.8),
        ((1096, 1832), (907, 1717), 0), ((1016, 1902), (907, 1690), 1.2), ((736, 1902), (571, 1902), 0), ((658, 1902), (645, 1617), 1.2),
        ((736, 1902), (1000, 1880), 0), ((1016, 1902), (1096, 1700), 0), ((1096, 1832), (1100, 1650), 0), ((1096, 1700), (1113, 1500), 0),
        ((1105, 1600), (1115, 1450), 0), ((1112, 1445), (1420, 1400), 0), ((1112, 1480), (1450, 1440), 0),
        ((1260, 1475), (1560, 1300), 1.0), ((1360, 1430), (1580, 1225), 2.0)]
SPEED, TURN = 0.7, 56.0      # m/s walking pace; deg/s max comfortable turn
def _v(px): x, y = plan_xy(*px); return Vector((x, y))
_cam = [_v(k[0]) for k in KEYS]; _look = [_v(k[1]) for k in KEYS]
def _ang(i):
    d = _look[i] - _cam[i]; return math.degrees(math.atan2(d.y, d.x))
_T = [0.0]
for i in range(1, len(KEYS)):
    dist = (_cam[i] - _cam[i - 1]).length; dang = abs((_ang(i) - _ang(i - 1) + 180) % 360 - 180)
    _T.append(_T[-1] + KEYS[i - 1][2] + max(dist / SPEED, dang / TURN, 1.2))
DURATION = _T[-1] + KEYS[-1][2]
LENGTH = sum((b - a).length for a, b in zip(_cam, _cam[1:]))
def _seg(t):
    """key index i and local parameter u in [0,1] (holds keep u = 0)"""
    for i in range(len(_T) - 1):
        start = _T[i] + KEYS[i][2]
        if t < _T[i + 1]:
            if t <= start: return i, 0.0
            u = (t - start) / (_T[i + 1] - start); hs, he = KEYS[i][2] > 0, KEYS[i + 1][2] > 0
            if hs and he: return i, u * u * (3 - 2 * u)
            if hs: return i, u * u * (2 - u)
            if he: return i, u * (1 + u - u * u)
            return i, u
    return len(_T) - 2, 1.0
def _cr(P, i, u):
    p0, p1, p2, p3 = P[max(0, i - 1)], P[i], P[i + 1], P[min(len(P) - 1, i + 2)]
    return 0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3)
def _ease_time(t):
    """identity: the first and last keys hold, and segments leaving/entering a hold are eased in _seg"""
    return t
def pose(t):
    t = max(0.0, min(DURATION, t)); i, u = _seg(t)
    p = _cr(_cam, i, u); a = _cr(_look, i, u)
    loc = Vector((p.x, p.y, CAM_H)); rot = (Vector((a.x, a.y, LOOK_H)) - loc).to_track_quat('-Z', 'Y').to_euler()
    return loc, rot
def apply(cam, t):
    loc, rot = pose(t); cam.location = loc; cam.rotation_euler = rot
    cam.data.type = 'PERSP'; cam.data.lens = LENS; cam.data.sensor_width = SENSOR_W; cam.data.sensor_fit = 'HORIZONTAL'; cam.data.clip_start = 0.05; cam.data.clip_end = 300; cam.data.shift_y = SHIFT_Y
    return loc, rot
if __name__ == '__main__': print(f'path {LENGTH:.1f} m, duration {DURATION:.1f} s, keys at', [round(x, 1) for x in _T])
