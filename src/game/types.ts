export type RoomId =
  | 'bilik_1'
  | 'bilik_2'
  | 'bilik_3'
  | 'bilik_4'
  | 'bilik_5'
  | 'bilik_6';

export type ZoneId =
  | RoomId
  | 'lobi'
  | 'laluan_atas'
  | 'laluan_bawah'
  | 'tempat_kotak'
  | 'bilik_air_lobi'
  | 'stor';

export type GameScreenState = 'title' | 'playing' | 'paused' | 'pc';

export type ShopCategory =
  | 'katil'
  | 'hiasan'
  | 'bilik_air'
  | 'perabot'
  | 'tekstil'
  | 'pencahayaan'
  | 'pembaikan'
  | 'pendingin'
  | 'elektrik'
  | 'dapur'
  | 'teknologi'
  | 'pembersihan'
  | 'keselamatan';

export type PropKind =
  | 'bed_single'
  | 'bed_queen'
  | 'bed_bunk'
  | 'painting'
  | 'plant'
  | 'rug'
  | 'sink'
  | 'toilet'
  | 'shower'
  | 'mirror'
  | 'desk'
  | 'chair'
  | 'wardrobe'
  | 'shelf'
  | 'bedsheet'
  | 'pillow_set'
  | 'blanket'
  | 'towel_set'
  | 'ceiling_light'
  | 'lightbulb'
  | 'table_lamp'
  | 'wall_paint'
  | 'mirror_replace'
  | 'aircond'
  | 'wall_switch'
  | 'fan'
  | 'fridge'
  | 'kettle'
  | 'microwave'
  | 'tv'
  | 'tv_unit'
  | 'wall_clock'
  | 'bath_mat'
  | 'towel_stack'
  | 'slippers'
  | 'pc_setup'
  | 'laptop'
  | 'router'
  | 'broom_mop'
  | 'safe_box'
  | 'smoke_alarm'
  | 'trash_bag'
  | 'bedside_table';

export type BoxSize = 'small' | 'medium' | 'large';

export interface ShopItemDef {
  id: string;
  name: string;
  category: ShopCategory;
  kind: PropKind;
  price: number;
  qualityPoints: number;
  boxSize: BoxSize;
  bedCapacity?: number;
  bedSizeLabel?: string;
  description: string;
  isConsumable?: boolean;
  paintColor?: string;
  suggested?: boolean;
}

export interface PlacedProp {
  id: string;
  kind: PropKind;
  label: string;
  roomId: ZoneId;
  x: number;
  y: number;
  z: number;
  rotY: number;
  rotX?: number;
  rotZ?: number;
  broken: boolean;
  dirty: boolean;
  unmade?: boolean;
  // Set when a textile box (cadar/bantal/selimut) is applied to a bed — brighter dressing
  freshLinen?: boolean;
  qualityPoints: number;
  inBathroom?: boolean;
  bedCapacity?: number;
  bedSizeLabel?: string;
  fixedAnchor?: 'ceiling_light' | 'aircond' | 'mirror' | 'sink' | 'toilet' | 'shower';
  movable: boolean;
  removable: boolean;
}

export interface MessSpot {
  id: string;
  roomId: RoomId;
  label: string;
  type: 'floor_dirt' | 'trash' | 'unmade_bed' | 'dirty_sheet';
  x: number;
  z: number;
  cleanDuration: number; // seconds to hold E
  complaintPoints: number;
}

export interface DeliveryBox {
  id: string;
  itemId: string;
  kind: PropKind;
  label: string;
  boxSize: BoxSize;
  x: number;
  z: number;
  rotY: number;
  qualityPoints: number;
  bedCapacity?: number;
  bedSizeLabel?: string;
  paintColor?: string;
  isConsumable?: boolean;
}

export interface RoomAudit {
  roomSizeLabel: string;
  roomAreaSqm: number;
  bedCapacity: number;
  bedSizeLabel: string;
  atmosphere: 'ceria' | 'sederhana' | 'malap' | 'rosak';
  wallPaintHex: string;
  wallPaintName: string;
  objectLabels: string[];
  hasWorkingLight: boolean;
  hasWorkingMirror: boolean;
  hasWorkingAircond: boolean;
  hasBathroomBasics: boolean;
  hasDesk: boolean;
  hasSpecialRoomGear: boolean;
  cleanliness: 'bersih' | 'bersepah' | 'kotor';
  brokenCount: number;
  messCount: number;
  qualityPoints: number;
  complaintPoints: number;
  fairPrice: number;
  isRentable: boolean;
}

export interface RoomPhoto {
  id: string;
  dataUrl: string;
  capturedInRoomId: ZoneId;
  capturedAtDay: number;
  label: string;
  // Silently captured real inspection data at shutter click
  snapshotAudit: RoomAudit;
}

export interface GuestBooking {
  id: string;
  guestName: string;
  guestsCount: number;
  roomId: RoomId;
  offeredPrice: number;
  nights: number;
  status: 'pending' | 'checked_in' | 'checked_out' | 'rejected';
  checkedInDay?: number;
  remainingSeconds?: number;
  messyBehavior?: 'tidy' | 'messy' | 'destructive';
  ratingGiven?: number;
  outcomeNote?: string;
}

export interface RoomState {
  id: RoomId;
  number: number;
  name: string;
  initialMode: 'active' | 'broken_furnished' | 'broken_empty';
  status: 'aktif' | 'rosak';
  bookingOpen: boolean;
  pricePerDay: number;
  wallPaintHex: string;
  wallPaintName: string;
  wallPaintedClean: boolean;
  floorClean: boolean;
  hasCeilingBulb: boolean;
  lightBroken: boolean;
  mirrorBroken: boolean;
  hasMirror: boolean;
  aircondWorking: boolean;
  hasAircond: boolean;
  submittedPhotoId: string | null;
  submittedAudit: RoomAudit | null;
  currentGuestId: string | null;
  lastCheckoutNote: string | null;
  lastRating: number | null;
  needsInspection: boolean;
  isSpecialRoom: boolean;
}

export interface MissionItem {
  id: string;
  roomId?: RoomId;
  title: string;
  type: 'checkout' | 'repair' | 'setup';
  completed: boolean;
}

export interface InventorySlot {
  index: 0 | 1 | 2 | 3;
  kind: 'camera' | 'flashlight' | 'box' | 'prop' | 'empty';
  label: string;
  refId?: string;
  boxData?: DeliveryBox;
  propData?: PlacedProp;
}

export interface ToastNotice {
  id: string;
  text: string;
  tone: 'info' | 'good' | 'warn';
}

export interface GameState {
  money: number;
  day: number;
  ratingsHistory: number[];
  averageRating: number;
  rooms: Record<RoomId, RoomState>;
  props: PlacedProp[];
  messSpots: MessSpot[];
  deliveryBoxes: DeliveryBox[];
  photos: RoomPhoto[];
  bookings: GuestBooking[];
  missions: MissionItem[];
  inventory: [InventorySlot, InventorySlot, InventorySlot, InventorySlot];
  activeSlot: 0 | 1 | 2 | 3;
  flashlightOn: boolean;
  recentLogs: string[];
}

export interface InteractionPrompt {
  keyLabel: string;
  label: string;
  sublabel?: string;
  holdToClean?: boolean;
  cannotClean?: boolean;
  canPickupMove?: boolean;
  targetType:
    | 'pc'
    | 'door'
    | 'box'
    | 'mess'
    | 'prop'
    | 'wall'
    | 'light_socket'
    | 'mirror_slot'
    | 'aircond_slot'
    | 'trash_bin'
    | 'none';
  targetId?: string;
  roomId?: ZoneId;
}

export interface PlayerPose {
  x: number;
  z: number;
  yaw: number;
}
