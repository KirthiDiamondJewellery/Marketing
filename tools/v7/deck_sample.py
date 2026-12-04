"""sample rendered preview pixels per OBJECT: python3 tools/v7/deck_sample.py <blend> <previews dir>
For each (view, label, 'object substring&material substring', target albedo): rays are cast through a 128 x 80 pixel grid of that view's camera (same VIEWS as
deck_previews.py); the pixels whose first hit matches (object name | material name contains every '&' part) are kept, and the mean of the lit ones
(60th-90th luminance percentile) of the rendered JPEG is printed as hex, with the pixel count.  The camera WB of the view is listed."""
import bpy, sys, os
import numpy as np
from mathutils import Vector
blend, pdir = sys.argv[-2], sys.argv[-1]
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'deck_previews.py')).read()
VIEWS = eval(src[src.index('VIEWS = {') + 8: src.index('\n}\n') + 2])
import json
_g = os.path.join(pdir, 'grade.json'); G = json.load(open(_g)) if os.path.exists(_g) else {}
WB = {v: (f"{G[v]['wb']:.0f} K, R-B {G[v]['neutral_RB']:+.0f}, teak h {G[v].get('teak_hue', float('nan')):.0f}, teal/emerald h {G[v].get('teal_emerald_hue', float('nan')):.0f}" if v in G else ('3500 K' if v.endswith('_dusk') else '5000 K')) for v in VIEWS}
bpy.ops.wm.open_mainfile(filepath=blend); sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
W_, H_ = 1280, 800
S = [  # view, label, object-name substring, target
    ('deck_bar_hero', 'bar slat wall', 'Bar slat ', 'V7 deck old teak #6b4428-#8a5a30'),
    ('deck_bar_hero', 'backbar fluted doors', 'Bar door flutes&V7 deck old teak', 'V7 deck old teak #6b4428-#8a5a30'),
    ('deck_bar_hero', 'return fluted faces', 'Bar counter&V7 deck old teak', 'V7 deck old teak #6b4428-#8a5a30'),
    ('deck_bar_hero', 'return worktop', 'Bar counter top', 'Terrazzo worktop #e4dccb'),
    ('deck_bar_hero', 'stool seat pads', 'Bar stool&cotton saffron', 'saffron cotton #e2962a'),
    ('deck_bar_hero', 'brass foot rail', 'Bar foot rail', 'Antique brass'),
    ('deck_bar_hero', 'jhoola frame', 'Jhoola swing&V7 deck old teak', 'V7 deck old teak #6b4428-#8a5a30'),
    ('deck_bar', 'floating shelves', 'Bar shelf ', 'V7 deck old teak #6b4428-#8a5a30'),
    ('deck_bar', 'backbar worktop', 'Bar backbar top', 'Terrazzo worktop #e4dccb'),
    ('deck_bar', 'slat backer (vent hidden)', 'Bar slat backer', 'black-stained #121010'),
    ('deck_bar_hero_dusk', 'bar slat wall, LED + sconce lit', 'Bar slat ', 'old teak under 2700 K'),
    ('deck_bar_dusk', 'bar slat wall', 'Bar slat ', 'old teak under 2700 K'),
    ('deck_outward', 'balustrade teak handrail', 'teak handrail&V7 deck old teak', 'V7 deck old teak #6b4428-#8a5a30'),
    ('deck_outward', 'planter bed', 'Planter bed&V7 deck old teak', 'V7 deck old teak #6b4428-#8a5a30'),
    ('deck_outward', 'armchair seats', 'Armchair&cotton teal', 'teal cotton #1d6b68'),
    ('deck_outward', 'planting', 'Planter bed grasses', 'greens #24331c-#8f8a52'),
    ('deck_outward', 'armchair frames', 'Armchair&V7 deck old teak', 'V7 deck old teak #6b4428-#8a5a30'),
    ('deck_column', 'column lime render', 'structural column', 'V7 deck lime plaster #ece3d3'),
    ('deck_column', 'column jasmine leaves', 'Column jasmine leaves', '#24401f'),
    ('deck_column', 'brass cable trellis', 'Column trellis', 'Antique brass'),
    ('deck_column', 'planter bed / coping teak', 'Planter&V7 deck old teak', 'V7 deck old teak #6b4428-#8a5a30'),
    ('deck_outward', 'jhoola frame', 'Jhoola swing&V7 deck old teak', 'V7 deck old teak #6b4428-#8a5a30'),
    ('deck_bar_seat', 'return worktop', 'Bar counter top', 'Terrazzo worktop #e4dccb'),
    ('deck_bar_hero_dusk', 'deck boards under the return lip LED', 'Floor Deck', 'deck timber, 2700 K pool'),
]
def cam_for(view):
    eye, t, lens = VIEWS[view][:3]
    cd = bpy.data.cameras.new('s'); cd.lens = lens
    cam = bpy.data.objects.new('s', cd); sc.collection.objects.link(cam)
    cam.location = eye; cam.rotation_euler = (Vector(t) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler(); bpy.context.view_layer.update()
    return cam
def rays(cam):
    M = cam.matrix_world; R = M.to_3x3(); f = cam.data.lens / 36.0 * W_          # focal length in px (36 mm sensor fitted to the width)
    for py in range(0, H_, 10):
        for px in range(0, W_, 10):
            d = (R @ Vector((px + 5 - W_ / 2, -(py + 5 - H_ / 2), -f))).normalized()
            hit, loc, nrm, idx, ob, mx = sc.ray_cast(dg, M.translation, d)
            mn = ''
            if hit and ob.type == 'MESH':
                me = ob.evaluated_get(dg).data
                if idx < len(me.polygons):
                    mi = me.polygons[idx].material_index; ms = ob.material_slots
                    mn = ms[mi].material.name if mi < len(ms) and ms[mi].material else ''
            yield px + 5, py + 5, ((ob.name + ' | ' + mn) if hit else '')
hits = {}; imgs = {}
print('| view (camera WB) | object | target albedo | sampled render hex (lit pixels) | n px |')
print('|---|---|---|---|---|')
for view, label, sub, tgt in S:
    if view not in hits:
        cam = cam_for(view); hits[view] = list(rays(cam)); bpy.data.objects.remove(cam, do_unlink=True)
        im = bpy.data.images.load(os.path.join(pdir, view + '.jpg')); im.colorspace_settings.name = 'Non-Color'
        imgs[view] = np.array(im.pixels[:], dtype=np.float32).reshape(im.size[1], im.size[0], 4)[::-1, :, :3]
    px = np.array([imgs[view][y, x] for x, y, n in hits[view] if all(k in n for k in sub.split('&'))])
    if len(px) == 0: print(f'| {view} ({WB[view]}) | {label} | {tgt} | (not in frame) | 0 |'); continue
    lum = px @ np.array([0.2126, 0.7152, 0.0722]); lo, hi = np.percentile(lum, 60), np.percentile(lum, 90)
    sel = px[(lum >= lo) & (lum <= hi)] if len(px) > 4 else px
    hx = '#' + ''.join(f'{int(round(min(1, max(0, v)) * 255)):02x}' for v in sel.mean(0))
    print(f'| {view} ({WB[view]}) | {label} | {tgt} | {hx} | {len(px)} |')
