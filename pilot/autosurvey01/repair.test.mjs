import test from 'node:test';
import assert from 'node:assert/strict';
import {EventEmitter}from'node:events';
import {PassThrough}from'node:stream';
import {NativePower}from'./power.mjs';
import {attestOriginal}from'./attest.mjs';

function powerFixture(mode='valid'){
 let clock=10,sequence=0;const evidence=[];const child=new EventEmitter();
 Object.assign(child,{pid:1234,exitCode:null,signalCode:null,stdin:new PassThrough(),stdout:new PassThrough(),stderr:new PassThrough()});
 child.kill=signal=>{child.signalCode=signal;setImmediate(()=>child.emit('exit',null,signal));};
 child.stdin.on('end',()=>{child.exitCode=0;setImmediate(()=>child.emit('exit',0,null));});
 child.stdin.on('data',b=>setImmediate(()=>{
  if(mode==='silent')return;
  if(mode==='exit'){child.exitCode=70;child.emit('exit',70,null);return;}
  if(mode==='late')clock+=1001;
  const response={sequence:++sequence,nonce:mode==='foreign'?'other':b.toString().trim(),pid:child.pid,
   nativeNs:String(sequence*1000),known:mode!=='unknown',AC:true,batteryPercent:mode==='percent'?101:80};
  child.stdout.write(JSON.stringify(response)+'\n');
 }));
 const reader=new NativePower({launch:()=>child,now:()=>clock,onEvidence:(kind,data)=>evidence.push({kind,data})});
 return{reader,child,evidence};
}
test('persistent native power requires fresh nonce, sequence and the same owned PID',async()=>{
 const f=powerFixture();const first=await f.reader.read(),second=await f.reader.read();
 assert.equal(first.AC,true);assert.equal(first.observation.deadlineMs,1000);
 assert.equal(second.observation.sequence,2);assert.notEqual(first.observation.nonce,second.observation.nonce);
 await f.reader.close();assert.equal(f.child.exitCode,0);
});
for(const mode of ['foreign','late','unknown','percent','exit'])test('native power fails closed: '+mode,async()=>{
 const f=powerFixture(mode);await assert.rejects(f.reader.read(),/POWER_OBSERVATION_/);
 assert.equal(f.evidence[0].kind,'HOST_POWER_REJECTED');
 assert(f.evidence[0].data.nonce);assert.equal(f.evidence[0].data.pid,1234);
 await assert.rejects(f.reader.read(),/POWER_OBSERVATION_/);
});
test('power IPC cannot weaken the fixed 1000 ms deadline or coalesce a pending request',async()=>{
 assert.throws(()=>new NativePower({deadlineMs:2000}),/FIXED_DEADLINE/);
 const f=powerFixture();const first=f.reader.read();await assert.rejects(f.reader.read(),/ALREADY_PENDING/);
 await first;await f.reader.close();
});
test('a silent native reader times out and records the actual deadline without retry',async()=>{
 const f=powerFixture('silent');f.reader.now=()=>performance.now();
 await assert.rejects(f.reader.read(),/POWER_OBSERVATION_DEADLINE/);
 assert(f.evidence[0].data.elapsedMs>=990);assert.equal(f.evidence[0].data.deadlineMs,1000);
});

function attestFixture(change={}){
 const link={out:'out',run:'run',rows:[],record(k,d){this.rows.push({k,d});}};let clock=0;
 const launch={containerId:'container',imageId:'image',backendPid:55,apSha256:'hash'};
 const info={Id:'container',Image:'image',State:{Running:true},Config:{Labels:{'aeris.task':'simtrain53','aeris.run':'run'}},
  HostConfig:{NetworkMode:'bridge'},NetworkSettings:{Ports:{'5760/tcp':[{HostIp:'127.0.0.1',HostPort:'5870'}]}},...change};
 const deps={json:async p=>p.endsWith('launch.json')?launch:{pid:55,epoch:'boot'},
  command:async command=>{await new Promise(resolve=>setImmediate(resolve));return{stdout:command==='docker'?JSON.stringify([info]):'/python/pilot/simtrain53/backend.py run'};},
  hash:async()=>{await new Promise(resolve=>setImmediate(resolve));return'hash';},now:()=>clock};
 return{link,deps,setClock:v=>clock=v};
}
test('async attestation lets telemetry run and retains exact original identity/hash checks',async()=>{
 const f=attestFixture();let telemetry=false;setImmediate(()=>telemetry=true);
 await attestOriginal(f.link,f.deps);assert(telemetry);assert.equal(f.link.boot,'boot');assert.equal(f.link._attestPermit,true);
 assert.equal(f.link.rows[0].k,'OWNED_INSTANCE_ATTESTED');assert.equal(f.link.rows[0].d.async,true);
});
test('async attestation refuses stopped or foreign instances and changed AP bytes',async()=>{
 for(const change of [{Id:'foreign'},{State:{Running:false}}]){const f=attestFixture(change);await assert.rejects(attestOriginal(f.link,f.deps),/ATTESTATION/);assert(!f.link._attestPermit);}
 const f=attestFixture();f.deps.hash=async()=>'drift';await assert.rejects(attestOriginal(f.link,f.deps),/AP_PIN/);
});
test('async proof fails if inspection aged while another stage was delayed',async()=>{
 const f=attestFixture();f.deps.hash=async()=>{await new Promise(resolve=>setImmediate(()=>setImmediate(resolve)));f.setClock(1001);return'hash';};
 await assert.rejects(attestOriginal(f.link,f.deps),/OBSERVATION_STALE/);
});
