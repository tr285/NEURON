import type { WorldLocation } from "../../lib/types";

export interface Point2D {
  x: number;
  z: number;
}

export interface WorldNavGrid {
  minCoord: number;
  maxCoord: number;
  cellSize: number;
  cols: number;
  blocked: Uint8Array;
}

const GRID_MIN = -31;
const GRID_MAX = 31;
const CELL_SIZE = 1.0;

function toCell(val: number, cols: number): number {
  const idx = Math.round((val - GRID_MIN) / CELL_SIZE);
  return Math.max(0, Math.min(cols - 1, idx));
}

function toWorld(cell: number): number {
  return GRID_MIN + cell * CELL_SIZE;
}

function markCircleBlocked(grid: WorldNavGrid, cx: number, cz: number, radius: number): void {
  const r2 = radius * radius;
  for (let gx = 0; gx < grid.cols; gx++) {
    const wx = toWorld(gx);
    for (let gz = 0; gz < grid.cols; gz++) {
      const wz = toWorld(gz);
      const dx = wx - cx;
      const dz = wz - cz;
      if (dx * dx + dz * dz <= r2) {
        grid.blocked[gz * grid.cols + gx] = 1;
      }
    }
  }
}

function markBoxBlocked(
  grid: WorldNavGrid,
  minX: number,
  maxX: number,
  minZ: number,
  maxZ: number
): void {
  for (let gx = 0; gx < grid.cols; gx++) {
    const wx = toWorld(gx);
    if (wx < minX || wx > maxX) continue;
    for (let gz = 0; gz < grid.cols; gz++) {
      const wz = toWorld(gz);
      if (wz >= minZ && wz <= maxZ) {
        grid.blocked[gz * grid.cols + gx] = 1;
      }
    }
  }
}

/**
 * Builds an obstacle-aware navigation grid from active world locations.
 */
export function buildWorldNavGrid(locations: Pick<WorldLocation, "district_type" | "pos_x" | "pos_z">[]): WorldNavGrid {
  const cols = Math.floor((GRID_MAX - GRID_MIN) / CELL_SIZE) + 1;
  const grid: WorldNavGrid = {
    minCoord: GRID_MIN,
    maxCoord: GRID_MAX,
    cellSize: CELL_SIZE,
    cols,
    blocked: new Uint8Array(cols * cols),
  };

  // Central Neural Core pedestal obstacle
  markCircleBlocked(grid, 0, 0, 4.1);
  // North server rack bank
  markBoxBlocked(grid, -16, 16, -32, -29.8);

  for (const loc of locations) {
    if (loc.district_type === "core") continue;
    const lx = loc.pos_x * 1.8;
    const lz = loc.pos_z * 1.8;
    if (loc.district_type === "collaboration") {
      // Center table only; leave chair ring walkable around r=1.95
      markCircleBlocked(grid, lx, lz, 1.45);
    } else {
      // Workstation desk surface & monitor footprint (chair sits at z - 0.78)
      markBoxBlocked(grid, lx - 1.35, lx + 1.35, lz - 2.15, lz - 1.05);
    }
  }

  return grid;
}

function isWalkable(grid: WorldNavGrid, gx: number, gz: number): boolean {
  if (gx < 0 || gz < 0 || gx >= grid.cols || gz >= grid.cols) return false;
  return grid.blocked[gz * grid.cols + gx] === 0;
}

function findNearestWalkable(grid: WorldNavGrid, sx: number, sz: number): [number, number] {
  if (isWalkable(grid, sx, sz)) return [sx, sz];
  for (let r = 1; r <= 6; r++) {
    for (let dx = -r; dx <= r; dx++) {
      for (let dz = -r; dz <= r; dz++) {
        if (Math.abs(dx) !== r && Math.abs(dz) !== r) continue;
        if (isWalkable(grid, sx + dx, sz + dz)) return [sx + dx, sz + dz];
      }
    }
  }
  return [sx, sz];
}

function hasLineOfSight(grid: WorldNavGrid, a: Point2D, b: Point2D): boolean {
  const dist = Math.hypot(b.x - a.x, b.z - a.z);
  const steps = Math.max(2, Math.ceil(dist * 2));
  for (let i = 1; i < steps; i++) {
    const t = i / steps;
    const wx = a.x + (b.x - a.x) * t;
    const wz = a.z + (b.z - a.z) * t;
    const gx = toCell(wx, grid.cols);
    const gz = toCell(wz, grid.cols);
    if (!isWalkable(grid, gx, gz)) return false;
  }
  return true;
}

/**
 * Computes an obstacle-avoiding smoothed path between two XZ world coordinates using A*.
 */
export function findWorldPath(grid: WorldNavGrid, start: Point2D, goal: Point2D): Point2D[] {
  const clampedGoal: Point2D = {
    x: Math.max(-30, Math.min(30, goal.x)),
    z: Math.max(-29, Math.min(30, goal.z)),
  };

  if (Math.hypot(clampedGoal.x - start.x, clampedGoal.z - start.z) < 0.75) {
    return [clampedGoal];
  }
  if (hasLineOfSight(grid, start, clampedGoal)) {
    return [clampedGoal];
  }

  const [sx, sz] = findNearestWalkable(grid, toCell(start.x, grid.cols), toCell(start.z, grid.cols));
  const [gx, gz] = findNearestWalkable(grid, toCell(clampedGoal.x, grid.cols), toCell(clampedGoal.z, grid.cols));

  const total = grid.cols * grid.cols;
  const gScore = new Float32Array(total).fill(Infinity);
  const fScore = new Float32Array(total).fill(Infinity);
  const cameFrom = new Int32Array(total).fill(-1);
  const closed = new Uint8Array(total);

  const startIdx = sz * grid.cols + sx;
  const goalIdx = gz * grid.cols + gx;
  gScore[startIdx] = 0;
  fScore[startIdx] = Math.hypot(gx - sx, gz - sz);

  const open: number[] = [startIdx];
  const dirs = [
    [1, 0, 1],
    [-1, 0, 1],
    [0, 1, 1],
    [0, -1, 1],
    [1, 1, 1.414],
    [1, -1, 1.414],
    [-1, 1, 1.414],
    [-1, -1, 1.414],
  ];

  let expanded = 0;
  while (open.length > 0 && expanded < 2500) {
    expanded += 1;
    let bestPos = 0;
    for (let i = 1; i < open.length; i++) {
      if (fScore[open[i]] < fScore[open[bestPos]]) bestPos = i;
    }
    const curr = open.splice(bestPos, 1)[0];
    if (curr === goalIdx) {
      const raw: Point2D[] = [];
      let trace = curr;
      while (trace !== -1 && trace !== startIdx) {
        const cx = trace % grid.cols;
        const cz = Math.floor(trace / grid.cols);
        raw.push({ x: toWorld(cx), z: toWorld(cz) });
        trace = cameFrom[trace];
      }
      raw.reverse();
      if (raw.length > 0) {
        raw[raw.length - 1] = clampedGoal;
      } else {
        raw.push(clampedGoal);
      }

      // Line-of-sight string pulling smoothing
      const smoothed: Point2D[] = [];
      let anchor: Point2D = start;
      let idx = 0;
      while (idx < raw.length) {
        let furthest = idx;
        for (let j = raw.length - 1; j > idx; j--) {
          if (hasLineOfSight(grid, anchor, raw[j])) {
            furthest = j;
            break;
          }
        }
        smoothed.push(raw[furthest]);
        anchor = raw[furthest];
        idx = furthest + 1;
      }
      return smoothed;
    }

    closed[curr] = 1;
    const cx = curr % grid.cols;
    const cz = Math.floor(curr / grid.cols);

    for (const [dx, dz, cost] of dirs) {
      const nx = cx + dx;
      const nz = cz + dz;
      if (!isWalkable(grid, nx, nz)) continue;
      if (dx !== 0 && dz !== 0 && (!isWalkable(grid, cx + dx, cz) || !isWalkable(grid, cx, cz + dz))) {
        continue;
      }
      const nIdx = nz * grid.cols + nx;
      if (closed[nIdx]) continue;
      const tentativeG = gScore[curr] + cost;
      if (tentativeG < gScore[nIdx]) {
        cameFrom[nIdx] = curr;
        gScore[nIdx] = tentativeG;
        fScore[nIdx] = tentativeG + Math.hypot(gx - nx, gz - nz);
        if (!open.includes(nIdx)) open.push(nIdx);
      }
    }
  }

  return [clampedGoal];
}
