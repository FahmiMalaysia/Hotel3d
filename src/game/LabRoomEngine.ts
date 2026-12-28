import * as THREE from 'three';
import { LAB_PALETTE, LAB_STANDARDS } from './labStandards';

const TARGET_FRAME_MS = 1000 / 60;
const WALK_SPEED = 2.8;
const PLAYER_RADIUS = 0.35;

/**
 * Enjin Three.js ringan untuk Bilik Ujian Aset CC0 (Langkah 1 sahaja).
 * Mengandungi tepat 6 BoxGeometry tebal 0.15m (4 dinding, lantai, siling)
 * dengan warna sahaja daripada palet 5 warna. Tiada pintu, tingkap, tekstur,
 * atau perabot tambahan.
 */
export class LabRoomEngine {
  private container: HTMLElement;
  private renderer: THREE.WebGLRenderer;
  private scene: THREE.Scene;
  private camera: THREE.PerspectiveCamera;
  private isSoftwareGl: boolean;

  private playerX = 0;
  private playerZ = 1.95;
  private yaw = 0; // menghadap Utara (-Z)
  private pitch = -0.05;

  private keys = new Set<string>();
  private touchMove = { x: 0, y: 0 };
  private lookPointerId: number | null = null;
  private lookDragActive = false;
  private lastLookX = 0;
  private lastLookY = 0;

  private frameId = 0;
  private lastTime = 0;
  private lastRenderTime = 0;
  private disposed = false;
  private resizeObserver: ResizeObserver;
  private unbindEvents: () => void = () => {};

  constructor(container: HTMLElement) {
    this.container = container;

    this.isSoftwareGl = (() => {
      try {
        const probe = document.createElement('canvas').getContext('webgl2');
        if (!probe) return true;
        const ext = probe.getExtension('WEBGL_debug_renderer_info');
        const param = ext ? ext.UNMASKED_RENDERER_WEBGL : probe.RENDERER;
        const gpu = String(probe.getParameter(param));
        probe.getExtension('WEBGL_lose_context')?.loseContext();
        return /SwiftShader|llvmpipe|softpipe|Software|Basic Render/i.test(gpu);
      } catch {
        return true;
      }
    })();

    this.renderer = new THREE.WebGLRenderer({
      antialias: !this.isSoftwareGl,
      powerPreference: 'high-performance',
      preserveDrawingBuffer: false,
    });
    this.renderer.outputColorSpace = THREE.SRGBColorSpace;
    this.renderer.setPixelRatio(this.isSoftwareGl ? 1 : Math.min(window.devicePixelRatio || 1, 1.5));
    this.renderer.shadowMap.enabled = false;
    this.renderer.domElement.style.width = '100%';
    this.renderer.domElement.style.height = '100%';
    this.renderer.domElement.style.display = 'block';
    this.renderer.domElement.setAttribute('data-testid', 'lab-room-canvas');
    container.appendChild(this.renderer.domElement);

    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color(LAB_PALETTE.stoneGray);

    const width = container.clientWidth || window.innerWidth;
    const height = container.clientHeight || window.innerHeight;
    this.camera = new THREE.PerspectiveCamera(72, width / Math.max(1, height), 0.1, 40);
    this.camera.rotation.order = 'YXZ';
    this.camera.position.set(this.playerX, LAB_STANDARDS.eyeHeight, this.playerZ);
    this.camera.rotation.set(this.pitch, this.yaw, 0, 'YXZ');
    this.renderer.setSize(width, height);

    this.buildLighting();
    this.buildEmptyRoom();
    this.bindEvents();

    this.resizeObserver = new ResizeObserver(() => this.handleResize());
    this.resizeObserver.observe(container);

    this.lastTime = performance.now();
    this.tick();
  }

  public setTouchMove(dx: number, dy: number): void {
    this.touchMove.x = Math.max(-1, Math.min(1, dx));
    this.touchMove.y = Math.max(-1, Math.min(1, dy));
  }

  public getRoomInfo(): { meshes: number; triangles: number } {
    let meshes = 0;
    let triangles = 0;
    this.scene.traverse((obj) => {
      if (obj instanceof THREE.Mesh) {
        meshes += 1;
        const geo = obj.geometry;
        if (geo.index) {
          triangles += geo.index.count / 3;
        } else if (geo.attributes.position) {
          triangles += geo.attributes.position.count / 3;
        }
      }
    });
    return { meshes, triangles };
  }

  private buildLighting(): void {
    // 1 HemisphereLight + 1 DirectionalLight (tanpa bayang masa nyata)
    // Guna Krim Hangat untuk lantunan bawah supaya siling kekal cerah, bukan coklat.
    const hemi = new THREE.HemisphereLight(LAB_PALETTE.creamWarm, LAB_PALETTE.creamWarm, 0.95);
    this.scene.add(hemi);

    // Sudut serong supaya dinding Utara, Barat & Timur kelihatan jelas berbeza nada
    const dir = new THREE.DirectionalLight(LAB_PALETTE.creamWarm, 0.72);
    dir.position.set(2.4, 3.2, 1.8);
    dir.castShadow = false;
    this.scene.add(dir);
  }

  private buildEmptyRoom(): void {
    const W = LAB_STANDARDS.roomWidth; // 4.0m
    const L = LAB_STANDARDS.roomLength; // 5.0m
    const H = LAB_STANDARDS.roomHeight; // 2.8m
    const T = LAB_STANDARDS.slabThickness; // 0.15m

    // Warna sahaja daripada palet 5 warna (tiada tekstur)
    const wallMat = new THREE.MeshLambertMaterial({ color: LAB_PALETTE.creamWarm });
    const ceilingMat = new THREE.MeshLambertMaterial({
      color: LAB_PALETTE.creamWarm,
      emissive: 0x2a2620,
    });
    const floorMat = new THREE.MeshLambertMaterial({ color: LAB_PALETTE.oakWood });

    // Lantai: permukaan dalam tepat pada y = 0
    const floor = new THREE.Mesh(new THREE.BoxGeometry(W + T * 2, T, L + T * 2), floorMat);
    floor.name = 'lab_floor';
    floor.position.set(0, -T / 2, 0);
    this.scene.add(floor);

    // Siling: permukaan dalam tepat pada y = 2.8m
    const ceiling = new THREE.Mesh(new THREE.BoxGeometry(W + T * 2, T, L + T * 2), ceilingMat);
    ceiling.name = 'lab_ceiling';
    ceiling.position.set(0, H + T / 2, 0);
    this.scene.add(ceiling);

    // Dinding Utara (-Z): permukaan dalam tepat pada z = -2.5m
    const wallNorth = new THREE.Mesh(new THREE.BoxGeometry(W + T * 2, H, T), wallMat);
    wallNorth.name = 'lab_wall_north';
    wallNorth.position.set(0, H / 2, -(L / 2 + T / 2));
    this.scene.add(wallNorth);

    // Dinding Selatan (+Z): permukaan dalam tepat pada z = +2.5m
    const wallSouth = new THREE.Mesh(new THREE.BoxGeometry(W + T * 2, H, T), wallMat);
    wallSouth.name = 'lab_wall_south';
    wallSouth.position.set(0, H / 2, L / 2 + T / 2);
    this.scene.add(wallSouth);

    // Dinding Barat (-X): permukaan dalam tepat pada x = -2.0m
    const wallWest = new THREE.Mesh(new THREE.BoxGeometry(T, H, L), wallMat);
    wallWest.name = 'lab_wall_west';
    wallWest.position.set(-(W / 2 + T / 2), H / 2, 0);
    this.scene.add(wallWest);

    // Dinding Timur (+X): permukaan dalam tepat pada x = +2.0m
    const wallEast = new THREE.Mesh(new THREE.BoxGeometry(T, H, L), wallMat);
    wallEast.name = 'lab_wall_east';
    wallEast.position.set(W / 2 + T / 2, H / 2, 0);
    this.scene.add(wallEast);
  }

  private bindEvents(): void {
    const dom = this.renderer.domElement;

    const onKeyDown = (e: KeyboardEvent) => {
      if (['ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight'].includes(e.code)) {
        e.preventDefault();
      }
      this.keys.add(e.code);
    };

    const onKeyUp = (e: KeyboardEvent) => {
      this.keys.delete(e.code);
    };

    const onBlur = () => {
      this.keys.clear();
      this.touchMove.x = 0;
      this.touchMove.y = 0;
      this.lookDragActive = false;
      this.lookPointerId = null;
    };

    const onPointerDown = (e: PointerEvent) => {
      if (e.target !== dom) return;
      if (e.pointerType === 'touch') {
        if (this.lookPointerId === null) {
          this.lookPointerId = e.pointerId;
          this.lastLookX = e.clientX;
          this.lastLookY = e.clientY;
        }
        return;
      }
      this.lookDragActive = true;
      this.lastLookX = e.clientX;
      this.lastLookY = e.clientY;
    };

    const onPointerMove = (e: PointerEvent) => {
      const sens = e.pointerType === 'touch' ? 0.0068 : 0.005;
      if (e.pointerType === 'touch' && e.pointerId === this.lookPointerId) {
        const dx = e.clientX - this.lastLookX;
        const dy = e.clientY - this.lastLookY;
        this.lastLookX = e.clientX;
        this.lastLookY = e.clientY;
        this.yaw -= dx * sens;
        this.pitch = Math.max(-1.15, Math.min(1.15, this.pitch - dy * sens));
      } else if (e.pointerType !== 'touch' && this.lookDragActive) {
        const dx = e.clientX - this.lastLookX;
        const dy = e.clientY - this.lastLookY;
        this.lastLookX = e.clientX;
        this.lastLookY = e.clientY;
        this.yaw -= dx * sens;
        this.pitch = Math.max(-1.15, Math.min(1.15, this.pitch - dy * sens));
      }
    };

    const onPointerUp = (e: PointerEvent) => {
      if (e.pointerType === 'touch' && e.pointerId === this.lookPointerId) {
        this.lookPointerId = null;
      }
      this.lookDragActive = false;
    };

    const onContextLost = (e: Event) => {
      e.preventDefault();
    };

    window.addEventListener('keydown', onKeyDown);
    window.addEventListener('keyup', onKeyUp);
    window.addEventListener('blur', onBlur);
    dom.addEventListener('pointerdown', onPointerDown);
    window.addEventListener('pointermove', onPointerMove);
    window.addEventListener('pointerup', onPointerUp);
    window.addEventListener('pointercancel', onPointerUp);
    dom.addEventListener('webglcontextlost', onContextLost);

    this.unbindEvents = () => {
      window.removeEventListener('keydown', onKeyDown);
      window.removeEventListener('keyup', onKeyUp);
      window.removeEventListener('blur', onBlur);
      dom.removeEventListener('pointerdown', onPointerDown);
      window.removeEventListener('pointermove', onPointerMove);
      window.removeEventListener('pointerup', onPointerUp);
      window.removeEventListener('pointercancel', onPointerUp);
      dom.removeEventListener('webglcontextlost', onContextLost);
    };
  }

  private handleResize(): void {
    const w = this.container.clientWidth || window.innerWidth;
    const h = this.container.clientHeight || window.innerHeight;
    this.camera.aspect = w / Math.max(1, h);
    this.camera.updateProjectionMatrix();
    this.renderer.setSize(w, h);
  }

  private updatePlayer(dt: number): void {
    let moveF = this.touchMove.y;
    let moveR = this.touchMove.x;
    if (this.keys.has('KeyW') || this.keys.has('ArrowUp')) moveF += 1;
    if (this.keys.has('KeyS') || this.keys.has('ArrowDown')) moveF -= 1;
    if (this.keys.has('KeyD') || this.keys.has('ArrowRight')) moveR += 1;
    if (this.keys.has('KeyA') || this.keys.has('ArrowLeft')) moveR -= 1;

    const len = Math.hypot(moveF, moveR);
    if (len > 1) {
      moveF /= len;
      moveR /= len;
    }

    if (len > 0.04) {
      const fx = -Math.sin(this.yaw);
      const fz = -Math.cos(this.yaw);
      const rx = -fz;
      const rz = fx;
      const nextX = this.playerX + (fx * moveF + rx * moveR) * WALK_SPEED * dt;
      const nextZ = this.playerZ + (fz * moveF + rz * moveR) * WALK_SPEED * dt;
      const maxX = LAB_STANDARDS.roomWidth / 2 - PLAYER_RADIUS;
      const maxZ = LAB_STANDARDS.roomLength / 2 - PLAYER_RADIUS;
      this.playerX = Math.max(-maxX, Math.min(maxX, nextX));
      this.playerZ = Math.max(-maxZ, Math.min(maxZ, nextZ));
    }

    this.camera.position.set(this.playerX, LAB_STANDARDS.eyeHeight, this.playerZ);
    this.camera.rotation.set(this.pitch, this.yaw, 0, 'YXZ');
  }

  private afterDraw(cb: () => void): void {
    const gl = this.renderer.getContext() as WebGL2RenderingContext;
    if (!gl || !gl.fenceSync) {
      this.frameId = window.setTimeout(cb, 80);
      return;
    }
    const sync = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0);
    gl.flush();
    const poll = () => {
      if (this.disposed) {
        if (sync) gl.deleteSync(sync);
        return;
      }
      const status = sync && gl.getSyncParameter(sync, gl.SYNC_STATUS);
      if (status === gl.UNSIGNALED) {
        this.frameId = window.setTimeout(poll, 6);
      } else {
        if (sync) gl.deleteSync(sync);
        this.frameId = window.setTimeout(cb, 80);
      }
    };
    this.frameId = window.setTimeout(poll, 6);
  }

  private tick = (): void => {
    if (this.disposed) return;

    if (this.isSoftwareGl) {
      const now = performance.now();
      const dt = Math.min(0.05, Math.max(0.001, (now - this.lastTime) / 1000));
      this.lastTime = now;
      this.updatePlayer(dt);
      this.renderer.render(this.scene, this.camera);
      this.afterDraw(this.tick);
      return;
    }

    this.frameId = requestAnimationFrame(this.tick);
    const now = performance.now();
    if (now - this.lastRenderTime < TARGET_FRAME_MS - 0.5) return;
    this.lastRenderTime = now;

    const dt = Math.min(0.05, Math.max(0.001, (now - this.lastTime) / 1000));
    this.lastTime = now;

    this.updatePlayer(dt);
    this.renderer.render(this.scene, this.camera);
  };

  public dispose(): void {
    this.disposed = true;
    cancelAnimationFrame(this.frameId);
    window.clearTimeout(this.frameId);
    this.unbindEvents();
    this.resizeObserver.disconnect();
    this.scene.traverse((obj) => {
      if (obj instanceof THREE.Mesh) {
        obj.geometry.dispose();
        if (Array.isArray(obj.material)) {
          obj.material.forEach((m) => m.dispose());
        } else {
          obj.material.dispose();
        }
      }
    });
    this.renderer.dispose();
    if (this.renderer.domElement.parentNode === this.container) {
      this.container.removeChild(this.renderer.domElement);
    }
  }
}
