import { useState } from 'react';

interface PauseModalProps {
  money: number;
  averageRating: number;
  onResume: () => void;
  onRestart: () => void;
  onTitle: () => void;
}

export function PauseModal({ money, averageRating, onResume, onRestart, onTitle }: PauseModalProps) {
  // F2: restart used to wipe the save instantly — now it asks first.
  const [confirmingRestart, setConfirmingRestart] = useState(false);
  return (
    <div
      className="fixed inset-0 z-40 flex items-center justify-center p-4 pointer-events-auto"
      style={{ backgroundColor: 'rgba(18, 16, 14, 0.72)' }}
    >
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

        {confirmingRestart ? (
          <div className="mt-5 rounded-lg border border-red-200 bg-red-50 p-3">
            <p className="text-sm font-medium text-red-800">
              Padam kemajuan semasa & mula dari RM 450? Tindakan ini tidak boleh dibatalkan.
            </p>
            <div className="mt-3 grid grid-cols-2 gap-2">
              <button
                type="button"
                onClick={() => setConfirmingRestart(false)}
                className="py-2 px-3 bg-stone-200 hover:bg-stone-300 text-stone-800 font-medium rounded-lg transition-colors cursor-pointer"
              >
                Batal
              </button>
              <button
                type="button"
                onClick={onRestart}
                className="py-2 px-3 bg-red-600 hover:bg-red-500 text-white font-semibold rounded-lg transition-colors cursor-pointer"
              >
                Ya, Mula Semula
              </button>
            </div>
          </div>
        ) : (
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
              onClick={() => setConfirmingRestart(true)}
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
        )}
      </div>
    </div>
  );
}
