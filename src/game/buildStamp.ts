/**
 * Build stamp + stale-cache sweeper.
 *
 * The guest is generated at runtime (canvas textures, no downloaded files), so a
 * wrong-looking NPC can only come from the browser running an OLD bundle or
 * serving an old entry out of Cache Storage / a leftover service worker. This
 * module makes that impossible to miss: every deploy carries a new build id, and
 * when the stored id differs the app wipes stale caches and reloads once.
 */

declare const __BUILD_ID__: string | undefined;

export const BUILD_ID: string =
  typeof __BUILD_ID__ !== 'undefined' && __BUILD_ID__ ? __BUILD_ID__ : 'dev';

const BUILD_KEY = 'hotel3d_build_id';
const RELOAD_FLAG = 'hotel3d_build_reloaded';

/** Wipes every Cache Storage bucket and unregisters old service workers. */
async function sweepCaches(): Promise<void> {
  try {
    if (typeof caches !== 'undefined') {
      const names = await caches.keys();
      await Promise.all(names.map((name) => caches.delete(name)));
    }
  } catch {
    /* cache API can be blocked in private mode - ignore */
  }
  try {
    if (typeof navigator !== 'undefined' && 'serviceWorker' in navigator) {
      const regs = await navigator.serviceWorker.getRegistrations();
      await Promise.all(regs.map((reg) => reg.unregister()));
    }
  } catch {
    /* ignore */
  }
}

/**
 * Call once at start-up. Returns the build id that was stored before this load
 * (or null on a first visit), which is handy for logging.
 */
export async function assertFreshBuild(): Promise<string | null> {
  if (typeof window === 'undefined' || typeof localStorage === 'undefined') return null;

  let stored: string | null = null;
  try {
    stored = localStorage.getItem(BUILD_KEY);
  } catch {
    return null;
  }

  if (stored === BUILD_ID) {
    sessionStorage.removeItem(RELOAD_FLAG);
    return stored;
  }

  // Different build: throw away anything the previous build cached.
  await sweepCaches();
  try {
    localStorage.setItem(BUILD_KEY, BUILD_ID);
  } catch {
    /* ignore quota errors */
  }

  // One forced reload so the browser fetches index.html + hashed chunks again.
  // The session flag stops a reload loop if a proxy keeps serving the old page.
  try {
    if (stored && !sessionStorage.getItem(RELOAD_FLAG)) {
      sessionStorage.setItem(RELOAD_FLAG, BUILD_ID);
      window.location.reload();
    }
  } catch {
    /* ignore */
  }

  // eslint-disable-next-line no-console
  console.info(`[hotel3d] build ${BUILD_ID} (was ${stored ?? 'none'}) - caches swept`);
  return stored;
}

/** Exposed for quick checks in the browser console. */
export function installBuildProbe(): void {
  if (typeof window === 'undefined') return;
  (window as unknown as { hotelBuild?: string }).hotelBuild = BUILD_ID;
  // eslint-disable-next-line no-console
  console.info(`[hotel3d] build ${BUILD_ID}`);
}
