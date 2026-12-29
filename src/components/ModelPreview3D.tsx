import { useEffect, useRef, useState } from 'react';
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { SHOP_MODELS } from '../game/shopModels';
import { assetUrl } from '../game/assetUrl';

/**
 * Fallback map for legacy ids that do not have their own shop GLB.
 * The primary source is `SHOP_MODELS[id].glb`, so a product always previews the
 * exact file the game places in the room (the old map pointed at room files, so
 * the wardrobe / beds showed nothing or an outdated model).
 */
export const VERIFIED_PRODUCT_GLBS: Record<string, string> = {
  katil_queen: '/assets/models/hotel_bed_ref.glb',
  lukisan_dinding: '/assets/models/painting.glb',
  sinki_baru: '/assets/models/sink.glb',
  tandas_baru: '/assets/models/toilet.glb',
  pancuran_baru: '/assets/models/shower.glb',
  cermin_bilik_air: '/assets/models/mirror.glb',
  meja_tulis: '/assets/models/desk.glb',
  kerusi_kayu: '/assets/models/chair.glb',
  meja_sisi: '/assets/models/bedside_table.glb',
  lampu_meja: '/assets/models/table_lamp.glb',
  pc_bilik_khas: '/assets/models/counter_pc.glb',
};

interface ModelPreview3DProps {
  itemId: string;
  className?: string;
}

export function ModelPreview3D({ itemId, className = '' }: ModelPreview3DProps) {
  const glbUrl = assetUrl(SHOP_MODELS[itemId]?.glb ?? VERIFIED_PRODUCT_GLBS[itemId] ?? '');
  const hostRef = useRef<HTMLDivElement | null>(null);
  const [visible, setVisible] = useState(false);

  useEffect(() => {
    if (!glbUrl || !hostRef.current) return;
    const el = hostRef.current;
    const io = new IntersectionObserver(
      (entries) => {
        if (entries.some((e) => e.isIntersecting)) {
          setVisible(true);
          io.disconnect();
        }
      },
      { rootMargin: '120px' }
    );
    io.observe(el);
    return () => io.disconnect();
  }, [glbUrl]);

  useEffect(() => {
    if (!glbUrl || !visible || !hostRef.current) return;
    const container = hostRef.current;
    const w = Math.max(120, container.clientWidth || 220);
    const h = Math.max(96, container.clientHeight || 128);

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0xf1f5f9);

    const camera = new THREE.PerspectiveCamera(36, w / h, 0.05, 50);
    const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false, powerPreference: 'low-power' });
    renderer.setSize(w, h);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.5));
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    container.innerHTML = '';
    container.appendChild(renderer.domElement);

    const hemi = new THREE.HemisphereLight(0xffffff, 0x94a3b8, 1.15);
    scene.add(hemi);
    const key = new THREE.DirectionalLight(0xffffff, 1.35);
    key.position.set(2.5, 4.0, 3.0);
    scene.add(key);
    const rim = new THREE.DirectionalLight(0xcbd5e1, 0.55);
    rim.position.set(-2.5, 1.8, -2.5);
    scene.add(rim);

    const loader = new GLTFLoader();
    let disposed = false;
    let loadedRoot: THREE.Object3D | null = null;

    loader.load(
      glbUrl,
      (gltf) => {
        if (disposed) return;
        loadedRoot = gltf.scene;
        const box = new THREE.Box3().setFromObject(loadedRoot);
        const size = new THREE.Vector3();
        const center = new THREE.Vector3();
        box.getSize(size);
        box.getCenter(center);

        loadedRoot.position.sub(center);
        scene.add(loadedRoot);

        const maxDim = Math.max(size.x, size.y, size.z, 0.2);
        const dist = (maxDim / (2 * Math.tan(THREE.MathUtils.degToRad(36 / 2)))) * 1.45;
        camera.position.set(dist * 0.72, dist * 0.52, dist * 0.85);
        camera.lookAt(0, 0, 0);
        renderer.render(scene, camera);
      },
      undefined,
      () => {
        // Silent failure: keep area clean
      }
    );

    return () => {
      disposed = true;
      if (loadedRoot) {
        loadedRoot.traverse((obj) => {
          if ((obj as THREE.Mesh).isMesh) {
            const m = obj as THREE.Mesh;
            m.geometry?.dispose();
            const mats = Array.isArray(m.material) ? m.material : [m.material];
            for (const mat of mats) {
              if (!mat) continue;
              const rec = mat as THREE.MeshStandardMaterial;
              rec.map?.dispose();
              rec.dispose();
            }
          }
        });
      }
      renderer.dispose();
      if (renderer.domElement.parentNode === container) {
        container.removeChild(renderer.domElement);
      }
    };
  }, [glbUrl, visible]);

  // Intentional completely empty preview area for products without a verified GLB
  if (!glbUrl) {
    return <div className={`w-full h-32 bg-slate-100/70 ${className}`} aria-hidden="true" />;
  }

  return (
    <div
      ref={hostRef}
      className={`w-full h-32 bg-slate-100 overflow-hidden ${className}`}
      aria-label={`Pratonton 3D ${itemId}`}
    />
  );
}
