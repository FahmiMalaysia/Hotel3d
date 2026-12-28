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
  lobbyFloor: THREE.CanvasTexture;
  lobbyFloorBump: THREE.CanvasTexture;
  corridorFloor: THREE.CanvasTexture;
  woodFloor: THREE.CanvasTexture;
  woodFloorDirty: THREE.CanvasTexture;
  concreteFloor: THREE.CanvasTexture;
  boxZoneFloor: THREE.CanvasTexture;
  bathTile: THREE.CanvasTexture;
  bathTileBump: THREE.CanvasTexture;
  wallPlasterBump: THREE.CanvasTexture;
  cardboard: THREE.CanvasTexture;
  pcScreen: THREE.CanvasTexture;
  tvScreen: THREE.CanvasTexture;
  mirrorClean: THREE.CanvasTexture;
  mirrorCracked: THREE.CanvasTexture;
  dirtDecal: THREE.CanvasTexture;
  paintingModern: THREE.CanvasTexture;
  paintingNature: THREE.CanvasTexture;
  paintingAbstract: THREE.CanvasTexture;
  clockFace: THREE.CanvasTexture;
  windowSky: THREE.CanvasTexture;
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

  // 1. Lobby terrazzo tile (warm cream-ivory)
  const [lc, lctx] = makeCanvas(256, 256);
  lctx.fillStyle = '#ece6db';
  lctx.fillRect(0, 0, 256, 256);
  for (let i = 0; i < 420; i++) {
    const h1 = Math.abs(Math.sin(i * 127.1 + 311.7) * 43758.5453) % 1;
    const h2 = Math.abs(Math.sin(i * 269.5 + 183.3) * 43758.5453) % 1;
    const x = h1 * 256;
    const y = h2 * 256;
    const r = 1 + (i % 3);
    lctx.fillStyle = i % 3 === 0 ? '#dbd3c5' : i % 3 === 1 ? '#d2c6b4' : '#f7f3ec';
    lctx.beginPath();
    lctx.arc(x, y, r, 0, Math.PI * 2);
    lctx.fill();
  }
  lctx.strokeStyle = '#d3cabd';
  lctx.lineWidth = 3;
  lctx.strokeRect(1.5, 1.5, 125, 125);
  lctx.strokeRect(129.5, 1.5, 125, 125);
  lctx.strokeRect(1.5, 129.5, 125, 125);
  lctx.strokeRect(129.5, 129.5, 125, 125);
  const lobbyFloor = track(finishTexture(lc, true, 6, 9, maxAniso));

  const [lbc, lbctx] = makeCanvas(256, 256);
  lbctx.fillStyle = '#e5e5e5';
  lbctx.fillRect(0, 0, 256, 256);
  lbctx.strokeStyle = '#555555';
  lbctx.lineWidth = 4;
  lbctx.strokeRect(2, 2, 124, 124);
  lbctx.strokeRect(130, 2, 124, 124);
  lbctx.strokeRect(2, 130, 124, 124);
  lbctx.strokeRect(130, 130, 124, 124);
  const lobbyFloorBump = track(finishTexture(lbc, false, 6, 9, maxAniso));

  // 2. Corridor warm stone tile
  const [cc, cctx] = makeCanvas(256, 256);
  cctx.fillStyle = '#e2d8c7';
  cctx.fillRect(0, 0, 256, 256);
  for (let y = 0; y < 4; y++) {
    for (let x = 0; x < 2; x++) {
      const shade = (x + y) % 2 === 0 ? '#dfd4c1' : '#e6dccb';
      cctx.fillStyle = shade;
      cctx.fillRect(x * 128 + 2, y * 64 + 2, 124, 60);
    }
  }
  const corridorFloor = track(finishTexture(cc, true, 10, 2, maxAniso));

  // 3. Hardwood laminate floor (clean)
  const makeWood = (base: string, line: string, grain: string, dirty: boolean) => {
    const [wc, wctx] = makeCanvas(256, 256);
    wctx.fillStyle = base;
    wctx.fillRect(0, 0, 256, 256);
    for (let row = 0; row < 6; row++) {
      const y = row * 42.6;
      wctx.fillStyle = row % 2 === 0 ? base : line;
      wctx.fillRect(0, y, 256, 40);
      wctx.strokeStyle = grain;
      wctx.lineWidth = 1.5;
      for (let g = 0; g < 4; g++) {
        wctx.beginPath();
        wctx.moveTo(0, y + 8 + g * 8);
        wctx.bezierCurveTo(80, y + 6 + g * 8, 170, y + 11 + g * 8, 256, y + 8 + g * 8);
        wctx.stroke();
      }
      wctx.fillStyle = '#5e4934';
      wctx.fillRect(0, y, 256, 2);
      const offset = (row % 2) * 128;
      wctx.fillRect(offset, y, 2, 42.6);
    }
    if (dirty) {
      for (let i = 0; i < 16; i++) {
        wctx.fillStyle = 'rgba(55,44,34,0.22)';
        wctx.beginPath();
        wctx.arc((i * 53) % 256, (i * 97) % 256, 10 + (i % 14), 0, Math.PI * 2);
        wctx.fill();
      }
    }
    return wc;
  };
  const woodFloor = track(finishTexture(makeWood('#be966a', '#b58c60', '#9f774d', false), true, 3, 3, maxAniso));
  const woodFloorDirty = track(finishTexture(makeWood('#8b7862', '#7e6c56', '#695843', true), true, 3, 3, maxAniso));

  // 4. Bare concrete for empty rooms
  const [cnc, cnctx] = makeCanvas(256, 256);
  cnctx.fillStyle = '#9a968f';
  cnctx.fillRect(0, 0, 256, 256);
  for (let i = 0; i < 650; i++) {
    const x = (i * 41) % 256;
    const y = (i * 89) % 256;
    cnctx.fillStyle = i % 2 === 0 ? 'rgba(70,68,64,0.16)' : 'rgba(205,200,192,0.14)';
    cnctx.fillRect(x, y, 4 + (i % 7), 4 + (i % 5));
  }
  const concreteFloor = track(finishTexture(cnc, true, 3, 3, maxAniso));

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

  // 15b. TV standby screen (dark, faint hotel-info glow)
  const [tvc, tvctx] = makeCanvas(256, 144);
  tvctx.fillStyle = '#0b0d10';
  tvctx.fillRect(0, 0, 256, 144);
  const tvg = tvctx.createRadialGradient(128, 72, 8, 128, 72, 120);
  tvg.addColorStop(0, 'rgba(64,88,110,0.55)');
  tvg.addColorStop(1, 'rgba(11,13,16,0)');
  tvctx.fillStyle = tvg;
  tvctx.fillRect(0, 0, 256, 144);
  tvctx.fillStyle = '#e6e0d2';
  tvctx.font = 'bold 20px sans-serif';
  tvctx.textAlign = 'center';
  tvctx.fillText('HOTEL SENJA', 128, 62);
  tvctx.font = '600 13px sans-serif';
  tvctx.fillStyle = '#9aa7b4';
  tvctx.fillText('Selamat datang — Hiburan & Maklumat', 128, 86);
  const tvScreen = track(finishTexture(tvc, true, 1, 1, maxAniso));

  // 15c. Third artwork — warm boutique abstract arches (kills the reused-canvas feel)
  const [p3c, p3ctx] = makeCanvas(256, 180);
  p3ctx.fillStyle = '#f0e8d9';
  p3ctx.fillRect(0, 0, 256, 180);
  for (let i = 4; i >= 0; i--) {
    const shade = i % 2 === 0 ? '#c88c5c' : '#7d9c88';
    p3ctx.fillStyle = shade;
    p3ctx.beginPath();
    p3ctx.arc(70 + i * 14, 150, 66 - i * 11, Math.PI, 0);
    p3ctx.closePath();
    p3ctx.fill();
  }
  p3ctx.fillStyle = '#d9b15e';
  p3ctx.beginPath();
  p3ctx.arc(196, 62, 26, 0, Math.PI * 2);
  p3ctx.fill();
  p3ctx.fillStyle = '#3c352e';
  p3ctx.fillRect(0, 150, 256, 6);
  const paintingAbstract = track(finishTexture(p3c, true, 1, 1, maxAniso));

  // 15d. Wall clock face (hands drawn at 10:10 — the classic showroom time)
  const [ckc, ckctx] = makeCanvas(128, 128);
  ckctx.fillStyle = '#f7f3ea';
  ckctx.beginPath();
  ckctx.arc(64, 64, 62, 0, Math.PI * 2);
  ckctx.fill();
  ckctx.strokeStyle = '#3c352e';
  ckctx.lineWidth = 2;
  for (let i = 0; i < 12; i++) {
    const a = (i / 12) * Math.PI * 2;
    const big = i % 3 === 0;
    const r1 = big ? 50 : 54;
    ckctx.beginPath();
    ckctx.moveTo(64 + Math.cos(a) * r1, 64 + Math.sin(a) * r1);
    ckctx.lineTo(64 + Math.cos(a) * 58, 64 + Math.sin(a) * 58);
    ckctx.stroke();
  }
  // Hands at 10:10 (canvas y is down: up = (0,-1))
  // Hour hand: 60° counter-clockwise from 12
  ckctx.lineWidth = 5;
  ckctx.beginPath();
  ckctx.moveTo(64, 64);
  ckctx.lineTo(64 - 0.866 * 28, 64 - 0.5 * 28);
  ckctx.stroke();
  // Minute hand: 60° clockwise from 12
  ckctx.lineWidth = 3;
  ckctx.beginPath();
  ckctx.moveTo(64, 64);
  ckctx.lineTo(64 + 0.866 * 44, 64 - 0.5 * 44);
  ckctx.stroke();
  ckctx.fillStyle = '#b3412f';
  ckctx.beginPath();
  ckctx.arc(64, 64, 4, 0, Math.PI * 2);
  ckctx.fill();
  const clockFace = track(finishTexture(ckc, true, 1, 1, 1));

  // 15e. Window sky gradient (fake daylight view through mullioned windows)
  const [skc, skctx] = makeCanvas(128, 192);
  const skg = skctx.createLinearGradient(0, 0, 0, 192);
  skg.addColorStop(0, '#cfe6f5');
  skg.addColorStop(0.45, '#e8f1ea');
  skg.addColorStop(0.75, '#f7ecd4');
  skg.addColorStop(1, '#e6d7b8');
  skctx.fillStyle = skg;
  skctx.fillRect(0, 0, 128, 192);
  // Warm morning sun glow
  const sung = skctx.createRadialGradient(88, 58, 4, 88, 58, 60);
  sung.addColorStop(0, 'rgba(255,244,214,0.9)');
  sung.addColorStop(1, 'rgba(255,244,214,0)');
  skctx.fillStyle = sung;
  skctx.fillRect(0, 0, 128, 192);
  // Distant rooftop silhouette for depth
  skctx.fillStyle = 'rgba(112,104,92,0.32)';
  skctx.fillRect(0, 156, 44, 36);
  skctx.fillRect(58, 164, 34, 28);
  skctx.fillRect(104, 148, 24, 44);
  const windowSky = track(finishTexture(skc, true, 1, 1, maxAniso));
  windowSky.wrapS = THREE.ClampToEdgeWrapping;
  windowSky.wrapT = THREE.ClampToEdgeWrapping;

  return {
    lobbyFloor,
    lobbyFloorBump,
    corridorFloor,
    woodFloor,
    woodFloorDirty,
    concreteFloor,
    boxZoneFloor,
    bathTile,
    bathTileBump,
    wallPlasterBump,
    cardboard,
    pcScreen,
    tvScreen,
    mirrorClean,
    mirrorCracked,
    dirtDecal,
    paintingModern,
    paintingNature,
    paintingAbstract,
    clockFace,
    windowSky,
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

export interface Bilik1PBRBundle {
  floorMap: THREE.Texture | null;
  floorNormal: THREE.Texture | null;
  floorRough: THREE.Texture | null;
  wallMap: THREE.Texture | null;
  wallNormal: THREE.Texture | null;
  failedUrls: string[];
  dispose: () => void;
}

const POLY_HAVEN_LOCAL_BASE = '/assets/textures/';

/**
 * B1 fix: neutralise the repaintable wall albedo so the paint colour stays dominant.
 *
 * The Poly Haven `beige_wall_001_diff.jpg` is a strongly warm tan map
 * (mean RGB ≈ 0.62 / 0.55 / 0.47). MeshStandardMaterial renders albedo as
 * `material.color × map`, so every paint swatch (e.g. pale sage #dce8df)
 * was multiplied down to muddy olive/khaki (#887f68) and all paint options
 * collapsed into nearly the same warm brown.
 *
 * Fix: convert the map in place to a neutral luminance-detail map normalised
 * to mean 1.0. Hue now comes entirely from `material.color` (the paint),
 * while the map keeps its subtle surface variation and the plaster micro
 * detail continues to come from the untouched normal map. One-time CPU cost
 * at load (1024² pixel pass); no extra textures, materials or per-frame work.
 */
function neutralizeWallAlbedoInPlace(tex: THREE.Texture): void {
  try {
    const img = tex.image as HTMLImageElement | undefined;
    if (!img || !img.width || !img.height) return;
    const c = document.createElement('canvas');
    c.width = img.width;
    c.height = img.height;
    const ctx = c.getContext('2d');
    if (!ctx) return;
    ctx.drawImage(img, 0, 0);
    const imageData = ctx.getImageData(0, 0, c.width, c.height);
    const px = imageData.data;
    // Rec. 709 luminance in sRGB space; the map stays flagged as sRGB colour data.
    let lumSum = 0;
    for (let i = 0; i < px.length; i += 4) {
      lumSum += 0.2126 * px[i] + 0.7152 * px[i + 1] + 0.0722 * px[i + 2];
    }
    const meanLum = lumSum / (px.length / 4);
    if (meanLum <= 0) return;
    for (let i = 0; i < px.length; i += 4) {
      const lum = 0.2126 * px[i] + 0.7152 * px[i + 1] + 0.0722 * px[i + 2];
      const v = Math.min(255, Math.max(0, (lum / meanLum) * 255));
      px[i] = v;
      px[i + 1] = v;
      px[i + 2] = v;
    }
    ctx.putImageData(imageData, 0, 0);
    // Swap the upload source in place: same texture object, same sampler
    // settings (colorSpace/wrap/mipmaps/aniso), only one GPU upload total.
    tex.image = c;
    tex.needsUpdate = true;
  } catch {
    // Graceful degradation: keep the original map if canvas processing fails.
  }
}

export async function loadBilik1PBRTextures(maxAniso: number): Promise<Bilik1PBRBundle> {
  const loader = new THREE.TextureLoader();
  const aniso = Math.max(1, Math.min(maxAniso, 4));
  const failedUrls: string[] = [];
  const loaded: THREE.Texture[] = [];

  const loadOne = (file: string, isColor: boolean): Promise<THREE.Texture | null> =>
    new Promise((resolve) => {
      const url = `${POLY_HAVEN_LOCAL_BASE}${file}`;
      loader.load(
        url,
        (tex) => {
          tex.colorSpace = isColor ? THREE.SRGBColorSpace : THREE.NoColorSpace;
          tex.wrapS = THREE.RepeatWrapping;
          tex.wrapT = THREE.RepeatWrapping;
          tex.generateMipmaps = true;
          tex.minFilter = THREE.LinearMipmapLinearFilter;
          tex.magFilter = THREE.LinearFilter;
          tex.anisotropy = aniso;
          tex.needsUpdate = true;
          loaded.push(tex);
          resolve(tex);
        },
        undefined,
        () => {
          failedUrls.push(url);
          resolve(null);
        }
      );
    });

  const [floorMap, floorNormal, floorRough, wallMap, wallNormal] = await Promise.all([
    loadOne('wood_floor_worn_diff.jpg', true),
    loadOne('wood_floor_worn_nor_gl.jpg', false),
    loadOne('wood_floor_worn_rough.jpg', false),
    loadOne('beige_wall_001_diff.jpg', true),
    loadOne('beige_wall_001_nor_gl.jpg', false),
  ]);

  // B1: neutralise the repaintable wall albedo before it reaches any material,
  // so the selected paint colour is the dominant wall colour (see helper above).
  // Floor maps and the wall normal map are intentionally left untouched.
  if (wallMap) neutralizeWallAlbedoInPlace(wallMap);

  return {
    floorMap,
    floorNormal,
    floorRough,
    wallMap,
    wallNormal,
    failedUrls,
    dispose: () => {
      loaded.forEach((t) => t.dispose());
    },
  };
}
