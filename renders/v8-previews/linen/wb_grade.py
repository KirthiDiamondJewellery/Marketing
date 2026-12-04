# lit plaster (no emitters, LED glow, sky) and petrol-back boxes per camera, in 1280x800 px
PLASTER = {
 'a_from_family': [(60, 200, 420, 500), (1110, 300, 1130, 450)],
 'b_oblique':     [(15, 250, 85, 550)],
 'c_linen_ajar':  [(1090, 260, 1110, 600)],
 'd_library_up':  [(150, 330, 260, 560), (1040, 300, 1120, 450)],
 'e_low':         [(515, 150, 590, 500)],
}
PETROL = {
 'a_from_family': [(858, 382, 898, 408), (742, 377, 778, 393)],
 'b_oblique':     [(180, 560, 300, 680)],
 'c_linen_ajar':  [(460, 40, 600, 60), (100, 40, 220, 160)],
 'd_library_up':  [(600, 395, 640, 420), (610, 215, 700, 240)],
 'e_low':         [],
}
TEAK = {
 'a_from_family': [(720, 520, 735, 680)],
 'b_oblique':     [(455, 330, 485, 520)],
 'c_linen_ajar':  [(70, 450, 120, 780)],
 'd_library_up':  [(780, 300, 900, 500)],
 'e_low':         [(660, 200, 840, 600)],
}
import sys, json, colorsys, numpy as np
from PIL import Image
D = sys.argv[1]; STEPS = [3000, 3250, 3500, 3800, 4200, 5000]
def px(path, boxes):
    im = np.asarray(Image.open(path).convert('RGB')).astype(float)
    return np.concatenate([im[y0:y1, x0:x1].reshape(-1, 3) for x0, y0, x1, y1 in boxes]) if boxes else None
out = {}
for c in PLASTER:
    rows = []
    for w in STEPS:
        f = '%s/wb%d/%s.jpg' % (D, w, c)
        p = px(f, PLASTER[c]); rb = float(np.median(p[:, 0] - p[:, 2])); v = float(p.max(1).mean() / 255)
        t = px(f, PETROL[c])
        hue = None
        if t is not None:
            m = t.mean(0) / 255; hue = round(colorsys.rgb_to_hsv(*m)[0] * 360, 1)
        tk = px(f, TEAK[c]).mean(0) / 255; th = round(colorsys.rgb_to_hsv(*tk)[0] * 360, 1)
        rows.append({'wb': w, 'plaster_RB': round(rb, 1), 'plaster_V': round(v, 2), 'petrol_h': hue, 'teak_h': th})
    ok = [r for r in rows if r['plaster_RB'] >= 4 and r['teak_h'] >= 14 and (r['petrol_h'] is None or 165 <= r['petrol_h'] <= 185)]
    if ok: pick, note = ok[0], 'lowest step with plaster R-B >= +4, teak h>=14 and petrol h165-185'
    else:
        inr = [r for r in rows if r['petrol_h'] is not None and 165 <= r['petrol_h'] <= 185 and r['teak_h'] >= 14] or [r for r in rows if r['petrol_h'] is not None and 165 <= r['petrol_h'] <= 185]
        if inr: pick = max(inr, key=lambda r: r['plaster_RB']); note = 'EXCEPTION: no step passes both; petrol in range with best R-B'
        else: pick = max(rows, key=lambda r: r['plaster_RB']); note = 'EXCEPTION: nothing in range; best R-B'
    out[c] = {'steps': rows, 'chosen': pick['wb'], 'note': note}
    print(c, 'chosen', pick['wb'], note); [print('   ', r) for r in rows]
json.dump(out, open('%s/grade.json' % D, 'w'), indent=1)
