"""Window-glass material whose depth pass is deterministic (needed by the reprojection step of the walkthrough render).
Cycles writes the depth pass at a semi-transparent surface only when the first sample happens to interact with it, which makes
the depth random per pixel. This material is PURELY transparent (slightly tinted) where the Fresnel reflectance is below 10 %,
and reflective above; with the view layer's alpha threshold at 0.2 the depth is then well defined almost everywhere.
   make_window_glass(mat)        rewrite mat's node tree in place
   fix_scene_glass()             apply to every pane-like glass material in the file (returns the names)"""
import bpy
def make_window_glass(mat, tint=(0.93, 0.965, 0.955), ior=1.5):
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new
    out = N('ShaderNodeOutputMaterial'); mix = N('ShaderNodeMixShader'); tr = N('ShaderNodeBsdfTransparent'); gl = N('ShaderNodeBsdfGlossy')
    # Schlick reflectance from |cos| so that both faces of a pane behave alike (the Fresnel node inverts the IOR on back faces,
    # which gives total internal reflection inside a non-refracting pane and traps the ray)
    geo = N('ShaderNodeNewGeometry'); dot = N('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'; L(geo.outputs['Incoming'], dot.inputs[0]); L(geo.outputs['Normal'], dot.inputs[1])
    ab = N('ShaderNodeMath'); ab.operation = 'ABSOLUTE'; L(dot.outputs['Value'], ab.inputs[0])
    om = N('ShaderNodeMath'); om.operation = 'SUBTRACT'; om.inputs[0].default_value = 1.0; L(ab.outputs[0], om.inputs[1])
    pw = N('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 5.0; L(om.outputs[0], pw.inputs[0])
    f0 = ((ior - 1) / (ior + 1)) ** 2
    fr = N('ShaderNodeMath'); fr.operation = 'MULTIPLY_ADD'; fr.inputs[1].default_value = 1 - f0; fr.inputs[2].default_value = f0; L(pw.outputs[0], fr.inputs[0]); fr.use_clamp = True
    ramp = N('ShaderNodeMapRange'); ramp.interpolation_type = 'SMOOTHSTEP'; ramp.inputs['From Min'].default_value = 0.10; ramp.inputs['From Max'].default_value = 0.20
    ramp.inputs['To Min'].default_value = 0.0; ramp.inputs['To Max'].default_value = 1.0
    mul = N('ShaderNodeMath'); mul.operation = 'MULTIPLY'
    tr.inputs['Color'].default_value = (*tint, 1); gl.inputs['Color'].default_value = (1, 1, 1, 1); gl.inputs['Roughness'].default_value = 0.0
    L(fr.outputs[0], ramp.inputs['Value']); L(ramp.outputs[0], mul.inputs[0]); L(fr.outputs[0], mul.inputs[1])
    L(mul.outputs[0], mix.inputs[0]); L(tr.outputs[0], mix.inputs[1]); L(gl.outputs[0], mix.inputs[2]); L(mix.outputs[0], out.inputs['Surface'])
    mat['window_glass'] = True
    try: mat.blend_method = 'BLEND'
    except Exception: pass
    return mat
def is_pane_glass(mat):
    if mat.get('window_glass'): return False
    n = mat.name.lower()
    if n in ('glass', 'glass pane') or n.startswith('glass pane') or n.startswith('glass.'): return True
    return False
def fix_scene_glass():
    done = []
    for m in bpy.data.materials:
        if is_pane_glass(m): make_window_glass(m); done.append(m.name)
    return done
