import {execFile} from 'node:child_process';
import {promisify} from 'node:util';
import {readFile,stat} from 'node:fs/promises';
import {createReadStream} from 'node:fs';
import {createHash} from 'node:crypto';
import {fileURLToPath} from 'node:url';
const exec=promisify(execFile),ROOT=fileURLToPath(new URL('../..',import.meta.url));
async function hashFile(file){
 const before=await stat(file),hash=createHash('sha256');
 for await(const chunk of createReadStream(file))hash.update(chunk);
 const after=await stat(file);
 if(before.ino!==after.ino||before.size!==after.size||before.mtimeMs!==after.mtimeMs)throw Error('AP_CHANGED_DURING_ATTESTATION');
 return hash.digest('hex');
}
export async function attestOriginal(link,{json=async p=>JSON.parse(await readFile(p,'utf8')),command=exec,hash=hashFile,now=()=>performance.now()}={}){
 const start=now(),stages={};
 const timed=async(name,fn)=>{const at=now();try{return await fn();}finally{stages[name]=now()-at;}};
 try{
  const [launch,identity]=await timed('localIdentityMs',()=>Promise.all([json(link.out+'/launch.json'),json(link.out+'/backend-ready.json')]));
  let inspectedAt;
  const [info,cmd,apSha]=await Promise.all([
   timed('dockerMs',async()=>{const {stdout}=await command('docker',['inspect','aeris-simtrain53'],{timeout:3000,maxBuffer:131072});inspectedAt=now();return JSON.parse(stdout)[0];}),
   timed('pidMs',async()=>{const {stdout}=await command('ps',['-p',String(identity.pid),'-o','command='],{timeout:2000,maxBuffer:8192});return stdout;}),
   timed('apHashMs',()=>hash(ROOT+'/runtime/sim32-instrument01-build/ardupilot/build/sitl/bin/arducopter'))
  ]);
  const port=info.NetworkSettings.Ports['5760/tcp'];
  if(info.Id!==launch.containerId||info.Image!==launch.imageId||!info.State.Running
     ||info.Config.Labels['aeris.task']!=='simtrain53'||info.Config.Labels['aeris.run']!==link.run
     ||info.HostConfig.NetworkMode!=='bridge'||port?.length!==1||port[0].HostIp!=='127.0.0.1'
     ||port[0].HostPort!=='5870'||identity.pid!==launch.backendPid
     ||!cmd.includes('/pilot/simtrain53/backend.py '+link.run))throw Error('SIMULATOR_ATTESTATION');
  if(apSha!==launch.apSha256)throw Error('AP_PIN');
  if(now()<inspectedAt||now()-inspectedAt>1000)throw Error('ATTESTATION_OBSERVATION_STALE');
  link.boot=identity.epoch;link.attestedAt=now();link._attestPermit=true;
  link.record('OWNED_INSTANCE_ATTESTED',{containerId:info.Id,backendPid:identity.pid,epoch:link.boot,
    apSha256:apSha,async:true,stages,totalMs:now()-start},true);
 }catch(error){link.record('ASYNC_ATTESTATION_REJECTED',{error:error.message,stages,totalMs:now()-start},true);throw error;}
}
