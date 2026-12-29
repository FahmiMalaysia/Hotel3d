import { useCallback, useEffect, useRef, useState } from 'react';
import { GameHUD } from './components/GameHUD';
import { LabRoomView } from './components/LabRoomView';
import { MiniBlueprint } from './components/MiniBlueprint';
import { PauseModal } from './components/PauseModal';
import { TitleOverlay } from './components/TitleOverlay';
import { WindowsPC } from './components/WindowsPC';
import { soundEngine } from './game/audio';
import { assertFreshBuild, installBuildProbe } from './game/buildStamp';
import { EXTRA_ZONES, PLAYER_SPAWN, ROOM_ZONES, getRoomAt, isRoomId } from './game/floorPlan';
import { HotelEngine } from './game/HotelEngine';
import { createInitialGameState } from './game/rules';
import type {
  GameScreenState,
  GameState,
  InteractionPrompt,
  PlayerPose,
  ToastNotice,
} from './game/types';

// Bumped whenever the asset set changes: stale saves would resurrect props and
// models that no longer exist, so the old slot is deleted instead of migrated.
const SAVE_KEY = 'hotel_pengurus_save_v2';
const LEGACY_SAVE_KEYS = ['hotel_pengurus_save_v1'];

// Runs before React mounts: if this browser is still on an older build, wipe the
// stale caches and reload once (an old bundle is the only way a fixed NPC could
// keep looking broken after a deploy).
installBuildProbe();
void assertFreshBuild();

function loadSavedState(): GameState | null {
  try {
    for (const key of LEGACY_SAVE_KEYS) localStorage.removeItem(key);
    const raw = localStorage.getItem(SAVE_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as GameState;
    if (!parsed || typeof parsed.money !== 'number' || !parsed.rooms?.bilik_1) return null;
    return parsed;
  } catch {
    return null;
  }
}

function saveState(state: GameState): void {
  try {
    // Strip oversized data URLs only if storage is tight; keep up to 4 most recent photos
    const trimmed: GameState = {
      ...state,
      photos: state.photos.slice(0, 4),
    };
    localStorage.setItem(SAVE_KEY, JSON.stringify(trimmed));
  } catch {
    // Ignore storage quota errors gracefully
  }
}

export default function App() {
  const [labMode, setLabMode] = useState<boolean>(() => {
    if (typeof window === 'undefined') return false;
    return new URLSearchParams(window.location.search).get('mode') === 'lab';
  });

  const handleExitLab = useCallback(() => {
    if (typeof window !== 'undefined') {
      const url = new URL(window.location.href);
      url.searchParams.delete('mode');
      window.history.replaceState({}, '', url.toString());
    }
    setLabMode(false);
  }, []);

  if (labMode) {
    return <LabRoomView onExitLab={handleExitLab} />;
  }

  return <HotelGameApp />;
}

function HotelGameApp() {
  const mountRef = useRef<HTMLDivElement>(null);
  const engineRef = useRef<HotelEngine | null>(null);

  const initialSave = useRef<GameState | null>(null);
  if (initialSave.current === null && typeof window !== 'undefined') {
    initialSave.current = loadSavedState();
  }

  const [hasSave, setHasSave] = useState<boolean>(() => Boolean(initialSave.current));
  const [gameState, setGameState] = useState<GameState>(() =>
    initialSave.current ? initialSave.current : createInitialGameState()
  );
  const [screen, setScreen] = useState<GameScreenState>(() => {
    if (typeof window !== 'undefined') {
      const params = new URLSearchParams(window.location.search);
      if (params.get('autostart') === '1' || params.get('qa') === '1') return 'playing';
    }
    return 'title';
  });
  const [mapOpen, setMapOpen] = useState(false);
  const [prompt, setPrompt] = useState<InteractionPrompt | null>(null);
  const [cleanProgress, setCleanProgress] = useState(0);
  const [toast, setToast] = useState<ToastNotice | null>(null);
  const [muted, setMuted] = useState(false);
  const [shutterFlash, setShutterFlash] = useState(false);
  const [pose, setPose] = useState<PlayerPose>({
    x: PLAYER_SPAWN.x,
    z: PLAYER_SPAWN.z,
    yaw: PLAYER_SPAWN.yaw,
  });
  const touchUserToggledRef = useRef(false);
  const [showTouchControls, setShowTouchControls] = useState<boolean>(() => {
    if (typeof window === 'undefined') return false;
    return (
      'ontouchstart' in window ||
      navigator.maxTouchPoints > 0 ||
      window.innerWidth <= 900
    );
  });

  useEffect(() => {
    const onResize = () => {
      if (touchUserToggledRef.current) return;
      if (window.innerWidth <= 900) setShowTouchControls(true);
    };
    window.addEventListener('resize', onResize);
    return () => window.removeEventListener('resize', onResize);
  }, []);

  const toastTimerRef = useRef<number | null>(null);
  const showToast = useCallback((notice: ToastNotice) => {
    setToast(notice);
    if (toastTimerRef.current) window.clearTimeout(toastTimerRef.current);
    toastTimerRef.current = window.setTimeout(() => setToast(null), 3200);
  }, []);

  const handleStateChange = useCallback((next: GameState) => {
    setGameState(next);
    saveState(next);
    setHasSave(true);
  }, []);

  // Sync document.body.dataset.state for testability & game shell hygiene
  useEffect(() => {
    document.body.dataset.state = screen === 'pc' ? 'playing' : screen;
    engineRef.current?.setScreenState(screen);
  }, [screen]);

  // Mount Three.js engine ONCE inside isolated ref container
  useEffect(() => {
    const el = mountRef.current;
    if (!el) return;

    const engine = new HotelEngine(el, gameState, {
      onStateChange: handleStateChange,
      onPromptChange: setPrompt,
      onCleanProgress: setCleanProgress,
      onOpenPC: () => setScreen('pc'),
      onToast: showToast,
      onPlayerPose: setPose,
      onFlashShutter: () => {
        setShutterFlash(true);
        window.setTimeout(() => setShutterFlash(false), 110);
      },
    });
    engineRef.current = engine;
    engine.setScreenState(screen);

    return () => {
      engine.dispose();
      engineRef.current = null;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Keep engine callbacks synced
  useEffect(() => {
    engineRef.current?.syncCallbacks({
      onStateChange: handleStateChange,
      onPromptChange: setPrompt,
      onCleanProgress: setCleanProgress,
      onOpenPC: () => setScreen('pc'),
      onToast: showToast,
      onPlayerPose: setPose,
      onFlashShutter: () => {
        setShutterFlash(true);
        window.setTimeout(() => setShutterFlash(false), 110);
      },
    });
  }, [handleStateChange, showToast]);

  // Global keyboard shortcuts (Title Enter/Space, Pause Esc/P, Map M, Mute Shift+M)
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (screen === 'title' && (e.code === 'Enter' || e.code === 'Space')) {
        e.preventDefault();
        setScreen('playing');
        return;
      }
      if (e.code === 'Escape') {
        if (mapOpen) {
          setMapOpen(false);
        } else if (screen === 'pc') {
          setScreen('playing');
        } else if (screen === 'playing') {
          setScreen('paused');
        } else if (screen === 'paused') {
          setScreen('playing');
        }
        return;
      }
      if (e.code === 'KeyP' && (screen === 'playing' || screen === 'paused')) {
        setScreen((s) => (s === 'playing' ? 'paused' : 'playing'));
        return;
      }
      if (e.code === 'KeyM' && screen === 'playing') {
        setMapOpen((v) => !v);
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [screen, mapOpen]);

  const handleStartNew = () => {
    const fresh = createInitialGameState();
    setGameState(fresh);
    saveState(fresh);
    setHasSave(true);
    engineRef.current?.applyExternalState(fresh);
    engineRef.current?.resetPlayerPosition();
    setScreen('playing');
  };

  const handleContinue = () => {
    setScreen('playing');
  };

  const handlePCStateUpdate = (next: GameState) => {
    setGameState(next);
    saveState(next);
    setHasSave(true);
    engineRef.current?.applyExternalState(next);
  };

  const zoneId = getRoomAt(pose.x, pose.z);
  const currentZoneLabel = isRoomId(zoneId)
    ? ROOM_ZONES[zoneId].label
    : EXTRA_ZONES.find((z) => z.id === zoneId)?.label ?? 'Lobi';

  return (
    <div className="relative w-full h-full overflow-hidden bg-[#1c1917]">
      {/* Isolated WebGL Canvas Container */}
      <div ref={mountRef} className="absolute inset-0 w-full h-full" />

      {screen === 'title' && (
        <TitleOverlay
          hasSave={hasSave}
          onStartNew={handleStartNew}
          onContinue={handleContinue}
        />
      )}

      {screen === 'playing' && (
        <GameHUD
          state={gameState}
          prompt={prompt}
          cleanProgress={cleanProgress}
          toast={toast}
          muted={muted}
          showTouchControls={showTouchControls}
          shutterFlash={shutterFlash}
          currentZoneLabel={currentZoneLabel}
          onSelectSlot={(slot) => engineRef.current?.selectSlot(slot)}
          onToggleFlashlight={() => engineRef.current?.toggleFlashlight()}
          onCapturePhoto={() => engineRef.current?.capturePhoto()}
          onOpenMap={() => setMapOpen(true)}
          onToggleMute={() => {
            const next = soundEngine.toggleMute();
            setMuted(next);
          }}
          onToggleTouch={() => {
            touchUserToggledRef.current = true;
            setShowTouchControls((v) => !v);
          }}
          onPause={() => setScreen('paused')}
          onTouchMove={(dx, dy) => engineRef.current?.setTouchMove(dx, dy)}
          onInteractDown={() => engineRef.current?.triggerInteractDown()}
          onInteractUp={() => engineRef.current?.triggerInteractUp()}
          onPickupMove={() => engineRef.current?.triggerPickupMove()}
          onRotateAxis={(axis) => engineRef.current?.triggerRotateAxis(axis)}
        />
      )}

      {mapOpen && screen === 'playing' && (
        <MiniBlueprint
          state={gameState}
          pose={pose}
          onClose={() => setMapOpen(false)}
        />
      )}

      {screen === 'pc' && (
        <WindowsPC
          state={gameState}
          onUpdateState={handlePCStateUpdate}
          onExitPC={() => setScreen('playing')}
        />
      )}

      {screen === 'paused' && (
        <PauseModal
          money={gameState.money}
          averageRating={gameState.averageRating}
          onResume={() => setScreen('playing')}
          onRestart={handleStartNew}
          onTitle={() => setScreen('title')}
        />
      )}
    </div>
  );
}
