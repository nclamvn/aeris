"""Source-shaped21-role storage mock, real append IO and fake OS pipes only."""
from pathlib import Path
import copy,gzip,hashlib,json,os,random,sys,tempfile,threading,unittest
from unittest.mock import patch
from . import run_role as R,administrative as A,diagnostic_pack as P,lifecycle as L
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
STEPS=json.loads((HERE/'runtime/source/aeris_runtime/assets/integrated-release.json').read_bytes())['steps']
ALIASES={'install':'fresh-install','cold-first':'sdk-first','cold-second':'sdk-second','native-journey':'native-gate','archive-native':'unused-maintenance','short-polygon':'polygon','short-corridor':'corridor','app-restart':'native-restart','integrated-600':'integrated','ap-reboot-observation':'ap-observation'}
ORDER=[ALIASES.get(x['id'],x['id'])for x in STEPS]
CONTEXT={'format':'aeris-store10-diagnostic-context','version':1,'candidateSHA256':'a'*64,'profileSHA256':'b'*64,'roles':ORDER}

class FakeOSChild:
 def __init__(self,stdout,stderr=b'',code=0):
  self.pid=os.getpid();self.code=code;self.signals=[];self.done=False;ro,wo=os.pipe();re,we=os.pipe();self.stdout=os.fdopen(ro,'rb',buffering=0);self.stderr=os.fdopen(re,'rb',buffering=0)
  def producer():
   for fd,raw in((wo,stdout),(we,stderr)):
    view=memoryview(raw)
    while view:view=view[os.write(fd,view):]
    os.close(fd)
   self.done=True
  self.thread=threading.Thread(target=producer);self.thread.start()
 def poll(self):return self.code if self.done else None
 def wait(self,timeout=None):self.thread.join(timeout);return self.code
 def send_signal(self,sig):self.signals.append(sig)

class AdminProfile(unittest.TestCase):
 def fixture(self):
  t=tempfile.TemporaryDirectory(prefix='admin-fixture-',dir=HERE);self.addCleanup(t.cleanup);home=Path(t.name)
  def publish(path,raw,*,append=False):
   path.parent.mkdir(parents=True,exist_ok=True)
   with path.open('ab'if append else'xb')as f:f.write(raw);f.flush();os.fsync(f.fileno())
  for target,attr,val in((A,'PACK',home/'control.pack10'),(A,'RAW',{k:home/(k+'.raw')for k in('stdout','stderr')}),(A,'context',lambda:CONTEXT),(L,'write_new',publish)):
   m=patch.object(target,attr,val);m.start();self.addCleanup(m.stop)
  return home
 def sample(self,index):
  value=json.loads(gzip.decompress((ROOT/'evidence/betasim-g3-life/boot08/history-442122615119791/result.bundle.gz').read_bytes()));rng=random.Random(12345+index)
  start=900000000000+index*100000000000;value['result']['runtime']['capture'].update(startedHostNs=start+rng.randrange(10**9),finishedHostNs=start+5000000000+rng.randrange(10**9),classifiedHostNs=start+6000000000+rng.randrange(10**9))
  return P.canonical(value)
 def intent(self,role,index):
  rng=random.Random(index);start=A.offsets();value={'kind':'intent','version':1,'role':role,'candidate':'a'*64,'argvSHA256':rng.randbytes(32).hex(),'argvSourceRef':{'path':str(ROOT/'evidence/betarc01/reports'/('store10-'+role+'-host01.json')),'bytes':5678,'sha256':rng.randbytes(32).hex()},'authorizationRef':{'path':str(ROOT/'evidence/betarc01/reports'/('store10-'+role+'-authorization01.json')),'bytes':654,'sha256':rng.randbytes(32).hex()},'adminSourceSHA256':'c'*64,'maximumSeconds':1200 if role=='integrated'else 600,'captureBoundBytes':131072,'rawStart':start,'startedHostNs':915000000000+index*190000000000}
  A.open_journal().append('intent',P.canonical(value),role=role,encoded_limit=2048);return start
 def normal_output(self,role,index):
  if role in('sdk-first','sdk-second'):
   value={'status':'FRESH_SDK_COLD_CLOSED_NOT_FLIGHT','role':role,'boot':'ffffffff-ffff-ffff-ffff-ffffffffffff'}
  elif role=='native-gate':value={'status':'NATIVE_ONLY_CLOSED_AWAITING_INDEPENDENT_ACCEPTANCE','evidence':str(ROOT/'evidence/betarc01'/STEPS[index]['slot'])}
  elif role.startswith('archive-')or role=='unused-maintenance':
   value={'format':'aeris-fresh-archive-owner-terminal','version':1,'status':'NATIVE_MAINTENANCE_CLOSED_AWAITING_ROOT_REVIEW','candidateSHA256':'a'*64,'primaryFailure':None,'normalCompletedClosureClaimed':False,'maintenanceClosed':True,'originalPrivateBytesConserved':True,'activityStarted':False,'APStarted':False,'flightAcceptance':False,'authorityRestorable':False}
  elif role in('link-loss','ap-reboot','native-restart'):
   value={'format':'aeris-g3-owner-terminal','version':1,'status':'EXPECTED_INTERRUPTION_CLOSED_AWAITING_ROOT_ACCEPTANCE','candidateSHA256':'a'*64,'primaryFailure':None,'expectedInterruption':True,'normalMissionAccepted':False,'normalCompletedClosureClaimed':False,'allActorsClosed':True,'authorityRevoked':True,'authorityRestored':False,'interruptedReviewPreserved':True,'closureRef':{'path':'reports/g3-interruption-closure.json','bytes':65536,'sha256':hashlib.sha256(str(index).encode()).hexdigest()},'flightAcceptance':False}
  elif role=='ap-observation':
   value={'format':'aeris-g3-readonly-owner-terminal','version':1,'status':'READ_ONLY_AP_OBSERVATION_CLOSED_AWAITING_ROOT_ACCEPTANCE','candidateSHA256':'a'*64,'primaryFailure':None,'readOnlyAPObservation':True,'normalMissionAccepted':False,'allActorsClosed':True,'authorityRestored':False,'closureRef':{'path':'reports/g3-readonly-ap-closure.json','bytes':65536,'sha256':hashlib.sha256(str(index).encode()).hexdigest()},'flightAcceptance':False}
  elif role=='fresh-install':
   value={'status':'FRESH_INSTALL_COLD_GENESIS_VERIFIED_NO_ACTIVITY','candidateSHA256':'a'*64,'slot':STEPS[index]['slot'],'kernelBootUUID':'ffffffff-ffff-ffff-ffff-ffffffffffff','activityStarted':False,'authorityRestorable':False,'flightAcceptance':False}
  else:value={'status':'CLOSED_AWAITING_INDEPENDENT_ACCEPTANCE','evidence':str(ROOT/'evidence/betarc01'/STEPS[index]['slot'])}
  return (json.dumps(value)+'\n').encode()
 def test_all21_with_exact_original_history_and_real_capture(self):
  home=self.fixture();sizes=[];rawmax=0
  for index,role in enumerate(ORDER):
   start=self.intent(role,index)
   out=self.normal_output(role,index)
   def spawn(*args,**kwargs):
    A.history_append(role,self.sample(index));return FakeOSChild(out)
   result=R.capture_root(['/source-held-root'],role=role,candidate='a'*64,maximum=1200 if role=='integrated'else 600,raw_start=start,spawn=spawn)
   rows=[x for x in A.open_journal().state['rows']if x['role']==role and x['kind']!='history'];used=sum(x['encodedBytes']for x in rows)+len(out);sizes.append((role,used,P.ADMIN_BOUNDS[role],result['status']))
   self.assertEqual(result['status'],'ROOT_EXIT0_TYPED_OUTPUT_NOT_ACCEPTANCE',sizes)
   self.assertEqual(A.progress(A.open_journal()),ORDER[:index+1])
   physical=A.normal_layout_allocated(A.open_journal());forecast=R.prefix_budget(ORDER,ORDER[-1],allocated=937984+physical,completed=index+1,normal_allocated=physical)
   self.assertTrue(forecast['admitted']);self.assertEqual(forecast['projectedBytes'],1152*1024)
  allocated=sum(p.stat().st_blocks*512 for p in home.iterdir());self.observation={'roleBytes':sizes,'allocatedBytes':allocated,'normalLogicalAdminBytes':sum(x[1]for x in sizes)};self.assertLessEqual(allocated,P.BASE_BOUND+20*1024)
 def test_traceback_does_not_trigger_normal_packing_kill(self):
  self.fixture();start=self.intent(ORDER[0],0);raw=random.Random(9).randbytes(1776);children=[]
  def spawn(*a,**k):child=FakeOSChild(b'',raw,code=1);children.append(child);return child
  result=R.capture_root(['fixture'],role=ORDER[0],candidate='a'*64,maximum=600,raw_start=start,spawn=spawn)
  self.assertEqual(children[0].signals,[]);self.assertEqual(result['rootExit'],1);self.assertTrue(result['runtimeFailureObserved']);self.assertIsNone(result['wrapperFailure']);self.assertEqual(A.RAW['stderr'].read_bytes(),raw)

if __name__=='__main__':unittest.main()
