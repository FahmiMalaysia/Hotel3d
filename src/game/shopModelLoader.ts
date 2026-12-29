import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { SHOP_ITEMS } from './catalog';
import { SHOP_MODELS } from './shopModels';
import { assetUrl } from './assetUrl';
import type { PropKind } from './types';

/**
 * Loads the Asset Foundry shop models (`public/assets/models/shop/*.glb`) and
 * exposes one template Group per PropKind. Everything is loaded ONE MODEL AT A
 * TIME so a slow phone never stalls; each finished model is handed back to the
 * engine immediately, which swaps the procedural stand-in for the real mesh.
 */

/** First shop item of each prop kind -> its GLB (39 items, 37 kinds). */
export const KIND_TO_SHOP_GLB: Record<string, string> = (() => {
  const map: Record<string, string> = {};
  for (const item of SHOP_ITEMS) {
    if (map[item.kind]) continue;
    const entry = SHOP_MODELS[item.id];
    if (entry) map[item.kind] = entry.glb;
  }
  return map;
})();

function resolveUrl(glb: string): string {
  const base = (import.meta as unknown as { env?: { BASE_URL?: string } }).env?.BASE_URL ?? '/';
  const clean = glb.replace(/^\/+/, '');
  // `assetUrl` stamps the build id so a rebuilt GLB can never be served from an
  // old browser/CDN copy at the same path.
  return assetUrl(`${base}${base.endsWith('/') ? '' : '/'}${clean}`);
}

/** Kinds that hang on a wall/ceiling: their origin must be the visual centre
 *  so the prop's `y` (1.7 for a painting, 2.1 for an aircond…) stays correct. */
const MOUNTED_KINDS = new Set<string>([
  'painting',
  'mirror',
  'mirror_replace',
  'ceiling_light',
  'lightbulb',
  'aircond',
  'wall_switch',
  'smoke_alarm',
]);

function prepare(root: THREE.Object3D, kind: string): THREE.Group {
  const group = new THREE.Group();
  group.add(root);
  root.traverse((obj) => {
    const mesh = obj as THREE.Mesh;
    if (!mesh.isMesh) return;
    mesh.castShadow = true;
    mesh.receiveShadow = true;
    const mats = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
    for (const m of mats) {
      const mat = m as THREE.MeshStandardMaterial;
      if (mat && mat.map) mat.map.colorSpace = THREE.SRGBColorSpace;
      if (mat) mat.needsUpdate = true;
    }
  });
  if (MOUNTED_KINDS.has(kind)) {
    // Recentre a mounted model on its own origin (the exporter grounds it at 0).
    const box = new THREE.Box3().setFromObject(root);
    const centre = new THREE.Vector3();
    box.getCenter(centre);
    root.position.sub(centre);
  }
  return group;
}

/**
 * Loads every shop GLB with a small concurrency window (6 at a time).
 *
 * It used to load one model per await, which meant the wardrobe / beds could still
 * be showing their procedural stand-in a minute after the room appeared. `onEach`
 * still fires the moment a single model is ready, so the room upgrades progressively.
 */
export async function loadShopModels(
  onEach?: (kind: PropKind, template: THREE.Group) => void,
  onProgress?: (done: number, total: number) => void,
): Promise<Map<string, THREE.Group>> {
  const loader = new GLTFLoader();
  const templates = new Map<string, THREE.Group>();
  const kinds = Object.keys(KIND_TO_SHOP_GLB) as PropKind[];
  const CONCURRENCY = 6;
  let cursor = 0;
  let done = 0;

  const loadOne = async (kind: PropKind) => {
    const url = resolveUrl(KIND_TO_SHOP_GLB[kind]);
    try {
      const gltf = await loader.loadAsync(url);
      const template = prepare(gltf.scene, kind);
      template.userData.shopKind = kind;
      templates.set(kind, template);
      onEach?.(kind, template);
    } catch (err) {
      // Model missing/blocked: the procedural builder stays in place, so the room is
      // never empty. One warning per kind, not per frame.
      console.warn(`[shop] ${kind} gagal dimuat (${url})`, err);
    }
    done += 1;
    onProgress?.(done, kinds.length);
  };

  const worker = async () => {
    while (cursor < kinds.length) {
      const kind = kinds[cursor];
      cursor += 1;
      await loadOne(kind);
    }
  };

  await Promise.all(
    Array.from({ length: Math.min(CONCURRENCY, kinds.length) }, () => worker()),
  );
  return templates;
}
