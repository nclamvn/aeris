/** Actual derived server request handler, fake HTTP streams and memory writer.
 * No listening socket, AP, Android, real media or physical flight is claimed. */
import test from'node:test';import assert from'node:assert/strict';
import fs from'node:fs';import path from'node:path';import{fileURLToPath}from'node:url';
import{createHash}from'node:crypto';import{Readable}from'node:stream';import{EventEmitter}from'node:events';
import{createProductHost}from'./product/server-codec09c.mjs';import{releaseFixture}from'./corpus.mjs';
import{parseKml94}from'../../native/native94/assets/offline94/kml.mjs';
import{createPlan,ENERGY}from'../../pilot/workbench01/core.mjs';
const here=path.dirname(fileURLToPath(import.meta.url)),repo=path.resolve(here,'../..');
const sha=b=>createHash('sha256').update(b).digest('hex');
const canonical=v=>v===null||typeof v!=='object'?JSON.stringify(v):Array.isArray(v)?'['+v.map(canonical).join(',')+']':'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}';
const cases=['polygon-1','polygon-2','polygon-3','corridor-1','corridor-2','corridor-3'];
const pins=Object.fromEntries(cases.map(id=>{const n='planning/betasimrc02/corpus/'+id+'.json';return[n,sha(fs.readFileSync(path.join(repo,n)))];}));
const manifest={format:'MOCK_SOURCE_MANIFEST_NOT_RELEASE',productInputClosure:{pins}};
const digest=sha(canonical(manifest));
async function withManifest(fn){const dir=fs.mkdtempSync(path.join(here,'codex-tmp-rc02-corpus-20261107-')),file=path.join(dir,'candidate.json'),original=[...process.argv];fs.writeFileSync(file,canonical(manifest)+'\n');process.argv.push('--manifest',file);try{return await fn(dir,file);}finally{process.argv.splice(0,process.argv.length,...original);fs.rmSync(dir,{recursive:true,force:true});}}
const descriptor=id=>({candidateSHA256:digest,releaseCorpus:{path:'planning/betasimrc02/corpus/'+id+'.json',sha256:pins['planning/betasimrc02/corpus/'+id+'.json'],kind:id.split('-')[0]},context:{run:'mock-corpus',epoch:'e',boot:'b',operator:'pilot',generation:'g'},profileId:'WORKBENCH_SIM_V1',endpoint:{host:'127.0.0.1',port:5961},fsyncBeforeForward:true,engineeringSelection:{requiredVideoForArm:true},typedParameters:JSON.parse(fs.readFileSync(path.join(repo,'planning/betasim-integrated01/runtime/source/aeris_runtime/assets/workbench-profiles/nominal/typed-profile.json'))).parameters});
function response(){const r=new EventEmitter();r.promise=new Promise(resolve=>r.done=resolve);r.writeHead=(status,headers)=>{r.status=status;};r.end=b=>r.done({status:r.status,body:JSON.parse(Buffer.from(b).toString())});r.destroyed=false;return r;}
async function api(host,route,body){const req=Readable.from([Buffer.from(JSON.stringify(body))]);Object.assign(req,{url:route,method:'POST',headers:{host:'127.0.0.1:8896',origin:'http://127.0.0.1:8896','content-type':'application/json','x-field-csrf':host.csrf}});const res=response();host.server.emit('request',req,res);return res.promise;}
for(const id of cases)test(id+': held fixture reaches actual public server and compiler',()=>withManifest(async(dir)=>{
 const d=descriptor(id),writer={descriptor:{context:{...d.context,profileId:d.profileId}},async write(n,b){return{path:n,bytes:b.length,offset:0,sha256:sha(b),mock:true};},async commit(){return{durable:true,mock:true};}};
 const host=await createProductHost({descriptor:d,writer,productRoot:dir,clock:()=>1000,media:{requiredVideoReadiness:()=>({required:true,ready:true}),state:()=>({}),close:async()=>({})}});
 try{const r=await api(host,'/api/native/sitl-fixture',{kind:d.releaseCorpus.kind});assert.equal(r.status,200,JSON.stringify(r.body));assert.equal(r.body.ok,true);
  const input={...r.body.input,energy:structuredClone(ENERGY)};input.options.datumAcknowledged=true;
  const p=createPlan(parseKml94(input.kml),input);assert.equal(p.operational,false);assert.ok(p.legs.length>0);assert.ok(p.shots.length>0);
  const wrong=await api(host,'/api/native/sitl-fixture',{kind:d.releaseCorpus.kind==='polygon'?'corridor':'polygon'});assert.notEqual(wrong.status,200);
 }finally{await host.close();}
}));
test('all six KML geometries are distinct before release',()=>{const hashes=cases.map(id=>sha(JSON.parse(fs.readFileSync(path.join(here,'corpus',id+'.json'))).input.kml));assert.equal(new Set(hashes).size,6);});
test('wrong source hash and wrong release refuse instead of falling back',()=>withManifest(async(_,file)=>{const d=descriptor('polygon-1');d.releaseCorpus.sha256='0'.repeat(64);assert.throws(()=>releaseFixture(d,'polygon',null,file));d.candidateSHA256='0'.repeat(64);assert.throws(()=>releaseFixture(d,'polygon',null,file));}));
