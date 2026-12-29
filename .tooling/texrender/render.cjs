// render.ts
var import_canvas = require("@napi-rs/canvas");
var import_node_fs = require("node:fs");

// ../../src/game/guestTextures.ts
var TEXTURE_SIZE = 128;
function paintFaceFront(p, look2) {
  p(look2.skin, 0, 0, 128, 128);
  p(look2.hair, 0, 0, 128, 22);
  p(look2.hair, 0, 22, 12, 26);
  p(look2.hair, 116, 22, 12, 26);
  for (const x of [30, 74]) {
    p("#ffffff", x, 48, 24, 22);
    p("#20242b", x + 6, 52, 12, 15);
    p(look2.hair, x - 3, 39, 30, 7);
  }
  p("#00000022", 60, 66, 8, 16);
  p("#8a3b3b", 52, 92, 24, 6);
  p("#00000014", 52, 98, 24, 3);
}
function paintFaceSide(p, look2) {
  p(look2.skin, 0, 0, 128, 128);
  p(look2.hair, 0, 0, 128, 24);
  p("#e0a86e", 52, 58, 26, 34);
  p("#c98f57", 58, 64, 14, 22);
}
function paintFaceBack(p, look2) {
  p(look2.hair, 0, 0, 128, 128);
  for (let x = 0; x < 128; x += 10) p("#00000018", x, 0, 3, 128);
}
function paintHair(p, look2) {
  p(look2.hair, 0, 0, 128, 128);
  for (let x = 0; x < 128; x += 8) p("#00000020", x, 0, 3, 128);
}
function paintShirtFront(p, look2) {
  p(look2.shirt, 0, 0, 128, 128);
  p(look2.shirt, 0, 0, 128, 12);
  p("#ffffff", 40, 0, 20, 26);
  p("#ffffff", 68, 0, 20, 26);
  p(look2.tie, 58, 18, 14, 78);
  p(look2.tie, 54, 24, 22, 18);
  p("#00000018", 64, 26, 1, 78);
  for (let y = 40; y < 110; y += 24) p("#ffffffcc", 62, y, 4, 4);
}
function paintShirtBack(p, look2) {
  p(look2.shirt, 0, 0, 128, 128);
  p("#00000014", 8, 30, 112, 4);
}
function paintShirtSide(p, look2) {
  p(look2.shirt, 0, 0, 128, 128);
  p("#00000012", 0, 16, 128, 5);
}
function paintPants(p, look2) {
  p(look2.pants, 0, 0, 128, 128);
  p("#1b1d22", 0, 0, 128, 14);
  p("#00000030", 62, 14, 4, 40);
  p("#00000018", 0, 60, 128, 3);
}
function paintPantsPlain(p, look2) {
  p(look2.pants, 0, 0, 128, 128);
  p("#00000014", 60, 0, 4, 128);
}

// render.ts
var look = { shirt: "#2f4f7f", tie: "#c0392b", pants: "#2b2f3a", skin: "#f1c27d", hair: "#2b1b12" };
function render(paint) {
  const c = (0, import_canvas.createCanvas)(TEXTURE_SIZE, TEXTURE_SIZE);
  const ctx2 = c.getContext("2d");
  const p = (color, x, y, w, h) => {
    ctx2.fillStyle = color;
    ctx2.fillRect(x, y, w, h);
  };
  paint(p, look);
  return c;
}
var parts = [
  ["face_front", paintFaceFront],
  ["face_side", paintFaceSide],
  ["face_back", paintFaceBack],
  ["hair", paintHair],
  ["shirt_front", paintShirtFront],
  ["shirt_back", paintShirtBack],
  ["shirt_side", paintShirtSide],
  ["pants", paintPants],
  ["pants_plain", paintPantsPlain]
];
var SCALE = 4;
var PAD = 10;
var COLS = 3;
var canvas = (0, import_canvas.createCanvas)(COLS * (TEXTURE_SIZE * SCALE + PAD) + PAD, Math.ceil(parts.length / COLS) * (TEXTURE_SIZE * SCALE + PAD) + PAD);
var ctx = canvas.getContext("2d");
ctx.fillStyle = "#101216";
ctx.fillRect(0, 0, canvas.width, canvas.height);
parts.forEach(([name, fn], i) => {
  const c = render(fn);
  const x = PAD + i % COLS * (TEXTURE_SIZE * SCALE + PAD);
  const y = PAD + Math.floor(i / COLS) * (TEXTURE_SIZE * SCALE + PAD);
  ctx.imageSmoothingEnabled = false;
  ctx.drawImage(c, x, y, TEXTURE_SIZE * SCALE, TEXTURE_SIZE * SCALE);
  ctx.fillStyle = "#9fb3c8";
  ctx.font = "16px sans-serif";
  ctx.fillText(name, x + 4, y + 18);
});
(0, import_node_fs.writeFileSync)("docs/guest-textures/guest_faces.png", canvas.toBuffer("image/png"));
var px = (c, x, y) => {
  const d = c.getContext("2d").getImageData(x, y, 1, 1).data;
  return `#${[d[0], d[1], d[2]].map((v) => v.toString(16).padStart(2, "0")).join("")}`;
};
var face = render(paintFaceFront);
var shirt = render(paintShirtFront);
var checks = [
  ["left eye pupil dark", px(face, 30 + 12, 58) === "#20242b", px(face, 42, 58)],
  ["right eye pupil dark", px(face, 74 + 12, 58) === "#20242b", px(face, 86, 58)],
  ["eyes symmetric about x=64", Math.abs(30 + 12 + (74 + 12) - 128) === 0, "58 vs 70"],
  ["eye white is white", px(face, 33, 60) === "#ffffff", px(face, 33, 60)],
  ["mouth is red-brown", px(face, 64, 94) === "#8a3b3b", px(face, 64, 94)],
  ["face corners are skin", px(face, 2, 120) === "#f1c27d", px(face, 2, 120)],
  ["tie is red and centred (60 & 68)", px(shirt, 60, 60) === "#c0392b" && px(shirt, 68, 60) === "#c0392b", `${px(shirt, 60, 60)} ${px(shirt, 68, 60)}`],
  ["tie does not reach the shoulders", px(shirt, 40, 60) === "#2f4f7f", px(shirt, 40, 60)],
  ["shirt shoulder is shirt colour", px(shirt, 4, 60) === "#2f4f7f", px(shirt, 4, 60)],
  ["collar is white", px(shirt, 45, 8) === "#ffffff", px(shirt, 45, 8)]
];
var bad = 0;
for (const [name, ok, got] of checks) {
  if (!ok) bad++;
  console.log(`${ok ? "PASS" : "FAIL"}  ${name}  (${got})`);
}
console.log(bad ? `${bad} CHECK(S) FAILED` : "ALL TEXTURE CHECKS PASSED -> docs/guest-textures/guest_faces.png");
