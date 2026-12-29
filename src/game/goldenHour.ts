/**
 * "Golden hour" murah: tiada lampu baharu, tiada bayang masa nyata, tiada post-process pass.
 *
 * Tiga teknik, semuanya hampir percuma pada GPU kelas Adreno 610:
 *
 *  1. PALET LAMPU — hanya warna/intensiti lampu sedia ada (1 HemisphereLight +
 *     1 DirectionalLight) ditukar. Bilangan lampu tidak berubah, jadi shader yang
 *     sama berjalan; kos piksel tidak naik.
 *  2. GRADE DALAM SHADER SEDIA ADA — `applyGoldenGrade` menyuntik beberapa operasi ALU
 *     ke dalam fragment shader MeshStandardMaterial/MeshLambertMaterial melalui
 *     `onBeforeCompile`. Tiada render target, tiada pass tambahan, tiada sampel tekstur
 *     baharu. Satu uniform dikongsi semua bahan, jadi menghidup/mematikan grade ialah
 *     satu tulisan nilai — tiada kompil semula shader.
 *  3. SUMBER CAHAYA PALSU — kolam cahaya (instanced quad aditif) di bawah setiap
 *     lekapan siling, dan limpahan matahari di pintu masuk kaca. Ia lukisan lutsinar,
 *     bukan lampu: tiada pengiraan pencahayaan, tiada bayang.
 *
 * Vignette gelap dibuat dengan lapisan CSS (radial-gradient), kos GPU = 0.
 */

import * as THREE from 'three';

export interface GoldenPalette {
  /** Warna matahari rendah (jam 6:40 petang). */
  sunColor: number;
  sunIntensity: number;
  sunPosition: [number, number, number];
  hemiSky: number;
  hemiGround: number;
  hemiIntensity: number;
  exposure: number;
  envIntensity: number;
  background: number;
  fog: number;
  fogNear: number;
  fogFar: number;
  /** Warna "cahaya palsu" (kolam + limpahan pintu). */
  lampGlow: number;
  sunWash: number;
}

/** Palet siang asal — untuk A/B dan untuk tetapan "Golden hour: mati". */
export const DAYLIGHT_PALETTE: GoldenPalette = {
  sunColor: 0xfff1dd,
  sunIntensity: 1.2,
  sunPosition: [-6, 12, 8],
  hemiSky: 0xfff4e6,
  hemiGround: 0x5a4a3a,
  hemiIntensity: 0.6,
  exposure: 1.0,
  envIntensity: 0.5,
  background: 0xdfd8cd,
  // Sama seperti kabus asal enjin supaya mematikan golden hour benar-benar pulih ke siang.
  fog: 0xdfd8cd,
  fogNear: 16,
  fogFar: 40,
  lampGlow: 0xfff2c8,
  sunWash: 0xfff2c8,
};

/** Golden hour: matahari rendah dari barat daya, bayang dalam warna coklat-sejuk. */
export const GOLDEN_PALETTE: GoldenPalette = {
  sunColor: 0xffb070,
  sunIntensity: 1.8,
  // Rendah (y=4.5) dan jauh ke barat daya: arah cahaya panjang, bukan lampu siling.
  sunPosition: [-17, 4.5, 15],
  hemiSky: 0xffd6a3,
  hemiGround: 0x241811,
  hemiIntensity: 0.50,
  exposure: 0.9,
  envIntensity: 0.30,
  background: 0x120c08,
  fog: 0x1d130c,
  fogNear: 18,
  fogFar: 52,
  lampGlow: 0xffc271,
  sunWash: 0xffd9a0,
};

/**
 * Uniform dikongsi SEMUA bahan yang di-grade. Menukar nilai ini menghidup/mematikan
 * grade tanpa kompil semula shader dan tanpa melawat setiap bahan.
 */
export const goldenUniforms = {
  uGoldenOn: { value: 1 },
};

const GRADE_CHUNK_MARK = 'golden_grade';

const GRADE_GLSL = `
  uniform float uGoldenOn;
  vec3 goldenGrade(vec3 c) {
    if (uGoldenOn < 0.5) return c;
    float l = dot(c, vec3(0.2126, 0.7152, 0.0722));
    // 1) kontras S + sedikit angkat hitam gaya filem (bayang tidak jadi hitam mati)
    c = clamp((c - 0.5) * 1.18 + 0.5, 0.0, 4.0);
    c = c * 0.95 + 0.018;
    // 2) highlight hangat, bayang sejuk-coklat
    vec3 warm = vec3(1.10, 0.985, 0.82);
    vec3 cool = vec3(0.93, 0.955, 1.03);
    c *= mix(cool, warm, smoothstep(0.05, 0.62, l));
    // 3) bayang kurang tepu (kulit/kayu kekal hidup di highlight)
    float l2 = dot(c, vec3(0.2126, 0.7152, 0.0722));
    c = mix(vec3(l2), c, mix(0.78, 1.0, smoothstep(0.0, 0.42, l2)));
    return c;
  }
`;

/**
 * Suntik grade ke dalam shader bahan. Selamat dipanggil berulang kali.
 * Bahan asas (MeshBasicMaterial — halo, kolam cahaya) SENGAJA tidak di-grade supaya
 * sumber cahaya palsu kekal terang.
 */
export function applyGoldenGrade(material: THREE.Material): boolean {
  const mat = material as THREE.MeshStandardMaterial;
  if (!(mat as unknown as { isMeshStandardMaterial?: boolean }).isMeshStandardMaterial &&
      !(mat as unknown as { isMeshLambertMaterial?: boolean }).isMeshLambertMaterial &&
      !(mat as unknown as { isMeshPhysicalMaterial?: boolean }).isMeshPhysicalMaterial) {
    return false;
  }
  if (mat.userData?.[GRADE_CHUNK_MARK]) return false;
  mat.userData = mat.userData || {};
  mat.userData[GRADE_CHUNK_MARK] = true;

  const previous = mat.onBeforeCompile;
  mat.onBeforeCompile = (shader, renderer) => {
    previous?.call(mat, shader, renderer);
    shader.uniforms.uGoldenOn = goldenUniforms.uGoldenOn;
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>\n${GRADE_GLSL}`)
      .replace(
        '#include <dithering_fragment>',
        `gl_FragColor.rgb = goldenGrade(gl_FragColor.rgb);\n#include <dithering_fragment>`
      );
  };
  // Program berbeza daripada bahan yang sama tanpa grade — elak tiga guna semula program salah.
  const baseKey = mat.customProgramCacheKey?.bind(mat);
  mat.customProgramCacheKey = () => `${baseKey ? baseKey() : ''}|golden`;
  mat.needsUpdate = true;
  return true;
}

/** Sapu grade pada semua bahan legap dalam satu subtree (idempotent). */
export function gradeScene(root: THREE.Object3D): number {
  let patched = 0;
  root.traverse((object) => {
    const mesh = object as THREE.Mesh;
    if (!mesh.isMesh || !mesh.material) return;
    const materials = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
    for (const material of materials) {
      if (!material) continue;
      if ((material as THREE.Material).transparent) continue; // halo/kolam kekal bersih
      if (applyGoldenGrade(material)) patched += 1;
    }
  });
  return patched;
}

/** Bahan kolam cahaya: aditif, tiada depth write, tiada kesan fog. */
export function createGlowMaterial(map: THREE.Texture, color: number, opacity: number): THREE.MeshBasicMaterial {
  return new THREE.MeshBasicMaterial({
    map,
    color,
    transparent: true,
    opacity,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
    fog: false,
    toneMapped: false,
  });
}

/**
 * Satu InstancedMesh untuk semua kolam cahaya di lantai — satu draw call, bukan satu
 * per lampu. Quad mendatar sedikit di atas lantai (0.012 m) supaya tidak z-fight.
 */
export function buildLightPools(
  glow: THREE.Texture,
  spots: Array<{ x: number; z: number; radius: number }>,
  color: number,
  opacity: number
): THREE.InstancedMesh {
  const geo = new THREE.PlaneGeometry(1, 1);
  geo.rotateX(-Math.PI / 2);
  const mat = createGlowMaterial(glow, color, opacity);
  const mesh = new THREE.InstancedMesh(geo, mat, Math.max(1, spots.length));
  const dummy = new THREE.Object3D();
  spots.forEach((spot, index) => {
    dummy.position.set(spot.x, 0.012, spot.z);
    dummy.rotation.set(0, 0, 0);
    dummy.scale.set(spot.radius * 2, 1, spot.radius * 2);
    dummy.updateMatrix();
    mesh.setMatrixAt(index, dummy.matrix);
  });
  mesh.instanceMatrix.needsUpdate = true;
  mesh.frustumCulled = false;
  mesh.renderOrder = 2;
  mesh.userData.fakeLightPool = true;
  return mesh;
}

/**
 * Limpahan matahari di pintu masuk kaca: satu jalur mendatar di lantai (cahaya jatuh)
 * dan satu jalur menegak pada kaca (sumber). Kedua-duanya lukisan, bukan lampu.
 */
export function buildSunWash(
  glow: THREE.Texture,
  options: { x: number; z: number; width: number; depth: number; color: number }
): THREE.Group {
  const group = new THREE.Group();
  group.userData.fakeSunWash = true;

  const floor = new THREE.Mesh(
    new THREE.PlaneGeometry(options.width, options.depth),
    createGlowMaterial(glow, options.color, 0.5)
  );
  floor.rotation.x = -Math.PI / 2;
  // Jalur mula sedikit di dalam kaca dan memanjang ke dalam lobi.
  floor.position.set(options.x, 0.014, options.z - options.depth / 2 + 0.4);
  floor.renderOrder = 2;
  group.add(floor);

  const pane = new THREE.Mesh(
    new THREE.PlaneGeometry(options.width * 0.92, 2.35),
    createGlowMaterial(glow, options.color, 0.34)
  );
  pane.position.set(options.x, 1.25, options.z + 0.02);
  pane.renderOrder = 1;
  group.add(pane);

  return group;
}

/** Vignette + sedikit "letterbox" lembut — CSS sahaja, kos GPU sifar. */
export function createVignette(container: HTMLElement): HTMLDivElement {
  const el = document.createElement('div');
  el.dataset.role = 'golden-vignette';
  el.style.position = 'absolute';
  el.style.inset = '0';
  el.style.pointerEvents = 'none';
  el.style.zIndex = '1';
  el.style.background =
    'radial-gradient(ellipse at 52% 45%, rgba(0,0,0,0) 38%, rgba(12,7,4,0.30) 74%, rgba(8,4,2,0.62) 100%)';
  el.style.mixBlendMode = 'multiply';
  container.appendChild(el);
  return el;
}
