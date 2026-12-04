"""v8 DININGWALL: the dining room's west wall, rebuilt as one hand-finished terracotta clay-limewash wall with a single tall arched niche.

Client / audit #28: "the tropical palm wallpaper in the dining room stops abruptly". Audit #39: the end armchairs' arms run ~9.5 cm into the
table footprint.

Design (why this idea): the v7 scene already speaks in soft plaster arches (the kitchen arch on the north side of this room, the passage arch
at its south-west corner). A warm terracotta clay limewash (DESIGN.md: limewash / textured plaster; Dining palette = deep palm green +
terracotta) carried wall-to-wall, floor to the timber wall plate, with ONE tall round-headed niche cut into the wall, ties the wall into those
arches instead of adding a new motif. The niche is lined in deep palm-green lime (keeps the room's green now the palm paper is gone), holds two
antique brass vessels on a teak shelf and is lit softly from inside. Battens were rejected (teak wall + teak mandir + walnut console + teak
beams = brown on brown, the mandir would vanish); a jali was rejected (DESIGN.md bans jali screens in the open living/dining/family space and
a wall jali needs depth this 10 cm wall does not have).
Composition along the wall (south -> north): mandir | console + round mirror + lamps | niche | powder-room door. The niche sill is level with
the console top (0.90) and its crown with the door head (2.10), so the three pieces share datum lines and the niche balances the mandir.

What apply() does (on whatever blend is open; idempotent via scene['v8_diningwall_applied']):
  1. deletes every face with a palm wallpaper material inside the dining room (the 25 mm 'Wallpaper palm_dark' slab inside 'Walls'), the
     dining-side plaster faces of 'Walls' on the west wall line (x -3.469) between the south end and the kitchen arch / room edge (incl. the
     cream slivers y 3.067..3.199 and the head over the powder-room door) and the wall-internal end caps inside the new finish;
  2. builds 'v8_diningwall wall finish': a solid plaster skin whose dining face is x -3.444 (the old wallpaper face, so the mirror, console,
     mandir and the ceiling plate keep their relationship to the wall), running from the passage-arch pier (v7) / wall end (v5) to the
     powder-room door lining, over the door head to the kitchen-arch face (v7) / room edge (v5), floor to the underside of whatever timber
     ceiling member sits against the wall (v7 wall plate / ledger at z 2.727) or the ceiling (2.90). Limewash: 40-60 cm clouds +-8 %,
     vertical brush streaks +-3 %, 0.2 mm relief, roughness 0.85-0.95. The niche (0.46 x 1.20, round head, 12 cm deep, sill 0.90 = console
     top, crown 2.10 = door head, centred between the console/lamp end and the door architrave) has 18 mm rounded arrises;
  3. gives the dining face of the v7 'Passage arch wall' pier the same clay finish so it turns the corner at the arch arris;
  4. teak architrave on the dining side of the powder-room door, standing on 24 mm plinth blocks; 100 x 18 old-teak skirting (2.5 mm top
     bevel, mitred corners) on the west wall, returned round the passage-arch pier and along both kitchen-arch piers with returns on the
     arch jambs (a run is skipped where a 'v8_skirting' object already covers it);
  5. niche: 30 mm teak shelf with a 15 mm lip hiding a 2700 K strip, a second strip recessed in the vault head; an antique-brass lota
     (squat, rolled lip) and a small unglazed clay diya below, a tall long-necked surahi above ('Antique brass': browner, AO-oxidised);
  6. dining set: #39 end armchairs slid out (arms 2 cm clear of the top); the bench pushed in under the table edge (walkway to the console
     front 0.91 m); the dhurrie scaled uniformly so every leg stands on it and thinned to 8 mm; table, bench, chairs and table-top pieces
     lifted onto its surface;
  7. the powder-room door leaf (teak, brass lever) set 30 deg ajar (apply(door_ajar=False) leaves it fully open - the walkthrough route
     passes through this door).

    python3 v8_diningwall.py <in.blend> <out.blend>
    import v8_diningwall; v8_diningwall.apply(log=print)      # returns a report dict
"""
import bpy, bmesh, math, os, sys, json
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

PFX = 'v8_diningwall '
DX0, DY0, DX1, DY1 = -3.47, -0.41, 1.03, 4.02            # tour/rooms.json 'Dining'
XW = -3.469                                              # dining face of the structural west wall
XF = -3.444                                              # new finished face (= old wallpaper face)
XB = -3.5685                                             # back of the skin (0.5 mm in front of the Bedroom-1 face x -3.569)
DOOR_Y0, DOOR_Y1, DOOR_H = 3.199, 3.943, 2.10            # powder-room door opening in the west wall
LIN_IN_S, LIN_IN_N, LIN_HEAD = 3.220, 3.920, 2.060       # inner faces of the door lining
CEIL = 2.90
NICHE_W, NICHE_SILL, NICHE_CROWN, NICHE_BACK = 0.46, 0.90, 2.10, -3.5645   # back 4.5 mm in front of the Bedroom-1 face: 12 cm deep
ARR = 0.018                                              # rounded arris on the niche opening
ARCH_W, ARCH_T, ARCH_REVEAL = 0.075, 0.020, 0.005        # architrave width / thickness / reveal on the lining
PB_T, PB_H, PB_X = 0.024, 0.165, 0.004                   # plinth blocks: thickness (> skirting 18 mm), height, overhang each side
SK_H, SK_T, SK_BEV = 0.100, 0.018, 0.0025                # skirting 100 x 18, top bevel
SHELF_Z, SHELF_T, LIP_H = 1.40, 0.030, 0.015
WARM = (1.0, 0.70, 0.43)                                 # ~2700 K
LOG = print
REPORT = {'removed': [], 'moved': [], 'created': [], 'modified': [], 'notes': []}


# ------------------------------------------------------------------------------------------------ helpers
def _lin(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c) + (1.0,)


def _bounds(objs):
    lo = Vector((1e9, 1e9, 1e9)); hi = -lo
    for o in objs:
        for c in o.bound_box:
            p = o.matrix_world @ Vector(c); lo = Vector(map(min, lo, p)); hi = Vector(map(max, hi, p))
    return lo, hi


def _family(o):
    out = [o]
    for c in o.children: out += _family(c)
    return out


def _coll():
    c = bpy.data.collections.get('v8_diningwall')
    if not c: c = bpy.data.collections.new('v8_diningwall'); bpy.context.scene.collection.children.link(c)
    return c


def _new_obj(name, bm, mats):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    o = bpy.data.objects.new(name, me); _coll().objects.link(o)
    REPORT['created'].append(name)
    return o


def _box_bm(x0, x1, y0, y1, z0, z1, bm=None, mi=0):
    bm = bm or bmesh.new()
    r = bmesh.ops.create_cube(bm, size=1.0); vs = r['verts']
    bmesh.ops.scale(bm, vec=(x1 - x0, y1 - y0, z1 - z0), verts=vs)
    bmesh.ops.translate(bm, vec=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), verts=vs)
    for f in {f for v in vs for f in v.link_faces}: f.material_index = mi
    return bm


def _bevel_box(name, x0, x1, y0, y1, z0, z1, m, off=0.003):
    bm = _box_bm(x0, x1, y0, y1, z0, z1)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=off, segments=2, profile=0.5, affect='EDGES', clamp_overlap=True)
    _box_uv(bm)
    o = _new_obj(name, bm, [m])
    for p in o.data.polygons: p.use_smooth = True
    _tone(o, 0.95)
    return o


def _tone(o, v):
    """the scene's timber materials ('Door teak' ...) multiply base colour by a per-corner 'tone' attribute: missing = black"""
    a = o.data.color_attributes.get('tone') or o.data.color_attributes.new('tone', 'FLOAT_COLOR', 'CORNER')
    for d in a.data: d.color = (v, v, v, 1.0)


def _box_uv(bm, s=1.0):
    """box-projected UVs in metres (the textured timber materials read UVs; long axis of each face along U so the grain runs lengthwise)"""
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal; ax = max(range(3), key=lambda i: abs(n[i])); a, b = [i for i in range(3) if i != ax]
        cs = [l.vert.co for l in f.loops]
        if (max(c[a] for c in cs) - min(c[a] for c in cs)) < (max(c[b] for c in cs) - min(c[b] for c in cs)): a, b = b, a
        for l in f.loops: l[uv].uv = (l.vert.co[a] * s, l.vert.co[b] * s)


def _lathe(name, prof, m, seg=48):
    """solid of revolution about local z from a (r, z) profile running bottom-centre -> top-centre"""
    bm = bmesh.new(); rings = []
    for r, z in prof:
        if r < 1e-6: rings.append([bm.verts.new((0, 0, z))]); continue
        rings.append([bm.verts.new((r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg), z)) for i in range(seg)])
    for a, b in zip(rings, rings[1:]):
        if len(a) == 1 and len(b) == 1: continue
        if len(a) == 1:
            for i in range(seg): bm.faces.new((a[0], b[i], b[(i + 1) % seg]))
        elif len(b) == 1:
            for i in range(seg): bm.faces.new((a[i], a[(i + 1) % seg], b[0]))
        else:
            for i in range(seg): bm.faces.new((a[i], a[(i + 1) % seg], b[(i + 1) % seg], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = _new_obj(name, bm, [m])
    for p in o.data.polygons: p.use_smooth = True
    return o


# ------------------------------------------------------------------------------------------------ materials
def _limewash(name, base, scale=1.0):
    """hand-applied lime: 40-60 cm clouds (+-8 % value), fine vertical brush streaks (+-3 %), mineral grain, 0.2 mm relief,
    roughness 0.85-0.95. World-space coordinates: seamless across the skin, the pier and the niche"""
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links
    for n in list(N): N.remove(n)
    out = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    geo = N.new('ShaderNodeNewGeometry')
    def noise(sc_xyz, scale, detail, rough, dist=0.0):
        mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = tuple(v * scale for v in sc_xyz)
        L.new(geo.outputs['Position'], mp.inputs['Vector'])
        nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.0; nz.inputs['Detail'].default_value = detail
        nz.inputs['Roughness'].default_value = rough; nz.inputs['Distortion'].default_value = dist
        L.new(mp.outputs['Vector'], nz.inputs['Vector']); return nz
    def factor(src, amp):                                     # 1 + amp * 2 * (fac - 0.5)
        mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.30; mr.inputs['From Max'].default_value = 0.70
        mr.inputs['To Min'].default_value = 1 - amp; mr.inputs['To Max'].default_value = 1 + amp
        L.new(src.outputs['Fac'], mr.inputs['Value']); return mr
    clouds = noise((1, 1, 1), 2.0 * scale, 4.0, 0.55, 0.25)            # ~50 cm blotches
    streak = noise((1, 1, 0.12), 26.0 * scale, 6.0, 0.6)               # vertical brush streaks (stretched along z)
    grain = noise((1, 1, 1), 180.0, 3.0, 0.5)
    f1 = factor(clouds, 0.08); f2 = factor(streak, 0.03)
    mul = N.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; L.new(f1.outputs['Result'], mul.inputs[0]); L.new(f2.outputs['Result'], mul.inputs[1])
    vm = N.new('ShaderNodeVectorMath'); vm.operation = 'SCALE'; vm.inputs[0].default_value = _lin(base)[:3]
    L.new(mul.outputs['Value'], vm.inputs['Scale'])
    hs = N.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = 1.0
    hm = N.new('ShaderNodeMapRange'); hm.inputs['To Min'].default_value = 0.49; hm.inputs['To Max'].default_value = 0.51   # tiny hue drift
    L.new(clouds.outputs['Fac'], hm.inputs['Value']); L.new(hm.outputs['Result'], hs.inputs['Hue'])
    L.new(vm.outputs['Vector'], hs.inputs['Color']); L.new(hs.outputs['Color'], bs.inputs['Base Color'])
    rr = N.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.85; rr.inputs['To Max'].default_value = 0.95
    L.new(streak.outputs['Fac'], rr.inputs['Value']); L.new(rr.outputs['Result'], bs.inputs['Roughness'])
    hsum = N.new('ShaderNodeMath'); hsum.operation = 'MULTIPLY_ADD'; hsum.inputs[1].default_value = 0.6
    L.new(streak.outputs['Fac'], hsum.inputs[0]); L.new(grain.outputs['Fac'], hsum.inputs[2])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 1.0; bp.inputs['Distance'].default_value = 0.0002
    L.new(hsum.outputs['Value'], bp.inputs['Height']); L.new(bp.outputs['Normal'], bs.inputs['Normal'])
    L.new(bs.outputs['BSDF'], out.inputs['Surface'])
    return m


def _mat(name, fallback_hex, rough=0.5, metal=0.0):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = _lin(fallback_hex); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    return m


def _antique_brass():
    """shared 'Antique brass' (STYLE.md): browner unlacquered brass, oxidised (darker, rougher) in recesses via AO and in blotches,
    roughness 0.35-0.5 with noise - never mirror gold"""
    m = bpy.data.materials.get('Antique brass')
    if m: return m
    m = bpy.data.materials.new('Antique brass'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links
    bs = N.get('Principled BSDF'); bs.inputs['Metallic'].default_value = 1.0
    tc = N.new('ShaderNodeTexCoord')
    n1 = N.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = 7.0; n1.inputs['Detail'].default_value = 8.0
    n1.inputs['Roughness'].default_value = 0.65; L.new(tc.outputs['Object'], n1.inputs['Vector'])
    r1 = N.new('ShaderNodeValToRGB'); e = r1.color_ramp.elements
    e[0].position = 0.36; e[0].color = _lin('#5a4528'); e[1].position = 0.66; e[1].color = _lin('#a5834a')
    el = e.new(0.52); el.color = _lin('#86683a')
    L.new(n1.outputs['Fac'], r1.inputs['Fac'])
    ao = N.new('ShaderNodeAmbientOcclusion'); ao.only_local = True; ao.inputs['Distance'].default_value = 0.03
    ox = N.new('ShaderNodeMix'); ox.data_type = 'RGBA'; ox.blend_type = 'MIX'; ox.inputs['B'].default_value = _lin('#2f2416')
    inv = N.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; inv.use_clamp = True
    L.new(ao.outputs['AO'], inv.inputs[1])
    L.new(inv.outputs['Value'], ox.inputs['Factor']); L.new(r1.outputs['Color'], ox.inputs['A'])
    L.new(ox.outputs['Result'], bs.inputs['Base Color'])
    rr = N.new('ShaderNodeMapRange'); rr.inputs['From Min'].default_value = 0.3; rr.inputs['From Max'].default_value = 0.7
    rr.inputs['To Min'].default_value = 0.50; rr.inputs['To Max'].default_value = 0.35
    L.new(n1.outputs['Fac'], rr.inputs['Value']); L.new(rr.outputs['Result'], bs.inputs['Roughness'])
    n2 = N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 140.0; L.new(tc.outputs['Object'], n2.inputs['Vector'])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.05; bp.inputs['Distance'].default_value = 0.0003
    L.new(n2.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs['Normal'], bs.inputs['Normal'])
    REPORT.setdefault('materials_created', []).append('Antique brass')
    return m


# ------------------------------------------------------------------------------------------------ 1. strip the wall
def _strip_walls(y0, yn, niche_y):
    """delete palm-wallpaper faces in the dining room (any mesh) and the dining-side faces of 'Walls' that the new finish replaces"""
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.name.startswith(PFX): continue
        idx = [i for i, s in enumerate(o.material_slots) if s.material and 'palm' in s.material.name.lower()
               and s.material.name.lower().startswith('wallpaper')]
        if not idx: continue
        M = o.matrix_world; bm = bmesh.new(); bm.from_mesh(o.data)
        kill = []
        for f in bm.faces:
            if f.material_index not in idx: continue
            c = M @ f.calc_center_median()
            if DX0 - 0.15 < c.x < DX1 + 0.15 and DY0 - 0.05 < c.y < DY1 + 0.05: kill.append(f)
        if kill:
            bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(o.data); o.data.update()
            REPORT['modified'].append(f"{o.name}: deleted {len(kill)} palm-wallpaper faces ({o.material_slots[idx[0]].material.name})")
            LOG('v8_diningwall: removed', len(kill), 'palm wallpaper faces from', o.name)
        bm.free()
    W = bpy.data.objects.get('Walls')
    if not W: REPORT['notes'].append('no Walls object'); return
    M = W.matrix_world; R = M.to_3x3(); bm = bmesh.new(); bm.from_mesh(W.data); kill = []; tol = 0.004
    for f in bm.faces:
        vs = [M @ v.co for v in f.verts]; n = (R @ f.normal).normalized()
        xs = [v.x for v in vs]; ys = [v.y for v in vs]; zs = [v.z for v in vs]
        if n.x > 0.99 and all(abs(x - XW) < tol for x in xs) and min(ys) > y0 - tol and max(ys) < yn + tol:
            kill.append(f); continue                                         # dining face of the wall (replaced by the skin)
        if abs(n.y) > 0.99 and min(xs) > XB - 0.002 and max(xs) < XW + tol and y0 + tol < ys[0] < DOOR_Y0 - tol and max(zs) > 0.5:
            kill.append(f); continue                                         # wall-internal end caps now inside the skin
    if kill:
        bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(W.data); W.data.update()
        REPORT['modified'].append(f"Walls: deleted {len(kill)} dining-side plaster faces on the west wall line x {XW} (y {y0:.3f}..{yn:.3f}) and internal end caps")
        LOG('v8_diningwall: Walls: deleted', len(kill), 'faces')
    bm.free()


# ------------------------------------------------------------------------------------------------ 2. the skin with its niche
def _top_profile(y0, yn):
    """underside of timber members that sit against the wall line (v7 wall plate / ledger): list of (ya, yb, ztop) covering y0..yn"""
    cuts = []
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.name.startswith(PFX) or o.name in ('Walls', 'Ceilings'): continue
        n = o.name.lower()
        if not any(k in n for k in ('beam', 'plate', 'rafter', 'ledger', 'header', 'ceiling')): continue
        lo, hi = _bounds([o])
        if lo.x < XF - 0.001 and hi.x > XW + 0.001 and lo.z > 2.2 and lo.z < CEIL and hi.y > y0 and lo.y < yn:
            cuts.append((max(lo.y, y0), min(hi.y, yn), lo.z, o.name))
    bps = sorted({y0, yn} | {c[0] for c in cuts} | {c[1] for c in cuts})
    prof = []
    for a, b in zip(bps, bps[1:]):
        if b - a < 1e-4: continue
        m = (a + b) / 2; z = min([c[2] for c in cuts if c[0] <= m <= c[1]] + [CEIL])
        if prof and abs(prof[-1][2] - z) < 1e-4: prof[-1] = (prof[-1][0], b, z)
        else: prof.append((a, b, z))
    return prof, cuts


def _skin(y0, yn, prof, m_clay, m_green, niche_yc):
    # (y, z) outline, CCW seen from the room (+x): along the floor, up the door reveal, over the head, back along the stepped top
    pts = [(y0, 0.0), (DOOR_Y0, 0.0), (DOOR_Y0, DOOR_H), (yn, DOOR_H)]
    for a, b, z in reversed(prof): pts += [(b, z), (a, z)]
    clean = []
    for p in pts:
        if not clean or (abs(clean[-1][0] - p[0]) > 1e-5 or abs(clean[-1][1] - p[1]) > 1e-5): clean.append(p)
    if abs(clean[0][0] - clean[-1][0]) < 1e-5 and abs(clean[0][1] - clean[-1][1]) < 1e-5: clean.pop()
    bm = bmesh.new()
    fr = [bm.verts.new((XF, y, z)) for y, z in clean]; bk = [bm.verts.new((XB, y, z)) for y, z in clean]; n = len(clean)
    bm.faces.new(fr); bm.faces.new(bk[::-1])
    for i in range(n): bm.faces.new((fr[i], bk[i], bk[(i + 1) % n], fr[(i + 1) % n]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces: f.material_index = 0
    skin = _new_obj(PFX + 'wall finish', bm, [m_clay, m_green])
    # niche cutter: round-headed prism from the niche back through the face
    r = NICHE_W / 2; ya, yb = niche_yc - r, niche_yc + r; spr = NICHE_CROWN - r
    outline = [(ya, NICHE_SILL), (yb, NICHE_SILL)] + [(niche_yc + r * math.cos(math.pi * i / 32), spr + r * math.sin(math.pi * i / 32)) for i in range(33)]
    bm = bmesh.new()
    fr = [bm.verts.new((XF + 0.05, y, z)) for y, z in outline]; bk = [bm.verts.new((NICHE_BACK, y, z)) for y, z in outline]; n = len(outline)
    bm.faces.new(fr); bm.faces.new(bk[::-1])
    for i in range(n): bm.faces.new((fr[i], bk[i], bk[(i + 1) % n], fr[(i + 1) % n]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    cme = bpy.data.meshes.new('v8dw_cutter'); bm.to_mesh(cme); bm.free()
    cut = bpy.data.objects.new('v8dw_cutter', cme); bpy.context.scene.collection.objects.link(cut)
    md = skin.modifiers.new('niche', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.solver = 'EXACT'; md.object = cut
    dg = bpy.context.evaluated_depsgraph_get(); ev = skin.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(ev); skin.modifiers.clear()
    old = skin.data; skin.data = me; me.name = PFX + 'wall finish'
    bpy.data.meshes.remove(old); bpy.data.objects.remove(cut); bpy.data.meshes.remove(cme)
    while len(me.materials) < 2: me.materials.append(m_green if len(me.materials) else m_clay)
    me.materials[0] = m_clay; me.materials[1] = m_green
    # niche faces -> green; round the opening arris
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    def in_niche(c): return c.x < XF - 0.0015 and ya - 0.002 < c.y < yb + 0.002 and NICHE_SILL - 0.002 < c.z < NICHE_CROWN + 0.002
    for f in bm.faces: f.material_index = 1 if in_niche(f.calc_center_median()) else 0
    edges = [e for e in bm.edges if all(abs(v.co.x - XF) < 1e-4 for v in e.verts)
             and any(f.material_index == 1 for f in e.link_faces) and any(f.material_index == 0 for f in e.link_faces)]
    if edges:
        bmesh.ops.bevel(bm, geom=edges, offset=ARR, segments=4, profile=0.5, affect='EDGES', clamp_overlap=True)
        for f in bm.faces:
            c = f.calc_center_median()
            if f.material_index == 0 and c.x < XF - 0.0015 and ya - ARR - 0.002 < c.y < yb + ARR + 0.002: f.material_index = 1
            f.smooth = abs(f.normal.x) < 0.999 and in_niche(c) is False and c.x < XF - 1e-4
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        c = p.center; p.use_smooth = (p.material_index == 1 and abs(p.normal.y) < 0.999 and abs(p.normal.x) < 0.999 and abs(p.normal.z) < 0.999) \
            or (p.material_index == 0 and c.x < XF - 1e-4 and abs(p.normal.x) < 0.999 and ya - ARR - 0.003 < c.y < yb + ARR + 0.003)
    try: me.set_sharp_from_angle(angle=math.radians(30))
    except Exception: pass
    REPORT['notes'].append(f'skin: {len(me.polygons)} faces, niche y {ya:.3f}..{yb:.3f}, sill {NICHE_SILL}, crown {NICHE_CROWN}, back x {NICHE_BACK}')
    return skin, (ya, yb)


def _pier(m_clay):
    o = bpy.data.objects.get('Passage arch wall')
    if not o: return
    me = o.data
    if m_clay.name not in [m.name for m in me.materials if m]: me.materials.append(m_clay)
    mi = [i for i, m in enumerate(me.materials) if m and m.name == m_clay.name][0]
    M = o.matrix_world; R = M.to_3x3(); k = 0
    for p in me.polygons:
        c = M @ p.center; n = (R @ p.normal).normalized()
        if n.x > 0.95 and abs(c.x - XF) < 0.004 and c.y > DY0 - 0.01: p.material_index = mi; k += 1
    REPORT['modified'].append(f'Passage arch wall: {k} dining-face polygons of the pier (y -0.383..-0.283) -> {m_clay.name}')


# ------------------------------------------------------------------------------------------------ 4. architrave, plinth blocks, skirting
def _architrave(yn, m_teak):
    made = []
    ys0 = LIN_IN_S - ARCH_REVEAL - ARCH_W; ys1 = LIN_IN_S - ARCH_REVEAL      # south jamb
    zh0 = LIN_HEAD - ARCH_REVEAL; zh1 = zh0 + ARCH_W
    made.append(_bevel_box(PFX + 'door architrave south', XF, XF + ARCH_T, ys0, ys1, PB_H, zh1, m_teak, off=0.0025))
    made.append(_bevel_box(PFX + 'door plinth block south', XF, XF + PB_T, ys0 - PB_X, ys1, 0.0, PB_H, m_teak, off=0.0025))
    yn1 = min(LIN_IN_N + ARCH_REVEAL + ARCH_W, yn); north = yn1 - (LIN_IN_N + ARCH_REVEAL) >= 0.012
    made.append(_bevel_box(PFX + 'door architrave head', XF, XF + ARCH_T, ys1, yn1 if north else yn, zh0, zh1, m_teak, off=0.0025))
    if north:
        made.append(_bevel_box(PFX + 'door architrave north', XF, XF + ARCH_T, LIN_IN_N + ARCH_REVEAL, yn1, PB_H, zh0, m_teak, off=0.002))
        made.append(_bevel_box(PFX + 'door plinth block north', XF, XF + PB_T, LIN_IN_N + ARCH_REVEAL, yn1, 0.0, PB_H, m_teak, off=0.002))
    return made, ys0 - PB_X, (yn1 if north else None)


def _skirt_run(name, a, b, n, end_a, end_b, m):
    """skirting along a wall face from plan point a to b, standing out along n (unit, horizontal) by SK_T.
    end_*: 'ext' (external corner: outer face runs on by SK_T, 45 deg mitre), 'int' (internal corner: outer face stops SK_T short),
    'butt' (square end against a plinth block / flush at an arris)"""
    a = Vector((a[0], a[1], 0)); b = Vector((b[0], b[1], 0)); n = Vector((n[0], n[1], 0)).normalized(); d = (b - a).normalized()
    k = {'ext': SK_T, 'int': -SK_T, 'butt': 0.0}
    ao = a + n * SK_T - d * k[end_a]; bo = b + n * SK_T + d * k[end_b]
    plan = [a, b, bo, ao]
    if (b - a).cross(ao - a).z < 0: plan = plan[::-1]
    bm = bmesh.new()
    lo = [bm.verts.new((p.x, p.y, 0.0)) for p in plan]; hi = [bm.verts.new((p.x, p.y, SK_H)) for p in plan]
    bm.faces.new(lo[::-1]); bm.faces.new(hi)
    for i in range(4): bm.faces.new((lo[i], lo[(i + 1) % 4], hi[(i + 1) % 4], hi[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    top = [e for e in bm.edges if all(abs(v.co.z - SK_H) < 1e-6 for v in e.verts)]
    bmesh.ops.bevel(bm, geom=top, offset=SK_BEV, segments=2, profile=0.5, affect='EDGES', clamp_overlap=True)
    _box_uv(bm)
    o = _new_obj(name, bm, [m])
    for p in o.data.polygons: p.use_smooth = abs(p.normal.z) < 0.999 and abs(p.normal.z) > 0.01
    _tone(o, 0.95)
    return o


def _skirting(y0, pb_s, pb_n, m_teak):
    """100 x 18 old-teak skirting on the dining side: west wall (+ return round the passage-arch pier) and the kitchen-arch wall piers
    (+ returns on the arch jambs). A run is skipped where a 'v8_skirting' object (skirting package) already covers it."""
    others = [o for o in bpy.data.objects if o.name.startswith('v8_skirting') and o.type == 'MESH']
    runs = []
    pa = bpy.data.objects.get('Passage arch wall'); ka = bpy.data.objects.get('Kitchen arch wall')
    if pa:
        lo, hi = _bounds([pa]); yj = hi.y - 0.100                     # the pier is 10 cm long: its jamb (arch opening edge) is at y -0.383
        runs.append(('west wall', (XF, yj), (XF, pb_s), (1, 0), 'ext', 'butt'))
        runs.append(('passage pier return', (lo.x, yj), (XF, yj), (0, -1), 'butt', 'ext'))
    else:
        runs.append(('west wall', (XF, y0), (XF, pb_s), (1, 0), 'butt', 'butt'))
    if ka:
        lo, hi = _bounds([ka]); yk = lo.y
        A, B = -2.84, 0.50                                            # kitchen-arch opening (v7_kitchen.build_kitchen_arch)
        x_start = XF + PB_T if pb_n else XF
        runs.append(('kitchen arch west pier', (x_start, yk), (A, yk), (0, -1), 'butt', 'ext'))
        runs.append(('kitchen arch west jamb', (A, yk), (A, hi.y), (1, 0), 'ext', 'butt'))
        er = bpy.data.objects.get('Kitchen arch wall east return'); xe = _bounds([er])[1].x if er else hi.x
        runs.append(('kitchen arch east jamb', (B, hi.y), (B, yk), (-1, 0), 'butt', 'ext'))
        runs.append(('kitchen arch east pier', (B, yk), (xe, yk), (0, -1), 'ext', 'butt'))
    made = []
    for nm, a, b, n, ea, eb in runs:
        bl = Vector((min(a[0], b[0]) - 0.03, min(a[1], b[1]) - 0.03, 0)); bh = Vector((max(a[0], b[0]) + 0.03, max(a[1], b[1]) + 0.03, SK_H))
        hit = [o.name for o in others if (lambda l, h: all(h[i] > bl[i] and l[i] < bh[i] for i in range(3)))(*_bounds([o]))]
        if hit: REPORT['notes'].append(f'skirting {nm}: skipped, already covered by {hit[0]}'); continue
        made.append(_skirt_run(PFX + 'skirting ' + nm, a, b, n, ea, eb, m_teak))
    return made


# ------------------------------------------------------------------------------------------------ 5. niche contents and light
def _terracotta():
    m = bpy.data.materials.get('Decor terracotta diya')
    return m or _mat('v8_diningwall unglazed terracotta', '#a8603c', 0.9)


def _niche_contents(yc, m_teak, m_brass):
    r = NICHE_W / 2; xc = (NICHE_BACK + XF) / 2
    made = [_bevel_box(PFX + 'niche shelf', NICHE_BACK, XF - 0.004, yc - r, yc + r, SHELF_Z, SHELF_Z + SHELF_T, m_teak, off=0.002)]
    # 15 mm teak lip under the shelf front: hides the LED channel
    made.append(_bevel_box(PFX + 'niche shelf lip', XF - 0.016, XF - 0.004, yc - r, yc + r, SHELF_Z - LIP_H, SHELF_Z, m_teak, off=0.0015))
    # lower bay: a real lota - squat round belly, short neck, rolled lip (11.6 cm dia x 12.5 cm: the 12 cm deep niche is the limit)
    lota = _lathe(PFX + 'niche brass lota', [(0, 0), (0.024, 0), (0.028, 0.003), (0.030, 0.006), (0.042, 0.018), (0.053, 0.038),
                                             (0.058, 0.058), (0.055, 0.076), (0.045, 0.090), (0.030, 0.100), (0.024, 0.106), (0.023, 0.113),
                                             (0.027, 0.119), (0.032, 0.122), (0.033, 0.125), (0.029, 0.126), (0.025, 0.122), (0, 0.118)], m_brass, seg=64)
    lota.location = (xc, yc - 0.055, NICHE_SILL); lota.scale = (0.965, 0.965, 1.0)      # 11.2 cm belly: 4 mm clear front and back
    # small unglazed clay diya beside it
    diya = _lathe(PFX + 'niche clay diya', [(0, 0), (0.020, 0), (0.026, 0.006), (0.033, 0.018), (0.036, 0.026), (0.033, 0.027),
                                            (0.028, 0.019), (0.018, 0.012), (0, 0.011)], _terracotta(), seg=40)
    diya.location = (xc, yc + 0.125, NICHE_SILL); diya.scale = (1.0, 1.0, 1.0)
    # upper bay: a tall surahi - spherical belly, long slender neck, flared mouth (28 cm)
    sur = _lathe(PFX + 'niche brass surahi', [(0, 0), (0.026, 0), (0.029, 0.004), (0.026, 0.010), (0.034, 0.020), (0.046, 0.040),
                                              (0.052, 0.065), (0.049, 0.092), (0.038, 0.113), (0.020, 0.128), (0.0115, 0.142), (0.010, 0.200),
                                              (0.011, 0.245), (0.015, 0.265), (0.022, 0.276), (0.024, 0.280), (0.020, 0.281), (0, 0.272)], m_brass, seg=64)
    sur.location = (xc, yc, SHELF_Z + SHELF_T)
    return made + [lota, diya, sur]


def _niche_lights(yc):
    """hidden 2700 K strips: one in a channel behind the shelf lip (washes the lower bay), one recessed in the vault head"""
    made = []
    r = NICHE_W / 2
    for nm, loc, size, p in (('niche strip under shelf', (XF - 0.024, yc, SHELF_Z - 0.004), (0.010, 2 * r - 0.03), 1.4),
                             ('niche strip vault head', ((NICHE_BACK + XF) / 2, yc, NICHE_CROWN - 0.012), (0.05, 0.16), 1.6)):
        ld = bpy.data.lights.new(PFX + nm, 'AREA'); ld.shape = 'RECTANGLE'; ld.size, ld.size_y = size; ld.energy = p; ld.color = WARM
        try: ld.spread = math.radians(150)
        except Exception: pass
        o = bpy.data.objects.new(PFX + nm, ld); o.location = loc; _coll().objects.link(o)      # area lights face -Z: down
        try: o.visible_camera = False; o.visible_glossy = False
        except Exception: pass
        REPORT['created'].append(o.name); made.append(o)
    return made


# ------------------------------------------------------------------------------------------------ 6. dining set: #39, walkway, rug
def _root(prefix):
    return next((o for o in bpy.data.objects if o.name.startswith(prefix) and o.parent is None), None)


def _tuck_end_chairs(clear=0.02):
    tab = _root('Dining – Table #')
    if not tab: REPORT['notes'].append('#39: no dining table found'); return
    tl, th = _bounds([q for q in _family(tab) if q.type == 'MESH'])
    for o in bpy.data.objects:
        if not o.name.startswith('Dining – Chair #') or o.parent is not None: continue
        ms = [q for q in _family(o) if q.type == 'MESH']
        if not ms: continue
        lo, hi = _bounds(ms); cx = (lo.x + hi.x) / 2
        if not (tl.x < cx < th.x): continue                       # side chairs: not end chairs
        if (lo.y + hi.y) / 2 < (tl.y + th.y) / 2: dy = min(0.0, (tl.y - clear) - hi.y)     # south end
        else: dy = max(0.0, (th.y + clear) - lo.y)                                          # north end
        if abs(dy) < 1e-4: continue
        o.location.y += dy
        REPORT['moved'].append(f'{o.name}: root y {o.location.y - dy:.3f} -> {o.location.y:.3f} (dy {dy:+.3f}; arms now {clear * 100:.0f} cm clear of the table top)')
        LOG('v8_diningwall: #39', o.name, 'dy %+.3f' % dy)


def _bench_walkway(walk=0.91, leg_clear=0.015):
    """the bench on the console side is pushed in under the table edge so the walkway to the console front is >= 0.9 m"""
    b = _root('Dining – Bench #'); c = _root('Dining – Console #'); t = _root('Dining – Table #')
    if not (b and c and t): return
    bl, bh = _bounds([q for q in _family(b) if q.type == 'MESH']); cl, ch = _bounds([q for q in _family(c) if q.type == 'MESH'])
    tm = [q for q in _family(t) if q.type == 'MESH']
    legs_x = min((q.matrix_world @ v.co).x for q in tm for v in q.data.vertices if (q.matrix_world @ v.co).z < 0.70)
    dx = max(0.0, (ch.x + walk) - bl.x)
    dx = min(dx, (legs_x - leg_clear) - bh.x)                    # never into the table legs
    if dx > 1e-4:
        b.location.x += dx
        REPORT['moved'].append(f'{b.name}: x +{dx:.3f} (pushed in under the table edge; walkway console front -> bench {bl.x + dx - ch.x:.3f} m, '
                               f'{(legs_x - bh.x - dx) * 100:.1f} cm clear of the table legs)')


def _rug_and_lift(margin=0.10):
    """the dhurrie is scaled (uniformly in plan) so every leg of the table, bench and chairs stands on it, thinned to a flat-weave 8 mm,
    and the whole dining set (+ the table-top pieces) is lifted onto its surface"""
    rug = _root('Dining – Rug #')
    if not rug: return
    body = next((q for q in _family(rug) if q.type == 'MESH' and 'body' in q.name), None)
    if not body: return
    set_roots = [o for o in bpy.data.objects if o.parent is None and any(o.name.startswith(p) for p in
                 ('Dining – Chair #', 'Dining – Table #', 'Dining – Bench #'))]
    lo, hi = _bounds([q for r in set_roots for q in _family(r) if q.type == 'MESH'])
    rl, rh = _bounds([body]); c = rug.matrix_world.translation
    need = max((c.x - lo.x + margin) / (c.x - rl.x), (hi.x - c.x + margin) / (rh.x - c.x),
               (c.y - lo.y + margin) / (c.y - rl.y), (hi.y - c.y + margin) / (rh.y - c.y), 1.0)
    rz = rh.z - rug.matrix_world.translation.z; tz = 0.008 / max(rz, 1e-4)
    rug.scale = (rug.scale.x * need, rug.scale.y * need, rug.scale.z * tz)
    bpy.context.view_layer.update()
    top = _bounds([body])[1].z
    REPORT['moved'].append(f'{rug.name}: scaled x{need:.3f} in plan (now {(rh.x - rl.x) * need:.2f} x {(rh.y - rl.y) * need:.2f} m, all legs on it), '
                           f'thickness -> {top - rug.matrix_world.translation.z:.3f} m (flat-weave)')
    lifted = []; lifted_dz = 0.0
    for o in set_roots + [o for o in bpy.data.objects if o.parent is None and any(o.name.startswith(p) for p in
                          ('Dining – Urli #35', 'Dining – Candle #', 'Dining – Vase #'))]:
        ol, _ = _bounds([q for q in _family(o) if q.type == 'MESH'])
        if o.name.startswith(('Dining – Chair #', 'Dining – Table #', 'Dining – Bench #')): dz = top - ol.z
        else: dz = lifted_dz
        o.location.z += dz; lifted.append(o.name)
        if o.name.startswith('Dining – Table #'): lifted_dz = dz
    REPORT['moved'].append(f'lifted onto the rug surface (z {top:.4f}): ' + ', '.join(lifted))


# ------------------------------------------------------------------------------------------------ 7. powder-room door leaf
def _door_ajar(open_deg=30.0):
    """the powder-room leaf (teak, antique-brass lever) stood 90 deg open against the powder-room wall: set it ~30 deg ajar"""
    door = 'Door Powder Room – Dining'; leaf = bpy.data.objects.get(f'{door} leaf')
    if not leaf: return
    bpy.context.view_layer.update()
    hg = bpy.data.objects.get(f'{door} hinge 1'); hp = (hg or leaf).matrix_world.translation.copy(); hp.z = 0
    ll, lh = _bounds([leaf]); far = Vector(((ll.x + lh.x) / 2, (ll.y + lh.y) / 2, 0)) - hp
    lin = bpy.data.objects.get(f'{door} lining'); li_l, li_h = _bounds([lin]) if lin else (None, None)
    cur = math.atan2(far.y, far.x)
    closed = math.atan2(1.0, 0.0) if (li_h and (li_l.y + li_h.y) / 2 > hp.y) else math.atan2(-1.0, 0.0)
    # the leaf opens into the powder room (-x side): target = closed direction rotated towards -x by open_deg
    tgt = closed + math.radians(open_deg) * (1 if closed > 0 else -1)
    ang = tgt - cur
    R = Matrix.Translation(hp) @ Matrix.Rotation(ang, 4, 'Z') @ Matrix.Translation(-hp)
    moved = []
    for o in bpy.data.objects:
        if o.name.startswith(door) and o.parent and o.parent.name == door and any(k in o.name for k in ('leaf', 'handle')):
            o.matrix_world = R @ o.matrix_world; moved.append(o.name)
    REPORT['moved'].append(f'{door}: leaf + handle rotated {math.degrees(ang):+.1f} deg about the hinge -> {open_deg:.0f} deg ajar ({", ".join(moved)})')


# ------------------------------------------------------------------------------------------------ checks
def _bvh(o, dg):
    """BVH of the object shrunk 1 mm along its vertex normals: touching / coplanar contact is not reported, real penetration is"""
    ev = o.evaluated_get(dg); me = ev.to_mesh(); M = o.matrix_world; R = M.to_3x3()
    vs = [M @ (v.co - v.normal * (0.001 / max(1e-6, (R @ v.normal).length))) for v in me.vertices]; ps = [tuple(p.vertices) for p in me.polygons]
    ev.to_mesh_clear()
    return BVHTree.FromPolygons(vs, ps) if ps else None


def check(log=print):
    """intersection + support check of everything this package created or moved (returns a dict)"""
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    mine = [o for o in bpy.data.objects if o.name.startswith(PFX) and o.type == 'MESH']
    groups = [o for o in bpy.data.objects if o.parent is None and o.name.startswith(('Dining – Chair #', 'Dining – Bench #', 'Dining – Table #',
              'Dining – Rug #', 'Dining – Urli #35', 'Dining – Candle #', 'Dining – Vase #'))]
    moved = [q for o in groups for q in _family(o) if q.type == 'MESH']
    moved += [o for o in bpy.data.objects if o.name.startswith('Door Powder Room – Dining') and ('leaf' in o.name or 'handle' in o.name) and o.type == 'MESH']
    others = [o for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith(PFX) and o.visible_get()]
    res = {'intersections': [], 'support': []}
    cache = {}
    def T(o):
        if o.name not in cache: cache[o.name] = _bvh(o, dg)
        return cache[o.name]
    for a in mine + moved:
        la, ha = _bounds([a]); ta = T(a)
        if not ta: continue
        for b in mine + others:
            if b is a or (b.parent is not None and b.parent == a.parent): continue
            if b in moved and moved.index(b) < moved.index(a) if a in moved else False: continue
            lb, hb = _bounds([b])
            if any(ha[i] < lb[i] - 1e-4 or hb[i] < la[i] - 1e-4 for i in range(3)): continue
            tb = T(b)
            if not tb: continue
            ov = ta.overlap(tb)
            if ov: res['intersections'].append((a.name, b.name, len(ov)))
    # support: bottom of each placed piece within 1 cm of the floor / a support surface below it
    sc = bpy.context.scene
    for a in mine:
        lo, hi = _bounds([a])
        if lo.z < 0.01: res['support'].append((a.name, 'floor', round(lo.z, 4))); continue
        c = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z + 0.002))
        best = None
        for dx, dy in ((0, 0), (0.01, 0.01), (-0.01, -0.01), (0.01, -0.01), (-0.01, 0.01)):
            h, loc, n, i, o, m = sc.ray_cast(dg, c + Vector((dx, dy, 0)), Vector((0, 0, -1)), distance=2.0)
            # skip self hits
            while h and o is a:
                h, loc, n, i, o, m = sc.ray_cast(dg, loc + Vector((0, 0, -1e-4)), Vector((0, 0, -1)), distance=2.0)
            if h and (best is None or lo.z - loc.z < best[1]): best = (o.name, lo.z - loc.z)
        if a.name.endswith('shelf'):                            # spans the niche: bears on its side walls
            res['support'].append((a.name, 'niche side walls (spans %.3f m wall to wall)' % (hi.y - lo.y), 0.0)); continue
        res['support'].append((a.name, best[0] if best else None, round(best[1], 4) if best else None))
    for r in res['intersections']: log('  INTERSECT', r)
    for r in res['support']: log('  SUPPORT', r)
    return res


# ------------------------------------------------------------------------------------------------ entry
def apply(log=print, door_ajar=True):
    global LOG; LOG = log
    sc = bpy.context.scene
    if sc.get('v8_diningwall_applied'): log('v8_diningwall: already applied'); return REPORT
    bpy.context.view_layer.update()
    pa = bpy.data.objects.get('Passage arch wall'); ka = bpy.data.objects.get('Kitchen arch wall')
    y0 = _bounds([pa])[1].y if pa else -0.283                     # v7: the passage-arch pier's north end; v5: the old post (kept: v5's sconce is on it)
    yn = _bounds([ka])[0].y if ka else DY1 - 0.003               # v7: the kitchen-arch wall's dining face; v5: room edge (4.017)
    console = next((o for o in bpy.data.objects if o.name.startswith('Dining – Console #') and o.parent is None), None)
    c_hi = _bounds([q for q in _family(console) if q.type == 'MESH'])[1].y if console else 2.12
    for o in bpy.data.objects:                                     # the console's lamps may overhang its end
        if o.name.startswith('Dining – Table lamp #') and o.parent is None:
            c_hi = max(c_hi, _bounds([q for q in _family(o) if q.type == 'MESH'])[1].y)
    a_out = LIN_IN_S - ARCH_REVEAL - ARCH_W
    niche_yc = (c_hi + a_out) / 2
    log('v8_diningwall: wall run y %.3f..%.3f, niche centre y %.3f (between console/lamps %.3f and architrave %.3f)' % (y0, yn, niche_yc, c_hi, a_out))
    m_clay = _limewash('v8_diningwall clay limewash', '#ad7559', 1.0)
    m_green = _limewash('v8_diningwall palm-green lime', '#36513f', 1.3)
    m_teak = _mat('Door teak', '#6b4428', 0.55)
    m_brass = _antique_brass()
    prof, cuts = _top_profile(y0, yn)
    for c in cuts: REPORT['notes'].append(f'finish top stops under {c[3]} (z {c[2]:.3f}) for y {c[0]:.3f}..{c[1]:.3f}')
    _strip_walls(y0, yn, None)
    skin, (ya, yb) = _skin(y0, yn, prof, m_clay, m_green, niche_yc)
    _pier(m_clay)
    _, pb_s, pb_n = _architrave(yn, m_teak)
    _skirting(y0, pb_s, pb_n, m_teak)
    _niche_contents(niche_yc, m_teak, m_brass)
    _niche_lights(niche_yc)
    _tuck_end_chairs()
    _bench_walkway()
    _rug_and_lift()
    if door_ajar: _door_ajar()
    bpy.context.view_layer.update()
    sc['v8_diningwall_applied'] = 1
    REPORT['geometry'] = dict(wall_run_y=[round(y0, 3), round(yn, 3)], finish_face_x=XF, niche_y=[round(ya, 3), round(yb, 3)],
                              niche_z=[NICHE_SILL, NICHE_CROWN], niche_back_x=NICHE_BACK, top_profile=[[round(a, 3), round(b, 3), round(z, 3)] for a, b, z in prof])
    return REPORT


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    if len(args) != 2: sys.exit('usage: python3 v8_diningwall.py <in.blend> <out.blend>')
    src, dst = (os.path.abspath(a) for a in args)
    if src == dst: sys.exit('refusing to overwrite the input blend')
    bpy.ops.wm.open_mainfile(filepath=src)
    rep = apply(log=print)
    rep['check'] = check(log=print)
    bpy.ops.wm.save_as_mainfile(filepath=dst, compress=True)
    print(json.dumps({k: v for k, v in rep.items() if k != 'check'}, indent=1))
    print('saved', dst)
