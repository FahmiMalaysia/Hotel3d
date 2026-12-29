/**
 * Asset URL helper — one place that decides how a static asset is fetched.
 *
 * Why: the browser (and Vercel's CDN) happily reuse a GLB at a URL that never
 * changes, so a deployed model can be invisible for days behind an old copy —
 * exactly why "the old bed / the old chair" kept loading after a rebuild shipped.
 * Every asset URL now carries the build id, so a new deploy can never inherit an
 * old file.
 */

declare const __BUILD_ID__: string | undefined;

export const ASSET_BUILD_ID: string =
  typeof __BUILD_ID__ !== 'undefined' && __BUILD_ID__ ? __BUILD_ID__ : 'dev';

/** `/assets/x.glb` -> `/assets/x.glb?v=<build>`. Absolute URLs are left alone. */
export function assetUrl(path: string): string {
  if (!path || /^(?:https?:)?\/\//.test(path) || path.startsWith('data:')) return path;
  const stamp = `v=${encodeURIComponent(ASSET_BUILD_ID)}`;
  return path.includes('?') ? `${path}&${stamp}` : `${path}?${stamp}`;
}
