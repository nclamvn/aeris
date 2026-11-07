"""Deterministically stage only native/product deltas, never a project copy."""
from pathlib import Path
import hashlib,importlib.util,json,os

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
PREIMAGES={
 'planning/betarc01/product/main-session-codec09c.mjs':'7fa974ec55e57c1b9bcb4d20ec72e731d0de4c73345acee538ff4c0fe881ed1c',
 'planning/betarc01/product/server-codec09c.mjs':'49572bb14b4c9f76cafd43e20ddae891f71ae95a1ae0dc055001df64d95847d1',
 'planning/betarc01/active/companion.mjs':'18f1311c21242bdebf95d00b90bc905ca22281a9b79808e6de7f60cc520cbcfc',
}
def sha(raw):return hashlib.sha256(raw).hexdigest()
def patch(text,old,new):
 if text.count(old)!=1:raise ValueError('STAGE_EXACT_ANCHOR:'+old[:70])
 return text.replace(old,new,1)
def module(file):
 spec=importlib.util.spec_from_file_location('beta_stage_'+file.stem.replace('-','_'),file)
 value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value

OBSERVATION=""" const terminalObservation=()=>{
 if(!active)return null;
 const link=active.link,completion=link.completion(),prefix=link.rxPrefix();
 return{identity:terminalIdentity(),completion,
  samples:Object.fromEntries([0,33,245].map(id=>[String(id),link.samples[id]?.at])),
  rxProof:{durable:link.lastRxProof?.ref?.durable===true,sha256:prefix.receivedPrefixSHA256,
    reference:link.lastRxProof?.ref??null,validatedThroughBytes:prefix.validatedThroughBytes},
  busy:!!(busy||revoking||opening),fault:!!(link.failure||pilotLost||revocation||flightError()),
  manualObligation:!!(control?.releaseResponsibility||control?.authority||control?.pendingConsent||control?.entryPending),
  authorityUncertain:!!releaseReconciliation};
 };
"""
TERMINAL="new ManagedTerminal({clock,observeCurrent:terminalObservation,close:()=>end('NOMINAL_COMPLETE',true),record:async event=>{record('PRODUCT_MANAGED_TERMINAL_INTENT',event);await journal.flush();}})"
TICK="if(active&&!busy&&!revoking&&!opening&&terminal.snapshot().phase==='OBSERVING')await terminal.observe(terminalObservation());"
def staged_files():
 files={};pins={}
 for p,h in PREIMAGES.items():
  raw=(ROOT/p).read_bytes()
  if sha(raw)!=h:raise ValueError('STAGE_PREIMAGE_DRIFT:'+p)
  files[Path(p).name]=raw.decode();pins[p]=h
 text=files['main-session-codec09c.mjs']
 text="import {ManagedTerminal} from '../terminal.mjs';\n"+text
 anchor=' const positions=[];'
 text=patch(text,anchor," const terminalIdentity=()=>({run:active.run,session:active.link.sessionId,boot:active.link.boot,missionSHA256:selected.model.sha256});\n"+OBSERVATION+' let terminal='+TERMINAL+';\n'+anchor)
 text=patch(text,'selected=m;authority=null;return state();',"selected=m;authority=null;terminal="+TERMINAL+";return state();")
 text=patch(text,"controlForHome();}}\n  else if(action==='home-refresh')","controlForHome();terminal.arm(terminalIdentity());}}\n  else if(action==='home-refresh')")
 text=patch(text,"if(action==='auto'){result=await active.link.auto(","if(action==='auto'){terminal.checkAuto(terminalIdentity());result=await active.link.auto(")
 text=patch(text,'return{lifecycleDiagnostics12:', 'return{managedTerminal:terminal.snapshot(),lifecycleDiagnostics12:')
 # Do not retain a rejected cleanup promise when the async body throws before
 # its first await (e.g. an already-failed journal). That would recurse forever.
 text=patch(text,'  revoking=(async()=>{try{', '  const revokeTask=(async()=>{try{')
 text=patch(text,'}finally{revoking=null;}})();return revoking;', '}finally{/* owner clears the published task below */}})();revoking=revokeTask;try{return await revokeTask;}finally{if(revoking===revokeTask)revoking=null;}')
 anchor="else if(!pilotLost&&!revocation)await control?.tick();}payload.observe();"
 text=patch(text,anchor,"else if(!pilotLost&&!revocation)await control?.tick();}"+TICK+"payload.observe();")
 out={'product/main-session-codec09c.mjs':text.encode(),
      'product/server-codec09c.mjs':files['server-codec09c.mjs'].encode()}
 companion=files['companion.mjs'].replace("from'../command_h10/command-result-h10.mjs'","from'../../betarc01/command_h10/command-result-h10.mjs'")
 out['runtime/companion.mjs']=companion.encode()
 verify=module(ROOT/'planning/betarc01/fresh-registry17/verify.py')
 originals=verify.checked_originals();pins.update(originals)
 for p,h in originals.items():
  if p.endswith('.java'):out['native/src/vn/rtr/aeris/mission/'+Path(p).name]=(ROOT/p).read_bytes()
 registry=module(ROOT/'planning/betarc01/fresh-registry17/stage-registry17.py')
 out['native/src/vn/rtr/aeris/mission/JournalRegistry17.java']=registry.materialize()
 receiver=ROOT/'planning/betarc01/fresh-registry17/FreshRegistryReceiver17.java'
 out['native/src/vn/rtr/aeris/mission/FreshRegistryReceiver17.java']=receiver.read_bytes();pins[str(receiver.relative_to(ROOT))]=sha(receiver.read_bytes())
 out['native/AndroidManifest.xml']=verify.manifest_with_receiver((ROOT/'native/nativejournal17/AndroidManifest.xml').read_bytes())
 for p in (ROOT/'native/nativejournal17/protocols').iterdir():
  if p.is_file():out['native/protocols/'+p.name]=p.read_bytes();pins[str(p.relative_to(ROOT))]=sha(p.read_bytes())
 return out,pins

def main():
 import sys,argparse
 parser=argparse.ArgumentParser();parser.add_argument('--advance-from',choices=['stage01','stage02','stage03']);args=parser.parse_args()
 sys.path.insert(0,str(ROOT/'planning/betarc01/fresh-registry17'))
 files,pins=staged_files();report={'format':'aeris-betaandroid01-stage','version':1,'originalSourcePins':pins,'stagedPins':{},'actorsStarted':False,'production':False}
 prior=json.loads((ROOT/('evidence/betaandroid01/'+args.advance_from+'.json')).read_text())if args.advance_from else None
 for name,raw in files.items():
  p=HERE/name;p.parent.mkdir(parents=True,exist_ok=True)
  if p.exists():
   if p.is_symlink():raise ValueError('STAGED_SYMLINK:'+name)
   if p.read_bytes()!=raw:
    if not prior or sha(p.read_bytes())!=prior['stagedPins'].get(str(p.relative_to(ROOT))):raise ValueError('STAGED_EXISTING_DRIFT:'+name)
    p.write_bytes(raw)
  else:
   with p.open('xb')as f:f.write(raw);f.flush();os.fsync(f.fileno())
  report['stagedPins'][str(p.relative_to(ROOT))]=sha(raw)
 version='stage04'if args.advance_from=='stage03'else'stage03'if args.advance_from=='stage02'else'stage02'if args.advance_from else'stage01'
 target=ROOT/('evidence/betaandroid01/'+version+'.json')
 raw=(json.dumps(report,sort_keys=True,indent=2)+'\n').encode()
 if target.exists():
  if target.read_bytes()!=raw:raise ValueError('STAGE_RECEIPT_DRIFT')
 else:target.open('xb').write(raw)
 print(json.dumps({'stagedFiles':len(files),'stagedBytes':sum(map(len,files.values())),'receipt':str(target.relative_to(ROOT))}))
if __name__=='__main__':main()
