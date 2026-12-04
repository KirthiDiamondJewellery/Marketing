import bpy, sys, os
sys.path.insert(0, os.path.expanduser('~/w/scene/mods'))
bpy.ops.wm.open_mainfile(filepath=os.path.expanduser('~/w/out/v5.blend'))
import v7_kitchen, v7_dining_ceiling
v7_kitchen.apply(); v7_dining_ceiling.apply()
bpy.ops.wm.save_as_mainfile(filepath=os.path.expanduser('~/w/out/v7.blend'), copy=True); print('SAVED')
