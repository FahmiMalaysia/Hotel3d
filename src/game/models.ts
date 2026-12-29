import * as THREE from 'three';
import { roundedBox } from './geo';
import type { BoxSize, DeliveryBox, PlacedProp } from './types';
import type { TextureBundle } from './textures';


// Section 11: Lightweight MeshLambertMaterial instead of heavy PBR MeshStandardMaterial
function lambertMat(color: number, extra?: THREE.MeshLambertMaterialParameters): THREE.MeshLambertMaterial {
  return new THREE.MeshLambertMaterial({ color, ...extra });
}

// Section 2: Soft radial blob shadow sprite plane beneath objects (no real-time shadows!)
export function createContactShadow(
  radius = 0.55,
  blobTex?: THREE.Texture,
  scaleX = 1,
  scaleZ = 1
): THREE.Mesh {
  const geo = new THREE.PlaneGeometry(radius * 2 * scaleX, radius * 2 * scaleZ);
  const mat = blobTex
    ? new THREE.MeshBasicMaterial({
        map: blobTex,
        transparent: true,
        depthWrite: false,
      })
    : new THREE.MeshBasicMaterial({
        color: 0x120f0c,
        transparent: true,
        opacity: 0.22,
        depthWrite: false,
      });
  const m = new THREE.Mesh(geo, mat);
  m.rotation.x = -Math.PI / 2;
  m.position.y = 0.005;
  return m;
}

// Reception Counter + PC + Monitor + Keyboard + Chair
/**
 * Kaunter resepsi.
 *
 * `bodyGroup` ialah bahagian kabinet/papan atas yang akan DIGANTI oleh
 * `kaunter.glb` (model sebenar: 5 papan oak + 27 papan walnut) sebaik GLB siap
 * dimuatkan. Versi prosedur di bawah kekal sebagai ganti sementara supaya
 * kaunter tidak hilang semasa GLB masih dalam perjalanan.
 */
export function buildReceptionCounter(tex: TextureBundle): {
  group: THREE.Group;
  pcHitMesh: THREE.Mesh;
  bodyGroup: THREE.Group;
} {
  const g = new THREE.Group();
  const bodyGroup = new THREE.Group();
  bodyGroup.name = 'kaunter_body';
  g.add(bodyGroup);
  const wood = lambertMat(0x885a38);
  const darkWood = lambertMat(0x5e3c23);
  const topOak = lambertMat(0xc08a52);
  const brass = lambertMat(0xdeb362);
  const black = lambertMat(0x283241);

  // Kabinet (badan)
  const carcass = new THREE.Mesh(new THREE.BoxGeometry(4.06, 0.78, 0.82), wood);
  carcass.position.set(0, 0.49, -0.02);
  bodyGroup.add(carcass);

  // Tendangan kaki berundur: kabinet tidak nampak macam blok atas lantai.
  const toe = new THREE.Mesh(new THREE.BoxGeometry(4.0, 0.1, 0.73), lambertMat(0x2a1d12));
  toe.position.set(0, 0.05, -0.055);
  bodyGroup.add(toe);

  // Blob shadow beneath counter
  const counterShadow = createContactShadow(1.2, tex.blobShadow, 2.0, 0.65);
  counterShadow.position.y = 0.016;
  g.add(counterShadow);

  // Papan hadapan menegak: 27 papan, celah 4 mm (dulu 11 selat dengan celah 180 mm).
  const plankCount = 27;
  const plankPitch = 4.019 / plankCount;
  for (let i = 0; i < plankCount; i++) {
    const plank = new THREE.Mesh(new THREE.BoxGeometry(plankPitch - 0.004, 0.825, 0.018), darkWood);
    plank.position.set(-4.019 / 2 + plankPitch * (i + 0.5), 0.5125, 0.411);
    bodyGroup.add(plank);
  }

  // Jalur loyang pada tendangan hadapan
  const kick = new THREE.Mesh(new THREE.BoxGeometry(4.04, 0.05, 0.01), brass);
  kick.position.set(0, 0.127, 0.423);
  bodyGroup.add(kick);

  // Papan atas: 5 papan oak dengan sendi 2.5 mm + juraian 30 mm di hadapan.
  const boardDepth = (0.9 - 0.0025 * 4) / 5;
  for (let i = 0; i < 5; i++) {
    const board = new THREE.Mesh(new THREE.BoxGeometry(4.1, 0.042, boardDepth), topOak);
    board.position.set(0, 1.029, -0.45 + boardDepth / 2 + i * (boardDepth + 0.0025));
    bodyGroup.add(board);
  }
  const endPanelL = new THREE.Mesh(new THREE.BoxGeometry(0.022, 0.99, 0.8), darkWood);
  endPanelL.position.set(-2.041, 0.503, -0.02);
  bodyGroup.add(endPanelL);
  const endPanelR = endPanelL.clone();
  endPanelR.position.x = 2.041;
  bodyGroup.add(endPanelR);

  // Brass reception bell
  const bellBase = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.09, 0.025, 10), black);
  bellBase.position.set(1.25, 1.0625, 0.22);
  g.add(bellBase);
  const bellDome = new THREE.Mesh(
    new THREE.SphereGeometry(0.068, 10, 8, 0, Math.PI * 2, 0, Math.PI / 2),
    brass
  );
  bellDome.position.set(1.25, 1.075, 0.22);
  g.add(bellDome);

  // PC Monitor
  const pcGroup = new THREE.Group();
  pcGroup.position.set(0.0, 1.04, -0.05);

  const standBase = new THREE.Mesh(new THREE.BoxGeometry(0.26, 0.02, 0.2), black);
  standBase.position.set(0, 0.01, 0);
  pcGroup.add(standBase);
  const standNeck = new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.2, 0.04), black);
  standNeck.position.set(0, 0.11, 0.04);
  pcGroup.add(standNeck);
  const bezel = new THREE.Mesh(new THREE.BoxGeometry(0.68, 0.42, 0.04), black);
  bezel.position.set(0, 0.34, 0.01);
  pcGroup.add(bezel);

  // Unlit self-glowing screen via lightweight MeshBasicMaterial
  const screenMat = new THREE.MeshBasicMaterial({ map: tex.pcScreen });
  const screenFront = new THREE.Mesh(new THREE.PlaneGeometry(0.62, 0.36), screenMat);
  screenFront.position.set(0, 0.34, 0.032);
  pcGroup.add(screenFront);

  const screenBack = new THREE.Mesh(new THREE.PlaneGeometry(0.62, 0.36), screenMat);
  screenBack.position.set(0, 0.34, -0.012);
  screenBack.rotation.y = Math.PI;
  pcGroup.add(screenBack);

  // PC Tower
  const tower = new THREE.Mesh(new THREE.BoxGeometry(0.2, 0.42, 0.36), lambertMat(0x263040));
  tower.position.set(-0.56, 0.21, -0.02);
  pcGroup.add(tower);
  const led = new THREE.Mesh(
    new THREE.BoxGeometry(0.04, 0.015, 0.01),
    new THREE.MeshBasicMaterial({ color: 0x38bdf8 })
  );
  led.position.set(-0.56, 0.34, 0.165);
  pcGroup.add(led);

  // Keyboard & mouse
  const kb = new THREE.Mesh(new THREE.BoxGeometry(0.42, 0.02, 0.14), lambertMat(0x334155));
  kb.position.set(0.0, 0.01, -0.26);
  pcGroup.add(kb);
  const mouse = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.025, 0.1), black);
  mouse.position.set(0.32, 0.012, -0.26);
  pcGroup.add(mouse);

  // Invisible generous raycast target for PC
  const pcHitMesh = new THREE.Mesh(
    new THREE.BoxGeometry(1.15, 0.72, 0.75),
    new THREE.MeshBasicMaterial({ visible: false })
  );
  pcHitMesh.position.set(-0.1, 0.32, -0.05);
  pcHitMesh.userData = { targetType: 'pc', label: 'Buka PC' };
  pcGroup.add(pcHitMesh);

  g.add(pcGroup);

  // Office Chair behind counter
  const chair = buildChair(0x1e293b);
  chair.position.set(0.0, 0, -1.05);
  g.add(chair);

  return { group: g, pcHitMesh, bodyGroup };
}

export function buildSofa(blobTex?: THREE.Texture): THREE.Group {
  const g = new THREE.Group();
  const fabric = lambertMat(0x3e626a);
  const cushion = lambertMat(0x4b747d);
  const legs = lambertMat(0x4b3320);

  const base = new THREE.Mesh(new THREE.BoxGeometry(2.35, 0.34, 0.92), fabric);
  base.position.set(0, 0.28, 0);
  g.add(base);

  const back = new THREE.Mesh(new THREE.BoxGeometry(2.35, 0.52, 0.2), fabric);
  back.position.set(0, 0.62, -0.36);
  g.add(back);

  const armL = new THREE.Mesh(new THREE.BoxGeometry(0.18, 0.44, 0.92), fabric);
  armL.position.set(-1.1, 0.48, 0);
  g.add(armL);
  const armR = armL.clone();
  armR.position.x = 1.1;
  g.add(armR);

  for (let i = -1; i <= 1; i++) {
    const seat = new THREE.Mesh(new THREE.BoxGeometry(0.66, 0.12, 0.68), cushion);
    seat.position.set(i * 0.68, 0.48, 0.06);
    g.add(seat);
  }
  const p1 = new THREE.Mesh(new THREE.BoxGeometry(0.32, 0.32, 0.1), lambertMat(0xd4a656));
  p1.position.set(-0.78, 0.66, -0.18);
  p1.rotation.z = 0.2;
  g.add(p1);
  const p2 = p1.clone();
  p2.position.x = 0.78;
  p2.rotation.z = -0.2;
  g.add(p2);

  [[-1.0, -0.34], [1.0, -0.34], [-1.0, 0.34], [1.0, 0.34]].forEach(([lx, lz]) => {
    const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.025, 0.14, 6), legs);
    leg.position.set(lx, 0.07, lz);
    g.add(leg);
  });

  if (blobTex) {
    g.add(createContactShadow(0.95, blobTex, 1.55, 0.72));
  }
  return g;
}

export function buildArmchair(blobTex?: THREE.Texture): THREE.Group {
  const g = new THREE.Group();
  const fabric = lambertMat(0x526e75);
  const legs = lambertMat(0x4b3320);
  const base = new THREE.Mesh(new THREE.BoxGeometry(0.86, 0.34, 0.84), fabric);
  base.position.set(0, 0.28, 0);
  g.add(base);
  const back = new THREE.Mesh(new THREE.BoxGeometry(0.86, 0.48, 0.18), fabric);
  back.position.set(0, 0.6, -0.33);
  g.add(back);
  const armL = new THREE.Mesh(new THREE.BoxGeometry(0.14, 0.4, 0.84), fabric);
  armL.position.set(-0.37, 0.46, 0);
  g.add(armL);
  const armR = armL.clone();
  armR.position.x = 0.37;
  g.add(armR);
  [[-0.32, -0.3], [0.32, -0.3], [-0.32, 0.3], [0.32, 0.3]].forEach(([lx, lz]) => {
    const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.02, 0.14, 6), legs);
    leg.position.set(lx, 0.07, lz);
    g.add(leg);
  });
  if (blobTex) {
    g.add(createContactShadow(0.68, blobTex));
  }
  return g;
}

export function buildCoffeeTable(blobTex?: THREE.Texture): THREE.Group {
  const g = new THREE.Group();
  const top = new THREE.Mesh(new THREE.BoxGeometry(1.35, 0.06, 0.72), lambertMat(0x7c5333));
  top.position.set(0, 0.42, 0);
  g.add(top);
  const shelf = new THREE.Mesh(new THREE.BoxGeometry(1.18, 0.04, 0.56), lambertMat(0x5b3b24));
  shelf.position.set(0, 0.16, 0);
  g.add(shelf);
  const legMat = lambertMat(0x27272a);
  [[-0.6, -0.3], [0.6, -0.3], [-0.6, 0.3], [0.6, 0.3]].forEach(([lx, lz]) => {
    const leg = new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.42, 0.05), legMat);
    leg.position.set(lx, 0.21, lz);
    g.add(leg);
  });
  const vase = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.08, 0.16, 8), lambertMat(0xf4efe6));
  vase.position.set(0.2, 0.53, 0);
  g.add(vase);
  if (blobTex) {
    g.add(createContactShadow(0.65, blobTex, 1.35, 0.8));
  }
  return g;
}

export function buildChair(seatColor = 0x7a5436): THREE.Group {
  const g = new THREE.Group();
  const legMat = lambertMat(0x2f2924);
  const seatMat = lambertMat(seatColor);
  const seat = new THREE.Mesh(new THREE.BoxGeometry(0.46, 0.06, 0.44), seatMat);
  seat.position.set(0, 0.46, 0);
  g.add(seat);
  const back = new THREE.Mesh(new THREE.BoxGeometry(0.46, 0.44, 0.05), seatMat);
  back.position.set(0, 0.7, -0.2);
  g.add(back);
  [[-0.19, -0.18], [0.19, -0.18], [-0.19, 0.18], [0.19, 0.18]].forEach(([lx, lz]) => {
    const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.022, 0.018, 0.46, 6), legMat);
    leg.position.set(lx, 0.23, lz);
    g.add(leg);
  });
  return g;
}

export function buildPlant(scale = 1, blobTex?: THREE.Texture): THREE.Group {
  const g = new THREE.Group();
  const pot = new THREE.Mesh(new THREE.CylinderGeometry(0.26, 0.19, 0.46, 8), lambertMat(0xd6c7b2));
  pot.position.set(0, 0.23, 0);
  g.add(pot);
  const soil = new THREE.Mesh(new THREE.CylinderGeometry(0.23, 0.23, 0.04, 8), lambertMat(0x4a3828));
  soil.position.set(0, 0.45, 0);
  g.add(soil);
  const stem = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.04, 0.72, 6), lambertMat(0x5c4028));
  stem.position.set(0, 0.78, 0);
  g.add(stem);
  const leafMat1 = lambertMat(0x2f6b47);
  const leafMat2 = lambertMat(0x3f8257);
  for (let i = 0; i < 7; i++) {
    const a = (i / 7) * Math.PI * 2;
    const h = 0.72 + (i % 3) * 0.24;
    const r = 0.18 + (i % 2) * 0.11;
    const leaf = new THREE.Mesh(new THREE.DodecahedronGeometry(0.18 + (i % 2) * 0.05, 0), i % 2 === 0 ? leafMat1 : leafMat2);
    leaf.position.set(Math.cos(a) * r, h, Math.sin(a) * r);
    leaf.scale.set(1.2, 0.55, 0.9);
    leaf.rotation.y = -a;
    g.add(leaf);
  }
  if (blobTex) {
    g.add(createContactShadow(0.45, blobTex));
  }
  g.scale.setScalar(scale);
  return g;
}

export function buildAircond(working: boolean): THREE.Group {
  const g = new THREE.Group();
  const body = new THREE.Mesh(
    new THREE.BoxGeometry(0.96, 0.28, 0.22),
    lambertMat(working ? 0xf8fafc : 0x9b9b94)
  );
  g.add(body);
  const vent = new THREE.Mesh(new THREE.BoxGeometry(0.84, 0.06, 0.06), lambertMat(working ? 0x334155 : 0x1c1917));
  vent.position.set(0, -0.09, 0.1);
  g.add(vent);
  // LED emissive status: bright green when active, dull dark when broken
  const led = new THREE.Mesh(
    new THREE.BoxGeometry(0.08, 0.02, 0.015),
    new THREE.MeshBasicMaterial({ color: working ? 0x10b981 : 0x57534e })
  );
  led.position.set(0.36, 0.07, 0.115);
  g.add(led);
  return g;
}

// Section 3.1 & 15: Emissive ceiling light + soft glow halo (no real-time PointLight!)
export function buildCeilingLight(hasBulb: boolean, broken: boolean, lampGlowTex?: THREE.Texture): THREE.Group {
  const g = new THREE.Group();
  const ring = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.24, 0.06, 10), lambertMat(0xd4d4d8));
  ring.position.y = -0.03;
  g.add(ring);

  if (hasBulb) {
    const bulbMat = broken
      ? lambertMat(0x52525b)
      : new THREE.MeshBasicMaterial({ color: 0xfff8dc });
    const dome = new THREE.Mesh(
      new THREE.SphereGeometry(0.16, 10, 8, 0, Math.PI * 2, 0, Math.PI / 2),
      bulbMat
    );
    dome.rotation.x = Math.PI;
    dome.position.y = -0.06;
    g.add(dome);

    if (!broken && lampGlowTex) {
      const halo = new THREE.Mesh(
        new THREE.PlaneGeometry(1.75, 1.75),
        new THREE.MeshBasicMaterial({
          map: lampGlowTex,
          transparent: true,
          opacity: 0.55,
          depthWrite: false,
        })
      );
      halo.rotation.x = Math.PI / 2;
      halo.position.y = -0.07;
      g.add(halo);
    }
  } else {
    // Empty bare socket for Bilik 4 & 6
    const socket = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.05, 0.09, 8), lambertMat(0x27272a));
    socket.position.y = -0.09;
    g.add(socket);
  }
  return g;
}

export function buildDeliveryBox(box: DeliveryBox, tex: TextureBundle): THREE.Group {
  const g = new THREE.Group();
  const dims: Record<BoxSize, [number, number, number]> = {
    small: [0.46, 0.36, 0.46],
    medium: [0.76, 0.58, 0.64],
    large: [1.12, 0.72, 0.86],
  };
  const [w, h, d] = dims[box.boxSize];
  const mat = new THREE.MeshLambertMaterial({
    map: tex.cardboard,
    color: 0xffffff,
  });
  const mesh = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat);
  mesh.position.y = h / 2;
  g.add(mesh);

  const tape = new THREE.Mesh(new THREE.BoxGeometry(w + 0.01, 0.015, 0.08), lambertMat(0xe5cfa0));
  tape.position.y = h + 0.004;
  g.add(tape);

  g.add(createContactShadow(Math.max(w, d) * 0.65, tex.blobShadow));
  return g;
}

export function buildTrashBin(blobTex?: THREE.Texture): THREE.Group {
  const g = new THREE.Group();
  const body = new THREE.Mesh(new THREE.CylinderGeometry(0.28, 0.24, 0.72, 10), lambertMat(0x334155));
  body.position.y = 0.36;
  g.add(body);
  const rim = new THREE.Mesh(new THREE.TorusGeometry(0.27, 0.03, 6, 12), lambertMat(0x0f172a));
  rim.rotation.x = Math.PI / 2;
  rim.position.y = 0.72;
  g.add(rim);
  if (blobTex) g.add(createContactShadow(0.4, blobTex));
  return g;
}

function buildBilik1Prop(prop: PlacedProp, tex: TextureBundle): THREE.Group | null {
  const g = new THREE.Group();
  const oakWood = new THREE.MeshStandardMaterial({ color: 0x7c5434, roughness: 0.62, metalness: 0.04 });
  const darkOak = new THREE.MeshStandardMaterial({ color: 0x4f3520, roughness: 0.58, metalness: 0.05 });
  const brass = new THREE.MeshStandardMaterial({ color: 0xc89d54, roughness: 0.3, metalness: 0.8 });
  const linen = new THREE.MeshStandardMaterial({ color: 0xf4f0e8, roughness: 0.92, metalness: 0.0 });
  const pillowMat = new THREE.MeshStandardMaterial({ color: 0xfaf7f2, roughness: 0.88, metalness: 0.0 });
  const sageBlanket = new THREE.MeshStandardMaterial({
    color: prop.dirty || prop.unmade ? 0x7c7464 : 0x4a7365,
    roughness: 0.9,
    metalness: 0.0,
  });

  switch (prop.kind) {
    case 'bed_queen': {
      const w = 1.66;
      const len = 2.04;
      // Soft radial blob shadow 0.005m above floor
      g.add(createContactShadow(1.02, tex.blobShadow, 1.05, 1.18));

      // 4 tapered cylindrical legs
      const legGeo = new THREE.CylinderGeometry(0.046, 0.03, 0.14, 8);
      [
        [-w / 2 + 0.11, -len / 2 + 0.11],
        [w / 2 - 0.11, -len / 2 + 0.11],
        [-w / 2 + 0.11, len / 2 - 0.11],
        [w / 2 - 0.11, len / 2 - 0.11],
      ].forEach(([lx, lz]) => {
        const leg = new THREE.Mesh(legGeo, darkOak);
        leg.position.set(lx, 0.07, lz);
        g.add(leg);
      });

      // Wooden bed frame (RoundedBoxGeometry radius 0.03)
      const frame = new THREE.Mesh(roundedBox(w, 0.22, len, 0.03), oakWood);
      frame.position.y = 0.23;
      g.add(frame);

      // Headboard (radius 0.03)
      const hb = new THREE.Mesh(roundedBox(w + 0.06, 0.96, 0.11, 0.03), oakWood);
      hb.position.set(0, 0.56, -len / 2 + 0.055);
      g.add(hb);

      // Subtle upholstered headboard cushion panel
      const hbPad = new THREE.Mesh(roundedBox(w - 0.16, 0.56, 0.05, 0.025), sageBlanket);
      hbPad.position.set(0, 0.72, -len / 2 + 0.125);
      g.add(hbPad);

      // Thick rounded mattress (radius 0.08)
      const mattress = new THREE.Mesh(roundedBox(w - 0.08, 0.26, len - 0.12, 0.08), linen);
      mattress.position.set(0, 0.44, 0.02);
      g.add(mattress);

      // 2 puffy pillows (radius 0.07)
      const pGeo = roundedBox(0.58, 0.18, 0.38, 0.07);
      [-0.36, 0.36].forEach((px, idx) => {
        const pillow = new THREE.Mesh(pGeo, pillowMat);
        pillow.position.set(px, 0.62, -0.62);
        pillow.rotation.x = 0.14;
        if (prop.unmade) pillow.rotation.z = idx === 0 ? 0.18 : -0.14;
        g.add(pillow);
      });

      // Draped blanket overhanging slightly on left, right, and foot edge
      const bTop = new THREE.Mesh(roundedBox(w + 0.06, 0.07, 1.18, 0.03), sageBlanket);
      bTop.position.set(0, 0.575, 0.36);
      if (prop.unmade) {
        bTop.rotation.y = 0.18;
        bTop.position.x = 0.06;
      }
      g.add(bTop);

      // Draped side overhangs (left & right)
      const sideFlapGeo = roundedBox(0.065, 0.3, 1.14, 0.025);
      const leftFlap = new THREE.Mesh(sideFlapGeo, sageBlanket);
      leftFlap.position.set(-w / 2 - 0.015, 0.455, 0.36);
      leftFlap.rotation.z = 0.12;
      g.add(leftFlap);
      const rightFlap = new THREE.Mesh(sideFlapGeo, sageBlanket);
      rightFlap.position.set(w / 2 + 0.015, 0.455, 0.36);
      rightFlap.rotation.z = -0.12;
      g.add(rightFlap);

      // Draped foot overhang
      const footFlap = new THREE.Mesh(roundedBox(w + 0.04, 0.28, 0.065, 0.025), sageBlanket);
      footFlap.position.set(0, 0.455, 0.96);
      footFlap.rotation.x = 0.1;
      g.add(footFlap);

      // Folded cream bed runner stripe near head of blanket
      const fold = new THREE.Mesh(roundedBox(w + 0.08, 0.045, 0.24, 0.02), pillowMat);
      fold.position.set(0, 0.605, -0.12);
      g.add(fold);

      return g;
    }

    case 'desk': {
      g.add(createContactShadow(0.72, tex.blobShadow, 1.16, 0.68));
      // Rounded desk top (radius 0.02)
      const top = new THREE.Mesh(roundedBox(1.26, 0.06, 0.64, 0.02), oakWood);
      top.position.set(0, 0.74, 0);
      g.add(top);

      // 4 tapered cylindrical legs
      const legGeo = new THREE.CylinderGeometry(0.032, 0.019, 0.72, 8);
      [
        [-0.55, -0.24],
        [0.55, -0.24],
        [-0.55, 0.24],
        [0.55, 0.24],
      ].forEach(([lx, lz]) => {
        const leg = new THREE.Mesh(legGeo, darkOak);
        leg.position.set(lx, 0.36, lz);
        g.add(leg);
      });

      // Rounded side drawer + brass handle
      const drawer = new THREE.Mesh(roundedBox(0.38, 0.22, 0.52, 0.02), oakWood);
      drawer.position.set(0.35, 0.6, 0);
      g.add(drawer);
      const knob = new THREE.Mesh(new THREE.SphereGeometry(0.018, 8, 6), brass);
      knob.position.set(0.35, 0.6, 0.275);
      g.add(knob);
      return g;
    }

    case 'chair': {
      g.add(createContactShadow(0.38, tex.blobShadow));
      // Rounded seat & backrest (radius 0.02)
      const seat = new THREE.Mesh(roundedBox(0.48, 0.065, 0.46, 0.02), oakWood);
      seat.position.set(0, 0.45, 0);
      g.add(seat);
      const seatPad = new THREE.Mesh(roundedBox(0.42, 0.035, 0.4, 0.018), sageBlanket);
      seatPad.position.set(0, 0.495, 0);
      g.add(seatPad);
      const back = new THREE.Mesh(roundedBox(0.48, 0.44, 0.055, 0.02), oakWood);
      back.position.set(0, 0.72, -0.2);
      back.rotation.x = -0.08;
      g.add(back);

      // 4 tapered cylindrical legs
      const legGeo = new THREE.CylinderGeometry(0.025, 0.016, 0.44, 12);
      [
        [-0.18, -0.17],
        [0.18, -0.17],
        [-0.18, 0.17],
        [0.18, 0.17],
      ].forEach(([lx, lz]) => {
        const leg = new THREE.Mesh(legGeo, darkOak);
        leg.position.set(lx, 0.22, lz);
        g.add(leg);
      });
      return g;
    }

    case 'bedside_table': {
      g.add(createContactShadow(0.38, tex.blobShadow));
      const legGeo = new THREE.CylinderGeometry(0.024, 0.015, 0.14, 10);
      [
        [-0.18, -0.16],
        [0.18, -0.16],
        [-0.18, 0.16],
        [0.18, 0.16],
      ].forEach(([lx, lz]) => {
        const leg = new THREE.Mesh(legGeo, darkOak);
        leg.position.set(lx, 0.07, lz);
        g.add(leg);
      });
      const body = new THREE.Mesh(roundedBox(0.48, 0.4, 0.44, 0.02), oakWood);
      body.position.y = 0.34;
      g.add(body);
      const knob = new THREE.Mesh(new THREE.SphereGeometry(0.02, 10, 8), brass);
      knob.position.set(0, 0.38, 0.232);
      g.add(knob);
      return g;
    }

    case 'table_lamp': {
      // Base turned with LatheGeometry
      const basePts = [
        new THREE.Vector2(0.0, 0.0),
        new THREE.Vector2(0.11, 0.0),
        new THREE.Vector2(0.105, 0.025),
        new THREE.Vector2(0.065, 0.055),
        new THREE.Vector2(0.088, 0.125),
        new THREE.Vector2(0.052, 0.19),
        new THREE.Vector2(0.022, 0.22),
        new THREE.Vector2(0.018, 0.28),
      ];
      const baseGeo = new THREE.LatheGeometry(basePts, 20);
      const baseMat = new THREE.MeshStandardMaterial({ color: 0xe8dfd1, roughness: 0.34, metalness: 0.15 });
      const base = new THREE.Mesh(baseGeo, baseMat);
      g.add(base);

      // Brass neck collar
      const collar = new THREE.Mesh(new THREE.CylinderGeometry(0.026, 0.028, 0.03, 14), brass);
      collar.position.y = 0.225;
      g.add(collar);

      // Shade turned with LatheGeometry (warm emissive linen!)
      const shadePts = [
        new THREE.Vector2(0.165, 0.24),
        new THREE.Vector2(0.155, 0.31),
        new THREE.Vector2(0.132, 0.39),
        new THREE.Vector2(0.105, 0.45),
      ];
      const shadeGeo = new THREE.LatheGeometry(shadePts, 22);
      const shadeMat = new THREE.MeshStandardMaterial({
        color: 0xfff3d6,
        emissive: 0xffc978,
        emissiveIntensity: 0.72,
        roughness: 0.85,
        side: THREE.DoubleSide,
      });
      const shade = new THREE.Mesh(shadeGeo, shadeMat);
      g.add(shade);
      return g;
    }

    case 'painting': {
      const frame = new THREE.Mesh(roundedBox(0.96, 0.7, 0.05, 0.018), oakWood);
      g.add(frame);
      const art = new THREE.Mesh(
        new THREE.PlaneGeometry(0.84, 0.58),
        new THREE.MeshBasicMaterial({ map: tex.paintingModern })
      );
      art.position.z = 0.028;
      g.add(art);
      return g;
    }

    default:
      return null;
  }
}

export function buildPropModel(prop: PlacedProp, tex: TextureBundle): THREE.Group {
  if (prop.roomId === 'bilik_1' && !prop.broken) {
    const upgraded = buildBilik1Prop(prop, tex);
    if (upgraded) return upgraded;
  }

  const g = new THREE.Group();
  const brokenTint = prop.broken;
  const woodMain = lambertMat(brokenTint ? 0x625344 : 0x7b5435);
  const fabricClean = lambertMat(prop.dirty || prop.unmade ? 0x9b9282 : 0xf4f4f0);
  const blanketMat = lambertMat(
    brokenTint ? 0x5c5c58 : prop.dirty || prop.unmade ? 0x7a7060 : 0x3f7363
  );
  const ceramic = lambertMat(brokenTint ? 0x9c9890 : 0xf8fafc);
  const chrome = lambertMat(0xcbd5e1);
  const darkMetal = lambertMat(0x1f2937);

  switch (prop.kind) {
    case 'bed_single':
    case 'bed_queen': {
      const w = prop.kind === 'bed_queen' ? 1.62 : 1.08;
      const len = 2.02;
      g.add(createContactShadow(1.0, tex.blobShadow, w * 0.62, 1.15));
      const frame = new THREE.Mesh(new THREE.BoxGeometry(w, 0.26, len), woodMain);
      frame.position.y = 0.19;
      g.add(frame);
      const hb = new THREE.Mesh(new THREE.BoxGeometry(w + 0.06, 0.92, 0.1), woodMain);
      hb.position.set(0, 0.46, -len / 2 + 0.05);
      g.add(hb);
      const mattress = new THREE.Mesh(new THREE.BoxGeometry(w - 0.08, 0.22, len - 0.1), fabricClean);
      mattress.position.set(0, 0.42, 0.02);
      g.add(mattress);
      const blanket = new THREE.Mesh(new THREE.BoxGeometry(w - 0.04, 0.06, 1.05), blanketMat);
      blanket.position.set(0, 0.54, 0.42);
      if (prop.unmade || prop.broken) {
        blanket.rotation.y = 0.24;
        blanket.position.x = 0.08;
      }
      g.add(blanket);
      const pCount = prop.kind === 'bed_queen' ? 2 : 1;
      for (let i = 0; i < pCount; i++) {
        const px = pCount === 2 ? (i === 0 ? -0.36 : 0.36) : 0;
        const pillow = new THREE.Mesh(new THREE.BoxGeometry(0.56, 0.14, 0.34), fabricClean);
        pillow.position.set(px, 0.58, -0.68);
        if (prop.unmade) pillow.rotation.z = 0.18 * (i === 0 ? 1 : -1);
        g.add(pillow);
      }
      [[-w / 2 + 0.08, -len / 2 + 0.1], [w / 2 - 0.08, -len / 2 + 0.1], [-w / 2 + 0.08, len / 2 - 0.1], [w / 2 - 0.08, len / 2 - 0.1]].forEach(
        ([lx, lz]) => {
          const leg = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.12, 0.08), darkMetal);
          leg.position.set(lx, 0.06, lz);
          g.add(leg);
        }
      );
      break;
    }

    case 'bed_bunk': {
      const w = 1.05;
      const len = 1.98;
      g.add(createContactShadow(0.95, tex.blobShadow, 0.72, 1.15));
      [[-w / 2, -len / 2], [w / 2, -len / 2], [-w / 2, len / 2], [w / 2, len / 2]].forEach(([px, pz]) => {
        const post = new THREE.Mesh(new THREE.BoxGeometry(0.07, 1.72, 0.07), darkMetal);
        post.position.set(px, 0.86, pz);
        g.add(post);
      });
      [0.38, 1.24].forEach((by) => {
        const deck = new THREE.Mesh(new THREE.BoxGeometry(w, 0.08, len), darkMetal);
        deck.position.y = by;
        g.add(deck);
        const mat = new THREE.Mesh(new THREE.BoxGeometry(w - 0.08, 0.16, len - 0.08), fabricClean);
        mat.position.y = by + 0.12;
        g.add(mat);
      });
      break;
    }

    case 'desk': {
      g.add(createContactShadow(0.7, tex.blobShadow, 1.15, 0.65));
      const top = new THREE.Mesh(new THREE.BoxGeometry(1.24, 0.06, 0.62), woodMain);
      top.position.set(0, 0.74, 0);
      g.add(top);
      [[-0.56, -0.25], [0.56, -0.25], [-0.56, 0.25], [0.56, 0.25]].forEach(([lx, lz]) => {
        const leg = new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.74, 0.05), darkMetal);
        leg.position.set(lx, 0.37, lz);
        g.add(leg);
      });
      const drawer = new THREE.Mesh(new THREE.BoxGeometry(0.38, 0.22, 0.52), woodMain);
      drawer.position.set(0.36, 0.59, 0);
      g.add(drawer);
      break;
    }

    case 'chair': {
      g.add(createContactShadow(0.38, tex.blobShadow));
      const ch = buildChair(brokenTint ? 0x59524c : 0x7b5435);
      if (brokenTint) ch.rotation.z = 0.28;
      g.add(ch);
      break;
    }

    case 'bedside_table': {
      g.add(createContactShadow(0.38, tex.blobShadow));
      const body = new THREE.Mesh(new THREE.BoxGeometry(0.46, 0.52, 0.42), woodMain);
      body.position.y = 0.26;
      g.add(body);
      const knob = new THREE.Mesh(new THREE.SphereGeometry(0.025, 6, 6), chrome);
      knob.position.set(0, 0.34, 0.22);
      g.add(knob);
      break;
    }

    case 'table_lamp': {
      const base = new THREE.Mesh(new THREE.CylinderGeometry(0.09, 0.11, 0.05, 8), chrome);
      base.position.y = 0.025;
      g.add(base);
      const rod = new THREE.Mesh(new THREE.CylinderGeometry(0.018, 0.018, 0.28, 6), chrome);
      rod.position.y = 0.18;
      g.add(rod);
      // Emissive shade via lightweight MeshBasicMaterial when lit
      const shadeMat = brokenTint
        ? lambertMat(0x78716c, { side: THREE.DoubleSide })
        : new THREE.MeshBasicMaterial({ color: 0xfef3c7, side: THREE.DoubleSide });
      const shade = new THREE.Mesh(
        new THREE.CylinderGeometry(0.1, 0.16, 0.2, 10, 1, true),
        shadeMat
      );
      shade.position.y = 0.34;
      g.add(shade);
      break;
    }

    case 'wardrobe': {
      g.add(createContactShadow(0.7, tex.blobShadow, 1.0, 0.65));
      const body = new THREE.Mesh(new THREE.BoxGeometry(1.15, 1.92, 0.56), woodMain);
      body.position.y = 0.96;
      g.add(body);
      const seam = new THREE.Mesh(new THREE.BoxGeometry(0.02, 1.8, 0.02), darkMetal);
      seam.position.set(0, 0.96, 0.285);
      g.add(seam);
      [-0.08, 0.08].forEach((hx) => {
        const h = new THREE.Mesh(new THREE.BoxGeometry(0.02, 0.14, 0.03), chrome);
        h.position.set(hx, 0.98, 0.3);
        g.add(h);
      });
      break;
    }

    case 'shelf': {
      g.add(createContactShadow(0.55, tex.blobShadow, 1.0, 0.55));
      [[-0.42, -0.15], [0.42, -0.15], [-0.42, 0.15], [0.42, 0.15]].forEach(([px, pz]) => {
        const post = new THREE.Mesh(new THREE.BoxGeometry(0.04, 1.55, 0.04), darkMetal);
        post.position.set(px, 0.775, pz);
        g.add(post);
      });
      [0.2, 0.65, 1.1, 1.5].forEach((sy) => {
        const board = new THREE.Mesh(new THREE.BoxGeometry(0.88, 0.035, 0.34), woodMain);
        board.position.y = sy;
        g.add(board);
      });
      break;
    }

    case 'sink': {
      const cabinet = new THREE.Mesh(new THREE.BoxGeometry(0.68, 0.76, 0.46), lambertMat(brokenTint ? 0x736f68 : 0xe2e8f0));
      cabinet.position.y = 0.38;
      g.add(cabinet);
      const basin = new THREE.Mesh(new THREE.BoxGeometry(0.64, 0.1, 0.48), ceramic);
      basin.position.y = 0.8;
      g.add(basin);
      const faucet = new THREE.Mesh(new THREE.CylinderGeometry(0.02, 0.025, 0.18, 6), chrome);
      faucet.position.set(0, 0.92, -0.16);
      g.add(faucet);
      break;
    }

    case 'toilet': {
      const base = new THREE.Mesh(new THREE.BoxGeometry(0.4, 0.38, 0.56), ceramic);
      base.position.set(0, 0.19, 0.06);
      g.add(base);
      const seat = new THREE.Mesh(new THREE.CylinderGeometry(0.2, 0.19, 0.06, 10), ceramic);
      seat.position.set(0, 0.4, 0.12);
      g.add(seat);
      const tank = new THREE.Mesh(new THREE.BoxGeometry(0.42, 0.46, 0.2), ceramic);
      tank.position.set(0, 0.56, -0.2);
      g.add(tank);
      break;
    }

    case 'shower': {
      const tray = new THREE.Mesh(new THREE.BoxGeometry(0.88, 0.08, 0.88), ceramic);
      tray.position.y = 0.04;
      g.add(tray);
      const pipe = new THREE.Mesh(new THREE.CylinderGeometry(0.02, 0.02, 1.95, 6), chrome);
      pipe.position.set(0, 1.0, -0.36);
      g.add(pipe);
      const head = new THREE.Mesh(new THREE.CylinderGeometry(0.09, 0.04, 0.05, 8), chrome);
      head.position.set(0, 1.92, -0.18);
      g.add(head);
      const glass = new THREE.Mesh(
        new THREE.BoxGeometry(0.04, 1.85, 0.86),
        new THREE.MeshBasicMaterial({ color: 0xdbeafe, transparent: true, opacity: 0.32, depthWrite: false })
      );
      glass.position.set(0.43, 0.96, 0);
      g.add(glass);
      break;
    }

    case 'mirror':
    case 'mirror_replace': {
      const frame = new THREE.Mesh(new THREE.BoxGeometry(0.76, 0.96, 0.04), lambertMat(0x475569));
      g.add(frame);
      const pane = new THREE.Mesh(
        new THREE.PlaneGeometry(0.68, 0.88),
        new THREE.MeshBasicMaterial({
          map: prop.broken ? tex.mirrorCracked : tex.mirrorClean,
        })
      );
      pane.position.z = 0.024;
      g.add(pane);
      break;
    }

    case 'painting': {
      const frame = new THREE.Mesh(new THREE.BoxGeometry(0.92, 0.66, 0.04), woodMain);
      g.add(frame);
      const art = new THREE.Mesh(
        new THREE.PlaneGeometry(0.82, 0.56),
        new THREE.MeshBasicMaterial({
          map: prop.id.includes('b1') ? tex.paintingModern : tex.paintingNature,
        })
      );
      art.position.z = 0.024;
      g.add(art);
      break;
    }

    case 'plant': {
      g.add(buildPlant(0.82, tex.blobShadow));
      break;
    }

    case 'rug': {
      const rug = new THREE.Mesh(new THREE.BoxGeometry(1.75, 0.02, 1.15), lambertMat(0x6c807c));
      rug.position.y = 0.015;
      g.add(rug);
      break;
    }

    case 'tv': {
      const screen = new THREE.Mesh(new THREE.BoxGeometry(1.06, 0.62, 0.05), lambertMat(0x0f172a));
      screen.position.y = 0.42;
      g.add(screen);
      const stand = new THREE.Mesh(new THREE.BoxGeometry(0.42, 0.04, 0.22), darkMetal);
      stand.position.y = 0.02;
      g.add(stand);
      const neck = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.14, 0.04), darkMetal);
      neck.position.y = 0.09;
      g.add(neck);
      break;
    }

    case 'pc_setup': {
      const deskTop = new THREE.Mesh(new THREE.BoxGeometry(0.68, 0.4, 0.04), darkMetal);
      deskTop.position.set(0, 0.34, 0);
      g.add(deskTop);
      const scr = new THREE.Mesh(
        new THREE.PlaneGeometry(0.62, 0.34),
        new THREE.MeshBasicMaterial({ map: tex.pcScreen })
      );
      scr.position.set(0, 0.34, 0.024);
      g.add(scr);
      const tower = new THREE.Mesh(new THREE.BoxGeometry(0.2, 0.38, 0.36), darkMetal);
      tower.position.set(-0.5, 0.19, 0);
      g.add(tower);
      const kb = new THREE.Mesh(new THREE.BoxGeometry(0.38, 0.02, 0.14), lambertMat(0x334155));
      kb.position.set(0, 0.02, 0.22);
      g.add(kb);
      break;
    }

    case 'laptop': {
      const base = new THREE.Mesh(new THREE.BoxGeometry(0.36, 0.02, 0.25), chrome);
      base.position.y = 0.015;
      g.add(base);
      const lid = new THREE.Mesh(new THREE.BoxGeometry(0.36, 0.24, 0.018), chrome);
      lid.position.set(0, 0.13, -0.12);
      lid.rotation.x = -0.22;
      g.add(lid);
      break;
    }

    case 'fridge': {
      g.add(createContactShadow(0.42, tex.blobShadow));
      const body = new THREE.Mesh(new THREE.BoxGeometry(0.54, 0.72, 0.52), lambertMat(0xe2e8f0));
      body.position.y = 0.36;
      g.add(body);
      const handle = new THREE.Mesh(new THREE.BoxGeometry(0.03, 0.24, 0.04), chrome);
      handle.position.set(0.2, 0.46, 0.28);
      g.add(handle);
      break;
    }

    case 'microwave': {
      const body = new THREE.Mesh(new THREE.BoxGeometry(0.48, 0.3, 0.36), lambertMat(0xe5e7eb));
      body.position.y = 0.15;
      g.add(body);
      const win = new THREE.Mesh(new THREE.BoxGeometry(0.3, 0.18, 0.02), lambertMat(0x111827));
      win.position.set(-0.05, 0.15, 0.185);
      g.add(win);
      break;
    }

    case 'kettle': {
      const body = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.1, 0.22, 8), chrome);
      body.position.y = 0.11;
      g.add(body);
      break;
    }

    case 'fan': {
      g.add(createContactShadow(0.32, tex.blobShadow));
      const base = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.24, 0.05, 8), darkMetal);
      base.position.y = 0.025;
      g.add(base);
      const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.025, 0.025, 1.05, 6), darkMetal);
      pole.position.y = 0.55;
      g.add(pole);
      const cage = new THREE.Mesh(new THREE.TorusGeometry(0.22, 0.02, 6, 12), chrome);
      cage.position.set(0, 1.12, 0.05);
      g.add(cage);
      break;
    }

    case 'safe_box': {
      const body = new THREE.Mesh(new THREE.BoxGeometry(0.42, 0.32, 0.36), darkMetal);
      body.position.y = 0.16;
      g.add(body);
      const dial = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.06, 0.02, 8), chrome);
      dial.rotation.x = Math.PI / 2;
      dial.position.set(0.06, 0.16, 0.19);
      g.add(dial);
      break;
    }

    case 'router': {
      const body = new THREE.Mesh(new THREE.BoxGeometry(0.24, 0.04, 0.16), darkMetal);
      body.position.y = 0.02;
      g.add(body);
      [-0.08, 0.08].forEach((ax) => {
        const ant = new THREE.Mesh(new THREE.CylinderGeometry(0.008, 0.008, 0.14, 5), darkMetal);
        ant.position.set(ax, 0.1, -0.06);
        g.add(ant);
      });
      break;
    }

    case 'trash_bag': {
      g.add(createContactShadow(0.38, tex.blobShadow));
      const bag = new THREE.Mesh(new THREE.DodecahedronGeometry(0.24, 0), lambertMat(0x27272a));
      bag.position.y = 0.2;
      bag.scale.set(1.1, 0.85, 1.0);
      g.add(bag);
      const paper = new THREE.Mesh(new THREE.BoxGeometry(0.22, 0.02, 0.18), lambertMat(0xe5e0d5));
      paper.position.set(0.28, 0.015, 0.15);
      paper.rotation.y = 0.6;
      g.add(paper);
      break;
    }

    case 'broom_mop': {
      const stick = new THREE.Mesh(new THREE.CylinderGeometry(0.018, 0.018, 1.35, 6), lambertMat(0x9a6d42));
      stick.position.y = 0.68;
      g.add(stick);
      const head = new THREE.Mesh(new THREE.BoxGeometry(0.32, 0.09, 0.1), lambertMat(0x1e40af));
      head.position.y = 0.045;
      g.add(head);
      break;
    }

    default: {
      g.add(createContactShadow(0.34, tex.blobShadow));
      const box = new THREE.Mesh(new THREE.BoxGeometry(0.42, 0.16, 0.34), lambertMat(0xeef2f6));
      box.position.y = 0.08;
      g.add(box);
      const band = new THREE.Mesh(new THREE.BoxGeometry(0.44, 0.04, 0.12), lambertMat(0x0f766e));
      band.position.y = 0.09;
      g.add(band);
      break;
    }
  }

  return g;
}
