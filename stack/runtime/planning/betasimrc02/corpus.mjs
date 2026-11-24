/** Held corpus through the existing public fixture API, not direct flight IO. */
import fs from 'node:fs';import path from 'node:path';import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
import {bounded} from '../betarc01/continuation_h13/release-plan-h13.mjs';
import {sitlFixture} from '../../pilot/workbench02/sitl-contract.mjs';
const repo=fileURLToPath(new URL('../..',import.meta.url));
const sha=b=>createHash('sha256').update(b).digest('hex');
const canonical=v=>v===null||typeof v!=='object'?JSON.stringify(v):Array.isArray(v)?'['+v.map(canonical).join(',')+']':'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}';
const need=(ok,name)=>{if(!ok)throw Error('RC02_CORPUS_'+name);};
export function releaseFixture(descriptor,kind,fallback=sitlFixture,manifestFile=null){
 const selected=descriptor?.releaseCorpus;
 if(!selected)return fallback(kind);
 need(/^(polygon|corridor)$/.test(kind)&&selected.kind===kind&&/^planning\/betasimrc02\/corpus\/(polygon|corridor)-[123]\.json$/.test(selected.path),'ROLE_KIND_AND_SOURCE');
 const at=process.argv.indexOf('--manifest');
 const file=manifestFile??(at>=0?process.argv[at+1]:null);need(typeof file==='string','SELECTED_MANIFEST_REQUIRED');
 const manifest=JSON.parse(bounded(file,2**20));need(sha(canonical(manifest))===descriptor.candidateSHA256,'CANDIDATE_SHA');
 const bytes=bounded(path.join(repo,selected.path),16384),expected=manifest.productInputClosure?.pins?.[selected.path];
 need(/^[a-f0-9]{64}$/.test(expected??'')&&expected===selected.sha256&&sha(bytes)===expected,'HELD_CORPUS_BYTES');
 const v=JSON.parse(bytes);need(v.format==='aeris-source-held-sitl-corpus'&&v.version===1&&v.kind===kind&&v.input?.camera?.provenance==='SYNTHETIC_FIXTURE','EXPLICIT_SYNTHETIC_INPUT');
 return structuredClone(v.input);
}
if(process.argv[1]&&path.resolve(process.argv[1])===fileURLToPath(import.meta.url)&&process.argv[2]==='--generate'){
 const dir=path.join(repo,'planning/betasimrc02/corpus');fs.mkdirSync(dir,{recursive:true});
 for(const kind of ['polygon','corridor'])for(let n=1;n<=3;n++){
  const input=sitlFixture(kind),scale=[1,0.85,1.15][n-1],lon=input.home.lon,lat=input.home.lat;
  input.kml=input.kml.replace(/<coordinates>([^<]+)<\/coordinates>/g,(_,coords)=>'<coordinates>'+coords.trim().split(/\s+/).map(s=>{const[x,y,z]=s.split(',').map(Number);return[(lon+(x-lon)*scale).toFixed(12),(lat+(y-lat)*scale).toFixed(12),z].join(',');}).join(' ')+'</coordinates>');
  input.options.altitudeAglM=[20,22,18][n-1];input.options.headingDeg=[0,30,90][n-1];
  const v={format:'aeris-source-held-sitl-corpus',version:1,id:kind+'-'+n,kind,sourceProvenance:'SYNTHETIC_SITL_NOT_HERA_CALIBRATION',input};
  fs.writeFileSync(path.join(dir,v.id+'.json'),JSON.stringify(v,null,2)+'\n',{flag:'wx'});
 }
 console.log(JSON.stringify({corpusFiles:6,actorsStarted:false}));
}
