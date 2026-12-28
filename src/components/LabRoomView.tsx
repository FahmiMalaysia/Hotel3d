import { useEffect, useRef, useState, type PointerEvent as ReactPointerEvent } from 'react';
import { ArrowLeft } from 'lucide-react';
import { LabRoomEngine } from '../game/LabRoomEngine';
import { LAB_PALETTE_HEX, LAB_STANDARDS } from '../game/labStandards';

interface LabRoomViewProps {
  onExitLab: () => void;
}

export function LabRoomView({ onExitLab }: LabRoomViewProps) {
  const mountRef = useRef<HTMLDivElement>(null);
  const engineRef = useRef<LabRoomEngine | null>(null);
  const joyBaseRef = useRef<HTMLDivElement>(null);
  const joyPointerId = useRef<number | null>(null);
  const [joyKnob, setJoyKnob] = useState({ x: 0, y: 0 });
  const [stats, setStats] = useState({ meshes: 6, triangles: 72 });
  const [showTouch, setShowTouch] = useState(() => {
    if (typeof window === 'undefined') return false;
    return 'ontouchstart' in window || navigator.maxTouchPoints > 0 || window.innerWidth <= 900;
  });

  useEffect(() => {
    document.body.dataset.state = 'lab-step-1';
    const el = mountRef.current;
    if (!el) return;

    const engine = new LabRoomEngine(el);
    engineRef.current = engine;
    setStats(engine.getRoomInfo());

    const onResize = () => {
      if (window.innerWidth <= 900) setShowTouch(true);
    };
    window.addEventListener('resize', onResize);

    return () => {
      window.removeEventListener('resize', onResize);
      engine.dispose();
      engineRef.current = null;
    };
  }, []);

  const updateJoy = (clientX: number, clientY: number) => {
    const base = joyBaseRef.current;
    if (!base) return;
    const rect = base.getBoundingClientRect();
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
    engineRef.current?.setTouchMove(dx / maxR, -dy / maxR);
  };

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
    engineRef.current?.setTouchMove(0, 0);
  };

  return (
    <div
      className="relative w-full h-full overflow-hidden"
      style={{ backgroundColor: LAB_PALETTE_HEX.stoneGray }}
    >
      <div ref={mountRef} className="absolute inset-0 w-full h-full" />

      {/* Top minimal step indicator + exit back to main Hotel game */}
      <div className="fixed top-3 left-3 right-3 flex items-start justify-between gap-2 pointer-events-none z-10">
        <div
          className="px-3 py-2 rounded-lg border text-xs leading-snug shadow-md"
          style={{
            backgroundColor: 'rgba(107, 112, 117, 0.9)',
            borderColor: LAB_PALETTE_HEX.brassGold,
            color: LAB_PALETTE_HEX.creamWarm,
          }}
        >
          <div className="font-display font-bold text-sm">
            Langkah 1 · Bilik Kosong
          </div>
          <div className="font-mono-num text-[11px] opacity-95 mt-0.5">
            {LAB_STANDARDS.roomWidth}m × {LAB_STANDARDS.roomLength}m × {LAB_STANDARDS.roomHeight}m · Tebal {LAB_STANDARDS.slabThickness}m
          </div>
          <div className="font-mono-num text-[11px] opacity-90">
            {stats.meshes} objek · {stats.triangles} segi tiga
          </div>
        </div>

        <button
          type="button"
          onClick={onExitLab}
          className="pointer-events-auto inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-xs font-semibold shadow-md cursor-pointer"
          style={{
            backgroundColor: LAB_PALETTE_HEX.sageGreen,
            color: LAB_PALETTE_HEX.creamWarm,
          }}
        >
          <ArrowLeft className="w-3.5 h-3.5" />
          Hotel Utama
        </button>
      </div>

      {/* Subtle bottom control hint (desktop) */}
      <div className="hidden sm:block fixed bottom-3 left-1/2 -translate-x-1/2 pointer-events-none z-10">
        <div
          className="px-3 py-1 rounded-md text-[11px] font-medium"
          style={{
            backgroundColor: 'rgba(107, 112, 117, 0.85)',
            color: LAB_PALETTE_HEX.creamWarm,
          }}
        >
          WASD / Anak Panah Jalan · Seret Skrin Lihat · 1 unit = 1 meter
        </div>
      </div>

      {/* Virtual joystick for touchscreens */}
      {showTouch && (
        <div
          ref={joyBaseRef}
          onPointerDown={handleJoyDown}
          onPointerMove={handleJoyMove}
          onPointerUp={handleJoyUp}
          onPointerCancel={handleJoyUp}
          aria-label="Kayu ria bilik ujian"
          className="fixed bottom-5 left-4 w-24 h-24 rounded-full border-2 flex items-center justify-center pointer-events-auto touch-none z-10"
          style={{
            backgroundColor: 'rgba(107, 112, 117, 0.52)',
            borderColor: LAB_PALETTE_HEX.creamWarm,
          }}
        >
          <div
            className="w-10 h-10 rounded-full border-2 pointer-events-none"
            style={{
              backgroundColor: LAB_PALETTE_HEX.brassGold,
              borderColor: LAB_PALETTE_HEX.creamWarm,
              transform: `translate(${joyKnob.x}px, ${joyKnob.y}px)`,
            }}
          />
        </div>
      )}
    </div>
  );
}
