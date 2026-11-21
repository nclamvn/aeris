import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
import {createMission,validateMission,DEMO_KML} from './mission.mjs';
import {AutoLink} from './link.mjs';
import {sha} from '../mapping51/common.mjs';

const HERE=path.dirname(fileURLToPath(import.meta.url));

async function fixture(t) {
  const directory=fs.mkdtempSync(path.join(HERE,'codex-tmp-autoflight-20261106-'));
  const link=new AutoLink(directory,'mockautosurvey01');
  t.after(()=>{fs.closeSync(link.captureFd);link.closed=true;clearTimeout(link.pending?.timer);
    clearInterval(link.pending?.retryTimer);fs.rmSync(directory,{recursive:true,force:true});});
  let now=1000;
  link.clock=()=>now;
  link.sessionId='session';link.boot='boot';
  link.transport='connected';link.vehicle={system:42,component:1};
  link.samples[0]={at:now,fields:{base_mode:0,custom_mode:0}};
  const physics={frame:100,position:[1,2,-5],quaternion:[1,0,0,0],ground:false};
  link.checkControl=()=>physics;
  link.requireConfiguration=()=>{};
  link.requireHome=()=>{};
  link.preflight=()=>[{pass:true}];
  link.configurationReport=()=>({pass:true});
  link.snapshot=()=>({mode:link.samples[0].fields.custom_mode===5?'LOITER':
    link.samples[0].fields.custom_mode===3?'AUTO':'LAND',armed:!!(link.samples[0].fields.base_mode&128)});
  const rows=[],sent=[];
  link.record=(kind,data)=>rows.push({kind,data});
  link.send=(id,fields)=>sent.push({id,fields});
  link.authority.valid=challenge=>challenge==='fresh';
  return {link,rows,sent,physics,setNow:value=>now=value};
}

test('sample polygon and corridor regenerate exact safe QGC wire',async()=>{
  for(const kind of ['polygon','corridor']) {
    const mission=await createMission({kind});
    assert.deepEqual(validateMission(mission),mission.compiled);
    assert.equal(mission.compiled.items[1].command,22);
    assert.equal(mission.compiled.items.at(-1).command,20);
    assert.ok(mission.estimatedFlightSeconds<=55);
    assert.ok(mission.planningRecord.plan.metrics.minIntervalS>=.6);
    assert.equal(mission.actualImages,0);
  }
});

test('unsupported altitude, fast camera cadence and oversized source are refused',async()=>{
  await assert.rejects(createMission({kind:'polygon',options:{altitudeAglM:30}}),/TIME_ENVELOPE/);
  await assert.rejects(createMission({kind:'polygon',options:{speedMS:4}}),/CAMERA_CANNOT_KEEP/);
  const far=DEMO_KML.corridor.replace(/106\.807\d+/g,'106.809');
  await assert.rejects(createMission({kind:'corridor',kml:far}));
  await assert.rejects(createMission({kind:'other'}),/KIND/);
});

test('changed mission body and rehashed wire drift are refused',async()=>{
  const mission=await createMission({kind:'corridor'});
  const changed=structuredClone(mission);changed.compiled.items[3].z=100;
  assert.throws(()=>validateMission(changed),/HASH/);
  const {sha256,id,...body}=changed;changed.sha256=sha(body);
  assert.throws(()=>validateMission(changed),/COMPILED_DRIFT/);
});

test('original upload exchange needs all requested items and exact readback',async t=>{
  const {link,sent}=await fixture(t),mission=await createMission({kind:'corridor'});
  const completion=link.uploadAuto(mission);
  // Source reconstruction is asynchronous and bounded before wire admission.
  while(!link.pending) await new Promise(resolve=>setImmediate(resolve));
  assert.equal(sent.at(-1).id,44);
  const p=link.pending;
  link.missionMessage({id:47,fields:{type:0}},p);
  assert.equal(p.phase,'upload');
  for(const item of mission.compiled.items)link.missionMessage({id:51,fields:{seq:item.seq}},p);
  link.missionMessage({id:47,fields:{type:0}},p);
  assert.equal(p.phase,'download');
  link.missionMessage({id:44,fields:{count:mission.compiled.items.length}},p);
  for(const item of mission.compiled.items)link.missionMessage({id:73,fields:item},p);
  await completion;
  assert.equal(link.autoStatus().readbackMatches,true);
  assert.equal(link.autoPhase,'READBACK_VERIFIED');
  await assert.rejects(link.uploadAuto(mission),/ONE_ATTEMPT/);
});

test('changed downloaded NAV location remains failed and never enables AUTO',async t=>{
  const {link}=await fixture(t),mission=await createMission({kind:'polygon'});
  const completion=link.uploadAuto(mission);
  const rejected=assert.rejects(completion,/readback/);
  while(!link.pending)await new Promise(resolve=>setImmediate(resolve));
  const p=link.pending;
  for(const item of mission.compiled.items)link.missionMessage({id:51,fields:{seq:item.seq}},p);
  link.missionMessage({id:47,fields:{type:0}},p);
  link.missionMessage({id:44,fields:{count:mission.compiled.items.length}},p);
  for(const item of mission.compiled.items)
    link.missionMessage({id:73,fields:item.seq===3?{...item,x:item.x+2}:item},p);
  await rejected;
  await assert.rejects(link.beginAuto(mission.sha256),/READBACK/);
});

test('payload stays virtual, binds identity and hashes pose plus generated pixels',async t=>{
  const {link,physics}=await fixture(t);
  const grant=link.grantPayload('fresh');
  const request={session:'session',boot:'boot',grant:grant.grant,challenge:'fresh'};
  link.gimbal({...request,pitchDeg:-45,yawDeg:30});
  const image=link.capture(request);
  assert.deepEqual(image.positionNED,physics.position);
  assert.deepEqual(image.gimbal,{pitchDeg:-45,yawDeg:30});
  assert.equal(image.actualImages,0);
  assert.equal(image.image.sha256,createHash('sha256').update(Buffer.from(image.image.pixels,'base64')).digest('hex'));
  const {sha256,...body}=image;assert.equal(sha(body),sha256);
  link.gimbal({...request,pitchDeg:-90,yawDeg:30});
  const tilted=link.capture(request);
  assert.notEqual(tilted.image.sha256,image.image.sha256);
  assert.throws(()=>link.capture({...request,boot:'other'}),/GRANT_REQUIRED/);
  assert.equal(link.autoStatus().payload.grantActive,false);
});

test('payload expiry and fresh challenge are enforced without restoring grant',async t=>{
  const {link,setNow}=await fixture(t);
  assert.throws(()=>link.grantPayload('old'),/CHALLENGE/);
  const grant=link.grantPayload('fresh');setNow(16001);
  assert.throws(()=>link.capture({session:'session',boot:'boot',grant:grant.grant,challenge:'fresh'}),/GRANT_REQUIRED/);
  assert.equal(link.payloadGrant,null);
});

test('AUTO requires observed armed LOITER and an exact single mission start',async t=>{
  const {link}=await fixture(t),mission=await createMission({kind:'corridor'});
  link.autoMission=mission;link.autoPhase='READBACK_VERIFIED';
  link.mission={state:'verified',compiled:mission.compiled,readback:mission.compiled.items};
  await assert.rejects(link.beginAuto(mission.sha256),/ARMED_LOITER/);
  link.samples[0].fields={base_mode:128,custom_mode:5};
  link.autoStarted=true;
  await assert.rejects(link.beginAuto(mission.sha256),/ONE_EXPLICIT_START/);
});

test('partial operator landing remains closable with incomplete navigation preserved',async t=>{
  const {link,physics,rows}=await fixture(t);
  link.autoMission=await createMission({kind:'polygon'});
  link.autoStarted=true;
  physics.ground=true;link.samples[0].fields={base_mode:0,custom_mode:9};
  const result=await link.finishAutoLanding();
  assert.equal(result.allSurveyNavigationReached,false);
  assert.equal(link.autoPhase,'PARTIAL_GROUND_OBSERVED');
  assert.equal(rows.filter(r=>r.kind==='LAND_GROUND_DISARM_OBSERVED').length,1);
  await link.finishAutoLanding();
  assert.equal(rows.filter(r=>r.kind==='LAND_GROUND_DISARM_OBSERVED').length,1);
});

test('ground abort before AUTO closes review without inventing a landing observation',async t=>{
 const {link,physics,rows}=await fixture(t);link.autoMission=await createMission({kind:'corridor'});
 physics.ground=true;link.samples[0].fields={base_mode:0,custom_mode:0};
 const result=await link.finishAutoLanding();assert.equal(result.abortedBeforeAuto,true);
 assert.equal(link.autoPhase,'ABORTED_BEFORE_AUTO');
 assert(!rows.some(x=>x.kind==='LAND_GROUND_DISARM_OBSERVED'));
});
test('a prepared proof is one-use and cannot permit a late or changed-armed takeoff',async t=>{
 const {link,sent}=await fixture(t);
 link._attestPermit=true;link.attestedAt=performance.now();link.attest();
 assert.throws(()=>link.attest(),/ASYNC_ATTESTATION/);
 link._attestPermit=true;link.attestedAt=performance.now()-1001;
 assert.throws(()=>link.attest(),/ASYNC_ATTESTATION/);
 link.attestAsync=async()=>{link._attestPermit=true;link.attestedAt=performance.now();link.samples[0].fields.base_mode=128;};
 await assert.rejects(link.prepare(),/ALREADY_ARMED/);assert.equal(sent.length,0);
});
test('one explicit AUTO flight approval checks full budget and cannot retry after prepare failure',async t=>{
 const{link,physics,rows}=await fixture(t),mission=await createMission({kind:'polygon'});
 link.autoMission=mission;link.autoPhase='READBACK_VERIFIED';link.mission={state:'verified',readback:mission.compiled.items};
 physics.ground=true;physics.frame=100000;
 let calls=0;link.prepare=async()=>{calls++;throw Error('PREPARE_GUARD_REFUSED');};
 await assert.rejects(link.takeoffAuto(mission.sha256),/TIME_BUDGET/);assert.equal(calls,0);
 physics.frame=50000;await assert.rejects(link.takeoffAuto('wrong'),/ONE_APPROVAL/);assert.equal(calls,0);
 await assert.rejects(link.takeoffAuto(mission.sha256),/PREPARE_GUARD/);assert.equal(calls,1);
 await assert.rejects(link.takeoffAuto(mission.sha256),/ONE_APPROVAL/);assert.equal(calls,1);
 assert.equal(rows.filter(x=>x.kind==='AUTO_TAKEOFF_APPROVED').length,1);
});
test('explicit combined AUTO flow keeps prepare and mode observation in order',async t=>{
 const{link,physics}=await fixture(t),mission=await createMission({kind:'corridor'}),order=[];
 link.autoMission=mission;link.autoPhase='READBACK_VERIFIED';link.mission={state:'verified',readback:mission.compiled.items};physics.ground=true;
 link.prepare=async()=>{order.push('prepare');};link.beginAuto=async sha=>{assert.equal(sha,mission.sha256);order.push('auto');};
 await link.takeoffAuto(mission.sha256);assert.deepEqual(order,['prepare','auto']);
});
