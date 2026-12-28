/**
 * Hotel3D — Asset Inspector (development tool, F-11).
 *
 * Standalone viewer that renders the game's REAL model builders in isolation.
 * Open http://localhost:3000/inspector.html while the dev server runs.
 *
 * Features: orbit/zoom, wireframe, broken/dirty variants, grid toggle,
 * per-asset stats (triangles / vertices / meshes / draw calls / materials /
 * bounding-box size), six view presets, and one-click PNG capture of all six
 * angles for documentation and before/after comparisons.
 *
 * Usage guide lives in docs/DEVELOPMENT_TRACKER.md § H.2.
 */
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import type { PlacedProp, PropKind } from './game/types';
import {
  buildAircond,
  buildArmchair,
  buildCeilingLight,
  buildChair,
  buildCoffeeTable,
  buildDeliveryBox,
  buildGuest,
  buildPlant,
  buildPropModel,
  buildReceptionCounter,
  buildSofa,
  disposeSharedModelAssets,
} from './game/models';
import { createTextureBundle } from './game/textures';

// ---------------------------------------------------------------------------
// Asset catalog: every prop kind the game can build + the special statics.
// ---------------------------------------------------------------------------
const PROP_KINDS: PropKind[] = [
  'bed_queen', 'bed_single', 'bed_bunk',
  'desk', 'chair', 'bedside_table', 'table_lamp', 'wardrobe', 'shelf',
  'sink', 'toilet', 'shower', 'mirror', 'painting', 'plant', 'rug',
  'tv', 'tv_unit', 'wall_clock', 'bath_mat', 'towel_stack', 'slippers',
  'wall_switch', 'smoke_alarm', 'pc_setup', 'laptop', 'router', 'fridge',
  'microwave', 'kettle', 'fan', 'safe_box', 'broom_mop', 'trash_bag',
  'bedsheet', 'pillow_set', 'blanket', 'towel_set',
];

interface AssetDef {
  id: string;
  label: string;
  group: string;
  make: (opts: { broken: boolean; dirty: boolean }) => THREE.Group;
}

function synthProp(kind: PropKind, broken: boolean, dirty: boolean): PlacedProp {
  return {
    id: 'inspect',
    kind,
    label: kind,
    roomId: 'bilik_1',
    x: 0, y: 0, z: 0,
    rotY: 0,
    broken,
    dirty,
    qualityPoints: 0,
    movable: false,
    removable: false,
  };
}

function catalog(): AssetDef[] {
  const tex = createTextureBundle(4);
  const defs: AssetDef[] = [];
  for (const kind of PROP_KINDS) {
    defs.push({
      id: kind,
      label: kind,
      group: kind.startsWith('bed') ? 'Beds' :
        ['desk', 'chair', 'bedside_table', 'wardrobe', 'shelf', 'rug'].includes(kind) ? 'Furniture' :
        ['sink', 'toilet', 'shower', 'mirror', 'bath_mat', 'towel_stack', 'towel_set'].includes(kind) ? 'Bathroom' :
        ['table_lamp', 'ceiling_light', 'fan', 'lightbulb', 'aircond'].includes(kind) ? 'Electrical' :
        ['tv', 'tv_unit', 'pc_setup', 'laptop', 'router', 'fridge', 'microwave', 'kettle', 'safe_box'].includes(kind) ? 'Electronics' :
        ['painting', 'plant', 'wall_clock', 'slippers', 'wall_switch', 'smoke_alarm'].includes(kind) ? 'Decor' :
        'Items',
      make: (o) => buildPropModel(synthProp(kind as PropKind, o.broken, o.dirty), tex),
    });
  }
  defs.push(
    { id: 'reception_counter', label: 'reception_counter', group: 'Lobby', make: () => buildReceptionCounter(tex).group },
    { id: 'sofa', label: 'sofa', group: 'Lobby', make: (o) => buildSofa(o.broken ? undefined : undefined) },
    { id: 'armchair', label: 'armchair', group: 'Lobby', make: () => buildArmchair() },
    { id: 'coffee_table', label: 'coffee_table', group: 'Lobby', make: () => buildCoffeeTable() },
    { id: 'chair_lobby', label: 'chair_lobby', group: 'Lobby', make: () => buildChair(0x1e293b) },
    { id: 'plant_big', label: 'plant_big', group: 'Lobby', make: () => buildPlant(1, undefined) },
    { id: 'aircond_on', label: 'aircond_on', group: 'Electrical', make: () => buildAircond(true) },
    { id: 'aircond_off', label: 'aircond_off (broken)', group: 'Electrical', make: () => buildAircond(false) },
    { id: 'ceiling_light_ok', label: 'ceiling_light (lit)', group: 'Electrical', make: () => buildCeilingLight(true, false, undefined) },
    { id: 'ceiling_light_broken', label: 'ceiling_light (broken)', group: 'Electrical', make: () => buildCeilingLight(true, true, undefined) },
    { id: 'ceiling_light_empty', label: 'ceiling_light (no bulb)', group: 'Electrical', make: () => buildCeilingLight(false, false, undefined) },
    { id: 'box_small', label: 'delivery_box small', group: 'Items', make: () => buildDeliveryBox({ id: 'b1', itemId: 'x', kind: 'desk', label: 'box', boxSize: 'small', x: 0, z: 0, rotY: 0, qualityPoints: 0 }, tex) },
    { id: 'box_medium', label: 'delivery_box medium', group: 'Items', make: () => buildDeliveryBox({ id: 'b2', itemId: 'x', kind: 'desk', label: 'box', boxSize: 'medium', x: 0, z: 0, rotY: 0, qualityPoints: 0 }, tex) },
    { id: 'box_large', label: 'delivery_box large', group: 'Items', make: () => buildDeliveryBox({ id: 'b3', itemId: 'x', kind: 'desk', label: 'box', boxSize: 'large', x: 0, z: 0, rotY: 0, qualityPoints: 0 }, tex) },
    { id: 'guest', label: 'guest entity', group: 'Guests', make: () => buildGuest(2) },
  );
  return defs;
}

// ---------------------------------------------------------------------------
// Renderer scene
// ---------------------------------------------------------------------------
const UI = `
:root { color-scheme: dark; }
* { box-sizing: border-box; }
body { margin: 0; font: 13px/1.45 ui-monospace, SFMono-Regular, Menlo, monospace; background: #14110d; color: #e8e2d6; }
#app { display: grid; grid-template-columns: 240px 1fr 300px; height: 100vh; }
#list { overflow-y: auto; background: #191512; border-right: 1px solid #2c261f; padding: 8px 0; }
#list h3 { margin: 10px 12px 4px; font-size: 11px; letter-spacing: .12em; color: #a89a83; text-transform: uppercase; }
#list button { display: block; width: 100%; text-align: left; background: none; border: 0; color: #cfc6b8; padding: 5px 14px; cursor: pointer; font: inherit; }
#list button:hover { background: #241f19; }
#list button.active { background: #2e4038; color: #b8e6c8; }
#viewport { position: relative; min-width: 0; }
#viewport canvas { display: block; }
#panel { background: #191512; border-left: 1px solid #2c261f; padding: 12px; overflow-y: auto; }
#panel h2 { font-size: 13px; margin: 0 0 8px; color: #e8e2d6; word-break: break-all; }
.stat { display: flex; justify-content: space-between; padding: 3px 0; border-bottom: 1px dashed #2c261f; }
.stat b { color: #b8e6c8; font-weight: 600; }
.mats { margin-top: 8px; font-size: 11px; color: #a89a83; word-break: break-all; }
#toolbar { position: absolute; top: 10px; left: 10px; display: flex; flex-wrap: wrap; gap: 6px; max-width: calc(100% - 20px); }
#toolbar button { background: #241f19ee; color: #cfc6b8; border: 1px solid #3a332b; padding: 5px 10px; cursor: pointer; font: inherit; border-radius: 4px; }
#toolbar button.on { background: #2e4038; color: #b8e6c8; border-color: #4b6b58; }
#hint { position: absolute; bottom: 8px; left: 10px; color: #7d715f; font-size: 11px; }
@media (max-width: 900px) { #app { grid-template-columns: 180px 1fr 220px; } }
`;

function mount(): { root: HTMLDivElement; list: HTMLDivElement; panel: HTMLDivElement; vp: HTMLDivElement } {
  const style = document.createElement('style');
  style.textContent = UI;
  document.head.appendChild(style);
  const root = document.createElement('div');
  root.id = 'app';
  root.innerHTML = `<div id="list"></div><div id="viewport"><div id="toolbar"></div><div id="hint">drag orbit · wheel zoom · right-drag pan</div></div><div id="panel"></div>`;
  document.getElementById('inspector-root')!.appendChild(root);
  return {
    root,
    list: root.querySelector('#list') as HTMLDivElement,
    panel: root.querySelector('#panel') as HTMLDivElement,
    vp: root.querySelector('#viewport') as HTMLDivElement,
  };
}

function main(): void {
  const ui = mount();
  const defs = catalog();

  const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  renderer.setSize(ui.vp.clientWidth, ui.vp.clientHeight);
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  ui.vp.appendChild(renderer.domElement);

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x1a1712);
  const camera = new THREE.PerspectiveCamera(45, ui.vp.clientWidth / ui.vp.clientHeight, 0.05, 60);
  camera.position.set(2.2, 1.5, 2.6);

  const controls = new OrbitControls(camera, renderer.domElement);
  controls.target.set(0, 0.6, 0);
  controls.enableDamping = true;

  // Lighting mirrors the game: environment + hemi + key directional
  const pmrem = new THREE.PMREMGenerator(renderer);
  const envTex = pmrem.fromScene(new RoomEnvScene(), 0.04).texture;
  scene.environment = envTex;
  scene.environmentIntensity = 0.5;
  const hemi = new THREE.HemisphereLight(0xfff2df, 0x40382c, 0.55);
  scene.add(hemi);
  const key = new THREE.DirectionalLight(0xfff1dd, 1.1);
  key.position.set(3.2, 5.4, 2.4);
  scene.add(key);
  const rim = new THREE.DirectionalLight(0xcfd8e6, 0.35);
  rim.position.set(-3.4, 3.2, -2.8);
  scene.add(rim);

  // Grid floor
  const grid = new THREE.GridHelper(8, 16, 0x5c5142, 0x352e25);
  grid.name = 'grid';
  scene.add(grid);
  const floor = new THREE.Mesh(
    new THREE.CircleGeometry(4, 40),
    new THREE.MeshStandardMaterial({ color: 0x221d17, roughness: 0.95 })
  );
  floor.rotation.x = -Math.PI / 2;
  floor.position.y = -0.002;
  scene.add(floor);

  // Asset holder
  const holder = new THREE.Group();
  scene.add(holder);

  let current: AssetDef | null = null;
  let broken = false;
  let dirty = false;
  let wireframeOn = false;

  function applyWireframe(on: boolean): void {
    holder.traverse((o) => {
      const m = o as THREE.Mesh;
      if (m.isMesh) {
        const mats = Array.isArray(m.material) ? m.material : [m.material];
        mats.forEach((mat) => {
          const st = mat as THREE.MeshStandardMaterial & { wireframe: boolean; _origWire?: boolean };
          if (st._origWire === undefined) st._origWire = st.wireframe;
          st.wireframe = on ? true : st._origWire;
        });
      }
    });
  }

  function statsOf(obj: THREE.Object3D): { tris: number; verts: number; meshes: number; mats: string[]; size: THREE.Vector3 } {
    let tris = 0;
    let verts = 0;
    let meshes = 0;
    const mats = new Set<string>();
    obj.updateMatrixWorld(true);
    const box = new THREE.Box3().setFromObject(obj);
    obj.traverse((o) => {
      const m = o as THREE.Mesh;
      if (m.isMesh && m.geometry) {
        meshes += 1;
        const idx = m.geometry.index;
        const count = idx ? idx.count : (m.geometry.attributes.position?.count ?? 0);
        tris += count / 3;
        verts += m.geometry.attributes.position?.count ?? 0;
        const mm = m.material as THREE.Material | THREE.Material[];
        (Array.isArray(mm) ? mm : [mm]).forEach((mat) => {
          const st = mat as THREE.MeshStandardMaterial;
          mats.add(st.type.replace('Mesh', '') + '#' + (st.color ? st.color.getHexString() : '-'));
        });
      }
    });
    return { tris: Math.round(tris), verts, meshes, mats: [...mats], size: box.getSize(new THREE.Vector3()) };
  }

  function renderPanel(def: AssetDef): void {
    const s = statsOf(holder);
    const info = renderer.info;
    const size = s.size;
    ui.panel.innerHTML = `
      <h2>${def.label}</h2>
      <div class="stat"><span>triangles</span><b>${s.tris}</b></div>
      <div class="stat"><span>vertices</span><b>${s.verts}</b></div>
      <div class="stat"><span>meshes</span><b>${s.meshes}</b></div>
      <div class="stat"><span>draw calls</span><b id="dc">${info.render.calls}</b></div>
      <div class="stat"><span>size (m)</span><b>${size.x.toFixed(2)} × ${size.y.toFixed(2)} × ${size.z.toFixed(2)}</b></div>
      <div class="stat"><span>geometries gpu</span><b>${info.memory.geometries}</b></div>
      <div class="stat"><span>textures gpu</span><b>${info.memory.textures}</b></div>
      <div class="mats">materials:<br>${s.mats.join('<br>')}</div>`;
  }

  function loadAsset(def: AssetDef): void {
    current = def;
    holder.clear();
    const g = def.make({ broken, dirty });
    holder.add(g);
    // seat camera on the asset bounds
    const s = statsOf(holder);
    const radius = Math.max(0.4, Math.max(s.size.x, s.size.z) * 0.75 + s.size.y * 0.5);
    controls.target.set(0, Math.min(1.0, s.size.y * 0.45), 0);
    camera.position.set(radius * 1.35, radius * 0.95 + 0.4, radius * 1.5);
    [...ui.list.querySelectorAll('button')].forEach((b) => b.classList.toggle('active', b.dataset.id === def.id));
    renderPanel(def);
  }

  // ---- sidebar asset list ----
  const groups = new Map<string, AssetDef[]>();
  defs.forEach((d) => {
    const arr = groups.get(d.group) ?? [];
    arr.push(d);
    groups.set(d.group, arr);
  });
  groups.forEach((arr, name) => {
    const h = document.createElement('h3');
    h.textContent = name;
    ui.list.appendChild(h);
    arr.forEach((d) => {
      const b = document.createElement('button');
      b.textContent = d.label;
      b.dataset.id = d.id;
      b.onclick = () => loadAsset(d);
      ui.list.appendChild(b);
    });
  });

  // ---- toolbar ----
  const tb = ui.vp.querySelector('#toolbar') as HTMLDivElement;
  function tbtn(label: string, on: boolean, fn: () => void): HTMLButtonElement {
    const b = document.createElement('button');
    b.textContent = label;
    b.className = on ? 'on' : '';
    b.onclick = () => {
      fn();
      renderPanel(current!);
    };
    tb.appendChild(b);
    return b;
  }
  const views: Array<[string, (r: number, h: number) => [number, number, number]]> = [
    ['front', (_r, h) => [0, h * 0.5, 2.6]],
    ['rear', (_r, h) => [0, h * 0.5, -2.6]],
    ['left', (_r, h) => [-2.6, h * 0.5, 0]],
    ['right', (_r, h) => [2.6, h * 0.5, 0]],
    ['top', () => [0, 3.2, 0.001]],
    ['iso', (r) => [r * 1.35, r * 0.95 + 0.4, r * 1.5]],
  ];
  function captureView(name: string): void {
    renderer.render(scene, camera);
    const url = renderer.domElement.toDataURL('image/png');
    const a = document.createElement('a');
    a.href = url;
    a.download = `${current?.id ?? 'asset'}_${name}.png`;
    a.click();
  }
  tbtn('wireframe', false, () => {
    wireframeOn = !wireframeOn;
    applyWireframe(wireframeOn);
  });
  tbtn('broken', false, () => {
    broken = !broken;
    if (current) loadAsset(current);
  });
  tbtn('dirty', false, () => {
    dirty = !dirty;
    if (current) loadAsset(current);
  });
  tbtn('grid', true, () => {
    grid.visible = !grid.visible;
  });
  views.forEach(([name, posFn]) => {
    const b = document.createElement('button');
    b.textContent = name;
    b.onclick = () => {
      const s = statsOf(holder);
      const r = Math.max(0.5, Math.max(s.size.x, s.size.z));
      const [x, y, z] = posFn(r, s.size.y);
      camera.position.set(x, y, z);
      controls.target.set(0, Math.min(1.0, s.size.y * 0.45), 0);
    };
    tb.appendChild(b);
  });
  const cap = document.createElement('button');
  cap.textContent = 'capture 6-pack';
  cap.onclick = () => {
    const s = statsOf(holder);
    const r = Math.max(0.5, Math.max(s.size.x, s.size.z));
    views.forEach(([name, posFn]) => {
      const [x, y, z] = posFn(r, s.size.y);
      camera.position.set(x, y, z);
      controls.target.set(0, Math.min(1.0, s.size.y * 0.45), 0);
      camera.lookAt(controls.target);
      renderer.render(scene, camera);
      const url = renderer.domElement.toDataURL('image/png');
      const a = document.createElement('a');
      a.href = url;
      a.download = `${current?.id ?? 'asset'}_${name}.png`;
      a.click();
    });
  };
  tb.appendChild(cap);

  // auto-load the bed (showpiece) on open
  loadAsset(defs[0]);

  window.addEventListener('resize', () => {
    camera.aspect = ui.vp.clientWidth / ui.vp.clientHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(ui.vp.clientWidth, ui.vp.clientHeight);
  });

  // render loop — keep the live draw-call readout honest
  function loop(): void {
    requestAnimationFrame(loop);
    controls.update();
    renderer.render(scene, camera);
    const dc = ui.panel.querySelector('#dc');
    if (dc) dc.textContent = String(renderer.info.render.calls);
  }
  loop();

  (window as unknown as { __inspector: object }).__inspector = {
    stats: () => (current ? { id: current.id, ...statsOf(holder), drawCalls: renderer.info.render.calls } : null),
    load: (id: string) => {
      const d = defs.find((x) => x.id === id);
      if (d) loadAsset(d);
      return d ? d.id : null;
    },
    capture: (name: string) => captureView(name),
    list: () => defs.map((d) => d.id),
  };
}

// Minimal environment scene clone (avoids importing RoomEnvironment's heavy addon here)
class RoomEnvScene extends THREE.Scene {
  constructor() {
    super();
    const geo = new THREE.BoxGeometry();
    geo.deleteAttribute('uv');
    const roomMat = new THREE.MeshStandardMaterial({ side: THREE.BackSide });
    const room = new THREE.Mesh(geo, roomMat);
    room.scale.setScalar(10);
    this.add(room);
    const main = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ color: 0xffffff }));
    main.position.set(0, 4.2, 0);
    main.scale.setScalar(0.6);
    this.add(main);
    const warm = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ color: 0xffe6c4 }));
    warm.position.set(-3, 1.4, 2);
    warm.scale.setScalar(0.35);
    this.add(warm);
    const cool = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ color: 0xcfe0ff }));
    cool.position.set(3, 1.4, -2);
    cool.scale.setScalar(0.35);
    this.add(cool);
  }
}

main();
