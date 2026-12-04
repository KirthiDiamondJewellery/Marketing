"""Temporal accumulation by exact reprojection (static scene, known cameras, per-frame depth).  Used by synth.py.
Each frame's light is split into D (diffuse, view independent) and S (everything else: glossy, emission, sky). D is accumulated
over a wide window of neighbouring frames; S over a window that narrows with decreasing roughness (sharp reflections move
differently from the surface they are seen on); planar mirrors are reprojected with the depth of the reflected surface.
   fr  = load(dir, f, fps)                          -> Frame
   acc = accumulate(dir, f, fps, radius, sigma)     -> dict(color, albedo, normal, count, cur)"""
import os, sys, math, numpy as np, cv2, OpenEXR
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bpy  # noqa: F401
import campath as cp
SKY = 1.0e4
class Frame: pass
_cache = {}
def exr_channels(path):
    ch = {}
    with OpenEXR.File(path) as x:
        for p in x.parts:
            for k, v in p.channels.items(): ch[k] = v.pixels
    return ch
def pick(ch, suffix):
    for k in ch:
        if k.endswith(suffix): return ch[k]
    raise KeyError(suffix + ' not in ' + ', '.join(ch))
def pose(t):
    loc, rot = cp.pose(t); return np.array(rot.to_matrix(), dtype=np.float64), np.array(loc, dtype=np.float64)
_rays = {}
def rays(H, W):
    if (H, W) not in _rays:
        fx = W * cp.LENS / cp.SENSOR_W; i, j = np.meshgrid(np.arange(W, dtype=np.float64) + 0.5, np.arange(H, dtype=np.float64) + 0.5)
        r = np.stack([(i - W / 2) / fx, -(j - H / 2) / fx, -np.ones_like(i)], -1)
        _rays[(H, W)] = (r, fx, (1.0 / np.linalg.norm(r, axis=-1)).astype(np.float32))
    return _rays[(H, W)]
def f32(a): return np.ascontiguousarray(a, dtype=np.float32)
def load(d, f, fps, keep=40):
    key = (d, f)
    if key in _cache: return _cache[key]
    ch = exr_channels(os.path.join(d, f'f_{f:05d}.exr')); fr = Frame(); fr.f = f
    comb = f32(pick(ch, 'Combined')[..., :3]); H, W = comb.shape[:2]; _, _, cosr = rays(H, W)
    fr.D = f32(pick(ch, 'Diffuse Color')[..., :3]) * (f32(pick(ch, 'Diffuse Direct')[..., :3]) + f32(pick(ch, 'Diffuse Indirect')[..., :3]))
    fr.S = comb - fr.D; fr.color = comb
    z = np.array(pick(ch, 'ViewLayer.Depth.Z') if 'ViewLayer.Depth.Z' in ch else pick(ch, '.Depth.Z'), dtype=np.float32); sky = ~np.isfinite(z) | (z > SKY); z[sky] = SKY
    fr.albedo = f32(pick(ch, 'Denoising Albedo')[..., :3])
    fr.normal = np.stack([pick(ch, 'Denoising Normal.X'), pick(ch, 'Denoising Normal.Y'), pick(ch, 'Denoising Normal.Z')], -1).astype(np.float32)
    fr.rough = np.clip(f32(pick(ch, 'Denoising Roughness.X')), 0, 1); spec = f32(pick(ch, 'Denoising Specular Albedo')[..., :3]).max(axis=-1)
    zv = f32(pick(ch, 'Denoising Depth.Z')) * cosr                               # depth of the first rough surface along the specular chain
    fr.mirror = (fr.rough < 0.08) & (spec > 0.4) & (zv > z * 1.03) & ~sky            # mirror-like: reproject with the reflected surface's depth
    z = np.where(fr.mirror, np.minimum(zv, SKY), z)
    fr.sky = sky; fr.depth = z; fr.w = 1.0 / z
    fr.R, fr.C = pose(f / fps)
    w = fr.w; gx = np.zeros_like(w); gy = np.zeros_like(w); cx = np.zeros_like(w); cy = np.zeros_like(w)
    gx[:, 1:-1] = np.abs(w[:, 2:] - w[:, :-2]) * 0.5; gy[1:-1] = np.abs(w[2:] - w[:-2]) * 0.5
    cx[:, 1:-1] = np.abs(w[:, 2:] - 2 * w[:, 1:-1] + w[:, :-2]); cy[1:-1] = np.abs(w[2:] - 2 * w[1:-1] + w[:-2])
    fr.slope = np.maximum(gx, gy)                                           # change of inverse depth per pixel (large on grazing surfaces)
    edge = (np.maximum(cx, cy) > 0.02 * w + 2e-4).astype(np.uint8)          # inverse depth is affine on planes: 2nd difference = discontinuity
    fr.smooth = 1 - cv2.dilate(edge, np.ones((3, 3), np.uint8))             # 1 where the neighbourhood is one continuous surface
    _cache[key] = fr
    for k in sorted(_cache)[:-keep]: del _cache[k]
    return fr
def reproject(cur, src, interp=cv2.INTER_CUBIC, tol=0.015):
    """sample src at the positions where the surface points seen by cur appear in src -> (D, S, albedo, normal, valid)"""
    H, W = cur.depth.shape; ry, fx, _ = rays(H, W)
    M = src.R.T @ cur.R; tv = src.R.T @ (cur.C - src.C)
    pc = (ry @ M.T) * cur.depth[..., None].astype(np.float64) + tv
    z = -pc[..., 2]; zs = np.where(z > 1e-3, z, 1e-3)
    mx = (fx * pc[..., 0] / zs + W / 2 - 0.5).astype(np.float32); my = (H / 2 - fx * pc[..., 1] / zs - 0.5).astype(np.float32)
    B = dict(borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    ws = cv2.remap(src.w, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=-1)
    sm = cv2.remap(src.smooth, mx, my, cv2.INTER_NEAREST, **B); sl = cv2.remap(src.slope, mx, my, cv2.INTER_NEAREST, **B)
    we = (1.0 / zs).astype(np.float32)
    valid = (z > 0.05) & (mx > 0.5) & (my > 0.5) & (mx < W - 1.5) & (my < H - 1.5) & (sm > 0) & (np.abs(ws - we) < tol * we + 1.0 * (sl + cur.slope) + 1e-5)
    R = dict(borderMode=cv2.BORDER_REPLICATE)
    return (cv2.remap(src.D, mx, my, interp, **R), cv2.remap(src.S, mx, my, interp, **R), cv2.remap(src.albedo, mx, my, interp, **R),
            cv2.remap(src.normal, mx, my, cv2.INTER_LINEAR, **R), valid)
def smoothstep(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def accumulate(d, f, fps, radius=6, sigma=3.5, sigma_min=0.8, f_min=0, f_max=10 ** 9, clampv=48.0):
    cur = load(d, f, fps); H, W = cur.depth.shape
    aD = np.clip(cur.D, 0, clampv); aS = np.clip(cur.S, -clampv, clampv); aal = cur.albedo.copy(); anr = cur.normal.copy()
    wD = np.ones((H, W), np.float32); wS = np.ones((H, W), np.float32); cnt = np.ones((H, W), np.float32)
    sigS = np.where(cur.mirror | cur.sky, sigma, sigma_min + (sigma - sigma_min) * smoothstep(0.1, 0.45, cur.rough)).astype(np.float32)
    for df in range(-radius, radius + 1):
        g = f + df
        if df == 0 or g < f_min or g > f_max or not os.path.exists(os.path.join(d, f'f_{g:05d}.exr')): continue
        src = load(d, g, fps); D, S, alb, nrm, valid = reproject(cur, src)
        wd = (math.exp(-df * df / (2 * sigma * sigma)) * valid).astype(np.float32); ws = (np.exp(-df * df / (2 * sigS * sigS)) * valid).astype(np.float32)
        aD += np.clip(D, 0, clampv) * wd[..., None]; aS += np.clip(S, -clampv, clampv) * ws[..., None]
        aal += np.clip(alb, 0, 8) * wd[..., None]; anr += nrm * wd[..., None]; wD += wd; wS += ws; cnt += valid
    col = np.maximum(aD / wD[..., None] + aS / wS[..., None], 0)
    return {'color': col, 'albedo': aal / wD[..., None], 'normal': anr / wD[..., None], 'count': cnt, 'cur': cur, 'wS': wS}
