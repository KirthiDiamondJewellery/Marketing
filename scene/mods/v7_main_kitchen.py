"""v7 MAIN kitchen rebuild (client photo: sage inset-shaker kitchen, terrazzo tops, copper bells, stainless range, glazed dresser).

    import v7_main_kitchen as MK; MK.apply()          # works on whatever blend is open
    python3 mods/v7_main_kitchen.py <in.blend> <out.blend>

apply() deletes / replaces ONLY: the 'Kitchen fitout' hierarchy (built by kitchen.build_kitchen + restyle_v5a), the kitchen globe pendants and
their two 'Lamp N' lights, the marble waterfall ends, the island stools, the floor pot plant, and the mesh of 'Window Kitchen – outside frame'
(the empty and the wall opening are untouched).  It never touches walls / openings / ceilings / the wet kitchen / the arches.
Kitchen rafters ('Kitchen – rafter*'), the ceiling light and the vase on the window worktop stay.

Layout (Blender metres, room x -3.47..0.78, y 4.02..7.63, ceiling 2.90):
  north run under the window (x -2.94..0.12) + stainless range at the east end of it, sage plaster hood, oak shelf in the NE corner;
  short east return (y 6.44..7.63) with a terracotta plant, botanical print and brass sconce on the plain east wall;
  west wall: tall glazed sage dresser (south) + panelled fridge housing (north), cornice up to the ceiling, notched round the rafter;
  island 1.38 x 0.99 (x -1.79..-0.41, y 4.95..5.94) with undermount sink + brass tap, 2 oak stools with cream seats on the dining side,
  3 copper bell pendants, cream flat-weave runner in the work aisle.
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
CEIL = 2.90
WT0, WT1 = 0.85, 0.90            # 5 cm terrazzo worktop (thick edge)
F1 = 0.846                       # base fronts top (under the thicker worktop)
DT, GAP, F0, PLINTH = K.DT, K.GAP, K.F0, K.PLINTH
WX0, WX1, WY = -3.469, 0.781, 7.627           # west wall x, east wall x, north wall y
NX0 = -2.942                                   # west end of the north run
RANGE_X0, RANGE_X1 = -0.778, 0.122             # range cooker slot
EY0 = 6.44                                     # south end of the east return
HOOD_X0, HOOD_X1 = -0.828, 0.172
IS_X0, IS_X1, IS_Y0, IS_Y1 = -1.77, -0.43, 5.25, 5.92   # island body (Y0 = seating-side back, Y1 = working front)
TOP_IS = (-1.79, -0.41, 4.95, 5.94)                    # island worktop
SINK_C = (-1.10, 5.60); SINK_WD = (0.56, 0.40)
TALL_Y0, TALL_Y1, TALL_D = 4.22, 5.72, 0.64            # west tall bank
TALL_TOP = 2.70
RAFTERS_Y = (5.25, 6.10, 6.90)                         # restyle_v5a kitchen rafters (0.12 wide, z 2.74..2.90)
PENDANTS = ((-1.55, 5.445), (-1.10, 5.445), (-0.65, 5.445))

# ------------------------------------------------------------------------------------------------ materials
def _get(name): return bpy.data.materials.get(name)

def sage_paint(name='Sage paint', hexc='#a0b197'):
    m = _get(name)
    if m: return m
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
    for scale, thr, keep in ((300.0, 0.25, 0.75), (95.0, 0.22, 0.55), (38.0, 0.17, 0.35)):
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
    m = _get(name)
    if m: return m
    m, nt, p = K._new(name); vec = K._obj_coords(nt); p.inputs['Metallic'].default_value = 1.0
    nt.links.new(K._ramp(nt, K._noise(nt, vec, 60.0, 4.0, 0.6), [(0.35, (0.30, 0.20, 0.09)), (0.65, (0.58, 0.41, 0.19))]), p.inputs['Base Color'])
    nt.links.new(K._maprange(nt, K._noise(nt, vec, 25.0, 3.0), 0.28, 0.45, 0.3, 0.7), p.inputs['Roughness'])
    return m

def copper(name='Kitchen v7 copper'):
    m = _get(name)
    if m: return m
    m, nt, p = K._new(name); vec = K._obj_coords(nt); p.inputs['Metallic'].default_value = 1.0
    nt.links.new(K._ramp(nt, K._noise(nt, vec, 40.0, 4.0, 0.6), [(0.3, (0.62, 0.30, 0.17)), (0.7, (0.86, 0.47, 0.30))]), p.inputs['Base Color'])
    nt.links.new(K._maprange(nt, K._noise(nt, vec, 18.0, 3.0), 0.22, 0.34, 0.3, 0.7), p.inputs['Roughness'])
    return m

def _clear_glass(name='Kitchen v7 clear glass'):
    m = _get(name)
    if m: return m
    return mat(name, '#ffffff', 0.02, 0.0, Transmission_Weight=1.0, IOR=1.5)

def _materials():
    M = {}
    M['sage'] = sage_paint(); M['terrazzo'] = terrazzo(); M['brass'] = antique_brass(); M['copper'] = copper()
    M['enamel'] = M['copper']                                                              # the kettle is copper
    M['steel'] = K.metal_material('Kitchen v7 range steel', (0.62, 0.62, 0.62), rough=0.26, brushed=0.6, rough_var=0.015)
    M['steel_satin'] = K.metal_material('Kitchen v7 satin steel', (0.62, 0.63, 0.64), rough=0.22, rough_var=0.02)
    M['glass'] = mat('Kitchen v7 black enamel', (0.012, 0.012, 0.013), 0.12, 0.0, Coat_Weight=0.6, Coat_Roughness=0.05)
    M['oven_glass'] = mat('Kitchen v7 oven glass', (0.006, 0.006, 0.007), 0.04, 0.0, Coat_Weight=0.8, Coat_Roughness=0.02)
    M['iron'] = add_bump(mat('Kitchen v7 cast iron', (0.018, 0.018, 0.02), 0.6), scale=700.0, strength=0.25, distance=0.0006)
    M['black'] = mat('Kitchen v7 black', (0.012, 0.012, 0.013), 0.45)
    M['oak'] = K.wood_material('Kitchen v7 oak', 'wood_oak_light', ['oak_veneer_01', 'oak_veneer_03'], '#b98a5a', tile=1.2, rough_add=0.1)
    M['teak_dark'] = K.wood_material('Kitchen v7 dark oak', 'wood_oak_dark', ['oak_veneer_03', 'oak_veneer_01'], '#5e4029', tile=0.8, rough_add=0.1)
    M['frame_wood'] = M['teak_dark']
    M['glass_clear'] = _clear_glass()
    M['enamel_in'] = mat('Kitchen v7 pendant enamel', '#f3eee2', 0.35)
    M['bulb'] = K.emission_material('Kitchen v7 bulb', (1.0, 0.72, 0.42), 12.0)
    M['spot'] = K.emission_material('Kitchen v7 hood spot', (1.0, 0.80, 0.56), 20.0)
    M['frosted'] = mat('Kitchen v7 frosted glass', '#f6efe2', 0.45, 0.0, Transmission_Weight=0.6, Emission_Color='#ffd9a8', Emission_Strength=1.5)
    for k, c in (('ivory', '#f1eadb'), ('terra', '#c17a58'), ('ochre', '#cb9a3f'), ('sage', '#8f9c7c')): M['glaze_' + k] = K.glaze_material('Kitchen glaze ' + k, c)
    M['terracotta'] = add_bump(mat('Kitchen v7 terracotta', '#b9663f', 0.88), scale=260.0, strength=0.35, distance=0.0012, detail=4.0)
    M['soil'] = add_bump(mat('Kitchen v7 soil', '#2a1d14', 1.0), scale=120.0, strength=0.8, distance=0.004, detail=5.0)
    for k, c in (('leaf', '#3f6a2e'), ('leaf2', '#557d3a')):
        M[k] = mat('Kitchen v7 ' + k, c, 0.45, 0.0, Subsurface_Weight=0.12, Sheen_Weight=0.15)
    M['stem'] = mat('Kitchen v7 stem', '#6e8f3e', 0.6)
    M['lemon'] = K.peel_material('Kitchen lemon', '#e6c63c', '#d9b02a', 0.42, 0.25, 900.0)
    M['cream'] = add_bump(mat('Kitchen v7 cream seat', '#ebe3d2', 0.92, 0.0, Sheen_Weight=0.5, Sheen_Roughness=0.4), scale=900.0, strength=0.25, distance=0.0008)
    M['win'] = mat('Kitchen v7 window paint', '#ece8de', 0.45)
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
    # terrazzo splash behind the range, up to the hood
    B.add('terrazzo', _box(HOOD_X0 + 0.01, HOOD_X1 - 0.01, WY - 0.015, WY, WT1, 1.62, bevel=0.002))

def _range(B):
    """90 cm stainless range cooker: 4 burners on a black enamel spill tray, cast iron grates, 5 knobs, single oven with window"""
    x0, x1 = RANGE_X0 + 0.002, RANGE_X1 - 0.002; yf, yb = 7.02, WY - 0.025; cx = (x0 + x1) / 2
    B.add('steel', _box(x0, x1, yf + 0.03, yb, 0.10, 0.885, bevel=0.003))                       # body
    B.add('black', _box(x0 + 0.03, x1 - 0.03, yf + 0.06, yb - 0.02, 0.0, 0.10))                  # recessed plinth
    B.add('steel', _box(x0, x1, yf + 0.005, yb, 0.885, 0.897, bevel=0.003))                     # cooktop frame
    B.add('steel', _box(x0, x1, yb - 0.04, yb, 0.897, 0.99, bevel=0.003))                       # backguard
    B.add('steel', _box(x0, x1, yf, yf + 0.032, 0.765, 0.885, bevel=0.004))                     # control panel
    B.add('steel', _box(x0 + 0.004, x1 - 0.004, yf - 0.003, yf + 0.03, 0.13, 0.755, bevel=0.006))  # oven door
    B.add('oven_glass', _box(cx - 0.30, cx + 0.30, yf - 0.0045, yf, 0.27, 0.60, bevel=0.004))
    K._bar_handle(B, _T(), (cx - 0.36, yf - 0.003, 0.705), (cx + 0.36, yf - 0.003, 0.705), (0, -1, 0), r=0.0095, standoff=0.045, inset=0.04, key='steel_satin')
    for i in range(5):
        kx = cx + (i - 2) * 0.155
        B.add('steel_satin', K._knob(0.021), _T(kx, yf, 0.825))
    B.add('black', _box(cx - 0.05, cx + 0.05, yf - 0.0008, yf, 0.81, 0.84, bevel=0.0005, seg=1))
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
    sh = _loft([lo, hi], cap_first=True, cap_last=True); bmesh.ops.recalc_face_normals(sh, faces=sh.faces)
    bmesh.ops.bevel(sh, geom=list(sh.edges), offset=0.004, segments=2, profile=0.5, affect='EDGES', clamp_overlap=True); B.add('sage', sh)
    B.add('sage', _box(cx - cw / 2, cx + cw / 2, yb - cd, yb, 2.235, CEIL - 0.001, bevel=0.003))
    B.add('sage', _box(cx - cw / 2 - 0.02, cx + cw / 2 + 0.02, yb - cd - 0.02, yb, CEIL - 0.05, CEIL - 0.001, bevel=0.004))   # small crown
    # underside: steel liner, baffle slats and two spots
    B.add('steel_satin', _box(x0 + 0.03, x1 - 0.03, y0 + 0.03, yb - 0.03, zb - 0.002, zb + 0.004))
    for i in range(10):
        sx = x0 + 0.08 + (x1 - x0 - 0.16) * i / 9; B.add('steel', _box(sx - 0.012, sx + 0.012, y0 + 0.13, yb - 0.08, zb - 0.0045, zb - 0.0015))
    for sx in (x0 + 0.16, x1 - 0.16):
        B.add('spot', _lathe([(0.024, 0.001), (0.024, -0.003), (0.0, -0.003)], 20), _T(sx, y0 + 0.07, zb))

def _corner_shelf(B, M, rng):
    """two oak shelves in the NE corner beside the hood, antique-brass brackets, a few pots"""
    x0, x1, d = HOOD_X1 + 0.03, WX1, 0.225; y0 = WY - d
    for z in (1.50, 1.88):
        B.add('oak', _box(x0, x1, y0, WY, z - 0.04, z, bevel=0.004))
        for bx in (x0 + 0.10, x1 - 0.12):
            B.add('brass', _box(bx - 0.008, bx + 0.008, WY - 0.006, WY, z - 0.17, z - 0.04, bevel=0.002))
            B.add('brass', _box(bx - 0.008, bx + 0.008, y0 + 0.03, WY, z - 0.046, z - 0.04, bevel=0.001, seg=1))
            B.add('brass', _sweep([(bx, WY - 0.004, z - 0.15), (bx, y0 + 0.06, z - 0.046)], 0.005, 8))
    # lower shelf: herb pot, two stacked bowls, a sage jar
    _plant(B, _T(x0 + 0.13, y0 + 0.095, 1.50), rng, pot_r=0.065, pot_h=0.11, stems=8, hmin=0.10, hmax=0.19, leaf=0.048)
    bowl = lambda r, hh: [(0.0, 0.0), (r * 0.42, 0.0), (r * 0.45, 0.004), (r * 0.82, hh * 0.55), (r, hh), (r - 0.003, hh + 0.001), (r * 0.80, hh * 0.56), (r * 0.42, 0.008), (0.0, 0.007)]
    B.add('glaze_ivory', _lathe(bowl(0.07, 0.06), 28), _T(x0 + 0.33, y0 + 0.115, 1.50)); B.add('glaze_ivory', _lathe(bowl(0.07, 0.06), 28), _T(x0 + 0.332, y0 + 0.116, 1.522))
    K._jar(B, x0 + 0.48, y0 + 0.12, 1.50, 0.045, 0.13, 'glaze_sage')
    # top shelf: trailing plant + ochre jar
    _plant(B, _T(x0 + 0.17, y0 + 0.095, 1.88), rng, pot_r=0.06, pot_h=0.10, stems=7, hmin=0.12, hmax=0.30, leaf=0.04, trailing=True)
    K._jar(B, x0 + 0.42, y0 + 0.12, 1.88, 0.05, 0.17, 'glaze_ochre')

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
    for z0, z1 in ((0, f + 0.01), (h - f, h)): B.add(key, _box(-w / 2 + f - 0.001, w / 2 - f + 0.001, 0, t, z0, z1, bevel=e), D)
    lo, hi = f + 0.01, h - f
    for i in range(1, bars + 1):
        z = lo + (hi - lo) * i / (bars + 1); B.add(key, _box(-w / 2 + f - 0.001, w / 2 - f + 0.001, 0.003, t - 0.004, z - 0.009, z + 0.009, bevel=0.002), D)
    B.add('glass_clear', _box(-w / 2 + f - 0.002, w / 2 - f + 0.002, t / 2 - 0.0015, t / 2 + 0.0015, lo - 0.002, hi + 0.002), D)

def _tall_bank(B, rng):
    FW = _frame(WX0, TALL_Y0, 90); L = TALL_Y1 - TALL_Y0; yf = -(TALL_D + DT); yc = -TALL_D + 0.0015; mid = 0.75; e = 0.02
    # end panels (full-height shaker panels) at both ends
    for x, rot in ((0.0, -90), (L, 90)): B.add('sage', _door(TALL_D + DT, TALL_TOP, rails=(1.0,)), FW @ _T(x, yf / 2, 0) @ _RZ(rot))
    B.add('sage', _box(e, L - e, yf + 0.05, 0, 0, PLINTH), FW)
    # dresser: lower solid carcass, hollow glazed top
    a, b = e, mid; c = (a + b) / 2
    B.add('sage', _box(a, b + 0.009, yc, 0, PLINTH, 1.06), FW)
    _front(B, FW, a, c, F0, 0.92, yf, 'sage', hw='knob', hinge='L'); _front(B, FW, c, b, F0, 0.92, yf, 'sage', hw='knob', hinge='R')
    _front(B, FW, a, c, 0.923, 1.08, yf, 'sage', shaker=False, hw='cup'); _front(B, FW, c, b, 0.923, 1.08, yf, 'sage', shaker=False, hw='cup')
    B.add('sage', _box(a, b, -0.02, 0, 1.06, TALL_TOP), FW)                                     # back
    B.add('sage', _box(b - 0.009, b + 0.009, yc, 0, 1.06, TALL_TOP), FW)                        # divider
    B.add('sage', _box(a, b, yc, 0, TALL_TOP - 0.022, TALL_TOP), FW)                            # top
    hgl = TALL_TOP - 0.003 - 1.083; lo, hi = 0.065, hgl - 0.055; zsh = [1.083 + lo + (hi - lo) * i / 3 + 0.009 for i in (1, 2)]
    for z in zsh: B.add('sage', _box(a, b - 0.009, yc + 0.03, -0.02, z - 0.02, z, bevel=0.002), FW)
    z0s, z1s, z2s = 1.06, zsh[0], zsh[1]
    for xx, hinge in ((a, 'L'), (c, 'R')):
        w = c - a - GAP; D = FW @ _T(xx + (c - a) / 2, yf, 1.083); _glazed_door(B, D, w, TALL_TOP - 0.003 - 1.083)
        kx = (w / 2 - 0.0275) * (1 if hinge == 'L' else -1); B.add('brass', K._knob(), D @ _T(kx, 0, 0.11))
    # crockery behind the glass (few pieces)
    plate = [(0.0, 0.0), (0.06, 0.0), (0.065, 0.004), (0.11, 0.012), (0.125, 0.02), (0.122, 0.022), (0.105, 0.016), (0.06, 0.008), (0.0, 0.006)]
    for i in range(5): B.add('glaze_ivory', _lathe(plate, 32), FW @ _T(0.25, -0.30, z0s + i * 0.016) @ _RZ(i * 31))
    bowl = lambda r, hh: [(0.0, 0.0), (r * 0.42, 0.0), (r * 0.45, 0.004), (r * 0.82, hh * 0.55), (r, hh), (r - 0.003, hh + 0.001), (r * 0.80, hh * 0.56), (r * 0.42, 0.008), (0.0, 0.007)]
    for i in range(3): B.add('glaze_terra', _lathe(bowl(0.075, 0.065), 28), FW @ _T(0.55, -0.30, z0s + i * 0.03))
    for jx, r, h, g in ((0.17, 0.055, 0.20, 'glaze_ivory'), (0.33, 0.05, 0.16, 'glaze_sage'), (0.58, 0.06, 0.13, 'glaze_ochre')):
        p = FW @ Vector((jx, -0.30, z1s)); K._jar(B, p.x, p.y, p.z, r, h, g)
    for i in range(3): B.add('glaze_sage', _lathe(bowl(0.08, 0.06), 28), FW @ _T(0.30, -0.30, z2s + i * 0.028))
    B.add('glaze_ivory', _lathe([(0.0, 0.0), (0.05, 0.0), (0.07, 0.08), (0.06, 0.18), (0.04, 0.22), (0.045, 0.25), (0.0, 0.25)], 28), FW @ _T(0.55, -0.30, z2s))
    # fridge housing: freezer drawer, tall fridge door with a bar handle, top box
    a, b = mid + 0.009, L - e
    B.add('sage', _box(a, b, yc, 0, PLINTH, TALL_TOP), FW)
    _front(B, FW, a, b, F0, 0.78, yf, 'sage', hw='cup')
    _front(B, FW, a, b, 0.783, 2.10, yf, 'sage', hw=None)
    K._bar_handle(B, FW, (a + 0.06, yf, 1.02), (a + 0.06, yf, 1.52), (0, -1, 0), r=0.009, standoff=0.036, inset=0.04, key='brass')
    _front(B, FW, a, b, 2.103, TALL_TOP - 0.003, yf, 'sage', hw='knob', hinge='R', knob_z=0.07)
    # stepped cornice up to the ceiling, notched round the rafter
    notch = [(y - TALL_Y0 - 0.075, y - TALL_Y0 + 0.075) for y in RAFTERS_Y if TALL_Y0 - 0.1 < y < TALL_Y1 + 0.1]
    for z0, z1, pr in ((TALL_TOP, 2.738, 0.012), (2.738, 2.80, 0.03), (2.80, 2.86, 0.045), (2.86, CEIL - 0.001, 0.056)):
        spans = [(-pr, L + pr)]
        if z1 > 2.74:
            for n0, n1 in notch: spans = [s for sp in spans for s in ((sp[0], min(sp[1], n0)), (max(sp[0], n1), sp[1])) if s[1] - s[0] > 0.01]
        for s0, s1 in spans: B.add('sage', _box(s0, s1, yf - pr, 0, z0, z1, bevel=0.004), FW)

# ------------------------------------------------------------------------------------------------ island
def _island(B, rng):
    L, D = IS_X1 - IS_X0, IS_Y1 - IS_Y0; F = _frame(IS_X1, IS_Y0, 180); yf = -D; e = DT
    for x, rot in ((0.0, -90), (L, 90)): B.add('sage', _door(D, F1 - 0.0), F @ _T(x, -D / 2, 0.0) @ _RZ(rot))
    u = (L - 2 * e); w1 = 0.36; w2 = u - 2 * w1
    K._base_units(B, F, e, [('dl', w1, 1, 1, False, 'R'), ('dl', w2, 1, 2, True), ('dl', w1, 1, 1, False, 'L')], yf, key='sage')
    xs = e
    for w in (w1, w2, w1): B.add('sage', _door(w - GAP, F1 - F0), F @ _T(xs + w / 2, 0, F0) @ _RZ(180)); xs += w
    g = 0.0015; yc0, yc1 = yf + DT + g, -DT - g
    sx = IS_X1 - SINK_C[0]; sy = -(SINK_C[1] - IS_Y0); hw, hd = SINK_WD[0] / 2 + 0.012, SINK_WD[1] / 2 + 0.012
    for a, b, c, d in ((e + g, sx - hw, yc0, yc1), (sx - hw, sx + hw, yc0, sy - hd), (sx - hw, sx + hw, sy + hd, yc1), (sx + hw, L - e - g, yc0, yc1)):
        B.add('sage', _box(a, b, c, d, PLINTH, WT0 - 0.001), F)
    B.add('sage', _box(0.045, L - 0.045, yf + 0.05, -0.045, 0, PLINTH), F)
    x0, x1, y0, y1 = TOP_IS; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    B.add('terrazzo', _prism(_rrect(cx, cy, x1 - x0, y1 - y0, 0.01, 4), WT0, WT1, holes=[_rrect(SINK_C[0], SINK_C[1], SINK_WD[0], SINK_WD[1], 0.03, 5)], top_r=0.004, bot_r=0.002, hole_r=0.003))
    K._sink_bowl(B, SINK_C[0], SINK_C[1], w=SINK_WD[0], d=SINK_WD[1], z_top=WT0)
    K._tap(B, SINK_C[0], SINK_C[1] - SINK_WD[1] / 2 - 0.065, WT1, key='brass', reach=0.22, rise=0.32, face=180)
    # lemons in an ivory bowl at the seating end
    bx, by = -0.66, 5.20; outer = [(0.0, 0.0), (0.05, 0.0), (0.052, 0.006), (0.09, 0.03), (0.125, 0.065), (0.135, 0.08), (0.131, 0.082), (0.118, 0.068), (0.085, 0.036), (0.04, 0.016), (0.0, 0.014)]
    B.add('glaze_ivory', _lathe(outer, 36), _T(bx, by, WT1))
    items = [(0.07, 0, 0.033), (0.07, 120, 0.032), (0.07, 240, 0.034), (0.0, 0, 0.032), (0.045, 60, 0.031)]
    spots = K._settle(items, [(0.118, 0.068), (0.085, 0.036), (0.04, 0.016), (0.0, 0.014)])
    for (rho, ang, r), (fx, fy, fz, _) in zip(items, spots):
        R = Matrix.Rotation(rng.uniform(0, 6.28), 4, 'Z') @ Matrix.Rotation(rng.uniform(1.2, 1.6), 4, 'X')
        for key, bm in K._fruit('lemon', r, rng): B.add(key, bm, _T(bx + fx, by + fy, WT1 + fz) @ R)

# ------------------------------------------------------------------------------------------------ stools, pendants, sconce
def _stool(B, x, y, rot=0.0):
    T = _T(x, y, 0) @ _RZ(rot); zs = 0.60
    rr = lambda z: 0.205 - (0.205 - 0.135) * (z / zs)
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
    B.add('cream', _lathe([(0.0, zs + 0.008), (0.160, zs + 0.008), (0.172, zs + 0.016), (0.178, zs + 0.034), (0.172, zs + 0.054), (0.155, zs + 0.064), (0.10, zs + 0.069), (0.0, zs + 0.071)], 48), T)

def _pendant(B, x, y, z_bottom=1.70):
    """copper bell: canopy on the ceiling, thin copper rod, bell 26 cm with an ivory enamel inside, warm bulb"""
    H = 0.205; zt = z_bottom + H; T = _T(x, y, zt)
    outer = [(0.0, 0.0), (0.024, 0.0), (0.028, -0.012), (0.032, -0.045), (0.055, -0.08), (0.09, -0.12), (0.113, -0.16), (0.124, -0.19), (0.130, -0.203), (0.128, -0.206), (0.124, -0.206)]
    inner = [(0.124, -0.206), (0.121, -0.192), (0.110, -0.162), (0.087, -0.123), (0.052, -0.084), (0.029, -0.05), (0.0, -0.046)]
    B.add('copper', _lathe(outer, 40), T); B.add('enamel_in', _lathe(inner, 40), T)
    B.add('copper', _lathe([(0.0, 0.0), (0.012, 0.0), (0.012, 0.03), (0.0, 0.03)], 16), T)                       # top cap
    B.add('copper', _sweep([(x, y, zt + 0.03), (x, y, CEIL - 0.02)], 0.0045, 10))
    B.add('copper', _lathe([(0.0, -0.025), (0.05, -0.025), (0.06, -0.02), (0.06, -0.003), (0.058, 0.0), (0.0, 0.0)], 32), _T(x, y, CEIL - 0.001))
    B.add('brass', _lathe([(0.0, -0.075), (0.013, -0.075), (0.013, -0.046), (0.0, -0.046)], 16), T)              # lamp holder
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=0.03); B.add('bulb', bm, T @ _T(0, 0, -0.105))
    return Vector((x, y, zt - 0.105))

def _sconce(B):
    """small antique-brass wall sconce with a frosted glass shade, on the east wall above the print"""
    M = _T(WX1, 6.80, 1.96) @ _RZ(-90)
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
    path = os.path.join(GEN, 'runner_flatweave.png')
    if os.path.exists(path): return path
    import numpy as np
    from PIL import Image
    os.makedirs(GEN, exist_ok=True); W, H = 1800, 570; rng = np.random.default_rng(3)
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    base = np.array([236, 229, 213], np.float32)
    rib = 0.035 * np.sin(x * 2 * np.pi / 3.2) + 0.02 * np.sin(y * 2 * np.pi / 2.4)
    slub = np.repeat(rng.normal(0, 0.025, (H, 1)), W, axis=1) + rng.normal(0, 0.02, (H, W))
    img = base[None, None, :] * (1 + rib + slub)[..., None]
    # woven border: two taupe lines with a row of small dashes between, ~7 cm in from the edge
    dx = np.minimum(x, W - 1 - x); dy = np.minimum(y, H - 1 - y); dd = np.minimum(dx, dy)
    taupe = np.array([150, 138, 118], np.float32); dark = np.array([110, 100, 86], np.float32)
    for lo, hi, c in ((40, 46, taupe), (74, 80, taupe)):
        m = (dd >= lo) & (dd < hi); img[m] = c * (1 + slub[m][:, None] * 0.5)
    band = (dd >= 52) & (dd < 68)
    along = np.where(dx < dy, y, x); dash = (np.mod(along, 22) < 11) & (np.abs(dd - 60) < 4)
    img[band & dash] = dark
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
    """framed botanical print on the east wall (frame 42 x 54 cm), image plane faces west"""
    M = _T(WX1, 6.80, 1.47) @ _RZ(-90); w, h, fw, fd = 0.42, 0.54, 0.028, 0.028
    for a, b, c, d_ in ((-w / 2, w / 2, -h / 2, -h / 2 + fw), (-w / 2, w / 2, h / 2 - fw, h / 2), (-w / 2, -w / 2 + fw, -h / 2, h / 2), (w / 2 - fw, w / 2, -h / 2, h / 2)):
        B.add('frame_wood', _box(a, b, -fd, 0, c, d_, bevel=0.004), M)
    B.add('frame_wood', _box(-w / 2 + fw, w / 2 - fw, -0.006, 0, -h / 2 + fw, h / 2 - fw), M)
    iw, ih = w / 2 - fw, h / 2 - fw; y = -0.0075
    cs = [M @ Vector(c) for c in ((-iw, y, -ih), (iw, y, -ih), (iw, y, ih), (-iw, y, ih))]
    o = _uv_plane('Kitchen v7 – botanical print', cs, ((0, 0), (1, 0), (1, 1), (0, 1)), _image_material('Kitchen v7 botanical print', _print_image(), 0.8))
    o.data.update()
    if o.data.polygons[0].normal.x > 0: o.data.flip_normals()
    adopt(root, o); return o

def _rug(root):
    x0, x1, y0, y1, t = -2.55, -0.15, 6.11, 6.89, 0.007
    m = _image_material('Kitchen v7 runner rug', _rug_image(), 0.95, bump=0.25)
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
def _window(M):
    """replace the black frame of 'Window Kitchen – outside' by a painted multi-pane frame (4 x 3 lites) in the same opening"""
    old = bpy.data.objects.get('Window Kitchen – outside frame'); emp = bpy.data.objects.get('Window Kitchen – outside')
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
    for n in ('Kitchen v7 – window frame', 'Kitchen v7 – window glass'):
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
    add(_box(x0, x0 + fw, y0, y1, z0, z1, bevel=0.003)); add(_box(x1 - fw, x1, y0, y1, z0, z1, bevel=0.003))
    ix0, ix1, iz0, iz1 = x0 + fw, x1 - fw, z0 + fw + 0.01, z1 - fw
    for i in (1, 2, 3):
        x = ix0 + (ix1 - ix0) * i / 4; w = 0.045 if i == 2 else bw
        add(_box(x - w / 2, x + w / 2, y0 + 0.006, y1 - 0.006, iz0 - 0.001, iz1 + 0.001, bevel=0.003))
    for j in (1, 2):
        z = iz0 + (iz1 - iz0) * j / 3; add(_box(ix0 - 0.001, ix1 + 0.001, y0 + 0.012, y1 - 0.012, z - bw / 2, z + bw / 2, bevel=0.003))
    fr = obj_from_bm('Kitchen v7 – window frame', bm, M['win']); smooth(fr, 40); fr['box'] = list(box)
    gl = _uv_plane('Kitchen v7 – window glass', [(ix0, yc, iz0), (ix1, yc, iz0), (ix1, yc, iz1), (ix0, yc, iz1)], ((0, 0), (1, 0), (1, 1), (0, 1)), glass_mat)
    st = bpy.data.collections.get('Structure')
    for o in (fr, gl):
        if st:
            for c in list(o.users_collection): c.objects.unlink(o)
            st.objects.link(o)
        if emp: mw = o.matrix_world.copy(); o.parent = emp; o.matrix_world = mw
    return [fr, gl]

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
                                                                          or o.name.startswith('Kitchen – Stool') or o.name.startswith('Kitchen – Pot plant'))]
    for r in roots:
        fam = _family(r); gone += [o.name for o in fam]; _remove(fam)
    for l in lamps: gone.append(l.name); _remove([l])
    for m in list(bpy.data.meshes):
        if m.users == 0: bpy.data.meshes.remove(m)
    return gone

def _light(root, name, loc, energy, color=(1.0, 0.78, 0.55), radius=0.03, kind='POINT'):
    ld = bpy.data.lights.new(name, kind); ld.energy = energy; ld.color = color; ld.shadow_soft_size = radius
    o = bpy.data.objects.new(name, ld); bpy.context.scene.collection.objects.link(o); o.location = loc; adopt(root, o); return o

def apply(verbose=True):
    gone = cleanup()
    root = new_root(ROOT); B = K._Batch(); M = _materials(); rng = random.Random(21)
    saved = (K.F1, K.TOP0)
    K.F1, K.TOP0 = F1, WT0
    try:
        _north_run(B); pan_z = _range(B); _hood(B); _corner_shelf(B, M, rng); _tall_bank(B, rng); _island(B, rng)
        K._kettle(B, (RANGE_X0 + RANGE_X1) / 2 - 0.20, 7.399, pan_z, face=-120)
        _plant(B, _T(-1.72, 7.36, WT1), rng, pot_r=0.07, pot_h=0.12, stems=9, hmin=0.10, hmax=0.20, leaf=0.05)                 # basil on the window counter
        _plant(B, _T(0.47, 6.70, WT1), rng, pot_r=0.105, pot_h=0.18, stems=15, hmin=0.16, hmax=0.36, leaf=0.085)               # terracotta pot under the print
        for x in (-1.42, -0.78): _stool(B, x, 4.70, rot=0.0)
        pts = [_pendant(B, x, y) for x, y in PENDANTS]
        sc = _sconce(B)
        extra = [_print(root, B), _rug(root)]
    finally:
        K.F1, K.TOP0 = saved
    objs = B.flush(root, 'Kitchen v7', M) + extra
    for i, p in enumerate(pts): objs.append(_light(root, f'Kitchen v7 – pendant light {i + 1}', p, 28.0))
    objs.append(_light(root, 'Kitchen v7 – sconce light', sc, 7.0, radius=0.02))
    objs += _window(M)
    kc = bpy.data.collections.get('Kitchen')
    if kc:
        for o in [root] + list(root.children_recursive):
            for c in list(o.users_collection): c.objects.unlink(o)
            kc.objects.link(o)
    root['emitters'] = [o.name for o in objs if o.type == 'LIGHT' or o.name.split('.')[-1] in ('bulb', 'spot', 'frosted')]
    if verbose: print('v7_main_kitchen: removed', len(gone), 'objects; built', len(objs), 'objects under', ROOT)
    return root

if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    src, dst = argv[0], argv[1]
    if os.path.abspath(dst) in {os.path.abspath(os.path.join(S, 'out', n)) for n in ('v5.blend', 'v7.blend')}: sys.exit('refusing to overwrite ' + dst)
    bpy.ops.wm.open_mainfile(filepath=src); apply()
    bpy.ops.wm.save_as_mainfile(filepath=dst, compress=True); print('saved', dst)
