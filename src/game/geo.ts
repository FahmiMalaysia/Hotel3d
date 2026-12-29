import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';

/**
 * Rounded box with the cheapest segment count that still reads as rounded.
 * A 3 cm fillet is invisible past segments=1 at gameplay distance, yet
 * segments=3 costs 588 tris against 108 (segments=4 costs 972). The bilik_1 bed
 * alone was burning ~6.7k tris on fillets nobody can see.
 */
export function roundedBox(w: number, h: number, d: number, radius: number): RoundedBoxGeometry {
  const segments = radius <= 0.035 ? 1 : radius <= 0.09 ? 2 : 3;
  return new RoundedBoxGeometry(w, h, d, segments, radius);
}
