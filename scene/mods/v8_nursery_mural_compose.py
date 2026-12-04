"""Compose the Bedroom 1 'Indian jungle walk' mural texture from the client-approved artwork.
   python3 v8_nursery_mural_compose.py SRC.png [OUT.png]
SRC = references/nursery-mural/jungle_walk_2880x1440.png. OUT (default v8_nursery_mural.png next to this file) is the wall-chain
texture v8_nursery.make_walls() loads: PX px per metre along the chain u (CHAIN_LEN m), rows = z from 2.90 (top) down to 0.90 m.

One continuous scene, each motif once:
- the artwork sits at SRC_PPM px/m (mother elephant ~0.6 m, banyan / mango ~1.6 m); its ground line on the dado cap, top at 2.74 m;
- a painted landscape band (misty far hills, nearer hills, sandy ground) at the artwork's own horizon heights and colours runs unbroken
  round all four walls, so the horizon and ground line wrap every corner at one height;
- north (daybed / hero) wall: the artwork from the banyan to the bamboo (source x 520..2880): banyan + langur, elephants, parakeets,
  mango, bamboo; its left edge meets the bath-door jamb; the artwork's left section (palms + deer) is NOT repeated here;
- south (crib) wall: the artwork's left section (palms + deer, source x 0..520) over the crib, then open misty landscape and cream
  sky (clear around the sconce near the window corner); west (window) and east strips: landscape band only;
- the block edges are feathered into the landscape band of the same height and colour (no free-floating vignettes);
- the chain runs right-to-left for a viewer in the room, so blocks are mirrored to read correctly; the lowest 150 mm above the
  dado cap fades to cream; light paper grain."""
import math, os, sys
import numpy as np
from PIL import Image, ImageOps, ImageFilter

PX = 720; CHAIN_LEN = 12.24; Z0, Z1 = 0.90, 2.90
SRC_PPM = 792.0; CAP = 0.965; GROUND_ROW = 1405
X0 = -7.869
def u_s(x): return 7.04 + (x - X0)


def landscape(W, H, cream, rng):
    """misty hills + sandy ground band at the artwork's horizon heights (z), drawn as soft gouache washes"""
    img = np.ones((H, W, 3), np.float32) * cream
    z = Z1 - (np.arange(H) + 0.5) / PX; u = (np.arange(W) + 0.5) / PX
    def ridge(base, amp, waves, phase):
        r = np.full(W, base, np.float32)
        for (lam, a), ph in zip(waves, phase): r += amp * a * np.sin(2 * np.pi * u / lam + ph)
        return r
    layers = [  # (ridge base z, amplitude, colour, alpha at ridge, fade depth below the ridge)
        (1.64, 0.06, (214, 208, 190), 0.55, 0.30, [(2.7, 1.0), (1.1, 0.45), (0.45, 0.15)]),
        (1.53, 0.04, (206, 203, 186), 0.50, 0.22, [(1.9, 1.0), (0.8, 0.5), (0.33, 0.15)]),
        (1.43, 0.025, (210, 202, 178), 0.45, 0.12, [(1.4, 1.0), (0.6, 0.4)]),
    ]
    for base, amp, col, a0, fade, waves in layers:
        r = ridge(base, amp, waves, rng.uniform(0, 6.28, len(waves)))
        dz = r[None, :] - z[:, None]                                   # >0 below the ridge
        a = np.where(dz > 0, a0 * np.clip(1 - dz / fade, 0.25, 1.0), 0.0)
        edge = np.clip(1 - np.abs(dz) / 0.004, 0, 1) * 0.25            # faint ink ridge line
        a = np.clip(a + edge * (dz > -0.004), 0, 1)[..., None]
        img = img * (1 - a) + np.array(col, np.float32) * a
    g = np.clip((1.40 - z) / 0.16, 0, 1) ** 1.3 * 0.75                # sandy ground below z 1.40
    img = img * (1 - g[:, None, None]) + np.array((212, 198, 160), np.float32) * g[:, None, None]
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.5))
    out = np.asarray(im).astype(np.float32)
    # sparse grass ticks on the ground (muted sage), so the band reads painted
    from PIL import ImageDraw
    im = Image.fromarray(out.astype(np.uint8)); d = ImageDraw.Draw(im, 'RGBA')
    for k in range(int(CHAIN_LEN * 70)):
        uu = rng.uniform(0, CHAIN_LEN); zz = rng.uniform(1.05, 1.32); h = rng.uniform(0.008, 0.025)
        x, y = uu * PX, (Z1 - zz) * PX
        d.line([(x, y), (x + rng.uniform(-3, 3), y - h * PX)], fill=(132, 140, 104, int(rng.uniform(60, 130))), width=1)
    return np.asarray(im).astype(np.float32)


def main(src, out):
    S = Image.open(src).convert('RGB').crop((0, 0, 2880, GROUND_ROW))
    a = np.asarray(S).astype(np.float32); cream = a[30:120, 1950:2250].reshape(-1, 3).mean(0)
    W, H = int(round(CHAIN_LEN * PX)), int(round((Z1 - Z0) * PX)); rng = np.random.default_rng(11)
    canvas = landscape(W, H, cream, rng)
    k = PX / SRC_PPM; top_row = int(round((Z1 - (CAP + GROUND_ROW / SRC_PPM)) * PX))
    def paste(x0, x1, u_left, feather=(0.15, 0.15)):
        """source columns x0..x1 in viewer orientation, viewer-left edge at chain u_left (mirrored into the chain)"""
        im = S.crop((x0, 0, x1, GROUND_ROW)); im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
        arr = np.asarray(ImageOps.mirror(im)).astype(np.float32); h, w = arr.shape[:2]
        cx0 = int(round(u_left * PX)) - w; ry = top_row
        al = np.ones(w, np.float32); fl, fr = int(feather[0] * PX), int(feather[1] * PX)
        if fl: al[-fl:] = np.minimum(al[-fl:], np.linspace(1, 0, fl) ** 1.5)     # viewer-left edge
        if fr: al[:fr] = np.minimum(al[:fr], np.linspace(0, 1, fr) ** 1.5)       # viewer-right edge
        vt = np.ones(h, np.float32)                                     # hard edges: the top runs under the crown
        A = (vt[:, None] * al[None, :])[..., None]
        xa, xb = max(0, cx0), min(W, cx0 + w); ya, yb = max(0, ry), min(H, ry + h)
        canvas[ya:yb, xa:xb] = canvas[ya:yb, xa:xb] * (1 - A[ya - ry:yb - ry, xa - cx0:xb - cx0]) + arr[ya - ry:yb - ry, xa - cx0:xb - cx0] * A[ya - ry:yb - ry, xa - cx0:xb - cx0]
    # north / hero wall: banyan .. bamboo; viewer-left edge on the bath-door jamb (u 2.92), right end runs into the joinery
    paste(520, 2880, 2.92, feather=(0.0, 0.0))
    # south / crib wall: palms + deer once, centred over the crib's east half; open landscape either side
    # small distant tree clumps on the horizon (artwork's background trees, content-keyed so only the trees carry over)
    def clump(x0, y0, x1, y1, u_c, z_base, scale=1.0, mirror=True, thr=75.0, alpha=0.9):
        im = S.crop((x0, y0, x1, y1)); im = im.resize((max(1, round(im.width * k * scale)), max(1, round(im.height * k * scale))), Image.LANCZOS)
        arr = np.asarray(ImageOps.mirror(im) if mirror else im).astype(np.float32); h, w = arr.shape[:2]
        dl = np.maximum(cream.mean() - arr.mean(2), 0); sat = np.maximum((arr.max(2) - arr.min(2)) - 40, 0); cm = np.clip((dl * 1.6 + sat * 2 - thr) / 40, 0, 1)
        cm = np.asarray(Image.fromarray((cm * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.5))).astype(np.float32)[..., None] / 255
        cx0 = int(round(u_c * PX)) - w // 2; ry = int(round((Z1 - z_base) * PX)) - h
        xa, xb = max(0, cx0), min(W, cx0 + w); ya, yb = max(0, ry), min(H, ry + h)
        fe = np.ones(w, np.float32); fw = max(1, int(0.08 * PX)); fe[:fw] = np.linspace(0, 1, fw); fe[-fw:] = np.linspace(1, 0, fw)
        cm = cm * fe[None, :, None]
        A = cm[ya - ry:yb - ry, xa - cx0:xb - cx0] * alpha
        canvas[ya:yb, xa:xb] = canvas[ya:yb, xa:xb] * (1 - A) + arr[ya - ry:yb - ry, xa - cx0:xb - cx0] * A
    # framed print for the crib wall (until the companion panel arrives): the artwork's deer / palms section, solid crop
    S.crop((0, 690, 700, 1210)).resize((1400, 1040), Image.LANCZOS).save(os.path.join(os.path.dirname(os.path.abspath(out)), 'v8_nursery_print_deer.png'))
    # lowest 150 mm above the cap fades to cream; paper grain
    z = Z1 - (np.arange(H) + 0.5) / PX; f = np.clip((z - CAP) / 0.15, 0, 1) ** 1.4
    canvas = canvas * f[:, None, None] + cream * (1 - f[:, None, None])
    lo = rng.normal(0, 1, (H // 48 + 2, W // 48 + 2)).astype(np.float32); lo = np.array(Image.fromarray(lo).resize((W, H), Image.BICUBIC))
    canvas *= (1 + 0.004 * lo + 0.012 * (rng.random((H, W)).astype(np.float32) - 0.5))[..., None]
    Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8)).save(out, optimize=True)
    print('mural', out, (W, H), 'cream', cream.round())


if __name__ == '__main__':
    src = sys.argv[1]; out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'v8_nursery_mural.png')
    main(src, out)
