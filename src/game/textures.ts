import * as THREE from 'three';

function makeCanvas(w: number, h: number): [HTMLCanvasElement, CanvasRenderingContext2D] {
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h;
  const ctx = c.getContext('2d')!;
  return [c, ctx];
}

function finishTexture(
  canvas: HTMLCanvasElement,
  isColor: boolean,
  repeatX = 1,
  repeatY = 1,
  maxAniso = 4
): THREE.CanvasTexture {
  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = isColor ? THREE.SRGBColorSpace : THREE.NoColorSpace;
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(repeatX, repeatY);
  // Section 6: Mipmap aktif, trilinear filter, anisotropic 2x hingga 4x
  tex.generateMipmaps = true;
  tex.minFilter = THREE.LinearMipmapLinearFilter;
  tex.magFilter = THREE.LinearFilter;
  tex.anisotropy = Math.max(1, Math.min(maxAniso, 4));
  tex.needsUpdate = true;
  return tex;
}

export interface TextureBundle {
  boxZoneFloor: THREE.CanvasTexture;
  bathTile: THREE.CanvasTexture;
  bathTileBump: THREE.CanvasTexture;
  wallPlasterBump: THREE.CanvasTexture;
  cardboard: THREE.CanvasTexture;
  pcScreen: THREE.CanvasTexture;
  mirrorClean: THREE.CanvasTexture;
  mirrorCracked: THREE.CanvasTexture;
  dirtDecal: THREE.CanvasTexture;
  paintingModern: THREE.CanvasTexture;
  paintingNature: THREE.CanvasTexture;
  frostedGlass: THREE.CanvasTexture;
  blobShadow: THREE.CanvasTexture;
  lampGlow: THREE.CanvasTexture;
  dispose: () => void;
}

export function createTextureBundle(maxAniso: number): TextureBundle {
  const created: THREE.Texture[] = [];
  const track = (t: THREE.CanvasTexture) => {
    created.push(t);
    return t;
  };

  // Lantai lobi / laluan / bilik tidak lagi dijana di sini: ia datang dari set PBR
  // termampat dalam public/assets/textures/pbr/ (lihat src/game/pbrSurfaces.ts).

  // 5. Tempat kotak amber concrete floor
  const [bxc, bxctx] = makeCanvas(256, 256);
  bxctx.fillStyle = '#e5cfa9';
  bxctx.fillRect(0, 0, 256, 256);
  bxctx.strokeStyle = '#b98b44';
  bxctx.lineWidth = 10;
  bxctx.setLineDash([18, 12]);
  bxctx.strokeRect(10, 10, 236, 236);
  bxctx.setLineDash([]);
  bxctx.fillStyle = 'rgba(130,90,34,0.08)';
  bxctx.fillRect(28, 28, 200, 200);
  const boxZoneFloor = track(finishTexture(bxc, true, 1, 1, maxAniso));

  // 6. Bathroom blue-white ceramic tile
  const [btc, btctx] = makeCanvas(256, 256);
  btctx.fillStyle = '#dce7f2';
  btctx.fillRect(0, 0, 256, 256);
  btctx.strokeStyle = '#b4c8dc';
  btctx.lineWidth = 3;
  for (let x = 0; x <= 256; x += 64) {
    btctx.beginPath();
    btctx.moveTo(x, 0);
    btctx.lineTo(x, 256);
    btctx.stroke();
  }
  for (let y = 0; y <= 256; y += 64) {
    btctx.beginPath();
    btctx.moveTo(0, y);
    btctx.lineTo(256, y);
    btctx.stroke();
  }
  const bathTile = track(finishTexture(btc, true, 2, 2, maxAniso));

  const [btbc, btbctx] = makeCanvas(256, 256);
  btbctx.fillStyle = '#ededed';
  btbctx.fillRect(0, 0, 256, 256);
  btbctx.strokeStyle = '#666666';
  btbctx.lineWidth = 3;
  for (let x = 0; x <= 256; x += 64) {
    btbctx.beginPath();
    btbctx.moveTo(x, 0);
    btbctx.lineTo(x, 256);
    btbctx.stroke();
  }
  for (let y = 0; y <= 256; y += 64) {
    btbctx.beginPath();
    btbctx.moveTo(0, y);
    btbctx.lineTo(256, y);
    btbctx.stroke();
  }
  const bathTileBump = track(finishTexture(btbc, false, 2, 2, maxAniso));

  // 7. Subtle plaster wall micro-grain bump
  const [wpc, wpctx] = makeCanvas(128, 128);
  wpctx.fillStyle = '#808080';
  wpctx.fillRect(0, 0, 128, 128);
  for (let i = 0; i < 400; i++) {
    const x = (i * 37) % 128;
    const y = (i * 61) % 128;
    const v = 116 + (i % 24);
    wpctx.fillStyle = `rgb(${v},${v},${v})`;
    wpctx.fillRect(x, y, 2, 2);
  }
  const wallPlasterBump = track(finishTexture(wpc, false, 4, 2, maxAniso));

  // 8. Cardboard box texture
  const [cbc, cbctx] = makeCanvas(256, 256);
  cbctx.fillStyle = '#c89e68';
  cbctx.fillRect(0, 0, 256, 256);
  cbctx.fillStyle = '#d4b37e';
  cbctx.fillRect(0, 110, 256, 36);
  cbctx.fillStyle = '#b1844f';
  cbctx.fillRect(0, 0, 256, 12);
  cbctx.fillRect(0, 244, 256, 12);
  // White shipping label
  cbctx.fillStyle = '#f8f5ef';
  cbctx.fillRect(28, 30, 88, 62);
  cbctx.fillStyle = '#262626';
  for (let i = 0; i < 12; i++) {
    cbctx.fillRect(36 + i * 6, 40, i % 3 === 0 ? 3 : 2, 22);
  }
  cbctx.font = 'bold 12px sans-serif';
  cbctx.fillText('HOTEL KOTAK', 34, 78);
  const cardboard = track(finishTexture(cbc, true, 1, 1, maxAniso));

  // 9. Windows 10 PC screen preview texture
  const [psc, psctx] = makeCanvas(256, 160);
  const grad = psctx.createLinearGradient(0, 0, 256, 160);
  grad.addColorStop(0, '#005a9e');
  grad.addColorStop(1, '#00a4ef');
  psctx.fillStyle = grad;
  psctx.fillRect(0, 0, 256, 160);
  // Fake windows 10 desktop glow & taskbar
  psctx.fillStyle = 'rgba(255,255,255,0.22)';
  psctx.fillRect(18, 20, 24, 24);
  psctx.fillRect(18, 56, 24, 24);
  psctx.fillStyle = '#ffffff';
  psctx.fillRect(68, 26, 150, 96);
  psctx.fillStyle = '#0f6cbd';
  psctx.fillRect(68, 26, 150, 18);
  psctx.fillStyle = '#cbd5e1';
  psctx.fillRect(80, 56, 124, 12);
  psctx.fillRect(80, 76, 90, 12);
  psctx.fillStyle = '#1f2937';
  psctx.fillRect(0, 142, 256, 18);
  psctx.fillStyle = '#38bdf8';
  psctx.fillRect(6, 146, 10, 10);
  const pcScreen = track(finishTexture(psc, true, 1, 1, maxAniso));

  // 10. Clean & Cracked mirror textures
  const [mcc, mcctx] = makeCanvas(256, 256);
  const mg = mcctx.createLinearGradient(0, 0, 256, 256);
  mg.addColorStop(0, '#e3eef7');
  mg.addColorStop(0.45, '#b8cfe2');
  mg.addColorStop(1, '#dbe8f2');
  mcctx.fillStyle = mg;
  mcctx.fillRect(0, 0, 256, 256);
  mcctx.strokeStyle = 'rgba(255,255,255,0.65)';
  mcctx.lineWidth = 18;
  mcctx.beginPath();
  mcctx.moveTo(40, 256);
  mcctx.lineTo(220, 0);
  mcctx.stroke();
  const mirrorClean = track(finishTexture(mcc, true, 1, 1, maxAniso));

  const [mxc, mxctx] = makeCanvas(256, 256);
  mxctx.drawImage(mcc, 0, 0);
  mxctx.fillStyle = 'rgba(30,41,59,0.22)';
  mxctx.fillRect(0, 0, 256, 256);
  mxctx.strokeStyle = '#1e293b';
  mxctx.lineWidth = 4;
  const cx = 128;
  const cy = 112;
  const rays = [[0, 10], [80, 0], [250, 40], [256, 180], [180, 256], [40, 256], [0, 160]];
  rays.forEach(([rx, ry]) => {
    mxctx.beginPath();
    mxctx.moveTo(cx, cy);
    mxctx.lineTo((cx + rx) / 2 + 10, (cy + ry) / 2 - 8);
    mxctx.lineTo(rx, ry);
    mxctx.stroke();
  });
  mxctx.strokeStyle = 'rgba(255,255,255,0.7)';
  mxctx.lineWidth = 1.5;
  mxctx.beginPath();
  mxctx.arc(cx, cy, 42, 0, Math.PI * 2);
  mxctx.stroke();
  const mirrorCracked = track(finishTexture(mxc, true, 1, 1, maxAniso));

  // 11. Floor dirt decal
  const [ddc, ddctx] = makeCanvas(128, 128);
  ddctx.clearRect(0, 0, 128, 128);
  const dg = ddctx.createRadialGradient(64, 64, 8, 64, 64, 58);
  dg.addColorStop(0, 'rgba(68,52,35,0.88)');
  dg.addColorStop(0.55, 'rgba(92,70,46,0.52)');
  dg.addColorStop(1, 'rgba(92,70,46,0)');
  ddctx.fillStyle = dg;
  ddctx.fillRect(0, 0, 128, 128);
  const dirtDecal = track(finishTexture(ddc, true, 1, 1, maxAniso));

  // 12. Wall Paintings
  const [p1c, p1ctx] = makeCanvas(256, 180);
  p1ctx.fillStyle = '#f2ede2';
  p1ctx.fillRect(0, 0, 256, 180);
  p1ctx.fillStyle = '#2d5a4c';
  p1ctx.fillRect(24, 24, 90, 132);
  p1ctx.fillStyle = '#c88c4b';
  p1ctx.beginPath();
  p1ctx.arc(170, 74, 42, 0, Math.PI * 2);
  p1ctx.fill();
  p1ctx.fillStyle = '#334155';
  p1ctx.fillRect(116, 118, 114, 38);
  const paintingModern = track(finishTexture(p1c, true, 1, 1, maxAniso));

  const [p2c, p2ctx] = makeCanvas(256, 180);
  p2ctx.fillStyle = '#dbeafe';
  p2ctx.fillRect(0, 0, 256, 180);
  p2ctx.fillStyle = '#60a5fa';
  p2ctx.fillRect(0, 108, 256, 72);
  p2ctx.fillStyle = '#1e5e4b';
  p2ctx.beginPath();
  p2ctx.moveTo(0, 112);
  p2ctx.lineTo(75, 58);
  p2ctx.lineTo(155, 112);
  p2ctx.closePath();
  p2ctx.fill();
  p2ctx.fillStyle = '#2f7a62';
  p2ctx.beginPath();
  p2ctx.moveTo(95, 112);
  p2ctx.lineTo(185, 44);
  p2ctx.lineTo(256, 112);
  p2ctx.closePath();
  p2ctx.fill();
  p2ctx.fillStyle = '#fef3c7';
  p2ctx.beginPath();
  p2ctx.arc(204, 40, 18, 0, Math.PI * 2);
  p2ctx.fill();
  const paintingNature = track(finishTexture(p2c, true, 1, 1, maxAniso));

  // 13. Frosted glass entrance door texture
  const [fgc, fgctx] = makeCanvas(256, 256);
  const fg = fgctx.createLinearGradient(0, 0, 0, 256);
  fg.addColorStop(0, '#eef7ff');
  fg.addColorStop(0.6, '#d9e8f2');
  fg.addColorStop(1, '#c4d5e2');
  fgctx.fillStyle = fg;
  fgctx.fillRect(0, 0, 256, 256);
  fgctx.fillStyle = 'rgba(255,255,255,0.45)';
  fgctx.fillRect(0, 110, 256, 36);
  fgctx.fillStyle = '#475569';
  fgctx.font = 'bold 20px sans-serif';
  fgctx.textAlign = 'center';
  fgctx.fillText('SELAMAT DATANG', 128, 135);
  const frostedGlass = track(finishTexture(fgc, true, 1, 1, maxAniso));

  // 14. Soft radial blob shadow sprite texture (replaces real-time shadows per Section 2)
  const [bsc, bsctx] = makeCanvas(128, 128);
  bsctx.clearRect(0, 0, 128, 128);
  const bsg = bsctx.createRadialGradient(64, 64, 8, 64, 64, 62);
  bsg.addColorStop(0, 'rgba(18, 15, 12, 0.42)');
  bsg.addColorStop(0.55, 'rgba(18, 15, 12, 0.18)');
  bsg.addColorStop(1, 'rgba(18, 15, 12, 0)');
  bsctx.fillStyle = bsg;
  bsctx.fillRect(0, 0, 128, 128);
  const blobShadow = track(finishTexture(bsc, true, 1, 1, 1));
  blobShadow.wrapS = THREE.ClampToEdgeWrapping;
  blobShadow.wrapT = THREE.ClampToEdgeWrapping;

  // 15. Soft warm lamp halo glow texture (fake emissive bounce light per Section 3.1 & 15)
  const [lgc, lgctx] = makeCanvas(128, 128);
  lgctx.clearRect(0, 0, 128, 128);
  const lgg = lgctx.createRadialGradient(64, 64, 4, 64, 64, 62);
  lgg.addColorStop(0, 'rgba(255, 244, 200, 0.65)');
  lgg.addColorStop(0.45, 'rgba(255, 232, 165, 0.25)');
  lgg.addColorStop(1, 'rgba(255, 232, 165, 0)');
  lgctx.fillStyle = lgg;
  lgctx.fillRect(0, 0, 128, 128);
  const lampGlow = track(finishTexture(lgc, true, 1, 1, 1));
  lampGlow.wrapS = THREE.ClampToEdgeWrapping;
  lampGlow.wrapT = THREE.ClampToEdgeWrapping;

  return {
    boxZoneFloor,
    bathTile,
    bathTileBump,
    wallPlasterBump,
    cardboard,
    pcScreen,
    mirrorClean,
    mirrorCracked,
    dirtDecal,
    paintingModern,
    paintingNature,
    frostedGlass,
    blobShadow,
    lampGlow,
    dispose: () => {
      created.forEach((t) => t.dispose());
    },
  };
}

export function createSignTexture(
  title: string,
  subtitle = '',
  bg = '#1f2937',
  fg = '#f8fafc',
  accent = '#10b981'
): THREE.CanvasTexture {
  const [c, ctx] = makeCanvas(256, 96);
  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, 256, 96);
  ctx.fillStyle = accent;
  ctx.fillRect(0, 0, 12, 96);
  ctx.fillStyle = fg;
  ctx.font = 'bold 34px "Plus Jakarta Sans", sans-serif';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillText(title, 132, subtitle ? 36 : 48);
  if (subtitle) {
    ctx.fillStyle = '#cbd5e1';
    ctx.font = '600 18px "DM Sans", sans-serif';
    ctx.fillText(subtitle, 132, 68);
  }
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.generateMipmaps = true;
  tex.minFilter = THREE.LinearMipmapLinearFilter;
  tex.magFilter = THREE.LinearFilter;
  tex.anisotropy = 2;
  tex.wrapS = THREE.ClampToEdgeWrapping;
  tex.wrapT = THREE.ClampToEdgeWrapping;
  tex.needsUpdate = true;
  return tex;
}
