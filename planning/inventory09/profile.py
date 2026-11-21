"""Read-only real inventory measurements; timing wrappers grant no authority."""
import json,sys,time,threading
from pathlib import Path
from contextlib import ExitStack
from unittest.mock import patch
AREA=Path(__file__).resolve().parent;REPO=AREA.parents[1]
sys.path.insert(0,str(REPO/'planning/source-zip08'))
from sealed_selection import selection,BASE_PATH
with selection(),ExitStack()as stack:
 from aeris_runtime import inventory as im,candidate as cm,metadata_budget as mb
 from aeris_runtime.fence_component import SupervisorFence,observe_lock
 from aeris_runtime.handoff_registry import _asset
 assets,_=_asset();paths=[Path(r['path'])for r in assets['locks']]+[REPO/'evidence/betarc01/m5801/metadata-budget/metadata-ledger.lock',REPO/'evidence/betarc01/release-runtime-source-zip08/lock']
 fence=SupervisorFence.acquire(*paths,expected=[observe_lock(p)for p in paths]);stack.callback(fence.close)
 case=REPO/'evidence/betarc01/m5801';spec=json.loads((REPO/'planning/source-zip08/runtime/emulator-spec.json').read_text())
 inv=im.Inventory(case,REPO/'planning/betarc01',spec['AVD'],case/'avd-baseline.json',artifact_root=BASE_PATH.parent)
 observer=object.__new__(mb.MetadataBudget);observer.root=case/'metadata-budget';observer.evidence=case;observer.local=threading.local()
 stages=[]
 def wrap(fn,kind):
  def call(*args,**kw):
   start=time.monotonic_ns();cpu=time.thread_time_ns();name=str(args[0])if args else '';count=0
   if kind=='walk':
    visitor=args[1]
    def visit(*a):
     nonlocal count
     count+=1;return visitor(*a)
    args=(args[0],visit,*args[2:])
   try:return fn(*args,**kw)
   finally:stages.append({'kind':kind,'path':name,'wallNs':time.monotonic_ns()-start,'threadCPUNs':time.thread_time_ns()-cpu,'entries':count})
  return call
 with patch.object(im,'walk_allocations',wrap(im.walk_allocations,'walk')),patch.object(cm,'walk_allocations',wrap(cm.walk_allocations,'walk')),patch.object(im,'allocated_artifact_union',wrap(im.allocated_artifact_union,'artifact-union')):
  begin=time.monotonic_ns();cpu=time.thread_time_ns();value=inv();full={'wallNs':time.monotonic_ns()-begin,'threadCPUNs':time.thread_time_ns()-cpu,'value':value}
 trials=[]
 for n in range(3):
  start=time.monotonic_ns();deadline=start+2_000_000_000;token=mb._Publication(observer,deadline);observer.local.publication=token
  try:
   with inv.publication_snapshot(token,deadline):v=inv()
   trials.append({'trial':n,'wallNs':time.monotonic_ns()-start,'pass':True,'metadataBytes':v['metadataBytes'],'artifactBytes':v['artifactBytes']})
  except Exception as error:trials.append({'trial':n,'wallNs':time.monotonic_ns()-start,'pass':False,'error':type(error).__name__+':'+str(error)})
  finally:token.active=False;observer.local.publication=None
 result={'scope':'REAL_HOST_FILES_READONLY_NO_ACTORS_NO_LEDGER_ATTACH','capabilityProvenance':'Read-only fixture _Publication on uninitialized observer; no writer or funding authority','instrumentedFull':full,'stages':stages,'uninstrumented2sTrials':trials}
 (AREA/'baseline-profile.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
 print(json.dumps({'fullNs':full['wallNs'],'topWalks':sorted(stages,key=lambda r:r['wallNs'],reverse=True)[:10],'trials':trials},indent=2))
