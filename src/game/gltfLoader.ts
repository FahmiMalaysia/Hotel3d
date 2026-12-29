import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';

/**
 * One GLTFLoader factory for the whole game.
 *
 * The owner re-exported several models with glTF-Transform, so the shipped files are
 * **Draco** compressed (`KHR_draco_mesh_compression`), one is **meshopt** compressed
 * (`EXT_meshopt_compression` + `KHR_mesh_quantization`) and all of them use
 * `EXT_texture_webp` textures. Without the decoders three.js refuses the geometry and
 * the model silently disappears, so every loader in the app is created here.
 */

let draco: DRACOLoader | null = null;

function dracoLoader(): DRACOLoader {
  if (!draco) {
    const base = (import.meta as unknown as { env?: { BASE_URL?: string } }).env?.BASE_URL ?? '/';
    const clean = base.endsWith('/') ? base : `${base}/`;
    draco = new DRACOLoader();
    // public/draco/* is copied from three/examples/jsm/libs/draco/gltf at build time.
    draco.setDecoderPath(`${clean}draco/`);
    draco.setDecoderConfig({ type: 'wasm' });
  }
  return draco;
}

export function createGLTFLoader(): GLTFLoader {
  const loader = new GLTFLoader();
  loader.setDRACOLoader(dracoLoader());
  loader.setMeshoptDecoder(MeshoptDecoder);
  return loader;
}
