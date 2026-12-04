"""test chain: out/v7.blend -> v7_dining_ceiling (memory) -> v7_main_kitchen -> save out/v7_main_chain.blend"""
import bpy, sys
sys.path.insert(0, 'mods')
bpy.ops.wm.open_mainfile(filepath='out/v7.blend')
import v7_dining_ceiling as DC; DC.apply(log=lambda *a: None)
import v7_main_kitchen as MK; MK.apply()
bpy.ops.wm.save_as_mainfile(filepath='out/v7_main_chain.blend', compress=True); print('saved out/v7_main_chain.blend')
