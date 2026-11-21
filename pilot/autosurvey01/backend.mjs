import {createServer} from 'node:http';
import {readFile, open, mkdir, readdir, statfs, lstat} from 'node:fs/promises';
import {existsSync, readFileSync} from 'node:fs';
import {randomBytes, randomUUID} from 'node:crypto';
import {spawn} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import path from 'node:path';
import {finalize} from '../simtrain53/finalize.mjs';
import {listHistory, verifyFiles} from '../simtrain53/history.mjs';
import {admission} from '../simtrain53/storage.mjs';
import {AutoLink} from './link.mjs';
import {createMission} from './mission.mjs';
import {NativePower} from './power.mjs';

const ROOT = fileURLToPath(new URL('../..', import.meta.url));
const RUNS = path.join(ROOT, 'evidence/simtrain53/runs');
const EVIDENCE = path.dirname(RUNS);
const RUNTIME = path.join(ROOT, 'pilot/simtrain53/runtime.py');
const ACTIONS = new Set(['start', 'refresh', 'upload', 'upload-fly', 'takeoff', 'auto', 'auto-flight', 'land', 'end',
  'payload-grant', 'payload-revoke', 'gimbal', 'capture', 'release', 'verify-lease', 'claim', 'input']);
const PAYLOAD_ACTIONS = new Set(['payload-grant', 'payload-revoke', 'gimbal', 'capture']);
const wait = ms => new Promise(resolve => setTimeout(resolve, ms));
// User approval 2026-11-06: only this isolated adapter's retained raw quota.
export function retainedAdmission(freeBytes,retainedBytes){
  const base=admission(freeBytes,retainedBytes),quotaBytes=5*2**30;
  const diskOK=base.reason!=='HOST_PEAK_HEADROOM';
  const retainedOK=retainedBytes+base.reservationBytes<=quotaBytes;
  return{...base,quotaBytes,admitted:diskOK&&retainedOK,
    reason:!diskOK?'HOST_PEAK_HEADROOM':!retainedOK?'RETAINED_EVIDENCE_QUOTA':'ADMITTED_ONE_BOUNDED_RUN',
    quotaAuthority:'USER_APPROVED_2026-11-06_5GIB_ISOLATED_RAW_ONLY'};
}

async function readJSON(file) {
  return JSON.parse(await readFile(file, 'utf8'));
}

async function writeExclusive(file, value) {
  const handle = await open(file, 'wx', 0o600);
  try {
    await handle.writeFile(JSON.stringify(value, null, 2) + '\n');
    await handle.sync();
  } finally { await handle.close(); }
  const directory = await open(path.dirname(file), 'r');
  try { await directory.sync(); } finally { await directory.close(); }
}

async function retainedCapacity() {
  let retained = 0;
  async function walk(directory) {
    if (!existsSync(directory)) return;
    for (const entry of await readdir(directory, {withFileTypes: true})) {
      const file = path.join(directory, entry.name);
      const info = await lstat(file);
      // Match the original retained-quota walk. Historical negative fixtures
      // contain aliases. Do not follow or count their targets a second time.
      if (info.isSymbolicLink()) continue;
      if (entry.isDirectory()) await walk(file);
      else if (entry.isFile()) retained += info.blocks * 512;
    }
  }
  await walk(EVIDENCE);
  const disk = await statfs(ROOT, {bigint: true});
  return {...retainedAdmission(Number(disk.bavail * disk.bsize), retained), observedAt: new Date().toISOString()};
}

/** Tests replace resources and actor construction. The executable uses only defaults. */
export function createAutoBackend({port = 8806, dependencies = {}} = {}) {
  if (!Number.isInteger(port) || port < 1024 || port > 65535) throw Error('PORT');
  const host = `127.0.0.1:${port}`;
  const token = randomBytes(24).toString('hex');
  const capacitySource = dependencies.capacity ?? retainedCapacity;
  const Link = dependencies.Link ?? AutoLink;
  const spawnController = dependencies.spawn ?? spawn;
  const compile = dependencies.compile ?? createMission;
  const finish = dependencies.finalize ?? finalize;
  const runs = dependencies.runs ?? RUNS;
  const auditRoot = dependencies.auditRoot ?? path.join(ROOT, 'evidence/autosurvey01/launches');
  const now = dependencies.now ?? (() => performance.now());
  let link = null, controller = null, current = null, capacity = null;
  let startedAt = null, verifying = false, busy = false, lastError = null;
  let controllerClosed = null, stopping = false;
  let powerTimer = null, readingPower = false;
  let completionTimer=null,terminalClosing=false;
  let capacityAt = -Infinity, capacityPending = null;
  const nativePower = dependencies.power ? null : new NativePower({onEvidence:(kind,data)=>{
    if(link&&!link.closed)link.record(kind,data,kind==='HOST_POWER_REJECTED');
  }});
  const powerSource = dependencies.power ?? (()=>nativePower.read());

  async function storage() {
    if (capacityPending) return capacityPending;
    capacityPending = (async () => {
      capacity = await capacitySource();
      capacity = {...capacity, power: await powerSource()};
      if (!capacity.power.AC && capacity.power.batteryPercent < 30) {
        capacity = {...capacity, admitted: false, reason: 'POWER_BELOW_ENTRY_30_PERCENT'};
      }
      capacityAt = now();return capacity;
    })();
    try { return await capacityPending; } finally { capacityPending = null; }
  }

  function view() {
    let review = null, physics = null, physicsError = null, vehicle = null, auto = null;
    if (current && existsSync(path.join(current.out, 'operator-review.json'))) {
      review = JSON.parse(readFileSync(path.join(current.out, 'operator-review.json')));
      review.integrity = existsSync(path.join(current.out, 'readback.json'))
        ? JSON.parse(readFileSync(path.join(current.out, 'readback.json'))).status : 'PENDING_RAW_READBACK';
    }
    if (link) {
      try { vehicle = link.snapshot(); } catch (error) { physicsError = error.message; }
      if (!link.closed) {
        try { physics = link.physics(); }
        catch (error) { physicsError = error.message; link.revokePayload('PHYSICS_UNAVAILABLE'); }
      }
      try { auto = link.autoStatus(); } catch (error) { lastError = error.message; }
    }
    if (link?.closed && review?.auto) auto = review.auto;
    return {format: 'aeris-autosurvey01', simulation: true, review, capacity, verifying,
      remainingHostSeconds: controller ? Math.max(0, 150 - (now() - startedAt) / 1000) : null,
      run: current?.run ?? null, profile: current ? {load: current.load, wind: current.wind} : null,
      controllerActive: !!controller, busy, lastError, session: link?.sessionId ?? null,
      boot: link?.boot ?? null, vehicle, physics, physicsError, auto,
      input: link?.authority.snapshot() ?? null,
      challenge: link && !link.closed ? link.authority.issue() : null,
      actualImages: 0, calibration: 'REFERENCE_QUAD_NOT_HERA',
      source: 'ACTUAL_AP_EXTERNAL_PHYSICS_WHEN_FRESH', fullG1Accepted: false};
  }

  async function closeController(child, run, out, consoleText, consoleBytes, code, actorError = null) {
    // Lock new starts until this closure and the unchanged raw verifier finish.
    verifying = true;
    clearInterval(powerTimer); powerTimer = null;
    clearInterval(completionTimer);completionTimer=null;
    if (controller === child) controller = null;
    try {
      await writeExclusive(path.join(auditRoot, run, 'controller-result.json'), {
        text: consoleText, consoleBytesObserved: consoleBytes,
        consoleCaptureComplete: consoleBytes <= 65536, exit: code, actorError, run,
        at: new Date().toISOString()});
      if (code !== 0) lastError = 'CONTROLLER_EXIT_' + code;
      if (consoleBytes > 65536) lastError = 'CONTROLLER_CONSOLE_CAPTURE_INCOMPLETE';
      if (link?.run === run && !link.closed) {
        link.revokePayload('CONTROLLER_CLOSED');
        await link.closeTraining();
      }
      if (code === 0 && !existsSync(path.join(out, 'readback.json'))) {
        const checked = await finish(out, run);
        if (!['RAW_READBACK_COMPLETED', 'EXISTING_READBACK_RETAINED'].includes(checked.status)) {
          lastError = 'RAW_READBACK_FAILED:' + checked.status;
        }
      }
    } catch (error) {
      lastError = 'CLOSURE_OR_READBACK_FAILED:' + error.message;
    } finally {
      verifying = false;
      try { await storage(); } catch (error) { lastError = 'STORAGE_OBSERVATION_FAILED:' + error.message; }
    }
  }

  async function start(load, wind) {
    if (stopping || controller || verifying || link && !link.closed) throw Error('OWNED_RUN_OR_READBACK_ACTIVE');
    terminalClosing=false;
    if (!['empty', 'central', 'offset'].includes(load) || !['calm', 'gust'].includes(wind)) throw Error('PROFILE_ALLOWLIST');
    const budget = await storage();
    if (!budget.admitted) throw Error(budget.reason);
    await mkdir(runs, {recursive: true});
    const run = 'r' + randomUUID().replaceAll('-', '').slice(0, 20);
    const out = path.join(runs, run);
    current = {run, out, load, wind};
    startedAt = now();
    lastError = null;
    await mkdir(auditRoot, {recursive: true});
    await mkdir(path.join(auditRoot, run));
    await writeExclusive(path.join(auditRoot, run, 'intent.json'), {
      run, load, wind, runtime: RUNTIME, source: 'ORIGINAL_SIMTRAIN53_RUNTIME',
      budget, actualImages: 0, noAutomaticRetry: true});
    const child = spawnController('python3', ['-B', RUNTIME, run, load, wind], {
      cwd: ROOT, stdio: ['ignore', 'pipe', 'pipe']});
    controller = child;
    let consoleText = '', consoleBytes = 0;
    const append = bytes => {
      consoleBytes += bytes.length;
      if (Buffer.byteLength(consoleText) < 65536) {
        consoleText += bytes.subarray(0, 65536 - Buffer.byteLength(consoleText)).toString('utf8');
      }
    };
    child.stdout.on('data', append);
    child.stderr.on('data', append);
    controllerClosed = new Promise(resolve => {
      let handled = false;
      const closed = (code, error = null) => {
        if (handled) return;
        handled = true;
        closeController(child, run, out, consoleText, consoleBytes, code, error).finally(resolve);
      };
      child.once('exit', code => closed(code));
      child.once('error', error => {
        closed(null, 'CONTROLLER_SPAWN_FAILED:' + error.message);
      });
    });
    const deadline = now() + 12000;
    while (now() < deadline && !existsSync(path.join(out, 'launch.json'))) {
      if (controller !== child) throw Error('CONTROLLER_START_FAILED:' + consoleText.slice(-500));
      await wait(100);
    }
    if (!existsSync(path.join(out, 'launch.json'))) throw Error('CONTROLLER_START_DEADLINE');
    if (controller !== child) throw Error('CONTROLLER_CLOSED_BEFORE_CONNECT');
    link = new Link(out, run);
    await link.connect();
    powerTimer = setInterval(async () => {
      if (readingPower || !controller) return;
      readingPower = true;
      try {
        const power = await powerSource();
        if(capacity)capacity={...capacity,power};
        if (!power.AC && power.batteryPercent <= 20) throw Error('POWER_AT_STOP_20_PERCENT');
      } catch (error) {
        clearInterval(powerTimer); powerTimer = null;
        lastError = error.message;
        try {
          link.revokePayload('POWER_GUARD');
          await link.closeTraining();
          await writeExclusive(path.join(out, 'stop-request.json'), {
            reason: 'POWER_GUARD_INCOMPLETE', error: error.message,
            diagnostic: error.diagnostic ?? null, at: new Date().toISOString()});
        } catch (closureError) { lastError += ';' + closureError.message; }
      } finally { readingPower = false; }
    }, 1000);
    powerTimer.unref();
    completionTimer=setInterval(async()=>{
      if(terminalClosing||busy||!controller||!link||link.closed||!link.autoStarted)return;
      try{
        const auto=link.autoStatus();if(!auto.allSurveyNavigationReached)return;
        const physics=link.checkControl(),vehicle=link.snapshot();
        if(!physics.ground||vehicle.armed!==false)return;
        // Read-only completion of an explicitly approved AUTO mission. No
        // takeoff/LAND/mode command and no authority restoration is performed.
        terminalClosing=true;busy=true;
        link.record('AUTO_MANAGED_TERMINAL_CLOSURE',{run:current.run,frame:physics.frame,
          reason:'ALL_NAV_FRESH_GROUND_DISARM',noFlightCommand:true},true);
        try{await stop();}finally{busy=false;}
      }catch(error){
        if(terminalClosing)lastError='AUTO_TERMINAL_CLOSE_FAILED:'+error.message;
        else link.revokePayload(error.message);
      }
    },50);
    completionTimer.unref();
    await writeExclusive(path.join(out, 'autosurvey-owner.json'), {
      format: 'aeris-autosurvey01-owner', version: 1, run, pid: process.pid,
      source: 'SIMTRAIN53_ORIGINAL_RUNTIME_WITH_ISOLATED_AUTO_LINK',
      actualImages: 0, authorityRestorable: false});
    return view();
  }

  async function stop() {
    const physics = link.checkControl(), vehicle = link.snapshot();
    if (vehicle.armed !== false || !physics.ground) throw Error('LAND_AND_OBSERVE_DISARM_BEFORE_END');
    if (link.autoStatus().missionSHA256) await link.finishAutoLanding();
    link.revokePayload('EXPLICIT_END');
    const auto = link.autoStatus();
    await writeExclusive(path.join(current.out, 'operator-review.json'), {
      format: 'aeris-simtrain53-operator-review', version: 1, run: current.run, simulation: true,
      at: new Date().toISOString(), profile: {load: current.load, wind: current.wind},
      observedEnd: {ground: physics.ground, armed: vehicle.armed, mode: vehicle.mode,
        lastObservedFrame: physics.frame, positionNED: physics.position},
      auto, actualImages: 0, calibration: 'REFERENCE_NOT_HERA', fullG1Accepted: false});
    await writeExclusive(path.join(current.out, 'autosurvey-review.json'), {
      format: 'aeris-autosurvey01-review', version: 1, run: current.run,
      simulationOnly: true, actualImages: 0, auto, authorityRestorable: false});
    await link.closeTraining();
    await writeExclusive(path.join(current.out, 'stop-request.json'), {
      at: new Date().toISOString(), reason: 'EXPLICIT_END_AFTER_GROUND_DISARM'});
    return {stopping: true};
  }

  async function action(route, data) {
    if (!ACTIONS.has(route)) throw Error('NO_ARBITRARY_COMMAND_ROUTE');
    if (route === 'start') return start(data.load, data.wind);
    if (!link || link.closed || data.session !== link.sessionId || data.boot !== link.boot) {
      if (route === 'input') link?.authority.revoke('FOREIGN_SESSION');
      if (PAYLOAD_ACTIONS.has(route)) link?.revokePayload('FOREIGN_SESSION');
      throw Error('SESSION_OR_BOOT');
    }
    if (route === 'input') return {input: link.input(data.packet)};
    if (route === 'release') {
      link.authority.revoke('EXPLICIT_RELEASE_OR_FOCUS_LOSS');
      return {released: true};
    }
    if (route === 'verify-lease') {
      link.checkControl();
      if(link.attestAsync)await link.attestAsync();else link.attest();
      link.checkControl();
      return {challenge: link.authority.issue()};
    }
    if (route === 'claim') return {lease: link.claim(data.challenge)};
    if (route === 'payload-grant') return link.grantPayload(data.challenge);
    if (route === 'payload-revoke') {
      link.revokePayload('EXPLICIT_PAYLOAD_RELEASE');
      return {revoked: true};
    }
    if (route === 'gimbal') return link.gimbal(data);
    if (route === 'capture') return link.capture(data);
    if (route === 'refresh') return link.readConfiguration();
    if (route === 'upload'||route==='upload-fly') {
      const mission = await compile(data.input);
      if (data.expectedSHA256 && data.expectedSHA256 !== mission.sha256) throw Error('MISSION_SOURCE_SHA_CHANGED');
      const uploaded=await link.uploadAuto(mission);
      if(route==='upload-fly')return link.takeoffAuto(mission.sha256);
      return uploaded;
    }
    if (route === 'takeoff') return link.prepare();
    if (route === 'auto') return link.beginAuto(data.missionSHA256);
    if (route === 'auto-flight') return link.takeoffAuto(data.missionSHA256);
    if (route === 'land') return link.land();
    return stop();
  }

  async function requestBody(req) {
    const chunks = [];
    let size = 0;
    for await (const chunk of req) {
      size += chunk.length;
      if (size > 768 * 1024) throw Error('BODY_BOUND');
      chunks.push(chunk);
    }
    const data = JSON.parse(Buffer.concat(chunks).toString('utf8'));
    if (!data || Array.isArray(data) || typeof data !== 'object') throw Error('BODY_OBJECT');
    return data;
  }

  const server = createServer(async (req, res) => {
    const json = (code, value) => {
      res.writeHead(code, {'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store',
        'X-Content-Type-Options': 'nosniff'});
      res.end(JSON.stringify(value));
    };
    try {
      if (req.headers.host !== host || req.headers.origin && req.headers.origin !== 'http://' + host) {
        return json(403, {error: 'ORIGIN'});
      }
      if (req.method === 'GET') {
        if (req.url === '/api/state') {
          if (!controller && !verifying && now() - capacityAt > 5000) await storage();
          return json(200, view());
        }
        if (req.url === '/api/config') return json(200, {token, simulation: true, product: 'AUTOSURVEY01'});
        if (req.url === '/api/history') return json(200, await listHistory(runs));
        const history = req.url.match(/^\/api\/history\/([a-zA-Z0-9]{1,24})$/);
        if (!history) return json(404, {error: 'NO_ROUTE'});
        if (controller || verifying) throw Error('VERIFY_HISTORY_AFTER_ACTIVE_SESSION');
        const item = (await listHistory(runs)).find(row => row.run === history[1]);
        if (!item?.captureClosed) throw Error('CLOSED_HISTORY_REQUIRED');
        const out = path.join(runs, history[1]);
        const readback = await readJSON(path.join(out, 'readback.json'));
        const auto = existsSync(path.join(out, 'autosurvey-review.json'))
          ? await readJSON(path.join(out, 'autosurvey-review.json')) : null;
        return json(200, {...item, auto, integrity: await verifyFiles(out, readback.filesSha256)});
      }
      if (req.method !== 'POST' || req.headers['x-sim-token'] !== token
          || req.headers.origin !== 'http://' + host || req.headers['content-type'] !== 'application/json') {
        return json(403, {error: 'EXPLICIT_LOCAL_TOKEN_ORIGIN_TYPE_REQUIRED'});
      }
      const match = req.url.match(/^\/api\/([a-z-]+)$/);
      if (!match || !ACTIONS.has(match[1])) return json(404, {error: 'NO_ROUTE'});
      const route = match[1];
      let data;
      try { data = await requestBody(req); }
      catch (error) {
        if (route === 'input') link?.authority.revoke('MALFORMED_JSON_BODY');
        if (PAYLOAD_ACTIONS.has(route)) link?.revokePayload('MALFORMED_JSON_BODY');
        throw error;
      }
      if (['input', 'release', 'verify-lease', 'claim', 'payload-grant', 'payload-revoke', 'gimbal', 'capture'].includes(route)) {
        return json(200, await action(route, data));
      }
      if (busy) throw Error('BUSY_NO_QUEUE');
      busy = true;
      try { return json(200, await action(route, data)); }
      finally { busy = false; }
    } catch (error) {
      lastError = error.message;
      return json(409, {error: error.message, noAutomaticRetry: true});
    }
  });
  server.requestTimeout = 65000;
  server.headersTimeout = 10000;
  server.maxConnections = 24;

  async function shutdown() {
    stopping = true;
    clearInterval(powerTimer); powerTimer = null;
    clearInterval(completionTimer);completionTimer=null;
    if (link && !link.closed) {
      link.revokePayload('SERVER_SHUTDOWN');
      await link.closeTraining();
    }
    if (current && controller && !existsSync(path.join(current.out, 'stop-request.json'))) {
      await writeExclusive(path.join(current.out, 'stop-request.json'), {
        reason: 'SERVER_SHUTDOWN_INCOMPLETE', at: new Date().toISOString()});
    }
    if (controllerClosed) await controllerClosed;
    await nativePower?.close();
  }
  return {server, action, view, storage, shutdown, token};
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const backend = createAutoBackend();
  await backend.storage();
  backend.server.listen(8806, '127.0.0.1', () => console.log('AUTOSURVEY01 backend http://127.0.0.1:8806 pid ' + process.pid));
  let closing = false;
  for (const sig of ['SIGINT', 'SIGTERM']) process.on(sig, async () => {
    if (closing) return;
    closing = true;
    try { await backend.shutdown(); }
    finally { backend.server.close(() => process.exit(0)); }
  });
}
