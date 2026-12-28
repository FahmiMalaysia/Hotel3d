/**
 * Headless validation of the animated Myth NPC GLB.
 *
 * Loads the file with the real three.js GLTFLoader (same code path the game
 * uses), checks the skeleton / skin binding / animation clips, clones it the
 * way the game does (SkeletonUtils) and proves the skinned mesh actually
 * deforms over time.
 *
 * Usage: node tools/asset-foundry/verify_npc_glb.mjs [public/assets/models/myth_npc.glb]
 */
import fs from 'node:fs';
import path from 'node:path';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { clone as cloneSkeleton } from 'three/addons/utils/SkeletonUtils.js';

const file = process.argv[2] || 'public/assets/models/myth_npc.glb';
const buffer = fs.readFileSync(file);
const arrayBuffer = buffer.buffer.slice(buffer.byteOffset, buffer.byteOffset + buffer.byteLength);

const gltf = await new Promise((resolve, reject) => {
  new GLTFLoader().parse(arrayBuffer, path.dirname(file) + '/', resolve, reject);
});

const failures = [];
const ok = (cond, label, detail = '') => {
  if (!cond) failures.push(`${label}${detail ? ` (${detail})` : ''}`);
  console.log(`${cond ? 'PASS' : 'FAIL'}  ${label}${detail ? `  ${detail}` : ''}`);
};

let skinned = null;
let bones = [];
gltf.scene.traverse((o) => {
  if (o.isSkinnedMesh && !skinned) skinned = o;
  if (o.isBone) bones.push(o);
});

ok(Boolean(skinned), 'skinned mesh present');
ok(bones.length >= 15, 'skeleton has bones', `${bones.length} bones`);
ok(gltf.animations.length >= 3, 'animation clips present', gltf.animations.map((a) => a.name).join(','));

for (const name of ['idle', 'walk', 'wave', 'enter']) {
  const clip = gltf.animations.find((a) => a.name === name);
  ok(Boolean(clip), `clip "${name}" exists`, clip ? `${clip.duration.toFixed(2)}s / ${clip.tracks.length} tracks` : '');
}

if (skinned) {
  const geo = skinned.geometry;
  ok(Boolean(geo.getAttribute('skinIndex')), 'skinIndex attribute');
  ok(Boolean(geo.getAttribute('skinWeight')), 'skinWeight attribute');
  ok(Boolean(geo.getAttribute('color')), 'vertex colors present');
  ok(geo.getAttribute('position').count > 20000, 'high-poly mesh', `${geo.getAttribute('position').count} verts`);
  ok(skinned.skeleton.bones.length === bones.length, 'skeleton bone count matches', `${skinned.skeleton.bones.length}`);

  // weights must be normalised
  const w = geo.getAttribute('skinWeight');
  let badSums = 0;
  for (let i = 0; i < w.count; i += 7) {
    const sum = w.getX(i) + w.getY(i) + w.getZ(i) + w.getW(i);
    if (Math.abs(sum - 1) > 0.02) badSums += 1;
  }
  ok(badSums === 0, 'skin weights normalised', `${badSums} bad of ${Math.ceil(w.count / 7)} sampled`);

  // bind matrix sanity: rest pose bbox should be ~1 m tall and stand on y=0
  gltf.scene.updateMatrixWorld(true);
  const box = new THREE.Box3().setFromObject(gltf.scene);
  const size = box.getSize(new THREE.Vector3());
  ok(size.y > 0.8 && size.y < 1.3, 'rest-pose height ~1 m', `h=${size.y.toFixed(3)} y=[${box.min.y.toFixed(3)}, ${box.max.y.toFixed(3)}]`);
  ok(Math.abs(box.min.y) < 0.05, 'feet on the ground plane', `min.y=${box.min.y.toFixed(3)}`);
}

// ---- animation must actually move the skinned mesh ----------------------
const instance = cloneSkeleton(gltf.scene);
instance.updateMatrixWorld(true);
const mixer = new THREE.AnimationMixer(instance);
const clip = gltf.animations.find((a) => a.name === 'walk') || gltf.animations[0];
const action = mixer.clipAction(clip);
action.play();

const handOf = () => {
  let found = null;
  instance.traverse((o) => {
    if (!found && o.isBone && /hand_R/i.test(o.name)) found = o;
  });
  return found;
};
const footOf = () => {
  let found = null;
  instance.traverse((o) => {
    if (!found && o.isBone && /foot_L|foot_R/i.test(o.name)) found = o;
  });
  return found;
};

const samples = [];
mixer.setTime(0);
instance.updateMatrixWorld(true);
samples.push({
  t: 0,
  hand: handOf()?.getWorldPosition(new THREE.Vector3()).clone(),
  foot: footOf()?.getWorldPosition(new THREE.Vector3()).clone(),
});
for (const t of [0.2, 0.45, 0.7]) {
  mixer.setTime(t);
  instance.updateMatrixWorld(true);
  samples.push({
    t,
    hand: handOf()?.getWorldPosition(new THREE.Vector3()).clone(),
    foot: footOf()?.getWorldPosition(new THREE.Vector3()).clone(),
  });
}
const handTravel = Math.max(...samples.map((s) => s.hand.distanceTo(samples[0].hand)));
const footTravel = Math.max(...samples.map((s) => s.foot.distanceTo(samples[0].foot)));
ok(handTravel > 0.03, 'walk clip swings the arm', `hand travels ${handTravel.toFixed(3)} m`);
ok(footTravel > 0.03, 'walk clip swings the leg', `foot travels ${footTravel.toFixed(3)} m`);

// skinned vertices must stay finite and inside a sane bubble
const pos = skinned.geometry.getAttribute('position');
const tmp = new THREE.Vector3();
let nan = 0;
const vbox = new THREE.Box3();
skinned.skeleton.update();
for (let i = 0; i < pos.count; i += 37) {
  tmp.fromBufferAttribute(pos, i);
  skinned.applyBoneTransform(i, tmp);
  if (!Number.isFinite(tmp.x) || !Number.isFinite(tmp.y) || !Number.isFinite(tmp.z)) nan += 1;
  vbox.expandByPoint(tmp);
}
ok(nan === 0, 'skinned vertices finite', `${nan} NaN`);
const vsize = vbox.getSize(new THREE.Vector3());
ok(vsize.y > 0.6 && vsize.y < 2.0, 'skinned deformation in range', `${vsize.x.toFixed(2)}x${vsize.y.toFixed(2)}x${vsize.z.toFixed(2)}`);

console.log(`\n${failures.length === 0 ? 'ALL CHECKS PASSED' : `${failures.length} FAILURE(S)`}: ${file} (${(buffer.length / 1024).toFixed(0)} KB)`);
if (failures.length) {
  failures.forEach((f) => console.log(`  - ${f}`));
  process.exitCode = 1;
}
