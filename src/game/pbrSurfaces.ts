/**
 * Pustaka tekstur PBR termampat untuk arkitektur (lantai / dinding / siling).
 *
 * Setiap set ada tiga peta WebP yang dijana oleh `tools/texgen/pbr_gen.py`:
 *   <nama>_diff.webp     albedo (sRGB)
 *   <nama>_nor_gl.webp   normal map (linear, OpenGL / three.js)
 *   <nama>_rough.webp    roughness (linear, tiada untuk siling)
 *
 * Semua peta dijana secara periodik (FFT + jarak toroidal), jadi ia berulang tepat
 * pada tepi — tiada garis "terputus" bila diulang. Tetapi berulang tepat sahaja belum
 * cukup: kalau setiap satah membawa UV 0..1 sendiri, dua satah bersebelahan akan
 * memulakan corak di titik berbeza dan sambungannya tetap nampak. Sebab itu setiap
 * mesh arkitektur diberi UV dalam **ruang dunia** (`applyWorldSpaceUV`), jadi corak
 * bersambung merentas satah dan skala jubin sentiasa betul dalam meter.
 */

import * as THREE from 'three';
import { assetUrl } from './assetUrl';

export type SurfaceName =
  | 'lantai_bilik'
  | 'lantai_bilik_kotor'
  | 'lantai_kosong'
  | 'lantai_lobi'
  | 'lantai_laluan'
  | 'dinding_bilik'
  | 'dinding_lobi'
  | 'dinding_laluan'
  | 'syiling_bilik'
  | 'syiling_lobi'
  | 'syiling_laluan'
  // Perabot: kaunter resepsi (papan oak atas + papan walnut hadapan)
  | 'kayu_kaunter'
  | 'kayu_kaunter_panel';

/**
 * Saiz satu ulangan dalam meter. Mesti sama dengan `tile_m` dalam
 * `public/assets/textures/pbr/index.json` (disemak oleh `npm run test:textures`).
 */
export const SURFACE_TILE_M: Record<SurfaceName, number> = {
  lantai_bilik: 1.6,
  lantai_bilik_kotor: 1.6,
  lantai_kosong: 1.2,
  lantai_lobi: 1.6,
  lantai_laluan: 1.2,
  dinding_bilik: 1.5,
  dinding_lobi: 1.8,
  dinding_laluan: 1.6,
  syiling_bilik: 2.0,
  syiling_lobi: 1.2,
  syiling_laluan: 1.2,
  kayu_kaunter: 1.2,
  kayu_kaunter_panel: 0.9,
};

export const PBR_BASE_PATH = '/assets/textures/pbr/';

/** Susunan muat: apa yang pemain nampak dahulu didahulukan. */
export const SURFACE_LOAD_ORDER: SurfaceName[] = [
  'lantai_lobi',
  'lantai_laluan',
  'dinding_lobi',
  'dinding_laluan',
  'syiling_lobi',
  'syiling_laluan',
  'kayu_kaunter',
  'kayu_kaunter_panel',
  'lantai_bilik',
  'dinding_bilik',
  'syiling_bilik',
  'lantai_bilik_kotor',
  'lantai_kosong',
];

export interface SurfaceMaps {
  map: THREE.Texture;
  normalMap: THREE.Texture | null;
  roughnessMap: THREE.Texture | null;
}

function hasRoughness(name: SurfaceName): boolean {
  return !name.startsWith('syiling');
}

/**
 * Beri mesh UV dalam ruang dunia supaya corak bersambung antara satah dan skalanya
 * dalam meter. Pemetaan dipilih ikut normal setiap bucu supaya tangan (handedness)
 * basis tangen kekal betul — kalau tidak, peta normal akan menerangi sisi yang salah.
 */
export function applyWorldSpaceUV(mesh: THREE.Mesh, tileM: number): void {
  const geo = mesh.geometry;
  const pos = geo.getAttribute('position');
  const nor = geo.getAttribute('normal');
  if (!pos || !nor) return;

  mesh.updateWorldMatrix(true, false);
  const normalMatrix = new THREE.Matrix3().getNormalMatrix(mesh.matrixWorld);

  let uv = geo.getAttribute('uv') as THREE.BufferAttribute | undefined;
  if (!uv || uv.count !== pos.count) {
    uv = new THREE.BufferAttribute(new Float32Array(pos.count * 2), 2);
    geo.setAttribute('uv', uv);
  }

  const p = new THREE.Vector3();
  const n = new THREE.Vector3();
  for (let i = 0; i < pos.count; i++) {
    p.fromBufferAttribute(pos, i).applyMatrix4(mesh.matrixWorld);
    n.fromBufferAttribute(nor, i).applyMatrix3(normalMatrix).normalize();

    const ax = Math.abs(n.x);
    const ay = Math.abs(n.y);
    const az = Math.abs(n.z);
    let u: number;
    let v: number;
    if (ay >= ax && ay >= az) {
      // lantai (+) / siling (−): du × dv mesti menghala ke normal
      u = p.x;
      v = n.y > 0 ? -p.z : p.z;
    } else if (az >= ax) {
      u = n.z > 0 ? p.x : -p.x;
      v = p.y;
    } else {
      u = n.x > 0 ? -p.z : p.z;
      v = p.y;
    }
    uv.setXY(i, u / tileM, v / tileM);
  }
  uv.needsUpdate = true;
  // Tiada lightmap/AO map yang guna uv2 — buang supaya tiada atribut basi.
  if (geo.getAttribute('uv2')) geo.deleteAttribute('uv2');
}

interface PendingLoad {
  promise: Promise<SurfaceMaps | null>;
}

export class PbrSurfaceLibrary {
  private cache = new Map<SurfaceName, SurfaceMaps>();
  private pending = new Map<SurfaceName, PendingLoad>();
  private loader = new THREE.TextureLoader();
  private aniso = 4;
  private detail = true;
  private disposed = false;
  /** URL yang gagal dimuatkan — dilaporkan dalam panel prestasi / konsol. */
  readonly failed: string[] = [];

  setAnisotropy(value: number): void {
    this.aniso = Math.max(1, Math.min(value, 4));
  }

  /**
   * `false` (kualiti rendah) memuatkan albedo sahaja: dua sampel tekstur kurang
   * setiap piksel, dan tiada muat turun normal/roughness. Rupa kekal, relief hilang.
   */
  setDetail(detail: boolean): void {
    this.detail = detail;
  }

  isDetailed(): boolean {
    return this.detail;
  }

  peek(name: SurfaceName): SurfaceMaps | null {
    return this.cache.get(name) ?? null;
  }

  stats(): { sets: number; textures: number; kb: number } {
    let textures = 0;
    let kb = 0;
    this.cache.forEach((maps) => {
      for (const tex of [maps.map, maps.normalMap, maps.roughnessMap]) {
        if (!tex) continue;
        textures += 1;
        const img = tex.image as { width?: number; height?: number } | undefined;
        const px = (img?.width ?? 0) * (img?.height ?? 0);
        // VRAM anggaran: RGBA 8-bit + 33% mipmap
        kb += (px * 4 * 1.33) / 1024;
      }
    });
    return { sets: this.cache.size, textures, kb: Math.round(kb) };
  }

  private loadTexture(name: SurfaceName, suffix: string, isColor: boolean): Promise<THREE.Texture | null> {
    return new Promise((resolve) => {
      // Cap build id: tekstur yang diganti tidak boleh disajikan dari cache/CDN lama.
      const url = assetUrl(`${PBR_BASE_PATH}${name}_${suffix}.webp`);
      this.loader.load(
        url,
        (tex) => {
          tex.colorSpace = isColor ? THREE.SRGBColorSpace : THREE.NoColorSpace;
          tex.wrapS = THREE.RepeatWrapping;
          tex.wrapT = THREE.RepeatWrapping;
          tex.repeat.set(1, 1); // skala datang dari UV ruang dunia, bukan repeat
          tex.generateMipmaps = true;
          tex.minFilter = THREE.LinearMipmapLinearFilter;
          tex.magFilter = THREE.LinearFilter;
          tex.anisotropy = this.aniso;
          tex.needsUpdate = true;
          resolve(tex);
        },
        undefined,
        () => {
          this.failed.push(url);
          resolve(null);
        }
      );
    });
  }

  load(name: SurfaceName): Promise<SurfaceMaps | null> {
    const done = this.cache.get(name);
    if (done) return Promise.resolve(done);
    const inFlight = this.pending.get(name);
    if (inFlight) return inFlight.promise;

    const promise = (async () => {
      const map = await this.loadTexture(name, 'diff', true);
      if (!map) return null;
      let normalMap: THREE.Texture | null = null;
      let roughnessMap: THREE.Texture | null = null;
      if (this.detail) {
        // Berturutan (bukan selari): satu permintaan pada satu masa mengelak puncak
        // sambungan pada telefon yang lambat, dan setiap set terus boleh dipakai.
        normalMap = await this.loadTexture(name, 'nor_gl', false);
        roughnessMap = hasRoughness(name) ? await this.loadTexture(name, 'rough', false) : null;
      }
      if (this.disposed) {
        map.dispose();
        normalMap?.dispose();
        roughnessMap?.dispose();
        return null;
      }
      const maps: SurfaceMaps = { map, normalMap, roughnessMap };
      this.cache.set(name, maps);
      this.pending.delete(name);
      return maps;
    })();

    this.pending.set(name, { promise });
    return promise;
  }

  /**
   * Naik taraf set yang sudah dimuat (mod albedo sahaja) kepada set penuh. Dipanggil
   * bila kualiti render dinaikkan dari 'rendah' — bukan semasa permainan bermula.
   */
  async upgradeToDetail(): Promise<Array<{ name: SurfaceName; maps: SurfaceMaps }>> {
    this.detail = true;
    const updated: Array<{ name: SurfaceName; maps: SurfaceMaps }> = [];
    for (const [name, maps] of Array.from(this.cache.entries())) {
      if (maps.normalMap && (maps.roughnessMap || !hasRoughness(name))) continue;
      const normalMap = await this.loadTexture(name, 'nor_gl', false);
      if (this.disposed) return updated;
      const roughnessMap = hasRoughness(name) ? await this.loadTexture(name, 'rough', false) : null;
      if (!normalMap) continue;
      maps.normalMap = normalMap;
      maps.roughnessMap = roughnessMap;
      updated.push({ name, maps });
    }
    return updated;
  }

  /** Muat berurutan ikut keutamaan, panggil `onReady` sebaik setiap set siap. */
  async loadSequential(
    names: SurfaceName[],
    onReady: (name: SurfaceName, maps: SurfaceMaps) => void
  ): Promise<void> {
    for (const name of names) {
      const maps = await this.load(name);
      if (this.disposed) return;
      if (maps) onReady(name, maps);
    }
  }

  dispose(): void {
    this.disposed = true;
    this.cache.forEach((maps) => {
      maps.map.dispose();
      maps.normalMap?.dispose();
      maps.roughnessMap?.dispose();
    });
    this.cache.clear();
    this.pending.clear();
  }
}
