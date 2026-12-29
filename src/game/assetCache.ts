/**
 * Persistent client-side IndexedDB cache for Hotel3D binary assets (GLBs/textures).
 * Keyed by stable URL and validated via SHA-256 hash from `/assets/manifest.json`.
 * Never uses `localStorage` for binary data.
 */

export interface AssetManifestEntry {
  path: string;
  url: string;
  sizeBytes: number;
  sha256: string;
  mimeType: string;
}

export interface AssetManifest {
  schemaVersion: number;
  hashAlgorithm: string;
  assetCount: number;
  totalBytes: number;
  assets: Record<string, AssetManifestEntry>;
}

// Version in the name: a rename drops the whole stale binary cache in one go.
// Bumped whenever shipped binaries change meaning: opening the store deletes the older
// databases, so a browser can never keep serving a model from a previous build.
const DB_NAME = 'hotel3d_asset_cache_v3';
const LEGACY_DB_NAMES = ['hotel3d_asset_cache', 'hotel3d_asset_cache_v2'];
const STORE_NAME = 'binaries';
const DB_VERSION = 1;

function openCacheDB(): Promise<IDBDatabase | null> {
  if (typeof indexedDB === 'undefined') return Promise.resolve(null);
  for (const old of LEGACY_DB_NAMES) indexedDB.deleteDatabase(old);
  return new Promise((resolve) => {
    try {
      const req = indexedDB.open(DB_NAME, DB_VERSION);
      req.onupgradeneeded = () => {
        const db = req.result;
        if (!db.objectStoreNames.contains(STORE_NAME)) {
          db.createObjectStore(STORE_NAME);
        }
      };
      req.onsuccess = () => resolve(req.result);
      req.onerror = () => resolve(null);
    } catch {
      resolve(null);
    }
  });
}

let manifestPromise: Promise<AssetManifest | null> | null = null;

export function loadAssetManifest(): Promise<AssetManifest | null> {
  if (!manifestPromise) {
    manifestPromise = fetch('/assets/manifest.json', { cache: 'no-cache' })
      .then((res) => (res.ok ? (res.json() as Promise<AssetManifest>) : null))
      .catch(() => null);
  }
  return manifestPromise;
}

interface CachedRecord {
  sha256: string;
  blob: ArrayBuffer;
  cachedAt: number;
}

export async function fetchCachedAssetBuffer(url: string): Promise<ArrayBuffer> {
  const manifest = await loadAssetManifest();
  const rel = url.replace(/^\/assets\//, '');
  const entry = manifest?.assets?.[rel];

  const db = await openCacheDB();
  if (db && entry) {
    const cached = await new Promise<CachedRecord | null>((resolve) => {
      try {
        const tx = db.transaction(STORE_NAME, 'readonly');
        const req = tx.objectStore(STORE_NAME).get(url);
        req.onsuccess = () => resolve((req.result as CachedRecord) ?? null);
        req.onerror = () => resolve(null);
      } catch {
        resolve(null);
      }
    });
    if (cached && cached.sha256 === entry.sha256 && cached.blob.byteLength === entry.sizeBytes) {
      return cached.blob;
    }
  }

  const res = await fetch(url);
  if (!res.ok) throw new Error(`Failed to fetch asset ${url}: ${res.status}`);
  const buffer = await res.arrayBuffer();

  if (db && entry) {
    try {
      const record: CachedRecord = { sha256: entry.sha256, blob: buffer, cachedAt: Date.now() };
      const tx = db.transaction(STORE_NAME, 'readwrite');
      tx.objectStore(STORE_NAME).put(record, url);
    } catch {
      // Ignore quota / eviction errors gracefully
    }
  }
  return buffer;
}
