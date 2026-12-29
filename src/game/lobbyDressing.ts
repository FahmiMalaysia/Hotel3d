/**
 * Hiasan lobi & laluan — supaya ruang tidak rasa kosong bila berjalan.
 *
 * Semuanya ringan: tiada lampu sebenar, tiada bayang masa nyata, tiada tekstur
 * besar. Setiap prop ialah beberapa kotak/silinder dengan bahan Lambert (sama
 * seperti perabot sedia ada) dan, untuk bahagian yang perlu "menyala", bahan
 * asas beremisi + satu sprite halo yang sudah ada (`tex.lampGlow`).
 *
 * Rujukan ukuran: `floorPlan.ts`
 *   Lobi        x -10..0,   z -3.6..12   (kaunter di -7.0, z 0.1)
 *   Laluan Atas x -10..10,  z -6..-3.6   (tulang belakang hotel)
 */

import * as THREE from 'three';
import { createSignTexture } from './textures';

function lambert(color: number, extra?: THREE.MeshLambertMaterialParameters): THREE.MeshLambertMaterial {
  return new THREE.MeshLambertMaterial({ color, ...extra });
}

const BRASS = 0xc9a227;
const DARK_METAL = 0x2b2f36;
const CARPET = 0x6d2f34;
const CARPET_BORDER = 0xb99a5c;

/**
 * Lampu gantung di atas kaunter: rod loyang, tudung kon, mentol beremisi dan
 * halo aditif. Cahaya sebenar tidak ditambah — halo itulah "cahaya" yang dilihat.
 */
export function buildPendantLamp(ceilingY: number, hangTo = 2.02, glowTex?: THREE.Texture): THREE.Group {
  const g = new THREE.Group();
  const brass = lambert(BRASS);

  const rose = new THREE.Mesh(new THREE.CylinderGeometry(0.055, 0.055, 0.02, 12), brass);
  rose.position.set(0, ceilingY - 0.012, 0);
  g.add(rose);

  const rodLen = ceilingY - hangTo;
  const rod = new THREE.Mesh(new THREE.CylinderGeometry(0.008, 0.008, rodLen, 6), brass);
  rod.position.set(0, ceilingY - rodLen / 2, 0);
  g.add(rod);

  // Tudung kon terbuka ke bawah (silinder tanpa penutup)
  const shade = new THREE.Mesh(
    new THREE.CylinderGeometry(0.075, 0.185, 0.19, 16, 1, true),
    lambert(0x8a6a3a, { side: THREE.DoubleSide })
  );
  shade.position.set(0, hangTo - 0.095, 0);
  g.add(shade);

  const collar = new THREE.Mesh(new THREE.CylinderGeometry(0.078, 0.078, 0.022, 14), brass);
  collar.position.set(0, hangTo + 0.001, 0);
  g.add(collar);

  const bulb = new THREE.Mesh(
    new THREE.SphereGeometry(0.052, 10, 8),
    new THREE.MeshBasicMaterial({ color: 0xffe6b8 })
  );
  bulb.position.set(0, hangTo - 0.135, 0);
  g.add(bulb);

  if (glowTex) {
    const halo = new THREE.Sprite(
      new THREE.SpriteMaterial({
        map: glowTex,
        color: 0xffd9a0,
        transparent: true,
        opacity: 0.5,
        blending: THREE.AdditiveBlending,
        depthWrite: false,
        fog: false,
      })
    );
    halo.scale.set(0.95, 0.95, 1);
    halo.position.set(0, hangTo - 0.13, 0);
    g.add(halo);
  }
  return g;
}

/** Troli bagasi: dek berkarpet, rangka loyang, dua roda. */
export function buildLuggageTrolley(): THREE.Group {
  const g = new THREE.Group();
  const brass = lambert(BRASS);
  const dark = lambert(DARK_METAL);

  const deck = new THREE.Mesh(new THREE.BoxGeometry(0.62, 0.05, 0.42), lambert(0x4a2c33));
  deck.position.y = 0.16;
  g.add(deck);

  const rail = new THREE.Mesh(new THREE.BoxGeometry(0.6, 0.03, 0.03), brass);
  rail.position.set(0, 0.9, -0.18);
  g.add(rail);

  [-1, 1].forEach((sx) => {
    const post = new THREE.Mesh(new THREE.CylinderGeometry(0.014, 0.014, 0.78, 8), brass);
    post.position.set(sx * 0.29, 0.51, -0.18);
    g.add(post);
    const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.012, 0.012, 0.15, 8), brass);
    leg.position.set(sx * 0.29, 0.075, 0.18);
    g.add(leg);
  });

  [-0.2, 0.2].forEach((sx) => {
    const wheel = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.06, 0.035, 12), dark);
    wheel.rotation.z = Math.PI / 2;
    wheel.position.set(sx, 0.06, 0.18);
    g.add(wheel);
  });

  // Timbunan bagasi: tiga beg kain.
  const bagColors = [0x2f4858, 0x7a4a2b, 0x3d5c43];
  [[0, 0.36, 0, 0.5, 0.26, 0.34], [0.02, 0.52, 0.02, 0.42, 0.2, 0.3], [-0.05, 0.64, 0, 0.3, 0.14, 0.22]].forEach(
    ([x, y, z, w, h, d], i) => {
      const bag = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), lambert(bagColors[i % bagColors.length]));
      bag.position.set(x, y, z);
      bag.rotation.y = (i - 1) * 0.08;
      g.add(bag);
    }
  );
  return g;
}

/**
 * Permaidani laluan: badan gelap + jalur tepi. Panjang dalam meter di paksi X.
 * Rendah (12 mm) supaya pemain berjalan "di atas" permaidani, bukan tersangkut.
 */
export function buildRunnerRug(length: number, width = 1.15): THREE.Group {
  const g = new THREE.Group();
  const body = new THREE.Mesh(new THREE.BoxGeometry(length, 0.012, width), lambert(CARPET));
  body.position.y = 0.006;
  g.add(body);
  [-1, 1].forEach((sz) => {
    const stripe = new THREE.Mesh(new THREE.BoxGeometry(length - 0.16, 0.013, 0.07), lambert(CARPET_BORDER));
    stripe.position.set(0, 0.0065, sz * (width / 2 - 0.09));
    g.add(stripe);
  });
  [-1, 1].forEach((sx) => {
    const cap = new THREE.Mesh(new THREE.BoxGeometry(0.07, 0.013, width - 0.16), lambert(CARPET_BORDER));
    cap.position.set(sx * (length / 2 - 0.09), 0.0065, 0);
    g.add(cap);
  });
  return g;
}

/** Plat nombor bilik: plat loyang + label kanvas. */
export function buildDoorPlate(label: string): THREE.Group {
  const g = new THREE.Group();
  const plate = new THREE.Mesh(new THREE.BoxGeometry(0.26, 0.1, 0.014), lambert(BRASS));
  g.add(plate);
  const face = new THREE.Mesh(
    new THREE.PlaneGeometry(0.235, 0.078),
    new THREE.MeshBasicMaterial({ map: createSignTexture(label, '', '#2a1d12', '#f6e7c8', '#c9a227') })
  );
  face.position.z = 0.0075;
  g.add(face);
  return g;
}

/** Lampu dinding (sconce): kurungan loyang + tudung beremisi separuh. */
export function buildWallSconce(glowTex?: THREE.Texture): THREE.Group {
  const g = new THREE.Group();
  const brass = lambert(BRASS);

  const back = new THREE.Mesh(new THREE.BoxGeometry(0.09, 0.16, 0.02), brass);
  g.add(back);

  const arm = new THREE.Mesh(new THREE.CylinderGeometry(0.01, 0.01, 0.13, 6), brass);
  arm.rotation.x = Math.PI / 2;
  arm.position.set(0, 0.04, 0.07);
  g.add(arm);

  const shade = new THREE.Mesh(
    new THREE.CylinderGeometry(0.085, 0.065, 0.16, 14, 1, true),
    lambert(0xf3e3c3, { side: THREE.DoubleSide, emissive: 0x4a3a22 })
  );
  shade.position.set(0, 0.02, 0.14);
  g.add(shade);

  const bulb = new THREE.Mesh(
    new THREE.SphereGeometry(0.035, 8, 6),
    new THREE.MeshBasicMaterial({ color: 0xffe9c4 })
  );
  bulb.position.set(0, 0.05, 0.14);
  g.add(bulb);

  if (glowTex) {
    const halo = new THREE.Sprite(
      new THREE.SpriteMaterial({
        map: glowTex,
        color: 0xffd9a0,
        transparent: true,
        opacity: 0.42,
        blending: THREE.AdditiveBlending,
        depthWrite: false,
        fog: false,
      })
    );
    halo.scale.set(0.55, 0.55, 1);
    halo.position.set(0, 0.05, 0.16);
    g.add(halo);
  }
  return g;
}

/**
 * Rak kunci di dinding belakang kaunter: papan belakang, 4 rak mendatar dan
 * 5 pemisah menegak. Bukan 24 kotak berasingan — cukup 11 bongkah untuk
 * kelihatan seperti rak kunci hotel tanpa menambah draw call banyak.
 */
export function buildKeyRack(width = 1.6, height = 0.8): THREE.Group {
  const g = new THREE.Group();
  const wood = lambert(0x6b4626);
  const inner = lambert(0x1d150e);

  const back = new THREE.Mesh(new THREE.BoxGeometry(width, height, 0.03), inner);
  back.position.z = -0.015;
  g.add(back);

  const rows = 4;
  const rowH = height / rows;
  for (let r = 0; r <= rows; r += 1) {
    const shelf = new THREE.Mesh(new THREE.BoxGeometry(width, 0.022, 0.12), wood);
    shelf.position.set(0, -height / 2 + rowH * r, 0.06);
    g.add(shelf);
  }

  const cols = 5;
  for (let c = 0; c <= cols; c += 1) {
    const divider = new THREE.Mesh(new THREE.BoxGeometry(0.018, height, 0.12), wood);
    divider.position.set(-width / 2 + (width / cols) * c, 0, 0.06);
    g.add(divider);
  }

  // Cangkuk loyang kecil pada setiap petak — tanda "kunci bilik".
  for (let r = 0; r < rows; r += 1) {
    for (let c = 0; c < cols; c += 1) {
      const hook = new THREE.Mesh(new THREE.BoxGeometry(0.03, 0.012, 0.02), lambert(BRASS));
      hook.position.set(
        -width / 2 + (width / cols) * (c + 0.5),
        -height / 2 + rowH * (r + 0.5),
        0.028
      );
      g.add(hook);
    }
  }
  return g;
}
