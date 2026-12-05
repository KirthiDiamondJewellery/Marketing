# r12 framings: lit plaster (no emitters / LED glow / sky), petrol back and lit teak boxes per camera, 1280x800 px
PLASTER = {
 'a_from_family': [(1140, 300, 1220, 600), (440, 150, 465, 350)],
 'b_oblique':     [(207, 250, 277, 550)],
 'c_linen_ajar':  [(20, 200, 140, 600)],
 'd_library_up':  [(150, 368, 260, 598), (1040, 338, 1120, 488)],
 'e_low':         [(515, 150, 590, 500)],
}
PETROL = {
 'a_from_family': [(645, 300, 695, 330), (500, 295, 550, 320)],
 'b_oblique':     [(372, 560, 492, 680)],
 'c_linen_ajar':  [(260, 50, 400, 160)],
 'd_library_up':  [(600, 433, 640, 458), (610, 253, 700, 278)],
 'e_low':         [],
}
TEAK = {
 'a_from_family': [(465, 420, 478, 660)],
 'b_oblique':     [(682, 330, 698, 520)],
 'c_linen_ajar':  [(262, 450, 315, 780)],
 'd_library_up':  [(780, 338, 900, 538)],
 'e_low':         [(660, 200, 840, 600)],
}
import sys, json, colorsys, numpy as np
from PIL import Image
D = sys.argv[1]; STEPS = [3000, 3250, 3500, 3800, 4200, 5000]
def px(path, boxes):
    im = np.asarray(Image.open(path).convert('RGB')).astype(float)
    return np.concatenate([im[y0:y1, x0:x1].reshape(-1, 3) for x0, y0, x1, y1 in boxes]) if boxes else None
out = {}; MASKS = {}
import os
for c in PLASTER:
    if not os.path.exists('%s/wb3800/%s.jpg' % (D, c)): continue
    rows = []
    for w in STEPS:
        f = '%s/wb%d/%s.jpg' % (D, w, c)
        p = px(f, PLASTER[c]); rb = float(np.median(p[:, 0] - p[:, 2])); v = float(p.max(1).mean() / 255)
        hue = None
        if PETROL[c]:   # petrol: fixed mask of petrol-coloured back-panel pixels (from the 3800 render), same pixels at every step
            if c not in MASKS:
                ref = np.asarray(Image.open('%s/wb3800/%s.jpg' % (D, c)).convert('HSV')).astype(float) / 255
                MASKS[c] = (ref[..., 0] * 360 > 150) & (ref[..., 0] * 360 < 215) & (ref[..., 1] > 0.4) & (ref[..., 2] > 0.10)
            im = np.asarray(Image.open(f).convert('RGB')).astype(float)
            m = im[MASKS[c]].mean(0) / 255; hue = round(colorsys.rgb_to_hsv(*m)[0] * 360, 1)
        tk = px(f, TEAK[c]).mean(0) / 255; th = round(colorsys.rgb_to_hsv(*tk)[0] * 360, 1)
        rows.append({'wb': w, 'plaster_RB': round(rb, 1), 'plaster_V': round(v, 2), 'petrol_h': hue, 'teak_h': th})
    ok = [r for r in rows if r['plaster_RB'] >= 4 and r['teak_h'] >= 14 and (r['petrol_h'] is None or 165 <= r['petrol_h'] <= 185)]
    def miss(r):    # total miss across the three checks (STYLE cea2fe1)
        m = max(0.0, 4 - r['plaster_RB']) + max(0.0, 14 - (r['teak_h'] if r['teak_h'] < 180 else r['teak_h'] - 360))
        if r['petrol_h'] is not None: m += max(0.0, 165 - r['petrol_h']) + max(0.0, r['petrol_h'] - 185)
        return m
    if ok: pick, note = ok[0], 'lowest step with plaster R-B >= +4, teak h>=14 and petrol h165-185'
    else: pick = min(rows, key=miss); note = 'EXCEPTION: no step passes all; smallest total miss (%.1f)' % miss(pick)
    out[c] = {'steps': rows, 'chosen': pick['wb'], 'note': note}
    print(c, 'chosen', pick['wb'], note); [print('   ', r) for r in rows]
json.dump(out, open('%s/grade.json' % D, 'w'), indent=1)
