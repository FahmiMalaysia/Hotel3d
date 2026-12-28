/**
 * Standard Langkah 0 untuk bilik ujian aset CC0 (GLB & tekstur gambar).
 * Skala dunia: 1 unit Three.js = 1 meter.
 */
export const LAB_STANDARDS = {
  scaleUnit: '1 unit = 1 meter',
  roomWidth: 4.0, // paksi X: -2.0m hingga +2.0m
  roomLength: 5.0, // paksi Z: -2.5m hingga +2.5m
  roomHeight: 2.8, // paksi Y: 0.0m hingga 2.8m
  slabThickness: 0.15, // tebal dinding, lantai & siling (BoxGeometry)
  eyeHeight: 1.62,
  maxPropTriangles: 500, // [cadangan] had poligon bagi katil / kerusi
  licensePolicy: 'CC0 / Public Domain sahaja',
} as const;

/**
 * Palet 5 warna tetap untuk keseluruhan persekitaran ujian (hangat minimalis).
 */
export const LAB_PALETTE = {
  creamWarm: 0xf4efe6, // Krim Hangat — dinding & siling
  oakWood: 0xb98b5e, // Kayu Oak — lantai & kemasan pintu
  stoneGray: 0x6b7075, // Kelabu Batu — bingkai & neutral
  sageGreen: 0x5e7e70, // Hijau Sage — penanda sah & tindakan
  brassGold: 0xc89d54, // Emas Loyang — aksen kecil
} as const;

export const LAB_PALETTE_HEX = {
  creamWarm: '#F4EFE6',
  oakWood: '#B98B5E',
  stoneGray: '#6B7075',
  sageGreen: '#5E7E70',
  brassGold: '#C89D54',
} as const;
