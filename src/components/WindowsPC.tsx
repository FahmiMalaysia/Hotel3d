import { useEffect, useState } from 'react';
import {
  BedDouble,
  CalendarCheck,
  Camera,
  Check,
  LogOut,
  Power,
  ShoppingCart,
  SlidersHorizontal,
  X,
} from 'lucide-react';
import { SHOP_CATEGORIES, SHOP_ITEMS } from '../game/catalog';
import {
  ROOM_IDS,
  auditRoom,
  calculateBookingChance,
  maybeSpawnBooking,
  performCheckIn,
  performCheckOut,
  purchaseShopItem,
  submitRoomPhoto,
} from '../game/rules';
import { soundEngine } from '../game/audio';
import type { GameState, RoomId, ShopCategory } from '../game/types';
import { ModelPreview3D } from './ModelPreview3D';

type WinApp = 'harga' | 'gambar' | 'booking' | 'beli';

interface WindowsPCProps {
  state: GameState;
  onUpdateState: (next: GameState) => void;
  onExitPC: () => void;
}

const APP_ICON_SRC: Record<WinApp, string> = {
  harga: '/assets/os-icons/harga.png',
  gambar: '/assets/os-icons/gambar.png',
  booking: '/assets/os-icons/booking.png',
  beli: '/assets/os-icons/beli.png',
};

export function WindowsPC({ state, onUpdateState, onExitPC }: WindowsPCProps) {
  const [activeApp, setActiveApp] = useState<WinApp | null>('harga');
  const [startOpen, setStartOpen] = useState(false);
  const [selectedCategory, setSelectedCategory] = useState<ShopCategory>('katil');
  const [selectedRoomForPhoto, setSelectedRoomForPhoto] = useState<RoomId>('bilik_1');
  const [feedback, setFeedback] = useState<string | null>(null);
  const [clockText, setClockText] = useState(() =>
    new Date().toLocaleTimeString('ms-MY', { hour: '2-digit', minute: '2-digit' })
  );

  useEffect(() => {
    const t = setInterval(() => {
      setClockText(
        new Date().toLocaleTimeString('ms-MY', { hour: '2-digit', minute: '2-digit' })
      );
    }, 15000);
    return () => clearInterval(t);
  }, []);

  const flashMsg = (msg: string) => {
    setFeedback(msg);
  };

  const cloneState = (): GameState => ({
    ...state,
    rooms: Object.fromEntries(
      ROOM_IDS.map((id) => [id, { ...state.rooms[id] }])
    ) as GameState['rooms'],
    props: state.props.map((p) => ({ ...p })),
    messSpots: state.messSpots.map((m) => ({ ...m })),
    deliveryBoxes: state.deliveryBoxes.map((b) => ({ ...b })),
    photos: state.photos.map((p) => ({ ...p })),
    bookings: state.bookings.map((b) => ({ ...b })),
    missions: state.missions.map((m) => ({ ...m })),
    ratingsHistory: [...state.ratingsHistory],
    recentLogs: [...state.recentLogs],
  });

  const handlePriceChange = (roomId: RoomId, price: number) => {
    const next = cloneState();
    next.rooms[roomId].pricePerDay = Math.max(0, Math.min(999, Math.round(price)));
    onUpdateState(next);
  };

  const handleToggleBooking = (roomId: RoomId) => {
    const next = cloneState();
    const room = next.rooms[roomId];
    if (room.status === 'rosak') {
      soundEngine.error();
      flashMsg(`${room.name} masih rosak dan belum boleh dibuka untuk sewa.`);
      return;
    }
    room.bookingOpen = !room.bookingOpen;
    if (room.bookingOpen) {
      // Clear checkout mission reminder once player re-opens booking? Keep reminder until room inspected or opened
      const spawned = maybeSpawnBooking(next, () => 0.25);
      if (spawned) {
        soundEngine.bell();
        flashMsg(`Booking ${room.name} DIBUKA! Tempahan baharu masuk daripada ${spawned.guestName}.`);
      } else {
        flashMsg(`Booking ${room.name} DIBUKA.`);
      }
    } else {
      flashMsg(`Booking ${room.name} ditutup (OFF).`);
    }
    onUpdateState(next);
  };

  const handleSubmitPhoto = (photoId: string) => {
    const next = cloneState();
    const res = submitRoomPhoto(next, selectedRoomForPhoto, photoId);
    if (res.ok) {
      soundEngine.cleanDone();
      flashMsg(res.message);
      onUpdateState(next);
    } else {
      soundEngine.error();
      flashMsg(res.message);
    }
  };

  const handleCheckIn = (bookingId: string) => {
    const next = cloneState();
    const res = performCheckIn(next, bookingId);
    if (res.ok) {
      soundEngine.bell();
      flashMsg(res.message);
      onUpdateState(next);
    } else {
      soundEngine.error();
      flashMsg(res.message);
    }
  };

  const handleForceCheckOut = (roomId: RoomId) => {
    const next = cloneState();
    const res = performCheckOut(next, roomId);
    if (res.ok) {
      soundEngine.bell();
      flashMsg(res.message);
      onUpdateState(next);
    } else {
      soundEngine.error();
      flashMsg(res.message);
    }
  };

  const handleRequestNewBooking = () => {
    const next = cloneState();
    const spawned = maybeSpawnBooking(next, () => 0.1);
    if (spawned) {
      soundEngine.bell();
      flashMsg(`Tempahan baharu diterima: ${spawned.guestName} (${next.rooms[spawned.roomId].name}).`);
      onUpdateState(next);
    } else {
      flashMsg('Tiada tempahan baharu buat masa ini. Pastikan booking bilik aktif dibuka.');
    }
  };

  const handleBuyItem = (itemId: string) => {
    const next = cloneState();
    const res = purchaseShopItem(next, itemId);
    if (res.ok) {
      soundEngine.purchase();
      flashMsg(res.message);
      onUpdateState(next);
    } else {
      soundEngine.error();
      flashMsg(res.message);
    }
  };

  const filteredItems = SHOP_ITEMS.filter((i) => i.category === selectedCategory);
  const pendingBookings = state.bookings.filter((b) => b.status === 'pending');

  const appMeta: Record<WinApp, { title: string; icon: typeof BedDouble }> = {
    harga: { title: 'Harga & Bilik', icon: SlidersHorizontal },
    gambar: { title: 'Gambar Bilik', icon: Camera },
    booking: { title: 'Aplikasi Booking', icon: CalendarCheck },
    beli: { title: 'Kedai Online', icon: ShoppingCart },
  };

  const handleCloseWindow = (e: React.MouseEvent) => {
    e.stopPropagation();
    setActiveApp(null);
  };

  const handleOpenApp = (app: WinApp) => {
    setActiveApp(app);
    setStartOpen(false);
  };

  return (
    <div
      className="fixed inset-0 z-40 flex flex-col overflow-hidden pointer-events-auto select-none"
      style={{
        background: 'radial-gradient(circle at 20% 15%, #243447 0%, #16202e 55%, #0f172a 100%)',
      }}
      onClick={() => {
        if (startOpen) setStartOpen(false);
      }}
    >
      {/* Desktop Workspace */}
      <div className="relative flex-1 flex flex-col sm:flex-row min-h-0 p-2 sm:p-4 gap-3">
        {/* Left Desktop Shortcuts */}
        <div className="flex sm:flex-col gap-2 sm:w-24 shrink-0 overflow-x-auto">
          {(
            [
              { id: 'harga', label: 'Harga & Bilik' },
              { id: 'gambar', label: 'Gambar Bilik' },
              { id: 'booking', label: 'Booking' },
              { id: 'beli', label: 'Beli Barang' },
            ] as const
          ).map((sc) => {
            const active = activeApp === sc.id;
            return (
              <button
                key={sc.id}
                type="button"
                onClick={(e) => {
                  e.stopPropagation();
                  handleOpenApp(sc.id);
                }}
                className={`flex flex-col items-center justify-center gap-1.5 p-2 rounded-md text-slate-100 text-[11px] font-medium shrink-0 cursor-pointer transition-colors ${
                  active ? 'bg-cyan-500/20 border border-cyan-400/50' : 'hover:bg-white/10 border border-transparent'
                }`}
              >
                <img
                  src={APP_ICON_SRC[sc.id]}
                  alt={sc.label}
                  className="w-10 h-10 rounded-lg object-cover shadow-md"
                />
                <span className="leading-tight text-center drop-shadow whitespace-nowrap">{sc.label}</span>
              </button>
            );
          })}
        </div>

        {/* Active Desktop Application Window (null = desktop only) */}
        {activeApp !== null && (
        <div
          className="flex-1 flex flex-col min-h-0 bg-[#f8fafc] text-slate-900 shadow-2xl border border-slate-500/60 rounded-t-md overflow-hidden"
          onClick={(e) => e.stopPropagation()}
        >
          {/* Desktop OS Titlebar */}
          <div className="h-10 bg-[#1e293b] text-slate-100 flex items-center justify-between px-3 shrink-0 border-b border-slate-700">
            <div className="flex items-center gap-2 text-xs sm:text-sm font-semibold">
              <img
                src={APP_ICON_SRC[activeApp]}
                alt={appMeta[activeApp].title}
                className="w-5 h-5 rounded object-cover"
              />
              <span>{appMeta[activeApp].title}</span>
              <span className="text-slate-500 font-normal">·</span>
              <span className="font-mono-num text-emerald-300 font-semibold">
                RM {state.money}
              </span>
              <span className="text-slate-500 font-normal">·</span>
              <span className="font-mono-num text-amber-300">
                ★ {state.averageRating.toFixed(1)}
              </span>
            </div>
            <button
              type="button"
              onClick={handleCloseWindow}
              aria-label="Tutup Tetingkap"
              title="Tutup Tetingkap"
              className="h-10 px-3.5 -mr-3 hover:bg-red-600 text-slate-200 hover:text-white flex items-center justify-center transition-colors cursor-pointer"
            >
              <X className="w-4 h-4" />
            </button>
          </div>

          {/* Feedback banner */}
          {feedback && (
            <div className="px-4 py-2 bg-sky-50 border-b border-sky-200 text-xs sm:text-sm text-sky-900 flex items-center justify-between gap-2 shrink-0">
              <span>{feedback}</span>
              <button
                type="button"
                onClick={() => setFeedback(null)}
                className="text-sky-700 hover:text-sky-950 cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
          )}

          {/* Window Content */}
          <div className="flex-1 overflow-y-auto win-scroll p-3 sm:p-5 bg-slate-50">
            {/* APP 1: HARGA & BILIK */}
            {activeApp === 'harga' && (
              <div className="space-y-4">
                <div>
                  <h2 className="text-lg font-bold text-slate-900">
                    Pengurusan Bilik &amp; Harga Per Hari
                  </h2>
                  <p className="text-xs text-slate-600">
                    Hanya bilik aktif boleh ditetapkan harga dan disewa. Baiki bilik rosak di dalam bangunan hotel dahulu.
                  </p>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
                  {ROOM_IDS.map((rid) => {
                    const room = state.rooms[rid];
                    const liveAudit = auditRoom(state, rid);
                    const auditForBooking = room.submittedAudit ?? liveAudit;
                    const chance = Math.round(
                      calculateBookingChance(room, auditForBooking, state.averageRating) * 100
                    );
                    return (
                      <div
                        key={rid}
                        className="bg-white border border-slate-200 p-4 flex flex-col gap-2.5"
                      >
                        <div className="flex items-start justify-between gap-2">
                          <div>
                            <h3 className="font-bold text-slate-900">{room.name}</h3>
                            <div className="text-xs text-slate-500">
                              {room.status === 'aktif' ? 'Aktif' : room.initialMode === 'broken_empty' ? 'Rosak (Kosong)' : 'Rosak (Ada Barang)'}
                              {' · '}
                              {room.currentGuestId ? 'Ada Tetamu' : room.bookingOpen ? 'Booking OPEN' : 'Booking OFF'}
                            </div>
                          </div>
                          {room.submittedPhotoId && (
                            <span className="text-[11px] font-medium text-emerald-700 flex items-center gap-0.5">
                              <Check className="w-3.5 h-3.5" /> Foto
                            </span>
                          )}
                        </div>

                        <div className="grid grid-cols-2 gap-2 text-xs bg-slate-50 p-2.5 border border-slate-200">
                          <div>
                            <div className="text-slate-500">Point Kualiti</div>
                            <div className="font-mono-num font-bold text-emerald-700">
                              {liveAudit.qualityPoints}
                            </div>
                          </div>
                          <div>
                            <div className="text-slate-500">Point Alasan</div>
                            <div className="font-mono-num font-bold text-amber-700">
                              {liveAudit.complaintPoints}
                            </div>
                          </div>
                          <div>
                            <div className="text-slate-500">Kapasiti Katil</div>
                            <div className="font-medium text-slate-800">
                              {liveAudit.bedCapacity} org ({liveAudit.bedSizeLabel})
                            </div>
                          </div>
                          <div>
                            <div className="text-slate-500">Harga Wajar</div>
                            <div className="font-mono-num font-semibold text-slate-800">
                              RM {liveAudit.fairPrice}
                            </div>
                          </div>
                        </div>

                        <div className="text-[11px] text-slate-600 space-y-0.5">
                          <div>Aircond: {room.aircondWorking ? 'Berfungsi' : 'Rosak (perlu beli)'}</div>
                          <div>Lampu: {room.hasCeilingBulb && !room.lightBroken ? 'Menyala' : 'Rosak / Tiada mentol'}</div>
                          <div>Cermin: {room.hasMirror && !room.mirrorBroken ? 'Baik' : room.mirrorBroken ? 'Pecah (ganti di PC)' : 'Tiada'}</div>
                          <div>Dinding: {room.wallPaintName} ({room.wallPaintedClean ? 'Bersih' : 'Perlu cat'})</div>
                        </div>

                        {room.status === 'aktif' ? (
                          <div className="mt-auto pt-2 border-t border-slate-200 flex items-center gap-2">
                            <label className="text-xs font-medium text-slate-700 flex items-center gap-1">
                              RM
                              <input
                                type="number"
                                min={20}
                                max={999}
                                step={5}
                                value={room.pricePerDay}
                                onChange={(e) =>
                                  handlePriceChange(rid, Number(e.target.value))
                                }
                                className="w-20 px-2 py-1 border border-slate-300 font-mono-num text-sm bg-white"
                              />
                            </label>
                            <span className="text-[11px] text-slate-500 ml-auto font-mono-num">
                              Minat: {chance}%
                            </span>
                          </div>
                        ) : (
                          <div className="mt-auto pt-2 border-t border-slate-200 text-[11px] text-amber-800">
                            Tidak boleh ditetapkan harga sebelum dibaiki &amp; dilengkapi.
                          </div>
                        )}
                      </div>
                    );
                  })}
                </div>
              </div>
            )}

            {/* APP 2: GAMBAR BILIK */}
            {activeApp === 'gambar' && (
              <div className="space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <h2 className="text-lg font-bold text-slate-900">
                      Hantar Gambar Bilik
                    </h2>
                    <p className="text-xs text-slate-600">
                      Pilih bilik dan hantar gambar yang diambil menggunakan Kamera (Slot 1).
                    </p>
                  </div>
                  <label className="text-xs font-semibold text-slate-700 flex items-center gap-2">
                    Daftar untuk:
                    <select
                      value={selectedRoomForPhoto}
                      onChange={(e) => setSelectedRoomForPhoto(e.target.value as RoomId)}
                      className="px-2.5 py-1.5 border border-slate-300 bg-white text-sm"
                    >
                      {ROOM_IDS.map((rid) => (
                        <option key={rid} value={rid}>
                          {state.rooms[rid].name}
                        </option>
                      ))}
                    </select>
                  </label>
                </div>

                {state.photos.length === 0 ? (
                  <div className="bg-white border border-slate-200 p-8 text-center text-sm text-slate-600">
                    Belum ada gambar diambil. Keluar dari PC, pilih <strong>Slot 1: Kamera</strong>, masuk ke bilik dan tekan Ruang / butang Foto.
                  </div>
                ) : (
                  <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
                    {state.photos.map((photo) => {
                      const assigned =
                        state.rooms[selectedRoomForPhoto].submittedPhotoId === photo.id;
                      return (
                        <div key={photo.id} className="bg-white border border-slate-200 overflow-hidden flex flex-col">
                          {photo.dataUrl ? (
                            <img
                              src={photo.dataUrl}
                              alt={photo.label}
                              className="w-full h-36 object-cover bg-slate-200"
                            />
                          ) : (
                            <div className="w-full h-36 bg-slate-200 flex items-center justify-center text-xs text-slate-500">
                              Pratonton Foto
                            </div>
                          )}
                          <div className="p-3 flex flex-col gap-2">
                            <div className="text-sm font-semibold text-slate-900">
                              {photo.label}
                            </div>
                            <button
                              type="button"
                              onClick={() => handleSubmitPhoto(photo.id)}
                              className={`w-full py-1.5 text-xs font-semibold cursor-pointer transition-colors ${
                                assigned
                                  ? 'bg-emerald-600 text-white'
                                  : 'bg-[#0f6cbd] hover:bg-[#0c5aa0] text-white'
                              }`}
                            >
                              {assigned
                                ? `Didaftarkan (${state.rooms[selectedRoomForPhoto].name})`
                                : `Hantar untuk ${state.rooms[selectedRoomForPhoto].name}`}
                            </button>
                          </div>
                        </div>
                      );
                    })}
                  </div>
                )}
              </div>
            )}

            {/* APP 3: BOOKING */}
            {activeApp === 'booking' && (
              <div className="space-y-5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <h2 className="text-lg font-bold text-slate-900">
                      Aplikasi Booking Tetamu
                    </h2>
                    <p className="text-xs text-slate-600">
                      Selepas tetamu check-out, booking bilik akan OFF. Klik Open sendiri untuk menerima tetamu baharu.
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={handleRequestNewBooking}
                    className="px-3.5 py-2 bg-[#0f6cbd] hover:bg-[#0c5aa0] text-white text-xs font-semibold cursor-pointer"
                  >
                    Semak Tempahan Baharu
                  </button>
                </div>

                {/* Room Open/OFF controls */}
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
                  {ROOM_IDS.map((rid) => {
                    const room = state.rooms[rid];
                    const guest = room.currentGuestId
                      ? state.bookings.find((b) => b.id === room.currentGuestId)
                      : null;
                    const photo = room.submittedPhotoId
                      ? state.photos.find((p) => p.id === room.submittedPhotoId)
                      : null;
                    return (
                      <div key={rid} className="bg-white border border-slate-200 p-3 flex flex-col gap-2">
                        {photo?.dataUrl && (
                          <img src={photo.dataUrl} alt={room.name} className="w-full h-24 object-cover border border-slate-200" />
                        )}
                        <div className="flex items-center justify-between">
                          <span className="font-bold text-slate-900">{room.name}</span>
                          <span className="font-mono-num text-xs font-semibold text-slate-700">
                            {room.status === 'aktif' ? `RM ${room.pricePerDay}/hari` : 'Rosak'}
                          </span>
                        </div>
                        {room.lastCheckoutNote && (
                          <div className="text-[11px] text-amber-800 bg-amber-50 border border-amber-200 p-1.5">
                            {room.lastCheckoutNote}
                          </div>
                        )}
                        {guest ? (
                          <div className="flex flex-col gap-1.5">
                            <div className="text-xs text-emerald-800 bg-emerald-50 border border-emerald-200 p-2">
                              Tetamu: <strong>{guest.guestName}</strong> ({Math.max(0, Math.round(guest.remainingSeconds ?? 0))}s)
                            </div>
                            <button
                              type="button"
                              onClick={() => handleForceCheckOut(rid)}
                              className="w-full py-1.5 text-xs font-semibold bg-amber-600 hover:bg-amber-700 text-white cursor-pointer"
                            >
                              Check-out Sekarang
                            </button>
                          </div>
                        ) : (
                          <button
                            type="button"
                            onClick={() => handleToggleBooking(rid)}
                            disabled={room.status === 'rosak'}
                            className={`w-full py-1.5 text-xs font-semibold transition-colors cursor-pointer disabled:opacity-45 disabled:cursor-not-allowed ${
                              room.bookingOpen
                                ? 'bg-emerald-600 hover:bg-emerald-700 text-white'
                                : 'bg-slate-700 hover:bg-slate-800 text-white'
                            }`}
                          >
                            {room.bookingOpen ? 'Booking: OPEN (Klik OFF)' : 'Booking: OFF (Klik Open)'}
                          </button>
                        )}
                      </div>
                    );
                  })}
                </div>

                {/* Incoming Pending Requests */}
                <div>
                  <h3 className="text-sm font-bold text-slate-900 mb-2">
                    Permintaan Tempahan Menunggu ({pendingBookings.length})
                  </h3>
                  {pendingBookings.length === 0 ? (
                    <div className="bg-white border border-slate-200 p-4 text-xs text-slate-500">
                      Tiada permintaan tempahan menunggu.
                    </div>
                  ) : (
                    <div className="space-y-2">
                      {pendingBookings.map((bk) => {
                        const room = state.rooms[bk.roomId];
                        return (
                          <div
                            key={bk.id}
                            className="bg-white border border-slate-200 p-3 flex flex-wrap items-center justify-between gap-3"
                          >
                            <div>
                              <div className="font-semibold text-sm text-slate-900">
                                {bk.guestName} · {room.name}
                              </div>
                              <div className="text-xs text-slate-600">
                                {bk.guestsCount} tetamu · RM {bk.offeredPrice}/hari
                                {!room.bookingOpen ? ' · Booking bilik sedang OFF' : ''}
                              </div>
                            </div>
                            <button
                              type="button"
                              onClick={() => handleCheckIn(bk.id)}
                              className="px-4 py-1.5 bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold cursor-pointer"
                            >
                              Check-in
                            </button>
                          </div>
                        );
                      })}
                    </div>
                  )}
                </div>
              </div>
            )}

            {/* APP 4: BELI BARANG */}
            {activeApp === 'beli' && (
              <div className="space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <h2 className="text-lg font-bold text-slate-900">
                      Kedai Online Hotel
                    </h2>
                    <p className="text-xs text-slate-600">
                      Barang yang dibeli akan muncul sebagai kotak di <strong>Tempat kotak</strong> ({state.deliveryBoxes.length} kotak sedia diambil).
                    </p>
                  </div>
                </div>

                {/* Category Tabs (confirmed + extended suggested tabs from section 7.6) */}
                <div className="flex flex-wrap gap-1.5 pb-2 border-b border-slate-200">
                  {SHOP_CATEGORIES.map((cat) => {
                    const active = selectedCategory === cat.id;
                    return (
                      <button
                        key={cat.id}
                        type="button"
                        onClick={() => setSelectedCategory(cat.id)}
                        className={`px-3 py-1.5 text-xs font-semibold transition-colors whitespace-nowrap cursor-pointer ${
                          active
                            ? 'bg-[#0f6cbd] text-white'
                            : 'bg-white border border-slate-300 text-slate-700 hover:bg-slate-100'
                        }`}
                      >
                        {cat.label}
                      </button>
                    );
                  })}
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
                  {filteredItems.map((item) => {
                    const canAfford = state.money >= item.price;
                    return (
                      <div
                        key={item.id}
                        className="bg-white border border-slate-200 overflow-hidden flex flex-col"
                      >
                        <ModelPreview3D itemId={item.id} />
                        <div className="p-3.5 flex flex-col gap-2 flex-1">
                          <div className="flex items-start justify-between gap-2">
                            <div>
                              <h3 className="font-bold text-sm text-slate-900">
                                {item.name}
                              </h3>
                              <div className="text-[11px] text-slate-500">
                                Saiz kotak: {item.boxSize === 'large' ? 'Besar' : item.boxSize === 'medium' ? 'Sederhana' : 'Kecil'} · +{item.qualityPoints} Point Kualiti
                              </div>
                            </div>
                            <div className="font-mono-num text-sm font-bold text-emerald-700 whitespace-nowrap">
                              RM {item.price}
                            </div>
                          </div>
                          <p className="text-xs text-slate-600">{item.description}</p>
                          <button
                            type="button"
                            onClick={() => handleBuyItem(item.id)}
                            disabled={!canAfford}
                            className={`mt-auto w-full py-2 text-xs font-semibold transition-colors cursor-pointer ${
                              canAfford
                                ? 'bg-[#0e7490] hover:bg-[#0c627a] text-white'
                                : 'bg-slate-200 text-slate-500 cursor-not-allowed'
                            }`}
                          >
                            {canAfford ? `Beli (RM ${item.price})` : 'Duit Tidak Cukup'}
                          </button>
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            )}
          </div>
        </div>
        )}
      </div>

      {/* Start Menu popup */}
      {startOpen && (
        <div
          className="fixed bottom-11 left-0 w-64 bg-[#1e293b] text-slate-100 border-t border-r border-slate-600 shadow-2xl p-3 space-y-1 z-50"
          onClick={(e) => e.stopPropagation()}
        >
          <div className="text-xs font-semibold text-slate-300 px-2 pb-1.5 border-b border-slate-700">
            Hotel Pengurus OS
          </div>
          {(Object.keys(appMeta) as WinApp[]).map((k) => (
            <button
              key={k}
              type="button"
              onClick={() => handleOpenApp(k)}
              className="w-full flex items-center gap-2.5 px-2.5 py-2 text-xs hover:bg-white/10 text-left cursor-pointer rounded"
            >
              <img src={APP_ICON_SRC[k]} alt={appMeta[k].title} className="w-5 h-5 rounded object-cover" />
              <span>{appMeta[k].title}</span>
            </button>
          ))}
          <button
            type="button"
            onClick={onExitPC}
            className="w-full flex items-center gap-2.5 px-2.5 py-2 text-xs hover:bg-red-600/80 text-left mt-2 border-t border-slate-700 cursor-pointer rounded"
          >
            <img src="/assets/os-icons/power.png" alt="Power" className="w-5 h-5 rounded object-cover" />
            <span>Kembali ke Paparan 3D</span>
          </button>
        </div>
      )}

      {/* Desktop OS Taskbar */}
      <div
        className="h-11 bg-[#0f172a] text-slate-100 flex items-center justify-between px-1 shrink-0 border-t border-slate-700"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center gap-1">
          <button
            type="button"
            aria-label="Menu Mula"
            onClick={() => setStartOpen((v) => !v)}
            className="h-9 w-11 flex items-center justify-center hover:bg-white/15 cursor-pointer rounded"
          >
            <svg viewBox="0 0 24 24" className="w-5 h-5 fill-cyan-400" aria-hidden="true">
              <path d="M2 4.5 10.5 3.3v8H2v-6.8zm9.6-1.4L22 1.6v9.7H11.6V3.1zM2 12.6h8.5v8L2 19.4v-6.8zm9.6 0H22v9.7l-10.4-1.5v-8.2z" />
            </svg>
          </button>

          {(Object.keys(appMeta) as WinApp[]).map((k) => {
            const active = activeApp === k;
            return (
              <button
                key={k}
                type="button"
                onClick={() => handleOpenApp(k)}
                className={`h-9 px-2.5 flex items-center gap-1.5 text-xs border-b-2 cursor-pointer transition-colors ${
                  active
                    ? 'bg-white/15 border-cyan-400 text-white'
                    : 'border-transparent text-slate-300 hover:bg-white/10'
                }`}
              >
                <img src={APP_ICON_SRC[k]} alt={appMeta[k].title} className="w-5 h-5 rounded object-cover" />
                <span className="hidden md:inline whitespace-nowrap">{appMeta[k].title}</span>
              </button>
            );
          })}
        </div>

        <div className="flex items-center gap-2 pr-2">
          <button
            type="button"
            onClick={onExitPC}
            className="h-8 px-3 bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold flex items-center gap-1.5 cursor-pointer whitespace-nowrap"
          >
            <LogOut className="w-3.5 h-3.5" />
            Keluar ke 3D
          </button>
          <span className="font-mono-num text-[11px] text-slate-300 hidden sm:inline">
            {clockText}
          </span>
        </div>
      </div>
    </div>
  );
}
