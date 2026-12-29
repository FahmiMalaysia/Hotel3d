/**
 * Kawalan regresi: apa yang ditunjuk ghost (demo visual) mesti sama dengan apa yang
 * diletakkan. Ujian ini membaca sumber enjin, sebab logik penempatan memerlukan
 * konteks WebGL yang tidak ada dalam Node.
 */
import { readFileSync } from 'node:fs';

const src = readFileSync(new URL('../../src/game/HotelEngine.ts', import.meta.url), 'utf8');
let failures = 0;
const check = (ok, message) => {
  console.log(`${ok ? 'OK  ' : 'FAIL'} ${message}`);
  if (!ok) failures += 1;
};

const count = (needle) => src.split(needle).length - 1;

// 1. Satu sumber kebenaran wujud.
check(count('private placementTargetFor(') === 1, 'placementTargetFor() wujud sekali');
check(count('this.placementTargetFor(') >= 3, `placementTargetFor() dipanggil ${count('this.placementTargetFor(')}× (ghost + 2 laluan penempatan)`);

// 2. Ghost mengambil posisi/putaran daripada sasaran yang sama.
const ghostFn = src.slice(src.indexOf('private updatePlacementGhostTransform('));
const ghostBody = ghostFn.slice(0, ghostFn.indexOf('private isGhostSpotBlocked('));
check(
  ghostBody.includes('const target = this.placementTargetFor(') &&
    ghostBody.includes('this.placementGhostGroup.position.set(target.x, target.y, target.z)') &&
    ghostBody.includes('this.placementGhostGroup.rotation.set(target.rotX, target.rotY, target.rotZ)'),
  'ghost guna posisi + putaran + ketinggian sasaran yang sama'
);
check(!ghostBody.includes('this.playerX + fx'), 'ghost tidak lagi mengira jarak sendiri');

// 3. Kedua-dua laluan penempatan guna sasaran itu, bukan formula tetap 1.4/1.5 m.
const placeFn = src.slice(src.indexOf('private placeHeldItem('));
const placeBody = placeFn.slice(0, placeFn.indexOf('private pickupPropToInventory(') === -1 ? 12000 : placeFn.indexOf('private pickupPropToInventory('));
check(count('const spot = this.placementTargetFor(slot.index);') === 2, 'unboxing + alih perabot sama-sama ambil `spot`');
check(!/Math\.sin\(this\.yaw\) \* 1\.[45]/.test(placeBody), 'tiada lagi formula posisi tetap 1.4/1.5 m dalam placeHeldItem');
check(placeBody.includes('x: spot.x') && placeBody.includes('y: spot.y') && placeBody.includes('z: spot.z'), 'x/y/z diambil bulat-bulat dari sasaran');
check(placeBody.includes('rotX: spot.rotX') && placeBody.includes('rotY: spot.rotY'), 'putaran diambil dari sasaran (sama seperti ghost)');

// 4. Ketinggian lukisan ditetapkan sekali sahaja.
check(count('WALL_MOUNT_Y') >= 2, 'WALL_MOUNT_Y digunakan (bukan 1.65 bertaburan)');
check(!src.includes("box.kind === 'painting' ? 1.65"), 'tiada lagi 1.65 hardcoded dalam penempatan');

// 5. Ghost membina model yang sama seperti yang akan diletakkan.
check(src.includes('private futurePropFor(') && src.includes('private modelForProp('), 'futurePropFor() + modelForProp() wujud');
check(count('const ghostModel = futureProp ? this.modelForProp(futureProp) : null;') === 1, 'ghost dibina melalui modelForProp(futureProp)');
check(src.includes('const tpl = this.glbTemplates.get(prop.kind);'), 'modelForProp ikut peraturan GLB > prosedur, sama seperti syncWorldFromState');

if (failures > 0) {
  console.error(`\n${failures} semakan GAGAL`);
  process.exit(1);
}
console.log('\nSEMUA SEMAKAN PENEMPATAN LULUS');
