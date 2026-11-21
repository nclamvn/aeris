"""Actual selected-source H/transport; OS storage and H13 originals are DATA.
No candidate is published, no source/authority callback returns fabricated PASS.
The explicit H13 DATA exercise cold reconstruction only, never actor permission.
"""
from pathlib import Path
from contextlib import contextmanager,ExitStack
from types import SimpleNamespace
from unittest.mock import patch
import hashlib,importlib,json,os,shutil,sys,tempfile
AREA=Path(__file__).resolve().parents[1];ROOT=AREA.parents[2]
sys.dont_write_bytecode=True;sys.path[:0]=[str(AREA/'runtime/source'),str(ROOT)]
P='planning.betasimrc02.runtime-betasim25.'
E=importlib.import_module(P+'entry');H=importlib.import_module(P+'history_phase');L=importlib.import_module(P+'lifecycle');A=importlib.import_module(P+'administrative');D=importlib.import_module(P+'diagnostic_pack');F=importlib.import_module(P+'factored_control');S=importlib.import_module(P+'funding_scope');T=importlib.import_module(P+'typed_diagnostic')
importlib.import_module(P+'reader_contract')
def sha(raw):return hashlib.sha256(raw).hexdigest()
@contextmanager
def world():
 from aeris_runtime.audit_receipt import boundary_contract
 from aeris_runtime.product_inputs import CONTRACT
 with tempfile.TemporaryDirectory(prefix='capture23-',dir=AREA/'qa')as name,ExitStack()as stack:
  root=Path(name);envelope=root/'evidence/betasim-g3-life';envelope.mkdir(parents=True);home=envelope/'runtime-betasim25';terminal=envelope/'runtime-betasim25-terminal.json'
  policy=boundary_contract();receipt=policy['offlineReceiptRef'];dest=root/receipt['path'];dest.parent.mkdir(parents=True);dest.write_bytes((ROOT/receipt['path']).read_bytes())
  import stat
  for relative,record in L.RETAINED_HISTORY.items():
   source=ROOT/'evidence/betasim-g3-life'/relative;target=envelope/relative
   target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(source.read_bytes());target.chmod(record['mode'])
   assert target.stat().st_blocks*512==record['physicalBytes']
  for obj,key,value in((L,'ROOT',root),(L,'ENVELOPE_ROOT',envelope),(L,'EVIDENCE',home),(L,'TERMINAL',terminal),(L,'_ATTEMPT_BINDING',None),(L,'_COHORT_BINDING',None),(L,'_IO_LOCK_STATE',None),(L,'_POISONED',set()),(A,'_CAPTURE_OBSERVATION',None),(A,'_CAPTURE_FAILURE',None),(E,'ROOT',root),(A,'PACK',home/'control.pack10'),(A,'ARENA',home/'raw-arena.bin'),(A,'RAW',{k:home/'raw-arena.bin'for k in('stdout','stderr')})):
   stack.enter_context(patch.object(obj,key,value))
  stack.enter_context(patch.dict(os.environ,{'AERIS_CANDIDATE_SHA256':'a'*64}))
  graph=json.loads(CONTRACT.read_bytes());phase=H.support_contract(graph);assert phase['supported'],phase
  assert phase['fixedAdministrativeAllocationProfile148KiB'],phase
  assert L.physical(envelope)==1164*1024
  initial=D.full_campaign_budget(allocated=L.physical(envelope),cap=L.LIMIT,source_eligibility=phase);assert initial['admitted'],initial
  L.arm_attempt('a'*64);L.initialize_cohort('a'*64)
  journal=A.open_journal();assert set(journal.context['common']['phaseEligibility'])==set(phase)
  yield SimpleNamespace(root=root,home=home,phase=phase,journal=journal,initial=initial)
  L.verify_retained_history()

def publish_intent(w,role):
 from aeris_runtime.integrated_release import roles,PACKAGE_ROOT
 planned=roles()[role]
 args=SimpleNamespace(candidate='a'*64,role=role,through='integrated',inspect_prefix_budget=False,node=shutil.which('node'),image='/OS-DATA/image',storage_anchor='/OS-DATA/anchor',storage_anchor_sha='b'*64,accepted_short='/FIXTURE-DATA/short-original.json',accepted_short_sha='c'*64,old_fault='/FIXTURE-DATA/fault-original.json',old_fault_sha='d'*64,gate_proof=[],approved_source=[])
 admission={**dict.fromkeys(('diskWholeAdmitted','artifactWholeAdmitted','metadataSourceInventoryAdmitted'),True),'actualFreeBytes':40*2**30,'requiredWholeFreeBytes':35*2**30,'currentHostMetadataBytes':0,'futureSharedMetadataBytes':0,'metadataCapBytes':101*2**20,'artifactCurrentBytes':0}
 href,ref=E.supervisor_publish_control(args,planned,contract={'scope':'FIXTURE_DATA_NOT_CLOSED_SOURCE_OR_ACTOR_AUTHORITY'},reader={'scope':'FIXTURE_DATA_NOT_READER_ACCEPTANCE'},preserved={'scope':'FIXTURE_DATA_NOT_HISTORICAL_PROOF'},admission=admission,power={'AC':True,'batteryPercent':100,'scope':'OS_DATA_ONLY'},q={'scope':'FIXTURE_DATA_NOT_REAL_ADMISSION'},source_sha=sha(Path(E.__file__).read_bytes()))
 argv=E.supervisor_build_argv(args,planned,w.root/'evidence/nativejournal17/candidates'/args.candidate,ref)
 start=A.offsets();intent=E.dispatch_intent(argv,role=role,candidate=args.candidate,host_ref=href,authorization_ref=ref,source_sha=sha(Path(E.__file__).read_bytes()),maximum=1200 if planned['kind']=='integrated'else 600,source_eligibility=w.phase,raw_start=start)
 A.open_journal().append('intent',F.canonical(intent),role=role)
 return argv,start

class PipeChild:
 """Real pipe fds; caller supplies only the OS process boundary."""
 def __init__(self,argv,*,out=b'{"status":"OS_DATA_NOT_ACCEPTANCE"}\n',err=b'',code=0,**kw):
  import threading
  self.pid=777123;self.code=code;self.signals=[];self.writers=[]
  for name,body in(('stdout',out),('stderr',err)):
   rd,wr=os.pipe();setattr(self,name,os.fdopen(rd,'rb',buffering=0))
   def write(fd=wr,raw=body):
    try:
     at=0
     while at<len(raw):at+=os.write(fd,raw[at:at+4096])
    except BrokenPipeError:pass
    finally:os.close(fd)
   t=threading.Thread(target=write);t.start();self.writers.append(t)
 def poll(self):return self.code
 def wait(self,timeout=None):return self.code
 def send_signal(self,sig):self.signals.append(sig)
 def join(self):
  for thread in self.writers:thread.join(5);assert not thread.is_alive()

def capture(w,role,*,out=b'{"status":"OS_DATA_NOT_ACCEPTANCE"}\n',err=b'',code=0):
 argv,start=publish_intent(w,role);before=D.full_campaign_budget(allocated=L.physical(L.ENVELOPE_ROOT),cap=L.LIMIT,source_eligibility=w.phase);assert before['admitted'],before
 children=[]
 def spawn(*args,**kwargs):
  child=PipeChild(*args,out=out,err=err,code=code,**kwargs);children.append(child);return child
 try:result=E.supervisor_capture_root(argv,role=role,candidate='a'*64,maximum=1200 if role=='integrated'else 600,raw_start=start,spawn=spawn)
 finally:
  for child in children:child.join()
 return result
