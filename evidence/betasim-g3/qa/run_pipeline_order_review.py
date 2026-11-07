"""Independent phase instrumentation; actual validators execute unchanged."""
from pathlib import Path
from unittest.mock import patch
from contextlib import ExitStack
import hashlib,json,os,sys
ROOT=Path(__file__).resolve().parents[3];SRC=ROOT/'planning/betasimrc02/g3/runtime/source';os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT);sys.path[:0]=[str(SRC),str(ROOT)]
from aeris_runtime import g3_lifecycle as life,g3_native as native,g3_reboot as reboot,product_native09 as dto
from aeris_runtime.foundation import ap_stage09 as stage
from planning.betasimrc02.g3.test_lifecycle import JoinedG3
QA=Path(__file__).parent;paths=[SRC/'aeris_runtime'/n for n in('g3_lifecycle.py','g3_native.py','g3_native_capture.py','g3_reboot.py')];before={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()for p in paths};rows=[]
for kind in('LINK_LOSS','AP_REBOOT','NATIVE_RESTART','AP_OBSERVATION'):
 t=JoinedG3();t.setUp();trace=[]
 try:
  if kind=='AP_OBSERVATION':o,c,obs=t.observer()
  else:o,c,f,q=t.setup(kind)
  with ExitStack()as stack:
   for module,name in((life,'verify_fault_source'),(life,'verify_complete_capture'),(native,'verify_capture'),(dto,'verify_input_tar'),(stage,'verify_stage')):
    original=getattr(module,name)
    def wrap(*args,_original=original,_name=module.__name__+'.'+name,**kw):
     trace.append({'validator':_name,'SDKExit0':bool(o.closed and getattr(o,'guardian_close_result',{}).get('normalSDKAndGuardianExitZero')),'caseClosed':c.get('closed')is True,'liveOwnedChildren':[n for n,ch in c['resources'].children.items()if ch.process.poll()is None]})
     return _original(*args,**kw)
    stack.enter_context(patch.object(module,name,side_effect=wrap))
   pending=reboot.close(o,obs)if kind=='AP_OBSERVATION'else life.complete(o,c,{'status':'PUBLIC_ANDROID_EXPECTED_INTERRUPTION_OBSERVED','manualIntervention':False})
   pre=list(trace)
   o.closed=True;o.guardian_close_result={'normalSDKAndGuardianExitZero':True,'exceptional':False}
   doc=reboot.terminal(o,pending)if kind=='AP_OBSERVATION'else life.terminal(o,pending)
   proof=reboot.verify_terminal(o,doc)if kind=='AP_OBSERVATION'else life.verify_terminal(o,doc)
  passed=not pre and bool(trace)and all(x['SDKExit0']and x['caseClosed']and not x['liveOwnedChildren']for x in trace)and proof['sourceReplayVerified']
  rows.append({'kind':kind,'pass':passed,'fullValidatorsBeforeSDK':pre,'actualValidatorCalls':trace,'normalMissionAccepted':proof['normalMissionAccepted']})
 finally:t.doCleanups()
report={'format':'aeris-g3-independent-pipeline-order-review','version':1,'provenance':'SYNTHETIC_ACTORS_AND_ORIGINAL_FORMAT_FRAMES_NO_ANDROID_OR_SITL','instrumentation':'WRAPPERS_DELEGATE_TO_EACH_ACTUAL_VALIDATOR_WITHOUT_RESULT_SUBSTITUTION','actualEscrowClaim':'NOT_TESTED_HERE_SEPARATE_AUTHORED_REAL_METADATA_SUITE','tests':rows,'count':len(rows),'passed':sum(x['pass']for x in rows),'sourceBefore':before,'sourceAfter':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()for p in paths},'flightAcceptance':False};report['status']='PASS'if all(x['pass']for x in rows)and report['sourceBefore']==report['sourceAfter']else'FAIL';p=QA/'pipeline-order-review.json';p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'status':report['status'],'passed':report['passed'],'count':report['count'],'report':str(p)}))
