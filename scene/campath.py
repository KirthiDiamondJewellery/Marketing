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
        ((662, 1754), (647, 1614), 0), ((627, 1664), (421, 1664), 0), ((539, 1653), (313, 1679), 1.0), ((539, 1653), (382, 1589), 1.2),
        ((617, 1656), (402, 1669), 0), ((645, 1679), (687, 1854), 0), ((658, 1804), (677, 1954), 0), ((677, 1899), (912, 1914), 0),
        ((736, 1902), (1000, 1880), 0), ((1016, 1902), (1096, 1700), 0), ((1096, 1832), (1100, 1650), 0), ((1096, 1700), (1113, 1500), 0),
        ((1105, 1600), (1115, 1450), 0), ((1109, 1386), (1011, 1149), 0), ((1001, 1189), (694, 1174), 0), ((784, 1174), (627, 1277), 0),
        ((655, 1184), (637, 1376), 0), ((647, 1262), (470, 1396), 0), ((587, 1331), (313, 1445), 0), ((439, 1348), (299, 1179), 0),
        ((335, 1318), (343, 1109), 0), ((328, 1214), (500, 1124), 1.5), ((333, 1331), (597, 1495), 0), ((411, 1344), (687, 1316), 0),
        ((549, 1342), (687, 1267), 0), ((649, 1257), (657, 1010), 0), ((650, 1174), (652, 911), 0), ((649, 1070), (470, 901), 0),
        ((595, 1030), (313, 941), 0), ((530, 1002), (304, 901), 0), ((439, 1002), (304, 822), 0), ((351, 991), (338, 707), 0),
        ((333, 872), (353, 608), 1.5), ((340, 926), (556, 768), 0), ((345, 993), (569, 1040), 0), ((449, 1002), (711, 1010), 0),
        ((559, 1002), (677, 1099), 0), ((599, 1032), (677, 1159), 0), ((649, 1075), (667, 1257), 0), ((659, 1154), (912, 1119), 0),
        ((823, 1159), (1109, 1080), 0), ((1030, 1134), (1099, 911), 0), ((1080, 1001), (1070, 745), 0), ((1070, 802), (863, 726), 0),
        ((961, 730), (694, 717), 0), ((735, 710), (535, 693), 1.2), ((789, 726), (799, 991), 0), ((843, 730), (1109, 726), 0),
        ((1148, 726), (1513, 717), 0), ((1506, 715), (1696, 736), 0), ((1617, 726), (1591, 961), 0), ((1617, 817), (1513, 971), 1.5),
        ((1617, 763), (1562, 941), 0), ((1621, 736), (1895, 862), 0), ((1716, 755), (1786, 1030), 1.2), ((1635, 736), (1596, 961), 0),
        ((1591, 719), (1351, 726), 0), ((1440, 712), (1157, 763), 0), ((1217, 758), (1148, 1010), 0), ((1153, 941), (1139, 1257), 0),
        ((1109, 1209), (1119, 1435), 0), ((1112, 1445), (1420, 1400), 0), ((1112, 1480), (1450, 1440), 0), ((1260, 1475), (1560, 1300), 1.0),
        ((1360, 1430), (1580, 1225), 2.0)]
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
