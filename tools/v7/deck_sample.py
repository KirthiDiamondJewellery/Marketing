"""sample rendered preview pixels at known 3D points: python3 tools/v7/deck_sample.py <blend> <previews dir>
For each (view, label, world point, target albedo) the point is projected through that view's camera (same VIEWS as deck_previews.py),
and the mean of a 7x7 px patch of the rendered JPEG is printed as hex next to the target albedo."""
import bpy, sys, os, math
import numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
blend, pdir = sys.argv[-2], sys.argv[-1]
sys.argv = [sys.argv[0], blend, '/tmp/_unused']                       # reuse the view table without rendering
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'deck_previews.py')).read()
VIEWS = eval(src[src.index('VIEWS = {') + 8: src.index('\n}\n') + 2])
bpy.ops.wm.open_mainfile(filepath=blend); sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y = 1280, 800
cd = bpy.data.cameras.new('s'); cam = bpy.data.objects.new('s', cd); sc.collection.objects.link(cam); sc.camera = cam
WY = -0.6925
S = [  # view, label, point, target
    ('deck_bar_hero', 'bar slat wall (V7 deck old teak)', (5.30, WY - 0.03, 2.30), '#6b4428-#8a5a30'),
    ('deck_bar_hero', 'return fluted west face (old teak)', (5.99, -3.05, 0.60), '#6b4428-#8a5a30'),
    ('deck_bar_hero', 'backbar fluted doors (old teak)', (5.55, -1.12, 0.50), '#6b4428-#8a5a30'),
    ('deck_bar_hero', 'return worktop (Terrazzo worktop)', (6.17, -2.60, 1.061), '#e8e2d6'),
    ('deck_bar_hero', 'stool 3 seat pad (saffron cotton)', (5.47, -3.36, 0.775), '#e2962a'),
    ('deck_bar_hero', 'foot rail (Antique brass)', (5.78, -2.40, 0.21), 'antique brass'),
    ('deck_bar_hero', 'deck boards', (5.20, -4.30, -0.02), 'deck timber'),
    ('deck_bar', 'lower floating shelf front (old teak)', (5.30, WY - 0.27, 1.31), '#6b4428-#8a5a30'),
    ('deck_bar', 'backbar worktop (Terrazzo worktop)', (5.20, -0.95, 0.921), '#e8e2d6'),
    ('deck_bar', 'slat backer gap at the old vent (black-stained)', (5.40, WY - 0.005, 2.05), '#121010 (vent hidden)'),
    ('deck_bar_hero_dusk', 'slats under the LED channel (2700 K wash)', (5.30, WY - 0.03, 1.10), 'warm wash'),
    ('deck_bar_hero_dusk', 'slats above sconce 1 (scallop)', (5.82, WY - 0.03, 2.25), 'warm scallop'),
    ('deck_bar_dusk', 'dusk sky over the river', (60.0, -45.0, 12.0), 'deep blue hour'),
    ('river_from_railing', 'near bank grass / scrub', (25.0, -95.0, -41.5), 'grass #55642c-#78773f'),
    ('river_from_railing', 'river water (silt olive)', (45.0, -300.0, -44.5), '~#3b4a30 + sky'),
    ('deck_outward', 'armchair seat (teal cotton)', (2.28, -4.35, 0.42), '#1d6b68'),
    ('deck_outward', 'balustrade teak handrail', (3.40, -6.02, 1.10), '#6b4428-#8a5a30'),
]
def patch(img, x, y, r=3):
    h, w = img.shape[:2]; x0, x1 = max(0, x - r), min(w, x + r + 1); y0, y1 = max(0, y - r), min(h, y + r + 1)
    return img[y0:y1, x0:x1, :3].reshape(-1, 3).mean(0)
cache = {}
WB = {v: (3500 if v.endswith('_dusk') else 5000) for v in VIEWS}
print('| view (WB) | object | target albedo | sampled render hex | px |')
print('|---|---|---|---|---|')
for view, label, p, tgt in S:
    eye, t, lens = VIEWS[view][:3]
    cd.lens = lens; cam.location = eye; cam.rotation_euler = (Vector(t) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler(); bpy.context.view_layer.update()
    co = world_to_camera_view(sc, cam, Vector(p)); x = int(co.x * 1280); y = int((1 - co.y) * 800)
    fn = os.path.join(pdir, view + '.jpg')
    if not (0 <= x < 1280 and 0 <= y < 800 and co.z > 0 and os.path.exists(fn)):
        print(f'| {view} ({WB[view]} K) | {label} | {tgt} | (off frame) | {x},{y} |'); continue
    if fn not in cache:
        im = bpy.data.images.load(fn); im.colorspace_settings.name = 'Non-Color'; a = np.array(im.pixels[:], dtype=np.float32).reshape(im.size[1], im.size[0], 4)[::-1]
        cache[fn] = a
    m = patch(cache[fn], x, y)
    srgb = m                                                           # Non-Color: the JPEG's own (display-referred) values
    hx = '#' + ''.join(f'{int(round(min(1, max(0, v)) * 255)):02x}' for v in srgb)
    print(f'| {view} ({WB[view]} K) | {label} | {tgt} | {hx} | {x},{y} |')
