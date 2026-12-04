"""build the preview chain as it ships: v5 -> v8_wallfix -> v7_kitchen -> v7_dining_ceiling -> v8_walkin_pantry
   (python3 build.py v7  = v5 -> v7_kitchen -> v7_dining_ceiling only)"""
import bpy, sys, os
W = os.environ.get('V8_WORK', os.path.expanduser('~/w'))   # holds out/v5.blend and a copy of scene/ (V8_PLAN0/V8_PLAN1 -> plans/*.json for wallfix); sys.path.insert(0, os.path.join(W, 'scene', 'mods'))
full = 'v7' not in sys.argv[1:]
bpy.ops.wm.open_mainfile(filepath=os.path.join(W, 'out', 'v5.blend'))
if full:
    import v8_wallfix; v8_wallfix.apply()
import v7_kitchen, v7_dining_ceiling
v7_kitchen.apply(); v7_dining_ceiling.apply()
if full:
    import v8_walkin_pantry; v8_walkin_pantry.apply()
dst = os.path.join(W, 'out', 'v8.blend' if full else 'v7.blend')
bpy.ops.wm.save_as_mainfile(filepath=dst, copy=True); print('SAVED', dst)
