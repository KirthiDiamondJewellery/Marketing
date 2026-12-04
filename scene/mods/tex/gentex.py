"""procedural textile prints rendered with PIL (deterministic) -> scene/mods/tex/*.png"""
import numpy as np, math, random
from PIL import Image, ImageDraw, ImageFilter
OUT = '/root/w/scene/mods/tex/'
def hexc(h): h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
def jitter_poly(pts, r, rng): return [(x + rng.uniform(-r, r), y + rng.uniform(-r, r)) for x, y in pts]
def flower(d, cx, cy, R, col, rng, petals=5, centre=None):
    for k in range(petals):
        a = 2 * math.pi * k / petals + rng.uniform(-.15, .15); px, py = cx + R * .55 * math.cos(a), cy + R * .55 * math.sin(a)
        rr = R * rng.uniform(.42, .5); d.ellipse([px - rr, py - rr * .8, px + rr, py + rr * .8], fill=col)
    if centre: d.ellipse([cx - R * .25, cy - R * .25, cx + R * .25, cy + R * .25], fill=centre)
def leaf(d, cx, cy, L, ang, col):
    pts = []
    for t in np.linspace(0, 1, 9): pts.append((cx + L * t * math.cos(ang) - L * .28 * math.sin(math.pi * t) * math.sin(ang), cy + L * t * math.sin(ang) + L * .28 * math.sin(math.pi * t) * math.cos(ang)))
    for t in np.linspace(1, 0, 9): pts.append((cx + L * t * math.cos(ang) + L * .28 * math.sin(math.pi * t) * math.sin(ang), cy + L * t * math.sin(ang) - L * .28 * math.sin(math.pi * t) * math.cos(ang)))
    d.polygon(pts, fill=col)
def ink(img, rng, amount=18):
    """hand-print irregularity: uneven ink + slight misregistration blur"""
    a = np.asarray(img).astype(np.float32); h, w, _ = a.shape
    n = np.random.RandomState(rng.randrange(1 << 30)).rand(h // 16 + 2, w // 16 + 2)
    n = np.asarray(Image.fromarray((n * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)).astype(np.float32) / 255
    a = a * (1 - amount / 255 * (n[..., None] - .5) * 2); return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
def block_print(S=1024):
    rng = random.Random(7); img = Image.new('RGB', (S, S), hexc('#f1e7d4')); d = ImageDraw.Draw(img)
    step = S // 6
    for j in range(7):
        for i in range(7):
            cx = i * step + (step // 2 if j % 2 else 0) + rng.uniform(-4, 4); cy = j * step + rng.uniform(-4, 4)
            for sx in (-1, 1): leaf(d, cx, cy + step * .12, step * .3, math.pi / 2 + sx * .9, hexc('#4f7a3c'))
            flower(d, cx, cy, step * .2, hexc('#c43c6e'), rng, 6, centre=hexc('#e0a12a'))
            d.ellipse([cx + step * .45 - 5, cy + step * .45 - 5, cx + step * .45 + 5, cy + step * .45 + 5], fill=hexc('#c43c6e'))
    for y in (0, S - 40):                                   # border bands top/bottom
        d.rectangle([0, y, S, y + 40], fill=hexc('#c43c6e'))
        for x in range(0, S, 32): d.ellipse([x + 8, y + 12, x + 24, y + 28], fill=hexc('#f1e7d4'))
    return ink(img.filter(ImageFilter.GaussianBlur(0.8)), rng)
def dabu(S=1024):
    rng = random.Random(11); a = np.zeros((S, S, 3), np.float32); a[:] = hexc('#25335a')
    img = Image.fromarray(a.astype(np.uint8)); d = ImageDraw.Draw(img)
    # crackle: thin lighter veins where the mud resist cracked
    pts = [(rng.uniform(0, S), rng.uniform(0, S)) for _ in range(260)]
    for (x, y) in pts:
        for _ in range(2):
            ang = rng.uniform(0, 2 * math.pi); L = rng.uniform(20, 70); xx, yy = x, y
            for k in range(6):
                ang += rng.uniform(-.6, .6); nx, ny = xx + L / 6 * math.cos(ang), yy + L / 6 * math.sin(ang)
                d.line([(xx, yy), (nx, ny)], fill=hexc('#5a6c95'), width=1); xx, yy = nx, ny
    step = S // 5
    for j in range(6):
        for i in range(6):
            cx = i * step + (step // 2 if j % 2 else 0) + rng.uniform(-10, 10); cy = j * step + rng.uniform(-10, 10)
            if (i + j) % 3 == 0: flower(d, cx, cy, step * .22, hexc('#d9a441'), rng, 5, centre=hexc('#25335a'))   # ochre (kashish) buta
            else:
                flower(d, cx, cy, step * .18, hexc('#e9e1cf'), rng, rng.choice((5, 6)), centre=hexc('#25335a'))
                leaf(d, cx, cy + step * .1, step * .22, math.pi / 2 + rng.uniform(-.5, .5), hexc('#e9e1cf'))
    return ink(img.filter(ImageFilter.GaussianBlur(0.9)), rng, 28)
def ikat(S=1024):
    rng = random.Random(5); a = np.zeros((S, S, 3), np.float32); a[:] = hexc('#efe4cc')
    cols = [hexc('#1f6f6c'), hexc('#d4a12a'), hexc('#1f6f6c'), hexc('#b4542f')]
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    # small soft diamonds along vertical warp bands; each row of threads shifts (bleed) -> feathered edges
    shift = np.repeat(np.random.RandomState(3).normal(0, 6, (1, S)), S, 0)        # per-warp-thread misregistration
    for b, cx in enumerate(np.arange(S / 8, S, S / 4)):
        c = np.array(cols[b % 4], np.float32)
        period = S / 6; ph = (yy + shift + b * 40) % period
        half = period * 0.42 * (1 - np.abs(ph - period / 2) / (period / 2))         # diamond half-width
        m = (np.abs(xx - cx + shift * .3) < half).astype(np.float32)
        m = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.5))).astype(np.float32)[..., None] / 255
        a = a * (1 - m) + c * m
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    return ink(img, rng, 16)
for name, f in (('block_print_rani', block_print), ('dabu_indigo', dabu), ('ikat_teal_mustard', ikat)):
    f().save(OUT + name + '.png'); print('wrote', name)
