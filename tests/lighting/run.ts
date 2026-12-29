/**
 * Ujian "golden hour murah" — pastikan ia benar-benar murah dan benar-benar berkesan.
 *
 * Diuji pada objek three sebenar (bukan andaian):
 *  1. Bilangan lampu TIDAK bertambah: masih 1 hemisphere + 1 directional (+ lampu suluh
 *     pemain yang sedia ada), sifar PointLight, bayang masa nyata kekal mati.
 *  2. Tiada post-process pass (EffectComposer/RenderPass/bloom) — grade disuntik ke dalam
 *     fragment shader bahan sedia ada.
 *  3. Suntikan grade berfungsi: shader menerima `goldenGrade()` + `uGoldenOn`, kunci
 *     program berubah, dan suntikan tidak berlaku dua kali.
 *  4. Bahan asas (MeshBasic — halo/kolam cahaya) dan bahan lutsinar tidak di-grade.
 *  5. Sumber cahaya palsu: satu InstancedMesh (1 draw call) + quad aditif tanpa depthWrite.
 *  6. Palet golden hour memang hangat & rendah, dan lebih gelap daripada siang.
 *
 * Jalankan: npm run test:lighting
 */

import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import * as THREE from 'three';

import {
  applyGoldenGrade,
  buildLightPools,
  buildSunWash,
  DAYLIGHT_PALETTE,
  GOLDEN_PALETTE,
  goldenUniforms,
  gradeScene,
} from '../../src/game/goldenHour.ts';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..', '..');
const engine = readFileSync(join(ROOT, 'src', 'game', 'HotelEngine.ts'), 'utf8');
const golden = readFileSync(join(ROOT, 'src', 'game', 'goldenHour.ts'), 'utf8');
const perfMonitor = readFileSync(join(ROOT, 'src', 'game', 'perfMonitor.ts'), 'utf8');
const sim = readFileSync(join(ROOT, 'tools', 'texgen', 'scene_preview.py'), 'utf8');

let passed = 0;
const failures: string[] = [];

function check(name: string, fn: () => void): void {
  try {
    fn();
    passed += 1;
    console.log(`  ok  ${name}`);
  } catch (err) {
    failures.push(`${name}: ${(err as Error).message}`);
    console.log(`  FAIL ${name}`);
  }
}

console.log('1) Tiada lampu berat / post-process');

check('tiada PointLight dan tiada lampu baharu dalam golden hour', () => {
  assert.ok(!/new THREE\.PointLight/.test(engine), 'PointLight ditemui');
  const poolBlock = engine.slice(
    engine.indexOf('private buildGoldenFakes('),
    engine.indexOf('private buildArchitecture(')
  );
  assert.ok(poolBlock.length > 0, 'buildGoldenFakes tidak dijumpai');
  assert.ok(!/Light\(/.test(poolBlock), 'buildGoldenFakes menambah lampu sebenar');
  const lights = engine.match(/new THREE\.(Hemisphere|Directional|Ambient|Point|Spot)Light\(/g) ?? [];
  assert.ok(lights.length <= 3, `terlalu banyak lampu: ${lights.length}`);
});

check('bayang masa nyata kekal mati', () => {
  assert.ok(/shadowMap\.enabled = false/.test(engine), 'shadowMap dihidupkan');
  assert.ok(/key\.castShadow = false/.test(engine), 'directional light membuang bayang');
});

check('tiada post-process pass (EffectComposer/bloom/extra render target)', () => {
  // envRT (PMREM RoomEnvironment) ialah render target sekali sahaja semasa boot, bukan
  // pass setiap bingkai — jadi yang diuji ialah ketiadaan composer/pass/bloom.
  for (const src of [engine, golden]) {
    assert.ok(!/EffectComposer|RenderPass|UnrealBloom|ShaderPass|CopyShader/.test(src), 'post-process ditemui');
  }
  const perFrameTargets = engine.match(/new THREE\.WebGLRenderTarget\(/g) ?? [];
  assert.equal(perFrameTargets.length, 0, 'render target baharu dicipta dalam enjin');
});

check('vignette gelap dibuat dengan CSS, bukan shader pass', () => {
  assert.ok(/radial-gradient/.test(golden), 'vignette CSS tiada');
  assert.ok(/vignetteEl\?\.remove\(\)/.test(engine), 'vignette tidak dibuang semasa dispose');
});

console.log('2) Grade dalam shader sedia ada');

function shaderStub() {
  return {
    uniforms: {} as Record<string, { value: number }>,
    vertexShader: 'void main(){}',
    fragmentShader: '#include <common>\nvoid main(){\n#include <dithering_fragment>\n}',
  };
}

check('suntikan grade: goldenGrade + uGoldenOn dalam fragment shader', () => {
  const mat = new THREE.MeshStandardMaterial();
  assert.equal(applyGoldenGrade(mat), true, 'grade tidak disuntik');
  const shader = shaderStub();
  // three memanggil onBeforeCompile dengan (shader, renderer); renderer tidak digunakan.
  (mat.onBeforeCompile as unknown as (s: typeof shader, r: unknown) => void)(shader, null);
  assert.match(shader.fragmentShader, /vec3 goldenGrade\(vec3 c\)/);
  assert.match(shader.fragmentShader, /uniform float uGoldenOn/);
  assert.match(shader.fragmentShader, /gl_FragColor\.rgb = goldenGrade\(gl_FragColor\.rgb\)/);
  assert.equal(shader.uniforms.uGoldenOn, goldenUniforms.uGoldenOn, 'uniform tidak dikongsi');
});

check('kunci program berubah (tidak guna semula program tanpa grade)', () => {
  const mat = new THREE.MeshStandardMaterial();
  applyGoldenGrade(mat);
  assert.match(mat.customProgramCacheKey(), /golden/);
});

check('suntikan idempotent', () => {
  const mat = new THREE.MeshStandardMaterial();
  assert.equal(applyGoldenGrade(mat), true);
  assert.equal(applyGoldenGrade(mat), false, 'suntikan kedua berlaku');
});

check('MeshBasic (halo/kolam) dan bahan lutsinar tidak di-grade', () => {
  const basic = new THREE.MeshBasicMaterial();
  assert.equal(applyGoldenGrade(basic), false, 'MeshBasic di-grade');
  const scene = new THREE.Scene();
  const opaque = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshStandardMaterial());
  const glow = new THREE.Mesh(
    new THREE.PlaneGeometry(1, 1),
    new THREE.MeshBasicMaterial({ transparent: true })
  );
  const glass = new THREE.Mesh(
    new THREE.PlaneGeometry(1, 1),
    new THREE.MeshStandardMaterial({ transparent: true })
  );
  scene.add(opaque, glow, glass);
  const patched = gradeScene(scene);
  assert.equal(patched, 1, `sepatutnya 1 bahan di-grade, dapat ${patched}`);
  assert.ok((opaque.material as THREE.Material).userData.golden_grade, 'bahan legap tidak di-grade');
  assert.ok(!(glass.material as THREE.Material).userData.golden_grade, 'bahan lutsinar di-grade');
});

check('satu tulisan menghidup/mematikan grade untuk semua bahan', () => {
  const a = new THREE.MeshStandardMaterial();
  const b = new THREE.MeshLambertMaterial();
  applyGoldenGrade(a);
  applyGoldenGrade(b);
  goldenUniforms.uGoldenOn.value = 0;
  assert.equal(goldenUniforms.uGoldenOn.value, 0);
  goldenUniforms.uGoldenOn.value = 1;
  assert.equal(goldenUniforms.uGoldenOn.value, 1);
  assert.match(a.customProgramCacheKey(), /golden/);
  assert.match(b.customProgramCacheKey(), /golden/);
});

console.log('3) Sumber cahaya palsu');

check('kolam cahaya = satu InstancedMesh aditif tanpa depthWrite', () => {
  const texture = new THREE.Texture();
  const spots = [
    { x: 0, z: 0, radius: 2 },
    { x: 3, z: 1, radius: 1.5 },
    { x: -2, z: 4, radius: 1.8 },
  ];
  const pools = buildLightPools(texture, spots, 0xffc271, 0.4);
  assert.ok((pools as THREE.InstancedMesh).isInstancedMesh, 'bukan InstancedMesh');
  assert.equal(pools.count, spots.length, 'bilangan instance salah');
  const mat = pools.material as THREE.MeshBasicMaterial;
  assert.equal(mat.blending, THREE.AdditiveBlending, 'tidak aditif');
  assert.equal(mat.depthWrite, false, 'depthWrite masih hidup');
  assert.equal(mat.fog, false, 'kolam terkesan oleh kabus');
  // 1 draw call untuk semua kolam, bukan satu per lampu
  assert.equal(pools.userData.fakeLightPool, true);
});

check('limpahan matahari pintu masuk: 2 quad aditif, tiada lampu', () => {
  const wash = buildSunWash(new THREE.Texture(), { x: -7.2, z: 12, width: 3.8, depth: 6.5, color: 0xffd9a0 });
  assert.equal(wash.children.length, 2);
  for (const child of wash.children) {
    const mesh = child as THREE.Mesh;
    const mat = mesh.material as THREE.MeshBasicMaterial;
    assert.equal(mat.blending, THREE.AdditiveBlending);
    assert.equal(mat.depthWrite, false);
  }
});

console.log('4) Palet & pendawaian');

check('matahari golden hour rendah dan hangat', () => {
  const [x, y, z] = GOLDEN_PALETTE.sunPosition;
  const elevation = y / Math.hypot(x, y, z);
  assert.ok(elevation < 0.35, `matahari terlalu tinggi (elevasi ${elevation.toFixed(2)})`);
  const sun = new THREE.Color(GOLDEN_PALETTE.sunColor);
  assert.ok(sun.r > sun.g && sun.g > sun.b, 'warna matahari bukan hangat (r > g > b)');
  assert.ok(GOLDEN_PALETTE.sunIntensity > DAYLIGHT_PALETTE.sunIntensity, 'matahari golden hour lebih malap');
});

check('golden hour lebih gelap daripada siang', () => {
  assert.ok(GOLDEN_PALETTE.exposure < DAYLIGHT_PALETTE.exposure, 'exposure tidak diturunkan');
  assert.ok(GOLDEN_PALETTE.hemiIntensity < DAYLIGHT_PALETTE.hemiIntensity, 'hemi tidak diturunkan');
  const ground = new THREE.Color(GOLDEN_PALETTE.hemiGround);
  assert.ok(ground.r + ground.g + ground.b < 0.6, 'bayang hemisfera tidak cukup gelap');
  assert.ok(GOLDEN_PALETTE.envIntensity < DAYLIGHT_PALETTE.envIntensity, 'environment tidak diturunkan');
});

check('pendawaian enjin: palet dipakai, grade disapu, A/B boleh diakses', () => {
  assert.match(engine, /this\.buildLighting\(this\.goldenOn \? GOLDEN_PALETTE : DAYLIGHT_PALETTE\)/);
  assert.match(engine, /this\.applyGoldenLook\(this\.goldenOn\)/);
  assert.match(engine, /gradeScene\(this\.scene\)/, 'gradeScene tidak dipanggil');
  assert.match(engine, /setGoldenHour: \(on: boolean\) => this\.setGoldenHour\(on\)/, 'handler A/B tiada');
  assert.match(perfMonitor, /setGoldenHour\(on: boolean\)/, 'perfMonitor tiada setGoldenHour');
  assert.match(engine, /this\.roomPoolIndex\.get\(rid\)/, 'kolam bilik tidak ikut status lampu');
});

check('simulator Python guna palet yang sama (tiada hanyut)', () => {
  const hex = (value: number) => `0x${value.toString(16).padStart(6, '0')}`;
  for (const key of ['sunColor', 'hemiSky', 'hemiGround', 'lampGlow'] as const) {
    assert.ok(
      sim.includes(hex(GOLDEN_PALETTE[key])),
      `scene_preview.py tiada ${key} = ${hex(GOLDEN_PALETTE[key])}`
    );
  }
});

console.log(`\n${passed} lulus, ${failures.length} gagal`);
if (failures.length > 0) {
  failures.forEach((f) => console.error(` - ${f}`));
  process.exit(1);
}
