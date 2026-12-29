// Renders any prop (real geometry from models.ts) with flat-shaded triangles.
import { createCanvas } from '@napi-rs/canvas';
import { writeFileSync } from 'node:fs';
import * as THREE from 'three';
import { buildPropModel } from '../../src/game/models';

(globalThis as any).document = { createElement: () => createCanvas(1, 1) };
const tex: any = { blobShadow: new THREE.Texture() };

const kind = (process.argv[2] ?? 'bed_queen') as any;
const prop: any = {
  id: 'p', roomId: 'bilik_1', kind, label: kind, x: 0, z: 0, rot: 0,
  movable: true, removable: true, dirty: false, unmade: false, broken: false,
};
const group = buildPropModel(prop, tex);
group.updateMatrixWorld(true);

const bb = new THREE.Box3().setFromObject(group);
const size = new THREE.Vector3(), centre = new THREE.Vector3();
bb.getSize(size); bb.getCenter(centre);

const W = 900, H = 620;
const canvas = createCanvas(W, H);
const ctx = canvas.getContext('2d');
ctx.fillStyle = '#1b2027'; ctx.fillRect(0, 0, W, H);

const yaw = (34 * Math.PI) / 180, pitch = (28 * Math.PI) / 180;
const scale = Math.min(W / (size.x + size.z + 1), H / (size.y + 1.6)) * 1.15;
const project = (v: THREE.Vector3) => {
  const x1 = v.x * Math.cos(yaw) - v.z * Math.sin(yaw);
  const z1 = v.x * Math.sin(yaw) + v.z * Math.cos(yaw);
  const y1 = (v.y - centre.y) * Math.cos(pitch) - z1 * Math.sin(pitch);
  const z2 = (v.y - centre.y) * Math.sin(pitch) + z1 * Math.cos(pitch);
  return { x: W / 2 + x1 * scale, y: H / 2 + 40 - y1 * scale, z: z2 };
};

type Tri = { p: Array<{ x: number; y: number }>; z: number; c: string };
const tris: Tri[] = [];
const light = new THREE.Vector3(0.4, 1, 0.35).normalize();
const va = new THREE.Vector3(), vb = new THREE.Vector3(), vc = new THREE.Vector3();

group.traverse((obj) => {
  const mesh = obj as THREE.Mesh;
  if (!mesh.isMesh) return;
  const g = mesh.geometry as THREE.BufferGeometry;
  const pos = g.getAttribute('position');
  if (!pos) return;
  const idx = g.index;
  const mat = (Array.isArray(mesh.material) ? mesh.material[0] : mesh.material) as THREE.MeshStandardMaterial;
  if (mat?.map || mat?.transparent) return; // skip blob shadows / decals
  const base = mat?.color ?? new THREE.Color(0xcccccc);
  const n = idx ? idx.count : pos.count;
  for (let i = 0; i < n; i += 3) {
    const ia = idx ? idx.getX(i) : i;
    const ib = idx ? idx.getX(i + 1) : i + 1;
    const ic = idx ? idx.getX(i + 2) : i + 2;
    va.fromBufferAttribute(pos, ia).applyMatrix4(mesh.matrixWorld);
    vb.fromBufferAttribute(pos, ib).applyMatrix4(mesh.matrixWorld);
    vc.fromBufferAttribute(pos, ic).applyMatrix4(mesh.matrixWorld);
    const nrm = new THREE.Vector3().subVectors(vb, va).cross(new THREE.Vector3().subVectors(vc, va)).normalize();
    const shade = 0.45 + 0.55 * Math.max(0, nrm.dot(light));
    const c = new THREE.Color(base.r * shade, base.g * shade, base.b * shade);
    const pa = project(va), pb = project(vb), pc = project(vc);
    // backface cull: keep only triangles wound counter-clockwise on screen
    if ((pb.x - pa.x) * (pc.y - pa.y) - (pb.y - pa.y) * (pc.x - pa.x) >= 0) continue;
    tris.push({ p: [pa, pb, pc], z: (pa.z + pb.z + pc.z) / 3, c: `rgb(${Math.round(c.r * 255)},${Math.round(c.g * 255)},${Math.round(c.b * 255)})` });
  }
});

tris.sort((a, b) => b.z - a.z);
for (const t of tris) {
  ctx.beginPath();
  ctx.moveTo(t.p[0].x, t.p[0].y);
  ctx.lineTo(t.p[1].x, t.p[1].y);
  ctx.lineTo(t.p[2].x, t.p[2].y);
  ctx.closePath();
  ctx.fillStyle = t.c;
  ctx.fill();
  ctx.strokeStyle = t.c;
  ctx.lineWidth = 0.6;
  ctx.stroke();
}

ctx.fillStyle = '#cbd5e1';
ctx.font = '18px sans-serif';
ctx.fillText(`${kind}  -  ${Math.round(tris.length)} triangles`, 18, 30);
writeFileSync(`docs/guest-textures/prop_${kind}.png`, canvas.toBuffer('image/png'));
console.log(kind, 'tris', tris.length, `-> docs/guest-textures/prop_${kind}.png`);
