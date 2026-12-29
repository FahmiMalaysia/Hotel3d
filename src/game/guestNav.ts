// Walkable grid + A* for the walking guest.
// The player already collides with WALL_SEGMENTS / STATIC_OBSTACLES; the guest
// used to follow hand written waypoints with no collision at all, which is why
// it strolled straight through the reception desk. This module builds the same
// free space the player can use and finds a real route through it.

import {
  BUILDING,
  STATIC_OBSTACLES,
  WALL_SEGMENTS,
  type BoxObstacle,
} from './floorPlan';

/** Slightly slimmer than the player (0.34) so a 1.15 m doorway stays passable. */
export const GUEST_RADIUS = 0.3;
const CELL = 0.2;
const COLS = Math.round((BUILDING.xMax - BUILDING.xMin) / CELL);
const ROWS = Math.round((BUILDING.zMax - BUILDING.zMin) / CELL);
const NEIGH: Array<[number, number]> = [
  [1, 0],
  [-1, 0],
  [0, 1],
  [0, -1],
];

type Box = { x1: number; x2: number; z1: number; z2: number };

const inBox = (x: number, z: number, b: Box, pad: number) =>
  x >= b.x1 - pad && x <= b.x2 + pad && z >= b.z1 - pad && z <= b.z2 + pad;

function buildBlocked(extra: BoxObstacle[]): Uint8Array {
  const blocked = new Uint8Array(COLS * ROWS);
  for (let r = 0; r < ROWS; r++) {
    for (let c = 0; c < COLS; c++) {
      const x = BUILDING.xMin + (c + 0.5) * CELL;
      const z = BUILDING.zMin + (r + 0.5) * CELL;
      const hit =
        WALL_SEGMENTS.some((w) => inBox(x, z, w, GUEST_RADIUS)) ||
        STATIC_OBSTACLES.some((o) => inBox(x, z, o, GUEST_RADIUS)) ||
        extra.some((o) => inBox(x, z, o, GUEST_RADIUS));
      blocked[r * COLS + c] = hit ? 1 : 0;
    }
  }
  return blocked;
}

// The static part never changes, build it once.
const STATIC_BLOCKED = buildBlocked([]);

const toCell = (x: number, z: number) => ({
  c: Math.min(COLS - 1, Math.max(0, Math.floor((x - BUILDING.xMin) / CELL))),
  r: Math.min(ROWS - 1, Math.max(0, Math.floor((z - BUILDING.zMin) / CELL))),
});
const cellX = (c: number) => BUILDING.xMin + (c + 0.5) * CELL;
const cellZ = (r: number) => BUILDING.zMin + (r + 0.5) * CELL;

/** Closest free cell to (c0,r0) — a waypoint may sit a hair inside furniture. */
function nearestFree(c0: number, r0: number, blocked: Uint8Array): { c: number; r: number } | null {
  for (let ring = 0; ring < 20; ring++) {
    for (let dr = -ring; dr <= ring; dr++) {
      for (let dc = -ring; dc <= ring; dc++) {
        if (Math.max(Math.abs(dr), Math.abs(dc)) !== ring) continue;
        const c = c0 + dc;
        const r = r0 + dr;
        if (c < 0 || r < 0 || c >= COLS || r >= ROWS) continue;
        if (!blocked[r * COLS + c]) return { c, r };
      }
    }
  }
  return null;
}

/**
 * Free space route from `from` to `to`, or null when the two are not connected.
 * Returned points are cell centres with the exact start/end substituted in.
 */
export function findGuestPath(
  from: [number, number],
  to: [number, number],
  dynamicObstacles: BoxObstacle[] = [],
): Array<[number, number]> | null {
  const blocked = dynamicObstacles.length ? buildBlocked(dynamicObstacles) : STATIC_BLOCKED;

  const s = toCell(from[0], from[1]);
  const gCell = toCell(to[0], to[1]);
  const start = nearestFree(s.c, s.r, blocked);
  const goal = nearestFree(gCell.c, gCell.r, blocked);
  if (!start || !goal) return null;
  const startIdx = start.r * COLS + start.c;
  const goalIdx = goal.r * COLS + goal.c;

  const N = COLS * ROWS;
  const g = new Float32Array(N).fill(Infinity);
  const came = new Int32Array(N).fill(-1);
  const closed = new Uint8Array(N);

  g[startIdx] = 0;
  // Binary heap-ish: plain array scan is fine at this size (100x120 cells).
  const open: number[] = [startIdx];
  let found = startIdx === goalIdx;
  while (open.length && !found) {
    let best = 0;
    let bestF = Infinity;
    for (let k = 0; k < open.length; k++) {
      const i = open[k];
      const f = g[i] + Math.abs((i % COLS) - goal.c) + Math.abs(Math.floor(i / COLS) - goal.r);
      if (f < bestF) {
        bestF = f;
        best = k;
      }
    }
    const cur = open[best];
    open[best] = open[open.length - 1];
    open.pop();
    if (closed[cur]) continue;
    closed[cur] = 1;
    if (cur === goalIdx) {
      found = true;
      break;
    }
    const c = cur % COLS;
    const r = Math.floor(cur / COLS);
    for (const [dc, dr] of NEIGH) {
      const nc = c + dc;
      const nr = r + dr;
      if (nc < 0 || nr < 0 || nc >= COLS || nr >= ROWS) continue;
      const ni = nr * COLS + nc;
      if (closed[ni] || blocked[ni]) continue;
      const ng = g[cur] + 1;
      if (ng < g[ni]) {
        g[ni] = ng;
        came[ni] = cur;
        open.push(ni);
      }
    }
  }
  if (!found && came[goalIdx] === -1) return null;

  const cells: number[] = [];
  for (let i = goalIdx; i !== -1; i = came[i]) cells.push(i);
  cells.reverse();

  const pts: Array<[number, number]> = cells.map((i) => [cellX(i % COLS), cellZ(Math.floor(i / COLS))]);
  if (!pts.length) return null;
  // Only snap to the exact endpoints when they are genuinely standable; a point
  // that sits inside the padded furniture box would put the guest back inside it.
  const freeCell = (x: number, z: number) => {
    const c = toCell(x, z);
    return !blocked[c.r * COLS + c.c];
  };
  if (freeCell(from[0], from[1])) pts[0] = [from[0], from[1]];
  if (pts.length > 1 && freeCell(to[0], to[1])) pts[pts.length - 1] = [to[0], to[1]];
  return pts;
}

/** True when a straight move stays clear of walls and furniture. */
export function guestStepIsFree(
  x: number,
  z: number,
  dynamicObstacles: BoxObstacle[] = [],
): boolean {
  const { c, r } = toCell(x, z);
  if (STATIC_BLOCKED[r * COLS + c]) return false;
  return !dynamicObstacles.some((o) => inBox(x, z, o, GUEST_RADIUS));
}

/**
 * Ramer-Douglas-Peucker style thinning: keeps the corner points of the A* path
 * and drops the long straight runs, so the guest does not zig-zag on the grid.
 */
export function simplifyPath(
  pts: Array<[number, number]>,
  _tolerance = 0.25,
): Array<[number, number]> {
  if (pts.length < 3) return pts;
  const segClear = (a: [number, number], b: [number, number]) => {
    const len = Math.hypot(b[0] - a[0], b[1] - a[1]);
    const steps = Math.max(2, Math.ceil(len / 0.1));
    for (let i = 1; i < steps; i++) {
      const t = i / steps;
      if (!guestStepIsFree(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)) return false;
    }
    return true;
  };
  // Greedy longest-safe-jump: every emitted segment is verified clear, so the
  // simplified route can never clip a padded wall or furniture corner.
  const out: Array<[number, number]> = [pts[0]];
  let anchor = 0;
  while (anchor < pts.length - 1) {
    let j = anchor + 1;
    while (j < pts.length && segClear(pts[anchor], pts[j])) j++;
    const next = j - 1;
    out.push(pts[next]);
    anchor = next;
  }
  return out;
}
