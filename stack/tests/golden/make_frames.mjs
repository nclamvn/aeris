// Golden MAVLink frames from the live JS codec (host companion path). Deterministic.
import {encode,DEFINITIONS} from '../../runtime/services/mavlink.mjs';
import {writeFileSync} from 'node:fs';
let s=0x2545f491;const rnd=()=>{s^=s<<13;s>>>=0;s^=s>>>17;s^=s<<5;s>>>=0;return s/4294967296;};
const ids=Object.keys(DEFINITIONS).map(Number).sort((a,b)=>a-b);const out=[];
const val=t=>({char:0,uint8_t:Math.floor(rnd()*256),int8_t:Math.floor(rnd()*256)-128,uint16_t:Math.floor(rnd()*65536),int16_t:Math.floor(rnd()*65536)-32768,uint32_t:Math.floor(rnd()*4294967296),int32_t:Math.floor(rnd()*4294967296)-2147483648,uint64_t:Math.floor(rnd()*2**40),int64_t:Math.floor(rnd()*2**40)-2**39,float:Math.fround((rnd()-.5)*1e4),double:(rnd()-.5)*1e6})[t];
for(const id of ids){const d=DEFINITIONS[id];
 for(const version of [1,2]){for(let k=0;k<3;k++){const f={};for(const x of d.fields){if(x.type==='char')f[x.name]=k?'AERIS'.slice(0,Math.min(5,x.array)):'';else f[x.name]=x.array?Array.from({length:x.array},()=>val(x.type)):val(x.type);}
  const seq=(out.length*7)&255;const frame=encode(id,f,{seq,system:255,component:190,version});
  out.push({id,name:d.name,version,seq,min:d.min,max:d.max,crcExtra:d.crc,hex:frame.toString('hex')});}}}
writeFileSync(process.argv[2],JSON.stringify({format:'aeris-golden-mavlink',version:1,generator:'runtime/services/mavlink.mjs',count:out.length,frames:out},null,0)+'\n');
console.log(JSON.stringify({messages:ids.length,frames:out.length}));
