"""run v8_wallfix without its master re-plan step (needs the texture library this machine lacks)"""
import bpy, sys, os
sys.path[:0]=[os.path.expanduser('~/w/scene/mods'), os.path.expanduser('~/w/scene/tools')]
src,dst=sys.argv[-2],sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=src)
import v8_wallfix as W
for n in ('_master_clear','_architecture','_bedroom','_joinery','_walkin_dressing','check_master'):
    setattr(W, n, lambda *a, **k: None)
W._mats=lambda *a,**k: {}
W.apply()
bpy.ops.wm.save_as_mainfile(filepath=dst, compress=True)
print('SAVED',dst)
