"""build the preview chain as it ships: v5 -> v8_wallfix (ad87e9d) -> v7_kitchen -> v7_dining_ceiling (helper K 37443bf) -> v8_walkin_pantry -> v7_main_kitchen (helper Y) [v8_diningwall (helper P) after v8_walkin_pantry]
   (python3 build.py v7  = v5 -> v7_kitchen -> v7_dining_ceiling only)
   PREVIEW-ONLY stand-ins for other packages (not in any module; coordinator r2): palm wall -> peacock-teal limewash #0f5a60 (Option B,
   dining + family-lounge west wall and the passage-arch face, lime reveals), cane dining chairs, tan leather lounge sofa + cane lounge armchair hidden."""
import bpy, sys, os
W = os.environ.get('V8_WORK', os.path.expanduser('~/w'))   # holds out/v5.blend and a copy of scene/ (V8_PLAN0/V8_PLAN1 -> plans/*.json for wallfix)
sys.path.insert(0, os.path.join(W, 'scene', 'mods'))
full = 'v7' not in sys.argv[1:]
bpy.ops.wm.open_mainfile(filepath=os.path.join(W, 'out', 'v5.blend'))
if full:
    import v8_wallfix; v8_wallfix.apply()
import v7_kitchen, v7_dining_ceiling
v7_kitchen.apply(); v7_dining_ceiling.apply()

def preview_standins():
    """PREVIEW ONLY (other packages): hide the cane dining chairs, the tan leather lounge sofa (+ its sofa-back console, books, vase) and the cane lounge armchair; a low 2700 K
    fill inside the main kitchen so its sage run seen through the arch in 04 lifts out of olive (reported to helper Y)"""
    import common as C, v5_baths as VB
    hid = []
    for o in bpy.data.objects:
        if o.parent is None and (o.name.startswith('Dining – Chair') or o.name in ('Family Lounge – Sofa #126', 'Family Lounge – Armchair #133', 'Family Lounge – Console #127', 'Family Lounge – Books #130', 'Family Lounge – Vase #129')):
            for q in C.family(o): q.hide_render = True
            hid.append(o.name)
    li = VB._light('PREVIEW main kitchen fill', 'AREA', (-1.2, 5.6, 2.55), 35.0, aim=(-1.5, 7.2, 1.2), sx=1.2, sy=0.5)
    li.data.use_temperature = True; li.data.temperature = 2700; li.data.color = (1, 1, 1); li.visible_camera = False; li.visible_glossy = False
    print('PREVIEW stand-ins: hidden %s; main-kitchen 2700 K fill' % hid)

if full:
    import v8_walkin_pantry; v8_walkin_pantry.apply()
    import v8_diningwall; v8_diningwall.apply()               # helper P (apartment-13c-helper-p a242fa4): teal limewash + reeded teak pilasters (needs the v7 arches)
    import v7_main_kitchen; v7_main_kitchen.apply()          # helper Y (apartment-13c-helper-y c88109f): the main kitchen seen through the arch in 04
    if os.environ.get('PREVIEW_STANDINS', '1') == '1': preview_standins()
dst = os.path.join(W, 'out', 'v8.blend' if full else 'v7.blend')
bpy.ops.wm.save_as_mainfile(filepath=dst, copy=True); print('SAVED', dst)
