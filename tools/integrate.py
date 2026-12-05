"""Whole-apartment integration build: v5.blend + every v7/v8 package, in manifest order -> v8.blend.

    python3.13 tools/integrate.py [--manifest tools/integration_manifest.json] [--no-fetch] [--from N] [--to N]
                                  [--checkpoint-every K] [--out PATH] [--workdir ~/w]

1. STAGE (plain git, no bpy): `git fetch origin <branch>` for every branch named in the manifest, then a clean staging tree
   <workdir>/stage = `git archive <stage_ref> scene plans references` (the shared modules common.py, kitchen.py, decor.py ... and
   the v7 modules come from stage_ref), overlaid with each module's OWN files from its source commit: <module>.py plus every sibling
   under scene/mods/ whose name starts with '<module>.' or '<module>_' (json, png textures, *_tex/ dirs, helper scripts) and any
   extra 'assets' listed for it. Module files are never edited. The committed json of each package is kept in stage/committed/ for
   the checks. scene/assets -> <workdir>/assets (persistent cache: river panorama, Poly Haven downloads).
2. BUILD (bpy, one process): opens base_blend (never written), then for each module: sets global_env + its env, runs its 'pre'
   hooks, imports it fresh from the staging dir (every staged module is purged from sys.modules first, so each package sees the
   shared modules exactly as they are on disk), calls apply() with only the keyword arguments its signature accepts (log=, a report
   path, manifest kwargs), runs 'post' hooks (write_log ...). Any exception is caught, logged with its traceback, and the build goes on.
   Object snapshots before/after each module give created / removed / moved / modified-material lists independent of the packages'
   own logs. Optional checkpoints (<workdir>/out/ckpt/NN_<module>.blend) allow --from N to resume.
3. GLOBAL STEPS: door_teak_retune ('Door teak' -> old teak, mean albedo #7a4f2c inside #6b4428..#8a5a30, measured by a Cycles
   diffuse-colour bake and corrected with a multiply node in front of Base Color).
4. Saves out_blend and <workdir>/out/integration/build_log.json (+ reports/<module>.json, the per-module apply() return values).
"""
import os, sys, json, time, subprocess, shutil, argparse, traceback, importlib, importlib.util, inspect, io, math, tarfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def sh(*a, check=True, binary=False):
    r = subprocess.run(list(a), cwd=REPO, capture_output=True)
    if check and r.returncode: raise RuntimeError(f'{a}: {r.stderr.decode(errors="replace")}')
    return r.stdout if binary else r.stdout.decode()


# ============================================================================================ 1. staging
def stage(man, work, fetch=True):
    st = os.path.join(work, 'stage')
    branches = sorted({m['branch'] for m in man['modules']} | {man['stage_ref'].split('/', 1)[1]} | {b for m in man['modules'] for b in m.get('prefer', [])})
    fetched = {}
    if fetch:
        for b in branches:
            for k in range(4):
                r = subprocess.run(['git', 'fetch', 'origin', b], cwd=REPO, capture_output=True)
                if r.returncode == 0 or b"couldn't find remote ref" in r.stderr: break
                time.sleep(2 ** (k + 1))
            fetched[b] = r.returncode == 0
    if fetch and any(m.get('sha') for m in man['modules']):          # pinned commits may sit on any helper branch: fetch them all
        subprocess.run(['git', 'fetch', '-q', 'origin', '+refs/heads/apartment-13c*:refs/remotes/origin/apartment-13c*'], cwd=REPO)
    if os.path.isdir(st): shutil.rmtree(st)
    os.makedirs(st)
    tar = sh('git', 'archive', man['stage_ref'], *man['stage_paths'], binary=True)
    with tarfile.open(fileobj=io.BytesIO(tar)) as t: t.extractall(st)
    mods = os.path.join(st, 'scene', 'mods'); com = os.path.join(st, 'committed'); os.makedirs(com)
    os.makedirs(os.path.join(work, 'assets'), exist_ok=True)
    if not os.path.exists(os.path.join(st, 'scene', 'assets')): os.symlink(os.path.join(work, 'assets'), os.path.join(st, 'scene', 'assets'))
    os.makedirs(os.path.join(work, 'assets', 'ph_cache'), exist_ok=True)
    os.symlink(os.path.join(work, 'assets', 'ph_cache'), os.path.join(mods, 'ph_cache'))
    # S/out: v8_master_walkin_a2 (PLAN1) and v5_baths read plan json from scene/out only; v8_wallfix looks there first, then plans/.
    os.makedirs(os.path.join(st, 'scene', 'out'), exist_ok=True)
    for src, dst in (('plans/plan.json', 'plan.json'), ('plans/corrected/plan_corrected.json', 'plan_corrected.json')):
        if os.path.exists(os.path.join(st, src)): shutil.copy(os.path.join(st, src), os.path.join(st, 'scene', 'out', dst))
    info = []
    for m in man['modules']:
        ref, path = m['source'].split(':', 1)
        for b in m.get('prefer', []):                      # e.g. helper-x owns v7_kitchen once it pushes it
            if m.get('sha'): break
            r = subprocess.run(['git', 'cat-file', '-e', f'origin/{b}:{path}'], cwd=REPO, capture_output=True)
            if r.returncode == 0: ref = f'origin/{b}'; break
        sha = sh('git', 'rev-parse', m.get('sha') or ref).strip()          # 'sha' pins a commit (final manifest); else latest of ref
        subj = sh('git', 'log', '-1', '--format=%h %ci %s', sha).strip()
        if m.get('min_sha'):                               # orchestrator: 'use <branch> @<sha> or later'
            ok = subprocess.run(['git', 'merge-base', '--is-ancestor', m['min_sha'], sha], cwd=REPO).returncode == 0
            if not ok: raise SystemExit(f"{stem}: {ref} @ {sha[:9]} does not contain the required {m['min_sha']}")
        files = [f for f in sh('git', 'ls-tree', '-r', '--name-only', sha, 'scene/mods/').split('\n') if f]
        stem = m['module']
        mine = [f for f in files if f == path or os.path.relpath(f, 'scene/mods').startswith((stem + '.', stem + '_'))]
        for a_ in m.get('assets', []):                     # 'x.py' = one sibling file, 'tex/' = a whole folder under scene/mods
            mine += [f for f in files if (f.startswith('scene/mods/' + a_) if a_.endswith('/') else f == 'scene/mods/' + a_)]
        if path not in files: info.append(dict(module=stem, sha=sha, commit=subj, error=f'{path} not found at {ref}')); continue
        for f in sorted(set(mine)):
            data = sh('git', 'show', f'{sha}:{f}', binary=True)
            dst = os.path.join(st, f); os.makedirs(os.path.dirname(dst), exist_ok=True)
            open(dst, 'wb').write(data)
            if f.endswith('.json'): open(os.path.join(com, os.path.basename(f)), 'wb').write(data)
        info.append(dict(module=stem, ref=ref, sha=sha, commit=subj, files=sorted(set(os.path.relpath(f, 'scene/mods') for f in mine))))
    return st, info, fetched


# ============================================================================================ 2. build helpers (bpy)
def _bpy():
    import bpy
    return bpy


def snapshot():
    bpy = _bpy(); s = {}
    for o in bpy.data.objects:
        mw = o.matrix_world
        s[o.name] = dict(t=tuple(round(v, 4) for v in mw.translation), r=tuple(round(v, 3) for v in mw.to_euler()),
                         sc=tuple(round(v, 3) for v in mw.to_scale()), type=o.type, parent=o.parent.name if o.parent else None,
                         data=o.data.name if o.data else None,
                         mats=tuple(sl.material.name if sl.material else '' for sl in o.material_slots) if o.type == 'MESH' else ())
    return s


def diff(a, b):
    created = [n for n in b if n not in a]; removed = [n for n in a if n not in b]
    moved, remat, remesh = [], [], []
    for n in b:
        if n not in a: continue
        x, y = a[n], b[n]
        d = math.dist(x['t'], y['t']); dr = max(abs(p - q) for p, q in zip(x['r'], y['r']))
        if d > 0.001 or (dr > 0.005 and dr < 6.27) or max(abs(p - q) for p, q in zip(x['sc'], y['sc'])) > 0.002:
            moved.append(dict(name=n, d=round(d, 4), root=y['parent'] is None or y['parent'] not in a or not _parent_moved(a, b, y['parent'])))
        if x['mats'] != y['mats']: remat.append(n)
        if x['data'] != y['data']: remesh.append(n)
    return dict(created=created, removed=removed, moved=moved, rematerialled=remat, remeshed=remesh)


def _parent_moved(a, b, p):
    if p not in a or p not in b: return False
    return math.dist(a[p]['t'], b[p]['t']) > 0.001 or a[p]['r'] != b[p]['r']


def _purge_staged(stdir):
    for k, m in list(sys.modules.items()):
        f = getattr(m, '__file__', None) or ''
        if f and os.path.abspath(f).startswith(stdir): del sys.modules[k]


def _jsonable(x, depth=0):
    if depth > 6: return str(x)
    if isinstance(x, dict): return {str(k): _jsonable(v, depth + 1) for k, v in x.items()}
    if isinstance(x, (list, tuple, set)): return [_jsonable(v, depth + 1) for v in x]
    if isinstance(x, (str, int, float, bool)) or x is None: return x
    return str(x)


def _world_bounds(o):
    from mathutils import Vector
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return Vector((min(v.x for v in bb), min(v.y for v in bb), min(v.z for v in bb))), Vector((max(v.x for v in bb), max(v.y for v in bb), max(v.z for v in bb)))


# ---- pre / post hooks
WALKIN = (-4.85, -8.20, -2.70, -5.55)        # master walk-in (v8_wallfix / A2b): x -4.799..-2.769, y -8.1125..-5.6275


def hook_delete_fullheight_in_master_walkin(mod_name, ctx, log):
    bpy = _bpy(); x0, y0, x1, y1 = WALKIN; gone = []
    for o in list(bpy.data.objects):
        if o.name not in bpy.data.objects or not o.name.startswith('v8_fullheight '): continue
        if o.type in ('MESH', 'LIGHT', 'EMPTY', 'CURVE'):
            lo, hi = _world_bounds(o); cx, cy = (lo.x + hi.x) / 2, (lo.y + hi.y) / 2
            if x0 <= cx <= x1 and y0 <= cy <= y1:
                for c in [o] + list(o.children_recursive):
                    if c.name in bpy.data.objects: gone.append(c.name); bpy.data.objects.remove(c, do_unlink=True)
    log(f'[pre] deleted {len(gone)} v8_fullheight objects inside the master walk-in {WALKIN}')
    return dict(deleted_v8_fullheight_in_walkin=gone)


def hook_write_log(mod, ctx, log):
    fn = getattr(mod, 'write_log', None)
    if fn is None: return {}
    try:
        p = fn(os.path.join(ctx['reports'], mod.__name__ + '.module_log.json'))
        return dict(write_log=p)
    except TypeError:
        return dict(write_log=fn())


UA = 'blender-asset-fetch/1.0'           # same agent as scene/tools/ph.py; Poly Haven answers urllib's default agent with 403


def install_ua_opener():
    import urllib.request
    op = urllib.request.build_opener(); op.addheaders = [('User-Agent', UA)]; urllib.request.install_opener(op)


def fetch_ph_texture(tid, tex_root, res='2k'):
    """Poly Haven (CC0) texture -> <assets>/tex/<tid>/*.jpg + maps.json {Diffuse, Rough, nor_gl, Displacement, AO, arm: path}, the
    layout common.pbr / kitchen._maps / v8_master_walkin_a2.mat_teak read. Cached: nothing is downloaded twice."""
    import urllib.request
    d = os.path.join(tex_root, tid); mj = os.path.join(d, 'maps.json')
    if os.path.exists(mj): return json.load(open(mj))
    os.makedirs(d, exist_ok=True)
    f = json.loads(urllib.request.urlopen(f'https://api.polyhaven.com/files/{tid}', timeout=60).read()); got = {}
    for k in ('Diffuse', 'Rough', 'nor_gl', 'Displacement', 'AO', 'arm'):
        if k not in f or not isinstance(f[k], dict): continue
        r = f[k].get(res) or f[k].get('1k'); fmt = (r or {}).get('jpg') or (r or {}).get('png')
        if not fmt: continue
        dst = os.path.join(d, os.path.basename(fmt['url']))
        if not os.path.exists(dst): urllib.request.urlretrieve(fmt['url'], dst + '.part'); os.replace(dst + '.part', dst)
        got[k] = dst
    json.dump(got, open(mj, 'w'), indent=1); return got


def hook_fetch_textures(mod_name, ctx, log):
    got = {}
    for tid in ctx['entry'].get('textures', []):
        got[tid] = sorted(fetch_ph_texture(tid, os.path.join(ctx['work'], 'assets', 'tex')))
        log(f'[pre] texture {tid}: {got[tid]} (Poly Haven CC0, asset cache)')
    return dict(textures=got)


def _river_running():
    for p in os.listdir('/proc'):
        if not p.isdigit() or int(p) == os.getpid(): continue
        try: cmd = open(f'/proc/{p}/cmdline', 'rb').read().split(b'\0')
        except OSError: continue
        if any(c.endswith(b'v7_river.py') for c in cmd): return True
    return False


def hook_wait_for_river_pano(mod_name, ctx, log):
    """a river panorama render already running (started by hand into the asset cache) is waited for instead of started twice."""
    t = time.time()
    while _river_running() and time.time() - t < 7200: time.sleep(20)
    log(f'[pre] waited {time.time() - t:.0f}s for a running v7_river panorama render')
    return dict(waited_for_river_s=round(time.time() - t))



def hook_river_pano_key(mod_name, ctx, log):
    """the river panorama cache (<assets>/river/*.exr) is keyed by the md5 of the staged v7_river.py (sidecar <pano>.src_md5): a river
    change (e.g. helper-z e77e130) deletes the stale pano so v7_deck renders the new one instead of shipping the old river."""
    import hashlib
    src = os.path.join(ctx['work'], 'stage', 'scene', 'mods', 'v7_river.py')
    if not os.path.exists(src): return dict(river_key='no staged v7_river.py')
    md5 = hashlib.md5(open(src, 'rb').read()).hexdigest(); rd = os.path.join(ctx['work'], 'assets', 'river'); out = {}
    for f in sorted(os.listdir(rd)) if os.path.isdir(rd) else []:
        if not f.endswith('.exr'): continue
        side = os.path.join(rd, f + '.src_md5'); have = open(side).read().strip() if os.path.exists(side) else None
        if have != md5:
            os.remove(os.path.join(rd, f)); out[f] = f'deleted (cache key {have} != staged v7_river.py {md5})'
            log(f'[pre] river pano {f}: stale (v7_river.py changed) -> deleted, v7_deck will re-render it')
        else: out[f] = 'kept (key matches)'
    # v7_deck renders a missing pano itself: record the key for the file it is about to write
    open(os.path.join(rd, '.pending_src_md5'), 'w').write(md5) if os.path.isdir(rd) else None
    return dict(river_key=md5, river_cache=out)

PRE = {'delete_fullheight_in_master_walkin': hook_delete_fullheight_in_master_walkin, 'wait_for_river_pano': hook_wait_for_river_pano,
       'fetch_textures': hook_fetch_textures, 'river_pano_key': hook_river_pano_key}
POST = {'write_log': hook_write_log}


# ---- global step: Door teak -> old teak
TEAK_LO, TEAK_HI, TEAK_TARGET = '#6b4428', '#8a5a30', '#7a4f2c'
WORKDIR = os.path.expanduser('~/w')          # set from --workdir in main()


def _hex2lin(h):
    def f(c): c = int(c, 16) / 255; return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return [f(h[1:3]), f(h[3:5]), f(h[5:7])]


def _lin2hex(c):
    def g(x): x = max(0.0, min(1.0, x)); return round(255 * (x * 12.92 if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055))
    return '#%02x%02x%02x' % tuple(g(v) for v in c[:3])


def _bake_attrs(me, m):
    """geometry attributes the material reads (e.g. Door teak's per-mesh colour attribute 'tone'), filled on the bake plane with their
    mean over the material's real user meshes (white if no user has it), so the bake sees the albedo the scene renders"""
    bpy = _bpy()
    for n in m.node_tree.nodes:
        if n.type != 'ATTRIBUTE' or n.attribute_type != 'GEOMETRY' or not n.attribute_name: continue
        nm = n.attribute_name; acc = [0.0, 0.0, 0.0, 0.0]; k = 0
        for o in bpy.data.objects:
            if o.type != 'MESH' or not any(sl.material == m for sl in o.material_slots): continue
            a = o.data.attributes.get(nm)
            if a is None or a.data_type not in ('FLOAT_COLOR', 'BYTE_COLOR', 'FLOAT_VECTOR', 'FLOAT'): continue
            for d in a.data:
                v = d.color if hasattr(d, 'color') else (d.vector if hasattr(d, 'vector') else (d.value,) * 3)
                for i in range(min(3, len(v))): acc[i] += v[i]
                k += 1
                if k > 20000: break
        mean = [acc[i] / k for i in range(3)] if k else [1.0, 1.0, 1.0]
        if nm in me.attributes: me.attributes.remove(me.attributes[nm])
        at = me.attributes.new(nm, 'FLOAT_COLOR', 'POINT')
        for d in at.data: d.color = (*mean, 1.0)


def bake_albedo(materials, res=48):
    """mean diffuse albedo (linear RGB) of each material, by a Cycles DIFFUSE/COLOR bake onto a 2 x 2 m plane."""
    bpy = _bpy(); sc = bpy.context.scene; out = {}
    eng = sc.render.engine; sc.render.engine = 'CYCLES'; samp = sc.cycles.samples; sc.cycles.samples = 1
    hidden = [o for o in bpy.data.objects if not o.hide_render]          # Cycles then syncs only the bake plane, not the 6 GB flat
    for o in hidden: o.hide_render = True
    me = bpy.data.meshes.new('_bake_plane'); me.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)])
    me.uv_layers.new(); uv = me.uv_layers[0].data
    for i, c in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]): uv[i].uv = c
    ob = bpy.data.objects.new('_bake_plane', me); sc.collection.objects.link(ob); ob.location = (0, 0, -50)
    img = bpy.data.images.new('_bake_img', res, res, float_buffer=True)
    for o in list(bpy.context.view_layer.objects):
        if o is not None: o.select_set(False)
    ob.select_set(True); bpy.context.view_layer.objects.active = ob
    for m in materials:
        if not m or not m.use_nodes: continue
        _bake_attrs(me, m)
        # a metal's diffuse colour is black: bake its base colour as a dielectric, then restore Metallic
        saved = []
        for p_ in m.node_tree.nodes:
            if p_.type == 'BSDF_PRINCIPLED':
                s_ = p_.inputs['Metallic']; lk = s_.links[0].from_socket if s_.is_linked else None
                saved.append((p_, lk, s_.default_value))
                if lk is not None: m.node_tree.links.remove(s_.links[0])
                s_.default_value = 0.0
        ob.data.materials.clear(); ob.data.materials.append(m)
        n = m.node_tree.nodes.new('ShaderNodeTexImage'); n.image = img; m.node_tree.nodes.active = n
        try:
            bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'}, margin=0)
            px = list(img.pixels); k = len(px) // 4
            out[m.name] = [sum(px[i::4]) / k for i in range(3)]
        except Exception as e:
            out[m.name] = None; print('bake failed', m.name, e)
        m.node_tree.nodes.remove(n)
        for p_, lk, v in saved:
            p_.inputs['Metallic'].default_value = v
            if lk is not None: m.node_tree.links.new(lk, p_.inputs['Metallic'])
    bpy.data.objects.remove(ob); bpy.data.meshes.remove(me); bpy.data.images.remove(img)
    for o in hidden:
        if o.name in bpy.data.objects: o.hide_render = False
    sc.render.engine = eng; sc.cycles.samples = samp
    return out


def step_door_teak_retune(log):
    bpy = _bpy(); m = bpy.data.materials.get('Door teak')
    if m is None: log('[global] Door teak: material missing'); return dict(error='missing')
    nt = m.node_tree; bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    users = sorted({o.name.split(' – ')[0] for o in bpy.data.objects if o.type == 'MESH' and any(s.material == m for s in o.material_slots)})
    old = nt.nodes.get('integration teak retune')
    if old is not None:                                  # idempotent: drop an earlier retune
        src = old.inputs[6].links[0].from_socket if old.inputs[6].is_linked else None
        nt.nodes.remove(old)
        if src is not None: nt.links.new(src, bsdf.inputs['Base Color'])
    before = bake_albedo([m])[m.name]
    if not before or max(before) < 0.01 or max(before) > 0.9:          # an implausible bake must never drive a correction
        log(f'[global] Door teak: implausible measured albedo {before}; NOT retuned'); return dict(error=f'implausible bake {before}', users=users)
    tgt = _hex2lin(TEAK_TARGET); rep = dict(users=users, before=_lin2hex(before) if before else None, target=TEAK_TARGET, range=[TEAK_LO, TEAK_HI])
    if not bsdf.inputs['Base Color'].is_linked:
        bsdf.inputs['Base Color'].default_value = (*tgt, 1.0); rep['method'] = 'flat base colour set'
    else:
        src = bsdf.inputs['Base Color'].links[0].from_socket
        gain = [t / max(b, 1e-4) for t, b in zip(tgt, before)]
        mx = nt.nodes.new('ShaderNodeMix'); mx.name = mx.label = 'integration teak retune'; mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
        mx.inputs[0].default_value = 1.0; mx.inputs[7].default_value = (*gain, 1.0); mx.location = bsdf.location.x - 200, bsdf.location.y + 250
        nt.links.new(src, mx.inputs[6]); nt.links.new(mx.outputs[2], bsdf.inputs['Base Color'])
        rep['method'] = 'multiply node in front of Base Color (texture grain kept)'; rep['gain_linear'] = [round(g, 3) for g in gain]
    after = bake_albedo([m])[m.name]; rep['after'] = _lin2hex(after) if after else None
    log(f"[global] Door teak retuned: mean albedo {rep['before']} -> {rep['after']} (target {TEAK_TARGET}, range {TEAK_LO}..{TEAK_HI}); {rep['method']}; used by {len(users)} object groups")
    return rep



def _retune_mat(m, target_hex, before):
    """multiply node in front of Base Color (grain kept), or the flat colour set; idempotent per material"""
    nt = m.node_tree; bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if bsdf is None: return 'no Principled BSDF'
    old = nt.nodes.get('integration finish retune')
    if old is not None:
        src = old.inputs[6].links[0].from_socket if old.inputs[6].is_linked else None
        nt.nodes.remove(old)
        if src is not None: nt.links.new(src, bsdf.inputs['Base Color'])
    tgt = _hex2lin(target_hex)
    if not bsdf.inputs['Base Color'].is_linked:
        bsdf.inputs['Base Color'].default_value = (*tgt, 1.0); return 'flat base colour set'
    gain = [t / max(b, 1e-4) for t, b in zip(tgt, before)]
    mx = nt.nodes.new('ShaderNodeMix'); mx.name = mx.label = 'integration finish retune'; mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
    mx.inputs[0].default_value = 1.0; mx.inputs[7].default_value = (*gain, 1.0)
    nt.links.new(bsdf.inputs['Base Color'].links[0].from_socket, mx.inputs[6]); nt.links.new(mx.outputs[2], bsdf.inputs['Base Color'])
    return 'multiply node, gain %s' % [round(g, 3) for g in gain]


def _hex_rgb(h): return [int(h[i:i + 2], 16) for i in (1, 3, 5)]


def _in_range(h, lo, hi, tol=8):
    a, l_, u = _hex_rgb(h), _hex_rgb(lo), _hex_rgb(hi)
    return all(l_[i] - tol <= a[i] <= u[i] + tol for i in range(3))


TEAK_SKIP = ('fabric', 'cover', 'cushion', 'groove', 'accent', 'walnut', 'end grain', 'ebonised', 'ebonized', 'glow', 'emit', 'bulb', 'light')
BRASS_TARGET, BRASS_ROUGH = '#ad8649', 0.35


def step_finish_family_retune(log):
    """orchestrator (Dec 4, 17:43): every teak-named material outside old teak #6b4428-#8a5a30 -> #7a4f2c; bright / polished brass -> antique
    brass #ad8649 with roughness >= 0.35. Oak is left alone (the pantry oak is deliberate). Each change is logged with its measured albedo."""
    bpy = _bpy(); rep = dict(teak=[], brass=[], kept=[])
    teak = [m for m in bpy.data.materials if m.users and m.use_nodes and 'teak' in m.name.lower() and m.name != 'Door teak'      # 'Door teak' has its own step
            and not any(k.lower() in m.name.lower() for k in TEAK_SKIP)]
    brass = [m for m in bpy.data.materials if m.users and m.use_nodes and 'brass' in m.name.lower()
             and not any(k in m.name.lower() for k in ('glow', 'emit', 'bulb', 'light'))]
    for m in teak + brass:                     # idempotent re-run (--global-only): measure WITHOUT an earlier retune node
        nt = m.node_tree; old = nt.nodes.get('integration finish retune'); bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if old is not None and bsdf is not None:
            src = old.inputs[6].links[0].from_socket if old.inputs[6].is_linked else None
            nt.nodes.remove(old)
            if src is not None: nt.links.new(src, bsdf.inputs['Base Color'])
    # helper Z (18:9x): teak materials still on the OAK veneer scan render mauve / red -> re-point to the flat's teak_veneer scan, then grade
    rep['repointed'] = []; swapped = set()
    tmaps = os.path.join(WORKDIR, 'assets', 'tex', 'teak_veneer', 'maps.json')
    tm = json.load(open(tmaps)) if os.path.exists(tmaps) else {}
    kinds = (('_diff_', 'Diffuse'), ('_rough_', 'Rough'), ('_nor_gl_', 'nor_gl'), ('_disp_', 'Displacement'), ('_ao_', 'AO'), ('_arm_', 'arm'))
    for m in teak:
        for nd in m.node_tree.nodes:
            if nd.type != 'TEX_IMAGE' or nd.image is None: continue
            src_scan = (nd.image.name + nd.image.filepath).lower()
            if 'oak_veneer' not in src_scan and 'walnut_veneer' not in src_scan: continue      # teak-named on oak / walnut scans (coordinator 19:18)
            key = next((k for tag, k in kinds if tag in nd.image.name.lower()), None)
            if key is None or key not in tm: continue
            cs = nd.image.colorspace_settings.name; old = nd.image.name
            nd.image = bpy.data.images.load(tm[key], check_existing=True); nd.image.colorspace_settings.name = cs
            try: nd.image.pack()
            except Exception: pass
            rep['repointed'].append(dict(material=m.name, old=old, new=nd.image.name)); swapped.add(m.name)
    for m in swapped: log(f'[global] teak re-point {m}: oak / walnut veneer scan -> teak_veneer scan')
    alb = bake_albedo(teak + brass)
    for m in teak:
        b = alb.get(m.name)
        if not b: rep['kept'].append(dict(material=m.name, why='bake failed')); continue
        h = _lin2hex(b)
        if _in_range(h, TEAK_LO, TEAK_HI) and m.name not in swapped: rep['kept'].append(dict(material=m.name, hex=h)); continue
        how = _retune_mat(m, TEAK_TARGET, b); after = _lin2hex(bake_albedo([m])[m.name])
        rep['teak'].append(dict(material=m.name, before=h, after=after, how=how)); log(f'[global] teak retune {m.name}: {h} -> {after} ({how})')
    lum = lambda h: sum(w * c for w, c in zip((0.2126, 0.7152, 0.0722), _hex_rgb(h)))
    for m in brass:
        b = alb.get(m.name)
        if not b: rep['kept'].append(dict(material=m.name, why='bake failed')); continue
        h = _lin2hex(b); bright = any(k in m.name.lower() for k in ('bright', 'polish', 'mirror', 'shiny')) or lum(h) > lum(BRASS_TARGET) + 18
        bsdf = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if not bright or bsdf is None: rep['kept'].append(dict(material=m.name, hex=h)); continue
        how = _retune_mat(m, BRASS_TARGET, b)
        r = bsdf.inputs['Roughness']
        if not r.is_linked and r.default_value < BRASS_ROUGH: r.default_value = BRASS_ROUGH; how += f'; roughness -> {BRASS_ROUGH}'
        elif r.is_linked:
            mx = m.node_tree.nodes.new('ShaderNodeMath'); mx.operation = 'MAXIMUM'; mx.inputs[1].default_value = BRASS_ROUGH
            m.node_tree.links.new(r.links[0].from_socket, mx.inputs[0]); m.node_tree.links.new(mx.outputs[0], r); how += f'; roughness max({BRASS_ROUGH})'
        after = _lin2hex(bake_albedo([m])[m.name])
        rep['brass'].append(dict(material=m.name, before=h, after=after, how=how)); log(f'[global] brass retune {m.name}: {h} -> {after} ({how})')
    rep['teak_on_walnut_scan'] = sorted({m.name for m in teak for nd in m.node_tree.nodes if nd.type == 'TEX_IMAGE' and nd.image and 'walnut' in nd.image.name.lower()})
    log(f"[global] finish families: {len({d['material'] for d in rep['repointed']})} teak re-pointed oak->teak scan, {len(rep['teak'])} teak + {len(rep['brass'])} brass retuned, "
        f"{len(rep['kept'])} kept; teak-named on the WALNUT scan (left, report): {rep['teak_on_walnut_scan']}")
    return rep


FLAME_WORDS = ('candle', 'diya', 'flame', 'kuthuvilakku', 'oil lamp', 'wick', 'tealight', 'fire', 'wax lit')
DAYLIGHT_WORDS = ('sun', 'window fill', 'window', 'daylight', 'sky', 'fill')


def step_lights_2700(log):
    """orchestrator (Dec 4, 17:43): every light / emitter that is not 2700 K becomes 2700 K blackbody, energy kept; exceptions: diya /
    candle / flame emitters and daylight / window fills"""
    bpy = _bpy(); rep = dict(lights=[], emissive=[], skipped=[])
    for o in bpy.data.objects:
        if o.type != 'LIGHT': continue
        n = o.name.lower(); L = o.data
        if any(w in n for w in FLAME_WORDS) or any(w in n for w in DAYLIGHT_WORDS) or L.type == 'SUN': rep['skipped'].append(o.name); continue
        cur = L.temperature if getattr(L, 'use_temperature', False) else None
        flat = tuple(round(v, 3) for v in L.color)
        if cur == 2700 and max(flat) - min(flat) < 0.01: continue
        L.use_temperature = True; L.temperature = 2700; L.color = (1.0, 1.0, 1.0)
        rep['lights'].append(dict(light=o.name, before=cur if cur is not None else f'colour {flat}', energy=round(L.energy, 2)))
    for m in bpy.data.materials:
        if not m.users or not m.use_nodes or any(w in m.name.lower() for w in FLAME_WORDS): continue
        for nd in m.node_tree.nodes:
            if nd.type == 'BLACKBODY' and not nd.inputs['Temperature'].is_linked and abs(nd.inputs['Temperature'].default_value - 2700) > 1:
                rep['emissive'].append(dict(material=m.name, before=nd.inputs['Temperature'].default_value)); nd.inputs['Temperature'].default_value = 2700
    for d in rep['lights']: log(f"[global] light -> 2700 K: {d['light']} (was {d['before']}, energy {d['energy']} kept)")
    for d in rep['emissive']: log(f"[global] emissive -> 2700 K: {d['material']} (was {d['before']} K)")
    return rep

def step_door_leaf_heights(log):
    """orchestrator (21:28): v8_wallfix raised every door head / lining to 2.40 but some LEAVES stayed 2.10 -> a plain infill above the leaf.
    Every hinged leaf whose top is > 40 mm under its own lining head (the lowest down-facing lining face above the leaf, inside the leaf's
    footprint) is scaled in z about its bottom to 3 mm under the head; its handle is re-seated at 1.025 m. Sliders / French doors skipped."""
    bpy = _bpy(); from mathutils import Matrix, Vector
    dg = bpy.context.evaluated_depsgraph_get(); rep = dict(changed=[], skipped=[])
    for r in bpy.data.objects:
        if r.type != 'EMPTY' or 'Door' not in r.name or any(w in r.name.lower() for w in ('sliding', 'slider', 'french')): continue
        fam = [r] + list(r.children_recursive)
        leaf = next((o for o in fam if o.type == 'MESH' and o.name.endswith('leaf')), None)
        lin = next((o for o in fam if o.type == 'MESH' and o.name.endswith('lining')), None)
        if leaf is None or lin is None: continue
        lo, hi = _world_bounds(leaf)
        me = lin.evaluated_get(dg).to_mesh(); mw = lin.matrix_world; n3 = mw.to_3x3().inverted().transposed(); head = None
        for f in me.polygons:
            nz = (n3 @ f.normal).normalized().z; c = mw @ f.center
            if nz < -0.9 and c.z > max(1.8, hi.z - 0.005):              # the head soffit anywhere on the lining (leaves may stand open)
                head = c.z if head is None else min(head, c.z)
        lin.evaluated_get(dg).to_mesh_clear()
        if head is None: rep['skipped'].append(dict(door=r.name, why='no lining head found above the leaf')); continue
        gap = head - hi.z
        if gap <= 0.040: continue
        k = (head - 0.003 - lo.z) / max(hi.z - lo.z, 1e-3)
        S = Matrix.Translation((0, 0, lo.z)) @ Matrix.Diagonal((1, 1, k, 1)) @ Matrix.Translation((0, 0, -lo.z))
        kids = [c for c in leaf.children_recursive]; keep = {c.name: c.matrix_world.copy() for c in kids}
        leaf.matrix_world = S @ leaf.matrix_world
        for c in kids: c.matrix_world = keep[c.name]                        # handles parented to the leaf keep their shape
        moved = []
        for h in [o for o in fam if o.type == 'MESH' and 'handle' in o.name.lower()]:
            hlo, hhi = _world_bounds(h); cz = (hlo.z + hhi.z) / 2
            if not (1.00 <= cz <= 1.05): h.matrix_world = Matrix.Translation((0, 0, 1.025 - cz)) @ h.matrix_world; moved.append(f'{h.name} {cz:.3f}->1.025')
        rep['changed'].append(dict(door=r.name, leaf=leaf.name, old_height=round(hi.z - lo.z, 3), new_height=round(head - 0.003 - lo.z, 3),
                                   head=round(head, 3), gap_mm=round(gap * 1000), handles=moved))
        log(f'[global] door leaf {leaf.name}: {hi.z - lo.z:.3f} -> {head - 0.003 - lo.z:.3f} m (head {head:.3f}, gap was {gap * 1000:.0f} mm){" ; " + ", ".join(moved) if moved else ""}')
    bpy.context.view_layer.update()
    log(f"[global] door leaves: {len(rep['changed'])} stretched to their lining heads, {len(rep['skipped'])} skipped")
    return rep

SWEEP_PREFIXES = ('v8_wallfix ', 'v8_walkin_a2 ', 'Door ')      # wallfix doors, A2b master-bath door, pantry-rebuilt utility door


def step_final_heads_sweep(log):
    """orchestrator (21:32): order wallfix -> A2b -> FINAL heads_to_linings sweep. Re-runs v8_wallfix.heads_to_linings (the staged module,
    unedited) over every door lining family, whichever package (re)built it, so no 2.10 / 2.30 soffit face is left inside a lining."""
    bpy = _bpy(); mods = os.path.join(WORKDIR, 'stage', 'scene', 'mods'); tools_ = os.path.join(WORKDIR, 'stage', 'scene', 'tools')
    for p_ in (tools_, mods):
        if p_ not in sys.path: sys.path.insert(0, p_)
    import v8_wallfix as WF
    w = bpy.data.objects.get('Walls'); rep = {}
    for pf in SWEEP_PREFIXES:
        try: rep[pf] = WF.heads_to_linings(WF.WallIndex(w) if w else None, prefix=pf)
        except Exception as e: rep[pf] = 'error ' + repr(e)[:160]
        log(f'[global] final heads_to_linings sweep {pf!r}: {rep[pf]} soffit faces removed')
    bpy.context.view_layer.update(); return rep

BRASS_UNIFY = dict(base='#c0a066', metallic=1.0, rough=0.38, rough_var=0.06)   # orchestrator 23:58 (was #b8955e)


def step_brass_unify(log):
    """orchestrator (23:44): ONE true antique brass everywhere: every material whose name contains 'brass' (not 'copper', not emitters)
    -> Principled metallic 1.0, base #b8955e (true colour, no pre-compensation), roughness 0.38 +- 0.06 noise. An existing normal / bump
    input is kept (engraving, hammering); everything else in the tree is rebuilt."""
    bpy = _bpy(); rep = dict(unified=[], skipped=[])
    lin = _hex2lin(BRASS_UNIFY['base'])
    for m in bpy.data.materials:
        n = m.name.lower()
        if not m.users or 'brass' not in n or 'copper' in n: continue
        if not m.use_nodes: m.use_nodes = True
        nt = m.node_tree
        if any(x.type == 'EMISSION' for x in nt.nodes) or any(w in n for w in ('bulb', 'glow', 'emit', 'flame')):
            rep['skipped'].append(dict(material=m.name, why='emitter')); continue
        out = next((x for x in nt.nodes if x.type == 'OUTPUT_MATERIAL'), None) or nt.nodes.new('ShaderNodeOutputMaterial')
        old_bsdf = next((x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED'), None)
        normal_src = old_bsdf.inputs['Normal'].links[0].from_socket if old_bsdf is not None and old_bsdf.inputs['Normal'].is_linked else None
        keep = {out}
        if normal_src is not None:                        # keep the whole upstream of the normal input
            stack = [normal_src.node]
            while stack:
                x = stack.pop()
                if x in keep: continue
                keep.add(x); stack += [l.from_node for i in x.inputs for l in i.links]
        for x in list(nt.nodes):
            if x not in keep: nt.nodes.remove(x)
        b = nt.nodes.new('ShaderNodeBsdfPrincipled'); b.location = (out.location.x - 300, out.location.y)
        b.inputs['Base Color'].default_value = (*lin, 1.0); b.inputs['Metallic'].default_value = BRASS_UNIFY['metallic']
        tc = nt.nodes.new('ShaderNodeTexCoord'); nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 18.0
        nz.inputs['Detail'].default_value = 4.0; nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
        mr = nt.nodes.new('ShaderNodeMapRange')
        mr.inputs['To Min'].default_value = BRASS_UNIFY['rough'] - BRASS_UNIFY['rough_var']; mr.inputs['To Max'].default_value = BRASS_UNIFY['rough'] + BRASS_UNIFY['rough_var']
        nt.links.new(nz.outputs['Fac'], mr.inputs['Value']); nt.links.new(mr.outputs['Result'], b.inputs['Roughness'])
        if normal_src is not None: nt.links.new(normal_src, b.inputs['Normal'])
        nt.links.new(b.outputs['BSDF'], out.inputs['Surface'])
        rep['unified'].append(dict(material=m.name, kept_normal=normal_src is not None))
    log(f"[global] brass unify: {len(rep['unified'])} materials -> metallic 1.0, base {BRASS_UNIFY['base']}, roughness {BRASS_UNIFY['rough']}+-{BRASS_UNIFY['rough_var']}; "
        f"skipped {len(rep['skipped'])}: {[d['material'] for d in rep['skipped']]}")
    return rep

def step_copper_to_brass(log, dry=False):
    """orchestrator (00:55): copper is allowed ONLY in the main kitchen (v7_main_kitchen bells, kettle, thali). Every other user of a
    metallic (>= 0.5) material whose base hue is 8-30 deg (copper / bronze) is re-linked to the shared 'Antique brass' datablock.
    A material whose users are ALL main-kitchen objects (owner v7_main_kitchen, or centre inside 'Floor Kitchen') is kept; a mixed one keeps
    its kitchen slots and loses the rest. Runs before brass_unify, which then gives the brass its one true look."""
    import colorsys, mathutils
    bpy = _bpy(); rep = dict(relinked=[], kept=[], target=None)
    owner = {}
    try: owner = json.load(open(os.path.join(os.path.expanduser('~/w/out/integration'), 'build_log.json'))).get('owner', {})
    except Exception: pass
    fk = bpy.data.objects.get('Floor Kitchen')
    if fk is not None:
        cs = [fk.matrix_world @ mathutils.Vector(c) for c in fk.bound_box]; kx = (min(c.x for c in cs), max(c.x for c in cs)); ky = (min(c.y for c in cs), max(c.y for c in cs))
    def in_kitchen(o):
        if owner.get(o.name) == 'v7_main_kitchen' or o.name.startswith('Kitchen v7'): return True
        r = o
        while r.parent is not None: r = r.parent
        if owner.get(r.name) == 'v7_main_kitchen': return True
        if fk is None: return False
        c = o.matrix_world.translation; return kx[0] <= c.x <= kx[1] and ky[0] <= c.y <= ky[1]
    def copperish(m):
        if not m.use_nodes or m.node_tree is None: return None
        if any(x.type == 'EMISSION' for x in m.node_tree.nodes): return None
        b = next((x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'), None)
        if b is None or b.inputs['Metallic'].is_linked or b.inputs['Metallic'].default_value < 0.5: return None
        col = b.inputs['Base Color']
        if col.is_linked:
            src = col.links[0].from_node
            if src.type == 'RGB': rgb = src.outputs[0].default_value[:3]
            elif src.type == 'VALTORGB': els = src.color_ramp.elements; rgb = [sum(e.color[k] for e in els) / len(els) for k in range(3)]
            elif src.type == 'MIX' or src.type == 'MIX_RGB':
                ins = [i for i in src.inputs if i.type == 'RGBA' and not i.is_linked]
                if not ins: return None
                rgb = ins[0].default_value[:3]
            else: return None
        else: rgb = col.default_value[:3]
        srgb = [(1.055 * max(c, 0) ** (1 / 2.4) - 0.055) if c > 0.0031308 else 12.92 * c for c in rgb]
        h, sat, v = colorsys.rgb_to_hsv(*srgb)
        return h * 360 if 8 <= h * 360 <= 30 and sat > 0.15 else None
    users = {}
    for o in bpy.data.objects:
        for i, sl in enumerate(o.material_slots):
            if sl.material is not None: users.setdefault(sl.material.name, []).append((o, i))
    tgt = bpy.data.materials.get('Antique brass') or bpy.data.materials.get('v8_decor Antique brass') \
        or next((m for m in bpy.data.materials if 'antique brass' in m.name.lower() and m.users), None)
    if tgt is None:
        tgt = bpy.data.materials.new('Antique brass'); tgt.use_nodes = True
        b = next(x for x in tgt.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value = (*_hex2lin(BRASS_UNIFY['base']), 1); b.inputs['Metallic'].default_value = 1.0
    rep['target'] = tgt.name
    for m in list(bpy.data.materials):
        if m is tgt or not m.users or 'brass' in m.name.lower(): continue
        hue = copperish(m)
        if hue is None: continue
        us = users.get(m.name, [])
        out = [(o, i) for o, i in us if not in_kitchen(o)]
        if not out:
            rep['kept'].append(dict(material=m.name, hue=round(hue, 1), users=len(us))); continue
        if not dry:
            for o, i in out:
                sl = o.material_slots[i]
                if sl.link == 'OBJECT': sl.material = tgt
                else: sl.link = 'OBJECT'; sl.material = tgt
        rep['relinked'].append(dict(material=m.name, hue=round(hue, 1), relinked=len(out), kept_kitchen=len(us) - len(out),
                                    objects=sorted({o.name for o, _ in out})[:12]))
    for d in rep['relinked']: log(f"[global] copper->brass: {d['material']} (h{d['hue']}) {d['relinked']} slot(s) -> {tgt.name}, kitchen kept {d['kept_kitchen']}: {d['objects'][:6]}")
    log(f"[global] copper->brass: {len(rep['relinked'])} materials re-linked, {len(rep['kept'])} kept (main kitchen only): {[d['material'] for d in rep['kept']]}{' (DRY RUN)' if dry else ''}")
    fan = [o for o in bpy.data.objects if o.name.startswith('Master Bedroom') and 'fan' in o.name.lower() and any(w in o.name.lower() for w in ('canopy', 'downrod', 'motor'))]
    rep['master_fan'] = {o.name: [s.material.name if s.material else None for s in o.material_slots] for o in fan}
    log(f"[global] copper->brass: master fan parts {rep['master_fan']}")
    return rep

LAMP_TRIM = ['Bedroom 1 – Nightstand #78 lamp', 'Bedroom 1 – Nightstand #79 lamp', 'Bedroom 2 – Table lamp #101', 'Foyer – Table lamp #3']
LAMP_KEEP = ('Dining – Table lamp #43', 'Dining – Table lamp #44')

def step_lamp_trim(log):
    """orchestrator (01:15, traced by helper S): the v5 lamps.make_table_lamp ceramic lathe (338-vert base, per-instance scale) repeats
    across rooms; hide (render + viewport) the WHOLE name group of the listed lamps (base, stem, shade, bulb, light), keep the dining pair"""
    bpy = _bpy(); rep = dict(hidden={}, remaining=[])
    for pre in LAMP_TRIM:
        grp = [o for o in bpy.data.objects if o.name == pre or o.name.startswith(pre + ' ')]
        for o in grp: o.hide_render = True; o.hide_viewport = True
        rep['hidden'][pre] = sorted(o.name for o in grp)
        log(f"[global] lamp trim: '{pre} *' -> {len(grp)} objects hidden: {sorted(o.name for o in grp)}")
    import re
    for o in bpy.data.objects:
        if o.type == 'MESH' and not o.hide_render and re.search(r' – (Table lamp #\d+ base|Nightstand #\d+ lamp base)$', o.name) and len(o.data.vertices) == 338:
            rep['remaining'].append(o.name)
    log(f"[global] lamp trim: visible 338-vert lathe lamp bases left: {rep['remaining']}")
    return rep

def step_pendant_diffuser_guard(log):
    """orchestrator (23:58): helper P's 'v8_diningwall pendant diffuser NN' discs floated ~0.3 m under the cone pendants. Guard: each diffuser
    more than 20 mm off is snapped (z only) to its cone's mouth + 6 mm (inside the cone). The cone is the nearest object in plan whose name
    has 'pendant' and 'shade' / 'cone' (same NN preferred). Logged; a no-op when P's fix is in."""
    bpy = _bpy(); from mathutils import Matrix; rep = dict(snapped=[], ok=[], no_cone=[])
    # build 8: P's own 'v8_diningwall pendant diffuser NN' sit in the cone mouths; the floating ones are K's 'Dining – Pendant lamp #NN diffuser'
    # (v7_dining_ceiling, z 1.622, 15 cm under the mouth). A pendant with BOTH keeps P's and loses K's duplicate; a lone diffuser is snapped.
    pdif = [o for o in bpy.data.objects if o.name.startswith('v8_diningwall pendant diffuser')]
    rep['removed_duplicates'] = []
    for k in [o for o in bpy.data.objects if 'pendant' in o.name.lower() and o.name.lower().endswith(' diffuser') and not o.name.startswith('v8_diningwall')]:
        klo, khi = _world_bounds(k); kc = (klo + khi) / 2
        twin = next((d for d in pdif if (((_world_bounds(d)[0] + _world_bounds(d)[1]) / 2) - kc).xy.length < 0.03), None)
        if twin is not None:
            rep['removed_duplicates'].append(dict(removed=k.name, kept=twin.name, z=round(kc.z, 3)))
            log(f'[global] pendant diffuser guard: removed duplicate {k.name} (z {kc.z:.3f}); kept {twin.name}')
            bpy.data.objects.remove(k, do_unlink=True)
    difs = pdif + [o for o in bpy.data.objects if o.name.startswith('Dining – Pendant lamp') and o.name.lower().endswith(' diffuser')]   # dining pendants ONLY
    cones = [o for o in bpy.data.objects if o.type == 'MESH' and 'pendant' in o.name.lower() and any(w in o.name.lower() for w in ('shade', 'cone'))
             and 'diffuser' not in o.name.lower()]
    for d in difs:
        dlo, dhi = _world_bounds(d); dc = (dlo + dhi) / 2; tag = d.name.split()[-1]
        stem = d.name[:-len(' diffuser')] if d.name.lower().endswith(' diffuser') else None
        cand = sorted(cones + [o for o in bpy.data.objects if stem and o.name == stem + ' cone'],
                      key=lambda c: (0 if (stem and c.name == stem + ' cone') or c.name.split()[-1] == tag else 1, ((_world_bounds(c)[0] + _world_bounds(c)[1]) / 2 - dc).xy.length))
        if not cand: rep['no_cone'].append(d.name); continue
        c = cand[0]; clo, chi = _world_bounds(c); mouth = clo.z; target = mouth + 0.006
        if (((clo + chi) / 2) - dc).xy.length > 0.10: rep['no_cone'].append(d.name); continue      # never snap to another fitting's cone
        dz = target - (dlo.z + dhi.z) / 2
        if abs(dz) <= 0.020: rep['ok'].append(d.name); continue
        d.matrix_world = Matrix.Translation((0, 0, dz)) @ d.matrix_world
        rep['snapped'].append(dict(diffuser=d.name, cone=c.name, dz_mm=round(dz * 1000)))
        log(f'[global] pendant diffuser guard: {d.name} moved {dz * 1000:+.0f} mm to {c.name} mouth + 6 mm')
    log(f"[global] pendant diffuser guard: {len(rep['removed_duplicates'])} duplicate diffusers removed, {len(rep['snapped'])} snapped, {len(rep['ok'])} already in place, {len(rep['no_cone'])} without a cone")
    return rep

DECOR_WORDS = ('lamp', 'vase', 'pot', 'plant', 'bowl', 'lantern', 'urli', 'candle', 'basket', 'gourd', 'sculpture', 'figurine', 'lota',
               'jug', 'pitcher', 'planter', 'tray', 'decanter', 'bottle', 'jar', 'clock', 'mirror', 'frame', 'art', 'print', 'textile')
NOT_DECOR = ('downlight', 'spot', 'pendant', 'sconce', 'fan', 'chandelier', 'light fixture', 'track', 'cove', 'beam', 'rafter', 'door',
             'window', 'wardrobe', 'cabinet', 'kitchen', 'vanity', 'tap', 'shower', 'sink', 'basin', 'wc', 'toilet', 'skirting', 'wall',
             'floor', 'ceiling', 'curtain', 'rod', 'rail', 'chair', 'stool', 'sofa', 'bed', 'table', 'console', 'desk', 'shelf', 'cushion')
DECOR_MAX = 2


def _decor_signature(r):
    """identity of a decor piece = its mesh family geometry (vertex counts + world dims at 2 cm), independent of name / location"""
    fam = [c for c in [r] + list(r.children_recursive) if c.type == 'MESH']
    if not fam: return None
    parts = []
    for c in fam:
        lo, hi = _world_bounds(c); d = hi - lo
        parts.append((len(c.data.vertices), round(d.x / 0.02), round(d.y / 0.02), round(d.z / 0.02)))
    return tuple(sorted(parts))


def step_decor_max2(log, dry=False):
    """orchestrator (00:34): the client's max-2 rule for decor. Roots whose name says decor (DECOR_WORDS, not NOT_DECOR fittings / furniture)
    are grouped by geometry signature (the same asset copied around the flat); a group with more than 2 visible members keeps the 2 nearest
    their own room centre and HIDES the rest (render + viewport, children and their lights too) - nothing is deleted. Counts are logged."""
    bpy = _bpy(); rep = dict(groups=[], hidden=[])
    rooms = []
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.name.startswith('Floor ') and o.name != 'Floor slab':
            lo, hi = _world_bounds(o); rooms.append((o.name[6:], lo, hi))
    def room_of(p):
        for n, lo, hi in rooms:
            if lo.x <= p.x <= hi.x and lo.y <= p.y <= hi.y: return n, (lo + hi) / 2
        return None, None
    groups = {}
    for r in bpy.data.objects:
        if r.parent is not None or r.hide_render: continue
        n = r.name.lower()
        if not any(w in n for w in DECOR_WORDS) or 'drift' in n: continue          # planted drifts repeat by design
        furn = ('chair', 'stool', 'sofa', 'bed', 'table', 'console', 'desk', 'shelf', 'cushion')
        if any(w in n for w in NOT_DECOR if not ('lamp' in n and w in furn)): continue  # 'Table lamp #NN' is decor, the table is not
        sig = _decor_signature(r)
        if sig is None: continue
        groups.setdefault(sig, []).append(r)
    for sig, rs in groups.items():
        if len(rs) <= DECOR_MAX: continue
        scored = []
        for r in rs:
            fam = [c for c in [r] + list(r.children_recursive) if c.type == 'MESH']
            lo, hi = _world_bounds(fam[0]); p = (lo + hi) / 2; rn, rc = room_of(p)
            scored.append(((p - rc).xy.length if rc is not None else 99.0, r, rn))
        scored.sort(key=lambda t: t[0]); keep = scored[:DECOR_MAX]; drop = scored[DECOR_MAX:]
        rep['groups'].append(dict(count=len(rs), kept=[(t[1].name, t[2]) for t in keep], hidden=[(t[1].name, t[2]) for t in drop]))
        log(f"[global] decor max-2: {len(rs)} x same asset ({rs[0].name}...): keep {[t[1].name for t in keep]}, hide {len(drop)}")
        if dry: continue
        for _, r, _ in drop:
            for c in [r] + list(r.children_recursive):
                c.hide_render = True; c.hide_set(True); rep['hidden'].append(c.name)
    log(f"[global] decor max-2: {len(groups)} decor assets, {len(rep['groups'])} over the limit, {len(rep['hidden'])} objects hidden{' (DRY RUN)' if dry else ''}")
    return rep

GLOBAL = {'door_teak_retune': step_door_teak_retune, 'finish_family_retune': step_finish_family_retune, 'lights_2700': step_lights_2700, 'door_leaf_heights': step_door_leaf_heights, 'final_heads_sweep': step_final_heads_sweep, 'brass_unify': step_brass_unify, 'pendant_diffuser_guard': step_pendant_diffuser_guard, 'decor_max2': step_decor_max2, 'copper_to_brass': step_copper_to_brass, 'lamp_trim': step_lamp_trim, 'copper_to_brass_dry': lambda log: step_copper_to_brass(log, dry=True),
          'decor_max2_dry': lambda log: step_decor_max2(log, dry=True)}


# ============================================================================================ 3. main
def main():
    global WORKDIR
    ap = argparse.ArgumentParser()
    ap.add_argument('--manifest', default=os.path.join(REPO, 'tools', 'integration_manifest.json'))
    ap.add_argument('--workdir', default='~/w'); ap.add_argument('--out', default=None)
    ap.add_argument('--no-fetch', action='store_true'); ap.add_argument('--no-stage', action='store_true')
    ap.add_argument('--from', dest='frm', type=int, default=1); ap.add_argument('--to', type=int, default=0)
    ap.add_argument('--checkpoint-every', type=int, default=0)
    ap.add_argument('--pins', default='', help='FINAL_MANIFEST.json: {module: sha} pins every listed module (overrides prefer / min_sha)')
    ap.add_argument('--global-only', action='store_true', help='re-run only the global steps on out_blend (idempotent) and save it')
    ap.add_argument('--steps', default='', help='with --global-only: comma list of global steps (default: all in the manifest)')
    a = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:])
    man = json.load(open(a.manifest)); work = os.path.expanduser(a.workdir)
    if a.pins:                                               # orchestrator's final SHA list at 00:30
        P = json.load(open(a.pins)); P = P.get('modules', P)
        for m in man['modules']:
            sha = P.get(m['module'])
            if isinstance(sha, dict): sha = sha.get('sha')
            if sha: m['sha'] = sha; m.pop('prefer', None); m.pop('min_sha', None)
        miss = [m['module'] for m in man['modules'] if m['module'] not in P]
        if miss: print('[integrate] WARNING: modules without a pin (latest of their branch is used):', miss, flush=True)
    WORKDIR = work
    out_blend = os.path.expanduser(a.out or man['out_blend']); base = os.path.expanduser(man['base_blend'])
    idir = os.path.join(work, 'out', 'integration'); rdir = os.path.join(idir, 'reports'); os.makedirs(rdir, exist_ok=True)
    ckdir = os.path.join(work, 'out', 'ckpt'); os.makedirs(ckdir, exist_ok=True)
    T0 = time.time()
    if a.global_only:
        bpy = _bpy(); WORKDIR = work
        bpy.ops.wm.open_mainfile(filepath=out_blend); logp = os.path.join(idir, 'build_log.json'); B = json.load(open(logp))
        for g in ([x for x in a.steps.split(',') if x] or man.get('global_steps', [])):
            t = time.time()
            try: B['global'][g] = dict(GLOBAL[g](lambda *x: print(*x, flush=True)), seconds=round(time.time() - t, 1), rerun='--global-only')
            except Exception as e: B['global'][g] = dict(error=repr(e), traceback=traceback.format_exc()); traceback.print_exc()
        bpy.ops.wm.save_as_mainfile(filepath=out_blend, compress=True); json.dump(B, open(logp, 'w'), indent=1, ensure_ascii=False)
        print(f'[integrate] global-only done in {time.time() - T0:.0f}s -> {out_blend}', flush=True); return
    missing = [n for n in ('numpy', 'scipy', 'PIL', 'cv2') if importlib.util.find_spec(n) is None]
    if missing:      # v8_baths (scipy.ndimage), nursery / decor (PIL) import these lazily and would silently skip work
        sys.exit(f'missing Python modules {missing}: python3.13 -m pip install scipy pillow opencv-python-headless')
    if a.no_stage: st = os.path.join(work, 'stage'); info = json.load(open(os.path.join(idir, 'stage_info.json')))['modules']; fetched = {}
    else:
        st, info, fetched = stage(man, work, fetch=not a.no_fetch)
        json.dump(dict(modules=info, fetched=fetched), open(os.path.join(idir, 'stage_info.json'), 'w'), indent=1)
    t_stage = time.time() - T0
    print(f'[integrate] staged {len(info)} modules in {t_stage:.1f}s -> {st}', flush=True)

    install_ua_opener()
    bpy = _bpy()
    mods_dir = os.path.join(st, 'scene', 'mods'); tools_dir = os.path.join(st, 'scene', 'tools')
    for p in (tools_dir, mods_dir):
        if p not in sys.path: sys.path.insert(0, p)
    mlist = man['modules']; to = a.to or len(mlist)
    start_blend = base
    if a.frm > 1:
        ck = sorted(f for f in os.listdir(ckdir) if f.startswith('%02d_' % (a.frm - 1)))
        if not ck: sys.exit(f'no checkpoint for module {a.frm - 1} in {ckdir}')
        start_blend = os.path.join(ckdir, ck[0])
    t = time.time(); bpy.ops.wm.open_mainfile(filepath=start_blend); t_open = time.time() - t
    print(f'[integrate] opened {start_blend} ({t_open:.1f}s), {len(bpy.data.objects)} objects', flush=True)
    logp = os.path.join(idir, 'build_log.json')
    B = json.load(open(logp)) if a.frm > 1 and os.path.exists(logp) else dict(modules=[], owner={})
    B.update(manifest=os.path.relpath(a.manifest, REPO), base=start_blend, stage=info, stage_seconds=round(t_stage, 1), started=time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime(T0)))
    B['modules'] = [r for r in B['modules'] if r['index'] < a.frm]
    owner = B['owner']
    snap = snapshot()
    for n in snap: owner.setdefault(n, 'v5')
    base_env = dict(os.environ)
    for i, m in enumerate(mlist, 1):
        if i < a.frm or i > to: continue
        name = m['module']; rec = dict(index=i, module=name, source=m['source'], sha=next((x.get('sha') for x in info if x['module'] == name), None))
        if m.get('enabled', True) is False:
            rec.update(status='disabled', note=m.get('note')); B['modules'].append(rec); continue
        lines = []
        def log(*args, _n=name, _l=lines):
            s = ' '.join(str(x) for x in args); _l.append(s); print(f'[{_n}] {s}', flush=True)
        os.environ.clear(); os.environ.update(base_env); os.environ.update(man.get('global_env', {})); os.environ.update(m.get('env', {}))
        repf = os.path.join(rdir, name + '.json')
        if m.get('log_env'): os.environ[m['log_env']] = os.path.join(rdir, name + '.module_log.json')
        print(f'\n[integrate] ===== {i:02d} {name}  ({m["source"]} @ {(rec["sha"] or "?")[:9]})', flush=True)
        t = time.time(); status = 'ok'; ret = None; hooks = {}
        try:
            for h in m.get('pre', []): hooks.update(PRE[h](name, dict(reports=rdir, work=work, entry=m), log) or {})
            _purge_staged(st)
            mod = importlib.import_module(name)
            if m.get('seed') is not None:                       # orchestrator 00:34: deterministic v8_decor placements
                import random as _r; _r.seed(m['seed'])
                try:
                    import numpy as _np; _np.random.seed(m['seed'])
                except Exception: pass
                log(f"[pre] random.seed({m['seed']})")
            fn = mod.apply; sig = inspect.signature(fn).parameters
            kw = {k: v for k, v in m.get('kwargs', {}).items() if k in sig}
            if 'log' in sig: kw['log'] = log
            elif 'log_' in sig: kw['log_'] = log
            if m.get('report_kwarg') in sig: kw[m['report_kwarg']] = os.path.join(rdir, name + '.module_log.json')
            rec['apply_kwargs'] = sorted(kw)
            ret = fn(**kw)
            for h in m.get('post', []): hooks.update(POST[h](mod, dict(reports=rdir), log) or {})
            rd_ = os.path.join(work, 'assets', 'river'); pk = os.path.join(rd_, '.pending_src_md5')
            if name == 'v7_deck' and os.path.exists(pk):
                for f in os.listdir(rd_):
                    if f.endswith('.exr') and not os.path.exists(os.path.join(rd_, f + '.src_md5')): shutil.copy(pk, os.path.join(rd_, f + '.src_md5'))
        except Exception as e:
            status = 'raised'; tb = traceback.format_exc(); rec['exception'] = repr(e); rec['traceback'] = tb
            print(tb, flush=True)
        dt = time.time() - t
        try: bpy.context.view_layer.update()
        except Exception: pass
        new = snapshot(); d = diff(snap, new)
        for n in d['created']: owner[n] = name
        events = dict(removed=[dict(name=n, owner=owner.get(n, '?')) for n in d['removed']],
                      moved=[dict(mv, owner=owner.get(mv['name'], '?')) for mv in d['moved']],
                      rematerialled=[dict(name=n, owner=owner.get(n, '?')) for n in d['rematerialled']])
        rec.update(status=status, seconds=round(dt, 1), created=len(d['created']), removed=len(d['removed']), moved=len(d['moved']),
                   rematerialled=len(d['rematerialled']), hooks=hooks, note=m.get('note'),
                   log_flags=[s for s in lines if any(w in s.lower() for w in ('skip', 'missing', 'not found', 'warning', 'error', 'failed', 'cannot', "can't", 'no such'))][:80])
        json.dump(dict(module=name, status=status, seconds=round(dt, 1), apply_return=_jsonable(ret), diff=dict(created=d['created'], **events),
                       log=lines), open(repf, 'w'), indent=1, ensure_ascii=False)
        print(f'[integrate] ===== {i:02d} {name}: {status} in {dt:.1f}s | +{len(d["created"])} -{len(d["removed"])} ~{len(d["moved"])} moved', flush=True)
        B['modules'].append(rec); snap = new
        json.dump(B, open(logp, 'w'), indent=1, ensure_ascii=False)
        if a.checkpoint_every and (i % a.checkpoint_every == 0 or i == to) and i < len(mlist):
            t = time.time(); p = os.path.join(ckdir, '%02d_%s.blend' % (i, name))
            for f in os.listdir(ckdir):
                if f.startswith('%02d_' % i): os.remove(os.path.join(ckdir, f))
            bpy.ops.wm.save_as_mainfile(filepath=p, compress=False, copy=True); print(f'[integrate] checkpoint {p} ({time.time() - t:.1f}s)', flush=True)
    os.environ.clear(); os.environ.update(base_env)
    if to >= len(mlist):
        B['global'] = {}
        for g in man.get('global_steps', []):
            t = time.time()
            try: B['global'][g] = dict(GLOBAL[g](lambda *x: print(*x, flush=True)), seconds=round(time.time() - t, 1))
            except Exception as e: B['global'][g] = dict(error=repr(e), traceback=traceback.format_exc()); traceback.print_exc()
        t = time.time(); os.makedirs(os.path.dirname(out_blend), exist_ok=True)
        try: bpy.ops.file.pack_all()
        except Exception as e: print('pack_all:', e)
        bpy.ops.wm.save_as_mainfile(filepath=out_blend, compress=True, copy=True); B['save_seconds'] = round(time.time() - t, 1); B['out_blend'] = out_blend
    B['owner'] = owner
    B['module_seconds'] = round(sum(r.get('seconds', 0) for r in B['modules']), 1); B['total_seconds'] = round(time.time() - T0, 1)
    B['finished'] = time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime())
    json.dump(B, open(logp, 'w'), indent=1, ensure_ascii=False)
    print(f"[integrate] done: modules {B['module_seconds']}s, total {B['total_seconds']}s -> {out_blend if to >= len(mlist) else '(partial)'}", flush=True)


if __name__ == '__main__':
    main()
