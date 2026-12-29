import * as THREE from 'three';
import { perfMonitor } from '../../.tmp-perftest/perf.mjs';

const scene = new THREE.Scene();
const tex = (name, w, h) => Object.assign(new THREE.Texture(), { name, image: { width: w, height: h } });
const pbr = new THREE.MeshStandardMaterial({ name: 'bilik_wall' });
pbr.map = tex('wood_floor_worn_diff.webp', 1024, 1024);
pbr.normalMap = tex('wood_floor_worn_nor_gl.webp', 1024, 1024);
pbr.roughnessMap = tex('wood_floor_worn_rough.webp', 1024, 1024);

const floor = new THREE.Mesh(new THREE.PlaneGeometry(5, 6, 1, 1), pbr);
floor.name = 'bilik1_floor'; floor.position.set(-8, 0, -3);
const skirting = new THREE.Mesh(new THREE.BoxGeometry(1, 0.1, 1), new THREE.MeshStandardMaterial({ name: 'skirt' }));
skirting.name = 'bilik1_skirting'; skirting.position.set(-8, 0.06, -6.9);
const bed = new THREE.Mesh(new THREE.BoxGeometry(1.4, 0.5, 2), new THREE.MeshLambertMaterial({ name: 'bed' }));
bed.name = 'katil'; bed.position.set(-8, 0.25, -3);
const inst = new THREE.InstancedMesh(new THREE.BoxGeometry(0.1, 0.1, 0.1), new THREE.MeshBasicMaterial({ name: 'p' }), 12);
inst.name = 'particles'; inst.position.set(0, 1, 0);
const hidden = new THREE.Mesh(new THREE.BoxGeometry(9, 9, 9), new THREE.MeshBasicMaterial());
hidden.name = 'hidden'; hidden.visible = false;
const hemi = new THREE.HemisphereLight(0xffffff, 0x333333, 0.6);
const torch = new THREE.SpotLight(0xffffff, 0, 18, 0.6, 0.4, 1.3);
torch.visible = false;
const glass = new THREE.Mesh(
  new THREE.PlaneGeometry(1, 1),
  new THREE.MeshBasicMaterial({ name: 'blob', transparent: true, opacity: 0.3 })
);
glass.name = 'blobShadow'; glass.position.set(-8, 0.005, -3);
scene.add(floor, skirting, bed, inst, hidden, hemi, torch, glass);

const info = { render: { calls: 187, triangles: 152340, lines: 0, points: 0 }, memory: { geometries: 96, textures: 41 }, programs: new Array(9) };
const renderer = {
  info,
  domElement: { width: 1920, height: 1080 },
  getPixelRatio: () => 1.5,
  getContext: () => ({ getExtension: () => null, getContextAttributes: () => ({ antialias: true }) }),
};
const camera = new THREE.PerspectiveCamera(68, 16 / 9, 0.1, 60);
camera.position.set(-8, 1.6, -3);   // di dalam bilik 1

perfMonitor.attach({
  renderer, scene, camera,
  roomAt: (x) => (x < -5 ? 'bilik_1' : 'lobi'),
  roomLabel: (id) => ({ bilik_1: 'Bilik 1', lobi: 'Lobi' }[id] ?? id),
  buildId: 'test-build',
});
perfMonitor.enable();

let t = performance.now();
for (let i = 0; i < 40; i += 1) {
  const start = perfMonitor.beginFrame();
  const simEnd = performance.now();
  const spent = 3 + (i % 7);              // simulasi 3..9 ms
  const spin = Date.now(); while (Date.now() - spin < spent) {}
  info.render.calls = 180 + (i % 20);
  perfMonitor.record(start, simEnd, performance.now());
  t += 16.7;
}

const s = perfMonitor.snapshot();
const ok = (cond, msg) => console.log(`${cond ? 'OK  ' : 'FAIL'} ${msg}`);
ok(s.sceneMeshes === 5, `mesh terkira = ${s.sceneMeshes} (unjuran 5: 4 asal + blob lutsinar; 'hidden' diabaikan)`);
ok(s.lights.total === 2 && s.lights.dark === 1, `lampu = ${s.lights.total} (${s.lights.types}), gelap ${s.lights.dark}`);
ok(s.transparent.meshes === 1 && s.transparent.triangles === 2, `lutsinar = ${s.transparent.meshes} mesh / ${s.transparent.triangles} tri`);
ok(s.quality === 'tinggi' && s.qualityLabel.includes('1.5'), `kualiti lalai = ${s.quality} (${s.qualityLabel})`);
ok(Math.round(s.sceneTriangles) === 12 * 12 + 2 + 12 + 12 + 2, `triangle scene = ${Math.round(s.sceneTriangles)} (kotak 12 + instanced 12x12 + blob 2)`);
ok(s.groups.some((g) => g.key === 'bilik_1' && g.meshes >= 3), `pecahan bilik: ${s.groups.map((g) => `${g.label}:${g.meshes}`).join(' ')}`);
ok(s.room !== null && s.room.label === 'Bilik 1', `bilik semasa = ${s.room?.label}`);
ok(s.sceneTextures === 3 && Math.abs(s.textureMb - 12) < 0.01, `tekstur scene = ${s.sceneTextures} (GPU ${s.textures}), ${s.textureMb.toFixed(2)} MB (3 x 1024² x 4B = 12 MB)`);
ok(s.topTextures.length === 3 && s.topTextures[0].size === '1024×1024', `tekstur teratas ${s.topTextures[0]?.size}`);
ok(s.samples === 40 && s.cpuAvg > 2.5, `sampel ${s.samples}, cpu ${s.cpuAvg.toFixed(1)} ms, sim ${s.simAvg.toFixed(1)} ms`);
ok(s.programs === 9 && s.geometries === 96, `program ${s.programs}, geometri ${s.geometries}`);
ok(s.roomHistory.length === 1 && s.roomHistory[0].label === 'Bilik 1' && s.roomHistory[0].frames === 40, `sejarah bilik: ${JSON.stringify(s.roomHistory[0])}`);
ok(s.verdict.length > 5, `diagnosa: ${s.verdict}`);
// Ujian A/B: sorok semua yang bukan dalam bilik semasa (kamera di Bilik 1)
perfMonitor.setDiagnostic('rooms', true);
const roomsHidden = perfMonitor.snapshot();
ok(roomsHidden.sceneMeshes === 4, `selepas 'sorok bilik lain': ${roomsHidden.sceneMeshes} mesh (bilik 1 sahaja: floor, skirting, bed, blob)`);
perfMonitor.setDiagnostic('rooms', false);
const restored = perfMonitor.snapshot();
ok(restored.sceneMeshes === 5, `pulih semula: ${restored.sceneMeshes} mesh`);

// Ujian A/B: sorok objek lutsinar
perfMonitor.setDiagnostic('transparent', true);
ok(perfMonitor.snapshot().sceneMeshes === 4, `selepas 'sorok lutsinar': ${perfMonitor.snapshot().sceneMeshes} mesh`);
perfMonitor.setDiagnostic('transparent', false);

console.log('\n--- laporan ---\n' + perfMonitor.reportText());
perfMonitor.disable();
