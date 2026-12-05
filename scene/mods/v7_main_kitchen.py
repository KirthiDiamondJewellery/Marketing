"""v7 MAIN kitchen rebuild (client photo: sage inset-shaker kitchen, terrazzo tops, copper bells, cream-enamel range, glazed dresser).

    import v7_main_kitchen as MK; MK.apply()          # works on whatever blend is open
    python3 mods/v7_main_kitchen.py <in.blend> <out.blend>

apply() deletes / replaces ONLY: the 'Kitchen fitout' hierarchy (built by kitchen.build_kitchen + restyle_v5a), the kitchen globe pendants and
their two 'Lamp N' lights, the marble waterfall ends, the island stools, the floor pot plant, and the mesh of 'Window Kitchen – outside frame'
(the empty and the wall opening are untouched).  It never touches walls / openings / ceilings / the wet kitchen / the arches.
Kitchen rafters ('Kitchen – rafter*'), the ceiling light and the vase on the window worktop stay.

Layout (Blender metres, room x -3.47..0.78, y 4.02..7.63, ceiling 2.90):
  north run under the window (x -2.94..0.12) + cream-enamel range (antique-brass knobs / rail) at its east end, sage plaster hood,
  oak shelves in the NE corner; short east return (y 6.44..7.63) with a terracotta plant, botanical print between two brass sconces;
  white-painted 4 x 3 window frame (client photo) with an oak sill; full-length terrazzo splashback, up to the hood behind the range;
  east wall: old-teak plate rail (y 4.43..5.09) with an antique-brass and a copper thali; 100 mm old-teak skirting on every exposed
  wall run, found by ray casts (stops at openings and joinery);
  west wall: tall glazed sage dresser (south) + panelled fridge housing (north), cornice up to the ceiling, notched round the rafter;
  island (x -1.79..-0.41) centred on the island rafter, fireclay undermount sink + brass tap, jug of white blooms, bowl of lemons,
  2 oak stools with mustard velvet seats on the dining side; 3 copper bells at 0.58 m centres on the island rafter (brass roses),
  6 antique-brass spots on the rafters (2700 K), cream flat-weave runner with an indigo woven border in the work aisle.
  Hero colours: sage + copper/terracotta, mustard (stools, lemons, ochre jar), indigo (dresser bowls, runner border).
Clearances: island <-> north run 1.09 m, island <-> dresser fronts 1.02 m, island <-> east wall 1.19 m.
"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix
_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path: sys.path.insert(0, _HERE)
import kitchen as K
from common import col, mat, add_bump, P, obj_from_bm, smooth, finish, new_root, adopt, S

_T, _RZ, _RX, _RY, _frame = K._T, K._RZ, K._RX, K._RY, K._frame
_box, _door, _front, _lathe, _sweep, _prism, _rrect, _loft = K._box, K._door, K._front, K._lathe, K._sweep, K._prism, K._rrect, K._loft
GEN = os.path.join(S, 'assets', 'gen', 'kitchen_v7')
ROOT = 'Kitchen v7 fitout'
WIN_X = (-2.9618, -1.4708)                     # kitchen window opening (v5 frame extents)
CEIL = 2.90
WT0, WT1 = 0.85, 0.90            # 5 cm terrazzo worktop (thick edge)
F1 = 0.846                       # base fronts top (under the thicker worktop)
DT, GAP, F0, PLINTH = K.DT, K.GAP, K.F0, K.PLINTH
WX0, WX1, WY = -3.469, 0.781, 7.627           # west wall x, east wall x, north wall y
NX0 = -2.942                                   # west end of the north run
RANGE_X0, RANGE_X1 = -0.778, 0.122             # range cooker slot
EY0 = 6.44                                     # south end of the east return
HOOD_X0, HOOD_X1 = -0.828, 0.172
IS_X0, IS_X1 = -1.77, -0.43                            # island body x; y set by _place_island()
SINK_WD = (0.56, 0.45)
IS_Y0 = IS_Y1 = TOP_IS = SINK_C = None
def _place_island(cy):
    """island centred on cy: 0.94 m deep terrazzo top, 0.65 m deep cabinet body, 0.27 m seating overhang to the south"""
    global IS_Y0, IS_Y1, TOP_IS, SINK_C
    TOP_IS = (IS_X0 - 0.02, IS_X1 + 0.02, cy - 0.50, cy + 0.47); IS_Y1 = cy + 0.47 - 0.02; IS_Y0 = IS_Y1 - 0.65   # 300 mm knee overhang
    SINK_C = ((IS_X0 + IS_X1) / 2, IS_Y1 - 0.06 - SINK_WD[1] / 2)
TALL_Y0, TALL_Y1, TALL_D = 4.22, 5.72, 0.64            # west tall bank
TALL_TOP = 2.70
RAFTERS_Y = (5.25, 6.10, 6.90)                         # restyle_v5a kitchen rafters (0.12 wide, z 2.74..2.90)
PENDANT_DX = (-0.58, 0.0, 0.58)                        # along the island axis

# ------------------------------------------------------------------------------------------------ materials
def _get(name): return bpy.data.materials.get(name)

def sage_paint(name='Sage paint', hexc='#9caf94'):
    """the SHARED sage (wet kitchen builds it first): re-authored to the greener end of the client band, #9caf94"""
    m = _get(name)
    if m:
        bc = P(m).inputs['Base Color']
        if not bc.links: bc.default_value = (*col(hexc), 1)
        return m
    m, nt, p = K._new(name); p.inputs['Base Color'].default_value = (*col(hexc), 1)
    vec = K._obj_coords(nt)
    nt.links.new(K._maprange(nt, K._noise(nt, vec, 3.0, 3.0), 0.40, 0.50, 0.3, 0.7), p.inputs['Roughness'])
    K._bump(nt, p, K._noise(nt, vec, 380.0, 1.0), 0.04, 0.0003)
    p.inputs['Coat Weight'].default_value = 0.06; p.inputs['Coat Roughness'].default_value = 0.3
    return m

def terrazzo(name='Terrazzo worktop', base='#e8e2d6'):
    """honed terrazzo: cream ground, grey / brown / charcoal / beige chips at three sizes + a fine speckle"""
    m = _get(name)
    if m: return m
    m, nt, p = K._new(name); vec = K._obj_coords(nt); L = nt.links
    c = col(base); out = K._ramp(nt, K._noise(nt, vec, 2.5, 4.0), [(0.3, tuple(v * 0.955 for v in c)), (0.7, c)])
    chip_cols = [(0.0, col('#9b958d')), (0.30, col('#8a6a4e')), (0.52, col('#5b544d')), (0.70, col('#c4b195')), (0.86, col('#b7aea2'))]
    for scale, thr, keep in ((300.0, 0.22, 0.55), (95.0, 0.22, 0.5), (38.0, 0.18, 0.4), (16.0, 0.13, 0.3)):
        v = nt.nodes.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = scale; v.inputs['Randomness'].default_value = 1.0; L.new(vec, v.inputs['Vector'])
        sep = nt.nodes.new('ShaderNodeSeparateColor'); L.new(v.outputs['Color'], sep.inputs[0])
        lt = nt.nodes.new('ShaderNodeMath'); lt.operation = 'LESS_THAN'; lt.inputs[1].default_value = thr; L.new(v.outputs['Distance'], lt.inputs[0])
        kp = nt.nodes.new('ShaderNodeMath'); kp.operation = 'LESS_THAN'; kp.inputs[1].default_value = keep; L.new(sep.outputs[1], kp.inputs[0])
        mk = nt.nodes.new('ShaderNodeMath'); mk.operation = 'MULTIPLY'; L.new(lt.outputs[0], mk.inputs[0]); L.new(kp.outputs[0], mk.inputs[1])
        r = nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.interpolation = 'CONSTANT'; els = r.color_ramp.elements
        while len(els) < len(chip_cols): els.new(0.5)
        for e, (pos, cc) in zip(els, chip_cols): e.position = pos; e.color = (*cc, 1)
        L.new(sep.outputs[0], r.inputs[0])
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; L.new(mk.outputs[0], mx.inputs[0]); L.new(out, mx.inputs[6]); L.new(r.outputs[0], mx.inputs[7]); out = mx.outputs[2]
    sp = K._ramp(nt, K._noise(nt, vec, 1400.0, 1.0), [(0.0, (0.35, 0.33, 0.31)), (0.28, (1, 1, 1))])
    mm = nt.nodes.new('ShaderNodeMix'); mm.data_type = 'RGBA'; mm.blend_type = 'MULTIPLY'; mm.inputs[0].default_value = 0.6; L.new(out, mm.inputs[6]); L.new(sp, mm.inputs[7])
    L.new(mm.outputs[2], p.inputs['Base Color'])
    L.new(K._maprange(nt, K._noise(nt, vec, 6.0, 2.0), 0.30, 0.40, 0.3, 0.7), p.inputs['Roughness'])
    K._bump(nt, p, K._noise(nt, vec, 900.0, 1.0), 0.03, 0.0002)
    return m

def antique_brass(name='Antique brass'):
    """the SHARED antique brass (r2 review): warm yellow brass #a88a55..#c2a46e (not copper-red), roughness 0.35-0.5, and a darker
    patina in recesses (ambient occlusion).  Re-authored in place when another module created it first."""
    m = _get(name)
    if m is None: m, nt, p = K._new(name)
    nt = m.node_tree
    if m.get('v7mk_brass') == 2: return m
    for n in list(nt.nodes): nt.nodes.remove(n)
    p = nt.nodes.new('ShaderNodeBsdfPrincipled'); out = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(p.outputs[0], out.inputs['Surface'])
    vec = K._obj_coords(nt); p.inputs['Metallic'].default_value = 1.0
    base = K._ramp(nt, K._noise(nt, vec, 60.0, 4.0, 0.6), [(0.3, (*col('#a88a55'),)), (0.7, (*col('#c2a46e'),))])
    ao = nt.nodes.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = 0.012; ao.samples = 8
    pat = nt.nodes.new('ShaderNodeMix'); pat.data_type = 'RGBA'; pat.inputs[7].default_value = (*col('#5c4a2a'), 1)
    inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; nt.links.new(ao.outputs['AO'], inv.inputs[1])
    nt.links.new(inv.outputs[0], pat.inputs[0]); nt.links.new(base, pat.inputs[6]); nt.links.new(pat.outputs[2], p.inputs['Base Color'])
    nt.links.new(K._maprange(nt, K._noise(nt, vec, 25.0, 3.0), 0.35, 0.50, 0.3, 0.7), p.inputs['Roughness'])
    m['v7mk_brass'] = 2; return m

def copper(name='Kitchen v7 copper'):
    m = _get(name)
    if m: return m
    m, nt, p = K._new(name); vec = K._obj_coords(nt); p.inputs['Metallic'].default_value = 1.0; p.inputs['Anisotropic'].default_value = 0.45
    nt.links.new(K._ramp(nt, K._noise(nt, vec, 40.0, 4.0, 0.6), [(0.25, (0.48, 0.25, 0.15)), (0.5, (0.72, 0.38, 0.24)), (0.75, (0.86, 0.48, 0.31))]), p.inputs['Base Color'])
    nt.links.new(K._maprange(nt, K._noise(nt, vec, 18.0, 3.0), 0.35, 0.45, 0.3, 0.7), p.inputs['Roughness'])
    hv = nt.nodes.new('ShaderNodeTexVoronoi'); hv.inputs['Scale'].default_value = 140.0; nt.links.new(vec, hv.inputs['Vector'])   # 5-10 mm hammer dimples
    K._bump(nt, p, hv.outputs['Distance'], 0.25, 0.0008)
    return m

def _clear_glass(name='Kitchen v7 clear glass'):
    m = _get(name)
    if m: return m
    return mat(name, '#ffffff', 0.02, 0.0, Transmission_Weight=1.0, IOR=1.5)

def _warm_emit(m, strength, kelvin=2700.0):
    """emission driven by a 2700 K blackbody node (idempotent)"""
    nt = m.node_tree; p = P(m)
    if not p.inputs['Emission Color'].links:
        bb = nt.nodes.new('ShaderNodeBlackbody'); bb.inputs['Temperature'].default_value = kelvin; nt.links.new(bb.outputs[0], p.inputs['Emission Color'])
    p.inputs['Emission Strength'].default_value = strength; return m

def _materials():
    M = {}
    M['sage'] = sage_paint(); M['terrazzo'] = terrazzo(); M['brass'] = antique_brass(); M['copper'] = copper()
    M['enamel'] = M['copper']                                                              # the kettle is copper
    M['steel'] = M['steel_satin'] = M['brass']                                             # client: no stainless / chrome on show
    M['range'] = mat('Kitchen v7 range cream enamel', '#e9e0cc', 0.22, 0.0, Coat_Weight=0.6, Coat_Roughness=0.08)
    M['fireclay'] = mat('Kitchen v7 fireclay', '#f1ede4', 0.14, 0.0, Coat_Weight=0.5, Coat_Roughness=0.06)
    M['hood_in'] = mat('Kitchen v7 hood liner', '#3a3a36', 0.6)
    M['glass'] = mat('Kitchen v7 black enamel', (0.012, 0.012, 0.013), 0.12, 0.0, Coat_Weight=0.6, Coat_Roughness=0.05)
    M['oven_glass'] = mat('Kitchen v7 oven glass', (0.006, 0.006, 0.007), 0.04, 0.0, Coat_Weight=0.8, Coat_Roughness=0.02)
    M['iron'] = add_bump(mat('Kitchen v7 cast iron', (0.018, 0.018, 0.02), 0.6), scale=700.0, strength=0.25, distance=0.0006)
    M['black'] = mat('Kitchen v7 black', (0.012, 0.012, 0.013), 0.45)
    M['oak'] = K.wood_material('Kitchen v7 oak', 'wood_oak_light', ['oak_veneer_01', 'oak_veneer_03'], '#b98a5a', tile=1.2, rough_add=0.1)
    M['teak_dark'] = K.wood_material('Kitchen v7 dark oak', 'wood_oak_dark', ['oak_veneer_03', 'oak_veneer_01'], '#5e4029', tile=0.8, rough_add=0.1)
    M['frame_wood'] = M['teak_dark']
    M['glass_clear'] = _clear_glass()
    M['enamel_in'] = mat('Kitchen v7 pendant enamel', '#f3eee2', 0.35)
    M['bulb'] = _warm_emit(mat('Kitchen v7 bulb', '#fff4e0', 0.5), 5.0)                    # frosted 2700 K glow, no white core
    M['spot'] = _warm_emit(mat('Kitchen v7 hood spot', '#fff4e0', 0.5), 1.8)                # hood LEDs read amber-warm, never white points
    M['cab_led'] = _warm_emit(mat('Kitchen v7 cabinet LED', '#fff4e0', 0.5), 14.0)
    M['cab_in'] = mat('Kitchen v7 cabinet interior', '#ece4d4', 0.7)
    M['flower'] = mat('Kitchen v7 white bloom', '#f3e8d2', 0.6, 0.0, Subsurface_Weight=0.35, Subsurface_Radius=(0.9, 0.6, 0.35))   # warm cream petals, warm translucency
    M['euc'] = mat('Kitchen v7 eucalyptus', '#7f9584', 0.55, 0.0, Sheen_Weight=0.3)
    M['frosted'] = _warm_emit(mat('Kitchen v7 frosted glass', '#f6efe2', 0.45, 0.0, Transmission_Weight=0.6), 1.5)
    for k, c in (('ivory', '#f1eadb'), ('terra', '#c17a58'), ('ochre', '#cb9a3f'), ('sage', '#8f9c7c')): M['glaze_' + k] = K.glaze_material('Kitchen glaze ' + k, c)
    M['terracotta'] = add_bump(mat('Kitchen v7 terracotta', '#b9663f', 0.88), scale=260.0, strength=0.35, distance=0.0012, detail=4.0)
    M['soil'] = add_bump(mat('Kitchen v7 soil', '#2a1d14', 1.0), scale=120.0, strength=0.8, distance=0.004, detail=5.0)
    for k, c in (('leaf', '#3f6a2e'), ('leaf2', '#557d3a')):
        M[k] = mat('Kitchen v7 ' + k, c, 0.45, 0.0, Subsurface_Weight=0.12, Sheen_Weight=0.15)
    M['stem'] = mat('Kitchen v7 stem', '#6e8f3e', 0.6)
    M['lemon'] = K.peel_material('Kitchen lemon', '#e6c63c', '#d9b02a', 0.42, 0.25, 900.0)
    M['cream'] = add_bump(mat('Kitchen v7 cream seat', '#ebe3d2', 0.92, 0.0, Sheen_Weight=0.5, Sheen_Roughness=0.4), scale=900.0, strength=0.25, distance=0.0008)
    M['win'] = mat('Kitchen v7 window paint', '#ece8de', 0.45)
    M['mustard'] = add_bump(mat('Kitchen v7 mustard velvet', '#b3821f', 0.8, 0.0, Sheen_Weight=0.25, Sheen_Roughness=0.4, Sheen_Tint=(*col('#d9a441'), 1.0)), scale=1100.0, strength=0.2, distance=0.0006)
    M['glaze_indigo'] = K.glaze_material('Kitchen glaze indigo', '#2c3f73')
    M['teak'] = K.wood_material('Kitchen v7 old teak', 'wood_oak_dark', ['oak_veneer_03', 'oak_veneer_01'], '#8a5a30', tile=0.9, rough_mul=0.95, rough_add=0.15)
    M['mustard'] = _ajrakh_print()                                                                  # patterned hero: hand-block print stool seats
    return M

# ------------------------------------------------------------------------------------------------ cabinet runs
def _north_run(B):
    """base units under the window (west of the range) + corner + east return, terrazzo tops, range splash"""
    FN = _frame(NX0, WY, 0); LN = 0.172 - NX0; yn = -(WY - 7.043 - K.OVER); ep, post = 0.018, 0.06
    r0, r1 = RANGE_X0 - NX0, RANGE_X1 - NX0
    K._base_units(B, FN, ep, [('dl', 0.60, 1, 1, False, 'L'), ('dl', 0.90, 2, 2), ('dr3', r0 - ep - 1.50)], yn, key='sage')
    B.add('sage', _box(0, ep, yn, 0, 0, WT0 - 0.001, bevel=0.0015), FN)
    # carcass (seen only through gaps) and plinth, interrupted by the range
    for a, b in ((ep, r0 - 0.004), (r1 + 0.004, LN + K.OVER + DT + 0.0015)):
        B.add('sage', _box(a, b, yn + DT + 0.0015, 0, PLINTH, WT0 - 0.001), FN)
        B.add('sage', _box(a, b, yn + 0.05, 0, 0, PLINTH), FN)
    # east return
    LE = WY - EY0; FE = _frame(WX1, WY, -90); ye = -(WX1 - 0.172 - K.OVER)
    K._base_units(B, FE, -yn + post, [('dl', LE - ep - (-yn + post), 1, 1)], ye, key='sage')
    B.add('sage', _box(LE - ep, LE, ye, 0, 0, WT0 - 0.001, bevel=0.0015), FE)
    B.add('sage', _box(0, LE - ep, ye + DT + 0.0015, 0, PLINTH, WT0 - 0.001), FE); B.add('sage', _box(0, LE - ep, ye + 0.05, 0, 0, PLINTH), FE)
    x1, y1, g = 0.172 + K.OVER, 7.043 + K.OVER, 0.0015
    B.add('sage', _prism([(x1 - post + g, y1), (x1, y1), (x1, y1 - post + g), (x1 + DT, y1 - post + g), (x1 + DT, y1 + DT), (x1 - post + g, y1 + DT)], F0, F1))
    # terrazzo tops: west piece and the corner L, a 5 mm gap each side of the range
    yf = 7.043 - K.OVER
    pw, fw_ = K._fillet([(NX0 - K.OVER, WY), (NX0 - K.OVER, yf), (RANGE_X0 - 0.005, yf), (RANGE_X0 - 0.005, WY)], [0, 0.006, 0, 0], [True, True, True, False])
    B.add('terrazzo', _prism(pw, WT0, WT1, top_r=0.004, bot_r=0.002, exposed=fw_))
    xs = 0.172 - K.OVER
    pts = [(RANGE_X1 + 0.005, WY), (RANGE_X1 + 0.005, yf), (xs, yf), (xs, EY0 - K.OVER), (WX1, EY0 - K.OVER), (WX1, WY)]
    B.add('terrazzo', _prism(pts, WT0, WT1, top_r=0.004, bot_r=0.002, exposed=[True, True, True, True, False, False]))
    # terrazzo splashback, full length: 0.6 m high, under the window sill, up to the hood behind the range, returning on the east wall
    t, top = 0.015, 1.50; wx0, wx1 = WIN_X[0] - 0.06, WIN_X[1] + 0.06; wb = _win_box(); zsill = (wb[4] if wb else 1.10) - 0.001   # up to the sill nosing
    segs = [(NX0 - K.OVER, wx0, top), (max(NX0 - K.OVER, wx0), wx1, zsill), (wx1, HOOD_X0, top), (HOOD_X0, HOOD_X1, 1.62), (HOOD_X1, WX1 - t, top)]
    for a, b, zt in segs:
        if b - a > 0.01: B.add('terrazzo', _box(a, b, WY - t, WY, WT1, zt, bevel=0.002))
    B.add('terrazzo', _box(WX1 - t, WX1, EY0 - K.OVER, WY, WT1, top, bevel=0.002))

def _range(B):
    """90 cm stainless range cooker: 4 burners on a black enamel spill tray, cast iron grates, 5 knobs, single oven with window"""
    x0, x1 = RANGE_X0 + 0.002, RANGE_X1 - 0.002; yf, yb = 7.02, WY - 0.025; cx = (x0 + x1) / 2
    B.add('range', _box(x0, x1, yf + 0.03, yb, 0.10, 0.885, bevel=0.003))                       # body
    B.add('black', _box(x0 + 0.03, x1 - 0.03, yf + 0.06, yb - 0.02, 0.0, 0.10))                  # recessed plinth
    B.add('range', _box(x0, x1, yf + 0.005, yb, 0.885, 0.897, bevel=0.003))                     # cooktop frame
    B.add('range', _box(x0, x1, yb - 0.04, yb, 0.897, 0.99, bevel=0.003))                       # backguard
    B.add('range', _box(x0, x1, yf, yf + 0.032, 0.765, 0.885, bevel=0.004))                     # control panel
    B.add('range', _box(x0 + 0.004, x1 - 0.004, yf - 0.003, yf + 0.03, 0.13, 0.755, bevel=0.006))  # oven door
    B.add('brass', _box(x0 + 0.01, x1 - 0.01, yf - 0.0035, yf - 0.001, 0.762, 0.768, bevel=0.001, seg=1))  # trim line
    B.add('oven_glass', _box(cx - 0.30, cx + 0.30, yf - 0.0045, yf, 0.27, 0.60, bevel=0.004))
    K._bar_handle(B, _T(), (cx - 0.36, yf - 0.003, 0.705), (cx + 0.36, yf - 0.003, 0.705), (0, -1, 0), r=0.0095, standoff=0.045, inset=0.04, key='brass')
    for i in range(5):
        kx = cx + (i - 2) * 0.155
        B.add('brass', K._knob(0.021), _T(kx, yf, 0.825))
    return K._hob(B, cx, (yf + yb - 0.04) / 2 + 0.005, 0.80, 0.50, 0.897)

def _hood(B):
    """sage-painted plaster hood: mantel box with a bead and a stepped cornice, sloped shoulder, chimney to the ceiling"""
    x0, x1, yb = HOOD_X0, HOOD_X1, WY; d = 0.55; y0 = yb - d; zb, zt = 1.62, 1.86
    B.add('sage', _box(x0 - 0.012, x1 + 0.012, y0 - 0.012, yb, zb, zb + 0.035, bevel=0.008))      # bottom bead
    B.add('sage', _box(x0, x1, y0, yb, zb + 0.03, zt, bevel=0.004))
    for k, (dz0, dz1, pr) in enumerate(((0.0, 0.025, 0.012), (0.025, 0.05, 0.026), (0.05, 0.07, 0.038))):
        B.add('sage', _box(x0 - pr, x1 + pr, y0 - pr, yb, zt + dz0, zt + dz1, bevel=0.005))
    zs = zt + 0.07; cw, cd = 0.62, 0.36; cx = (x0 + x1) / 2
    lo = [(x0 + 0.01, y0 + 0.01, zs), (x1 - 0.01, y0 + 0.01, zs), (x1 - 0.01, yb, zs), (x0 + 0.01, yb, zs)]
    hi = [(cx - cw / 2, yb - cd, 2.24), (cx + cw / 2, yb - cd, 2.24), (cx + cw / 2, yb, 2.24), (cx - cw / 2, yb, 2.24)]
    # full-width chimney breast set back on the cornice ledge, to the ceiling, crown running into the wall cabinets' crowns
    B.add('sage', _box(x0, x1, yb - cd, yb, zs, CEIL - 0.001, bevel=0.003))
    B.add('sage', _box(x0 - 0.012, x1 + 0.012, yb - cd - 0.012, yb, CEIL - 0.041, CEIL - 0.001, bevel=0.004))
    # underside: steel liner, baffle slats and two spots
    B.add('hood_in', _box(x0 + 0.03, x1 - 0.03, y0 + 0.03, yb - 0.03, zb - 0.002, zb + 0.004))
    for i in range(10):
        sx = x0 + 0.08 + (x1 - x0 - 0.16) * i / 9; B.add('hood_in', _box(sx - 0.012, sx + 0.012, y0 + 0.13, yb - 0.08, zb - 0.0045, zb - 0.0015))
    B.add('spot', _box(x0 + 0.08, x1 - 0.08, y0 + 0.058, y0 + 0.074, zb + 0.008, zb + 0.010))          # opal 2700 K strip up in an 18 mm channel
    B.add('sage', _box(x0 + 0.03, x1 - 0.03, y0 + 0.03, y0 + 0.046, zb - 0.012, zb + 0.002, bevel=0.002))   # 12 mm lip hides it: only a warm wash shows

def _corner_shelf(B, M, rng):
    """two oak shelves in the NE corner beside the hood, antique-brass brackets, a few pots"""
    x0, x1, d = HOOD_X1 + 0.03, WX1, 0.26; y0 = WY - d
    for z in (1.66,):                                                                           # one short oak shelf by the hood (wall cabinet above)
        B.add('oak', _box(x0, x1, y0, WY, z - 0.05, z, bevel=0.005))
        for bx in (x0 + 0.10, x1 - 0.12):
            B.add('brass', _box(bx - 0.008, bx + 0.008, WY - 0.006, WY, z - 0.18, z - 0.05, bevel=0.002))
            B.add('brass', _box(bx - 0.007, bx + 0.007, y0 + 0.03, WY - 0.006, z - 0.056, z - 0.05, bevel=0.001, seg=1))
            B.add('brass', _sweep([(bx, WY - 0.004, z - 0.16), (bx, y0 + 0.06, z - 0.056)], 0.005, 8))
    # lower shelf: stacked cream bowls + a tall cream jug; top shelf: one trailing plant + a cream vase
    bowl = lambda r, hh: [(0.0, 0.0), (r * 0.42, 0.0), (r * 0.45, 0.004), (r * 0.82, hh * 0.55), (r, hh), (r - 0.003, hh + 0.001), (r * 0.80, hh * 0.56), (r * 0.42, 0.008), (0.0, 0.007)]
    for i in range(3): B.add('glaze_ivory', _lathe(bowl(0.085, 0.07), 32), _T(x0 + 0.16, y0 + 0.13, 1.66 + i * 0.026))
    B.add('glaze_ivory', _lathe([(0.0, 0.0), (0.055, 0.0), (0.075, 0.07), (0.072, 0.16), (0.05, 0.22), (0.052, 0.26), (0.047, 0.262), (0.044, 0.225), (0.0, 0.225)], 32), _T(x0 + 0.40, y0 + 0.13, 1.66))

def _cap_over(x0, x1, y0, y1):
    """underside of the lowest ceiling member (rafter / plate / trimmer / header) over a footprint, else the ceiling; minus a 10 mm shadow gap"""
    z = CEIL
    for o in bpy.data.objects:
        n = o.name.lower()
        if o.type != 'MESH' or n.startswith('kitchen v7') or not any(k in n for k in ('rafter', 'beam', 'plate', 'header', 'girder', 'trimmer')) or 'spot' in n: continue
        cs = [o.matrix_world @ Vector(c) for c in o.bound_box]
        ox0, ox1, oy0, oy1, oz0 = min(c.x for c in cs), max(c.x for c in cs), min(c.y for c in cs), max(c.y for c in cs), min(c.z for c in cs)
        if oz0 < 2.3 or ox1 <= x0 or ox0 >= x1 or oy1 <= y0 or oy0 >= y1: continue
        z = min(z, oz0)
    return z - 0.010 if z < CEIL else CEIL - 0.001

def _wall_cabinet(B, x0, x1, z0, depth=0.33, hinge=('L', 'R'), zd=None):
    """sage inset-Shaker wall cabinet on the north wall, x0..x1, doors from z0 to zd (one line for a pair); above the doors a sage
    scribe + crown runs to the ceiling line, stepped 10 mm under any plate / rafter that crosses part of the footprint"""
    F = _frame(0.0, WY, 0); yf = -(depth + DT); yc = -depth + 0.0015; fy0 = WY - depth - 0.06
    cuts = sorted({x0, x1} | {c for o in bpy.data.objects if o.type == 'MESH' and not o.name.lower().startswith('kitchen v7')
                               and any(k in o.name.lower() for k in ('rafter', 'plate', 'trimmer', 'header', 'girder')) and 'spot' not in o.name.lower()
                               for c in (lambda cs: (min(v.x for v in cs), max(v.x for v in cs)))([o.matrix_world @ Vector(b) for b in o.bound_box])
                               if x0 + 0.02 < c < x1 - 0.02})
    segs = [(a, b, _cap_over(a, b, fy0, WY)) for a, b in zip(cuts, cuts[1:])]
    zd = zd or min(z for _a, _b, z in segs) - 0.04
    B.add('sage', _box(x0 + 0.002, x1 - 0.002, yc, 0, z0, zd, bevel=0.003), F)                                # carcass
    B.add('sage', _box(x0, x1, yf - 0.004, -0.017, z0 - 0.018, z0, bevel=0.003), F)                           # bottom rail (clear of the splashback)
    for a, b, zt in segs:                                                                                        # scribe + one continuous crown
        ca, cb = max(WX0, a - (0.012 if a == x0 else 0)), min(WX1, b + (0.012 if b == x1 else 0))
        B.add('sage', _box(ca, cb, yf - 0.012, 0, zd, zt, bevel=0.003), F)
    n = len(hinge); w = (x1 - x0) / n
    for i, hg in enumerate(hinge):
        a, b = x0 + i * w, x0 + (i + 1) * w
        _front(B, F, a, b, z0 + 0.003, zd - 0.003, yf, 'sage', hw='knob', hinge=hg, knob_z=0.07)
    return max(z for _a, _b, z in segs)

def _corner_tall(B, x0=WX0, x1=-3.045, depth=0.60):
    """full-height sage broom / spice unit in the NW corner bay beside the window (plinth, two shaker doors, crown to the plate line)"""
    F = _frame(0.0, WY, 0); yf = -(depth + DT); yc = -depth + 0.0015; zt = _cap_over(x0, x1, WY - depth - 0.03, WY)
    B.add('sage', _box(x0 + 0.002, x1, yc, 0, PLINTH, zt - 0.04, bevel=0.003), F)
    B.add('sage', _box(x0 + 0.002, x1 - 0.002, yf + 0.05, yc, 0.0, PLINTH), F)
    B.add('sage', _box(x0 + 0.002, x1 + 0.006, yf - 0.012, 0, zt - 0.04, zt, bevel=0.004), F)
    B.add('sage', _box(x1 - 0.002, x1 + 0.016, yf, 0, PLINTH, zt - 0.04, bevel=0.003), F)                     # exposed end panel
    _front(B, F, x0 + 0.002, x1, F0, zt - 0.043, yf, 'sage', hw='knob', hinge='L', knob_z=1.05 - F0, rails=(1.25,))   # one tall door, knob at 1.05 m
    return zt

# ------------------------------------------------------------------------------------------------ plants
def _plant(B, T, rng, pot_r=0.072, pot_h=0.12, stems=9, hmin=0.11, hmax=0.21, leaf=0.052, trailing=False, saucer=True):
    """terracotta pot + leafy plant, base centre at T"""
    k = pot_r / 0.072; h = pot_h
    if saucer: B.add('terracotta', _lathe([(0.0, 0.0), (0.078 * k, 0.0), (0.080 * k, 0.003), (0.080 * k, 0.010), (0.076 * k, 0.013), (0.070 * k, 0.008), (0.0, 0.008)], 28), T)
    pot = [(0.0, 0.008), (0.048 * k, 0.008), (0.050 * k, 0.010), (0.066 * k, h * 0.84), (0.071 * k, h * 0.86), (0.072 * k, h), (0.070 * k, h + 0.003), (0.064 * k, h + 0.003), (0.063 * k, h - 0.003), (0.060 * k, h * 0.87), (0.0, h * 0.87)]
    B.add('terracotta', _lathe(pot, 28), T); zs = h - 0.01
    B.add('soil', _lathe([(0.061 * k, zs - 0.006), (0.058 * k, zs), (0.03 * k, zs + 0.003), (0.0, zs + 0.004)], 20), T)
    for s in range(stems):
        a = rng.uniform(0, 6.28); r0 = rng.uniform(0.0, 0.035 * k); hgt = rng.uniform(hmin, hmax); la = a + rng.uniform(-0.5, 0.5)
        base = Vector((r0 * math.cos(a), r0 * math.sin(a), zs))
        if trailing and s % 2 == 0:
            out = pot_r + rng.uniform(0.02, 0.05); drop = rng.uniform(0.12, 0.32)
            path = [base, base + Vector((0.5 * out * math.cos(la), 0.5 * out * math.sin(la), 0.04)), Vector((out * math.cos(la), out * math.sin(la), zs + 0.02)),
                    Vector(((out + 0.02) * math.cos(la), (out + 0.02) * math.sin(la), zs - drop * 0.5)), Vector(((out + 0.03) * math.cos(la), (out + 0.03) * math.sin(la), zs - drop))]
        else:
            lean = rng.uniform(0.01, 0.06) * (0.5 + r0 / (0.035 * k + 1e-6))
            path = [base + Vector((lean * math.cos(la) * t * t, lean * math.sin(la) * t * t, hgt * t)) for t in (0, 0.25, 0.5, 0.75, 1.0)]
        B.add('stem', _sweep(path, [0.0024, 0.0021, 0.0018, 0.0015, 0.0011], 6, caps=False), T)
        n = 5 if trailing and s % 2 == 0 else (4 if hgt > 0.15 else 3); az = rng.uniform(0, 180)
        for j in range(n):
            t = 0.3 + 0.7 * j / (n - 1); seg = min(int(t * 4), 3); f = t * 4 - seg; p = path[seg].lerp(path[seg + 1], f)
            size = rng.uniform(0.8, 1.15) * (0.7 if j == n - 1 else 1.0)
            for side in (0, 180):
                B.add('leaf' if rng.random() < 0.6 else 'leaf2', K._leaf(leaf * size, leaf * 0.66 * size, droop=rng.uniform(0.1, 0.4)),
                      T @ _T(*p) @ _RZ(az + 90 * j + side + rng.uniform(-20, 20)) @ _RY(-rng.uniform(10, 45)))

# ------------------------------------------------------------------------------------------------ west tall bank: glazed dresser + fridge housing
def _glazed_door(B, D, w, h, f=0.055, bars=2, key='sage'):
    t = DT; e = 0.0018
    for a, b in ((-w / 2, -w / 2 + f), (w / 2 - f, w / 2)): B.add(key, _box(a, b, 0, t, 0, h, bevel=e), D)
    for z0, z1 in ((0, f + 0.01), (h - f, h)): B.add(key, _box(-w / 2 + f, w / 2 - f, 0, t, z0, z1, bevel=e), D)
    lo, hi = f + 0.01, h - f
    for i in range(1, bars + 1):
        z = lo + (hi - lo) * i / (bars + 1); B.add(key, _box(-w / 2 + f - 0.001, w / 2 - f + 0.001, 0.003, t - 0.004, z - 0.009, z + 0.009, bevel=0.002), D)
    B.add('glass_clear', _box(-w / 2 + f - 0.002, w / 2 - f + 0.002, t / 2 - 0.0015, t / 2 + 0.0015, lo - 0.002, hi + 0.002), D)

def _beams():
    """ceiling beams over the kitchen (v5 'Kitchen – rafter*' or the ceiling agent's beams): [(x0, x1, y0, y1, z_bottom)] in world space"""
    out = []
    for o in bpy.data.objects:
        n = o.name.lower()
        if o.type != 'MESH' or not ('rafter' in n or 'beam' in n) or n.startswith('kitchen v7'): continue
        cs = [o.matrix_world @ Vector(c) for c in o.bound_box]
        x0, x1, y0, y1, z0, z1 = min(c.x for c in cs), max(c.x for c in cs), min(c.y for c in cs), max(c.y for c in cs), min(c.z for c in cs), max(c.z for c in cs)
        if z1 < 2.5 or z0 < 2.3 or x1 < WX0 or x0 > WX1 or y1 < 4.02 or y0 > WY: continue
        if (x1 - x0) > 1.0 and (y1 - y0) < 0.4: out.append((x0, x1, y0, y1, z0))       # runs east-west across the kitchen
    if not out:
        out = [(WX0 + 0.03, WX1 - 0.03, y - 0.06, y + 0.06, 2.74) for y in RAFTERS_Y]
    return out

def _south_wall_y():
    """y of a wall face closing the kitchen's south side behind the tall bank (the v7 arch pier), or None when that side is open"""
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); best = None
    for x in (-3.35, -3.1, -2.9):
        for z in (0.5, 1.5):
            hit, loc, _n, _i, o, _m = bpy.context.scene.ray_cast(dg, Vector((x, 4.6, z)), Vector((0, -1, 0)), distance=0.6)
            if not hit or o.name.startswith('Kitchen v7'): return None
            best = loc.y if best is None else max(best, loc.y)
    return best if best is not None and 4.0 < best < TALL_Y0 + 0.02 else None

def _ceiling_members(y0, xf):
    """ceiling members over the bank (rafters, plates, trimmers, headers, girders): [(name, x0, x1, y0, y1, soffit)] in world space"""
    out = []
    for o in bpy.data.objects:
        n = o.name.lower()
        if o.type != 'MESH' or n.startswith('kitchen v7') or not any(k in n for k in ('rafter', 'beam', 'plate', 'header', 'girder', 'trimmer')) or 'spot' in n: continue
        cs = [o.matrix_world @ Vector(c) for c in o.bound_box]
        ox0, ox1, oy0, oy1, oz0 = min(c.x for c in cs), max(c.x for c in cs), min(c.y for c in cs), max(c.y for c in cs), min(c.z for c in cs)
        if oz0 < 2.3 or ox1 < WX0 - 0.01 or ox0 > xf or oy1 < y0 - 0.07 or oy0 > TALL_Y1 + 0.07: continue
        out.append((o.name, ox0, ox1, oy0, oy1, oz0))
    return out

def _tall_bank(B, rng):
    global TALL_TOP
    wall = _south_wall_y(); y0 = wall + 0.004 if wall else TALL_Y0
    FW = _frame(WX0, y0, 90); L = TALL_Y1 - y0; yf = -(TALL_D + DT); yc = -TALL_D + 0.0015; mid = L - 0.75; e = 0.02
    # beams package (K): when a teak plate / trimmer runs over the bank, the plate IS the ceiling line there: the crown stops 10 mm under
    # the lowest member over the bank body, so nothing of the bank rises above any plate / rafter soffit
    xf = WX0 + TALL_D + DT + 0.07; members = _ceiling_members(y0, xf); xb = WX0 + TALL_D + DT
    capped = any(('tall bank' in m[0].lower() or 'trimmer' in m[0].lower()) for m in members)
    over = [m for m in members if m[1] < xb + 0.06 and m[2] > WX0 and m[3] < TALL_Y1 and m[4] > y0]
    ZCAP = (min(m[5] for m in over) - 0.010) if (capped and over) else None
    TALL_TOP = (ZCAP - 0.06) if ZCAP else 2.70
    # end panels (full-height shaker panels) at both ends
    for x, rot in ((0.0, -90), (L, 90)): B.add('sage', _door(TALL_D + DT, TALL_TOP, rails=(1.0,)), FW @ _T(x, yf / 2, 0) @ _RZ(rot))
    B.add('sage', _box(e, L - e, yf + 0.05, 0, 0, PLINTH), FW)
    # dresser: lower solid carcass, hollow glazed top
    a, b = e, mid; c = (a + b) / 2
    B.add('sage', _box(a, b + 0.009, yc, 0, PLINTH, 1.06), FW)
    _front(B, FW, a, c, F0, 0.92, yf, 'sage', hw='knob', hinge='L'); _front(B, FW, c, b, F0, 0.92, yf, 'sage', hw='knob', hinge='R')
    _front(B, FW, a, c, 0.923, 1.08, yf, 'sage', shaker=False, hw='cup'); _front(B, FW, c, b, 0.923, 1.08, yf, 'sage', shaker=False, hw='cup')
    B.add('cab_in', _box(a, b, -0.02, 0, 1.06, TALL_TOP), FW)                                   # back (cream interior)
    B.add('sage', _box(b - 0.009, b + 0.009, yc, 0, 1.06, TALL_TOP), FW)                        # divider
    B.add('sage', _box(a, b, yc, 0, TALL_TOP - 0.022, TALL_TOP), FW)                            # top
    hgl = TALL_TOP - 0.003 - 1.083; lo, hi = 0.065, hgl - 0.055; zsh = [1.083 + lo + (hi - lo) * i / 3 + 0.009 for i in (1, 2)]
    for z in zsh: B.add('cab_in', _box(a, b - 0.009, yc + 0.03, -0.02, z - 0.02, z, bevel=0.002), FW)
    for z in zsh + [TALL_TOP - 0.022]:                                                          # warm strip in a channel behind a 25 mm lip
        B.add('cab_led', _box(a + 0.02, b - 0.03, yc + 0.045, yc + 0.06, z - 0.023, z - 0.02), FW)
        B.add('cab_in', _box(a + 0.002, b - 0.011, yc + 0.03, yc + 0.042, z - 0.045, z - 0.018, bevel=0.002), FW)
    z0s, z1s, z2s = 1.06, zsh[0], zsh[1]
    for xx, hinge in ((a, 'L'), (c, 'R')):
        w = c - a - GAP; D = FW @ _T(xx + (c - a) / 2, yf, 1.083); _glazed_door(B, D, w, TALL_TOP - 0.003 - 1.083)
        kx = (w / 2 - 0.0275) * (1 if hinge == 'L' else -1); B.add('brass', K._knob(), D @ _T(kx, 0, 0.11))
    # crockery behind the glass (few pieces)
    plate = [(0.0, 0.0), (0.06, 0.0), (0.065, 0.004), (0.11, 0.012), (0.125, 0.02), (0.122, 0.022), (0.105, 0.016), (0.06, 0.008), (0.0, 0.006)]
    for i in range(5): B.add('glaze_ivory', _lathe(plate, 32), FW @ _T(0.25, -0.30, z0s + i * 0.016) @ _RZ(i * 31))
    bowl = lambda r, hh: [(0.0, 0.0), (r * 0.42, 0.0), (r * 0.45, 0.004), (r * 0.82, hh * 0.55), (r, hh), (r - 0.003, hh + 0.001), (r * 0.80, hh * 0.56), (r * 0.42, 0.008), (0.0, 0.007)]
    for i in range(3): B.add('glaze_indigo', _lathe(bowl(0.075, 0.065), 28), FW @ _T(0.55, -0.30, z0s + i * 0.03))
    for jx, r, h, g in ((0.17, 0.055, 0.20, 'glaze_ivory'), (0.33, 0.05, 0.16, 'glaze_sage'), (0.58, 0.06, 0.13, 'glaze_ochre')):
        p = FW @ Vector((jx, -0.30, z1s)); K._jar(B, p.x, p.y, p.z, r, h, g)
    for i in range(3): B.add('glaze_sage', _lathe(bowl(0.08, 0.06), 28), FW @ _T(0.30, -0.30, z2s + i * 0.028))
    B.add('glaze_ivory', _lathe([(0.0, 0.0), (0.05, 0.0), (0.07, 0.08), (0.06, 0.18), (0.04, 0.22), (0.045, 0.25), (0.0, 0.25)], 28), FW @ _T(0.55, -0.30, z2s))
    # fridge housing: freezer drawer, tall fridge door with a bar handle, top box
    a, b = mid + 0.009, L - e
    B.add('sage', _box(a, b, yc, 0, PLINTH, TALL_TOP), FW)
    _front(B, FW, a, b, F0, 0.78, yf, 'sage', hw='cup')
    _front(B, FW, a, b, 0.783, 2.10, yf, 'sage', hw='knob', hinge='R', knob_z=1.05 - 0.783)       # one knob on the opening stile at 1.05 m
    _front(B, FW, a, b, 2.103, TALL_TOP - 0.003, yf, 'sage', hw='knob', hinge='R', knob_z=0.07)
    if ZCAP:                                                                                    # crown up to the plate line, 10 mm shadow gap
        for z0, z1, pr in ((TALL_TOP, TALL_TOP + 0.03, 0.012), (TALL_TOP + 0.03, ZCAP, 0.03)):
            B.add('sage', _box(0.0 if wall else -pr, L + pr, yf - pr, 0.0, z0, z1, bevel=0.004), FW)
        return
    # no plate: stepped cornice up to the ceiling, scribed round every ceiling member over the bank (rafters, wall plates, arch plate)
    g = 0.006; obs = [(oy0 - y0 - g, oy1 - y0 + g, WX0 - ox1 - g, WX0 - ox0 + g, oz0) for _n, ox0, ox1, oy0, oy1, oz0 in members]   # local x0, x1, y0, y1, soffit
    zb = max(TALL_TOP + 0.02, min([n[4] for n in obs] + [2.74]) - 0.002)
    def cut(rects, o):
        ox0, ox1, oy0, oy1 = o; out = []
        for x0, x1, y0_, y1 in rects:
            if ox1 <= x0 or ox0 >= x1 or oy1 <= y0_ or oy0 >= y1: out.append((x0, x1, y0_, y1)); continue
            out += [r for r in ((x0, ox0, y0_, y1), (ox1, x1, y0_, y1), (max(x0, ox0), min(x1, ox1), y0_, oy0), (max(x0, ox0), min(x1, ox1), oy1, y1))
                    if r[1] - r[0] > 0.01 and r[3] - r[2] > 0.01]
        return out
    for z0, z1, pr in ((TALL_TOP, zb, 0.012), (zb, 2.80, 0.03), (2.80, 2.86, 0.045), (2.86, CEIL - 0.001, 0.056)):
        rects = [(0.0 if wall else -pr, L + pr, yf - pr, 0.0)]
        for o in obs:
            if z1 > o[4] + 0.002: rects = cut(rects, o[:4])
        for x0, x1, y0_, y1 in rects: B.add('sage', _box(x0, x1, y0_, y1, z0, z1, bevel=0.004), FW)

# ------------------------------------------------------------------------------------------------ island
def _island(B, rng):
    L, D = IS_X1 - IS_X0, IS_Y1 - IS_Y0; F = _frame(IS_X1, IS_Y0, 180); yf = -D; e = DT
    for x, rot in ((0.0, -90), (L, 90)): B.add('sage', _door(D, F1 - 0.0), F @ _T(x, -D / 2, 0.0) @ _RZ(rot))
    u = (L - 2 * e); w1 = 0.36; w2 = u - 2 * w1
    K._base_units(B, F, e, [('dl', w1, 1, 1, False, 'R'), ('dl', w2, 1, 2, True), ('dl', w1, 1, 1, False, 'L')], yf, key='sage')
    xs = e
    B.add('sage', _box(e, L - e, -0.004, 0.0, PLINTH, WT0 - 0.001, bevel=0.002), F)                 # seating side: plain sage knee panel (no doors)
    B.add('sage', _box(e, L - e, -0.012, 0.0, 0.0, PLINTH, bevel=0.002), F)
    for cxr in (0.16, L / 2, L - 0.16):                                                         # old-teak corbels under the 300 mm overhang
        bm = bmesh.new(); prof = [(0.0, WT0 - 0.30), (0.0, WT0 - 0.001), (0.27, WT0 - 0.001), (0.27, WT0 - 0.035), (0.16, WT0 - 0.07), (0.07, WT0 - 0.15), (0.03, WT0 - 0.24)]
        vs0 = [bm.verts.new((cxr - 0.022, yy, zz)) for yy, zz in prof]; vs1 = [bm.verts.new((cxr + 0.022, yy, zz)) for yy, zz in prof]   # local +y = seating side
        bm.faces.new(vs0[::-1]); bm.faces.new(vs1)
        for i in range(len(prof)): j = (i + 1) % len(prof); bm.faces.new((vs0[i], vs0[j], vs1[j], vs1[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); B.add('teak', bm, F)
    g = 0.0015; yc0, yc1 = yf + DT + g, -DT - g
    sx = IS_X1 - SINK_C[0]; sy = -(SINK_C[1] - IS_Y0); hw, hd = SINK_WD[0] / 2 + 0.012, SINK_WD[1] / 2 + 0.012
    for a, b, c, d in ((e + g, sx - hw, yc0, yc1), (sx - hw, sx + hw, yc0, sy - hd), (sx - hw, sx + hw, sy + hd, yc1), (sx + hw, L - e - g, yc0, yc1)):
        B.add('sage', _box(a, b, c, d, PLINTH, WT0 - 0.001), F)
    B.add('sage', _box(0.045, L - 0.045, yf + 0.05, -0.045, 0, PLINTH), F)
    x0, x1, y0, y1 = TOP_IS; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    B.add('terrazzo', _prism(_rrect(cx, cy, x1 - x0, y1 - y0, 0.01, 4), WT0, WT1, holes=[_rrect(SINK_C[0], SINK_C[1], SINK_WD[0], SINK_WD[1], 0.03, 5)], top_r=0.004, bot_r=0.002, hole_r=0.003))
    K._sink_bowl(B, SINK_C[0], SINK_C[1], w=SINK_WD[0], d=SINK_WD[1], z_top=WT0, key='fireclay')
    K._tap(B, SINK_C[0], SINK_C[1] - SINK_WD[1] / 2 - 0.065, WT1, key='brass', reach=0.22, rise=0.32, face=180)
    _flower_jug(B, IS_X1 - 0.22, TOP_IS[2] + 0.20, WT1, rng)

def _flower_jug(B, x, y, z, rng):
    """stoneware jug of white blooms and eucalyptus"""
    T = _T(x, y, z)
    B.add('glaze_ivory', _lathe([(0.0, 0.0), (0.06, 0.0), (0.085, 0.06), (0.088, 0.13), (0.065, 0.20), (0.05, 0.235), (0.056, 0.255), (0.051, 0.257), (0.045, 0.24), (0.0, 0.24)], 36), T)
    for k in range(14):
        a = rng.uniform(0, 6.28); lean = rng.uniform(0.08, 0.22); h = rng.uniform(0.30, 0.46); d = Vector((math.cos(a), math.sin(a), 0))
        path = [Vector((0, 0, 0.12)), Vector((0, 0, 0.24)) + d * 0.02, Vector((0, 0, 0.12 + h * 0.75)) + d * lean * 0.6, Vector((0, 0, 0.12 + h)) + d * lean]
        B.add('stem', _sweep(path, [0.0025, 0.0024, 0.002, 0.0018], 6, caps=False), T)
        if k % 2 == 0:
            for j in range(5):
                r = 0.026 + rng.uniform(-0.004, 0.006)
                c = path[3] + Vector((rng.uniform(-0.02, 0.02), rng.uniform(-0.02, 0.02), rng.uniform(-0.015, 0.01))) if j else path[3]
                if j: B.add('stem', _sweep([path[3] - (path[3] - path[2]).normalized() * 0.03, c + Vector((0, 0, 0.004))], 0.0015, 6), T)   # pedicel to the side bloom
                _bloom(B, T @ _T(*c) @ _RX(rng.uniform(-30, 30)) @ _RY(rng.uniform(-30, 30)), r * 1.15, rng)
        else:
            for j in range(6):
                t = 0.45 + 0.1 * j; seg = min(int(t * 3), 2); f = t * 3 - seg; p = path[seg].lerp(path[seg + 1], f)
                B.add('euc', K._leaf(0.04, 0.034, droop=0.1, cup=0.1), T @ _T(*p) @ _RZ(rng.uniform(0, 360)) @ _RY(-rng.uniform(5, 35)))

def _bloom(B, T, r, rng):
    """white chrysanthemum-like bloom: three rings of slim cupped petals round a small cream-green dome, opening upwards (+Z)"""
    bm = K._uvsphere(r * 0.22, 12, 8); bmesh.ops.scale(bm, vec=(1, 1, 0.6), verts=bm.verts); B.add('stem', bm, T @ _T(0, 0, r * 0.12))
    for ring, (n, L, tilt) in enumerate(((14, 1.0, 12), (11, 0.78, 38), (8, 0.55, 64))):
        off = rng.uniform(0, 360)
        for k in range(n):
            a = off + 360.0 * k / n + rng.uniform(-6, 6)
            B.add('flower', K._leaf(r * L * rng.uniform(0.9, 1.08), r * 0.36 * L, droop=0.08 + 0.1 * (ring == 0), cup=0.5, nu=5, nv=1),
                  T @ _T(0, 0, r * 0.06 * ring) @ _RZ(a) @ _RY(-tilt - rng.uniform(-6, 6)) @ _T(r * 0.08, 0, 0))

def _ajrakh_print(name='Kitchen v7 Ajrakh tile print'):
    """Ajrakh hand-block tile, ~70 mm repeat: indigo / madder-rust checker ground, mustard eight-point medallions, cream centre dots
    and indigo outlines (object space, scale 14 per m)"""
    m = _get(name)
    if m: return m
    m, nt, p = K._new(name); L = nt.links; vec = K._obj_coords(nt)
    def node(t, **kw):
        n = nt.nodes.new(t)
        for k, v in kw.items(): setattr(n, k, v)
        return n
    ch = node('ShaderNodeTexChecker'); ch.inputs['Scale'].default_value = 14.0; ch.inputs['Color1'].default_value = (*col('#26386a'), 1); ch.inputs['Color2'].default_value = (*col('#7e2e1f'), 1); L.new(vec, ch.inputs['Vector'])
    v = node('ShaderNodeTexVoronoi', feature='F1', distance='CHEBYCHEV'); v.inputs['Scale'].default_value = 14.0; v.inputs['Randomness'].default_value = 0.0; L.new(vec, v.inputs['Vector'])
    v2 = node('ShaderNodeTexVoronoi', feature='F1', distance='MANHATTAN'); v2.inputs['Scale'].default_value = 14.0; v2.inputs['Randomness'].default_value = 0.0; L.new(vec, v2.inputs['Vector'])
    star = node('ShaderNodeMath', operation='MINIMUM'); L.new(v.outputs['Distance'], star.inputs[0]); m2 = node('ShaderNodeMath', operation='MULTIPLY'); m2.inputs[1].default_value = 0.72; L.new(v2.outputs['Distance'], m2.inputs[0]); L.new(m2.outputs[0], star.inputs[1])
    med = node('ShaderNodeMath', operation='LESS_THAN'); med.inputs[1].default_value = 0.30; L.new(star.outputs[0], med.inputs[0])
    rim = node('ShaderNodeMath', operation='LESS_THAN'); rim.inputs[1].default_value = 0.35; L.new(star.outputs[0], rim.inputs[0])
    dot = node('ShaderNodeMath', operation='LESS_THAN'); dot.inputs[1].default_value = 0.06; L.new(v.outputs['Distance'], dot.inputs[0])
    c1 = node('ShaderNodeMix', data_type='RGBA'); c1.inputs[7].default_value = (*col('#1f2c55'), 1); L.new(ch.outputs['Color'], c1.inputs[6]); L.new(rim.outputs[0], c1.inputs[0])
    c2 = node('ShaderNodeMix', data_type='RGBA'); c2.inputs[7].default_value = (*col('#b3821f'), 1); L.new(c1.outputs[2], c2.inputs[6]); L.new(med.outputs[0], c2.inputs[0])
    c3 = node('ShaderNodeMix', data_type='RGBA'); c3.inputs[7].default_value = (*col('#ecdfc2'), 1); L.new(c2.outputs[2], c3.inputs[6]); L.new(dot.outputs[0], c3.inputs[0])
    L.new(c3.outputs[2], p.inputs['Base Color']); p.inputs['Roughness'].default_value = 0.85; p.inputs['Sheen Weight'].default_value = 0.15
    K._bump(nt, p, K._noise(nt, vec, 900.0, 1.0), 0.2, 0.0006)
    return m

def _mustard_towel(name='Kitchen v7 mustard linen towel'):
    """solid mustard linen tea towel (the solid mustard repeat; the stools carry the only print)"""
    return add_bump(mat(name, '#b3821f', 0.9, 0.0, Sheen_Weight=0.3), scale=1200.0, strength=0.2, distance=0.0005)

def _ochre_towel(name='Kitchen v7 ochre block-print towel'):
    """ochre cotton tea towel, hand-block print: cream lozenge motifs + two border stripes (UV space)"""
    m = _get(name)
    if m: return m
    m, nt, p = K._new(name); L = nt.links; uv = nt.nodes.new('ShaderNodeTexCoord').outputs['UV']
    v = nt.nodes.new('ShaderNodeTexVoronoi'); v.feature = 'DISTANCE_TO_EDGE'; v.inputs['Scale'].default_value = 9.0; v.inputs['Randomness'].default_value = 0.0; L.new(uv, v.inputs['Vector'])
    mot = nt.nodes.new('ShaderNodeMath'); mot.operation = 'GREATER_THAN'; mot.inputs[1].default_value = 0.30; L.new(v.outputs['Distance'], mot.inputs[0])
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); L.new(uv, sep.inputs[0])
    st = nt.nodes.new('ShaderNodeMath'); st.operation = 'PINGPONG'; st.inputs[1].default_value = 0.5; L.new(sep.outputs['Y'], st.inputs[0])
    band = nt.nodes.new('ShaderNodeMath'); band.operation = 'LESS_THAN'; band.inputs[1].default_value = 0.035; L.new(st.outputs[0], band.inputs[0])
    mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'MAXIMUM'; L.new(mot.outputs[0], mx.inputs[0]); L.new(band.outputs[0], mx.inputs[1])
    c = nt.nodes.new('ShaderNodeMix'); c.data_type = 'RGBA'; c.inputs[6].default_value = (*col('#b8822c'), 1); c.inputs[7].default_value = (*col('#efe3c8'), 1)
    L.new(mx.outputs[0], c.inputs[0]); L.new(c.outputs[2], p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = 0.92; p.inputs['Sheen Weight'].default_value = 0.3
    return m

def _lota(B, x, y, z):
    """old hand-beaten brass lota on the window counter"""
    prof = [(0.0, 0.0), (0.045, 0.0), (0.05, 0.006), (0.085, 0.04), (0.098, 0.085), (0.09, 0.13), (0.06, 0.165), (0.04, 0.18), (0.038, 0.20), (0.05, 0.215), (0.056, 0.222),
            (0.052, 0.226), (0.042, 0.215), (0.032, 0.20), (0.0, 0.20)]
    B.add('brass', _lathe(prof, 40), _T(x, y, z))

def _crock(B, x, y, z):
    """stoneware utensil crock with three oak spoons"""
    T = _T(x, y, z)
    B.add('glaze_ivory', _lathe([(0.0, 0.0), (0.062, 0.0), (0.066, 0.01), (0.066, 0.16), (0.07, 0.17), (0.066, 0.172), (0.06, 0.165), (0.0, 0.165)], 32), T)
    for k, (a, h) in enumerate(((20, 0.33), (150, 0.36), (260, 0.31))):
        d = Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0)) * 0.02
        top = Vector((0, 0, h)) + d * 3.0
        B.add('oak', _sweep([Vector((0, 0, 0.03)) + d, top], 0.0065, 8), T)
        bm = K._uvsphere(0.03, 12, 8); bmesh.ops.scale(bm, vec=(0.75, 0.35, 1.25), verts=bm.verts); B.add('oak', bm, T @ _T(*(top + Vector((0, 0, 0.03)))) @ _RZ(a))


def _lemon_bowl(B, x, y, z, rng):
    """footed cream stoneware bowl of lemons on the island (as in the client photo)"""
    T = _T(x, y, z)
    B.add('glaze_ivory', _lathe([(0.0, 0.0), (0.055, 0.0), (0.058, 0.004), (0.05, 0.03), (0.06, 0.04), (0.11, 0.075), (0.135, 0.115), (0.138, 0.122), (0.132, 0.123),
                                 (0.105, 0.085), (0.06, 0.052), (0.0, 0.048)], 40), T)
    def z_in(r): return 0.048 + 0.004 * r / 0.06 if r <= 0.06 else 0.052 + (r - 0.06) / 0.045 * 0.033      # inner bowl surface
    ring = [(0.058 * math.cos(math.radians(a)), 0.058 * math.sin(math.radians(a))) for a in (10, 85, 160, 235, 305)]
    pts = [(px, py, z_in(math.hypot(px, py)) + 0.0295) for px, py in ring]
    pts.append((0.004, 0.006, z_in(0.0) + 0.0295 + 0.032))                                               # one on top, resting on the ring
    for k, (px, py, pz) in enumerate(pts):
        bm = K._uvsphere(0.034, 16, 10); bmesh.ops.scale(bm, vec=(1.0, 0.86, 0.86), verts=bm.verts)
        tip = [v for v in bm.verts if abs(v.co.x) > 0.031]
        for v in tip: v.co.x *= 1.12
        B.add('lemon', bm, T @ _T(px, py, pz) @ _RZ(rng.uniform(0, 180)) @ _RY(rng.uniform(-6, 6)))

def _plate_rail(B, rng, y0=4.43, y1=5.09, z=1.52):
    """old-teak plate rail on the plain east wall (brass brackets) with two hand-beaten thalis leaning on it (antique brass, copper)"""
    F = _frame(WX1, y1, -90); L = y1 - y0; d = 0.10
    B.add('teak', _box(0, L, -d, 0, z - 0.035, z, bevel=0.004), F)                                         # ledge
    B.add('teak', _box(0, L, -d, -d + 0.018, z, z + 0.03, bevel=0.004), F)                                 # front lip / plate stop
    B.add('teak', _box(0, L, -0.018, 0, z + 0.12, z + 0.16, bevel=0.004), F)                               # back rail
    for bx in (0.12, L - 0.12):
        B.add('brass', _prism([(bx - 0.008, -d + 0.01), (bx + 0.008, -d + 0.01), (bx + 0.008, 0), (bx - 0.008, 0)], z - 0.035 - 0.004, z - 0.035), F)
        B.add('brass', _sweep([F @ Vector((bx, -0.0075, z - 0.17)), F @ Vector((bx, -d + 0.02, z - 0.04))], 0.006, 8))
        B.add('brass', _box(bx - 0.012, bx + 0.012, -0.006, 0, z - 0.19, z - 0.03, bevel=0.002), F)
    for xc, r, key in ((0.165, 0.14, 'brass'), (0.48, 0.17, 'copper')):
        prof = [(0.0, 0.0), (r * 0.72, 0.0), (r * 0.76, 0.002), (r * 0.94, 0.018), (r, 0.026), (r - 0.004, 0.028), (r * 0.93, 0.021), (r * 0.74, 0.006), (0.0, 0.005)]
        yb = -d + 0.018 + 0.004; lean = math.asin((-0.004 - yb) / (2 * r)); sl, cl = math.sin(lean), math.cos(lean)
        D = F @ _T(xc, yb + r * sl, z + 0.003 + r * cl) @ _RX(90 - math.degrees(lean))
        B.add(key, _lathe(prof, 48), D)

def _skirting(root, M):
    """100 x 14 mm old-teak skirting on every exposed kitchen wall run (found by ray casts at 5 cm height; stops at openings and joinery)"""
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene
    walls = [  # (fixed coord, axis along, a, b, inward normal)
        ('x', WX0, 4.128, WY, (1, 0)), ('x', WX1, 4.128, WY, (-1, 0)), ('y', WY, WX0, WX1, (0, -1)), ('y', 4.128, WX0, WX1, (0, 1))]
    t, h = 0.014, 0.10; bm = bmesh.new(); runs = []
    def add(b):
        me = bpy.data.meshes.new('_t'); b.to_mesh(me); b.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    for ax, c, a, b, n in walls:
        n = Vector((n[0], n[1], 0)); ok = []
        ss = [a + 0.005 + i * 0.01 for i in range(int((b - a) / 0.01))]
        for u in ss:
            p = Vector((c, u, 0.05)) if ax == 'x' else Vector((u, c, 0.05))
            src = p + n * 0.10; hit, loc, nn, i, o, m = sc.ray_cast(dg, src, -n, distance=0.2)
            good = bool(hit) and abs((loc - p).dot(n)) < 0.012 and not o.name.startswith('Kitchen v7')
            if good:                                                       # nothing built over this strip of floor (joinery carcass / plinth)
                for q in (p + n * 0.02, p + n * 0.06):
                    if sc.ray_cast(dg, q, Vector((0, 0, 1)), distance=0.95)[0]: good = False; break
            ok.append(good)
        i = 0
        while i < len(ss):
            if not ok[i]: i += 1; continue
            j = i
            while j + 1 < len(ss) and ok[j + 1]: j += 1
            u0, u1 = ss[i] - 0.005, ss[j] + 0.005
            u0 = a + (t if ax == 'x' else 0.0) if u0 - a < 0.02 else u0 + 0.004     # butt the N/S runs at inside corners; open ends stop 4 mm
            u1 = b - (t if ax == 'x' else 0.0) if b - u1 < 0.02 else u1 - 0.004     # short of the jamb / threshold
            if u1 - u0 > 0.05:
                runs.append((ax, round(c, 3), round(u0, 3), round(u1, 3)))
                if ax == 'x': x0, x1 = sorted((c, c + n.x * t)); add(_box(x0, x1, u0, u1, 0.0, h, bevel=0.002))
                else: y0, y1 = sorted((c, c + n.y * t)); add(_box(u0, u1, y0, y1, 0.0, h, bevel=0.002))
            i = j + 1
    if not runs: bm.free(); return None, runs
    o = obj_from_bm('Kitchen v7 – teak skirting', bm, M['teak']); smooth(o, 40); adopt(root, o); return o, runs

# ------------------------------------------------------------------------------------------------ stools, pendants, sconce
def _stool(B, x, y, rot=0.0):
    T = _T(x, y, 0) @ _RZ(rot); zs = 0.60
    rr = lambda z: 0.17 - (0.17 - 0.13) * (z / zs)                                                # tighter splay: tucks under the overhang
    for k in range(4):
        a = math.radians(45 + 90 * k); p = lambda z: (rr(z) * math.cos(a), rr(z) * math.sin(a), z)
        B.add('oak', _sweep([p(0.0), p(zs * 0.5), p(zs - 0.005)], [0.016, 0.017, 0.019], 12), T)
        for zr in (0.24,):
            b = math.radians(45 + 90 * (k + 1)); q = (rr(zr) * math.cos(b), rr(zr) * math.sin(b), zr)
            B.add('oak', _sweep([p(zr), q], 0.011, 10), T)
    for k in range(4):
        a0, a1 = math.radians(45 + 90 * k), math.radians(45 + 90 * (k + 1)); r = rr(zs - 0.05)
        B.add('oak', _sweep([(r * math.cos(a0), r * math.sin(a0), zs - 0.04), (r * math.cos(a1), r * math.sin(a1), zs - 0.04)], 0.012, 10), T)
    B.add('oak', _lathe([(0.0, zs - 0.02), (0.168, zs - 0.02), (0.175, zs - 0.012), (0.175, zs + 0.004), (0.170, zs + 0.010), (0.0, zs + 0.010)], 40), T)
    B.add('mustard', _lathe([(0.0, zs + 0.008), (0.160, zs + 0.008), (0.172, zs + 0.016), (0.178, zs + 0.034), (0.172, zs + 0.054), (0.155, zs + 0.064), (0.10, zs + 0.069), (0.0, zs + 0.071)], 48), T)

def _pendant(B, x, y, z_bottom=WT1 + 0.78, z_top=CEIL, rose=True):
    """copper bell: canopy on the ceiling, thin copper rod, bell 26 cm with an ivory enamel inside, warm bulb"""
    H = 0.205; zt = z_bottom + H; T = _T(x, y, zt)
    outer = [(0.0, 0.0), (0.02, 0.0), (0.024, -0.01), (0.03, -0.03), (0.058, -0.044), (0.083, -0.063), (0.099, -0.088), (0.106, -0.118), (0.111, -0.148),
             (0.120, -0.174), (0.133, -0.194), (0.139, -0.201), (0.137, -0.205), (0.133, -0.205)]
    inner = [(0.133, -0.205), (0.129, -0.196), (0.117, -0.177), (0.107, -0.15), (0.102, -0.12), (0.095, -0.09), (0.079, -0.066), (0.055, -0.048), (0.0, -0.043)]
    B.add('copper', _lathe(outer, 40), T); B.add('enamel_in', _lathe(inner, 40), T)
    rim = [(0.136 * math.cos(2 * math.pi * k / 48), 0.136 * math.sin(2 * math.pi * k / 48), -0.2045) for k in range(49)]
    B.add('copper', _sweep(rim, 0.0035, 8, caps=False), T)
    B.add('copper', _lathe([(0.0, 0.0), (0.012, 0.0), (0.012, 0.03), (0.0, 0.03)], 16), T)                       # top cap
    B.add('brass', _sweep([(x, y, zt + 0.03), (x, y, z_top - 0.02)], 0.004, 10))
    if rose: B.add('brass', _lathe([(0.0, -0.025), (0.045, -0.025), (0.05, -0.02), (0.05, -0.003), (0.048, 0.0), (0.0, 0.0)], 32), _T(x, y, z_top - 0.001))
    B.add('brass', _lathe([(0.0, -0.075), (0.013, -0.075), (0.013, -0.046), (0.0, -0.046)], 16), T)              # lamp holder
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=0.03); B.add('bulb', bm, T @ _T(0, 0, -0.105))
    return Vector((x, y, zt - 0.105))

PRINT_Y, PRINT_Z = 6.66, 1.90
def _picture_light(B, y=None, ztop=None, L=0.30, reach=0.13):
    """short antique-brass picture light centred over the botanical print: round wall plate, swan arm, 300 mm hood tube with a warm
    2700 K strip under it. Returns the light location (a low-power spot aimed down the frame)."""
    y = PRINT_Y if y is None else y; ztop = (PRINT_Z + 0.35) if ztop is None else ztop
    zp = ztop + 0.07; xt = WX1 - reach; zt = ztop + 0.10
    B.add('brass', _lathe([(0.0, 0.0), (0.03, 0.0), (0.03, 0.006), (0.026, 0.011), (0.0, 0.012)], 24), _T(WX1, y, zp) @ _RY(-90))
    B.add('brass', _sweep([(WX1 - 0.01, y, zp), (WX1 - 0.06, y, zp + 0.02), (xt + 0.02, y, zt + 0.012), (xt, y, zt)], 0.006, 10))
    tube = _lathe([(0.0, -L / 2), (0.022, -L / 2), (0.024, -L / 2 + 0.006), (0.024, L / 2 - 0.006), (0.022, L / 2), (0.0, L / 2)], 24)
    B.add('brass', tube, _T(xt, y, zt) @ _RX(90))
    B.add('frosted', _box(xt - 0.008, xt + 0.008, y - L / 2 + 0.02, y + L / 2 - 0.02, zt - 0.026, zt - 0.023))   # warm opal lip (no clipping)
    return Vector((xt, y, zt - 0.03))

def _sconce(B, y, z=1.72):
    """small antique-brass wall sconce with a frosted glass shade on the east wall"""
    M = _T(WX1, y, z) @ _RZ(-90)
    B.add('brass', _lathe([(0.0, 0.0), (0.045, 0.0), (0.045, 0.006), (0.04, 0.012), (0.0, 0.014)], 28), M @ _RX(90))
    B.add('brass', _sweep([(0, -0.012, 0.0), (0, -0.06, 0.0), (0, -0.11, 0.02), (0, -0.13, 0.055)], [0.007, 0.007, 0.006, 0.006], 10), M)
    B.add('brass', _lathe([(0.0, 0.045), (0.03, 0.045), (0.034, 0.06), (0.032, 0.075), (0.0, 0.075)], 24), M @ _T(0, -0.13, 0.0))
    B.add('frosted', _lathe([(0.0, 0.075), (0.042, 0.075), (0.048, 0.12), (0.05, 0.19), (0.046, 0.19), (0.044, 0.12), (0.038, 0.08), (0.0, 0.08)], 28), M @ _T(0, -0.13, 0.0))
    return M @ Vector((0, -0.13, 0.13))

# ------------------------------------------------------------------------------------------------ images: botanical print, runner rug
def _print_image():
    path = os.path.join(GEN, 'botanical_print.png')
    if os.path.exists(path): return path
    from PIL import Image, ImageDraw
    os.makedirs(GEN, exist_ok=True); W, H, SS = 600, 780, 2; im = Image.new('RGB', (W * SS, H * SS), (243, 237, 223)); d = ImageDraw.Draw(im); rng = random.Random(4)
    U = lambda v: int(v * SS)
    d.rectangle([U(60), U(60), U(W - 60), U(H - 60)], outline=(190, 178, 155), width=U(1.5))
    def leaf(cx, cy, L, Wd, ang, c):
        pts = []
        for i in range(21):
            t = i / 20; r = Wd * math.sin(math.pi * t) ** 0.8
            pts.append((t * L, r))
        pts += [(x, -y) for x, y in reversed(pts)]
        ca, sa = math.cos(ang), math.sin(ang); P_ = [(U(cx + x * ca - y * sa), U(cy + x * sa + y * ca)) for x, y in pts]
        d.polygon(P_, fill=c); d.line([P_[0], (U(cx + L * 0.95 * ca), U(cy + L * 0.95 * sa))], fill=(70, 92, 58), width=U(1.2))
    stems = []
    for k, (ex, ey) in enumerate(((300, 170), (220, 250), (390, 230), (250, 380), (360, 400))):
        pts = [(300 + (ex - 300) * t + 15 * math.sin(t * 3 + k), 640 + (ey - 640) * t) for t in [i / 12 for i in range(13)]]
        d.line([(U(x), U(y)) for x, y in pts], fill=(92, 110, 70), width=U(3)); stems.append(pts)
    greens = [(96, 126, 80), (120, 146, 96), (78, 106, 66), (140, 160, 110)]
    for pts in stems:
        for i in range(3, 12, 2):
            x, y = pts[i]; side = 1 if i % 4 == 1 else -1; ang = -math.pi / 2 + side * rng.uniform(0.6, 1.1)
            leaf(x, y, rng.uniform(40, 62), rng.uniform(10, 15), ang, rng.choice(greens))
    for pts in stems:
        x, y = pts[-1]
        for p in range(7):
            a = p * 2 * math.pi / 7 + rng.uniform(-0.1, 0.1); px, py = x + 17 * math.cos(a), y + 17 * math.sin(a)
            d.ellipse([U(px - 14), U(py - 10), U(px + 14), U(py + 10)], fill=rng.choice([(214, 140, 132), (226, 160, 148), (200, 118, 112)]))
        d.ellipse([U(x - 8), U(y - 8), U(x + 8), U(y + 8)], fill=(214, 168, 60))
    for i in range(14): d.line([(U(230 + i * 10), U(690)), (U(236 + i * 10), U(690))], fill=(140, 130, 115), width=U(2))
    im.resize((W, H), Image.LANCZOS).save(path); return path

def _rug_image():
    path = os.path.join(GEN, 'runner_flatweave_band85_700x2000.png')
    if os.path.exists(path): return path
    import numpy as np
    from PIL import Image
    os.makedirs(GEN, exist_ok=True); W, H = 1800, 630; rng = np.random.default_rng(3)
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    base = np.array([236, 229, 213], np.float32)
    rib = 0.035 * np.sin(x * 2 * np.pi / 3.2) + 0.02 * np.sin(y * 2 * np.pi / 2.4)
    slub = np.repeat(rng.normal(0, 0.025, (H, 1)), W, axis=1) + rng.normal(0, 0.02, (H, W))
    img = base[None, None, :] * (1 + rib + slub)[..., None]
    # woven border: two taupe lines with a row of small dashes between, ~7 cm in from the edge
    dx = np.minimum(x, W - 1 - x); dy = np.minimum(y, H - 1 - y); dd = np.minimum(dx, dy)
    taupe = np.array([192, 144, 32], np.float32); dark = np.array([150, 106, 22], np.float32)          # saturated mustard #c09020 woven border (solid)
    m = dd < 77; img[m] = taupe * (1 + slub[m][:, None] * 0.3)                                   # solid 85 mm mustard band (900 px / m)
    rust = np.array([138, 46, 30], np.float32); m = (dd >= 52) & (dd < 58); img[m] = rust * (1 + slub[m][:, None] * 0.3)   # 7 mm madder #8a2e1e pinstripe
    np.clip(img, 0, 255, out=img); Image.fromarray(img.astype(np.uint8)).save(path); return path

def _uv_plane(name, corners, uvs, material):
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap'); f = bm.faces.new([bm.verts.new(c) for c in corners])
    for lp, uv in zip(f.loops, uvs): lp[uvl].uv = uv
    return obj_from_bm(name, bm, material)

def _image_material(name, path, rough=0.85, bump=0.0):
    m = _get(name)
    if m: return m
    m, nt, p = K._new(name); t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(path, check_existing=True); t.extension = 'EXTEND'
    nt.links.new(nt.nodes.new('ShaderNodeTexCoord').outputs['UV'], t.inputs['Vector']); nt.links.new(t.outputs['Color'], p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = rough
    if bump: K._bump(nt, p, t.outputs['Color'], bump, 0.001); p.inputs['Sheen Weight'].default_value = 0.4
    return m

def _print(root, B):
    """framed botanical print on the east wall (oak frame 50 x 70 cm), image plane faces west"""
    M = _T(WX1, PRINT_Y, PRINT_Z) @ _RZ(-90); w, h, fw, fd = 0.50, 0.70, 0.032, 0.03
    for a, b, c, d_ in ((-w / 2, w / 2, -h / 2, -h / 2 + fw), (-w / 2, w / 2, h / 2 - fw, h / 2), (-w / 2, -w / 2 + fw, -h / 2 + fw, h / 2 - fw), (w / 2 - fw, w / 2, -h / 2 + fw, h / 2 - fw)):
        B.add('frame_wood', _box(a, b, -fd, 0, c, d_, bevel=0.004), M)
    B.add('frame_wood', _box(-w / 2 + fw, w / 2 - fw, -0.006, 0, -h / 2 + fw, h / 2 - fw), M)
    iw, ih = w / 2 - fw, h / 2 - fw; y = -0.0075
    cs = [M @ Vector(c) for c in ((-iw, y, -ih), (iw, y, -ih), (iw, y, ih), (-iw, y, ih))]
    o = _uv_plane('Kitchen v7 – botanical print', cs, ((0, 0), (1, 0), (1, 1), (0, 1)), _image_material('Kitchen v7 botanical print', _print_image(), 0.8))
    o.data.update()
    if o.data.polygons[0].normal.x > 0: o.data.flip_normals()
    adopt(root, o); return o

def _rug(root):
    # 0.7 x 2.0 m in the work aisle only: clear of the island (y 5.72) and the north-run plinths (y ~7.04) by >= 0.3 m
    t = 0.007; x0, x1 = -2.10, -0.10; yc = (IS_Y1 + 7.043) / 2; y0, y1 = yc - 0.35, yc + 0.35
    m = _image_material('Kitchen v7 runner rug band85', _rug_image(), 0.85, bump=0.25)
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap')
    top = [bm.verts.new(c) for c in ((x0, y0, t), (x1, y0, t), (x1, y1, t), (x0, y1, t))]
    bot = [bm.verts.new(c) for c in ((x0, y0, 0.001), (x1, y0, 0.001), (x1, y1, 0.001), (x0, y1, 0.001))]
    f = bm.faces.new(top)
    for lp, uv in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): lp[uvl].uv = uv
    for i in range(4):
        j = (i + 1) % 4; sf = bm.faces.new((bot[i], bot[j], top[j], top[i]))
        for lp in sf.loops: lp[uvl].uv = (0.01, 0.01)
    o = obj_from_bm('Kitchen v7 – runner rug', bm, m)
    md = o.modifiers.new('bev', 'BEVEL'); md.width = 0.003; md.segments = 2; finish(o); smooth(o, 50); adopt(root, o); return o

# ------------------------------------------------------------------------------------------------ window glazing
def _win_box():
    """(x0, x1, y0, y1, z0, z1) of the kitchen window's outer frame (v5 name, v8_wallfix name, or the box kept on a previous v7 frame)"""
    o = bpy.data.objects.get('Window Kitchen – outside frame') or bpy.data.objects.get('v8_wallfix Window Kitchen – outside frame')
    if o and o.type == 'MESH':
        vs = [o.matrix_world @ v.co for v in o.data.vertices]
        return (min(v.x for v in vs), max(v.x for v in vs), min(v.y for v in vs), max(v.y for v in vs), min(v.z for v in vs), max(v.z for v in vs))
    prev = bpy.data.objects.get('Kitchen v7 – window frame')
    return tuple(prev['box']) if prev and 'box' in prev else None

def _window(M):
    """replace the black frame of 'Window Kitchen – outside' by a painted multi-pane frame (4 x 3 lites) in the same opening"""
    _get_o = lambda n: bpy.data.objects.get(n) or bpy.data.objects.get('v8_wallfix ' + n)                # v8_wallfix rebuilds changed openings
    old = _get_o('Window Kitchen – outside frame'); emp = _get_o('Window Kitchen – outside')
    glass_mat = None; box = None
    if old and old.type == 'MESH':
        mw = old.matrix_world; vs = [mw @ v.co for v in old.data.vertices]
        box = (min(v.x for v in vs), max(v.x for v in vs), min(v.y for v in vs), max(v.y for v in vs), min(v.z for v in vs), max(v.z for v in vs))
        glass_mat = old.data.materials.get('Glass pane') if 'Glass pane' in old.data.materials else None
        me = old.data; bpy.data.objects.remove(old)
        if me.users == 0: bpy.data.meshes.remove(me)
    if box is None:
        prev = bpy.data.objects.get('Kitchen v7 – window frame')
        if prev and 'box' in prev: box = tuple(prev['box'])
    if box is None: print('v7_main_kitchen: kitchen window frame not found, glazing skipped'); return []
    for n in ('Kitchen v7 – window frame', 'Kitchen v7 – window glass', 'Kitchen v7 – window sill'):
        o = bpy.data.objects.get(n)
        if o:
            if glass_mat is None and n.endswith('glass') and o.data.materials: glass_mat = o.data.materials[0]
            bpy.data.objects.remove(o)
    glass_mat = glass_mat or bpy.data.materials.get('Glass pane') or M['glass_clear']
    x0, x1, y0, y1, z0, z1 = box; fw, bw = 0.055, 0.026; yc = (y0 + y1) / 2
    bm = bmesh.new()
    def add(b):
        me = bpy.data.meshes.new('_t'); b.to_mesh(me); b.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    add(_box(x0, x1, y0, y1, z0, z0 + fw + 0.01, bevel=0.003)); add(_box(x0, x1, y0, y1, z1 - fw, z1, bevel=0.003))
    add(_box(x0, x0 + fw, y0, y1, z0 + fw + 0.01, z1 - fw, bevel=0.003)); add(_box(x1 - fw, x1, y0, y1, z0 + fw + 0.01, z1 - fw, bevel=0.003))   # stiles between rails (no coplanar overlaps)
    ix0, ix1, iz0, iz1 = x0 + fw, x1 - fw, z0 + fw + 0.01, z1 - fw
    for i in (1, 2, 3):
        x = ix0 + (ix1 - ix0) * i / 4; w = 0.045 if i == 2 else bw
        add(_box(x - w / 2, x + w / 2, y0 + 0.006, y1 - 0.006, iz0 - 0.001, iz1 + 0.001, bevel=0.003))
    for j in (1, 2):
        z = iz0 + (iz1 - iz0) * j / 3; add(_box(ix0 - 0.001, ix1 + 0.001, y0 + 0.012, y1 - 0.012, z - bw / 2, z + bw / 2, bevel=0.003))
    wy, cw, ct, st = 7.627, 0.055, 0.016, 0.025                                              # interior casing (architrave) + reveal lining, 25 mm oak sill
    add(_box(x0 - cw, x1 + cw, wy - ct, wy, z1, z1 + cw, bevel=0.004))
    add(_box(x0 - cw, x0, wy - ct, wy, z0 + st, z1, bevel=0.004)); add(_box(x1, x1 + cw, wy - ct, wy, z0 + st, z1, bevel=0.004))   # legs stand on the sill
    # sill: a room-side nosing proud of the wall face + a board in the reveal that sits ON the opening's bottom (nothing inside the wall)
    sill = _box(x0 - 0.06, x1 + 0.06, wy - 0.045, wy, z0, z0 + st, bevel=0.005)
    sb = _box(x0 + 0.001, x1 - 0.001, wy - 0.002, y0 - 0.001, z0, z0 + st, bevel=0.003); me_ = bpy.data.meshes.new('_s'); sb.to_mesh(me_); sb.free(); sill.from_mesh(me_); bpy.data.meshes.remove(me_)
    for a_, b_, c_, d_ in ((x0, x1, z1 - 0.012, z1), (x0, x0 + 0.012, z0 + st, z1), (x1 - 0.012, x1, z0 + st, z1)):
        add(_box(a_, b_, wy, y0 - 0.001, c_, d_))
    fr = obj_from_bm('Kitchen v7 – window frame', bm, M['win']); smooth(fr, 40); fr['box'] = list(box)
    sl = obj_from_bm('Kitchen v7 – window sill', sill, M['oak']); smooth(sl, 40)
    gl = _uv_plane('Kitchen v7 – window glass', [(ix0, yc, iz0), (ix1, yc, iz0), (ix1, yc, iz1), (ix0, yc, iz1)], ((0, 0), (1, 0), (1, 1), (0, 1)), glass_mat)
    st = bpy.data.collections.get('Structure')
    for o in (fr, gl, sl):
        if st:
            for c in list(o.users_collection): c.objects.unlink(o)
            st.objects.link(o)
        if emp: mw = o.matrix_world.copy(); o.parent = emp; o.matrix_world = mw
    return [fr, gl, sl]

# ------------------------------------------------------------------------------------------------ clean-up + apply
def _family(o): return [o] + list(o.children_recursive)

def _remove(objs):
    for o in objs:
        try: bpy.data.objects.remove(o, do_unlink=True)
        except ReferenceError: pass

def cleanup():
    """delete the old main-kitchen fitout, pendants (+ their lamps), waterfall ends, stools, floor plant and a previous v7 run"""
    gone = []
    old_pend = [o for o in bpy.data.objects if o.parent is None and (o.name.startswith('Kitchen – globe pendant') or o.name.startswith('Kitchen – Pendant lamp'))]
    pend_xy = [o.matrix_world.translation.xy.copy() for o in old_pend]
    lamps = [o for o in bpy.data.objects if o.type == 'LIGHT' and o.name.startswith('Lamp ') and any((o.matrix_world.translation.xy - p).length < 0.3 for p in pend_xy)
             and 4.0 < o.matrix_world.translation.y < 7.7 and -3.5 < o.matrix_world.translation.x < 0.8]
    roots = old_pend + [o for o in bpy.data.objects if o.parent is None and (o.name in ('Kitchen fitout', ROOT) or o.name.startswith('Kitchen – island waterfall')
                                                                          or o.name.startswith('Kitchen – Stool') or o.name.startswith('Kitchen – Pot plant')
                                                                          or o.name in ('Kitchen – Light fixture', 'Kitchen – Light')
                                                                          or o.name.startswith('Kitchen – beam spot '))]
    for r in roots:
        fam = _family(r); gone += [o.name for o in fam]; _remove(fam)
    for l in lamps: gone.append(l.name); _remove([l])
    for m in list(bpy.data.meshes):
        if m.users == 0: bpy.data.meshes.remove(m)
    return gone

def _light(root, name, loc, energy, color=(1.0, 0.78, 0.55), radius=0.03, kind='POINT'):
    ld = bpy.data.lights.new(name, kind); ld.energy = energy; ld.color = (1, 1, 1); ld.shadow_soft_size = radius
    ld.use_temperature = True; ld.temperature = 2700.0
    o = bpy.data.objects.new(name, ld); bpy.context.scene.collection.objects.link(o); o.location = loc; adopt(root, o); return o

def _sun_patch(root):
    """warm 'sun' spot outside the kitchen window: throws the glazing-bar pattern onto worktop and floor (kitchen only)"""
    ld = bpy.data.lights.new('Kitchen v7 – window sun', 'SPOT'); ld.energy = 7500.0; ld.spot_size = math.radians(30); ld.spot_blend = 0.4
    ld.shadow_soft_size = 0.02; ld.use_temperature = True; ld.temperature = 4800.0
    o = bpy.data.objects.new(ld.name, ld); bpy.context.scene.collection.objects.link(o)
    # high enough (about 63 deg) that the lites land on the window worktop and the aisle floor / runner, never on the island's sage face
    src, tgt = Vector(((WIN_X[0] + WIN_X[1]) / 2 + 0.6, WY + 2.2, 6.0)), Vector((-2.25, 7.0, 0.4))
    o.location = src; o.rotation_euler = (tgt - src).to_track_quat('-Z', 'Y').to_euler(); adopt(root, o); return o

# beam-mounted antique-brass spots (STYLE: beam-mounted lights over the kitchen), (beam y, x, target) - lights the worktops now the ceiling disc is gone
# beam: 'north' = the northernmost beam spanning x, else the beam nearest that y (read from the scene's actual rafters, v5 fallback)
SPOT_PLAN = (('north', -2.55, (-2.55, 7.33, WT1)), ('north', -1.75, (-1.75, 7.33, WT1)),                                         # north worktop
             ('north', 0.40, (0.48, 6.95, WT1)),                                                                                 # east return
             (5.90, -2.15, (-2.30, 5.30, 0.0)),                                                                                  # fridge (>= 0.6 m off the bank face)
             (4.60, -2.15, (-2.86, 4.55, 1.30)),                                                                                  # dresser
             (4.60, -1.10, (-1.10, 4.55, 0.0)))                                                                                   # stools + floor pool: warm bounce onto the island's south face
def _beam_spot(B, x, y, zb, tgt):
    """brass mount plate under the beam, short stem, knuckle and a 68 mm brass can aimed at tgt; returns (light loc, direction)"""
    B.add('brass', _lathe([(0.0, 0.0), (0.035, 0.0), (0.035, -0.006), (0.03, -0.01), (0.0, -0.01)], 28), _T(x, y, zb - 0.0005))
    B.add('brass', _sweep([(x, y, zb - 0.01), (x, y, zb - 0.055)], 0.006, 10))
    k = Vector((x, y, zb - 0.068)); bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=0.013); B.add('brass', bm, _T(*k))
    d = (Vector(tgt) - k).normalized(); R = Vector((0, 0, -1)).rotation_difference(d).to_matrix().to_4x4(); C = _T(*k) @ R
    B.add('brass', _lathe([(0.0, -0.012), (0.026, -0.012), (0.033, -0.022), (0.034, -0.03), (0.034, -0.128), (0.036, -0.13), (0.036, -0.134), (0.031, -0.134),
                           (0.03, -0.128), (0.03, -0.034), (0.0, -0.034)], 32), C)
    B.add('hood_in', _lathe([(0.0219, -0.0955), (0.0299, -0.0955), (0.0299, -0.124)], 24), C)                # dark baffle ring
    B.add('bulb', _lathe([(0.0, -0.093), (0.022, -0.093), (0.022, -0.095), (0.0, -0.095)], 24), C)            # warm lens
    return k + d * 0.142, d

def apply(verbose=True):
    gone = cleanup()
    root = new_root(ROOT); B = K._Batch(); M = _materials(); rng = random.Random(21)
    saved = (K.F1, K.TOP0)
    K.F1, K.TOP0 = F1, WT0
    try:
        beams = [b for b in _beams() if b[0] < IS_X0 and b[1] > IS_X1 and 5.10 < (b[2] + b[3]) / 2 < 5.60]
        bm_ = min(beams, key=lambda b: abs((b[2] + b[3]) / 2 - 5.30)) if beams else None
        py, ptop = ((bm_[2] + bm_[3]) / 2, bm_[4]) if bm_ else (5.35, CEIL)
        _place_island(min(5.45, max(5.22, py)))
        _north_run(B); pan_z = _range(B); _hood(B); _tall_bank(B, rng); _island(B, rng)
        # storage to the ceiling on the range / window wall (r2 review): wall cabinets either side of the hood, a tall unit beside the window
        # symmetric about the hood: 480 mm each, one bottom line 530 mm above the worktop, sage fillers close the gaps to hood and wall
        cw_, zb_ = 0.48, WT1 + 0.53; hl, hr = HOOD_X0 - 0.038, HOOD_X1 + 0.038
        zd_ = min(_cap_over(hl - cw_, hl, WY - 0.39, WY), _cap_over(hr, hr + cw_, WY - 0.39, WY)) - 0.05      # one door-top line for the pair
        wtops = [_wall_cabinet(B, hl - cw_, hl, zb_, hinge=('L',), zd=zd_), _wall_cabinet(B, hr, hr + cw_, zb_, hinge=('R',), zd=zd_), _corner_tall(B)]
        Fn = _frame(0.0, WY, 0); dpt = 0.33 + DT
        for xa, xb_ in ((hl, HOOD_X0), (HOOD_X1, hr)):                                          # fillers cabinet <-> hood (clear of the cornice band)
            for za, zb2 in ((1.655, 1.86), (1.93, wtops[0] - 0.001)):
                B.add('sage', _box(min(xa, xb_), max(xa, xb_), -dpt, 0.0, za, zb2, bevel=0.002), Fn)
        if WX1 - (hr + cw_) > 0.01: B.add('sage', _box(hr + cw_, WX1, -dpt, 0.0, zb_ - 0.018, _cap_over(hr + cw_, WX1, WY - 0.39, WY), bevel=0.002), Fn)   # scribe filler to the east wall / plate
        K._kettle(B, (RANGE_X0 + RANGE_X1) / 2 - 0.20, 7.399, pan_z, face=-120)
        _crock(B, RANGE_X0 - 0.16, 7.44, WT1)                                                                                 # utensils by the range
        _lota(B, -2.25, 7.42, WT1)                                                                                             # antique brass lota (the room's antique accent)
        _lemon_bowl(B, IS_X0 + 0.26, TOP_IS[2] + 0.24, WT1, rng); _plate_rail(B, rng)
        _plant(B, _T(0.47, 6.68, WT1), rng, pot_r=0.11, pot_h=0.19, stems=15, hmin=0.18, hmax=0.40, leaf=0.09)                 # terracotta pot on the return
        sy = TOP_IS[2] + 0.12                                                                   # seat tucked under the 300 mm overhang
        for x in (-1.42, -0.78): _stool(B, x, sy, rot=0.0)
        cx_is = (IS_X0 + IS_X1) / 2
        # the beam-ceiling module may already have put antique-brass block canopies on the island rafter: hang the bells from those
        blk = []
        for o in bpy.data.objects:
            if o.type == 'MESH' and o.name.startswith('Kitchen – pendant block canopy'):
                cs = [o.matrix_world @ Vector(c) for c in o.bound_box]
                c = (sum((v for v in cs), Vector()) / 8)
                if IS_X0 - 0.3 < c.x < IS_X1 + 0.3 and abs(c.y - py) < 0.08: blk.append((c.x, c.y, min(v.z for v in cs)))
        blk.sort()
        if len(blk) == len(PENDANT_DX):
            pts = [_pendant(B, bx, by, z_top=bz + 0.021, rose=False) for bx, by, bz in blk]
        else:
            for o in [o for o in bpy.data.objects if o.name.startswith('Kitchen – pendant block canopy')]: bpy.data.objects.remove(o)
            blk = []; pts = [_pendant(B, cx_is + dx, py, z_top=ptop) for dx in PENDANT_DX]
        scs = [_picture_light(B)]                                                             # brass picture light over the print (no sconce)
        allb = _beams(); spots = []
        for by, sx, tgt in SPOT_PLAN:
            cand = [b for b in allb if b[0] + 0.06 < sx < b[1] - 0.06]
            if not cand: continue
            b = max(cand, key=lambda b: b[2]) if by == 'north' else min(cand, key=lambda b: abs((b[2] + b[3]) / 2 - by))
            if by != 'north' and abs((b[2] + b[3]) / 2 - by) > 0.45: continue
            spots.append(_beam_spot(B, sx, (b[2] + b[3]) / 2, b[4], tgt) + ((27.0, 56) if (by == 5.90) else (45.0, 48),))
        extra = [_print(root, B), _rug(root)]
    finally:
        K.F1, K.TOP0 = saved
    try:
        tm = _mustard_towel(); cx = (RANGE_X0 + RANGE_X1) / 2
        extra.append(K._towel(root, 'Kitchen v7', Matrix.Identity(4), dict(yf=7.017 - 0.045 + 0.032, zs=0.705 + 0.036, xc=cx - 0.27), tm, width=0.22))
    except Exception as ex: print('v7_main_kitchen: towel skipped', ex)
    objs = B.flush(root, 'Kitchen v7', M) + extra
    sk, sk_runs = _skirting(root, M)
    if sk: objs.append(sk)
    for i, p in enumerate(pts): objs.append(_light(root, f'Kitchen v7 – pendant light {i + 1}', p, 28.0))
    for i, sc in enumerate(scs):
        o = _light(root, f'Kitchen v7 – picture light {i + 1}', sc, 1.8, radius=0.02, kind='SPOT'); objs.append(o)
        o.data.spot_size = math.radians(80); o.data.spot_blend = 0.6
        o.rotation_euler = (Vector((WX1, PRINT_Y, PRINT_Z)) - sc).to_track_quat('-Z', 'Y').to_euler()
    for i, (loc, d, (en, deg)) in enumerate(spots):
        o = _light(root, f'Kitchen v7 – beam spot {i + 1}', loc, en, radius=0.025, kind='SPOT')
        o.data.spot_size = math.radians(deg); o.data.spot_blend = 0.55; o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); objs.append(o)
    # evening set (r2 review): no window sun patch
    for o in [o for o in bpy.data.objects if o.parent is None and o.name.startswith('Kitchen – Vase')]:     # kept decor: sit it on the new top
        bpy.context.view_layer.update(); fam = [o] + list(o.children_recursive)
        zmin = min((c.matrix_world @ Vector(v)).z for c in fam if c.type == 'MESH' for v in c.bound_box)
        if 0.80 < zmin < WT1 + 0.0015: o.location.z += WT1 + 0.0015 - zmin
    objs += _window(M)
    kc = bpy.data.collections.get('Kitchen')
    if kc:
        for o in [root] + list(root.children_recursive):
            for c in list(o.users_collection): c.objects.unlink(o)
            kc.objects.link(o)
    root['emitters'] = [o.name for o in objs if o.type == 'LIGHT' or o.name.split('.')[-1] in ('bulb', 'spot', 'frosted')]
    if verbose: print('v7_main_kitchen: removed', len(gone), 'objects; built', len(objs), 'objects under', ROOT)
    if verbose:
        print('v7_main_kitchen: beams', [(round((b[2] + b[3]) / 2, 3), round(b[0], 3), round(b[4], 3)) for b in sorted(allb, key=lambda b: b[2])])
        print('v7_main_kitchen: pendants', [tuple(round(v, 3) for v in p) for p in pts], 'on block canopies' if blk else 'with own roses')
        print('v7_main_kitchen: skirting runs', sk_runs)
        print('v7_main_kitchen: beam spots', [(tuple(round(v, 3) for v in l), tuple(round(v, 2) for v in d), e) for l, d, e in spots])
    return root

if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    src, dst = argv[0], argv[1]
    if os.path.abspath(dst) in {os.path.abspath(os.path.join(S, 'out', n)) for n in ('v5.blend', 'v7.blend')}: sys.exit('refusing to overwrite ' + dst)
    bpy.ops.wm.open_mainfile(filepath=src); apply()
    bpy.ops.wm.save_as_mainfile(filepath=dst, compress=True); print('saved', dst)
