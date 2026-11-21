/** Selected Node ESM boundary: one manifest alias map, same held final paths as
 * Python discover(). No unheld fallback, preloads, third-party or network code. */
import{registerHooks}from'node:module';import fs from'node:fs';import path from'node:path';import{fileURLToPath,pathToFileURL}from'node:url';import{createHash}from'node:crypto';
export const canonical=v=>v===null||typeof v!=='object'?JSON.stringify(v):Array.isArray(v)?'['+v.map(canonical).join(',')+']':'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}';
const hash=b=>createHash('sha256').update(b).digest('hex'),fail=n=>{throw Error('PRODUCT_LOADER_H9_'+n);},own=(o,k)=>Object.hasOwn(o,k),record=v=>v!==null&&typeof v==='object'&&!Array.isArray(v);
export function createBoundary(manifest,repo){
 repo=path.resolve(repo);const pins=manifest.productSourceSHA256,closure=manifest.productInputClosure;
 if(!record(pins)||Object.keys(pins).length<3||Object.keys(pins).length>1024||!record(closure)||closure.format!=='aeris-betasim-product-readonly-closure'||closure.version!==1||canonical(closure.pins)!==canonical(pins)||!record(closure.aliases)||closure.dynamicDataModulesAllowed!==false)fail('SOURCE_CLOSURE');
 const aliases=closure.aliases,modules=closure.moduleInputs;
 if(!Array.isArray(modules)||modules.length>1024||new Set(modules).size!==modules.length||Object.keys(aliases).length>32)fail('FINITE_MODULE_ALIAS_SET');
 function relative(n){if(typeof n!=='string'||!n||Buffer.byteLength(n)>512||n.includes('\\')||n.includes('\0')||n.includes('?')||n.includes('#')||path.posix.normalize(n)!==n||n.split('/').some(x=>!x||x==='.'||x==='..')||path.isAbsolute(n)||!n.endsWith('.mjs')&&!n.endsWith('.js'))fail('CANONICAL_MODULE_PATH');return n;}
 function local(filename){filename=path.resolve(filename);const rel=path.relative(repo,filename);relative(rel);if(filename!==path.join(repo,rel))fail('OUTSIDE_REPOSITORY');return rel;}
 function verifyFile(filename){const rel=local(filename);if(!own(pins,rel)||typeof pins[rel]!=='string'||!/^[a-f0-9]{64}$/.test(pins[rel]))fail('MODULE_OUTSIDE_HELD_GRAPH:'+rel);let current=filename;while(current!==path.dirname(current)){if(fs.lstatSync(current).isSymbolicLink())fail('MODULE_SYMLINK');current=path.dirname(current);}const st=fs.statSync(filename);if(!st.isFile()||st.size>2**20)fail('MODULE_FILE_BOUND');const bytes=fs.readFileSync(filename);if(hash(bytes)!==pins[rel])fail('MODULE_SOURCE_DRIFT:'+rel);return bytes;}
 for(const[k,v]of Object.entries(aliases)){relative(k);relative(v);if(k===v||own(aliases,v)||own(pins,k)||!own(pins,v))fail('ALIAS_UNHELD_CHAIN_OR_OLD_FALLBACK');verifyFile(path.join(repo,v));}
 function resolveSpecifier(specifier,parentURL){
  if(typeof specifier!=='string')fail('SPECIFIER_TYPE');if(specifier.startsWith('node:'))return specifier;
  let url;if(specifier.startsWith('file:'))url=new URL(specifier);else if(path.isAbsolute(specifier))url=pathToFileURL(specifier);else if(specifier.startsWith('./')||specifier.startsWith('../')){if(typeof parentURL!=='string'||!parentURL.startsWith('file:'))fail('RELATIVE_PARENT');url=new URL(specifier,parentURL);}else fail('DYNAMIC_OR_BARE_SPECIFIER');
  if(url.protocol!=='file:'||url.search||url.hash||url.host)fail('LOCAL_FILE_URL_ONLY');const original=fileURLToPath(url),rel=local(original),selected=own(aliases,rel)?aliases[rel]:rel,filename=path.join(repo,selected);verifyFile(filename);return pathToFileURL(filename).href;
 }
 return Object.freeze({resolveSpecifier,verifyFile,aliases:Object.freeze({...aliases}),pins:Object.freeze({...pins}),repo});
}
const arg=n=>{const indices=process.argv.flatMap((v,i)=>v===n?[i]:[]);if(indices.length!==1||indices[0]+1>=process.argv.length)fail('ARG:'+n);return process.argv[indices[0]+1];};
if((process.env.NODE_OPTIONS??'').trim()||(process.env.NODE_PATH??'').trim())fail('UNCONTROLLED_NODE_ENV');
const graphAsset = 'source/aeris_runtime/assets/product-input-closure.json';
const baseCandidate = 'evidence/nativejournal17/candidates/bf9139b37d36a773cf4403f6f392b4035a5554a37a615e541d354042629ea9f3/';
const baseGraphPath = baseCandidate + graphAsset;
const baseGraphSHA = '1251c64456698e81f8a5d80df9e404ca83d28fa075362acbf48e174f81ed6d3e';
const baseManifestSHA = '4fb12300a2b7a8da9ad196d95142cbba307e5cf5e62fe6b938d926c89562521c';
const shaPattern = /^[a-f0-9]{64}$/;

function readOriginal(filename, maximum, expected) {
 for (let part=filename; part!==path.dirname(part); part=path.dirname(part)) {
  if (fs.lstatSync(part).isSymbolicLink()) fail('ORIGINAL_SYMLINK');
 }
 const fd = fs.openSync(filename, fs.constants.O_RDONLY | fs.constants.O_NOFOLLOW | fs.constants.O_NONBLOCK);
 try {
  const stat = fs.fstatSync(fd);
  if (!stat.isFile() || stat.size > maximum || (stat.mode & 0o222) !== 0) fail('ORIGINAL_READONLY_BOUND');
  const buf = Buffer.alloc(stat.size + 1);
  const count = fs.readSync(fd, buf, 0, buf.length, 0);
  const bytes = buf.subarray(0, count);
  if (count !== stat.size || (expected !== undefined && (!shaPattern.test(expected) || hash(bytes) !== expected))) fail('ORIGINAL_SHA');
  return bytes;
 } finally {
  fs.closeSync(fd);
 }
}

function expandManifest(wire, manifestFile, repo) {
 if (wire.label !== 'betasim25-repair02') fail('R2_LABEL');
 if (own(wire,'productInputClosure') || own(wire,'productSourceSHA256') || own(wire,'sourceSHA256')) fail('R2_DUPLICATE_GRAPH');
 const baseManifest = JSON.parse(readOriginal(path.join(repo,baseCandidate,'candidate.json'),256*1024,baseManifestSHA));
 const {set,remove} = wire.sourcePinsDelta;
 const sourceSHA256 = {...Object.fromEntries(Object.entries(baseManifest.sourceSHA256).filter(([name])=>!remove.includes(name))),...set};
 if (hash(canonical(sourceSHA256))!==wire.compactSourceSHA256) fail('R2_SOURCE_PINS_SHA');
 const graphAssetSHA = sourceSHA256[graphAsset.slice('source/'.length)];
 if (!shaPattern.test(graphAssetSHA ?? '')) fail('R2_GRAPH_SOURCE_PIN');
 const raw = readOriginal(path.join(path.dirname(manifestFile),graphAsset),128*1024,graphAssetSHA);
 const delta = JSON.parse(raw);
 if (raw.toString() !== canonical(delta)+'\n' || delta.format !== 'aeris-r2-product-input-delta' || delta.version !== 1) fail('R2_GRAPH_DELTA');
 const base = readOriginal(path.join(repo,baseGraphPath),128*1024,baseGraphSHA);
 const graph = JSON.parse(base.toString().replaceAll('runtime-betasim25-repair01','runtime-betasim25-repair02'));
 for (const key of ['entrypoints','readInputs','moduleInputs']) {
  const {add,remove} = delta.lists[key];
  graph[key] = [...new Set([...graph[key].filter(name=>!remove.includes(name)),...add])].sort();
 }
 for (const key of ['pins','aliases']) {
  const patch = delta.maps[key];
  graph[key] = {...Object.fromEntries(Object.entries(graph[key]).filter(([name])=>!patch.remove.includes(name))),...patch.set};
 }
 const logical = canonical(graph);
 if (Buffer.byteLength(logical)>128*1024 || hash(logical)!==delta.logicalSHA256 || hash(logical)!==wire.compactProductInputClosureSHA256 || hash(canonical(graph.pins))!==wire.compactProductSourceSHA256) fail('R2_GRAPH_SHA');
 if (graph.pins[baseGraphPath] !== baseGraphSHA || graph.pins[baseCandidate+'candidate.json']!==baseManifestSHA) fail('R2_BASE_GRAPH_PIN');
 const {compactProductInputClosureSHA256,compactProductSourceSHA256,compactSourceSHA256,sourcePinsDelta,...fields} = wire;
 return {...fields,sourceSHA256,productInputClosure:graph,productSourceSHA256:graph.pins};
}

const manifestFile=path.resolve(arg('--manifest')),expected=arg('--candidate-sha');
const repo=path.resolve(fileURLToPath(new URL('../../../..',import.meta.url)));
const raw=readOriginal(manifestFile,256*1024),wire=JSON.parse(raw);
if(!shaPattern.test(expected)||raw.toString()!==canonical(wire)+'\n'||wire.native?.productKind!=='BETASIM_INTEGRATED'||wire.simulationOnly!==true)fail('MANIFEST');
const manifest=expandManifest(wire,manifestFile,repo);
if(hash(canonical(manifest))!==expected)fail('R2_LOGICAL_MANIFEST_SHA');
export const selectedBoundary=createBoundary(manifest,repo);selectedBoundary.verifyFile(fileURLToPath(import.meta.url));
registerHooks({resolve(specifier,context,nextResolve){if(specifier.startsWith('node:'))return nextResolve(specifier,context);return{url:selectedBoundary.resolveSpecifier(specifier,context.parentURL),shortCircuit:true};},load(url,context,nextLoad){if(url.startsWith('node:'))return nextLoad(url,context);const selected=selectedBoundary.resolveSpecifier(url);if(selected!==url)fail('LOAD_BYPASSED_RESOLVE');selectedBoundary.verifyFile(fileURLToPath(url));return nextLoad(url,context);}});
