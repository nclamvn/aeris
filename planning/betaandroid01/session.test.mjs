/** Actual product entry with fake AP and memory-only durability receipts.
 * No Android, socket, sensor loop, real image or real fsync is claimed. */
import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,mkdtempSync,rmSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {createProductSession} from './product/main-session-codec09c.mjs';
import {sha} from '../betasim-integrated01/product/mission.mjs';
import {sitlFixture} from '../../pilot/workbench02/sitl-contract.mjs';
import {ENERGY} from '../../pilot/workbench01/core.mjs';

class MockWriter {
 offsets=new Map();data=new Map();onWrite=()=>{};
 async write(name,bytes,{append=false}={}){
  await this.onWrite(name);const b=Buffer.from(bytes),prior=this.data.get(name)??Buffer.alloc(0),offset=append?prior.length:0;
  this.data.set(name,append?Buffer.concat([prior,b]):b);this.offsets.set(name,offset+b.length);
  return{path:name,bytes:b.length,offset,sha256:sha(b),mock:true};
 }
 async commit(e){return{durable:true,eventSha256:sha(e),originalRef:{mock:true}};}
}
async function scenario(kind,exercise){
 const dir=mkdtempSync(fileURLToPath(new URL('./codex-tmp-betaandroid01-20261107-',import.meta.url)));
 const r={time:1000,wire:[],closed:0,complete:false};
 const completion=()=>({complete:r.complete,autoObserved:r.autoObserved===true,groundDisarmed:r.complete,
  nearHome:r.complete,expectedTerminalRTL:true,modeInterruption:false,missingNavigation:r.complete?[]:[3]});
 const homeHash='d'.repeat(64),writer=new MockWriter();
 const link={sessionId:'mock-session',boot:'mock-boot',trace:[],samples:{0:{at:1000},33:{at:1000},245:{at:1000}},
  lastRxProof:{ref:{durable:true,mock:true}},
  health:{confirmedHome:homeHash,homeHash:()=>homeHash},
  completion,rxPrefix:()=>({receivedPrefixSHA256:'e'.repeat(64),validatedThroughBytes:640}),
  view63:()=>({completion:completion(),preflight63:{ready:true}}),readiness:()=>({ready:true}),preflightView:()=>({ready:true}),
  upload63:async()=>{r.wire.push('UPLOAD_READBACK');return{matched:true};},
  auto:async()=>{r.wire.push('AUTO');r.autoObserved=true;return{modeObserved:3};},
  close63:async()=>{r.closed++;return{closed:true,journal:{durable:true,mock:true},failure:null};},
  stopHeartbeat:reason=>{r.stopped=reason;},
  onPilotLost:async()=>({status:'NO_PRIOR_RC_OBLIGATION_ZERO_TX',framesSent:0,maximumFrames:2,
   format:'aeris-workbench-owner-loss-cleanup',context,authorityRestored:false,ground:'UNKNOWN',flightAcceptance:false})};
 const context={run:'qa-'+kind,epoch:'e1',boot:'root-boot',operator:'pilot-A',generation:'g1'};
 const parameters=JSON.parse(readFileSync(new URL('../betasim-integrated01/runtime/source/aeris_runtime/assets/workbench-profiles/nominal/typed-profile.json',import.meta.url))).parameters;
 const descriptor={context,profileId:'WORKBENCH_SIM_V1',typedParameters:parameters,endpoint:{host:'127.0.0.1',port:5961},
  fsyncBeforeForward:true,sourceContractRef:{sourceSHA256:'a'.repeat(64),mock:true},rootTransportRelativePath:'MOCK',
  engineeringSelection:{requiredVideoForArm:true}};
 let s;
 try{
  s=await createProductSession({descriptor,writer,productRoot:dir,clock:()=>r.time,
   connectWire:async()=>link,media:{requiredVideoReadiness:()=>({required:true,ready:true}),state:()=>({})}});
  const A=await s.lifecycle({action:'activate',instance:'11111111-1111-4111-8111-111111111111',role:'pilot',platform:'HOST_BROWSER'});
  const input={...sitlFixture(kind),energy:structuredClone(ENERGY)};input.options.datumAcknowledged=true;await s.bind(input,true);
  const request={clientId:A.id,clientEpoch:A.epoch,clientInstance:A.instance,...s.prepared.binding,mode:'sitl',confirmSimulation:true};
  await s.command('connect',request);
  Object.assign(request,{run:context.run,session:link.sessionId,boot:link.boot});
  const grant=await s.command('grant',{...request,authorityConfirmed:true});request.authorityId=grant.id;
  await s.command('upload',request);
  await exercise({r,s,request,link,writer});
 }finally{
  if(s)try{await s.close();}catch{/* The asserted failed owner/closure remains uncertain; no fake cleanup. */}
  rmSync(dir,{recursive:true,force:true});
 }
}
for(const kind of ['polygon','corridor'])test(kind+': one product model reaches review without closing command',()=>scenario(kind,async({r,s,request,link})=>{
 // A complete-looking replay cannot finalize before explicit successful AUTO.
 r.complete=true;await s.tick();assert.equal(r.closed,0);r.complete=false;
 await s.command('auto',{...request,postArmHomeConfirmed:true,homeReviewSha256:'f'.repeat(64)});
 await s.tick();assert.equal(r.closed,0);r.complete=true;
 await s.tick();assert.equal(r.closed,1);
 const state=await s.state();assert.equal(state.managedTerminal.phase,'CLOSED');assert.equal(state.reviews.length,1);
 assert.equal(state.reviews[0].accepted,true);assert.equal(state.reviews[0].authorityRestorable,false);
 assert.equal(state.flight.authority,null);assert.equal(state.owner.owner,null);assert.equal(state.actualImages,0);
 assert.deepEqual(r.wire,['UPLOAD_READBACK','AUTO']);await s.tick();assert.equal(r.closed,1);
}));
test('a boot change after AUTO cannot close an old mission',()=>scenario('polygon',async({r,s,request,link})=>{
 await s.command('auto',request);link.boot='different-boot';r.complete=true;await s.tick();assert.equal(r.closed,0);
 assert.equal((await s.state()).managedTerminal.phase,'RETIRED');
}));
test('explicit AUTO re-entry does not fail after sending a second mode command',()=>scenario('polygon',async({r,s,request})=>{
 await s.command('auto',request);await s.command('auto',request);assert.equal(r.wire.filter(x=>x==='AUTO').length,2);
 r.complete=true;await s.tick();assert.equal(r.closed,1);
}));
test('a stale landed sample leaves the mission open until fresh original RX',()=>scenario('corridor',async({r,s,request,link})=>{
 await s.command('auto',request);r.complete=true;link.samples[245].at=749;await s.tick();assert.equal(r.closed,0);
 link.samples[245].at=1000;await s.tick();assert.equal(r.closed,1);
}));
test('write failure while closing latches fault and never creates accepted review',()=>scenario('polygon',async({r,s,request,writer})=>{
 await s.command('auto',request);r.complete=true;
 writer.onWrite=name=>{if(name.startsWith('journal/product-events-'))throw Error('INJECTED_TERMINAL_WRITE');};
 await s.tick();await s.tick();const state=await s.state();assert.equal(r.closed,0);assert.equal(state.reviews.length,0);
 assert.equal(state.managedTerminal.phase,'FAILED');assert.equal(state.flight.authority,null);
 assert.match(state.managedTerminal.reason,/INJECTED_TERMINAL_WRITE/);
 assert.match(state.error,/BROKER_CAPTURE_FAILED/);assert.match(r.stopped,/BROKER_CAPTURE/);
}));
