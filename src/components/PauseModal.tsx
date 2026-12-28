interface PauseModalProps {
  money: number;
  averageRating: number;
  onResume: () => void;
  onRestart: () => void;
  onTitle: () => void;
}

export function PauseModal({ money, averageRating, onResume, onRestart, onTitle }: PauseModalProps) {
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
      </div>
    </div>
  );
}
