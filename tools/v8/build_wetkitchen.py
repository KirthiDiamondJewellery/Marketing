"""build the preview chain as it ships: v5 -> v8_wallfix -> v7_kitchen -> v7_dining_ceiling -> v8_walkin_pantry -> v7_main_kitchen (helper Y)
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
    import common as C
    teal = C.mat('PREVIEW teal limewash', '#0f5a60', 0.88); C.add_bump(teal, scale=40.0, strength=0.06)
    w = bpy.data.objects['Walls']; me = w.data
    for i, m in enumerate(me.materials):
        if m and m.name == 'Wallpaper palm_dark': me.materials[i] = teal
    if teal.name not in [m.name for m in me.materials if m]: me.materials.append(teal)
    ti = [m.name if m else None for m in me.materials].index(teal.name); mw = w.matrix_world; n = 0
    for p in me.polygons:                                   # dining + family-lounge west wall face (x -3.469, facing +x), one continuous field
        c = mw @ p.center
        if p.normal.x > 0.9 and abs(c.x + 3.469) < 0.03 and -5.37 < c.y < 3.95: p.material_index = ti; n += 1
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.name.startswith('v8_wallfix') and o.material_slots:
            for sl in o.material_slots:
                if sl.material and sl.material.name == 'Wallpaper palm_dark': sl.link = 'OBJECT'; sl.material = teal
    pa = bpy.data.objects.get('Passage arch wall')
    if pa:                                                  # arch face on the lounge side teal, reveals + soffit stay lime
        pa.data.materials.append(teal); k = len(pa.data.materials) - 1
        for p in pa.data.polygons:
            if p.normal.x > 0.9: p.material_index = k
    hid = []
    for o in bpy.data.objects:
        if o.parent is None and (o.name.startswith('Dining – Chair') or o.name in ('Family Lounge – Sofa #126', 'Family Lounge – Armchair #133')):
            for q in C.family(o): q.hide_render = True
            hid.append(o.name)
    print('PREVIEW stand-ins: teal on %d wall faces + passage-arch face; hidden %s' % (n, hid))

if full:
    import v8_walkin_pantry; v8_walkin_pantry.apply()
    import v7_main_kitchen; v7_main_kitchen.apply()          # helper Y (apartment-13c-helper-y f450f79): the main kitchen seen through the arch in 04
    if os.environ.get('PREVIEW_STANDINS', '1') == '1': preview_standins()
dst = os.path.join(W, 'out', 'v8.blend' if full else 'v7.blend')
bpy.ops.wm.save_as_mainfile(filepath=dst, copy=True); print('SAVED', dst)
