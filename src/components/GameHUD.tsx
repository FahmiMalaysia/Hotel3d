import { useRef, useState, type PointerEvent as ReactPointerEvent } from 'react';
import {
  Camera,
  Flashlight,
  Hand,
  Map as MapIcon,
  Package,
  Pause,
  RotateCw,
  Smartphone,
  Volume2,
  VolumeX,
} from 'lucide-react';
import type {
  GameState,
  InteractionPrompt,
  ToastNotice,
} from '../game/types';

interface GameHUDProps {
  state: GameState;
  prompt: InteractionPrompt | null;
  cleanProgress: number;
  toast: ToastNotice | null;
  muted: boolean;
  showTouchControls: boolean;
  shutterFlash: boolean;
  currentZoneLabel: string;
  onSelectSlot: (slot: 0 | 1 | 2 | 3) => void;
  onToggleFlashlight: () => void;
  onCapturePhoto: () => void;
  onOpenMap: () => void;
  onToggleMute: () => void;
  onToggleTouch: () => void;
  onPause: () => void;
  onTouchMove: (dx: number, dy: number) => void;
  onInteractDown: () => void;
  onInteractUp: () => void;
  onPickupMove: () => void;
  onRotateAxis: (axis: 'x' | 'y' | 'z') => void;
}

export function GameHUD({
  state,
  prompt,
  cleanProgress,
  toast,
  muted,
  showTouchControls,
  shutterFlash,
  currentZoneLabel,
  onSelectSlot,
  onToggleFlashlight,
  onCapturePhoto,
  onOpenMap,
  onToggleMute,
  onToggleTouch,
  onPause,
  onTouchMove,
  onInteractDown,
  onInteractUp,
  onPickupMove,
  onRotateAxis,
}: GameHUDProps) {
  const joyBaseRef = useRef<HTMLDivElement>(null);
  const joyPointerId = useRef<number | null>(null);
  const [joyKnob, setJoyKnob] = useState({ x: 0, y: 0 });

  const activeMissions = state.missions.filter((m) => !m.completed).slice(0, 2);
  const isCameraActive = state.activeSlot === 0;
  const isFlashlightSlot = state.activeSlot === 1;
  const holdingObject =
    state.inventory[state.activeSlot].kind === 'box' ||
    state.inventory[state.activeSlot].kind === 'prop';

  const handleJoyDown = (e: ReactPointerEvent<HTMLDivElement>) => {
    e.stopPropagation();
    if (joyPointerId.current !== null) return;
    joyPointerId.current = e.pointerId;
    e.currentTarget.setPointerCapture(e.pointerId);
    updateJoy(e.clientX, e.clientY);
  };

  const handleJoyMove = (e: ReactPointerEvent<HTMLDivElement>) => {
    if (e.pointerId !== joyPointerId.current) return;
    e.stopPropagation();
    updateJoy(e.clientX, e.clientY);
  };

  const handleJoyUp = (e: ReactPointerEvent<HTMLDivElement>) => {
    if (e.pointerId !== joyPointerId.current) return;
    e.stopPropagation();
    joyPointerId.current = null;
    setJoyKnob({ x: 0, y: 0 });
    onTouchMove(0, 0);
  };

  const updateJoy = (clientX: number, clientY: number) => {
    const el = joyBaseRef.current;
    if (!el) return;
    const rect = el.getBoundingClientRect();
    const cx = rect.left + rect.width / 2;
    const cy = rect.top + rect.height / 2;
    const maxR = rect.width * 0.36;
    let dx = clientX - cx;
    let dy = clientY - cy;
    const dist = Math.hypot(dx, dy);
    if (dist > maxR) {
      dx = (dx / dist) * maxR;
      dy = (dy / dist) * maxR;
    }
    setJoyKnob({ x: dx, y: dy });
    onTouchMove(dx / maxR, -dy / maxR);
  };

  const ringRadius = 21;
  const ringCirc = 2 * Math.PI * ringRadius;
  const ringOffset = ringCirc * (1 - Math.max(0, Math.min(1, cleanProgress)));

  return (
    <div className="fixed inset-0 z-10 pointer-events-none">
      {/* Camera shutter white flash */}
      {shutterFlash && (
        <div
          className="fixed inset-0 z-50 pointer-events-none"
          style={{ backgroundColor: 'rgba(255,255,255,0.78)' }}
        />
      )}

      {/* Subtle camera viewfinder brackets when Slot 1 (Kamera) is active */}
      {isCameraActive && (
        <div className="fixed inset-0 pointer-events-none flex items-center justify-center">
          <div className="relative w-[min(74vw,560px)] h-[min(48vh,320px)]">
            <span className="absolute top-0 left-0 w-6 h-6 border-t-2 border-l-2 border-white/45" />
            <span className="absolute top-0 right-0 w-6 h-6 border-t-2 border-r-2 border-white/45" />
            <span className="absolute bottom-0 left-0 w-6 h-6 border-b-2 border-l-2 border-white/45" />
            <span className="absolute bottom-0 right-0 w-6 h-6 border-b-2 border-r-2 border-white/45" />
            <div className="hidden sm:block absolute -bottom-5 left-1/2 -translate-x-1/2 text-[11px] font-medium text-white/75 whitespace-nowrap drop-shadow">
              Kamera · {currentZoneLabel} · Ruang / Foto
            </div>
          </div>
        </div>
      )}

      {/* Top Row: Non-overlapping Left Stats/Missions + Right Compact Icon Controls */}
      <div className="fixed top-2.5 left-2.5 right-2.5 sm:top-4 sm:left-4 sm:right-4 flex items-start justify-between gap-2 pointer-events-none">
        {/* Top-Left: Cash, Rating, Day & Check-out / Setup Missions */}
        <div className="min-w-0 max-w-[235px] sm:max-w-xs space-y-1.5">
          <div
            className="inline-flex items-center gap-2 sm:gap-3 px-2.5 sm:px-3.5 py-1.5 sm:py-2 rounded-lg text-amber-50 shadow-md border border-white/15"
            style={{ backgroundColor: 'rgba(24, 21, 18, 0.86)' }}
          >
            <div>
              <div className="text-[9px] sm:text-[10px] uppercase tracking-wider text-amber-200/75 leading-none">
                Duit
              </div>
              <div className="font-mono-num text-sm sm:text-lg font-bold text-emerald-300 leading-tight whitespace-nowrap">
                RM {state.money}
              </div>
            </div>
            <div className="w-px h-6 sm:h-7 bg-white/15" />
            <div>
              <div className="text-[9px] sm:text-[10px] uppercase tracking-wider text-amber-200/75 leading-none">
                Rating
              </div>
              <div className="font-mono-num text-sm sm:text-lg font-bold text-amber-300 leading-tight whitespace-nowrap">
                ★ {state.averageRating.toFixed(1)}
              </div>
            </div>
            <div className="hidden sm:block w-px h-7 bg-white/15" />
            <div className="hidden sm:block">
              <div className="text-[10px] uppercase tracking-wider text-amber-200/75 leading-none">
                Lokasi
              </div>
              <div className="text-sm font-semibold text-white leading-tight whitespace-nowrap">
                {currentZoneLabel}
              </div>
            </div>
          </div>

          {/* Missions appear at top-left (section 9.1) */}
          {activeMissions.length > 0 && (
            <div
              className="px-2.5 sm:px-3 py-1.5 sm:py-2 rounded-lg text-amber-50 border border-amber-300/25 shadow-md space-y-1"
              style={{ backgroundColor: 'rgba(24, 21, 18, 0.84)' }}
            >
              <div className="text-[9px] sm:text-[10px] font-semibold uppercase tracking-wider text-amber-300 flex items-center justify-between gap-2">
                <span>Misi</span>
                <span className="sm:hidden text-amber-100/80 font-medium normal-case">{currentZoneLabel}</span>
              </div>
              {activeMissions.map((m) => (
                <div key={m.id} className="text-[11px] sm:text-xs leading-snug text-stone-100">
                  {m.title}
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Top-Right: Compact Square Icon Controls */}
        <div className="flex items-center gap-1 sm:gap-1.5 shrink-0 pointer-events-auto">
          <button
            type="button"
            tabIndex={-1}
            aria-label="Pelan Lantai"
            title="Pelan Lantai (M)"
            onClick={(e) => {
              e.currentTarget.blur();
              onOpenMap();
            }}
            className="w-9 h-9 sm:w-10 sm:h-10 flex items-center justify-center rounded-lg border border-white/15 text-amber-50 hover:bg-stone-700 cursor-pointer"
            style={{ backgroundColor: 'rgba(24, 21, 18, 0.86)' }}
          >
            <MapIcon className="w-4 h-4" />
          </button>
          <button
            type="button"
            tabIndex={-1}
            aria-label="Kawalan Sentuh"
            title="Tunjuk / Sorok Kawalan Sentuh"
            onClick={(e) => {
              e.currentTarget.blur();
              onToggleTouch();
            }}
            className={`w-9 h-9 sm:w-10 sm:h-10 flex items-center justify-center rounded-lg border cursor-pointer ${
              showTouchControls
                ? 'border-emerald-400 text-emerald-300'
                : 'border-white/15 text-amber-50 hover:bg-stone-700'
            }`}
            style={{ backgroundColor: 'rgba(24, 21, 18, 0.86)' }}
          >
            <Smartphone className="w-4 h-4" />
          </button>
          <button
            type="button"
            tabIndex={-1}
            aria-label={muted ? 'Buka Bunyi' : 'Senyapkan Bunyi'}
            title="Bunyi"
            onClick={(e) => {
              e.currentTarget.blur();
              onToggleMute();
            }}
            className="w-9 h-9 sm:w-10 sm:h-10 flex items-center justify-center rounded-lg border border-white/15 text-amber-50 hover:bg-stone-700 cursor-pointer"
            style={{ backgroundColor: 'rgba(24, 21, 18, 0.86)' }}
          >
            {muted ? <VolumeX className="w-4 h-4" /> : <Volume2 className="w-4 h-4" />}
          </button>
          <button
            type="button"
            tabIndex={-1}
            aria-label="Jeda Permainan"
            title="Jeda (P / Esc)"
            onClick={(e) => {
              e.currentTarget.blur();
              onPause();
            }}
            className="w-9 h-9 sm:w-10 sm:h-10 flex items-center justify-center rounded-lg border border-white/15 text-amber-50 hover:bg-stone-700 cursor-pointer"
            style={{ backgroundColor: 'rgba(24, 21, 18, 0.86)' }}
          >
            <Pause className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Transient Notification Toast */}
      {toast && (
        <div
          className={`fixed top-20 left-1/2 -translate-x-1/2 max-w-[90vw] px-4 py-2 rounded-lg text-xs sm:text-sm font-medium shadow-lg border ${
            toast.tone === 'good'
              ? 'border-emerald-400/50 text-emerald-50'
              : toast.tone === 'warn'
              ? 'border-amber-400/60 text-amber-100'
              : 'border-white/20 text-white'
          }`}
          style={{
            backgroundColor:
              toast.tone === 'good'
                ? 'rgba(20, 83, 45, 0.92)'
                : toast.tone === 'warn'
                ? 'rgba(120, 53, 15, 0.92)'
                : 'rgba(28, 25, 23, 0.9)',
          }}
        >
          {toast.text}
        </div>
      )}

      {/* Center Crosshair + Radial Hold-E Progress Ring + Prompt */}
      {/* Crosshair: pinned dead-centre. The dot must NEVER move or grow - only
          its colour changes when something is actionable (amber = usable). */}
      <div className="fixed inset-0 pointer-events-none">
        <div className="absolute left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2">
        <div className="relative w-12 h-12 flex items-center justify-center">
          {cleanProgress > 0 && (
            <svg viewBox="0 0 52 52" className="absolute inset-0 w-12 h-12 -rotate-90">
              <circle cx="26" cy="26" r={ringRadius} fill="none" stroke="rgba(255,255,255,0.28)" strokeWidth="4" />
              <circle
                cx="26"
                cy="26"
                r={ringRadius}
                fill="none"
                stroke="#34d399"
                strokeWidth="4"
                strokeDasharray={ringCirc}
                strokeDashoffset={ringOffset}
                strokeLinecap="round"
              />
            </svg>
          )}
          <div
            className={`w-2 h-2 rounded-full border border-black/40 ${
              prompt && !prompt.cannotClean ? 'bg-amber-300' : 'bg-white'
            }`}
          />
        </div>

        </div>
        {prompt && (
          <div
            className="absolute left-1/2 top-1/2 mt-7 -translate-x-1/2 px-3 py-1.5 rounded-lg text-center shadow-lg border border-white/15"
            style={{ backgroundColor: 'rgba(22, 19, 16, 0.88)' }}
          >
            <div className="flex items-center justify-center gap-2 text-xs sm:text-sm font-semibold text-white whitespace-nowrap">
              <span
                className={`px-1.5 py-0.5 rounded text-[11px] font-bold ${
                  prompt.cannotClean
                    ? 'bg-red-600 text-white'
                    : 'bg-amber-400 text-stone-950'
                }`}
              >
                {prompt.keyLabel}
              </span>
              <span>{prompt.label}</span>
            </div>
            {prompt.sublabel && (
              <div className="text-[11px] text-amber-100/80 mt-0.5 whitespace-nowrap">
                {prompt.sublabel}
              </div>
            )}
          </div>
        )}
      </div>

      {/* 3-Axis Rotate Bar (X, Y, Z) visible whenever holding an object on desktop & mobile */}
      {holdingObject && (
        <div
          className="fixed bottom-[152px] sm:bottom-[82px] left-1/2 -translate-x-1/2 flex items-center gap-1.5 px-2 py-1.5 rounded-lg border border-amber-400/40 shadow-lg pointer-events-auto"
          style={{ backgroundColor: 'rgba(24, 21, 18, 0.88)' }}
        >
          <RotateCw className="w-3.5 h-3.5 text-amber-300 shrink-0 mr-0.5" />
          {(['x', 'y', 'z'] as const).map((axis) => (
            <button
              key={axis}
              type="button"
              tabIndex={-1}
              aria-label={`Pusing paksi ${axis.toUpperCase()}`}
              onClick={(e) => {
                e.currentTarget.blur();
                onRotateAxis(axis);
              }}
              className="w-9 h-8 rounded border border-white/25 bg-stone-800 hover:bg-amber-400 hover:text-stone-950 text-amber-100 text-xs font-bold uppercase transition-colors cursor-pointer active:scale-95"
            >
              {axis}
            </button>
          ))}
        </div>
      )}

      {/* Bottom-Center: 4-Slot Inventory Bar (section 7.8) */}
      <div className="fixed bottom-3 left-1/2 -translate-x-1/2 flex items-center gap-1.5 pointer-events-auto">
        {state.inventory.map((slot) => {
          const active = state.activeSlot === slot.index;
          return (
            <button
              key={slot.index}
              type="button"
              tabIndex={-1}
              onClick={(e) => {
                e.currentTarget.blur();
                if (slot.index === 1 && active) {
                  onToggleFlashlight();
                } else {
                  onSelectSlot(slot.index);
                  if (slot.index === 1) onToggleFlashlight();
                }
              }}
              aria-label={`Slot ${slot.index + 1}: ${slot.label}`}
              className={`relative w-[68px] sm:w-[82px] h-[54px] sm:h-[58px] rounded-lg border flex flex-col items-center justify-center gap-0.5 px-1 transition-colors cursor-pointer ${
                active
                  ? 'border-amber-400 text-amber-200'
                  : 'border-white/20 text-stone-200 hover:border-white/40'
              }`}
              style={{
                backgroundColor: active
                  ? 'rgba(56, 46, 32, 0.92)'
                  : 'rgba(24, 21, 18, 0.82)',
              }}
            >
              <span className="absolute top-0.5 left-1.5 text-[10px] font-mono-num text-white/60">
                {slot.index + 1}
              </span>
              {slot.kind === 'camera' && <Camera className="w-4 h-4" />}
              {slot.kind === 'flashlight' && (
                <Flashlight
                  className={`w-4 h-4 ${state.flashlightOn ? 'text-amber-300' : ''}`}
                />
              )}
              {(slot.kind === 'box' || slot.kind === 'prop') && (
                <Package className="w-4 h-4 text-emerald-300" />
              )}
              <span className="text-[10px] font-medium max-w-full truncate leading-tight">
                {slot.kind === 'flashlight' ? (
                  state.flashlightOn ? (
                    'Suluh ON'
                  ) : (
                    <>
                      <span className="sm:hidden">Suluh</span>
                      <span className="hidden sm:inline">{slot.label}</span>
                    </>
                  )
                ) : (
                  slot.label
                )}
              </span>
            </button>
          );
        })}
      </div>

      {/* Touchscreen Virtual Joystick (Bottom-Left) */}
      {showTouchControls && (
        <div
          ref={joyBaseRef}
          onPointerDown={handleJoyDown}
          onPointerMove={handleJoyMove}
          onPointerUp={handleJoyUp}
          onPointerCancel={handleJoyUp}
          aria-label="Kayu ria pergerakan"
          className="fixed bottom-20 sm:bottom-6 left-4 sm:left-6 w-28 h-28 rounded-full border-2 border-white/30 flex items-center justify-center pointer-events-auto touch-none"
          style={{ backgroundColor: 'rgba(24, 21, 18, 0.52)' }}
        >
          <div
            className="w-12 h-12 rounded-full bg-amber-300/85 border-2 border-white shadow-md pointer-events-none"
            style={{
              transform: `translate(${joyKnob.x}px, ${joyKnob.y}px)`,
            }}
          />
        </div>
      )}

      {/* Touchscreen / Quick Action Buttons (Bottom-Right) */}
      {showTouchControls && (
        <div className="fixed bottom-20 sm:bottom-6 right-4 sm:right-6 flex flex-col items-end gap-2 pointer-events-auto">
          <div className="flex items-center gap-2">
            {prompt?.canPickupMove && (
              <button
                type="button"
                tabIndex={-1}
                onClick={onPickupMove}
                aria-label="Alih barang"
                className="w-12 h-12 rounded-full border border-white/30 text-white flex items-center justify-center text-xs font-bold active:scale-95 cursor-pointer"
                style={{ backgroundColor: 'rgba(24, 21, 18, 0.78)' }}
              >
                <Hand className="w-5 h-5" />
              </button>
            )}
            {isCameraActive && (
              <button
                type="button"
                tabIndex={-1}
                onClick={onCapturePhoto}
                aria-label="Ambil gambar"
                className="w-14 h-14 rounded-full bg-white text-stone-900 border-4 border-stone-400 flex items-center justify-center shadow-lg active:scale-95 cursor-pointer"
              >
                <Camera className="w-6 h-6" />
              </button>
            )}
            {isFlashlightSlot && (
              <button
                type="button"
                tabIndex={-1}
                onClick={onToggleFlashlight}
                aria-label="Tukar lampu suluh"
                className={`w-14 h-14 rounded-full border-2 flex items-center justify-center shadow-lg active:scale-95 cursor-pointer ${
                  state.flashlightOn
                    ? 'bg-amber-400 text-stone-950 border-white'
                    : 'bg-stone-900/85 text-amber-100 border-white/30'
                }`}
              >
                <Flashlight className="w-6 h-6" />
              </button>
            )}
          </div>

          <button
            type="button"
            tabIndex={-1}
            aria-label={prompt?.holdToClean ? 'Tahan E Bersihkan' : 'Butang Interaksi E'}
            onPointerDown={(e) => {
              e.stopPropagation();
              onInteractDown();
            }}
            onPointerUp={(e) => {
              e.stopPropagation();
              onInteractUp();
            }}
            onPointerCancel={onInteractUp}
            onPointerLeave={onInteractUp}
            className="w-16 h-16 rounded-full border-2 border-amber-300 text-stone-950 font-display text-xl font-extrabold shadow-lg active:scale-95 touch-none cursor-pointer"
            style={{ backgroundColor: 'rgba(251, 191, 36, 0.94)' }}
          >
            E
          </button>
        </div>
      )}
    </div>
  );
}
