import { X } from 'lucide-react';
import {
  BUILDING,
  CUSTOMER_PATH_POINTS,
  ROOM_BATHROOMS,
  ROOM_ZONES,
} from '../game/floorPlan';
import { ROOM_IDS } from '../game/rules';
import type { GameState, PlayerPose } from '../game/types';

interface MiniBlueprintProps {
  state: GameState;
  pose: PlayerPose;
  onClose: () => void;
}

// Converts world (x, z) to SVG (0..220, 0..264) matching hotel_floor_plan_v3_192ca9e6.png
function wx(x: number): number {
  return ((x - BUILDING.xMin) / (BUILDING.xMax - BUILDING.xMin)) * 220 + 10;
}
function wz(z: number): number {
  return ((z - BUILDING.zMin) / (BUILDING.zMax - BUILDING.zMin)) * 264 + 10;
}

export function MiniBlueprint({ state, pose, onClose }: MiniBlueprintProps) {
  const pathD = CUSTOMER_PATH_POINTS.map(([x, z], idx) => `${idx === 0 ? 'M' : 'L'} ${wx(x)} ${wz(z)}`).join(' ');
  const px = wx(pose.x);
  const pz = wz(pose.z);
  const deg = (-pose.yaw * 180) / Math.PI;

  return (
    <div
      className="fixed inset-0 z-30 flex items-center justify-center p-4 pointer-events-auto"
      style={{ backgroundColor: 'rgba(15, 14, 13, 0.7)' }}
      onClick={onClose}
    >
      <div
        className="w-full max-w-md bg-[#f7f4ee] text-stone-900 rounded-xl shadow-2xl border border-stone-300 overflow-hidden"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between px-4 py-3 border-b border-stone-300 bg-white">
          <h2 className="font-display font-bold text-base">Pelan Lantai Hotel</h2>
          <button
            type="button"
            onClick={onClose}
            aria-label="Tutup Pelan"
            className="p-1.5 rounded-md hover:bg-stone-100 text-stone-600 cursor-pointer"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="p-4 flex flex-col items-center">
          <svg viewBox="0 0 240 284" className="w-full max-w-[300px] h-auto">
            {/* Background floor base */}
            <rect x={wx(-10)} y={wz(-12)} width={220} height={264} fill="#f4f2ec" stroke="#57534e" strokeWidth="3" />

            {/* Lobby */}
            <rect x={wx(-10)} y={wz(-3.6)} width={110} height={wz(12) - wz(-3.6)} fill="#e6f2fb" />
            <text x={wx(-5.5)} y={wz(10.8)} fontSize="9" fontWeight="700" fill="#1e3a5f" textAnchor="middle">Lobi</text>

            {/* Kaunter & PC */}
            <rect x={wx(-9.0)} y={wz(-0.35)} width={wx(-4.9) - wx(-9.0)} height={wz(0.55) - wz(-0.35)} rx="2" fill="#f7ebe1" stroke="#9a5330" strokeWidth="1" />
            <text x={wx(-7.0)} y={wz(0.22)} fontSize="7" fontWeight="700" fill="#7c3e20" textAnchor="middle">Kaunter</text>
            <rect x={wx(-7.6)} y={wz(-1.1)} width={14} height={9} rx="1" fill="#e5e7eb" stroke="#475569" strokeWidth="0.8" />
            <text x={wx(-7.0)} y={wz(-0.62)} fontSize="5.5" fontWeight="700" fill="#334155" textAnchor="middle">PC</text>

            {/* Sofa & coffee table */}
            <rect x={wx(-4.4)} y={wz(5.6)} width={wx(-1.9) - wx(-4.4)} height={wz(6.7) - wz(5.6)} rx="2" fill="#e5e7eb" stroke="#64748b" strokeWidth="0.9" />
            <text x={wx(-3.15)} y={wz(6.25)} fontSize="6" fill="#334155" textAnchor="middle">Sofa</text>
            <rect x={wx(-3.9)} y={wz(7.75)} width={wx(-2.4) - wx(-3.9)} height={wz(8.6) - wz(7.75)} rx="1" fill="#e5e7eb" stroke="#64748b" strokeWidth="0.8" />

            {/* Upper & Lower Laluan */}
            <rect x={wx(-10)} y={wz(-6)} width={220} height={wz(-3.6) - wz(-6)} fill="#ffffff" />
            <text x={wx(0)} y={wz(-4.55)} fontSize="8" fontWeight="600" fill="#52525b" textAnchor="middle">Laluan</text>
            <rect x={wx(0)} y={wz(7.6)} width={110} height={wz(12) - wz(7.6)} fill="#ffffff" />
            <text x={wx(5)} y={wz(10.0)} fontSize="8" fontWeight="600" fill="#52525b" textAnchor="middle">Laluan</text>

            {/* Tempat kotak */}
            <rect x={wx(0)} y={wz(2.2)} width={wx(5) - wx(0)} height={wz(7.6) - wz(2.2)} fill="#faebd0" />
            <text x={wx(2.5)} y={wz(4.7)} fontSize="7.5" fontWeight="700" fill="#78350f" textAnchor="middle">Tempat</text>
            <text x={wx(2.5)} y={wz(5.6)} fontSize="7.5" fontWeight="700" fill="#78350f" textAnchor="middle">kotak ({state.deliveryBoxes.length})</text>

            {/* Bilik air Lobi */}
            <rect x={wx(5)} y={wz(2.2)} width={wx(10) - wx(5)} height={wz(5.5) - wz(2.2)} fill="#e7e8fb" />
            <text x={wx(7.5)} y={wz(4.0)} fontSize="7.5" fontWeight="600" fill="#3730a3" textAnchor="middle">Bilik air</text>

            {/* Stor */}
            <rect x={wx(5)} y={wz(5.5)} width={wx(10) - wx(5)} height={wz(7.6) - wz(5.5)} fill="#ecece8" />
            <text x={wx(7.5)} y={wz(6.7)} fontSize="7" fontWeight="600" fill="#52525b" textAnchor="middle">Stor</text>

            {/* Rooms 1–6 */}
            {ROOM_IDS.map((rid) => {
              const r = ROOM_ZONES[rid];
              const rs = state.rooms[rid];
              const b = ROOM_BATHROOMS[rid];
              const fill = rs.currentGuestId
                ? '#fef3c7'
                : rs.status === 'aktif'
                ? '#dcfce7'
                : '#ebebea';
              const textFill = rs.currentGuestId
                ? '#92400e'
                : rs.status === 'aktif'
                ? '#14532d'
                : '#52525b';
              return (
                <g key={rid}>
                  <rect x={wx(r.x1)} y={wz(r.z1)} width={wx(r.x2) - wx(r.x1)} height={wz(r.z2) - wz(r.z1)} fill={fill} stroke="#6b7280" strokeWidth="1.5" />
                  {/* Bathroom */}
                  <rect x={wx(b.x1)} y={wz(b.z1)} width={wx(b.x2) - wx(b.x1)} height={wz(b.z2) - wz(b.z1)} fill="#e4e6f8" stroke="#6b7280" strokeWidth="1" />
                  {/* Aircond bar */}
                  <rect
                    x={wx(r.x1 + 0.45)}
                    y={wz(r.z1 + 0.25)}
                    width={16}
                    height={3.5}
                    fill={rs.aircondWorking ? '#a7f3d0' : '#d4d4d8'}
                    stroke={rs.aircondWorking ? '#047857' : '#71717a'}
                    strokeWidth="0.7"
                  />
                  {/* Room label */}
                  <text x={wx(r.x1 + 1.4)} y={wz(r.z2 - 1.35)} fontSize="7.5" fontWeight="700" fill={textFill} textAnchor="middle">
                    {rs.name}
                  </text>
                  {rs.initialMode === 'broken_empty' && rs.status === 'rosak' && (
                    <text x={wx(r.x1 + 1.6)} y={wz(r.z2 - 2.35)} fontSize="5.5" fill="#71717a" textAnchor="middle">
                      (Kosong)
                    </text>
                  )}
                </g>
              );
            })}

            {/* Green dashed customer path */}
            <path d={pathD} fill="none" stroke="#5c9b31" strokeWidth="2.2" strokeDasharray="4 3" />

            {/* Outer borders */}
            <rect x={wx(-10)} y={wz(-12)} width={220} height={264} fill="none" stroke="#52525b" strokeWidth="2.5" />
            <line x1={wx(0)} y1={wz(-3.6)} x2={wx(0)} y2={wz(8.7)} stroke="#52525b" strokeWidth="2" />
            <line x1={wx(0)} y1={wz(10.9)} x2={wx(0)} y2={wz(12)} stroke="#52525b" strokeWidth="2" />
            <line x1={wx(0)} y1={wz(2.2)} x2={wx(10)} y2={wz(2.2)} stroke="#52525b" strokeWidth="2" />
            <line x1={wx(0)} y1={wz(7.6)} x2={wx(10)} y2={wz(7.6)} stroke="#52525b" strokeWidth="2" />
            <line x1={wx(5)} y1={wz(2.2)} x2={wx(5)} y2={wz(7.6)} stroke="#52525b" strokeWidth="2" />
            <line x1={wx(5)} y1={wz(5.5)} x2={wx(10)} y2={wz(5.5)} stroke="#52525b" strokeWidth="2" />

            {/* Player direction marker */}
            <g transform={`translate(${px}, ${pz}) rotate(${deg})`}>
              <polygon points="0,-7 5,5 0,2 -5,5" fill="#dc2626" stroke="#ffffff" strokeWidth="1" />
            </g>
          </svg>

          <div className="mt-3 flex flex-wrap items-center justify-center gap-3 text-xs text-stone-600">
            <span className="inline-flex items-center gap-1.5">
              <span className="w-3 h-3 rounded-sm bg-emerald-100 border border-emerald-700 inline-block" /> Aktif
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="w-3 h-3 rounded-sm bg-amber-100 border border-amber-700 inline-block" /> Ada Tetamu
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="w-3 h-3 rounded-sm bg-stone-200 border border-stone-500 inline-block" /> Rosak
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="w-3 h-3 rounded-sm bg-amber-50 border border-amber-600 inline-block" /> Kotak
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}
