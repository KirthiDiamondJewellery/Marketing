"""Compose the Bedroom 1 'Indian jungle walk' mural texture from the client-approved artwork.
   python3 v8_nursery_mural_compose.py SRC.png [OUT.png]
SRC = references/nursery-mural/jungle_walk_2880x1440.png. OUT (default: v8_nursery_mural.png next to this file) is the wall-chain texture
v8_nursery.make_walls() loads: PX px per metre along the chain u (CHAIN_LEN m), rows = z from 2.90 (top) down to 0.90 m.

Scale: the artwork is placed at SRC_PPM px/m, so the mother elephant is ~0.6 m tall and the banyan / mango trees 1.4-1.8 m; its ground
line sits on the dado cap (0.965 m) and its top at ~2.74 m, under the crown. The chain runs right-to-left for a viewer standing in
the room, so every block is pasted mirrored to read the right way round (or un-mirrored where a mirror is wanted for variety).
Blocks are feathered into a cream ground; the lowest 150 mm above the cap fades to cream. Elephants appear once (north / hero wall,
over the daybed); the south wall uses a mirrored mango + bamboo block, the banyan + langur block and the deer, with parakeets over
the passage door and clear cream around the sconce; the window wall keeps cream with a bamboo strip."""
import math, os, sys
import numpy as np
from PIL import Image, ImageFilter, ImageOps

PX = 720; CHAIN_LEN = 12.24; Z0, Z1 = 0.90, 2.90
SRC_PPM = 792.0                       # source px per metre
CAP = 0.965; GROUND_ROW = 1405        # source row of the ground line (the 1-px border below it is dropped)
JX = -4.15; X0 = -7.869
def u_n(x): return JX - x             # north wall: u from world x
def u_s(x): return 7.04 + (x - X0)    # south wall


def main(src, out):
    S = Image.open(src).convert('RGB').crop((0, 0, 2880, GROUND_ROW))
    a = np.asarray(S).astype(np.float32)
    cream = a[30:120, 1950:2250].reshape(-1, 3).mean(0)
    lum = a.mean(2); pap = a[(lum > np.percentile(lum, 72)) & (a.max(2) - a.min(2) < 60)]
    cream = np.median(pap, 0)                                            # typical paper colour of the artwork
    W, H = int(round(CHAIN_LEN * PX)), int(round((Z1 - Z0) * PX))
    canvas = np.ones((H, W, 3), np.float32) * cream
    k = PX / SRC_PPM
    top_row = int(round((Z1 - (CAP + GROUND_ROW / SRC_PPM)) * PX))       # canvas row of the source top
    def block(x0, x1, rows=(0, GROUND_ROW), erase=()):
        b = np.asarray(S.crop((x0, rows[0], x1, rows[1]))).astype(np.float32).copy()
        for (ex0, ey0, ex1, ey1) in erase:            # paint over motifs that must not appear here
            b[max(0, ey0 - rows[0]):max(0, ey1 - rows[0]), max(0, ex0 - x0):max(0, ex1 - x0)] = cream
        return b
    def paste(b, u_left, mirror=True, feather=(0.08, 0.08), row0=0, thr=8.0):
        """b in viewer orientation; u_left = chain u at the viewer's left edge (the larger u)"""
        im = Image.fromarray(np.clip(b, 0, 255).astype(np.uint8))
        im = im.resize((max(1, int(round(im.width * k))), max(1, int(round(im.height * k)))), Image.LANCZOS)
        if mirror: im = ImageOps.mirror(im)          # chain x grows to the viewer's left
        arr = np.asarray(im).astype(np.float32); h, w = arr.shape[:2]
        cx0 = int(round((u_left - w / PX) * PX)); ry = top_row + int(round(row0 * k))
        al = np.ones(w, np.float32); fl, fr = int(feather[0] * PX), int(feather[1] * PX)
        if fl: al[-fl:] = np.minimum(al[-fl:], np.linspace(1, 0, fl))     # viewer-left edge (mirrored -> right in chain)
        if fr: al[:fr] = np.minimum(al[:fr], np.linspace(0, 1, fr))
        xa, xb = max(0, cx0), min(W, cx0 + w); ya, yb = max(0, ry), min(H, ry + h)
        if xa >= xb: return
        # content mask: only paint differs from the artwork's own paper -> blank paper drops out, motifs sit on one even cream
        dl = np.maximum(cream.mean() - arr.mean(2), 0); sat = np.maximum((arr.max(2) - arr.min(2)) - (cream.max() - cream.min()), 0)
        diff = dl * 1.6 + sat * 1.3; cm = np.clip((diff - thr) / 40.0, 0, 1)        # darker or more saturated than the paper = paint
        cm = np.asarray(Image.fromarray((cm * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.0))).astype(np.float32) / 255
        vt = np.ones(h, np.float32); ft = int(0.16 * PX); vt[:ft] = np.linspace(0, 1, ft)             # soft top edge
        Afull = (al[None, :] * vt[:, None] * cm)[..., None]
        sub = arr[ya - ry:yb - ry, xa - cx0:xb - cx0]; A = Afull[ya - ry:yb - ry, xa - cx0:xb - cx0]
        canvas[ya:yb, xa:xb] = canvas[ya:yb, xa:xb] * (1 - A) + sub * A
    deer = (150, 860, 520, 1300)
    # NORTH (hero, viewer left = west): the whole scene, banyan trunk just right of the bath door, elephants over the daybed
    paste(block(0, 2880, erase=(deer,)), 2.90 + 533 / SRC_PPM, feather=(0.0, 0.05))
    # WEST (window wall): only a bamboo / palm strip north of the balcony door; cream above and south of it
    paste(block(2560, 2880), 3.72 + 0.43, mirror=True, feather=(0.06, 0.0))
    # SOUTH (viewer left = east): parakeets over the passage door, mirrored mango + bamboo, banyan + langur, then the deer, then cream
    paste(block(1650, 2060, rows=(120, 520), erase=((1650, 120, 1700, 260), (1960, 120, 2060, 170))), u_s(-3.80), mirror=False, feather=(0.10, 0.10), row0=120)
    paste(block(2070, 2880), u_s(-4.62), mirror=False, feather=(0.16, 0.20), thr=48.0)
    paste(block(500, 1090, erase=((1040, 900, 1090, 1405),)), 9.12, mirror=True, feather=(0.16, 0.16), thr=48.0)
    paste(block(170, 530), 8.22, mirror=True, feather=(0.12, 0.12), thr=48.0)
    # EAST strip (mostly behind the open passage door): a palm from the left of the artwork, deer erased
    paste(block(0, 330, erase=(deer,)), 12.20, mirror=True, feather=(0.0, 0.08))
    # fade the lowest 150 mm above the cap to cream; light paper / lime grain
    z = Z1 - (np.arange(H) + 0.5) / PX; f = np.clip((z - CAP) / 0.15, 0, 1) ** 1.4
    canvas = canvas * f[:, None, None] + cream * (1 - f[:, None, None])
    rng = np.random.default_rng(3)
    lo = rng.normal(0, 1, (H // 48 + 2, W // 48 + 2)).astype(np.float32); lo = np.array(Image.fromarray(lo).resize((W, H), Image.BICUBIC))
    canvas *= (1 + 0.004 * lo + 0.012 * (rng.random((H, W)).astype(np.float32) - 0.5))[..., None]
    Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8)).save(out, optimize=True)
    print('mural', out, (W, H), 'cream', cream.round())


if __name__ == '__main__':
    src = sys.argv[1]; out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'v8_nursery_mural.png')
    main(src, out)
