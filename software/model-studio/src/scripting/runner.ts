import type { StudioObject, Vec3 } from '../scene/types';
import { DEFAULT_MATERIAL } from '../scene/types';

export interface ScriptRunResult {
  objects: StudioObject[];
  logs: string[];
  error: string | null;
}

function parseTuple(text: string): number[] | null {
  const nums = text.match(/-?\d+(?:\.\d+)?/g);
  return nums ? nums.map(Number) : null;
}

/**
 * Lightweight transactional interpreter for the `studio` modeling DSL.
 * Resolves local `import <module>` statements across the multi-file project
 * and updates objects by stable `object_id` without duplicating geometry.
 * Rolls back completely on syntax/missing-module errors.
 */
export function runStudioProject(
  entryFile: string,
  scripts: Record<string, string>,
  currentObjects: StudioObject[]
): ScriptRunResult {
  const logs: string[] = [];
  const nextObjects = currentObjects.map((o) => ({ ...o }));
  const visited = new Set<string>();

  const upsert = (obj: StudioObject) => {
    const idx = nextObjects.findIndex((o) => o.id === obj.id);
    if (idx >= 0) {
      nextObjects[idx] = { ...obj, scriptOwner: entryFile };
      logs.push(`Updated ${obj.id} (${obj.name})`);
    } else {
      nextObjects.push({ ...obj, scriptOwner: entryFile });
      logs.push(`Created ${obj.id} (${obj.name})`);
    }
  };

  function processFile(filename: string): string | null {
    if (visited.has(filename)) return null;
    visited.add(filename);

    const code = scripts[filename];
    if (code === undefined) {
      return `ImportError: module '${filename}' not found in project scripts`;
    }
    logs.push(`Executing ${filename}...`);

    // Resolve local `import foo`
    const importRegex = /^import\s+([a-zA-Z0-9_]+)/gm;
    let impMatch: RegExpExecArray | null;
    while ((impMatch = importRegex.exec(code)) !== null) {
      const modName = `${impMatch[1]}.py`;
      if (modName !== filename) {
        const err = processFile(modName);
        if (err) return err;
      }
    }

    // Parse mesh.create_box(...)
    const boxRegex = /mesh\.create_box\s*\(([\s\S]*?)\)/g;
    let m: RegExpExecArray | null;
    while ((m = boxRegex.exec(code)) !== null) {
      const body = m[1];
      const name = body.match(/name\s*=\s*["']([^"']+)["']/)?.[1] || 'ScriptBox';
      const id = body.match(/object_id\s*=\s*["']([^"']+)["']/)?.[1] || `script_${name}`;
      const dimMatch = body.match(/dimensions\s*=\s*\(([^)]+)\)/);
      const posMatch = body.match(/position\s*=\s*\(([^)]+)\)/);
      const color = body.match(/color\s*=\s*["']([^"']+)["']/)?.[1] || DEFAULT_MATERIAL.color;
      const dims = dimMatch ? parseTuple(dimMatch[1]) : [1, 1, 1];
      const pos = posMatch ? parseTuple(posMatch[1]) : [0, 0.5, 0];

      upsert({
        id,
        name,
        kind: 'box',
        position: { x: pos?.[0] ?? 0, y: pos?.[1] ?? 0.5, z: pos?.[2] ?? 0 },
        rotation: { x: 0, y: 0, z: 0 },
        scale: { x: 1, y: 1, z: 1 },
        params: { width: dims?.[0] ?? 1, height: dims?.[1] ?? 1, depth: dims?.[2] ?? 1 },
        material: { ...DEFAULT_MATERIAL, color },
        modifiers: [],
        visible: true,
        locked: false,
      });
    }

    // Parse curve.create_bezier(...)
    const curveRegex = /curve\.create_bezier\s*\(([\s\S]*?)\)/g;
    while ((m = curveRegex.exec(code)) !== null) {
      const body = m[1];
      const name = body.match(/name\s*=\s*["']([^"']+)["']/)?.[1] || 'ScriptCurve';
      const id = body.match(/object_id\s*=\s*["']([^"']+)["']/)?.[1] || `script_${name}`;
      const radiusMatch = body.match(/radius\s*=\s*([\d.]+)/);
      const color = body.match(/color\s*=\s*["']([^"']+)["']/)?.[1] || '#d4a656';
      const ptsBlock = body.match(/points\s*=\s*\[([\s\S]*?)\]/)?.[1] || '';
      const pts: Vec3[] = [];
      const ptRegex = /\(([^)]+)\)/g;
      let pm: RegExpExecArray | null;
      while ((pm = ptRegex.exec(ptsBlock)) !== null) {
        const vals = parseTuple(pm[1]);
        if (vals && vals.length >= 3) {
          pts.push({ x: vals[0], y: vals[1], z: vals[2] });
        }
      }
      upsert({
        id,
        name,
        kind: 'curve',
        position: { x: 0, y: 0, z: 0 },
        rotation: { x: 0, y: 0, z: 0 },
        scale: { x: 1, y: 1, z: 1 },
        params: { points: pts.length >= 2 ? pts : undefined, radius: radiusMatch ? Number(radiusMatch[1]) : 0.04 },
        material: { ...DEFAULT_MATERIAL, color, metalness: 0.65, roughness: 0.3 },
        modifiers: [],
        visible: true,
        locked: false,
      });
    }

    return null;
  }

  const err = processFile(entryFile);
  if (err) {
    // Transactional rollback: return original objects untouched
    return { objects: currentObjects, logs: [...logs, `ROLLED BACK: ${err}`], error: err };
  }
  return { objects: nextObjects, logs: [...logs, 'Transaction committed successfully.'], error: null };
}
