import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

/**
 * Character Lab — the NPC inspection bay of Hotel3D Model Studio.
 *
 * Loads a skinned GLB (`public/models/<name>.glb`) and gives the developer
 * Blender-style controls that used to require a full game CI run:
 *   - orbit + preset cameras (front / 3-4 / side / back / face / feet)
 *   - clip playback with scrub, speed and crossfade
 *   - studio lighting: key/fill/rim intensity, exposure, background swatch
 *   - shading modes: painted vertex colour, matcap-ish clay, normals, wireframe
 *   - material overrides (uniform tint, roughness, metalness) for shader checks
 *   - screenshot export straight from the viewport
 *
 * Everything is also reachable from the console through `window.ModelStudio`,
 * so the asset pipeline can drive the viewer programmatically.
 */

type Shading = 'painted' | 'clay' | 'normals' | 'wire';

const CAMERAS: Record<string, { pos: [number, number, number]; target: [number, number, number] }> = {
  front: { pos: [0, 1.0, 3.4], target: [0, 0.92, 0] },
  threeQuarter: { pos: [1.9, 1.16, 2.7], target: [0, 0.92, 0] },
  side: { pos: [3.3, 1.0, 0.15], target: [0, 0.92, 0] },
  back: { pos: [0, 1.05, -3.3], target: [0, 0.92, 0] },
  face: { pos: [0.16, 1.63, 0.62], target: [0, 1.6, 0] },
  feet: { pos: [0.5, 0.42, 1.05], target: [0, 0.16, 0] },
};

const BACKGROUNDS = ['#d7dde5', '#2b3038', '#12161b', '#e8e2d6', '#1a2b25'];

export type LabApi = {
  setCamera(preset: keyof typeof CAMERAS | { pos: number[]; target: number[] }): void;
  setClip(name: string): void;
  setTime(seconds: number): void;
  setSpeed(v: number): void;
  play(): void;
  pause(): void;
  setShading(mode: Shading): void;
  setBackground(hex: string): void;
  setExposure(v: number): void;
  setKeyLight(v: number): void;
  setFillLight(v: number): void;
  setRimLight(v: number): void;
  setMaterial(opts: { color?: number | null; roughness?: number; metalness?: number }): void;
  screenshot(filename?: string): string;
  info(): Record<string, unknown>;
};

export function CharacterLab() {
  const host = useRef<HTMLDivElement>(null);
  const renderer = useRef<THREE.WebGLRenderer | null>(null);
  const camera = useRef<THREE.PerspectiveCamera | null>(null);
  const controls = useRef<OrbitControls | null>(null);
  const scene = useRef<THREE.Scene | null>(null);
  const mixer = useRef<THREE.AnimationMixer | null>(null);
  const clipList = useRef<THREE.AnimationClip[]>([]);
  const model = useRef<THREE.Object3D | null>(null);
  const lights = useRef<Record<string, THREE.Light>>({});
  const frame = useRef(0);

  const [modelName, setModelName] = useState('roblox_npc');
  const [clips, setClips] = useState<string[]>([]);
  const [clip, setClip] = useState<string>('');
  const [speed, setSpeed] = useState(1);
  const [playing, setPlaying] = useState(true);
  const [shading, setShading] = useState<Shading>('painted');
  const [background, setBackground] = useState(BACKGROUNDS[0]);
  const [exposure, setExposure] = useState(1.0);
  const [keyLight, setKeyLight] = useState(2.1);
  const [fillLight, setFillLight] = useState(0.75);
  const [rimLight, setRimLight] = useState(1.3);
  const [status, setStatus] = useState('memuatkan…');
  const [tris, setTris] = useState(0);

  const api = useRef<LabApi | null>(null);

  /* ---------------------------------------------------------------- setup */
  useEffect(() => {
    const el = host.current!;
    const scene3 = new THREE.Scene();
    scene3.background = new THREE.Color(background);
    scene.current = scene3;

    const cam = new THREE.PerspectiveCamera(38, el.clientWidth / el.clientHeight, 0.02, 120);
    cam.position.set(...CAMERAS.threeQuarter.pos);
    camera.current = cam;

    const r = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
    r.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    r.setSize(el.clientWidth, el.clientHeight);
    r.toneMapping = THREE.ACESFilmicToneMapping;
    r.toneMappingExposure = 1.0;
    r.shadowMap.enabled = true;
    r.shadowMap.type = THREE.PCFSoftShadowMap;
    el.appendChild(r.domElement);
    renderer.current = r;

    const ctl = new OrbitControls(cam, r.domElement);
    ctl.enableDamping = true;
    ctl.dampingFactor = 0.07;
    ctl.target.set(0, 0.92, 0);
    ctl.minDistance = 0.25;
    ctl.maxDistance = 14;
    controls.current = ctl;

    const hemi = new THREE.HemisphereLight(0xf2f6ff, 0x33302c, 0.85);
    scene3.add(hemi);

    const key = new THREE.DirectionalLight(0xfff3e2, 2.1);
    key.position.set(2.4, 4.2, 3.0);
    key.castShadow = true;
    key.shadow.mapSize.set(1024, 1024);
    key.shadow.camera.near = 0.5;
    key.shadow.camera.far = 14;
    key.shadow.bias = -0.0015;
    scene3.add(key);

    const fill = new THREE.DirectionalLight(0xcfe0ff, 0.75);
    fill.position.set(-3.2, 2.0, 2.2);
    scene3.add(fill);

    const rim = new THREE.DirectionalLight(0xffffff, 1.3);
    rim.position.set(-1.0, 2.6, -3.4);
    scene3.add(rim);

    lights.current = { hemi, key, fill, rim };

    const floor = new THREE.Mesh(
      new THREE.CircleGeometry(6, 64),
      new THREE.MeshStandardMaterial({ color: 0x9aa3ad, roughness: 0.95, metalness: 0.0 })
    );
    floor.rotation.x = -Math.PI / 2;
    floor.receiveShadow = true;
    floor.position.y = -0.002;
    scene3.add(floor);

    const grid = new THREE.GridHelper(12, 48, 0x6f7a86, 0x8b95a1);
    (grid.material as THREE.Material).transparent = true;
    (grid.material as THREE.Material).opacity = 0.35;
    grid.position.y = 0.001;
    scene3.add(grid);

    const onResize = () => {
      if (!host.current) return;
      const w = host.current.clientWidth;
      const h = host.current.clientHeight;
      cam.aspect = w / h;
      cam.updateProjectionMatrix();
      r.setSize(w, h);
    };
    window.addEventListener('resize', onResize);

    let alive = true;
    const tick = () => {
      if (!alive) return;
      frame.current = requestAnimationFrame(tick);
      ctl.update();
      mixer.current?.update(0);
      r.render(scene3, cam);
    };
    tick();

    return () => {
      alive = false;
      cancelAnimationFrame(frame.current);
      window.removeEventListener('resize', onResize);
      ctl.dispose();
      r.dispose();
      el.removeChild(r.domElement);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  /* ------------------------------------------------ animation loop / clock */
  useEffect(() => {
    let last = performance.now();
    let raf = 0;
    const step = (now: number) => {
      const dt = Math.min((now - last) / 1000, 0.1);
      last = now;
      if (playing) mixer.current?.update(dt * speed);
      raf = requestAnimationFrame(step);
    };
    raf = requestAnimationFrame(step);
    return () => cancelAnimationFrame(raf);
  }, [playing, speed]);

  /* ------------------------------------------------------------- loading */
  const load = useCallback((name: string) => {
    setStatus('memuatkan…');
    const base = (import.meta as any).env?.BASE_URL ?? '/';
    const url = `${base}models/${name}.glb`;
    new GLTFLoader().load(
      url,
      (gltf) => {
        const sc = scene.current!;
        if (model.current) {
          sc.remove(model.current);
          model.current.traverse((o: any) => {
            o.geometry?.dispose?.();
          });
        }
        const root = gltf.scene;
        root.traverse((o: any) => {
          if (o.isMesh || o.isSkinnedMesh) {
            o.castShadow = true;
            o.receiveShadow = true;
            o.frustumCulled = false;
          }
        });
        sc.add(root);
        model.current = root;

        let count = 0;
        root.traverse((o: any) => {
          if (o.isMesh) count += (o.geometry.index?.count ?? o.geometry.attributes.position?.count ?? 0) / 3;
        });
        setTris(Math.round(count));

        const m = new THREE.AnimationMixer(root);
        mixer.current = m;
        clipList.current = gltf.animations;
        const names = gltf.animations.map((c) => c.name);
        setClips(names);
        if (names.length) {
          const first = names.includes('idle') ? 'idle' : names[0];
          const action = m.clipAction(gltf.animations[names.indexOf(first)]);
          action.play();
          setClip(first);
        }
        m.update(0);
        setStatus(`${name}.glb · ${Math.round(count).toLocaleString()} tri · ${names.length} klip`);
      },
      undefined,
      (err) => setStatus(`gagal memuat ${url}: ${String((err as any)?.message ?? err)}`)
    );
  }, []);

  useEffect(() => {
    load(modelName);
  }, [modelName, load]);

  /* ------------------------------------------------------------ dev API */
  useEffect(() => {
    const setClipByName = (name: string) => {
      const m = mixer.current;
      if (!m || !model.current) return;
      const found = clipList.current.find((c) => c.name === name);
      if (!found) return;
      const next = m.clipAction(found);
      m.stopAllAction();
      next.reset().play();
      setClip(name);
    };
    const shot = (filename = 'character.png') => {
      const r = renderer.current;
      const sc = scene.current;
      const cam = camera.current;
      if (!r || !sc || !cam) return '';
      r.render(sc, cam);
      const data = r.domElement.toDataURL('image/png');
      const a = document.createElement('a');
      a.href = data;
      a.download = filename;
      a.click();
      (window as any).__lastScreenshot = data;
      return data;
    };

    const setShader = (mode: Shading) => {
      setShading(mode);
      model.current?.traverse((o: any) => {
        if (!o.isMesh) return;
        const base = o.userData.__baseMaterial ?? o.material;
        o.userData.__baseMaterial = base;
        if (mode === 'normals') o.material = new THREE.MeshNormalMaterial({ flatShading: false });
        else if (mode === 'clay') o.material = new THREE.MeshStandardMaterial({ color: 0xcfc9c1, roughness: 0.62, metalness: 0.02 });
        else if (mode === 'wire') o.material = new THREE.MeshStandardMaterial({ color: 0x2f6f8f, wireframe: true });
        else o.material = base;
      });
    };

    const a: LabApi = {
      setCamera(preset) {
        const cam = camera.current;
        const ctl = controls.current;
        if (!cam || !ctl) return;
        const p = typeof preset === 'string' ? CAMERAS[preset] ?? CAMERAS.front : preset;
        cam.position.set(p.pos[0], p.pos[1], p.pos[2]);
        ctl.target.set(p.target[0], p.target[1], p.target[2]);
        ctl.update();
      },
      setClip: setClipByName,
      setTime(seconds) {
        mixer.current?.setTime(seconds);
      },
      setSpeed(v) {
        setSpeed(v);
      },
      play() {
        setPlaying(true);
      },
      pause() {
        setPlaying(false);
      },
      setShading: setShader,
      setBackground(hex) {
        setBackground(hex);
        if (scene.current) scene.current.background = new THREE.Color(hex);
      },
      setExposure(v) {
        setExposure(v);
        if (renderer.current) renderer.current.toneMappingExposure = v;
      },
      setKeyLight(v) {
        setKeyLight(v);
        const l = lights.current.key as THREE.DirectionalLight;
        if (l) l.intensity = v;
      },
      setFillLight(v) {
        setFillLight(v);
        const l = lights.current.fill as THREE.DirectionalLight;
        if (l) l.intensity = v;
      },
      setRimLight(v) {
        setRimLight(v);
        const l = lights.current.rim as THREE.DirectionalLight;
        if (l) l.intensity = v;
      },
      setMaterial({ color = null, roughness, metalness }) {
        model.current?.traverse((o: any) => {
          if (!o.isMesh) return;
          const mats = Array.isArray(o.material) ? o.material : [o.material];
          mats.forEach((mat: any) => {
            if (color !== null && color !== undefined && mat.color) mat.color.setHex(color);
            if (roughness !== undefined && 'roughness' in mat) mat.roughness = roughness;
            if (metalness !== undefined && 'metalness' in mat) mat.metalness = metalness;
            mat.needsUpdate = true;
          });
        });
      },
      screenshot: shot,
      info() {
        return {
          model: modelName,
          triangles: tris,
          clips,
          clip,
          shading,
          exposure,
          camera: camera.current?.position.toArray(),
          background,
        };
      },
    };
    api.current = a;
    (window as any).ModelStudio = a;
  }, [modelName, tris, clips, clip, shading, exposure, background]);

  /* keep renderer state in sync with the panel controls */
  useEffect(() => {
    if (renderer.current) renderer.current.toneMappingExposure = exposure;
  }, [exposure]);
  useEffect(() => {
    if (scene.current) scene.current.background = new THREE.Color(background);
  }, [background]);
  useEffect(() => {
    const l = lights.current;
    if (l.key) l.key.intensity = keyLight;
    if (l.fill) l.fill.intensity = fillLight;
    if (l.rim) l.rim.intensity = rimLight;
  }, [keyLight, fillLight, rimLight]);
  useEffect(() => {
    api.current?.setShading(shading);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [shading]);

  const clipRow = useMemo(
    () =>
      clips.map((c) => (
        <button
          key={c}
          onClick={() => {
            const m = mixer.current;
            const found = clipList.current.find((x) => x.name === c);
            if (!m || !found) return;
            m.stopAllAction();
            m.clipAction(found).reset().play();
            setClip(c);
          }}
          className={`lab-chip${c === clip ? ' is-on' : ''}`}
        >
          {c}
        </button>
      )),
    [clips, clip]
  );

  return (
    <div className="lab">
      <div className="lab-viewport" ref={host} />
      <aside className="lab-panel">
        <header>
          <h1>Character Lab</h1>
          <p>{status}</p>
        </header>

        <section>
          <label>Model</label>
          <div className="lab-row">
            {['roblox_npc'].map((n) => (
              <button key={n} className={`lab-chip${n === modelName ? ' is-on' : ''}`} onClick={() => setModelName(n)}>
                {n}
              </button>
            ))}
          </div>
        </section>

        <section>
          <label>Clip</label>
          <div className="lab-row">{clipRow.length ? clipRow : <span className="lab-dim">tiada klip</span>}</div>
          <div className="lab-row">
            <button className="lab-chip" onClick={() => setPlaying((p) => !p)}>
              {playing ? 'pause' : 'play'}
            </button>
            <span className="lab-dim">{speed.toFixed(2)}×</span>
            <input
              type="range"
              min={0.1}
              max={2}
              step={0.05}
              value={speed}
              onChange={(e) => setSpeed(Number(e.target.value))}
            />
          </div>
        </section>

        <section>
          <label>Kamera</label>
          <div className="lab-row">
            {Object.keys(CAMERAS).map((k) => (
              <button key={k} className="lab-chip" onClick={() => api.current?.setCamera(k as keyof typeof CAMERAS)}>
                {k}
              </button>
            ))}
          </div>
        </section>

        <section>
          <label>Shading</label>
          <div className="lab-row">
            {(['painted', 'clay', 'normals', 'wire'] as Shading[]).map((s) => (
              <button key={s} className={`lab-chip${s === shading ? ' is-on' : ''}`} onClick={() => setShading(s)}>
                {s}
              </button>
            ))}
          </div>
        </section>

        <section>
          <label>Latar</label>
          <div className="lab-row">
            {BACKGROUNDS.map((b) => (
              <button
                key={b}
                className={`lab-swatch${b === background ? ' is-on' : ''}`}
                style={{ background: b }}
                onClick={() => setBackground(b)}
              />
            ))}
          </div>
        </section>

        <section>
          <label>Exposure {exposure.toFixed(2)}</label>
          <input type="range" min={0.3} max={2.2} step={0.05} value={exposure} onChange={(e) => setExposure(Number(e.target.value))} />
          <label>Cahaya utama {keyLight.toFixed(2)}</label>
          <input type="range" min={0} max={4} step={0.05} value={keyLight} onChange={(e) => setKeyLight(Number(e.target.value))} />
          <label>Fill {fillLight.toFixed(2)}</label>
          <input type="range" min={0} max={2} step={0.05} value={fillLight} onChange={(e) => setFillLight(Number(e.target.value))} />
          <label>Rim {rimLight.toFixed(2)}</label>
          <input type="range" min={0} max={3} step={0.05} value={rimLight} onChange={(e) => setRimLight(Number(e.target.value))} />
        </section>

        <section>
          <button className="lab-chip" onClick={() => api.current?.screenshot('character.png')}>
            Screenshot
          </button>
        </section>

        <footer>
          <code>window.ModelStudio</code> — setCamera, setClip, setShading, setBackground, setMaterial, screenshot
        </footer>
      </aside>
    </div>
  );
}
