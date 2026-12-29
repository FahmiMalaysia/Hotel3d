import { useEffect, useState } from 'react';
import { Activity, Maximize2, Minimize2 } from 'lucide-react';
import { PerfPanel } from './PerfPanel';

interface PauseModalProps {
  money: number;
  averageRating: number;
  onResume: () => void;
  onRestart: () => void;
  onTitle: () => void;
}

export function PauseModal({ money, averageRating, onResume, onRestart, onTitle }: PauseModalProps) {
  const [isFullscreen, setIsFullscreen] = useState<boolean>(() => Boolean(document.fullscreenElement));
  const [showPerf, setShowPerf] = useState(false);

  useEffect(() => {
    const onFsChange = () => setIsFullscreen(Boolean(document.fullscreenElement));
    document.addEventListener('fullscreenchange', onFsChange);
    return () => document.removeEventListener('fullscreenchange', onFsChange);
  }, []);

  const toggleFullscreen = async () => {
    try {
      if (document.fullscreenElement) {
        await document.exitFullscreen();
      } else {
        await document.documentElement.requestFullscreen();
      }
    } catch {
      // Ignore fullscreen permission/support errors in restricted browsers
    }
  };

  return (
    <div
      className="fixed inset-0 z-40 flex items-center justify-center p-4 pointer-events-auto"
      style={{ backgroundColor: 'rgba(18, 16, 14, 0.72)' }}
    >
      {showPerf ? (
        <PerfPanel onClose={() => setShowPerf(false)} />
      ) : (
      <div className="w-full max-w-sm bg-[#faf8f4] text-stone-900 rounded-xl shadow-2xl border border-stone-300 p-6">
        <h2 className="font-display text-2xl font-bold tracking-tight">Permainan Dijeda</h2>
        <div className="mt-4 grid grid-cols-2 gap-3 text-sm">
          <div className="bg-stone-100 rounded-lg p-3">
            <div className="text-xs text-stone-500">Duit</div>
            <div className="font-mono-num text-lg font-semibold text-emerald-700">RM {money}</div>
          </div>
          <div className="bg-stone-100 rounded-lg p-3">
            <div className="text-xs text-stone-500">Purata Rating</div>
            <div className="font-mono-num text-lg font-semibold text-amber-600">★ {averageRating.toFixed(1)}</div>
          </div>
        </div>

        <div className="mt-5 flex flex-col gap-2.5">
          <button
            type="button"
            onClick={onResume}
            className="w-full py-2.5 px-4 bg-emerald-600 hover:bg-emerald-500 text-white font-semibold rounded-lg transition-colors cursor-pointer"
          >
            Sambung
          </button>
          <button
            type="button"
            onClick={toggleFullscreen}
            className="w-full py-2.5 px-4 bg-stone-200 hover:bg-stone-300 text-stone-800 font-medium rounded-lg transition-colors cursor-pointer flex items-center justify-center gap-2"
          >
            {isFullscreen ? <Minimize2 className="w-4 h-4" /> : <Maximize2 className="w-4 h-4" />}
            {isFullscreen ? 'Keluar Skrin Penuh' : 'Skrin Penuh'}
          </button>
          <button
            type="button"
            onClick={() => setShowPerf(true)}
            className="w-full py-2.5 px-4 bg-stone-800 hover:bg-stone-700 text-white font-medium rounded-lg transition-colors cursor-pointer flex items-center justify-center gap-2"
          >
            <Activity className="w-4 h-4" />
            Semakan Prestasi (CPU / GPU / Draw Call)
          </button>
          <button
            type="button"
            onClick={onRestart}
            className="w-full py-2.5 px-4 bg-stone-200 hover:bg-stone-300 text-stone-800 font-medium rounded-lg transition-colors cursor-pointer"
          >
            Mula Semula
          </button>
          <button
            type="button"
            onClick={onTitle}
            className="w-full py-2 px-4 text-stone-600 hover:text-stone-900 font-medium rounded-lg transition-colors cursor-pointer"
          >
            Skrin Utama
          </button>
        </div>
        <p className="mt-3 text-[11px] text-stone-500 leading-snug">
          Rasa lag? Buka Semakan Prestasi: ia tunjuk FPS, masa CPU/GPU, draw call, triangle, memori tekstur
          dan bilik mana yang paling berat — ada butang “Salin laporan”.
        </p>
      </div>
      )}
    </div>
  );
}
