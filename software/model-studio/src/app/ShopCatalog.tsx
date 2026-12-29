import { useEffect, useRef, useState } from 'react';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

/**
 * Shop catalogue browser: every object sold in the Hotel3D shop, straight from
 * `public/assets/models/shop/index.json` (built by the Asset Foundry pipeline in
 * `tools/asset-foundry/shop/build_shop.py`). Click a row to inspect the real GLB.
 */

interface ShopModelEntry {
  id: string;
  label: string;
  kind: string;
  category: string;
  glb: string;
  triangles: number;
  meshes: number;
  kb: number;
}

interface ShopIndex {
  count: number;
  items: Record<string, ShopModelEntry>;
}

const CATEGORY_LABEL: Record<string, string> = {
  katil: 'Katil',
  hiasan: 'Hiasan',
  bilik_air: 'Bilik air',
  perabot: 'Perabot',
  tekstil: 'Tekstil',
  pencahayaan: 'Pencahayaan',
  pembaikan: 'Pembaikan',
  pendingin: 'Pendingin',
  elektrik: 'Elektrik',
  dapur: 'Dapur',
  teknologi: 'Teknologi',
  pembersihan: 'Pembersihan',
  keselamatan: 'Keselamatan',
};

function Preview({ url }: { url: string | null }) {
  const hostRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const host = hostRef.current;
    if (!host || !url) return;

    const scene = new THREE.Scene();
    scene.background = new THREE.Color('#11141a');
    const camera = new THREE.PerspectiveCamera(38, 1, 0.01, 100);
    const renderer = new THREE.WebGLRenderer({ antialias: true });
    renderer.setPixelRatio(Math.min(2, window.devicePixelRatio || 1));
    host.appendChild(renderer.domElement);
    renderer.domElement.style.width = '100%';
    renderer.domElement.style.height = '100%';
    renderer.domElement.style.display = 'block';

    scene.add(new THREE.HemisphereLight(0xffffff, 0x2b2f38, 2.1));
    const key = new THREE.DirectionalLight(0xffffff, 2.4);
    key.position.set(2.4, 3.4, 2.2);
    scene.add(key);
    const grid = new THREE.GridHelper(4, 16, 0x2b2f38, 0x1d222b);
    scene.add(grid);

    let frame = 0;
    let disposed = false;
    let cleanupExtra: (() => void) | null = null;
    const loader = new GLTFLoader();

    loader.load(url, (gltf) => {
      if (disposed) return;
      const root = gltf.scene;
      const box = new THREE.Box3().setFromObject(root);
      const size = new THREE.Vector3();
      const centre = new THREE.Vector3();
      box.getSize(size);
      box.getCenter(centre);
      root.position.sub(centre);
      root.position.y += size.y / 2;
      scene.add(root);

      const radius = Math.max(size.x, size.y, size.z) * 1.9 + 0.35;
      let angle = Math.PI / 5;
      const resize = () => {
        const w = host.clientWidth || 320;
        const h = host.clientHeight || 260;
        renderer.setSize(w, h, false);
        camera.aspect = w / h;
        camera.updateProjectionMatrix();
      };
      resize();
      const ro = new ResizeObserver(resize);
      ro.observe(host);

      const loop = () => {
        if (disposed) return;
        angle += 0.006;
        camera.position.set(Math.sin(angle) * radius, radius * 0.72, Math.cos(angle) * radius);
        camera.lookAt(0, size.y / 2, 0);
        renderer.render(scene, camera);
        frame = requestAnimationFrame(loop);
      };
      loop();
      cleanupExtra = () => ro.disconnect();
    });

    return () => {
      disposed = true;
      cancelAnimationFrame(frame);
      cleanupExtra?.();
      scene.traverse((o) => {
        const m = o as THREE.Mesh;
        if (m.isMesh) {
          m.geometry?.dispose();
          const mat = m.material as THREE.Material | THREE.Material[];
          if (Array.isArray(mat)) mat.forEach((x) => x.dispose());
          else mat?.dispose();
        }
      });
      renderer.dispose();
      renderer.domElement.remove();
    };
  }, [url]);

  if (!url) {
    return (
      <div style={{ height: 220, display: 'grid', placeItems: 'center', color: '#6b7280', fontSize: 12 }}>
        Pilih model di senarai.
      </div>
    );
  }
  return <div ref={hostRef} style={{ height: 220, width: '100%', borderRadius: 6, overflow: 'hidden' }} />;
}

export function ShopCatalog({ onClose }: { onClose: () => void }) {
  const [index, setIndex] = useState<ShopIndex | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [query, setQuery] = useState('');
  const [active, setActive] = useState<ShopModelEntry | null>(null);

  useEffect(() => {
    fetch('assets/models/shop/index.json', { cache: 'no-cache' })
      .then((res) => (res.ok ? res.json() : Promise.reject(new Error(`HTTP ${res.status}`))))
      .then((data: ShopIndex) => {
        setIndex(data);
        const first = Object.values(data.items)[0] ?? null;
        setActive(first);
      })
      .catch((err: Error) => setError(err.message));
  }, []);

  const items = index ? Object.values(index.items) : [];
  const filtered = items.filter((m) => {
    const q = query.trim().toLowerCase();
    if (!q) return true;
    return `${m.id} ${m.label} ${m.kind} ${m.category}`.toLowerCase().includes(q);
  });
  const totalTris = items.reduce((acc, m) => acc + m.triangles, 0);

  return (
    <div
      style={{
        position: 'fixed',
        inset: 0,
        background: '#0b0d11e6',
        zIndex: 50,
        display: 'grid',
        placeItems: 'center',
        padding: 18,
      }}
    >
      <div
        style={{
          width: 'min(1040px, 96vw)',
          height: 'min(660px, 92vh)',
          background: '#12151b',
          border: '1px solid #2b2f38',
          borderRadius: 10,
          display: 'flex',
          flexDirection: 'column',
          overflow: 'hidden',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: 10, padding: '8px 12px', borderBottom: '1px solid #2b2f38' }}>
          <strong style={{ fontSize: 13, color: '#e5e7eb' }}>Katalog Kedai Hotel3D</strong>
          <span style={{ fontSize: 11, color: '#9ca3af' }}>
            {items.length} model · {totalTris.toLocaleString()} tris
          </span>
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Cari model…"
            style={{ marginLeft: 'auto', background: '#0e1116', color: '#e5e7eb', border: '1px solid #374151', borderRadius: 5, padding: '4px 8px', fontSize: 12, width: 180 }}
          />
          <button
            onClick={onClose}
            style={{ background: '#1f2937', color: '#e5e7eb', border: '1px solid #374151', borderRadius: 5, padding: '4px 10px', fontSize: 12, cursor: 'pointer' }}
          >
            Tutup
          </button>
        </div>

        <div style={{ flex: 1, display: 'flex', minHeight: 0 }}>
          <div style={{ width: 300, borderRight: '1px solid #2b2f38', overflowY: 'auto' }}>
            {error && <div style={{ padding: 10, color: '#f87171', fontSize: 12 }}>Gagal muat index: {error}</div>}
            {filtered.map((m) => (
              <button
                key={m.id}
                onClick={() => setActive(m)}
                style={{
                  display: 'block',
                  width: '100%',
                  textAlign: 'left',
                  padding: '6px 10px',
                  background: active?.id === m.id ? '#2563eb33' : 'transparent',
                  border: 'none',
                  borderBottom: '1px solid #1c2028',
                  color: '#e5e7eb',
                  fontSize: 12,
                  cursor: 'pointer',
                }}
              >
                <div style={{ fontWeight: 600 }}>{m.label}</div>
                <div style={{ color: '#9ca3af', fontSize: 10.5 }}>
                  {CATEGORY_LABEL[m.category] ?? m.category} · {m.kind} · {m.triangles} tris
                </div>
              </button>
            ))}
          </div>
          <div style={{ flex: 1, padding: 12, display: 'flex', flexDirection: 'column', gap: 10, minWidth: 0 }}>
            <Preview url={active ? `${active.glb}` : null} />
            {active && (
              <div style={{ fontSize: 12, color: '#cbd5e1', display: 'grid', gap: 3 }}>
                <div>
                  <strong>{active.label}</strong> · <code style={{ color: '#93c5fd' }}>{active.glb}</code>
                </div>
                <div style={{ color: '#9ca3af' }}>
                  {active.meshes} komponen · {active.triangles} tris · {active.kb} KB GLB
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
