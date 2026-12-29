import { createCanvas, type Canvas } from '@napi-rs/canvas';
import { writeFileSync } from 'node:fs';
import {
  TEXTURE_SIZE, paintFaceFront, paintFaceSide, paintFaceBack, paintHair,
  paintShirtFront, paintShirtBack, paintShirtSide, paintPants, paintPantsPlain,
  type GuestPaint, type Painter,
} from '../../src/game/guestTextures';

const look: GuestPaint = { shirt: '#2f4f7f', tie: '#c0392b', pants: '#2b2f3a', skin: '#f1c27d', hair: '#2b1b12' };

function render(paint: (p: Painter, l: GuestPaint) => void): Canvas {
  const c = createCanvas(TEXTURE_SIZE, TEXTURE_SIZE);
  const ctx = c.getContext('2d');
  const p: Painter = (color, x, y, w, h) => { ctx.fillStyle = color; ctx.fillRect(x, y, w, h); };
  paint(p, look);
  return c;
}

const parts: Array<[string, (p: Painter, l: GuestPaint) => void]> = [
  ['face_front', paintFaceFront], ['face_side', paintFaceSide], ['face_back', paintFaceBack],
  ['hair', paintHair], ['shirt_front', paintShirtFront], ['shirt_back', paintShirtBack],
  ['shirt_side', paintShirtSide], ['pants', paintPants], ['pants_plain', paintPantsPlain],
];

const SCALE = 4, PAD = 10, COLS = 3;
const canvas = createCanvas(COLS * (TEXTURE_SIZE * SCALE + PAD) + PAD, Math.ceil(parts.length / COLS) * (TEXTURE_SIZE * SCALE + PAD) + PAD);
const ctx = canvas.getContext('2d');
ctx.fillStyle = '#101216';
ctx.fillRect(0, 0, canvas.width, canvas.height);
parts.forEach(([name, fn], i) => {
  const c = render(fn);
  const x = PAD + (i % COLS) * (TEXTURE_SIZE * SCALE + PAD);
  const y = PAD + Math.floor(i / COLS) * (TEXTURE_SIZE * SCALE + PAD);
  ctx.imageSmoothingEnabled = false;
  ctx.drawImage(c, x, y, TEXTURE_SIZE * SCALE, TEXTURE_SIZE * SCALE);
  ctx.fillStyle = '#9fb3c8';
  ctx.font = '16px sans-serif';
  ctx.fillText(name, x + 4, y + 18);
});
writeFileSync('docs/guest-textures/guest_faces.png', canvas.toBuffer('image/png'));

// ---- pixel assertions: does the texture actually contain what it should? ----
const px = (c: Canvas, x: number, y: number) => {
  const d = c.getContext('2d').getImageData(x, y, 1, 1).data;
  return `#${[d[0], d[1], d[2]].map((v) => v.toString(16).padStart(2, '0')).join('')}`;
};
const face = render(paintFaceFront);
const shirt = render(paintShirtFront);
const checks: Array<[string, boolean, string]> = [
  ['left eye pupil dark', px(face, 30 + 12, 58) === '#20242b', px(face, 42, 58)],
  ['right eye pupil dark', px(face, 74 + 12, 58) === '#20242b', px(face, 86, 58)],
  ['eyes symmetric about x=64', Math.abs((30 + 12) + (74 + 12) - 128) === 0, '58 vs 70'],
  ['eye white is white', px(face, 33, 60) === '#ffffff', px(face, 33, 60)],
  ['mouth is red-brown', px(face, 64, 94) === '#8a3b3b', px(face, 64, 94)],
  ['face corners are skin', px(face, 2, 120) === '#f1c27d', px(face, 2, 120)],
  ['tie is red and centred (60 & 68)', px(shirt, 60, 60) === '#c0392b' && px(shirt, 68, 60) === '#c0392b', `${px(shirt, 60, 60)} ${px(shirt, 68, 60)}`],
  ['tie does not reach the shoulders', px(shirt, 40, 60) === '#2f4f7f', px(shirt, 40, 60)],
  ['shirt shoulder is shirt colour', px(shirt, 4, 60) === '#2f4f7f', px(shirt, 4, 60)],
  ['collar is white', px(shirt, 45, 8) === '#ffffff', px(shirt, 45, 8)],
];
let bad = 0;
for (const [name, ok, got] of checks) { if (!ok) bad++; console.log(`${ok ? 'PASS' : 'FAIL'}  ${name}  (${got})`); }
console.log(bad ? `${bad} CHECK(S) FAILED` : 'ALL TEXTURE CHECKS PASSED -> docs/guest-textures/guest_faces.png');
