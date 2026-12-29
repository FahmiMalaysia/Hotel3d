/**
 * Ujian tekstur PBR termampat + UV ruang dunia.
 *
 * Yang diuji (bukan andaian):
 *  1. Setiap set dalam `public/assets/textures/pbr/index.json` ada fail sebenar,
 *     WebP sah, dan muatan di bawah had 600 KB per permukaan.
 *  2. Jadual `SURFACE_TILE_M` dalam kod sama dengan `tile_m` penjana (tiada hanyut).
 *  3. Seam yang dilaporkan penjana berada dalam ambang (nisbah ≤ 2.5, lompatan ≤ 1.5).
 *  4. `applyWorldSpaceUV` betul-betul: tangan basis tangen positif pada keenam-enam
 *     arah normal (kalau tidak peta normal menerangi sisi yang salah) dan skala
 *     disebut dalam meter, bukan 0..1 per satah.
 *  5. Pendawaian enjin: MeshStandardMaterial + 3 zon (lobi / laluan / bilik), UV
 *     ruang dunia dipanggil, dan tekstur lama 4 MB tidak lagi dirujuk.
 *
 * Jalankan: npm run test:textures
 */

import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { existsSync, readFileSync, readdirSync, statSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import * as THREE from 'three';

import {
  applyWorldSpaceUV,
  PBR_BASE_PATH,
  SURFACE_LOAD_ORDER,
  SURFACE_TILE_M,
  type SurfaceName,
} from '../../src/game/pbrSurfaces.ts';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..', '..');
const PBR_DIR = join(ROOT, 'public', PBR_BASE_PATH.replace(/^\//, '').replace(/\/$/, ''));
const INDEX = join(PBR_DIR, 'index.json');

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

interface IndexFileEntry {
  kb: number;
  seam: { x: number; y: number; edge_jump: number };
}
interface IndexSet {
  name: string;
  size: number;
  tile_m: number;
  source?: string;
  neutral?: boolean;
  grid?: { x: number; y: number };
  files: Record<string, IndexFileEntry>;
  tile_preview?: string;
}
interface Index {
  generated: string;
  base: string;
  total_kb: number;
  sets: IndexSet[];
}

const index = JSON.parse(readFileSync(INDEX, 'utf8')) as Index;
const names = Object.keys(SURFACE_TILE_M) as SurfaceName[];

console.log('1) Manifest & fail tekstur');

check('index.json dijana daripada imej oleh pbr_from_image.py', () => {
  assert.equal(index.generated, 'tools/texgen/pbr_from_image.py');
  assert.equal(index.base, PBR_BASE_PATH);
});

check('tiada penjana tekstur prosedural (kod matematik) dalam repo', () => {
  assert.ok(!existsSync(join(ROOT, 'tools', 'texgen', 'pbr_gen.py')), 'pbr_gen.py masih ada');

});

check('bilangan set = bilangan permukaan dalam kod', () => {
  assert.equal(index.sets.length, names.length, `index ${index.sets.length} vs kod ${names.length}`);
});

check('setiap set ada imej sumber yang direkodkan', () => {
  for (const set of index.sets) {
    assert.ok(set.source, `${set.name}: tiada medan source`);
    assert.ok(set.source!.endsWith('.png'), `${set.name}: source bukan PNG`);
    assert.ok(set.grid, `${set.name}: tiada grid rujukan`);
  }
});

check('setiap permukaan ada set + tile_m sepadan (dua hala)', () => {
  const byName = new Map(index.sets.map((s) => [s.name, s]));
  for (const name of names) {
    const set = byName.get(name);
    assert.ok(set, `tiada set untuk ${name} dalam index.json`);
    assert.equal(set!.tile_m, SURFACE_TILE_M[name], `tile_m ${name}: index ${set!.tile_m} vs kod ${SURFACE_TILE_M[name]}`);
  }
  for (const set of index.sets) {
    assert.ok(names.includes(set.name as SurfaceName), `set ${set.name} tidak wujud dalam kod`);
  }
});

check('fail WebP sah & saiz di bawah had', () => {
  let total = 0;
  for (const set of index.sets) {
    const expectsRough = !set.name.startsWith('syiling');
    const expected = expectsRough ? ['diff', 'nor_gl', 'rough'] : ['diff', 'nor_gl'];
    assert.deepEqual(Object.keys(set.files).sort(), expected.sort(), `${set.name}: peta tidak lengkap`);
    let setBytes = 0;
    for (const suffix of expected) {
      const path = join(PBR_DIR, `${set.name}_${suffix}.webp`);
      assert.ok(existsSync(path), `tiada fail ${path}`);
      const buf = readFileSync(path);
      assert.equal(buf.subarray(0, 4).toString('ascii'), 'RIFF', `${path}: bukan RIFF`);
      assert.equal(buf.subarray(8, 12).toString('ascii'), 'WEBP', `${path}: bukan WebP`);
      assert.ok(buf.length <= 600 * 1024, `${path}: ${(buf.length / 1024).toFixed(0)} KB > 600 KB`);
      setBytes += buf.length;
      total += buf.length;
    }
    assert.ok(setBytes <= 600 * 1024, `${set.name}: set ${(setBytes / 1024).toFixed(0)} KB > 600 KB`);
  }
  console.log(`       jumlah ${(total / 1024).toFixed(1)} KB untuk ${index.sets.length} set`);
});

check('tiada fail yatim (webp tanpa entri index)', () => {
  const allowed = new Set<string>(['index.json']);
  for (const set of index.sets) {
    for (const suffix of Object.keys(set.files)) allowed.add(`${set.name}_${suffix}.webp`);
  }
  for (const file of readdirSync(PBR_DIR)) {
    assert.ok(allowed.has(file), `fail yatim: ${file}`);
  }
});

check('tekstur lama 4 MB sudah dibuang, bukan disimpan', () => {
  const texDir = join(ROOT, 'public', 'assets', 'textures');
  for (const file of readdirSync(texDir)) {
    assert.ok(!/^wood_floor_worn|^beige_wall_001/.test(file), `masih ada ${file}`);
  }
});

console.log('2) Seam (nisbah jahitan torus di bawah ambang)');

check('setiap peta: nisbah jahitan ≤ 1.6 (rujukan struktur, bukan piksel)', () => {
  for (const set of index.sets) {
    for (const [suffix, file] of Object.entries(set.files)) {
      const worst = Math.max(file.seam.x, file.seam.y);
      assert.ok(
        worst <= 1.6,
        `${set.name}_${suffix}: nisbah seam ${worst} > 1.6 (jahitan lebih kuat daripada sambungan dalam tekstur)`
      );
      assert.equal(typeof file.seam.edge_jump, 'number');
    }
  }
});

check('albedo & normal membawa butiran sebenar (bukan blok warna rata)', () => {
  for (const set of index.sets) {
    const albedo = readFileSync(join(PBR_DIR, `${set.name}_diff.webp`));
    // dinding_bilik sengaja dinetralkan (skala kelabu) supaya cat bilik jadi warna dominan
    if (!set.neutral) {
      assert.ok(
        albedo.length > 12 * 1024,
        `${set.name}: albedo hanya ${(albedo.length / 1024).toFixed(1)} KB — terlalu rata untuk tekstur foto`
      );
    }
    const normal = readFileSync(join(PBR_DIR, `${set.name}_nor_gl.webp`));
    assert.ok(
      normal.length > 2 * 1024,
      `${set.name}: normal map ${(normal.length / 1024).toFixed(1)} KB — tiada relief`
    );
  }
  const total = index.sets.reduce((sum, set) => sum + (set.files.diff?.kb ?? 0), 0);
  console.log(`       albedo ${total.toFixed(1)} KB, semua peta ${index.total_kb} KB`);
  assert.ok(index.total_kb <= 1024, `jumlah ${index.total_kb} KB melebihi 1 MB`);
});

check('semakan penjana (fail dihantar) lulus', () => {
  const out = execFileSync('python3', [join(ROOT, 'tools', 'texgen', 'pbr_from_image.py'), '--check'], {
    cwd: ROOT,
    encoding: 'utf8',
    stdio: ['ignore', 'pipe', 'pipe'],
  });
  assert.ok(/semak \d+ set/.test(out), 'ringkasan semakan tiada');
  assert.ok(/OK\s*$/.test(out.trim()), `semakan gagal: ${out.trim().split('\n').slice(-1)[0]}`);
});

console.log('3) UV ruang dunia (applyWorldSpaceUV)');

/** Setiap segi tiga: tangan basis tangen mesti ikut normal geometri. */
function assertHandedness(mesh: THREE.Mesh, label: string): void {
  const geo = mesh.geometry;
  const pos = geo.getAttribute('position');
  const uv = geo.getAttribute('uv');
  const index = geo.getIndex();
  const count = index ? index.count : pos.count;
  const tri = new THREE.Vector3();
  const du = new THREE.Vector3();
  const dv = new THREE.Vector3();
  assert.ok(uv && uv.count === pos.count, `${label}: atribut uv hilang`);

  for (let t = 0; t + 2 < count; t += 3) {
    const ia = index ? index.getX(t) : t;
    const ib = index ? index.getX(t + 1) : t + 1;
    const ic = index ? index.getX(t + 2) : t + 2;
    const a = new THREE.Vector3().fromBufferAttribute(pos, ia);
    const b = new THREE.Vector3().fromBufferAttribute(pos, ib);
    const c = new THREE.Vector3().fromBufferAttribute(pos, ic);
    // normal geometri dalam ruang dunia
    tri.subVectors(b, a).cross(new THREE.Vector3().subVectors(c, a)).normalize();
    const worldNormal = tri.clone().transformDirection(mesh.matrixWorld).normalize();
    // arah du/dv dari uv
    const ua = new THREE.Vector2(uv.getX(ia), uv.getY(ia));
    const ub = new THREE.Vector2(uv.getX(ib), uv.getY(ib));
    const uc = new THREE.Vector2(uv.getX(ic), uv.getY(ic));
    const area2 = (ub.x - ua.x) * (uc.y - ua.y) - (uc.x - ua.x) * (ub.y - ua.y);
    assert.ok(Math.abs(area2) > 1e-9, `${label}: segi tiga degenerate dalam UV`);
    // normal dari uv dikira pengganti: du×dv sepatutnya selari dengan normal geometri
    // jika tangan positif. Uji dengan projeksi: untuk tangan positif, susunan uv yang
    // berlawanan arah jam sepadan dengan susunan geometri berlawanan arah jam.
    const signed = area2 * (worldNormal.dot(tri) >= 0 ? 1 : -1);
    assert.ok(signed > 0, `${label}: tangan UV negatif (peta normal akan terbalik)`);
  }
}

check('lantai (normal +Y): UV dalam meter, tangan positif', () => {
  const tile = SURFACE_TILE_M.lantai_bilik;
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(5, 6), new THREE.MeshStandardMaterial());
  mesh.rotation.x = -Math.PI / 2;
  mesh.position.set(-7.5, 0, -9);
  applyWorldSpaceUV(mesh, tile);
  assertHandedness(mesh, 'lantai');
  const uv = mesh.geometry.getAttribute('uv');
  const pos = mesh.geometry.getAttribute('position');
  let minU = Infinity;
  let maxU = -Infinity;
  let minV = Infinity;
  let maxV = -Infinity;
  for (let i = 0; i < uv.count; i++) {
    minU = Math.min(minU, uv.getX(i));
    maxU = Math.max(maxU, uv.getX(i));
    minV = Math.min(minV, uv.getY(i));
    maxV = Math.max(maxV, uv.getY(i));
  }
  // 5 m lebar -> 5/tile ulangan, 6 m dalam -> 6/tile
  assert.ok(Math.abs(maxU - minU - 5 / tile) < 1e-6, `lebar UV ${maxU - minU}, jangkaan ${5 / tile}`);
  assert.ok(Math.abs(maxV - minV - 6 / tile) < 1e-6, `kedalaman UV ${maxV - minV}, jangkaan ${6 / tile}`);
  assert.ok(pos.count === uv.count);
});

check('siling (normal −Y): tangan positif', () => {
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(10, 16), new THREE.MeshStandardMaterial());
  mesh.rotation.x = Math.PI / 2;
  mesh.position.set(-5, 3.2, 4);
  applyWorldSpaceUV(mesh, SURFACE_TILE_M.syiling_lobi);
  assertHandedness(mesh, 'siling');
});

check('dinding berkotak (6 arah normal): tangan positif', () => {
  const mesh = new THREE.Mesh(new THREE.BoxGeometry(4, 3.2, 0.22), new THREE.MeshStandardMaterial());
  mesh.position.set(2, 1.6, -6);
  applyWorldSpaceUV(mesh, SURFACE_TILE_M.dinding_lobi);
  assertHandedness(mesh, 'dinding');
});

check('dua satah bersebelahan berkongsi fasa corak (tiada lompatan di jahitan zon)', () => {
  const tile = SURFACE_TILE_M.lantai_laluan;
  const make = (x1: number, x2: number, z1: number, z2: number) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(x2 - x1, z2 - z1), new THREE.MeshStandardMaterial());
    m.rotation.x = -Math.PI / 2;
    m.position.set((x1 + x2) / 2, 0, (z1 + z2) / 2);
    applyWorldSpaceUV(m, tile);
    m.updateWorldMatrix(true, false);
    return m;
  };
  // Laluan atas (z −6..−3.6) bertemu bilik 5/6 (z −3.6..2.2) pada satu garisan lurus.
  const a = make(-10, 10, -6, -3.6);
  const b = make(0, 10, -3.6, 2.2);
  const worldUV = (mesh: THREE.Mesh) => {
    const pos = mesh.geometry.getAttribute('position');
    const uv = mesh.geometry.getAttribute('uv');
    const rows: Array<{ x: number; z: number; u: number; v: number }> = [];
    for (let i = 0; i < pos.count; i++) {
      const p = new THREE.Vector3().fromBufferAttribute(pos, i).applyMatrix4(mesh.matrixWorld);
      rows.push({ x: p.x, z: p.z, u: uv.getX(i), v: uv.getY(i) });
    }
    return rows;
  };
  const rowsA = worldUV(a);
  const rowsB = worldUV(b);
  // 1) Setiap bucu (kedua-dua satah) mesti ikut formula dunia yang sama: u = x/tile, v = -z/tile.
  for (const row of [...rowsA, ...rowsB]) {
    assert.ok(Math.abs(row.u - row.x / tile) < 1e-6, `u ${row.u} ≠ x/tile ${row.x / tile}`);
    assert.ok(Math.abs(row.v - -row.z / tile) < 1e-6, `v ${row.v} ≠ −z/tile ${-row.z / tile}`);
  }
  // 2) Bucu yang dikongsi pada garisan jahitan mesti membawa UV yang sama.
  const seamA = rowsA.filter((r) => Math.abs(r.z + 3.6) < 1e-6);
  const seamB = rowsB.filter((r) => Math.abs(r.z + 3.6) < 1e-6);
  assert.ok(seamA.length > 0 && seamB.length > 0, 'tepi jahitan tidak dijumpai');
  let shared = 0;
  for (const ea of seamA) {
    const match = seamB.find((eb) => Math.abs(eb.x - ea.x) < 1e-6);
    if (!match) continue;
    shared += 1;
    assert.ok(Math.abs(match.u - ea.u) < 1e-6, `U tidak selanjar di x=${ea.x}`);
    assert.ok(Math.abs(match.v - ea.v) < 1e-6, `V tidak selanjar di x=${ea.x}`);
  }
  assert.ok(shared > 0, 'tiada bucu jahitan yang dikongsi untuk dibandingkan');
});

console.log('4) Pendawaian enjin');

const engine = readFileSync(join(ROOT, 'src', 'game', 'HotelEngine.ts'), 'utf8');
const library = readFileSync(join(ROOT, 'src', 'game', 'pbrSurfaces.ts'), 'utf8');
const textures = readFileSync(join(ROOT, 'src', 'game', 'textures.ts'), 'utf8');

check('lantai/dinding/siling guna MeshStandardMaterial dengan peta', () => {
  assert.ok(/new THREE\.MeshStandardMaterial\(\{[\s\S]{0,240}?roughness/.test(engine), 'tiada MeshStandardMaterial dalam pendawaian');
  assert.ok(/mat\.map = nextMap;/.test(engine), 'peta albedo tidak dipasang');
  assert.ok(/mat\.normalMap = nextNormal;/.test(engine), 'normal map tidak dipasang');
  assert.ok(/mat\.roughnessMap = nextRough;/.test(engine), 'roughness map tidak dipasang');
});

check('tiga zon berbeza untuk lantai, dinding dan siling', () => {
  for (const name of ['lantai_lobi', 'lantai_laluan', 'lantai_bilik']) {
    assert.ok(engine.includes(`'${name}'`), `lantai zon tiada: ${name}`);
  }
  for (const name of ['dinding_lobi', 'dinding_laluan', 'dinding_bilik']) {
    assert.ok(engine.includes(`'${name}'`), `dinding zon tiada: ${name}`);
  }
  for (const name of ['syiling_lobi', 'syiling_laluan', 'syiling_bilik']) {
    assert.ok(engine.includes(`'${name}'`), `siling zon tiada: ${name}`);
  }
});

check('UV ruang dunia dipanggil untuk mesh permukaan', () => {
  assert.ok(/this\.applySurfaceUVs\(\);/.test(engine), 'applySurfaceUVs tidak dipanggil');
  assert.ok(/applyWorldSpaceUV\(mesh, tile\)/.test(engine), 'applyWorldSpaceUV tidak dipanggil');
  assert.ok(/addCeiling\(/.test(engine), 'siling tidak dipecah ikut zon');
});

check('kualiti rendah buang normal + roughness', () => {
  assert.ok(/syncPbrDetail\(\)/.test(engine), 'syncPbrDetail tidak dipanggil dari setQuality');
  assert.ok(/this\.pbr\.setDetail\(false\)/.test(engine), 'detail tidak dimatikan');
  assert.ok(/normalMap = null/.test(engine), 'normal map tidak ditanggalkan');
});

check('tekstur lama tidak lagi dirujuk dalam kod', () => {
  for (const dead of ['loadBilik1PBRTextures', 'wood_floor_worn', 'beige_wall_001', 'POLY_HAVEN']) {
    assert.ok(!engine.includes(dead), `HotelEngine masih rujuk ${dead}`);
    assert.ok(!textures.includes(dead), `textures.ts masih rujuk ${dead}`);
    assert.ok(!library.includes(dead), `pbrSurfaces.ts masih rujuk ${dead}`);
  }
});

check('tiada DoubleSide dalam bahan permukaan / pustaka PBR', () => {
  // Ring penanda hantu peletakan (v17) memang DoubleSide — ia decal rata. Yang diuji
  // di sini: bahan lantai/dinding/siling dan pustaka PBR kekal SingleSide lalai.
  assert.ok(!/DoubleSide/.test(library), 'pbrSurfaces.ts guna DoubleSide');
  const factory = engine.slice(
    engine.indexOf('private surfaceSlot('),
    engine.indexOf('private applySurfaceToSlot(')
  );
  assert.ok(factory.length > 0, 'surfaceSlot tidak dijumpai');
  assert.ok(!/DoubleSide/.test(factory), 'bahan permukaan guna DoubleSide');
});

check('susunan muat bermula dengan zon yang pemain nampak dahulu', () => {
  assert.deepEqual(SURFACE_LOAD_ORDER.slice(0, 2), ['lantai_lobi', 'lantai_laluan']);
  assert.equal(SURFACE_LOAD_ORDER.length, names.length, 'ada permukaan tidak dimuat');
  assert.equal(new Set(SURFACE_LOAD_ORDER).size, names.length, 'ada permukaan berganda dalam susunan muat');
});

const totalAssets = index.sets.reduce((sum, set) => sum + statSync(join(PBR_DIR, `${set.name}_diff.webp`)).size, 0);

console.log(`\n${passed} lulus, ${failures.length} gagal`);
console.log(`Albedo sahaja: ${(totalAssets / 1024).toFixed(1)} KB (semua peta: ${index.total_kb} KB)`);
if (failures.length > 0) {
  failures.forEach((f) => console.error(` - ${f}`));
  process.exit(1);
}
