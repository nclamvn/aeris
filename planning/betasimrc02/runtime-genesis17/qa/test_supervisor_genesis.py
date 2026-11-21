"""Actual main/continuation from ABSENT cohort; no actor/candidate qualification.

The sole handoff seam skips candidate publication, not validators: DATA are
derived by checked_context's genuine source/readers/resource checks. The original
supervisor function is restored before production source attestation runs.
Only publication locations, power observation and child OS pipes are fixtures.
"""
from pathlib import Path
import ast,hashlib,importlib,json,os,subprocess,sys,unittest
HERE=Path(__file__).resolve().parent;AREA=HERE.parent;ROOT=AREA.parents[2]

def worker():
 from contextlib import ExitStack,contextmanager
 from types import SimpleNamespace
 from unittest.mock import patch
 import base64,tempfile
 sys.path[:0]=[str(AREA/'runtime/source'),str(ROOT)]
 C=importlib.import_module('planning.betasimrc02.runtime-genesis17.qa.proposed_context')
 E,L=C.E,C.L
 A=importlib.import_module('planning.betasimrc02.runtime-genesis17.administrative')
 D=importlib.import_module('planning.betasimrc02.runtime-genesis17.diagnostic_pack')
 ctx=C.checked_context();assert ctx['fixtureProvenance']['candidatePublished']is False
 assert all(ctx['admission'][k]is True for k in('diskWholeAdmitted','artifactWholeAdmitted','metadataSourceInventoryAdmitted')),ctx['admission']
 assert ctx['source_eligibility']['supported']is True,ctx['source_eligibility']
 assert ctx['q']['admitted']is True,ctx['q']
 ctx['power']={'AC':True,'batteryPercent':100,'fixtureOnly':'SIMULATED_POWER_OS_OBSERVATION_NOT_REAL_HOST'}
 summaries=[]
 @contextmanager
 def fixture():
  with tempfile.TemporaryDirectory(prefix='supervisor-absent-',dir=HERE)as name,ExitStack()as stack:
   root=Path(name);envelope=root/'evidence/betasim-g3-life';envelope.mkdir(parents=True);home=envelope/'runtime-genesis17'
   (envelope/'retained.bin').write_bytes(b'P'*1024000)
   changes=((E,'ROOT',root),(E,'supervisor_HERE',home),(E,'_ATTEMPT_READY',None),(E,'_TERMINAL_HANDLED',False),(L,'ROOT',root),(L,'ENVELOPE_ROOT',envelope),(L,'EVIDENCE',home),(L,'TERMINAL',envelope/'runtime-genesis17-terminal.json'),(L,'_COHORT_BINDING',None),(L,'_ATTEMPT_BINDING',None),(L,'_POISONED',set()),(A,'PACK',home/'control.pack10'),(A,'RAW',{key:home/('root-'+key+'.raw10')for key in('stdout','stderr')}))
   for obj,key,value in changes:stack.enter_context(patch.object(obj,key,value))
   stack.enter_context(patch.dict(os.environ,{'AERIS_CANDIDATE_SHA256':ctx['args'].candidate}))
   assert not home.exists();assert L.physical(envelope)==1024000
   yield root,home
 def handoff(root):
  # This seam is explicit, not a source/admission PASS callback. Restore the
  # source-declared function before any actual continuation attestation.
  original=E.supervisor_main
  def data_handoff():
   E.supervisor_main=original
   data={k:ctx[k]for k in('contract','reader','preserved','admission','power','q','source_eligibility')}
   return E.supervisor_publish_continuation(ctx['args'],ctx['planned'],root/'evidence/nativejournal17/candidates'/ctx['args'].candidate,**data)
  return patch.object(E,'supervisor_main',side_effect=data_handoff)
 for code in(0,7):
  with fixture()as(root,home):
   observed=[];real_sync=os.fsync
   def sync(fd):
    if home.exists()and os.fstat(fd).st_ino==home.stat().st_ino:observed.append('genesis-fsync')
    elif os.fstat(fd).st_ino==L.ENVELOPE_ROOT.stat().st_ino:observed.append('parent-fsync')
    return real_sync(fd)
   class Child:
    def __init__(self,argv,**kw):
     assert home.is_dir()and L._COHORT_BINDING is not None
     reports=root/'evidence/betarc01/reports'
     for kind in('host','authorization'):assert (reports/('runtimegenesis17-fresh-install-'+kind+'01.json')).is_file()
     journal=A.open_journal();assert [r['kind']for r in journal.state['rows']]==['context','intent']
     assert observed[:2]==['genesis-fsync','parent-fsync'],observed
     self.pid=901701;self.code=code;self.signals=[];observed.append('child-os-seam')
     streams={}
     for key,raw in(('stdout',b'{"status":"MOCK_OS_CHILD_TYPED_NOT_ACCEPTANCE"}\n'),('stderr',b'MOCK_OS_CHILD_EXIT7\n'if code else b'')):
      rd,wr=os.pipe();os.write(wr,raw);os.close(wr);streams[key]=os.fdopen(rd,'rb',buffering=0)
     self.stdout,self.stderr=streams['stdout'],streams['stderr']
    def poll(self):return self.code
    def wait(self,timeout=None):return self.code
    def send_signal(self,sig):self.signals.append(sig);raise AssertionError('SPURIOUS_SIGNAL_FOR_EXITED_CHILD')
   sys.argv=[str(Path(E.__file__)),'--mode','supervise']
   with handoff(root),patch.object(E.subprocess,'Popen',side_effect=Child),patch.object(L.os,'fsync',side_effect=sync):result=E.main()
   assert result==(0 if code==0 else 1),result
   journal=A.open_journal();rows=journal.state['rows'];captured=json.loads(rows[-1]['raw']);assert captured['rootExit']==code;assert captured['originalCaptureComplete']is True
   if code:
    terminal=json.loads(L.TERMINAL.read_bytes());assert terminal['originalCaptureResult']['rootExit']==7
    for key,ref in captured['raw'].items():
     path=A.RAW[key];raw=path.read_bytes()if path.exists()else b'';assert hashlib.sha256(raw[ref['offset']:ref['offset']+ref['bytes']]).hexdigest()==ref['sha256']
    assert L._ATTEMPT_BINDING[-1]=='CONSUMED'
    try:A.final_failure_once(ValueError('NO_SECOND_FINAL'))
    except ValueError:pass
    else:raise AssertionError('SECOND_FINAL_ALLOWED')
   else:assert not L.TERMINAL.exists();assert L.physical(home)<=8192
   assert not(root/'evidence/betarc01'/ctx['planned']['slot']).exists()
   summaries.append({'mode':'actual-main-continuation-child-'+str(code),'genesisBeforeHostAuthIntentAndOS':True,'terminalPresent':L.TERMINAL.exists(),'actorStarted':False,'candidateQualified':False})
 # A qualified genesis fsync fault reaches the real main failure handler, before
 # host/auth/intent/child, and can persist the independent fixed parent terminal.
 with fixture()as(root,home):
  primary=OSError('INJECTED_GENESIS_CHILD_FSYNC');real=os.fsync;spawns=[]
  def fault(fd):
   if home.exists()and os.fstat(fd).st_ino==home.stat().st_ino:raise primary
   return real(fd)
  def no_child(*a,**kw):spawns.append(True);raise AssertionError('CHILD_BEFORE_DURABLE_GENESIS')
  sys.argv=[str(Path(E.__file__)),'--mode','supervise']
  with handoff(root),patch.object(L.os,'fsync',side_effect=fault),patch.object(E.subprocess,'Popen',side_effect=no_child):result=E.main()
  assert result==1;assert not spawns;assert not(root/'evidence/betarc01/reports').exists();assert not A.PACK.exists()
  terminal=json.loads(L.TERMINAL.read_bytes());assert base64.b64decode(terminal['failure']['prefixBase64'])==b'INJECTED_GENESIS_CHILD_FSYNC';assert all(v['status']=='NOT_OBSERVED_NO_FILE'for v in terminal['rawOriginals'].values()),terminal
  summaries.append({'mode':'actual-main-qualified-genesis-fsync-fault','terminalPresent':True,'hostAuthIntentChildAbsent':True})
 # Actual screening entry, no handoff: out-of-scope and genuine wrong-selected
 # candidate-origin refusals never initialize or consume the terminal.
 for mode in('unfunded','wrong-source'):
  with fixture()as(root,home):
   tail=['--role','sdk-first']if mode=='unfunded'else['--role','fresh-install','--candidate','d6e30e16af351450cd94f1d2dd19e1eef138ae78fa937b13cc60248f5dbed0b1']
   sys.argv=[str(Path(E.__file__)),'--mode','supervise',*tail];result=E.main()
   assert result in(1,2);assert not home.exists();assert not L.TERMINAL.exists();assert L._ATTEMPT_BINDING is None;assert not(root/'evidence/betarc01/reports').exists()
   summaries.append({'mode':'actual-main-screening-'+mode,'publicationAttempted':False})
 print(json.dumps({'qaSummary':summaries,'provenance':ctx['fixtureProvenance']['kind'],'fullCandidateQualification':False,'actualResourceChecks':True,'actualReaders':True,'OSPowerAndChildFixtures':True},sort_keys=True))

class SupervisorGenesisQA(unittest.TestCase):
 def test_actual_main_continuation_and_screening_from_absent_namespace(self):
  result=subprocess.run([sys.executable,'-I','-S','-B',str(Path(__file__).resolve()),'--worker'],cwd=ROOT,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=120)
  self.assertEqual(result.returncode,0,result.stderr.decode()+'\n'+result.stdout.decode()[-4000:]);summary=json.loads(result.stdout.decode().splitlines()[-1]);self.assertEqual(len(summary['qaSummary']),5);self.assertFalse(summary['fullCandidateQualification']);self.assertTrue(summary['actualResourceChecks'])
 def test_actual_main_routes_the_source_declared_continuation_after_original_gates(self):
  tree=ast.parse((AREA/'entry.py').read_bytes());main=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='supervisor_main')
  target=[n for n in ast.walk(main)if isinstance(n,ast.Call)and isinstance(n.func,ast.Name)and n.func.id=='supervisor_publish_continuation'];self.assertEqual(len(target),1)
  required=('load','module_origin_receipt','require_closed_contract','rehearse','admission_assess','host_power')
  for name in required:
   calls=[n for n in ast.walk(main)if isinstance(n,ast.Call)and isinstance(n.func,ast.Name)and n.func.id==name];self.assertTrue(calls,name);self.assertTrue(all(n.lineno<target[0].lineno for n in calls))

if __name__=='__main__':
 if '--worker'in sys.argv:worker()
 else:unittest.main()
