// Guest skin/cloth textures, painted per box face.
//
// The old code painted ONE 512x128 sheet and let BoxGeometry map that single
// sheet onto all six faces. Result: the eyes sat in the left fifth of the face
// (a 20 px patch stretched over the whole head), the tie became two thin stripes
// and the same face was printed on the back of the skull. Everything below is
// painted at the real face size and handed to the six box faces individually.

export type Painter = (color: string, x: number, y: number, w: number, h: number) => void;

export interface GuestPaint {
  shirt: string;
  tie: string;
  pants: string;
  skin: string;
  hair: string;
}

export const TEXTURE_SIZE = 128;

/** Front of the head: symmetric eyes, brows, nose shadow, mouth. */
export function paintFaceFront(p: Painter, look: GuestPaint): void {
  p(look.skin, 0, 0, 128, 128);
  p(look.hair, 0, 0, 128, 22); // fringe
  p(look.hair, 0, 22, 12, 26); // sideburns
  p(look.hair, 116, 22, 12, 26);
  for (const x of [30, 74]) {
    p('#ffffff', x, 48, 24, 22); // eye white
    p('#20242b', x + 6, 52, 12, 15); // pupil
    p(look.hair, x - 3, 39, 30, 7); // brow
  }
  p('#00000022', 60, 66, 8, 16); // nose shadow
  p('#8a3b3b', 52, 92, 24, 6); // mouth
  p('#00000014', 52, 98, 24, 3);
}

/** Side of the head: ear + fringe, no face features. */
export function paintFaceSide(p: Painter, look: GuestPaint): void {
  p(look.skin, 0, 0, 128, 128);
  p(look.hair, 0, 0, 128, 24);
  p('#e0a86e', 52, 58, 26, 34); // ear
  p('#c98f57', 58, 64, 14, 22); // ear inner
}

/** Back of the head: hair. */
export function paintFaceBack(p: Painter, look: GuestPaint): void {
  p(look.hair, 0, 0, 128, 128);
  for (let x = 0; x < 128; x += 10) p('#00000018', x, 0, 3, 128);
}

/** Hair cap texture. */
export function paintHair(p: Painter, look: GuestPaint): void {
  p(look.hair, 0, 0, 128, 128);
  for (let x = 0; x < 128; x += 8) p('#00000020', x, 0, 3, 128);
}

/** Shirt front: collar, tie on the centre line, buttons. */
export function paintShirtFront(p: Painter, look: GuestPaint): void {
  p(look.shirt, 0, 0, 128, 128);
  p(look.shirt, 0, 0, 128, 12);
  p('#ffffff', 40, 0, 20, 26); // collar left
  p('#ffffff', 68, 0, 20, 26); // collar right
  p(look.tie, 58, 18, 14, 78); // tie, dead centre (64 px)
  p(look.tie, 54, 24, 22, 18); // knot
  p('#00000018', 64, 26, 1, 78); // placket shadow
  for (let y = 40; y < 110; y += 24) p('#ffffffcc', 62, y, 4, 4);
}

/** Shirt back: plain, with a yoke seam. */
export function paintShirtBack(p: Painter, look: GuestPaint): void {
  p(look.shirt, 0, 0, 128, 128);
  p('#00000014', 8, 30, 112, 4);
}

/** Sleeve / side of the shirt: plain with a cuff. */
export function paintShirtSide(p: Painter, look: GuestPaint): void {
  p(look.shirt, 0, 0, 128, 128);
  p('#00000012', 0, 16, 128, 5);
}

/** Trousers: belt at the top, fly shadow below it. */
export function paintPants(p: Painter, look: GuestPaint): void {
  p(look.pants, 0, 0, 128, 128);
  p('#1b1d22', 0, 0, 128, 14); // belt
  p('#00000030', 62, 14, 4, 40); // fly
  p('#00000018', 0, 60, 128, 3);
}

/** Trousers, no belt (knees / ankles). */
export function paintPantsPlain(p: Painter, look: GuestPaint): void {
  p(look.pants, 0, 0, 128, 128);
  p('#00000014', 60, 0, 4, 128);
}
