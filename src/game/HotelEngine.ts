import * as THREE from 'three';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { roundedBox } from './geo';
import { loadShopModels } from './shopModelLoader';
import { assetUrl } from './assetUrl';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { createGLTFLoader } from './gltfLoader';
import { perfMonitor } from './perfMonitor';
import { QUALITY_RATIO, loadQuality, pickDefaultQuality, saveQuality, type QualityLevel } from './renderQuality';
import { BUILD_ID } from './buildStamp';
import { clone as cloneSkinned } from 'three/addons/utils/SkeletonUtils.js';
import { ProceduralGuest, GUEST_LOOKS } from './proceduralGuest';
import { findGuestPath, simplifyPath, GUEST_RADIUS } from './guestNav';
import {
  QA_TARGETS,
  parseQAConfigFromLocation,
  type QAConfig,
  type QATargetId,
  type QAStatusSnapshot,
} from './qaTargets';
import { soundEngine } from './audio';
import { getPaintName } from './catalog';
import {
  BUILDING,
  CUSTOMER_PATH_POINTS,
  DOORS,
  EXTRA_ZONES,
  PLAYER_SPAWN,
  ROOM_BATHROOMS,
  ROOM_ZONES,
  TRASH_BIN_POS,
  STATIC_OBSTACLES,
  WALL_SEGMENTS,
  getRoomAt,
  isRoomId,
  resolvePlayerCollision,
  type BoxObstacle,
  type DoorDef,
} from './floorPlan';
import {
  buildAircond,
  buildArmchair,
  buildCeilingLight,
  buildCoffeeTable,
  buildDeliveryBox,
  buildPlant,
  buildPropModel,
  buildReceptionCounter,
  buildSofa,
  buildTrashBin,
} from './models';
import {
  ROOM_IDS,
  auditRoom,
  cleanMessSpot,
  maybeSpawnBooking,
  nextUid,
  performCheckOut,
  syncRoomStatus,
} from './rules';
import {
  createSignTexture,
  createTextureBundle,
  type TextureBundle,
} from './textures';
import {
  applyGoldenGrade,
  buildLightPools,
  buildSunWash,
  createVignette,
  DAYLIGHT_PALETTE,
  GOLDEN_PALETTE,
  goldenUniforms,
  gradeScene,
  type GoldenPalette,
} from './goldenHour';
import {
  applyWorldSpaceUV,
  PbrSurfaceLibrary,
  SURFACE_LOAD_ORDER,
  SURFACE_TILE_M,
  type SurfaceName,
} from './pbrSurfaces';
import type {
  DeliveryBox,
  GameScreenState,
  GameState,
  InteractionPrompt,
  InventorySlot,
  MessSpot,
  PlacedProp,
  PlayerPose,
  RoomId,
  ToastNotice,
  ZoneId,
} from './types';

export interface EngineCallbacks {
  onStateChange: (next: GameState) => void;
  onPromptChange: (prompt: InteractionPrompt | null) => void;
  onCleanProgress: (progress: number) => void;
  onOpenPC: () => void;
  onToast: (notice: ToastNotice) => void;
  onPlayerPose: (pose: PlayerPose) => void;
  onFlashShutter: () => void;
}

interface NpcWaypoint {
  x: number;
  z: number;
  pause?: number;
  clip?: string;
  door?: string;
  doorAction?: 'open' | 'close';
  face?: number;
}

interface DoorRuntime {
  def: DoorDef;
  pivot: THREE.Group;
  handle: THREE.Mesh;
  open: boolean;
  currentAngle: number;
  targetAngle: number;
  hitMesh: THREE.Mesh;
}

// Pre-allocated scratch math helpers (zero GC in loop)
const _forward = new THREE.Vector3();
const _right = new THREE.Vector3();
const _up = new THREE.Vector3(0, 1, 0);
const _reachHandle = new THREE.Vector3();
const _reachShoulder = new THREE.Vector3();
const _centerNdc = new THREE.Vector2(0, 0);

const EYE_HEIGHT = 1.62;
const WALK_SPEED = 4.15;
const MAX_PARTICLES = 20;
const TARGET_FRAME_MS = 1000 / 60;

/** Ketinggian gantungan lukisan dinding (lantai ke tengah karya). */
const WALL_MOUNT_Y = 1.65;

/**
 * Posisi & putaran yang ditunjuk ghost (demo visual) — dan yang dipakai semasa objek
 * benar-benar diletakkan. Satu struktur, satu pengiraan, jadi tiada lagi objek yang
 * "bergeser" berbanding preview.
 */
interface PlacementTarget {
  x: number;
  y: number;
  z: number;
  rotX: number;
  rotY: number;
  rotZ: number;
  blocked: boolean;
}

export class HotelEngine {
  private container: HTMLElement;
  private renderer: THREE.WebGLRenderer;
  private scene: THREE.Scene;
  private camera: THREE.PerspectiveCamera;
  private tex: TextureBundle;
  private isSoftwareGl: boolean;
  private gpuName = '';
  private quality: QualityLevel = 'tinggi';
  private callbacks: EngineCallbacks;

  private state: GameState;
  private screenState: GameScreenState = 'title';
  private paused = false;

  // Player state
  private playerX = PLAYER_SPAWN.x;
  private playerZ = PLAYER_SPAWN.z;
  private yaw = PLAYER_SPAWN.yaw;
  private pitch = -0.04;
  private heldRot = { x: 0, y: 0, z: 0 };
  private walkDistance = 0;
  private lastFootstepDist = 0;

  // Held-object 3D preview attached to camera
  private heldPreviewGroup = new THREE.Group();
  /** Rotates in place: the model inside is centred on the pivot, so X/Y/Z spins
   *  the item without moving it out of the hand. */
  private heldPivot = new THREE.Group();
  private heldPreviewKey = '';

  // World-space translucent ghost preview showing exact placement position & angle
  private placementGhostGroup = new THREE.Group();
  /** Ghost body materials, recoloured red when the spot is blocked. */
  private placementGhostMats: THREE.MeshBasicMaterial[] = [];
  private placementGhostKey = '';

  // Asset Foundry GLB templates (replaces old procedural Room 1 furniture)
  private customBedTemplate: THREE.Group | null = null;
  private glbTemplates = new Map<string, THREE.Group>();
  /** Static lobby/utility fixtures that should upgrade to the shop GLB once loaded. */
  private shopFixtures: Array<{ obj: THREE.Object3D; kind: string }> = [];
  private lobbySofaGroup = new THREE.Group();
  private counterPcGroup = new THREE.Group();
  private counterLegacyPc: THREE.Object3D | null = null;
  private humanDummyGroup = new THREE.Group();
  private readonly showInspectionDummy = false;

  // ---- Myth NPC ("Bunian Kecil"): skinned + animated wanderer ----------
  private npcGroup = new THREE.Group();
  private npcMixer: THREE.AnimationMixer | null = null;
  private npcActions = new Map<string, THREE.AnimationAction>();
  private npcReady = false;
  private npcClipName = 'idle';
  private npcWantClip = 'idle';
  private npcPathIndex = 0;
  private npcPauseTimer = 0;
  private npcPauseClip = '';
  private npcYaw = 0;
  private npcTurnAmount = 0;
  private npcHandBone: THREE.Object3D | null = null;
  private npcTriangles = 0;
  private npcBoneCount = 0;
  private npcWalked = 0;
  private simFrames = 0;
  private npcUpdateCalls = 0;
  private npcLastError = '';
  private npcMixerTime = -1;
  private npcWarpDone = false;
  // Guest cast is fully procedural now (no GLB, no downloads, no cache).
  private procGuest: ProceduralGuest | null = null;
  private guestCursor = 0;
  private guestName = 'procedural';
  private npcLastX = 0;
  private npcLastZ = 0;
  // Full reception journey, matched to the floor plan:
  //   street -> entrance door -> lobby counter -> (long check-in) -> hallway
  //   -> Bilik 1 door -> inside the room -> door closes -> rest -> door opens
  //   -> back out -> lobby -> entrance -> street -> loop.
  // Waypoints can drive doors (`door` + `doorAction`) and hold a pose for a
  // few seconds (`pause` + `clip`), so the check-in reads like a real one
  // instead of a two-second flick.
  private npcPath: NpcWaypoint[] = [];
  private npcRoomIdx = 0;
  private readonly NPC_ROOM_IDS = ['bilik_1', 'bilik_2', 'bilik_3', 'bilik_4', 'bilik_5', 'bilik_6'] as const;

  // Visual QA mode state (?qa=1&target=<id>&view=<view>)
  private qaConfig: QAConfig = parseQAConfigFromLocation();
  private qaGlbTotal = 0;
  private qaGlbLoaded = 0;
  private qaGlbFailed: string[] = [];
  private qaErrors: string[] = [];
  private qaFirstFrameRendered = false;
  private qaLastCameraPos: [number, number, number] | null = null;
  private qaLastCameraLookAt: [number, number, number] | null = null;
  private qaTargetWorldPos: [number, number, number] | null = null;

  // Inputs
  private keys = new Set<string>();
  private touchMove = { x: 0, y: 0 };
  private lookDragActive = false;
  private lookPointerId: number | null = null;
  private lastLookX = 0;
  private lastLookY = 0;
  private holdingE = false;
  private cleanProgress = 0;
  private lastScrubTime = 0;
  private currentPrompt: InteractionPrompt | null = null;
  private currentPromptKey = '';

  // Lights & materials (RoomEnvironment + 1 Hemi + 1 Dir + optional player flashlight)
  private flashlight: THREE.SpotLight;
  // Golden hour: rujukan lampu sedia ada (tiada lampu baharu ditambah)
  private hemiLight: THREE.HemisphereLight | null = null;
  private sunLight: THREE.DirectionalLight | null = null;
  private goldenOn = true;
  private goldenGroup: THREE.Group | null = null;
  private lampPools: THREE.InstancedMesh | null = null;
  private roomPoolIndex = new Map<RoomId, number>();
  private vignetteEl: HTMLDivElement | null = null;
  private envRT: THREE.WebGLRenderTarget | null = null;
  /** Tekstur PBR termampat (lantai/dinding/siling) — dimuat berperingkat ikut zon. */
  private pbr = new PbrSurfaceLibrary();
  /** Pasangan material ↔ set tekstur. Satu slot per bahan yang perlu dipasang peta. */
  private pbrSlots: Array<{ mat: THREE.MeshStandardMaterial; name: SurfaceName; baseRoughness: number }> = [];
  private surfaceMatCache = new Map<string, { mat: THREE.MeshStandardMaterial; name: SurfaceName; baseRoughness: number }>();
  private roomFloorSlots = new Map<RoomId, { mat: THREE.MeshStandardMaterial; name: SurfaceName; baseRoughness: number }>();

  private roomWallMats = new Map<RoomId, THREE.MeshLambertMaterial | THREE.MeshStandardMaterial>();
  private roomAircondGroup = new Map<RoomId, THREE.Group>();
  private roomCeilingLightGroup = new Map<RoomId, THREE.Group>();
  private roomFloorMeshes = new Map<RoomId, THREE.Mesh>();

  // Dynamic object groups
  private propsGroup = new THREE.Group();
  private messGroup = new THREE.Group();
  private boxesGroup = new THREE.Group();
  private interactables: THREE.Object3D[] = [];
  private doors: DoorRuntime[] = [];
  private propMeshes = new Map<string, THREE.Object3D>();
  private boxMeshes = new Map<string, THREE.Object3D>();
  private messMeshes = new Map<string, THREE.Object3D>();
  private dynamicObstacles: BoxObstacle[] = [];
  private pcHitMesh!: THREE.Mesh;
  private trashHitMesh!: THREE.Mesh;

  // Pooled burst particles (unboxing / cleaning feedback)
  private particleMesh: THREE.InstancedMesh;
  private particleData: Array<{
    active: boolean;
    x: number;
    y: number;
    z: number;
    vx: number;
    vy: number;
    vz: number;
    life: number;
    maxLife: number;
  }> = [];
  private _dummy = new THREE.Object3D();

  // Raycaster
  private raycaster = new THREE.Raycaster();
  private lastPromptCheck = 0;
  private lastPoseEmit = 0;
  private titleTime = 0;
  private simTimerAccum = 0;
  private bookingTimerAccum = 0;

  // Loop management
  private frameId = 0;
  private lastTime = 0;
  private lastRenderTime = 0;
  private disposed = false;
  private resizeObserver: ResizeObserver;

  constructor(container: HTMLElement, initialState: GameState, callbacks: EngineCallbacks) {
    this.container = container;
    this.state = initialState;
    this.callbacks = callbacks;

    this.isSoftwareGl = (() => {
      try {
        const probe = document.createElement('canvas').getContext('webgl2');
        if (!probe) return true;
        const ext = probe.getExtension('WEBGL_debug_renderer_info');
        const param = ext ? ext.UNMASKED_RENDERER_WEBGL : probe.RENDERER;
        const gpu = String(probe.getParameter(param));
        this.gpuName = gpu;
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
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.0;
    // Pixel ratio comes from the quality setting: a weak mobile GPU (Adreno 610-class) cannot
    // afford 1.5x + MSAA, and filling 2.25x more pixels is the most expensive knob available.
    // A stored choice wins; otherwise low-end GPUs start at 1x.
    this.quality = loadQuality() ?? pickDefaultQuality(this.gpuName, window.devicePixelRatio || 1);
    this.renderer.setPixelRatio(
      this.isSoftwareGl ? 1 : Math.min(window.devicePixelRatio || 1, QUALITY_RATIO[this.quality])
    );
    // All real-time shadows disabled; use soft blob shadow planes at y = 0.005
    this.renderer.shadowMap.enabled = false;
    this.renderer.domElement.style.width = '100%';
    this.renderer.domElement.style.height = '100%';
    this.renderer.domElement.style.display = 'block';
    this.renderer.domElement.setAttribute('data-testid', 'hotel-canvas');
    container.appendChild(this.renderer.domElement);

    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color(0xdfd8cd);
    this.scene.fog = new THREE.Fog(0xdfd8cd, 16, 40);

    const width = container.clientWidth || window.innerWidth;
    const height = container.clientHeight || window.innerHeight;
    this.camera = new THREE.PerspectiveCamera(68, width / Math.max(1, height), 0.1, 60);
    this.camera.rotation.order = 'YXZ';
    this.renderer.setSize(width, height);

    // Player flashlight attached to camera (single dynamic SpotLight)
    this.flashlight = new THREE.SpotLight(0xfff7dc, 0, 18, Math.PI / 4.8, 0.45, 1.35);
    this.flashlight.position.set(0.18, -0.14, 0.05);
    this.flashlight.target.position.set(0, -0.05, -4);
    this.camera.add(this.flashlight);
    this.camera.add(this.flashlight.target);

    // Held-object 3D preview mounted in lower-right foreground
    this.heldPreviewGroup.position.set(0.42, -0.34, -0.82);
    this.heldPreviewGroup.rotation.set(0, 0, 0);
    this.heldPreviewGroup.visible = false;
    this.heldPreviewGroup.add(this.heldPivot);
    this.camera.add(this.heldPreviewGroup);
    this.scene.add(this.camera);

    // World-space ghost placement preview (1:1 scale at target position)
    this.placementGhostGroup.visible = false;
    this.scene.add(this.placementGhostGroup);

    // Load Asset Foundry reference-driven Room 1 GLB models
    const gltfLoader = createGLTFLoader();
    const glbMap: Record<string, string> = {
      bed_queen: '/assets/models/hotel_bed_ref.glb',
      bedside_table: '/assets/models/bedside_table.glb',
      table_lamp: '/assets/models/table_lamp.glb',
      desk: '/assets/models/desk.glb',
      chair: '/assets/models/chair.glb',
      painting: '/assets/models/painting.glb',
      toilet: '/assets/models/toilet.glb',
      shower: '/assets/models/shower.glb',
      sofa: '/assets/models/sofa.glb',
      aircond: '/assets/models/aircond.glb',
      counter_pc: '/assets/models/counter_pc.glb',
    };
    const glbEntries = Object.entries(glbMap);
    this.qaGlbTotal = glbEntries.length;
    glbEntries.forEach(([kind, rawUrl]) => {
      // A stale CDN/browser copy of a rebuilt GLB is what keeps old models on screen,
      // so the URL always carries the build id.
      const url = assetUrl(rawUrl);
      gltfLoader.load(
        url,
        (gltf) => {
          const root = gltf.scene;
          root.traverse((obj) => {
            if ((obj as THREE.Mesh).isMesh) {
              const m = obj as THREE.Mesh;
              m.castShadow = true;
              m.receiveShadow = true;
            }
          });
          this.glbTemplates.set(kind, root);
          if (kind === 'bed_queen') this.customBedTemplate = root;
          this.qaGlbLoaded += 1;
          this.syncWorldFromState();
          this.publishQAState();
        },
        undefined,
        (err) => {
          const msg = `Failed to load ${rawUrl}: ${String(err)}`;
          console.warn(msg);
          this.qaGlbFailed.push(kind);
          this.qaErrors.push(msg);
          this.publishQAState();
        }
      );
    });

    const maxAniso = this.renderer.capabilities.getMaxAnisotropy();
    this.tex = createTextureBundle(maxAniso);

    // RoomEnvironment via PMREMGenerator once
    const pmrem = new THREE.PMREMGenerator(this.renderer);
    pmrem.compileEquirectangularShader();
    const roomEnv = new RoomEnvironment();
    this.envRT = pmrem.fromScene(roomEnv, 0.04);
    this.scene.environment = this.envRT.texture;
    this.scene.environmentIntensity = 0.5;
    roomEnv.dispose();
    pmrem.dispose();

    // Section 9: Particle pool strictly capped at 20 simultaneous particles
    const pGeo = new THREE.BoxGeometry(0.06, 0.06, 0.06);
    const pMat = new THREE.MeshBasicMaterial({ color: 0xffe4b5 });
    this.particleMesh = new THREE.InstancedMesh(pGeo, pMat, MAX_PARTICLES);
    this.particleMesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    this.particleMesh.frustumCulled = false;
    for (let i = 0; i < MAX_PARTICLES; i++) {
      this.particleData.push({ active: false, x: 0, y: -10, z: 0, vx: 0, vy: 0, vz: 0, life: 0, maxLife: 0.6 });
      this._dummy.position.set(0, -10, 0);
      this._dummy.scale.setScalar(0.001);
      this._dummy.updateMatrix();
      this.particleMesh.setMatrixAt(i, this._dummy.matrix);
    }
    this.scene.add(this.particleMesh);

    this.scene.add(this.propsGroup);
    this.scene.add(this.messGroup);
    this.scene.add(this.boxesGroup);

    this.goldenOn = (() => {
      try {
        return window.localStorage.getItem('hotel3d_golden_hour') !== '0';
      } catch {
        return true;
      }
    })();
    this.buildLighting(this.goldenOn ? GOLDEN_PALETTE : DAYLIGHT_PALETTE);
    this.buildArchitecture();
    this.buildGoldenFakes();
    this.syncWorldFromState();
    this.initPbrSurfaces(maxAniso);

    // Golden hour: palet + grade + sumber cahaya palsu + vignette CSS (kos GPU sifar)
    this.vignetteEl = createVignette(this.container);
    this.applyGoldenLook(this.goldenOn);

    if (!this.isSoftwareGl) {
      this.renderer.compile(this.scene, this.camera);
    }

    this.bindEvents();
    this.resizeObserver = new ResizeObserver(() => this.handleResize());
    this.resizeObserver.observe(container);

    this.lastTime = performance.now();
    // Panel prestasi (skrin jeda) membaca dari sini. attach() murah: rekod hanya
    // bermula bila panel dibuka, kalau tidak setiap bingkai cuma satu semakan boolean.
    perfMonitor.setQualityHandler(
      (level) => this.setQuality(level),
      () => this.quality
    );
    perfMonitor.attach({
      renderer: this.renderer,
      scene: this.scene,
      camera: this.camera,
      roomAt: (x, z) => getRoomAt(x, z),
      roomLabel: (id) => {
        const rooms = this.state.rooms as unknown as Record<string, { name?: string } | undefined>;
        return rooms[id]?.name ?? EXTRA_ZONES.find((zone) => String(zone.id) === id)?.label ?? id;
      },
      buildId: BUILD_ID,
      setGoldenHour: (on: boolean) => this.setGoldenHour(on),
    });

    this.tick();
    void this.loadShopModelTemplates();
  }

  /**
   * Walks the shop catalogue one model at a time and swaps each procedural
   * stand-in for the Asset Foundry GLB as soon as it arrives.
   */
  private async loadShopModelTemplates(): Promise<void> {
    let sinceSync = 0;
    await loadShopModels(
      (kind, template) => {
        this.glbTemplates.set(kind, template);
        sinceSync += 1;
        // Rebuilding the whole prop group for every model would stutter, so the
        // first few batches sync immediately and the rest settle at the end.
        if (sinceSync <= 3) {
          this.syncWorldFromState();
          this.upgradeShopFixtures([kind]);
        }
      },
      () => undefined,
    );
    this.syncWorldFromState();
    this.upgradeShopFixtures(Object.keys(this.glbTemplates));
    this.updateHeldPreview();
    this.callbacks.onToast?.({
      id: `shop_models_${Date.now()}`,
      text: `${this.glbTemplates.size} model kedai dimuatkan`,
      tone: 'info',
    });
  }

  /** Replaces the static lobby / utility fixtures with the same shop GLBs. */
  private upgradeShopFixtures(kinds: string[]): void {
    if (!this.shopFixtures.length) return;
    const wanted = new Set(kinds);
    for (const fixture of this.shopFixtures) {
      if (!wanted.has(fixture.kind)) continue;
      const template = this.glbTemplates.get(fixture.kind);
      if (!template) continue;
      const parent = fixture.obj.parent;
      if (!parent) continue;
      const replacement = template.clone(true);
      replacement.position.copy(fixture.obj.position);
      replacement.rotation.copy(fixture.obj.rotation);
      replacement.scale.copy(fixture.obj.scale);
      replacement.userData.shopKind = fixture.kind;
      parent.add(replacement);
      parent.remove(fixture.obj);
      fixture.obj = replacement;
    }
  }

  public syncCallbacks(cb: EngineCallbacks): void {
    this.callbacks = cb;
  }

  public setScreenState(next: GameScreenState): void {
    const prev = this.screenState;
    this.screenState = next;
    this.paused = next === 'paused' || next === 'pc';
    perfMonitor.setSimPaused(this.paused);
    if (next !== 'playing') {
      this.keys.clear();
      this.holdingE = false;
      this.touchMove.x = 0;
      this.touchMove.y = 0;
      this.cleanProgress = 0;
      this.callbacks.onCleanProgress(0);
      if (document.pointerLockElement === this.renderer.domElement) {
        document.exitPointerLock?.();
      }
    }
    if (prev === 'title' && next === 'playing') {
      this.playerX = PLAYER_SPAWN.x;
      this.playerZ = PLAYER_SPAWN.z;
      this.yaw = PLAYER_SPAWN.yaw;
      this.pitch = -0.04;
      this.camera.position.set(this.playerX, EYE_HEIGHT, this.playerZ);
      this.camera.rotation.set(this.pitch, this.yaw, 0, 'YXZ');
      this.emitPose(true);
    }
    this.updateHeldPreview();
  }

  public resetPlayerPosition(): void {
    this.playerX = PLAYER_SPAWN.x;
    this.playerZ = PLAYER_SPAWN.z;
    this.yaw = PLAYER_SPAWN.yaw;
    this.pitch = -0.04;
    this.heldRot = { x: 0, y: 0, z: 0 };
    this.updateHeldPreview();
    this.emitPose(true);
  }

  public applyExternalState(nextState: GameState): void {
    this.state = nextState;
    this.syncWorldFromState();
  }

  public setTouchMove(dx: number, dy: number): void {
    this.touchMove.x = Math.max(-1, Math.min(1, dx));
    this.touchMove.y = Math.max(-1, Math.min(1, dy));
  }

  public triggerLookDelta(dx: number, dy: number): void {
    if (this.screenState !== 'playing') return;
    const sens = 0.0048;
    this.yaw -= dx * sens;
    this.pitch = Math.max(-1.25, Math.min(1.15, this.pitch - dy * sens));
  }

  public triggerInteractDown(): void {
    if (this.screenState !== 'playing') return;
    this.holdingE = true;
    const prompt = this.currentPrompt;
    if (!prompt) return;
    if (prompt.holdToClean) {
      // Progress fills while holding E
      return;
    }
    this.executeInstantInteract(prompt);
  }

  public triggerInteractUp(): void {
    this.holdingE = false;
    if (this.cleanProgress > 0 && this.cleanProgress < 1) {
      this.cleanProgress = 0;
      this.callbacks.onCleanProgress(0);
    }
  }

  public triggerPickupMove(): void {
    if (this.screenState !== 'playing') return;
    const prompt = this.currentPrompt;
    if (!prompt || prompt.targetType !== 'prop' || !prompt.targetId) return;
    this.pickupPropToInventory(prompt.targetId);
  }

  public triggerRotateAxis(axis: 'x' | 'y' | 'z'): void {
    const slot = this.state.inventory[this.state.activeSlot];
    if (slot.kind !== 'box' && slot.kind !== 'prop') return;
    this.heldRot[axis] = (this.heldRot[axis] + Math.PI / 4) % (Math.PI * 2);
    this.heldPivot.rotation.set(this.heldRot.x, this.heldRot.y, this.heldRot.z);
    this.updatePlacementGhostTransform();
    const deg = Math.round((this.heldRot[axis] * 180) / Math.PI);
    this.callbacks.onToast({
      id: nextUid('t'),
      text: `Paksi ${axis.toUpperCase()}: ${deg}°`,
      tone: 'info',
    });
  }

  public triggerRotateHeld(): void {
    this.triggerRotateAxis('y');
  }

  public toggleFlashlight(): void {
    this.state = {
      ...this.state,
      flashlightOn: !this.state.flashlightOn,
    };
    this.setFlashlight(this.state.flashlightOn ? 9.5 : 0);
    soundEngine.flashlightClick();
    this.callbacks.onStateChange(this.state);
  }

  public selectSlot(slot: 0 | 1 | 2 | 3): void {
    this.state = {
      ...this.state,
      activeSlot: slot,
    };
    // Auto-disable flashlight when switching away unless user wants it on
    this.setFlashlight(this.state.flashlightOn && slot === 1 ? 9.5 : this.state.flashlightOn ? 6.5 : 0);
    this.updateHeldPreview();
    this.callbacks.onStateChange(this.state);
  }

  public capturePhoto(): void {
    if (this.screenState !== 'playing') return;
    const roomId = getRoomAt(this.playerX, this.playerZ);
    // Ensure fresh rendered frame right before toDataURL (per Three.js skill!)
    this.renderer.render(this.scene, this.camera);
    let dataUrl = '';
    try {
      dataUrl = this.renderer.domElement.toDataURL('image/jpeg', 0.68);
    } catch {
      dataUrl = '';
    }
    const targetRoomId: RoomId = isRoomId(roomId) ? roomId : 'bilik_1';
    const snapshotAudit = auditRoom(this.state, targetRoomId);
    const zoneLabel = isRoomId(roomId)
      ? this.state.rooms[roomId].name
      : EXTRA_ZONES.find((z) => z.id === roomId)?.label ?? 'Lobi';

    const photo = {
      id: nextUid('ph'),
      dataUrl,
      capturedInRoomId: roomId,
      capturedAtDay: this.state.day,
      label: `Foto ${zoneLabel} #${this.state.photos.length + 1}`,
      snapshotAudit,
    };
    this.state = {
      ...this.state,
      photos: [photo, ...this.state.photos].slice(0, 12),
    };
    soundEngine.cameraShutter();
    this.callbacks.onFlashShutter();
    this.callbacks.onToast({
      id: nextUid('t'),
      text: `Gambar diambil (${zoneLabel}). Hantar di PC untuk semakan.`,
      tone: 'good',
    });
    this.callbacks.onStateChange(this.state);
  }

  /**
   * Lampu suluh dengan intensity 0 tetap masuk ke dalam shader setiap material
   * (NUM_SPOT_LIGHTS = 1), jadi matematik spot light berjalan untuk semua piksel tanpa
   * memberi cahaya. Sorok lampu itu bila padam: ia keluar dari senarai lampu, shader
   * jadi lebih murah — pada telefon kelas rendah itu bermakna.
   */
  private setFlashlight(intensity: number): void {
    this.flashlight.intensity = intensity;
    this.flashlight.visible = intensity > 0.01;
  }

  /**
   * Bahan permukaan (lantai/dinding/siling) berasaskan MeshStandardMaterial + peta PBR.
   *
   * Material dicipta serta-merta (warna + roughness skalar) supaya `buildArchitecture`
   * kekal segerak; peta WebP masuk kemudian melalui `applySurfaceToSlot`. Material
   * dikongsi ikut (set, warna, roughness) supaya lobi/laluan tidak menukar state shader
   * untuk setiap satah.
   */
  private surfaceMaterial(
    name: SurfaceName,
    opts: {
      color?: THREE.ColorRepresentation;
      roughness?: number;
      metalness?: number;
      emissive?: number;
      unique?: boolean;
    } = {}
  ): THREE.MeshStandardMaterial {
    return this.surfaceSlot(name, opts).mat;
  }

  private surfaceSlot(
    name: SurfaceName,
    opts: {
      color?: THREE.ColorRepresentation;
      roughness?: number;
      metalness?: number;
      emissive?: number;
      unique?: boolean;
    } = {}
  ): { mat: THREE.MeshStandardMaterial; name: SurfaceName; baseRoughness: number } {
    const color = opts.color ?? 0xffffff;
    const roughness = opts.roughness ?? 0.85;
    const metalness = opts.metalness ?? 0.02;
    const emissive = opts.emissive ?? 0x000000;
    const key = [name, new THREE.Color(color).getHexString(), roughness, metalness, emissive].join('|');
    if (!opts.unique) {
      const cached = this.surfaceMatCache.get(key);
      if (cached) return cached;
    }
    const mat = new THREE.MeshStandardMaterial({
      color: new THREE.Color(color),
      roughness,
      metalness,
      emissive: new THREE.Color(emissive),
    });
    const slot = { mat, name, baseRoughness: roughness };
    this.pbrSlots.push(slot);
    if (!opts.unique) this.surfaceMatCache.set(key, slot);
    this.applySurfaceToSlot(slot);
    return slot;
  }

  /** Pasang (atau tanggalkan) peta PBR pada satu slot material. */
  private applySurfaceToSlot(slot: {
    mat: THREE.MeshStandardMaterial;
    name: SurfaceName;
    baseRoughness: number;
  }): void {
    const maps = this.pbr.peek(slot.name);
    const mat = slot.mat;
    const nextMap = maps?.map ?? null;
    const nextNormal = maps?.normalMap ?? null;
    const nextRough = maps?.roughnessMap ?? null;
    if (mat.map === nextMap && mat.normalMap === nextNormal && mat.roughnessMap === nextRough) return;
    mat.map = nextMap;
    mat.normalMap = nextNormal;
    mat.roughnessMap = nextRough;
    if (nextNormal) mat.normalScale.set(0.9, 0.9);
    // roughnessMap didarab dengan roughness skalar; tanpa peta, guna nilai skalar asal.
    mat.roughness = nextRough ? 1 : slot.baseRoughness;
    mat.needsUpdate = true;
  }

  private applySurface(name: SurfaceName): void {
    this.pbrSlots.forEach((slot) => {
      if (slot.name === name) this.applySurfaceToSlot(slot);
    });
  }

  /**
   * UV dalam ruang dunia untuk semua mesh yang memakai bahan permukaan. Inilah yang
   * membuatkan corak bersambung dari lantai lobi ke lantai laluan dan saiz jubin betul
   * dalam meter — bukan setiap satah memulakan tekstur di titik yang berbeza.
   */
  private applySurfaceUVs(): void {
    const tiles = new Map<THREE.Material, number>();
    this.pbrSlots.forEach((slot) => tiles.set(slot.mat, SURFACE_TILE_M[slot.name]));
    this.scene.traverse((obj) => {
      const mesh = obj as THREE.Mesh;
      if (!mesh.isMesh || !mesh.material) return;
      const mats = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
      const tile = mats.map((m) => tiles.get(m)).find((t) => t !== undefined);
      if (tile) applyWorldSpaceUV(mesh, tile);
    });
  }

  /**
   * Muat set tekstur PBR berperingkat (lobi → laluan → bilik) dan panaskan GPU bagi
   * setiap peta supaya shader MeshStandardMaterial tidak dikompil semasa pemain masuk
   * bilik (pelajaran dari "lag masuk Bilik 1").
   */
  private initPbrSurfaces(maxAniso: number): void {
    this.pbr.setAnisotropy(maxAniso);
    this.pbr.setDetail(this.quality !== 'rendah');
    const order = SURFACE_LOAD_ORDER;
    void this.pbr.loadSequential(order, (name, maps) => {
      if (this.disposed) return;
      this.applySurface(name);
      const warm: THREE.Texture[] = [maps.map];
      if (maps.normalMap) warm.push(maps.normalMap);
      if (maps.roughnessMap) warm.push(maps.roughnessMap);
      warm.forEach((tex) => this.renderer.initTexture(tex));
    }).then(() => {
      if (this.disposed) return;
      // Satu kompil awal untuk semua varian shader permukaan (bukan di tengah permainan).
      this.renderer.compile(this.scene, this.camera);
      if (this.pbr.failed.length > 0) {
        console.warn('[pbr] tekstur gagal dimuat:', this.pbr.failed);
      }
    });
  }

  /** Ikut tetapan kualiti: 'rendah' buang normal/roughness (dua sampel tekstur kurang). */
  private syncPbrDetail(): void {
    const wantDetail = this.quality !== 'rendah';
    if (wantDetail === this.pbr.isDetailed()) return;
    if (!wantDetail) {
      this.pbr.setDetail(false);
      this.pbrSlots.forEach((slot) => {
        slot.mat.normalMap = null;
        slot.mat.roughnessMap = null;
        slot.mat.roughness = slot.baseRoughness;
        slot.mat.needsUpdate = true;
      });
      return;
    }
    void this.pbr.upgradeToDetail().then((updated) => {
      if (this.disposed) return;
      updated.forEach(({ name, maps }) => {
        this.applySurface(name);
        this.renderer.initTexture(maps.map);
        if (maps.normalMap) this.renderer.initTexture(maps.normalMap);
        if (maps.roughnessMap) this.renderer.initTexture(maps.roughnessMap);
      });
      this.renderer.compile(this.scene, this.camera);
    });
  }

  /**
   * Dua lampu sahaja, bilangan tetap: 1 HemisphereLight + 1 DirectionalLight, castShadow
   * sentiasa false. Golden hour dicapai dengan menukar WARNA/INTENSITI/Arah lampu ini,
   * bukan dengan menambah lampu — kos shader kekal sama.
   */
  private buildLighting(palette: GoldenPalette): void {
    const hemi = new THREE.HemisphereLight(palette.hemiSky, palette.hemiGround, palette.hemiIntensity);
    this.scene.add(hemi);
    this.hemiLight = hemi;

    const key = new THREE.DirectionalLight(palette.sunColor, palette.sunIntensity);
    key.position.set(palette.sunPosition[0], palette.sunPosition[1], palette.sunPosition[2]);
    key.castShadow = false;
    this.scene.add(key);
    this.sunLight = key;
  }

  /** Tukar palet siang <-> golden hour (tiada kompil semula shader, tiada lampu baharu). */
  private applyGoldenLook(on: boolean): void {
    const p = on ? GOLDEN_PALETTE : DAYLIGHT_PALETTE;
    if (this.hemiLight) {
      this.hemiLight.color.setHex(p.hemiSky);
      this.hemiLight.groundColor.setHex(p.hemiGround);
      this.hemiLight.intensity = p.hemiIntensity;
    }
    if (this.sunLight) {
      this.sunLight.color.setHex(p.sunColor);
      this.sunLight.intensity = p.sunIntensity;
      this.sunLight.position.set(p.sunPosition[0], p.sunPosition[1], p.sunPosition[2]);
    }
    this.renderer.toneMappingExposure = p.exposure;
    this.scene.environmentIntensity = p.envIntensity;
    this.scene.background = new THREE.Color(p.background);
    this.scene.fog = new THREE.Fog(p.fog, p.fogNear, p.fogFar);
    // Satu tulisan nilai: semua bahan yang di-grade ikut serta-merta.
    goldenUniforms.uGoldenOn.value = on ? 1 : 0;
    if (this.goldenGroup) this.goldenGroup.visible = on;
    if (this.vignetteEl) this.vignetteEl.style.display = on ? 'block' : 'none';
    this.goldenOn = on;
    this.renderer.render(this.scene, this.camera);
  }

  public setGoldenHour(on: boolean): void {
    this.applyGoldenLook(on);
    try {
      window.localStorage.setItem('hotel3d_golden_hour', on ? '1' : '0');
    } catch {
      // localStorage boleh disekat — abaikan
    }
  }

  public isGoldenHour(): boolean {
    return this.goldenOn;
  }

  /**
   * Sumber cahaya PALSU: kolam cahaya di lantai bawah setiap lekapan (satu InstancedMesh
   * = satu draw call) dan limpahan matahari di pintu masuk kaca. Tiada PointLight,
   * tiada bayang — cuma quad aditif.
   */
  private buildGoldenFakes(): void {
    const group = new THREE.Group();
    group.name = 'golden_fakes';
    const glow = this.tex.lampGlow;

    const spots: Array<{ x: number; z: number; radius: number; roomId?: RoomId }> = [
      { x: -5.2, z: 3.0, radius: 2.4 },
      { x: -2.2, z: 8.8, radius: 2.2 },
      { x: -6.8, z: -4.8, radius: 2.0 },
      { x: 2.2, z: -4.8, radius: 2.0 },
      { x: 2.5, z: 4.9, radius: 1.8 },
      { x: 4.5, z: 9.8, radius: 2.0 },
    ];
    ROOM_IDS.forEach((rid) => {
      const z = ROOM_ZONES[rid];
      this.roomPoolIndex.set(rid, spots.length);
      spots.push({ x: (z.x1 + z.x2) / 2 - 0.35, z: (z.z1 + z.z2) / 2 + 0.35, radius: 1.9, roomId: rid });
    });

    const pools = buildLightPools(glow, spots, GOLDEN_PALETTE.lampGlow, 0.4);
    // Warna per-instance: bilik yang lampunya rosak/mati jadi gelap tanpa draw call baharu.
    const warm = new THREE.Color(0xffffff);
    spots.forEach((_, index) => pools.setColorAt(index, warm));
    if (pools.instanceColor) pools.instanceColor.needsUpdate = true;
    this.lampPools = pools;
    group.add(pools);

    group.add(
      buildSunWash(glow, {
        x: -7.2,
        z: 12,
        width: 3.8,
        depth: 6.5,
        color: GOLDEN_PALETTE.sunWash,
      })
    );

    this.scene.add(group);
    this.goldenGroup = group;
  }

  private buildArchitecture(): void {
    const H = BUILDING.wallHeight;
    const trimMat = new THREE.MeshLambertMaterial({ color: 0x6f4e34 });
    const bathTileSharedMat = new THREE.MeshLambertMaterial({
      map: this.tex.bathTile,
      color: 0xffffff,
    });
    const invisibleMat = new THREE.MeshBasicMaterial({ visible: false });

    // Dinding cengkerang bangunan: tiga set PBR berbeza ikut zon (lobi / laluan / bilik).
    const wallSurfaceMat = (surface: SurfaceName) =>
      this.surfaceMaterial(surface, {
        color: 0xffffff,
        roughness: 0.9,
        metalness: 0.0,
        unique: true,
      });
    const wallMatLobi = wallSurfaceMat('dinding_lobi');
    const wallMatLaluan = wallSurfaceMat('dinding_laluan');
    const wallMatBilik = wallSurfaceMat('dinding_bilik');

    // Siling: satu satah per zon, setiap satu dengan set PBR sendiri. Dulu satu satah
    // gergasi dengan satu warna rata — itulah sebahagian rasa "flat".
    const addCeiling = (x1: number, x2: number, z1: number, z2: number, surface: SurfaceName) => {
      const mat = this.surfaceMaterial(surface, {
        color: 0xffffff,
        roughness: 0.93,
        metalness: 0.0,
        // Siling diterangi dari bawah oleh lampu (hemisphere ground = gelap), jadi ia
        // perlukan sedikit emissive — sama seperti kanvas lama, cuma ikut albedo PBR.
        emissive: 0x2b2620,
      });
      const mesh = new THREE.Mesh(new THREE.PlaneGeometry(x2 - x1, z2 - z1), mat);
      mesh.rotation.x = Math.PI / 2;
      mesh.position.set((x1 + x2) / 2, H, (z1 + z2) / 2);
      this.scene.add(mesh);
      return mesh;
    };

    // Lobi (x −10..0, z −3.6..12) — panel akustik
    addCeiling(-10.35, 0, -3.6, 12.35, 'syiling_lobi');
    // Empat bilik di utara (z −12..−6) — plaster trowel
    addCeiling(-10.35, 10.35, -12.35, -6, 'syiling_bilik');
    // Laluan atas
    addCeiling(-10.35, 10.35, -6, -3.6, 'syiling_laluan');
    // Bilik 5 & 6
    addCeiling(0, 10.35, -3.6, 2.2, 'syiling_bilik');
    // Tempat kotak + bilik air + stor
    addCeiling(0, 10.35, 2.2, 7.6, 'syiling_laluan');
    // Laluan bawah
    addCeiling(0, 10.35, 7.6, 12.35, 'syiling_laluan');

    // Zone floors
    const addFloor = (x1: number, x2: number, z1: number, z2: number, mat: THREE.Material, y = 0) => {
      const mesh = new THREE.Mesh(new THREE.PlaneGeometry(x2 - x1, z2 - z1), mat);
      mesh.rotation.x = -Math.PI / 2;
      mesh.position.set((x1 + x2) / 2, y, (z1 + z2) / 2);
      this.scene.add(mesh);
      return mesh;
    };
    const addSurfaceFloor = (
      x1: number,
      x2: number,
      z1: number,
      z2: number,
      surface: SurfaceName,
      y = 0,
      color: THREE.ColorRepresentation = 0xffffff
    ) => {
      // Lantai berkongsi material ikut zon (lobi satu, laluan satu): kurang tukar state.
      const mat = this.surfaceMaterial(surface, { color, roughness: 0.82, metalness: 0.02 });
      return addFloor(x1, x2, z1, z2, mat, y);
    };

    // Lobi: jubin batu besar 0.8 m
    addSurfaceFloor(-10, 0, -3.6, 12, 'lantai_lobi');

    // Laluan Atas & Laluan Bawah: jubin seramik 0.3 m
    addSurfaceFloor(-10, 10, -6, -3.6, 'lantai_laluan');
    addSurfaceFloor(0, 10, 7.6, 12, 'lantai_laluan');

    // Tempat kotak (penanda amber dari kanvas — ia penanda permainan, bukan bahan binaan)
    addFloor(
      0,
      5,
      2.2,
      7.6,
      new THREE.MeshLambertMaterial({
        map: this.tex.boxZoneFloor,
        color: 0xffffff,
      }),
      0.004
    );

    // Bilik air Lobi
    addFloor(5, 10, 2.2, 5.5, bathTileSharedMat, 0.004);

    // Stor: konkrit terdedah
    addSurfaceFloor(5, 10, 5.5, 7.6, 'lantai_kosong', 0.004, 0xd6d2ca);

    // Guest rooms (Bilik 1–6) floors + interior bathrooms + room wall tint panels
    ROOM_IDS.forEach((rid) => {
      const z = ROOM_ZONES[rid];
      const roomState = this.state.rooms[rid];
      const isBilik1 = rid === 'bilik_1';

      // Lantai bilik: kayu (aktif), kayu kotor (belum dibersihkan) atau konkrit kosong.
      // Setiap bilik dapat material sendiri kerana warna malap (lampu rosak) berbeza.
      const initialSurface: SurfaceName =
        roomState.initialMode === 'active'
          ? 'lantai_bilik'
          : roomState.initialMode === 'broken_empty'
          ? 'lantai_kosong'
          : 'lantai_bilik_kotor';
      const floorSlot = this.surfaceSlot(initialSurface, {
        color: 0xffffff,
        roughness: 0.82,
        metalness: 0.02,
        unique: true,
      });
      this.roomFloorSlots.set(rid, floorSlot);
      const floorMesh = addFloor(z.x1, z.x2, z.z1, z.z2, floorSlot.mat, 0);
      this.roomFloorMeshes.set(rid, floorMesh);

      // Bathroom tile floor (raised by 0.02 to prevent Z-fighting!)
      const b = ROOM_BATHROOMS[rid];
      addFloor(b.x1, b.x2, b.z1, b.z2, bathTileSharedMat, 0.02);

      // Repaintable room wall liner material: plaster PBR + warna cat sebagai tint
      const sharedWallMat = this.surfaceMaterial('dinding_bilik', {
        color: new THREE.Color(roomState.wallPaintHex),
        roughness: 0.9,
        metalness: 0.0,
        unique: true,
      });
      this.roomWallMats.set(rid, sharedWallMat);

      const panelH = H - 0.10;
      const addPaintPanel = (px: number, pz: number, w: number, rotY: number) => {
        if (w <= 0.12) return;
        // UV datang dari ruang dunia (applySurfaceUVs), jadi SEMUA panel boleh berkongsi
        // satu material — dulu setiap panel diklon hanya untuk skala repeat berbeza.
        const panel = new THREE.Mesh(new THREE.PlaneGeometry(w, panelH), sharedWallMat);
        panel.position.set(px, 0.10 + panelH / 2, pz);
        panel.rotation.y = rotY;
        panel.userData = { targetType: 'wall', roomId: rid, label: `Dinding ${roomState.name}` };
        this.scene.add(panel);
        this.interactables.push(panel);
      };

      // Split North/South wall panels cleanly around any doorway so walls NEVER cover doors (fixes Bilik 5 & 6!)
      const addHorizontalWallPanels = (wallZ: number, insetZ: number, rotY: number) => {
        const gaps = DOORS.filter((d) => d.orientation === 'h' && Math.abs(d.z - wallZ) < 0.15)
          .map((d): [number, number] => [d.x - d.width / 2 - 0.04, d.x + d.width / 2 + 0.04])
          .filter(([gx1, gx2]) => gx2 > z.x1 + 0.12 && gx1 < z.x2 - 0.12)
          .sort((a, b) => a[0] - b[0]);
        let cursor = z.x1 + 0.12;
        const limit = z.x2 - 0.12;
        for (const [gx1, gx2] of gaps) {
          const segEnd = Math.min(gx1, limit);
          if (segEnd > cursor + 0.08) {
            addPaintPanel((cursor + segEnd) / 2, wallZ + insetZ, segEnd - cursor, rotY);
          }
          cursor = Math.max(cursor, gx2);
        }
        if (limit > cursor + 0.08) {
          addPaintPanel((cursor + limit) / 2, wallZ + insetZ, limit - cursor, rotY);
        }
      };

      addHorizontalWallPanels(z.z1, 0.128, 0); // North (splits around Bilik 5 & 6 doorways!)
      if (isBilik1) {
        addHorizontalWallPanels(z.z2, -0.128, Math.PI); // South interior wall of Bilik 1 (splits around door)
      }
      addPaintPanel(z.x1 + 0.128, (z.z1 + z.z2) / 2, z.z2 - z.z1 - 0.24, Math.PI / 2); // West
      addPaintPanel(z.x2 - 0.128, (z.z1 + z.z2) / 2, z.z2 - z.z1 - 0.24, -Math.PI / 2); // East

      // Bilik 1 extra architectural finish: skirting boards, door frame architraves & light switch
      if (isBilik1) {
        const skirtMat = new THREE.MeshStandardMaterial({ color: 0x6d4c33, roughness: 0.62, metalness: 0.02 });
        const frameMat = new THREE.MeshStandardMaterial({ color: 0x5d3f29, roughness: 0.58, metalness: 0.02 });
        // Skirting boards are static decoration sharing one material, so they are baked into a
        // single merged geometry: 7 meshes -> 1 draw call. Bilik 1 is the most draw-call-heavy
        // room in the hotel, so every merge here is felt at the door.
        const skirtGeos: THREE.BufferGeometry[] = [];
        const addSkirt = (sx: number, sz: number, cx: number, cz: number) => {
          const geo = roundedBox(sx, 0.12, sz, 0.01);
          geo.translate(cx, 0.06, cz);
          skirtGeos.push(geo);
        };
        // North (bedroom segment), West, South (left & right of door), Bathroom bedroom-facing walls
        addSkirt(b.x1 - z.x1 - 0.24, 0.032, (z.x1 + b.x1) / 2, z.z1 + 0.132);
        addSkirt(0.032, z.z2 - z.z1 - 0.26, z.x1 + 0.132, (z.z1 + z.z2) / 2);
        addSkirt(2.92, 0.032, -8.42, z.z2 - 0.132); // left of Bilik 1 door (-6.95)
        addSkirt(0.6, 0.032, -5.42, z.z2 - 0.132); // right of Bilik 1 door (-5.75)
        addSkirt(0.032, z.z2 - b.z2 - 0.26, z.x2 - 0.132, (b.z2 + z.z2) / 2); // east wall below bath
        addSkirt(0.032, b.z2 - b.z1 - 0.02, b.x1 - 0.125, (b.z1 + b.z2) / 2 + 0.05); // bath west face
        addSkirt(0.39, 0.032, -5.305, b.z2 + 0.125); // bath south-right face
        const skirtMerged = mergeGeometries(skirtGeos, false);
        if (skirtMerged) {
          skirtGeos.forEach((g) => g.dispose());
          const skirt = new THREE.Mesh(skirtMerged, skirtMat);
          skirt.name = 'bilik1_skirting';
          this.scene.add(skirt);
        } else {
          skirtGeos.forEach((g) => this.scene.add(new THREE.Mesh(g, skirtMat)));
        }

        // Bathroom doorway overhead transom header (closes open gap above brown frame!)
        const bathTopH = H - 2.15;
        const bathLintel = new THREE.Mesh(
          new THREE.BoxGeometry(b.doorWidth + 0.04, bathTopH, BUILDING.wallThickness),
          sharedWallMat
        );
        bathLintel.position.set(b.doorX, 2.15 + bathTopH / 2, b.z2);
        this.scene.add(bathLintel);

        // Wrap bedroom-facing bathroom partition walls in Poly Haven beige wall liner
        const addBathPanel = (px: number, pz: number, w: number, h: number, py: number, rotY: number) => {
          const panel = new THREE.Mesh(new THREE.PlaneGeometry(w, h), sharedWallMat);
          panel.position.set(px, py, pz);
          panel.rotation.y = rotY;
          panel.userData = { targetType: 'wall', roomId: rid, label: `Dinding ${roomState.name}` };
          this.scene.add(panel);
          this.interactables.push(panel);
        };
        addBathPanel(b.x1 - 0.122, (b.z1 + b.z2) / 2 + 0.061, b.z2 - b.z1 + 0.122, panelH, 0.10 + panelH / 2, -Math.PI / 2); // bath west exterior face
        addBathPanel(-6.711, b.z2 + 0.122, 0.622, panelH, 0.10 + panelH / 2, 0); // bath south-left strip
        addBathPanel(-5.305, b.z2 + 0.122, 0.39, panelH, 0.10 + panelH / 2, 0); // bath south-right strip
        addBathPanel(b.doorX, b.z2 + 0.122, b.doorWidth + 0.04, bathTopH, 2.15 + bathTopH / 2, 0); // above bath door

        // Door frame architrave around Bilik 1 main doorway & bathroom doorway
        // Door architraves: same trick, 6 pieces (2 doors x 3) merged into 1 draw call.
        const frameGeos: THREE.BufferGeometry[] = [];
        const addArchitrave = (dx: number, dz: number, dw: number, dh = 2.15) => {
          const jambLeft = roundedBox(0.085, dh, 0.27, 0.012);
          jambLeft.translate(dx - dw / 2 - 0.02, dh / 2, dz);
          const jambRight = roundedBox(0.085, dh, 0.27, 0.012);
          jambRight.translate(dx + dw / 2 + 0.02, dh / 2, dz);
          const header = roundedBox(dw + 0.19, 0.095, 0.28, 0.012);
          header.translate(dx, dh + 0.02, dz);
          frameGeos.push(jambLeft, jambRight, header);
        };
        addArchitrave(-6.35, -6.0, 1.15);
        addArchitrave(b.doorX, b.z2, b.doorWidth);
        const architraveMerged = mergeGeometries(frameGeos, false);
        if (architraveMerged) {
          frameGeos.forEach((g) => g.dispose());
          const architrave = new THREE.Mesh(architraveMerged, frameMat);
          architrave.name = 'bilik1_architrave';
          this.scene.add(architrave);
        } else {
          frameGeos.forEach((g) => this.scene.add(new THREE.Mesh(g, frameMat)));
        }

        // Wall light switch beside Bilik 1 door (inside room, right side of door)
        const swPlate = new THREE.Mesh(
          roundedBox(0.09, 0.09, 0.022, 0.008),
          new THREE.MeshStandardMaterial({ color: 0xf4f1eb, roughness: 0.42, metalness: 0.05 })
        );
        swPlate.position.set(-5.52, 1.28, z.z2 - 0.138);
        const swRocker = new THREE.Mesh(
          roundedBox(0.032, 0.05, 0.016, 0.005),
          new THREE.MeshStandardMaterial({ color: 0xe2ddd4, roughness: 0.36, metalness: 0.05 })
        );
        swRocker.position.set(-5.52, 1.28, z.z2 - 0.152);
        this.scene.add(swPlate, swRocker);
      }

      // Ceiling light mount inside each room
      const lGroup = new THREE.Group();
      lGroup.position.set((z.x1 + z.x2) / 2 - 0.35, H - 0.01, (z.z1 + z.z2) / 2 + 0.35);
      this.scene.add(lGroup);
      this.roomCeilingLightGroup.set(rid, lGroup);

      // Invisible generous raycast box for ceiling light replacement
      const lHit = new THREE.Mesh(new THREE.BoxGeometry(0.9, 0.7, 0.9), invisibleMat);
      lHit.position.set(lGroup.position.x, H - 0.45, lGroup.position.z);
      lHit.userData = { targetType: 'light_socket', roomId: rid, label: `Lampu ${roomState.name}` };
      this.scene.add(lHit);
      this.interactables.push(lHit);

      // Aircond mount on NORTH wall (shift clear of Bilik 5 & 6 doorways!)
      const acGroup = new THREE.Group();
      if (rid === 'bilik_5' || rid === 'bilik_6') {
        acGroup.position.set(z.x1 + 0.62, 2.38, z.z1 + 0.23);
        acGroup.scale.set(0.82, 0.92, 0.92);
      } else {
        acGroup.position.set(z.x1 + 1.05, 2.38, z.z1 + 0.23);
      }
      this.scene.add(acGroup);
      this.roomAircondGroup.set(rid, acGroup);

      const acHit = new THREE.Mesh(new THREE.BoxGeometry(1.15, 0.55, 0.55), invisibleMat);
      acHit.position.copy(acGroup.position);
      acHit.userData = { targetType: 'aircond_slot', roomId: rid, label: `Aircond ${roomState.name}` };
      this.scene.add(acHit);
      this.interactables.push(acHit);
    });

    // Subtle green dashed customer path on lobby floor batched into 1 InstancedMesh!
    const dashTransforms: Array<{ x: number; z: number; angle: number }> = [];
    for (let i = 0; i < CUSTOMER_PATH_POINTS.length - 1; i++) {
      const [ax, az] = CUSTOMER_PATH_POINTS[i];
      const [bx, bz] = CUSTOMER_PATH_POINTS[i + 1];
      const dist = Math.hypot(bx - ax, bz - az);
      const angle = Math.atan2(bx - ax, bz - az);
      const steps = Math.floor(dist / 0.65);
      for (let s = 0; s < steps; s++) {
        const t = (s + 0.5) / steps;
        dashTransforms.push({ x: ax + (bx - ax) * t, z: az + (bz - az) * t, angle });
      }
    }
    if (dashTransforms.length > 0) {
      const dashGeo = new THREE.BoxGeometry(0.11, 0.01, 0.34);
      const pathMat = new THREE.MeshBasicMaterial({ color: 0x5c9b31, transparent: true, opacity: 0.72 });
      const pathInst = new THREE.InstancedMesh(dashGeo, pathMat, dashTransforms.length);
      dashTransforms.forEach((d, idx) => {
        this._dummy.position.set(d.x, 0.022, d.z);
        this._dummy.rotation.set(0, d.angle, 0);
        this._dummy.scale.setScalar(1);
        this._dummy.updateMatrix();
        pathInst.setMatrixAt(idx, this._dummy.matrix);
      });
      pathInst.instanceMatrix.needsUpdate = true;
      pathInst.computeBoundingSphere();
      this.scene.add(pathInst);
    }

    // Section 7: Collect static wall & trim geometries to merge. Dinding diasingkan
    // ikut zon supaya lobi, laluan dan bilik dapat tekstur PBR yang berbeza.
    type WallZone = 'lobi' | 'laluan' | 'bilik';
    const wallGeosByZone: Record<WallZone, THREE.BufferGeometry[]> = { lobi: [], laluan: [], bilik: [] };
    const trimGeos: THREE.BufferGeometry[] = [];
    const wallZoneFor = (x: number, z: number): WallZone => {
      if (z < -6.01) return 'bilik'; // Bilik 1–4
      if (z < -3.55) return 'laluan'; // Laluan atas
      if (z < 2.25 && x > -0.01) return 'bilik'; // Bilik 5 & 6
      if (x < -0.01) return 'lobi'; // Lobi
      return 'laluan'; // Tempat kotak / bilik air / stor / laluan bawah
    };
    const addWallGeo = (w: number, h: number, d: number, cx: number, cy: number, cz: number) => {
      const g = new THREE.BoxGeometry(w, h, d);
      g.translate(cx, cy, cz);
      wallGeosByZone[wallZoneFor(cx, cz)].push(g);
    };
    const addBoxGeo = (arr: THREE.BufferGeometry[], w: number, h: number, d: number, cx: number, cy: number, cz: number) => {
      const g = new THREE.BoxGeometry(w, h, d);
      g.translate(cx, cy, cz);
      arr.push(g);
    };

    WALL_SEGMENTS.forEach((w) => {
      const sx = w.x2 - w.x1;
      const sz = w.z2 - w.z1;
      const cx = (w.x1 + w.x2) / 2;
      const cz = (w.z1 + w.z2) / 2;

      if (w.kind === 'entrance_glass') {
        const glass = new THREE.Mesh(
          new THREE.BoxGeometry(sx, H - 0.5, 0.08),
          new THREE.MeshLambertMaterial({
            map: this.tex.frostedGlass,
            emissive: 0xe0f2fe,
            emissiveIntensity: 0.42,
          })
        );
        glass.position.set(cx, (H - 0.5) / 2, cz);
        this.scene.add(glass);
        // Header lintel above door
        addBoxGeo(trimGeos, sx, 0.55, w.thickness, cx, H - 0.275, cz);
        return;
      }

      addWallGeo(sx, H, sz, cx, H / 2, cz);
      // Baseboard trim
      addBoxGeo(trimGeos, sx + 0.02, 0.11, sz + 0.02, cx, 0.055, cz);
    });

    // Shared materials for hinged doors
    const doorWoodMat = new THREE.MeshLambertMaterial({ color: 0x7c5333 });
    const brassMat = new THREE.MeshLambertMaterial({ color: 0xd4a656 });

    // Overhead transom beams over doorways + hinged wooden doors
    DOORS.forEach((d) => {
      const topH = H - 2.15;
      const w = d.orientation === 'h' ? d.width + 0.08 : BUILDING.wallThickness + 0.04;
      const dep = d.orientation === 'v' ? d.width + 0.08 : BUILDING.wallThickness + 0.04;
      addWallGeo(w, topH, dep, d.x, 2.15 + topH / 2, d.z);

      // Doorway jambs + wooden hinged door (skip sealed glass entrance)
      if (d.isEntrance) return;
      const pivot = new THREE.Group();
      const hingeX = d.orientation === 'h' ? d.x + d.hingeSide * (d.width / 2) : d.x;
      const hingeZ = d.orientation === 'v' ? d.z + d.hingeSide * (d.width / 2) : d.z;
      pivot.position.set(hingeX, 0, hingeZ);

      // The leaf must overlap both jambs and the head, otherwise the closed door
      // leaves a 3 cm slit on each side and a 5 cm strip above (the old bug).
      const leafW = d.orientation === 'h' ? d.width + 0.06 : 0.055;
      const leafD = d.orientation === 'v' ? d.width + 0.06 : 0.055;
      const leaf = new THREE.Mesh(new THREE.BoxGeometry(leafW, 2.17, leafD), doorWoodMat);
      const offsetX = d.orientation === 'h' ? -d.hingeSide * (d.width / 2) : 0;
      const offsetZ = d.orientation === 'v' ? -d.hingeSide * (d.width / 2) : 0;
      leaf.position.set(offsetX, 1.085, offsetZ);
      pivot.add(leaf);

      // Brass door handle
      const handle = new THREE.Mesh(new THREE.SphereGeometry(0.038, 8, 6), brassMat);
      handle.position.set(
        d.orientation === 'h' ? -d.hingeSide * (d.width - 0.22) : 0.06,
        1.02,
        d.orientation === 'v' ? -d.hingeSide * (d.width - 0.22) : 0.06
      );
      pivot.add(handle);

      const hitMesh = new THREE.Mesh(
        new THREE.BoxGeometry(
          d.orientation === 'h' ? d.width : 0.22,
          2.1,
          d.orientation === 'v' ? d.width : 0.22
        ),
        invisibleMat
      );
      hitMesh.position.set(offsetX, 1.05, offsetZ);
      hitMesh.userData = { targetType: 'door', targetId: d.id, label: d.label ? `Pintu ${d.label}` : 'Pintu' };
      pivot.add(hitMesh);
      this.interactables.push(hitMesh);

      const openAngle = d.swingDir * (Math.PI / 2 - 0.14);
      const isOpen = d.startOpen ?? true;
      pivot.rotation.y = isOpen ? openAngle : 0;
      this.scene.add(pivot);
      this.doors.push({
        def: d,
        pivot,
        handle,
        open: isOpen,
        currentAngle: pivot.rotation.y,
        targetAngle: pivot.rotation.y,
        hitMesh,
      });

      // Doorway signage plaque above every room/zone door
      if (d.label) {
        const isActiveRoom = d.roomId === 'bilik_1';
        const isKotak = d.roomId === 'tempat_kotak';
        const tex = createSignTexture(
          d.label.toUpperCase(),
          isActiveRoom ? 'AKTIF' : isKotak ? 'BARANG ONLINE' : '',
          isActiveRoom ? '#14532d' : isKotak ? '#78350f' : '#1f2937',
          '#f8fafc',
          isActiveRoom ? '#34d399' : isKotak ? '#f59e0b' : '#94a3b8'
        );
        const sign = new THREE.Mesh(
          new THREE.PlaneGeometry(0.95, 0.34),
          new THREE.MeshBasicMaterial({ map: tex })
        );
        const signSide = d.roomId === 'bilik_5' || d.roomId === 'bilik_6' ? -0.14 : 0.14;
        if (d.orientation === 'h') {
          sign.position.set(d.x, 2.48, d.z + signSide);
          if (signSide < 0) sign.rotation.y = Math.PI;
        } else {
          sign.position.set(d.x - 0.14, 2.48, d.z);
          sign.rotation.y = -Math.PI / 2;
        }
        this.scene.add(sign);
      }
    });

    // Overhead archway beam above Lobby -> Upper Laluan opening
    addBoxGeo(trimGeos, 2.68, H - 2.75, BUILDING.wallThickness + 0.04, -2.8, 2.75 + (H - 2.75) / 2, -3.6);

    // Finalize merged static walls & trim meshes
    const wallMatFor: Record<WallZone, THREE.MeshStandardMaterial> = {
      lobi: wallMatLobi,
      laluan: wallMatLaluan,
      bilik: wallMatBilik,
    };
    (Object.keys(wallGeosByZone) as WallZone[]).forEach((zone) => {
      const geos = wallGeosByZone[zone];
      if (geos.length === 0) return;
      const merged = mergeGeometries(geos, false);
      geos.forEach((g) => g.dispose());
      if (merged) this.scene.add(new THREE.Mesh(merged, wallMatFor[zone]));
    });
    if (trimGeos.length > 0) {
      const mergedTrim = mergeGeometries(trimGeos, false);
      trimGeos.forEach((g) => g.dispose());
      if (mergedTrim) {
        this.scene.add(new THREE.Mesh(mergedTrim, trimMat));
      }
    }

    // Overhead ceiling lamps in Lobby & corridors (emissive + warm halo sprites!)
    [
      [-5.2, 3.0],
      [-2.2, 8.8],
      [-6.8, -4.8],
      [2.2, -4.8],
      [2.5, 4.9],
      [4.5, 9.8],
    ].forEach(([lx, lz]) => {
      const fixture = buildCeilingLight(true, false, this.tex.lampGlow);
      fixture.position.set(lx, H - 0.01, lz);
      this.scene.add(fixture);
    });

    // Static Lobby Furniture matching exact blueprint positions!
    const counter = buildReceptionCounter(this.tex);
    counter.group.position.set(-7.0, 0, 0.1);
    this.scene.add(counter.group);
    this.pcHitMesh = counter.pcHitMesh;
    this.interactables.push(counter.pcHitMesh);
    // Keep reference to legacy procedural pcGroup so we can hide it when counter_pc.glb loads
    if (counter.pcHitMesh.parent && counter.pcHitMesh.parent !== counter.group) {
      this.counterLegacyPc = counter.pcHitMesh.parent;
      // The GLB is the only truth: hide the procedural stand-in immediately so a
      // refresh never renders the old PC while counter_pc.glb is streaming in.
      this.counterLegacyPc.children.forEach((child) => {
        if (child !== counter.pcHitMesh) child.visible = false;
      });
    }
    this.counterPcGroup.position.set(0.0, 1.04, -0.05);
    this.counterPcGroup.rotation.y = Math.PI; // screen faces staff/behind counter just like original
    counter.group.add(this.counterPcGroup);

    // Temporary human inspection dummy standing beside reception counter (non-blocking)
    this.humanDummyGroup.position.set(-4.35, 0.0, 0.25);
    this.humanDummyGroup.visible = this.showInspectionDummy;
    this.scene.add(this.humanDummyGroup);

    // Myth NPC (Bunian Kecil) starts at the first path waypoint
    this.npcPath = this.buildJourney(this.npcRoomIdx);
    this.npcPathIndex = 0;
    this.npcGroup.position.set(this.npcPath[0].x, 0, this.npcPath[0].z);
    this.equipGuest(0);
    this.scene.add(this.npcGroup);

    const counterSign = new THREE.Mesh(
      new THREE.PlaneGeometry(1.85, 0.56),
      new THREE.MeshBasicMaterial({
        map: createSignTexture('KAUNTER', 'TEKAN E DI PC', '#3b2416', '#fef3c7', '#d4a656'),
      })
    );
    counterSign.position.set(-7.0, 2.38, -0.2);
    this.scene.add(counterSign);
    // Brass ceiling suspension rods & slim back plate so sign is physically anchored
    const signBack = new THREE.Mesh(
      new THREE.BoxGeometry(1.9, 0.6, 0.04),
      new THREE.MeshLambertMaterial({ color: 0x2b190e })
    );
    signBack.position.set(-7.0, 2.38, -0.225);
    this.scene.add(signBack);
    [-0.72, 0.72].forEach((rx) => {
      const rod = new THREE.Mesh(new THREE.CylinderGeometry(0.018, 0.018, H - 2.66, 6), brassMat);
      rod.position.set(-7.0 + rx, 2.66 + (H - 2.66) / 2, -0.225);
      this.scene.add(rod);
    });

    // Left lobby wall warm boutique framed painting so the arrival vista feels cozy & complete
    const lobbyLeftArt = buildPropModel(
      {
        id: 'lobby_art_west_b1',
        kind: 'painting',
        label: 'Lukisan Lobi Barat',
        roomId: 'lobi',
        x: 0,
        y: 0,
        z: 0,
        rotY: 0,
        broken: false,
        dirty: false,
        qualityPoints: 0,
        movable: false,
        removable: false,
      },
      this.tex
    );
    lobbyLeftArt.scale.set(1.5, 1.35, 1);
    lobbyLeftArt.position.set(-9.86, 1.72, 2.4);
    lobbyLeftArt.rotation.y = Math.PI / 2;
    this.scene.add(lobbyLeftArt);
    this.shopFixtures.push({ obj: lobbyLeftArt, kind: 'painting' });

    // Subtle woven rug under lobby sofa & coffee table
    const lobbyRug = new THREE.Mesh(
      new THREE.BoxGeometry(3.8, 0.018, 3.6),
      new THREE.MeshLambertMaterial({ color: 0xcabca5 })
    );
    lobbyRug.position.set(-3.15, 0.012, 7.15);
    this.scene.add(lobbyRug);

    this.lobbySofaGroup.position.set(-3.15, 0, 6.15);
    this.lobbySofaGroup.add(buildSofa(this.tex.blobShadow));
    this.scene.add(this.lobbySofaGroup);

    const coffeeTable = buildCoffeeTable(this.tex.blobShadow);
    coffeeTable.position.set(-3.15, 0, 8.15);
    this.scene.add(coffeeTable);

    const arm1 = buildArmchair(this.tex.blobShadow);
    arm1.position.set(-1.65, 0, 2.75);
    arm1.rotation.y = -Math.PI / 2;
    this.scene.add(arm1);

    const arm2 = buildArmchair(this.tex.blobShadow);
    arm2.position.set(-1.65, 0, 4.55);
    arm2.rotation.y = -Math.PI / 2;
    this.scene.add(arm2);

    const lobbyPlant1 = buildPlant(1.1, this.tex.blobShadow);
    lobbyPlant1.position.set(-9.0, 0, -2.7);
    this.scene.add(lobbyPlant1);

    const lobbyPlant2 = buildPlant(1.0, this.tex.blobShadow);
    lobbyPlant2.position.set(-0.9, 0, 8.45);
    this.scene.add(lobbyPlant2);

    // Wall painting on east wall of lobby (red thin rectangle on blueprint!)
    const lobbyArt = buildPropModel(
      {
        id: 'lobby_art_b1',
        kind: 'painting',
        label: 'Lukisan Lobi',
        roomId: 'lobi',
        x: 0,
        y: 0,
        z: 0,
        rotY: 0,
        broken: false,
        dirty: false,
        qualityPoints: 0,
        movable: false,
        removable: false,
      },
      this.tex
    );
    lobbyArt.scale.set(1.6, 1.45, 1);
    lobbyArt.position.set(-0.14, 1.65, 1.6);
    lobbyArt.rotation.y = -Math.PI / 2;
    this.scene.add(lobbyArt);
    this.shopFixtures.push({ obj: lobbyArt, kind: 'painting' });

    // Bilik air Lobi static fixtures
    const lwcSink = buildPropModel(
      { id: 'lwc_sink', kind: 'sink', label: 'Sinki', roomId: 'bilik_air_lobi', x: 0, y: 0, z: 0, rotY: 0, broken: false, dirty: false, qualityPoints: 0, movable: false, removable: false },
      this.tex
    );
    lwcSink.position.set(7.4, 0, 2.55);
    this.scene.add(lwcSink);
    this.shopFixtures.push({ obj: lwcSink, kind: 'sink' });
    const lwcMirror = buildPropModel(
      { id: 'lwc_mirror', kind: 'mirror', label: 'Cermin', roomId: 'bilik_air_lobi', x: 0, y: 0, z: 0, rotY: 0, broken: false, dirty: false, qualityPoints: 0, movable: false, removable: false },
      this.tex
    );
    lwcMirror.position.set(7.4, 1.42, 2.34);
    this.scene.add(lwcMirror);
    this.shopFixtures.push({ obj: lwcMirror, kind: 'mirror' });
    const lwcToilet = buildPropModel(
      { id: 'lwc_toilet', kind: 'toilet', label: 'Tandas', roomId: 'bilik_air_lobi', x: 0, y: 0, z: 0, rotY: 0, broken: false, dirty: false, qualityPoints: 0, movable: false, removable: false },
      this.tex
    );
    lwcToilet.position.set(9.1, 0, 2.75);
    this.scene.add(lwcToilet);
    this.shopFixtures.push({ obj: lwcToilet, kind: 'toilet' });

    // Stor shelf + Trash Bin (for disposing broken picked-up items!)
    const storShelf = buildPropModel(
      { id: 'stor_shelf', kind: 'shelf', label: 'Rak Stor', roomId: 'stor', x: 0, y: 0, z: 0, rotY: 0, broken: false, dirty: false, qualityPoints: 0, movable: false, removable: false },
      this.tex
    );
    storShelf.position.set(6.0, 0, 6.0);
    this.scene.add(storShelf);
    this.shopFixtures.push({ obj: storShelf, kind: 'shelf' });

    const bin = buildTrashBin(this.tex.blobShadow);
    bin.position.set(TRASH_BIN_POS.x, 0, TRASH_BIN_POS.z);
    this.scene.add(bin);
    this.trashHitMesh = new THREE.Mesh(
      new THREE.CylinderGeometry(0.45, 0.45, 1.1, 8),
      invisibleMat
    );
    this.trashHitMesh.position.set(TRASH_BIN_POS.x, 0.55, TRASH_BIN_POS.z);
    this.trashHitMesh.userData = { targetType: 'trash_bin', label: 'Tong Sampah (Buang Barang)' };
    this.scene.add(this.trashHitMesh);
    this.interactables.push(this.trashHitMesh);

    // Place wall sign inside Tempat kotak
    const kotakWallSign = new THREE.Mesh(
      new THREE.PlaneGeometry(2.1, 0.65),
      new THREE.MeshBasicMaterial({
        map: createSignTexture('TEMPAT KOTAK', 'BELIAN ONLINE MUNCUL DI SINI', '#78350f', '#fef3c7', '#f59e0b'),
      })
    );
    kotakWallSign.position.set(2.5, 2.0, 2.34);
    this.scene.add(kotakWallSign);

    // Semua mesh permukaan sudah wujud: beri UV ruang dunia sekali di sini.
    this.applySurfaceUVs();
    // Grade "golden hour" disuntik ke shader bahan legap (tiada pass tambahan).
    gradeScene(this.scene);
  }

  private syncWorldFromState(): void {
    // Bahan prop/GLB baharu (dibina atau diklon selepas buildArchitecture) juga di-grade.
    // Idempotent: bahan yang sudah di-grade dilangkau melalui userData.
    gradeScene(this.scene);
    // 0. Replace legacy lobby sofa, counter PC, and room aircond placeholders with GLB models once loaded
    const sofaTpl = this.glbTemplates.get('sofa');
    if (sofaTpl && !this.lobbySofaGroup.userData.glbApplied) {
      while (this.lobbySofaGroup.children.length > 0) this.lobbySofaGroup.remove(this.lobbySofaGroup.children[0]);
      const sofaClone = sofaTpl.clone(true);
      this.lobbySofaGroup.add(sofaClone);
      this.lobbySofaGroup.userData.glbApplied = true;
    }

    const pcTpl = this.glbTemplates.get('counter_pc');
    if (pcTpl && !this.counterPcGroup.userData.glbApplied) {
      if (this.counterLegacyPc) {
        this.counterLegacyPc.children.forEach((child) => {
          if (child !== this.pcHitMesh) child.visible = false;
        });
      }
      while (this.counterPcGroup.children.length > 0) this.counterPcGroup.remove(this.counterPcGroup.children[0]);
      const pcClone = pcTpl.clone(true);
      this.counterPcGroup.add(pcClone);
      this.counterPcGroup.userData.glbApplied = true;
    }

    const humanTpl = this.glbTemplates.get('human_character');
    if (this.showInspectionDummy && humanTpl && !this.humanDummyGroup.userData.glbApplied) {
      while (this.humanDummyGroup.children.length > 0) this.humanDummyGroup.remove(this.humanDummyGroup.children[0]);
      this.humanDummyGroup.add(humanTpl.clone(true));
      this.humanDummyGroup.userData.glbApplied = true;
    }

    // 1. Update room wall colors, aircond units, emissive ceiling lights & warm/dim status tinting
    const dimTint = new THREE.Color(0x888f99);
    ROOM_IDS.forEach((rid) => {
      const r = this.state.rooms[rid];
      const lightWorking = r.hasCeilingBulb && !r.lightBroken;

      const wallMat = this.roomWallMats.get(rid);
      if (wallMat) {
        wallMat.color.set(r.wallPaintHex);
        if (!lightWorking) {
          wallMat.color.multiply(dimTint);
        }
      }

      const acGroup = this.roomAircondGroup.get(rid);
      if (acGroup) {
        while (acGroup.children.length > 0) acGroup.remove(acGroup.children[0]);
        const acTpl = this.glbTemplates.get('aircond');
        if (acTpl) {
          acGroup.add(acTpl.clone(true));
        } else {
          acGroup.add(buildAircond(r.hasAircond && r.aircondWorking));
        }
      }

      const lGroup = this.roomCeilingLightGroup.get(rid);
      if (lGroup) {
        while (lGroup.children.length > 0) lGroup.remove(lGroup.children[0]);
        lGroup.add(buildCeilingLight(r.hasCeilingBulb, r.lightBroken, this.tex.lampGlow));
      }

      // Kolam cahaya palsu di lantai: padam kalau lampu bilik mati (tanpa draw call baharu)
      const poolIndex = this.roomPoolIndex.get(rid);
      if (poolIndex !== undefined && this.lampPools) {
        const lit = r.hasCeilingBulb && !r.lightBroken;
        this.lampPools.setColorAt(
          poolIndex,
          lit ? new THREE.Color(0xffffff) : new THREE.Color(0x14100a)
        );
        if (this.lampPools.instanceColor) this.lampPools.instanceColor.needsUpdate = true;
      }

      const floorSlot = this.roomFloorSlots.get(rid);
      if (floorSlot) {
        // Status bilik menentukan SET tekstur lantai (kayu bersih / kayu kotor / konkrit),
        // bukan sekadar tint — jadi pemain nampak bilik itu memang kotor atau kosong.
        const want: SurfaceName =
          r.status === 'aktif' || r.floorClean
            ? r.initialMode === 'broken_empty' && !r.wallPaintedClean
              ? 'lantai_kosong'
              : 'lantai_bilik'
            : r.initialMode === 'broken_empty'
            ? 'lantai_kosong'
            : 'lantai_bilik_kotor';
        if (floorSlot.name !== want) {
          floorSlot.name = want;
          this.applySurfaceToSlot(floorSlot);
          // Peta status mungkin belum dimuat (kualiti rendah / muat lambat) — minta sekarang.
          if (!this.pbr.peek(want)) {
            void this.pbr.load(want).then((maps) => {
              if (this.disposed || !maps) return;
              this.applySurfaceToSlot(floorSlot);
              this.renderer.initTexture(maps.map);
              if (maps.normalMap) this.renderer.initTexture(maps.normalMap);
              if (maps.roughnessMap) this.renderer.initTexture(maps.roughnessMap);
            });
          }
        }
        floorSlot.mat.color.setHex(lightWorking ? 0xffffff : 0x7d848c);
      }
    });

    // 2. Rebuild dynamic props cleanly
    this.propMeshes.forEach((obj) => {
      const idx = this.interactables.indexOf(obj);
      if (idx !== -1) this.interactables.splice(idx, 1);
    });
    while (this.propsGroup.children.length > 0) this.propsGroup.remove(this.propsGroup.children[0]);
    this.propMeshes.clear();
    this.dynamicObstacles = [];

    this.state.props.forEach((prop) => {
      const glbTpl = this.glbTemplates.get(prop.kind);
      const model = glbTpl ? glbTpl.clone(true) : buildPropModel(prop, this.tex);
      model.position.set(prop.x, prop.y, prop.z);
      model.rotation.set(prop.rotX ?? 0, prop.rotY, prop.rotZ ?? 0);
      this.propsGroup.add(model);

      // Generous raycast proxy box attached to interactables
      const hitSize = prop.kind.startsWith('bed_')
        ? [1.55, 0.85, 2.0]
        : prop.kind === 'wardrobe'
        ? [1.2, 1.9, 0.65]
        : prop.kind === 'mirror'
        ? [0.85, 1.0, 0.35]
        : [0.85, 0.9, 0.85];
      const hit = new THREE.Mesh(
        new THREE.BoxGeometry(hitSize[0], hitSize[1], hitSize[2]),
        new THREE.MeshBasicMaterial({ visible: false })
      );
      hit.position.set(prop.x, prop.y + (prop.kind === 'mirror' || prop.kind === 'painting' ? 0 : hitSize[1] / 2), prop.z);
      hit.rotation.y = prop.rotY;
      hit.userData = {
        targetType: 'prop',
        targetId: prop.id,
        roomId: prop.roomId,
        label: prop.label,
        broken: prop.broken,
        movable: prop.movable,
        removable: prop.removable,
        kind: prop.kind,
      };
      this.propsGroup.add(hit);
      this.interactables.push(hit);
      this.propMeshes.set(prop.id, hit);

      if (prop.kind === 'bed_queen' || prop.kind === 'bed_single' || prop.kind === 'wardrobe') {
        const hw = prop.kind === 'bed_queen' ? 0.78 : 0.52;
        const hd = prop.kind === 'wardrobe' ? 0.28 : 0.95;
        this.dynamicObstacles.push({
          id: prop.id,
          x1: prop.x - hw,
          x2: prop.x + hw,
          z1: prop.z - hd,
          z2: prop.z + hd,
        });
      }
    });

    // 3. Rebuild Mess Spots
    this.messMeshes.forEach((obj) => {
      const idx = this.interactables.indexOf(obj);
      if (idx !== -1) this.interactables.splice(idx, 1);
    });
    while (this.messGroup.children.length > 0) this.messGroup.remove(this.messGroup.children[0]);
    this.messMeshes.clear();

    this.state.messSpots.forEach((mess) => {
      const isBedMess = mess.type === 'unmade_bed' || mess.type === 'dirty_sheet';
      const mesh = isBedMess
        ? new THREE.Mesh(
            new THREE.PlaneGeometry(1.1, 1.3),
            new THREE.MeshBasicMaterial({
              map: this.tex.dirtDecal,
              transparent: true,
              opacity: mess.type === 'dirty_sheet' ? 0.8 : 0.45,
              depthWrite: false,
            })
          )
        : new THREE.Mesh(
            new THREE.PlaneGeometry(1.15, 1.15),
            new THREE.MeshBasicMaterial({
              map: this.tex.dirtDecal,
              transparent: true,
              opacity: 0.9,
              depthWrite: false,
            })
          );
      mesh.rotation.x = -Math.PI / 2;
      mesh.position.set(mess.x, isBedMess ? 0.58 : 0.032, mess.z);
      this.messGroup.add(mesh);

      const hit = new THREE.Mesh(
        new THREE.BoxGeometry(1.1, isBedMess ? 0.6 : 0.45, 1.1),
        new THREE.MeshBasicMaterial({ visible: false })
      );
      hit.position.set(mess.x, isBedMess ? 0.6 : 0.25, mess.z);
      hit.userData = { targetType: 'mess', targetId: mess.id, roomId: mess.roomId, label: mess.label };
      this.messGroup.add(hit);
      this.interactables.push(hit);
      this.messMeshes.set(mess.id, hit);
    });

    // 4. Rebuild Delivery Boxes in Tempat kotak
    this.boxMeshes.forEach((obj) => {
      const idx = this.interactables.indexOf(obj);
      if (idx !== -1) this.interactables.splice(idx, 1);
    });
    while (this.boxesGroup.children.length > 0) this.boxesGroup.remove(this.boxesGroup.children[0]);
    this.boxMeshes.clear();

    this.state.deliveryBoxes.forEach((box) => {
      const model = buildDeliveryBox(box, this.tex);
      model.position.set(box.x, 0, box.z);
      model.rotation.y = box.rotY;
      this.boxesGroup.add(model);

      const hit = new THREE.Mesh(
        new THREE.BoxGeometry(0.95, 0.85, 0.95),
        new THREE.MeshBasicMaterial({ visible: false })
      );
      hit.position.set(box.x, 0.42, box.z);
      hit.userData = { targetType: 'box', targetId: box.id, label: `Kotak: ${box.label}` };
      this.boxesGroup.add(hit);
      this.interactables.push(hit);
      this.boxMeshes.set(box.id, hit);
    });

    // Update flashlight intensity & held-object 3D preview
    this.setFlashlight(this.state.flashlightOn ? 9.5 : 0);
    this.updateHeldPreview();
  }

  /**
   * `PlacedProp` yang bakal lahir daripada item yang dipegang — sama persis dengan apa
   * `placeHeldItem()` akan simpan, termasuk `roomId` sasaran. Ghost membina modelnya
   * daripada objek ini, jadi preview = hasil sebenar (bukan kotak kosong).
   */
  private futurePropFor(slot: InventorySlot, target: PlacementTarget): PlacedProp | null {
    const zone = getRoomAt(target.x, target.z);
    const roomId = (isRoomId(zone) ? zone : 'lobi') as ZoneId;
    if (slot.kind === 'prop' && slot.propData) {
      return {
        ...slot.propData,
        roomId,
        x: target.x,
        y: target.y,
        z: target.z,
        rotX: target.rotX,
        rotY: target.rotY,
        rotZ: target.rotZ,
      };
    }
    if (slot.kind === 'box' && slot.boxData) {
      const box = slot.boxData;
      return {
        id: 'ghost',
        kind: box.kind,
        label: box.label,
        roomId,
        x: target.x,
        y: target.y,
        z: target.z,
        rotX: target.rotX,
        rotY: target.rotY,
        rotZ: target.rotZ,
        broken: false,
        dirty: false,
        qualityPoints: box.qualityPoints,
        bedCapacity: box.bedCapacity,
        bedSizeLabel: box.bedSizeLabel,
        inBathroom: box.kind === 'sink' || box.kind === 'toilet' || box.kind === 'shower',
        movable: true,
        removable: true,
      };
    }
    return null;
  }

  /**
   * Model 1:1 untuk `PlacedProp` — logik yang sama seperti `syncWorldFromState()`
   * (klon GLB kalau ada, kalau tidak model prosedur). Ini yang menjamin ghost dan
   * objek yang diletakkan menggunakan mesh yang sama, bukan dua model berlainan.
   */
  private modelForProp(prop: PlacedProp): THREE.Object3D {
    const tpl = this.glbTemplates.get(prop.kind);
    return tpl ? tpl.clone(true) : buildPropModel(prop, this.tex);
  }

  /** Model di tangan: kotak kekal kotak, perabot kekal perabot. */
  private heldModelFor(slot: InventorySlot): THREE.Object3D | null {
    if (slot.kind === 'box' && slot.boxData) return buildDeliveryBox(slot.boxData, this.tex);
    if (slot.kind === 'prop' && slot.propData) return this.modelForProp(slot.propData);
    return null;
  }

  /** Ketinggian objek semasa diletakkan: lukisan digantung, yang lain atas lantai. */
  private placementHeightFor(slot: InventorySlot): number {
    if (slot.kind === 'box') return slot.boxData?.kind === 'painting' ? WALL_MOUNT_Y : 0;
    return slot.propData?.y ?? 0;
  }

  /**
   * Satu sumber kebenaran untuk posisi & putaran penempatan.
   *
   * Ghost (demo visual) dan `placeHeldItem()` sama-sama panggil fungsi ini, jadi apa yang
   * pemain nampak sebelum tekan E ialah tepat apa yang akan jatuh — dulu kedua-duanya
   * mengira sendiri (ghost: sinar silang ke lantai 0.65–2.6 m; penempatan: 1.4–1.5 m tetap)
   * dan lukisan melompat ke 1.65 m sedangkan ghost-nya di lantai.
   */
  private placementTargetFor(slotIndex: number): PlacementTarget | null {
    const slot = this.state.inventory[slotIndex];
    if (slot.kind !== 'box' && slot.kind !== 'prop') return null;
    const cosP = Math.cos(this.pitch);
    const fx = -Math.sin(this.yaw) * cosP;
    const fy = Math.sin(this.pitch);
    const fz = -Math.cos(this.yaw) * cosP;
    let dist = 1.5;
    if (fy < -0.06) dist = -EYE_HEIGHT / fy; // sinar silang bertemu lantai
    dist = Math.max(0.65, Math.min(2.6, dist));
    const x = this.playerX + fx * dist;
    const z = this.playerZ + fz * dist;
    return {
      x,
      y: this.placementHeightFor(slot),
      z,
      rotX: this.heldRot.x,
      rotY: this.heldRot.y,
      rotZ: this.heldRot.z,
      blocked: this.isGhostSpotBlocked(x, z),
    };
  }

  private updateHeldPreview(): void {
    const slot = this.state.inventory[this.state.activeSlot];
    const shouldShow =
      this.screenState === 'playing' && (slot.kind === 'box' || slot.kind === 'prop');
    if (!shouldShow) {
      this.heldPreviewGroup.visible = false;
      this.heldPreviewKey = '';
      while (this.heldPivot.children.length > 0) {
        this.heldPivot.remove(this.heldPivot.children[0]);
      }
      this.placementGhostGroup.visible = false;
      this.placementGhostKey = '';
      while (this.placementGhostGroup.children.length > 0) {
        this.placementGhostGroup.remove(this.placementGhostGroup.children[0]);
      }
      return;
    }

    // Kunci ghost mesti berubah bila model yang bakal diletakkan berubah: jenis item,
    // bilik sasaran (model bilik 1 berbeza) dan sama ada GLB sudah selesai dimuat.
    const targetKey = this.state.inventory[this.state.activeSlot];
    const ghostZone = getRoomAt(this.playerX, this.playerZ);
    const ghostKind = targetKey.kind === 'prop' ? targetKey.propData?.kind : targetKey.boxData?.kind;
    const key = `${slot.kind}|${slot.refId ?? slot.label}|${ghostKind ?? ''}|${ghostZone}|${
      ghostKind && this.glbTemplates.has(ghostKind) ? 'glb' : 'proc'
    }`;
    if (key !== this.heldPreviewKey) {
      this.heldPreviewKey = key;
      while (this.heldPivot.children.length > 0) {
        this.heldPivot.remove(this.heldPivot.children[0]);
      }
      const model = this.heldModelFor(slot);
      if (model) {
        const box = new THREE.Box3().setFromObject(model);
        const size = new THREE.Vector3();
        const center = new THREE.Vector3();
        box.getSize(size);
        box.getCenter(center);
        const maxDim = Math.max(0.25, size.x, size.y, size.z);
        const scale = 0.38 / maxDim;
        model.position.set(-center.x * scale, -center.y * scale, -center.z * scale);
        model.scale.setScalar(scale);
        this.heldPivot.add(model);
      }
    }
    // Rotation lives on the inner pivot: the item spins where it is held.
    this.heldPivot.rotation.set(this.heldRot.x, this.heldRot.y, this.heldRot.z);
    this.heldPreviewGroup.visible = true;

    // Update world-space translucent ghost preview at exact placement position & angle
    if (key !== this.placementGhostKey) {
      this.placementGhostKey = key;
      while (this.placementGhostGroup.children.length > 0) {
        this.placementGhostGroup.remove(this.placementGhostGroup.children[0]);
      }
      const ghostTarget = this.placementTargetFor(this.state.activeSlot);
      const futureProp = ghostTarget ? this.futurePropFor(slot, ghostTarget) : null;
      const ghostModel = futureProp ? this.modelForProp(futureProp) : null;
      if (ghostModel) {
        const ghostMat = new THREE.MeshBasicMaterial({
          color: 0x34d399,
          transparent: true,
          opacity: 0.42,
          depthWrite: false,
        });
        this.placementGhostMats = [ghostMat];
        ghostModel.traverse((child) => {
          if ((child as THREE.Mesh).isMesh) {
            const m = child as THREE.Mesh;
            m.material = ghostMat;
            m.castShadow = false;
            m.receiveShadow = false;
          }
        });
        // Add subtle wireframe bounding edges so shape & angle read clearly
        const box = new THREE.Box3().setFromObject(ghostModel);
        const size = new THREE.Vector3();
        const center = new THREE.Vector3();
        box.getSize(size);
        box.getCenter(center);
        const edgeGeo = new THREE.EdgesGeometry(new THREE.BoxGeometry(size.x, size.y, size.z));
        const edgeMat = new THREE.LineBasicMaterial({
          color: 0x10b981,
          transparent: true,
          opacity: 0.85,
        });
        const edges = new THREE.LineSegments(edgeGeo, edgeMat);
        edges.position.copy(center);
        ghostModel.add(edges);

        // Floor ring & front direction marker for clear angle visibility
        const radius = Math.max(0.32, Math.hypot(size.x, size.z) * 0.52);
        const ringGeo = new THREE.RingGeometry(radius - 0.04, radius, 32);
        ringGeo.rotateX(-Math.PI / 2);
        const ringMat = new THREE.MeshBasicMaterial({
          color: 0x10b981,
          side: THREE.DoubleSide,
          transparent: true,
          opacity: 0.65,
          depthWrite: false,
        });
        const ring = new THREE.Mesh(ringGeo, ringMat);
        ring.position.y = 0.025;
        ghostModel.add(ring);

        const arrowGeo = new THREE.ConeGeometry(0.08, 0.22, 12);
        arrowGeo.rotateX(Math.PI / 2);
        const arrowMat = new THREE.MeshBasicMaterial({
          color: 0x059669,
          transparent: true,
          opacity: 0.9,
          depthWrite: false,
        });
        const arrow = new THREE.Mesh(arrowGeo, arrowMat);
        arrow.position.set(0, 0.05, radius + 0.12);
        ghostModel.add(arrow);

        this.placementGhostGroup.add(ghostModel);
      }
    }

    this.updatePlacementGhostTransform();
  }

  /**
   * Keeps the world ghost on the crosshair. Runs every frame (it used to run only
   * on a state change, so the preview froze while you looked around): the crosshair
   * ray is intersected with the floor, clamped to reach, and the ghost is rotated
   * to the same X/Y/Z the held item is using.
   */
  private updatePlacementGhostTransform(): void {
    const slot = this.state.inventory[this.state.activeSlot];
    const holding = this.screenState === 'playing' && (slot.kind === 'box' || slot.kind === 'prop');
    if (!holding) {
      this.placementGhostGroup.visible = false;
      return;
    }
    const target = this.placementTargetFor(this.state.activeSlot);
    if (!target) {
      this.placementGhostGroup.visible = false;
      return;
    }
    this.placementGhostGroup.position.set(target.x, target.y, target.z);
    this.placementGhostGroup.rotation.set(target.rotX, target.rotY, target.rotZ);
    this.placementGhostGroup.visible = true;

    // Red ghost = the spot is inside furniture or outside the building.
    const tint = target.blocked ? 0xef4444 : 0x34d399;
    for (const m of this.placementGhostMats) m.color.setHex(tint);
  }

  private isGhostSpotBlocked(x: number, z: number): boolean {
    if (x < BUILDING.xMin + 0.35 || x > BUILDING.xMax - 0.35) return true;
    if (z < BUILDING.zMin + 0.35 || z > BUILDING.zMax - 0.35) return true;
    return STATIC_OBSTACLES.some((o) => x > o.x1 - 0.2 && x < o.x2 + 0.2 && z > o.z1 - 0.2 && z < o.z2 + 0.2);
  }

  private spawnBurst(x: number, y: number, z: number, count = 10): void {
    let spawned = 0;
    for (let i = 0; i < this.particleData.length && spawned < count; i++) {
      const p = this.particleData[i];
      if (!p.active) {
        p.active = true;
        p.x = x;
        p.y = y;
        p.z = z;
        const a = Math.random() * Math.PI * 2;
        const spd = 1.1 + Math.random() * 1.9;
        p.vx = Math.cos(a) * spd;
        p.vy = 1.4 + Math.random() * 1.8;
        p.vz = Math.sin(a) * spd;
        p.life = 0;
        p.maxLife = 0.45 + Math.random() * 0.25;
        spawned++;
      }
    }
  }

  private findEmptySlot(): (2 | 3) | null {
    if (this.state.inventory[2].kind === 'empty') return 2;
    if (this.state.inventory[3].kind === 'empty') return 3;
    return null;
  }

  private pickupBoxToInventory(boxId: string): void {
    const emptySlot = this.findEmptySlot();
    if (emptySlot === null) {
      soundEngine.error();
      this.callbacks.onToast({ id: nextUid('t'), text: 'Slot 3 & 4 penuh. Letakkan kotak dahulu.', tone: 'warn' });
      return;
    }
    const idx = this.state.deliveryBoxes.findIndex((b) => b.id === boxId);
    if (idx === -1) return;
    const [box] = this.state.deliveryBoxes.splice(idx, 1);
    const inv = [...this.state.inventory] as GameState['inventory'];
    inv[emptySlot] = { index: emptySlot, kind: 'box', label: box.label, refId: box.id, boxData: box };
    this.state = { ...this.state, inventory: inv, activeSlot: emptySlot };
    soundEngine.boxPickup();
    this.syncWorldFromState();
    this.callbacks.onToast({ id: nextUid('t'), text: `Angkat kotak: ${box.label}. Bawa ke bilik & tekan E untuk letak.`, tone: 'info' });
    this.callbacks.onStateChange(this.state);
  }

  private pickupPropToInventory(propId: string): void {
    const emptySlot = this.findEmptySlot();
    if (emptySlot === null) {
      soundEngine.error();
      this.callbacks.onToast({ id: nextUid('t'), text: 'Slot 3 & 4 penuh.', tone: 'warn' });
      return;
    }
    const idx = this.state.props.findIndex((p) => p.id === propId);
    if (idx === -1) return;
    const prop = this.state.props[idx];
    if (!prop.movable && !prop.removable) return;
    const nextProps = [...this.state.props];
    nextProps.splice(idx, 1);

    const nextRooms = { ...this.state.rooms };
    if (isRoomId(prop.roomId) && prop.kind === 'mirror') {
      nextRooms[prop.roomId] = { ...nextRooms[prop.roomId], hasMirror: false, mirrorBroken: false };
    }
    const inv = [...this.state.inventory] as GameState['inventory'];
    inv[emptySlot] = { index: emptySlot, kind: 'prop', label: prop.label, refId: prop.id, propData: prop };
    this.state = { ...this.state, props: nextProps, rooms: nextRooms, inventory: inv, activeSlot: emptySlot };
    if (isRoomId(prop.roomId)) syncRoomStatus(this.state, prop.roomId);
    soundEngine.boxPickup();
    this.syncWorldFromState();
    this.callbacks.onToast({
      id: nextUid('t'),
      text: prop.broken
        ? `Diambil: ${prop.label}. Buang ke Tong Sampah di Stor atau letak semula.`
        : `Alih: ${prop.label}. Tekan E untuk letak (R untuk pusing).`,
      tone: 'info',
    });
    this.callbacks.onStateChange(this.state);
  }

  private placeHeldItem(prompt: InteractionPrompt): void {
    const slot = this.state.inventory[this.state.activeSlot];
    if (slot.kind !== 'box' && slot.kind !== 'prop') return;

    const currentZone = getRoomAt(this.playerX, this.playerZ);

    // Throwing broken/unwanted item into Trash Bin in Stor
    if (prompt.targetType === 'trash_bin') {
      const inv = [...this.state.inventory] as GameState['inventory'];
      inv[slot.index] = { index: slot.index, kind: 'empty', label: 'Kosong' };
      this.state = { ...this.state, inventory: inv, activeSlot: 0 };
      soundEngine.boxPlace();
      this.spawnBurst(TRASH_BIN_POS.x, 0.8, TRASH_BIN_POS.z, 10);
      this.callbacks.onToast({ id: nextUid('t'), text: `${slot.label} dibuang ke tong sampah.`, tone: 'good' });
      this.callbacks.onStateChange(this.state);
      return;
    }

    // Special consumable installs when holding a box!
    if (slot.kind === 'box' && slot.boxData) {
      const box: DeliveryBox = slot.boxData;
      // 1) Wall paint
      if (box.kind === 'wall_paint' && isRoomId(currentZone)) {
        const hex = box.paintColor ?? '#dce8df';
        const nextRooms = { ...this.state.rooms };
        nextRooms[currentZone] = {
          ...nextRooms[currentZone],
          wallPaintHex: hex,
          wallPaintName: getPaintName(hex),
          wallPaintedClean: true,
        };
        const inv = [...this.state.inventory] as GameState['inventory'];
        inv[slot.index] = { index: slot.index, kind: 'empty', label: 'Kosong' };
        this.state = { ...this.state, rooms: nextRooms, inventory: inv, activeSlot: 0 };
        syncRoomStatus(this.state, currentZone);
        soundEngine.cleanDone();
        this.spawnBurst(this.playerX, 1.5, this.playerZ, 12);
        this.syncWorldFromState();
        this.callbacks.onToast({ id: nextUid('t'), text: `Dinding ${nextRooms[currentZone].name} dicat baharu!`, tone: 'good' });
        this.callbacks.onStateChange(this.state);
        return;
      }

      // 2) Lightbulb / Ceiling light
      if ((box.kind === 'lightbulb' || box.kind === 'ceiling_light') && isRoomId(currentZone)) {
        const nextRooms = { ...this.state.rooms };
        nextRooms[currentZone] = { ...nextRooms[currentZone], hasCeilingBulb: true, lightBroken: false };
        const inv = [...this.state.inventory] as GameState['inventory'];
        inv[slot.index] = { index: slot.index, kind: 'empty', label: 'Kosong' };
        this.state = { ...this.state, rooms: nextRooms, inventory: inv, activeSlot: 0 };
        syncRoomStatus(this.state, currentZone);
        soundEngine.cleanDone();
        this.syncWorldFromState();
        this.callbacks.onToast({ id: nextUid('t'), text: `Lampu ${nextRooms[currentZone].name} kini menyala terang!`, tone: 'good' });
        this.callbacks.onStateChange(this.state);
        return;
      }

      // 3) Aircond replacement
      if (box.kind === 'aircond' && isRoomId(currentZone)) {
        const nextRooms = { ...this.state.rooms };
        nextRooms[currentZone] = { ...nextRooms[currentZone], hasAircond: true, aircondWorking: true };
        const inv = [...this.state.inventory] as GameState['inventory'];
        inv[slot.index] = { index: slot.index, kind: 'empty', label: 'Kosong' };
        this.state = { ...this.state, rooms: nextRooms, inventory: inv, activeSlot: 0 };
        syncRoomStatus(this.state, currentZone);
        soundEngine.cleanDone();
        this.syncWorldFromState();
        this.callbacks.onToast({ id: nextUid('t'), text: `Aircond ${nextRooms[currentZone].name} aktif!`, tone: 'good' });
        this.callbacks.onStateChange(this.state);
        return;
      }

      // 4) Mirror replacement
      if ((box.kind === 'mirror_replace' || box.kind === 'mirror') && isRoomId(currentZone)) {
        const bath = ROOM_BATHROOMS[currentZone];
        const nextRooms = { ...this.state.rooms };
        nextRooms[currentZone] = { ...nextRooms[currentZone], hasMirror: true, mirrorBroken: false };
        const filteredProps = this.state.props.filter((p) => !(p.roomId === currentZone && p.kind === 'mirror'));
        filteredProps.push({
          id: nextUid('p'),
          kind: 'mirror',
          label: 'Cermin Baharu',
          roomId: currentZone,
          x: bath.x2 - 0.15,
          y: 1.42,
          z: bath.z1 + 1.45,
          rotY: -Math.PI / 2,
          broken: false,
          dirty: false,
          qualityPoints: box.qualityPoints,
          inBathroom: true,
          fixedAnchor: 'mirror',
          movable: false,
          removable: false,
        });
        const inv = [...this.state.inventory] as GameState['inventory'];
        inv[slot.index] = { index: slot.index, kind: 'empty', label: 'Kosong' };
        this.state = { ...this.state, rooms: nextRooms, props: filteredProps, inventory: inv, activeSlot: 0 };
        syncRoomStatus(this.state, currentZone);
        soundEngine.boxPlace();
        this.syncWorldFromState();
        this.callbacks.onToast({ id: nextUid('t'), text: `Cermin ${nextRooms[currentZone].name} diganti baharu!`, tone: 'good' });
        this.callbacks.onStateChange(this.state);
        return;
      }

      // General unboxing: exactly where the ghost was standing.
      const spot = this.placementTargetFor(slot.index);
      if (!spot) return;
      const px = spot.x;
      const pz = spot.z;
      const targetZone = getRoomAt(px, pz);
      const isBathroomItem = box.kind === 'sink' || box.kind === 'toilet' || box.kind === 'shower';
      const newProp: PlacedProp = {
        id: nextUid('p'),
        kind: box.kind,
        label: box.label,
        roomId: targetZone,
        x: spot.x,
        y: spot.y,
        z: spot.z,
        rotX: spot.rotX,
        rotY: spot.rotY,
        rotZ: spot.rotZ,
        broken: false,
        dirty: false,
        qualityPoints: box.qualityPoints,
        bedCapacity: box.bedCapacity,
        bedSizeLabel: box.bedSizeLabel,
        inBathroom: isBathroomItem,
        movable: true,
        removable: true,
      };
      this.heldRot = { x: 0, y: 0, z: 0 };
      const inv = [...this.state.inventory] as GameState['inventory'];
      inv[slot.index] = { index: slot.index, kind: 'empty', label: 'Kosong' };
      this.state = {
        ...this.state,
        props: [...this.state.props, newProp],
        inventory: inv,
        activeSlot: 0,
      };
      if (isRoomId(targetZone)) syncRoomStatus(this.state, targetZone);
      soundEngine.boxPlace();
      this.spawnBurst(px, 0.5, pz, 12);
      this.syncWorldFromState();
      this.callbacks.onToast({ id: nextUid('t'), text: `${box.label} diletakkan!`, tone: 'good' });
      this.callbacks.onStateChange(this.state);
      return;
    }

    // Re-placing a moved furniture prop — same spot the ghost was showing.
    if (slot.kind === 'prop' && slot.propData) {
      const spot = this.placementTargetFor(slot.index);
      if (!spot) return;
      const px = spot.x;
      const pz = spot.z;
      const targetZone = getRoomAt(px, pz);
      const moved: PlacedProp = {
        ...slot.propData,
        roomId: targetZone,
        x: spot.x,
        y: spot.y,
        z: spot.z,
        rotX: spot.rotX,
        rotY: spot.rotY,
        rotZ: spot.rotZ,
      };
      this.heldRot = { x: 0, y: 0, z: 0 };
      const inv = [...this.state.inventory] as GameState['inventory'];
      inv[slot.index] = { index: slot.index, kind: 'empty', label: 'Kosong' };
      this.state = {
        ...this.state,
        props: [...this.state.props, moved],
        inventory: inv,
        activeSlot: 0,
      };
      if (isRoomId(targetZone)) syncRoomStatus(this.state, targetZone);
      soundEngine.boxPlace();
      this.syncWorldFromState();
      this.callbacks.onToast({ id: nextUid('t'), text: `${moved.label} dialihkan.`, tone: 'info' });
      this.callbacks.onStateChange(this.state);
    }
  }

  private executeInstantInteract(prompt: InteractionPrompt): void {
    const activeSlotObj = this.state.inventory[this.state.activeSlot];
    const holdingSomething = activeSlotObj.kind === 'box' || activeSlotObj.kind === 'prop';

    if (prompt.targetType === 'pc') {
      soundEngine.pcChime();
      this.callbacks.onOpenPC();
      return;
    }
    if (prompt.targetType === 'door' && prompt.targetId) {
      const door = this.doors.find((d) => d.def.id === prompt.targetId);
      if (door) {
        door.open = !door.open;
        door.targetAngle = door.open ? door.def.swingDir * (Math.PI / 2 - 0.14) : 0;
        soundEngine.boxPickup();
      }
      return;
    }
    if (prompt.targetType === 'box' && prompt.targetId) {
      this.pickupBoxToInventory(prompt.targetId);
      return;
    }
    if (holdingSomething) {
      this.placeHeldItem(prompt);
      return;
    }
    if (prompt.targetType === 'prop' && prompt.targetId) {
      const prop = this.state.props.find((p) => p.id === prompt.targetId);
      if (prop && prop.broken) {
        if (prop.kind === 'mirror') {
          soundEngine.error();
          this.callbacks.onToast({
            id: nextUid('t'),
            text: 'Cermin pecah tidak boleh dibersihkan sahaja. Beli Cermin Ganti di PC.',
            tone: 'warn',
          });
          return;
        }
        this.pickupPropToInventory(prop.id);
      } else if (prop && prop.movable) {
        this.pickupPropToInventory(prop.id);
      }
    }
  }

  private updatePrompt(): void {
    if (this.screenState !== 'playing') {
      if (this.currentPrompt !== null) {
        this.currentPrompt = null;
        this.currentPromptKey = '';
        this.callbacks.onPromptChange(null);
      }
      return;
    }

    const activeSlot = this.state.inventory[this.state.activeSlot];
    const holdingBoxOrProp = activeSlot.kind === 'box' || activeSlot.kind === 'prop';
    const currentZone = getRoomAt(this.playerX, this.playerZ);

    this.raycaster.setFromCamera(_centerNdc, this.camera);
    this.raycaster.far = 3.8;
    const hits = this.raycaster.intersectObjects(this.interactables, false);

    let next: InteractionPrompt | null = null;

    if (hits.length > 0) {
      const d = hits[0].object.userData as {
        targetType: InteractionPrompt['targetType'];
        targetId?: string;
        roomId?: RoomId;
        label?: string;
        broken?: boolean;
        movable?: boolean;
        removable?: boolean;
        kind?: string;
      };

      if (d.targetType === 'pc') {
        next = { keyLabel: 'E', label: 'Buka PC', sublabel: 'Harga · Gambar · Booking · Beli Barang', targetType: 'pc' };
      } else if (d.targetType === 'trash_bin' && holdingBoxOrProp) {
        next = { keyLabel: 'E', label: `Buang ${activeSlot.label}`, targetType: 'trash_bin' };
      } else if (d.targetType === 'box' && !holdingBoxOrProp) {
        next = { keyLabel: 'E', label: `Angkat ${d.label}`, targetType: 'box', targetId: d.targetId };
      } else if (d.targetType === 'mess' && !holdingBoxOrProp) {
        next = {
          keyLabel: 'Tahan E',
          label: `Bersihkan ${d.label}`,
          sublabel: 'Percuma (RM 0)',
          holdToClean: true,
          targetType: 'mess',
          targetId: d.targetId,
          roomId: d.roomId,
        };
      } else if (d.targetType === 'door') {
        next = { keyLabel: 'E', label: `Buka / Tutup ${d.label}`, targetType: 'door', targetId: d.targetId };
      } else if (d.targetType === 'light_socket' && d.roomId) {
        const r = this.state.rooms[d.roomId];
        if (holdingBoxOrProp && (activeSlot.boxData?.kind === 'lightbulb' || activeSlot.boxData?.kind === 'ceiling_light')) {
          next = { keyLabel: 'E', label: `Pasang ${activeSlot.label}`, targetType: 'light_socket', roomId: d.roomId };
        } else if (!r.hasCeilingBulb || r.lightBroken) {
          next = {
            keyLabel: '!',
            label: !r.hasCeilingBulb ? 'Tiada Mentol' : 'Lampu Rosak',
            sublabel: 'Beli Mentol / Lampu di PC',
            cannotClean: true,
            targetType: 'light_socket',
            roomId: d.roomId,
          };
        }
      } else if (d.targetType === 'aircond_slot' && d.roomId) {
        const r = this.state.rooms[d.roomId];
        if (holdingBoxOrProp && activeSlot.boxData?.kind === 'aircond') {
          next = { keyLabel: 'E', label: `Pasang Aircond Baharu`, targetType: 'aircond_slot', roomId: d.roomId };
        } else if (!r.aircondWorking) {
          next = {
            keyLabel: '!',
            label: 'Aircond Rosak',
            sublabel: 'Beli Aircond di tab Pendingin PC',
            cannotClean: true,
            targetType: 'aircond_slot',
            roomId: d.roomId,
          };
        }
      } else if (d.targetType === 'prop' && !holdingBoxOrProp) {
        if (d.broken && d.kind === 'mirror') {
          next = {
            keyLabel: '!',
            label: 'Cermin Pecah',
            sublabel: 'Perlu ganti guna duit di PC (Cermin Ganti)',
            cannotClean: true,
            targetType: 'prop',
            targetId: d.targetId,
          };
        } else if (d.broken) {
          next = {
            keyLabel: 'E',
            label: `Ambil ${d.label}`,
            sublabel: 'Buang di Tong Sampah (Stor)',
            targetType: 'prop',
            targetId: d.targetId,
            canPickupMove: true,
          };
        } else if (d.movable) {
          next = {
            keyLabel: 'F',
            label: `Alih ${d.label}`,
            targetType: 'prop',
            targetId: d.targetId,
            canPickupMove: true,
          };
        }
      }
    }

    // If holding a box or prop and no special target matched, show placement prompt!
    if (!next && holdingBoxOrProp) {
      let placeLabel = `Letak ${activeSlot.label}`;
      if (activeSlot.boxData?.kind === 'wall_paint' && isRoomId(currentZone)) {
        placeLabel = `Cat Dinding ${this.state.rooms[currentZone].name}`;
      } else if (
        (activeSlot.boxData?.kind === 'lightbulb' || activeSlot.boxData?.kind === 'ceiling_light') &&
        isRoomId(currentZone)
      ) {
        placeLabel = `Pasang Lampu ${this.state.rooms[currentZone].name}`;
      } else if (activeSlot.boxData?.kind === 'aircond' && isRoomId(currentZone)) {
        placeLabel = `Pasang Aircond ${this.state.rooms[currentZone].name}`;
      } else if (activeSlot.boxData?.kind === 'mirror_replace' && isRoomId(currentZone)) {
        placeLabel = `Ganti Cermin ${this.state.rooms[currentZone].name}`;
      }
      next = {
        keyLabel: 'E',
        label: placeLabel,
        sublabel: 'X / Y(R) / Z untuk pusing objek',
        targetType: 'none',
      };
    }

    const key = next ? `${next.keyLabel}|${next.label}|${next.targetId ?? ''}` : '';
    if (key !== this.currentPromptKey) {
      this.currentPromptKey = key;
      this.currentPrompt = next;
      this.callbacks.onPromptChange(next);
    }
  }

  private emitPose(force = false): void {
    const now = performance.now();
    if (!force && now - this.lastPoseEmit < 120) return;
    this.lastPoseEmit = now;
    this.callbacks.onPlayerPose({ x: this.playerX, z: this.playerZ, yaw: this.yaw });
  }

  private bindEvents(): void {
    const dom = this.renderer.domElement;

    const onKeyDown = (e: KeyboardEvent) => {
      if (this.screenState !== 'playing') return;
      const code = e.code;
      if (['ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'Space'].includes(code)) {
        e.preventDefault();
      }
      const wasDown = this.keys.has(code);
      this.keys.add(code);

      if (!wasDown) {
        if (code === 'Digit1') this.selectSlot(0);
        else if (code === 'Digit2') {
          if (this.state.activeSlot === 1) this.toggleFlashlight();
          else {
            this.selectSlot(1);
            this.toggleFlashlight();
          }
        } else if (code === 'Digit3') this.selectSlot(2);
        else if (code === 'Digit4') this.selectSlot(3);
        else if (code === 'KeyE') this.triggerInteractDown();
        else if (code === 'KeyF') this.triggerPickupMove();
        else if (code === 'KeyX') this.triggerRotateAxis('x');
        else if (code === 'KeyY' || code === 'KeyR') this.triggerRotateAxis('y');
        else if (code === 'KeyZ') this.triggerRotateAxis('z');
        else if (code === 'Space' && this.state.activeSlot === 0) this.capturePhoto();
      }
    };

    const onKeyUp = (e: KeyboardEvent) => {
      this.keys.delete(e.code);
      if (e.code === 'KeyE') this.triggerInteractUp();
    };

    const onBlur = () => {
      this.keys.clear();
      this.holdingE = false;
      this.touchMove.x = 0;
      this.touchMove.y = 0;
    };

    const onMouseMove = (e: MouseEvent) => {
      if (this.screenState !== 'playing') return;
      if (document.pointerLockElement === dom) {
        this.triggerLookDelta(e.movementX, e.movementY);
      } else if (this.lookDragActive) {
        const dx = e.clientX - this.lastLookX;
        const dy = e.clientY - this.lastLookY;
        this.lastLookX = e.clientX;
        this.lastLookY = e.clientY;
        this.triggerLookDelta(dx * 1.15, dy * 1.15);
      }
    };

    const onPointerDown = (e: PointerEvent) => {
      if (this.screenState !== 'playing') return;
      if (e.target !== dom) return;
      // Touch drag look (multi-touch friendly — never interferes with left joystick!)
      if (e.pointerType === 'touch') {
        if (this.lookPointerId === null) {
          this.lookPointerId = e.pointerId;
          this.lastLookX = e.clientX;
          this.lastLookY = e.clientY;
        }
        return;
      }
      // Desktop mouse drag fallback + shutter when camera slot active
      this.lookDragActive = true;
      this.lastLookX = e.clientX;
      this.lastLookY = e.clientY;
      // Allow desktop pointer lock smoothly if user clicks canvas directly
      if (document.pointerLockElement !== dom && dom.requestPointerLock) {
        try {
          const promise = dom.requestPointerLock() as unknown as Promise<void> | undefined;
          promise?.catch?.(() => {});
        } catch {
          // Safe fallback to drag-look
        }
      }
    };

    const onPointerMove = (e: PointerEvent) => {
      if (e.pointerType === 'touch' && e.pointerId === this.lookPointerId) {
        const dx = e.clientX - this.lastLookX;
        const dy = e.clientY - this.lastLookY;
        this.lastLookX = e.clientX;
        this.lastLookY = e.clientY;
        this.triggerLookDelta(dx * 1.45, dy * 1.45);
      }
    };

    const onPointerUp = (e: PointerEvent) => {
      if (e.pointerType === 'touch' && e.pointerId === this.lookPointerId) {
        this.lookPointerId = null;
      }
      this.lookDragActive = false;
    };

    window.addEventListener('keydown', onKeyDown);
    window.addEventListener('keyup', onKeyUp);
    window.addEventListener('blur', onBlur);
    document.addEventListener('visibilitychange', onBlur);
    window.addEventListener('mousemove', onMouseMove);
    dom.addEventListener('pointerdown', onPointerDown);
    window.addEventListener('pointermove', onPointerMove);
    window.addEventListener('pointerup', onPointerUp);
    window.addEventListener('pointercancel', onPointerUp);

    this.unbindEvents = () => {
      window.removeEventListener('keydown', onKeyDown);
      window.removeEventListener('keyup', onKeyUp);
      window.removeEventListener('blur', onBlur);
      document.removeEventListener('visibilitychange', onBlur);
      window.removeEventListener('mousemove', onMouseMove);
      dom.removeEventListener('pointerdown', onPointerDown);
      window.removeEventListener('pointermove', onPointerMove);
      window.removeEventListener('pointerup', onPointerUp);
      window.removeEventListener('pointercancel', onPointerUp);
    };
  }

  private unbindEvents: () => void = () => {};

  private handleResize(): void {
    const w = this.container.clientWidth || window.innerWidth;
    const h = this.container.clientHeight || window.innerHeight;
    this.camera.aspect = w / Math.max(1, h);
    this.camera.updateProjectionMatrix();
    this.renderer.setSize(w, h);
    this.renderer.setPixelRatio(
      this.isSoftwareGl ? 1 : Math.min(window.devicePixelRatio || 1, QUALITY_RATIO[this.quality])
    );
  }

  /** Ubah kualiti render semasa bermain (dipanggil dari panel Semakan Prestasi). */
  public setQuality(level: QualityLevel): void {
    this.quality = level;
    saveQuality(level);
    this.renderer.setPixelRatio(
      this.isSoftwareGl ? 1 : Math.min(window.devicePixelRatio || 1, QUALITY_RATIO[level])
    );
    this.renderer.setSize(
      this.container.clientWidth || window.innerWidth,
      this.container.clientHeight || window.innerHeight
    );
    // Kualiti rendah = albedo sahaja: normal + roughness (dua sampel tekstur per piksel)
    // ditanggalkan. Rupa kekal; relief hilang dan GPU lega.
    this.syncPbrDetail();
    this.renderer.render(this.scene, this.camera);
  }

  public getQuality(): QualityLevel {
    return this.quality;
  }

  private afterDraw(cb: () => void): void {
    const gl = this.renderer.getContext() as WebGL2RenderingContext;
    if (!gl || !gl.fenceSync) {
      this.frameId = window.setTimeout(cb, 80);
      return;
    }
    const sync = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0);
    gl.flush();
    // Hard deadline: some software rasterisers (SwiftShader/llvmpipe) never
    // signal the fence, which used to stall the whole render loop after a
    // couple of frames - no animations, no live preview, no QA motion.
    const deadline = performance.now() + 250;
    const poll = () => {
      if (this.disposed) {
        if (sync) {
          try {
            gl.deleteSync(sync);
          } catch {
            /* already gone */
          }
        }
        return;
      }
      let status: number | undefined;
      try {
        status = sync ? (gl.getSyncParameter(sync, gl.SYNC_STATUS) as number) : undefined;
      } catch {
        status = undefined;
      }
      if (status === gl.UNSIGNALED && performance.now() < deadline) {
        this.frameId = window.setTimeout(poll, 6);
      } else {
        if (sync) {
          try {
            gl.deleteSync(sync);
          } catch {
            /* already gone */
          }
        }
        this.frameId = window.setTimeout(cb, 80);
      }
    };
    this.frameId = window.setTimeout(poll, 6);
  }

  private updateSimulation(dt: number): void {
    this.simFrames += 1;
    // Animate hinged doors smoothly
    for (const d of this.doors) {
      d.currentAngle = THREE.MathUtils.damp(d.currentAngle, d.targetAngle, 7.5, dt);
      d.pivot.rotation.y = d.currentAngle;
    }

    this.updateNpc(dt);
    this.updatePlacementGhostTransform();

    // Update particle pool
    let pDirty = false;
    for (let i = 0; i < this.particleData.length; i++) {
      const p = this.particleData[i];
      if (!p.active) continue;
      pDirty = true;
      p.life += dt;
      if (p.life >= p.maxLife) {
        p.active = false;
        this._dummy.position.set(0, -10, 0);
        this._dummy.scale.setScalar(0.001);
        this._dummy.updateMatrix();
        this.particleMesh.setMatrixAt(i, this._dummy.matrix);
      } else {
        p.vy -= 5.8 * dt;
        p.x += p.vx * dt;
        p.y += p.vy * dt;
        p.z += p.vz * dt;
        const s = 1 - p.life / p.maxLife;
        this._dummy.position.set(p.x, p.y, p.z);
        this._dummy.scale.setScalar(s);
        this._dummy.rotation.set(p.life * 6, p.life * 4, 0);
        this._dummy.updateMatrix();
        this.particleMesh.setMatrixAt(i, this._dummy.matrix);
      }
    }
    if (pDirty) {
      this.particleMesh.instanceMatrix.needsUpdate = true;
    }

    // Live world camera flyover for Title screen
    if (this.screenState === 'title') {
      this.titleTime += dt;
      const t = this.titleTime * 0.22;
      const camX = -5.6 + Math.sin(t) * 1.4;
      const camZ = 5.4 + Math.cos(t * 0.8) * 1.1;
      const camY = 2.05 + Math.sin(t * 0.6) * 0.12;
      this.camera.position.set(camX, camY, camZ);
      this.camera.lookAt(-6.2 + Math.sin(t * 0.5) * 1.8, 1.25, -1.2);
      return;
    }

    if (this.paused) return;

    // Movement input (WASD + Arrows + left touch joystick)
    let moveF = 0;
    let moveR = 0;
    if (this.keys.has('KeyW') || this.keys.has('ArrowUp')) moveF += 1;
    if (this.keys.has('KeyS') || this.keys.has('ArrowDown')) moveF -= 1;
    if (this.keys.has('KeyD') || this.keys.has('ArrowRight')) moveR += 1;
    if (this.keys.has('KeyA') || this.keys.has('ArrowLeft')) moveR -= 1;

    moveF += this.touchMove.y;
    moveR += this.touchMove.x;

    const len = Math.hypot(moveF, moveR);
    if (len > 1) {
      moveF /= len;
      moveR /= len;
    }

    if (len > 0.04) {
      _forward.set(-Math.sin(this.yaw), 0, -Math.cos(this.yaw)).normalize();
      _right.crossVectors(_forward, _up).normalize();
      const dx = (_forward.x * moveF + _right.x * moveR) * WALK_SPEED * dt;
      const dz = (_forward.z * moveF + _right.z * moveR) * WALK_SPEED * dt;
      const resolved = resolvePlayerCollision(this.playerX + dx, this.playerZ + dz, 0.34, this.dynamicObstacles);
      const stepDist = Math.hypot(resolved.x - this.playerX, resolved.z - this.playerZ);
      this.playerX = resolved.x;
      this.playerZ = resolved.z;
      this.walkDistance += stepDist;
      if (this.walkDistance - this.lastFootstepDist > 1.35) {
        this.lastFootstepDist = this.walkDistance;
        const z = getRoomAt(this.playerX, this.playerZ);
        soundEngine.footstep(z === 'lobi' || z === 'laluan_atas' || z === 'laluan_bawah');
      }
    }

    const bobY = len > 0.05 ? Math.sin(this.walkDistance * 3.4) * 0.032 : 0;
    if (this.qaConfig.enabled && this.qaConfig.target) {
      this.applyQACamera();
    } else {
      this.camera.position.set(this.playerX, EYE_HEIGHT + bobY, this.playerZ);
      this.camera.rotation.set(this.pitch, this.yaw, 0, 'YXZ');
    }

    // Raycast interaction prompt (throttled ~15Hz for efficiency)
    const now = performance.now();
    if (now - this.lastPromptCheck > 65) {
      this.lastPromptCheck = now;
      this.updatePrompt();
    }

    // Hold-E cleaning progress (section 9.3: RM 0, smooth progress ring!)
    if (this.holdingE && this.currentPrompt?.holdToClean && this.currentPrompt.targetId) {
      const spot: MessSpot | undefined = this.state.messSpots.find((m) => m.id === this.currentPrompt?.targetId);
      if (spot) {
        this.cleanProgress += dt / spot.cleanDuration;
        if (now - this.lastScrubTime > 240) {
          this.lastScrubTime = now;
          soundEngine.cleanScrub();
        }
        if (this.cleanProgress >= 1) {
          this.cleanProgress = 0;
          this.holdingE = false;
          const res = cleanMessSpot(this.state, spot.id);
          soundEngine.cleanDone();
          this.spawnBurst(spot.x, 0.25, spot.z, 12);
          this.syncWorldFromState();
          this.callbacks.onCleanProgress(0);
          this.callbacks.onToast({
            id: nextUid('t'),
            text: `${spot.label} selesai dibersihkan! (RM 0)`,
            tone: 'good',
          });
          if (res.roomId) {
            this.state = { ...this.state };
          }
          this.callbacks.onStateChange(this.state);
        } else {
          this.callbacks.onCleanProgress(Math.min(1, this.cleanProgress));
        }
      }
    }

    // Advance active guest stay timers & automatic check-outs
    this.simTimerAccum += dt;
    if (this.simTimerAccum >= 1.0) {
      const elapsed = this.simTimerAccum;
      this.simTimerAccum = 0;
      let changed = false;
      ROOM_IDS.forEach((rid) => {
        const room = this.state.rooms[rid];
        if (!room.currentGuestId) return;
        const bk = this.state.bookings.find((b) => b.id === room.currentGuestId);
        if (!bk || bk.remainingSeconds === undefined) return;
        bk.remainingSeconds -= elapsed;
        if (bk.remainingSeconds <= 0) {
          const out = performCheckOut(this.state, rid);
          soundEngine.bell();
          this.callbacks.onToast({
            id: nextUid('t'),
            text: out.message,
            tone: 'info',
          });
          this.syncWorldFromState();
          changed = true;
        }
      });

      this.bookingTimerAccum += elapsed;
      if (this.bookingTimerAccum >= 18) {
        this.bookingTimerAccum = 0;
        const spawned = maybeSpawnBooking(this.state);
        if (spawned) {
          soundEngine.bell();
          this.callbacks.onToast({
            id: nextUid('t'),
            text: `Tempahan baharu: ${spawned.guestName} untuk ${this.state.rooms[spawned.roomId].name}`,
            tone: 'info',
          });
          changed = true;
        }
      }

      if (changed) {
        this.state = { ...this.state };
        this.callbacks.onStateChange(this.state);
      }
    }

    this.emitPose(false);
  }

  /** Instantiate the skinned Myth NPC + its animation mixer. */
  /**
   * One stay, start to finish. Every leg runs on free floor:
   *  - the reception desk body is x -9..-5 / z -0.31..0.51, so the guest steps
   *    out to its right end (x -4.85) before turning down the hallway;
   *  - the hallway spine is z -4.8 (the `laluan_atas` band is z -6..-3.6);
   *  - the room leg is built from the room's own DOOR (x + swingDir), so each
   *    room gets its own approach, threshold and inside point.
   */
  /** A* the free space and hand the result over as walking waypoints. */
  private navTo(from: [number, number], to: [number, number]): NpcWaypoint[] {
    const raw = findGuestPath(from, to);
    if (!raw || raw.length < 2) return [{ x: to[0], z: to[1] }];
    const pts = simplifyPath(raw);
    return pts.slice(1).map(([x, z]) => ({ x, z }));
  }

  private guestIdlePoint(roomId: string): [number, number] {
    const z = ROOM_ZONES[roomId as keyof typeof ROOM_ZONES];
    const short = roomId === 'bilik_5' || roomId === 'bilik_6';
    return [z.x1 + 2.6, z.z1 + (short ? 2.4 : 4.2)];
  }

  private buildJourney(roomIndex: number): NpcWaypoint[] {
    const roomId = this.NPC_ROOM_IDS[roomIndex % this.NPC_ROOM_IDS.length];
    const door = DOORS.find((d) => d.roomId === roomId)
      ?? DOORS.find((d) => d.id === 'door_bilik_1')!;
    // interior side of the door: swingDir +1 => room is -Z, -1 => room is +Z
    const dir = door.swingDir > 0 ? -1 : 1;
    // Arm's length, not 0.85 m: the guest's two-bone arm only spans ~0.52 m in
    // world units, so 0.85 m left the hand ~13 cm short of the handle.
    // Arm's length from the leaf, measured along the door's own normal
    // ('h' doors sit on a fixed z, 'v' doors on a fixed x).
    const approachZ = door.z - dir * 0.4;
    const insideZ = door.z + dir * 0.4;
    const vertical = door.orientation === 'v';
    const approach: [number, number] = vertical
      ? [door.x - dir * 0.4, door.z]
      : [door.x, approachZ];
    const inside: [number, number] = vertical
      ? [door.x + dir * 0.4, door.z]
      : [door.x, insideZ];
    const cross: [number, number] = vertical
      ? [door.x + dir * 0.12, door.z]
      : [door.x, door.z + dir * 0.12];
    const counter: [number, number] = [-6.25, 1.05];
    const idle = this.guestIdlePoint(roomId);

    const thresholdDot: NpcWaypoint[] = [
      { x: approach[0], z: approach[1], door: door.id, doorAction: 'open', pause: 1.4, clip: 'idle' },
      { x: cross[0], z: cross[1] },
      { x: inside[0], z: inside[1], door: door.id, doorAction: 'close', pause: 1.2, clip: 'idle' },
    ];

    return [
      // arriving from the street
      { x: -7.2, z: 14.2 },
      ...this.navTo([-7.2, 14.2], [-7.2, 11.0]),
      { x: -7.2, z: 11.0, door: 'door_entrance', doorAction: 'close', pause: 0.9, clip: 'idle' },
      ...this.navTo([-7.2, 11.0], counter),
      // reception: stand square on the customer side of the desk
      { x: counter[0], z: counter[1], pause: 3.2, clip: 'idle', face: Math.PI },
      { x: counter[0], z: counter[1], pause: 5.0, clip: 'idle', face: Math.PI },
      { x: counter[0], z: counter[1], pause: 3.4, clip: 'idle', face: Math.PI },
      // walk to the room, on a route that clears the desk / sofa / plants
      ...this.navTo(counter, approach),
      ...thresholdDot,
      ...this.navTo(inside, idle),
      { x: idle[0], z: idle[1], pause: 6.0, clip: 'idle' },
      // and back out
      ...this.navTo(idle, inside),
      { x: inside[0], z: inside[1], door: door.id, doorAction: 'open', pause: 1.4, clip: 'idle' },
      { x: cross[0], z: cross[1] },
      { x: approach[0], z: approach[1], door: door.id, doorAction: 'close', pause: 1.1, clip: 'idle' },
      ...this.navTo(approach, [-6.6, 5.0]),
      ...this.navTo([-6.6, 5.0], [-7.2, 11.0]),
      { x: -7.2, z: 11.0, door: 'door_entrance', doorAction: 'open', pause: 1.0, clip: 'idle' },
      { x: -7.2, z: 14.0, door: 'door_entrance', doorAction: 'close', pause: 2.4, clip: 'idle' },
    ];
  }

  /** Builds the walking guest. Called once at start-up and per stay change. */
  private equipGuest(index = this.guestCursor): void {
    this.guestCursor = index % GUEST_LOOKS.length;
    const look = GUEST_LOOKS[this.guestCursor];
    while (this.npcGroup.children.length > 0) this.npcGroup.remove(this.npcGroup.children[0]);
    this.procGuest?.dispose();
    const guest = new ProceduralGuest(look);
    guest.root.traverse((obj) => {
      const mesh = obj as THREE.Mesh;
      if (mesh.isMesh) {
        mesh.castShadow = true;
        mesh.receiveShadow = true;
      }
    });
    this.procGuest = guest;
    this.npcGroup.add(guest.root);
    this.npcReady = true;
    this.npcClipName = 'walk';
    this.npcWantClip = 'walk';
    this.npcLastX = this.npcGroup.position.x;
    this.npcLastZ = this.npcGroup.position.z;
  }

  /** Next guest walks in on the following stay. */
  private nextGuest(): void {
    this.equipGuest(this.guestCursor + 1);
    // next stay goes to the next room, on that room's own route
    this.npcRoomIdx = (this.npcRoomIdx + 1) % this.NPC_ROOM_IDS.length;
    this.npcPath = this.buildJourney(this.npcRoomIdx);
    this.npcPathIndex = 0;
    this.npcPauseTimer = 0;
    this.npcPauseClip = '';
  }

  /** One place that advances guest animation, whatever drives it. */
  private advanceNpcAnimation(dt: number): void {
    const guest = this.procGuest;
    if (guest) {
      const dx = this.npcGroup.position.x - this.npcLastX;
      const dz = this.npcGroup.position.z - this.npcLastZ;
      const moved = Math.hypot(dx, dz);
      this.npcLastX = this.npcGroup.position.x;
      this.npcLastZ = this.npcGroup.position.z;
      guest.move = moved;
      guest.turn = this.npcTurnAmount;
      guest.update(dt, moved / Math.max(dt, 1e-4));
      this.npcWalked += moved;
      return;
    }
    this.npcMixer?.update(dt);
  }

  private playNpcClip(name: string, fade = 0.22): void {
    if (!this.npcReady) return;
    // The guest rigs ship Idle + Walk only: greet/enter poses reuse those
    // clips instead of freezing the walker mid-stride.
    const resolved = this.npcActions.has(name)
      ? name
      : this.npcActions.has('idle')
        ? 'idle'
        : [...this.npcActions.keys()][0];
    this.npcWantClip = name;
    if (this.npcClipName === resolved) return;
    const next = this.npcActions.get(resolved);
    if (!next) return;
    const prev = this.npcActions.get(this.npcClipName);
    next.reset();
    next.enabled = true;
    next.setEffectiveTimeScale(1);
    next.setEffectiveWeight(1);
    next.play();
    if (prev && prev !== next && fade > 0) next.crossFadeFrom(prev, fade, true);
    else prev?.stop();
    this.npcClipName = resolved;
  }

  /** Waypoint walker: walk -> pause/greet -> push through the door -> rest inside. */
  /** Drive a hinged door from the guest journey (same motion the player gets). */
  private setGuestDoor(id: string, open: boolean): void {
    const door = this.doors.find((d) => d.def.id === id);
    if (!door) return;
    if (door.open === open) return;
    door.open = open;
    door.targetAngle = open ? door.def.swingDir * (Math.PI / 2 - 0.14) : 0;
    soundEngine.boxPickup();
  }

  private updateNpc(dt: number): void {
    this.npcUpdateCalls += 1;
    if (!this.npcReady) return;
    try {
      this.updateNpcInner(dt);
    } catch (err) {
      this.npcLastError = String(err);
    }
    this.npcMixerTime += dt;
  }

  /**
   * Hand on the door handle. `ProceduralGuest` already has the two-bone arm IK
   * (`reach` + `target`), but nothing ever fed it, so the hand hung at the side
   * while the leaf swung by itself. Here the handle's world position is read
   * every frame while the guest is at a door, so the hand rides the handle as
   * the door opens and lets go when he steps away.
   */
  private updateGuestReach(dt: number): void {
    const guest = this.procGuest;
    if (!guest) return;
    const wp = this.npcPath[this.npcPathIndex];
    let want = 0;
    if (wp?.door) {
      const dr = this.doors.find((d) => d.def.id === wp.door);
      if (dr) {
        const gx = this.npcGroup.position.x;
        const gz = this.npcGroup.position.z;
        const dist = Math.hypot(gx - dr.def.x, gz - dr.def.z);
        dr.handle.getWorldPosition(_reachHandle);
        // Shoulder of the walking guest: ~1.30 m up, 0.11 m in front of the body.
        const fx = Math.sin(this.npcYaw) * 0.11;
        const fz = Math.cos(this.npcYaw) * 0.11;
        _reachShoulder.set(gx + fx, 1.3, gz + fz);
        const gap = _reachShoulder.distanceTo(_reachHandle);
        const armSpan = 0.52; // (ARM1 + ARM2) * guest scale
        // Reach only as far as the arm actually goes: the hand grabs while the
        // handle is within span and slides off as the leaf swings it away.
        const spanFactor = Math.min(1, Math.max(0, (armSpan + 0.04 - gap) / 0.12));
        const nearFactor = Math.min(1, Math.max(0, (1.5 - dist) / 0.45));
        want = spanFactor * nearFactor;
        if (want > 0.01) {
          guest.target.copy(_reachHandle);
          const local = new THREE.Vector3();
          this.npcGroup.worldToLocal(local.copy(_reachHandle));
          guest.reachArm = local.x >= 0 ? 1 : 0;
        }
      }
    }
    const k = Math.min(1, dt * 7);
    guest.reach += (want - guest.reach) * k;
    if (guest.reach < 0.002) guest.reach = 0;
  }

  private updateNpcInner(dt: number): void {
    if (!this.npcReady) return;
    this.updateGuestReach(dt);
    this.npcTurnAmount = 0;

    const qaPatrol = this.qaConfig.enabled && this.qaConfig.npcMode === 'patrol';
    const qaShowcase = this.qaConfig.enabled && this.qaConfig.target === 'guest_npc' && !qaPatrol;
    if (this.qaConfig.enabled && this.qaConfig.target === 'guest_npc') {
      // keep the inspection dummy out of the NPC beauty shots
      this.humanDummyGroup.visible = false;
    }
    if (qaPatrol && this.qaConfig.npcWarp !== null && !this.npcWarpDone) {
      const index = Math.max(0, Math.min(this.npcPath.length - 1, this.qaConfig.npcWarp));
      const wp = this.npcPath[index];
      this.npcGroup.position.set(wp.x, 0, wp.z);
      if (wp.face !== undefined) {
        this.npcYaw = wp.face;
        this.npcGroup.rotation.y = wp.face;
      }
      this.npcPathIndex = (index + 1) % this.npcPath.length;
      this.npcPauseTimer = 0;
      this.npcPauseClip = '';
      this.npcWarpDone = true;
    }
    if (qaShowcase) {
      this.npcGroup.position.set(-3.55, 0, 2.05);
      this.npcYaw = 0;
      this.npcGroup.rotation.y = 0;
      const forced = this.qaConfig.npcClip;
      this.playNpcClip(forced && this.npcActions.has(forced) ? forced : 'idle', 0);
      this.advanceNpcAnimation(dt);
      return;
    }

    const speed = 0.62;
    if (this.npcPauseTimer > 0) {
      this.npcPauseTimer -= dt;
      const holdFace = this.npcPath[this.npcPathIndex]?.face;
      if (holdFace !== undefined) {
        let turn = holdFace - this.npcYaw;
        while (turn > Math.PI) turn -= Math.PI * 2;
        while (turn < -Math.PI) turn += Math.PI * 2;
        this.npcYaw += turn * Math.min(1, dt * 6);
        this.npcGroup.rotation.y = this.npcYaw;
      }
      if (this.npcPauseClip) this.playNpcClip(this.npcPauseClip);
      if (this.npcPauseTimer <= 0) {
        this.npcPauseClip = '';
        this.npcPathIndex = (this.npcPathIndex + 1) % this.npcPath.length;
        if (this.npcPathIndex === 0 && !this.qaConfig.enabled) this.nextGuest();
        this.playNpcClip('walk');
      }
      this.advanceNpcAnimation(dt);
      return;
    }

    const target = this.npcPath[this.npcPathIndex];
    const dx = target.x - this.npcGroup.position.x;
    const dz = target.z - this.npcGroup.position.z;
    const dist = Math.hypot(dx, dz);
    const step = speed * dt;
    // Swing the door open as the guest reaches for the handle, not on the frame
    // they finally stand on.
    if (target.door && target.doorAction === 'open' && dist <= Math.max(step, 1.45)) {
      this.setGuestDoor(target.door, true);
    }
    // Threshold gate: a guest must not walk through a moving/closed leaf. If the
    // door is not open far enough, ask for it and wait like a real person.
    if (target.door) {
      const gate = this.doors.find((d) => d.def.id === target.door);
      if (gate) {
        const wantsOpen = target.doorAction !== 'close';
        const openEnough = Math.abs(gate.currentAngle) > 1.05;
        if (wantsOpen && dist < 0.9 && !openEnough) {
          this.setGuestDoor(target.door, true);
          this.npcTurnAmount = 0;
          this.advanceNpcAnimation(dt);
          return;
        }
        if (!wantsOpen && dist < 0.9 && Math.abs(gate.currentAngle) > 0.05) {
          // still swinging shut - stand still until it is clear
          this.setGuestDoor(target.door, false);
          this.advanceNpcAnimation(dt);
          return;
        }
      }
    }
    if (dist <= Math.max(step, 0.06)) {
      this.npcGroup.position.x = target.x;
      this.npcGroup.position.z = target.z;
      if (target.door && target.doorAction) {
        this.setGuestDoor(target.door, target.doorAction === 'open');
      }
      if (target.pause && target.pause > 0) {
        this.npcPauseTimer = target.pause;
        this.npcPauseClip = target.clip || 'idle';
        if (this.npcPauseClip) this.playNpcClip(this.npcPauseClip);
      } else {
        this.npcPathIndex = (this.npcPathIndex + 1) % this.npcPath.length;
      }
      this.advanceNpcAnimation(dt);
      return;
    }

    const proposedX = this.npcGroup.position.x + (dx / dist) * step;
    const proposedZ = this.npcGroup.position.z + (dz / dist) * step;
    const safe = resolvePlayerCollision(proposedX, proposedZ, GUEST_RADIUS, this.dynamicObstacles);
    const moved = Math.hypot(safe.x - this.npcGroup.position.x, safe.z - this.npcGroup.position.z);
    if (moved < 1e-4) {
      // wedged: skip this waypoint, never grind into the furniture
      this.npcPathIndex = (this.npcPathIndex + 1) % this.npcPath.length;
      this.advanceNpcAnimation(dt);
      return;
    }
    this.npcGroup.position.x = safe.x;
    this.npcGroup.position.z = safe.z;
    this.npcWalked += moved;
    const wantYaw = Math.atan2(dx, dz);
    let delta = wantYaw - this.npcYaw;
    while (delta > Math.PI) delta -= Math.PI * 2;
    while (delta < -Math.PI) delta += Math.PI * 2;
    const applied = delta * Math.min(1, dt * 9);
    this.npcYaw += applied;
    this.npcTurnAmount = applied;
    this.npcGroup.rotation.y = this.npcYaw;
    this.playNpcClip(target.clip === 'enter' ? 'enter' : 'walk');
    this.advanceNpcAnimation(dt);
  }

  private resolveQATargetObject(targetId: QATargetId): THREE.Object3D | null {
    switch (targetId) {
      case 'human_character':
        return this.humanDummyGroup;
      case 'guest_npc':
        return this.npcGroup;
      case 'sofa':
        return this.lobbySofaGroup;
      case 'counter_pc':
        return this.counterPcGroup;
      case 'aircond':
        return this.roomAircondGroup.values().next().value ?? null;
      case 'shower': {
        let found: THREE.Object3D | null = null;
        this.scene.traverse((obj) => {
          if (found) return;
          if (obj.userData?.kind === 'shower' || obj.name === 'shower') {
            found = obj;
          }
        });
        if (found) return found;
        // Fallback: locate Room 1 bathroom center from ROOM_BATHROOMS
        const bath = Object.values(ROOM_BATHROOMS).find((b) => b.roomId === 'bilik_1');
        if (bath) {
          const anchor = new THREE.Object3D();
          anchor.position.set(bath.x1 + 0.55, 0.0, bath.z1 + 0.55);
          return anchor;
        }
        return null;
      }
      default:
        return null;
    }
  }

  private applyQACamera(): boolean {
    if (!this.qaConfig.enabled || !this.qaConfig.target) return false;
    const targetId = this.qaConfig.target as QATargetId;
    const spec = QA_TARGETS[targetId];
    if (!spec) return false;
    const obj = this.resolveQATargetObject(targetId);
    if (!obj) return false;

    const viewSpec = spec.views[this.qaConfig.view] ?? spec.views.medium;
    const worldPos = new THREE.Vector3();
    obj.updateWorldMatrix(true, false);
    obj.getWorldPosition(worldPos);

    const camPos = new THREE.Vector3(
      worldPos.x + viewSpec.offset[0],
      worldPos.y + viewSpec.offset[1],
      worldPos.z + viewSpec.offset[2]
    );
    const lookAt = new THREE.Vector3(
      worldPos.x + viewSpec.lookAtOffset[0],
      worldPos.y + viewSpec.lookAtOffset[1],
      worldPos.z + viewSpec.lookAtOffset[2]
    );

    if (viewSpec.fov && this.camera.fov !== viewSpec.fov) {
      this.camera.fov = viewSpec.fov;
      this.camera.updateProjectionMatrix();
    }
    this.camera.position.copy(camPos);
    this.camera.lookAt(lookAt);

    this.qaTargetWorldPos = [
      Number(worldPos.x.toFixed(3)),
      Number(worldPos.y.toFixed(3)),
      Number(worldPos.z.toFixed(3)),
    ];
    this.qaLastCameraPos = [
      Number(camPos.x.toFixed(3)),
      Number(camPos.y.toFixed(3)),
      Number(camPos.z.toFixed(3)),
    ];
    this.qaLastCameraLookAt = [
      Number(lookAt.x.toFixed(3)),
      Number(lookAt.y.toFixed(3)),
      Number(lookAt.z.toFixed(3)),
    ];
    return true;
  }

  private publishQAState(): void {
    if (typeof window === 'undefined' || !this.qaConfig.enabled) return;
    const requestedTarget = this.qaConfig.target;
    const targetId = requestedTarget as QATargetId | null;
    const spec = targetId ? QA_TARGETS[targetId] : undefined;
    const obj = targetId && spec ? this.resolveQATargetObject(targetId) : null;
    const requiredGlb = spec?.requiredGlb;
    const requiredGlbLoaded = requiredGlb ? this.glbTemplates.has(requiredGlb) : true;
    const allGlbsDone = this.qaGlbLoaded + this.qaGlbFailed.length >= this.qaGlbTotal;
    const targetFailed = requiredGlb ? this.qaGlbFailed.includes(requiredGlb) : false;
    const targetFound = Boolean(obj);
    const targetApplied = Boolean(
      this.qaLastCameraPos &&
        this.qaLastCameraLookAt &&
        (targetId !== 'human_character' || this.humanDummyGroup.userData.glbApplied)
    );

    let status: QAStatusSnapshot['status'] = 'loading';
    let error: string | null = null;
    if (requestedTarget && !spec) {
      status = 'failed';
      error = `Unknown QA target: ${requestedTarget}`;
    } else if (targetFailed) {
      status = 'failed';
      error = `Required GLB failed to load: ${requiredGlb}`;
    } else if (allGlbsDone && !targetFound) {
      status = 'failed';
      error = `Target object not found in scene: ${requestedTarget}`;
    } else if (requiredGlbLoaded && targetFound && targetApplied && this.qaFirstFrameRendered && allGlbsDone) {
      status = 'passed';
    }

    window.__HOTEL3D_QA__ = {
      initialized: true,
      webglReady: Boolean(this.renderer?.getContext()),
      enabled: true,
      requestedTarget,
      target: spec ? spec.id : null,
      view: this.qaConfig.view,
      targetFound,
      targetApplied,
      targetWorldPos: this.qaTargetWorldPos,
      cameraPos: this.qaLastCameraPos,
      cameraLookAt: this.qaLastCameraLookAt,
      glbTotal: this.qaGlbTotal,
      glbLoaded: this.qaGlbLoaded,
      glbFailed: [...this.qaGlbFailed],
      npc: {
        present: this.npcReady,
        clip: this.npcClipName,
        clipTime: this.npcActions.get(this.npcClipName)?.time ?? 0,
        clipNames: [...this.npcActions.keys()],
        bonePos: this.npcHandBone
          ? (this.npcHandBone.getWorldPosition(new THREE.Vector3()).toArray() as [number, number, number])
          : null,
        boneLocal: this.npcHandBone
          ? (this.npcGroup
              .worldToLocal(this.npcHandBone.getWorldPosition(new THREE.Vector3()))
              .toArray() as [number, number, number])
          : null,
        boneCount: this.npcBoneCount,
        triangles: this.npcTriangles,
        position: [this.npcGroup.position.x, this.npcGroup.position.y, this.npcGroup.position.z],
        walked: Number(this.npcWalked.toFixed(2)),
        debug: {
          simFrames: this.simFrames,
          npcUpdateCalls: this.npcUpdateCalls,
          mixerTime: Number(this.npcMixerTime.toFixed(3)),
          showcase: this.qaConfig.enabled && this.qaConfig.target === 'guest_npc',
          forcedClip: this.qaConfig.npcClip,
          lastError: this.npcLastError,
        },
      },
      firstFrameRendered: this.qaFirstFrameRendered,
      ready: status === 'passed' || status === 'failed',
      status,
      error,
      errors: [...this.qaErrors],
      renderInfo: this.renderer?.info
        ? {
            calls: this.renderer.info.render.calls,
            triangles: this.renderer.info.render.triangles,
            geometries: this.renderer.info.memory.geometries,
            textures: this.renderer.info.memory.textures,
          }
        : null,
    };
  }

  private tick = (): void => {
    if (this.disposed) return;

    if (this.isSoftwareGl) {
      const now = performance.now();
      const dt = Math.min(0.05, Math.max(0.001, (now - this.lastTime) / 1000));
      this.lastTime = now;
      const perfStart = perfMonitor.beginFrame();
      this.updateSimulation(dt);
      const perfSimEnd = performance.now();
      this.renderer.render(this.scene, this.camera);
      perfMonitor.record(perfStart, perfSimEnd, performance.now());
      if (this.qaConfig.enabled) {
        this.qaFirstFrameRendered = true;
        this.publishQAState();
      }
      this.afterDraw(this.tick);
      return;
    }

    this.frameId = requestAnimationFrame(this.tick);
    const now = performance.now();
    // Section 10: Cap frame rate at 60 FPS for steady mobile thermals & smoothness
    if (now - this.lastRenderTime < TARGET_FRAME_MS - 0.5) return;
    this.lastRenderTime = now;

    const dt = Math.min(0.05, Math.max(0.001, (now - this.lastTime) / 1000));
    this.lastTime = now;

    const perfStart = perfMonitor.beginFrame();
    this.updateSimulation(dt);
    const perfSimEnd = performance.now();
    this.renderer.render(this.scene, this.camera);
    perfMonitor.record(perfStart, perfSimEnd, performance.now());
    if (this.qaConfig.enabled) {
      this.qaFirstFrameRendered = true;
      this.publishQAState();
    }
  };

  public dispose(): void {
    this.disposed = true;
    cancelAnimationFrame(this.frameId);
    window.clearTimeout(this.frameId);
    this.unbindEvents();
    this.resizeObserver.disconnect();
    this.vignetteEl?.remove();
    this.vignetteEl = null;
    this.tex.dispose();
    this.pbr.dispose();
    perfMonitor.detach();
    this.envRT?.dispose();
    this.renderer.dispose();
    if (this.renderer.domElement.parentNode === this.container) {
      this.container.removeChild(this.renderer.domElement);
    }
  }
}
