import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import type { BoxSize, DeliveryBox, PlacedProp } from './types';
import type { TextureBundle } from './textures';

// ============================================================================
// Shared asset caches.
//
// Every prop rebuild (syncWorldFromState) used to allocate brand-new geometries
// AND materials, growing GPU memory forever (audit D3). All model geometry and
// materials now come from module-level caches keyed by their construction
// parameters, so a rebuild allocates ZERO new GPU objects. disposeSharedModelAssets()
// frees everything on engine teardown.
// ============================================================================

const geoCache = new Map<string, THREE.BufferGeometry>();
const matCache = new Map<string, THREE.Material>();

function cachedGeo(key: string, make: () => THREE.BufferGeometry): THREE.BufferGeometry {
  let g = geoCache.get(key);
  if (!g) {
    g = make();
    geoCache.set(key, g);
  }
  return g;
}

function cachedMat(key: string, make: () => THREE.Material): THREE.Material {
  let m = matCache.get(key);
  if (!m) {
    m = make();
    matCache.set(key, m);
  }
  return m;
}

export function disposeSharedModelAssets(): void {
  geoCache.forEach((g) => g.dispose());
  geoCache.clear();
  matCache.forEach((m) => m.dispose());
  matCache.clear();
}

const d3 = (n: number) => Math.round(n * 1000) / 1000;

function boxGeo(w: number, h: number, d: number): THREE.BufferGeometry {
  return cachedGeo(`bx|${d3(w)}|${d3(h)}|${d3(d)}`, () => new THREE.BoxGeometry(w, h, d));
}
function rboxGeo(w: number, h: number, d: number, r: number): THREE.BufferGeometry {
  const rr = Math.min(r, Math.min(w, h, d) / 2 - 0.001);
  return cachedGeo(`rb|${d3(w)}|${d3(h)}|${d3(d)}|${d3(rr)}`, () => new RoundedBoxGeometry(w, h, d, 3, rr));
}
function cylGeo(rt: number, rb: number, h: number, seg: number): THREE.BufferGeometry {
  return cachedGeo(`cy|${d3(rt)}|${d3(rb)}|${d3(h)}|${seg}`, () => new THREE.CylinderGeometry(rt, rb, h, seg));
}
function sphGeo(r: number, wSeg = 10, hSeg = 8): THREE.BufferGeometry {
  const k = `sp|${d3(r)}|${wSeg}|${hSeg}|0|0|0|0`;
  return cachedGeo(k, () => new THREE.SphereGeometry(r, wSeg, hSeg));
}
// Full-parameter variant for partial spheres (hair caps, slipper toes)
function sphPart(r: number, thetaLen: number, wSeg = 12, hSeg = 8): THREE.BufferGeometry {
  const k = `sp|${d3(r)}|${wSeg}|${hSeg}|0|0|0|${d3(thetaLen)}`;
  return cachedGeo(k, () => new THREE.SphereGeometry(r, wSeg, hSeg, 0, Math.PI * 2, 0, thetaLen));
}
function torusGeo(r: number, t: number, arc = Math.PI * 2): THREE.BufferGeometry {
  return cachedGeo(`to|${d3(r)}|${d3(t)}|${d3(arc)}`, () => new THREE.TorusGeometry(r, t, 8, 16, arc));
}
function planeGeo(w: number, h: number): THREE.BufferGeometry {
  return cachedGeo(`pl|${d3(w)}|${d3(h)}`, () => new THREE.PlaneGeometry(w, h));
}
function latheGeo(key: string, pts: number[][]): THREE.BufferGeometry {
  return cachedGeo(`la|${key}`, () => new THREE.LatheGeometry(pts.map(([x, y]) => new THREE.Vector2(x, y)), 18));
}
function capGeo(r: number, len: number): THREE.BufferGeometry {
  return cachedGeo(`cp|${d3(r)}|${d3(len)}`, () => new THREE.CapsuleGeometry(r, len, 4, 12));
}

// ---------- Warm boutique sketch palette (cream / oak / stone / sage / brass) ----------

type Mat = THREE.Material;

function woodMat(pbr: boolean, shade: 'mid' | 'dark' | 'light'): Mat {
  const key = `wood|${shade}|${pbr}`;
  return cachedMat(key, () => {
    const c = shade === 'mid' ? 0x8a6440 : shade === 'dark' ? 0x5e3f26 : 0xa97f52;
    const map = surfaceTextures().wood;
    return pbr
      ? new THREE.MeshStandardMaterial({ color: c, map, roughness: 0.62, metalness: 0.03 })
      : new THREE.MeshLambertMaterial({ color: c, map });
  });
}
function brassMat(pbr: boolean): Mat {
  return cachedMat(`brass|${pbr}`, () =>
    pbr
      ? new THREE.MeshStandardMaterial({ color: 0xc89d54, roughness: 0.32, metalness: 0.78 })
      : new THREE.MeshLambertMaterial({ color: 0xd4a656 })
  );
}
function chromeMat(pbr: boolean): Mat {
  return cachedMat(`chrome|${pbr}`, () =>
    pbr
      ? new THREE.MeshStandardMaterial({ color: 0xcfd6dd, roughness: 0.28, metalness: 0.85 })
      : new THREE.MeshLambertMaterial({ color: 0xcbd5e1 })
  );
}
function fabricMat(pbr: boolean, shade: 'cream' | 'linen' | 'cotton' | 'sage' | 'sageDeep' | 'soiled' | 'slate'): Mat {
  const key = `fab|${shade}|${pbr}`;
  return cachedMat(key, () => {
    const c =
      shade === 'cream' ? 0xefe9dc :
      shade === 'linen' ? 0xf7f4ec :
      shade === 'cotton' ? 0xfcfbf6 :
      shade === 'sage' ? 0x5d8a7a :
      shade === 'sageDeep' ? 0x4a7365 :
      shade === 'soiled' ? 0x8f8674 :
      0x52646b;
    const map = surfaceTextures().fabric;
    return pbr
      ? new THREE.MeshStandardMaterial({ color: c, map, roughness: 0.92, metalness: 0.0 })
      : new THREE.MeshLambertMaterial({ color: c, map });
  });
}
function ceramicMat(pbr: boolean): Mat {
  return cachedMat(`ceramic|${pbr}`, () => {
    const map = surfaceTextures().ceramic;
    return pbr
      ? new THREE.MeshStandardMaterial({ color: 0xf6f7f2, map, roughness: 0.24, metalness: 0.02 })
      : new THREE.MeshLambertMaterial({ color: 0xf6f7f2, map });
  });
}
function stoneMat(pbr: boolean): Mat {
  return cachedMat(`stone|${pbr}`, () =>
    pbr
      ? new THREE.MeshStandardMaterial({ color: 0xd8d2c6, roughness: 0.55, metalness: 0.01 })
      : new THREE.MeshLambertMaterial({ color: 0xd8d2c6 })
  );
}
function darkMat(pbr: boolean, shade: 'charcoal' | 'iron' | 'tvDark'): Mat {
  const key = `dark|${shade}|${pbr}`;
  return cachedMat(key, () => {
    const c = shade === 'charcoal' ? 0x2f2b28 : shade === 'iron' ? 0x3c4043 : 0x14161a;
    return pbr
      ? new THREE.MeshStandardMaterial({ color: c, roughness: 0.5, metalness: 0.25 })
      : new THREE.MeshLambertMaterial({ color: c });
  });
}
function glassMat(): Mat {
  return cachedMat('glassPane', () =>
    new THREE.MeshBasicMaterial({ color: 0xd7e7ef, transparent: true, opacity: 0.26, depthWrite: false })
  );
}

// Unlit materials shared per (key, texture) so per-frame rebuilds allocate nothing
interface BasicMatOpts {
  transparent?: boolean;
  opacity?: number;
  depthWrite?: boolean;
  side?: THREE.Side;
}
function basicTexMat(key: string, map: THREE.Texture, opts?: BasicMatOpts): THREE.MeshBasicMaterial {
  const k = `bm|${key}|${opts ? JSON.stringify(opts) : ''}`;
  return cachedMat(k, () => new THREE.MeshBasicMaterial({ map, ...opts })) as THREE.MeshBasicMaterial;
}
function basicColorMat(key: string, color: number, opts?: BasicMatOpts): THREE.MeshBasicMaterial {
  const k = `bc|${key}|${opts ? JSON.stringify(opts) : ''}`;
  return cachedMat(k, () => new THREE.MeshBasicMaterial({ color, ...opts })) as THREE.MeshBasicMaterial;
}
// Invisible raycast proxy material — one instance shared by every hit box
export function getInvisibleMaterial(): THREE.MeshBasicMaterial {
  return cachedMat('invisible', () => new THREE.MeshBasicMaterial({ visible: false })) as THREE.MeshBasicMaterial;
}
function lambertCached(key: string, color: number, extra?: THREE.MeshLambertMaterialParameters): THREE.MeshLambertMaterial {
  return cachedMat(`lm|${key}`, () => new THREE.MeshLambertMaterial({ color, ...extra })) as THREE.MeshLambertMaterial;
}

// ============================================================================
// Procedural surface textures (audit C-materials): grayscale multiply-maps so
// the palette color stays dominant while gaining believable surface variation.
// Module-level singletons — shared by every material instance, app-wide.
// UV scale is handled by the world-space UV bake in mergePropMeshes (1.6 texel
// units per metre), so grain keeps a constant scale on any part size.
// ============================================================================

let surfaceTex: { wood: THREE.CanvasTexture; fabric: THREE.CanvasTexture; ceramic: THREE.CanvasTexture } | null = null;

function grainCanvas(size: number, fn: (x: number, y: number) => number): THREE.CanvasTexture {
  const c = document.createElement('canvas');
  c.width = size;
  c.height = size;
  const ctx = c.getContext('2d')!;
  const img = ctx.createImageData(size, size);
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      const v = Math.max(0, Math.min(255, Math.round(fn(x, y))));
      const i = (y * size + x) * 4;
      img.data[i] = v;
      img.data[i + 1] = v;
      img.data[i + 2] = v;
      img.data[i + 3] = 255;
    }
  }
  ctx.putImageData(img, 0, 0);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.wrapS = THREE.RepeatWrapping;
  t.wrapT = THREE.RepeatWrapping;
  t.anisotropy = 4;
  return t;
}

function pseudo(i: number): number {
  // deterministic hash noise in [0,1)
  const s = Math.sin(i * 127.1 + 311.7) * 43758.5453;
  return s - Math.floor(s);
}

export function surfaceTextures(): { wood: THREE.CanvasTexture; fabric: THREE.CanvasTexture; ceramic: THREE.CanvasTexture } {
  if (surfaceTex) return surfaceTex;
  // Wood: vertical grain streaks with wobble + fine fibre noise (multiply map)
  const S = 256;
  const wood = grainCanvas(S, (x, y) => {
    const streakIdx = Math.floor((x + Math.sin(y * 0.055 + x * 0.02) * 3.4) / 7);
    const streak = pseudo(streakIdx * 17.3);
    const grain = 234 - streak * 46 - (pseudo(x * 3.1 + y * 0.7) * 14);
    const fibre = Math.sin(y * 1.9 + streakIdx * 5) * 5;
    return grain + fibre;
  });
  // Fabric: fine weave crosshatch + soft cloth noise
  const F = 128;
  const fabric = grainCanvas(F, (x, y) => {
    const weave = (Math.sin(x * Math.PI * 0.5) + Math.sin(y * Math.PI * 0.5)) * 7;
    const n = (pseudo(x * 1.3 + y * 2.7) - 0.5) * 16;
    return 236 + weave + n;
  });
  // Ceramic: soft glazed mottling (very low contrast)
  const C = 128;
  const blotch = Array.from({ length: 14 }, (_, i) => ({
    cx: pseudo(i * 9.1) * C,
    cy: pseudo(i * 4.7 + 3) * C,
    r: 18 + pseudo(i * 2.3) * 30,
    d: (pseudo(i * 5.5 + 1) - 0.5) * 14,
  }));
  const ceramic = grainCanvas(C, (x, y) => {
    let v = 246;
    for (const b of blotch) {
      const dd = Math.hypot(x - b.cx, y - b.cy);
      if (dd < b.r) v += b.d * (1 - dd / b.r);
    }
    return v + (pseudo(x * 0.9 + y * 1.1) - 0.5) * 6;
  });
  surfaceTex = { wood, fabric, ceramic };
  return surfaceTex;
}

// ============================================================================
// Prop mesh consolidation (audit P3).
//
// Builders produce many small meshes (a bed was 28). Draw-call cost is driven
// by mesh count per material, so after a builder finishes we merge its meshes
// PER MATERIAL into one mesh each (baked world transforms). Merged results are
// cached by the full variant signature so syncWorldFromState rebuilds reuse the
// consolidated geometry — no per-rebuild CPU cost, no GPU growth.
//
// During merge we also BAKE WORLD-SPACE UVs (triplanar dominant-axis) so any
// material texture keeps a constant texel scale across differently sized parts
// — no more stretched grain on long planks vs short legs.
// ============================================================================

const mergedCache = new Map<string, { geo: THREE.BufferGeometry; mat: THREE.Material }[]>();

function bakeWorldUVs(geo: THREE.BufferGeometry, matrixWorld: THREE.Matrix4, scale: number): THREE.BufferGeometry {
  const pos = geo.attributes.position;
  const norm = geo.attributes.normal;
  if (!pos || !norm) return geo;
  const uv = new Float32Array(pos.count * 2);
  const p = new THREE.Vector3();
  const n = new THREE.Vector3();
  for (let i = 0; i < pos.count; i++) {
    p.fromBufferAttribute(pos, i).applyMatrix4(matrixWorld);
    n.fromBufferAttribute(norm, i).transformDirection(matrixWorld);
    const ax = Math.abs(n.x);
    const ay = Math.abs(n.y);
    const az = Math.abs(n.z);
    if (ay >= ax && ay >= az) {
      uv[i * 2] = p.x * scale;
      uv[i * 2 + 1] = p.z * scale;
    } else if (ax >= az) {
      uv[i * 2] = p.z * scale;
      uv[i * 2 + 1] = p.y * scale;
    } else {
      uv[i * 2] = p.x * scale;
      uv[i * 2 + 1] = p.y * scale;
    }
  }
  geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  return geo;
}

export function mergePropMeshes(g: THREE.Group, cacheKey: string, uvScale = 1.6): void {
  const cached = mergedCache.get(cacheKey);
  if (cached) {
    // Rebuild display meshes from cached consolidated geometry (cheap)
    g.clear();
    for (const { geo, mat } of cached) {
      const m = new THREE.Mesh(geo, mat);
      m.castShadow = false;
      g.add(m);
    }
    return;
  }

  g.updateMatrixWorld(true);
  const byMat = new Map<THREE.Material, THREE.BufferGeometry[]>();
  const toRemove: THREE.Mesh[] = [];
  g.traverse((o) => {
    const m = o as THREE.Mesh;
    if (!m.isMesh || !m.geometry) return;
    // Bloom/halo planes and other additive decor keep their own transform
    const mat = (Array.isArray(m.material) ? m.material[0] : m.material) as THREE.Material;
    let src = m.geometry;
    const needsOwnTransform = m.position.lengthSq() > 1e-9 || m.rotation.x || m.rotation.y || m.rotation.z || m.scale.lengthSq() !== 1 || m.parent !== g;
    if (needsOwnTransform) {
      src = src.clone();
      src.applyMatrix4(m.matrixWorld);
    }
    const arr = byMat.get(mat) ?? [];
    arr.push(src);
    byMat.set(mat, arr);
    toRemove.push(m);
  });

  const consolidated: { geo: THREE.BufferGeometry; mat: THREE.Material }[] = [];
  byMat.forEach((geos, mat) => {
    const texured = !!(mat as THREE.MeshStandardMaterial).map;
    // Textured materials ALWAYS get a clone + world-UV bake — the source
    // geometries are shared cache entries and must never be mutated in place.
    const baked = texured
      ? geos.map((geo) => bakeWorldUVs(geo, new THREE.Matrix4(), uvScale))
      : geos;
    let merged: THREE.BufferGeometry | null = null;
    try {
      merged = geos.length === 1 ? baked[0] ?? geos[0] : mergeGeometries(baked, false);
    } catch {
      merged = null;
    }
    if (!merged) {
      // Merge failed (incompatible attributes): keep originals
      geos.forEach((geo) => {
        const mesh = new THREE.Mesh(geo, mat);
        g.add(mesh);
        consolidated.push({ geo, mat });
      });
    } else {
      const mesh = new THREE.Mesh(merged, mat);
      mesh.frustumCulled = true;
      g.add(mesh);
      consolidated.push({ geo: merged, mat });
    }
  });

  // remove the original per-part meshes (their transforms are baked in)
  toRemove.forEach((m) => m.removeFromParent());
  mergedCache.set(cacheKey, consolidated);
}

export function disposeMergedPropCache(): void {
  mergedCache.forEach((entries) => entries.forEach((e) => e.geo.dispose()));
  mergedCache.clear();
}

interface Mats {
  oak: Mat;
  oakDark: Mat;
  oakLight: Mat;
  brass: Mat;
  chrome: Mat;
  ceramic: Mat;
  stone: Mat;
  charcoal: Mat;
  iron: Mat;
  tvDark: Mat;
  cream: Mat;
  linen: Mat;
  cotton: Mat;
  sage: Mat;
  sageDeep: Mat;
  soiled: Mat;
  slate: Mat;
  glass: Mat;
}

function mats(pbr: boolean): Mats {
  return {
    oak: woodMat(pbr, 'mid'),
    oakDark: woodMat(pbr, 'dark'),
    oakLight: woodMat(pbr, 'light'),
    brass: brassMat(pbr),
    chrome: chromeMat(pbr),
    ceramic: ceramicMat(pbr),
    stone: stoneMat(pbr),
    charcoal: darkMat(pbr, 'charcoal'),
    iron: darkMat(pbr, 'iron'),
    tvDark: darkMat(pbr, 'tvDark'),
    cream: fabricMat(pbr, 'cream'),
    linen: fabricMat(pbr, 'linen'),
    cotton: fabricMat(pbr, 'cotton'),
    sage: fabricMat(pbr, 'sage'),
    sageDeep: fabricMat(pbr, 'sageDeep'),
    soiled: fabricMat(pbr, 'soiled'),
    slate: fabricMat(pbr, 'slate'),
    glass: glassMat(),
  };
}

// ---------- Mesh construction helpers (all geometry cached) ----------

function addMesh(parent: THREE.Object3D, geo: THREE.BufferGeometry, mat: Mat, x: number, y: number, z: number, rx = 0, ry = 0, rz = 0): THREE.Mesh {
  const m = new THREE.Mesh(geo, mat);
  m.position.set(x, y, z);
  m.rotation.set(rx, ry, rz);
  parent.add(m);
  return m;
}
function addBox(parent: THREE.Object3D, mat: Mat, w: number, h: number, d: number, x: number, y: number, z: number, rx = 0, ry = 0, rz = 0): THREE.Mesh {
  return addMesh(parent, boxGeo(w, h, d), mat, x, y, z, rx, ry, rz);
}
function addRBox(parent: THREE.Object3D, mat: Mat, w: number, h: number, d: number, r: number, x: number, y: number, z: number, rx = 0, ry = 0, rz = 0): THREE.Mesh {
  return addMesh(parent, rboxGeo(w, h, d, r), mat, x, y, z, rx, ry, rz);
}
function addCyl(parent: THREE.Object3D, mat: Mat, rt: number, rb: number, h: number, seg: number, x: number, y: number, z: number, rx = 0, ry = 0, rz = 0): THREE.Mesh {
  return addMesh(parent, cylGeo(rt, rb, h, seg), mat, x, y, z, rx, ry, rz);
}
function addSph(parent: THREE.Object3D, mat: Mat, r: number, x: number, y: number, z: number, sx = 1, sy = 1, sz = 1): THREE.Mesh {
  const m = addMesh(parent, sphGeo(r), mat, x, y, z);
  m.scale.set(sx, sy, sz);
  return m;
}

// Section 2: Soft radial blob shadow sprite plane beneath objects (no real-time shadows!)
export function createContactShadow(
  radius = 0.55,
  blobTex?: THREE.Texture,
  scaleX = 1,
  scaleZ = 1
): THREE.Mesh {
  const geo = new THREE.PlaneGeometry(radius * 2 * scaleX, radius * 2 * scaleZ);
  const mat = blobTex ? basicTexMat('blobShadow', blobTex) : lambertCached('blobPlain', 0x120f0c, { transparent: true, opacity: 0.22, depthWrite: false });
  const m = new THREE.Mesh(geo, mat);
  m.rotation.x = -Math.PI / 2;
  m.position.y = 0.005;
  return m;
}

// Turned wooden leg profile (lathe) shared by bed / desk / chair / bedside
function addTurnedLeg(parent: THREE.Object3D, m: Mats, h: number, r: number, x: number, z: number): void {
  const key = `leg|${d3(h)}|${d3(r)}`;
  const pts: number[][] = [
    [r * 0.62, 0],
    [r * 1.05, h * 0.04],
    [r * 0.72, h * 0.14],
    [r * 0.55, h * 0.45],
    [r * 0.7, h * 0.62],
    [r * 0.5, h * 0.78],
    [r * 0.52, h * 0.96],
    [r * 0.6, h],
  ];
  const geo = cachedGeo(key, () => new THREE.LatheGeometry(pts.map(([a, b]) => new THREE.Vector2(a, b)), 12));
  addMesh(parent, geo, m.oakDark, x, 0, z);
}

// ============================================================================
// Lobby / static furniture (built once — kept light, small material polish)
// ============================================================================

export function buildReceptionCounter(tex: TextureBundle): { group: THREE.Group; pcHitMesh: THREE.Mesh } {
  const g = new THREE.Group();
  const wood = lambertMat(0x885a38);
  const darkWood = lambertMat(0x5e3c23);
  const topMarble = lambertMat(0xf6f2ea);
  const brass = lambertMat(0xdeb362);
  const black = lambertMat(0x283241);

  // Main body
  const body = new THREE.Mesh(new THREE.BoxGeometry(4.0, 0.96, 0.82), wood);
  body.position.set(0, 0.48, 0);
  g.add(body);

  // Blob shadow beneath counter
  const counterShadow = createContactShadow(1.2, tex.blobShadow, 2.0, 0.65);
  counterShadow.position.y = 0.016;
  g.add(counterShadow);

  // Front slatted accent panel
  for (let i = -5; i <= 5; i++) {
    const slat = new THREE.Mesh(new THREE.BoxGeometry(0.14, 0.72, 0.04), darkWood);
    slat.position.set(i * 0.32, 0.48, 0.42);
    g.add(slat);
  }

  // Brass kickplate & trim strip
  const kick = new THREE.Mesh(new THREE.BoxGeometry(4.04, 0.1, 0.86), brass);
  kick.position.set(0, 0.05, 0);
  g.add(kick);

  // Marble countertop
  const top = new THREE.Mesh(new THREE.BoxGeometry(4.12, 0.08, 0.92), topMarble);
  top.position.set(0, 1.0, 0);
  g.add(top);

  // Brass reception bell
  const bellBase = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.09, 0.025, 10), black);
  bellBase.position.set(1.25, 1.055, 0.22);
  g.add(bellBase);
  const bellDome = new THREE.Mesh(
    new THREE.SphereGeometry(0.068, 10, 8, 0, Math.PI * 2, 0, Math.PI / 2),
    brass
  );
  bellDome.position.set(1.25, 1.06, 0.22);
  g.add(bellDome);

  // PC Monitor
  const pcGroup = new THREE.Group();
  pcGroup.position.set(0.0, 1.04, -0.05);

  const standBase = new THREE.Mesh(new THREE.BoxGeometry(0.26, 0.02, 0.2), black);
  standBase.position.set(0, 0.01, 0);
  pcGroup.add(standBase);
  const standNeck = new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.2, 0.04), black);
  standNeck.position.set(0, 0.11, 0.04);
  pcGroup.add(standNeck);
  const bezel = new THREE.Mesh(new THREE.BoxGeometry(0.68, 0.42, 0.04), black);
  bezel.position.set(0, 0.34, 0.01);
  pcGroup.add(bezel);

  // Unlit self-glowing screen via lightweight MeshBasicMaterial
  const screenMat = new THREE.MeshBasicMaterial({ map: tex.pcScreen });
  const screenFront = new THREE.Mesh(new THREE.PlaneGeometry(0.62, 0.36), screenMat);
  screenFront.position.set(0, 0.34, 0.032);
  pcGroup.add(screenFront);

  const screenBack = new THREE.Mesh(new THREE.PlaneGeometry(0.62, 0.36), screenMat);
  screenBack.position.set(0, 0.34, -0.012);
  screenBack.rotation.y = Math.PI;
  pcGroup.add(screenBack);

  // PC Tower
  const tower = new THREE.Mesh(new THREE.BoxGeometry(0.2, 0.42, 0.36), lambertMat(0x263040));
  tower.position.set(-0.56, 0.21, -0.02);
  pcGroup.add(tower);
  const led = new THREE.Mesh(
    new THREE.BoxGeometry(0.04, 0.015, 0.01),
    new THREE.MeshBasicMaterial({ color: 0x38bdf8 })
  );
  led.position.set(-0.56, 0.34, 0.165);
  pcGroup.add(led);

  // Keyboard & mouse
  const kb = new THREE.Mesh(new THREE.BoxGeometry(0.42, 0.02, 0.14), lambertMat(0x334155));
  kb.position.set(0.0, 0.01, -0.26);
  pcGroup.add(kb);
  const mouse = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.025, 0.1), black);
  mouse.position.set(0.32, 0.012, -0.26);
  pcGroup.add(mouse);

  // Invisible generous raycast target for PC
  const pcHitMesh = new THREE.Mesh(
    new THREE.BoxGeometry(1.15, 0.72, 0.75),
    new THREE.MeshBasicMaterial({ visible: false })
  );
  pcHitMesh.position.set(-0.1, 0.32, -0.05);
  pcHitMesh.userData = { targetType: 'pc', label: 'Buka PC' };
  pcGroup.add(pcHitMesh);

  g.add(pcGroup);

  // Office Chair behind counter
  const chair = buildChair(0x1e293b);
  chair.position.set(0.0, 0, -1.05);
  g.add(chair);

  return { group: g, pcHitMesh };
}

function lambertMat(color: number, extra?: THREE.MeshLambertMaterialParameters): THREE.MeshLambertMaterial {
  return new THREE.MeshLambertMaterial({ color, ...extra });
}

export function buildSofa(blobTex?: THREE.Texture): THREE.Group {
  const g = new THREE.Group();
  const fabric = fabricMat(false, 'slate');
  const cushion = fabricMat(false, 'sage');
  const legs = lambertCached('sofaLeg', 0x4b3320);
  const bevel = { bevelEnabled: true, bevelSize: 0.035, bevelThickness: 0.035, bevelSegments: 2, curveSegments: 10 };

  // Backrest: extruded rounded profile swept across the sofa width — a real
  // silhouette (slight recline, rounded top) instead of a bare box.
  const backProfile = new THREE.Shape();
  backProfile.moveTo(-0.10, 0.42);
  backProfile.lineTo(0.16, 0.46);
  backProfile.quadraticCurveTo(0.20, 0.74, 0.13, 1.02);
  backProfile.quadraticCurveTo(0.08, 1.10, -0.02, 1.08);
  backProfile.lineTo(-0.10, 0.42);
  const backGeo = new THREE.ExtrudeGeometry(backProfile, { depth: 2.1, ...bevel });
  backGeo.rotateY(Math.PI / 2); // extrude axis (z) -> x width
  backGeo.translate(-1.05, 0, 0); // center the sweep on x (extrusion runs 0..depth)
  const back = new THREE.Mesh(backGeo, fabric);
  back.position.set(0, 0, -0.30);
  g.add(back);

  // Arms: extruded arm silhouette (tall outer wall, rounded scroll top)
  const armProfile = new THREE.Shape();
  armProfile.moveTo(-0.30, 0.0);
  armProfile.lineTo(0.30, 0.0);
  armProfile.quadraticCurveTo(0.34, 0.30, 0.30, 0.52);
  armProfile.quadraticCurveTo(0.24, 0.70, 0.02, 0.68);
  armProfile.quadraticCurveTo(-0.16, 0.66, -0.20, 0.50);
  armProfile.lineTo(-0.30, 0.0);
  const armGeo = new THREE.ExtrudeGeometry(armProfile, { depth: 0.26, ...bevel });
  armGeo.translate(-0.13, 0, 0); // center arm sweep
  [-1.06, 0.80].forEach((ax) => {
    const arm = new THREE.Mesh(armGeo, fabric);
    arm.position.set(ax, 0.02, -0.46);
    g.add(arm);
  });

  // Seat platform + three cushions + accent pillows
  const base = new THREE.Mesh(new RoundedBoxGeometry(2.3, 0.3, 0.9, 2, 0.05), fabric);
  base.position.set(0, 0.30, 0);
  g.add(base);
  for (let i = -1; i <= 1; i++) {
    const seat = new THREE.Mesh(new RoundedBoxGeometry(0.64, 0.15, 0.66, 2, 0.05), cushion);
    seat.position.set(i * 0.68, 0.5, 0.07);
    g.add(seat);
  }
  const pillowGeo = new RoundedBoxGeometry(0.32, 0.3, 0.1, 2, 0.04);
  const p1 = new THREE.Mesh(pillowGeo, fabricMat(false, 'sageDeep'));
  p1.position.set(-0.74, 0.72, -0.16);
  p1.rotation.set(-0.24, 0, 0.22);
  g.add(p1);
  const p2 = new THREE.Mesh(pillowGeo, fabricMat(false, 'cream'));
  p2.position.set(0.74, 0.72, -0.16);
  p2.rotation.set(-0.24, 0, -0.22);
  g.add(p2);

  [[-1.0, -0.34], [1.0, -0.34], [-1.0, 0.34], [1.0, 0.34]].forEach(([lx, lz]) => {
    const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.025, 0.14, 6), legs);
    leg.position.set(lx, 0.07, lz);
    g.add(leg);
  });

  if (blobTex) {
    g.add(createContactShadow(0.95, blobTex, 1.55, 0.72));
  }
  mergePropMeshes(g, 'static_sofa');
  return g;
}

export function buildArmchair(blobTex?: THREE.Texture): THREE.Group {
  const g = new THREE.Group();
  const fabric = fabricMat(false, 'sage');
  const legs = lambertCached('sofaLeg', 0x4b3320);
  const bevel = { bevelEnabled: true, bevelSize: 0.03, bevelThickness: 0.03, bevelSegments: 2, curveSegments: 10 };

  const backProfile = new THREE.Shape();
  backProfile.moveTo(-0.09, 0.38);
  backProfile.lineTo(0.14, 0.42);
  backProfile.quadraticCurveTo(0.18, 0.66, 0.12, 0.92);
  backProfile.quadraticCurveTo(0.07, 1.0, -0.02, 0.98);
  backProfile.lineTo(-0.09, 0.38);
  const backGeo = new THREE.ExtrudeGeometry(backProfile, { depth: 0.62, ...bevel });
  backGeo.rotateY(Math.PI / 2);
  backGeo.translate(-0.31, 0, 0);
  const back = new THREE.Mesh(backGeo, fabric);
  back.position.set(0, 0, -0.26);
  g.add(back);

  const armProfile = new THREE.Shape();
  armProfile.moveTo(-0.26, 0.0);
  armProfile.lineTo(0.26, 0.0);
  armProfile.quadraticCurveTo(0.30, 0.26, 0.26, 0.46);
  armProfile.quadraticCurveTo(0.20, 0.60, 0.02, 0.58);
  armProfile.quadraticCurveTo(-0.14, 0.56, -0.17, 0.42);
  armProfile.lineTo(-0.26, 0.0);
  const armGeo = new THREE.ExtrudeGeometry(armProfile, { depth: 0.24, ...bevel });
  armGeo.translate(-0.12, 0, 0);
  [-0.30, 0.06].forEach((ax) => {
    const arm = new THREE.Mesh(armGeo, fabric);
    arm.position.set(ax, 0.02, -0.40);
    g.add(arm);
  });

  const base = new THREE.Mesh(new RoundedBoxGeometry(0.8, 0.28, 0.8, 2, 0.05), fabric);
  base.position.set(0, 0.29, 0);
  g.add(base);
  const seat = new THREE.Mesh(new RoundedBoxGeometry(0.56, 0.14, 0.6, 2, 0.05), fabricMat(false, 'cream'));
  seat.position.set(0, 0.48, 0.06);
  g.add(seat);

  [[-0.3, -0.28], [0.3, -0.28], [-0.3, 0.28], [0.3, 0.28]].forEach(([lx, lz]) => {
    const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.02, 0.14, 6), legs);
    leg.position.set(lx, 0.07, lz);
    g.add(leg);
  });
  if (blobTex) {
    g.add(createContactShadow(0.68, blobTex));
  }
  mergePropMeshes(g, 'static_armchair');
  return g;
}

export function buildCoffeeTable(blobTex?: THREE.Texture): THREE.Group {
  const g = new THREE.Group();
  const top = new THREE.Mesh(new THREE.BoxGeometry(1.35, 0.06, 0.72), lambertMat(0x7c5333));
  top.position.set(0, 0.42, 0);
  g.add(top);
  const shelf = new THREE.Mesh(new THREE.BoxGeometry(1.18, 0.04, 0.56), lambertMat(0x5b3b24));
  shelf.position.set(0, 0.16, 0);
  g.add(shelf);
  const legMat = lambertMat(0x27272a);
  [[-0.6, -0.3], [0.6, -0.3], [-0.6, 0.3], [0.6, 0.3]].forEach(([lx, lz]) => {
    const leg = new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.42, 0.05), legMat);
    leg.position.set(lx, 0.21, lz);
    g.add(leg);
  });
  const vase = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.08, 0.16, 8), lambertMat(0xf4efe6));
  vase.position.set(0.2, 0.53, 0);
  g.add(vase);
  if (blobTex) {
    g.add(createContactShadow(0.65, blobTex, 1.35, 0.8));
  }
  return g;
}

export function buildChair(seatColor = 0x7a5436): THREE.Group {
  const g = new THREE.Group();
  const legMat = lambertMat(0x2f2924);
  const seatMat = lambertMat(seatColor);
  const seat = new THREE.Mesh(new THREE.BoxGeometry(0.46, 0.06, 0.44), seatMat);
  seat.position.set(0, 0.46, 0);
  g.add(seat);
  const back = new THREE.Mesh(new THREE.BoxGeometry(0.46, 0.44, 0.05), seatMat);
  back.position.set(0, 0.7, -0.2);
  g.add(back);
  [[-0.19, -0.18], [0.19, -0.18], [-0.19, 0.18], [0.19, 0.18]].forEach(([lx, lz]) => {
    const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.022, 0.018, 0.46, 6), legMat);
    leg.position.set(lx, 0.23, lz);
    g.add(leg);
  });
  return g;
}

export function buildPlant(scale = 1, blobTex?: THREE.Texture): THREE.Group {
  const g = new THREE.Group();
  const pot = new THREE.Mesh(cylGeo(0.26, 0.19, 0.46, 8), lambertCached('plantPot', 0xd6c7b2));
  pot.position.set(0, 0.23, 0);
  g.add(pot);
  const soil = new THREE.Mesh(cylGeo(0.23, 0.23, 0.04, 8), lambertCached('plantSoil', 0x4a3828));
  soil.position.set(0, 0.45, 0);
  g.add(soil);
  const stem = new THREE.Mesh(cylGeo(0.03, 0.04, 0.72, 6), lambertCached('plantStem', 0x5c4028));
  stem.position.set(0, 0.78, 0);
  g.add(stem);
  const leafMat1 = lambertCached('leaf1', 0x2f6b47);
  const leafMat2 = lambertCached('leaf2', 0x3f8257);
  for (let i = 0; i < 7; i++) {
    const a = (i / 7) * Math.PI * 2;
    const h = 0.72 + (i % 3) * 0.24;
    const r = 0.18 + (i % 2) * 0.11;
    const leaf = new THREE.Mesh(cachedGeo('plantLeafA', () => new THREE.DodecahedronGeometry(0.18, 0)), i % 2 === 0 ? leafMat1 : leafMat2);
    leaf.position.set(Math.cos(a) * r, h, Math.sin(a) * r);
    leaf.scale.set(1.2, 0.55, 0.9);
    leaf.rotation.y = -a;
    g.add(leaf);
  }
  if (blobTex) {
    g.add(createContactShadow(0.45, blobTex));
  }
  g.scale.setScalar(scale);
  return g;
}

export function buildAircond(working: boolean): THREE.Group {
  const g = new THREE.Group();
  const bodyMat = working ? lambertCached('acBodyOn', 0xf8fafc) : lambertCached('acBodyOff', 0x9b9b94);
  // Rounded wall unit body with side air intakes
  const body = new THREE.Mesh(new RoundedBoxGeometry(0.96, 0.28, 0.22, 2, 0.035), bodyMat);
  g.add(body);
  // Front grille inset
  const grille = new THREE.Mesh(
    boxGeo(0.86, 0.16, 0.02),
    working ? lambertCached('acGrilleOn', 0xeef2f5) : lambertCached('acGrilleOff', 0x8a8a84)
  );
  grille.position.set(0, 0.045, 0.105);
  g.add(grille);
  // Louver fins (bent when broken)
  const finMat = working ? lambertCached('acFinOn', 0xdde5ea) : lambertCached('acFinOff', 0x7c7c76);
  for (let i = 0; i < 3; i++) {
    const fin = new THREE.Mesh(boxGeo(0.8, 0.012, 0.05), finMat);
    fin.position.set(0, -0.045 - i * 0.033, 0.1);
    fin.rotation.x = working ? -0.35 : -0.75 - i * 0.12;
    g.add(fin);
  }
  // LED emissive status: bright green when active, dull dark when broken
  const led = new THREE.Mesh(
    boxGeo(0.08, 0.02, 0.015),
    basicColorMat(working ? 'acLedOn' : 'acLedOff', working ? 0x10b981 : 0x57534e)
  );
  led.position.set(0.36, 0.075, 0.115);
  g.add(led);
  return g;
}

// Section 3.1 & 15: Emissive ceiling light + soft glow halo (no real-time PointLight!)
export function buildCeilingLight(hasBulb: boolean, broken: boolean, lampGlowTex?: THREE.Texture): THREE.Group {
  const g = new THREE.Group();
  // Ceiling rose mount
  const rose = new THREE.Mesh(cylGeo(0.085, 0.1, 0.035, 12), lambertCached('roseMat', 0xe8e2d6));
  rose.position.y = 0.015;
  g.add(rose);
  const ring = new THREE.Mesh(cylGeo(0.22, 0.24, 0.06, 10), lambertCached('ringMat', 0xd4d4d8));
  ring.position.y = -0.03;
  g.add(ring);

  if (hasBulb) {
    const bulbMat = broken
      ? lambertCached('bulbBroken', 0x52525b)
      : basicColorMat('bulbLit', 0xfff8dc);
    const dome = new THREE.Mesh(sphPart(0.16, Math.PI / 2, 10, 8), bulbMat);
    dome.rotation.x = Math.PI;
    if (broken) {
      // Broken fixture dangles from a bent wire instead of sitting neatly
      dome.position.set(0.09, -0.14, 0);
      dome.rotation.z = 0.5;
      const wire = new THREE.Mesh(cylGeo(0.006, 0.006, 0.12, 5), lambertCached('bulbWire', 0x27272a));
      wire.position.set(0.045, -0.07, 0);
      wire.rotation.z = 0.45;
      g.add(wire);
    } else {
      dome.position.y = -0.06;
    }
    g.add(dome);

    if (!broken && lampGlowTex) {
      const halo = new THREE.Mesh(
        planeGeo(1.75, 1.75),
        basicTexMat('lampHalo', lampGlowTex, { transparent: true, opacity: 0.55, depthWrite: false })
      );
      halo.rotation.x = Math.PI / 2;
      halo.position.y = -0.07;
      g.add(halo);
    }
  } else {
    // Empty bare socket for Bilik 4 & 6
    const socket = new THREE.Mesh(cylGeo(0.06, 0.05, 0.09, 8), lambertCached('socketMat', 0x27272a));
    socket.position.y = -0.09;
    g.add(socket);
  }
  return g;
}

export function buildDeliveryBox(box: DeliveryBox, tex: TextureBundle): THREE.Group {
  const g = new THREE.Group();
  const dims: Record<BoxSize, [number, number, number]> = {
    small: [0.46, 0.36, 0.46],
    medium: [0.76, 0.58, 0.64],
    large: [1.12, 0.72, 0.86],
  };
  const [w, h, d] = dims[box.boxSize];
  const mat = lambertCached('cardboardBox', 0xffffff, { map: tex.cardboard });
  const mesh = new THREE.Mesh(boxGeo(w, h, d), mat);
  mesh.position.y = h / 2;
  g.add(mesh);

  // Tape cross on the top face
  const tape = new THREE.Mesh(boxGeo(w + 0.01, 0.015, 0.08), lambertCached('tapeMat', 0xe5cfa0));
  tape.position.y = h + 0.004;
  g.add(tape);
  const tape2 = new THREE.Mesh(boxGeo(0.08, 0.015, d + 0.01), lambertCached('tapeMat', 0xe5cfa0));
  tape2.position.y = h + 0.004;
  g.add(tape2);

  g.add(createContactShadow(Math.max(w, d) * 0.65, tex.blobShadow));
  return g;
}

export function buildTrashBin(blobTex?: THREE.Texture): THREE.Group {
  const g = new THREE.Group();
  const body = new THREE.Mesh(new THREE.CylinderGeometry(0.28, 0.24, 0.72, 10), lambertMat(0x334155));
  body.position.y = 0.36;
  g.add(body);
  const rim = new THREE.Mesh(new THREE.TorusGeometry(0.27, 0.03, 6, 12), lambertMat(0x0f172a));
  rim.rotation.x = Math.PI / 2;
  rim.position.y = 0.72;
  g.add(rim);
  if (blobTex) g.add(createContactShadow(0.4, blobTex));
  return g;
}

// ============================================================================
// Guest entity (F-01) — stylised capsule visitor for check-in / check-out walks
// ============================================================================

const GUEST_PALETTE = [0x52646b, 0x6b5b52, 0x4a6b5a, 0x72564a, 0x556075, 0x6d5a70];

export function buildGuest(seed: number): THREE.Group {
  const g = new THREE.Group();
  const outfit = lambertCached(`guestOutfit${seed % GUEST_PALETTE.length}`, GUEST_PALETTE[seed % GUEST_PALETTE.length]);
  const accent = lambertCached('guestAccent', 0xd4a656);
  const skin = lambertCached('guestSkin', 0xe8c4a0);
  const hairMat = lambertCached(seed % 2 === 0 ? 'guestHairA' : 'guestHairB', seed % 2 === 0 ? 0x2c2320 : 0x3d2b20);

  // Body capsule + skirt taper
  const body = new THREE.Mesh(capGeo(0.17, 0.5), outfit);
  body.position.y = 0.62;
  g.add(body);
  const hem = new THREE.Mesh(cylGeo(0.2, 0.24, 0.22, 12), outfit);
  hem.position.y = 0.24;
  g.add(hem);
  // Brass scarf detail
  const scarf = new THREE.Mesh(torusGeo(0.13, 0.03), accent);
  scarf.rotation.x = Math.PI / 2;
  scarf.position.y = 0.96;
  g.add(scarf);
  // Head + hair cap
  const head = new THREE.Mesh(sphGeo(0.115, 12, 10), skin);
  head.position.y = 1.18;
  g.add(head);
  const hair = new THREE.Mesh(sphPart(0.118, Math.PI / 2.2, 12, 8), hairMat);
  hair.position.y = 1.19;
  g.add(hair);
  // Simple arms
  const armGeo = capGeo(0.05, 0.3);
  const armL = new THREE.Mesh(armGeo, outfit);
  armL.position.set(-0.21, 0.72, 0);
  armL.rotation.z = 0.14;
  g.add(armL);
  const armR = new THREE.Mesh(armGeo, outfit);
  armR.position.set(0.21, 0.72, 0);
  armR.rotation.z = -0.14;
  g.add(armR);
  return g;
}

// ============================================================================
// Room prop builders — ONE high-quality parametrised builder per kind, used for
// every room (kills the old Bilik-1-only fidelity cliff, audit B3/E4). Broken
// states get legible silhouettes (audit D4): tilted frames, slid mattresses,
// detached legs, leaning lids, shattered shower glass.
// NOTE: never rotate/scale the returned root group — the engine overwrites the
// root transform from prop.rotX/rotY/rotZ; deformations go on inner groups.
// ============================================================================

interface PropLike {
  broken: boolean;
  dirty: boolean;
  unmade?: boolean;
  freshLinen?: boolean;
}

function buildBedInto(g: THREE.Group, m: Mats, prop: PropLike, tex: TextureBundle, w: number, len: number): void {
  const broken = prop.broken;
  const dirty = prop.dirty || !!prop.unmade;
  g.add(createContactShadow(w * 0.62 + 0.12, tex.blobShadow, 1.02, 1.15));

  const f = new THREE.Group();
  g.add(f);
  if (broken) f.rotation.z = 0.04; // bed frame slumps on a snapped leg

  // Turned legs (one snaps off and lies on the floor when broken)
  const legPos: Array<[number, number]> = [
    [-w / 2 + 0.12, -len / 2 + 0.12],
    [w / 2 - 0.12, -len / 2 + 0.12],
    [-w / 2 + 0.12, len / 2 - 0.12],
    [w / 2 - 0.12, len / 2 - 0.12],
  ];
  legPos.forEach(([lx, lz], i) => {
    if (broken && i === 2) return;
    addTurnedLeg(f, m, 0.16, 0.055, lx, lz);
  });
  if (broken) {
    addCyl(g, m.oakDark, 0.03, 0.05, 0.17, 8, -w / 2 - 0.16, 0.05, len / 2 - 0.25, 0, 0.3, Math.PI / 2);
  }

  // Side rails
  addRBox(f, m.oak, 0.055, 0.14, len - 0.26, 0.015, -(w / 2 - 0.03), 0.3, 0);
  addRBox(f, m.oak, 0.055, 0.14, len - 0.26, 0.015, w / 2 - 0.03, 0.3, 0);

  // Headboard: cap rail + vertical battens + upholstered pad
  const hz = -len / 2 + 0.05;
  addRBox(f, m.oak, w + 0.06, 0.05, 0.07, 0.015, 0, 1.16, hz);
  addRBox(f, m.oak, w + 0.02, 0.1, 0.06, 0.015, 0, 0.27, hz);
  const battenCount = w > 1.3 ? 6 : 4;
  for (let i = 0; i < battenCount; i++) {
    const bx = -w / 2 + 0.1 + (i * (w - 0.2)) / (battenCount - 1);
    addRBox(f, m.oak, 0.11, 0.82, 0.055, 0.012, bx, 0.74, hz);
  }
  addRBox(f, m.cream, w - 0.18, 0.5, 0.045, 0.015, 0, 0.72, hz + 0.045);

  // Footboard bench rail
  const fz = len / 2 - 0.05;
  addRBox(f, m.oak, w, 0.1, 0.06, 0.015, 0, 0.3, fz);
  addRBox(f, m.oak, w + 0.04, 0.045, 0.09, 0.012, 0, 0.37, fz);

  // Slat deck shadow gap under mattress
  addRBox(f, m.charcoal, w - 0.12, 0.045, len - 0.18, 0.008, 0, 0.395, 0.02);

  // Mattress + fitted sheet
  const mattress = addRBox(f, m.linen, w - 0.1, 0.24, len - 0.14, 0.07, 0, 0.52, 0.02);
  if (broken) {
    mattress.position.x += 0.17;
    mattress.rotation.z = 0.07;
    // Exposed slats poke up where the mattress slid off
    addBox(f, m.oakLight, 0.04, 0.3, 0.05, -w / 2 + 0.2, 0.48, 0.5, 0, 0, 0.4);
    addBox(f, m.oakLight, 0.04, 0.3, 0.05, -w / 2 + 0.2, 0.48, 0.9, 0, 0, 0.35);
  }

  // Duvet: top slab + head fold-back + side/foot drapes + foot runner
  const duvetMat = dirty ? m.soiled : prop.freshLinen ? m.sage : m.sageDeep;
  const duvetTop = addRBox(f, duvetMat, w + 0.05, 0.075, 1.16, 0.03, 0, 0.655, 0.32);
  if (broken || prop.unmade) {
    duvetTop.rotation.y = 0.16;
    duvetTop.position.x += 0.06;
    duvetTop.rotation.z = 0.03;
  }
  addRBox(f, m.cotton, w + 0.04, 0.055, 0.32, 0.02, 0, 0.682, -0.22); // fold-back
  const flapGeo = rboxGeo(0.065, 0.34, 1.12, 0.025);
  const flapL = addMesh(f, flapGeo, duvetMat, -(w / 2 + 0.015), 0.5, 0.32, 0, 0, 0.11);
  const flapR = addMesh(f, flapGeo, duvetMat, w / 2 + 0.015, 0.5, 0.32, 0, 0, -0.11);
  if (broken || prop.unmade) {
    flapL.rotation.z = 0.3;
    flapR.rotation.z = -0.05;
  }
  addRBox(f, duvetMat, w + 0.04, 0.3, 0.065, 0.02, 0, 0.5, len / 2 - 0.015, 0.1);
  // Hotel foot runner (cream)
  addRBox(f, m.cream, w + 0.09, 0.045, 0.3, 0.02, 0, 0.66, 0.72);

  // Pillows (+ accent cushion when freshly made up)
  const pillowGeo = rboxGeo(0.58, 0.17, 0.4, 0.06);
  const pillowCount = w > 1.3 ? 2 : 1;
  for (let i = 0; i < pillowCount; i++) {
    const px = pillowCount === 2 ? (i === 0 ? -0.36 : 0.36) : 0;
    if (broken && i === 0) {
      // One pillow thrown on the floor
      const fallen = addMesh(g, pillowGeo, dirty ? m.soiled : m.cotton, w / 2 + 0.45, 0.12, 0.4, 0, 0.7, 0.2);
      fallen.rotation.z = 0.1;
      continue;
    }
    const pillow = addMesh(f, pillowGeo, dirty ? m.soiled : m.cotton, px, 0.66, -0.58, 0.14, 0, prop.unmade ? 0.18 * (i === 0 ? 1 : -1) : 0);
    pillow.rotation.z = prop.unmade ? 0.16 : 0;
  }
  if (prop.freshLinen && !broken) {
    addRBox(f, m.sage, 0.42, 0.22, 0.13, 0.05, pillowCount === 2 ? 0.36 : 0.2, 0.72, -0.66, -0.45);
  }
}

function buildBunkInto(g: THREE.Group, m: Mats, prop: PropLike, tex: TextureBundle): void {
  g.add(createContactShadow(0.98, tex.blobShadow, 0.72, 1.15));
  const w = 1.05;
  const len = 1.98;
  const postGeo = rboxGeo(0.07, 1.78, 0.07, 0.012);
  [[-w / 2, -len / 2], [w / 2, -len / 2], [-w / 2, len / 2], [w / 2, len / 2]].forEach(([px, pz]) => {
    addMesh(g, postGeo, m.iron, px, 0.89, pz);
  });
  // Ladder
  addBox(g, m.iron, 0.04, 1.5, 0.04, w / 2 + 0.06, 0.75, len / 2 - 0.1, 0.15);
  addBox(g, m.iron, 0.04, 1.5, 0.04, w / 2 + 0.06, 0.75, len / 2 - 0.34, 0.15);
  [0.38, 1.24].forEach((by) => {
    addRBox(g, m.iron, w, 0.07, len, 0.01, 0, by, 0);
    const mattressMat = prop.dirty || prop.unmade ? m.soiled : m.linen;
    addRBox(g, mattressMat, w - 0.08, 0.15, len - 0.08, 0.045, 0, by + 0.12, 0);
    const duvetMat = prop.dirty ? m.soiled : m.sageDeep;
    addRBox(g, duvetMat, w - 0.06, 0.05, len * 0.55, 0.02, 0, by + 0.21, len * 0.18);
  });
}

function buildDeskInto(g: THREE.Group, m: Mats, prop: PropLike, tex: TextureBundle): void {
  g.add(createContactShadow(0.72, tex.blobShadow, 1.16, 0.68));
  const f = new THREE.Group();
  g.add(f);
  if (prop.broken) f.rotation.z = 0.015;

  addRBox(f, m.oak, 1.26, 0.05, 0.64, 0.015, 0, 0.75, 0);
  addBox(f, m.oak, 1.06, 0.07, 0.025, 0, 0.69, 0.27); // front apron
  addBox(f, m.oakDark, 1.06, 0.3, 0.02, 0, 0.56, -0.28); // modesty panel
  const legPos: Array<[number, number]> = [[-0.56, -0.24], [0.56, -0.24], [-0.56, 0.24], [0.56, 0.24]];
  legPos.forEach(([lx, lz], i) => {
    if (prop.broken && i === 1) {
      // Snapped leg lying beside the desk
      addCyl(g, m.oakDark, 0.02, 0.03, 0.5, 8, 0.86, 0.025, 0.1, 0, 0.5, Math.PI / 2);
      return;
    }
    addTurnedLeg(f, m, 0.72, 0.03, lx, lz);
  });

  // Drawer pedestal with two drawer fronts + brass bar pulls
  addRBox(f, m.oak, 0.36, 0.52, 0.56, 0.015, 0.36, 0.48, 0);
  const pullGeo = boxGeo(0.1, 0.022, 0.022);
  [0.58, 0.36].forEach((dy, i) => {
    const pulled = prop.broken && i === 1;
    const front = addRBox(f, m.oakLight, 0.32, 0.19, 0.02, 0.006, 0.36, dy, pulled ? 0.31 : 0.285, pulled ? 0.12 : 0);
    if (pulled) front.rotation.y = 0.08;
    addMesh(f, pullGeo, m.brass, 0.36, dy, pulled ? 0.325 : 0.3);
  });
}

function buildChairInto(g: THREE.Group, m: Mats, prop: PropLike, tex: TextureBundle): void {
  g.add(createContactShadow(0.38, tex.blobShadow));
  const f = new THREE.Group();
  g.add(f);
  if (prop.broken) {
    f.rotation.z = 0.26;
    f.rotation.x = 0.05;
    // Broken leg lying on the floor
    addCyl(g, m.oakDark, 0.02, 0.026, 0.4, 8, 0.4, 0.025, 0.18, 0, 0.7, Math.PI / 2);
  }
  addRBox(f, m.oak, 0.46, 0.05, 0.44, 0.012, 0, 0.46, 0);
  addRBox(f, prop.dirty ? m.soiled : m.sage, 0.42, 0.035, 0.4, 0.012, 0, 0.497, 0);
  // Backrest: uprights + curved top rail + mid slat
  const upGeo = rboxGeo(0.032, 0.42, 0.032, 0.008);
  addMesh(f, upGeo, m.oakDark, -0.19, 0.66, -0.185, -0.08);
  addMesh(f, upGeo, m.oakDark, 0.19, 0.66, -0.185, -0.08);
  addRBox(f, m.oak, 0.44, 0.09, 0.042, 0.015, 0, 0.86, -0.21, -0.08);
  addRBox(f, m.oakLight, 0.36, 0.07, 0.022, 0.008, 0, 0.68, -0.195, -0.08);
  // Side stretchers
  addBox(f, m.oakDark, 0.026, 0.026, 0.36, -0.19, 0.16, 0);
  addBox(f, m.oakDark, 0.026, 0.026, 0.36, 0.19, 0.16, 0);
  if (!prop.broken) {
    addTurnedLeg(f, m, 0.44, 0.026, -0.18, -0.17);
    addTurnedLeg(f, m, 0.44, 0.026, 0.18, -0.17);
    addTurnedLeg(f, m, 0.44, 0.026, -0.18, 0.17);
    addTurnedLeg(f, m, 0.44, 0.026, 0.18, 0.17);
  } else {
    legPos3(f, m);
  }
}

function legPos3(f: THREE.Group, m: Mats): void {
  addTurnedLeg(f, m, 0.44, 0.026, -0.18, -0.17);
  addTurnedLeg(f, m, 0.44, 0.026, 0.18, -0.17);
  addTurnedLeg(f, m, 0.44, 0.026, -0.18, 0.17);
}

function buildBedsideInto(g: THREE.Group, m: Mats, prop: PropLike, tex: TextureBundle): void {
  g.add(createContactShadow(0.38, tex.blobShadow));
  addTurnedLeg(g, m, 0.15, 0.022, -0.18, -0.16);
  addTurnedLeg(g, m, 0.15, 0.022, 0.18, -0.16);
  addTurnedLeg(g, m, 0.15, 0.022, -0.18, 0.16);
  addTurnedLeg(g, m, 0.15, 0.022, 0.18, 0.16);
  addRBox(g, m.oak, 0.48, 0.36, 0.42, 0.015, 0, 0.33, 0);
  // Drawer front + brass cup pull
  addRBox(g, m.oakLight, 0.4, 0.14, 0.02, 0.006, 0, 0.42, 0.215);
  addRBox(g, m.brass, 0.1, 0.03, 0.02, 0.008, 0, 0.42, 0.228);
  // Open niche below (dark inset)
  addRBox(g, m.charcoal, 0.4, 0.12, 0.02, 0.004, 0, 0.22, 0.214);
  // Top slab overhang
  addRBox(g, m.oak, 0.52, 0.03, 0.46, 0.01, 0, 0.52, 0);
  if (prop.broken) {
    // Drawer front popped out and lying on the floor
    addRBox(g, m.oakLight, 0.36, 0.12, 0.018, 0.006, 0.3, 0.05, 0.32, 0, 0, 0.35);
  }
}

function buildTableLampInto(g: THREE.Group, m: Mats, prop: PropLike): void {
  const basePts: number[][] = [
    [0.0, 0.0],
    [0.11, 0.0],
    [0.105, 0.025],
    [0.065, 0.055],
    [0.088, 0.125],
    [0.052, 0.19],
    [0.022, 0.22],
    [0.018, 0.28],
  ];
  addMesh(g, latheGeo('lampBase', basePts), m.stone, 0, 0, 0);
  addCyl(g, m.brass, 0.026, 0.028, 0.03, 14, 0, 0.225, 0);
  const shadeMat = cachedMat(
    `lampShade|${prop.broken}`,
    () =>
      prop.broken
        ? new THREE.MeshLambertMaterial({ color: 0x78716c, side: THREE.DoubleSide })
        : new THREE.MeshStandardMaterial({
            color: 0xfff3d6,
            emissive: 0xffc978,
            emissiveIntensity: 0.72,
            roughness: 0.85,
            side: THREE.DoubleSide,
          })
  );
  const shadePts: number[][] = [
    [0.165, 0.24],
    [0.155, 0.31],
    [0.132, 0.39],
    [0.105, 0.45],
  ];
  const shade = addMesh(g, latheGeo('lampShade', shadePts), shadeMat, 0, 0, 0);
  if (prop.broken) shade.rotation.z = 0.22;
}

function buildWardrobeInto(g: THREE.Group, m: Mats, prop: PropLike, tex: TextureBundle): void {
  g.add(createContactShadow(0.7, tex.blobShadow, 1.0, 0.65));
  const f = new THREE.Group();
  g.add(f);
  addRBox(f, m.oak, 1.1, 0.08, 0.5, 0.01, 0, 0.04, 0); // plinth
  addRBox(f, m.oak, 1.15, 1.78, 0.56, 0.02, 0, 1.0, 0); // body
  addRBox(f, m.oak, 1.19, 0.07, 0.6, 0.015, 0, 1.93, 0); // cornice
  // Double door fronts + seam + vertical brass bars
  addRBox(f, m.oakLight, 0.5, 1.66, 0.025, 0.01, -0.27, 1.0, 0.295);
  addRBox(f, m.oakLight, 0.5, 1.66, 0.025, 0.01, 0.27, 1.0, 0.295);
  addBox(f, m.charcoal, 0.016, 1.62, 0.012, 0, 1.0, 0.31);
  addBox(f, m.brass, 0.02, 0.26, 0.022, -0.055, 1.05, 0.312);
  addBox(f, m.brass, 0.02, 0.26, 0.022, 0.055, 1.05, 0.312);
  if (prop.broken) {
    // Right door hangs ajar
    addRBox(f, m.oakLight, 0.46, 1.6, 0.02, 0.01, 0.52, 1.0, 0.44, 0, -0.55, 0);
    addRBox(f, m.charcoal, 0.44, 1.56, 0.015, 0.008, 0.27, 1.0, 0.286); // dark interior
  }
}

function buildShelfInto(g: THREE.Group, m: Mats, prop: PropLike, tex: TextureBundle): void {
  g.add(createContactShadow(0.55, tex.blobShadow, 1.0, 0.55));
  const postGeo = rboxGeo(0.04, 1.55, 0.04, 0.008);
  [[-0.42, -0.15], [0.42, -0.15], [-0.42, 0.15], [0.42, 0.15]].forEach(([px, pz]) => {
    addMesh(g, postGeo, m.iron, px, 0.775, pz);
  });
  addBox(g, m.iron, 0.84, 0.03, 0.02, 0, 0.3, -0.15); // back rails
  addBox(g, m.iron, 0.84, 0.03, 0.02, 0, 1.2, -0.15);
  [0.2, 0.65, 1.1, 1.5].forEach((sy, i) => {
    addRBox(g, m.oak, 0.88, 0.035, 0.34, 0.008, 0, sy, 0);
    if (!prop.broken && i === 1) {
      // Folded towel on the shelf for warmth
      addRBox(g, m.cotton, 0.3, 0.06, 0.22, 0.02, -0.2, sy + 0.05, 0);
    }
  });
}

function buildSinkInto(g: THREE.Group, m: Mats, prop: PropLike, tex: TextureBundle): void {  g.add(createContactShadow(0.5, tex.blobShadow, 1.0, 0.85));
  const f = new THREE.Group();
  g.add(f);
  // Oak vanity with door + knob
  addRBox(f, m.oak, 0.68, 0.7, 0.44, 0.015, 0, 0.36, 0);
  addRBox(f, m.oakLight, 0.58, 0.54, 0.02, 0.008, 0, 0.36, 0.225);
  addSph(f, m.brass, 0.016, 0.2, 0.4, 0.235);
  // Stone counter + undermount basin
  addRBox(f, m.stone, 0.74, 0.05, 0.52, 0.012, 0, 0.735, 0.02);
  addCyl(f, m.ceramic, 0.17, 0.145, 0.13, 16, 0, 0.79, 0.02);
  addCyl(f, m.slate, 0.125, 0.125, 0.015, 16, 0, 0.852, 0.02);
  // Mixer faucet: base + column + L spout + two levers
  const fx = 0;
  const fz = -0.17;
  addCyl(f, m.chrome, 0.034, 0.034, 0.02, 12, fx, 0.765, fz);
  const column = addCyl(f, m.chrome, 0.016, 0.02, 0.19, 10, fx, 0.86, fz);
  if (prop.broken) column.rotation.z = 0.5; // drooped tap
  addCyl(f, m.chrome, 0.013, 0.013, 0.1, 8, fx, 0.945, fz + 0.05, Math.PI / 2);
  addCyl(f, m.chrome, 0.011, 0.011, 0.05, 8, fx, 0.915, fz + 0.098);
  addCyl(f, m.chrome, 0.018, 0.018, 0.03, 8, fx - 0.09, 0.9, fz, 0, 0, 0.4);
  addCyl(f, m.chrome, 0.018, 0.018, 0.03, 8, fx + 0.09, 0.9, fz, 0, 0, -0.4);
  if (prop.broken) {
    // Grime decal on the counter + a scummy puddle on the floor
    const stain = new THREE.Mesh(
      planeGeo(0.34, 0.3),
      basicTexMat('sinkStain', tex.dirtDecal, { transparent: true, opacity: 0.55, depthWrite: false })
    );
    stain.rotation.x = -Math.PI / 2;
    stain.position.set(0.05, 0.762, 0.05);
    g.add(stain);
  }
}

function buildToiletInto(g: THREE.Group, m: Mats, prop: PropLike, tex: TextureBundle): void {
  g.add(createContactShadow(0.42, tex.blobShadow, 1.0, 1.15));
  const bowlPts: number[][] = [
    [0.0, 0.0],
    [0.13, 0.0],
    [0.175, 0.06],
    [0.19, 0.16],
    [0.18, 0.28],
    [0.15, 0.36],
    [0.155, 0.38],
  ];
  addMesh(g, latheGeo('toiletBowl', bowlPts), m.ceramic, 0, 0, 0.08);
  addRBox(g, m.ceramic, 0.3, 0.08, 0.36, 0.02, 0, 0.04, 0.08); // shroud
  // Seat + lid
  const seat = addMesh(g, torusGeo(0.145, 0.032), m.ceramic, 0, 0.4, 0.1, Math.PI / 2);
  seat.scale.set(1, 1, 0.4);
  if (prop.broken) seat.rotation.x = Math.PI / 2 + 1.15; // seat knocked upright
  if (!prop.broken) {
    addCyl(g, m.ceramic, 0.145, 0.145, 0.018, 16, 0, 0.43, 0.1);
  } else {
    // Tank lid leaning against the wall beside
    const fallenLid = addCyl(g, m.ceramic, 0.16, 0.16, 0.02, 16, 0.36, 0.16, -0.16, 0, 0, Math.PI / 2);
    fallenLid.rotation.z = 0.18;
  }
  // Tank + lid + chrome push button
  addRBox(g, m.ceramic, 0.42, 0.42, 0.16, 0.02, 0, 0.56, -0.2);
  addRBox(g, m.ceramic, 0.45, 0.03, 0.19, 0.01, 0, 0.785, -0.2);
  addCyl(g, m.chrome, 0.022, 0.022, 0.014, 10, 0, 0.81, -0.2);
}

function buildShowerInto(g: THREE.Group, m: Mats, prop: PropLike, tex: TextureBundle): void {
  g.add(createContactShadow(0.6, tex.blobShadow, 1.05, 1.05));
  addRBox(g, m.ceramic, 0.88, 0.09, 0.88, 0.02, 0, 0.045, 0);
  addCyl(g, m.charcoal, 0.035, 0.035, 0.012, 10, 0, 0.092, 0); // drain
  // Riser + arm + head + valve
  addCyl(g, m.chrome, 0.018, 0.018, 1.9, 10, 0, 0.97, -0.36);
  const arm = addCyl(g, m.chrome, 0.014, 0.014, 0.24, 8, 0, 1.87, -0.25, Math.PI / 2);
  const head = addCyl(g, m.chrome, 0.095, 0.05, 0.045, 12, 0, 1.85, -0.14, 0.5);
  if (prop.broken) {
    head.rotation.x = 1.3; // head drooped
    arm.rotation.x = Math.PI / 2 + 0.35;
  }
  addCyl(g, m.chrome, 0.038, 0.038, 0.02, 12, 0, 1.15, -0.345, Math.PI / 2);
  addCyl(g, m.charcoal, 0.014, 0.014, 0.03, 8, 0, 1.15, -0.33, Math.PI / 2);
  if (!prop.broken) {
    // Framed sliding glass panel (x = +0.42 side)
    addBox(g, m.chrome, 0.024, 1.85, 0.03, 0.42, 0.955, -0.42);
    addBox(g, m.chrome, 0.024, 1.85, 0.03, 0.42, 0.955, 0.42);
    addBox(g, m.chrome, 0.024, 0.03, 0.86, 0.42, 1.88, 0);
    addBox(g, m.chrome, 0.024, 0.03, 0.86, 0.42, 0.11, 0);
    addMesh(g, planeGeo(0.8, 1.74), m.glass, 0.42, 0.98, 0, 0, Math.PI / 2, Math.PI / 2);
    addBox(g, m.chrome, 0.014, 0.14, 0.014, 0.42, 1.5, 0.1); // slider handle
  } else {
    // Shattered: glass gone, shards on the tray
    const shardGeo = cachedGeo('shard', () => new THREE.CircleGeometry(0.07, 3));
    const shardMat = basicColorMat('shardMat', 0xdfeef5, { transparent: true, opacity: 0.55, side: THREE.DoubleSide });
    [[0.3, 0.15, 0.3], [-0.2, 0.4, 0.5], [0.1, -0.25, 0.8], [-0.35, -0.1, 0.7]].forEach(([sx, sz, r], i) => {
      const shard = new THREE.Mesh(shardGeo, shardMat);
      shard.rotation.x = -Math.PI / 2;
      shard.rotation.z = r + i;
      shard.position.set(sx, 0.095, sz);
      g.add(shard);
    });
  }
}

function buildMirrorInto(g: THREE.Group, m: Mats, prop: PropLike, tex: TextureBundle): void {
  const f = new THREE.Group();
  g.add(f);
  if (prop.broken) f.rotation.z = 0.025;
  addRBox(f, m.oak, 0.78, 0.98, 0.045, 0.012, 0, 0, 0);
  addRBox(f, m.brass, 0.72, 0.92, 0.015, 0.007, 0, 0, 0.02);
  const pane = new THREE.Mesh(planeGeo(0.66, 0.86), basicTexMat(prop.broken ? 'mirrorCracked' : 'mirrorClean', prop.broken ? tex.mirrorCracked : tex.mirrorClean));
  pane.position.z = 0.029;
  f.add(pane);
  // Bottom ledge shelf with brackets
  addRBox(f, m.oakLight, 0.5, 0.022, 0.09, 0.006, 0, -0.52, 0.045);
  addBox(f, m.brass, 0.02, 0.05, 0.02, -0.22, -0.5, 0.02);
  addBox(f, m.brass, 0.02, 0.05, 0.02, 0.22, -0.5, 0.02);
}

function buildPaintingInto(g: THREE.Group, m: Mats, prop: PlacedProp, tex: TextureBundle): void {
  addRBox(g, m.oak, 0.96, 0.7, 0.05, 0.012, 0, 0, 0);
  addRBox(g, m.linen, 0.88, 0.62, 0.012, 0.005, 0, 0, 0.02);
  const artIdx = Math.abs(prop.id.length * 7 + prop.id.charCodeAt(prop.id.length - 1)) % 3;
  const artTex = artIdx === 0 ? tex.paintingModern : artIdx === 1 ? tex.paintingNature : tex.paintingAbstract;
  const art = new THREE.Mesh(planeGeo(0.78, 0.54), basicTexMat(`art${artIdx}`, artTex));
  art.position.z = 0.03;
  g.add(art);
}

function buildRugInto(g: THREE.Group, m: Mats): void {
  addRBox(g, m.slate, 1.75, 0.018, 1.15, 0.008, 0, 0.009, 0);
  addRBox(g, m.cream, 1.55, 0.012, 0.95, 0.006, 0, 0.02, 0);
  addRBox(g, m.sage, 1.28, 0.01, 0.72, 0.005, 0, 0.028, 0);
}

function buildTvUnitInto(g: THREE.Group, m: Mats, tex: TextureBundle): void {
  g.add(createContactShadow(0.95, tex.blobShadow, 1.5, 0.6));
  // Low console
  addTurnedLeg(g, m, 0.13, 0.024, -0.68, -0.15);
  addTurnedLeg(g, m, 0.13, 0.024, 0.68, -0.15);
  addTurnedLeg(g, m, 0.13, 0.024, -0.68, 0.15);
  addTurnedLeg(g, m, 0.13, 0.024, 0.68, 0.15);
  addRBox(g, m.oak, 1.5, 0.4, 0.42, 0.015, 0, 0.33, 0);
  addRBox(g, m.oakLight, 0.68, 0.3, 0.018, 0.008, -0.37, 0.33, 0.215);
  addRBox(g, m.oakLight, 0.68, 0.3, 0.018, 0.008, 0.37, 0.33, 0.215);
  addBox(g, m.charcoal, 0.014, 0.28, 0.012, 0, 0.33, 0.226);
  addBox(g, m.brass, 0.02, 0.1, 0.02, -0.08, 0.36, 0.228);
  addBox(g, m.brass, 0.02, 0.1, 0.02, 0.08, 0.36, 0.228);
  // TV on top
  addRBox(g, m.tvDark, 1.06, 0.62, 0.045, 0.008, 0, 0.85, 0);
  const screen = new THREE.Mesh(planeGeo(0.98, 0.54), basicTexMat('tvScreen', tex.tvScreen));
  screen.position.set(0, 0.85, 0.026);
  g.add(screen);
  addBox(g, m.charcoal, 0.14, 0.05, 0.05, 0, 0.55, 0); // neck
}

function buildWallClockInto(g: THREE.Group, m: Mats, tex: TextureBundle): void {
  addMesh(g, torusGeo(0.155, 0.02), m.oakDark, 0, 0, -0.005);
  const face = new THREE.Mesh(cachedGeo('clockFace', () => new THREE.CircleGeometry(0.15, 28)), basicTexMat('clockFace', tex.clockFace));
  face.position.z = 0.002;
  g.add(face);
  addCyl(g, m.brass, 0.012, 0.012, 0.02, 8, 0, 0, 0.005, Math.PI / 2);
}

function buildBathMatInto(g: THREE.Group, m: Mats): void {
  addRBox(g, m.cream, 0.62, 0.018, 0.42, 0.008, 0, 0.009, 0);
  addRBox(g, m.sage, 0.5, 0.01, 0.32, 0.005, 0, 0.022, 0);
}

function buildTowelStackInto(g: THREE.Group, m: Mats): void {
  const t1 = addRBox(g, m.cotton, 0.32, 0.05, 0.24, 0.02, 0, 0.025, 0, 0, 0.05);
  addRBox(g, m.sage, 0.31, 0.05, 0.23, 0.02, 0.01, 0.078, 0.01, 0, -0.08);
  addRBox(g, m.linen, 0.3, 0.05, 0.22, 0.02, -0.01, 0.13, -0.01, 0, 0.1);
  addBox(g, m.brass, 0.035, 0.15, 0.2, 0.14, 0.08, 0); // brass tie strap
  t1.rotation.y = 0.05;
}

function buildSlippersInto(g: THREE.Group, m: Mats): void {
  [-0.07, 0.07].forEach((sx, i) => {
    addRBox(g, m.slate, 0.11, 0.018, 0.26, 0.03, sx, 0.009, 0, 0, i === 0 ? 0.12 : -0.12);
    addMesh(g, sphPart(0.055, Math.PI / 2, 10, 8), m.cotton, sx, 0.012, 0.09, 0, i === 0 ? 0.12 : -0.12, 0).scale.set(1, 0.5, 1.3);
  });
}

function buildWallSwitchInto(g: THREE.Group, m: Mats): void {
  addRBox(g, m.cream, 0.09, 0.09, 0.018, 0.006, 0, 0, 0);
  addRBox(g, m.stone, 0.032, 0.05, 0.014, 0.005, 0, 0, 0.012);
  addSph(g, m.chrome, 0.004, -0.03, 0.032, 0.01);
  addSph(g, m.chrome, 0.004, 0.03, 0.032, 0.01);
}

function buildSmokeAlarmInto(g: THREE.Group, m: Mats): void {
  addCyl(g, m.cream, 0.09, 0.1, 0.05, 12, 0, 0, 0);
  for (let i = 0; i < 4; i++) {
    const a = (i / 4) * Math.PI * 2;
    addBox(g, m.charcoal, 0.03, 0.012, 0.015, Math.cos(a) * 0.07, -0.015, Math.sin(a) * 0.07);
  }
  const led = new THREE.Mesh(boxGeo(0.012, 0.008, 0.008), basicColorMat('ledRed', 0xef4444));
  led.position.set(0.05, -0.024, 0);
  g.add(led);
}

function buildFanInto(g: THREE.Group, m: Mats, tex: TextureBundle): void {
  g.add(createContactShadow(0.32, tex.blobShadow));
  addCyl(g, m.iron, 0.22, 0.24, 0.05, 10, 0, 0.025, 0);
  addCyl(g, m.iron, 0.024, 0.024, 1.05, 8, 0, 0.55, 0);
  addMesh(g, torusGeo(0.22, 0.018), m.chrome, 0, 1.12, 0.05, Math.PI / 2);
  // Cage spokes + hub
  for (let i = 0; i < 6; i++) {
    const a = (i / 6) * Math.PI * 2;
    addBox(g, m.iron, 0.012, 0.012, 0.42, Math.sin(a) * 0.11, 1.12, 0.05 + Math.cos(a) * 0.11);
  }
  addSph(g, m.chrome, 0.03, 0, 1.12, 0.05);
}

function buildFridgeInto(g: THREE.Group, m: Mats): void {
  addRBox(g, m.stone, 0.54, 0.72, 0.52, 0.02, 0, 0.38, 0);
  addBox(g, m.chrome, 0.5, 0.014, 0.02, 0, 0.52, 0.262); // freezer seam
  addBox(g, m.chrome, 0.02, 0.3, 0.025, 0.2, 0.42, 0.265);
  addCyl(g, m.charcoal, 0.02, 0.02, 0.04, 6, -0.2, 0.02, 0.2);
  addCyl(g, m.charcoal, 0.02, 0.02, 0.04, 6, 0.2, 0.02, 0.2);
}

function buildMicrowaveInto(g: THREE.Group, m: Mats): void {
  addRBox(g, m.stone, 0.48, 0.3, 0.36, 0.015, 0, 0.15, 0);
  addBox(g, m.tvDark, 0.28, 0.18, 0.02, -0.06, 0.16, 0.182);
  addBox(g, m.chrome, 0.02, 0.14, 0.02, 0.12, 0.16, 0.185);
  addBox(g, m.charcoal, 0.1, 0.03, 0.01, 0.17, 0.24, 0.182);
}

function buildKettleInto(g: THREE.Group, m: Mats): void {
  const pts: number[][] = [
    [0.0, 0.0],
    [0.085, 0.0],
    [0.1, 0.02],
    [0.095, 0.14],
    [0.075, 0.2],
    [0.05, 0.22],
  ];
  addMesh(g, latheGeo('kettleBody', pts), m.chrome, 0, 0, 0);
  addCyl(g, m.charcoal, 0.012, 0.012, 0.1, 8, 0.09, 0.16, 0, 0, 0, 0.7); // spout
  addSph(g, m.charcoal, 0.02, 0, 0.23, 0);
  addMesh(g, torusGeo(0.055, 0.01, Math.PI), m.charcoal, 0, 0.15, 0, 0, Math.PI / 2);
}

function buildPcSetupInto(g: THREE.Group, m: Mats, tex: TextureBundle): void {
  g.add(createContactShadow(0.6, tex.blobShadow, 1.0, 0.8));
  // Compact desk
  addRBox(g, m.oak, 0.9, 0.035, 0.55, 0.01, 0, 0.56, 0);
  [[-0.4, -0.22], [0.4, -0.22], [-0.4, 0.22], [0.4, 0.22]].forEach(([lx, lz]) => {
    addBox(g, m.iron, 0.04, 0.55, 0.04, lx, 0.28, lz);
  });
  // Monitor + glowing screen
  addBox(g, m.charcoal, 0.2, 0.02, 0.16, 0, 0.58, -0.08);
  addBox(g, m.charcoal, 0.05, 0.16, 0.04, 0, 0.66, -0.08);
  addRBox(g, m.tvDark, 0.62, 0.38, 0.03, 0.008, 0, 0.92, -0.08);
  const scr = new THREE.Mesh(planeGeo(0.56, 0.32), basicTexMat('pcScreen', tex.pcScreen));
  scr.position.set(0, 0.92, -0.063);
  g.add(scr);
  // Keyboard + mouse
  addBox(g, m.charcoal, 0.4, 0.02, 0.14, 0, 0.585, 0.1);
  addSph(g, m.charcoal, 0.03, 0.28, 0.588, 0.1).scale.set(1, 0.5, 1.4);
  // Tower with LED
  addRBox(g, m.iron, 0.18, 0.4, 0.34, 0.01, -0.46, 0.78, 0);
  const led = new THREE.Mesh(boxGeo(0.03, 0.01, 0.008), basicColorMat('ledBlue', 0x38bdf8));
  led.position.set(-0.46, 0.9, 0.172);
  g.add(led);
}

function buildLaptopInto(g: THREE.Group, m: Mats, tex: TextureBundle): void {
  addRBox(g, m.chrome, 0.36, 0.02, 0.25, 0.008, 0, 0.012, 0);
  addBox(g, m.charcoal, 0.32, 0.005, 0.15, 0, 0.023, 0.02);
  const lid = addRBox(g, m.chrome, 0.36, 0.24, 0.014, 0.006, 0, 0.13, -0.115, -0.35);
  // Screen plane rides on the tilted lid (local +z face)
  const scr = new THREE.Mesh(planeGeo(0.3, 0.18), basicTexMat('pcScreenSmall', tex.pcScreen));
  scr.position.set(0, 0.115, 0.008);
  lid.add(scr);
}

function buildRouterInto(g: THREE.Group, m: Mats): void {
  addRBox(g, m.charcoal, 0.24, 0.045, 0.16, 0.008, 0, 0.023, 0);
  [-0.08, 0.08].forEach((ax) => {
    addCyl(g, m.charcoal, 0.008, 0.008, 0.15, 6, ax, 0.11, -0.06, 0, 0, -0.25);
  });
  const ledGeo = boxGeo(0.014, 0.008, 0.008);
  [0x22c55e, 0x22c55e, 0x38bdf8].forEach((c, i) => {
    const led = new THREE.Mesh(ledGeo, basicColorMat(`routerLed${c}`, c));
    led.position.set(-0.05 + i * 0.05, 0.03, 0.082);
    g.add(led);
  });
}

function buildSafeBoxInto(g: THREE.Group, m: Mats): void {
  addRBox(g, m.iron, 0.42, 0.32, 0.36, 0.012, 0, 0.16, 0);
  addRBox(g, m.charcoal, 0.38, 0.28, 0.02, 0.008, 0, 0.16, 0.182);
  addCyl(g, m.chrome, 0.05, 0.05, 0.02, 12, 0.08, 0.18, 0.195, Math.PI / 2);
  addBox(g, m.chrome, 0.02, 0.1, 0.02, -0.1, 0.16, 0.195);
  addRBox(g, m.charcoal, 0.08, 0.1, 0.008, 0.003, -0.03, 0.2, 0.192);
}

function buildBroomMopInto(g: THREE.Group, m: Mats, tex: TextureBundle): void {
  g.add(createContactShadow(0.3, tex.blobShadow, 1.0, 0.4));
  addCyl(g, m.oakLight, 0.018, 0.018, 1.35, 8, 0, 0.675, 0);
  addRBox(g, m.slate, 0.32, 0.09, 0.1, 0.015, 0, 0.045, 0);
  for (let i = 0; i < 3; i++) {
    addBox(g, m.cotton, 0.3, 0.05, 0.02, 0, 0.022, -0.02 + i * 0.02);
  }
}

function buildTrashBagInto(g: THREE.Group, m: Mats, tex: TextureBundle): void {
  g.add(createContactShadow(0.38, tex.blobShadow));
  const bag = addMesh(g, cachedGeo('trashbag', () => new THREE.DodecahedronGeometry(0.24, 0)), m.charcoal, 0, 0.2, 0);
  bag.scale.set(1.1, 0.85, 1.0);
  addSph(g, m.charcoal, 0.05, 0.02, 0.42, 0).scale.set(1, 0.6, 1);
  addRBox(g, m.stone, 0.22, 0.02, 0.18, 0.005, 0.28, 0.012, 0.15, 0, 0.6);
}

function buildTextilePropInto(g: THREE.Group, m: Mats, kind: 'bedsheet' | 'pillow_set' | 'blanket', tex: TextureBundle): void {
  g.add(createContactShadow(0.3, tex.blobShadow));
  if (kind === 'bedsheet') {
    addRBox(g, m.cream, 0.32, 0.05, 0.26, 0.02, 0, 0.025, 0);
    addRBox(g, m.cotton, 0.3, 0.05, 0.24, 0.02, 0.01, 0.075, 0.01, 0, 0.12);
    addRBox(g, m.sage, 0.34, 0.02, 0.03, 0.008, 0, 0.05, 0);
  } else if (kind === 'pillow_set') {
    addRBox(g, m.cotton, 0.3, 0.13, 0.22, 0.045, -0.16, 0.065, 0, 0, 0.05);
    addRBox(g, m.cotton, 0.3, 0.13, 0.22, 0.045, 0.16, 0.065, 0.01, 0, -0.08);
  } else {
    const roll = addCyl(g, m.sage, 0.09, 0.09, 0.36, 14, 0, 0.09, 0, 0, 0, Math.PI / 2);
    roll.rotation.y = 0.1;
    addCyl(g, m.cream, 0.095, 0.095, 0.02, 14, -0.1, 0.09, 0, 0, 0, Math.PI / 2);
    addCyl(g, m.cream, 0.095, 0.095, 0.02, 14, 0.1, 0.09, 0, 0, 0, Math.PI / 2);
  }
}

// ============================================================================
// Unified dispatcher (audit B3/E4: the quality gate on roomId === 'bilik_1' is
// gone — every room gets the same constructed models; Bilik 1 gets PBR finish)
// ============================================================================

export function buildPropModel(prop: PlacedProp, tex: TextureBundle): THREE.Group {
  const g = new THREE.Group();
  const m = mats(prop.roomId === 'bilik_1');

  switch (prop.kind) {
    case 'bed_queen':
      buildBedInto(g, m, prop, tex, 1.62, 2.04);
      break;
    case 'bed_single':
      buildBedInto(g, m, prop, tex, 1.08, 2.0);
      break;
    case 'bed_bunk':
      buildBunkInto(g, m, prop, tex);
      break;
    case 'desk':
      buildDeskInto(g, m, prop, tex);
      break;
    case 'chair':
      buildChairInto(g, m, prop, tex);
      break;
    case 'bedside_table':
      buildBedsideInto(g, m, prop, tex);
      break;
    case 'table_lamp':
      buildTableLampInto(g, m, prop);
      break;
    case 'wardrobe':
      buildWardrobeInto(g, m, prop, tex);
      break;
    case 'shelf':
      buildShelfInto(g, m, prop, tex);
      break;
    case 'sink':
      buildSinkInto(g, m, prop, tex);
      break;
    case 'toilet':
      buildToiletInto(g, m, prop, tex);
      break;
    case 'shower':
      buildShowerInto(g, m, prop, tex);
      break;
    case 'mirror':
    case 'mirror_replace':
      buildMirrorInto(g, m, prop, tex);
      break;
    case 'painting':
      buildPaintingInto(g, m, prop, tex);
      break;
    case 'plant':
      g.add(buildPlant(0.82, tex.blobShadow));
      break;
    case 'rug':
      buildRugInto(g, m);
      break;
    case 'tv':
      addRBox(g, m.tvDark, 1.06, 0.62, 0.045, 0.008, 0, 0.42, 0);
      {
        const screen = new THREE.Mesh(planeGeo(0.98, 0.54), basicTexMat('tvScreen', tex.tvScreen));
        screen.position.set(0, 0.42, 0.026);
        g.add(screen);
      }
      addBox(g, m.charcoal, 0.42, 0.04, 0.22, 0, 0.02, 0);
      addBox(g, m.charcoal, 0.08, 0.14, 0.04, 0, 0.11, 0);
      break;
    case 'tv_unit':
      buildTvUnitInto(g, m, tex);
      break;
    case 'wall_clock':
      buildWallClockInto(g, m, tex);
      break;
    case 'bath_mat':
      buildBathMatInto(g, m);
      break;
    case 'towel_stack':
      buildTowelStackInto(g, m);
      break;
    case 'slippers':
      buildSlippersInto(g, m);
      break;
    case 'wall_switch':
      buildWallSwitchInto(g, m);
      break;
    case 'smoke_alarm':
      buildSmokeAlarmInto(g, m);
      break;
    case 'pc_setup':
      buildPcSetupInto(g, m, tex);
      break;
    case 'laptop':
      buildLaptopInto(g, m, tex);
      break;
    case 'router':
      buildRouterInto(g, m);
      break;
    case 'fridge':
      buildFridgeInto(g, m);
      break;
    case 'microwave':
      buildMicrowaveInto(g, m);
      break;
    case 'kettle':
      buildKettleInto(g, m);
      break;
    case 'fan':
      buildFanInto(g, m, tex);
      break;
    case 'safe_box':
      buildSafeBoxInto(g, m);
      break;
    case 'broom_mop':
      buildBroomMopInto(g, m, tex);
      break;
    case 'trash_bag':
      buildTrashBagInto(g, m, tex);
      break;
    case 'bedsheet':
    case 'pillow_set':
    case 'blanket':
      buildTextilePropInto(g, m, prop.kind, tex);
      break;
    case 'towel_set':
      buildTowelStackInto(g, m);
      break;
    default: {
      // Unknown kind: a labelled parcel rather than an anonymous white box
      g.add(createContactShadow(0.34, tex.blobShadow));
      addRBox(g, m.stone, 0.42, 0.16, 0.34, 0.02, 0, 0.08, 0);
      addRBox(g, m.sageDeep, 0.44, 0.04, 0.12, 0.01, 0, 0.09, 0);
      break;
    }
  }

  // Consolidate into one mesh per material (draw-call optimisation) — cached
  // per variant so repeated rebuilds reuse the merged GPU geometry.
  const pbr = prop.roomId === 'bilik_1' ? 1 : 0;
  mergePropMeshes(
    g,
    `${prop.kind}|b${prop.broken ? 1 : 0}|d${prop.dirty || prop.unmade ? 1 : 0}|f${prop.freshLinen ? 1 : 0}|p${pbr}`,
    1.6
  );
  return g;
}

