/**
 * Kontrak GLB kaunter: nama bahan & nod mesti kekal sama dengan yang dicari oleh
 * `HotelEngine.applyKaunterSurfaces()` / `syncWorldFromState()`. Kalau model dibina
 * semula dengan nama baharu, permainan senyap-senyap tidak menggantikan bahan —
 * ujian ini menangkapnya tanpa perlu GPU.
 *
 * Jalankan: npm run test:models
 */

import assert from 'node:assert/strict';
import { readFileSync, statSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..', '..');
const GLB = join(ROOT, 'public', 'assets', 'models', 'kaunter.glb');
const ENGINE = readFileSync(join(ROOT, 'src', 'game', 'HotelEngine.ts'), 'utf8');

let passed = 0;
const failures = [];
function check(name, fn) {
  try {
    fn();
    passed += 1;
    console.log(`  ok  ${name}`);
  } catch (err) {
    failures.push(`${name}: ${err.message}`);
    console.log(`  FAIL ${name}`);
  }
}

const buffer = readFileSync(GLB);
// Header GLB: magic(4) version(4) length(4) | chunk0: length(4) type(4) data
assert.equal(buffer.toString('utf8', 0, 4), 'glTF', 'bukan fail GLB');
const jsonLen = buffer.readUInt32LE(12);
const json = JSON.parse(buffer.toString('utf8', 20, 20 + jsonLen));

console.log('1) Fail & saiz');

check('GLB wujud dan di bawah bajet 1 MB', () => {
  const kb = statSync(GLB).size / 1024;
  assert.ok(kb < 1024, `kaunter.glb ${kb.toFixed(0)} KB melebihi 1 MB`);
});

check('empat bahan kayu/loyang seperti yang dijangka', () => {
  const names = (json.materials ?? []).map((m) => m.name).sort();
  assert.deepEqual(names, ['kaunter_brass', 'kaunter_oak', 'kaunter_reveal', 'kaunter_walnut']);
});

check('setiap bahan kayu membawa tekstur (bukan warna rata)', () => {
  for (const name of ['kaunter_oak', 'kaunter_walnut', 'kaunter_brass']) {
    const mat = json.materials.find((m) => m.name === name);
    assert.ok(mat?.pbrMetallicRoughness?.baseColorTexture, `${name} tiada baseColorTexture`);
  }
});

check('tekstur tertanam dalam GLB (tiada URL luar)', () => {
  const images = json.images ?? [];
  assert.ok(images.length >= 3, `hanya ${images.length} imej`);
  for (const image of images) {
    assert.ok(image.bufferView !== undefined, `${image.name ?? 'imej'} merujuk fail luar`);
  }
});

check('geometri berpecah ikut bahan: 4 mesh sahaja (4 draw call)', () => {
  assert.equal((json.meshes ?? []).length, 4);
  const tris = (json.meshes ?? []).reduce((sum, mesh) => {
    return sum + mesh.primitives.reduce((s, p) => {
      const accessor = json.accessors[p.indices ?? p.attributes.POSITION];
      return s + accessor.count / 3;
    }, 0);
  }, 0);
  assert.ok(tris < 6000, `${Math.round(tris)} segi tiga terlalu banyak`);
});

check('UV dalam meter (0..1 bukan skala yang dipakai)', () => {
  // Kalau UV sudah 0..1, mesh 4 m akan mendapat <= 1 unit. Semak aksesor UV terbesar.
  const uvAccessors = (json.meshes ?? []).flatMap((mesh) =>
    mesh.primitives.map((p) => json.accessors[p.attributes.TEXCOORD_0])
  );
  const max = Math.max(...uvAccessors.map((a) => a.max?.[0] ?? 0));
  assert.ok(max > 1.5, `UV maksimum hanya ${max.toFixed(2)} — bukan meter`);
});

console.log('2) Pendawaian enjin');

check('enjin memuatkan kaunter.glb dan menggantikan badan prosedur', () => {
  assert.match(ENGINE, /kaunter: '\/assets\/models\/kaunter\.glb'/);
  assert.match(ENGINE, /userData\.kaunterGlb/);
  assert.match(ENGINE, /applyKaunterSurfaces\(replacement\)/);
});

check('nama bahan dalam enjin sepadan dengan GLB', () => {
  for (const name of ['kaunter_oak', 'kaunter_walnut']) {
    assert.ok(ENGINE.includes(name), `enjin tidak menyebut ${name}`);
  }
});

check('set tekstur PBR untuk kaunter didaftarkan', () => {
  assert.match(ENGINE, /'kayu_kaunter'/);
  assert.match(ENGINE, /'kayu_kaunter_panel'/);
});

console.log(`\n${passed} lulus, ${failures.length} gagal`);
if (failures.length) {
  failures.forEach((f) => console.error(` - ${f}`));
  process.exit(1);
}
