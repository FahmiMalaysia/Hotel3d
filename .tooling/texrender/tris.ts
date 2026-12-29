import * as THREE from 'three';
import { buildPropModel } from '../../src/game/models';

const tex: any = {
  blobShadow: new THREE.Texture(),
  wood: new THREE.Texture(), fabric: new THREE.Texture(), wall: new THREE.Texture(),
  floor: new THREE.Texture(), metal: new THREE.Texture(),
};

const base = {
  id: 'p1', roomId: 'bilik_1', kind: 'bed_queen', label: 'Katil', x: 0, z: 0, rot: 0,
  movable: true, removable: true, dirty: false, unmade: false, broken: false,
} as any;

const count = (root: THREE.Object3D) => {
  let tris = 0; const per: Record<string, number> = {};
  root.traverse((o) => {
    const m = o as THREE.Mesh;
    if (!m.isMesh) return;
    const g = m.geometry as THREE.BufferGeometry;
    const t = g.index ? g.index.count / 3 : (g.getAttribute('position')?.count ?? 0) / 3;
    tris += t;
    const key = `${g.type}${(g as any).parameters ? JSON.stringify((g as any).parameters) : ''}`;
    per[key] = (per[key] ?? 0) + t;
  });
  return { tris, per };
};

for (const kind of ['bed_queen', 'bed_single', 'bed_bunk', 'desk', 'wardrobe', 'chair']) {
  for (const roomId of ['bilik_1', 'bilik_2']) {
    const g = buildPropModel({ ...base, kind, roomId }, tex);
    const { tris, per } = count(g);
    console.log(`${kind.padEnd(11)} ${roomId.padEnd(8)} tris=${Math.round(tris)}`);
    if (roomId === 'bilik_1' && (kind === 'bed_queen' || kind === 'desk')) {
      Object.entries(per).sort((a, b) => b[1] - a[1]).forEach(([k, v]) => console.log(`    ${Math.round(v).toString().padStart(5)}  ${k.slice(0, 110)}`));
    }
  }
}
