import test from 'node:test';
import assert from 'node:assert/strict';
import {EventEmitter} from 'node:events';
import {PassThrough} from 'node:stream';
import {mkdtemp, mkdir, writeFile, readFile, rm} from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {createAutoBackend,retainedAdmission} from './backend.mjs';

const HERE = fileURLToPath(new URL('.', import.meta.url));
const budget = {admitted: true, reason: 'ADMITTED_ONE_BOUNDED_RUN', freeBytes: 30 * 2**30,
  retainedBytes: 0, quotaBytes: 4 * 2**30, reservationBytes: 2**30, floorBytes: 20 * 2**30};
test('approved5GiB raw quota preserves24GiB entry,20GiB floor and1GiB reservation',()=>{
 const g=2**30;assert.equal(retainedAdmission(24*g,4*g).admitted,true);
 const failed=retainedAdmission(24*g,4*g+1);assert.equal(failed.admitted,false);assert.equal(failed.reason,'RETAINED_EVIDENCE_QUOTA');
 const disk=retainedAdmission(24*g-1,3*g);assert.equal(disk.admitted,false);assert.equal(disk.reason,'HOST_PEAK_HEADROOM');
 assert.equal(disk.floorBytes,20*g);assert.equal(disk.reservationBytes,g);assert.equal(disk.quotaBytes,5*g);
 assert.throws(()=>retainedAdmission(24*g,-1),/SHAPE/);
});

async function fixture(t, capacity = budget, power = {AC: true, batteryPercent: 100}) {
  const root = await mkdtemp(path.join(HERE, 'codex-tmp-autosurvey-backend-20261106-'));
  t.after(() => rm(root, {recursive: true, force: true}));
  const calls = [], children = [];let latestLink=null;
  class FakeLink {
    constructor(out, run) {
      latestLink=this;
      this.out = out; this.run = run; this.closed = false; this.sessionId = 'session'; this.boot = 'boot';
      this.authority = {snapshot: () => ({state: 'REVOKED'}), issue: () => 'challenge',
        revoke: reason => calls.push(['input-revoke', reason])};
    }
    async connect() { calls.push(['connect']); }
    snapshot() { return {armed: false, mode: 'LAND'}; }
    physics() { return {ground: true, frame: 42, position: [0, 0, 0]}; }
    checkControl() { return this.physics(); }
    attest() { calls.push(['attest']); }
    autoStatus() { return {missionSHA256: this.mission?.sha256 ?? null, actualImages: 0,allSurveyNavigationReached:this.allNav===true}; }
    record(kind,data){calls.push(['record',kind,data]);}
    revokePayload(reason) { calls.push(['payload-revoke', reason]); }
    grantPayload(challenge) { calls.push(['payload-grant', challenge]); return {grant: 'grant', expiresInMs: 15000}; }
    gimbal(data) { calls.push(['gimbal', data]); return {virtual: true}; }
    capture(data) { calls.push(['capture', data]); return {actualImages: 0}; }
    input(packet) { calls.push(['input', packet]); return {state: 'ACTIVE'}; }
    claim(challenge) { calls.push(['claim', challenge]); return 'lease'; }
    async readConfiguration() { return {pass: true}; }
    async uploadAuto(mission) { this.mission = mission; calls.push(['upload', mission.sha256]); return {verified: true}; }
    async beginAuto(hash) { calls.push(['auto', hash]); return {state: 'running'}; }
    async takeoffAuto(hash){calls.push(['approved-flight',hash]);return{state:'AUTO_OBSERVED'};}
    async prepare() { calls.push(['takeoff']); return {mode: 'LOITER'}; }
    async land() { calls.push(['land']); return this.snapshot(); }
    async finishAutoLanding() { calls.push(['finish-auto']); }
    async closeTraining() { this.closed = true; calls.push(['close']); }
  }
  const runs = path.join(root, 'runs'), auditRoot = path.join(root, 'launches');
  const dependencies = {runs, auditRoot, Link: FakeLink, capacity: async () => capacity, power: async () => power,
    compile: async input => { calls.push(['compile', input]); return {sha256: '1'.repeat(64), input}; },
    finalize: async () => { calls.push(['finalize']); return {status: 'RAW_READBACK_COMPLETED'}; },
    spawn: (command, args, options) => {
      calls.push(['spawn', command, args, options]);
      const child = new EventEmitter();
      child.stdout = new PassThrough(); child.stderr = new PassThrough();
      const run = args[2];
      const out = path.join(runs, run);
      children.push(child);
      mkdir(out).then(() => writeFile(path.join(out, 'launch.json'), JSON.stringify({at: new Date().toISOString()})));
      return child;
    }};
  const backend = createAutoBackend({dependencies, port: 18806});
  return {backend, root, runs, auditRoot, calls, children,get link(){return latestLink;}};
}

test('admission refusal starts no actor and retains the original capacity reason', async t => {
  const f = await fixture(t, {...budget, admitted: false, reason: 'HOST_PEAK_HEADROOM'});
  await assert.rejects(f.backend.action('start', {load: 'empty', wind: 'calm'}), /HOST_PEAK_HEADROOM/);
  assert.equal(f.calls.length, 0);
  assert.equal(f.backend.view().controllerActive, false);
});

test('battery below entry threshold refuses before actor creation', async t => {
  const f = await fixture(t, budget, {AC: false, batteryPercent: 29});
  await assert.rejects(f.backend.action('start', {load: 'empty', wind: 'calm'}), /POWER_BELOW_ENTRY_30_PERCENT/);
  assert.equal(f.calls.length, 0);
});

test('start waits for explicit request and delegates the exact existing runtime once', async t => {
  const f = await fixture(t);
  assert.equal(f.calls.length, 0);
  await f.backend.action('start', {load: 'empty', wind: 'calm'});
  const start = f.calls.find(x => x[0] === 'spawn');
  assert.equal(start[1], 'python3');
  assert.equal(start[2][0], '-B');
  assert.match(start[2][1], /\/pilot\/simtrain53\/runtime.py$/);
  assert.deepEqual(start[2].slice(3), ['empty', 'calm']);
  await assert.rejects(f.backend.action('start', {load: 'empty', wind: 'calm'}), /OWNED_RUN/);
  const state = f.backend.view();
  assert.equal(state.actualImages, 0);
  assert.equal(state.auto.actualImages, 0);
  const intent = JSON.parse(await readFile(path.join(f.auditRoot, state.run, 'intent.json')));
  assert.equal(intent.noAutomaticRetry, true);
  f.children[0].emit('exit', 0);
  await f.backend.shutdown();
});

test('wrong operator session revokes virtual payload before delegated side effects', async t => {
  const f = await fixture(t);
  await f.backend.action('start', {load: 'central', wind: 'gust'});
  await assert.rejects(f.backend.action('capture', {session: 'foreign', boot: 'boot'}), /SESSION_OR_BOOT/);
  assert(f.calls.some(x => x[0] === 'payload-revoke' && x[1] === 'FOREIGN_SESSION'));
  assert(!f.calls.some(x => x[0] === 'capture'));
  await assert.rejects(f.backend.action('input', {session: 'session', boot: 'old'}), /SESSION_OR_BOOT/);
  assert(f.calls.some(x => x[0] === 'input-revoke' && x[1] === 'FOREIGN_SESSION'));
  f.children[0].emit('exit', 0);
  await f.backend.shutdown();
});

test('upload recompiles source and fails changed mission SHA before upload', async t => {
  const f = await fixture(t);
  await f.backend.action('start', {load: 'empty', wind: 'calm'});
  const context = {session: 'session', boot: 'boot'};
  await assert.rejects(f.backend.action('upload', {...context, input: {kind: 'polygon'}, expectedSHA256: 'bad'}), /MISSION_SOURCE_SHA_CHANGED/);
  assert(!f.calls.some(x => x[0] === 'upload'));
  await f.backend.action('upload', {...context, input: {kind: 'corridor'}, expectedSHA256: '1'.repeat(64)});
  assert(f.calls.some(x => x[0] === 'upload' && x[1] === '1'.repeat(64)));
  await f.backend.action('auto', {...context, missionSHA256: '1'.repeat(64)});
  assert(f.calls.some(x => x[0] === 'auto'));
  f.children[0].emit('exit', 0);
  await f.backend.shutdown();
});

test('grounded end writes separate review and delegates original raw verification', async t => {
  const f = await fixture(t);
  await f.backend.action('start', {load: 'empty', wind: 'calm'});
  const context = {session: 'session', boot: 'boot'};
  await f.backend.action('upload', {...context, input: {kind: 'polygon'}});
  await f.backend.action('end', context);
  const state = f.backend.view();
  const review = JSON.parse(await readFile(path.join(f.runs, state.run, 'autosurvey-review.json')));
  assert.equal(review.actualImages, 0);
  assert.equal(review.authorityRestorable, false);
  assert(f.calls.some(x => x[0] === 'finish-auto'));
  const stop = JSON.parse(await readFile(path.join(f.runs, state.run, 'stop-request.json')));
  assert.equal(stop.reason, 'EXPLICIT_END_AFTER_GROUND_DISARM');
  f.children[0].emit('exit', 0);
  await f.backend.shutdown();
  assert(f.calls.some(x => x[0] === 'finalize'));
});
test('explicit upload-flight preserves source hash and waits for exact readback before takeoff',async t=>{
 const f=await fixture(t);await f.backend.action('start',{load:'empty',wind:'calm'});
 const context={session:'session',boot:'boot',input:{kind:'corridor'},expectedSHA256:'bad'};
 await assert.rejects(f.backend.action('upload-fly',context),/SOURCE_SHA/);
 assert(!f.calls.some(x=>x[0]==='approved-flight'));
 await f.backend.action('upload-fly',{...context,expectedSHA256:'1'.repeat(64)});
 const upload=f.calls.findIndex(x=>x[0]==='upload'),flight=f.calls.findIndex(x=>x[0]==='approved-flight');
 assert(upload>=0&&flight>upload);f.children[0].emit('exit',0);await f.backend.shutdown();
});

test('HTTP rejects foreign origins, missing tokens and unsupported actions', async t => {
  const f = await fixture(t);
  await new Promise(resolve => f.backend.server.listen(18806, '127.0.0.1', resolve));
  t.after(() => new Promise(resolve => f.backend.server.close(resolve)));
  const base = 'http://127.0.0.1:18806';
  assert.equal((await fetch(base + '/api/start', {method: 'POST', body: '{}'})).status, 403);
  assert.equal((await fetch(base + '/api/state', {headers: {origin: 'https://foreign.invalid'}})).status, 403);
  assert.equal((await fetch(base + '/api/arm', {method: 'POST', headers: {
    origin: base, 'content-type': 'application/json', 'x-sim-token': f.backend.token}, body: '{}'})).status, 404);
  assert.equal(f.calls.length, 0);
});
test('managed AUTO closure requires all NAV, fresh ground/disarm and sends no flight command',async t=>{
 const f=await fixture(t);await f.backend.action('start',{load:'empty',wind:'calm'});
 f.link.autoStarted=true;f.link.mission={sha256:'1'.repeat(64)};f.link.allNav=false;
 await new Promise(r=>setTimeout(r,70));assert(!f.calls.some(x=>x[0]==='finish-auto'));
 f.link.allNav=true;f.link.physics=()=>({ground:false,frame:42,position:[0,0,-5]});
 await new Promise(r=>setTimeout(r,70));assert(!f.calls.some(x=>x[0]==='finish-auto'));
 f.link.physics=()=>({ground:true,frame:42,position:[0,0,0]});
 const freshControl=f.link.checkControl;f.link.checkControl=()=>{throw Error('PHYSICS_STALE_OR_FUTURE');};
 await new Promise(r=>setTimeout(r,70));assert(!f.calls.some(x=>x[0]==='finish-auto'));
 f.link.checkControl=freshControl;
 for(let i=0;i<20&&!f.calls.some(x=>x[0]==='close');i++)await new Promise(r=>setTimeout(r,20));
 assert.equal(f.calls.filter(x=>x[0]==='finish-auto').length,1);
 assert(!f.calls.some(x=>['takeoff','land','auto','approved-flight'].includes(x[0])));
 assert(f.calls.some(x=>x[0]==='record'&&x[1]==='AUTO_MANAGED_TERMINAL_CLOSURE'));
 f.children[0].emit('exit',0);await f.backend.shutdown();
});
