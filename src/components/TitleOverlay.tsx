import { BUILD_ID } from '../game/buildStamp';

interface TitleOverlayProps {
  hasSave: boolean;
  onStartNew: () => void;
  onContinue: () => void;
}

export function TitleOverlay({ hasSave, onStartNew, onContinue }: TitleOverlayProps) {
  return (
    <div className="fixed inset-0 z-20 flex flex-col justify-between p-6 sm:p-12 pointer-events-none">
      {/* Subtle scrim strictly behind upper-left typography for clean contrast */}
      <div
        className="pointer-events-none fixed inset-0"
        style={{
          background:
            'linear-gradient(125deg, rgba(20,17,15,0.78) 0%, rgba(20,17,15,0.42) 45%, rgba(20,17,15,0.08) 100%)',
        }}
      />

      {/* Upper-left Title Lockup */}
      <div className="relative z-10 max-w-lg pt-2 sm:pt-8 pointer-events-auto">
        <div className="flex items-center gap-3.5 mb-5">
          {/* Bespoke inline SVG brass hotel room key emblem */}
          <svg
            viewBox="0 0 56 56"
            className="w-12 h-12 sm:w-14 sm:h-14 shrink-0"
            aria-hidden="true"
          >
            <rect x="2" y="2" width="52" height="52" rx="10" fill="#1e293b" stroke="#d4a656" strokeWidth="2.5" />
            <circle cx="22" cy="24" r="9" fill="none" stroke="#f6d58e" strokeWidth="3" />
            <circle cx="22" cy="24" r="3" fill="#d4a656" />
            <path d="M30 24h16v4h-3v4h-4v-4h-3v3h-3v-3h-3z" fill="#f6d58e" />
            <text
              x="28"
              y="46"
              textAnchor="middle"
              fill="#d4a656"
              fontSize="9"
              fontWeight="700"
              fontFamily="Plus Jakarta Sans, sans-serif"
              letterSpacing="1.5"
            >
              NO. 01
            </text>
          </svg>
          <div>
            <h1 className="font-display text-3xl sm:text-5xl font-extrabold tracking-tight text-amber-50 leading-none">
              Hotel Pengurus
            </h1>
            <p className="mt-1.5 text-sm sm:text-base font-medium text-amber-100/80">
              Urus, baiki &amp; kembangkan hotel 3D anda
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-3 mt-7">
          <button
            type="button"
            data-start="true"
            onClick={(e) => {
              e.currentTarget.blur();
              if (hasSave) onContinue();
              else onStartNew();
            }}
            className="px-7 py-3 bg-emerald-600 hover:bg-emerald-500 active:bg-emerald-700 text-white font-semibold text-base rounded-lg shadow-lg transition-colors whitespace-nowrap shrink-0 cursor-pointer focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-amber-300"
          >
            {hasSave ? 'Sambung Permainan' : 'Mula Main'}
          </button>

          {hasSave && (
            <button
              type="button"
              onClick={(e) => {
                e.currentTarget.blur();
                onStartNew();
              }}
              className="px-5 py-3 bg-stone-900/85 hover:bg-stone-800 text-amber-50 border border-amber-200/25 font-medium text-sm rounded-lg transition-colors whitespace-nowrap shrink-0 cursor-pointer"
            >
              Permainan Baharu
            </button>
          )}
        </div>
      </div>

      {/* Bottom single borderless control hint line */}
      <div className="relative z-10 text-xs sm:text-sm font-medium text-amber-50/85 tracking-wide">
        WASD Jalan · Seret Skrin / Tetikus Lihat · E Interaksi / Tahan Bersih · 1-4 Inventori · M Pelan
        <span className="block mt-1 text-[10px] sm:text-xs text-amber-100/50 font-mono">
          build {BUILD_ID}
        </span>
      </div>
    </div>
  );
}
