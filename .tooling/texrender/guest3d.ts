// Renders the REAL ProceduralGuest class (same code the game runs) with a tiny
// orthographic painter's-algorithm rasteriser. No WebGL needed: every part is a
// box, and an orthographic projection of a box face is a parallelogram, so an
// affine texture map is exact.
import { createCanvas } from '@napi-rs/canvas';
import { writeFileSync } from 'node:fs';
import * as THREE from 'three';

// three's CanvasTexture wants an image with width/height - napi canvas has them.
(globalThis as any).document = {
  createElement: (tag: string) => (tag === 'canvas' ? createCanvas(1, 1) : {}),
};

import { ProceduralGuest, GUEST_LOOKS } from '../../src/game/proceduralGuest';

const W = 520, H = 760;
const canvas = createCanvas(W, H);
const ctx = canvas.getContext('2d');
ctx.fillStyle = '#1b2027';
ctx.fillRect(0, 0, W, H);

const guest = new ProceduralGuest(GUEST_LOOKS[0]);
guest.root.position.set(0, 0, 0);
guest.root.updateMatrixWorld(true);

// camera: yaw 22 deg, pitch 6 deg, orthographic
const yaw = (22 * Math.PI) / 180, pitch = (6 * Math.PI) / 180;
const project = (v: THREE.Vector3) => {
  const x1 = v.x * Math.cos(yaw) - v.z * Math.sin(yaw);
  const z1 = v.x * Math.sin(yaw) + v.z * Math.cos(yaw);
  const y1 = v.y * Math.cos(pitch) - z1 * Math.sin(pitch);
  const z2 = v.y * Math.sin(pitch) + z1 * Math.cos(pitch);
  const S = 330; // px per metre
  return { x: W / 2 + x1 * S, y: H - 60 - y1 * S, z: z2 };
};

type Quad = { pts: Array<{ x: number; y: number }>; z: number; tex: any; shade: number };
const quads: Quad[] = [];

const UNIT = [
  { c: [1, 0, 0], u: [0, 0, -1], n: [0, 1, 0] }, // +X
  { c: [-1, 0, 0], u: [0, 0, 1], n: [0, 1, 0] }, // -X
  { c: [0, 1, 0], u: [1, 0, 0], n: [0, 0, 1] },  // +Y
  { c: [0, -1, 0], u: [1, 0, 0], n: [0, 0, -1] },// -Y
  { c: [0, 0, 1], u: [1, 0, 0], n: [0, 1, 0] },  // +Z (front)
  { c: [0, 0, -1], u: [-1, 0, 0], n: [0, 1, 0] },// -Z
];

const tmp = new THREE.Vector3();
guest.root.traverse((obj) => {
  const mesh = obj as THREE.Mesh;
  if (!mesh.isMesh) return;
  const geo = mesh.geometry as THREE.BoxGeometry;
  if (!(geo as any).parameters) return;
  const { width = 0.1, height = 0.1, depth = 0.1 } = (geo as any).parameters;
  const mats = Array.isArray(mesh.material) ? mesh.material : [mesh.material, mesh.material, mesh.material, mesh.material, mesh.material, mesh.material];
  const camDir = new THREE.Vector3(Math.sin(yaw), 0, Math.cos(yaw));

  UNIT.forEach((f, fi) => {
    const normal = new THREE.Vector3(f.c[0], f.c[1], f.c[2]).transformDirection(mesh.matrixWorld);
    if (normal.dot(camDir) <= 0.001) return; // back face
    const pts: Array<{ x: number; y: number }> = [];
    let zsum = 0;
    for (const [su, sv] of [[-1, -1], [1, -1], [1, 1], [-1, 1]] as const) {
      tmp.set(0, 0, 0);
      const c = f.c, u = f.u, n = f.n;
      const p = tmp.set(
        (c[0] * width) / 2 + (u[0] * su * width) / 2 + (n[0] * sv * height) / 2,
        (c[1] * height) / 2 + (u[1] * su * width) / 2 + (n[1] * sv * height) / 2,
        (c[2] * depth) / 2 + (u[2] * su * width) / 2 + (n[2] * sv * height) / 2,
      );
      p.applyMatrix4(mesh.matrixWorld);
      const pr = project(p);
      pts.push({ x: pr.x, y: pr.y });
      zsum += pr.z;
    }
    const mat = mats[fi] as THREE.MeshStandardMaterial;
    const tex = mat?.map?.image;
    quads.push({ pts, z: zsum / 4, tex, shade: fi === 2 ? 1.15 : fi === 3 ? 0.8 : 1 });
  });
});

quads.sort((a, b) => b.z - a.z); // far to near (z grows away from camera)
for (const q of quads) {
  const [p0, p1, , p3] = q.pts;
  // affine: origin p0, u-axis p1-p0, v-axis p3-p0
  const ux = (p1.x - p0.x) / 1, uy = (p1.y - p0.y) / 1;
  const vx = (p3.x - p0.x) / 1, vy = (p3.y - p0.y) / 1;
  ctx.save();
  ctx.beginPath();
  ctx.moveTo(p0.x, p0.y);
  ctx.lineTo(p1.x, p1.y);
  ctx.lineTo(q.pts[2].x, q.pts[2].y);
  ctx.lineTo(p3.x, p3.y);
  ctx.closePath();
  ctx.clip();
  if (q.tex) {
    // v=1 sits on the top edge, so flip the image vertically before mapping
    ctx.setTransform(ux, uy, -vx, -vy, p3.x, p3.y);
    ctx.drawImage(q.tex, 0, 0, 1, 1);
    ctx.setTransform(1, 0, 0, 1, 0, 0);
  }
  ctx.fillStyle = q.shade > 1 ? 'rgba(255,255,255,0.10)' : q.shade < 1 ? 'rgba(0,0,0,0.16)' : 'rgba(0,0,0,0)';
  ctx.fill();
  ctx.restore();
}

writeFileSync('docs/guest-textures/guest_model.png', canvas.toBuffer('image/png'));
console.log(`rendered ${quads.length} faces -> docs/guest-textures/guest_model.png`);
