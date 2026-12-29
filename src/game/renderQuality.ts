/**
 * Kualiti render (pixel ratio) — satu tuil yang benar-benar mengubah beban GPU.
 *
 * Telefon kelas rendah (Adreno 6xx/5xx, Mali-G5x, PowerVR) memang tak larat
 * `pixelRatio 1.5` + MSAA: bilangan piksel yang perlu diisi naik 2.25× ganda.
 * Jadi mesin pilih lalai yang lebih murah untuk GPU macam itu, dan pemain boleh
 * ubah sendiri dalam panel Semakan Prestasi (pilihan disimpan dalam localStorage).
 */

export type QualityLevel = 'tinggi' | 'sederhana' | 'rendah';

export const QUALITY_ORDER: QualityLevel[] = ['rendah', 'sederhana', 'tinggi'];

export const QUALITY_RATIO: Record<QualityLevel, number> = {
  rendah: 0.75,
  sederhana: 1,
  tinggi: 1.5,
};

export const QUALITY_LABEL: Record<QualityLevel, string> = {
  rendah: 'Rendah 0.75×',
  sederhana: 'Sederhana 1×',
  tinggi: 'Tinggi 1.5×',
};

const STORAGE_KEY = 'hotel3d_render_quality';

/** GPU kelas rendah yang biasa dijumpai pada telefon bajet (2020 ke bawah). */
export function isLowEndGpu(rendererName: string): boolean {
  const name = rendererName || '';
  if (/SwiftShader|llvmpipe|softpipe|Software|Basic Render/i.test(name)) return true;
  if (/Adreno\s*\(?TM\)?\s*[45]\d\d/i.test(name)) return true; // Adreno 4xx/5xx
  if (/Adreno\s*\(?TM\)?\s*6[0-3]\d/i.test(name)) return true; // Adreno 610/612/620/630
  if (/Mali-[GT]\s?[5-7]\d/i.test(name)) return true; // Mali-G51/G52/G57/G71/G76
  if (/PowerVR/i.test(name)) return true;
  return false;
}

export function pickDefaultQuality(rendererName: string, dpr: number): QualityLevel {
  if (isLowEndGpu(rendererName)) return 'sederhana';
  return dpr > 2 ? 'sederhana' : 'tinggi';
}

export function loadQuality(): QualityLevel | null {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (raw === 'rendah' || raw === 'sederhana' || raw === 'tinggi') return raw;
  } catch {
    // localStorage boleh disekat (mode peribadi) — abaikan
  }
  return null;
}

export function saveQuality(level: QualityLevel): void {
  try {
    window.localStorage.setItem(STORAGE_KEY, level);
  } catch {
    // abaikan
  }
}
