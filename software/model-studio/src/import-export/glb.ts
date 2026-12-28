import * as THREE from 'three';
import { GLTFExporter } from 'three/addons/exporters/GLTFExporter.js';
import type { StudioObject } from '../scene/types';
import { buildMeshObject } from '../geometry/builders';

export async function exportSceneToGLB(objects: StudioObject[], filename = 'hotel3d_model.glb'): Promise<number> {
  const group = new THREE.Group();
  group.name = 'Hotel3D_ModelStudio_Export';

  for (const obj of objects) {
    if (!obj.visible) continue;
    group.add(buildMeshObject(obj, false));
  }

  const exporter = new GLTFExporter();
  const arrayBuffer = await new Promise<ArrayBuffer>((resolve, reject) => {
    exporter.parse(
      group,
      (result) => {
        if (result instanceof ArrayBuffer) {
          resolve(result);
        } else {
          reject(new Error('Expected binary GLB ArrayBuffer output'));
        }
      },
      (err) => reject(err),
      { binary: true }
    );
  });

  const blob = new Blob([arrayBuffer], { type: 'model/gltf-binary' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
  return arrayBuffer.byteLength;
}
