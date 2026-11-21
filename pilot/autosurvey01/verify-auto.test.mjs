import test from 'node:test';
import assert from 'node:assert/strict';
import {mkdtemp, writeFile, rm} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {encode} from '../../services/mavlink.mjs';
import {sha} from '../mapping51/common.mjs';
import {createMission} from './mission.mjs';
import {inspectOriginals, joinWal, verifyPoseJoins} from './verify-auto.mjs';

const HERE = fileURLToPath(new URL('.', import.meta.url));
const digest = raw => createHash('sha256').update(raw).digest('hex');
const mission = await createMission({kind: 'polygon'});

function fixture() {
  const rows = [];
  const record = (kind, data) => {
    rows.push({index: rows.length + 1, kind, data, run: 'mockrun', session: 'session',
      nodeNs: String(1_000_000_000 + (rows.length + 1) * 1_000_000)});
  };
  const raw = (id, fields, system = 42) => record('AP_RX_RAW', {
    hex: encode(id, fields, {system, component: 1, seq: rows.length}).toString('hex')});
  record('AUTO_MISSION_SOURCE', {mission, sha256: mission.sha256, kind: mission.kind,
    sourcePlanSHA256: mission.planningRecord.plan.sha256, compiled: mission.compiled});
  raw(44, {count: mission.compiled.items.length, target_system: 255, target_component: 190});
  for (const item of mission.compiled.items) raw(73, {...item, target_system: 255, target_component: 190});
  record('AUTO_MISSION_READBACK_VERIFIED', {missionSHA256: mission.sha256,
    count: mission.compiled.items.length, readback: mission.compiled.items});
  record('AUTO_EXPLICIT_START', {missionSHA256: mission.sha256});
  raw(0, {custom_mode: 3, base_mode: 128});
  const nav = mission.compiled.items.filter(item => item.command === 16 && item.seq > 0);
  for (const item of nav) raw(46, {seq: item.seq});
  record('VIRTUAL_PAYLOAD_GRANTED', {id: 'grant', session: 'session', boot: 'boot',
    created: 0, expires: 15000, virtualOnly: true, actualImages: 0});
  const pixels = Buffer.alloc(32 * 24 * 3);
  const image = {index: 1, previous: '', kind: 'VIRTUAL_RGB_SAMPLE',
    source: 'GENERATED_REFERENCE_PLANE_NOT_CAMERA_PHOTOGRAPH', virtualOnly: true, actualImages: 0,
    reason: 'EXPLICIT_VIRTUAL_CAPTURE', run: 'mockrun', session: 'session', boot: 'boot',
    missionSHA256: mission.sha256, hostMonotonicNs: String(1_000_000_000 + (rows.length + 1) * 1_000_000),
    utc: '2026-11-06T00:00:00.000Z', physicsFrame: 100, positionNED: [1, 2, -10],
    quaternion: [1, 0, 0, 0], gimbal: {pitchDeg: -90, yawDeg: 0},
    image: {width: 32, height: 24, encoding: 'RGB8_BASE64', pixels: pixels.toString('base64'), sha256: digest(pixels)}};
  const captured = {...image, sha256: sha(image)};
  record('VIRTUAL_IMAGE_GENERATED', captured);
  raw(0, {custom_mode: 6, base_mode: 0});
  raw(245, {landed_state: 1});
  record('LAND_GROUND_DISARM_OBSERVED', {physics: {frame: 200, ground: true, position: [0, 0, 0]},
    observed: {armed: false, mode: 'RTL'}});
  record('VIRTUAL_PAYLOAD_REVOKED', {reason: 'AUTO_LANDING_AND_REVIEW'});
  const auto = {missionSHA256: mission.sha256, allSurveyNavigationReached: true,
    payload: {grantActive: false, captures: 1, head: captured.sha256}};
  return {rows, readback: {run: 'mockrun', status: 'PASS_RAW_CAPTURE_ORIGINAL_ORACLE_AND_CORRELATION',
    actualImages: 0, takeoffAndLandPhysicalObservations: true, frames: 2},
  operator: {run: 'mockrun', observedEnd: {ground: true, armed: false}, auto},
  review: {run: 'mockrun', auto, actualImages: 0, authorityRestorable: false}};
}

const inspect = f => inspectOriginals(f.rows, f.readback, f.operator, f.review);

test('independent raw AUTO/navigation and virtual image evidence joins exact physics', async () => {
  const f = fixture(), checked = await inspect(f);
  assert(checked.required.every(seq => checked.reached.includes(seq)));
  assert.equal(checked.virtual.length, 1);
  verifyPoseJoins(checked, new Map([[100, {position: [1, 2, -10], quaternion: [1, 0, 0, 0]}],
    [200, {position: [0, 0, 0], ground: true}]]));
});

test('ACK or authored decoded row cannot replace raw AUTO observation', async () => {
  const f = fixture();
  // Remove every actual AUTO heartbeat while retaining upload and NAV bytes.
  const decoder = await import('../../services/mavlink.mjs');
  for (const row of f.rows) {
    if (row.kind !== 'AP_RX_RAW') continue;
    const parsed = new decoder.Decoder().push(Buffer.from(row.data.hex, 'hex'));
    if (parsed.some(m => m.id === 0 && m.fields.custom_mode === 3)) {
      row.kind = 'AP_RX_DECODED';
      row.data = {system: 42, component: 1, id: 0, fields: {custom_mode: 3, base_mode: 128}};
    }
  }
  await assert.rejects(inspect(f), /RAW_AUTO_AND_ALL_NAVIGATION/);
});

test('foreign target NAV reports receive no navigation credit', async () => {
  const f = fixture();
  const {Decoder} = await import('../../services/mavlink.mjs');
  for (const row of f.rows) {
    if (row.kind !== 'AP_RX_RAW') continue;
    const parsed = new Decoder().push(Buffer.from(row.data.hex, 'hex'))[0];
    if (parsed?.id === 46) row.data.hex = encode(46, parsed.fields, {system: 43, component: 1}).toString('hex');
  }
  await assert.rejects(inspect(f), /RAW_AUTO_AND_ALL_NAVIGATION/);
});

test('changed virtual pixels and terminal active grant fail independently', async () => {
  const f = fixture();
  const image = f.rows.find(row => row.kind === 'VIRTUAL_IMAGE_GENERATED').data;
  image.image.pixels = Buffer.alloc(2304, 1).toString('base64');
  const {sha256, ...body} = image;
  image.sha256 = sha(body);
  await assert.rejects(inspect(f), /VIRTUAL_PIXEL_SHA/);
  const g = fixture();
  g.review.auto.payload.grantActive = true;
  await assert.rejects(inspect(g), /TERMINAL_REVIEW_BINDING/);
});

test('self-consistent virtual metadata still must match the original physics pose', async () => {
  const checked = await inspect(fixture());
  assert.throws(() => verifyPoseJoins(checked, new Map([
    [100, {position: [9, 2, -10], quaternion: [1, 0, 0, 0]}],
    [200, {position: [0, 0, 0], ground: true}]])), /VIRTUAL_EXACT_PHYSICS_POSE/);
});

function crc32(raw) {
  let crc = 0xffffffff;
  for (const byte of raw) {
    crc ^= byte;
    for (let j = 0; j < 8; j++) crc = crc & 1 ? (crc >>> 1) ^ 0xedb88320 : crc >>> 1;
  }
  return (crc ^ 0xffffffff) >>> 0;
}

function wal() {
  const chunks = [Buffer.from('AERISJ04')];
  let sequence = 0, previous = Buffer.alloc(32);
  function row(kind, frame, body) {
    const head = Buffer.alloc(28);
    head[0] = kind; head.writeUInt32LE(frame, 4); head.writeUInt32LE(body.length, 8);
    head.writeBigUInt64LE(BigInt(sequence++), 12); head.writeBigUInt64LE(123n, 20);
    const content = Buffer.concat([head, body]);
    const sum = createHash('sha256').update(previous).update(content).digest();
    const tail = Buffer.alloc(36); tail.writeUInt32LE(crc32(content)); sum.copy(tail, 4);
    chunks.push(content, tail); previous = sum;
  }
  const json = x => Buffer.from(JSON.stringify(x));
  row(1, 0, json({}));
  for (const frame of [100, 200]) {
    row(2, frame, json({}));
    const body = json({frame, source: 'ACTUAL_SIMTRAIN53_AP_SERVO_TO_REFERENCE_PHYSICS',
      modelAux: {position: frame === 100 ? [1, 2, -10] : [0, 0, 0], quaternion: [1, 0, 0, 0], ground: frame === 200}});
    const lengths = Buffer.alloc(8); lengths.writeUInt32LE(body.length);
    row(3, frame, Buffer.concat([lengths, body]));
    row(4, frame, json({}));
  }
  row(6, 0, json({intentAndSentFrames: 2}));
  return Buffer.concat(chunks);
}

test('WAL scan checks framing/CRC/chain and refuses corruption or truncation', async t => {
  const scratch = await mkdtemp(path.join(HERE, 'codex-tmp-auto-verifier-20261106-'));
  t.after(() => rm(scratch, {recursive: true, force: true}));
  const file = path.join(scratch, 'frames.wal'), original = wal();
  await writeFile(file, original);
  const wanted = new Map([[100, null], [200, null]]);
  assert.equal((await joinWal(file, wanted, 2)).size, 2);
  const corrupted = Buffer.from(original); corrupted[100] ^= 1;
  await writeFile(file, corrupted);
  await assert.rejects(joinWal(file, wanted, 2), /WAL_CRC_CHAIN/);
  await writeFile(file, original.subarray(0, original.length - 1));
  await assert.rejects(joinWal(file, wanted, 2), /WAL_COMPLETE_REFERENCED_FRAMES/);
});
