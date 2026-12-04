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
KEEP = ('Master Bedroom – Nightstand', 'Master Bedroom – chik', 'West Balcony – Chair')   # the two places cane survives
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
        for f, i, k in faces:
            i1 = i + 1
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

def jacquard_image(N=1024, size_m=0.32):
    """cream chenille with ochre-gold motifs drawn in a broken black brush contour (the client chair's back fabric).
    Motifs 3-9 cm, flowing along the pad, ~16 % gold / ~10 % black, 3.5 mm vertical ribs. Seamless 32 cm repeat."""
    px_mm = size_m * 1000 / N
    blob = _band_noise(N, 2.6, 4.0, 11, (0.7, 1.4)); iso = _band_noise(N, 3.0, 4.0, 53, (0.7, 1.6))
    hair = _fft_noise(N, 1.8, 41, aniso=(6.0, 0.5)); fine = _fft_noise(N, 1.6, 37)
    e = blob + 0.02 * (hair - 0.5); t = np.quantile(e, 0.835)
    gy, gx = np.gradient(np.pad(e, 1, mode='wrap')); gm = np.hypot(gx, gy)[1:-1, 1:-1] + 1e-9
    d_mm = (e - t) / gm * px_mm                                   # signed distance to the motif edge in mm
    gold = d_mm > 0
    edge = (np.abs(d_mm) < 0.8 + 1.0 * hair) & (hair > 0.40)     # 2-4 mm broken black contour
    gy2, gx2 = np.gradient(np.pad(iso, 1, mode='wrap')); g2 = np.hypot(gx2, gy2)[1:-1, 1:-1] + 1e-9
    s4 = (iso * 4) % 1.0; dist2 = np.minimum(s4, 1 - s4) / 4 / g2 * px_mm
    stroke = gold & (d_mm > 4) & (dist2 < 0.7 + 0.8 * hair) & (hair > 0.5)   # a few inner veins
    black = edge | stroke
    fleck = (~gold) & (~black) & (fine > 0.90) & (d_mm > -8)
    ribs = 0.5 + 0.5 * np.sin(2 * np.pi * np.arange(N)[None, :] / (N * 0.0035 / size_m) + 6 * fine)
    cream = _hex01('#EEE7D6'); cream2 = _hex01('#DCD2BC'); ink = _hex01('#17130E'); og = _hex01('#B98A2E'); og2 = _hex01('#DDB862')
    rgb = cream * (1 - 0.13 * (1 - ribs[..., None])) + (cream2 - cream) * (0.5 * (hair[..., None] - 0.5))
    g = og + (og2 - og) * fine[..., None]
    rgb = np.where(gold[..., None], g * (0.86 + 0.14 * ribs[..., None]), rgb)
    rgb = np.where(black[..., None], ink * (0.8 + 0.4 * ribs[..., None]), rgb)
    rgb = np.where(fleck[..., None], ink * 1.4, rgb)
    return _img(PFX + 'jacquard cream-black-ochre 32cm', rgb.astype(np.float32), size_m)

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
    ground = _hex01('#E8DCC4'); madder = _hex01('#9B2F25'); indigo = _hex01('#22325A')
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
        rgb[(rc < 0.055) & (ink > 0.12)] = indigo
        rgb[(rc < 0.022)] = ground
        halo = (np.abs(r - 0.335) < 0.008) & (np.cos(24 * th) > 0.3)
        rgb[halo & (ink > 0.2)] = madder
        for k in range(4):                                           # leaf sprigs on the diagonals
            a_ = math.pi / 4 + k * math.pi / 2; lx, ly = cx + 0.43 * math.cos(a_) * 0.5, cy + 0.43 * math.sin(a_) * 0.5
            ddx, ddy, _, _ = at(lx, ly); u = ddx * math.cos(a_) + ddy * math.sin(a_); v = -ddx * math.sin(a_) + ddy * math.cos(a_)
            leaf = (u / 0.06) ** 2 + (v / 0.022) ** 2 < 1
            rgb[leaf & (ink > 0.15)] = indigo
    for cx, cy in ((0.75, 0.25), (0.25, 0.75)):
        _, _, r, _ = at(cx, cy); rgb[(r < 0.018) & (ink > 0.1)] = indigo
    rgb *= (0.93 + 0.1 * slub)[..., None]
    return _img(PFX + 'block print madder-indigo 15cm', rgb.astype(np.float32), size_m)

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

def m_wood():
    m, new = _new_mat(PFX + 'walnut-teak oiled')
    if not new: return m
    nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; p = _P(m)
    tc = N('ShaderNodeTexCoord'); mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (0.5556, 0.5556, 1)
    mp.inputs['Rotation'].default_value = (0, 0, math.pi / 2); L(tc.outputs['UV'], mp.inputs['Vector'])
    info = N('ShaderNodeObjectInfo')
    dif = bpy.data.images.get('walnut_veneer_diff_2k.jpg'); rgh = bpy.data.images.get('walnut_veneer_rough_2k.jpg'); nor = bpy.data.images.get('walnut_veneer_nor_gl_2k.jpg')
    if dif:
        t = N('ShaderNodeTexImage'); t.image = dif; L(mp.outputs['Vector'], t.inputs['Vector'])
        hsv = N('ShaderNodeHueSaturation'); hsv.inputs['Hue'].default_value = 0.49; hsv.inputs['Saturation'].default_value = 1.25
        L(t.outputs['Color'], hsv.inputs['Color'])
        mr = N('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 0.86; mr.inputs['To Max'].default_value = 1.04; L(info.outputs['Random'], mr.inputs['Value'])
        val = N('ShaderNodeMath'); val.operation = 'MULTIPLY'; L(mr.outputs['Result'], val.inputs[0]); val.inputs[1].default_value = 0.52
        L(val.outputs[0], hsv.inputs['Value']); L(hsv.outputs['Color'], p.inputs['Base Color'])
    else:
        w = N('ShaderNodeTexWave'); w.inputs['Scale'].default_value = 40; w.inputs['Distortion'].default_value = 6; L(tc.outputs['UV'], w.inputs['Vector'])
        r = N('ShaderNodeValToRGB'); r.color_ramp.elements[0].color = (*lin('#4a2c17'), 1); r.color_ramp.elements[1].color = (*lin('#7a4c2a'), 1)
        L(w.outputs['Fac'], r.inputs['Fac']); L(r.outputs['Color'], p.inputs['Base Color'])
    if rgh:
        t2 = N('ShaderNodeTexImage'); t2.image = rgh; t2.image.colorspace_settings.name = t2.image.colorspace_settings.name; L(mp.outputs['Vector'], t2.inputs['Vector'])
        ma = N('ShaderNodeMapRange'); ma.inputs['To Min'].default_value = 0.38; ma.inputs['To Max'].default_value = 0.62; L(t2.outputs['Color'], ma.inputs['Value']); L(ma.outputs['Result'], p.inputs['Roughness'])
    else: p.inputs['Roughness'].default_value = 0.5
    if nor:
        t3 = N('ShaderNodeTexImage'); t3.image = nor; L(mp.outputs['Vector'], t3.inputs['Vector'])
        nm = N('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 0.6; L(t3.outputs['Color'], nm.inputs['Color']); L(nm.outputs['Normal'], p.inputs['Normal'])
    _set(p, Coat_Weight=0.12, Coat_Roughness=0.35)
    return m

def m_boucle(key, hexcol):
    m, new = _new_mat(f'{PFX}boucle {key} {hexcol.lstrip("#").lower()}')
    if not new: return m
    nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; p = _P(m)
    tc = N('ShaderNodeTexCoord')
    vor = N('ShaderNodeTexVoronoi'); vor.feature = 'F1'; vor.inputs['Scale'].default_value = 260; vor.inputs['Randomness'].default_value = 0.9
    L(tc.outputs['Object'], vor.inputs['Vector'])
    vor2 = N('ShaderNodeTexVoronoi'); vor2.feature = 'SMOOTH_F1'; vor2.inputs['Scale'].default_value = 120; L(tc.outputs['Object'], vor2.inputs['Vector'])
    loops = N('ShaderNodeMath'); loops.operation = 'PINGPONG'; loops.inputs[1].default_value = 0.22; L(vor.outputs['Distance'], loops.inputs[0])
    mix = N('ShaderNodeMath'); mix.operation = 'MULTIPLY_ADD'; L(vor2.outputs['Distance'], mix.inputs[0]); mix.inputs[1].default_value = 0.6; L(loops.outputs[0], mix.inputs[2])
    bump = N('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.85; bump.inputs['Distance'].default_value = 0.0025
    L(mix.outputs[0], bump.inputs['Height']); L(bump.outputs['Normal'], p.inputs['Normal'])
    noi = N('ShaderNodeTexNoise'); noi.inputs['Scale'].default_value = 35; L(tc.outputs['Object'], noi.inputs['Vector'])
    base = Vector(lin(hexcol))
    ramp = N('ShaderNodeValToRGB'); e = ramp.color_ramp.elements
    e[0].position = 0.0; e[0].color = (*(base * 0.62), 1); e[1].position = 1.0; e[1].color = (*(base * 1.08), 1)
    mm = N('ShaderNodeMath'); mm.operation = 'MULTIPLY_ADD'; L(vor.outputs['Distance'], mm.inputs[0]); mm.inputs[1].default_value = 1.3; L(noi.outputs['Fac'], mm.inputs[2])
    cl = N('ShaderNodeMath'); cl.operation = 'MULTIPLY'; cl.use_clamp = True; L(mm.outputs[0], cl.inputs[0]); cl.inputs[1].default_value = 0.62
    L(cl.outputs[0], ramp.inputs['Fac']); L(ramp.outputs['Color'], p.inputs['Base Color'])
    _set(p, Roughness=0.93, Sheen_Weight=0.35, Sheen_Roughness=0.6, Specular_IOR_Level=0.3)
    if 'Sheen Tint' in p.inputs: p.inputs['Sheen Tint'].default_value = (*[min(1, c * 1.25 + 0.02) for c in base], 1)
    return m

def m_velvet(key, hexcol):
    m, new = _new_mat(f'{PFX}velvet {key} {hexcol.lstrip("#").lower()}')
    if not new: return m
    nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; p = _P(m)
    tc = N('ShaderNodeTexCoord'); base = Vector(lin(hexcol))
    noi = N('ShaderNodeTexNoise'); noi.inputs['Scale'].default_value = 9; noi.inputs['Detail'].default_value = 6; L(tc.outputs['Object'], noi.inputs['Vector'])
    ramp = N('ShaderNodeValToRGB'); e = ramp.color_ramp.elements
    e[0].position = 0.3; e[0].color = (*(base * 0.78), 1); e[1].position = 0.75; e[1].color = (*(base * 1.12), 1)
    L(noi.outputs['Fac'], ramp.inputs['Fac']); L(ramp.outputs['Color'], p.inputs['Base Color'])
    fine = N('ShaderNodeTexNoise'); fine.inputs['Scale'].default_value = 1400; L(tc.outputs['Object'], fine.inputs['Vector'])
    bump = N('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.12; bump.inputs['Distance'].default_value = 0.0004
    L(fine.outputs['Fac'], bump.inputs['Height']); L(bump.outputs['Normal'], p.inputs['Normal'])
    _set(p, Roughness=0.88, Sheen_Weight=0.85, Sheen_Roughness=0.42, Specular_IOR_Level=0.18)
    if 'Sheen Tint' in p.inputs: p.inputs['Sheen Tint'].default_value = (*[min(1, c * 1.5 + 0.04) for c in base], 1)
    return m

def m_image_fabric(name, img, size_m, rib_axis='X', rib_mm=3.5, sheen=0.5, rough=0.8, bump_img=0.25):
    m, new = _new_mat(name)
    if not new: return m
    nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; p = _P(m)
    tc = N('ShaderNodeTexCoord'); mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / size_m, 1 / size_m, 1)
    L(tc.outputs['UV'], mp.inputs['Vector'])
    t = N('ShaderNodeTexImage'); t.image = img; t.interpolation = 'Cubic'; L(mp.outputs['Vector'], t.inputs['Vector'])
    L(t.outputs['Color'], p.inputs['Base Color'])
    wave = N('ShaderNodeTexWave'); wave.wave_type = 'BANDS'; wave.bands_direction = rib_axis
    wave.inputs['Scale'].default_value = 0.31416 / (rib_mm / 1000)          # cycles bands: period = 2*pi / (20 * scale)
    wave.inputs['Distortion'].default_value = 1.5; wave.inputs['Detail'].default_value = 1.0
    L(tc.outputs['UV'], wave.inputs['Vector'])
    bw = N('ShaderNodeRGBToBW'); L(t.outputs['Color'], bw.inputs['Color'])
    add = N('ShaderNodeMath'); add.operation = 'MULTIPLY_ADD'; L(bw.outputs['Val'], add.inputs[0]); add.inputs[1].default_value = bump_img; L(wave.outputs['Fac'], add.inputs[2])
    bump = N('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.45; bump.inputs['Distance'].default_value = 0.0012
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

def m_linen(key, hexcol, scale=3.694):
    """woven linen using the scene's packed rough_linen maps (UV in metres), tinted; falls back to m_simple"""
    dif = bpy.data.images.get('rough_linen_diff_2k.jpg'); nor = bpy.data.images.get('rough_linen_nor_gl_2k.jpg'); rgh = bpy.data.images.get('rough_linen_rough_2k.jpg')
    if not dif: return m_simple(key, hexcol, 0.9, Sheen_Weight=0.25)
    m, new = _new_mat(f'{PFX}{key}')
    if not new: return m
    nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; p = _P(m)
    _set(p, Roughness=0.9, Sheen_Weight=0.25, Sheen_Roughness=0.6, Sheen_Tint=(*[min(1, c * 2.2) for c in lin(hexcol)], 1), Specular_IOR_Level=0.22)
    tc = N('ShaderNodeTexCoord'); mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (scale, scale, 1); L(tc.outputs['UV'], mp.inputs['Vector'])
    t = N('ShaderNodeTexImage'); t.image = dif; L(mp.outputs['Vector'], t.inputs['Vector'])
    bw = N('ShaderNodeRGBToBW'); L(t.outputs['Color'], bw.inputs['Color'])
    mr = N('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 0.72; mr.inputs['To Max'].default_value = 1.25; L(bw.outputs['Val'], mr.inputs['Value'])
    vm = N('ShaderNodeVectorMath'); vm.operation = 'SCALE'; vm.inputs[0].default_value = lin(hexcol)[:3]; L(mr.outputs['Result'], vm.inputs['Scale'])
    L(vm.outputs['Vector'], p.inputs['Base Color'])
    if nor:
        tn = N('ShaderNodeTexImage'); tn.image = nor; tn.image.colorspace_settings.name = 'Non-Color'; L(mp.outputs['Vector'], tn.inputs['Vector'])
        nm = N('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 1.4; L(tn.outputs['Color'], nm.inputs['Color']); L(nm.outputs['Normal'], p.inputs['Normal'])
    if rgh:
        tr = N('ShaderNodeTexImage'); tr.image = rgh; tr.image.colorspace_settings.name = 'Non-Color'; L(mp.outputs['Vector'], tr.inputs['Vector'])
        rr = N('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.82; rr.inputs['To Max'].default_value = 0.97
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
CH = dict(W=0.52, D=0.52, H=0.78, seat_top=0.465, seat_r=0.231, pad_w=0.45, pad_h=0.22)

def _pad_rings(Rc=(0.0, 0.0), Rm=0.24, L=0.48, t=0.072, h=0.22, zc=0.665, n_arc=64, n_prof=40, roll_t=0.17):
    """wrap-around back pad: a soft oval section (superellipse) swept along a plan arc (arc length L), elevation a stadium
    (round ends, radius h/2); towards each end the section swells forward into a near-round roll (the client chair's rolled ends),
    closing in a flat-ish disc with a 15 mm rounded rim.  returns (rings, piping_top_path, piping_bottom_path)"""
    ex = 2.6; prof = []
    for k in range(n_prof):
        a = 2 * math.pi * k / n_prof; c, s_ = math.cos(a), math.sin(a)
        prof.append((math.copysign(abs(c) ** (2 / ex), c), math.copysign(abs(s_) ** (2 / ex), s_)))
    rings, top, bot = [], [], []; hh0 = h / 2; half = L / 2; rim = 0.015
    for i in range(n_arc + 1):
        u = (i / n_arc) * 2 - 1; u = math.copysign(abs(u) ** 0.8, u)             # denser rings towards the ends
        s = u * half; de = half - abs(s)
        g = max(0.0, 1 - de / 0.10); g = g * g * (3 - 2 * g)                  # roll swell over the last 10 cm
        ta = t / 2 + (roll_t / 2 - t / 2) * g                                  # half thickness
        hb = hh0 * (1 - 0.10 * g)                                              # roll slightly lower than the pad crown
        if de < rim:
            q = 1 - de / rim; k = max(math.sqrt(max(0.0, 1 - q * q)), 0.05); ta2, hb2 = ta * (0.75 + 0.25 * k), hb * (0.75 + 0.25 * k)
            ta2 *= k ** 0.35; hb2 *= k ** 0.35; ta, hb = ta2, hb2
        th = s / Rm
        ctr = Vector((Rc[0] + Rm * math.sin(th), Rc[1] + Rm * math.cos(th), zc - 0.01 * g)); A = Vector((math.sin(th), math.cos(th), 0))
        shift = -(ta - t / 2) * 0.85                                           # the roll swells towards the sitter
        rings.append([ctr + A * (a * ta + shift) + Vector((0, 0, b * hb)) for a, b in prof])
        top.append(ctr + A * shift + Vector((0, 0, hb))); bot.append(ctr + A * shift + Vector((0, 0, -hb)))
    return rings, top, bot

def build_dining_chair_master(mats):
    """builds one chair at the origin (front -Y), returns dict of part objects (unparented)"""
    wood, jac, brass = mats['wood'], mats['jacquard'], mats['brass']
    parts = {}
    # --- legs + rear posts (round, tapered, splayed)
    bm = bmesh.new()
    for sx in (-1, 1):
        join_bm(bm, rod_bm((sx * 0.225, -0.222, 0.0), (sx * 0.183, -0.163, 0.392), 0.0115, 0.0165))           # front leg
        join_bm(bm, rod_bm((sx * 0.212, 0.226, 0.0), (sx * 0.185, 0.163, 0.392), 0.0115, 0.0165))             # rear leg
        join_bm(bm, rod_bm((sx * 0.185, 0.163, 0.385), (sx * 0.168, 0.212, 0.650), 0.0160, 0.0135))           # rear post (back-raked)
    # apron: slim frame (front, back, sides) + seat board
    join_bm(bm, rbox_bm((0.335, 0.020, 0.040), (0, -0.163, 0.367), 0.004, 2, axis=0))
    join_bm(bm, rbox_bm((0.335, 0.020, 0.040), (0, 0.163, 0.367), 0.004, 2, axis=0))
    for sx in (-1, 1): join_bm(bm, rbox_bm((0.020, 0.300, 0.040), (sx * 0.184, 0, 0.367), 0.004, 2, axis=1))
    join_bm(bm, rbox_bm((0.40, 0.36, 0.014), (0, 0, 0.394), 0.003, 2, axis=0))
    parts['frame'] = mk_obj(PFX + 'dining chair frame', bm, wood, angle=50)
    # --- back pad (jacquard, UV in metres)
    rings, top, bot = _pad_rings()
    bm = bmesh.new(); ring_sweep(bm, rings, cap=True, uv='len')
    pad = mk_obj(PFX + 'dining chair back pad', bm, jac, angle=60); subsurf(pad, 1); parts['pad'] = pad
    # self piping along the top and bottom seams of the pad
    bm = bmesh.new()
    for path in (top, bot): ring_sweep(bm, tube_rings(path[9:-9], 0.0030, 8), cap=True)
    parts['pad_piping'] = mk_obj(PFX + 'dining chair back pad piping', bm, jac, angle=60)
    # --- seat: round boucle cushion (46 cm) with piping on its edge
    r = CH['seat_r']; z0 = 0.401; z1 = CH['seat_top']; cy = -0.015
    prof = [(0, z0), (0.10, z0), (0.19, z0 + 0.001), (r - 0.012, z0 + 0.004), (r - 0.004, z0 + 0.012), (r, z0 + 0.026), (r - 0.001, z0 + 0.036),
            (r - 0.006, z0 + 0.050), (r - 0.016, z1 - 0.006), (r - 0.035, z1 - 0.002), (0.15, z1 - 0.0005), (0.07, z1), (0, z1)]
    bm = lathe(prof, 64, uv=False); bmesh.ops.translate(bm, vec=(0, cy, 0), verts=bm.verts)
    parts['seat'] = mk_obj(PFX + 'dining chair seat', bm, mats['seat_default'], angle=70)
    path = [Vector((r * math.cos(2 * math.pi * i / 72), cy + r * math.sin(2 * math.pi * i / 72), z0 + 0.026)) for i in range(72)]
    parts['seat_piping'] = mk_obj(PFX + 'dining chair seat piping', tube_bm(path, 0.0038, 8, closed=True), mats['seat_default'], angle=70)
    # --- antique brass ferrules on the leg feet (small, real-chair detail)
    bm = bmesh.new()
    for p0, p1 in [((sx * 0.225, -0.222, 0.0), (sx * 0.183, -0.163, 0.392)) for sx in (-1, 1)] + [((sx * 0.212, 0.226, 0.0), (sx * 0.185, 0.163, 0.392)) for sx in (-1, 1)]:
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
    return root


# ------------------------------------------------------------------------------------------------ 2. living lounge chair (petrol velvet barrel)
def build_lounge_master(mats):
    vel, wood, ikat = mats['velvet'], mats['wood'], mats['ikat']
    parts = {}
    C = Vector((0, 0.02, 0)); Rm = 0.345; tq = 0.055; zb = 0.24; th_max = math.radians(122)
    n_th = 220; nchan = 11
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
        bul = 0.022 * (math.sin(math.pi * rel) ** 0.3) if inside else 0.0       # fluted channels, inside and out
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
    parts['base'] = mk_obj(PFX + 'lounge chair base', slab_bm(base, 0.085, 0.31, 0.03), vel, angle=70)
    O = [Vector((x, y, 0)) for x, y in base]; Cb = sum(O, Vector()) / len(O)       # rust welt round the base's lower edge
    path = [Cb + (p - Cb) * (1 - 0.006 / 0.4) + Vector((0, 0, 0.115)) for p in O]
    parts['base_piping'] = mk_obj(PFX + 'lounge chair base welt', tube_bm(path, 0.0055, 8, closed=True), mats['piping'], angle=70)
    cush = outline_superellipse(0.285, 0.325, 2.7, 0, -0.045, 72)
    parts['cushion'] = mk_obj(PFX + 'lounge chair seat cushion', slab_bm(cush, 0.305, 0.445, 0.04, crown=0.014), vel, angle=70)
    O = [Vector((x, y, 0)) for x, y in cush]; Cc = sum(O, Vector()) / len(O)
    path = [Cc + (p - Cc) * 1.0 + Vector((0, 0, 0.445 - 0.04 + 0.0)) for p in O]
    parts['cushion_piping'] = mk_obj(PFX + 'lounge chair seat piping', tube_bm(path, 0.0052, 8, closed=True), mats['piping'], angle=70)
    # turned teak feet
    bm = bmesh.new()
    fprof = [(0, 0), (0.024, 0), (0.026, 0.004), (0.028, 0.02), (0.033, 0.045), (0.036, 0.07), (0.035, 0.088), (0.030, 0.092), (0.030, 0.10), (0, 0.10)]
    for fx, fy in ((-0.25, -0.25), (0.25, -0.25), (-0.25, 0.27), (0.25, 0.27)):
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
                jacquard=m_image_fabric(PFX + 'jacquard chenille cream-black-ochre', jimg, 0.32, rib_axis='X', rib_mm=3.5, sheen=0.55, rough=0.78),
                ikat=m_image_fabric(PFX + 'ikat cotton rust-mustard', iimg, 0.18, rib_axis='Y', rib_mm=1.2, sheen=0.2, rough=0.85, bump_img=0.1),
                velvet=m_velvet('petrol', VELVET_LOUNGE), piping=m_velvet('rust piping', PIPING_LOUNGE),
                seat=dict((k, m_boucle(k, v)) for k, v in SEAT.items()))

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
    else:
        rug_top = 0.0; LOG['notes'].append('no dining rug found')
    # seat plan
    side_len, end_len = (L, W) if long_y else (W, L)
    n_side = max(1, int(side_len // 0.70)); n_end = 1 if end_len >= 0.60 else 0
    master = build_dining_chair_master(dict(wood=M['wood'], jacquard=M['jacquard'], brass=M['brass'], seat_default=M['seat']['teal']))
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

def do_living(M):
    slots = _lounge_slots()
    if not slots: LOG['notes'].append('no cane lounge chairs found in the living room'); return
    master = build_lounge_master(dict(velvet=M['velvet'], wood=M['wood'], ikat=M['ikat'], piping=M['piping']))
    deps = bpy.context.evaluated_depsgraph_get()
    for i, (c, rz, old) in enumerate(sorted(slots, key=lambda s: -s[0].y)):
        name = f'{PFX}Lounge chair {"AB"[i % 2]} (petrol velvet barrel)'
        root = new_root(name, (c.x, c.y, 0), rz)
        for k, o in master.items():
            cpy = o.copy(); cpy.name = f'{name} {k}'; coll().objects.link(cpy); parent(root, cpy)
        bpy.context.view_layer.update()
        # feet: find the surface under each foot (floor or the jute rug) and seat the chair on it (tilting by the rug thickness if it straddles)
        feet = [Vector(p) for p in ((-0.25, -0.25, 0), (0.25, -0.25, 0), (-0.25, 0.27, 0), (0.25, 0.27, 0))]
        excl = {q.name for q in fam(root)}
        zs = []
        for f in feet:
            w = root.matrix_world @ f; hit = _ray_down(w.x, w.y, 0.3, excl, deps); zs.append(hit[0] if hit else 0.0)
        zf = (zs[0] + zs[1]) / 2; zb = (zs[2] + zs[3]) / 2; zl = (zs[0] + zs[2]) / 2; zr = (zs[1] + zs[3]) / 2
        pitch = math.atan2(zb - zf, 0.52); roll = math.atan2(zr - zl, 0.50)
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
                path = [Vector((a0 + 0.002, face + front.y * 0.0035, z0 + 0.002)), Vector((a1 - 0.002, face + front.y * 0.0035, z0 + 0.002)),
                        Vector((a1 - 0.002, face + front.y * 0.0035, z1 - 0.002)), Vector((a0 + 0.002, face + front.y * 0.0035, z1 - 0.002))]
                dense = []
                for i in range(4):
                    p, q = path[i], path[(i + 1) % 4]
                    for t in range(12): dense.append(p.lerp(q, t / 12))
                join_bm(bb, tube_bm(dense, 0.0022, 8, closed=True))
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
    ('Bedroom 1 – Armchair', 'bed1', 'linen_cream', 'cane panel -> cream boucle-linen panel (nursery: soft cream glider family)'),
    ('Bedroom 1 – Bed', 'bed1', 'linen_sage', 'cane-webbing headboard panel -> upholstered sage linen'),
    ('Bedroom 3 – Bed', 'bed3', 'linen_terracotta', 'cane-webbing headboard panel -> upholstered terracotta linen'),
    ('Master Balcony – Chair', 'master balcony', 'wood', 'cane seat/back -> solid oiled teak slats look'),
    ('Master Walk-in – basket', 'walk-in', 'linen_bin', 'wicker baskets -> sewn indigo linen bins'),
    ('Powder Room – marble vanity', 'powder', 'terracotta', 'seagrass basket -> unglazed terracotta pot'),
    ('', 'any pendant / unit', 'paper', 'cane lamp weave -> khadi paper shade, cane rim -> antique brass'),
]

def do_swaps(M):
    extra = dict(wood=M['wood'], velvet_rust=m_velvet('rust', '#9C3D22'), linen_cream=m_boucle('cream', '#E9E1D3'),
                 linen_sage=m_simple('linen sage 9caf94', '#9CAF94', 0.85, Sheen_Weight=0.3), linen_terracotta=m_simple('linen terracotta b4622d', '#B4622D', 0.85, Sheen_Weight=0.3),
                 linen_bin=m_linen('linen bin indigo 33466b', '#33466B'), terracotta=m_simple('unglazed terracotta b5603a', '#B5603A', 0.92),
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

def _solid_panels(o, mat, upholstered):
    me = o.data; isl, co = _islands(me); bm = bmesh.new()
    for c, ax, he in _panel_frames(co, isl):
        t = min(max(he[2], 0.006), 0.016) if upholstered else min(max(he[2], 0.005), 0.010)   # half thickness
        sx, sy = he[0] - 0.004, he[1] - 0.004                                                # 4 mm inside the rim rails
        b = rbox_bm((2 * sx, 2 * sy, 2 * t), (0, 0, 0), bevel=(0.009 if upholstered else 0.003), segs=(4 if upholstered else 2), axis=1)
        R = Matrix([list(ax[0]), list(ax[1]), list(ax[2])]).transposed().to_4x4(); R.translation = Vector(c)
        bmesh.ops.transform(b, matrix=R, verts=b.verts); join_bm(bm, b)
    return bm

def _bin_bm(lo, hi, n_plan, lidded=False):
    """sewn linen storage bin filling the old basket's bbox: soft superellipse plan, 6 mm wall, rolled 14 mm rim, slight taper"""
    cx, cy = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2; ax, ay = (hi[0] - lo[0]) / 2, (hi[1] - lo[1]) / 2; z0, z1 = lo[2], hi[2]
    def ring(sx, sy, z): return [Vector((x, y, z)) for x, y in outline_superellipse(sx, sy, n_plan, cx, cy, seg=64)]
    w, rr = 0.006, 0.007; tap = 0.94
    rings = [ring(ax * tap - 0.010, ay * tap - 0.010, z0), ring(ax * tap - 0.002, ay * tap - 0.002, z0 + 0.003), ring(ax * tap, ay * tap, z0 + 0.010)]
    for k in range(1, 4): f = k / 4; rings.append(ring(ax * (tap + (1 - tap) * f), ay * (tap + (1 - tap) * f), z0 + 0.010 + (z1 - 2 * rr - z0 - 0.010) * f))
    for k in range(7):                                   # rolled rim, outside -> over -> inside
        ph = -math.pi / 2 + math.pi * k / 6; r_ = rr * math.cos(ph)
        rings.append(ring(ax - rr + r_, ay - rr + r_, z1 - rr + rr * math.sin(ph)))
    rings.append(ring(ax * tap - w - rr, ay * tap - w - rr, z1 - 3 * rr))
    rings.append(ring(ax * tap - w - 0.004, ay * tap - w - 0.004, z0 + w + 0.004)); rings.append(ring(ax * tap - w - 0.02, ay * tap - w - 0.02, z0 + w))
    bm = bmesh.new(); ring_sweep(bm, rings, cap=True, uv='len'); return bm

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
        if kind.startswith('panel'): bm = _solid_panels(o, mat, kind == 'panel_soft'); why = 'modelled cane lattice -> solid ' + ('upholstered' if kind == 'panel_soft' else 'teak') + ' panel'
        elif kind == 'bin': bm = _bin_bm(lo, hi, 2.0 if 'basket_02' in o.name else 3.2); why = 'modelled wicker basket -> sewn linen bin'
        else:
            base = tops.get(o.parent.name if o.parent else None)
            if base is None: continue                          # a lid without its bin: leave it hidden-free (material swap only)
            blo, bhi, bmw = base
            bm = _lid_bm((blo[0] - 0.004, blo[1] - 0.004, bhi[2]), (bhi[0] + 0.004, bhi[1] + 0.004, bhi[2]), 2.0)
            why = 'modelled wicker lid (propped at an angle) -> padded linen lid closed on its bin'
        n = mk_obj(PFX + o.name + ' solid', bm, mat, angle=50)
        host = o
        while host.parent: host = host.parent
        n['v8_cane_host'] = host.name; n['v8_cane_kind'] = kind
        if kind == 'bin': tops[o.parent.name if o.parent else None] = (lo, hi, _mw(o))
        if kind in ('panel_soft', 'bin', 'lid'): subsurf(n, 1)
        n.matrix_world = (tops[o.parent.name if o.parent else None][2] if kind == 'lid' else _mw(o)).copy()
        o.hide_render = True
        try: o.hide_set(True)
        except Exception: pass
        LOG['created'].append(dict(name=n.name, why=why)); LOG['notes'].append(f'hidden (kept in file): {o.name} -> {n.name}')

def M_WOOD_NAME(): return PFX + 'walnut-teak oiled'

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

def apply(log=print):
    for k in LOG: LOG[k] = {} if k == 'fit' else []
    _clear_previous(); _PILLOW_EXTRA.clear()
    M = _mats()
    do_dining(M); do_living(M); do_console(M); extra = do_swaps(M); do_nudges(); do_solidify(extra)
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
