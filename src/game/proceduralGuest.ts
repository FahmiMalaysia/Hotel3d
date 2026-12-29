import * as THREE from 'three';
import {
  TEXTURE_SIZE,
  paintFaceBack,
  paintFaceFront,
  paintFaceSide,
  paintHair,
  paintPants,
  paintPantsPlain,
  paintShirtBack,
  paintShirtFront,
  paintShirtSide,
  type GuestPaint,
  type Painter,
} from './guestTextures';

/**
 * Procedural hotel guest, ported from the reference prototype:
 * box body + canvas textures, analytic foot path with leg IK and an arm IK
 * reach so the hand lands on the door handle. No GLB, no downloads, no cache.
 */

export interface GuestLook {
  shirt: string;
  tie: string;
  pants: string;
  skin: string;
  hair: string;
  bag: number;
  long?: boolean;
}

export const GUEST_LOOKS: GuestLook[] = [
  { shirt: '#2f4f7f', tie: '#c0392b', pants: '#2b2f3a', skin: '#f1c27d', hair: '#2b1b12', bag: 0x7b4a24 },
  { shirt: '#b5476b', tie: '#ffffff', pants: '#4a3f55', skin: '#ffdbac', hair: '#8a4b22', bag: 0x2a6f77, long: true },
  { shirt: '#3f7a55', tie: '#e0b84c', pants: '#5b4a3a', skin: '#a8703f', hair: '#141216', bag: 0x333333 },
  { shirt: '#7a1f2b', tie: '#d4af37', pants: '#2b2f3a', skin: '#ffdbac', hair: '#3a2a1c', bag: 0x555555, long: true },
];

const PI = Math.PI;
const { lerp: mix, clamp } = THREE.MathUtils;
const smooth = (t: number) => {
  t = clamp(t, 0, 1);
  return t * t * (3 - 2 * t);
};

// Guest eye line must sit at the player's POV eye height (HotelEngine EYE_HEIGHT)
const GUEST_EYE_HEIGHT = 1.62;
const L1 = 0.62;
const L2 = 0.58;
const SOLE = 0.16;
const HEEL = -0.14;
const TOE = 0.38;
const STRIDE = 1.4;
const STANCE = 0.6;
const ARM1 = 0.46;
const ARM2 = 0.5;

function footPath(p: number): { z: number; lift: number; pitch: number } {
  const A = (STRIDE * STANCE) / 2;
  if (p < STANCE) {
    let pitch = 0;
    if (p < 0.1) pitch = mix(-0.3, 0, smooth(p / 0.1));
    else if (p > 0.4) pitch = mix(0, 0.55, smooth((p - 0.4) / (STANCE - 0.4)));
    return { z: A - STRIDE * p, lift: 0, pitch };
  }
  const t = (p - STANCE) / (1 - STANCE);
  const t2 = t * t;
  const t3 = t2 * t;
  const m = -STRIDE * (1 - STANCE);
  const z =
    (2 * t3 - 3 * t2 + 1) * -A + (t3 - 2 * t2 + t) * m + (-2 * t3 + 3 * t2) * A + (t3 - t2) * m;
  return { z, lift: 0.15 * Math.sin(PI * t), pitch: mix(0.55, -0.3, smooth(t)) };
}

function canvasTexture(
  width: number,
  height: number,
  draw: (r: (c: string, x: number, y: number, w: number, h: number) => void) => void,
) {
  const canvas = Object.assign(document.createElement('canvas'), { width, height });
  const ctx = canvas.getContext('2d')!;
  draw((color, x, y, w, h) => {
    ctx.fillStyle = color;
    ctx.fillRect(x, y, w, h);
  });
  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.magFilter = THREE.NearestFilter;
  tex.minFilter = THREE.NearestFilter;
  tex.generateMipmaps = false;
  return tex;
}

export class ProceduralGuest {
  readonly root = new THREE.Group();
  private readonly body = new THREE.Group();
  private readonly torso: THREE.Group;
  private readonly head: THREE.Group;
  private readonly arms: Array<{ up: THREE.Group; low: THREE.Group; side: number }> = [];
  private readonly legs: Array<{ hip: THREE.Group; knee: THREE.Group; ankle: THREE.Group }> = [];

  phase = 0;
  move = 0;
  turn = 0;
  manual = false;
  reach = 0;
  /** 0 = left arm, 1 = right arm (engine picks the hand nearest the handle). */
  reachArm = 1;
  readonly target = new THREE.Vector3();

  private blend = 0;

  constructor(look: GuestLook, overlay: Partial<Record<'shirt' | 'pants' | 'face' | 'hair', THREE.Texture>> = {}) {
    const tex = (paint: (p: Painter, l: GuestPaint) => void) =>
      canvasTexture(TEXTURE_SIZE, TEXTURE_SIZE, (r) => paint(r, look as GuestPaint));
    const tFaceFront = tex(paintFaceFront);
    const tFaceSide = tex(paintFaceSide);
    const tFaceBack = tex(paintFaceBack);
    const tHair = tex(paintHair);
    const tShirtFront = tex(paintShirtFront);
    const tShirtBack = tex(paintShirtBack);
    const tShirtSide = tex(paintShirtSide);
    const tPants = tex(paintPants);
    const tPantsPlain = tex(paintPantsPlain);

    const std = (color: number, extra?: THREE.MeshStandardMaterialParameters) =>
      new THREE.MeshStandardMaterial({ color, roughness: 0.85, ...extra });
    const mFace = std(0xffffff, { map: overlay.face || tFaceFront });
    const mFaceSide = std(0xffffff, { map: tFaceSide });
    const mFaceBack = std(0xffffff, { map: tFaceBack });
    const mHair = std(0xffffff, { map: overlay.hair || tHair });
    const mShirtFront = std(0xffffff, { map: overlay.shirt || tShirtFront });
    const mShirtBack = std(0xffffff, { map: tShirtBack });
    const mShirtSide = std(0xffffff, { map: tShirtSide });
    const mPants = std(0xffffff, { map: overlay.pants || tPants });
    const mPantsPlain = std(0xffffff, { map: tPantsPlain });
    const skin = std(new THREE.Color(look.skin).getHex());
    const shoe = std(0x221c1c);

    const box = (
      w: number,
      h: number,
      d: number,
      material: THREE.Material,
      x: number,
      y: number,
      z: number,
      parent: THREE.Object3D,
    ) => {
      const mesh = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), material);
      mesh.position.set(x, y, z);
      mesh.castShadow = true;
      mesh.receiveShadow = true;
      parent.add(mesh);
      return mesh;
    };

    /** Box with one material per face: [px, nx, py, ny, pz, nz]. */
    const boxF = (
      w: number,
      h: number,
      d: number,
      faces: THREE.Material[],
      x: number,
      y: number,
      z: number,
      parent: THREE.Object3D,
    ) => {
      const mesh = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), faces);
      mesh.position.set(x, y, z);
      mesh.castShadow = true;
      mesh.receiveShadow = true;
      parent.add(mesh);
      return mesh;
    };

    this.root.name = 'procedural_guest';
    this.body.position.set(0, 1.33, 0);
    this.root.add(this.body);

    boxF(0.82, 0.26, 0.46, [mPantsPlain, mPantsPlain, mPantsPlain, mPantsPlain, mPants, mPantsPlain], 0, 0.06, 0, this.body);
    this.torso = new THREE.Group();
    this.torso.position.set(0, 0.15, 0);
    this.body.add(this.torso);
    boxF(0.92, 1, 0.5, [mShirtSide, mShirtSide, mShirtSide, mShirtSide, mShirtFront, mShirtBack], 0, 0.52, 0, this.torso);

    this.head = new THREE.Group();
    this.head.position.set(0, 1.06, 0);
    this.torso.add(this.head);
    boxF(0.84, 0.82, 0.8, [mFaceSide, mFaceSide, mHair, mFaceSide, mFace, mFaceBack], 0, 0.45, 0, this.head);
    box(0.94, 0.24, 0.9, mHair, 0, 0.93, 0, this.head);
    box(0.94, look.long ? 1 : 0.6, 0.14, mHair, 0, look.long ? 0.4 : 0.6, -0.45, this.head);
    for (const s of [-1, 1]) box(0.09, 0.4, 0.62, mHair, s * 0.46, 0.64, -0.1, this.head);
    // Side-swept fringe, kept ABOVE the brow line so it never covers the eyes.
    box(0.52, 0.12, 0.1, mHair, -0.12, 0.87, 0.43, this.head).rotation.z = 0.1;
    // Neck: without it the head floated 8 cm above the shoulders.
    boxF(0.34, 0.18, 0.34, [mFaceSide, mFaceSide, mFaceSide, mFaceSide, mFaceSide, mFaceSide], 0, 1.0, 0, this.torso);

    for (const side of [-1, 1]) {
      const up = new THREE.Group();
      up.position.set(side * 0.61, 0.94, 0);
      box(0.27, 0.52, 0.34, mShirtSide, 0, -0.2, 0, up);
      const low = new THREE.Group();
      low.position.set(0, -ARM1, 0);
      up.add(low);
      box(0.26, 0.42, 0.32, mShirtSide, 0, -0.19, 0, low);
      box(0.24, 0.22, 0.28, skin, 0, -ARM2, 0, low);
      this.torso.add(up);
      this.arms.push({ up, low, side });
    }

    for (const side of [-1, 1]) {
      const hip = new THREE.Group();
      hip.position.set(side * 0.23, 0, 0);
      box(0.38, L1 + 0.06, 0.42, mPantsPlain, 0, -L1 / 2, 0, hip);
      const knee = new THREE.Group();
      knee.position.set(0, -L1, 0);
      hip.add(knee);
      box(0.36, L2, 0.39, mPantsPlain, 0, -L2 / 2, 0, knee);
      const ankle = new THREE.Group();
      ankle.position.set(0, -L2, 0);
      knee.add(ankle);
      box(0.4, 0.2, TOE - HEEL, shoe, 0, 0.1 - SOLE, (TOE + HEEL) / 2, ankle);
      this.body.add(hip);
      this.legs.push({ hip, knee, ankle });
    }

    // The prototype this came from was modelled at ~3.5 m tall (its world was
    // scaled ~2x), which made the guest tower over the 2.17 m doors. Normalise
    // once, here: 1.78 m tall and soles exactly on y = 0, so the guest's eyes
    // land at the player's POV eye height (EYE_HEIGHT = 1.62 m).
    this.root.updateMatrixWorld(true);
    // scale on the EYE line (head box centre), not on total height: a cartoon
    // head is large, so height-scaling alone leaves the eyes below the player's.
    const rawEye = this.head.getWorldPosition(new THREE.Vector3()).y + 0.45;
    this.root.scale.setScalar(GUEST_EYE_HEIGHT / Math.max(0.001, rawEye));
    this.root.updateMatrixWorld(true);
    const scaled = new THREE.Box3().setFromObject(this.root);
    this.root.position.y -= scaled.min.y;

  }

  private legIK(leg: { hip: THREE.Group; knee: THREE.Group; ankle: THREE.Group }, z: number, y: number, hipY: number, pitch: number) {
    const dy = y - hipY;
    const d = Math.min(Math.hypot(z, dy), L1 + L2 - 0.001);
    const hipA = Math.atan2(z, -dy) + Math.acos((L1 * L1 + d * d - L2 * L2) / (2 * L1 * d));
    const kneeA = PI - Math.acos((L1 * L1 + L2 * L2 - d * d) / (2 * L1 * L2));
    leg.hip.rotation.x = -hipA;
    leg.knee.rotation.x = kneeA;
    leg.ankle.rotation.x = pitch + hipA - kneeA;
  }

  update(dt: number, speed: number) {
    if (this.manual) {
      this.torso.scale.z = 1 + Math.sin(performance.now() * 0.0016) * 0.025;
      return;
    }
    const v = dt > 0 ? Math.min(speed, this.move / dt) : 0;
    const k = 0.5 + 0.5 * Math.min(1, v / 1.6);
    const stepping = Math.max(v, dt > 0 ? (Math.abs(this.turn) / dt) * 0.25 : 0);
    this.blend = mix(this.blend, smooth(stepping / 0.35), Math.min(1, dt * 8));
    const w = this.blend;
    this.phase = (this.phase + this.move / (STRIDE * k) + Math.abs(this.turn) / 2) % 1;

    const hipY = mix(1.33, 1.255 + 0.025 * Math.cos(4 * PI * (this.phase - 0.3)), w);
    this.body.position.y = hipY;
    for (let i = 0; i < this.legs.length; i += 1) {
      const f = footPath((this.phase + i * 0.5) % 1);
      const a = f.pitch * w * k;
      const p = a > 0 ? TOE : HEEL;
      const y = f.lift * w + SOLE * Math.cos(a) + Math.max(HEEL * Math.sin(a), TOE * Math.sin(a));
      const z = f.z * w * k + p - (p * Math.cos(a) - SOLE * Math.sin(a));
      this.legIK(this.legs[i], z, y, hipY, a);
    }

    const swing = Math.cos(this.phase * PI * 2) * w * k;
    for (let i = 0; i < this.arms.length; i += 1) {
      const arm = this.arms[i];
      const x = swing * (i ? -0.45 : 0.45);
      arm.up.rotation.set(x, 0, arm.side * 0.03);
      arm.low.rotation.set(-0.15 - Math.max(0, -x) * 0.5, 0, 0);
    }
    this.torso.rotation.set(0.04 * w + 0.22 * this.reach, swing * 0.07, 0);
    this.head.rotation.set(0, -swing * 0.07, 0);
    if (this.reach > 0) this.armIK(this.arms[this.reachArm] ?? this.arms[0]);
  }

  /** Right hand reaches a world-space point (door handle). `amount` 0..1. */
  private armIK(arm: { up: THREE.Group; low: THREE.Group; side: number }) {
    this.root.updateMatrixWorld(true);
    const to = this.torso.worldToLocal(this.target.clone()).sub(arm.up.position);
    const d = clamp(to.length(), 0.1, ARM1 + ARM2 - 0.001);
    const dir = to.normalize();
    const pole = new THREE.Vector3(arm.side * 0.6, -0.6, -0.6);
    pole.addScaledVector(dir, -pole.dot(dir)).normalize();
    const a = Math.acos(clamp((ARM1 * ARM1 + d * d - ARM2 * ARM2) / (2 * ARM1 * d), -1, 1));
    const upper = dir.clone().multiplyScalar(Math.cos(a)).addScaledVector(pole, Math.sin(a));
    const upQ = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, -1, 0), upper);
    const fore = dir.clone().multiplyScalar(d).addScaledVector(upper, -ARM1).normalize();
    fore.applyQuaternion(upQ.clone().invert());
    arm.up.quaternion.slerp(upQ, this.reach);
    arm.low.quaternion.slerp(new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, -1, 0), fore), this.reach);
  }

  /** Sit / lie pose used while the guest is on the bed. */
  setManual(on: boolean) {
    this.manual = on;
  }

  dispose() {
    this.root.traverse((obj) => {
      const mesh = obj as THREE.Mesh;
      if (mesh.isMesh) {
        mesh.geometry.dispose();
        const material = mesh.material as THREE.MeshStandardMaterial;
        material.map?.dispose();
        material.dispose();
      }
    });
  }
}
