"""v8 CANE package: less cane, more colour.  Client, Dec 4:
  1 "Make the chair more interesting the image shows all cane and thatched even in the dining room storage."
  2 "I like colour and clash of colours."   3 "... interesting prints ... not everywhere, some as accents."
  4 "I like this dining chair check if it works with our plan."  (references/client/dining-chair-ref.jpg)
  5 "And they can alternate colour of the cushion."

    apply()                                   on whatever blend is open (idempotent: earlier 'v8_cane ' objects are removed first)
    check()                                   intersections / floating / dining-chair legs on the rug (pushed in and pulled out 0.30 m)
    python3 v8_cane.py in.blend out.blend     CLI (in.blend is never written)

Runs AFTER v7_dining_ceiling, v8_living, v8_diningwall and v8_family; every target is found by name pattern AND by material, so it also
works on a bare v5.blend.  Everything created is named 'v8_cane ...'.  Log: v8_cane.json next to this file.

What it does (design: renders/v8-previews/cane/SPEC.md, fit check: DINING_CHAIR_FIT.md):
  1. DINING: every dining chair and the bench are removed and replaced by 8 of the client's chairs (3 + 3 + 1 + 1) around the 1.01 x 2.22 m
     teak table: walnut-teak splayed round tapered legs, slim apron, rear posts carrying a 45 x 22 cm wrap-around back pad with rolled ends
     in a cream / black / ochre-gold abstract chenille jacquard (seamless 32 cm repeat, UV-mapped at real scale), round 46 cm boucle seat
     with self piping.  Seat colours ALTERNATE: rust ends, peacock teal and mustard on the long sides (teak-mustard-teak each side) so
     every neighbour differs and every chair matches the one opposite.  The dhurrie is resized to 2.50 x 3.70 m (0.745 / 0.74 m past
     the table) so all four legs stay on it with the chair pulled out.
  2. LIVING: the teak + cane lounge chair (v8_living) and the cane armchair #13 become a PAIR of sculptural barrel lounge chairs in solid
     petrol-blue velvet (#0d4e66) with vertical channel tufting, a rolled top edge, self piping, turned teak feet and one rust / mustard
     ikat lumbar cushion each.  Same footprints.
  3. FAMILY / dining view: the cane door fronts of the sofa-back console #127 become reeded old-teak doors (12 mm reeds) framed by an
     antique-brass bead; its satin brass becomes 'Antique brass'.
  4. Every other cane / rattan / wicker / seagrass item gets an object-level material swap, except the two places where cane stays:
     Master Bedroom (cane-front nightstands + chik blinds) and the West Balcony chairs (outdoor).
  5. Where the cane/wicker is MODELLED (lattice strands in armchairs #84 / #133 and balcony chair #215, the woven walk-in baskets), the
     original mesh is hidden (kept in the file, tagged 'v8_cane_solid') and a solid replacement is built: a PCA-fitted upholstered or teak
     panel per lattice panel, seated in the same frame rebate; sewn indigo linen bins with a closed lid.  Bedroom 1 armchair #84 is nudged
     30 cm south because in the base scene its arm ran into nightstand #78.
"""
import bpy, bmesh, math, os, sys, json
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
PFX = 'v8_cane '
DINING = (-3.469, -0.4125, 1.031, 4.0175)
LIVING = (1.031, -0.4925, 4.491, 4.0175)
FAMILY = (-3.469, -5.3625, 1.031, -0.4125)
SEAT = dict(rust='#9E3B1E', teal='#0B6670', mustard='#C9961C')     # boucle seat colours (sRGB)
VELVET_LOUNGE = '#0B3550'                                           # deep petrol-blue velvet
PIPING_LOUNGE = '#A3401F'                                           # rust contrast piping
RUG_SIZE = (2.50, 3.70)                                            # dining dhurrie body, across x along table
CHAIR_PUSH = 0.20                                                  # chair origin distance from the table edge (seat front 4.6 cm under)
PULL = 0.30                                                        # pull-out used in the checks
CANE_MATS = ('seat_cane', 'bed cane webbing', 'Lamp cane weave', 'Lamp cane rim', 'cg_cane_d9b77e', 'wicker_basket_01',
             'wicker_basket_02', 'Decor seagrass', 'Master chik cane')
import re
WOVEN_RE = re.compile(r'cane|rattan|wicker|woven|weave|webbing|thatch|seagrass', re.I)
MASTER = 'Master Bedroom'; MASTER_BED = ('Master Bedroom – Bed', 'Master Bedroom – King')
OTHER_PKGS = ('v8_wallfix ', 'v8_living ', 'v8_diningwall ', 'v8_family ')       # objects made by packages that ran before this one

def _room_name(n):
    for p in OTHER_PKGS:
        if n.startswith(p): return n[len(p):]
    return n
KEEP = ('Master Bedroom – Nightstand', 'Master Bedroom – chik')   # client, Dec 4: cane survives ONLY in the master bedroom
LOG = dict(removed=[], created=[], moved=[], material_swaps=[], kept_cane=[], fit={}, notes=[])


# ------------------------------------------------------------------------------------------------ generic helpers
def lin(h):
    h = h.lstrip('#'); v = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in v)

def fam(o): return [o] + list(o.children_recursive)

def bounds(objs):
    mn = Vector((1e9,) * 3); mx = Vector((-1e9,) * 3); hit = False
    for c in objs:
        if c.type != 'MESH': continue
        for v in c.bound_box:
            w = c.matrix_world @ Vector(v); hit = True
            mn = Vector(map(min, mn, w)); mx = Vector(map(max, mx, w))
    return (mn, mx) if hit else (None, None)

def in_rect(o, R, pad=0.05):
    mn, mx = bounds(fam(o))
    if mn is None: return False
    cx, cy = (mn.x + mx.x) / 2, (mn.y + mx.y) / 2
    return R[0] - pad < cx < R[2] + pad and R[1] - pad < cy < R[3] + pad

def roots(): return [o for o in bpy.data.objects if o.parent is None]

def uses(o, keys):
    return any(s.material and not s.material.name.startswith(PFX) and any(k.lower() in s.material.name.lower() for k in keys)
               for c in fam(o) if c.type == 'MESH' for s in c.material_slots)

def delete_tree(o):
    names = [c.name for c in fam(o)]
    for c in reversed(fam(o)): bpy.data.objects.remove(c, do_unlink=True)
    return names

def coll():
    return bpy.context.scene.collection

def mk_obj(name, bm, mats, smooth=True, angle=35):
    me = bpy.data.meshes.new(name); bm.normal_update(); bm.to_mesh(me); bm.free()
    for m in (mats if isinstance(mats, (list, tuple)) else [mats]): me.materials.append(m)
    if smooth:
        for p in me.polygons: p.use_smooth = True
        try: me.set_sharp_from_angle(angle=math.radians(angle))
        except Exception: pass
    o = bpy.data.objects.new(name, me); coll().objects.link(o); return o

def subsurf(o, lvl=1):
    m = o.modifiers.new('sub', 'SUBSURF'); m.levels = lvl; m.render_levels = lvl
    try: m.uv_smooth = 'PRESERVE_BOUNDARIES'
    except Exception: pass
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg)
    old = o.data; o.modifiers.clear(); o.data = me; me.name = old.name
    if old.users == 0: bpy.data.meshes.remove(old)
    for p in me.polygons: p.use_smooth = True
    return o

def new_root(name, loc=(0, 0, 0), rz=0.0):
    r = bpy.data.objects.new(name, None); r.empty_display_size = 0.2; coll().objects.link(r)
    r.location = loc; r.rotation_euler = (0, 0, rz); return r

def parent(root, *objs):
    for o in objs: o.parent = root; o.matrix_parent_inverse = Matrix.Identity(4)
    return root


# ------------------------------------------------------------------------------------------------ mesh builders
def ring_sweep(bm, rings, cap=True, uv=None, closed_path=False):
    """rings: list of rings (lists of Vector, same length m, each a closed loop). Quads between successive rings, ngon caps.
    uv: None or 'len' -> u = distance along the ring centroids, v = perimeter distance along the first ring (metres)."""
    m = len(rings[0]); V = [[bm.verts.new(p) for p in r] for r in rings]
    cent = [sum(r, Vector()) / m for r in rings]
    U = [0.0]
    for a, b in zip(cent, cent[1:]): U.append(U[-1] + (b - a).length)
    P = [0.0]
    r0 = rings[len(rings) // 2]
    for k in range(m): P.append(P[-1] + (r0[(k + 1) % m] - r0[k]).length)
    faces = []
    nr = len(rings) if closed_path else len(rings) - 1
    for i in range(nr):
        a, b = V[i], V[(i + 1) % len(rings)]
        for k in range(m):
            k1 = (k + 1) % m
            f = bm.faces.new((a[k], a[k1], b[k1], b[k])); faces.append((f, i, k))
    caps = []
    if cap and not closed_path:
        for ring in (V[0], V[-1]):
            try: caps.append(bm.faces.new(ring))
            except ValueError: pass
    if uv:
        lay = bm.loops.layers.uv.verify(); n = len(rings)
        for f in caps:                                              # planar UV on the end caps, metres (avoids one-texel smear)
            c = f.calc_center_median(); nrm = f.normal.normalized()
            e1 = (f.verts[0].co - c); e1 -= nrm * e1.dot(nrm); e1.normalize(); e2 = nrm.cross(e1)
            for l in f.loops: d = l.vert.co - c; l[lay].uv = (0.5 + d.dot(e1), 0.5 + d.dot(e2))
        if uv == 'len_ring':                                       # v from each ring's own perimeter, aligned at vertex m//4 (the top seam):
            PR = []                                                # keeps the print at real scale where the section closes (no starburst)
            for r in rings:
                c = [0.0]
                for k in range(m): c.append(c[-1] + (r[(k + 1) % m] - r[k]).length)
                PR.append([x - c[m // 4] + P[m // 4] for x in c])
        for f, i, k in faces:
            i1 = i + 1; j1 = i1 % n if i1 < n else n - 1
            if uv == 'len_ring':
                uvs = [(U[i % n], PR[i % n][k]), (U[i % n], PR[i % n][k + 1]), (U[j1] if i1 < n else U[-1], PR[j1][k + 1]), (U[j1] if i1 < n else U[-1], PR[j1][k])]
            else:
                uvs = [(U[i % n], P[k]), (U[i % n], P[k + 1]), (U[i1 % n] if i1 < n else U[-1], P[k + 1]), (U[i1 % n] if i1 < n else U[-1], P[k])]
            for l, t in zip(f.loops, uvs): l[lay].uv = t
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm

def lathe(prof, seg=48, uv=True):
    """prof: list of (r, z) from the axis at the bottom to the axis at the top. Closed solid of revolution around +Z."""
    bm = bmesh.new(); rings = []
    for r, z in prof:
        if r < 1e-6: rings.append([bm.verts.new((0, 0, z))])
        else: rings.append([bm.verts.new((r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg), z)) for i in range(seg)])
    lay = bm.loops.layers.uv.verify() if uv else None
    vcum = [0.0]
    for (r0, z0), (r1, z1) in zip(prof, prof[1:]): vcum.append(vcum[-1] + math.hypot(r1 - r0, z1 - z0))
    rmax = max(r for r, z in prof)
    for j, (a, b) in enumerate(zip(rings, rings[1:])):
        for i in range(seg):
            i1 = (i + 1) % seg
            if len(a) == 1 and len(b) == 1: continue
            if len(a) == 1: vs = (a[0], b[i1], b[i]); us = [(i + .5) / seg, (i1 if i1 else seg) / seg, i / seg]; vv = [vcum[j], vcum[j + 1], vcum[j + 1]]
            elif len(b) == 1: vs = (a[i], a[i1], b[0]); us = [i / seg, (i1 if i1 else seg) / seg, (i + .5) / seg]; vv = [vcum[j], vcum[j], vcum[j + 1]]
            else: vs = (a[i], a[i1], b[i1], b[i]); us = [i / seg, (i1 if i1 else seg) / seg, (i1 if i1 else seg) / seg, i / seg]; vv = [vcum[j], vcum[j], vcum[j + 1], vcum[j + 1]]
            f = bm.faces.new(vs)
            if lay:
                for l, u, v in zip(f.loops, us, vv): l[lay].uv = (u * 2 * math.pi * rmax, v)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm

def rod_bm(p0, p1, r0, r1, seg=20, ease=0.0025):
    """tapered round member from p0 (radius r0) to p1 (radius r1), softly rounded ends, UV v along the member (wood grain)"""
    p0, p1 = Vector(p0), Vector(p1); L = (p1 - p0).length
    prof = [(0, 0), (r0 - ease, 0), (r0 - ease * 0.3, ease * 0.3), (r0, ease)]
    for t in (0.25, 0.5, 0.75): prof.append((r0 + (r1 - r0) * t, L * t))
    prof += [(r1, L - ease), (r1 - ease * 0.3, L - ease * 0.3), (r1 - ease, L), (0, L)]
    bm = lathe(prof, seg)
    q = Vector((0, 0, 1)).rotation_difference((p1 - p0).normalized())
    bmesh.ops.transform(bm, matrix=Matrix.Translation(p0) @ q.to_matrix().to_4x4(), verts=bm.verts)
    return bm

def rbox_bm(size, loc, bevel=0.003, segs=2, axis=2):
    """rounded box with UVs projected so the grain (v) runs along `axis`"""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(bevel, min(size) * 0.45), segments=segs, profile=0.5, affect='EDGES', clamp_overlap=True)
    bmesh.ops.translate(bm, vec=loc, verts=bm.verts)
    lay = bm.loops.layers.uv.verify(); A = Vector([1 if i == axis else 0 for i in range(3)])
    for f in bm.faces:
        n = f.normal; side = A.cross(n)
        if side.length < 0.3: side = Vector((0, 0, 1)) if axis != 2 else Vector((1, 0, 0))
        side.normalize()
        for l in f.loops: l[lay].uv = (l.vert.co.dot(side), l.vert.co.dot(A))
    return bm

def join_bm(dst, src):
    me = bpy.data.meshes.new('_tmp'); src.to_mesh(me); src.free(); dst.from_mesh(me); bpy.data.meshes.remove(me); return dst

def outline_superellipse(ax, ay, n=2.6, cx=0.0, cy=0.0, seg=72):
    pts = []
    for i in range(seg):
        t = 2 * math.pi * i / seg; c, s = math.cos(t), math.sin(t)
        pts.append((cx + ax * math.copysign(abs(c) ** (2 / n), c), cy + ay * math.copysign(abs(s) ** (2 / n), s)))
    return pts

def slab_bm(outline, z0, z1, rc, crown=0.0, nr=5):
    """rounded upholstered slab: outline (CCW, convex) extruded z0..z1, all edges rounded with radius rc, top crowned"""
    m = len(outline); O = [Vector((x, y, 0)) for x, y in outline]; C = sum(O, Vector()) / m
    N = []
    for i in range(m):
        e0 = O[i] - O[i - 1]; e1 = O[(i + 1) % m] - O[i]
        n0 = Vector((e0.y, -e0.x, 0)).normalized(); n1 = Vector((e1.y, -e1.x, 0)).normalized(); N.append((n0 + n1).normalized())
    dmax = max((p - C).length for p in O)
    def crown_at(p): return crown * max(0.0, 1 - ((p - C).length / dmax) ** 2)
    rings = []
    for s in (0.2, 0.55): rings.append([C + (p - C) * s + Vector((0, 0, z0)) for p in O])   # bottom inner rings
    for k in range(nr + 1):                                   # bottom round: phi -90..0
        ph = -math.pi / 2 + math.pi / 2 * k / nr; ins = rc * (1 - math.cos(ph)); z = z0 + rc + rc * math.sin(ph)
        rings.append([p - n * ins + Vector((0, 0, z)) for p, n in zip(O, N)])
    for k in range(nr + 1):                                   # top round: phi 0..90
        ph = math.pi / 2 * k / nr; ins = rc * (1 - math.cos(ph)); z = z1 - rc + rc * math.sin(ph)
        rings.append([p - n * ins + Vector((0, 0, z + crown_at(p - n * ins) * (k / nr))) for p, n in zip(O, N)])
    for s in (0.8, 0.55, 0.3, 0.1):
        r = []
        for p, n in zip(O, N):
            q = C + (p - n * rc - C) * s; r.append(Vector((q.x, q.y, z1 + crown_at(q))))
        rings.append(r)
    bm = bmesh.new(); ring_sweep(bm, rings, cap=True, uv='len'); return bm

def tube_rings(path, r, seg=10, closed=False):
    rings = []; n = len(path)
    for i, p in enumerate(path):
        if closed: t = (path[(i + 1) % n] - path[i - 1])
        else: t = (path[min(i + 1, n - 1)] - path[max(i - 1, 0)])
        t.normalize(); a = t.cross(Vector((0, 0, 1)))
        if a.length < 1e-3: a = t.cross(Vector((1, 0, 0)))
        a.normalize(); b = t.cross(a)
        rings.append([p + (a * math.cos(2 * math.pi * k / seg) + b * math.sin(2 * math.pi * k / seg)) * r for k in range(seg)])
    return rings

def tube_bm(path, r, seg=10, closed=False):
    bm = bmesh.new(); ring_sweep(bm, tube_rings(path, r, seg, closed), cap=not closed, closed_path=closed); return bm


# ------------------------------------------------------------------------------------------------ textures (numpy, tileable)
def _fft_noise(N, beta, seed, aniso=(1.0, 1.0)):
    rng = np.random.default_rng(seed)
    kx = np.fft.fftfreq(N)[None, :] * N / aniso[0]; ky = np.fft.fftfreq(N)[:, None] * N / aniso[1]
    k = np.sqrt(kx ** 2 + ky ** 2); k[0, 0] = 1
    spec = (rng.normal(size=(N, N)) + 1j * rng.normal(size=(N, N))) / k ** (beta / 2); spec[0, 0] = 0
    f = np.real(np.fft.ifft2(spec)); f -= f.min(); f /= f.max(); return f

def _img(name, rgb, size_m, save=True):
    img = bpy.data.images.get(name)
    if img is not None and img.size[0] == rgb.shape[1]: return img
    if img is not None: bpy.data.images.remove(img)
    H, W, _ = rgb.shape; img = bpy.data.images.new(name, W, H, alpha=False)
    px = np.ones((H, W, 4), np.float32); px[..., :3] = np.clip(rgb[::-1], 0, 1)          # numpy row 0 = top; blender row 0 = bottom
    img.pixels.foreach_set(px.ravel()); img['size_m'] = size_m
    tex_dir = os.path.join(HERE, 'v8_cane_tex'); path = os.path.join(tex_dir, name.replace(PFX, '').replace(' ', '_') + '.png')
    try:
        os.makedirs(tex_dir, exist_ok=True); img.filepath_raw = path; img.file_format = 'PNG'; img.save()
    except Exception as e: LOG['notes'].append(f'texture not saved to disk: {e}')
    try: img.pack()
    except Exception as e: LOG['notes'].append(f'pack failed {name}: {e}')
    return img

def _hex01(h): h = h.lstrip('#'); return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)

def _band_noise(N, kmin, beta, seed, aniso):
    """power-law noise with the lowest bands removed -> many medium motifs rather than one large cloud; tileable"""
    rng = np.random.default_rng(seed)
    kx = np.fft.fftfreq(N)[None, :] * N / aniso[0]; ky = np.fft.fftfreq(N)[:, None] * N / aniso[1]
    k = np.sqrt(kx ** 2 + ky ** 2); k[0, 0] = 1
    spec = (rng.normal(size=(N, N)) + 1j * rng.normal(size=(N, N))) / k ** (beta / 2)
    spec *= 1 - np.exp(-(k / kmin) ** 4)
    f = np.real(np.fft.ifft2(spec)); f -= f.min(); f /= f.max(); return f

def _conv_disc(mask, r):
    N = mask.shape[0]; y, x = np.mgrid[0:N, 0:N]; y = np.minimum(y, N - y); x = np.minimum(x, N - x)
    k = ((x * x + y * y) <= r * r).astype(np.float32)
    return np.real(np.fft.ifft2(np.fft.fft2(mask.astype(np.float32)) * np.fft.fft2(k)))

def _dil(mask, r): return _conv_disc(mask, max(1, int(r))) > 0.5              # periodic (tileable) morphology
def _ero(mask, r): return ~_dil(~mask, r)
def _blur(f, s):
    N = f.shape[0]; ky = np.fft.fftfreq(N)[:, None]; kx = np.fft.fftfreq(N)[None, :]
    return np.real(np.fft.ifft2(np.fft.fft2(f) * np.exp(-2 * (np.pi * s) ** 2 * (kx ** 2 + ky ** 2))))

def jacquard_image(N=1024, size_m=0.32):
    """r3 client-chair back fabric: OPEN calligraphic brush strokes (2-6 mm, tapered, with gaps, nothing enclosed or filled) in ochre and
    black ink, grouped in loose 6-9 cm gestures, with small ink dashes and dots between motifs, on #EEE7D6 cream chenille with 3.5 mm ribs.
    Seamless 32 cm repeat (strokes are drawn with wrap-around).  Drawn at 2x and box-filtered down."""
    from PIL import Image as _I, ImageDraw as _D
    S = 2 * N; px = S / (size_m * 1000); rng = np.random.default_rng(23)
    ochre = _I.new('L', (S, S), 0); ink = _I.new('L', (S, S), 0); dO = _D.Draw(ochre); dI = _D.Draw(ink)
    def stroke(d, x0, y0, ang, L, w0, w1, bend):
        n = max(8, int(L * px / 3)); pts = []
        for i in range(n + 1):
            t = i / n; th = ang + bend * (t - 0.5)
            x = x0 + L * px * (t * math.cos(ang) - 0.5 * bend * t * t * math.sin(ang) * 0.5)
            y = y0 + L * px * (t * math.sin(ang) + 0.5 * bend * t * t * math.cos(ang) * 0.5)
            w = (w0 + (w1 - w0) * math.sin(math.pi * t) ** 0.6) * px / 2      # tapered both ends, widest mid-stroke
            if rng.random() < 0.035: continue                                   # dry-brush skips
            for ox in (-S, 0, S):
                for oy in (-S, 0, S):
                    d.ellipse((x + ox - w, y + oy - w, x + ox + w, y + oy + w), fill=255)
    cells = 4; cw = S / cells                                                   # 16 gestures per 32 cm repeat on a jittered grid
    for gy in range(cells):
        for gx in range(cells):
            cx = (gx + 0.5 + rng.uniform(-0.25, 0.25)) * cw + (cw / 2 if gy % 2 else 0); cy = (gy + 0.5 + rng.uniform(-0.2, 0.2)) * cw
            base = rng.uniform(-0.5, 0.5) - 0.35
            for k in range(rng.integers(2, 4)):                                 # 2-3 ochre sweeps, fanned, open
                a_ = base + k * rng.uniform(0.35, 0.6); L = rng.uniform(38, 70)
                stroke(dO, cx + rng.uniform(-12, 12) * px, cy + k * 9 * px, a_, L, 2.0, rng.uniform(4.5, 6.0), rng.uniform(-1.2, 1.2))
            for k in range(rng.integers(1, 3)):                                 # 1-2 black ink strokes riding beside them, thinner
                a_ = base + rng.uniform(-0.2, 0.8); L = rng.uniform(25, 55)
                stroke(dI, cx + rng.uniform(-18, 18) * px, cy + rng.uniform(-4, 22) * px, a_, L, 1.2, rng.uniform(2.0, 3.5), rng.uniform(-1.5, 1.5))
    for _ in range(70):                                                         # ink dashes and dots in the gaps
        x, y = rng.uniform(0, S), rng.uniform(0, S)
        if rng.random() < 0.55: stroke(dI, x, y, rng.uniform(0, math.pi), rng.uniform(4, 9), 1.0, 2.2, 0.0)
        else:
            r_ = rng.uniform(1.0, 1.8) * px
            for ox in (-S, 0, S):
                for oy in (-S, 0, S): dI.ellipse((x + ox - r_, y + oy - r_, x + ox + r_, y + oy + r_), fill=255)
    ds = lambda im: np.asarray(im, np.float32).reshape(N, 2, N, 2).mean((1, 3)) / 255.0
    go = ds(ochre); gi = ds(ink); gi = np.maximum(gi, 0); go = go * (1 - gi)
    fine = _fft_noise(N, 1.6, 37); hair = _fft_noise(N, 1.8, 41, aniso=(6.0, 0.5))
    ribs = 0.5 + 0.5 * np.sin(2 * np.pi * np.arange(N)[:, None] / (N * 0.0035 / size_m) + 6 * fine)
    cream = _hex01('#EEE7D6'); cream2 = _hex01('#DDD3BD'); inkc = _hex01('#17130E'); og = _hex01('#A87424'); og2 = _hex01('#C69440')
    rgb = cream * (1 - 0.12 * (1 - ribs[..., None])) + (cream2 - cream) * (0.5 * (hair[..., None] - 0.5))
    g = og2 + (og - og2) * fine[..., None]
    rgb = rgb * (1 - go[..., None]) + g * (0.88 + 0.12 * ribs[..., None]) * go[..., None]
    rgb = rgb * (1 - gi[..., None]) + inkc * (0.85 + 0.3 * ribs[..., None]) * gi[..., None]
    LOG['notes'].append(f'jacquard v4 (calligraphic): ochre {(go > 0.5).mean() * 100:.1f} %, ink {(gi > 0.5).mean() * 100:.1f} %')
    return _img(PFX + 'jacquard cream-black-ochre 32cm v4 calligraphic', np.clip(rgb, 0, 1).astype(np.float32), size_m)

def ikat_image(N=512, size_m=0.18):
    """warp ikat: lozenges (9 cm repeat) in rust + mustard on ivory, feathered edges, a petrol pin line between columns"""
    rng = np.random.default_rng(5); P = N // 2
    y = np.arange(N)[:, None]; x = np.arange(N)[None, :]
    jit = np.repeat(rng.normal(0, 3.2, size=N // 4 + 1), 4)[:N][:, None]        # 4-row bundles shift sideways = feathered ikat edge
    xs = (x + jit) % P; ys = y % P
    d = np.abs(xs - P / 2) / (P / 2) + np.abs(ys - P / 2) / (P / 2)
    rust = _hex01('#A3401F'); must = _hex01('#C9961C'); ivory = _hex01('#EFE6D2'); pet = _hex01('#0D4E66')
    rgb = np.broadcast_to(ivory, (N, N, 3)).copy()
    rgb[d < 0.86] = must; rgb[d < 0.62] = ivory; rgb[d < 0.46] = rust; rgb[d < 0.16] = must
    pin = (np.abs(((x + jit * 0.5) % P) - 2) < 2.2)
    rgb[np.broadcast_to(pin, (N, N))] = pet
    slub = _fft_noise(N, 1.2, 9, aniso=(6.0, 0.6))
    rgb *= (0.92 + 0.12 * slub)[..., None]
    return _img(PFX + 'ikat rust-mustard 9cm', rgb, size_m)

def blockprint_image(N=768, size_m=0.15):
    """hand block print (dabu / bagru style) on unbleached cotton, 15 cm half-drop repeat: a madder-red eight-petal butta (9 cm) with an
    indigo heart and a dotted madder halo, four small indigo leaf sprigs on the diagonals, a fine indigo dot between; slightly
    mis-registered, uneven ink.  Seamless."""
    y, x = np.mgrid[0:N, 0:N] / N
    ground = _hex01('#E8DCC4'); madder = _hex01('#9B2F25'); indigo = _hex01('#2E3F66')
    rgb = np.broadcast_to(ground, (N, N, 3)).copy()
    ink = _fft_noise(N, 1.6, 22); slub = _fft_noise(N, 1.2, 23, aniso=(6.0, 0.6))
    def at(cx, cy):
        dx = (x - cx + 0.5) % 1 - 0.5; dy = (y - cy + 0.5) % 1 - 0.5; return dx, dy, np.hypot(dx, dy), np.arctan2(dy, dx)
    for cx, cy in ((0.25, 0.25), (0.75, 0.75)):                   # half-drop: two buttas per tile
        dx, dy, r, th = at(cx, cy)
        petal = r < 0.30 * (0.35 + 0.65 * np.abs(np.cos(4 * th / 2)) ** 1.5)
        vein = (np.abs(np.sin(4 * th)) < 0.06) & (r > 0.05) & (r < 0.24)
        rgb[petal & ~vein & (ink > 0.16)] = madder
        _, _, rc, _ = at(cx + 0.007, cy - 0.005)                     # indigo block, slightly off register
        rgb[(rc < 0.075) & (ink > 0.12)] = indigo
        ring_ = (np.abs(r - 0.30 * (0.35 + 0.65 * np.abs(np.cos(4 * th / 2)) ** 1.5) - 0.012) < 0.007)   # indigo keyline round each petal
        rgb[ring_ & (ink > 0.2)] = indigo
        rgb[(rc < 0.022)] = ground
        halo = (np.abs(r - 0.335) < 0.008) & (np.cos(24 * th) > 0.3)
        rgb[halo & (ink > 0.2)] = madder
        for k in range(4):                                           # leaf sprigs on the diagonals
            a_ = math.pi / 4 + k * math.pi / 2; lx, ly = cx + 0.43 * math.cos(a_) * 0.5, cy + 0.43 * math.sin(a_) * 0.5
            ddx, ddy, _, _ = at(lx, ly); u = ddx * math.cos(a_) + ddy * math.sin(a_); v = -ddx * math.sin(a_) + ddy * math.cos(a_)
            leaf = (u / 0.075) ** 2 + (v / 0.028) ** 2 < 1
            rgb[leaf & (ink > 0.15)] = indigo
    for cx, cy in ((0.75, 0.25), (0.25, 0.75)):
        _, _, r, _ = at(cx, cy); rgb[(r < 0.034) & (ink > 0.1)] = indigo
    pr = (np.abs(rgb - ground).sum(-1) > 0.05); ind = (np.abs(rgb - indigo).sum(-1) < 0.02)
    LOG['notes'].append(f'block print: indigo {ind.sum() / max(1, pr.sum()) * 100:.0f} % of the printed area')
    rgb *= (0.93 + 0.1 * slub)[..., None]
    return _img(PFX + 'block print madder-indigo 15cm v2', rgb.astype(np.float32), size_m)

# ------------------------------------------------------------------------------------------------ materials
def _P(m): return next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')

def _new_mat(name):
    m = bpy.data.materials.get(name)
    if m: return m, False
    m = bpy.data.materials.new(name); m.use_nodes = True; return m, True

def _set(p, **kw):
    for k, v in kw.items():
        k = k.replace('_', ' ')
        if k in p.inputs: p.inputs[k].default_value = v

WOOD_HEX = '#64402A'                                                 # oiled walnut-teak (review: #5E3B22-#6B4423), satin

def m_wood(name=None, hexcol=None, rough=(0.36, 0.44), coat=0.15):
    """walnut veneer figure from the scene's packed walnut maps, re-coloured so its MEAN lands on WOOD_HEX; satin (rough 0.35-0.45 + thin coat).
    A per-object random +-7 % value keeps the 8 chairs from being identical."""
    m, new = _new_mat(name or PFX + 'walnut-teak satin')
    if not new: return m
    nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; p = _P(m)
    tc = N('ShaderNodeTexCoord'); mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (0.5556, 0.5556, 1)
    mp.inputs['Rotation'].default_value = (0, 0, math.pi / 2); L(tc.outputs['UV'], mp.inputs['Vector'])
    info = N('ShaderNodeObjectInfo')
    dif = bpy.data.images.get('walnut_veneer_diff_2k.jpg'); rgh = bpy.data.images.get('walnut_veneer_rough_2k.jpg'); nor = bpy.data.images.get('walnut_veneer_nor_gl_2k.jpg')
    tgt = lin(hexcol or WOOD_HEX)
    if dif:
        t = N('ShaderNodeTexImage'); t.image = dif; L(mp.outputs['Vector'], t.inputs['Vector'])
        try:
            px = np.empty(dif.size[0] * dif.size[1] * 4, np.float32); dif.pixels.foreach_get(px); px = px.reshape(-1, 4)[::7, :3]
            px = np.where(px <= 0.04045, px / 12.92, ((px + 0.055) / 1.055) ** 2.4)          # image pixels are sRGB-encoded; the shader sees linear
            mean = float((px @ np.array([0.2126, 0.7152, 0.0722])).mean()) or 0.25
        except Exception: mean = 0.25
        bw = N('ShaderNodeRGBToBW'); L(t.outputs['Color'], bw.inputs['Color'])
        k = N('ShaderNodeMath'); k.operation = 'MULTIPLY'; L(bw.outputs['Val'], k.inputs[0]); k.inputs[1].default_value = 1.0 / mean
        mr = N('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 0.93; mr.inputs['To Max'].default_value = 1.07; L(info.outputs['Random'], mr.inputs['Value'])
        k2 = N('ShaderNodeMath'); k2.operation = 'MULTIPLY'; L(k.outputs[0], k2.inputs[0]); L(mr.outputs['Result'], k2.inputs[1])
        vm = N('ShaderNodeVectorMath'); vm.operation = 'SCALE'; vm.inputs[0].default_value = tgt; L(k2.outputs[0], vm.inputs['Scale'])
        L(vm.outputs['Vector'], p.inputs['Base Color'])
    else:
        w = N('ShaderNodeTexWave'); w.inputs['Scale'].default_value = 40; w.inputs['Distortion'].default_value = 6; L(tc.outputs['UV'], w.inputs['Vector'])
        r = N('ShaderNodeValToRGB'); r.color_ramp.elements[0].color = (*[c * 0.75 for c in tgt], 1); r.color_ramp.elements[1].color = (*[c * 1.2 for c in tgt], 1)
        L(w.outputs['Fac'], r.inputs['Fac']); L(r.outputs['Color'], p.inputs['Base Color'])
    if rgh:
        t2 = N('ShaderNodeTexImage'); t2.image = rgh; L(mp.outputs['Vector'], t2.inputs['Vector'])
        ma = N('ShaderNodeMapRange'); ma.inputs['To Min'].default_value = rough[0]; ma.inputs['To Max'].default_value = rough[1]; L(t2.outputs['Color'], ma.inputs['Value']); L(ma.outputs['Result'], p.inputs['Roughness'])
    else: p.inputs['Roughness'].default_value = sum(rough) / 2
    if nor:
        t3 = N('ShaderNodeTexImage'); t3.image = nor; L(mp.outputs['Vector'], t3.inputs['Vector'])
        nm = N('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 0.6; L(t3.outputs['Color'], nm.inputs['Color']); L(nm.outputs['Normal'], p.inputs['Normal'])
    _set(p, Coat_Weight=coat, Coat_Roughness=0.3)
    return m

def m_boucle(key, hexcol, loop_scale=285):
    m, new = _new_mat(f'{PFX}boucle {key} {hexcol.lstrip("#").lower()}')
    if not new: return m
    nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; p = _P(m)
    tc = N('ShaderNodeTexCoord')
    vor = N('ShaderNodeTexVoronoi'); vor.feature = 'F1'; vor.inputs['Scale'].default_value = loop_scale; vor.inputs['Randomness'].default_value = 0.9
    L(tc.outputs['Object'], vor.inputs['Vector'])
    vor2 = N('ShaderNodeTexVoronoi'); vor2.feature = 'SMOOTH_F1'; vor2.inputs['Scale'].default_value = 110; L(tc.outputs['Object'], vor2.inputs['Vector'])
    loops = N('ShaderNodeMath'); loops.operation = 'PINGPONG'; loops.inputs[1].default_value = 0.22; L(vor.outputs['Distance'], loops.inputs[0])
    mix = N('ShaderNodeMath'); mix.operation = 'MULTIPLY_ADD'; L(vor2.outputs['Distance'], mix.inputs[0]); mix.inputs[1].default_value = 0.9; L(loops.outputs[0], mix.inputs[2])
    bump = N('ShaderNodeBump'); bump.inputs['Strength'].default_value = 1.0; bump.inputs['Distance'].default_value = 0.0085   # r3: loops legible at 1 m
    L(mix.outputs[0], bump.inputs['Height']); L(bump.outputs['Normal'], p.inputs['Normal'])
    noi = N('ShaderNodeTexNoise'); noi.inputs['Scale'].default_value = 35; L(tc.outputs['Object'], noi.inputs['Vector'])
    base = Vector(lin(hexcol))
    ramp = N('ShaderNodeValToRGB'); e = ramp.color_ramp.elements
    e[0].position = 0.0; e[0].color = (*(base * 0.40), 1); e[1].position = 1.0; e[1].color = (*(base * 1.14), 1)
    mm = N('ShaderNodeMath'); mm.operation = 'MULTIPLY_ADD'; L(vor.outputs['Distance'], mm.inputs[0]); mm.inputs[1].default_value = 1.3; L(noi.outputs['Fac'], mm.inputs[2])
    cl = N('ShaderNodeMath'); cl.operation = 'MULTIPLY'; cl.use_clamp = True; L(mm.outputs[0], cl.inputs[0]); cl.inputs[1].default_value = 0.62
    L(cl.outputs[0], ramp.inputs['Fac']); L(ramp.outputs['Color'], p.inputs['Base Color'])
    _set(p, Roughness=0.9, Sheen_Weight=0.45, Sheen_Roughness=0.6, Specular_IOR_Level=0.2)
    if 'Sheen Tint' in p.inputs: p.inputs['Sheen Tint'].default_value = (*[min(1, c * 1.25 + 0.02) for c in base], 1)
    return m

def m_velvet(key, hexcol, ao=0.0):
    m, new = _new_mat(f'{PFX}velvet {key} {hexcol.lstrip("#").lower()}' + (' ao' if ao else ''))
    if not new: return m
    nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; p = _P(m)
    tc = N('ShaderNodeTexCoord'); base = Vector(lin(hexcol))
    noi = N('ShaderNodeTexNoise'); noi.inputs['Scale'].default_value = 9; noi.inputs['Detail'].default_value = 6; L(tc.outputs['Object'], noi.inputs['Vector'])
    ramp = N('ShaderNodeValToRGB'); e = ramp.color_ramp.elements
    e[0].position = 0.3; e[0].color = (*(base * 0.78), 1); e[1].position = 0.75; e[1].color = (*(base * 1.12), 1)
    L(noi.outputs['Fac'], ramp.inputs['Fac']); L(ramp.outputs['Color'], p.inputs['Base Color'])
    if ao:                                                       # crevice darkening in the flute channels (local AO, ao metres)
        a = N('ShaderNodeAmbientOcclusion'); a.inputs['Distance'].default_value = ao; a.only_local = True
        pw = N('ShaderNodeMath'); pw.operation = 'POWER'; L(a.outputs['AO'], pw.inputs[0]); pw.inputs[1].default_value = 1.6
        mu = N('ShaderNodeMix'); mu.data_type = 'RGBA'; mu.blend_type = 'MULTIPLY'; mu.inputs['Factor'].default_value = 1.0
        L(ramp.outputs['Color'], mu.inputs[6]); L(pw.outputs[0], mu.inputs[7]); L(mu.outputs[2], p.inputs['Base Color'])
    fine = N('ShaderNodeTexNoise'); fine.inputs['Scale'].default_value = 1400; L(tc.outputs['Object'], fine.inputs['Vector'])
    bump = N('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.12; bump.inputs['Distance'].default_value = 0.0004
    L(fine.outputs['Fac'], bump.inputs['Height']); L(bump.outputs['Normal'], p.inputs['Normal'])
    _set(p, Roughness=0.88, Sheen_Weight=0.85, Sheen_Roughness=0.42, Specular_IOR_Level=0.18)
    if 'Sheen Tint' in p.inputs: p.inputs['Sheen Tint'].default_value = (*[min(1, c * 1.5 + 0.04) for c in base], 1)
    return m

def m_image_fabric(name, img, size_m, rib_axis='X', rib_mm=3.5, sheen=0.5, rough=0.8, bump_img=0.25, pile=0.0, proj='UV', rib_strength=0.45):
    m, new = _new_mat(name)
    if not new: return m
    nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; p = _P(m)
    tc = N('ShaderNodeTexCoord'); mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / size_m, 1 / size_m, 1)
    src = tc.outputs['UV']
    if proj == 'XZ':                                            # flat front projection in object space: the rib runs on round the pad's stadium ends
        sp = N('ShaderNodeSeparateXYZ'); cb = N('ShaderNodeCombineXYZ'); L(tc.outputs['Object'], sp.inputs['Vector'])
        L(sp.outputs['X'], cb.inputs['X']); L(sp.outputs['Z'], cb.inputs['Y']); src = cb.outputs['Vector']
    L(src, mp.inputs['Vector'])
    t = N('ShaderNodeTexImage'); t.image = img; t.interpolation = 'Cubic'; L(mp.outputs['Vector'], t.inputs['Vector'])
    L(t.outputs['Color'], p.inputs['Base Color'])
    wave = N('ShaderNodeTexWave'); wave.wave_type = 'BANDS'; wave.bands_direction = rib_axis
    wave.inputs['Scale'].default_value = 0.31416 / (rib_mm / 1000)          # cycles bands: period = 2*pi / (20 * scale)
    wave.inputs['Distortion'].default_value = 1.5; wave.inputs['Detail'].default_value = 1.0
    L(src, wave.inputs['Vector'])
    bw = N('ShaderNodeRGBToBW'); L(t.outputs['Color'], bw.inputs['Color'])
    add = N('ShaderNodeMath'); add.operation = 'MULTIPLY_ADD'; L(bw.outputs['Val'], add.inputs[0]); add.inputs[1].default_value = bump_img; L(wave.outputs['Fac'], add.inputs[2])
    if pile:                                                    # woven pile: saturated (gold) yarns stand proud of the ground
        hsv = N('ShaderNodeSeparateColor'); hsv.mode = 'HSV'; L(t.outputs['Color'], hsv.inputs['Color'])
        add2 = N('ShaderNodeMath'); add2.operation = 'MULTIPLY_ADD'; L(hsv.outputs[1], add2.inputs[0]); add2.inputs[1].default_value = pile; L(add.outputs[0], add2.inputs[2])
        add = add2
    bump = N('ShaderNodeBump'); bump.inputs['Strength'].default_value = rib_strength; bump.inputs['Distance'].default_value = 0.0012
    L(add.outputs[0], bump.inputs['Height']); L(bump.outputs['Normal'], p.inputs['Normal'])
    _set(p, Roughness=rough, Sheen_Weight=sheen, Sheen_Roughness=0.5)
    return m

def m_blockprint():
    """block print on cotton, BOX-projected in object space (works on any foreign mesh, with or without UVs)"""
    m, new = _new_mat(PFX + 'block print cotton madder-indigo')
    if not new: return m
    img = blockprint_image(); nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; p = _P(m)
    tc = N('ShaderNodeTexCoord'); mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / 0.15,) * 3; L(tc.outputs['Object'], mp.inputs['Vector'])
    t = N('ShaderNodeTexImage'); t.image = img; t.projection = 'BOX'; t.projection_blend = 0.2; L(mp.outputs['Vector'], t.inputs['Vector'])
    L(t.outputs['Color'], p.inputs['Base Color'])
    n = N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 900; L(tc.outputs['Object'], n.inputs['Vector'])
    b = N('ShaderNodeBump'); b.inputs['Strength'].default_value = 0.12; b.inputs['Distance'].default_value = 0.0005
    L(n.outputs['Fac'], b.inputs['Height']); L(b.outputs['Normal'], p.inputs['Normal'])
    _set(p, Roughness=0.88, Sheen_Weight=0.2, Specular_IOR_Level=0.25)
    return m

def m_brass():
    m = bpy.data.materials.get('Antique brass')
    if m: return m
    m, new = _new_mat(PFX + 'antique brass')
    if new: _set(_P(m), Base_Color=(*lin('#9a7a3c'), 1), Metallic=1.0, Roughness=0.38)
    return m

def m_simple(key, hexcol, rough=0.6, **kw):
    m, new = _new_mat(f'{PFX}{key}')
    if new:
        p = _P(m); _set(p, Base_Color=(*lin(hexcol), 1), Roughness=rough, **kw)
        nt = m.node_tree; tc = nt.nodes.new('ShaderNodeTexCoord'); n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 600
        b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = 0.15; b.inputs['Distance'].default_value = 0.0006
        nt.links.new(tc.outputs['Object'], n.inputs['Vector']); nt.links.new(n.outputs['Fac'], b.inputs['Height']); nt.links.new(b.outputs['Normal'], p.inputs['Normal'])
    return m

def m_linen(key, hexcol, scale=3.694, sheen=0.25, rough=(0.82, 0.97), weave_mm=0.0, spec=0.18, channel_m=0.0):
    """woven linen using the scene's packed rough_linen maps (UV in metres), tinted; falls back to m_simple"""
    dif = bpy.data.images.get('rough_linen_diff_2k.jpg'); nor = bpy.data.images.get('rough_linen_nor_gl_2k.jpg'); rgh = bpy.data.images.get('rough_linen_rough_2k.jpg')
    if not dif: return m_simple(key, hexcol, 0.9, Sheen_Weight=0.25)
    m, new = _new_mat(f'{PFX}{key}')
    if not new: return m
    nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; p = _P(m)
    _set(p, Roughness=sum(rough) / 2, Sheen_Weight=sheen, Sheen_Roughness=0.6, Sheen_Tint=(*[min(1, c * 2.2) for c in lin(hexcol)], 1), Specular_IOR_Level=spec)
    tc = N('ShaderNodeTexCoord'); mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (scale, scale, 1); L(tc.outputs['UV'], mp.inputs['Vector'])
    t = N('ShaderNodeTexImage'); t.image = dif; L(mp.outputs['Vector'], t.inputs['Vector'])
    bw = N('ShaderNodeRGBToBW'); L(t.outputs['Color'], bw.inputs['Color'])
    mr = N('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 0.72; mr.inputs['To Max'].default_value = 1.25; L(bw.outputs['Val'], mr.inputs['Value'])
    vm = N('ShaderNodeVectorMath'); vm.operation = 'SCALE'; vm.inputs[0].default_value = lin(hexcol)[:3]; L(mr.outputs['Result'], vm.inputs['Scale'])
    L(vm.outputs['Vector'], p.inputs['Base Color'])
    if nor:
        tn = N('ShaderNodeTexImage'); tn.image = nor; tn.image.colorspace_settings.name = 'Non-Color'; L(mp.outputs['Vector'], tn.inputs['Vector'])
        nm = N('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 1.4; L(tn.outputs['Color'], nm.inputs['Color']); L(nm.outputs['Normal'], p.inputs['Normal'])
        if weave_mm:                                               # a visible basket-weave / canvas grain over the linen normal
            w1 = N('ShaderNodeTexWave'); w1.bands_direction = 'X'; w2 = N('ShaderNodeTexWave'); w2.bands_direction = 'Y'
            for w in (w1, w2): w.inputs['Scale'].default_value = 0.31416 / (weave_mm / 1000); w.inputs['Distortion'].default_value = 0.8; L(tc.outputs['Object'], w.inputs['Vector'])
            mx = N('ShaderNodeMath'); mx.operation = 'MULTIPLY'; L(w1.outputs['Fac'], mx.inputs[0]); L(w2.outputs['Fac'], mx.inputs[1])
            bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.5; bp.inputs['Distance'].default_value = 0.0008
            L(mx.outputs[0], bp.inputs['Height']); L(nm.outputs['Normal'], bp.inputs['Normal']); L(bp.outputs['Normal'], p.inputs['Normal'])
        if channel_m:                                              # upholstered channels: soft 1 cm rounded seams every channel_m along object X
            last = next(l.from_socket for l in nt.links if l.to_socket == p.inputs['Normal'])
            sx = N('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], sx.inputs['Vector'])
            fr = N('ShaderNodeMath'); fr.operation = 'PINGPONG'; fr.inputs[1].default_value = channel_m / 2; L(sx.outputs['X'], fr.inputs[0])
            sm = N('ShaderNodeMapRange'); sm.interpolation_type = 'SMOOTHSTEP'; sm.inputs['From Min'].default_value = 0.0; sm.inputs['From Max'].default_value = 0.012
            L(fr.outputs[0], sm.inputs['Value'])
            cb = N('ShaderNodeBump'); cb.inputs['Strength'].default_value = 1.0; cb.inputs['Distance'].default_value = 0.010
            L(sm.outputs['Result'], cb.inputs['Height']); L(last, cb.inputs['Normal']); L(cb.outputs['Normal'], p.inputs['Normal'])
    if rgh:
        tr = N('ShaderNodeTexImage'); tr.image = rgh; tr.image.colorspace_settings.name = 'Non-Color'; L(mp.outputs['Vector'], tr.inputs['Vector'])
        rr = N('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = rough[0]; rr.inputs['To Max'].default_value = rough[1]
        L(tr.outputs['Color'], rr.inputs['Value']); L(rr.outputs['Result'], p.inputs['Roughness'])
    return m

def m_paper():
    """hand-made khadi paper shade: warm ivory, fibre flecks, lets the 2700 K bulb glow through"""
    m, new = _new_mat(PFX + 'khadi paper shade')
    if not new: return m
    nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; p = _P(m); out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    tc = N('ShaderNodeTexCoord'); fib = N('ShaderNodeTexNoise'); fib.inputs['Scale'].default_value = 90; fib.inputs['Detail'].default_value = 8
    L(tc.outputs['Object'], fib.inputs['Vector'])
    ramp = N('ShaderNodeValToRGB'); e = ramp.color_ramp.elements; e[0].position = 0.35; e[0].color = (*lin('#d9ccb0'), 1); e[1].position = 0.7; e[1].color = (*lin('#f3ead8'), 1)
    L(fib.outputs['Fac'], ramp.inputs['Fac']); L(ramp.outputs['Color'], p.inputs['Base Color']); p.inputs['Roughness'].default_value = 0.9
    tr = N('ShaderNodeBsdfTranslucent'); L(ramp.outputs['Color'], tr.inputs['Color'])
    mx = N('ShaderNodeMixShader'); mx.inputs['Fac'].default_value = 0.45; L(p.outputs['BSDF'], mx.inputs[1]); L(tr.outputs['BSDF'], mx.inputs[2])
    L(mx.outputs['Shader'], out.inputs['Surface'])
    b = N('ShaderNodeBump'); b.inputs['Strength'].default_value = 0.2; b.inputs['Distance'].default_value = 0.0008; L(fib.outputs['Fac'], b.inputs['Height']); L(b.outputs['Normal'], p.inputs['Normal'])
    return m


# ------------------------------------------------------------------------------------------------ 1. the client's dining chair
CH = dict(W=0.52, D=0.52, H=0.78, seat_top=0.467, seat_r=0.231, pad_w=0.45, pad_h=0.22)

def _pad_rings(Rc=(0.0, 0.0), Rm=0.24, L=0.47, t=0.075, h=0.22, zc=0.665, n_arc=120, n_prof=44, swell=0.009, curl=0.30):
    """wrap-around back pad = ONE continuous sweep: a soft oval section (superellipse 2.2) swept along the 24 cm plan arc.  Over the last
    11 cm each end (a) curls further BACK round the sitter (+curl rad), (b) swells by `swell` per side (<= 1.8 cm over the pad thickness) and
    (c) closes as a stadium end in elevation (semicircle of radius h/2) with the thickness tapering into a rounded tip, so the section
    closes smoothly and the UVs (u along the pad, metres) run continuously round the roll; no flat end caps.
    returns (rings, piping_top_path, piping_bottom_path)"""
    ex = 2.2; prof = []
    for k in range(n_prof):
        a = 2 * math.pi * k / n_prof; c, s_ = math.cos(a), math.sin(a)
        prof.append((math.copysign(abs(c) ** (2 / ex), c), math.copysign(abs(s_) ** (2 / ex), s_)))
    rings, top, bot = [], [], []; hh0 = h / 2; half = L / 2; E = h / 2
    for i in range(n_arc + 1):
        u = (i / n_arc) * 2 - 1; u = math.copysign(1 - (1 - abs(u)) ** 1.35, u) if abs(u) > 0 else 0.0   # denser rings at the ends
        s = u * half; de = half - abs(s)
        g = max(0.0, 1 - de / E); g = g * g * (3 - 2 * g)
        q = max(0.0, 1 - de / E); k = math.sqrt(max(0.0, 1 - q * q))                       # stadium end in elevation
        hb = hh0 * max(k, 0.015)
        ta = (t / 2 + swell * g) * max(k, 0.06) ** 0.45                                    # rounded tip, thickness closes last
        th = s / Rm + math.copysign(curl * g * g, s)
        ctr = Vector((Rc[0] + Rm * math.sin(th), Rc[1] + Rm * math.cos(th), zc)); A = Vector((math.sin(th), math.cos(th), 0))
        shift = swell * g * 0.9                                                            # the swell goes to the back (rolls back)
        rings.append([ctr + A * (a_ * ta + shift) + Vector((0, 0, b_ * hb)) for a_, b_ in prof])
        if q < 0.35: top.append(ctr + A * shift + Vector((0, 0, hb))); bot.append(ctr + A * shift + Vector((0, 0, -hb)))
    return rings, top, bot

def build_dining_chair_master(mats):
    """builds one chair at the origin (front -Y), returns dict of part objects (unparented)"""
    wood, jac, brass = mats['wood'], mats['jacquard'], mats['brass']
    parts = {}
    # --- legs + rear posts (round, tapered, splayed); frame sits 2 cm lower than v1 so the deeper 8.6 cm cushion crowns at ~46.5 cm
    DZ = -0.020
    bm = bmesh.new()
    for sx in (-1, 1):
        join_bm(bm, rod_bm((sx * 0.225, -0.222, 0.0), (sx * 0.183, -0.163, 0.392 + DZ), 0.0115, 0.0165))           # front leg
        join_bm(bm, rod_bm((sx * 0.212, 0.226, 0.0), (sx * 0.185, 0.163, 0.392 + DZ), 0.0115, 0.0165))             # rear leg
        join_bm(bm, rod_bm((sx * 0.185, 0.163, 0.385 + DZ), (sx * 0.168, 0.212, 0.650), 0.0160, 0.0135))           # rear post (back-raked)
    join_bm(bm, rbox_bm((0.335, 0.020, 0.040), (0, -0.163, 0.367 + DZ), 0.004, 2, axis=0))
    join_bm(bm, rbox_bm((0.335, 0.020, 0.040), (0, 0.163, 0.367 + DZ), 0.004, 2, axis=0))
    for sx in (-1, 1): join_bm(bm, rbox_bm((0.020, 0.300, 0.040), (sx * 0.184, 0, 0.367 + DZ), 0.004, 2, axis=1))
    join_bm(bm, rbox_bm((0.40, 0.36, 0.014), (0, 0, 0.394 + DZ), 0.003, 2, axis=0))
    parts['frame'] = mk_obj(PFX + 'dining chair frame', bm, wood, angle=50)
    # --- back pad (jacquard, UV in metres)
    rings, top, bot = _pad_rings()
    bm = bmesh.new(); ring_sweep(bm, rings, cap=True, uv='len_ring')
    pad = mk_obj(PFX + 'dining chair back pad', bm, jac, angle=60); subsurf(pad, 1); parts['pad'] = pad
    # self piping along the top and bottom seams of the pad
    bm = bmesh.new()
    for path in (top, bot): ring_sweep(bm, tube_rings(path[2:-2], 0.0020, 8), cap=True)                 # 4 mm cream welt on the seams
    parts['pad_piping'] = mk_obj(PFX + 'dining chair back pad welt', bm, mats['welt'], angle=60)
    # --- seat: round boucle cushion (46 cm) with piping on its edge
    r = CH['seat_r']; z0 = 0.381; cy = -0.015; H = 0.086                     # 8.6 cm crowned cushion with a big rounded edge
    prof = [(0, z0), (0.12, z0), (0.19, z0 + 0.001), (r - 0.014, z0 + 0.004), (r - 0.005, z0 + 0.012), (r - 0.001, z0 + 0.022), (r, z0 + 0.032),
            (r - 0.001, z0 + 0.042), (r - 0.006, z0 + 0.056), (r - 0.016, z0 + 0.067), (r - 0.032, z0 + 0.075), (r - 0.06, z0 + 0.080),
            (0.12, z0 + H - 0.002), (0.05, z0 + H - 0.0005), (0, z0 + H)]
    bm = lathe(prof, 72, uv=False); bmesh.ops.translate(bm, vec=(0, cy, 0), verts=bm.verts)
    parts['seat'] = mk_obj(PFX + 'dining chair seat', bm, mats['seat_default'], angle=70); subsurf(parts['seat'], 1)
    path = [Vector((r * math.cos(2 * math.pi * i / 96), cy + r * math.sin(2 * math.pi * i / 96), z0 + 0.032)) for i in range(96)]
    parts['seat_piping'] = mk_obj(PFX + 'dining chair seat piping', tube_bm(path, 0.0040, 8, closed=True), mats['seat_default'], angle=70)
    # --- antique brass ferrules on the leg feet (small, real-chair detail)
    bm = bmesh.new()
    for p0, p1 in [((sx * 0.225, -0.222, 0.0), (sx * 0.183, -0.163, 0.372)) for sx in (-1, 1)] + [((sx * 0.212, 0.226, 0.0), (sx * 0.185, 0.163, 0.372)) for sx in (-1, 1)]:
        d = (Vector(p1) - Vector(p0)).normalized()
        join_bm(bm, rod_bm(Vector(p0) + d * 0.0005, Vector(p0) + d * 0.022, 0.0119, 0.0124, seg=20, ease=0.0012))
    parts['ferrules'] = mk_obj(PFX + 'dining chair brass ferrules', bm, brass, angle=50)
    return parts

def _chair_instance(master, name, loc, rz, seat_mat):
    root = new_root(name, loc, rz); objs = []
    for k, o in master.items():
        c = o.copy(); c.name = f'{name} {k}'; coll().objects.link(c); parent(root, c); objs.append(c)
        if k in ('seat', 'seat_piping'):
            c.material_slots[0].link = 'OBJECT'; c.material_slots[0].material = seat_mat
        if k == 'seat':                                          # each cushion sits a little differently: +-3 mm crown, slight sag offset
            c.data = c.data.copy(); rng = np.random.default_rng(sum(map(ord, name)))
            dz, ox, oy = rng.uniform(-0.003, 0.003), rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03)
            for v in c.data.vertices:
                rr = math.hypot(v.co.x - ox, v.co.y + 0.015 - oy)
                if v.co.z > 0.43 and rr < 0.20: v.co.z += dz * (1 - (rr / 0.20) ** 2)
    return root


# ------------------------------------------------------------------------------------------------ 2. living lounge chair (petrol velvet barrel)
LOUNGE_FEET = ((-0.27, -0.26), (0.27, -0.26), (-0.27, 0.28), (0.27, 0.28))   # 13 cm turned old-teak buns
LOUNGE_GAP, LOUNGE_TOE = 0.25, 12.0                                          # m between the pair, deg each turns toward the sofa

def build_lounge_master(mats):
    vel, wood, ikat = mats['velvet'], mats['wood'], mats['ikat']
    parts = {}
    C = Vector((0, 0.02, 0)); Rm = 0.345; tq = 0.055; zb = 0.24; th_max = math.radians(122)
    n_th = 330; nchan = 11
    def h_at(th):
        a = min(abs(th) / math.radians(100), 1.0); return 0.585 + 0.205 * (0.5 + 0.5 * math.cos(math.pi * a))
    # section profile parameter list: (side, param) -> we generate per ring
    n_side = 10; n_top = 12; n_bot = 4
    rings = []
    seam_ths = [(-th_max + 0.10) + (2 * th_max - 0.20) * (i + 0.5) / nchan for i in range(nchan)]
    span = (2 * th_max - 0.20) / nchan
    Larc = 2 * th_max * Rm; cap = 0.06
    for i in range(n_th + 1):
        th = -th_max + 2 * th_max * i / n_th
        s = th * Rm; dist_end = Larc / 2 - abs(s)
        k = 1.0
        if dist_end < cap: q = 1 - dist_end / cap; k = max(math.sqrt(max(0, 1 - q * q)), 0.05)
        h = h_at(th); zc = h - tq; zmid = (zb + h) / 2
        A = Vector((math.sin(th), math.cos(th), 0)); ctr = C + A * Rm
        # channel tufting: inner face bulges between vertical seams
        rel = ((th - (-th_max + 0.10)) / span) % 1.0
        inside = -th_max + 0.10 < th < th_max - 0.10
        bul = 0.020 * (math.sin(math.pi * rel) ** 0.6) if inside else 0.0       # fluted channels, 2 cm deep, tight creases, inside and out
        prof = []
        for j in range(n_side + 1):                 # outer face, bottom -> top
            z = zb + (zc - zb) * j / n_side; fo = max(0.0, min(1.0, (z - 0.32) / 0.05)); prof.append((tq, z, bul * fo))
        for j in range(1, n_top):                   # top roll
            ph = math.pi * j / n_top; prof.append((tq * math.cos(ph), zc + tq * math.sin(ph), bul * math.cos(ph)))
        for j in range(n_side + 1):                 # inner face, top -> bottom (tufted above the seat)
            z = zc - (zc - zb) * j / n_side
            f = max(0.0, min(1.0, (z - 0.44) / 0.06)) * max(0.0, min(1.0, (zc + 0.02 - z) / 0.05))
            prof.append((-tq, z, -bul * f))
        for j in range(1, n_bot):
            prof.append((-tq + 2 * tq * j / n_bot, zb, 0.0))
        ring = []
        for a, z, extra in prof:
            zz = zmid + (z - zmid) * (0.75 + 0.25 * k) if k < 1 else z
            ring.append(ctr + A * (a * k + extra) + Vector((0, 0, zz)))
        rings.append(ring)
    bm = bmesh.new(); ring_sweep(bm, rings, cap=True, uv='len')
    shell = mk_obj(PFX + 'lounge chair shell', bm, vel, angle=70); subsurf(shell, 1); parts['shell'] = shell
    # base drum (velvet) and seat cushion
    base = outline_superellipse(0.40, 0.41, 2.4, 0, 0.018, 72)
    parts['base'] = mk_obj(PFX + 'lounge chair base', slab_bm(base, 0.125, 0.31, 0.03), vel, angle=70)       # drum lifted: 6 cm shadow gap over the buns
    O = [Vector((x, y, 0)) for x, y in base]; Cb = sum(O, Vector()) / len(O)       # rust welt round the base's lower edge
    path = [Cb + (p - Cb) * (1 - 0.006 / 0.4) + Vector((0, 0, 0.155)) for p in O]
    parts['base_piping'] = mk_obj(PFX + 'lounge chair base welt', tube_bm(path, 0.0055, 8, closed=True), mats['piping'], angle=70)
    cush = outline_superellipse(0.285, 0.325, 2.7, 0, -0.045, 72)
    parts['cushion'] = mk_obj(PFX + 'lounge chair seat cushion', slab_bm(cush, 0.305, 0.445, 0.04, crown=0.014), vel, angle=70)
    O = [Vector((x, y, 0)) for x, y in cush]; Cc = sum(O, Vector()) / len(O)
    path = [Cc + (p - Cc) * 1.0 + Vector((0, 0, 0.445 - 0.04 + 0.0)) for p in O]
    parts['cushion_piping'] = mk_obj(PFX + 'lounge chair seat piping', tube_bm(path, 0.0052, 8, closed=True), mats['piping'], angle=70)
    # turned teak feet
    bm = bmesh.new()
    fprof = [(0, 0), (0.026, 0), (0.029, 0.005), (0.032, 0.025), (0.038, 0.055), (0.041, 0.085), (0.040, 0.105), (0.034, 0.112), (0.032, 0.13), (0, 0.13)]
    for fx, fy in LOUNGE_FEET:
        b2 = lathe(fprof, 28); bmesh.ops.translate(b2, vec=(fx, fy, 0), verts=b2.verts); join_bm(bm, b2)
    parts['feet'] = mk_obj(PFX + 'lounge chair teak feet', bm, wood, angle=50)
    # ikat lumbar cushion (48 x 28 cm) leaning on the back
    parts['lumbar'] = build_pillow(PFX + 'lounge chair ikat lumbar', 0.46, 0.13, 0.27, ikat)
    parts['lumbar_piping'] = _PILLOW_EXTRA[PFX + 'lounge chair ikat lumbar']
    T = Matrix.Translation((0, 0.175, 0.585)) @ Matrix.Rotation(math.radians(-14), 4, 'X')
    for k in ('lumbar', 'lumbar_piping'): parts[k].data.transform(T)
    return parts

_PILLOW_EXTRA = {}
def build_pillow(name, w, t, h, mat, n=14):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=2.0)
    bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=n, use_grid_fill=True)
    for v in bm.verts:
        x, y, z = v.co
        fx = max(0.0, 1 - abs(x) ** 6); fz = max(0.0, 1 - abs(z) ** 6)
        v.co = Vector((x * w / 2 * (1 - 0.06 * (1 - fz)), y * t / 2 * (fx * fz) ** 0.45, z * h / 2 * (1 - 0.06 * (1 - fx))))
    lay = bm.loops.layers.uv.verify()
    for f in bm.faces:
        for l in f.loops: l[lay].uv = (l.vert.co.x, l.vert.co.z + (0.5 if l.vert.co.y < 0 else 0))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    o = mk_obj(name, bm, mat, angle=80); subsurf(o, 1)
    # seam piping around the edge
    path = []
    for i in range(80):
        a = 2 * math.pi * i / 80; c, s = math.cos(a), math.sin(a)
        path.append(Vector((w / 2 * 0.985 * math.copysign(abs(c) ** 0.3, c), 0, h / 2 * 0.985 * math.copysign(abs(s) ** 0.3, s))))
    pp = mk_obj(name + ' piping', tube_bm(path, 0.004, 8, closed=True), mat, angle=80)
    _PILLOW_EXTRA[name] = pp
    return o


# ------------------------------------------------------------------------------------------------ scene helpers
def _ray_down(x, y, z_from, exclude, deps):
    best = None
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.name in exclude or o.hide_render: continue
        mn, mx = bounds([o])
        if mn is None or not (mn.x - 0.01 <= x <= mx.x + 0.01 and mn.y - 0.01 <= y <= mx.y + 0.01) or mn.z > z_from: continue
        inv = o.matrix_world.inverted(); oe = o.evaluated_get(deps)
        try:
            ok, loc, nor, idx = oe.ray_cast(inv @ Vector((x, y, z_from)), (inv.to_3x3() @ Vector((0, 0, -1))).normalized())
        except Exception: continue
        if ok:
            w = o.matrix_world @ loc
            if w.z <= z_from + 1e-6 and (best is None or w.z > best[0]): best = (w.z, o.name)
    return best

def _rug_body():
    rug = next((r for r in roots() if r.name.startswith('Dining – Rug') or (('rug' in r.name.lower() or 'dhurrie' in r.name.lower()) and in_rect(r, DINING, 0.0) and not r.name.startswith(PFX))), None)
    if rug is None: return None, None
    body = next((q for q in fam(rug) if q.type == 'MESH' and ('body' in q.name.lower() or 'fringe' not in q.name.lower())), None)
    return rug, body

def _table():
    c = [r for r in roots() if 'table' in r.name.lower() and in_rect(r, DINING, 0.0) and 'lamp' not in r.name.lower() and not r.name.startswith(PFX)]
    if not c: return None
    def area(r):
        mn, mx = bounds(fam(r)); return (mx.x - mn.x) * (mx.y - mn.y)
    return max(c, key=area)


# ------------------------------------------------------------------------------------------------ apply
def _clear_previous():
    for o in [o for o in bpy.data.objects if o.name.startswith(PFX) and o.parent is None]: delete_tree(o)
    for o in [o for o in bpy.data.objects if o.name.startswith(PFX)]: bpy.data.objects.remove(o, do_unlink=True)

def _remove(o, why):
    LOG['removed'].append(dict(name=o.name, why=why, parts=len(fam(o)))); delete_tree(o)

def _mats():
    jimg = jacquard_image(); iimg = ikat_image()
    return dict(wood=m_wood(), brass=m_brass(),
                jacquard=m_image_fabric(PFX + 'jacquard chenille cream-black-ochre v4', jimg, 0.32, rib_axis='Y', rib_mm=3.5, sheen=0.45, rough=0.82, pile=0.6, proj='XZ', rib_strength=0.4),
                ikat=m_image_fabric(PFX + 'ikat cotton rust-mustard', iimg, 0.18, rib_axis='Y', rib_mm=1.2, sheen=0.2, rough=0.85, bump_img=0.1),
                velvet=m_velvet('petrol', VELVET_LOUNGE, ao=0.03), piping=m_velvet('rust piping', PIPING_LOUNGE),
                seat=dict((k, m_boucle(k + ' v3', v)) for k, v in SEAT.items()))

# ------------------------------------------------------------------------------------------------ dining flatweave (review r1 #4)
RUG_FIELD, RUG_BORDER = '#D9CCB4', '#A3401F'                          # oatmeal field, one narrow rust border

def flatweave_image(w_m, h_m, ppm=420):
    """near-solid oatmeal flatweave at the rug's real proportions: tone-on-tone abrash (slub bands along the weft), a 2 cm darker
    oatmeal binding at the edge and ONE narrow rust border, 4 cm wide, 8 cm in from the edge.  x = local x, y = local y."""
    W, H = max(64, int(w_m * ppm)), max(64, int(h_m * ppm)); y, x = np.mgrid[0:H, 0:W]
    xm, ym = x / ppm, y / ppm; d = np.minimum(np.minimum(xm, w_m - xm), np.minimum(ym, h_m - ym))
    field = _hex01(RUG_FIELD); bind = field * 0.82; rust = _hex01(RUG_BORDER)
    rng = np.random.default_rng(31); rows = np.repeat(rng.normal(0, 1, H // 6 + 2), 6)[:H][:, None]      # abrash: dye-lot bands
    rgb = np.ones((H, W, 1), np.float32) * field[None, None, :] * (1 + 0.035 * rows)[:, :, None]
    rgb[d < 0.02] = bind
    band = (d > 0.08) & (d < 0.12); rgb[band] = rust[None, :] * (1 + 0.04 * np.broadcast_to(rows, (H, W))[band])[:, None]
    pin = ((d > 0.075) & (d < 0.078)) | ((d > 0.122) & (d < 0.125)); rgb[pin] = field * 0.72          # fine oatmeal pinlines
    return _img(PFX + f'flatweave oatmeal rust border {w_m:.2f}x{h_m:.2f}', rgb.astype(np.float32), max(w_m, h_m), save=True)

def m_flatweave(img):
    m, new = _new_mat(PFX + 'flatweave oatmeal rust border')
    if not new:
        t = next((n for n in m.node_tree.nodes if n.type == 'TEX_IMAGE'), None)
        if t: t.image = img
        return m
    nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; p = _P(m)
    tc = N('ShaderNodeTexCoord'); t = N('ShaderNodeTexImage'); t.image = img; t.extension = 'EXTEND'; L(tc.outputs['Generated'], t.inputs['Vector'])
    L(t.outputs['Color'], p.inputs['Base Color'])
    w1 = N('ShaderNodeTexWave'); w1.wave_type = 'BANDS'; w1.bands_direction = 'X'; w1.inputs['Scale'].default_value = 0.31416 / 0.005
    w2 = N('ShaderNodeTexWave'); w2.wave_type = 'BANDS'; w2.bands_direction = 'Y'; w2.inputs['Scale'].default_value = 0.31416 / 0.0025
    for w in (w1, w2): w.inputs['Distortion'].default_value = 0.6; L(tc.outputs['Object'], w.inputs['Vector'])
    mx = N('ShaderNodeMath'); mx.operation = 'MULTIPLY_ADD'; L(w1.outputs['Fac'], mx.inputs[0]); mx.inputs[1].default_value = 0.6; L(w2.outputs['Fac'], mx.inputs[2])
    b = N('ShaderNodeBump'); b.inputs['Strength'].default_value = 0.35; b.inputs['Distance'].default_value = 0.0012
    L(mx.outputs[0], b.inputs['Height']); L(b.outputs['Normal'], p.inputs['Normal'])
    _set(p, Roughness=0.95, Sheen_Weight=0.25, Specular_IOR_Level=0.2)
    return m

def do_dining_rug(body):
    """re-material the dining rug body (object-level slot) with the near-solid flatweave; the chair backs stay the room's patterned hero"""
    if body is None: return
    me = body.data; sx, sy = body.matrix_world.to_scale()[:2]
    lx = (max(v.co.x for v in me.vertices) - min(v.co.x for v in me.vertices)) * abs(sx)
    ly = (max(v.co.y for v in me.vertices) - min(v.co.y for v in me.vertices)) * abs(sy)
    img = flatweave_image(lx, ly); mat = m_flatweave(img)
    Mi = body.matrix_world.inverted(); M_ = body.matrix_world        # r7 review: one flat plane 6 mm above the floor (only the fringe keeps its ripple)
    for v in me.vertices:
        w = M_ @ v.co; w.z = 0.006; v.co = Mi @ w
    me.update(); LOG['notes'].append('dining rug body flattened to one plane at z 6 mm (fringe untouched)')
    for sl in body.material_slots:
        if sl.material is None or sl.material.name.startswith(PFX): continue
        old = sl.material.name; sl.link = 'OBJECT'; sl.material = mat
        LOG['material_swaps'].append(dict(object=body.name, root=body.parent.name if body.parent else body.name, old=old, new=mat.name,
                                          why='busy multi-stripe dhurrie -> near-solid oatmeal flatweave with one narrow rust border (review r1)'))

def do_dining(M):
    tab = _table()
    if tab is None: LOG['notes'].append('no dining table found - dining chairs skipped'); return
    tl, th = bounds(fam(tab)); tz = th.z
    W, L = th.x - tl.x, th.y - tl.y; long_y = L >= W
    # remove every dining chair + bench (by name and by cane material) inside the dining room
    for r in list(roots()):
        if r.name.startswith(PFX) or not in_rect(r, DINING, 0.0): continue
        n = r.name.lower()
        if ('chair' in n or 'bench' in n) or (uses(r, ('seat_cane',)) and 'stool' not in n):
            _remove(r, 'dining seat replaced by the client chair (references/client/dining-chair-ref.jpg)')
    # rug: resize to RUG_SIZE (body), centred on the table
    rug, body = _rug_body(); tcx, tcy = (tl.x + th.x) / 2, (tl.y + th.y) / 2
    if rug is not None and body is not None:
        bl, bh = bounds([body]); old = (bh.x - bl.x, bh.y - bl.y)
        want = RUG_SIZE if long_y else RUG_SIZE[::-1]
        rug.scale = (rug.scale.x * want[0] / old[0], rug.scale.y * want[1] / old[1], rug.scale.z)
        bpy.context.view_layer.update(); bl, bh = bounds([body])
        rug.location.x += tcx - (bl.x + bh.x) / 2; rug.location.y += tcy - (bl.y + bh.y) / 2
        bpy.context.view_layer.update(); bl, bh = bounds([body])
        LOG['moved'].append(f'{rug.name}: body {old[0]:.2f} x {old[1]:.2f} -> {bh.x - bl.x:.2f} x {bh.y - bl.y:.2f} m, centred on the table')
        rug_top = bh.z
        do_dining_rug(body)
    else:
        rug_top = 0.0; LOG['notes'].append('no dining rug found')
    # seat plan
    side_len, end_len = (L, W) if long_y else (W, L)
    n_side = max(1, int(side_len // 0.70)); n_end = 1 if end_len >= 0.60 else 0
    master = build_dining_chair_master(dict(wood=M['wood'], jacquard=M['jacquard'], brass=M['brass'], seat_default=M['seat']['teal'],
                                              welt=m_simple('welt cream e6dcc6', '#E6DCC6', 0.82, Sheen_Weight=0.3)))
    order_side = ['teal', 'mustard', 'teal', 'mustard'][:n_side]
    if n_side % 2 == 0: order_side = ['teal', 'mustard'] * (n_side // 2)
    chairs = []; d = CHAIR_PUSH
    def place(name, x, y, rz, col): chairs.append((name, Vector((x, y, rug_top)), rz, col))
    if long_y:
        ys = [tl.y + side_len * (i + 0.5) / n_side for i in range(n_side)]
        for i, y in enumerate(ys):
            place(f'{PFX}Dining chair W{i + 1}', tl.x - d, y, math.pi / 2, order_side[i])
            place(f'{PFX}Dining chair E{i + 1}', th.x + d, y, -math.pi / 2, order_side[i])
        if n_end:
            place(f'{PFX}Dining chair N (end)', tcx, th.y + d, 0.0, 'rust'); place(f'{PFX}Dining chair S (end)', tcx, tl.y - d, math.pi, 'rust')
    else:
        xs = [tl.x + side_len * (i + 0.5) / n_side for i in range(n_side)]
        for i, x in enumerate(xs):
            place(f'{PFX}Dining chair S{i + 1}', x, tl.y - d, math.pi, order_side[i]); place(f'{PFX}Dining chair N{i + 1}', x, th.y + d, 0.0, order_side[i])
        if n_end:
            place(f'{PFX}Dining chair W (end)', tl.x - d, tcy, math.pi / 2, 'rust'); place(f'{PFX}Dining chair E (end)', th.x + d, tcy, -math.pi / 2, 'rust')
    made = []; deps = bpy.context.evaluated_depsgraph_get()
    for name, loc, rz, colk in chairs:
        Rm_ = Matrix.Rotation(rz, 4, 'Z'); zz = []
        for f in ((-0.225, -0.222), (0.225, -0.222), (-0.212, 0.226), (0.212, 0.226)):
            w = Matrix.Translation((loc.x, loc.y, 0)) @ Rm_ @ Vector((f[0], f[1], 0)); hit = _ray_down(w.x, w.y, 0.3, set(), deps)
            if hit: zz.append(hit[0])
        if zz: loc = Vector((loc.x, loc.y, max(zz)))
        r = _chair_instance(master, name, loc, rz, M['seat'][colk]); r['seat_colour'] = f'{colk} {SEAT[colk]}'; made.append(r.name)
        LOG['created'].append(dict(name=r.name, at=[round(loc.x, 3), round(loc.y, 3), round(loc.z, 4)], rz_deg=round(math.degrees(rz)), seat=f'{colk} {SEAT[colk]}'))
    for o in master.values(): bpy.data.objects.remove(o, do_unlink=True)          # masters were only templates (meshes stay, shared)
    # lift table / table-top pieces are left alone (v8_diningwall already set them on the rug); report fit numbers
    LOG['fit'] = dict(table=[round(W, 3), round(L, 3)], table_top_z=round(tz, 3), n_side=n_side, n_end=n_end, seats=len(made),
                      per_diner_side=round(side_len / n_side, 3), per_diner_end=round(end_len, 3), chair_push=d, chairs=made)

def _lounge_slots():
    """the two lounge-chair footprints by the living room's west edge: (centre xy, rz)"""
    slots = []
    for r in list(roots()):
        if r.name.startswith(PFX) or not in_rect(r, LIVING, 0.0): continue
        n = r.name.lower()
        if ('lounge chair' in n or 'armchair' in n) and uses(r, ('cane',)):
            mn, mx = bounds(fam(r)); c = Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, 0))
            if 'lounge' in n:                                     # the planter chair's long arms push its bbox forward: use the seat
                seat = next((q for q in fam(r) if q.type == 'MESH' and 'cushion' in q.name), None)
                if seat: a, b = bounds([seat]); c = Vector(((a.x + b.x) / 2, (a.y + b.y) / 2, 0))
            slots.append((c, r.rotation_euler.z, r.name)); _remove(r, 'cane lounge/arm chair replaced by the petrol-velvet barrel lounge pair')
    sc = bpy.context.scene
    if slots: sc['v8_cane_lounge_slots'] = json.dumps([[s[0].x, s[0].y, s[1], s[2]] for s in slots])
    elif sc.get('v8_cane_lounge_slots'):                       # re-run: the cane chairs are already gone, reuse their footprints
        slots = [(Vector((x, y, 0)), rz, n) for x, y, rz, n in json.loads(sc['v8_cane_lounge_slots'])]
    return slots

def _pair_layout(slots):
    """review r1: the pair faces the sofa across the chest, mirrored about the sofa's centre line, LOUNGE_GAP apart (shell to shell,
    outer radius 0.40 m) and each turned LOUNGE_TOE deg in toward the sofa centre.  Falls back to the old footprints without a sofa."""
    sofa = next((r for r in roots() if 'sofa' in r.name.lower() and in_rect(r, LIVING, 0.0)), None)
    if sofa is None or len(slots) != 2: return slots
    a, b = bounds(fam(sofa)); sc = (a + b) / 2
    fwd = (sofa.matrix_world.to_3x3() @ Vector((0, -1, 0))); fwd.z = 0; fwd.normalize()          # sofa faces along its local -y
    side = Vector((-fwd.y, fwd.x, 0))
    cx = sum((s[0] for s in slots), Vector()) / 2
    dist = (cx - sc).dot(fwd) + 0.14                                                            # 14 cm further from the chest: ~20 cm knee gap
    for r in list(roots()):                                                                    # the round lamp table goes behind the pair's gap
        n = r.name.lower()
        if r.name.startswith(PFX) or not in_rect(r, LIVING, 0.0) or not ('round table' in n or 'table lamp' in n): continue
        if abs((r.location - sc).dot(fwd) - dist) > 1.2: continue
        old_ = r.location.copy(); r.location += side * (-(r.location - sc).dot(side))
        if (r.location - old_).length > 0.005: LOG['moved'].append(f'{r.name}: {(r.location - old_).length:.2f} m onto the lounge pair centre line, behind their gap')
    half = 0.40 + LOUNGE_GAP / 2
    yaw_face = math.atan2(-fwd.x, fwd.y)                                                        # chair local -y points back at the sofa
    out = []
    for sgn, (c, rz, n) in zip((1, -1), sorted(slots, key=lambda q: -(q[0] - sc).dot(side))):
        p = sc + fwd * dist + side * (sgn * half)
        out.append((Vector((p.x, p.y, 0)), yaw_face + sgn * math.radians(LOUNGE_TOE), n))
    LOG['notes'].append(f'lounge pair: {LOUNGE_GAP:.2f} m apart, {LOUNGE_TOE:.0f} deg toe-in, {dist:.2f} m from the sofa centre')
    return out

def do_living(M):
    slots = _lounge_slots()
    if not slots: LOG['notes'].append('no cane lounge chairs found in the living room'); return
    master = build_lounge_master(dict(velvet=M['velvet'], wood=M['wood'], ikat=M['ikat'], piping=M['piping']))
    slots = _pair_layout(slots)
    deps = bpy.context.evaluated_depsgraph_get()
    for i, (c, rz, old) in enumerate(sorted(slots, key=lambda s: -s[0].y)):
        name = f'{PFX}Lounge chair {"AB"[i % 2]} (petrol velvet barrel)'
        root = new_root(name, (c.x, c.y, 0), rz)
        for k, o in master.items():
            cpy = o.copy(); cpy.name = f'{name} {k}'; coll().objects.link(cpy); parent(root, cpy)
        bpy.context.view_layer.update()
        # feet: find the surface under each foot (floor or the jute rug) and seat the chair on it (tilting by the rug thickness if it straddles)
        feet = [Vector((fx, fy, 0)) for fx, fy in LOUNGE_FEET]
        excl = {q.name for q in fam(root)}
        zs = []
        for f in feet:
            w = root.matrix_world @ f; hit = _ray_down(w.x, w.y, 0.3, excl, deps); zs.append(hit[0] if hit else 0.0)
        zf = (zs[0] + zs[1]) / 2; zb = (zs[2] + zs[3]) / 2; zl = (zs[0] + zs[2]) / 2; zr = (zs[1] + zs[3]) / 2
        pitch = math.atan2(zb - zf, 0.54); roll = math.atan2(zr - zl, 0.54)
        root.matrix_world = Matrix.Translation((c.x, c.y, 0)) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Rotation(-pitch, 4, 'X') @ Matrix.Rotation(roll, 4, 'Y')
        bpy.context.view_layer.update()
        lift = max(z - (root.matrix_world @ f).z for z, f in zip(zs, feet)); root.location.z += lift
        LOG['created'].append(dict(name=name, replaces=old, at=[round(c.x, 3), round(c.y, 3)], rz_deg=round(math.degrees(rz)), feet_z=[round(z, 4) for z in zs],
                                   tilt_deg=[round(math.degrees(pitch), 2), round(math.degrees(roll), 2)]))
    for o in master.values(): bpy.data.objects.remove(o, do_unlink=True)
    bpy.context.view_layer.update()
    chairs = [r for r in roots() if r.name.startswith(PFX + 'Lounge chair')]
    for r in list(roots()):                                       # small movable pieces (poufs, side tables) clear of the new chairs
        n = r.name.lower()
        if r.name.startswith(PFX) or not in_rect(r, LIVING, 0.0) or not any(k in n for k in ('pouf', 'stool', 'ottoman')): continue
        for _ in range(40):
            a0, a1 = bounds(fam(r)); hit = None
            for ch in chairs:
                b0, b1 = bounds(fam(ch))
                if a0.x < b1.x + 0.03 and b0.x < a1.x + 0.03 and a0.y < b1.y + 0.03 and b0.y < a1.y + 0.03: hit = ch; break
            if hit is None: break
            cc = (b0 + b1) / 2; ca = (a0 + a1) / 2; v = Vector((ca.x - cc.x, ca.y - cc.y, 0))
            v = v.normalized() if v.length > 1e-6 else Vector((1, 0, 0)); r.location += v * 0.03; bpy.context.view_layer.update()
        else: pass
        if _ > 0: LOG['moved'].append(f'{r.name}: nudged {0.03 * _:.2f} m clear of the lounge chairs')

def do_console(M):
    """re-face the cane doors of the sofa-back console (dining <-> family): reeded teak + antique-brass bead"""
    targets = [r for r in roots() if not r.name.startswith(PFX) and uses(r, ('cg_cane',)) and ('console' in r.name.lower() or 'sideboard' in r.name.lower())
               and (in_rect(r, FAMILY, 0.0) or in_rect(r, DINING, 0.0))]
    brass = M['brass']
    for r in targets:
        for o in [q for q in fam(r) if q.type == 'MESH']:
            ci = [i for i, s in enumerate(o.material_slots) if s.material and 'cane' in s.material.name.lower() and not s.material.name.startswith(PFX)]
            if not ci: continue
            used = {p.material_index for p in o.data.polygons}
            if not (set(ci) & used):                                # re-run: cane faces already deleted -> stored panel boxes
                st = json.loads(bpy.context.scene.get('v8_cane_console_panels', '{}')).get(o.name)
                if st: _reface(r, o, [(Vector(a), Vector(b), Vector(n)) for a, b, n in st], M)
                continue
            if o.data.users > 1: o.data = o.data.copy()
            me = o.data; mw = o.matrix_world
            teak = next((s.material for s in o.material_slots if s.material and 'wood' in s.material.name.lower()), M['wood'])
            cg = me.attributes.get('cg'); cgv = tuple(cg.data[0].color) if cg is not None and cg.data_type == 'FLOAT_COLOR' else None
            bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
            cane = [f for f in bm.faces if f.material_index in ci]
            seen = set(); panels = []
            for f in cane:
                if f.index in seen: continue
                st = [f]; comp = []
                while st:
                    g = st.pop()
                    if g.index in seen: continue
                    seen.add(g.index); comp.append(g)
                    for e in g.edges:
                        for h in e.link_faces:
                            if h.material_index in ci and h.index not in seen: st.append(h)
                vs = [mw @ v.co for g in comp for v in g.verts]
                lo_, hi_ = Vector([min(v[i] for v in vs) for i in range(3)]), Vector([max(v[i] for v in vs) for i in range(3)])
                c_lo, c_hi = bounds([o])                              # front = the carcass side the thin panel sits nearest to
                dx = min(lo_.x - c_lo.x, c_hi.x - hi_.x); dy = min(lo_.y - c_lo.y, c_hi.y - hi_.y)
                if (hi_.x - lo_.x) > (hi_.y - lo_.y): nrm = Vector((0, 1 if (c_hi.y - hi_.y) < (lo_.y - c_lo.y) else -1, 0))
                else: nrm = Vector((1 if (c_hi.x - hi_.x) < (lo_.x - c_lo.x) else -1, 0, 0))
                panels.append((lo_, hi_, nrm))
            bmesh.ops.delete(bm, geom=cane, context='FACES'); bm.to_mesh(me); bm.free()
            store = json.loads(bpy.context.scene.get('v8_cane_console_panels', '{}'))
            store[o.name] = [[list(a), list(b), list(n)] for a, b, n in panels]; bpy.context.scene['v8_cane_console_panels'] = json.dumps(store)
            _reface(r, o, panels, M)
            LOG['removed'].append(dict(name=f'{o.name}: cane faces', why='client: "all cane ... even in the dining room storage"', parts=len(panels)))

def _reface(r, o, panels, M):
            brass = M['brass']; me = o.data
            teak = next((s.material for s in o.material_slots if s.material and 'wood' in s.material.name.lower()), M['wood'])
            cg = me.attributes.get('cg'); cgv = tuple(cg.data[0].color) if cg is not None and cg.data_type == 'FLOAT_COLOR' else None
            for i, s in enumerate(o.material_slots):                   # satin brass -> antique brass on this piece
                if s.material and 'brass' in s.material.name.lower() and s.material is not brass: s.link = 'OBJECT'; s.material = brass
            root = new_root(f'{PFX}Console reeded teak doors ({r.name})')
            rb = bmesh.new(); bb = bmesh.new()
            for lo, hi, nrm in panels:
                front = Vector((0, 1, 0)) if abs(nrm.y) >= abs(nrm.x) else Vector((1, 0, 0))
                if (nrm.y if front.y else nrm.x) < 0: front = -front
                along_x = abs(front.y) > 0.5
                a0, a1 = (lo.x, hi.x) if along_x else (lo.y, hi.y); z0, z1 = lo.z, hi.z
                face = (hi.y if front.y > 0 else lo.y) if along_x else (hi.x if front.x > 0 else lo.x)
                base_t = 0.010; pitch = 0.012; rr = 0.0058
                # backing board just behind the face, reeds proud of it, tucked 3 mm into the frame rebate
                if along_x:
                    join_bm(rb, rbox_bm((a1 - a0 + 0.006, base_t, z1 - z0 + 0.006), ((a0 + a1) / 2, face - front.y * base_t / 2 - front.y * 0.002, (z0 + z1) / 2), 0.0015, 1, axis=2))
                n = int((a1 - a0) // pitch); off = ((a1 - a0) - n * pitch) / 2
                for k in range(n):
                    a = a0 + off + pitch * (k + 0.5)
                    p0 = Vector((a, face - front.y * 0.002, z0 - 0.002)) if along_x else Vector((face, a, z0 - 0.002))
                    b2 = rod_bm(p0, p0 + Vector((0, 0, z1 - z0 + 0.004)), rr, rr, seg=12, ease=0.0015)
                    join_bm(rb, b2)
                # antique brass bead round the panel opening
                path = [Vector((a0 + 0.003, face + front.y * 0.0045, z0 + 0.003)), Vector((a1 - 0.003, face + front.y * 0.0045, z0 + 0.003)),
                        Vector((a1 - 0.003, face + front.y * 0.0045, z1 - 0.003)), Vector((a0 + 0.003, face + front.y * 0.0045, z1 - 0.003))]
                dense = []
                for i in range(4):
                    p, q = path[i], path[(i + 1) % 4]
                    for t in range(12): dense.append(p.lerp(q, t / 12))
                join_bm(bb, tube_bm(dense, 0.0035, 10, closed=True))                       # 7 mm antique-brass bead (reads in the room)
                if along_x:                                                                  # 9 cm antique-brass bar pull, 8 cm below the top
                    zc_ = z1 - 0.08; ac = (a0 + a1) / 2; fy = face + front.y * 0.0045
                    for dx in (-0.035, 0.035):
                        join_bm(bb, rod_bm(Vector((ac + dx, fy, zc_)), Vector((ac + dx, fy + front.y * 0.022, zc_)), 0.0035, 0.0035, seg=12, ease=0.0008))
                    join_bm(bb, rod_bm(Vector((ac - 0.045, fy + front.y * 0.022, zc_)), Vector((ac + 0.045, fy + front.y * 0.022, zc_)), 0.0045, 0.0045, seg=14, ease=0.002))
            # UV in metres, grain vertical
            lay = rb.loops.layers.uv.verify()
            for f in rb.faces:
                for l in f.loops: l[lay].uv = (l.vert.co.z, l.vert.co.x + l.vert.co.y * 0.3)
            ro = mk_obj(f'{PFX}Console reeded teak doors', rb, teak, angle=40)
            if cgv:
                a = ro.data.attributes.new('cg', 'FLOAT_COLOR', 'CORNER')
                a.data.foreach_set('color', list(cgv) * len(ro.data.loops))
            bo = mk_obj(f'{PFX}Console brass bead', bb, brass, angle=50)
            parent(root, ro, bo)
            LOG['created'].append(dict(name=root.name, panels=len(panels), what='reeded old-teak door fronts (12 mm reeds) + antique-brass bead, satin brass -> Antique brass'))

SWAP = [  # (object name prefix, room note, new material key, why)
    ('Family Lounge – Armchair', 'family', 'velvet_rust', 'cane back/seat panel -> rust velvet upholstered panel (family: indigo + rust accents)'),
    ('Bedroom 1 – Armchair', 'bed1', 'wood', 'cane panel -> solid oiled-teak back (r7 review: must read nothing like cane)'),
    ('Bedroom 1 – Bed', 'bed1', 'linen_sage', 'cane-webbing headboard panel -> upholstered sage linen'),
    ('Bedroom 3 – Bed', 'bed3', 'linen_terracotta', 'cane-webbing headboard panel -> upholstered terracotta linen'),
    ('Master Balcony – Chair', 'master balcony', 'wood', 'cane seat/back -> solid oiled teak slats look'),
    ('Master Walk-in – basket', 'walk-in', 'linen_bin', 'wicker baskets -> sewn indigo linen bins'),
    ('Powder Room – marble vanity', 'powder', 'terracotta', 'seagrass basket -> unglazed terracotta pot'),
    ('', 'any pendant / unit', 'paper', 'cane lamp weave -> khadi paper shade, cane rim -> antique brass'),
]

def m_terracotta():
    """unglazed terracotta #B5603A: matte (0.88), clay grain bump, tonal mottling, paler dry rim (Generated z)"""
    m, new = _new_mat(PFX + 'unglazed terracotta b5603a v2')
    if not new: return m
    nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; p = _P(m); base = Vector(lin('#B5603A'))
    tc = N('ShaderNodeTexCoord')
    mot = N('ShaderNodeTexNoise'); mot.inputs['Scale'].default_value = 14; mot.inputs['Detail'].default_value = 4; L(tc.outputs['Object'], mot.inputs['Vector'])
    ramp = N('ShaderNodeValToRGB'); e = ramp.color_ramp.elements
    e[0].position = 0.35; e[0].color = (*(base * 0.86), 1); e[1].position = 0.7; e[1].color = (*(base * 1.10), 1)
    L(mot.outputs['Fac'], ramp.inputs['Fac'])
    sep = N('ShaderNodeSeparateXYZ'); L(tc.outputs['Generated'], sep.inputs['Vector'])
    rim = N('ShaderNodeMapRange'); rim.inputs['From Min'].default_value = 0.82; rim.inputs['From Max'].default_value = 1.0; L(sep.outputs['Z'], rim.inputs['Value'])
    mix = N('ShaderNodeMix'); mix.data_type = 'RGBA'; L(rim.outputs['Result'], mix.inputs['Factor'])
    L(ramp.outputs['Color'], mix.inputs[6]); mix.inputs[7].default_value = (*[min(1, c * 1.35 + 0.03) for c in base], 1)
    L(mix.outputs[2], p.inputs['Base Color'])
    gr = N('ShaderNodeTexNoise'); gr.inputs['Scale'].default_value = 700; L(tc.outputs['Object'], gr.inputs['Vector'])
    b = N('ShaderNodeBump'); b.inputs['Strength'].default_value = 0.25; b.inputs['Distance'].default_value = 0.0006
    L(gr.outputs['Fac'], b.inputs['Height']); L(b.outputs['Normal'], p.inputs['Normal'])
    _set(p, Roughness=0.88, Specular_IOR_Level=0.2)
    return m

def do_powder_towels():
    """review r1: the rolled towels clipped through the pot wall -> each towel is scaled about the pot centre (from 0.90 down, 2 % steps)
    until its BVH no longer overlaps the pot.  Idempotent: scene flag."""
    sc = bpy.context.scene
    pot = bpy.data.objects.get('Powder Room – marble vanity basket')
    if pot is None or sc.get('v8_cane_towels_fitted'): return
    deps = bpy.context.evaluated_depsgraph_get(); bp = _bvh_world(pot, deps)
    a, b = bounds([pot]); c = (a + b) / 2
    for o in [q for q in bpy.data.objects if q.name.startswith('Powder Room – marble vanity rolled towel')]:
        mw0 = o.matrix_world.copy(); lo, hi = bounds([o]); done = None
        for f in (0.90, 0.86, 0.82, 0.78):                   # 90 % first; the pot floor is curved, so lift each roll onto it
            S = Matrix.Translation((c.x, c.y, lo.z)) @ Matrix.Diagonal((f, f, f, 1)) @ Matrix.Translation((-c.x, -c.y, -lo.z))
            for dz in [i * 0.001 for i in range(0, 16)]:
                o.matrix_world = Matrix.Translation((0, 0, dz)) @ S @ mw0; bpy.context.view_layer.update()
                if not bp.overlap(_bvh_world(o, bpy.context.evaluated_depsgraph_get())): done = (f, dz); break
            if done: break
        if done: LOG['moved'].append(f'{o.name}: scaled to {done[0]:.2f} about the pot centre and lifted {done[1] * 1000:.0f} mm onto its curved floor (was clipping)')
        else: o.matrix_world = mw0; LOG['notes'].append(f'{o.name}: could not be fitted into the pot, left as it was')
    sc['v8_cane_towels_fitted'] = True

# ------------------------------------------------------------------------------------------------ West Balcony: old-teak outdoor armchairs
TEAK_OUT_HEX = '#7A4F2C'                                               # old teak, inside the client's #6b4428-#8a5a30 range, oiled satin
BALC_PAD_HEX = '#C9961C'                                               # one solid mustard outdoor pad per chair (no print)

def bar_bm(p0, p1, w, t, bevel=0.0025, segs=2, up=(0, 0, 1)):
    """square-section bar from p0 to p1 (w across x-ish, t across the 'up'-normal), 2-3 mm arrises; grain along the bar"""
    p0, p1 = Vector(p0), Vector(p1); d = p1 - p0; L = d.length
    bm = rbox_bm((w, t, L), (0, 0, 0), bevel, segs, axis=2)
    q = d.normalized().to_track_quat('Z', 'Y'); M = q.to_matrix().to_4x4(); M.translation = (p0 + p1) / 2
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts); return bm

def build_balcony_chair_master(teak, pad):
    """outdoor armchair, front -Y: 58 W x 56 D x 84 H, seat 42 (pad 46.5), arms 65.  Square 42 mm legs, raked back posts, 6 seat slats,
    3 back slats + a 9 cm crest rail capping the posts, following the 10.6 deg rake, softly rounded 65 x 25 mm arms; every arris 2.5 mm."""
    parts = {}; bm = bmesh.new(); xo = 0.25; lw = 0.042
    rake = lambda z: 0.22 + (z - 0.40) / 0.48 * 0.115                                                  # 13.5 deg back rake
    for sx in (-1, 1):
        join_bm(bm, bar_bm((sx * xo, -0.24, 0.0), (sx * xo, -0.24, 0.630), lw, lw))                       # front leg up to the arm
        join_bm(bm, bar_bm((sx * xo, 0.22, 0.0), (sx * xo, 0.22, 0.415), lw, lw))                         # back leg
        join_bm(bm, bar_bm((sx * xo, 0.22, 0.395), (sx * xo, rake(0.752), 0.752), lw, lw, bevel=0.004, segs=2))  # raked back post, cut flush under the crest
        join_bm(bm, bar_bm((sx * xo, -0.24 + lw / 2, 0.365), (sx * xo, 0.22 - lw / 2, 0.365), 0.022, 0.07))  # side rail
        join_bm(bm, bar_bm((sx * xo, -0.24 + lw / 2, 0.08), (sx * xo, 0.22 - lw / 2, 0.08), 0.022, 0.04))    # low stretcher
    for y in (-0.24, 0.22): join_bm(bm, bar_bm((-xo + lw / 2, y, 0.365), (xo - lw / 2, y, 0.365), 0.07, 0.022))   # front / back rail
    for i in range(6):                                                                                 # seat slats on the rails
        y = -0.2175 + i * 0.075 + 0.0325
        join_bm(bm, bar_bm((-xo - 0.012, y, 0.410), (xo + 0.012, y, 0.410), 0.065, 0.020))
    for z, h in ((0.520, 0.055), (0.600, 0.055), (0.680, 0.055)):                                     # back slats, raked
        y = rake(z) + 0.004
        join_bm(bm, bar_bm((-xo + lw / 2 - 0.004, y, z), (xo - lw / 2 + 0.004, y, z), h, 0.018))
    yc = rake(0.795)                                                                                   # 9 cm crest rail sits ON the posts, 1 cm overhang each end
    join_bm(bm, bar_bm((-xo - lw / 2 - 0.010, yc, 0.795), (xo + lw / 2 + 0.010, yc, 0.795), 0.090, 0.048, bevel=0.014, segs=5))
    for sx in (-1, 1):                                                                                 # softly rounded arms
        join_bm(bm, bar_bm((sx * xo, -0.285, 0.6435), (sx * xo, rake(0.645), 0.6435), 0.045, 0.027, bevel=0.0125, segs=5))   # 45 mm arm, rounded front end
    parts['frame'] = mk_obj(PFX + 'balcony teak chair frame', bm, teak, angle=40)
    o = outline_superellipse(0.222, 0.215, 3.4, 0, -0.005, 64)
    parts['pad'] = mk_obj(PFX + 'balcony teak chair seat pad', slab_bm(o, 0.420, 0.462, 0.016, crown=0.010), pad, angle=60); subsurf(parts['pad'], 1)
    welt = [Vector((x * 1.004, y * 1.004 + 0.00002, 0.441)) for x, y in outline_superellipse(0.222, 0.215, 3.4, 0, -0.005, 96)]   # self-piped welt on the side wall
    parts['pad_welt'] = mk_obj(PFX + 'balcony teak chair pad welt', tube_bm(welt, 0.0022, 8, closed=True), pad, angle=60)
    return parts

def do_balcony():
    """client, Dec 4: 'Change the balcony chairs to teak.'  The 4 West Balcony cane chairs are rebuilt as old-teak outdoor armchairs at the
    same roots (position + facing kept: settle put them 5 cm past each slider opening).  Re-run: stored slots are reused."""
    sc = bpy.context.scene; slots = []
    for r in list(roots()):
        if r.name.startswith('West Balcony – Chair') and not r.name.startswith(PFX):
            slots.append((r.location.x, r.location.y, r.rotation_euler.z, r.name)); _remove(r, 'client: balcony chairs to teak (no cane)')
    if slots: sc['v8_cane_balcony_slots'] = json.dumps(slots)
    elif sc.get('v8_cane_balcony_slots'): slots = [tuple(q) for q in json.loads(sc['v8_cane_balcony_slots'])]
    if not slots: return
    teak = m_wood(PFX + 'old teak outdoor oiled satin', TEAK_OUT_HEX, rough=(0.42, 0.55), coat=0.08)
    pad = m_linen('outdoor canvas mustard c9961c v3', BALC_PAD_HEX, sheen=0.0, rough=(0.85, 0.85), weave_mm=1.4, spec=0.05)   # r7: matte canvas, rough 0.85
    master = build_balcony_chair_master(teak, pad); deps = bpy.context.evaluated_depsgraph_get()
    SLIDER_X, WALK = -7.94, 0.90                                       # r3: face each other along the balcony, >= 0.9 m walkway from the slider face
    GAP_Y = {'186': (1.880, 0.0), '187': (0.975, math.pi), '188': (-2.900, 0.0), '189': (-3.920, math.pi)}   # centred in the gaps between the parapet ferns
    def place(x, y, rz, old):
        g = GAP_Y.get(old.split('#')[-1])
        if g is None or x > SLIDER_X: return x, y, rz
        return SLIDER_X - WALK - 0.305, g[0], g[1]                    # front is local -Y: rz 0 faces -Y, rz pi faces +Y
    for x, y, rz, old in slots:
        x, y, rz = place(x, y, rz, old)
        name = PFX + 'Balcony teak chair ' + old.split('#')[-1]
        root = new_root(name, (x, y, 0), rz)
        for k, o in master.items():
            c = o.copy(); c.name = f'{name} {k}'; coll().objects.link(c); parent(root, c)
        bpy.context.view_layer.update(); excl = {q.name for q in fam(root)}
        zs = []
        for f in ((-0.25, -0.24), (0.25, -0.24), (-0.25, 0.22), (0.25, 0.22)):
            w = root.matrix_world @ Vector((f[0], f[1], 0)); hit = _ray_down(w.x, w.y, 0.3, excl | {q.name for q in bpy.data.objects if 'fern' in q.name}, deps); zs.append(hit[0] if hit else 0.0)
        root.location.z = max(zs); bpy.context.view_layer.update()   # the floor, not a fern frond
        fr = bpy.data.objects.get(f'{name} frame')                      # the balcony floor steps down 10 mm at the planter strip: lengthen those legs
        if fr and max(zs) - min(zs) > 0.002:
            fr.data = fr.data.copy()
            for (fx, fy), zf in zip(((-0.25, -0.24), (0.25, -0.24), (-0.25, 0.22), (0.25, 0.22)), zs):
                dz = root.location.z - zf
                if dz < 0.002: continue
                for v in fr.data.vertices:
                    if v.co.z < 0.003 and abs(v.co.x - fx) < 0.03 and abs(v.co.y - fy) < 0.03: v.co.z -= dz
            fr.data.update()
        LOG['created'].append(dict(name=name, replaces=old, at=[round(x, 3), round(y, 3)], rz_deg=round(math.degrees(rz)), floor_z=[round(z, 4) for z in zs],
                                   what=f'old-teak outdoor armchair {TEAK_OUT_HEX} oiled satin, slatted seat + back, rounded arms, 2.5 mm arrises, solid mustard pad'))
    for o in master.values(): bpy.data.objects.remove(o, do_unlink=True)
    bpy.context.view_layer.update(); cleared = []                       # r7 review: clear the planting under each chair footprint + 5 cm
    chairs = [r for r in roots() if r.name.startswith(PFX + 'Balcony teak chair')]
    for f in [q for q in bpy.data.objects if q.type == 'MESH' and q.name.startswith('fern') and not q.hide_render]:
        flo, fhi = bounds([f])
        for r in chairs:
            clo, chi = bounds(fam(r))
            if clo is None or flo is None: continue
            if flo.x < chi.x + 0.05 and fhi.x > clo.x - 0.05 and flo.y < chi.y + 0.05 and fhi.y > clo.y - 0.05:
                f.hide_render = True
                try: f.hide_set(True)
                except Exception: pass
                cleared.append(f.name); break
    if cleared: LOG['notes'].append(f'West Balcony: planting cleared under the chair footprints (+5 cm): {cleared}')

def do_swaps(M):
    extra = dict(wood=M['wood'], velvet_rust=m_velvet('rust', '#9C3D22'), linen_cream=m_boucle('cream cushion v4', '#EDE4D3', loop_scale=150),
                 linen_sage=m_linen('linen sage 9caf94 matte', '#9CAF94', sheen=0.12, rough=(0.86, 0.95)), linen_terracotta=m_linen('linen terracotta b4622d matte v3', '#B4622D', sheen=0.08, rough=(0.86, 0.92), weave_mm=1.2, spec=0.05),
                 linen_bin=m_linen('linen bin indigo 33466b v3', '#33466B', sheen=0.0, rough=(0.88, 0.93), weave_mm=2.2, spec=0.0), terracotta=m_terracotta(),
                 paper=m_paper(), brass=M['brass'], blockprint=m_blockprint())
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.name.startswith(PFX): continue
        r = o
        while r.parent: r = r.parent
        used = {p.material_index for p in o.data.polygons}
        rn = _room_name(r.name)
        slots = [s for i, s in enumerate(o.material_slots) if s.material and i in used and (s.material.name in CANE_MATS
                 or (rn.startswith(MASTER) and not s.material.name.startswith(PFX) and WOVEN_RE.search(s.material.name)))]
        if not slots: continue
        if rn.startswith(MASTER_BED): continue                     # the king bed itself is left alone (coordinator)
        if rn.startswith(KEEP):
            LOG['kept_cane'].append(o.name); continue
        for s in slots:
            mn = s.material.name; key = None; why = ''
            for pre, room, k, w in SWAP:
                if pre and rn.startswith(pre): key, why = k, w; break
            if key is None and rn.startswith(MASTER) and not any(w in (o.name + r.name).lower() for w in ('pendant', 'lamp', 'light')) and 'rim' not in mn.lower():
                key, why = 'blockprint', 'woven-cane inset (v8_wallfix headboard) -> madder + indigo block-print cotton inset, the master bedroom\'s one print accent'
            if key is None:
                if mn == 'Lamp cane rim': key, why = 'brass', 'cane rim -> antique brass'
                elif mn == 'Lamp cane weave': key, why = 'paper', 'cane lamp weave -> khadi paper'
                elif mn in ('wicker_basket_01', 'wicker_basket_02'): key, why = 'linen_bin', 'wicker -> linen bin'
                elif mn == 'seat_cane': key, why = 'wood', 'cane -> teak'
                else: key, why = 'linen_bin', 'woven -> linen'
            s.link = 'OBJECT'; s.material = extra[key]
            LOG['material_swaps'].append(dict(object=o.name, root=r.name, old=mn, new=extra[key].name, why=why))
    return extra

# ------------------------------------------------------------------------------------------------ geometry behind the swaps
# Some cane is MODELLED (lattice strands, woven basket walls), so a material swap alone still reads as cane.  Those meshes are hidden
# and a solid replacement is built in their place: an upholstered / solid panel per lattice panel, a sewn linen bin per basket.
SOLID_KEY = 'v8_cane_solid'

def _islands(me):
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); seen = set(); out = []
    for v in bm.verts:
        if v.index in seen: continue
        st = [v]; comp = []; seen.add(v.index)
        while st:
            x = st.pop(); comp.append(x.index)
            for e in x.link_edges:
                y = e.other_vert(x)
                if y.index not in seen: seen.add(y.index); st.append(y)
        out.append(comp)
    co = np.array([v.co[:] for v in bm.verts]); bm.free(); return out, co

def _panel_frames(co, isl, min_diag=0.22, gap=0.004):
    """the lattice's panels: islands are grouped by touching / crossing bboxes (strands, rims, weave) and every group with a large bbox
    becomes one panel; a PCA fit gives its plane.  returns [(centre, axes(3x3 rows), half-extents)]"""
    B = [(co[c].min(0) - gap, co[c].max(0) + gap) for c in isl]; par = list(range(len(isl)))
    def f(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    order = sorted(range(len(isl)), key=lambda i: B[i][0][0])
    for k, i in enumerate(order):                                   # sweep on x
        for j in order[k + 1:]:
            if B[j][0][0] > B[i][1][0]: break
            if np.all(B[i][0] <= B[j][1]) and np.all(B[j][0] <= B[i][1]): par[f(i)] = f(j)
    groups = {}
    for i in range(len(isl)): groups.setdefault(f(i), []).extend(isl[i])
    frames = []
    for idx in groups.values():
        p = co[idx]; lo, hi = p.min(0), p.max(0)
        if np.linalg.norm(hi - lo) < min_diag: continue
        c = p.mean(0); _, _, vt = np.linalg.svd(p - c, full_matrices=False)
        q = (p - c) @ vt.T; a_, b_ = q.min(0), q.max(0); c = c + vt.T @ ((a_ + b_) / 2)
        frames.append((c, vt, (b_ - a_) / 2))
    return frames

def _solid_panels(o, mat, upholstered, cushion=0.0):
    me = o.data; isl, co = _islands(me); bm = bmesh.new()
    for c, ax, he in _panel_frames(co, isl):
        t = min(max(he[2], 0.006), 0.016) if upholstered else min(max(he[2], 0.005), 0.010)   # half thickness
        if cushion: t = cushion / 2                                                          # a real padded cushion (review r2: 4-5 cm)
        sx, sy = he[0] - 0.004, he[1] - 0.004                                                # 4 mm inside the rim rails
        bev = min(0.016, t * 0.8, sx * 0.4, sy * 0.4) if cushion else (0.009 if upholstered else 0.003)
        b = rbox_bm((2 * sx, 2 * sy, 2 * t), (0, 0, 0), bevel=bev, segs=(4 if upholstered else 2), axis=1)
        if cushion:                                                   # pillow crown: both faces swell 1.4 cm at the centre
            bmesh.ops.subdivide_edges(b, edges=[e for e in b.edges if e.calc_length() > 0.05], cuts=6, use_grid_fill=True)
            for v in b.verts:
                if abs(v.co.z) > t * 0.6:
                    k = max(0.0, 1 - (v.co.x / sx) ** 2) * max(0.0, 1 - (v.co.y / sy) ** 2)
                    v.co.z += math.copysign(0.014 * k, v.co.z)
        R = Matrix([list(ax[0]), list(ax[1]), list(ax[2])]).transposed().to_4x4(); R.translation = Vector(c)
        bmesh.ops.transform(b, matrix=R, verts=b.verts); join_bm(bm, b)
    return bm

def _bin_bm(lo, hi, n_plan, lidded=False):
    """sewn linen storage bin in the box lo..hi: soft superellipse plan, walls that slump (bulge 6 mm at 40 % height, rim sags 4 mm
    mid-side), 6 mm wall, a 14 mm rolled rim; faces of the rim roll get material index 1 (the stitched contrast thread)."""
    cx, cy = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2; ax, ay = (hi[0] - lo[0]) / 2, (hi[1] - lo[1]) / 2; z0, z1 = lo[2], hi[2]
    def ring(sx, sy, z, sag=0.0):
        out = []
        for x, y in outline_superellipse(sx, sy, n_plan, cx, cy, seg=64):
            mid = 1 - abs(math.cos(2 * math.atan2(y - cy, x - cx)))                   # 1 mid-side, 0 at the corners
            out.append(Vector((x, y, z - sag * mid)))
        return out
    w, rr = 0.006, 0.007; tap = 0.94; Hh = z1 - 2 * rr - z0 - 0.010
    rings = [ring(ax * tap - 0.010, ay * tap - 0.010, z0), ring(ax * tap - 0.002, ay * tap - 0.002, z0 + 0.003), ring(ax * tap, ay * tap, z0 + 0.010)]
    for k in range(1, 7):
        f = k / 7; bulge = 0.006 * math.sin(math.pi * min(1, f / 0.8)) ; sc_ = tap + (1 - tap) * f
        rings.append(ring(ax * sc_ + bulge, ay * sc_ + bulge, z0 + 0.010 + Hh * f, sag=0.004 * f * f))
    rim0 = len(rings)
    for k in range(7):
        ph = -math.pi / 2 + math.pi * k / 6; r_ = rr * math.cos(ph)
        rings.append(ring(ax - rr + r_, ay - rr + r_, z1 - rr + rr * math.sin(ph), sag=0.004))
    rim1 = len(rings)
    rings.append(ring(ax * tap - w - rr, ay * tap - w - rr, z1 - 3 * rr, sag=0.004))
    rings.append(ring(ax * tap - w - 0.004, ay * tap - w - 0.004, z0 + w + 0.004)); rings.append(ring(ax * tap - w - 0.02, ay * tap - w - 0.02, z0 + w))
    bm = bmesh.new(); ring_sweep(bm, rings, cap=True, uv='len')
    m = len(rings[0]); faces = [f for f in bm.faces if len(f.verts) == 4]
    for i, f in enumerate(faces):                                                      # ring_sweep makes faces ring by ring
        if rim0 + 2 <= i // m < rim0 + 4: f.material_index = 1                           # a 4 mm band on top of the roll = the stitching
    return bm

def make_linen_bin(name, w, d, h, loc=(0, 0, 0), rz=0.0, round_=False, lid=False, mats=None):
    """PUBLIC: one sewn indigo-linen bin (w x d x h m, plan centred on loc, standing on loc.z), optionally round and lidded.
    Returns the root.  For the walk-in redesign (A2b) and anyone else who needs one."""
    if mats is None:
        mats = [m_linen('linen bin indigo 33466b v3', '#33466B', sheen=0.0, rough=(0.88, 0.93), weave_mm=2.2, spec=0.0), m_simple('bin stitch indigo 26355a', '#26355A', 0.92, Specular_IOR_Level=0.0)]
    root = new_root(name, loc, rz)
    b = mk_obj(name + ' bin', _bin_bm((-w / 2, -d / 2, 0), (w / 2, d / 2, h), 2.0 if round_ else 3.2), mats, angle=50); subsurf(b, 1); parent(root, b)
    if lid:
        l = mk_obj(name + ' lid', _lid_bm((-w / 2 - 0.004, -d / 2 - 0.004, h), (w / 2 + 0.004, d / 2 + 0.004, h), 2.0), mats[0], angle=50); subsurf(l, 1); parent(root, l)
    return root

def _cubby_fit(o, lo, hi, clear=0.035):
    """shrink a bin's local box so it keeps `clear` from the shelf above and the cubby sides (world ray casts from its centre)"""
    top = o
    while top.parent: top = top.parent
    fam_ = [q for q in fam(top) if q.type == 'MESH']; was = [q.hide_viewport for q in fam_]
    for q in fam_: q.hide_viewport = True                                              # the old basket must not block its own rays
    bpy.context.view_layer.update()
    try: return _cubby_fit_rays(o, lo, hi, clear)
    finally:
        for q, h in zip(fam_, was): q.hide_viewport = h
        bpy.context.view_layer.update()

def _cubby_fit_rays(o, lo, hi, clear):
    deps = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene; mw = _mw(o)
    c = mw @ Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2] + 0.02)); lo, hi = np.array(lo, float), np.array(hi, float)
    for axis, sgn in ((2, 1), (0, 1), (0, -1), (1, 1), (1, -1)):
        dv = Vector([sgn if i == axis else 0 for i in range(3)]); dw = (mw.to_3x3() @ dv).normalized()
        hit, loc, *_ = sc.ray_cast(deps, c + dw * 0.005, dw, distance=0.6)
        if not hit: continue
        room = (loc - c).length - clear                                                # allowed half-extent / height from the centre
        if axis == 2: hi[2] = min(hi[2], lo[2] + 0.02 + room)
        else:
            mid = (lo[axis] + hi[axis]) / 2
            if sgn > 0: hi[axis] = min(hi[axis], mid + room)
            else: lo[axis] = max(lo[axis], mid - room)
    return lo, hi

def _lid_bm(lo, hi, n_plan):
    cx, cy = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2; ax, ay = (hi[0] - lo[0]) / 2, (hi[1] - lo[1]) / 2
    return slab_bm(outline_superellipse(ax, ay, n_plan, cx, cy, seg=64), lo[2], lo[2] + 0.022, 0.009, crown=0.006)

def _mw(o):
    """world matrix from the parent chain (hidden objects can carry a stale matrix_world after a reload)"""
    return (_mw(o.parent) @ o.matrix_parent_inverse @ o.matrix_basis) if o.parent else o.matrix_basis.copy()

def do_solidify(extra):
    """runs after do_swaps; also on a re-run (originals carry the SOLID_KEY tag and stay hidden)"""
    tops = {}
    for o in sorted(bpy.data.objects, key=lambda q: 'lid' in q.name):
        if o.type != 'MESH' or o.name.startswith(PFX): continue
        kind = o.get(SOLID_KEY)
        if kind is None:
            sw = next((d for d in LOG['material_swaps'] if d['object'] == o.name), None)
            if not sw: continue
            if sw['old'] == 'seat_cane' or sw['new'] == PFX + 'block print cotton madder-indigo':
                if len({p.material_index for p in o.data.polygons}) > 1: continue   # mixed mesh (e.g. the wallfix headboard): slot swap only
                if len(_islands(o.data)[0]) < 20: continue        # a plain panel, the swap is enough
                kind = 'panel_wood' if sw['new'] == M_WOOD_NAME() else 'panel_soft'
            elif sw['old'] in ('wicker_basket_01', 'wicker_basket_02'):
                kind = 'lid' if 'lid' in o.name else 'bin'
            else: continue
            o[SOLID_KEY] = kind; o[SOLID_KEY + '_mat'] = sw['new']
        mat = bpy.data.materials.get(o.get(SOLID_KEY + '_mat', '')) or extra['linen_bin']
        lo = np.array([min(v.co[i] for v in o.data.vertices) for i in range(3)]); hi = np.array([max(v.co[i] for v in o.data.vertices) for i in range(3)])
        if kind.startswith('panel'): bm = _solid_panels(o, mat, kind == 'panel_soft', cushion=(0.045 if (kind == 'panel_soft' and _room_name(o.name).startswith('Bedroom 1 – Armchair')) else 0.0)); why = 'modelled cane lattice -> solid ' + ('upholstered' if kind == 'panel_soft' else 'teak') + ' panel'
        elif kind == 'bin':
            lo, hi = _cubby_fit(o, lo, hi); bm = _bin_bm(lo, hi, 2.0 if 'basket_02' in o.name else 3.2); why = 'modelled wicker basket -> sewn indigo linen bin, 3.5 cm clear of its cubby'
        else:                                                  # review r2: no rigid lid on a soft bin -- the wicker lid is hidden, nothing replaces it
            o.hide_render = True
            try: o.hide_set(True)
            except Exception: pass
            LOG['notes'].append(f'hidden (kept in file): {o.name}: soft bins stay open, no rigid lid'); continue
            base = tops.get(o.parent.name if o.parent else None)
            if base is None: continue
            blo, bhi, bmw = base
            bm = _lid_bm((blo[0] - 0.004, blo[1] - 0.004, bhi[2]), (bhi[0] + 0.004, bhi[1] + 0.004, bhi[2]), 2.0)
            why = 'modelled wicker lid (propped at an angle) -> padded linen lid closed on its bin'
        n = mk_obj(PFX + o.name + ' solid', bm, [mat, m_simple('bin stitch indigo 26355a', '#26355A', 0.92, Specular_IOR_Level=0.0)] if kind == 'bin' else mat, angle=50)
        host = o
        while host.parent: host = host.parent
        n['v8_cane_host'] = host.name; n['v8_cane_kind'] = kind
        if kind == 'bin': tops[o.parent.name if o.parent else None] = (lo, hi, _mw(o))
        if kind in ('panel_soft', 'bin', 'lid'): subsurf(n, 1)
        n.matrix_world = (tops[o.parent.name if o.parent else None][2] if kind == 'lid' else _mw(o)).copy()
        if kind.startswith('panel'):                                 # moves with its chair (a later nudge sees it)
            mw = n.matrix_world.copy(); n.parent = host; n.matrix_parent_inverse = host.matrix_world.inverted(); n.matrix_world = mw
        o.hide_render = True
        try: o.hide_set(True)
        except Exception: pass
        LOG['created'].append(dict(name=n.name, why=why)); LOG['notes'].append(f'hidden (kept in file): {o.name} -> {n.name}')

def M_WOOD_NAME(): return PFX + 'walnut-teak satin'

NUDGE = [('Bedroom 1 – Armchair #84', 'Bedroom 1 – Nightstand', (0, -1, 0))]   # pre-existing clash: the armchair arm ran into the nightstand

def _clashes(objs, others, deps):
    bv = [_bvh_world(q, deps) for q in objs]
    for o in others:
        bo = _bvh_world(o, deps)
        if bo and any(b and b.overlap(bo) for b in bv): return o.name
    return None

def do_nudges():
    deps = bpy.context.evaluated_depsgraph_get()
    for rn, obst, d in NUDGE:
        r = next((q for q in roots() if q.name.startswith(rn)), None)
        if r is None: continue
        objs = [q for q in fam(r) if q.type == 'MESH' and not q.hide_render]; lo, hi = bounds(objs)
        near = [o for o in bpy.data.objects if o.type == 'MESH' and not o.hide_render and o not in objs and not o.name.startswith(('Floor', 'Walls'))
                and 'rug' not in o.name.lower() and bounds([o])[0] is not None
                and bounds([o])[0].x < hi.x + 0.6 and bounds([o])[1].x > lo.x - 0.6 and bounds([o])[0].y < hi.y + 0.6 and bounds([o])[1].y > lo.y - 0.6]
        start = r.location.copy(); step = 0.0
        while _clashes(objs, near, deps) and step < 0.6:
            step += 0.02; r.location = start + Vector(d) * step; bpy.context.view_layer.update(); deps = bpy.context.evaluated_depsgraph_get()
        if step:
            hit = _clashes(objs, near, deps)
            if hit: r.location = start; LOG['notes'].append(f'nudge {r.name}: still clashes with {hit}, left in place')
            else: LOG['moved'].append(dict(name=r.name, by_m=round(step, 2), dir=d, why=f'was intersecting {obst}'))

# ------------------------------------------------------------------------------------------------ review r2: lamps, pendants, headboard voids
LAMP_RE = re.compile(r'– Light$|^Lamp \d+$|lamp|sconce|pendant', re.I)

def do_master_balcony(M):
    """r7 review: the glass balustrade's chrome / stainless clamps and handrail -> Antique brass; the chair pad -> matte cotton (rough 0.85);
    the chair pulled 15 cm off the glass."""
    import re as _re
    brass = M['brass']; mrx = _re.compile(r'chrome|stainless|steel|alumin|metal|silver|nickel', _re.I); n = 0
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.name.startswith(PFX) or o.hide_render: continue
        r = o
        while r.parent: r = r.parent
        nm = (o.name + ' ' + r.name)
        if 'Master Balcony' not in nm and 'Master balcony' not in nm: continue
        for sl in o.material_slots:
            if sl.material and mrx.search(sl.material.name) and 'brass' not in sl.material.name.lower():
                old = sl.material.name; sl.link = 'OBJECT'; sl.material = brass; n += 1
                LOG['material_swaps'].append(dict(object=o.name, root=r.name, old=old, new=brass.name, why='r7: balustrade clamps / handrail -> antique brass'))
    pad = m_simple('matte cotton pad d9bd8c', '#D9BD8C', 0.85)
    ch = bpy.data.objects.get('Master Balcony – Chair #215')
    if ch:
        for o in fam(ch):
            for sl in getattr(o, 'material_slots', []):
                if sl.material and sl.material.name.startswith('seat_linen'): sl.link = 'OBJECT'; sl.material = pad
        sc = bpy.context.scene; deps = bpy.context.evaluated_depsgraph_get(); c = ch.matrix_world.translation.copy(); c.z = 0.5
        best = None
        for d in (Vector((1, 0, 0)), Vector((-1, 0, 0)), Vector((0, 1, 0)), Vector((0, -1, 0))):
            h = sc.ray_cast(deps, c, d, distance=1.5)
            if h[0] and 'glass' in (h[4].name + ' ' + ' '.join(s_.material.name for s_ in h[4].material_slots if s_.material)).lower():
                if best is None or (h[1] - c).length < best[0]: best = ((h[1] - c).length, d)
        if best:
            ch.location -= best[1] * 0.15; LOG['notes'].append(f'master balcony chair pulled 15 cm off the glass ({best[0]:.2f} m before)')
    LOG['notes'].append(f'master balcony: {n} metal slots -> antique brass, pad matte cotton r0.85')

def do_balcony_table():
    """r7 review: the brass drum side table (part of the joined 'West Balcony – Decor' mesh) stands in the slider walkway.  Its mesh islands
    are moved between each chair pair, against the planting, leaving >= 0.9 m from the slider face."""
    o = bpy.data.objects.get('West Balcony – Decor')
    if o is None or o.get('v8_cane_table_moved'): return
    me = o.data; M = o.matrix_world; Mi = M.inverted()
    bidx = {i for i, sl in enumerate(o.material_slots) if sl.material and 'brass' in sl.material.name.lower()}
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); seen = set(); moved = 0
    for v0 in bm.verts:
        if v0.index in seen: continue
        st = [v0]; isl = []; seen.add(v0.index)
        while st:
            v = st.pop(); isl.append(v)
            for e in v.link_edges:
                w = e.other_vert(v)
                if w.index not in seen: seen.add(w.index); st.append(w)
        fs = {f for v in isl for f in v.link_faces}
        if not fs or not all(f.material_index in bidx for f in fs): continue
        co = np.array([(M @ v.co)[:] for v in isl]); lo, hi = co.min(0), co.max(0); c = (lo + hi) / 2
        if not (-8.95 < c[0] < -8.1 and hi[2] < 0.7 and (hi[0] - lo[0]) < 0.6): continue
        for yc in (1.4275, -3.41):                                   # between each chair pair
            if abs(c[1] - yc) < 1.0:
                tgt = Vector((-7.94 - 0.90 - (hi[0] - lo[0]) / 2 - 0.01, yc, c[2]))
                d = Mi.to_3x3() @ (tgt - Vector(c))
                for v in isl: v.co += d
                moved += 1; LOG['notes'].append(f'balcony drum table island moved from ({c[0]:.2f},{c[1]:.2f}) to ({tgt.x:.2f},{tgt.y:.2f})')
                break
    if moved: bm.to_mesh(me); me.update(); o['v8_cane_table_moved'] = 1
    bm.free()

def do_armchair_133():
    """r7 review: family armchair #133 upholstery reads rani pink -> rust velvet #9C3D22 (object-level slot)."""
    r = next((q for q in bpy.data.objects if q.parent is None and '#133' in q.name and 'rmchair' in q.name), None)
    if r is None: return
    rust = m_velvet('rust', '#9C3D22'); n = 0
    for o in fam(r):
        for sl in getattr(o, 'material_slots', []):
            if sl.material and (sl.material.name.startswith('soft_velvet') or 'velvet' in sl.material.name.lower()) and not sl.material.name.startswith(PFX):
                old = sl.material.name; sl.link = 'OBJECT'; sl.material = rust; n += 1
                LOG['material_swaps'].append(dict(object=o.name, root=r.name, old=old, new=rust.name, why='r7: armchair #133 rani pink -> rust velvet #9C3D22'))
    LOG['notes'].append(f'armchair #133: {n} velvet slots -> rust #9C3D22')

def do_lamps():
    """review r2 HIGH: every ceiling-pendant, table / bedside-lamp and sconce POINT light runs on a 2700 K blackbody (STYLE.md: lamps 2700 K).
    Lights that already run on 2700 K are left alone; spots / washers (other packages' architectural lighting) are not touched."""
    n = 0
    for o in bpy.data.objects:
        if o.type != 'LIGHT' or o.data.type != 'POINT' or not LAMP_RE.search(o.name): continue
        L = o.data
        if getattr(L, 'use_temperature', False) and abs(getattr(L, 'temperature', 0) - 2700) < 1: continue
        if hasattr(L, 'use_temperature'): L.color = (1, 1, 1); L.use_temperature = True; L.temperature = 2700
        else: L.color = (1.0, 0.56, 0.24)
        n += 1; LOG['moved'].append(dict(name=o.name, what='lamp emitter -> 2700 K blackbody'))
    LOG['notes'].append(f'{n} lamp point lights set to 2700 K blackbody')

PENDANTS = {   # review r2: the dome stays in the living room only; every room gets its own khadi shade (max 2 of any piece)
    'Bedroom 1 – Ceiling pendant': ('drum', 0.22, 0.30),          # pleated khadi drum, 44 cm
    'Bedroom 2 – Ceiling pendant': ('taper', 0.18, 0.25),         # tapered pleated khadi shade, 36 cm base, 26 cm top
    'Bedroom 3 – Ceiling pendant': ('lantern', 0.14, 0.52),       # tall khadi lantern
    'Master Walk-in – cane pendant': ('globe', 0.15, 0.30),       # small paper globe (in the shipped chain v8_wallfix has replaced it: skipped)
}
PENDANT_ROOTS = tuple(PENDANTS)   # r3 ownership: the living dome belongs to v8_living (O, brass dome): v8_cane never touches it

def _wb(o):
    M = o.matrix_world; co = np.array([(M @ v.co)[:] for v in o.data.vertices]); return co.min(0), co.max(0)

def _circle(R, z, n, cx=0.0, cy=0.0): return [Vector((cx + R * math.cos(2 * math.pi * i / n), cy + R * math.sin(2 * math.pi * i / n), z)) for i in range(n)]

def _shade_bm(kind, R, H, ztop, cx, cy):
    """paper part and brass part (two bmeshes) of a khadi shade whose top is at ztop, axis at (cx, cy); returns (paper, brass, z_top_ring)"""
    paper = bmesh.new(); brass = bmesh.new()
    if kind in ('drum', 'taper'):                                       # r3: real accordion pleats, 2.5 cm pitch, 9 mm deep
        n = max(24, round(2 * math.pi * R / 0.025)); a = 0.009; rings = []; tp = 0.72 if kind == 'taper' else 1.0
        rad = lambda k: R * (tp + (1 - tp) * k / 6)                    # k = 0 at the top ring
        for k in range(7):
            z = ztop - H * k / 6; rk = rad(k)
            rings.append([Vector((cx + (rk + (a if i % 2 else 0.0)) * math.cos(math.pi * i / n), cy + (rk + (a if i % 2 else 0.0)) * math.sin(math.pi * i / n), z)) for i in range(2 * n)])
        ring_sweep(paper, rings, cap=False)
        for k, z in ((0, ztop), (6, ztop - H)): join_bm(brass, tube_bm(_circle(rad(k) + a / 2, z, 96, cx, cy), 0.0028, 8, closed=True))
        spokes = [Vector((cx + (rad(0) + a / 2) * math.cos(t), cy + (rad(0) + a / 2) * math.sin(t), ztop)) for t in (0.3, 0.3 + 2.094, 0.3 + 4.189)]
        hub = Vector((cx, cy, ztop + 0.0)); return paper, brass, spokes, hub
    if kind == 'lantern':
        z0 = ztop - H
        prof = [(R * 0.80, z0), (R * 0.93, z0 + 0.05), (R, z0 + 0.16), (R, z0 + 0.36), (R * 0.93, z0 + 0.47), (R * 0.78, ztop)]
        paper = lathe(prof, 64, uv=False)
        for i, (r_, z_) in enumerate(prof[1:-1]):                     # faint horizontal ribs of the lantern frame (brass wire)
            join_bm(brass, tube_bm(_circle(r_ + 0.0012, z_, 96), 0.0012, 6, closed=True))
        for r_, z_ in (prof[0], prof[-1]): join_bm(brass, tube_bm(_circle(r_ + 0.001, z_, 96), 0.0028, 8, closed=True))
        bmesh.ops.translate(paper, vec=(cx, cy, 0), verts=paper.verts); bmesh.ops.translate(brass, vec=(cx, cy, 0), verts=brass.verts)
        spokes = [Vector((cx + prof[-1][0] * math.cos(t), cy + prof[-1][0] * math.sin(t), ztop)) for t in (0.3, 0.3 + 2.094, 0.3 + 4.189)]
        return paper, brass, spokes, Vector((cx, cy, ztop))
    # globe: closed bottom, 10 cm opening at the top with a brass gallery
    zc = ztop - R * math.sin(math.radians(70)); prof = [(0.0, zc - R)] + [(R * math.cos(math.radians(t)), zc + R * math.sin(math.radians(t))) for t in range(-80, 71, 10)]
    paper = lathe(prof, 64, uv=False); bmesh.ops.translate(paper, vec=(cx, cy, 0), verts=paper.verts)
    rt = R * math.cos(math.radians(70)); join_bm(brass, tube_bm(_circle(rt + 0.001, ztop, 64, cx, cy), 0.0030, 8, closed=True))
    spokes = [Vector((cx + rt * math.cos(t), cy + rt * math.sin(t), ztop)) for t in (0.3, 0.3 + 2.094, 0.3 + 4.189)]
    return paper, brass, spokes, Vector((cx, cy, ztop))

def m_opal():
    """opal acrylic diffuser: warm white, strongly translucent, so no bulb core shows through any shade"""
    m, new = _new_mat(PFX + 'opal diffuser warm')
    if not new: return m
    nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; p = _P(m); out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    _set(p, Base_Color=(*lin('#F4EEE2'), 1), Roughness=0.5, Specular_IOR_Level=0.3)
    tr = N('ShaderNodeBsdfTranslucent'); tr.inputs['Color'].default_value = (*lin('#F6EBD6'), 1)
    mx = N('ShaderNodeMixShader'); mx.inputs['Fac'].default_value = 0.6; L(p.outputs['BSDF'], mx.inputs[1]); L(tr.outputs['BSDF'], mx.inputs[2])
    L(mx.outputs['Shader'], out.inputs['Surface']); return m

def m_bulb_capped():
    """the lamp core behind the diffuser: warm 2700 K-ish emission capped low so nothing clips to white"""
    m, new = _new_mat(PFX + 'bulb core 2700K capped')
    if new: _set(_P(m), Base_Color=(*lin('#F6E3C0'), 1), Emission_Color=(1.0, 0.60, 0.28, 1), Emission_Strength=1.2, Roughness=0.5)
    return m

def _disc(cx, cy, z, r, mat_index=0):
    bm = rod_bm((cx, cy, z + 0.0015), (cx, cy, z - 0.0015), r, r, seg=64, ease=0.001)
    for f in bm.faces: f.material_index = mat_index
    return bm

def do_pendants(M):
    brass = M['brass']; paper_m = m_paper(); opal = m_opal(); core = m_bulb_capped(); n_new = 0
    for rn in PENDANT_ROOTS:
        r = bpy.data.objects.get(rn)
        if r is None: continue
        kids = {o.name[len(rn):].strip(): o for o in r.children_recursive if o.type == 'MESH'}
        for k in ('canopy', 'cord'):                                  # antique brass on every fitting (no black)
            o = kids.get(k)
            if o:
                for sl in o.material_slots: sl.link = 'OBJECT'; sl.material = brass
                LOG['material_swaps'].append(dict(object=o.name, root=rn, old='Lamp black metal', new=brass.name, why='pendant canopy / stem -> antique brass'))
        bulb = kids.get('bulb')
        if bulb:                                                       # capped core (no white clipping)
            for sl in bulb.material_slots: sl.link = 'OBJECT'; sl.material = core
        if rn not in PENDANTS:                                         # living dome: opal diffuser disc across its open rim
            rim = kids.get('rim')
            if rim:
                lo, hi = _wb(rim); d = mk_obj(f'{PFX}{rn} opal diffuser', _disc((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2, (hi[0] - lo[0]) / 2 - 0.006), opal, angle=40)
                d.parent = r; d.matrix_parent_inverse = r.matrix_world.inverted()
                LOG['created'].append(dict(name=d.name, what='opal diffuser disc in the dome rim: no visible bulb core'))
            continue
        dome, rim, cord = kids.get('dome'), kids.get('rim'), kids.get('cord')
        if not (dome and bulb): continue
        kind, R, H = PENDANTS[rn]
        dlo, dhi = _wb(dome); blo, bhi = _wb(bulb); cx, cy = (dlo[0] + dhi[0]) / 2, (dlo[1] + dhi[1]) / 2
        zc_bulb = (blo[2] + bhi[2]) / 2; zcord = _wb(cord)[0][2] if cord else dhi[2]
        ztop = min(zcord - 0.012, zc_bulb + (0.07 if kind in ('drum', 'taper') else 0.09 if kind == 'lantern' else 0.12))
        if kind == 'globe': ztop = min(zcord - 0.01, zc_bulb + 0.10)
        pbm, bbm, spokes, hub = _shade_bm(kind, R, H, ztop, cx, cy)
        hub_z = zcord - 0.004                                          # fitter under the stem; three brass spokes out to the top ring
        join_bm(bbm, rod_bm((cx, cy, hub_z + 0.004), (cx, cy, min(hub_z - 0.035, zc_bulb + 0.035)), 0.013, 0.013, seg=24))
        for sp in spokes: join_bm(bbm, rod_bm(Vector((cx, cy, min(hub_z - 0.02, zc_bulb + 0.05))), sp, 0.0022, 0.0022, seg=8))
        for o in (dome, rim):
            if o is None: continue
            o.hide_render = True
            try: o.hide_set(True)
            except Exception: pass
        if kind in ('drum', 'taper'): join_bm(pbm, _disc(cx, cy, ztop - H + 0.004, R - 0.002, 1))           # opal diffuser across the open bottom
        elif kind == 'lantern': join_bm(pbm, _disc(cx, cy, ztop - H + 0.004, R * 0.80 - 0.002, 1))
        po = mk_obj(f'{PFX}{rn} {kind} khadi shade', pbm, [paper_m, opal], angle=35 if kind in ('drum', 'taper') else 60)
        bo = mk_obj(f'{PFX}{rn} {kind} brass fittings', bbm, brass, angle=40)
        for o in (po, bo):                                             # built in world space; parented to the pendant root keeping that
            o.parent = r; o.matrix_parent_inverse = r.matrix_world.inverted()
        n_new += 1
        LOG['created'].append(dict(name=po.name, replaces=dome.name, what=f'{kind} khadi shade {2 * R * 100:.0f} x {H * 100:.0f} cm, antique-brass rings, spider and fitter; dome hidden'))
    LOG['notes'].append(f'pendants: {n_new} new khadi shades, canopies + stems antique brass')

def do_dining_console():
    """coordinator r3: 'Dining – Console #41' (sideboard on the dining wall) reads grey-mauve: carcass + doors -> the shared old teak #7A4F2C, satin.
    Only its wood slots are swapped (object-level link); brass and shadow stay.  No cane on it."""
    r = bpy.data.objects.get('Dining – Console #41')
    if r is None: return
    teak = m_wood(PFX + 'old teak oiled satin', TEAK_OUT_HEX, rough=(0.36, 0.44), coat=0.15)
    for o in fam(r):
        if o.type != 'MESH': continue
        for sl in o.material_slots:
            if sl.material and re.search(r'wood|walnut|teak|veneer', sl.material.name, re.I):
                old = sl.material.name; sl.link = 'OBJECT'; sl.material = teak
                LOG['material_swaps'].append(dict(object=o.name, root=r.name, old=old, new=teak.name, why='dining sideboard -> shared old teak #7A4F2C satin'))

HB_NAME = 'v8_wallfix Master Bedroom – teak and cane headboard panel'

def do_headboard_fill():
    """review r2: black voids above the re-faced inset slots of the wallfix headboard.  Each block-print inset is carried up to the rail
    above it (raycast), flush with the inset face, so the slot reads closed.  Only runs when the v8_wallfix panel is in the file."""
    o = bpy.data.objects.get(HB_NAME); bp = bpy.data.materials.get(PFX + 'block print cotton madder-indigo')
    if o is None or bp is None: return
    idx = next((i for i, sl in enumerate(o.material_slots) if sl.material == bp), None)
    if idx is None: return
    M = o.matrix_world; N3 = M.to_3x3()
    bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
    sel = [f for f in bm.faces if f.material_index == idx]; seen = set(); groups = []
    for f in sel:                                                     # face islands of the inset slot
        if f.index in seen: continue
        st = [f]; g = []; seen.add(f.index)
        while st:
            x = st.pop(); g.append(x)
            for e in x.edges:
                for y in e.link_faces:
                    if y.material_index == idx and y.index not in seen: seen.add(y.index); st.append(y)
        groups.append(g)
    deps = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene; out = bmesh.new(); fil = bmesh.new(); n = 0; tops = []; rails = []; ax_ = 1; sgn_ = 1; face_ = 0.0
    for g in groups:
        pts = np.array([(M @ v.co)[:] for f in g for v in f.verts]); lo, hi = pts.min(0), pts.max(0)
        nrm = (N3 @ sum((f.normal for f in g), Vector())).normalized()
        ax = 0 if abs(nrm.x) > abs(nrm.y) else 1                       # the thin (wall-normal) axis
        if hi[2] - lo[2] < 0.05: continue
        face = (lo[ax] + hi[ax]) / 2; sgn = 1 if nrm[ax] > 0 else -1     # sgn points into the room
        c = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, hi[2] + 0.002)); c[ax] = face + sgn * 0.002
        hit = sc.ray_cast(deps, c, Vector((0, 0, 1)), distance=0.30)
        if not hit[0] or hit[1].z - hi[2] < 0.004: continue
        z1 = hit[1].z - 0.0008; size = [hi[0] - lo[0], hi[1] - lo[1], z1 - (hi[2] - 0.004)]; size[ax] = 0.004
        tops.append(hi); rails.append(z1); ax_, sgn_, face_ = ax, sgn, face
        ctr = [(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (z1 + hi[2] - 0.004) / 2]; ctr[ax] = face - sgn * 0.0021
        join_bm(out, rbox_bm(tuple(size), tuple(ctr), 0.0008, 1, axis=2)); n += 1
        fs = [hi[0] - lo[0] + 0.012, hi[1] - lo[1] + 0.012, 0.010]; fs[ax] = 0.012          # r3: 10 mm teak fillet tight under the rail
        fc = [(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, z1 - 0.005]; fc[ax] = face + sgn * 0.004
        join_bm(fil, rbox_bm(tuple(fs), tuple(fc), 0.0015, 2, axis=2))
    bm.free()
    if n:
        f = mk_obj(PFX + 'master headboard inset fill (block print)', out, bp, angle=30)
        f.parent = o; f.matrix_parent_inverse = o.matrix_world.inverted()
        tk = next((sl.material for sl in o.material_slots if sl.material and 'teak' in sl.material.name.lower()), None) or m_wood(PFX + 'old teak oiled satin', TEAK_OUT_HEX)
        ff = mk_obj(PFX + 'master headboard teak fillets', fil, tk, angle=30); ff.parent = o; ff.matrix_parent_inverse = o.matrix_world.inverted()
        LOG['created'].append(dict(name=ff.name, what=f'{n} x 10 mm teak fillets under the top rail (r3: no black slits)'))
        # r3b: the black slits are deep pockets in the panel's top band (inset tops -> rail).  Ray-cast a 1 cm grid from the room side and
        # fill every pocket deeper than 8 mm with teak, flush to the panel face.
        lo_all = np.array([(M @ v.co)[:] for v in o.data.vertices]).min(0); hi_all = np.array([(M @ v.co)[:] for v in o.data.vertices]).max(0)
        ztops = [g_[2] for g_ in tops]; zb0, zb1 = min(ztops) - 0.06, max(rails) + 0.002
        other = 1 - ax_; hits = {}
        bed = next((q for q in bpy.data.objects if q.name.startswith('Master Bedroom – King bed') and q.parent is None), None)
        if bed: sgn_ = 1 if bed.matrix_world.translation[ax_] > face_ else -1                 # the room side is where the bed is (inset normals may be flipped)
        zb1 += 0.03
        for i in range(int((hi_all[other] - lo_all[other]) / 0.01) + 1):
            for j in range(int((zb1 - zb0) / 0.01) + 1):
                q = [0.0, 0.0, zb0 + j * 0.01]; q[other] = lo_all[other] + i * 0.01; q[ax_] = face_ + sgn_ * 0.045
                d_ = [0.0, 0.0, 0.0]; d_[ax_] = -sgn_
                h = sc.ray_cast(deps, Vector(q), Vector(d_), distance=0.5)
                if h[0] and h[4] == o: hits[(i, j)] = h[1][ax_]
        LOG['notes'].append(f'headboard pocket scan: {len(hits)} hits, band z {zb0:.3f}-{zb1:.3f}, ax {ax_} sgn {sgn_} face {face_:.3f}' + (f', depth range {min(hits.values()):.3f}..{max(hits.values()):.3f}' if hits else ''))
        if hits:
            front = np.percentile(list(hits.values()), 90) if sgn_ > 0 else np.percentile(list(hits.values()), 10)
            pk = bmesh.new(); npk = 0
            for (i, j), v in hits.items():
                dep = (front - v) * sgn_
                if dep < 0.008 or (v - face_) * sgn_ < 0.004 or zb0 + j * 0.01 < max(ztops) - 0.002: continue   # pockets only: not the inset face, above the inset tops
                sz = [0.0105, 0.0105, 0.0105]; sz[ax_] = dep; c_ = [0.0, 0.0, zb0 + j * 0.01]; c_[other] = lo_all[other] + i * 0.01; c_[ax_] = front - sgn_ * dep / 2
                join_bm(pk, rbox_bm(tuple(sz), tuple(c_), 0.0, 1, axis=2)); npk += 1
            if npk:
                pko = mk_obj(PFX + 'master headboard pocket fill (teak)', pk, tk, angle=30); pko.parent = o; pko.matrix_parent_inverse = o.matrix_world.inverted()
                LOG['created'].append(dict(name=pko.name, what=f'{npk} 1 cm teak cells fill the dark pockets under the top rail flush to the panel face (r3)'))
        LOG['created'].append(dict(name=f.name, what=f'{n} block-print inset extensions up to the rail above (closes the black voids)'))

def apply(log=print):
    for k in LOG: LOG[k] = {} if k == 'fit' else []
    _clear_previous(); _PILLOW_EXTRA.clear()
    M = _mats(); extra = {}
    def step(fn, *a):                                             # defensive: one failing step is logged, never fails the whole chain
        try: return fn(*a)
        except Exception as e:
            import traceback; LOG['notes'].append(f'STEP FAILED {fn.__name__}: {e!r}'); log(f'v8_cane: {fn.__name__} failed: {e!r}'); traceback.print_exc()
    for fn in (do_dining, do_living, do_console): step(fn, M)
    step(do_balcony); extra = step(do_swaps, M) or extra; step(do_nudges)
    if extra: step(do_solidify, extra); step(do_nudges)        # again: the padded cushion is thicker than the lattice it replaces
    step(do_master_balcony, M); step(do_balcony_table); step(do_armchair_133); step(do_powder_towels); step(do_lamps); step(do_pendants, M); step(do_headboard_fill); step(do_dining_console)
    bpy.context.view_layer.update()
    bpy.context.scene['v8_cane_applied'] = True
    log(f'v8_cane: removed {len(LOG["removed"])}, created {len(LOG["created"])}, swaps {len(LOG["material_swaps"])}, kept cane {len(LOG["kept_cane"])}')
    return LOG


# ------------------------------------------------------------------------------------------------ checks
def _bvh_world(o, deps):
    oe = o.evaluated_get(deps); me = oe.to_mesh(); mw = o.matrix_world
    vs = [mw @ v.co for v in me.vertices]; ps = [tuple(p.vertices) for p in me.polygons]; oe.to_mesh_clear()
    return BVHTree.FromPolygons(vs, ps, epsilon=0.0) if ps else None

def check(log=print, tol=0.003):
    deps = bpy.context.evaluated_depsgraph_get(); res = dict(intersections=[], floating=[], legs_off_rug=[], ok=True)
    mine = [r for r in roots() if r.name.startswith(PFX)]
    rug, body = _rug_body()
    floorish = {o.name for o in bpy.data.objects if o.name.startswith('Floor')}
    rugish = {q.name for r in roots() if ('rug' in r.name.lower() or 'dhurrie' in r.name.lower()) for q in fam(r)}
    others = []
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.name.startswith(PFX) or o.hide_render or o.name in floorish or o.name in rugish: continue
        if o.name in ('Walls', 'Ceilings') or True:
            others.append(o)
    # broadphase per root
    cache = {}
    for r in mine:
        objs = [q for q in fam(r) if q.type == 'MESH']; lo, hi = bounds(objs)
        if lo is None: continue
        cand = []
        for o in others:
            a, b = bounds([o])
            if a is None or a.x > hi.x or b.x < lo.x or a.y > hi.y or b.y < lo.y or a.z > hi.z or b.z < lo.z: continue
            cand.append(o)
        for q in objs:
            bq = _bvh_world(q, deps)
            for o in cand:
                if o.name not in cache: cache[o.name] = _bvh_world(o, deps)
                bo = cache[o.name]
                if bo is None or bq is None: continue
                if 'Walls' == o.name and 'Console reeded' in q.name: continue
                hits = bq.overlap(bo)
                host = r.get('v8_cane_host')
                if hits and host and host in bpy.data.objects and o in fam(bpy.data.objects[host]):
                    continue                                   # a solid panel / bin seated in its own host's frame rebate, as the cane was
                if hits:
                    # the console re-face sits in the console's own rebate: ignore its own carcass
                    if 'Console' in q.name and 'Console' in o.name: continue
                    res['intersections'].append(f'{q.name} x {o.name} ({len(hits)} tri pairs)')
        # mine vs mine (different roots)
    roots_m = [(r, [q for q in fam(r) if q.type == 'MESH']) for r in mine]
    for i in range(len(roots_m)):
        for j in range(i + 1, len(roots_m)):
            (ra, oa), (rb, ob) = roots_m[i], roots_m[j]
            a0, a1 = bounds(oa); b0, b1 = bounds(ob)
            if a0 is None or b0 is None or a0.x > b1.x or b0.x > a1.x or a0.y > b1.y or b0.y > a1.y: continue
            for p in oa:
                for q in ob:
                    if _bvh_world(p, deps).overlap(_bvh_world(q, deps)): res['intersections'].append(f'{p.name} x {q.name}')
    # floating: lowest vertices of each root must rest on something within tol
    for r in mine:
        objs = [q for q in fam(r) if q.type == 'MESH']
        if 'Console' in r.name or str(r.get('v8_cane_kind', '')).startswith(('panel', 'lid')): continue   # carried by their host frame / bin
        lo, hi = bounds(objs); excl = {q.name for q in objs}
        low = []
        for q in objs:
            oe = q.evaluated_get(deps); me = oe.to_mesh(); mw = q.matrix_world
            low += [mw @ v.co for v in me.vertices if (mw @ v.co).z < lo.z + 0.0015]; oe.to_mesh_clear()
        # sample per foot cluster
        clusters = []
        for p in low:
            if not any((p.xy - c.xy).length < 0.05 for c in clusters): clusters.append(p)
        for c in clusters:
            hit = _ray_down(c.x, c.y, c.z + 0.02, excl, deps)
            gap = (c.z - hit[0]) if hit else 9
            if abs(gap) > tol: res['floating'].append(f'{r.name} foot at ({c.x:.2f},{c.y:.2f}) gap {gap * 1000:.1f} mm on {hit[1] if hit else None}')
    # dining chairs: all four feet on the rug, pushed in and pulled out by PULL
    if body is not None:
        bl, bh = bounds([body])
        for r in mine:
            if 'Dining chair' not in r.name: continue
            fw = r.matrix_world; fwd = (fw.to_3x3() @ Vector((0, -1, 0))).normalized()
            for f in ((-0.225, -0.222), (0.225, -0.222), (-0.212, 0.226), (0.212, 0.226)):
                for pull in (0.0, PULL):
                    w = fw @ Vector((f[0], f[1], 0)) - fwd * pull
                    m = min(w.x - bl.x, bh.x - w.x, w.y - bl.y, bh.y - w.y)
                    if m < 0.0: res['legs_off_rug'].append(f'{r.name} foot {f} pull {pull}: {m * 100:.1f} cm off')
                    res.setdefault('min_leg_margin_cm', {})[f'pull {pull}'] = round(min(res.get('min_leg_margin_cm', {}).get(f'pull {pull}', 99), m * 100), 1)
    res['ok'] = not (res['intersections'] or res['floating'] or res['legs_off_rug'])
    for k in ('intersections', 'floating', 'legs_off_rug'):
        for s in res[k][:40]: log(f'  {k}: {s}')
    log(f'v8_cane check: {len(res["intersections"])} intersections, {len(res["floating"])} floating, {len(res["legs_off_rug"])} legs off rug, margins {res.get("min_leg_margin_cm")}')
    LOG['check'] = res
    return res

def write_log(path=None):
    path = path or os.path.join(HERE, 'v8_cane.json')
    with open(path, 'w') as f: json.dump(LOG, f, indent=1, default=str)
    return path

if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    if len(a) >= 2:
        bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a[0]))
        apply(); check(); write_log()
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a[1]), compress=False)
        print('saved', a[1])
