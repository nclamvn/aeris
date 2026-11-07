import test from 'node:test';
import assert from 'node:assert/strict';
import {ManagedTerminal} from './terminal.mjs';

const identity={run:'qa',session:'s1',boot:'b1',missionSHA256:'a'.repeat(64)};
function rig(){
 const r={time:1000,closed:0,events:[],duringCommit:()=>{}};
 r.q={identity:{...identity},samples:{0:900,33:950,245:990},
  completion:{complete:true,autoObserved:true,groundDisarmed:true,nearHome:true,
   expectedTerminalRTL:true,modeInterruption:false,missingNavigation:[]},
  rxProof:{durable:true,sha256:'b'.repeat(64)}};
 r.terminal=new ManagedTerminal({clock:()=>r.time,observeCurrent:()=>r.q,
  record:async e=>{r.events.push(e);await r.duringCommit();},
  close:async()=>{r.closed++;return{closed:true};}});
 return r;
}
test('no observation, replay or restart may arm the terminal',async()=>{
 const r=rig();await r.terminal.observe(r.q);assert.equal(r.closed,0);
 assert.equal(r.terminal.snapshot().phase,'IDLE');assert.equal(r.events.length,0);
});
test('observed landed AUTO closes exactly once with original proof',async()=>{
 const r=rig();r.terminal.arm(identity);await r.terminal.observe(r.q);await r.terminal.observe(r.q);
 assert.equal(r.closed,1);assert.equal(r.events.length,1);assert.equal(r.terminal.snapshot().phase,'CLOSED');
 assert.deepEqual(r.events[0].originalSampleHostMs,r.q.samples);
 assert.equal(r.events[0].authorityRestorable,false);assert.equal(r.events[0].noFlightCommand,true);
});
for(const field of ['run','session','boot','missionSHA256'])test('identity change retires: '+field,async()=>{
 const r=rig();r.terminal.arm(identity);r.q.identity[field]=field==='missionSHA256'?'c'.repeat(64):'other';
 await r.terminal.observe(r.q);assert.equal(r.closed,0);assert.equal(r.terminal.snapshot().phase,'RETIRED');
});
for(const field of ['busy','fault','manualObligation','authorityUncertain'])test('blocks '+field,async()=>{
 const r=rig();r.terminal.arm(identity);r.q[field]=true;await r.terminal.observe(r.q);assert.equal(r.closed,0);assert.equal(r.events.length,0);
});
for(const field of ['complete','autoObserved','groundDisarmed','nearHome','expectedTerminalRTL','modeInterruption','missingNavigation'])test('rejects insufficient completion: '+field,async()=>{
 const r=rig();r.terminal.arm(identity);r.q.completion[field]=field==='modeInterruption'?true:field==='missingNavigation'?[7]:false;
 await r.terminal.observe(r.q);assert.equal(r.closed,0);
});
for(const id of ['0','33','245'])for(const age of [-1,251])test(`original sample ${id} age ${age} rejected`,async()=>{
 const r=rig();r.terminal.arm(identity);r.q.samples[id]=r.time-age;await r.terminal.observe(r.q);assert.equal(r.closed,0);
});
test('exact250ms boundary is admitted without extending it',async()=>{
 const r=rig();r.q.samples[0]=750;r.terminal.arm(identity);await r.terminal.observe(r.q);assert.equal(r.closed,1);
});
for(const mutate of [q=>q.rxProof.durable=false,q=>q.rxProof.sha256='bad'])test('requires durable RX and digest',async()=>{
 const r=rig();r.terminal.arm(identity);mutate(r.q);await r.terminal.observe(r.q);assert.equal(r.closed,0);
});
test('concurrent ticks cannot close twice while commit is pending',async()=>{
 const r=rig();let unblock;r.duringCommit=()=>new Promise(resolve=>unblock=resolve);r.terminal.arm(identity);
 const first=r.terminal.observe(r.q);await r.terminal.observe(r.q);assert.equal(r.events.length,1);unblock();await first;assert.equal(r.closed,1);
});
for(const mutate of [r=>r.q.identity.boot='reboot',r=>r.q.fault=true,r=>r.q.busy=true,
 r=>r.q.manualObligation=true,r=>r.q.authorityUncertain=true,r=>r.q.completion.groundDisarmed=false,
 r=>r.q.rxProof.durable=false,r=>r.q=null])test('state change during durable barrier is latched',async()=>{
 const r=rig();r.terminal.arm(identity);r.duringCommit=()=>mutate(r);
 await assert.rejects(r.terminal.observe(r.q),/BETA_TERMINAL_CHANGED_DURING_COMMIT/);
 await r.terminal.observe(r.q);assert.equal(r.closed,0);assert.equal(r.events.length,1);assert.equal(r.terminal.snapshot().phase,'FAILED');
});
test('slow commit cannot be excused by refreshed samples',async()=>{
 const r=rig();r.terminal.arm(identity);r.duringCommit=()=>{r.time=1300;r.q={...r.q,samples:{0:1300,33:1300,245:1300}};};
 await assert.rejects(r.terminal.observe(r.q),/STALE_AFTER_COMMIT/);assert.equal(r.closed,0);
});
test('caller mutation cannot extend the recorded original timestamp',async()=>{
 const r=rig();r.terminal.arm(identity);r.duringCommit=()=>{r.time=1300;for(const id of ['0','33','245'])r.q.samples[id]=1300;};
 await assert.rejects(r.terminal.observe(r.q),/STALE_AFTER_COMMIT/);
 assert.equal(r.events[0].originalSampleHostMs[0],900);assert.equal(r.closed,0);
});
test('clock regression fails loudly',async()=>{
 const r=rig();r.terminal.arm(identity);r.time=999;await assert.rejects(r.terminal.observe(r.q),/TERMINAL_CLOCK/);assert.equal(r.closed,0);
});
test('explicit AUTO re-entry preserves the same mission latch, never crosses boot',()=>{
 const r=rig();r.terminal.arm(identity);r.terminal.arm(identity);
 assert.equal(r.terminal.snapshot().phase,'OBSERVING');assert.equal(r.terminal.snapshot().attempts,0);
 assert.throws(()=>r.terminal.checkAuto({...identity,boot:'new'}),/ALREADY_BOUND/);
});
test('writer failure is preserved and never retried',async()=>{
 const r=rig();r.terminal.arm(identity);r.duringCommit=()=>{throw Error('INJECTED_FSYNC');};
 await assert.rejects(r.terminal.observe(r.q),/INJECTED_FSYNC/);await r.terminal.observe(r.q);
 assert.equal(r.closed,0);assert.equal(r.events.length,1);assert.equal(r.terminal.snapshot().reason,'INJECTED_FSYNC');
});
