import {createServer} from 'node:http';
import {readFile, statfs} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
import path from 'node:path';
import {createWorkspace} from '../aeris57/server.mjs';
import {createMission} from './mission.mjs';

const ROOT=fileURLToPath(new URL('../..',import.meta.url));
const HERE=fileURLToPath(new URL('.',import.meta.url));
export const PORT=8810;
const upstream='http://127.0.0.1:8806';
const extraActions=new Set(['upload','upload-fly','auto','auto-flight','payload-grant','payload-revoke','gimbal','capture']);

export class AutoBackend {
 constructor(){this.token=null;this.mock=false;}
 async request(route,method='GET',body){
  let response;
  try{response=await fetch(upstream+'/api/'+route,{method,
   headers:{origin:upstream,...(method==='POST'?{'content-type':'application/json','x-sim-token':this.token}:{})},
   ...(body===undefined?{}:{body:JSON.stringify(body)}),signal:AbortSignal.timeout(method==='POST'?60000:4000)});}
  catch(e){throw Error((method==='POST'?'WRITE_OUTCOME_UNKNOWN_NO_RETRY:':'UPSTREAM_UNAVAILABLE:')+e.name);}
  const value=await response.json();if(!response.ok)throw Error(value.error??'UPSTREAM_'+response.status);return value;
 }
 get(route){if(!/^state$|^history(?:\/[a-zA-Z0-9]{1,24})?$/.test(route))throw Error('UPSTREAM_GET_ALLOWLIST');return this.request(route);}
 async post(route,body){
  if(!new Set(['start','refresh','verify-lease','claim','input','release','takeoff','land','end',...extraActions]).has(route))throw Error('UPSTREAM_ACTION_ALLOWLIST');
  if(!this.token){const config=await this.request('config');if(config.simulation!==true||typeof config.token!=='string')throw Error('SIMULATOR_CONFIG');this.token=config.token;}
  return this.request(route,'POST',body);
 }
}

export async function startCockpit(port=PORT,{storeRoot=path.join(ROOT,'evidence/autosurvey01/workspace')}={}){
 const backend=new AutoBackend();
 const core=await createWorkspace({port,backend,storeRoot});
 const host='127.0.0.1:'+port;let busy=false;
 const files={'/auto-ui.mjs':['ui.mjs','text/javascript'],'/auto.css':['style.css','text/css']};
 const server=createServer(async(req,res)=>{
  const send=(status,data)=>{res.writeHead(status,{'content-type':'application/json','Cache-Control':'no-store'});res.end(JSON.stringify(data));};
  if(req.headers.host!==host||req.headers.origin&&req.headers.origin!=='http://'+host)return send(403,{error:'ORIGIN'});
  try{
   if(req.method==='GET'&&req.url==='/'){
    let html=await readFile(path.join(ROOT,'pilot/aeris57/index.html'),'utf8');
    html=html.replace('AERIS · Simulator Workspace','AERIS · AUTO Survey & Corridor')
      .replace('</head>','<link rel="stylesheet" href="/auto.css"></head>')
      .replace('</body>','<script type="module" src="/auto-ui.mjs"></script></body>');
    res.writeHead(200,{'content-type':'text/html; charset=utf-8','Cache-Control':'no-store',
     'Content-Security-Policy':"default-src 'self';script-src 'self';style-src 'self' 'unsafe-inline';font-src 'self';img-src 'self' blob: data:;connect-src 'self' blob:;object-src 'none';frame-ancestors 'none'"});res.end(html);return;
   }
   if(req.method==='GET'&&req.url==='/ui.mjs'){
    const original=await readFile(path.join(ROOT,'pilot/aeris57/ui.mjs'),'utf8');
    const isolated=original.replace("r.observedEnd?.ground?'Đã tiếp đất'","r.observedEnd?.ground?'Đang ở mặt đất'")
      .replace("'GiB /4GiB.'","'GiB /'+(capacity.quotaBytes/2**30)+'GiB.'");
    res.writeHead(200,{'content-type':'text/javascript','Cache-Control':'no-store'});res.end(isolated+'\nexport {scene,clearLocal,audio};\n');return;
   }
   if(req.method==='GET'&&files[req.url]){
    const [file,mime]=files[req.url];res.writeHead(200,{'content-type':mime,'Cache-Control':'no-store'});res.end(await readFile(path.join(HERE,file)));return;
   }
   if(req.method==='GET'&&req.url==='/api/auto/plan')return send(200,core.store.plan?.autoMission??null);
   if(!req.url.startsWith('/api/auto/')){core.server.emit('request',req,res);return;}
   if(req.method!=='POST')return send(405,{error:'METHOD'});
   const bootstrapToken=await new Promise((resolve,reject)=>{
    // Read the existing in-process bootstrap through its ordinary loopback endpoint.
    fetch('http://'+host+'/api/bootstrap').then(r=>r.json()).then(v=>resolve(v.token),reject);
   });
   if(req.headers.origin!=='http://'+host||req.headers['x-aeris-token']!==bootstrapToken||req.headers['content-type']!=='application/json')return send(403,{error:'TOKEN_ORIGIN_TYPE'});
   if(busy)return send(409,{error:'BUSY_NO_QUEUE'});
   busy=true;
   try{
    const chunks=[];let size=0;for await(const part of req){size+=part.length;if(size>300*1024)throw Error('BODY_BOUND');chunks.push(part);}
    const body=JSON.parse(Buffer.concat(chunks).toString()), action=req.url.slice('/api/auto/'.length);
    const state=await core.state();
    if(action==='plan'){
     if(state.controllerActive)throw Error('EDIT_AFTER_FLIGHT_CLOSED');
     const mission=await createMission(body.input);
     const stored={...mission.planningRecord,autoMission:{input:body.input,sha256:mission.sha256,kind:mission.kind,estimatedFlightSeconds:mission.estimatedFlightSeconds,items:mission.compiled.items.length}};
     core.store.append('PLAN',stored,body.expectedHead);return send(200,{mission:stored.autoMission,workspace:core.store.view()});
    }
    if(!extraActions.has(action))throw Error('ACTION_ALLOWLIST');
    if(!state.owned||!state.controllerActive||body.session!==state.session||body.boot!==state.boot)throw Error('OWNED_SESSION_BOOT_REQUIRED');
    if(['upload','upload-fly'].includes(action)&&(body.expectedSHA256!==core.store.plan?.autoMission?.sha256||JSON.stringify(body.input)!==JSON.stringify(core.store.plan?.autoMission?.input)))throw Error('EXACT_SAVED_PLAN_REQUIRED');
    if(['auto','auto-flight'].includes(action)&&body.missionSHA256!==core.store.plan?.autoMission?.sha256)throw Error('EXACT_SAVED_PLAN_REQUIRED');
    const disk=await statfs(ROOT,{bigint:true});if(disk.bavail*disk.bsize<20n*1024n**3n+768n*1024n**2n)throw Error('RESOURCE_HEADROOM_LOST');
    const intent=core.store.append('INTENT',{route:'auto/'+action,owner:{run:state.run,session:state.session,boot:state.boot},planSHA256:core.store.plan?.autoMission?.sha256});
    try{
     const result=await backend.post(action,body);
     core.store.append('OUTCOME',{intent:intent.sha256,route:'auto/'+action,status:'BACKEND_RESPONSE',run:state.run});return send(200,result);
    }catch(error){core.store.append('OUTCOME',{intent:intent.sha256,route:'auto/'+action,status:error.message.includes('WRITE_OUTCOME_UNKNOWN')?'WRITE_OUTCOME_UNKNOWN_NO_RETRY':'BACKEND_REJECTED',error:error.message});throw error;}
   }finally{busy=false;}
  }catch(error){if(!res.headersSent)send(409,{error:error.message,noAutomaticRetry:true});else res.end();}
 });
 server.requestTimeout=65000;server.headersTimeout=10000;server.maxConnections=24;
 await new Promise((resolve,reject)=>{server.once('error',reject);server.listen(port,'127.0.0.1',resolve);});
 return server;
}
if(process.argv[1]===fileURLToPath(import.meta.url)){
 const server=await startCockpit();console.log('AUTO_SURVEY01 http://127.0.0.1:'+PORT+'/ pid '+process.pid);
 for(const signal of ['SIGINT','SIGTERM'])process.on(signal,()=>server.close(()=>process.exit(0)));
}
