import { Vector3 } from 'three';
import type * as THREE from 'three';
import { type QualityLevel, QUALITY_LABEL } from './renderQuality';

/**
 * Pemantau prestasi untuk skrin jeda.
 *
 * Semua kos pengumpulan hanya aktif bila panel dibuka (`enable()`); bila tertutup,
 * `beginFrame()` pulang 0 dan `record()` keluar serta-merta, jadi enjin tak menanggung
 * apa-apa selain satu semakan boolean setiap bingkai.
 *
 * Dua perkara diukur:
 *  1. Masa bingkai sebenar (bukan teori): jarak antara bingkai yang benar-benar dilukis,
 *     masa JS/simulasi (CPU), dan masa GPU bila browser sokong `EXT_disjoint_timer_query_webgl2`
 *     (Chrome mematikannya; Firefox/Safari kadang-kadang ada — jadi ada fallback "—").
 *  2. Kandungan scene: draw call, triangle, geometri, tekstur (dengan anggaran VRAM) dan
 *     pecahan ikut bilik, supaya nampak kenapa satu bilik lebih berat dari bilik lain.
 */

export interface PerfGroup {
  key: string;
  label: string;
  meshes: number;
  drawCalls: number;
  triangles: number;
}

export interface PerfMeshWeight {
  name: string;
  room: string;
  triangles: number;
  material: string;
}

export interface PerfTextureWeight {
  name: string;
  mb: number;
  size: string;
}

export interface RoomHistoryEntry {
  key: string;
  label: string;
  frames: number;
  avgMs: number;
  worstMs: number;
  spikes: number;
}

export interface PerfSnapshot {
  active: boolean;
  samples: number;
  simPaused: boolean;
  fps: number;
  frameAvg: number;
  frameP95: number;
  frameMax: number;
  cpuAvg: number;
  cpuP95: number;
  simAvg: number;
  gpuAvg: number | null;
  gpuStatus: string;
  jankPercent: number;
  spikeCount: number;
  lastSpike: number | null;
  calls: number;
  triangles: number;
  lines: number;
  points: number;
  geometries: number;
  textures: number;
  sceneTextures: number;
  programs: number;
  drawCallEstimate: number;
  sceneMeshes: number;
  sceneTriangles: number;
  textureMb: number;
  heapMb: number | null;
  canvas: { w: number; h: number; dpr: number; ratio: number; antialias: boolean; software: boolean };
  gpu: string;
  room: PerfGroup | null;
  groups: PerfGroup[];
  heaviest: PerfMeshWeight[];
  topTextures: PerfTextureWeight[];
  /** Kualiti render (pixel ratio) yang sedang dipakai. */
  quality: QualityLevel;
  qualityLabel: string;
  lights: { total: number; types: string; dark: number };
  transparent: { meshes: number; triangles: number };
  cpuRender: number;
  scanMs: number;
  /** Purata masa bingkai setiap bilik sejak panel dibuka — bukti "bilik mana lambat". */
  roomHistory: RoomHistoryEntry[];
  build: string;
  /** Diagnosa ringkas: di mana beban sebenarnya (CPU/simulasi, draw call, atau GPU). */
  verdict: string;
}

interface FrameSample {
  frameMs: number;
  simMs: number;
  cpuMs: number;
  gpuMs: number | null;
  calls: number;
  triangles: number;
  lines: number;
  points: number;
}

interface AttachContext {
  renderer: THREE.WebGLRenderer;
  scene: THREE.Scene;
  camera: THREE.PerspectiveCamera;
  roomAt: (x: number, z: number) => string;
  roomLabel: (id: string) => string;
  buildId: string;
  /** Golden hour on/off — ujian A/B tanpa mengubah kod. */
  setGoldenHour?: (on: boolean) => void;
}

const MAX_SAMPLES = 240;
const SCAN_INTERVAL_MS = 2000;

/** Triangle count of a geometry, tolerant of missing attributes. */
function triangleCount(geometry: THREE.BufferGeometry | undefined): number {
  if (!geometry) return 0;
  if (geometry.index) return geometry.index.count / 3;
  const position = geometry.getAttribute('position');
  return position ? position.count / 3 : 0;
}

function textureBytes(texture: THREE.Texture): number {
  const image = texture.image as { width?: number; height?: number } | null | undefined;
  const w = image?.width ?? 0;
  const h = image?.height ?? 0;
  if (!w || !h) return 0;
  // RGBA8 anggaran; format mampat (KTX2/WebP) sebenarnya lebih kecil.
  return w * h * 4;
}

function textureSizeLabel(texture: THREE.Texture): string {
  const image = texture.image as { width?: number; height?: number } | null | undefined;
  const w = image?.width ?? 0;
  const h = image?.height ?? 0;
  return w && h ? `${w}×${h}` : '?';
}

const TEXTURE_SLOTS = [
  'map',
  'normalMap',
  'roughnessMap',
  'metalnessMap',
  'aoMap',
  'alphaMap',
  'emissiveMap',
  'bumpMap',
  'displacementMap',
  'lightMap',
  'specularMap',
  'envMap',
  'clearcoatMap',
  'sheenColorMap',
] as const;

class PerfMonitor {
  private ctx: AttachContext | null = null;
  private enabled = false;
  private samples: FrameSample[] = [];
  private lastFrameAt = 0;
  private lastScanAt = 0;
  private gpuExt: {
    TIME_ELAPSED_EXT: number;
    QUERY_RESULT_AVAILABLE: number;
    QUERY_RESULT: number;
    GPU_DISJOINT_EXT: number;
  } | null = null;
  private gpuProbed = false;
  private gpuStatus = 'belum diukur';
  private gpuQuery: WebGLQuery | null = null;
  private gpuPending: WebGLQuery[] = [];
  private gpuMsSamples: number[] = [];
  private groups: PerfGroup[] = [];
  private heaviest: PerfMeshWeight[] = [];
  private topTextures: PerfTextureWeight[] = [];
  private textureMb = 0;
  private sceneMeshes = 0;
  private sceneTriangles = 0;
  private drawCallEstimate = 0;
  private spikeCount = 0;
  private lastSpike: number | null = null;
  private roomGroup: PerfGroup | null = null;
  private sceneTextures = 0;
  private simPaused = false;
  private roomStats = new Map<string, { label: string; frames: number; totalMs: number; worstMs: number; spikes: number }>();
  private lightTotal = 0;
  private lightTypes = new Map<string, number>();
  private darkLights = 0;
  private transparentMeshes = 0;
  private transparentTriangles = 0;
  private qualitySet: ((level: QualityLevel) => void) | null = null;
  private qualityGet: (() => QualityLevel) | null = null;
  private hideOtherRooms = false;
  private hideTransparent = false;
  private savedVisibility = new Map<THREE.Object3D, boolean>();
  private scanMs = 0;
  private skipSpikeFrame = false;

  attach(ctx: AttachContext): void {
    this.ctx = ctx;
  }

  detach(): void {
    this.disable();
    this.ctx = null;
  }

  enable(): void {
    if (this.enabled) return;
    this.enabled = true;
    this.samples = [];
    this.gpuMsSamples = [];
    this.spikeCount = 0;
    this.lastSpike = null;
    this.lastFrameAt = 0;
    this.lastScanAt = 0;
    this.probeGpuTimer();
    this.roomStats.clear();
    this.scan();
  }

  disable(): void {
    this.enabled = false;
    this.probeReset();
  }

  isEnabled(): boolean {
    return this.enabled;
  }

  /**
   * Simulasi berhenti semasa jeda. Masa bingkai tetap direkod (berguna untuk lihat kos
   * render), tetapi sejarah ikut bilik tidak dikotori oleh bingkai jeda yang lebih ringan.
   */
  setSimPaused(value: boolean): void {
    this.simPaused = value;
  }

  setQualityHandler(set: (level: QualityLevel) => void, get: () => QualityLevel): void {
    this.qualitySet = set;
    this.qualityGet = get;
  }

  quality(): QualityLevel {
    return this.qualityGet?.() ?? 'tinggi';
  }

  setQuality(level: QualityLevel): void {
    this.qualitySet?.(level);
    this.scan();
  }

  /** Ujian A/B: hidup/matikan golden hour (palet + grade + cahaya palsu). */
  setGoldenHour(on: boolean): void {
    this.ctx?.setGoldenHour?.(on);
    this.scan();
  }

  /** Ujian A/B: sorok bahagian scene untuk lihat apa yang sebenarnya makan masa. */
  setDiagnostic(name: 'rooms' | 'transparent', value: boolean): void {
    if (name === 'rooms') this.hideOtherRooms = value;
    else this.hideTransparent = value;
    this.applyDiagnostics();
    this.scan();
  }

  private applyDiagnostics(): void {
    const ctx = this.ctx;
    if (!ctx) return;
    this.savedVisibility.forEach((visible, object) => {
      object.visible = visible;
    });
    this.savedVisibility.clear();
    if (!this.hideOtherRooms && !this.hideTransparent) return;
    const room = ctx.roomAt(ctx.camera.position.x, ctx.camera.position.z);
    const position = new Vector3();
    ctx.scene.traverse((object) => {
      const mesh = object as THREE.Mesh;
      if (!mesh.isMesh) return;
      let hide = false;
      if (this.hideTransparent) {
        const materials = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
        hide = materials.some((m) => Boolean(m && (m as THREE.Material).transparent));
      }
      if (!hide && this.hideOtherRooms) {
        mesh.getWorldPosition(position);
        const id = (mesh.userData?.roomId as string | undefined) ?? ctx.roomAt(position.x, position.z);
        hide = id !== room;
      }
      if (hide && mesh.visible) {
        this.savedVisibility.set(mesh, mesh.visible);
        mesh.visible = false;
      }
    });
  }

  /** Dipanggil di awal bingkai; pulang timestamp untuk `record()`. */
  beginFrame(): number {
    if (!this.enabled) return 0;
    const now = performance.now();
    this.beginGpuQuery();
    return now;
  }

  /** Dipanggil selepas `updateSimulation()` dan selepas `renderer.render()`. */
  record(startedAt: number, simulationEndedAt: number, renderedAt: number): void {
    if (!this.enabled || !startedAt || !this.ctx) return;
    this.endGpuQuery();
    const frameMs = this.lastFrameAt > 0 ? startedAt - this.lastFrameAt : 0;
    this.lastFrameAt = startedAt;
    const info = this.ctx.renderer.info;
    this.samples.push({
      frameMs,
      simMs: simulationEndedAt - startedAt,
      cpuMs: renderedAt - startedAt,
      gpuMs: null,
      calls: info.render.calls,
      triangles: info.render.triangles,
      lines: info.render.lines,
      points: info.render.points,
    });
    if (this.samples.length > MAX_SAMPLES) this.samples.shift();
    // The 2-second scene scan is the tool's own cost, not the game's: do not report it as a
    // stutter, or the panel blames the game for the panel.
    const scanFrame = this.skipSpikeFrame;
    this.skipSpikeFrame = false;
    if (frameMs > 33 && !scanFrame) {
      this.spikeCount += 1;
      this.lastSpike = Math.round(frameMs);
    }
    // attribute this frame to the room the camera is standing in (also while paused: the
    // render cost is what the player is complaining about, so the history is still useful)
    const pos = this.ctx.camera.position;
    const roomKey = this.ctx.roomAt(pos.x, pos.z);
    const stat = this.roomStats.get(roomKey) ?? {
      label: this.ctx.roomLabel(roomKey),
      frames: 0,
      totalMs: 0,
      worstMs: 0,
      spikes: 0,
    };
    stat.frames += 1;
    stat.totalMs += frameMs;
    stat.worstMs = Math.max(stat.worstMs, frameMs);
    if (frameMs > 33) stat.spikes += 1;
    this.roomStats.set(roomKey, stat);
    this.pollGpuQueries();
    if (renderedAt - this.lastScanAt > SCAN_INTERVAL_MS) {
      this.scan();
      this.skipSpikeFrame = true;
    }
  }

  snapshot(): PerfSnapshot {
    const s = this.samples;
    const frames = s.map((x) => x.frameMs).filter((v) => v > 0);
    const cpus = s.map((x) => x.cpuMs);
    const sorted = [...frames].sort((a, b) => a - b);
    const p95 = sorted.length ? sorted[Math.min(sorted.length - 1, Math.floor(sorted.length * 0.95))] : 0;
    const gpuAvg = this.gpuMsSamples.length
      ? this.gpuMsSamples.reduce((a, b) => a + b, 0) / this.gpuMsSamples.length
      : null;
    const info = this.ctx?.renderer.info;
    const last = s[s.length - 1];
    const jankFrames = frames.filter((v) => v > 20).length;
    return {
      active: this.enabled,
      samples: s.length,
      simPaused: this.simPaused,
      fps: frames.length ? 1000 / (frames.reduce((a, b) => a + b, 0) / frames.length) : 0,
      frameAvg: frames.length ? frames.reduce((a, b) => a + b, 0) / frames.length : 0,
      frameP95: p95,
      frameMax: frames.length ? Math.max(...frames) : 0,
      cpuAvg: cpus.length ? cpus.reduce((a, b) => a + b, 0) / cpus.length : 0,
      cpuP95: (() => {
        const sortedCpu = [...cpus].sort((a, b) => a - b);
        return sortedCpu.length ? sortedCpu[Math.floor(sortedCpu.length * 0.95)] : 0;
      })(),
      simAvg: cpus.length ? s.reduce((a, b) => a + b.simMs, 0) / s.length : 0,
      gpuAvg,
      gpuStatus: this.gpuStatus,
      jankPercent: frames.length ? (jankFrames / frames.length) * 100 : 0,
      spikeCount: this.spikeCount,
      lastSpike: this.lastSpike,
      calls: last?.calls ?? info?.render.calls ?? 0,
      triangles: last?.triangles ?? info?.render.triangles ?? 0,
      lines: last?.lines ?? info?.render.lines ?? 0,
      points: last?.points ?? info?.render.points ?? 0,
      geometries: info?.memory.geometries ?? 0,
      textures: info?.memory.textures ?? 0,
      sceneTextures: this.sceneTextures,
      programs: info?.programs?.length ?? 0,
      drawCallEstimate: this.drawCallEstimate,
      sceneMeshes: this.sceneMeshes,
      sceneTriangles: this.sceneTriangles,
      textureMb: this.textureMb,
      heapMb: this.heapMb(),
      canvas: this.canvasInfo(),
      gpu: this.gpuName(),
      room: this.roomGroup,
      groups: this.groups,
      heaviest: this.heaviest,
      topTextures: this.topTextures,
      quality: this.quality(),
      qualityLabel: QUALITY_LABEL[this.quality()],
      lights: {
        total: this.lightTotal,
        types: [...this.lightTypes.entries()].map(([k, v]) => `${k}×${v}`).join(' '),
        dark: this.darkLights,
      },
      transparent: { meshes: this.transparentMeshes, triangles: this.transparentTriangles },
      scanMs: this.scanMs,
      cpuRender: cpus.length ? cpus.reduce((a, b) => a + b, 0) / cpus.length - s.reduce((a, b) => a + b.simMs, 0) / s.length : 0,
      roomHistory: [...this.roomStats.entries()]
        .map(([key, v]) => ({
          key,
          label: v.label,
          frames: v.frames,
          avgMs: v.totalMs / Math.max(1, v.frames),
          worstMs: v.worstMs,
          spikes: v.spikes,
        }))
        .filter((entry) => entry.frames >= 5)
        .sort((a, b) => b.avgMs - a.avgMs)
        .slice(0, 6),
      build: this.ctx?.buildId ?? '?',
      verdict: this.verdict(frames.length, gpuAvg, last?.calls ?? 0),
    };
  }

  /** Terjemah nombor jadi satu ayat yang boleh terus bertindak. */
  private verdict(sampleCount: number, gpuAvg: number | null, calls: number): string {
    if (sampleCount < 20) return 'Kumpul sampel… biar 1–2 saat.';
    const frames = this.samples.map((x) => x.frameMs).filter((v) => v > 0);
    const frameAvg = frames.reduce((a, b) => a + b, 0) / Math.max(1, frames.length);
    const cpuAvg = this.samples.reduce((a, b) => a + b.cpuMs, 0) / this.samples.length;
    const simAvg = this.samples.reduce((a, b) => a + b.simMs, 0) / this.samples.length;
    const renderCpu = cpuAvg - simAvg;
    if (frameAvg <= 18 && cpuAvg <= 8) return 'Sihat — bingkai di bawah 18 ms, CPU lega.';
    if (simAvg >= 8) return `Simulasi JS berat: ${simAvg.toFixed(1)} ms/bingkai (NPC, audit bilik, raycast).`;
    if (renderCpu >= 8 && calls < 260) {
      return `CPU render ${renderCpu.toFixed(1)} ms untuk hanya ${calls} draw call — pada Android ini selalunya CPU tunggu GPU (back-pressure), bukan JS. Uji: turunkan Kualiti render ke 1× atau 0.75× dan bandingkan.`;
    }
    if (renderCpu >= 8) return `Penyediaan render di CPU berat: ${renderCpu.toFixed(1)} ms/bingkai.`;
    if (calls >= 220) return `Draw call tinggi (${calls}) — banyak objek kecil berasingan; elok digabung.`;
    if (gpuAvg !== null && gpuAvg >= 12) return `GPU berat: ${gpuAvg.toFixed(1)} ms kerja GPU setiap bingkai.`;
    if (frameAvg > 18) {
      return `CPU ringan (${cpuAvg.toFixed(1)} ms) tapi bingkai ${frameAvg.toFixed(1)} ms — beban GPU/isi piksel (pixelRatio ${(this.ctx?.renderer.getPixelRatio() ?? 1).toFixed(2)}×).`;
    }
    return 'Sederhana — takde satu punca dominan.';
  }

  /** Laporan teks penuh untuk "Salin" — senang tampal ke WhatsApp/isu. */
  reportText(): string {
    const s = this.snapshot();
    const n1 = (v: number): string => v.toFixed(1);
    const lines = [
      `HOTEL PENGURUS 3D — SEMAKAN PRESTASI (build ${s.build})`,
      `GPU: ${s.gpu}`,
      `Kanvas: ${s.canvas.w}×${s.canvas.h} @ ratio ${s.canvas.ratio} (dpr ${s.canvas.dpr}) | antialias ${s.canvas.antialias ? 'ya' : 'tidak'} | softwareGL ${s.canvas.software ? 'YA' : 'tidak'}`,
      '',
      `FPS ${n1(s.fps)} | bingkai purata ${n1(s.frameAvg)} ms | p95 ${n1(s.frameP95)} ms | max ${n1(s.frameMax)} ms`,
      `CPU/JS ${n1(s.cpuAvg)} ms (p95 ${n1(s.cpuP95)}) — simulasi ${n1(s.simAvg)} ms, hantar render ${n1(s.cpuAvg - s.simAvg)} ms`,
      `GPU ${s.gpuAvg === null ? '—' : `${n1(s.gpuAvg)} ms`} (${s.gpuStatus})`,
      `DIAGNOSA: ${s.verdict}`,
      `Bingkai tersekat: ${s.spikeCount}× > 33 ms | jank ${n1(s.jankPercent)}% (>20 ms)`,
      '',
      `Draw call ${s.calls} (anggaran scene ${s.drawCallEstimate} / ${s.sceneMeshes} mesh) | triangle dilukis ${Math.round(s.triangles).toLocaleString()} daripada ${Math.round(s.sceneTriangles).toLocaleString()} dalam scene`,
      `Geometri ${s.geometries} | tekstur di GPU ${s.textures}, dalam scene ${s.sceneTextures} (~${n1(s.textureMb)} MB) | program shader ${s.programs}`,
      `Heap JS ${s.heapMb === null ? 'tidak tersedia' : `${n1(s.heapMb)} MB`}`,
      '',
      s.room ? `BILIK SEMASA: ${s.room.label} — ${s.room.meshes} mesh, ~${s.room.drawCalls} draw call, ${Math.round(s.room.triangles).toLocaleString()} triangle` : 'Bilik semasa: (di luar bilik)',
      '',
      'SEJARAH BINGKAI IKUT BILIK (sejak panel dibuka):',
      ...s.roomHistory.map(
        (r) =>
          `  ${r.label.padEnd(18)} purata ${n1(r.avgMs).padStart(6)} ms  teruk ${n1(r.worstMs).padStart(6)} ms  ${r.spikes}× tersekat  (${r.frames} bingkai)`
      ),
      '',
      'PECAHAN IKUT RUANG:',
      ...s.groups.map(
        (g) =>
          `  ${g.label.padEnd(18)} ${String(g.meshes).padStart(4)} mesh  ~${String(g.drawCalls).padStart(4)} call  ${Math.round(g.triangles).toLocaleString().padStart(9)} tri`
      ),
      '',
      'MESH TERBERAT (triangle):',
      ...s.heaviest.map((m) => `  ${Math.round(m.triangles).toLocaleString().padStart(9)} tri  ${m.room.padEnd(14)} ${m.name}`),
      '',
      '',
      `Kualiti render: ${QUALITY_LABEL[this.quality()]} (pixel ratio ${(this.ctx?.renderer.getPixelRatio() ?? 1).toFixed(2)}×)`,
      `Lampu: ${this.lightTotal} (${[...this.lightTypes.entries()].map(([k, v]) => `${k}x${v}`).join(' ')}) — ${this.darkLights} padam tapi masih dalam adegan`,
      `Objek lutsinar: ${this.transparentMeshes} mesh, ${Math.round(this.transparentTriangles).toLocaleString()} triangle (overdraw)`,
      '',
      'TEKSTUR TERBESAR:',
      ...s.topTextures.map((t) => `  ${t.mb.toFixed(2).padStart(6)} MB  ${t.size.padStart(11)}  ${t.name}`),
    ];
    return lines.join('\n');
  }

  private heapMb(): number | null {
    const mem = (performance as unknown as { memory?: { usedJSHeapSize: number } }).memory;
    return mem ? mem.usedJSHeapSize / (1024 * 1024) : null;
  }

  private canvasInfo(): PerfSnapshot['canvas'] {
    const renderer = this.ctx?.renderer;
    const el = renderer?.domElement;
    return {
      w: el?.width ?? 0,
      h: el?.height ?? 0,
      dpr: typeof window !== 'undefined' ? window.devicePixelRatio || 1 : 1,
      ratio: renderer?.getPixelRatio() ?? 1,
      antialias: Boolean(renderer?.getContext().getContextAttributes()?.antialias),
      software: /SwiftShader|llvmpipe|softpipe|Software|Basic Render/i.test(this.gpuName()),
    };
  }

  private gpuName(): string {
    const renderer = this.ctx?.renderer;
    if (!renderer) return '?';
    try {
      const gl = renderer.getContext();
      const ext = gl.getExtension('WEBGL_debug_renderer_info');
      if (!ext) return 'tidak didedahkan browser';
      return String(gl.getParameter(ext.UNMASKED_RENDERER_WEBGL) ?? '?');
    } catch {
      return '?';
    }
  }

  private probeGpuTimer(): void {
    if (this.gpuProbed || !this.ctx) return;
    this.gpuProbed = true;
    try {
      const gl = this.ctx.renderer.getContext() as WebGL2RenderingContext;
      const ext = gl.getExtension('EXT_disjoint_timer_query_webgl2');
      if (!ext) {
        this.gpuStatus = 'browser matikan timer GPU (guna anggaran CPU)';
        return;
      }
      this.gpuExt = ext as unknown as NonNullable<PerfMonitor['gpuExt']>;
      this.gpuStatus = 'timer GPU aktif';
    } catch {
      this.gpuStatus = 'timer GPU gagal';
    }
  }

  private probeReset(): void {
    if (!this.ctx) return;
    try {
      const gl = this.ctx.renderer.getContext() as WebGL2RenderingContext;
      if (this.gpuQuery) gl.deleteQuery(this.gpuQuery);
      this.gpuPending.forEach((q) => gl.deleteQuery(q));
    } catch {
      // Abaikan: konteks mungkin sudah hilang.
    }
    this.gpuQuery = null;
    this.gpuPending = [];
    this.gpuExt = null;
    this.gpuProbed = false;
  }

  private beginGpuQuery(): void {
    if (!this.gpuExt || !this.ctx || this.gpuQuery) return;
    try {
      const gl = this.ctx.renderer.getContext() as WebGL2RenderingContext;
      const query = gl.createQuery();
      if (!query) return;
      gl.beginQuery(this.gpuExt.TIME_ELAPSED_EXT, query);
      this.gpuQuery = query;
    } catch {
      this.gpuExt = null;
    }
  }

  private endGpuQuery(): void {
    if (!this.gpuQuery || !this.gpuExt || !this.ctx) return;
    try {
      const gl = this.ctx.renderer.getContext() as WebGL2RenderingContext;
      gl.endQuery(this.gpuExt.TIME_ELAPSED_EXT);
      this.gpuPending.push(this.gpuQuery);
      if (this.gpuPending.length > 8) {
        const stale = this.gpuPending.shift();
        if (stale) gl.deleteQuery(stale);
      }
    } catch {
      // Abaikan
    }
    this.gpuQuery = null;
  }

  private pollGpuQueries(): void {
    if (!this.gpuExt || !this.ctx || this.gpuPending.length === 0) return;
    try {
      const gl = this.ctx.renderer.getContext() as WebGL2RenderingContext;
      const ext = this.gpuExt;
      const disjoint = gl.getParameter(ext.GPU_DISJOINT_EXT);
      for (let i = this.gpuPending.length - 1; i >= 0; i -= 1) {
        const query = this.gpuPending[i];
        const available = gl.getQueryParameter(query, ext.QUERY_RESULT_AVAILABLE);
        if (!available) continue;
        if (!disjoint) {
          const ns = gl.getQueryParameter(query, ext.QUERY_RESULT) as number;
          this.gpuMsSamples.push(ns / 1e6);
          if (this.gpuMsSamples.length > 120) this.gpuMsSamples.shift();
        }
        gl.deleteQuery(query);
        this.gpuPending.splice(i, 1);
      }
    } catch {
      this.gpuExt = null;
    }
  }

  /** Imbas scene: draw call, triangle, tekstur dan pecahan ikut bilik. */
  private scan(): void {
    const ctx = this.ctx;
    if (!ctx) return;
    const scanStarted = performance.now();
    this.lastScanAt = scanStarted;
    const groups = new Map<string, PerfGroup>();
    const textures = new Map<string, PerfTextureWeight>();
    const heaviest: PerfMeshWeight[] = [];
    let meshes = 0;
    let triangles = 0;
    let drawCalls = 0;
    const position = new Vector3();

    let lightTotal = 0;
    let darkLights = 0;
    const lightTypes = new Map<string, number>();
    let transparentMeshes = 0;
    let transparentTriangles = 0;

    ctx.scene.updateMatrixWorld(false);
    ctx.scene.traverse((object) => {
      const light = object as THREE.Light;
      if (light.isLight) {
        lightTotal += 1;
        const type = light.type.replace('Light', '');
        lightTypes.set(type, (lightTypes.get(type) ?? 0) + 1);
        if (!light.visible || light.intensity <= 0.01) darkLights += 1;
        return;
      }
      const mesh = object as THREE.Mesh;
      if (!mesh.isMesh || !mesh.visible) return;
      meshes += 1;
      const calls = 1;
      const instanced = (mesh as THREE.InstancedMesh).isInstancedMesh ? (mesh as THREE.InstancedMesh).count : 1;
      const tris = triangleCount(mesh.geometry) * instanced;
      triangles += tris;
      drawCalls += calls;

      mesh.getWorldPosition(position);
      const roomId = (mesh.userData?.roomId as string | undefined) ?? ctx.roomAt(position.x, position.z);
      if (!groups.has(roomId)) {
        groups.set(roomId, { key: roomId, label: ctx.roomLabel(roomId), meshes: 0, drawCalls: 0, triangles: 0 });
      }
      const group = groups.get(roomId)!;
      group.meshes += 1;
      group.drawCalls += calls;
      group.triangles += tris;

      const material = (Array.isArray(mesh.material) ? mesh.material[0] : mesh.material) as THREE.Material | undefined;
      heaviest.push({
        name: mesh.name || (material && material.name) || object.type,
        room: ctx.roomLabel(roomId),
        triangles: tris,
        material: material ? material.type.replace('Material', '') : '?',
      });

      const mats = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
      if (mats.some((m) => Boolean(m && (m as THREE.Material).transparent))) {
        transparentMeshes += 1;
        transparentTriangles += tris;
      }
      for (const mat of mats) {
        if (!mat) continue;
        for (const slot of TEXTURE_SLOTS) {
          const tex = (mat as unknown as Record<string, THREE.Texture | undefined>)[slot];
          if (!tex || !tex.isTexture) continue;
          const key = tex.uuid;
          const bytes = textureBytes(tex);
          const existing = textures.get(key);
          if (existing) {
            existing.mb = Math.max(existing.mb, bytes / (1024 * 1024));
          } else {
            textures.set(key, {
              name: tex.name || (tex.image as { src?: string } | null)?.src?.split('/').pop() || `${slot}#${textures.size}`,
              mb: bytes / (1024 * 1024),
              size: textureSizeLabel(tex),
            });
          }
        }
      }
    });

    this.lightTotal = lightTotal;
    this.lightTypes = lightTypes;
    this.darkLights = darkLights;
    this.transparentMeshes = transparentMeshes;
    this.transparentTriangles = transparentTriangles;
    this.sceneMeshes = meshes;
    this.sceneTriangles = triangles;
    this.drawCallEstimate = drawCalls;
    this.groups = [...groups.values()].sort((a, b) => b.triangles - a.triangles);
    this.heaviest = heaviest.sort((a, b) => b.triangles - a.triangles).slice(0, 8);
    const textureList = [...textures.values()].sort((a, b) => b.mb - a.mb);
    this.topTextures = textureList.slice(0, 6);
    this.textureMb = textureList.reduce((sum, t) => sum + t.mb, 0);
    this.sceneTextures = textureList.length;

    const playerRoom = ctx.roomAt(ctx.camera.position.x, ctx.camera.position.z);
    this.roomGroup = this.groups.find((g) => g.key === playerRoom) ?? null;
    this.scanMs = performance.now() - scanStarted;
  }
}

export const perfMonitor = new PerfMonitor();
