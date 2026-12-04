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
     ceiling member sits against the wall (v7 wall plate / ledger at z 2.727) or the ceiling (2.90). The niche (0.52 x 1.20, round head,
     10.5 cm deep, sill 0.90, crown 2.10) is cut through it with 18 mm rounded arrises;
  3. gives the dining face of the v7 'Passage arch wall' pier the same clay finish so it turns the corner at the arch arris;
  4. teak architrave on the dining side of the powder-room door (head + south jamb; a slim north jamb only where there is room before the
     kitchen arch wall);
  5. teak shelf, two antique brass vessels (a round lota below, a tall surahi above) and two small warm lights in the niche;
  6. #39: slides the two end armchairs out along the table axis so their arms clear the table top by 2 cm.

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
NICHE_W, NICHE_SILL, NICHE_CROWN, NICHE_BACK = 0.52, 0.90, 2.10, -3.549
ARR = 0.018                                              # rounded arris on the niche opening
ARCH_W, ARCH_T, ARCH_REVEAL = 0.075, 0.022, 0.005        # architrave width / thickness / reveal on the lining
SHELF_Z, SHELF_T = 1.40, 0.032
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
def _limewash(name, c_hi, c_mid, c_lo, scale=1.0):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links
    for n in list(N): N.remove(n)
    out = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled')
    geo = N.new('ShaderNodeNewGeometry')                      # world-space position: seamless across the skin, the pier and the niche
    mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (scale, scale, scale)
    L.new(geo.outputs['Position'], mp.inputs['Vector'])
    # broad cloudy limewash variation (brush-applied lime: soft blotches, a little directional streaking)
    n1 = N.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = 1.6; n1.inputs['Detail'].default_value = 6.0
    n1.inputs['Roughness'].default_value = 0.62; n1.inputs['Distortion'].default_value = 0.35
    L.new(mp.outputs['Vector'], n1.inputs['Vector'])
    r1 = N.new('ShaderNodeValToRGB'); e = r1.color_ramp.elements
    e[0].position = 0.30; e[0].color = _lin(c_lo); e[1].position = 0.72; e[1].color = _lin(c_hi)
    el = e.new(0.50); el.color = _lin(c_mid)
    L.new(n1.outputs['Fac'], r1.inputs['Fac'])
    # fine mineral grain
    n2 = N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 60.0; n2.inputs['Detail'].default_value = 4.0
    L.new(mp.outputs['Vector'], n2.inputs['Vector'])
    mix = N.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'OVERLAY'; mix.inputs['Factor'].default_value = 0.12
    L.new(r1.outputs['Color'], mix.inputs['A']); L.new(n2.outputs['Color'], mix.inputs['B'])
    L.new(mix.outputs['Result'], bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value = 0.88
    # trowel / brush relief
    n3 = N.new('ShaderNodeTexNoise'); n3.inputs['Scale'].default_value = 7.0; n3.inputs['Detail'].default_value = 8.0
    n3.inputs['Roughness'].default_value = 0.55
    L.new(mp.outputs['Vector'], n3.inputs['Vector'])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.10; bp.inputs['Distance'].default_value = 0.002
    L.new(n3.outputs['Fac'], bp.inputs['Height'])
    bp2 = N.new('ShaderNodeBump'); bp2.inputs['Strength'].default_value = 0.06; bp2.inputs['Distance'].default_value = 0.0005
    L.new(n2.outputs['Fac'], bp2.inputs['Height']); L.new(bp.outputs['Normal'], bp2.inputs['Normal'])
    L.new(bp2.outputs['Normal'], bs.inputs['Normal'])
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
    """shared 'Antique brass' (STYLE.md): warm unlacquered brass, darker patina in blotches, varied roughness - never mirror gold"""
    m = bpy.data.materials.get('Antique brass')
    if m: return m
    m = bpy.data.materials.new('Antique brass'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links
    bs = N.get('Principled BSDF'); bs.inputs['Metallic'].default_value = 1.0
    tc = N.new('ShaderNodeTexCoord')
    n1 = N.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = 9.0; n1.inputs['Detail'].default_value = 8.0
    n1.inputs['Roughness'].default_value = 0.65; L.new(tc.outputs['Object'], n1.inputs['Vector'])
    r1 = N.new('ShaderNodeValToRGB'); e = r1.color_ramp.elements
    e[0].position = 0.38; e[0].color = _lin('#5e4a2a'); e[1].position = 0.62; e[1].color = _lin('#b48f4c')
    el = e.new(0.52); el.color = _lin('#8f7038')
    L.new(n1.outputs['Fac'], r1.inputs['Fac']); L.new(r1.outputs['Color'], bs.inputs['Base Color'])
    rr = N.new('ShaderNodeMapRange'); rr.inputs['From Min'].default_value = 0.3; rr.inputs['From Max'].default_value = 0.7
    rr.inputs['To Min'].default_value = 0.52; rr.inputs['To Max'].default_value = 0.30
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


# ------------------------------------------------------------------------------------------------ 4./5. architrave, niche contents
def _architrave(yn, m_teak):
    made = []
    ys0 = LIN_IN_S - ARCH_REVEAL - ARCH_W; ys1 = LIN_IN_S - ARCH_REVEAL      # south jamb
    zh0 = LIN_HEAD - ARCH_REVEAL; zh1 = zh0 + ARCH_W
    made.append(_bevel_box(PFX + 'door architrave south', XF, XF + ARCH_T, ys0, ys1, 0.0, zh1, m_teak))
    yn1 = min(LIN_IN_N + ARCH_REVEAL + ARCH_W, yn)
    made.append(_bevel_box(PFX + 'door architrave head', XF, XF + ARCH_T, ys1, yn1 if yn1 - (LIN_IN_N + ARCH_REVEAL) >= 0.012 else yn, zh0, zh1, m_teak))
    if yn1 - (LIN_IN_N + ARCH_REVEAL) >= 0.012:
        made.append(_bevel_box(PFX + 'door architrave north', XF, XF + ARCH_T, LIN_IN_N + ARCH_REVEAL, yn1, 0.0, zh0, m_teak, off=0.002))
    return made


def _niche_contents(yc, m_teak, m_brass):
    r = NICHE_W / 2; xc = (NICHE_BACK + XF) / 2
    sh = _bevel_box(PFX + 'niche shelf', NICHE_BACK, XF - 0.004, yc - r, yc + r, SHELF_Z, SHELF_Z + SHELF_T, m_teak, off=0.003)
    # lower compartment: one generous round-bellied lota (one large piece per bay, not several small ones)
    lota = _lathe(PFX + 'niche brass lota', [(0, 0), (0.030, 0), (0.034, 0.005), (0.042, 0.035), (0.0455, 0.075), (0.042, 0.115),
                                             (0.030, 0.148), (0.020, 0.160), (0.019, 0.172), (0.024, 0.186), (0.030, 0.196), (0.027, 0.200),
                                             (0, 0.200)], m_brass)
    lota.location = (xc, yc, NICHE_SILL)
    # upper compartment: a tall surahi
    sur = _lathe(PFX + 'niche brass surahi', [(0, 0), (0.028, 0), (0.031, 0.006), (0.027, 0.014), (0.036, 0.040), (0.043, 0.080),
                                              (0.040, 0.118), (0.028, 0.150), (0.014, 0.176), (0.011, 0.215), (0.012, 0.255), (0.018, 0.275),
                                              (0.022, 0.284), (0.019, 0.288), (0, 0.288)], m_brass)
    sur.location = (xc, yc, SHELF_Z + SHELF_T)
    return [sh, lota, sur]


def _niche_lights(yc):
    made = []
    for nm, z, p in (('niche light upper', NICHE_CROWN - 0.10, 1.5), ('niche light lower', SHELF_Z - 0.03, 1.2)):
        ld = bpy.data.lights.new(PFX + nm, 'POINT'); ld.energy = p; ld.color = WARM
        try: ld.shadow_soft_size = 0.012
        except Exception: pass
        o = bpy.data.objects.new(PFX + nm, ld); o.location = (XF - 0.030, yc, z); _coll().objects.link(o)
        try: o.visible_camera = False
        except Exception: pass
        REPORT['created'].append(o.name); made.append(o)
    return made


# ------------------------------------------------------------------------------------------------ 6. audit #39
def _tuck_end_chairs(clear=0.02):
    tab = next((o for o in bpy.data.objects if o.name.startswith('Dining – Table #') and o.parent is None), None)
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
    moved = [q for o in bpy.data.objects if o.name.startswith('Dining – Chair #') and o.parent is None for q in _family(o) if q.type == 'MESH']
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
            if b is a or (a in moved and b in moved and a.parent == b.parent): continue
            if a in moved and b.parent is not None and b.parent == a.parent: continue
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
def apply(log=print):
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
    m_clay = _limewash('v8_diningwall clay limewash', '#bf8a6c', '#ad7559', '#975f45', 1.0)
    m_green = _limewash('v8_diningwall palm-green lime', '#45624f', '#34503f', '#263f31', 1.3)
    m_teak = _mat('Door teak', '#6b4428', 0.55)
    m_brass = _antique_brass()
    prof, cuts = _top_profile(y0, yn)
    for c in cuts: REPORT['notes'].append(f'finish top stops under {c[3]} (z {c[2]:.3f}) for y {c[0]:.3f}..{c[1]:.3f}')
    _strip_walls(y0, yn, None)
    skin, (ya, yb) = _skin(y0, yn, prof, m_clay, m_green, niche_yc)
    _pier(m_clay)
    _architrave(yn, m_teak)
    _niche_contents(niche_yc, m_teak, m_brass)
    _niche_lights(niche_yc)
    _tuck_end_chairs()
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
