export type QATargetId = 'human_character' | 'guest_npc' | 'sofa' | 'counter_pc' | 'shower' | 'aircond';
export type QAViewId = 'wide' | 'medium' | 'close' | 'gameplay';

export interface QACameraView {
  /** Offset from the target object's world position */
  offset: [number, number, number];
  /** Offset from the target object's world position that the camera looks at */
  lookAtOffset: [number, number, number];
  /** Camera field of view (degrees) */
  fov?: number;
}

export interface QATargetSpec {
  id: QATargetId;
  label: string;
  requiredGlb: string;
  supportedViews: QAViewId[];
  views: Record<QAViewId, QACameraView>;
}

/**
 * Centralized deterministic Visual QA target registry.
 * Camera offsets are applied relative to the ACTUAL runtime object world position
 * resolved inside HotelEngine (no hardcoded fake coordinates).
 */
export const QA_TARGETS: Record<QATargetId, QATargetSpec> = {
  human_character: {
    id: 'human_character',
    label: 'Receptionist Inspection Dummy (beside reception counter)',
    requiredGlb: 'human_character',
    supportedViews: ['wide', 'medium', 'close', 'gameplay'],
    views: {
      // Wide: shows human standing beside the actual reception counter
      wide: { offset: [-0.4, 1.55, 3.8], lookAtOffset: [-1.15, 1.0, 0.0], fov: 55 },
      // Medium: complete full-body view head-to-toe
      medium: { offset: [0.0, 1.15, 2.55], lookAtOffset: [0.0, 0.9, 0.0], fov: 48 },
      // Close: detailed close-up of the actual face & shoulders
      close: { offset: [0.0, 1.62, 0.78], lookAtOffset: [0.0, 1.58, 0.0], fov: 38 },
      // Gameplay: normal player eye height approaching counter
      gameplay: { offset: [1.4, 1.62, 3.0], lookAtOffset: [-0.2, 1.1, 0.0], fov: 65 },
    },
  },
  guest_npc: {
    id: 'guest_npc',
    label: 'Hotel guest — the user\'s rigged walk-in characters',
    requiredGlb: 'guest_tourist',
    supportedViews: ['wide', 'medium', 'close', 'gameplay'],
    views: {
      // Wide: whole creature with the lobby behind it
      wide: { offset: [0.0, 1.55, 3.60], lookAtOffset: [0.0, 0.92, 0.0], fov: 55 },
      // Medium: full body head-to-toe
      medium: { offset: [0.0, 1.10, 2.60], lookAtOffset: [0.0, 0.92, 0.0], fov: 48 },
      // Close: head / eyes / horns detail
      close: { offset: [0.0, 1.58, 1.05], lookAtOffset: [0.0, 1.52, 0.0], fov: 40 },
      // Gameplay: player eye height walking up to the NPC
      gameplay: { offset: [1.45, 1.62, 2.60], lookAtOffset: [0.0, 1.05, 0.0], fov: 65 },
    },
  },
  sofa: {
    id: 'sofa',
    label: 'Lobby Sofa',
    requiredGlb: 'sofa',
    supportedViews: ['wide', 'medium', 'close', 'gameplay'],
    views: {
      wide: { offset: [2.8, 1.75, 2.8], lookAtOffset: [0.0, 0.45, 0.0], fov: 55 },
      medium: { offset: [1.4, 1.1, 2.1], lookAtOffset: [0.0, 0.42, 0.0], fov: 48 },
      close: { offset: [0.6, 0.75, 1.25], lookAtOffset: [0.0, 0.42, 0.0], fov: 42 },
      gameplay: { offset: [2.2, 1.62, 2.2], lookAtOffset: [0.0, 0.45, 0.0], fov: 65 },
    },
  },
  counter_pc: {
    id: 'counter_pc',
    label: 'Reception Counter PC',
    requiredGlb: 'counter_pc',
    supportedViews: ['wide', 'medium', 'close', 'gameplay'],
    views: {
      wide: { offset: [0.0, 0.9, -2.4], lookAtOffset: [0.0, 0.25, 0.0], fov: 52 },
      medium: { offset: [0.0, 0.52, -1.2], lookAtOffset: [0.0, 0.28, 0.0], fov: 45 },
      close: { offset: [0.0, 0.38, -0.7], lookAtOffset: [0.0, 0.3, 0.0], fov: 40 },
      gameplay: { offset: [0.0, 0.6, -1.55], lookAtOffset: [0.0, 0.25, 0.0], fov: 60 },
    },
  },
  shower: {
    id: 'shower',
    label: 'Room 1 Bathroom Shower',
    requiredGlb: 'shower',
    supportedViews: ['wide', 'medium', 'close', 'gameplay'],
    views: {
      wide: { offset: [1.8, 1.65, 1.8], lookAtOffset: [0.0, 1.0, 0.0], fov: 58 },
      medium: { offset: [1.1, 1.4, 1.35], lookAtOffset: [0.0, 1.05, 0.0], fov: 50 },
      close: { offset: [0.55, 1.45, 0.8], lookAtOffset: [0.0, 1.25, 0.0], fov: 44 },
      gameplay: { offset: [1.5, 1.62, 1.5], lookAtOffset: [0.0, 1.0, 0.0], fov: 65 },
    },
  },
  aircond: {
    id: 'aircond',
    label: 'Room 1 Air Conditioner',
    requiredGlb: 'aircond',
    supportedViews: ['wide', 'medium', 'close', 'gameplay'],
    views: {
      wide: { offset: [0.6, -0.5, 3.0], lookAtOffset: [0.0, 0.0, 0.0], fov: 55 },
      medium: { offset: [0.2, -0.25, 1.65], lookAtOffset: [0.0, 0.0, 0.0], fov: 46 },
      close: { offset: [0.0, -0.1, 0.95], lookAtOffset: [0.0, 0.0, 0.0], fov: 40 },
      gameplay: { offset: [0.8, -0.75, 2.4], lookAtOffset: [0.0, 0.0, 0.0], fov: 65 },
    },
  },
};

export interface QAConfig {
  enabled: boolean;
  target: string | null;
  view: QAViewId;
  /** Optional forced animation clip for the Myth NPC (idle | walk | wave | enter) */
  npcClip: string | null;
  /** 'showcase' (default, frozen pose) or 'patrol' (let the waypoint AI walk) */
  npcMode: string | null;
  /** Teleport the patrolling NPC to a waypoint index before capturing */
  npcWarp: number | null;
}

export function parseQAConfigFromLocation(): QAConfig {
  if (typeof window === 'undefined') {
    return { enabled: false, target: null, view: 'medium', npcClip: null, npcMode: null, npcWarp: null };
  }
  const params = new URLSearchParams(window.location.search);
  const enabled = params.get('qa') === '1';
  const target = params.get('target');
  const rawView = (params.get('view') || 'medium') as QAViewId;
  const view: QAViewId = ['wide', 'medium', 'close', 'gameplay'].includes(rawView)
    ? rawView
    : 'medium';
  const npcClip = params.get('npcClip');
  const npcMode = params.get('npcMode');
  const rawWarp = params.get('npcWarp');
  const warpParsed = rawWarp !== null && rawWarp.trim() !== '' ? Number(rawWarp) : NaN;
  return {
    enabled,
    target,
    view,
    npcClip: npcClip && npcClip.trim() ? npcClip.trim() : null,
    npcMode: npcMode && npcMode.trim() ? npcMode.trim() : null,
    npcWarp: Number.isFinite(warpParsed) ? warpParsed : null,
  };
}

export interface QAStatusSnapshot {
  initialized: boolean;
  webglReady: boolean;
  enabled: boolean;
  requestedTarget: string | null;
  target: string | null;
  view: QAViewId;
  targetFound: boolean;
  targetApplied: boolean;
  targetWorldPos: [number, number, number] | null;
  cameraPos: [number, number, number] | null;
  cameraLookAt: [number, number, number] | null;
  glbTotal: number;
  glbLoaded: number;
  glbFailed: string[];
  firstFrameRendered: boolean;
  ready: boolean;
  status: 'loading' | 'passed' | 'failed';
  error: string | null;
  errors: string[];
  npc?: {
    present: boolean;
    clip: string;
    clipTime: number;
    clipNames: string[];
    bonePos: [number, number, number] | null;
    boneLocal: [number, number, number] | null;
    boneCount: number;
    triangles: number;
    position: [number, number, number];
    walked: number;
    debug?: {
      simFrames: number;
      npcUpdateCalls: number;
      mixerTime: number;
      showcase: boolean;
      forcedClip: string | null;
      lastError: string;
    };
  };
  renderInfo: {
    calls: number;
    triangles: number;
    geometries: number;
    textures: number;
  } | null;
}

declare global {
  interface Window {
    __HOTEL3D_QA__?: QAStatusSnapshot;
  }
}
