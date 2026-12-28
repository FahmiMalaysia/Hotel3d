import { getPaintName, getShopItem } from './catalog';
import { BOX_SPAWN_SLOTS, ROOM_ZONES } from './floorPlan';
import type {
  DeliveryBox,
  GameState,
  GuestBooking,
  MessSpot,
  PlacedProp,
  RoomAudit,
  RoomId,
  RoomState,
} from './types';

export const ROOM_IDS: RoomId[] = [
  'bilik_1',
  'bilik_2',
  'bilik_3',
  'bilik_4',
  'bilik_5',
  'bilik_6',
];

const GUEST_NAMES = [
  'Aiman Hakim',
  'Nurul Hidayah',
  'Farhan Azlan',
  'Siti Mariam',
  'Daniel Tan',
  'Priya Nair',
  'Haziq Rosli',
  'Aina Sofea',
  'Kamil Iskandar',
  'Mei Ling',
];

let uidCounter = 1;
export function nextUid(prefix: string): string {
  uidCounter += 1;
  return `${prefix}_${uidCounter}`;
}

export function createInitialGameState(): GameState {
  const rooms: Record<RoomId, RoomState> = {
    bilik_1: {
      id: 'bilik_1',
      number: 1,
      name: 'Bilik 1',
      initialMode: 'active',
      status: 'aktif',
      bookingOpen: true,
      pricePerDay: 120,
      wallPaintHex: '#dce8df',
      wallPaintName: getPaintName('#dce8df'),
      wallPaintedClean: true,
      floorClean: true,
      hasCeilingBulb: true,
      lightBroken: false,
      mirrorBroken: false,
      hasMirror: true,
      aircondWorking: true,
      hasAircond: true,
      submittedPhotoId: null,
      submittedAudit: null,
      currentGuestId: null,
      lastCheckoutNote: null,
      lastRating: null,
      needsInspection: false,
      isSpecialRoom: false,
    },
    bilik_2: {
      id: 'bilik_2',
      number: 2,
      name: 'Bilik 2',
      initialMode: 'broken_furnished',
      status: 'rosak',
      bookingOpen: false,
      pricePerDay: 0,
      wallPaintHex: '#bfc0b8',
      wallPaintName: getPaintName('#bfc0b8'),
      wallPaintedClean: false,
      floorClean: false,
      hasCeilingBulb: true,
      lightBroken: true,
      mirrorBroken: true,
      hasMirror: true,
      aircondWorking: false,
      hasAircond: true,
      submittedPhotoId: null,
      submittedAudit: null,
      currentGuestId: null,
      lastCheckoutNote: null,
      lastRating: null,
      needsInspection: false,
      isSpecialRoom: false,
    },
    bilik_3: {
      id: 'bilik_3',
      number: 3,
      name: 'Bilik 3',
      initialMode: 'broken_furnished',
      status: 'rosak',
      bookingOpen: false,
      pricePerDay: 0,
      wallPaintHex: '#bfc0b8',
      wallPaintName: getPaintName('#bfc0b8'),
      wallPaintedClean: false,
      floorClean: false,
      hasCeilingBulb: true,
      lightBroken: true,
      mirrorBroken: true,
      hasMirror: true,
      aircondWorking: false,
      hasAircond: true,
      submittedPhotoId: null,
      submittedAudit: null,
      currentGuestId: null,
      lastCheckoutNote: null,
      lastRating: null,
      needsInspection: false,
      isSpecialRoom: false,
    },
    bilik_4: {
      id: 'bilik_4',
      number: 4,
      name: 'Bilik 4',
      initialMode: 'broken_empty',
      status: 'rosak',
      bookingOpen: false,
      pricePerDay: 0,
      wallPaintHex: '#b6b1a8',
      wallPaintName: getPaintName('#b6b1a8'),
      wallPaintedClean: false,
      floorClean: false,
      hasCeilingBulb: false,
      lightBroken: true,
      mirrorBroken: false,
      hasMirror: false,
      aircondWorking: false,
      hasAircond: true,
      submittedPhotoId: null,
      submittedAudit: null,
      currentGuestId: null,
      lastCheckoutNote: null,
      lastRating: null,
      needsInspection: false,
      isSpecialRoom: false,
    },
    bilik_5: {
      id: 'bilik_5',
      number: 5,
      name: 'Bilik 5',
      initialMode: 'broken_furnished',
      status: 'rosak',
      bookingOpen: false,
      pricePerDay: 0,
      wallPaintHex: '#bfc0b8',
      wallPaintName: getPaintName('#bfc0b8'),
      wallPaintedClean: false,
      floorClean: false,
      hasCeilingBulb: true,
      lightBroken: true,
      mirrorBroken: true,
      hasMirror: true,
      aircondWorking: false,
      hasAircond: true,
      submittedPhotoId: null,
      submittedAudit: null,
      currentGuestId: null,
      lastCheckoutNote: null,
      lastRating: null,
      needsInspection: false,
      isSpecialRoom: false,
    },
    bilik_6: {
      id: 'bilik_6',
      number: 6,
      name: 'Bilik 6',
      initialMode: 'broken_empty',
      status: 'rosak',
      bookingOpen: false,
      pricePerDay: 0,
      wallPaintHex: '#b6b1a8',
      wallPaintName: getPaintName('#b6b1a8'),
      wallPaintedClean: false,
      floorClean: false,
      hasCeilingBulb: false,
      lightBroken: true,
      mirrorBroken: false,
      hasMirror: false,
      aircondWorking: false,
      hasAircond: true,
      submittedPhotoId: null,
      submittedAudit: null,
      currentGuestId: null,
      lastCheckoutNote: null,
      lastRating: null,
      needsInspection: false,
      isSpecialRoom: false,
    },
  };

  const props: PlacedProp[] = [];
  const messSpots: MessSpot[] = [];

  // Bilik 1: Lengkap & Bersih (Aircond aktif!) + storytelling kit (audit B6/G4)
  const b1 = ROOM_ZONES.bilik_1;
  props.push(
    { id: 'p_b1_bed', kind: 'bed_queen', label: 'Katil Queen', roomId: 'bilik_1', x: b1.x1 + 1.08, y: 0, z: b1.z1 + 1.55, rotY: 0, broken: false, dirty: false, unmade: false, freshLinen: true, qualityPoints: 34, bedCapacity: 2, bedSizeLabel: 'Queen', movable: true, removable: false },
    { id: 'p_b1_bedside', kind: 'bedside_table', label: 'Meja Sisi', roomId: 'bilik_1', x: b1.x1 + 2.25, y: 0, z: b1.z1 + 0.55, rotY: 0, broken: false, dirty: false, qualityPoints: 7, movable: true, removable: false },
    { id: 'p_b1_lamp', kind: 'table_lamp', label: 'Lampu Meja', roomId: 'bilik_1', x: b1.x1 + 2.25, y: 0.55, z: b1.z1 + 0.55, rotY: 0, broken: false, dirty: false, qualityPoints: 9, movable: true, removable: false },
    { id: 'p_b1_desk', kind: 'desk', label: 'Meja Bilik', roomId: 'bilik_1', x: b1.x2 - 0.85, y: 0, z: b1.z2 - 1.75, rotY: -Math.PI / 2, broken: false, dirty: false, qualityPoints: 15, movable: true, removable: false },
    { id: 'p_b1_chair', kind: 'chair', label: 'Kerusi', roomId: 'bilik_1', x: b1.x2 - 1.65, y: 0, z: b1.z2 - 1.75, rotY: Math.PI / 2, broken: false, dirty: false, qualityPoints: 8, movable: true, removable: false },
    { id: 'p_b1_art', kind: 'painting', label: 'Gambar Dinding', roomId: 'bilik_1', x: b1.x1 + 0.14, y: 1.7, z: b1.z1 + 3.8, rotY: Math.PI / 2, broken: false, dirty: false, qualityPoints: 10, movable: false, removable: false },
    { id: 'p_b1_art2', kind: 'painting', label: 'Gambar Sepanjang Dinding', roomId: 'bilik_1', x: b1.x2 - 0.14, y: 1.62, z: b1.z1 + 4.6, rotY: -Math.PI / 2, broken: false, dirty: false, qualityPoints: 6, movable: false, removable: false },
    { id: 'p_b1_tvunit', kind: 'tv_unit', label: 'Rak TV', roomId: 'bilik_1', x: b1.x1 + 2.3, y: 0, z: b1.z2 - 0.45, rotY: 0, broken: false, dirty: false, qualityPoints: 14, movable: false, removable: false },
    { id: 'p_b1_clock', kind: 'wall_clock', label: 'Jam Dinding', roomId: 'bilik_1', x: b1.x1 + 2.3, y: 2.05, z: b1.z2 - 0.16, rotY: 0, broken: false, dirty: false, qualityPoints: 4, movable: false, removable: false },
    { id: 'p_b1_slippers', kind: 'slippers', label: 'Sandar Tetamu', roomId: 'bilik_1', x: b1.x1 + 1.85, y: 0, z: b1.z1 + 1.9, rotY: 0.3, broken: false, dirty: false, qualityPoints: 2, movable: true, removable: false },
    { id: 'p_b1_rug', kind: 'rug', label: 'Karpet Bilik', roomId: 'bilik_1', x: b1.x1 + 2.5, y: 0, z: b1.z1 + 3.4, rotY: 0, broken: false, dirty: false, qualityPoints: 6, movable: false, removable: false },
    { id: 'p_b1_alarm', kind: 'smoke_alarm', label: 'Penggera Asap', roomId: 'bilik_1', x: b1.x1 + 2.5, y: 3.05, z: b1.z1 + 3.0, rotY: 0, broken: false, dirty: false, qualityPoints: 3, movable: false, removable: false },
    { id: 'p_b1_sink', kind: 'sink', label: 'Sinki', roomId: 'bilik_1', x: b1.x2 - 0.45, y: 0, z: b1.z1 + 1.45, rotY: -Math.PI / 2, broken: false, dirty: false, qualityPoints: 12, inBathroom: true, fixedAnchor: 'sink', movable: false, removable: false },
    { id: 'p_b1_mirror', kind: 'mirror', label: 'Cermin', roomId: 'bilik_1', x: b1.x2 - 0.15, y: 1.42, z: b1.z1 + 1.45, rotY: -Math.PI / 2, broken: false, dirty: false, qualityPoints: 9, inBathroom: true, fixedAnchor: 'mirror', movable: false, removable: false },
    { id: 'p_b1_toilet', kind: 'toilet', label: 'Tandas', roomId: 'bilik_1', x: b1.x2 - 0.55, y: 0, z: b1.z1 + 0.52, rotY: 0, broken: false, dirty: false, qualityPoints: 14, inBathroom: true, fixedAnchor: 'toilet', movable: false, removable: false },
    { id: 'p_b1_shower', kind: 'shower', label: 'Pancuran', roomId: 'bilik_1', x: b1.x2 - 1.42, y: 0, z: b1.z1 + 0.55, rotY: 0, broken: false, dirty: false, qualityPoints: 13, inBathroom: true, fixedAnchor: 'shower', movable: false, removable: false },
    { id: 'p_b1_bathmat', kind: 'bath_mat', label: 'Perkarpet Bilik Air', roomId: 'bilik_1', x: b1.x2 - 1.1, y: 0, z: b1.z1 + 2.3, rotY: 0, broken: false, dirty: false, qualityPoints: 3, inBathroom: true, movable: false, removable: false },
    { id: 'p_b1_towels', kind: 'towel_stack', label: 'Set Tuala', roomId: 'bilik_1', x: b1.x2 - 0.6, y: 0.77, z: b1.z1 + 1.15, rotY: -Math.PI / 2, broken: false, dirty: false, qualityPoints: 5, inBathroom: true, movable: false, removable: false }
  );

  // Bilik 2, 3, 5: Rosak tetapi ada barang (kotor/rosak, tidak boleh guna)
  const brokenFurnishedRooms: RoomId[] = ['bilik_2', 'bilik_3', 'bilik_5'];
  for (const rid of brokenFurnishedRooms) {
    const r = ROOM_ZONES[rid];
    props.push(
      { id: `p_${rid}_bed`, kind: 'bed_single', label: 'Katil Lama Rosak', roomId: rid, x: r.x1 + 1.02, y: 0, z: r.z1 + 1.48, rotY: 0.08, broken: true, dirty: true, qualityPoints: 0, bedCapacity: 1, bedSizeLabel: 'Bujang', movable: true, removable: true },
      { id: `p_${rid}_desk`, kind: 'desk', label: 'Meja Rosak', roomId: rid, x: r.x2 - 0.9, y: 0, z: r.z2 - 1.65, rotY: -Math.PI / 2 + 0.12, broken: true, dirty: true, qualityPoints: 0, movable: true, removable: true },
      { id: `p_${rid}_chair`, kind: 'chair', label: 'Kerusi Patah', roomId: rid, x: r.x2 - 1.8, y: 0, z: r.z2 - 2.2, rotY: 1.9, broken: true, dirty: true, qualityPoints: 0, movable: true, removable: true },
      { id: `p_${rid}_sink`, kind: 'sink', label: 'Sinki Kotor', roomId: rid, x: r.x2 - 0.45, y: 0, z: r.z1 + 1.45, rotY: -Math.PI / 2, broken: true, dirty: true, qualityPoints: 0, inBathroom: true, fixedAnchor: 'sink', movable: false, removable: true },
      { id: `p_${rid}_mirror`, kind: 'mirror', label: 'Cermin Pecah', roomId: rid, x: r.x2 - 0.15, y: 1.42, z: r.z1 + 1.45, rotY: -Math.PI / 2, broken: true, dirty: true, qualityPoints: 0, inBathroom: true, fixedAnchor: 'mirror', movable: false, removable: true },
      { id: `p_${rid}_toilet`, kind: 'toilet', label: 'Tandas Rosak', roomId: rid, x: r.x2 - 0.55, y: 0, z: r.z1 + 0.52, rotY: 0, broken: true, dirty: true, qualityPoints: 0, inBathroom: true, fixedAnchor: 'toilet', movable: false, removable: true },
      { id: `p_${rid}_trash`, kind: 'trash_bag', label: 'Sampah Bersepah', roomId: rid, x: r.x1 + 2.4, y: 0, z: r.z2 - 1.15, rotY: 0.4, broken: true, dirty: true, qualityPoints: 0, movable: true, removable: true }
    );
    messSpots.push(
      { id: `m_${rid}_1`, roomId: rid, label: 'Kotoran Lantai', type: 'floor_dirt', x: r.x1 + 1.9, z: r.z1 + 3.4, cleanDuration: 1.4, complaintPoints: 18 },
      { id: `m_${rid}_2`, roomId: rid, label: 'Habuk & Kertas', type: 'trash', x: r.x2 - 1.4, z: r.z2 - 0.9, cleanDuration: 1.2, complaintPoints: 14 }
    );
  }

  // Bilik 4 & 6: Kosong sepenuhnya (tiada barang, tiada sinki, lampu tanpa mentol)
  // Plus minimal dust spot so player can still clean the bare floor
  for (const rid of ['bilik_4', 'bilik_6'] as RoomId[]) {
    const r = ROOM_ZONES[rid];
    messSpots.push({
      id: `m_${rid}_dust`,
      roomId: rid,
      label: 'Debu Lantai',
      type: 'floor_dirt',
      x: r.x1 + 2.2,
      z: r.z1 + 3.6,
      cleanDuration: 1.3,
      complaintPoints: 12,
    });
  }

  // Seed 1 initial pending guest request for Bilik 1 so player sees live Booking immediately
  const initialBookings: GuestBooking[] = [
    {
      id: nextUid('bk'),
      guestName: 'Aiman Hakim',
      guestsCount: 2,
      roomId: 'bilik_1',
      offeredPrice: 120,
      nights: 1,
      status: 'pending',
    },
  ];

  // Initial missions in top-left HUD
  const missions = [
    {
      id: 'mis_photo_b1',
      roomId: 'bilik_1' as RoomId,
      title: 'Ambil gambar Bilik 1 (Slot 1 Kamera) & hantar di PC',
      type: 'setup' as const,
      completed: false,
    },
    {
      id: 'mis_repair_b2',
      roomId: 'bilik_2' as RoomId,
      title: 'Kumpul duit & baiki Bilik 2 (cuci, cat, ganti aircond & barang)',
      type: 'repair' as const,
      completed: false,
    },
  ];

  return {
    money: 450,
    day: 1,
    ratingsHistory: [4.2],
    averageRating: 4.2,
    rooms,
    props,
    messSpots,
    deliveryBoxes: [],
    photos: [],
    bookings: initialBookings,
    missions,
    inventory: [
      { index: 0, kind: 'camera', label: 'Kamera' },
      { index: 1, kind: 'flashlight', label: 'Lampu Suluh' },
      { index: 2, kind: 'empty', label: 'Kosong' },
      { index: 3, kind: 'empty', label: 'Kosong' },
    ],
    activeSlot: 0,
    flashlightOn: false,
    recentLogs: ['Hotel dibuka dengan Bilik 1 aktif dan RM 450.'],
  };
}

// Compute live audit (used silently on photo submission & for fair price / point math)
export function auditRoom(state: GameState, roomId: RoomId): RoomAudit {
  const room = state.rooms[roomId];
  const zone = ROOM_ZONES[roomId];
  const area = Math.round((zone.x2 - zone.x1) * (zone.z2 - zone.z1));
  const roomProps = state.props.filter((p) => p.roomId === roomId);
  const roomMess = state.messSpots.filter((m) => m.roomId === roomId);

  const goodBeds = roomProps.filter(
    (p) => (p.kind === 'bed_single' || p.kind === 'bed_queen' || p.kind === 'bed_bunk') && !p.broken
  );
  const bestBed = goodBeds.sort((a, b) => (b.bedCapacity ?? 1) - (a.bedCapacity ?? 1))[0];
  const bedCapacity = goodBeds.reduce((sum, b) => sum + (b.bedCapacity ?? 1), 0);
  const bedSizeLabel = bestBed ? bestBed.bedSizeLabel ?? 'Bujang' : 'Tiada katil';

  const hasWorkingLight = room.hasCeilingBulb && !room.lightBroken;
  const hasWorkingMirror = room.hasMirror && !room.mirrorBroken;
  const hasWorkingAircond = room.hasAircond && room.aircondWorking;
  const hasSink = roomProps.some((p) => p.kind === 'sink' && !p.broken);
  const hasToilet = roomProps.some((p) => p.kind === 'toilet' && !p.broken);
  const hasBathroomBasics = hasSink && hasToilet;
  const hasDesk = roomProps.some((p) => p.kind === 'desk' && !p.broken);
  const hasSpecialRoomGear =
    hasDesk &&
    roomProps.some((p) => p.kind === 'chair' && !p.broken) &&
    roomProps.some((p) => (p.kind === 'pc_setup' || p.kind === 'laptop') && !p.broken);

  const brokenProps = roomProps.filter((p) => p.broken);
  const dirtyProps = roomProps.filter((p) => p.dirty || p.unmade);
  const brokenCount =
    brokenProps.length +
    (room.lightBroken ? 1 : 0) +
    (room.mirrorBroken ? 1 : 0) +
    (!room.aircondWorking ? 1 : 0);
  const messCount = roomMess.length + dirtyProps.length;

  // Point Kualiti: reward working furniture, decoration, lighting, aircond, clean paint
  let qualityPoints = 0;
  for (const p of roomProps) {
    if (!p.broken) qualityPoints += p.qualityPoints;
  }
  if (hasWorkingLight) qualityPoints += 12;
  if (hasWorkingAircond) qualityPoints += 20;
  if (hasWorkingMirror) qualityPoints += 8;
  if (room.wallPaintedClean) qualityPoints += 12;

  // Point Alasan: reasons guests give bad ratings (broken items, mess, bad paint, dim light)
  let complaintPoints = 0;
  for (const m of roomMess) {
    complaintPoints += m.complaintPoints;
  }
  for (const p of brokenProps) {
    complaintPoints += p.kind === 'trash_bag' ? 16 : 20;
  }
  for (const p of dirtyProps) {
    if (!p.broken) complaintPoints += 12;
  }
  if (!hasWorkingLight) complaintPoints += 28;
  if (room.mirrorBroken) complaintPoints += 22;
  if (!hasWorkingAircond) complaintPoints += 20;
  if (!room.wallPaintedClean) complaintPoints += 14;
  if (!hasSink && bedCapacity > 0) complaintPoints += 16;
  if (!hasToilet && bedCapacity > 0) complaintPoints += 18;
  if (!hasDesk && bedCapacity > 0) complaintPoints += 8;

  const cleanliness: RoomAudit['cleanliness'] =
    messCount === 0 && brokenCount === 0 && room.wallPaintedClean
      ? 'bersih'
      : messCount <= 2 && brokenProps.length <= 1
      ? 'bersepah'
      : 'kotor';

  const atmosphere: RoomAudit['atmosphere'] =
    !hasWorkingLight
      ? 'malap'
      : brokenCount >= 2 || !room.wallPaintedClean
      ? 'rosak'
      : qualityPoints >= 95
      ? 'ceria'
      : 'sederhana';

  // Fair price (harga wajar) formula based on room criteria in section 8
  let fairPrice = 35; // base room space
  fairPrice += Math.round(qualityPoints * 0.65);
  if (hasWorkingAircond) fairPrice += 20;
  if (hasSpecialRoomGear) fairPrice += 45;
  fairPrice -= Math.round(complaintPoints * 0.35);
  fairPrice = Math.max(40, Math.min(450, Math.round(fairPrice / 5) * 5));

  // Rentable condition: needs working bed (or special room gear), working light, no broken mirror/aircond optional?
  // Per MD: Bilik 1 complete, other rooms must be repaired (basic bed or special room + working light + bathroom sink/toilet + working aircond)
  const isRentable =
    (bedCapacity > 0 || hasSpecialRoomGear) &&
    hasWorkingLight &&
    hasWorkingAircond &&
    hasWorkingMirror &&
    hasBathroomBasics &&
    brokenProps.length === 0;

  return {
    roomSizeLabel: area >= 28 ? 'Sederhana Luas' : 'Standard',
    roomAreaSqm: area,
    bedCapacity: bedCapacity || (hasSpecialRoomGear ? 1 : 0),
    bedSizeLabel: bedCapacity > 0 ? bedSizeLabel : hasSpecialRoomGear ? 'Bilik Khas' : 'Tiada katil',
    atmosphere,
    wallPaintHex: room.wallPaintHex,
    wallPaintName: room.wallPaintName,
    objectLabels: roomProps.filter((p) => !p.broken).map((p) => p.label),
    hasWorkingLight,
    hasWorkingMirror,
    hasWorkingAircond,
    hasBathroomBasics,
    hasDesk,
    hasSpecialRoomGear,
    cleanliness,
    brokenCount,
    messCount,
    qualityPoints,
    complaintPoints,
    fairPrice,
    isRentable,
  };
}

// Re-sync room status flags after any edit (repair, place, clean)
export function syncRoomStatus(state: GameState, roomId: RoomId): void {
  const room = state.rooms[roomId];
  const audit = auditRoom(state, roomId);
  room.isSpecialRoom = audit.hasSpecialRoomGear;
  if (audit.isRentable) {
    room.status = 'aktif';
    if (room.pricePerDay <= 0) {
      room.pricePerDay = audit.fairPrice;
    }
  } else if (room.id !== 'bilik_1' && !room.currentGuestId) {
    room.status = 'rosak';
    room.bookingOpen = false;
  }
}

// Calculate booking probability [0..1] based on price vs fairPrice, qualityPoints, lights, rating (section 8 & 8.1)
export function calculateBookingChance(
  room: RoomState,
  audit: RoomAudit,
  averageRating: number
): number {
  if (!room.bookingOpen) return 0;
  if (!audit.hasWorkingLight) return 0.08; // "Lampu rosak boleh buat tetamu tak nak sewa"
  const price = Math.max(10, room.pricePerDay);
  const fair = Math.max(40, audit.fairPrice);
  const ratio = price / fair;

  let chance = 0.65;
  if (ratio <= 0.85) chance += 0.15; // F1: deep discounts no longer dominate
  else if (ratio <= 1.05) chance += 0.1;
  else if (ratio <= 1.25) chance -= (ratio - 1.05) * 1.5;
  else if (ratio <= 1.55) chance -= 0.3 + (ratio - 1.25) * 1.7;
  else chance = 0.04;

  // Point Kualiti speeds up / increases bookings even at higher prices
  chance += Math.min(0.22, audit.qualityPoints / 550);
  // Hotel average rating strongly influences incoming demand
  chance += (averageRating - 3.0) * 0.09;
  return Math.max(0.02, Math.min(0.98, chance));
}

// Calculate 1-5 star guest rating based on Point Alasan (section 9.6)
export function calculateGuestRating(complaintPoints: number, qualityPoints: number, rng: () => number): number {
  const base = 5.0 - complaintPoints / 22 + Math.min(0.5, qualityPoints / 260);
  const jitter = (rng() - 0.5) * 0.8;
  const raw = Math.round((base + jitter) * 10) / 10;
  return Math.max(1, Math.min(5, Math.round(raw)));
}

export function recalcAverageRating(history: number[]): number {
  if (history.length === 0) return 4.0;
  const slice = history.slice(-12);
  const avg = slice.reduce((a, b) => a + b, 0) / slice.length;
  return Math.round(avg * 10) / 10;
}

// Handle check-in into a room (supports section 9.4 messy check-in 3 outcomes!)
export function performCheckIn(
  state: GameState,
  bookingId: string,
  rng: () => number = Math.random
): { ok: boolean; message: string; outcome: 'normal' | 'leave_refund' | 'stay_bad_rating' | 'stay_ignore' } {
  const booking = state.bookings.find((b) => b.id === bookingId);
  if (!booking || booking.status !== 'pending') {
    return { ok: false, message: 'Tempahan tidak sah.', outcome: 'normal' };
  }
  const room = state.rooms[booking.roomId];
  if (!room.bookingOpen) {
    return { ok: false, message: 'Booking bilik ini sedang OFF. Klik Open dahulu.', outcome: 'normal' };
  }
  if (room.currentGuestId) {
    return { ok: false, message: 'Bilik ini masih ada tetamu.', outcome: 'normal' };
  }

  const audit = auditRoom(state, room.id);
  const isMessy = audit.messCount > 0 || audit.brokenCount > 0 || !room.wallPaintedClean;

  if (isMessy) {
    const roll = rng();
    if (roll < 0.35) {
      // Outcome 1: Keluar balik, duit tertolak & rating buruk
      const penalty = Math.min(state.money, Math.round(room.pricePerDay * 0.4));
      state.money = Math.max(0, state.money - penalty);
      const badRating = rng() < 0.5 ? 1 : 2;
      state.ratingsHistory.push(badRating);
      state.averageRating = recalcAverageRating(state.ratingsHistory);
      room.lastRating = badRating;
      room.lastCheckoutNote = 'Tetamu terus keluar kerana bilik bersepah!';
      room.bookingOpen = false;
      booking.status = 'rejected';
      booking.ratingGiven = badRating;
      booking.outcomeNote = `Keluar balik (-RM ${penalty}, ${badRating}★)`;
      state.recentLogs.unshift(`${booking.guestName} keluar balik dari ${room.name} (-RM ${penalty}, ${badRating}★).`);
      return {
        ok: true,
        outcome: 'leave_refund',
        message: `${booking.guestName} terus keluar kerana ${room.name} bersepah! (-RM ${penalty}, ${badRating}★)`,
      };
    } else if (roll < 0.72) {
      // Outcome 2: Tetap masuk tetapi beri rating buruk
      booking.status = 'checked_in';
      booking.checkedInDay = state.day;
      booking.remainingSeconds = 26;
      booking.messyBehavior = 'messy';
      booking.outcomeNote = 'Tetap masuk tetapi tidak puas hati';
      room.currentGuestId = booking.id;
      room.needsInspection = false;
      state.money += booking.offeredPrice;
      const badRating = 2;
      state.ratingsHistory.push(badRating);
      state.averageRating = recalcAverageRating(state.ratingsHistory);
      room.lastRating = badRating;
      state.recentLogs.unshift(`${booking.guestName} masuk ${room.name} walaupun bersepah (+RM ${booking.offeredPrice}, ${badRating}★).`);
      return {
        ok: true,
        outcome: 'stay_bad_rating',
        message: `${booking.guestName} tetap masuk ${room.name} tetapi beri rating buruk (${badRating}★). (+RM ${booking.offeredPrice})`,
      };
    } else {
      // Outcome 3: Tetap masuk dan tidak peduli
      booking.status = 'checked_in';
      booking.checkedInDay = state.day;
      booking.remainingSeconds = 26;
      booking.messyBehavior = 'tidy';
      booking.outcomeNote = 'Tetap masuk & tidak peduli';
      room.currentGuestId = booking.id;
      room.needsInspection = false;
      state.money += booking.offeredPrice;
      state.recentLogs.unshift(`${booking.guestName} masuk ${room.name} tanpa mengadu (+RM ${booking.offeredPrice}).`);
      return {
        ok: true,
        outcome: 'stay_ignore',
        message: `${booking.guestName} tetap masuk & tidak peduli keadaan bilik. (+RM ${booking.offeredPrice})`,
      };
    }
  }

  // Clean check-in
  booking.status = 'checked_in';
  booking.checkedInDay = state.day;
  booking.remainingSeconds = 26;
  booking.messyBehavior = rng() < 0.35 ? 'tidy' : rng() < 0.8 ? 'messy' : 'destructive';
  room.currentGuestId = booking.id;
  room.needsInspection = false;
  state.money += booking.offeredPrice;
  state.recentLogs.unshift(`${booking.guestName} daftar masuk ${room.name} (+RM ${booking.offeredPrice}).`);
  return {
    ok: true,
    outcome: 'normal',
    message: `${booking.guestName} daftar masuk ${room.name}. (+RM ${booking.offeredPrice})`,
  };
}

// Check-out guest, turn booking OFF, add top-left mission, vary post-stay room condition (section 9.1, 9.2, 9.6)
export function performCheckOut(
  state: GameState,
  roomId: RoomId,
  rng: () => number = Math.random
): { ok: boolean; message: string; rating: number } {
  const room = state.rooms[roomId];
  if (!room.currentGuestId) {
    return { ok: false, message: 'Tiada tetamu dalam bilik ini.', rating: 0 };
  }
  const booking = state.bookings.find((b) => b.id === room.currentGuestId);
  const preAudit = auditRoom(state, roomId);
  const rating = calculateGuestRating(preAudit.complaintPoints, preAudit.qualityPoints, rng);

  state.ratingsHistory.push(rating);
  state.averageRating = recalcAverageRating(state.ratingsHistory);
  room.lastRating = rating;

  if (booking) {
    booking.status = 'checked_out';
    booking.ratingGiven = rating;
    booking.remainingSeconds = 0;
  }
  room.currentGuestId = null;
  // Section 9.1: Booking room turns OFF automatically on check-out!
  room.bookingOpen = false;
  room.needsInspection = true;

  // Varied post-stay condition (section 9.2)
  const zone = ROOM_ZONES[roomId];
  const roll = rng();
  const issues: string[] = [];

  if (roll < 0.25) {
    room.lastCheckoutNote = 'Bilik ditinggalkan bersih & tersusun rapi.';
  } else {
    // 1) Cadar tidak dilipat / cadar kotor
    const bed = state.props.find(
      (p) => p.roomId === roomId && (p.kind === 'bed_single' || p.kind === 'bed_queen' || p.kind === 'bed_bunk')
    );
    if (bed) {
      bed.unmade = true;
      bed.dirty = rng() < 0.55;
      state.messSpots.push({
        id: nextUid('mess'),
        roomId,
        label: bed.dirty ? 'Cadar Kotor' : 'Cadar Tidak Dilipat',
        type: bed.dirty ? 'dirty_sheet' : 'unmade_bed',
        x: bed.x,
        z: bed.z + 0.3,
        cleanDuration: 1.4,
        complaintPoints: bed.dirty ? 18 : 12,
      });
      issues.push(bed.dirty ? 'cadar kotor' : 'cadar tidak dilipat');
    }
    // 2) Bilik kotor
    if (rng() < 0.72) {
      state.messSpots.push({
        id: nextUid('mess'),
        roomId,
        label: 'Bilik Kotor',
        type: 'floor_dirt',
        x: zone.x1 + 1.8 + rng() * 1.4,
        z: zone.z1 + 2.8 + rng() * 1.6,
        cleanDuration: 1.3,
        complaintPoints: 16,
      });
      issues.push('bilik kotor');
    }
    // 3) Destructive rare events: cermin pecah atau lampu rosak
    if (roll > 0.76) {
      if (rng() < 0.55 && room.hasMirror && !room.mirrorBroken) {
        room.mirrorBroken = true;
        const mirror = state.props.find((p) => p.roomId === roomId && p.kind === 'mirror');
        if (mirror) mirror.broken = true;
        issues.push('cermin pecah (perlu ganti di PC)');
      } else if (!room.lightBroken) {
        room.lightBroken = true;
        issues.push('lampu rosak (perlu mentol baru di PC)');
      }
    }
    room.lastCheckoutNote = `Perlu periksa: ${issues.join(', ')}.`;
  }

  // Add top-left mission on check-out (section 9.1)
  state.missions = state.missions.filter((m) => !(m.type === 'checkout' && m.roomId === roomId));
  state.missions.unshift({
    id: nextUid('mis'),
    roomId,
    title: `Check-out ${room.name} (${rating}★) — Periksa bilik & buka semula booking di PC`,
    type: 'checkout',
    completed: false,
  });

  state.recentLogs.unshift(`${room.name} check-out (${rating}★). Booking bilik OFF.`);
  return {
    ok: true,
    rating,
    message: `${room.name} check-out! Rating: ${rating}★. Booking OFF.`,
  };
}

// Spawn a delivery box inside Tempat kotak when buying online (section 7.7)
export function purchaseShopItem(
  state: GameState,
  itemId: string
): { ok: boolean; message: string; box?: DeliveryBox } {
  const def = getShopItem(itemId);
  if (!def) return { ok: false, message: 'Barang tidak dijumpai.' };
  if (state.money < def.price) {
    return { ok: false, message: `Duit tidak mencukupi. Perlu RM ${def.price}.` };
  }

  state.money -= def.price;
  const usedIdx = state.deliveryBoxes.length % BOX_SPAWN_SLOTS.length;
  const baseSlot = BOX_SPAWN_SLOTS[usedIdx];
  const jitterX = Math.floor(state.deliveryBoxes.length / BOX_SPAWN_SLOTS.length) * 0.25;
  const box: DeliveryBox = {
    id: nextUid('box'),
    itemId: def.id,
    kind: def.kind,
    label: def.name,
    boxSize: def.boxSize,
    x: baseSlot.x + jitterX,
    z: baseSlot.z,
    rotY: 0,
    qualityPoints: def.qualityPoints,
    bedCapacity: def.bedCapacity,
    bedSizeLabel: def.bedSizeLabel,
    paintColor: def.paintColor,
    isConsumable: def.isConsumable,
  };
  state.deliveryBoxes.push(box);
  state.recentLogs.unshift(`Beli ${def.name} (-RM ${def.price}). Kotak muncul di Tempat kotak.`);
  return {
    ok: true,
    box,
    message: `Berjaya beli ${def.name}! Kotak sedia di Tempat kotak.`,
  };
}

// Generate an incoming booking request for open rooms
export function maybeSpawnBooking(state: GameState, rng: () => number = Math.random): GuestBooking | null {
  const openRooms = ROOM_IDS.filter(
    (id) => state.rooms[id].bookingOpen && !state.rooms[id].currentGuestId
  );
  if (openRooms.length === 0) return null;

  for (const rid of openRooms) {
    const hasPending = state.bookings.some((b) => b.roomId === rid && b.status === 'pending');
    if (hasPending) continue;
    const room = state.rooms[rid];
    const audit = room.submittedAudit ?? auditRoom(state, rid);
    const chance = calculateBookingChance(room, audit, state.averageRating);
    if (rng() < chance) {
      const name = GUEST_NAMES[Math.floor(rng() * GUEST_NAMES.length)];
      const booking: GuestBooking = {
        id: nextUid('bk'),
        guestName: name,
        guestsCount: Math.max(1, audit.bedCapacity || 1),
        roomId: rid,
        offeredPrice: room.pricePerDay || audit.fairPrice,
        nights: 1,
        status: 'pending',
      };
      state.bookings.unshift(booking);
      state.recentLogs.unshift(`Tempahan baharu: ${name} untuk ${room.name} (RM ${booking.offeredPrice}).`);
      return booking;
    }
  }
  return null;
}

// Submit a captured room photo to register/update a room (section 4.2)
// C6 fix: the photo must actually have been captured in this room's zone — a
// lobby snapshot can no longer be registered as "Bilik 1".
export function submitRoomPhoto(
  state: GameState,
  roomId: RoomId,
  photoId: string
): { ok: boolean; message: string } {
  const photo = state.photos.find((p) => p.id === photoId);
  if (!photo) return { ok: false, message: 'Gambar tidak dijumpai.' };
  if (photo.capturedInRoomId !== roomId) {
    return {
      ok: false,
      message: 'Gambar ini tidak diambil di bilik tersebut. Ambil gambar di dalam bilik dahulu.',
    };
  }
  const room = state.rooms[roomId];
  room.submittedPhotoId = photo.id;
  room.submittedAudit = { ...photo.snapshotAudit };
  if (room.pricePerDay <= 0) {
    room.pricePerDay = photo.snapshotAudit.fairPrice;
  }
  // Complete setup mission if Bilik 1 photo submitted
  if (roomId === 'bilik_1') {
    state.missions = state.missions.map((m) =>
      m.id === 'mis_photo_b1' ? { ...m, completed: true } : m
    );
  }
  state.recentLogs.unshift(`Gambar dihantar untuk ${room.name}.`);
  return {
    ok: true,
    message: `Gambar berjaya didaftarkan untuk ${room.name}.`,
  };
}

// C5: advance the hotel day — utilities & upkeep charge per operational room.
// Gives the day loop economic weight (rooms only earn while they cost nothing? no longer).
export function advanceDay(state: GameState): { day: number; upkeep: number } {
  state.day += 1;
  let upkeep = 0;
  for (const rid of ROOM_IDS) {
    const r = state.rooms[rid];
    if (r.status === 'aktif') {
      if (r.hasCeilingBulb && !r.lightBroken) upkeep += 10;
      if (r.hasAircond && r.aircondWorking) upkeep += 15;
    }
  }
  state.money = Math.max(0, state.money - upkeep);
  state.recentLogs.unshift(`Hari ${state.day}: utiliti & penyelenggaraan -RM ${upkeep}.`);
  return { day: state.day, upkeep };
}

// Helper to clean a mess spot (costs RM 0 per section 9.3!)
export function cleanMessSpot(state: GameState, messId: string): { ok: boolean; roomId?: RoomId } {
  const idx = state.messSpots.findIndex((m) => m.id === messId);
  if (idx === -1) return { ok: false };
  const spot = state.messSpots[idx];
  state.messSpots.splice(idx, 1);

  if (spot.type === 'unmade_bed' || spot.type === 'dirty_sheet') {
    const bed = state.props.find(
      (p) =>
        p.roomId === spot.roomId &&
        (p.kind === 'bed_single' || p.kind === 'bed_queen' || p.kind === 'bed_bunk')
    );
    if (bed) {
      bed.unmade = false;
      bed.dirty = false;
    }
  }
  const remainingInRoom = state.messSpots.filter((m) => m.roomId === spot.roomId).length;
  if (remainingInRoom === 0) {
    state.rooms[spot.roomId].floorClean = true;
    state.rooms[spot.roomId].needsInspection = false;
  }
  syncRoomStatus(state, spot.roomId);
  return { ok: true, roomId: spot.roomId };
}
