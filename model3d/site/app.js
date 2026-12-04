// Apartment 13C – baked interactive 3D model viewer.
// Contract: see ../VIEWER_NOTES.md. Loads manifest.json + room_<id>.glb (baked, display-ready textures),
// renders everything unlit (MeshBasicMaterial, sRGB, no tone mapping).
import * as THREE from './vendor/three.module.min.js';
import { OrbitControls } from './vendor/OrbitControls.js';
import { GLTFLoader } from './vendor/GLTFLoader.js';

const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
let QS; try { QS = new URLSearchParams(location.search); } catch { QS = new URLSearchParams(); }
const PHONE = /Android|iPhone|iPad|iPod|Mobile/i.test(navigator.userAgent) || (matchMedia('(pointer: coarse)').matches && !matchMedia('(hover: hover)').matches);
const TIERS = {
  low: { dpr: 1, tex: 1024, refl: false },
  med: { dpr: 1.5, tex: 2048, refl: true },
  high: { dpr: 2, tex: 4096, refl: true },
};
let tier = TIERS[QS.get('q')] ? QS.get('q') : (PHONE ? 'med' : 'high');
const EYE = 1.5, CUT = 1.2, RADIUS = 0.2, WALK_SPEED = 1.5, TURN_SPEED = 1.7;
const KINDS = ['wall', 'floor', 'ceiling', 'furn', 'glass', 'sheer', 'outdoor', 'beam'];

function say(t, ms) {
  const m = $('msg'); m.textContent = t; m.style.display = t ? '' : 'none';
  if (t && ms) setTimeout(() => { if (m.textContent === t) m.style.display = 'none'; }, ms);
}
window.addEventListener('error', e => console.error('viewer error:', e.message));

/* ---------------- renderer ---------------- */
const stage = $('stage');
let renderer;
try {
  renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
} catch (e) {
  say('This browser could not start 3D graphics (WebGL). Try Chrome or Brave with hardware acceleration on, or open the link on a computer.');
  throw e;
}
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.NoToneMapping;
renderer.localClippingEnabled = true;
renderer.shadowMap.enabled = false;
stage.append(renderer.domElement);
const canvas = renderer.domElement;
const gl = renderer.getContext();
let gpu = 'unknown';
try { const ext = gl.getExtension('WEBGL_debug_renderer_info'); if (ext) gpu = gl.getParameter(ext.UNMASKED_RENDERER_WEBGL); } catch { }
const maxAniso = renderer.capabilities.getMaxAnisotropy();
const maxTex = renderer.capabilities.maxTextureSize;

const scene = new THREE.Scene();
const SKY_DAY = new THREE.Color(0xcfe2f1);   // dollhouse backdrop (as the original apt/ model); baked sky env only in Walk
scene.background = SKY_DAY;
const camera = new THREE.PerspectiveCamera(50, 1, 0.05, 400);
camera.rotation.order = 'YXZ';
const controls = new OrbitControls(camera, canvas);
controls.enableDamping = true; controls.dampingFactor = 0.09;
controls.maxPolarAngle = Math.PI * 0.47; controls.minDistance = 2; controls.maxDistance = 60;
controls.touches = { ONE: THREE.TOUCH.ROTATE, TWO: THREE.TOUCH.DOLLY_PAN };
controls.screenSpacePanning = false;

/* ---------------- state ---------------- */
let M = null;                 // manifest
let floorY = 0, ceilY = 2.8;
let mode = 'orbit', cut = true, showLabels = true, showHot = true;
let dirty = true, overlayOpen = false;
const bounds = new THREE.Box3();
const center = new THREE.Vector3();
const kinds = Object.fromEntries(KINDS.map(k => [k, []]));
const pickList = [];          // meshes usable for tap raycasts (not glass/sheer)
const roomGroups = new Map(); // id -> THREE.Group
let ROOMS = [];               // map rooms {name, r:[x0,y0,x1,y1] blender, c:Vector3, el, li}
let PANOS = [];
const clipPlane = new THREE.Plane(new THREE.Vector3(0, -1, 0), 1e4);
const clipMats = new Set(), glossMats = new Set(), capMats = new Set();
let envTex = null, envBlur = null;

/* ---------------- quality ---------------- */
function applyTier() {
  const T = TIERS[tier];
  renderer.setPixelRatio(Math.min(devicePixelRatio || 1, T.dpr));
  resize();
  for (const m of glossMats) { const want = T.refl ? envBlur : null; if (m.envMap !== want) { m.envMap = want; m.needsUpdate = true; } }
  [...$('quality').children].forEach(b => b.classList.toggle('on', b.dataset.v === tier));
  diag(); dirty = true;
}
let triCount = 0, texCount = 0;
function diag() {
  $('diag').textContent = `GPU: ${gpu} · ${tier} quality · ${triCount > 1e5 ? (triCount / 1e6).toFixed(2) + ' M' : Math.round(triCount / 1e3) + ' k'} triangles · ${texCount} textures (≤${Math.min(TIERS[tier].tex, maxTex)} px)`;
}
function setTier(t) {
  const reload = TIERS[t].tex !== loadedTexCap && loadedTexCap !== 0;
  tier = t; applyTier();
  if (reload && M) { say('Reloading textures at the new quality…', 2500); reloadAll(); }
}

/* ---------------- environment (sky + subtle reflections) ---------------- */
function makeBlurEnv(img) {
  const c = document.createElement('canvas'); c.width = 256; c.height = 128;
  const x = c.getContext('2d');
  if (img) { try { x.filter = 'blur(6px)'; } catch { } x.drawImage(img, -8, -8, 272, 144); }
  else { const g = x.createLinearGradient(0, 0, 0, 128); g.addColorStop(0, '#9ec6ee'); g.addColorStop(.5, '#e8eef2'); g.addColorStop(.52, '#8a7a66'); g.addColorStop(1, '#4a3f35'); x.fillStyle = g; x.fillRect(0, 0, 256, 128); }
  const t = new THREE.CanvasTexture(c); t.mapping = THREE.EquirectangularReflectionMapping; t.colorSpace = THREE.SRGBColorSpace; return t;
}
function loadEnv() {
  envBlur = makeBlurEnv(null);
  if (!M.env) return;
  // fetch + createImageBitmap -> canvas: a plain <img> (TextureLoader) taints WebGL in the
  // opaque-origin sandboxed artifact iframe, so decode from bytes like the panos do.
  (async () => {
    const r = await fetch(M.env); if (!r.ok) throw new Error('HTTP ' + r.status);
    const bmp = await createImageBitmap(await r.blob());
    const c = document.createElement('canvas'); c.width = Math.min(bmp.width, 2048); c.height = Math.round(c.width * bmp.height / bmp.width);
    c.getContext('2d').drawImage(bmp, 0, 0, c.width, c.height); bmp.close && bmp.close();
    const t = new THREE.CanvasTexture(c);
    t.mapping = THREE.EquirectangularReflectionMapping; t.colorSpace = THREE.SRGBColorSpace;
    envTex = t; if (mode === 'walk') scene.background = t;
    const old = envBlur; envBlur = makeBlurEnv(c);
    for (const m of glossMats) if (m.envMap) { m.envMap = envBlur; m.needsUpdate = true; }
    old.dispose(); dirty = true;
  })().catch(e => console.warn('env image missing', e));
}

/* ---------------- materials ---------------- */
const matCache = new Map();
const CAP_COLOR = new THREE.Color('#4a423a');
function addCap(m) {
  // in cutaway, back faces of cut walls are drawn in a flat "section" colour so walls read as solid
  m.userData.cap = { value: 0 };
  m.onBeforeCompile = sh => {
    sh.uniforms.capOn = m.userData.cap; sh.uniforms.capCol = { value: CAP_COLOR };
    sh.fragmentShader = 'uniform float capOn; uniform vec3 capCol;\n' + sh.fragmentShader.replace(/}\s*$/,
      '  if (capOn > 0.5 && !gl_FrontFacing) gl_FragColor = vec4(capCol, 1.0);\n}');
  };
  m.customProgramCacheKey = () => 'cap';
  capMats.add(m);
}
function convertMaterial(o, kind) {
  const key = o.uuid + '|' + kind;
  if (matCache.has(key)) return matCache.get(key);
  const name = o.name || '';
  let m;
  if (kind === 'glass') {
    const c = o.color ? o.color.clone() : new THREE.Color(0xdde8ee);
    m = new THREE.MeshBasicMaterial({ color: c.lerp(new THREE.Color(0xe6f0f4), 0.6), transparent: true, opacity: 0.12, depthWrite: false, side: THREE.DoubleSide });
    m.envMap = null; clipMats.add(m);
  } else if (kind === 'sheer') {
    m = new THREE.MeshBasicMaterial({ map: o.map || null, color: o.map ? 0xffffff : (o.color || new THREE.Color(0xf4efe6)), transparent: true, opacity: 0.55, depthWrite: false, side: THREE.DoubleSide });
    clipMats.add(m);
  } else {
    m = new THREE.MeshBasicMaterial({ map: o.map || null, color: o.map ? 0xffffff : (o.color ? o.color.clone() : 0xcccccc), side: o.side, vertexColors: false, alphaTest: o.alphaTest || 0 });
    if (kind === 'wall' || kind === 'ceiling' || kind === 'beam') { clipMats.add(m); addCap(m); m.userData.side0 = o.side; }
    if (/^gloss_/i.test(name)) {
      m.combine = THREE.MixOperation;
      m.reflectivity = /mirror/i.test(name) ? 0.35 : /brass|metal|chrome/i.test(name) ? 0.14 : 0.07;
      m.envMap = TIERS[tier].refl ? envBlur : null;
      glossMats.add(m);
    }
  }
  if (m.map) {
    m.map.colorSpace = THREE.SRGBColorSpace;
    m.map.anisotropy = Math.min(maxAniso, kind === 'floor' || kind === 'outdoor' ? 8 : 4);
    m.map.needsUpdate = true;
  }
  if (clipMats.has(m)) m.clippingPlanes = [clipPlane];
  m.name = name; m.userData.kind = kind;
  matCache.set(key, m);
  return m;
}
function disposeOldMaterial(o, keep) {
  for (const k of Object.keys(o)) { const v = o[k]; if (v && v.isTexture && !keep.has(v)) v.dispose(); }
  o.dispose();
}
function kindOf(obj) {
  for (let p = obj; p; p = p.parent) { const m = /^(wall|floor|ceiling|furn|glass|sheer|outdoor|beam)__/.exec(p.name || ''); if (m) return m[1]; }
  return 'furn';
}

/* ---------------- collision / walkable grid ---------------- */
const G = { cs: 0.08, x0: 0, z0: 0, nx: 0, nz: 0, occ: null, walk: null, h: null, blk: null, hasWalk: false, dirty: false };
function initGrid() {
  const pad = 1;
  G.x0 = bounds.min.x - pad; G.z0 = bounds.min.z - pad;
  const w = bounds.max.x - bounds.min.x + 2 * pad, d = bounds.max.z - bounds.min.z + 2 * pad;
  G.cs = Math.max(0.06, Math.sqrt(w * d / 1.5e6), 0.08);
  G.nx = Math.ceil(w / G.cs); G.nz = Math.ceil(d / G.cs);
  const n = G.nx * G.nz;
  G.occ = new Uint8Array(n); G.walk = new Uint8Array(n); G.walkC = null; G.h = new Float32Array(n).fill(-1e9); G.blk = new Uint8Array(n); G.hasWalk = false;
}
const cellOf = (x, z) => { const i = Math.floor((x - G.x0) / G.cs), j = Math.floor((z - G.z0) / G.cs); return (i < 0 || j < 0 || i >= G.nx || j >= G.nz) ? -1 : j * G.nx + i; };
function mark(arr, x, z, hv) {
  const c = cellOf(x, z); if (c < 0) return;
  arr[c] = 1;
  if (arr === G.walk && hv > G.h[c]) G.h[c] = hv;
}
function rasterPoly(P, arr, hv) { // P: [[x,z],...] convex polygon
  const n = P.length; if (n < 2) return;
  const step = G.cs * 0.5;
  for (let i = 0; i < n; i++) { // edges
    const a = P[i], b = P[(i + 1) % n], L = Math.hypot(b[0] - a[0], b[1] - a[1]), k = Math.max(1, Math.ceil(L / step));
    for (let s = 0; s <= k; s++) mark(arr, a[0] + (b[0] - a[0]) * s / k, a[1] + (b[1] - a[1]) * s / k, hv);
  }
  if (n < 3) return;
  let minx = Infinity, maxx = -Infinity, minz = Infinity, maxz = -Infinity, area = 0;
  for (let i = 0; i < n; i++) { const a = P[i], b = P[(i + 1) % n]; minx = Math.min(minx, a[0]); maxx = Math.max(maxx, a[0]); minz = Math.min(minz, a[1]); maxz = Math.max(maxz, a[1]); area += a[0] * b[1] - b[0] * a[1]; }
  if (Math.abs(area) < G.cs * G.cs * 0.5) return;
  const sg = Math.sign(area);
  const i0 = Math.max(0, Math.floor((minx - G.x0) / G.cs)), i1 = Math.min(G.nx - 1, Math.floor((maxx - G.x0) / G.cs));
  const j0 = Math.max(0, Math.floor((minz - G.z0) / G.cs)), j1 = Math.min(G.nz - 1, Math.floor((maxz - G.z0) / G.cs));
  for (let j = j0; j <= j1; j++) {
    const z = G.z0 + (j + 0.5) * G.cs;
    for (let i = i0; i <= i1; i++) {
      const x = G.x0 + (i + 0.5) * G.cs; let inside = true;
      for (let e = 0; e < n && inside; e++) { const a = P[e], b = P[(e + 1) % n]; if (sg * ((b[0] - a[0]) * (z - a[1]) - (b[1] - a[1]) * (x - a[0])) < 0) inside = false; }
      if (inside) mark(arr, x, z, hv);
    }
  }
}
function clipY(poly, y, keepAbove) { // poly: [[x,y,z]], Sutherland–Hodgman against plane y
  const out = [];
  for (let i = 0; i < poly.length; i++) {
    const a = poly[i], b = poly[(i + 1) % poly.length];
    const ia = keepAbove ? a[1] >= y : a[1] <= y, ib = keepAbove ? b[1] >= y : b[1] <= y;
    if (ia) out.push(a);
    if (ia !== ib) { const t = (y - a[1]) / (b[1] - a[1]); out.push([a[0] + (b[0] - a[0]) * t, y, a[2] + (b[2] - a[2]) * t]); }
  }
  return out;
}
const rasterQueue = [];
function queueRaster(mesh, kind) { if (kind === 'wall' || kind === 'furn' || kind === 'floor' || kind === 'outdoor') rasterQueue.push([mesh, kind]); }
let rasterBusy = false, lastDil = 0;
async function runRaster() {
  if (rasterBusy) return; rasterBusy = true;
  const lo = floorY + 0.12, hi = floorY + 1.55, v = new THREE.Vector3();
  while (rasterQueue.length) {
    const [mesh, kind] = rasterQueue.shift();
    if (!mesh.parent) continue; // unloaded meanwhile
    mesh.updateWorldMatrix(true, false);
    const pos = mesh.geometry.attributes.position, idx = mesh.geometry.index, mw = mesh.matrixWorld;
    const W = new Float32Array(pos.count * 3);
    for (let i = 0; i < pos.count; i++) { v.fromBufferAttribute(pos, i).applyMatrix4(mw); W[i * 3] = v.x; W[i * 3 + 1] = v.y; W[i * 3 + 2] = v.z; }
    const nt = idx ? idx.count / 3 : pos.count / 3;
    let t0 = performance.now();
    for (let t = 0; t < nt; t++) {
      const ia = idx ? idx.getX(t * 3) : t * 3, ib = idx ? idx.getX(t * 3 + 1) : t * 3 + 1, ic = idx ? idx.getX(t * 3 + 2) : t * 3 + 2;
      const A = [W[ia * 3], W[ia * 3 + 1], W[ia * 3 + 2]], B = [W[ib * 3], W[ib * 3 + 1], W[ib * 3 + 2]], C = [W[ic * 3], W[ic * 3 + 1], W[ic * 3 + 2]];
      const ux = B[0] - A[0], uy = B[1] - A[1], uz = B[2] - A[2], wx = C[0] - A[0], wy = C[1] - A[1], wz = C[2] - A[2];
      const nx = uy * wz - uz * wy, ny = uz * wx - ux * wz, nz = ux * wy - uy * wx, nl = Math.hypot(nx, ny, nz) || 1;
      const up = Math.abs(ny / nl) > 0.7, ymax = Math.max(A[1], B[1], C[1]), ymin = Math.min(A[1], B[1], C[1]);
      if ((kind === 'floor' || kind === 'outdoor') && up && ymax < floorY + 0.6) {
        rasterPoly([[A[0], A[2]], [B[0], B[2]], [C[0], C[2]]], G.walk, ymax); G.hasWalk = true; continue;
      }
      if (kind === 'floor') continue;
      if (ymax < lo || ymin > hi) continue;
      let P = [A, B, C];
      if (ymin < lo) P = clipY(P, lo, true);
      if (P.length && ymax > hi) P = clipY(P, hi, false);
      if (P.length) rasterPoly(P.map(p => [p[0], p[2]]), G.occ, 0);
      if ((t & 2047) === 0 && performance.now() - t0 > 12) { await new Promise(r => setTimeout(r, 0)); t0 = performance.now(); }
    }
    G.dirty = true;
    if (performance.now() - lastDil > 600) { dilate(); lastDil = performance.now(); }
    await new Promise(r => setTimeout(r, 0));
  }
  dilate();
  rasterBusy = false;
  refreshBaked();
}
function dilate() {
  const r = Math.ceil(RADIUS / G.cs), r2 = (RADIUS / G.cs) ** 2, { nx, nz, occ, blk } = G;
  blk.fill(0);
  const off = [];
  for (let dj = -r; dj <= r; dj++) for (let di = -r; di <= r; di++) if (di * di + dj * dj <= r2 + 0.5) off.push([di, dj]);
  for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) {
    if (!occ[j * nx + i]) continue;
    for (const [di, dj] of off) { const a = i + di, b = j + dj; if (a >= 0 && b >= 0 && a < nx && b < nz) blk[b * nx + a] = 1; }
  }
  // morphological closing of the floor mask: separately baked rooms' floor slabs stop at the room rectangles, leaving
  // a 10–22 cm floorless strip (the wall thickness) in door openings. Walls still block through blk.
  if (G.hasWalk) {
    const k = Math.ceil(0.16 / G.cs), W = G.walk, n = nx * nz, D = new Uint8Array(n), C = new Uint8Array(n);
    for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) if (W[j * nx + i])
      for (let b = Math.max(0, j - k); b <= Math.min(nz - 1, j + k); b++) for (let a = Math.max(0, i - k); a <= Math.min(nx - 1, i + k); a++) D[b * nx + a] = 1;
    for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) {
      let all = 1;
      for (let b = j - k; b <= j + k && all; b++) for (let a = i - k; a <= i + k; a++) if (a < 0 || b < 0 || a >= nx || b >= nz || !D[b * nx + a]) { all = 0; break; }
      C[j * nx + i] = all;
    }
    G.walkC = C;
  }
  G.dirty = false;
}
function blocked(x, z) {
  const c = cellOf(x, z); if (c < 0) return true;
  if (G.blk[c]) return true;
  if (G.hasWalk && !(G.walkC || G.walk)[c]) return true;
  return false;
}
function groundAt(x, z) { const c = cellOf(x, z); return c >= 0 && G.walk[c] && G.h[c] > -1e8 ? G.h[c] : floorY; } // closed gaps: floor height
function nearestFree(x, z, maxR = 3) {
  if (!blocked(x, z)) return [x, z];
  for (let r = G.cs; r <= maxR; r += G.cs) for (let a = 0; a < 24; a++) {
    const px = x + Math.cos(a / 24 * Math.PI * 2) * r, pz = z + Math.sin(a / 24 * Math.PI * 2) * r;
    if (!blocked(px, pz)) return [px, pz];
  }
  return [x, z];
}

/* ---------------- loading ---------------- */
const loader = new GLTFLoader();
let loadedTexCap = 0, loadGen = 0;
async function fetchBuf(url, onProg) {
  const r = await fetch(url);
  if (!r.ok) throw new Error(url + ' → HTTP ' + r.status);
  const total = +r.headers.get('content-length') || 0;
  if (!r.body || !r.body.getReader || !total) { const b = await r.arrayBuffer(); onProg(1); return b; }
  const rd = r.body.getReader(), out = new Uint8Array(total); let got = 0;
  for (; ;) { const { done, value } = await rd.read(); if (done) break; if (got + value.length > out.length) { const b = new Uint8Array(Math.max(out.length * 2, got + value.length)); b.set(out.subarray(0, got)); return finishGrow(rd, b, got + (b.set(value, got), value.length), onProg); } out.set(value, got); got += value.length; onProg(got / total); }
  return out.buffer.slice(0, got);
}
async function finishGrow(rd, buf, got, onProg) { // content-length lied (e.g. compressed transfer) – keep reading
  for (; ;) { const { done, value } = await rd.read(); if (done) break; if (got + value.length > buf.length) { const b = new Uint8Array((got + value.length) * 2); b.set(buf.subarray(0, got)); buf = b; } buf.set(value, got); got += value.length; }
  onProg(1); return buf.buffer.slice(0, got);
}
let meshopt = null;
function parseOnce(buf) { return new Promise((ok, no) => loader.parse(buf, './', ok, no)); }
async function parseGLB(buf) {
  try { return await parseOnce(buf); }
  catch (e) { // EXT_meshopt_compression: load the vendored decoder only when a file needs it
    if (meshopt || !/meshopt/i.test(String(e && e.message))) throw e;
    meshopt = (await import('./vendor/meshopt_decoder.module.js')).MeshoptDecoder;
    await meshopt.ready; loader.setMeshoptDecoder(meshopt);
    return parseOnce(buf);
  }
}

function roomOrder() {
  const sp = M.spawn && M.spawn.pos ? new THREE.Vector3(...M.spawn.pos) : center.clone();
  return [...M.rooms].sort((a, b) => {
    const da = a.id === 'shell' ? 1e6 : dist2(a, sp), db = b.id === 'shell' ? 1e6 : dist2(b, sp);
    return da - db;
  });
}
function dist2(r, p) { const b = r.bbox; return ((b[0] + b[3]) / 2 - p.x) ** 2 + ((b[2] + b[5]) / 2 - p.z) ** 2; }

async function loadAll() {
  const gen = ++loadGen;
  GLTFLoader.maxTextureSize = Math.min(TIERS[tier].tex, maxTex);
  loadedTexCap = TIERS[tier].tex;
  const list = roomOrder(), n = list.length, prog = new Array(n).fill(0);
  const L = $('load'); L.classList.remove('done');
  const upd = (txt) => { const p = prog.reduce((a, b) => a + b, 0) / n; $('loadbar').style.width = (p * 100).toFixed(1) + '%'; if (txt) $('loadtxt').textContent = txt; };
  let next = 0, done = 0, failed = 0;
  async function worker() {
    while (next < n) {
      const i = next++, r = list[i];
      upd(`Loading ${r.name}… (${done + 1}/${n})`);
      try {
        const buf = await fetchBuf(r.glb, f => { prog[i] = f * 0.85; upd(); });
        if (gen !== loadGen) return;
        const gltf = await parseGLB(buf);
        if (gen !== loadGen) { disposeTree(gltf.scene); return; }
        addRoom(r, gltf.scene);
      } catch (e) { failed++; console.error('room load failed', r.id, e); }
      prog[i] = 1; done++; upd(`Loaded ${done}/${n} areas`);
    }
  }
  await Promise.all([worker(), worker()]);
  if (gen !== loadGen) return;
  $('loadtxt').textContent = failed ? `${failed} area(s) failed to load` : 'Model loaded';
  setTimeout(() => L.classList.add('done'), failed ? 4000 : 900);
  runRaster();
}
function addRoom(r, root) {
  const grp = new THREE.Group(); grp.name = 'room_' + r.id; grp.add(root);
  const keep = new Set();
  root.traverse(o => {
    if (!o.isMesh) return;
    const kind = kindOf(o);
    o.userData.kind = kind; o.userData.room = r.id;
    o.castShadow = o.receiveShadow = false;
    o.frustumCulled = true;
    const olds = Array.isArray(o.material) ? o.material : [o.material];
    const news = olds.map(m => convertMaterial(m, kind));
    news.forEach(m => m.map && keep.add(m.map));
    o.material = Array.isArray(o.material) ? news : news[0];
    o.userData.olds = olds;
    kinds[kind].push(o);
    if (kind !== 'glass' && kind !== 'sheer') pickList.push(o);
    if (kind === 'ceiling' || kind === 'beam') o.visible = mode === 'walk';
    if (kind === 'glass' || kind === 'sheer') o.renderOrder = 2;
    const g = o.geometry; triCount += (g.index ? g.index.count : g.attributes.position.count) / 3;
    queueRaster(o, kind);
  });
  const seen = new Set();
  root.traverse(o => { if (o.isMesh) for (const m of o.userData.olds) if (!seen.has(m)) { seen.add(m); disposeOldMaterial(m, keep); } delete o.userData.olds; });
  texCount += keep.size;
  // free the decoded CPU copy of each texture once it is on the GPU (phones are short of RAM).
  // A lost GL context reloads the model, so the copies are not needed again.
  const users = new Map();
  for (const t of keep) { const im = t.image; if (im && im.close) { if (!users.has(im)) users.set(im, new Set()); users.get(im).add(t); } }
  for (const [im, set] of users) for (const t of set) t.onUpdate = () => { set.delete(t); t.onUpdate = null; if (!set.size) im.close(); };
  scene.add(grp); roomGroups.set(r.id, grp);
  applyCut(true); diag(); dirty = true;
  runRaster();
}
function disposeTree(root) {
  root.traverse(o => {
    if (!o.isMesh) return; o.geometry.dispose();
    for (const m of (Array.isArray(o.material) ? o.material : [o.material])) { for (const k of Object.keys(m)) if (m[k] && m[k].isTexture) m[k].dispose(); m.dispose(); }
  });
}
function reloadAll() {
  for (const g of roomGroups.values()) { disposeTree(g); scene.remove(g); }
  roomGroups.clear(); matCache.clear(); clipMats.clear(); glossMats.clear(); capMats.clear();
  for (const k of KINDS) kinds[k].length = 0;
  pickList.length = 0; rasterQueue.length = 0; triCount = texCount = 0;
  initGrid(); loadAll();
}

/* ---------------- cutaway ---------------- */
let clipH = 1e4;          // current clip height (animated)
function cutTarget() { return mode === 'orbit' && cut ? floorY + CUT : 1e4; }
function applyCut(force) {
  clipPlane.constant = clipH;
  const capOn = clipH < floorY + 50 ? 1 : 0;
  for (const m of capMats) {
    if (m.userData.cap.value !== capOn || force) {
      m.userData.cap.value = capOn;
      const side = capOn ? THREE.DoubleSide : m.userData.side0;
      if (m.side !== side) { m.side = side; m.needsUpdate = true; }
    }
  }
  dirty = true;
}

/* ---------------- pano markers ---------------- */
const markerTex = (() => {
  const c = document.createElement('canvas'); c.width = c.height = 128; const x = c.getContext('2d');
  x.beginPath(); x.arc(64, 64, 56, 0, Math.PI * 2); x.fillStyle = 'rgba(185,138,62,0.92)'; x.fill();
  x.lineWidth = 8; x.strokeStyle = '#fff'; x.stroke();
  x.fillStyle = '#fff'; x.font = 'bold 40px system-ui, sans-serif'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText('360', 64, 67);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
})();
const markers = new THREE.Group(); scene.add(markers);
function buildMarkers() {
  for (const p of PANOS) {
    const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: markerTex, transparent: true, depthWrite: false }));
    s.position.set(p.pos[0], floorY + 1.0, p.pos[2]); s.scale.setScalar(0.3); s.renderOrder = 5;
    s.userData.pano = p.id; markers.add(s); p.marker = s;
  }
}

/* ---------------- labels, rooms list, map ---------------- */
function setupRooms(roomsJson) {
  if (Array.isArray(roomsJson) && roomsJson.length) {
    ROOMS = roomsJson.map(q => ({ name: q.name, r: q.r }));
  } else { // derive from manifest bboxes (three coords -> blender rect)
    ROOMS = M.rooms.filter(r => r.id !== 'shell').map(r => ({ name: r.name, r: [r.bbox[0], -r.bbox[5], r.bbox[3], -r.bbox[2]] }));
  }
  const labels = $('labels'), list = $('rooms');
  for (const q of ROOMS) {
    const [a, b, c, d] = q.r; q.c = new THREE.Vector3((a + c) / 2, floorY, -(b + d) / 2);
    q.baked = isBaked(q);
    q.el = document.createElement('div'); q.el.className = 'lbl'; q.el.textContent = q.name; labels.append(q.el);
    q.li = document.createElement('button'); q.li.textContent = q.name; q.li.onclick = () => goRoom(q); list.append(q.li);
    if (!q.baked) { q.li.classList.add('unbaked'); q.li.title = 'Not in the 3D model yet' + (panoIn(q) ? ' – opens the 360° photo' : ''); }
  }
  const pl = $('panolist');
  for (const p of PANOS) { const b = document.createElement('button'); b.textContent = p.name; b.onclick = () => openPano(p.id); pl.append(b); }
  drawMap();
}
// a map room is "baked" when a manifest room has its name, or a (non-shell) manifest bbox covers most of its rectangle
function isBaked(q) {
  const nm = q.name.toLowerCase(), [a, b, c, d] = q.r, ra = Math.max(1e-6, (c - a) * (d - b));
  return M.rooms.some(r => {
    if ((r.name || '').toLowerCase() === nm) return true;
    if (r.id === 'shell' || !r.bbox) return false;
    const bx0 = r.bbox[0], bx1 = r.bbox[3], by0 = -r.bbox[5], by1 = -r.bbox[2];
    const ov = Math.max(0, Math.min(c, bx1) - Math.max(a, bx0)) * Math.max(0, Math.min(d, by1) - Math.max(b, by0));
    return ov / ra >= 0.5 && ov / Math.max(1e-6, (bx1 - bx0) * (by1 - by0)) >= 0.3;
  });
}
// rooms baked into a shared GLB (e.g. terraces inside 'shell') are recognised once their floor is in the walk grid
function floorCover(q) {
  if (!G.hasWalk) return 0;
  const [a, b, c, d] = q.r, st = G.cs * 2; let n = 0, k = 0;
  for (let x = a + st / 2; x < c; x += st) for (let y = b + st / 2; y < d; y += st) { const i = cellOf(x, -y); n++; if (i >= 0 && G.walk[i]) k++; }
  return n ? k / n : 0;
}
function refreshBaked() {
  for (const q of ROOMS) {
    if (q.baked) continue;
    if (floorCover(q) < 0.3) continue;
    q.baked = true; q.li.classList.remove('unbaked'); q.li.title = ''; q.svg && q.svg.classList.remove('unbaked');
  }
}
function panoIn(q) { const [a, b, c, d] = q.r; return PANOS.find(p => { const x = p.pos[0], z = p.pos[2]; return x >= a && x <= c && -z >= b && -z <= d; }); }
function roomAt(x, z) { for (const q of ROOMS) { const [a, b, c, d] = q.r; if (x >= a && x <= c && -z >= b && -z <= d) return q; } return null; }
let selRoom = null;
function select(q) { selRoom = q; for (const r of ROOMS) { r.li.classList.toggle('sel', r === q); r.svg && r.svg.classList.toggle('sel', r === q); } }

let mapBox = null;
function drawMap() {
  const svg = $('ms');
  let x0 = Infinity, z0 = Infinity, x1 = -Infinity, z1 = -Infinity;
  for (const q of ROOMS) { const [a, b, c, d] = q.r; x0 = Math.min(x0, a); x1 = Math.max(x1, c); z0 = Math.min(z0, -d); z1 = Math.max(z1, -b); }
  for (const p of PANOS) { x0 = Math.min(x0, p.pos[0]); x1 = Math.max(x1, p.pos[0]); z0 = Math.min(z0, p.pos[2]); z1 = Math.max(z1, p.pos[2]); }
  if (!isFinite(x0)) { x0 = bounds.min.x; x1 = bounds.max.x; z0 = bounds.min.z; z1 = bounds.max.z; }
  const pad = 0.4; mapBox = [x0 - pad, z0 - pad, x1 + pad, z1 + pad];
  svg.setAttribute('viewBox', `${mapBox[0]} ${mapBox[1]} ${mapBox[2] - mapBox[0]} ${mapBox[3] - mapBox[1]}`);
  const NS = 'http://www.w3.org/2000/svg'; svg.innerHTML = '';
  for (const q of ROOMS) {
    const [a, b, c, d] = q.r; const r = document.createElementNS(NS, 'rect');
    r.setAttribute('class', q.baked ? 'rm' : 'rm unbaked'); r.setAttribute('x', a); r.setAttribute('y', -d); r.setAttribute('width', c - a); r.setAttribute('height', d - b);
    r.addEventListener('click', () => goRoom(q)); const t = document.createElementNS(NS, 'title'); t.textContent = q.name; r.append(t);
    svg.append(r); q.svg = r;
    if (c - a > 1.6 && d - b > 0.8) { const tx = document.createElementNS(NS, 'text'); tx.setAttribute('class', 'rl'); tx.setAttribute('x', (a + c) / 2); tx.setAttribute('y', -(b + d) / 2); tx.textContent = q.name.length > 14 ? q.name.slice(0, 13) + '…' : q.name; svg.append(tx); }
  }
  for (const p of PANOS) {
    const c = document.createElementNS(NS, 'circle'); c.setAttribute('class', 'pt'); c.setAttribute('cx', p.pos[0]); c.setAttribute('cy', p.pos[2]); c.setAttribute('r', 0.28); c.dataset.px = 5;
    c.addEventListener('click', e => { e.stopPropagation(); openPano(p.id); }); const t = document.createElementNS(NS, 'title'); t.textContent = '360° · ' + p.name; c.append(t); svg.append(c); p.svg = c;
  }
  const cone = document.createElementNS(NS, 'path'); cone.setAttribute('class', 'cone'); cone.id = 'mcone'; svg.append(cone);
  const me = document.createElementNS(NS, 'circle'); me.setAttribute('class', 'me'); me.id = 'mme'; me.setAttribute('r', 0.3); me.dataset.px = 5; svg.append(me);
  const tg = document.createElementNS(NS, 'circle'); tg.setAttribute('class', 'tgt'); tg.id = 'mtgt'; tg.setAttribute('r', 0.45); tg.dataset.px = 8; svg.append(tg);
  sizeMap();
}
let mapUnit = 0.1, mapPx = 0;
function sizeMap() { // keep map text / dots a constant size in screen pixels
  const svg = $('ms'); if (!mapBox || !svg.clientWidth || svg.clientWidth === mapPx) return;
  mapPx = svg.clientWidth; mapUnit = (mapBox[2] - mapBox[0]) / mapPx;
  for (const t of svg.querySelectorAll('text')) t.style.fontSize = (10 * mapUnit) + 'px';
  for (const c of svg.querySelectorAll('circle')) c.setAttribute('r', +c.dataset.px * mapUnit);
  for (const r of svg.querySelectorAll('rect')) r.style.strokeWidth = (1 * mapUnit) + 'px';
}
function updateMap() {
  if (!mapBox || document.body.classList.contains('nomap')) return;
  sizeMap();
  const me = $('mme'), cone = $('mcone'), tg = $('mtgt');
  if (mode === 'walk' || trans) {
    const x = camera.position.x, z = camera.position.z, th = heading(), f = 0.55;
    me.style.display = cone.style.display = ''; tg.style.display = 'none';
    me.setAttribute('cx', x); me.setAttribute('cy', z);
    const L = 34 * mapUnit, a1 = th - f, a2 = th + f;
    cone.setAttribute('d', `M${x} ${z}L${x - Math.sin(a1) * L} ${z - Math.cos(a1) * L}L${x - Math.sin(a2) * L} ${z - Math.cos(a2) * L}Z`);
  } else {
    me.style.display = cone.style.display = 'none'; tg.style.display = '';
    tg.setAttribute('cx', controls.target.x); tg.setAttribute('cy', controls.target.z);
  }
}
function heading() { const e = new THREE.Euler().setFromQuaternion(camera.quaternion, 'YXZ'); return e.y; }
const tmpV = new THREE.Vector3();
function updateLabels() {
  if (!showLabels || mode === 'walk') return;
  const w = innerWidth, h = innerHeight;
  for (const q of ROOMS) {
    tmpV.copy(q.c).setY(cut ? floorY + CUT + 0.1 : ceilY + 0.2).project(camera);
    const ok = tmpV.z < 1 && Math.abs(tmpV.x) < 1.05 && Math.abs(tmpV.y) < 1.05;
    q.el.style.display = ok ? '' : 'none';
    if (ok) q.el.style.transform = `translate(${(tmpV.x * 0.5 + 0.5) * w}px, ${(-tmpV.y * 0.5 + 0.5) * h}px) translate(-50%,-50%)`;
  }
}

/* ---------------- camera poses & transitions ---------------- */
let yaw = 0, pitch = -0.08;       // walk heading: three rotation.y (0 = looking -Z), pitch: rotation.x
let trans = null, focus = null, walkTarget = null, stuckT = 0;
let walkZoom = 1;                 // user pinch/wheel zoom relative to walkFov(); kept across rotations
const eye = new THREE.Vector3();
function walkQuat(y, p) { return new THREE.Quaternion().setFromEuler(new THREE.Euler(p, y, 0, 'YXZ')); }
function fitDist() { // distance at which the whole plan fits the screen (portrait phones need more)
  const s = bounds.getSize(new THREE.Vector3()), r = Math.max(3, 0.5 * Math.hypot(s.x, s.z));
  const vf = THREE.MathUtils.degToRad(50), hf = 2 * Math.atan(Math.tan(vf / 2) * camera.aspect);
  return r / Math.sin(Math.min(vf, hf) / 2) * 0.75;
}
function defaultOrbit() {
  const t = center.clone().setY(floorY);
  return { t, p: t.clone().add(new THREE.Vector3(0.42, 0.95, 0.72).normalize().multiplyScalar(fitDist())) };
}
function startWalkPose() {
  if (lastWalk) return lastWalk;
  const spawnOk = M.spawn && M.spawn.pos && (!M.spawn.room || M.rooms.some(r => r.id === M.spawn.room));
  if (M.spawn && M.spawn.pos && !spawnOk) { // spawn room not baked (partial model): start in the nearest baked room
    const sp = new THREE.Vector3(...M.spawn.pos);
    const q = ROOMS.filter(r => r.baked).sort((u, v) => u.c.distanceToSquared(sp) - v.c.distanceToSquared(sp))[0];
    if (q) {
      const p = panoIn(q), x = p ? p.pos[0] : q.c.x, z = p ? p.pos[2] : q.c.z;
      // face the middle of what is loaded (not out of the open side of a lone room)
      const bc = new THREE.Vector3(); let n = 0;
      for (const r of M.rooms) if (r.id !== 'shell' && r.bbox) { bc.x += (r.bbox[0] + r.bbox[3]) / 2; bc.z += (r.bbox[2] + r.bbox[5]) / 2; n++; }
      if (n) bc.divideScalar(n);
      let tx = bc.x, tz = bc.z;
      if (!n || Math.hypot(tx - x, tz - z) < 0.8) { tx = q.c.x; tz = q.c.z; }
      return { x, z, yaw: Math.hypot(tx - x, tz - z) > 0.2 ? Math.atan2(-(tx - x), -(tz - z)) : 0 };
    }
  }
  if (M.spawn && M.spawn.pos) {
    // spawn.yaw: either a three.js Euler-Y heading (yawConvention starts with 'three', 0 looks -Z)
    // or a Blender/pano yaw (CCW from +X) -> three rotation.y = yaw - π/2.
    const threeConv = /^three/i.test(M.spawn.yawConvention || '');
    return { x: M.spawn.pos[0], z: M.spawn.pos[2], yaw: threeConv ? (M.spawn.yaw || 0) : (M.spawn.yaw || 0) - Math.PI / 2 };
  }
  return { x: center.x, z: center.z, yaw: 0 };
}
let lastWalk = null, savedOrbit = null;
function setMode(m, opts = {}) {
  if (m === mode && !opts.force) return;
  const from = { p: camera.position.clone(), q: camera.quaternion.clone(), fov: camera.fov };
  walkTarget = null; focus = null;
  if (m === 'walk') {
    savedOrbit = { p: camera.position.clone(), t: controls.target.clone() };
    const s = opts.pose || startWalkPose();
    const [x, z] = nearestFree(s.x, s.z);
    yaw = s.yaw; pitch = s.pitch ?? -0.08; walkZoom = 1;
    const to = { p: new THREE.Vector3(x, groundAt(x, z) + EYE, z), q: walkQuat(yaw, pitch), fov: walkFov() };
    mode = 'walk'; controls.enabled = false;
    setVis('walk');
    trans = { t: 0, dur: opts.instant ? 0.001 : 1.4, from, to, clip0: clipH, clip1: 1e4, end: () => { for (const o of kinds.ceiling.concat(kinds.beam)) o.visible = true; } };
  } else {
    lastWalk = { x: camera.position.x, z: camera.position.z, yaw, pitch };
    const d = savedOrbit || defaultOrbit();
    const off = d.p.clone().sub(d.t);
    const t = new THREE.Vector3(camera.position.x, floorY, camera.position.z);
    t.clamp(bounds.min, bounds.max).setY(floorY);
    const p = t.clone().add(off);
    const q = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().lookAt(p, t, new THREE.Vector3(0, 1, 0)));
    mode = 'orbit';
    for (const o of kinds.ceiling.concat(kinds.beam)) o.visible = false;
    setVis('orbit');
    trans = { t: 0, dur: opts.instant ? 0.001 : 1.3, from, to: { p, q, fov: 50 }, clip0: Math.min(clipH, floorY + ceilY + 2), clip1: cutTarget(), end: () => { controls.target.copy(t); controls.enabled = true; controls.update(); } };
  }
  [...$('mode').children].forEach(b => b.classList.toggle('on', b.dataset.v === m));
  dirty = true;
}
// walk field of view: 70° vertical on landscape; on a portrait phone widen it so the horizontal view stays ~60°
// (a fixed 70° vertical is only ~37° across on a Pixel and feels like looking through a tube)
function walkFov() {
  const a = innerWidth / Math.max(1, innerHeight);
  return THREE.MathUtils.clamp(THREE.MathUtils.radToDeg(2 * Math.atan(Math.tan(THREE.MathUtils.degToRad(30)) / a)), 70, 95);
}
function setVis(m) {
  scene.background = m === 'walk' && envTex ? envTex : SKY_DAY; dirty = true;
  document.body.classList.toggle('walk', m === 'walk');
  $('wallgrp').style.display = m === 'walk' ? 'none' : '';
  setHelp(m === 'walk'
    ? (PHONE ? 'Drag to look · arrows to move · tap the floor to walk there' : 'Drag to look · W A S D / arrows to move · Q E turn · click floor to walk')
    : (PHONE ? 'Drag to rotate · pinch to zoom · two fingers to pan · tap a room' : 'Drag to rotate · scroll to zoom · right-drag to pan · click a room'));
}
let helpTimer = 0;
function setHelp(t) { const h = $('help'); h.textContent = t; h.style.opacity = 1; clearTimeout(helpTimer); helpTimer = setTimeout(() => h.style.opacity = 0, 9000); }
const ease = t => t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
function stepTrans(dt) {
  trans.t = Math.min(1, trans.t + dt / trans.dur);
  const k = ease(trans.t), { from, to } = trans;
  camera.position.lerpVectors(from.p, to.p, k);
  // arc: lift the path a little so the camera swoops over walls
  const lift = Math.sin(Math.PI * k) * Math.min(3, from.p.distanceTo(to.p) * 0.25);
  camera.position.y += lift;
  camera.quaternion.slerpQuaternions(from.q, to.q, k);
  camera.fov = from.fov + (to.fov - from.fov) * k; camera.updateProjectionMatrix();
  const c0 = Math.min(trans.clip0, floorY + 6), c1 = Math.min(trans.clip1, floorY + 6);
  clipH = c0 + (c1 - c0) * k; if (trans.t >= 1) clipH = trans.clip1;
  applyCut();
  if (trans.t >= 1) { const e = trans.end; trans = null; e && e(); if (mode === 'walk') { camera.rotation.set(pitch, yaw, 0, 'YXZ'); } }
}

/* ---------------- room navigation ---------------- */
function goRoom(q) {
  select(q); walkTarget = null;
  if (PHONE) document.body.classList.add('closed');
  const [a, b, c, d] = q.r, cx = (a + c) / 2, cz = -(b + d) / 2;
  if (mode === 'walk') {
    // prefer a 360 point inside the room, else the room centre
    const p = panoIn(q);
    if (!q.baked) refreshBaked();
    if (!q.baked) { // nothing to walk on there yet: show the photo instead of dropping the camera into empty space
      if (p) openPano(p.id); else say('This room is not in the 3D model yet', 2500);
      return;
    }
    const [x, z] = nearestFree(p ? p.pos[0] : cx, p ? p.pos[2] : cz);
    const from = { p: camera.position.clone(), q: camera.quaternion.clone(), fov: camera.fov };
    const dirx = cx - camera.position.x, dirz = cz - camera.position.z;
    if (Math.hypot(dirx, dirz) > 0.5) yaw = Math.atan2(-dirx, -dirz);
    trans = { t: 0, dur: 1.1, from, to: { p: new THREE.Vector3(x, groundAt(x, z) + EYE, z), q: walkQuat(yaw, pitch = -0.08), fov: camera.fov }, clip0: 1e4, clip1: 1e4 };
  } else {
    const t1 = new THREE.Vector3(cx, floorY, cz);
    const off = camera.position.clone().sub(controls.target);
    const span = Math.max(c - a, d - b);
    off.setLength(Math.max(5.5, span * 1.7)); off.y = Math.max(off.y, 4.5);
    focus = { t: 0, t0: controls.target.clone(), t1, p0: camera.position.clone(), p1: t1.clone().add(off) };
  }
  dirty = true;
}

/* ---------------- input ---------------- */
const keys = {};
const KEYMAP = { arrowup: 'w', arrowdown: 's', arrowleft: 'q', arrowright: 'e' };
addEventListener('keydown', e => {
  if (overlayOpen) { if (e.key === 'Escape') closePano(); return; }
  const k = e.key.toLowerCase(); const kk = KEYMAP[k] || k;
  if ('wasdqe'.includes(kk) && kk.length === 1) { keys[kk] = true; walkTarget = null; if (mode === 'walk') e.preventDefault(); }
});
addEventListener('keyup', e => { const k = e.key.toLowerCase(); keys[KEYMAP[k] || k] = false; });
addEventListener('blur', () => { for (const k in keys) keys[k] = false; });
document.querySelectorAll('#pad button').forEach(b => {
  const k = b.dataset.k;
  const up = () => { keys[k] = false; b.classList.remove('act'); };
  b.addEventListener('pointerdown', e => { e.preventDefault(); keys[k] = true; walkTarget = null; b.classList.add('act'); try { b.setPointerCapture(e.pointerId); } catch { } });
  b.addEventListener('pointerup', up); b.addEventListener('pointercancel', up); b.addEventListener('lostpointercapture', up);
  b.addEventListener('contextmenu', e => e.preventDefault());
});

const ray = new THREE.Raycaster();
const ptrs = new Map(); let gest = null;
canvas.addEventListener('pointerdown', e => {
  ptrs.set(e.pointerId, { x: e.clientX, y: e.clientY });
  if (ptrs.size === 1) gest = { x0: e.clientX, y0: e.clientY, t0: performance.now(), moved: 0, lx: e.clientX, ly: e.clientY, multi: false };
  else if (gest) gest.multi = true;
  if (mode === 'walk') { try { canvas.setPointerCapture(e.pointerId); } catch { } }
  $('help').style.opacity = 0;
});
canvas.addEventListener('pointermove', e => {
  if (!ptrs.has(e.pointerId)) return;
  const prev = ptrs.get(e.pointerId);
  ptrs.set(e.pointerId, { x: e.clientX, y: e.clientY });
  if (!gest) return;
  gest.moved += Math.abs(e.clientX - prev.x) + Math.abs(e.clientY - prev.y);
  if (mode !== 'walk' || trans) return;
  if (ptrs.size === 2) { // pinch → field of view
    const [a, b] = [...ptrs.values()], d = Math.hypot(a.x - b.x, a.y - b.y);
    if (gest.pd) { camera.fov = THREE.MathUtils.clamp(camera.fov * gest.pd / d, 35, 100); camera.updateProjectionMatrix(); walkZoom = camera.fov / walkFov(); dirty = true; }
    gest.pd = d; return;
  }
  if (ptrs.size === 1 && !gest.multi) { // grab-style look: the scene follows the finger
    const k = THREE.MathUtils.degToRad(camera.fov) / innerHeight;
    yaw += (e.clientX - prev.x) * k; pitch = THREE.MathUtils.clamp(pitch + (e.clientY - prev.y) * k, -1.25, 1.25);
    walkTarget = null; dirty = true;
  }
});
function endPtr(e) {
  const had = ptrs.delete(e.pointerId);
  if (!had) return;
  if (ptrs.size === 0 && gest) {
    const tap = !gest.multi && gest.moved < 10 && performance.now() - gest.t0 < 500;
    gest = null;
    if (tap && e.type === 'pointerup') onTap(e.clientX, e.clientY);
  }
}
canvas.addEventListener('pointerup', endPtr); canvas.addEventListener('pointercancel', endPtr);
canvas.addEventListener('wheel', e => { if (mode === 'walk') { e.preventDefault(); camera.fov = THREE.MathUtils.clamp(camera.fov * Math.exp(e.deltaY * 0.001), 35, 100); camera.updateProjectionMatrix(); walkZoom = camera.fov / walkFov(); dirty = true; } }, { passive: false });

const tapRing = new THREE.Mesh(new THREE.RingGeometry(0.16, 0.22, 40), new THREE.MeshBasicMaterial({ color: 0xe9b872, transparent: true, opacity: 0, depthWrite: false, side: THREE.DoubleSide }));
tapRing.rotation.x = -Math.PI / 2; tapRing.renderOrder = 6; scene.add(tapRing);
function onTap(cx, cy) {
  if (trans) return;
  const b = canvas.getBoundingClientRect();
  ray.setFromCamera(new THREE.Vector2((cx - b.left) / b.width * 2 - 1, -(cy - b.top) / b.height * 2 + 1), camera);
  ray.camera = camera;
  if (showHot) { const hm = ray.intersectObjects(markers.children, false)[0]; if (hm) { openPano(hm.object.userData.pano); return; } }
  const vis = pickList.filter(o => o.visible);
  let hit = null;
  for (const h of ray.intersectObjects(vis, false)) {
    // ignore parts of walls removed by the cutaway clip
    if (clipH < 1e3 && h.point.y > clipH && ['wall', 'ceiling', 'beam'].includes(h.object.userData.kind)) continue;
    hit = h; break;
  }
  if (!hit) return;
  if (mode === 'walk') {
    const k = hit.object.userData.kind, y = hit.point.y;
    const ground = (k === 'floor' || k === 'outdoor') ? y < floorY + 0.6 : y < floorY + 0.12;
    if (!ground) return;
    walkTarget = { x: hit.point.x, z: hit.point.z }; stuckT = 0;
    tapRing.position.set(hit.point.x, y + 0.02, hit.point.z); tapRing.material.opacity = 0.95; dirty = true;
  } else {
    const q = roomAt(hit.point.x, hit.point.z);
    if (q) goRoom(q);
  }
}

/* ---------------- walking ---------------- */
function walkStep(dt) {
  let moved = false;
  const turn = (keys.q ? 1 : 0) - (keys.e ? 1 : 0);
  if (turn) { yaw += turn * TURN_SPEED * dt; moved = true; }
  let f = (keys.w ? 1 : 0) - (keys.s ? 1 : 0), s = (keys.d ? 1 : 0) - (keys.a ? 1 : 0);
  let speed = WALK_SPEED;
  const p = camera.position;
  if (walkTarget && !f && !s) {
    const dx = walkTarget.x - p.x, dz = walkTarget.z - p.z, d = Math.hypot(dx, dz);
    if (d < 0.12) walkTarget = null;
    else {
      const want = Math.atan2(-dx, -dz); let dy = want - yaw; dy = Math.atan2(Math.sin(dy), Math.cos(dy));
      yaw += dy * Math.min(1, dt * 5); f = Math.abs(dy) < 1.2 ? 1 : 0; speed = Math.min(WALK_SPEED * 1.2, d * 2.5 + 0.3);
      moved = true;
    }
  }
  if (f || s) {
    const v = speed * dt, sy = Math.sin(yaw), cy = Math.cos(yaw);
    const ox0 = p.x, oz0 = p.z;
    // slow frames (dt up to 0.25 s) keep full walking speed; sub-steps of <= 6 cm keep collisions reliable
    const nsub = Math.max(1, Math.ceil(v / 0.06)), vs = v / nsub;
    const dx = (-sy * f + cy * s) * vs, dz = (-cy * f - sy * s) * vs;
    for (let k = 0; k < nsub; k++) {
      const ox = p.x, oz = p.z;
      if (!blocked(p.x + dx, p.z)) p.x += dx;
      if (!blocked(p.x, p.z + dz)) p.z += dz;
      if (blocked(ox, oz)) { p.x = ox + dx; p.z = oz + dz; } // started inside an obstacle: let the user walk out
    }
    if (Math.abs(p.x - ox0) + Math.abs(p.z - oz0) < v * 0.2) { stuckT += dt; if (stuckT > 0.35) walkTarget = null; } else stuckT = 0;
    moved = true;
  }
  const gy = Math.min(groundAt(p.x, p.z) + EYE, ceilY - 0.12 + (groundAt(p.x, p.z) - floorY));
  if (Math.abs(p.y - gy) > 0.002) { p.y += (gy - p.y) * Math.min(1, dt * 8); moved = true; }
  camera.rotation.set(pitch, yaw, 0, 'YXZ');
  if (tapRing.material.opacity > 0) { tapRing.material.opacity = walkTarget ? 0.95 : Math.max(0, tapRing.material.opacity - dt * 2); moved = true; }
  return moved;
}

/* ---------------- near-pano button ---------------- */
let nearId = null;
function updateNear() {
  if (mode !== 'walk' || !PANOS.length) { if (nearId) { nearId = null; $('near').classList.remove('show'); } return; }
  let best = null, bd = 1.8;
  for (const p of PANOS) { const d = Math.hypot(p.pos[0] - camera.position.x, p.pos[2] - camera.position.z); if (d < bd) { bd = d; best = p; } }
  const id = best ? best.id : null;
  if (id !== nearId) { nearId = id; const n = $('near'); n.classList.toggle('show', !!best); if (best) n.textContent = '360° ' + best.name; }
}
$('near').onclick = () => nearId && openPano(nearId);

/* ---------------- 360° overlay (raw WebGL, same math as the tour) ----------------
   Panorama convention: image centre faces Blender +X, image x = 0.5 - yaw/2π, yaw CCW from +X (seen from above).
   Shader: lon = atan(d.x,-d.z) + pyaw ; u = 0.5 + lon/2π  ⇒ pyaw = -worldYaw.
   Walk heading (three rotation.y) relates to world (Blender) yaw by worldYaw = yaw + π/2.               */
const PV = { tok: 0, inited: false, gl: null, prog: null, U: null, tex: null, texN: null, fade: 1, cur: null, yaw: 0, pit: 0, fov: 1.45, dirty: true, raf: 0, cache: new Map() };
function pvInit() {
  const cv = $('pcv'); const g = cv.getContext('webgl', { antialias: false, alpha: false });
  if (!g) { say('This device cannot show the 360° photo.', 3000); return false; }
  if (g.isContextLost && g.isContextLost()) return false;
  const vs = 'attribute vec2 p;varying vec2 q;void main(){q=p;gl_Position=vec4(p,0.,1.);}';
  const fs = 'precision highp float;varying vec2 q;uniform sampler2D A,B;uniform float yaw,pit,tf,asp,mixv;' +
    'vec3 dir(){vec3 d=normalize(vec3(q.x*tf*asp,q.y*tf,-1.));float c=cos(pit),s=sin(pit);d=vec3(d.x,d.y*c+d.z*s,-d.y*s+d.z*c);return d;}' +
    'void main(){vec3 d=dir();float lon=atan(d.x,-d.z)+yaw;float lat=asin(clamp(d.y,-1.,1.));vec2 uv=vec2(fract(.5+lon/6.2831853),.5-lat/3.1415926);' +
    'gl_FragColor=mix(texture2D(B,uv),texture2D(A,uv),mixv);}';
  const sh = (t, s) => { const o = g.createShader(t); g.shaderSource(o, s); g.compileShader(o); if (!g.getShaderParameter(o, g.COMPILE_STATUS)) console.error(g.getShaderInfoLog(o)); return o; };
  const pr = g.createProgram(); g.attachShader(pr, sh(g.VERTEX_SHADER, vs)); g.attachShader(pr, sh(g.FRAGMENT_SHADER, fs)); g.linkProgram(pr); g.useProgram(pr);
  const bf = g.createBuffer(); g.bindBuffer(g.ARRAY_BUFFER, bf); g.bufferData(g.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), g.STATIC_DRAW);
  const lp = g.getAttribLocation(pr, 'p'); g.enableVertexAttribArray(lp); g.vertexAttribPointer(lp, 2, g.FLOAT, false, 0, 0);
  PV.U = n => g.getUniformLocation(pr, n); g.uniform1i(PV.U('A'), 0); g.uniform1i(PV.U('B'), 1);
  PV.gl = g;
  if (!PV.inited) { // listeners only once, even when the context is rebuilt after a loss
    PV.inited = true;
    cv.addEventListener('webglcontextlost', e => { e.preventDefault(); PV.gl = null; PV.tex = PV.texN = null; });
    cv.addEventListener('webglcontextrestored', () => { // rebuild program + buffer, re-upload the current photo
      if (!pvInit()) return; pvSize();
      if (overlayOpen && PV.cur) { const p = PV.cur; PV.cur = null; openPano(p.id); }
    });
    pvInput(cv);
  }
  return true;
}
function pvTex(img) {
  const g = PV.gl, t = g.createTexture(); g.bindTexture(g.TEXTURE_2D, t);
  g.texImage2D(g.TEXTURE_2D, 0, g.RGB, g.RGB, g.UNSIGNED_BYTE, img);
  for (const [k, v] of [[g.TEXTURE_MIN_FILTER, g.LINEAR], [g.TEXTURE_MAG_FILTER, g.LINEAR], [g.TEXTURE_WRAP_S, g.CLAMP_TO_EDGE], [g.TEXTURE_WRAP_T, g.CLAMP_TO_EDGE]]) g.texParameteri(g.TEXTURE_2D, k, v);
  return t;
}
function pvSize() { const cv = $('pcv'), d = Math.min(devicePixelRatio || 1, TIERS[tier].dpr); cv.width = Math.round(innerWidth * d); cv.height = Math.round(innerHeight * d); if (PV.gl) PV.gl.viewport(0, 0, cv.width, cv.height); PV.dirty = true; }
function pvBlob(p) { // compressed JPEG bytes are cached (≈0.5 MB each); decoding happens only when shown
  if (!PV.cache.has(p.id)) PV.cache.set(p.id, fetch(p.img).then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.blob(); }).catch(e => { PV.cache.delete(p.id); throw e; }));
  return PV.cache.get(p.id);
}
async function pvImg(p) {
  // fetch + createImageBitmap: works in an opaque-origin (sandboxed) iframe where a plain <img> would taint WebGL
  if (typeof createImageBitmap === 'function') {
    try { return await createImageBitmap(await pvBlob(p)); }
    catch (e) { console.warn('pano bitmap path failed, trying <img>', e); }
  }
  return new Promise((ok, no) => { const i = new Image(); i.crossOrigin = 'anonymous'; i.decoding = 'async'; i.onload = () => ok(i); i.onerror = () => no(new Error('pano ' + p.img)); i.src = p.img; });
}
async function openPano(id, fromLink) {
  const p = PANOS.find(q => q.id === id); if (!p) return;
  if (!overlayOpen) {
    if (!PV.gl && !pvInit()) return;
    overlayOpen = true; $('pano').classList.add('open'); pvSize();
    keysReset();
    // initial view direction: continue the 3D camera's heading
    const e = new THREE.Euler().setFromQuaternion(camera.quaternion, 'YXZ');
    let wy;
    if (mode === 'walk') wy = e.y + Math.PI / 2;
    else { const dx = p.pos[0] - camera.position.x, dz = p.pos[2] - camera.position.z; wy = Math.atan2(-dz, dx); } // look away from the camera, through the point
    PV.yaw = -wy; PV.pit = mode === 'walk' ? -pitch : 0; PV.fov = 1.45;
    PV.cur = null; pvLoop();
  }
  $('pload').style.display = 'block';
  const tok = ++PV.tok;
  try {
    const img = await pvImg(p);
    if (!overlayOpen || tok !== PV.tok || !PV.gl) { img.close && img.close(); return; } // closed / superseded meanwhile
    if (PV.texN) PV.gl.deleteTexture(PV.texN);
    PV.texN = PV.tex; PV.tex = pvTex(img); PV.fade = PV.texN ? 0 : 1; if (img.close) img.close(); // uploaded: free the 32 MB decoded copy
    if (PV.cur && fromLink) { const dx = p.pos[0] - PV.cur.pos[0], dyb = -(p.pos[2] - PV.cur.pos[2]); PV.yaw = -Math.atan2(dyb, dx); }
    PV.cur = p; $('ptitle').textContent = '360° · ' + p.name;
    const pl = $('plinks'); pl.innerHTML = '';
    for (const l of (p.links || [])) { const o = PANOS.find(q => q.id === l); if (!o) continue; const b = document.createElement('button'); b.textContent = '→ ' + o.name; b.onclick = () => openPano(o.id, true); pl.append(b); pvBlob(o).catch(() => { }); }
    PV.dirty = true;
  } catch (e) { $('ptitle').textContent = 'This photo could not load.'; console.error(e); }
  $('pload').style.display = 'none';
}
function closePano() {
  if (!overlayOpen) return;
  overlayOpen = false; $('pano').classList.remove('open'); cancelAnimationFrame(PV.raf);
  PV.tok++; $('pload').style.display = 'none'; PV.hot = null;
  const p = PV.cur;
  const pq = p && roomAt(p.pos[0], p.pos[2]);
  if (pq && !pq.baked) refreshBaked();
  if (p && mode === 'walk' && (!pq || pq.baked)) { // step into the 3D model where the photo was taken (only where it is modelled)
    const [x, z] = nearestFree(p.pos[0], p.pos[2]);
    camera.position.set(x, groundAt(x, z) + EYE, z); yaw = -PV.yaw - Math.PI / 2; pitch = THREE.MathUtils.clamp(-PV.pit, -1.2, 1.2); walkTarget = null;
    camera.rotation.set(pitch, yaw, 0, 'YXZ');
  }
  if (PV.gl) { if (PV.tex) PV.gl.deleteTexture(PV.tex); if (PV.texN) PV.gl.deleteTexture(PV.texN); PV.tex = PV.texN = null; }
  $('phs').innerHTML = ''; PV.hot = null; dirty = true; clock.getDelta();
}
$('pclose').onclick = closePano;
function keysReset() { for (const k in keys) keys[k] = false; document.querySelectorAll('#pad button').forEach(b => b.classList.remove('act')); }
function pvProj(wy, pi) {
  const cv = $('pcv'), tf = Math.tan(PV.fov / 2), asp = cv.width / cv.height; let dy = -wy - PV.yaw; dy = Math.atan2(Math.sin(dy), Math.cos(dy));
  const d = [Math.sin(dy) * Math.cos(pi), Math.sin(pi), -Math.cos(dy) * Math.cos(pi)], c = Math.cos(PV.pit), s = Math.sin(PV.pit);
  const y = d[1] * c - d[2] * s, z = d[1] * s + d[2] * c; if (z > -0.05) return null;
  const x = d[0] / (-z) / (tf * asp), yy = y / (-z) / tf; if (Math.abs(x) > 1.1 || Math.abs(yy) > 1.1) return null;
  return [(x + 1) / 2 * innerWidth, (1 - yy) / 2 * innerHeight];
}
function pvHot() { // buttons are built once per pano and only moved afterwards (rebuilding them every frame of the cross-fade ate taps)
  const hs = $('phs'), cur = PV.cur;
  if (!cur) { hs.innerHTML = ''; PV.hot = null; return; }
  if (!PV.hot || PV.hot.id !== cur.id) {
    hs.innerHTML = ''; PV.hot = { id: cur.id, list: [] };
    for (const id of (cur.links || [])) {
      const o = PANOS.find(p => p.id === id); if (!o) continue;
      const b = document.createElement('button'); b.className = 'hot';
      b.innerHTML = '<i></i><span>' + esc(o.name) + '</span>'; b.setAttribute('aria-label', 'Go to ' + o.name); b.onclick = () => openPano(o.id, true);
      hs.append(b); PV.hot.list.push([o, b]);
    }
  }
  const eyeY = cur.pos[1];
  for (const [o, b] of PV.hot.list) {
    const dx = o.pos[0] - cur.pos[0], dyb = -(o.pos[2] - cur.pos[2]), dist = Math.hypot(dx, dyb);
    const s = pvProj(Math.atan2(dyb, dx), Math.atan2(-(eyeY - floorY - 0.4), Math.max(dist, 1.2)));
    if (!s) { b.style.display = 'none'; continue; }
    b.style.display = ''; b.style.left = s[0] + 'px'; b.style.top = s[1] + 'px';
  }
}
let pvT0 = 0;
function pvLoop(t = performance.now()) {
  if (!overlayOpen) return;
  PV.raf = requestAnimationFrame(pvLoop);
  if (PV.fade < 1) { PV.fade = Math.min(1, PV.fade + (t - pvT0) / 450); PV.dirty = true; }
  pvT0 = t;
  const g = PV.gl; if (!PV.dirty || !g || !PV.tex) return; PV.dirty = false;
  const cv = $('pcv');
  g.uniform1f(PV.U('yaw'), PV.yaw); g.uniform1f(PV.U('pit'), PV.pit); g.uniform1f(PV.U('tf'), Math.tan(PV.fov / 2)); g.uniform1f(PV.U('asp'), cv.width / cv.height); g.uniform1f(PV.U('mixv'), PV.fade);
  g.activeTexture(g.TEXTURE0); g.bindTexture(g.TEXTURE_2D, PV.tex); g.activeTexture(g.TEXTURE1); g.bindTexture(g.TEXTURE_2D, PV.texN || PV.tex);
  g.drawArrays(g.TRIANGLE_STRIP, 0, 4); pvHot();
}
function pvInput(cv) {
  const pts = new Map(); let drag = null, pin = null;
  cv.addEventListener('pointerdown', e => { try { cv.setPointerCapture(e.pointerId); } catch { } pts.set(e.pointerId, [e.clientX, e.clientY]); drag = { x: e.clientX, y: e.clientY, yaw: PV.yaw, pit: PV.pit }; });
  cv.addEventListener('pointermove', e => {
    if (!pts.has(e.pointerId)) return; pts.set(e.pointerId, [e.clientX, e.clientY]);
    if (pts.size === 2) { const [a, b] = [...pts.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]); if (pin) PV.fov = Math.min(2.0, Math.max(0.6, pin.f * pin.d / d)); else pin = { d, f: PV.fov }; PV.dirty = true; return; }
    if (!drag) return; const k = PV.fov / innerHeight;
    PV.yaw = drag.yaw - (e.clientX - drag.x) * k; PV.pit = Math.max(-1.3, Math.min(1.3, drag.pit - (e.clientY - drag.y) * k)); PV.dirty = true;
  });
  const up = e => { pts.delete(e.pointerId); if (pts.size < 2) pin = null; if (pts.size === 1) { const [p] = [...pts.values()]; drag = { x: p[0], y: p[1], yaw: PV.yaw, pit: PV.pit }; } if (!pts.size) drag = null; };
  cv.addEventListener('pointerup', up); cv.addEventListener('pointercancel', up);
  cv.addEventListener('wheel', e => { e.preventDefault(); PV.fov = Math.min(2.0, Math.max(0.6, PV.fov * Math.exp(e.deltaY * 0.001))); PV.dirty = true; }, { passive: false });
  addEventListener('keydown', e => { if (!overlayOpen) return; const k = { ArrowLeft: [-.08, 0], ArrowRight: [.08, 0], ArrowUp: [0, -.06], ArrowDown: [0, .06] }[e.key]; if (k) { PV.yaw += k[0]; PV.pit = Math.max(-1.3, Math.min(1.3, PV.pit + k[1])); PV.dirty = true; } });
}

/* ---------------- UI wiring ---------------- */
const seg = (id, fn) => $(id).addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; [...$(id).children].forEach(x => x.classList.toggle('on', x === b)); fn(b.dataset.v); });
seg('mode', v => { setMode(v); if (PHONE) document.body.classList.add('closed'); });
seg('walls', v => { cut = v === 'cut'; if (mode === 'orbit' && !trans) cutAnim = { t: 0, a: Math.min(clipH, floorY + ceilY + 2), b: cutTarget() }; });
seg('quality', v => setTier(v));
function tgl(id, cls, init, fn) { const b = $(id); const set = on => { b.classList.toggle('on', on); b.setAttribute('aria-pressed', on); fn && fn(on); }; set(init); b.onclick = () => set(!b.classList.contains('on')); return set; }
tgl('lblbtn', null, true, on => { showLabels = on; document.body.classList.toggle('nolabels', !on); dirty = true; });
const setMapBtn = tgl('mapbtn', null, true, on => { document.body.classList.toggle('nomap', !on); dirty = true; });
tgl('hotbtn', null, true, on => { showHot = on; markers.visible = on; for (const p of PANOS) p.svg && (p.svg.style.display = on ? '' : 'none'); dirty = true; });
$('mapx').onclick = () => setMapBtn(false);
$('resetbtn').onclick = () => { if (mode === 'walk') { lastWalk = null; setMode('walk', { force: true }); } else { const d = defaultOrbit(); focus = { t: 0, t0: controls.target.clone(), t1: d.t, p0: camera.position.clone(), p1: d.p }; } if (PHONE) document.body.classList.add('closed'); };
$('toggle').onclick = () => { const c = document.body.classList.toggle('closed'); $('toggle').setAttribute('aria-expanded', String(!c)); };
if (innerWidth > 760 && innerHeight > 520) document.body.classList.remove('closed');
let cutAnim = null;
controls.addEventListener('change', () => { dirty = true; });
controls.addEventListener('start', () => { focus = null; });

canvas.addEventListener('webglcontextlost', e => {
  e.preventDefault(); say('Graphics memory ran out – restarting the 3D view…');
}, false);
canvas.addEventListener('webglcontextrestored', () => {
  const next = tier === 'high' ? 'med' : tier === 'med' ? 'low' : 'low';
  say(''); tier = next; applyTier(); reloadAll();
}, false);

function resize() {
  renderer.setSize(innerWidth, innerHeight, false);
  camera.aspect = innerWidth / innerHeight;
  if (mode === 'walk') { // phone rotated: keep ~60° across instead of stretching the portrait 95° vertical
    const w = walkFov();
    if (trans) trans.to.fov = w; else camera.fov = THREE.MathUtils.clamp(w * walkZoom, 35, 100);
  }
  camera.updateProjectionMatrix(); dirty = true;
  if (overlayOpen) pvSize();
}
addEventListener('resize', resize);
document.addEventListener('visibilitychange', () => { clock.getDelta(); dirty = true; });

/* ---------------- main loop ---------------- */
const clock = new THREE.Clock();
function frame() {
  const dt = Math.min(clock.getDelta(), 0.25);
  if (overlayOpen) return;
  let moved = false;
  if (trans) { stepTrans(dt); moved = true; }
  else if (mode === 'orbit') {
    if (focus) {
      focus.t = Math.min(1, focus.t + dt / 0.8); const k = ease(focus.t);
      controls.target.lerpVectors(focus.t0, focus.t1, k); camera.position.lerpVectors(focus.p0, focus.p1, k);
      if (focus.t >= 1) focus = null; moved = true;
    }
    if (cutAnim) { cutAnim.t = Math.min(1, cutAnim.t + dt / 0.6); const a = Math.min(cutAnim.a, floorY + 6), b = Math.min(cutAnim.b, floorY + 6); clipH = a + (b - a) * ease(cutAnim.t); if (cutAnim.t >= 1) { clipH = cutAnim.b; cutAnim = null; } applyCut(); moved = true; }
    if (controls.update()) moved = true;
    controls.target.clamp(bounds.min, bounds.max);
  } else moved = walkStep(dt);
  if (moved || dirty) {
    if (mode === 'orbit' || trans) { // keep 360 markers readable from far away
      for (const s of markers.children) { s.visible = true; s.position.y = floorY + 1.0; const d = s.position.distanceTo(camera.position); s.scale.setScalar(Math.max(0.3, d * 0.03)); }
    } else for (const s of markers.children) { // hide the marker you are standing on
      s.scale.setScalar(0.24); s.position.y = floorY + 0.3; s.visible = Math.hypot(s.position.x - camera.position.x, s.position.z - camera.position.z) > 0.8;
    }
    renderer.render(scene, camera);
    updateLabels(); updateMap(); updateNear();
    dirty = false;
  }
}

/* ---------------- boot ---------------- */
async function boot() {
  let man;
  try { const r = await fetch('manifest.json'); if (!r.ok) throw new Error('HTTP ' + r.status); man = await r.json(); }
  catch (e) { say('The model data (manifest.json) could not be loaded.'); console.error(e); return; }
  M = man;
  floorY = +M.floorY || 0; ceilY = +M.ceilingY || floorY + 2.8;
  PANOS = (M.panos || []).filter(p => p && p.pos && p.img);
  for (const r of M.rooms) { const b = r.bbox; bounds.expandByPoint(new THREE.Vector3(b[0], b[1], b[2])); bounds.expandByPoint(new THREE.Vector3(b[3], b[4], b[5])); }
  if (bounds.isEmpty()) bounds.set(new THREE.Vector3(-10, 0, -10), new THREE.Vector3(10, 3, 10));
  bounds.getCenter(center);
  initGrid();
  loadEnv();
  let roomsJson = null;
  try { const r = await fetch('rooms.json'); if (r.ok) roomsJson = await r.json(); } catch { }
  setupRooms(roomsJson);
  buildMarkers();
  resize();
  controls.maxDistance = Math.max(fitDist() * 1.6, 20);
  const d = defaultOrbit(); camera.position.copy(d.p); controls.target.copy(d.t); controls.update();
  clipH = cutTarget(); applyCut();
  applyTier(); setVis('orbit');
  if (QS.get('mode') === 'walk') setMode('walk', { instant: true });
  renderer.setAnimationLoop(frame);
  loadAll();
}
boot();

// test / debugging hook (read-only state access)
window.viewer = {
  get mode() { return mode; }, get trans() { return !!trans; }, get overlay() { return overlayOpen; }, get cut() { return cut; },
  camera, scene, controls, kinds, G, blocked, get tri() { return triCount; }, get yaw() { return yaw; }, get pano() { return PV.cur && PV.cur.id; },
  get panoYaw() { return PV.yaw; }, setMode, openPano, closePano, goRoom: name => goRoom(ROOMS.find(q => q.name === name)), get rasterBusy() { return rasterBusy || rasterQueue.length > 0; },
  get busy() { return !!(trans || focus || cutAnim); }, setPanoYaw: y => { PV.yaw = y; PV.dirty = true; },
  get loaded() { return roomGroups.size; }, get walkTarget() { return walkTarget; }, setYaw: y => { yaw = y; dirty = true; },
};
