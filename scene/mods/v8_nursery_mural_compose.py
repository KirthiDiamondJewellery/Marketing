"""Compose the Bedroom 1 'Indian jungle walk' mural texture from the client-approved artwork.
   python3 v8_nursery_mural_compose.py SRC.png [OUT.png]
SRC = references/nursery-mural/jungle_walk_2880x1440.png. OUT (default v8_nursery_mural.png next to this file) is the wall-chain
texture v8_nursery.make_walls() loads: PX px per metre along the chain u (CHAIN_LEN m), rows = z from 2.90 (top) down to 0.90 m.

One continuous scene:
- the artwork sits at SRC_PPM px/m (mother elephant ~0.6 m, banyan / mango ~1.6 m); its ground line on the dado cap, top at 2.74 m;
- a painted landscape band (misty far hills, nearer hills, sandy ground) at the artwork's own horizon heights and colours runs unbroken
  round all four walls, so the horizon and ground line wrap every corner at one height;
- north (daybed / hero) wall: the artwork from the banyan to the bamboo (source x 520..2880): banyan + langur, elephants, parakeets,
  mango, bamboo; its left edge meets the bath-door jamb; the artwork's left section (palms + deer) is NOT repeated here;
- south (crib) wall: continuous wallpaper (client decision): every column a real artwork column, deer + palms over the crib, banyan,
  the elephant pair and parakeets toward the window corner, bamboo + mango by the door, mango canopy mirrored over the door head;
  west (window) piers and the east strip: landscape band only;
- blocks are hard-edged (no alpha); the hero block ends on the bath-door jamb (antique-brass bead in the model);
- the chain runs right-to-left for a viewer in the room, so blocks are mirrored to read correctly; the ground band runs at full
  strength down onto the dado cap (no fade); light paper grain."""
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
        (1.74, 0.05, (214, 208, 190), 0.55, 0.30, [(2.7, 1.0), (1.1, 0.45), (0.45, 0.15)]),
        (1.62, 0.04, (206, 203, 186), 0.50, 0.22, [(1.9, 1.0), (0.8, 0.5), (0.33, 0.15)]),
        (1.50, 0.025, (210, 202, 178), 0.45, 0.12, [(1.4, 1.0), (0.6, 0.4)]),
    ]
    for base, amp, col, a0, fade, waves in layers:
        r = ridge(base, amp, waves, rng.uniform(0, 6.28, len(waves)))
        dz = r[None, :] - z[:, None]                                   # >0 below the ridge
        a = np.where(dz > 0, a0 * np.clip(1 - dz / fade, 0.25, 1.0), 0.0)
        edge = np.clip(1 - np.abs(dz) / 0.004, 0, 1) * 0.25            # faint ink ridge line
        a = np.clip(a + edge * (dz > -0.004), 0, 1)[..., None]
        img = img * (1 - a) + np.array(col, np.float32) * a
    g = np.clip((1.44 - z) / 0.12, 0, 1) ** 1.3 * 0.8                 # sandy ground below z 1.44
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
    canvas = landscape(W, H, cream, rng); band0 = canvas.copy()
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
    # Wallpaper mapping, column by column along the wall chain (every art column is a real artwork column, hard stops only at the
    # room's real stops: window linings, door openings / casing, the joinery). src(u) = artwork x for chain u, or None = landscape span.
    #  north (hero) wall u 0..3.577: x 2833..0 (bamboo, mango, parakeets, elephants, langur on the banyan) up to the bath-door opening,
    #    over the door head (palm crowns) and on round the NW corner onto the window pier: u 3.577..4.186 = x 2880..2398 (artwork wrap
    #    seam x 0|2880 on the 31 mm pier) -> horizon continuous round the corner;
    #  west piers: north pier = art (above); south pier u 6.204..7.04 = landscape span;
    #  south (crib) wall, s = u - 7.04: s 0..2.043 landscape span (open misty hills, sandy ground, fern foreground) -> the art fades in
    #    over 30 mm from x 520; s 2.043..2.70 = x 520..0 palms + DEER centred over the crib (x 340 at s 2.27); s 2.70..3.71 =
    #    x 2880..2080 bamboo + mango (wrap seam); s >= 3.71 mango canopy reflected about x 2080 over the door head, the pier and on
    #    round the SE corner along the east strip to the joinery (reflected again at x 2880).
    #  -> elephants, langur, parakeets only on the hero wall; deer only on the crib wall.
    Sr = np.asarray(S.resize((round(S.width * k), round(S.height * k)), Image.LANCZOS)).astype(np.float32); hS, wS = Sr.shape[:2]
    def refl(x):
        x = x % (2 * 2880); return x if x <= 2880 else 2 * 2880 - x
    def src_of(u):
        if u < 3.577: return 520 + (2.92 - u) * SRC_PPM, 1.0
        if u < 4.19: return 2880 - (u - 3.577) * SRC_PPM, 1.0
        if u < 7.04: return None, 0.0
        sw = u - 7.04
        if sw >= 3.71: return refl(2080 + (sw - 3.71) * SRC_PPM), 1.0
        if sw >= 2.70: return 2880 - (sw - 2.70) * SRC_PPM, 1.0
        if sw >= 2.0625: return (2.70 - sw) * SRC_PPM, 1.0
        a_ = max(0.0, 1 - (2.0625 - sw) / 0.03)
        return (505 + (2.0625 - sw) * SRC_PPM, a_) if a_ > 0 else (None, 0.0)
    ya, yb = max(0, top_row), min(H, top_row + hS)
    # fern foreground for the landscape spans: the artwork's own fern strip (z < 1.135, under the elephants' feet, x 1100..2000),
    # reflected-tiled, blended in over 25 mm so the spans land on the cap with the same foreground as the art
    zrow = lambda z: int(round((Z1 - z) * PX))
    r0 = zrow(1.135); fx0, fx1 = int(1100 * k), int(2000 * k)
    def fern_col(n):
        m = n % (2 * (fx1 - fx0)); m = m if m < (fx1 - fx0) else 2 * (fx1 - fx0) - 1 - m
        return Sr[r0 - top_row:yb - top_row, fx0 + m]
    fa = np.clip((np.arange(r0, yb) - (r0 - 0.025 * PX)) / (0.025 * PX), 0, 1)[:, None]
    for cx in range(W):
        u = (cx + 0.5) / PX; sx, a_ = src_of(u)
        band_col = canvas[ya:yb, cx].copy()
        if a_ < 1.0 and not (4.19 <= u < 6.204):                       # landscape span (not the window opening): fern foreground
            band_col[r0 - ya:] = band_col[r0 - ya:] * (1 - fa) + fern_col(cx) * fa
        if sx is None: canvas[ya:yb, cx] = band_col; continue
        col = Sr[ya - top_row:yb - top_row, int(round(sx * k)) % wS]
        canvas[ya:yb, cx] = col * a_ + band_col * (1 - a_)
    # the banyan canopy reaches over the deer (x > 280, z > 2.40): it belongs to the hero wall, so here it dissolves into the sky
    def ss(x, e0, e1): t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)
    ca, cb = int(round((7.04 + 2.0325) * PX)), int(round((7.04 + 2.70 - 280 / SRC_PPM) * PX)); rz = zrow(2.40)
    zz = Z1 - (np.arange(rz) + 0.5) / PX; srcx = (2.70 - ((np.arange(ca, cb) + 0.5) / PX - 7.04)) * SRC_PPM
    A = (ss(zz, 2.40, 2.53)[:, None] * ss(srcx, 280, 350)[None, :])[..., None]
    canvas[:rz, ca:cb] = canvas[:rz, ca:cb] * (1 - A) + band0[:rz, ca:cb] * A
    # seam tone match: at each seam the per-row colour step (median of 40 px each side, clamped, smoothed in z) is spread as a linear ramp over
    # `span` m on one side, so skies, hills and ground meet without a visible step
    def tone_match(u_seam, side, span):
        c = int(round(u_seam * PX)); L = np.median(canvas[:, c - 44:c - 3], 1); Rr_ = np.median(canvas[:, c + 3:c + 44], 1)
        d = np.clip((Rr_ - L) if side < 0 else (L - Rr_), -18, 18)
        from scipy.ndimage import gaussian_filter1d
        d = gaussian_filter1d(d, 22, axis=0)
        n = int(span * PX)
        for i in range(n):
            w_ = 1 - i / n; x = c - 1 - i if side < 0 else c + i
            canvas[:, x] += d * w_
    tone_match(7.04 + 2.0625, -1, 0.60)            # landscape span (lower chain u) toward the deer block
    tone_match(7.04 + 2.70, +1, 0.35)             # artwork wrap seam x 0|2880 on the crib wall
    tone_match(3.577, -1, 0.35)                   # artwork wrap seam over the bath door
    # no fade at the bottom: the ground band runs at full strength down onto the cap rail
    lo = rng.normal(0, 1, (H // 48 + 2, W // 48 + 2)).astype(np.float32); lo = np.array(Image.fromarray(lo).resize((W, H), Image.BICUBIC))
    canvas *= (1 + 0.004 * lo + 0.012 * (rng.random((H, W)).astype(np.float32) - 0.5))[..., None]
    Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8)).save(out, optimize=True)
    print('mural', out, (W, H), 'cream', cream.round())


if __name__ == '__main__':
    src = sys.argv[1]; out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'v8_nursery_mural.png')
    main(src, out)
