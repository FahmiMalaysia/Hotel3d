import { useEffect, useMemo, useRef, useState } from 'react';
import { Activity, Copy, Check, X, AlertTriangle } from 'lucide-react';
import { perfMonitor, type PerfSnapshot } from '../game/perfMonitor';
import { QUALITY_LABEL, QUALITY_ORDER, type QualityLevel } from '../game/renderQuality';

interface PerfPanelProps {
  onClose: () => void;
}

const n1 = (v: number): string => (Number.isFinite(v) ? v.toFixed(1) : '—');

function tone(value: number, good: number, warn: number): string {
  if (value <= good) return 'text-emerald-400';
  if (value <= warn) return 'text-amber-300';
  return 'text-red-400';
}

function Stat({ label, value, sub, colour }: { label: string; value: string; sub?: string; colour?: string }) {
  return (
    <div className="bg-stone-800/70 rounded-lg px-2.5 py-2">
      <div className="text-[10px] uppercase tracking-wide text-stone-400">{label}</div>
      <div className={`font-mono-num text-lg font-semibold leading-tight ${colour ?? 'text-stone-100'}`}>{value}</div>
      {sub ? <div className="text-[10px] text-stone-500 font-mono-num">{sub}</div> : null}
    </div>
  );
}

function Row({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex items-baseline justify-between gap-3 py-[3px] border-b border-stone-800/60 last:border-0">
      <span className="text-[11px] text-stone-400">{label}</span>
      <span className="font-mono-num text-[11px] text-stone-100 text-right break-all">{value}</span>
    </div>
  );
}

export function PerfPanel({ onClose }: PerfPanelProps) {
  const [snap, setSnap] = useState<PerfSnapshot>(() => perfMonitor.snapshot());
  const [copied, setCopied] = useState(false);
  const [quality, setQuality] = useState<QualityLevel>(perfMonitor.quality());
  const [hideRooms, setHideRooms] = useState(false);
  const [hideTransparent, setHideTransparent] = useState(false);
  const [goldenHour, setGoldenHour] = useState(true);
  const scrollRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    perfMonitor.enable();
    const id = window.setInterval(() => setSnap(perfMonitor.snapshot()), 250);
    return () => {
      window.clearInterval(id);
      perfMonitor.setDiagnostic('rooms', false);
      perfMonitor.setDiagnostic('transparent', false);
      perfMonitor.disable();
    };
  }, []);

  useEffect(() => {
    if (!copied) return;
    const id = window.setTimeout(() => setCopied(false), 1600);
    return () => window.clearTimeout(id);
  }, [copied]);

  const maxRoomTriangles = useMemo(
    () => Math.max(1, ...snap.groups.map((g) => g.triangles)),
    [snap.groups]
  );

  const copyReport = async () => {
    const text = perfMonitor.reportText();
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
    } catch {
      // Fallback untuk browser yang sekat clipboard API
      const area = document.createElement('textarea');
      area.value = text;
      area.style.position = 'fixed';
      area.style.opacity = '0';
      document.body.appendChild(area);
      area.select();
      try {
        document.execCommand('copy');
        setCopied(true);
      } catch {
        setCopied(false);
      }
      document.body.removeChild(area);
    }
  };

  const gpuLabel = snap.gpuAvg === null ? '—' : `${n1(snap.gpuAvg)} ms`;
  const scale = snap.canvas.ratio;
  const megapixels = (snap.canvas.w * snap.canvas.h) / 1e6;

  return (
    <div className="w-full max-w-2xl bg-[#1c1a18] text-stone-100 rounded-xl shadow-2xl border border-stone-700 overflow-hidden">
      <div className="flex items-center justify-between px-4 py-3 border-b border-stone-800">
        <div className="flex items-center gap-2">
          <Activity className="w-4 h-4 text-emerald-400" />
          <h2 className="font-display text-lg font-bold tracking-tight">Semakan Prestasi</h2>
          <span className="text-[10px] font-mono-num text-stone-500">build {snap.build}</span>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={copyReport}
            className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-md bg-stone-800 hover:bg-stone-700 text-xs font-medium transition-colors cursor-pointer"
          >
            {copied ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
            {copied ? 'Disalin' : 'Salin laporan'}
          </button>
          <button
            type="button"
            onClick={onClose}
            className="p-1.5 rounded-md bg-stone-800 hover:bg-stone-700 transition-colors cursor-pointer"
            aria-label="Tutup semakan prestasi"
          >
            <X className="w-4 h-4" />
          </button>
        </div>
      </div>

      <div ref={scrollRef} className="px-4 py-3 max-h-[68vh] overflow-y-auto">
        <div className="grid grid-cols-3 sm:grid-cols-6 gap-2">
          <Stat label="FPS" value={n1(snap.fps)} colour={tone(60 - snap.fps, 5, 25)} />
          <Stat label="Bingkai" value={`${n1(snap.frameAvg)}`} sub={`p95 ${n1(snap.frameP95)} ms`} />
          <Stat
            label="CPU / JS"
            value={`${n1(snap.cpuAvg)}`}
            sub={`sim ${n1(snap.simAvg)} ms`}
            colour={tone(snap.cpuAvg, 4, 10)}
          />
          <Stat label="GPU" value={gpuLabel} sub={snap.gpuAvg === null ? 'tiada timer' : 'masa enjin'} />
          <Stat label="Draw call" value={String(snap.calls)} sub={`${snap.sceneMeshes} mesh`} colour={tone(snap.calls, 120, 260)} />
          <Stat
            label="Triangle"
            value={snap.triangles > 9999 ? `${Math.round(snap.triangles / 1000)}k` : String(Math.round(snap.triangles))}
            sub={`${Math.round(snap.sceneTriangles / 1000)}k dalam scene`}
          />
        </div>

        <div className="mt-2 flex flex-wrap items-center gap-x-4 gap-y-1 text-[11px] text-stone-400">
          <span>
            Tersekat: <b className="text-stone-200 font-mono-num">{snap.spikeCount}×</b> &gt; 33 ms
            {snap.lastSpike !== null ? <span className="text-stone-500"> (terakhir {snap.lastSpike} ms)</span> : null}
          </span>
          <span>
            Jank: <b className="text-stone-200 font-mono-num">{n1(snap.jankPercent)}%</b> &gt; 20 ms
          </span>
          <span>
            Kanvas: <b className="text-stone-200 font-mono-num">
              {snap.canvas.w}×{snap.canvas.h}
            </b>{' '}
            @ {scale}× ({n1(megapixels)} MP)
          </span>
          <span>Sampel: {snap.samples} bingkai</span>
        </div>

        <div className="mt-2 rounded-lg bg-emerald-500/10 border border-emerald-500/25 px-3 py-2 text-[11px] text-emerald-200">
          <span className="font-semibold">Diagnosa: </span>
          {snap.verdict}
        </div>

        <div className="mt-2 grid gap-2 sm:grid-cols-2">
          <div className="rounded-lg bg-stone-800/70 px-3 py-2">
            <div className="text-[10px] uppercase tracking-wide text-stone-400 mb-1">Kualiti render (pixel ratio)</div>
            <div className="flex gap-1.5">
              {QUALITY_ORDER.map((level) => (
                <button
                  key={level}
                  type="button"
                  onClick={() => {
                    perfMonitor.setQuality(level);
                    setQuality(level);
                  }}
                  className={`flex-1 px-1.5 py-1 rounded text-[10px] font-medium transition-colors cursor-pointer ${
                    quality === level ? 'bg-emerald-600 text-white' : 'bg-stone-700 text-stone-300 hover:bg-stone-600'
                  }`}
                >
                  {QUALITY_LABEL[level]}
                </button>
              ))}
            </div>
            <div className="mt-1 text-[10px] text-stone-500 font-mono-num">
              Kanvas {snap.canvas.w}×{snap.canvas.h} — {n1(megapixels)} MP
            </div>
          </div>
          <div className="rounded-lg bg-stone-800/70 px-3 py-2">
            <div className="text-[10px] uppercase tracking-wide text-stone-400 mb-1">Ujian A/B (sementara)</div>
            <label className="flex items-center gap-2 text-[11px] text-stone-300 cursor-pointer">
              <input
                type="checkbox"
                checked={hideRooms}
                onChange={(e) => {
                  setHideRooms(e.target.checked);
                  perfMonitor.setDiagnostic('rooms', e.target.checked);
                }}
              />
              Sorok bilik lain (kecuali bilik semasa)
            </label>
            <label className="flex items-center gap-2 text-[11px] text-stone-300 cursor-pointer">
              <input
                type="checkbox"
                checked={goldenHour}
                onChange={(e) => {
                  setGoldenHour(e.target.checked);
                  perfMonitor.setGoldenHour(e.target.checked);
                }}
              />
              Golden hour (palet hangat + cahaya palsu)
            </label>
            <label className="flex items-center gap-2 text-[11px] text-stone-300 cursor-pointer">
              <input
                type="checkbox"
                checked={hideTransparent}
                onChange={(e) => {
                  setHideTransparent(e.target.checked);
                  perfMonitor.setDiagnostic('transparent', e.target.checked);
                }}
              />
              Sorok objek lutsinar (bayang blob, glow)
            </label>
          </div>
        </div>

        {snap.canvas.software ? (
          <div className="mt-2 flex items-start gap-2 rounded-lg bg-amber-500/10 border border-amber-500/30 px-3 py-2 text-[11px] text-amber-200">
            <AlertTriangle className="w-3.5 h-3.5 mt-0.5 shrink-0" />
            Renderer perisian dikesan (SwiftShader/llvmpipe) — GPU sebenar tak dipakai, jadi bacaan FPS di sini
            lebih rendah daripada mesin biasa.
          </div>
        ) : null}

        <div className="mt-3">
          <div className="text-[10px] uppercase tracking-wide text-stone-500 mb-1">
            Bilik semasa{snap.room ? `: ${snap.room.label}` : ' (luar bilik)'}
          </div>
          {snap.room ? (
            <div className="rounded-lg bg-stone-800/60 px-3 py-2 font-mono-num text-[11px] text-stone-200">
              {snap.room.meshes} mesh · ~{snap.room.drawCalls} draw call ·{' '}
              {Math.round(snap.room.triangles).toLocaleString()} triangle
              <span className="text-stone-500">
                {' '}
                ({((snap.room.triangles / Math.max(1, snap.sceneTriangles)) * 100).toFixed(0)}% daripada scene)
              </span>
            </div>
          ) : (
            <div className="rounded-lg bg-stone-800/60 px-3 py-2 text-[11px] text-stone-400">
              Berdiri di koridor/lobi — masuk bilik untuk lihat pecahannya.
            </div>
          )}
        </div>

        <div className="mt-3 grid gap-3 sm:grid-cols-2">
          <div>
            <div className="text-[10px] uppercase tracking-wide text-stone-500 mb-1">Pecahan ikut ruang</div>
            <div className="space-y-1">
              {snap.groups.slice(0, 7).map((g) => (
                <div key={g.key}>
                  <div className="flex items-baseline justify-between text-[11px]">
                    <span className="text-stone-300 truncate">{g.label}</span>
                    <span className="font-mono-num text-stone-400">
                      {g.meshes}m · {g.drawCalls}c · {Math.round(g.triangles / 100) / 10}k tri
                    </span>
                  </div>
                  <div className="h-1 rounded-full bg-stone-800 overflow-hidden">
                    <div
                      className="h-full bg-emerald-500/70"
                      style={{ width: `${Math.max(2, (g.triangles / maxRoomTriangles) * 100)}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>
          <div>
            <div className="text-[10px] uppercase tracking-wide text-stone-500 mb-1">Mesh terberat</div>
            <div>
              {snap.heaviest.slice(0, 6).map((m, i) => (
                <Row
                  key={`${m.name}-${i}`}
                  label={`${m.name.slice(0, 22)} · ${m.material}`}
                  value={`${Math.round(m.triangles).toLocaleString()} tri`}
                />
              ))}
            </div>
          </div>
        </div>

        <div className="mt-3">
          <div className="text-[10px] uppercase tracking-wide text-stone-500 mb-1">
            Sejarah bingkai ikut bilik (sejak panel dibuka)
          </div>
          {snap.simPaused ? (
            <div className="mb-1 text-[10px] text-stone-500">
              Permainan dijeda: simulasi berhenti, jadi sejarah bilik tidak dikemas kini. Sambung dulu untuk
              angka sebenar semasa bermain.
            </div>
          ) : null}
          {snap.roomHistory.length === 0 ? (
            <div className="rounded-lg bg-stone-800/60 px-3 py-2 text-[11px] text-stone-400">
              Kumpul sampel… masuk/keluar bilik untuk bandingkan.
            </div>
          ) : (
            <div>
              {snap.roomHistory.map((r) => (
                <div key={r.key} className="flex items-baseline justify-between gap-2 py-[3px] border-b border-stone-800/60 last:border-0">
                  <span className="text-[11px] text-stone-300 truncate">
                    {r.label}
                    <span className="text-stone-500"> · {r.frames} bingkai</span>
                  </span>
                  <span className="font-mono-num text-[11px]">
                    <span className={tone(r.avgMs, 18, 26)}>{n1(r.avgMs)} ms</span>
                    <span className="text-stone-500"> purata · teruk </span>
                    <span className={tone(r.worstMs, 33, 60)}>{n1(r.worstMs)} ms</span>
                    {r.spikes > 0 ? <span className="text-amber-300"> · {r.spikes}× tersekat</span> : null}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="mt-3 grid gap-3 sm:grid-cols-2">
          <div>
            <div className="text-[10px] uppercase tracking-wide text-stone-500 mb-1">Memori & shader</div>
            <Row
              label="Tekstur (VRAM anggaran)"
              value={`${n1(snap.textureMb)} MB · ${snap.sceneTextures} dalam scene · ${snap.textures} di GPU`}
            />
            <Row label="Geometri" value={String(snap.geometries)} />
            <Row label="Program shader" value={String(snap.programs)} />
            <Row label="Heap JS" value={snap.heapMb === null ? 'tidak tersedia' : `${n1(snap.heapMb)} MB`} />
          </div>
          <div>
            <div className="text-[10px] uppercase tracking-wide text-stone-500 mb-1">Tekstur terbesar</div>
            {snap.topTextures.map((t) => (
              <Row key={t.name} label={`${t.size} ${t.name.slice(0, 20)}`} value={`${t.mb.toFixed(2)} MB`} />
            ))}
          </div>
        </div>

        <div className="mt-3">
          <div className="text-[10px] uppercase tracking-wide text-stone-500 mb-1">Perkakasan</div>
          <Row label="GPU" value={snap.gpu} />
          <Row label="Timer GPU" value={snap.gpuStatus} />
          <Row
            label="Lampu"
            value={`${snap.lights.total} (${snap.lights.types || '—'})${snap.lights.dark > 0 ? ` · ${snap.lights.dark} padam masih dalam adegan` : ''}`}
          />
          <Row
            label="Objek lutsinar"
            value={`${snap.transparent.meshes} mesh · ${Math.round(snap.transparent.triangles).toLocaleString()} tri`}
          />
          <Row label="CPU hantar render" value={`${n1(snap.cpuRender)} ms`} />
          <Row label="Kos imbas scene (setiap 2 s)" value={`${n1(snap.scanMs)} ms`} />
          <Row
            label="Kualiti render"
            value={`pixelRatio ${scale}× · antialias ${snap.canvas.antialias ? 'ya' : 'tidak'} · DPR ${snap.canvas.dpr}`}
          />
        </div>
      </div>
    </div>
  );
}
