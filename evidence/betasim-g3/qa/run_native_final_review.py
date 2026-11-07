"""Independent final-phase cold native replay; no Android IO or verifier patches."""
from pathlib import Path
import copy,hashlib,json,os,sys
ROOT=Path(__file__).resolve().parents[3];SRC=ROOT/'planning/betasimrc02/g3/runtime/source'
os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT);sys.path[:0]=[str(SRC),str(ROOT)]
from aeris_runtime import g3_lifecycle as life,g3_native as native
from planning.betasimrc02.g3.test_lifecycle import JoinedG3
QA=Path(__file__).parent;paths=[SRC/'aeris_runtime/g3_native.py',SRC/'aeris_runtime/g3_lifecycle.py'];hashes={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()for p in paths};rows=[]
def run(name,mutation=None,accept=False,used=False):
 t=JoinedG3();t.setUp()
 try:
  o,c,f,q=t.setup('NATIVE_RESTART',recover=not used,used=used)
  closure=life.complete(o,c,{'status':'PUBLIC_ANDROID_EXPECTED_INTERRUPTION_OBSERVED','manualIntervention':False})
  o.closed=True;o.guardian_close_result={'normalSDKAndGuardianExitZero':True,'exceptional':False}
  life.terminal(o,closure)
  proof=copy.deepcopy(c['g3NativeProof'])
  if mutation:mutation(proof,c,f)
  before=copy.deepcopy(c['g3NativeProof']);commands=[]
  def forbid(*a,**k):commands.append(a);raise AssertionError('COLD_VERIFIER_DISPATCHED_IO')
  c['device'].command=c['device'].export17=c['device']._cold_absence=forbid
  try:result=native.verify_finished_capture(o,c,proof);actual=True;error=None
  except (ValueError,KeyError,TypeError,AssertionError)as e:actual=False;error=str(e)
  rows.append({'name':name,'expectedAccepted':accept,'actualAccepted':actual,'pass':actual==accept and not commands and c['g3NativeProof']==before,'error':error,'dispatchedCommands':len(commands),'proofUnchanged':c['g3NativeProof']==before})
 finally:t.doCleanups()
run('valid-unused-two-phase',accept=True)
run('phase1-cannot-stand-for-final',lambda p,c,f:p.update(completeG3NativeClosure=False))
run('forged-new-process-epoch',lambda p,c,f:p.update(currentProcessEpoch='0'*32))
run('old-observation-cannot-be-current',lambda p,c,f:p.update(currentNativeObservationRef=f.capture['oldObservationRef']))
run('counter-refund-rejected',lambda p,c,f:p['counters'].update(committedGenerations=1))
run('hash-only-current-tar-substitution',lambda p,c,f:p['nativeTARRef'].update(sha256='f'*64))
report={'format':'aeris-g3-independent-final-native-review','version':1,'provenance':'SYNTHETIC_ORIGINAL_FORMAT_NO_ANDROID_ACTORS','verifierPatched':False,'tests':rows,'count':len(rows),'passed':sum(x['pass']for x in rows),'sourceBefore':hashes,'sourceAfter':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()for p in paths},'flightAcceptance':False};report['status']='PASS'if all(x['pass']for x in rows)and report['sourceBefore']==report['sourceAfter']else'FAIL';p=QA/('native-final-review%02d.json'%(len(list(QA.glob('native-final-review*.json')))+1));p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'status':report['status'],'passed':report['passed'],'count':report['count'],'report':str(p)}))
