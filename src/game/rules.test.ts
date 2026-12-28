import test from 'node:test';
import assert from 'node:assert/strict';
import {
  DOORS,
  PLAYER_SPAWN,
  ROOM_ZONES,
  EXTRA_ZONES,
  computeDoorObstacle,
  isPointReachable,
  resolvePlayerCollision,
} from './floorPlan';
import { PAINT_NAME_MAP, SHOP_ITEMS } from './catalog';
import {
  auditRoom,
  calculateBookingChance,
  calculateGuestRating,
  cleanMessSpot,
  createInitialGameState,
  advanceDay,
  performCheckIn,
  performCheckOut,
  purchaseShopItem,
  submitRoomPhoto,
} from './rules';

test('floor plan connectivity: player spawn can reach every room, Tempat kotak, Bilik air Lobi, and Stor', () => {
  const targets = [
    { name: 'Bilik 1', x: -7.5, z: -7.8 },
    { name: 'Bilik 2', x: -2.8, z: -7.8 },
    { name: 'Bilik 3', x: 2.2, z: -7.8 },
    { name: 'Bilik 4', x: 7.2, z: -7.8 },
    { name: 'Bilik 5', x: 2.2, z: -0.5 },
    { name: 'Bilik 6', x: 7.2, z: -0.5 },
    { name: 'Tempat kotak', x: 2.5, z: 5.0 },
    { name: 'Bilik air Lobi', x: 7.0, z: 3.8 },
    { name: 'Stor', x: 7.2, z: 6.5 },
    { name: 'Laluan Atas', x: 0.0, z: -4.8 },
    { name: 'Laluan Bawah', x: 4.5, z: 9.8 },
  ];

  for (const t of targets) {
    assert.equal(
      isPointReachable(PLAYER_SPAWN.x, PLAYER_SPAWN.z, t.x, t.z),
      true,
      `Expected ${t.name} (${t.x}, ${t.z}) to be reachable from spawn`
    );
  }
  assert.ok(ROOM_ZONES.bilik_1 && EXTRA_ZONES.length >= 5);
});

test('collision keeps player inside building perimeter', () => {
  const clamped = resolvePlayerCollision(-50, 99);
  assert.ok(clamped.x > -10 && clamped.x < 10);
  assert.ok(clamped.z > -12 && clamped.z < 12);
});

test('initial state: only Bilik 1 is active with working aircond; Bilik 4 and 6 are empty', () => {
  const state = createInitialGameState();
  assert.equal(state.rooms.bilik_1.status, 'aktif');
  assert.equal(state.rooms.bilik_1.aircondWorking, true);
  assert.equal(state.rooms.bilik_2.status, 'rosak');
  assert.equal(state.rooms.bilik_2.aircondWorking, false);
  assert.equal(state.rooms.bilik_4.initialMode, 'broken_empty');
  assert.equal(state.rooms.bilik_4.hasCeilingBulb, false);
  assert.equal(state.rooms.bilik_6.initialMode, 'broken_empty');
  assert.equal(state.props.filter((p) => p.roomId === 'bilik_4').length, 0);
  assert.equal(state.inventory.length, 4);
  assert.equal(state.inventory[0].kind, 'camera');
  assert.equal(state.inventory[1].kind, 'flashlight');
});

test('purchasing an item deducts RM and spawns a sized box in Tempat kotak', () => {
  const state = createInitialGameState();
  const startMoney = state.money;
  const res = purchaseShopItem(state, 'mentol_led');
  assert.equal(res.ok, true);
  assert.equal(state.money, startMoney - 20);
  assert.equal(state.deliveryBoxes.length, 1);
  assert.equal(state.deliveryBoxes[0].boxSize, 'small');
  assert.ok(state.deliveryBoxes[0].x >= 0 && state.deliveryBoxes[0].x <= 5);
  assert.ok(state.deliveryBoxes[0].z >= 2.2 && state.deliveryBoxes[0].z <= 7.6);

  // Too expensive item fails cleanly
  const expensive = purchaseShopItem(state, 'pc_bilik_khas');
  const secondExpensive = purchaseShopItem(state, 'pc_bilik_khas');
  assert.equal(expensive.ok, true);
  assert.equal(secondExpensive.ok, false);
});

test('cleaning mess costs RM 0 and reduces Point Alasan', () => {
  const state = createInitialGameState();
  const before = auditRoom(state, 'bilik_2');
  const moneyBefore = state.money;
  const spot = state.messSpots.find((m) => m.roomId === 'bilik_2');
  assert.ok(spot);
  cleanMessSpot(state, spot.id);
  const after = auditRoom(state, 'bilik_2');
  assert.equal(state.money, moneyBefore);
  assert.ok(after.complaintPoints < before.complaintPoints);
});

test('check-out turns booking OFF and creates a top-left mission', () => {
  const state = createInitialGameState();
  const bk = state.bookings[0];
  const ci = performCheckIn(state, bk.id, () => 0.1);
  assert.equal(ci.ok, true);
  assert.equal(state.rooms.bilik_1.currentGuestId, bk.id);

  const co = performCheckOut(state, 'bilik_1', () => 0.85);
  assert.equal(co.ok, true);
  assert.equal(state.rooms.bilik_1.bookingOpen, false);
  assert.equal(state.rooms.bilik_1.currentGuestId, null);
  assert.ok(state.missions.some((m) => m.type === 'checkout' && m.roomId === 'bilik_1'));
});

test('messy check-in covers all 3 outcomes (leave+penalty, stay bad rating, stay ignore)', () => {
  const makeMessyState = () => {
    const s = createInitialGameState();
    s.messSpots.push({
      id: 'mess_test',
      roomId: 'bilik_1',
      label: 'Kotor',
      type: 'floor_dirt',
      x: -7,
      z: -8,
      cleanDuration: 1,
      complaintPoints: 15,
    });
    return s;
  };

  const s1 = makeMessyState();
  const money1 = s1.money;
  const out1 = performCheckIn(s1, s1.bookings[0].id, () => 0.1);
  assert.equal(out1.outcome, 'leave_refund');
  assert.ok(s1.money < money1);

  const s2 = makeMessyState();
  const out2 = performCheckIn(s2, s2.bookings[0].id, () => 0.5);
  assert.equal(out2.outcome, 'stay_bad_rating');
  assert.ok(s2.money > money1);

  const s3 = makeMessyState();
  const out3 = performCheckIn(s3, s3.bookings[0].id, () => 0.9);
  assert.equal(out3.outcome, 'stay_ignore');
  assert.ok(s3.money > money1);
});

test('broken light severely lowers booking probability and higher Point Alasan lowers star rating', () => {
  const state = createInitialGameState();
  const auditClean = auditRoom(state, 'bilik_1');
  const chanceClean = calculateBookingChance(state.rooms.bilik_1, auditClean, 4.5);
  state.rooms.bilik_1.lightBroken = true;
  const auditDark = auditRoom(state, 'bilik_1');
  const chanceDark = calculateBookingChance(state.rooms.bilik_1, auditDark, 4.5);
  assert.ok(chanceClean > 0.6);
  assert.ok(chanceDark < 0.15);

  const highRating = calculateGuestRating(0, 100, () => 0.5);
  const lowRating = calculateGuestRating(85, 10, () => 0.5);
  assert.ok(highRating >= 4);
  assert.ok(lowRating <= 2);
});

test('submitting a room photo records silent audit data for that room', () => {
  const state = createInitialGameState();
  const b1Audit = auditRoom(state, 'bilik_1');
  state.photos.push({
    id: 'ph_1',
    dataUrl: 'data:image/jpeg;base64,abc',
    capturedInRoomId: 'bilik_1',
    capturedAtDay: 1,
    label: 'Foto Bilik 1',
    snapshotAudit: b1Audit,
  });
  const res = submitRoomPhoto(state, 'bilik_1', 'ph_1');
  assert.equal(res.ok, true);
  assert.equal(state.rooms.bilik_1.submittedPhotoId, 'ph_1');
  assert.equal(state.rooms.bilik_1.submittedAudit?.bedCapacity, 2);
});

test('DOOR-1: a closed door leaf blocks the player, an open leaf does not', () => {
  const def = DOORS.find((d) => d.id === 'door_bilik_1')!;
  const closed = computeDoorObstacle(def, 0);
  assert.ok(closed, 'closed door must produce a collider');
  // Player walking straight at the closed leaf from inside the room gets pushed out
  const cx = (closed!.x1 + closed!.x2) / 2;
  const cz = (closed!.z1 + closed!.z2) / 2;
  const blocked = resolvePlayerCollision(cx, cz, 0.34, [closed!]);
  const insideLeaf =
    blocked.x > closed!.x1 - 0.001 &&
    blocked.x < closed!.x2 + 0.001 &&
    blocked.z > closed!.z1 - 0.001 &&
    blocked.z < closed!.z2 + 0.001;
  assert.equal(insideLeaf, false, 'player must not rest inside the closed leaf collider');

  const open = computeDoorObstacle(def, Math.PI / 2 - 0.14);
  assert.equal(open, null, 'swung-open door must not collide');
});

test('DOOR-1: leaf collider matches the leaf, not the whole opening', () => {
  const def = DOORS.find((d) => d.id === 'door_bilik_1')!;
  const ob = computeDoorObstacle(def, 0)!;
  const spanW = ob.x2 - ob.x1;
  // leaf 1.13 + hinge margin 0.08 ≈ 1.21, far narrower than the 1.15 opening + slack
  assert.ok(spanW < 1.3, `leaf collider too wide: ${spanW}`);
  assert.ok(spanW > 1.0, `leaf collider too narrow: ${spanW}`);
  // Span is centred on the doorway
  assert.ok(Math.abs((ob.x1 + ob.x2) / 2 - def.x) < 0.05);
});

test('C-1: the plant/wall pinch no longer traps the route to the right wing', () => {
  // Point right inside the old 0.34 m dead zone (between plant and x=0 wall)
  // must be reachable on foot from spawn now that the plant moved west.
  assert.equal(isPointReachable(PLAYER_SPAWN.x, PLAYER_SPAWN.z, -0.5, 9.8), true);
  assert.equal(isPointReachable(PLAYER_SPAWN.x, PLAYER_SPAWN.z, 0.9, 9.8), true, 'must cross into Laluan Bawah');
});

test('catalog invariants: paint swatches distinct, named, and priced sanely', () => {
  const paints = SHOP_ITEMS.filter((i) => i.kind === 'wall_paint');
  const hexes = new Set(paints.map((p) => p.paintColor));
  assert.equal(hexes.size, paints.length, 'paint colours must be distinct');
  paints.forEach((p) => {
    assert.ok(p.paintColor && PAINT_NAME_MAP[p.paintColor], `missing name for ${p.paintColor}`);
    assert.ok(p.price > 0);
  });
  SHOP_ITEMS.forEach((i) => assert.ok(i.price > 0 && i.qualityPoints >= 0));
});

test('advanceDay charges utilities for operational rooms and increments the day', () => {
  const state = createInitialGameState();
  const before = state.money;
  const res = advanceDay(state);
  assert.equal(res.day, 2);
  assert.equal(state.day, 2);
  // Bilik 1 aktif with working bulb (10) + aircond (15) = 25; others rosak → 0
  assert.equal(res.upkeep, 25);
  assert.equal(state.money, before - 25);
});

test('C6: a photo captured outside a room cannot be registered for that room', () => {
  const state = createInitialGameState();
  const b1Audit = auditRoom(state, 'bilik_1');
  state.photos.push({
    id: 'ph_lobi',
    dataUrl: 'data:image/jpeg;base64,abc',
    capturedInRoomId: 'lobi',
    capturedAtDay: 1,
    label: 'Foto Lobi',
    snapshotAudit: b1Audit,
  });
  const res = submitRoomPhoto(state, 'bilik_1', 'ph_lobi');
  assert.equal(res.ok, false);
  assert.equal(state.rooms.bilik_1.submittedPhotoId, null);
});
