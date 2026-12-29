import { readFileSync } from 'node:fs';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const ids = process.argv.slice(2);
const loader = new GLTFLoader();
for (const id of ids) {
  const buf = readFileSync(`public/assets/models/shop/${id}.glb`);
  const data = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
  await new Promise<void>((resolve) => {
    loader.parse(data as ArrayBuffer, '', (gltf) => {
      const box = new THREE.Box3().setFromObject(gltf.scene);
      const size = new THREE.Vector3();
      box.getSize(size);
      let meshes = 0;
      const names: string[] = [];
      gltf.scene.traverse((o) => {
        const m = o as THREE.Mesh;
        if (m.isMesh) { meshes += 1; if (names.length < 3) names.push(m.name || '(unnamed)'); }
      });
      console.log(`${id.padEnd(16)} meshes=${String(meshes).padStart(2)} size=${size.x.toFixed(2)}x${size.y.toFixed(2)}x${size.z.toFixed(2)} minY=${box.min.y.toFixed(3)} parts=[${names.join(', ')}]`);
      resolve();
    }, (err) => { console.error(id, 'PARSE FAIL', err); resolve(); });
  });
}
