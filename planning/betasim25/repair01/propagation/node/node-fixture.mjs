/** Component fixture only: receives fresh fixture FDs, never opens a server. */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {inheritedNodeFenceFromEnvironment,guardWriterRequests,NODE_FENCE_ENV} from './node-fence.mjs';

const kind=process.argv[2];
const environment={...process.env};
const data=JSON.parse(environment[NODE_FENCE_ENV]);
let fence;
function changed(fn){const d=structuredClone(data);fn(d);return{[NODE_FENCE_ENV]:JSON.stringify(d)};}
function line(){return new Promise(resolve=>{process.stdin.once('data',resolve);});}
try{
 if(kind==='bad-stat-number'){
  assert.throws(()=>inheritedNodeFenceFromEnvironment(changed(d=>{d.locks[0].mtimeNs=Number(d.locks[0].mtimeNs);})),/EXACT_DECIMAL_STAT/);
 }else if(kind==='unsafe-fd'){
  assert.throws(()=>inheritedNodeFenceFromEnvironment(changed(d=>{d.readFD=Number.MAX_SAFE_INTEGER+1;})),/SAFE_DISTINCT_FDS/);
 }else if(kind==='wrong-path'){
  assert.throws(()=>inheritedNodeFenceFromEnvironment(changed(d=>{d.locks[0].path=d.locks[1].path;})),/LOCK_PATH_STAT/);
 }else if(kind==='wrong-mode'){
  assert.throws(()=>inheritedNodeFenceFromEnvironment(changed(d=>{d.locks[0].mode=(BigInt(d.locks[0].mode)^32n).toString();})),/LOCK_FD_STAT/);
 }else if(kind==='duplicate-json'){
  const raw=environment[NODE_FENCE_ENV];
  assert.throws(()=>inheritedNodeFenceFromEnvironment({[NODE_FENCE_ENV]:'{"version":9,'+raw.slice(1)}),/EXACT_SOURCE_JSON/);
 }else if(kind==='pipe-type'){
  assert.throws(()=>inheritedNodeFenceFromEnvironment(changed(d=>{d.readIdentity.type='32768';})),/PIPE_IDENTITY/);
 }else if(kind==='live'){
  fence=inheritedNodeFenceFromEnvironment(environment);
  assert.equal(fence.checkIngress().actorAuthorityGranted,false);
  assert.equal(fence.checkDrain().exclusiveLocksCheckedInNode,false);
  assert.equal(fence.checkDrain().readOnlyNonblockingFlagsVerifiedInNode,false);
  assert.equal(fence.checkDrain().sourceParentFlagProofRequired,true);
  assert.equal(fence.checkDrain().drainAuthorityGranted,false);
 }else if(kind==='eof'||kind==='data'){
  fence=inheritedNodeFenceFromEnvironment(environment);
  assert.throws(()=>fence.checkIngress(),kind==='eof'?/SUPERVISOR_EOF/:/UNEXPECTED_PIPE_BYTES/);
  assert.throws(()=>fence.checkIngress(),/PERMANENTLY_REVOKED/);
  assert.equal(fence.checkDrain().drainAuthorityGranted,false);
 }else if(kind==='closed-fd'){
  fence=inheritedNodeFenceFromEnvironment(environment);
  fs.closeSync(data.readFD);
  assert.throws(()=>fence.checkIngress());
  assert.throws(()=>fence.checkIngress(),/PERMANENTLY_REVOKED/);
 }else if(kind==='reused-fd'){
  fence=inheritedNodeFenceFromEnvironment(environment);
  fs.closeSync(data.readFD);
  const reused=fs.openSync('/dev/null','r');
  // Reuse may differ by host allocator; either the original is closed or now
  // references a regular device. Neither may become a valid liveness pipe.
  assert.throws(()=>fence.checkIngress());
  assert.throws(()=>fence.checkIngress(),/PERMANENTLY_REVOKED/);
  if(reused!==data.readFD)fs.closeSync(reused);
 }else if(kind==='queue-eof'){
  fence=inheritedNodeFenceFromEnvironment(environment);
  let release,dispatched=0;
  const queue=new Promise(resolve=>{release=resolve;});
  const writer={marker:'SOURCE_THIS',write(){assert.equal(this.marker,'SOURCE_THIS');return queue.then(()=>this.writeNow());},writeNow(){assert.equal(this.marker,'SOURCE_THIS');dispatched++;return'UNEXPECTED_DISPATCH';}};
  guardWriterRequests(writer,fence);
  const pending=writer.write();
  process.stdout.write('READY\n');
  await line();
  release();
  await assert.rejects(pending,/SUPERVISOR_EOF/);
  assert.equal(dispatched,0);
  await assert.rejects(writer.write(),/PERMANENTLY_REVOKED/);
  assert.equal(fence.checkDrain().drainAuthorityGranted,false);
 }else{
  throw Error('UNKNOWN_FIXTURE_CASE');
 }
 process.stdout.write(JSON.stringify({fixtureCase:kind,passed:true,actualApplicationActors:false,flightAcceptance:false})+'\n');
}finally{
 if(fence){try{fence.close();}catch(e){if(!['closed-fd','reused-fd'].includes(kind))throw e;}}
}
