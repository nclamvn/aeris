/** Owned FD component only. Real writer-client methods, no server/companion. */
import assert from 'node:assert/strict';
import {inheritedNodeFenceFromEnvironment,guardWriterRequests,NODE_FENCE_ENV} from './node-fence.mjs';
const kind=process.argv[2],raw=process.env[NODE_FENCE_ENV],data=JSON.parse(raw);
let fence;
try{
 if(kind==='actual-client-queue'){
  const {ProductWriterClient}=await import(process.argv[3]);
  fence=inheritedNodeFenceFromEnvironment();fence.checkIngress();
  const writer=new ProductWriterClient({socketPath:'/OWNED_FIXTURE_NEVER_CONNECTED',token:'a'.repeat(64),context:{run:'DATA_ONLY'}});
  let release,frames=0;
  writer.socket={write(){frames++;throw Error('UNEXPECTED_ACTUAL_SOCKET_FRAME');},end(){},destroy(){}};
  writer.queue=new Promise(resolve=>{release=resolve;});
  guardWriterRequests(writer,fence);
  const pending=writer.write('reports/unseen.txt',Buffer.from('observed'),{append:true});
  assert.equal(writer.queued,1);assert.equal(writer.sequence,0);assert.equal(frames,0);
  process.stdout.write('READY\n');
  await new Promise(resolve=>process.stdin.once('data',resolve));
  release();await assert.rejects(pending,/SUPERVISOR_EOF/);
  assert.equal(writer.sequence,0);assert.equal(frames,0);assert.equal(writer.pending,null);
  assert.equal(writer.queued,0);assert.equal(writer.offsets.size,0);
  await assert.rejects(writer.write('reports/unseen.txt',Buffer.from('retry')),/PERMANENTLY_REVOKED/);
  assert.throws(()=>writer.writeNow('reports/unseen.txt',Buffer.from('retry')),/PERMANENTLY_REVOKED/);
  assert.equal(writer.sequence,0);assert.equal(frames,0);
  assert.equal(fence.checkDrain().drainAuthorityGranted,false);
  assert.equal(fence.checkDrain().exclusiveLocksCheckedInNode,false);
 }else if(kind==='unseen-stat-negatives'){
  for(const change of [
   d=>{d.locks[0].ctimeNs=(BigInt(d.locks[0].ctimeNs)+1n).toString();},
   d=>{d.locks[0].ino='0'+d.locks[0].ino;},
   d=>{d.locks[0].ino=Number(d.locks[0].ino);},
   d=>{d.locks[0].nlink='1.0';},
   d=>{d.supervisorPID=Number.MAX_SAFE_INTEGER;},
   d=>{d.readFD=d.lockFDs[0];}
  ]){
   const bad=structuredClone(data);change(bad);
   assert.throws(()=>inheritedNodeFenceFromEnvironment({[NODE_FENCE_ENV]:JSON.stringify(bad)}));
  }
  fence=inheritedNodeFenceFromEnvironment();
  assert.equal(fence.checkIngress().actorAuthorityGranted,false);
 }else throw Error('UNKNOWN_OWNED_COMPONENT_CASE');
 process.stdout.write(JSON.stringify({passed:true,runtimeActors:false,kind})+'\n');
}finally{if(fence)fence.close();}
