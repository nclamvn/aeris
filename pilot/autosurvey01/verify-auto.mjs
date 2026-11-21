import {createReadStream} from 'node:fs';
import {readFile, lstat, open} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {createInterface} from 'node:readline';
import {fileURLToPath} from 'node:url';
import path from 'node:path';
import {Decoder} from '../../services/mavlink.mjs';
import {readbackEqual} from '../../app/core/compiler.mjs';
import {verifyFiles} from '../simtrain53/history.mjs';
import {sha, stable} from '../mapping51/common.mjs';
import {createMission, validateMission} from './mission.mjs';

const ROOT = fileURLToPath(new URL('../..', import.meta.url));
const RAW_STATUS = 'PASS_RAW_CAPTURE_ORIGINAL_ORACLE_AND_CORRELATION';
const CHECKED_STATUS = 'PASS_AUTO_NAVIGATION_LANDING_AND_VIRTUAL_MEDIA';
const MAX_MAVLINK_BYTES = 64 * 2**20;
const MAX_WAL_BYTES = 384 * 2**20;
const TABLE = Uint32Array.from({length: 256}, (_, value) => {
  for (let i = 0; i < 8; i++) value = value & 1 ? 0xedb88320 ^ (value >>> 1) : value >>> 1;
  return value >>> 0;
});

function need(condition, reason) {
  if (!condition) throw Error('AUTO_VERIFY_' + reason);
}

function digest(raw) {
  return createHash('sha256').update(raw).digest('hex');
}

function crc32(raw) {
  let crc = 0xffffffff;
  for (const value of raw) crc = TABLE[(crc ^ value) & 255] ^ (crc >>> 8);
  return (crc ^ 0xffffffff) >>> 0;
}

async function checkedRegular(file, maximum) {
  for (let p = file; p !== path.dirname(p); p = path.dirname(p)) {
    need(!(await lstat(p)).isSymbolicLink(), 'PATH_ALIAS');
  }
  const info = await lstat(file);
  need(info.isFile() && info.size > 0 && info.size <= maximum, 'FILE_BOUND');
  return info;
}

async function jsonFile(file, maximum = 65536) {
  await checkedRegular(file, maximum);
  return JSON.parse(await readFile(file, 'utf8'));
}

async function readOriginalRows(file, run) {
  await checkedRegular(file, MAX_MAVLINK_BYTES);
  const rows = [];
  let previous = 0n;
  const lines = createInterface({input: createReadStream(file), crlfDelay: Infinity});
  for await (const line of lines) {
    need(Buffer.byteLength(line) <= 768 * 1024, 'MAVLINK_ROW_BOUND');
    const row = JSON.parse(line);
    need(row.index === rows.length + 1 && row.run === run && typeof row.kind === 'string'
      && /^[0-9]+$/.test(row.nodeNs), 'ORIGINAL_ROW_IDENTITY');
    const now = BigInt(row.nodeNs);
    need(now >= previous, 'ORIGINAL_ROW_CLOCK');
    previous = now;
    rows.push(row);
  }
  need(rows.length > 0, 'EMPTY_ORIGINAL_CAPTURE');
  return rows;
}

/** Independent semantic checks over recorded bytes, usable by bounded fixtures. */
export async function inspectOriginals(rows, readback, operatorReview, autoReview) {
  need(readback.status === RAW_STATUS && readback.actualImages === 0
    && readback.takeoffAndLandPhysicalObservations === true, 'RAW_ACCEPTANCE');
  const sources = rows.filter(row => row.kind === 'AUTO_MISSION_SOURCE');
  need(sources.length === 1 && sources[0].data.mission, 'ONE_FULL_ORIGINAL_MISSION_SOURCE');
  const source = sources[0].data;
  const mission = source.mission;
  const compiled = validateMission(mission);
  const original = mission.planningRecord;
  const regenerated = await createMission({kind: mission.kind, kml: original.kml,
    featureId: original.plan.featureId, options: original.plan.options, camera: original.plan.camera});
  need(stable(regenerated) === stable(mission) && source.sha256 === mission.sha256
    && source.sourcePlanSHA256 === original.plan.sha256
    && stable(source.compiled) === stable(compiled), 'SOURCE_TO_WIRE_REGENERATION');
  const confirmations = rows.filter(row => row.kind === 'AUTO_MISSION_READBACK_VERIFIED');
  need(confirmations.length === 1 && confirmations[0].data.missionSHA256 === mission.sha256
    && confirmations[0].data.count === compiled.items.length
    && readbackEqual(compiled.items, confirmations[0].data.readback), 'RECORDED_READBACK');
  const starts = rows.filter(row => row.kind === 'AUTO_EXPLICIT_START');
  need(starts.length === 1 && starts[0].data.missionSHA256 === mission.sha256
    && starts[0].index > confirmations[0].index, 'ONE_EXPLICIT_AUTO_AFTER_READBACK');
  const required = compiled.items.filter(item => item.command === 16 && item.seq > 0).map(item => item.seq);
  need(required.length > 0, 'SURVEY_NAVIGATION_REQUIRED');
  const decoded = new Decoder();
  const download = new Map(), reached = new Set(), virtual = [];
  let missionCount = null, autoAt = null, latestHeartbeat = null, latestLanded = null;
  let payloadHead = '', grant = null, terminal = null;
  const wantedFrames = new Map();

  for (const row of rows) {
    const at = BigInt(row.nodeNs), data = row.data;
    if (row.kind === 'AP_RX_RAW') {
      need(typeof data.hex === 'string' && /^(?:[a-f0-9]{2})+$/.test(data.hex)
        && data.hex.length <= 2 * 2**20, 'RAW_HEX');
      for (const message of decoded.push(Buffer.from(data.hex, 'hex'))) {
        if (message.system !== 42 || message.component !== 1) continue;
        const f = message.fields;
        if (message.id === 0) {
          latestHeartbeat = {at, fields: f};
          if (row.index > starts[0].index && f.custom_mode === 3 && (f.base_mode & 128)) autoAt ??= at;
        }
        if (message.id === 245) latestLanded = {at, fields: f};
        if (row.index > sources[0].index && row.index < starts[0].index
            && [44, 73].includes(message.id) && f.target_system === 255
            && f.target_component === 190 && f.mission_type === 0) {
          if (message.id === 44) {
            need(f.count === compiled.items.length, 'RAW_READBACK_COUNT');
            missionCount = f.count;
          } else {
            need(missionCount !== null && f.seq < missionCount, 'RAW_READBACK_SEQUENCE');
            const previous = download.get(f.seq);
            need(!previous || stable(previous) === stable(f), 'RAW_READBACK_CONFLICT');
            download.set(f.seq, f);
          }
        }
        if (message.id === 46 && autoAt !== null && at >= autoAt && required.includes(f.seq)) reached.add(f.seq);
      }
    } else if (row.kind === 'VIRTUAL_PAYLOAD_GRANTED') {
      need(data.session === row.session && data.boot && data.virtualOnly === true
        && data.actualImages === 0 && Number.isFinite(data.created) && data.expires - data.created === 15000,
      'VIRTUAL_GRANT_BINDING');
      grant = {...data, at};
    } else if (row.kind === 'VIRTUAL_PAYLOAD_REVOKED') {
      grant = null;
    } else if (row.kind === 'VIRTUAL_IMAGE_GENERATED') {
      const {sha256, ...body} = data;
      need(grant && at >= grant.at && at - grant.at <= 15_000_000_000n
        && data.session === grant.session && data.boot === grant.boot
        && data.session === row.session && data.run === row.run
        && data.missionSHA256 === mission.sha256, 'VIRTUAL_CAPTURE_ACTIVE_GRANT');
      need(data.kind === 'VIRTUAL_RGB_SAMPLE' && data.source === 'GENERATED_REFERENCE_PLANE_NOT_CAMERA_PHOTOGRAPH'
        && data.virtualOnly === true && data.actualImages === 0 && data.index === virtual.length + 1
        && data.previous === payloadHead && sha(body) === sha256, 'VIRTUAL_CAPTURE_CHAIN');
      need(data.image?.width === 32 && data.image.height === 24 && data.image.encoding === 'RGB8_BASE64'
        && typeof data.image.pixels === 'string', 'VIRTUAL_PIXEL_FORMAT');
      const pixels = Buffer.from(data.image.pixels, 'base64');
      need(pixels.length === 32 * 24 * 3 && pixels.toString('base64') === data.image.pixels
        && digest(pixels) === data.image.sha256, 'VIRTUAL_PIXEL_SHA');
      need(Number.isSafeInteger(data.physicsFrame) && data.physicsFrame >= 0
        && /^[0-9]+$/.test(data.hostMonotonicNs)
        && BigInt(data.hostMonotonicNs) <= at && at - BigInt(data.hostMonotonicNs) < 500_000_000n,
      'VIRTUAL_CAPTURE_CLOCK_FRAME');
      virtual.push(data); payloadHead = sha256;
      wantedFrames.set(data.physicsFrame, null);
    } else if (row.kind === 'LAND_GROUND_DISARM_OBSERVED') {
      need(data.physics?.ground === true && data.observed?.armed === false
        && Number.isSafeInteger(data.physics.frame), 'LANDING_OBSERVATION');
      need(latestHeartbeat && latestLanded && at >= latestHeartbeat.at && at >= latestLanded.at
        && at - latestHeartbeat.at <= 3_000_000_000n && at - latestLanded.at <= 3_000_000_000n
        && !(latestHeartbeat.fields.base_mode & 128) && latestLanded.fields.landed_state === 1,
      'RAW_GROUND_AND_DISARM');
      terminal = data;
      wantedFrames.set(data.physics.frame, null);
    }
  }
  need(decoded.stats.corrupt === 0 && decoded.stats.unsupported === 0 && decoded.buffer.length === 0,
    'RAW_DECODER_INTEGRITY');
  need(missionCount === compiled.items.length && download.size === compiled.items.length
    && readbackEqual(compiled.items, compiled.items.map(item => download.get(item.seq))), 'RAW_MISSION_READBACK');
  need(autoAt !== null && required.every(seq => reached.has(seq)), 'RAW_AUTO_AND_ALL_NAVIGATION');
  need(stable([...reached]) === stable(required), 'RAW_NAVIGATION_ORDER');
  need(terminal && virtual.length > 0, 'PHYSICAL_TERMINAL_AND_VIRTUAL_MEDIA');
  const final = autoReview.auto;
  need(autoReview.run === readback.run && operatorReview.run === readback.run
    && operatorReview.observedEnd?.ground === true && operatorReview.observedEnd.armed === false
    && stable(operatorReview.auto) === stable(final) && autoReview.authorityRestorable === false
    && autoReview.actualImages === 0 && final?.missionSHA256 === mission.sha256
    && final.allSurveyNavigationReached === true && final.payload?.grantActive === false
    && final.payload.captures === virtual.length && final.payload.head === payloadHead,
  'TERMINAL_REVIEW_BINDING_AND_REVOKED_AUTHORITY');
  return {mission, required, reached: [...reached], virtual, terminal, wantedFrames,
    decoder: decoded.stats, semanticScope: 'RAW_AP_MODE_NAVIGATION_AND_TERMINAL_NOT_ACK_EXECUTION'};
}

/** Scan the unchanged WAL once, retaining only frames referenced by media/end. */
export async function joinWal(file, wantedFrames, expectedFrames) {
  await checkedRegular(file, MAX_WAL_BYTES);
  let pending = Buffer.alloc(0), magic = false, chain = Buffer.alloc(32), sequence = 0n;
  let intents = 0, phase = 'HEADER', activeFrame = null, closed = false;
  const found = new Map();
  for await (const chunk of createReadStream(file, {highWaterMark: 128 * 1024})) {
    pending = Buffer.concat([pending, chunk]);
    if (!magic) {
      if (pending.length < 8) continue;
      need(pending.subarray(0, 8).toString() === 'AERISJ04', 'WAL_MAGIC');
      pending = pending.subarray(8); magic = true;
    }
    while (pending.length >= 28) {
      const size = pending.readUInt32LE(8), total = 28 + size + 36;
      need(size <= 16384, 'WAL_RECORD_BOUND');
      if (pending.length < total) break;
      const head = pending.subarray(0, 28), body = pending.subarray(28, 28 + size);
      const tail = pending.subarray(28 + size, total), kind = head[0], frame = head.readUInt32LE(4);
      need(head[1] === 0 && head.readUInt16LE(2) === 0 && head.readBigUInt64LE(12) === sequence,
        'WAL_SEQUENCE');
      const expected = createHash('sha256').update(chain).update(head).update(body).digest();
      need(tail.readUInt32LE(0) === crc32(Buffer.concat([head, body]))
        && tail.subarray(4).equals(expected), 'WAL_CRC_CHAIN');
      chain = expected; sequence++;
      if (kind === 1) { need(phase === 'HEADER', 'WAL_HEADER_ORDER'); phase = 'RX'; }
      else if (kind === 2) {
        need(phase === 'RX' && !closed, 'WAL_RX_ORDER'); activeFrame = frame; phase = 'INTENT';
      } else if (kind === 3) {
        need(phase === 'INTENT' && frame === activeFrame && body.length >= 8,
          'WAL_INTENT_ORDER');
        const length = body.readUInt32LE(0), snapshotLength = body.readUInt32LE(4);
        need(snapshotLength === 0 && body.length === 8 + length, 'WAL_INTENT_BODY');
        if (wantedFrames.has(frame)) {
          const row = JSON.parse(body.subarray(8).toString());
          need(row.frame === frame && row.source === 'ACTUAL_SIMTRAIN53_AP_SERVO_TO_REFERENCE_PHYSICS',
            'WAL_PHYSICS_SOURCE');
          found.set(frame, row.modelAux);
        }
        intents++; phase = 'SENT';
      } else if (kind === 4) {
        need(phase === 'SENT' && frame === activeFrame, 'WAL_SEND_ORDER'); phase = 'RX';
      } else if (kind === 6) {
        need(phase === 'RX' && !closed && JSON.parse(body.toString()).intentAndSentFrames === intents,
          'WAL_CLOSE_ORDER'); closed = true; phase = 'CLOSED';
      } else throw Error('AUTO_VERIFY_WAL_UNEXPECTED_RECORD');
      pending = pending.subarray(total);
    }
  }
  need(magic && pending.length === 0 && closed && intents === expectedFrames
    && found.size === wantedFrames.size, 'WAL_COMPLETE_REFERENCED_FRAMES');
  return found;
}

export function verifyPoseJoins(checked, found) {
  for (const image of checked.virtual) {
    const pose = found.get(image.physicsFrame);
    need(pose && stable(pose.position) === stable(image.positionNED)
      && stable(pose.quaternion) === stable(image.quaternion), 'VIRTUAL_EXACT_PHYSICS_POSE');
  }
  const pose = found.get(checked.terminal.physics.frame);
  need(pose?.ground === true && stable(pose.position) === stable(checked.terminal.physics.position),
    'TERMINAL_EXACT_PHYSICS_POSE');
}

export async function verifyAuto(run, {write = false} = {}) {
  need(typeof run === 'string' && /^[a-zA-Z0-9]{1,24}$/.test(run), 'RUN_ID');
  const out = path.join(ROOT, 'evidence/simtrain53/runs', run);
  const readback = await jsonFile(path.join(out, 'readback.json'));
  need(readback.run === run, 'READBACK_RUN');
  const raw = await verifyFiles(out, readback.filesSha256);
  need(raw.status === 'CURRENT_BYTES_MATCH_RECORDED_READBACK', 'CURRENT_RAW_SHA');
  const closure = await jsonFile(path.join(out, 'closure.json'));
  need(closure.backendExited === true && closure.backendExitCode === 0
    && closure.ownedContainerStopped === true && closure.error === null && closure.explicitStopRequested === true,
  'ORIGINAL_MANAGED_CLOSURE');
  const operator = await jsonFile(path.join(out, 'operator-review.json'));
  const review = await jsonFile(path.join(out, 'autosurvey-review.json'));
  const rows = await readOriginalRows(path.join(out, 'mavlink.jsonl'), run);
  const checked = await inspectOriginals(rows, readback, operator, review);
  const poses = await joinWal(path.join(out, 'frames.wal'), checked.wantedFrames, readback.frames);
  verifyPoseJoins(checked, poses);
  const report = {format: 'aeris-autosurvey01-independent-closed-review', version: 1,
    status: CHECKED_STATUS, run, kind: checked.mission.kind, missionSHA256: checked.mission.sha256,
    originalReadbackSHA256: digest(await readFile(path.join(out, 'readback.json'))),
    originalRawSHA256: readback.filesSha256,
    originalClosureSHA256: digest(await readFile(path.join(out, 'closure.json'))),
    originalReviewSHA256: digest(await readFile(path.join(out, 'autosurvey-review.json'))),
    frames: readback.frames, rawBytesRead: raw.bytesRead, currentRawSHA: raw.status,
    requiredNavigationSeq: checked.required, independentlyReachedNavigationSeq: checked.reached,
    syntheticImages: checked.virtual.length, actualImages: 0,
    virtualImagesMatchedToOriginalPhysics: true, cameraOrGimbalHardwareExecutionProven: false,
    apDecoder: checked.decoder, authorityRestorable: false, payloadGrantRestored: false,
    originalManagedClosure: true, simulationOnly: true, fullG1Accepted: false,
    scope: 'CLOSED_RAW_REGENERATION_AP_NAVIGATION_AND_SYNTHETIC_MEDIA_NOT_CAMERA_HARDWARE_OR_HERA_ACCEPTANCE'};
  report.verifierSourceSHA256 = {};
  for (const relative of ['pilot/autosurvey01/verify-auto.mjs', 'pilot/autosurvey01/mission.mjs',
    'services/mavlink.mjs', 'app/core/compiler.mjs']) {
    report.verifierSourceSHA256[relative] = digest(await readFile(path.join(ROOT, relative)));
  }
  if (write) {
    const handle = await open(path.join(out, 'auto-verification.json'), 'wx', 0o600);
    try { await handle.writeFile(JSON.stringify(report, null, 2) + '\n'); await handle.sync(); }
    finally { await handle.close(); }
    const directory = await open(out, 'r');
    try { await directory.sync(); } finally { await directory.close(); }
  }
  return report;
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const [run, option] = process.argv.slice(2);
  if (!run || option && option !== '--write' || process.argv.length > 4) {
    console.error('Usage: node pilot/autosurvey01/verify-auto.mjs RUN [--write]');
    process.exitCode = 2;
  } else {
    try { console.log(JSON.stringify(await verifyAuto(run, {write: option === '--write'}), null, 2)); }
    catch (error) { console.error(JSON.stringify({status: 'FAIL_AUTO_REVIEW', run, error: error.message})); process.exitCode = 1; }
  }
}
