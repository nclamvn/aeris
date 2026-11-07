"""Independent original-byte pre-Activity gate; no Activity/actor ever runs."""
from pathlib import Path
from unittest.mock import patch
import hashlib,json,os,sys
ROOT=Path(__file__).resolve().parents[3];SRC=ROOT/'planning/betasimrc02/g3/runtime/source';os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT);sys.path[:0]=[str(SRC),str(ROOT)]
from aeris_runtime import g3_native as n
from planning.betasimrc02.g3.native.test_native import NativeLoss
QA=Path(__file__).parent;path=SRC/'aeris_runtime/g3_native.py';sha=hashlib.sha256(path.read_bytes()).hexdigest();rows=[]
def run(name,kwargs=None,fence=None,accept=False):
 t=NativeLoss();t.setUp()
 try:
  f=t.f(**(kwargs or{}));o,c=t.owner_case(f)
  if fence:t.fence(f,**fence)
  n.capture_lost_producer(o,c);started=[]
  with patch.object(n,'native_tar',side_effect=AssertionError('HOT_FULL_TAR_FORBIDDEN')),patch.object(n,'_strict',side_effect=AssertionError('HOT_FULL_INDEX_FORBIDDEN')):
   try:q=n.require_lost_capture_boundary(o,c);actual=True;started.append('SIMULATED_NEXT_ACTIVITY_ONLY_AFTER_GATE');error=None
   except (ValueError,KeyError,TypeError,AssertionError)as e:actual=False;error=str(e)
  rows.append({'name':name,'expectedAccepted':accept,'actualAccepted':actual,'pass':actual==accept and(bool(started)==accept),'error':error,'nextActivityMarker':started,'realActivityStarted':False})
 finally:t.doCleanups()
run('exact-empty-native-commit-permits-later-activity',accept=True)
run('used-unknown-blocks-before-activity',{'used':True,'recover':False})
run('pending-unknown-blocks-before-activity',{'pending':True,'recover':False})
run('empty-without-native-prepared-proof-blocks',fence={'preparedSHA256':'0'*64})
run('native-commit-over200ms-blocks',fence={'commitFinishedNs':1212000000,'releasedNs':1213000000})
run('reused-producer-PID-blocks',fence={'oldPIDPresentAfter':1})
report={'format':'aeris-g3-independent-native-preactivity-review','version':1,'provenance':'SYNTHETIC_ORIGINAL_COMMANDS_AND_NATIVE_PROOFS_NO_ANDROID','fullColdVerifiersReplacedForSuccess':False,'hotHeavyCalls':'ASSERT_FORBIDDEN_NOT_EXPECTED_TO_EXECUTE','tests':rows,'count':len(rows),'passed':sum(x['pass']for x in rows),'sourceSHA256':sha,'sourceStable':sha==hashlib.sha256(path.read_bytes()).hexdigest(),'flightAcceptance':False};report['status']='PASS'if all(x['pass']for x in rows)else'FAIL';p=QA/'native-boundary-review.json';p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'status':report['status'],'passed':report['passed'],'count':report['count'],'report':str(p)}))
