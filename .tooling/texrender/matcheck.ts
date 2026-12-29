import { readFileSync } from 'node:fs';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
const loader = new GLTFLoader();
for (const id of process.argv.slice(2)) {
  const buf = readFileSync(`public/assets/models/shop/${id}.glb`);
  const data = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
  await new Promise<void>((res) => {
    loader.parse(data as ArrayBuffer, '', (gltf) => {
      const mats = new Map<string, { map: boolean; rough: number; metal: number }>();
      gltf.scene.traverse((o) => {
        const m = o as THREE.Mesh;
        if (!m.isMesh) return;
        const mat = (Array.isArray(m.material) ? m.material[0] : m.material) as THREE.MeshStandardMaterial;
        if (mat) mats.set(mat.name || 'material', { map: !!mat.map, rough: mat.roughness, metal: mat.metalness });
      });
      console.log(`${id}: ${mats.size} materials`);
      for (const [n, v] of mats) console.log(`   ${n.padEnd(22)} map=${v.map ? 'YES' : 'NO '} rough=${v.rough} metal=${v.metal}`);
      res();
    }, (e) => { console.error(id, e); res(); });
  });
}
