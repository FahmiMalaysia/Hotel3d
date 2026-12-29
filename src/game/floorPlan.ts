import type { RoomId, ZoneId } from './types';

export interface RectZone {
  id: ZoneId;
  label: string;
  x1: number;
  x2: number;
  z1: number;
  z2: number;
}

export interface BathroomRect {
  roomId: RoomId;
  x1: number;
  x2: number;
  z1: number;
  z2: number;
  doorX: number; // center of doorway on south wall (z2)
  doorWidth: number;
}

export interface WallSegment {
  id: string;
  x1: number;
  z1: number;
  x2: number;
  z2: number;
  thickness: number;
  roomId?: ZoneId;
  kind?: 'solid' | 'door_frame_top' | 'entrance_glass';
}

export interface DoorDef {
  id: string;
  x: number;
  z: number;
  width: number;
  orientation: 'h' | 'v'; // 'h' runs along X, 'v' runs along Z
  hingeSide: -1 | 1;
  swingDir: -1 | 1;
  label?: string;
  roomId?: RoomId | 'tempat_kotak' | 'bilik_air_lobi' | 'stor';
  isEntrance?: boolean;
  startOpen?: boolean;
}

export const BUILDING = {
  xMin: -10,
  xMax: 10,
  zMin: -12,
  zMax: 12,
  wallHeight: 3.2,
  wallThickness: 0.22,
};

// Exact proportions matching hotel_floor_plan_v3_192ca9e6.png
export const ROOM_ZONES: Record<RoomId, RectZone> = {
  bilik_1: { id: 'bilik_1', label: 'Bilik 1', x1: -10, x2: -5, z1: -12, z2: -6 },
  bilik_2: { id: 'bilik_2', label: 'Bilik 2', x1: -5, x2: 0, z1: -12, z2: -6 },
  bilik_3: { id: 'bilik_3', label: 'Bilik 3', x1: 0, x2: 5, z1: -12, z2: -6 },
  bilik_4: { id: 'bilik_4', label: 'Bilik 4', x1: 5, x2: 10, z1: -12, z2: -6 },
  bilik_5: { id: 'bilik_5', label: 'Bilik 5', x1: 0, x2: 5, z1: -3.6, z2: 2.2 },
  bilik_6: { id: 'bilik_6', label: 'Bilik 6', x1: 5, x2: 10, z1: -3.6, z2: 2.2 },
};

export const EXTRA_ZONES: RectZone[] = [
  { id: 'laluan_atas', label: 'Laluan Atas', x1: -10, x2: 10, z1: -6, z2: -3.6 },
  { id: 'lobi', label: 'Lobi', x1: -10, x2: 0, z1: -3.6, z2: 12 },
  { id: 'tempat_kotak', label: 'Tempat Kotak', x1: 0, x2: 5, z1: 2.2, z2: 7.6 },
  { id: 'bilik_air_lobi', label: 'Bilik Air Lobi', x1: 5, x2: 10, z1: 2.2, z2: 5.5 },
  { id: 'stor', label: 'Stor', x1: 5, x2: 10, z1: 5.5, z2: 7.6 },
  { id: 'laluan_bawah', label: 'Laluan Bawah', x1: 0, x2: 10, z1: 7.6, z2: 12 },
];

export const ALL_ZONES: RectZone[] = [...Object.values(ROOM_ZONES), ...EXTRA_ZONES];

// Each room has a bathroom in its top-right corner (+X, -Z)
export const ROOM_BATHROOMS: Record<RoomId, BathroomRect> = {
  bilik_1: { roomId: 'bilik_1', x1: -6.9, x2: -5.0, z1: -12.0, z2: -9.5, doorX: -5.95, doorWidth: 0.9 },
  bilik_2: { roomId: 'bilik_2', x1: -1.9, x2: 0.0, z1: -12.0, z2: -9.5, doorX: -0.95, doorWidth: 0.9 },
  bilik_3: { roomId: 'bilik_3', x1: 3.1, x2: 5.0, z1: -12.0, z2: -9.5, doorX: 4.05, doorWidth: 0.9 },
  bilik_4: { roomId: 'bilik_4', x1: 8.1, x2: 10.0, z1: -12.0, z2: -9.5, doorX: 9.05, doorWidth: 0.9 },
  bilik_5: { roomId: 'bilik_5', x1: 3.1, x2: 5.0, z1: -3.6, z2: -1.1, doorX: 4.05, doorWidth: 0.9 },
  bilik_6: { roomId: 'bilik_6', x1: 8.1, x2: 10.0, z1: -3.6, z2: -1.1, doorX: 9.05, doorWidth: 0.9 },
};

// Static furniture obstacles in Lobi for player collision (matches plan)
export interface BoxObstacle {
  id: string;
  x1: number;
  x2: number;
  z1: number;
  z2: number;
  height?: number;
}

export const STATIC_OBSTACLES: BoxObstacle[] = [
  // Kaunter resepsi
  { id: 'kaunter', x1: -9.0, x2: -4.9, z1: -0.35, z2: 0.55, height: 1.05 },
  // Dinding belakang kaunter (niche resepsi) + troli bagasi berhampiran pintu masuk
  { id: 'belakang_kaunter', x1: -9.36, x2: -4.64, z1: -1.41, z2: -1.29, height: 2.45 },
  { id: 'troli_bagasi', x1: -8.95, x2: -8.15, z1: 9.1, z2: 9.6, height: 0.95 },
  // Sofa & meja kopi & 2 kerusi rehat
  { id: 'sofa', x1: -4.4, x2: -1.9, z1: 5.6, z2: 6.7, height: 0.85 },
  { id: 'meja_kopi', x1: -3.9, x2: -2.4, z1: 7.75, z2: 8.6, height: 0.45 },
  { id: 'armchair_1', x1: -2.15, x2: -1.15, z1: 2.2, z2: 3.25, height: 0.85 },
  { id: 'armchair_2', x1: -2.15, x2: -1.15, z1: 4.0, z2: 5.05, height: 0.85 },
  // Potted plants in lobby
  { id: 'lobby_plant_1', x1: -9.45, x2: -8.55, z1: -3.15, z2: -2.25, height: 1.6 },
  { id: 'lobby_plant_2', x1: -1.35, x2: -0.45, z1: 8.0, z2: 8.9, height: 1.5 },
  // Trash bin in Stor (also used to throw away junk)
  { id: 'trash_bin', x1: 8.85, x2: 9.65, z1: 6.0, z2: 6.8, height: 0.85 },
];

export const PC_POSITION = { x: -7.0, y: 1.05, z: -0.05 };
export const TRASH_BIN_POS = { x: 9.25, y: 0.45, z: 6.4 };

// Player spawn inside Lobi on wide clear path facing Kaunter & upper hallway vista
export const PLAYER_SPAWN = {
  x: -5.4,
  z: 4.2,
  yaw: 0.36, // facing north-northwest toward Kaunter, PC, and upper hallway
};

// Green dashed customer path from entrance door -> lobby -> upper hallway
export const CUSTOMER_PATH_POINTS: Array<[number, number]> = [
  [-7.2, 11.4],
  [-7.2, 8.2],
  [-5.1, 4.2],
  [-3.8, 0.2],
  [-2.8, -3.5],
];

// Delivery box drop slots inside Tempat kotak (0..5, 2.2..7.6)
export const BOX_SPAWN_SLOTS: Array<{ x: number; z: number }> = [
  { x: 1.1, z: 3.1 },
  { x: 2.3, z: 3.1 },
  { x: 3.5, z: 3.1 },
  { x: 1.1, z: 4.4 },
  { x: 2.3, z: 4.4 },
  { x: 3.5, z: 4.4 },
  { x: 1.1, z: 5.7 },
  { x: 2.3, z: 5.7 },
  { x: 3.5, z: 5.7 },
  { x: 4.1, z: 6.6 },
];

// Doorways matching the exact plan — ALL room doors swing INTO the room!
export const DOORS: DoorDef[] = [
  // Bilik 1–4 doors to upper hallway (z = -6, room interior is -Z -> swingDir +1)
  { id: 'door_bilik_1', x: -6.35, z: -6.0, width: 1.15, orientation: 'h', hingeSide: -1, swingDir: 1, label: 'Bilik 1', roomId: 'bilik_1', startOpen: true },
  { id: 'door_bilik_2', x: -3.2, z: -6.0, width: 1.15, orientation: 'h', hingeSide: -1, swingDir: 1, label: 'Bilik 2', roomId: 'bilik_2', startOpen: true },
  { id: 'door_bilik_3', x: 1.8, z: -6.0, width: 1.15, orientation: 'h', hingeSide: -1, swingDir: 1, label: 'Bilik 3', roomId: 'bilik_3', startOpen: true },
  { id: 'door_bilik_4', x: 6.8, z: -6.0, width: 1.15, orientation: 'h', hingeSide: -1, swingDir: 1, label: 'Bilik 4', roomId: 'bilik_4', startOpen: true },
  // Bilik 5–6 doors to upper hallway (z = -3.6, room interior is +Z -> swingDir -1)
  { id: 'door_bilik_5', x: 1.75, z: -3.6, width: 1.15, orientation: 'h', hingeSide: -1, swingDir: -1, label: 'Bilik 5', roomId: 'bilik_5', startOpen: true },
  { id: 'door_bilik_6', x: 6.75, z: -3.6, width: 1.15, orientation: 'h', hingeSide: -1, swingDir: -1, label: 'Bilik 6', roomId: 'bilik_6', startOpen: true },
  // Tempat kotak door from lower hallway (z = 7.6, interior is -Z -> swingDir +1)
  { id: 'door_tempat_kotak', x: 2.5, z: 7.6, width: 1.25, orientation: 'h', hingeSide: -1, swingDir: 1, label: 'Tempat Kotak', roomId: 'tempat_kotak', startOpen: true },
  // Bilik air Lobi door from Tempat kotak (x = 5.0, interior is +X -> swingDir +1)
  { id: 'door_bilik_air_lobi', x: 5.0, z: 3.85, width: 1.05, orientation: 'v', hingeSide: -1, swingDir: 1, label: 'Bilik Air', roomId: 'bilik_air_lobi', startOpen: true },
  // Stor door from lower hallway (z = 7.6, interior is -Z -> swingDir +1)
  { id: 'door_stor', x: 7.2, z: 7.6, width: 1.15, orientation: 'h', hingeSide: -1, swingDir: 1, label: 'Stor', roomId: 'stor', startOpen: true },
  // Entrance glass door (closed — indoor only!)
  { id: 'door_entrance', x: -7.2, z: 12.0, width: 1.8, orientation: 'h', hingeSide: -1, swingDir: -1, label: 'Pintu Masuk', isEntrance: true, startOpen: false },
];

// Build wall segments with exact doorway cutouts
export function buildWallSegments(): WallSegment[] {
  const t = BUILDING.wallThickness;
  const walls: WallSegment[] = [];
  const addH = (id: string, x1: number, x2: number, z: number, kind: WallSegment['kind'] = 'solid') => {
    if (x2 - x1 > 0.05) walls.push({ id, x1, z1: z - t / 2, x2, z2: z + t / 2, thickness: t, kind });
  };
  const addV = (id: string, z1: number, z2: number, x: number, kind: WallSegment['kind'] = 'solid') => {
    if (z2 - z1 > 0.05) walls.push({ id, x1: x - t / 2, z1, x2: x + t / 2, z2, thickness: t, kind });
  };
  const addHWithGaps = (prefix: string, x1: number, x2: number, z: number, gaps: Array<[number, number]>) => {
    const sorted = [...gaps].sort((a, b) => a[0] - b[0]);
    let cursor = x1;
    sorted.forEach(([gx1, gx2], i) => {
      addH(`${prefix}_${i}`, cursor, gx1, z);
      cursor = gx2;
    });
    addH(`${prefix}_end`, cursor, x2, z);
  };
  const addVWithGaps = (prefix: string, z1: number, z2: number, x: number, gaps: Array<[number, number]>) => {
    const sorted = [...gaps].sort((a, b) => a[0] - b[0]);
    let cursor = z1;
    sorted.forEach(([gz1, gz2], i) => {
      addV(`${prefix}_${i}`, cursor, gz1, x);
      cursor = gz2;
    });
    addV(`${prefix}_end`, cursor, z2, x);
  };

  const ht = t / 2;

  // Perimeter outer walls
  addH('outer_n', -10, 10, -12);
  addV('outer_w', -12 + ht, 12 - ht, -10);
  addV('outer_e', -12 + ht, 12 - ht, 10);
  // South wall with frosted glass entrance doorway (sealed, indoor only)
  addHWithGaps('outer_s', -10, 10, 12, [[-8.1, -6.3]]);
  addH('entrance_glass_panel', -8.1, -6.3, 12, 'entrance_glass');

  // Dividers between Bilik 1-4 (trimmed by ht to avoid coplanar Z-fighting at junctions)
  addV('div_b1_b2', -12 + ht, -6 - ht, -5);
  addV('div_b2_b3', -12 + ht, -6 - ht, 0);
  addV('div_b3_b4', -12 + ht, -6 - ht, 5);

  // South wall of Bilik 1-4 (z = -6) with doorways onto Upper Laluan
  addHWithGaps('south_b1_4', -10 + ht, 10 - ht, -6, [
    [-6.95, -5.75], // Bilik 1
    [-3.8, -2.6], // Bilik 2
    [1.2, 2.4], // Bilik 3
    [6.2, 7.4], // Bilik 4
  ]);

  // South wall of Upper Laluan (z = -3.6): wide open archway into Lobi + Bilik 5 & 6 doors
  addHWithGaps('south_laluan', -10 + ht, 10 - ht, -3.6, [
    [-4.1, -1.5], // Open passage Lobi <-> Upper Laluan (aligned with green path!)
    [1.15, 2.35], // Bilik 5
    [6.15, 7.35], // Bilik 6
  ]);

  // Vertical wall separating Lobi (left) from right wing (x = 0, z from -3.6 to 12)
  // Wide opening to lower Laluan near z = 8.7..10.9 (matches blue gap on plan!)
  addVWithGaps('div_lobi_right', -3.6 + ht, 12 - ht, 0, [[8.7, 10.9]]);

  // Divider between Bilik 5 and Bilik 6 (trimmed cleanly between z = -3.6 and z = 2.2)
  addV('div_b5_b6', -3.6 + ht, 2.2 - ht, 5);

  // South wall of Bilik 5 & 6 (z = 2.2, trimmed cleanly between x = 0 and outer east wall)
  addH('south_b5_6', ht, 10 - ht, 2.2);

  // Vertical wall between Tempat kotak and Bilik air Lobi / Stor (x = 5, z from 2.2 to 7.6)
  addVWithGaps('div_kotak_east', 2.2 + ht, 7.6 - ht, 5, [[3.3, 4.4]]);

  // Wall between Bilik air Lobi and Stor (z = 5.5, x from 5 to 10)
  addH('div_wc_stor', 5 + ht, 10 - ht, 5.5);

  // South wall of Tempat kotak & Stor (z = 7.6, x from 0 to 10)
  addHWithGaps('south_kotak_stor', ht, 10 - ht, 7.6, [
    [1.85, 3.15], // Tempat kotak door
    [6.6, 7.8], // Stor door
  ]);

  // Interior Bathroom partition walls for Bilik 1-6 (trimmed by ht to prevent Z-fighting!)
  Object.values(ROOM_BATHROOMS).forEach((b) => {
    // Left wall of bathroom (vertical from z1 + ht to z2 + ht)
    addV(`bath_${b.roomId}_w`, b.z1 + ht, b.z2 + ht, b.x1);
    // South wall of bathroom with doorway gap (starts after left wall, ends before right room wall)
    addHWithGaps(`bath_${b.roomId}_s`, b.x1 + ht, b.x2 - ht, b.z2, [
      [b.doorX - b.doorWidth / 2, b.doorX + b.doorWidth / 2],
    ]);
  });

  return walls;
}

export const WALL_SEGMENTS: WallSegment[] = buildWallSegments();

export function getRoomAt(x: number, z: number): ZoneId {
  for (const r of ALL_ZONES) {
    if (x >= r.x1 && x <= r.x2 && z >= r.z1 && z <= r.z2) {
      return r.id;
    }
  }
  return 'lobi';
}

export function isRoomId(zone: ZoneId): zone is RoomId {
  return zone.startsWith('bilik_') && zone !== 'bilik_air_lobi';
}

// Resolve circle-vs-AABB collision so player never clips through walls or furniture
export function resolvePlayerCollision(
  x: number,
  z: number,
  radius = 0.34,
  extraObstacles: BoxObstacle[] = []
): { x: number; z: number } {
  let px = Math.max(BUILDING.xMin + radius + 0.14, Math.min(BUILDING.xMax - radius - 0.14, x));
  let pz = Math.max(BUILDING.zMin + radius + 0.14, Math.min(BUILDING.zMax - radius - 0.14, z));

  const resolveBox = (b: { x1: number; x2: number; z1: number; z2: number }) => {
    const cx = Math.max(b.x1, Math.min(b.x2, px));
    const cz = Math.max(b.z1, Math.min(b.z2, pz));
    const dx = px - cx;
    const dz = pz - cz;
    const distSq = dx * dx + dz * dz;
    if (distSq < radius * radius) {
      if (distSq > 0.00001) {
        const dist = Math.sqrt(distSq);
        const push = radius - dist;
        px += (dx / dist) * push;
        pz += (dz / dist) * push;
      } else {
        // Inside box: push out along nearest edge
        const left = Math.abs(px - b.x1);
        const right = Math.abs(b.x2 - px);
        const top = Math.abs(pz - b.z1);
        const bottom = Math.abs(b.z2 - pz);
        const m = Math.min(left, right, top, bottom);
        if (m === left) px = b.x1 - radius;
        else if (m === right) px = b.x2 + radius;
        else if (m === top) pz = b.z1 - radius;
        else pz = b.z2 + radius;
      }
    }
  };

  for (let pass = 0; pass < 2; pass++) {
    for (const w of WALL_SEGMENTS) resolveBox(w);
    for (const o of STATIC_OBSTACLES) resolveBox(o);
    for (const o of extraObstacles) resolveBox(o);
  }

  return { x: px, z: pz };
}

// Grid BFS reachability test helper (used by unit tests to prove zero trapped rooms!)
export function isPointReachable(
  startX: number,
  startZ: number,
  targetX: number,
  targetZ: number,
  cellSize = 0.5
): boolean {
  const cols = Math.floor((BUILDING.xMax - BUILDING.xMin) / cellSize);
  const rows = Math.floor((BUILDING.zMax - BUILDING.zMin) / cellSize);
  const toCell = (x: number, z: number) => ({
    c: Math.max(0, Math.min(cols - 1, Math.floor((x - BUILDING.xMin) / cellSize))),
    r: Math.max(0, Math.min(rows - 1, Math.floor((z - BUILDING.zMin) / cellSize))),
  });
  const blocked = (c: number, r: number) => {
    const wx = BUILDING.xMin + (c + 0.5) * cellSize;
    const wz = BUILDING.zMin + (r + 0.5) * cellSize;
    const pad = 0.16;
    for (const w of WALL_SEGMENTS) {
      if (wx >= w.x1 - pad && wx <= w.x2 + pad && wz >= w.z1 - pad && wz <= w.z2 + pad) return true;
    }
    for (const o of STATIC_OBSTACLES) {
      if (wx >= o.x1 - pad && wx <= o.x2 + pad && wz >= o.z1 - pad && wz <= o.z2 + pad) return true;
    }
    return false;
  };
  const s = toCell(startX, startZ);
  const t = toCell(targetX, targetZ);
  const visited = new Uint8Array(cols * rows);
  const q: Array<[number, number]> = [[s.c, s.r]];
  visited[s.r * cols + s.c] = 1;
  const dirs = [[1, 0], [-1, 0], [0, 1], [0, -1]];
  while (q.length > 0) {
    const [c, r] = q.shift()!;
    if (c === t.c && r === t.r) return true;
    for (const [dc, dr] of dirs) {
      const nc = c + dc;
      const nr = r + dr;
      if (nc < 0 || nc >= cols || nr < 0 || nr >= rows) continue;
      const idx = nr * cols + nc;
      if (visited[idx] || blocked(nc, nr)) continue;
      visited[idx] = 1;
      q.push([nc, nr]);
    }
  }
  return false;
}
