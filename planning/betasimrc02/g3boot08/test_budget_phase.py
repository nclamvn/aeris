"""Real Budget/Escrow accounting with mocked OS actor facts; no Android proof."""
from pathlib import Path
from types import SimpleNamespace
import ast,contextlib,hashlib,json,os,sys,tempfile,threading,unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT);sys.dont_write_bytecode=True
sys.path[:0]=[str(HERE/'runtime/source'),str(ROOT)]
from aeris_runtime import metadata_budget as mb,metadata_campaign as mc,integrated_release as ir,product_runtime as pr
from aeris_runtime.product_writer import ProductWriter
from aeris_runtime.diagnostic_job import DiagnosticJob
class Fixture:
 def __init__(self,case):
  self.temp=tempfile.TemporaryDirectory(prefix='mock-phase-',dir=HERE);case.addCleanup(self.temp.cleanup);self.repo=Path(self.temp.name);self.scope=self.repo/'evidence/betarc01';self.scope.mkdir(parents=True);self.release_root=self.scope/'release';self.h='a'*64;self.stack=contextlib.ExitStack();case.addCleanup(self.stack.close)
  self.stack.enter_context(patch.object(ir,'metadata_root',return_value=self.release_root));self.stack.enter_context(patch.object(mc,'metadata_root',return_value=self.release_root));self.stack.enter_context(patch.object(ir,'bound_candidate',return_value=(self.repo/self.h,self.h,{})))
  self.plan=ir.config();self.source=mb.MetadataBudget.__new__(mb.MetadataBudget).source_identity()
 def current(self):return sum(p.stat().st_blocks*512 for p in self.repo.rglob('*')if p.is_file())
 def budget(self,row=None):
  row=self.plan['steps'][0]if row is None else row;root=self.scope/row['slot'];root.mkdir();b=mb.MetadataBudget(root/'metadata-budget',inventory=lambda:{'metadataBytes':self.current()},free=lambda:2**40,mock=True);b.admit();b.tick('cases');return b
 def owner(self,b,*,full=False):
  # Genuine writer/drain method; fake worker/SDK process are the OS boundary.
  context={'run':'mock','epoch':'a','boot':'b','operator':'c','generation':'d','profileId':'WORKBENCH_SIM_V1'};w=ProductWriter(b,context)
  o=pr.WorkbenchRuntime.__new__(pr.WorkbenchRuntime);o.budget=b;o.root=b.evidence;o.digest=self.h;o.rootPID=os.getpid();o.failure=None;o.manifest={'sourceSHA256':{'aeris_runtime/product_runtime.py':hashlib.sha256((HERE/'runtime/source/aeris_runtime/product_runtime.py').read_bytes()).hexdigest()}}
  for directory in ('reports','guardian','sessions/mock/resources'):(o.root/directory).mkdir(parents=True,exist_ok=True)
  child=DiagnosticJob(b,o.root/'diagnostics/guardian-process');child.lease=b.reserve_lease({'external_task':4096});child.process=SimpleNamespace(pid=2**22+1);b.bind_lease_child(child.lease,child.process.pid);o.guardian=child
  o.case={'writer':w,'admissionRevoked':True,'APStarted':False,'resources':SimpleNamespace(children={}), 'companion':None,'device':SimpleNamespace(observer=SimpleNamespace(process=None)), 'native':SimpleNamespace(latest=None)}
  if full:
   w.thread=SimpleNamespace(is_alive=lambda:True);w.server=object();o.case['normalDrainBoundary']=w.begin_managed_close();o.case['native'].latest={'input':{'closed':True,'configured':False,'pending':False,'failed':False,'workerTerminated':True,'journal':{'durablyDrained':True}}}
  else:w.begin_close()
  return o
 def close_local(self,b,o):
  b.release_lease(o.guardian.lease)
  terminal=b.evidence/'reports/owner-terminal.json';b.write('closure',terminal,b'{}',closing=True)
  with b._locked():
   s=b._state();b._release_normal_reserve(s);s['closed']=True;s['phase']='CLOSED';s['normalDrainClosed']=s['normalDrain'];s['normalDrain']=None;b._save(s)
  # This is metadata commit-only unit scope, not original SDK/raw acceptance.
  return mc.Escrow(self.release_root,self.h,self.plan).commit_closed(b.evidence.name,b.snapshot(),hashlib.sha256(terminal.read_bytes()).hexdigest())
class NormalPipeline(unittest.TestCase):
 def test_numeric_source_caps_unchanged(self):
  original=ROOT/'evidence/nativejournal17/candidates/730bef54185cae767769f4fc02980547224ac4f706f85261e9623e9be77ce177/source/aeris_runtime/metadata_budget.py'
  def values(p):
   tree=ast.parse(p.read_bytes());result={}
   for node in tree.body:
    if isinstance(node,ast.Assign):
     for t in node.targets:
      if isinstance(t,ast.Name)and t.id in ('CAP','CLOSURE','CLOSING_OWNERS','OWNERS','LIMITS','LEDGER'):result[t.id]=ast.dump(node.value)
   return result
  before=values(original);after=values(HERE/'runtime/source/aeris_runtime/metadata_budget.py');self.assertNotEqual(before.pop('CAP'),after.pop('CAP'));self.assertEqual(before,after);self.assertEqual(mb.CAP,101*2**20)
 def test_21_real_budget_escrow_roles_fixed_diag_max_bytes_keep_emergency(self):
  f=Fixture(self);diag={'reports/host-disk-attribution.bin':65536,'reports/hosthealth-ipc-client.bin':49152,'guardian/hosthealth-ipc-server.bin':49152,'reports/product-writer-stage15.bin':4096}
  for row in f.plan['steps']:
   with self.subTest(role=row['id']):
    b=f.budget(row);o=f.owner(b)
    # Role facts are supplied by a mock source role here; integration tests own
    # actual native/flight/AP-observation witnesses, never claimed by this loop.
    with patch('aeris_runtime.release_plan_h13.role_for_slot',return_value=('fresh-install',{'driver':'forensic','kind':'forensic','newGenerations':0})):b.begin_normal_drain(o)
    before=b.snapshot()
    for name,n in diag.items():b.write('closure',b.evidence/name,b'x'*n,closing=True)
    b.write('guardian',b.evidence/'guardian/closure.json',b'{}',closing=True)
    b.write('monitor',b.evidence/'sessions/mock/resources/resource-close.json',b'{}',closing=True)
    self.assertEqual(b.snapshot()['closureRemaining'],mb.CLOSURE);self.assertEqual(b.snapshot()['closingOwners'],mb.CLOSING_OWNERS)
    self.assertLess(b.snapshot()['normalReserve']['lifecycle'],before['normalReserve']['lifecycle']);result=f.close_local(b,o);self.assertEqual(result['completed'],f.plan['steps'].index(row)+1)
  final=mc.Escrow(f.release_root,f.h,f.plan).read()[0];self.assertEqual(final['completed'],21);self.assertIsNone(final['active']);self.assertEqual(final['closureRemaining'],mb.CLOSURE);self.assertEqual(final['closingOwners'],mb.CLOSING_OWNERS);self.assertEqual(final['remaining']['lifecycle'],mb.OWNERS['lifecycle']-21*168*1024)
 def test_original_spend_algorithm_reproduces_second_normal_close_exhaustion(self):
  f=Fixture(self);b=f.budget();state=b.snapshot()
  def old_spend(owner,n):
   if state['closureRemaining']<n or state['closingOwners'][owner]<n:raise ValueError('METADATA_CLOSURE_RESERVE_EXHAUSTED:'+owner)
   state['closureRemaining']-=n;state['closingOwners'][owner]-=n
  old_spend('closure',124*1024);old_spend('closure',64*1024)
  self.assertEqual(state['closingOwners']['closure'],36*1024)
  with self.assertRaisesRegex(ValueError,'EXHAUSTED:closure'):old_spend('closure',56*1024)
 def test_regular_quota_exhaustion_refuses_without_emergency_fallback(self):
  f=Fixture(self);b=f.budget();o=f.owner(b);b.begin_normal_drain(o)
  with b._locked():s=b._state();s['normalReserve']['lifecycle']=4095;b._save(s)
  with self.assertRaisesRegex(ValueError,'DRAIN_NORMAL_RESERVED_CAP:closure'):b.write('closure',b.evidence/'reports/owner-terminal.json',b'{}',closing=True)
  self.assertEqual(b.metadata_phase(),'FAILURE_DRAIN');self.assertEqual(b.snapshot()['closureRemaining'],mb.CLOSURE);self.assertFalse((b.evidence/'reports/owner-terminal.json').exists())
 def test_live_closing_does_not_grant_normal_or_fallback(self):
  f=Fixture(self);b=f.budget()
  with self.assertRaisesRegex(ValueError,'EMERGENCY_PHASE_REQUIRED'):b.write('closure',b.evidence/'reports/owner-terminal.json',b'{}',closing=True)
  self.assertEqual(b.metadata_phase(),'FAILURE_DRAIN');self.assertEqual(b.snapshot()['closureRemaining'],mb.CLOSURE)
 def test_next_role_reserve_exhaustion_refuses_before_actor_or_claim(self):
  f=Fixture(self);b=f.budget();o=f.owner(b);b.begin_normal_drain(o);f.close_local(b,o)
  esc=mc.Escrow(f.release_root,f.h,f.plan)
  with esc.locked():
   state,previous,n=esc.read();state['remaining']['lifecycle']=mb.normal_reserve_requirements()['lifecycle']-1;esc.save(state,previous,n)
  row=f.plan['steps'][1]
  with self.assertRaisesRegex(ValueError,'NORMAL_DRAIN_SOURCE_RESERVE:lifecycle'):f.budget(row)
  self.assertIsNone(esc.read()[0]['active']);self.assertFalse((f.scope/row['slot']/'metadata-budget/metadata-ledger.json').exists())
 def test_normal_cleanup_capture_capacity_is_protected_with_zero_live_guardian(self):
  f=Fixture(self);b=f.budget();o=f.owner(b);b.begin_normal_drain(o)
  with b._locked():state=b._state();state['remaining']['guardian']=0;b._save(state)
  before=b.snapshot();conserved=before['usedUpperBound']+sum(before['normalReserve'].values())+sum(before['normalCleanupReserve'].values())
  with b.cleanup_operation({'guardian':65536}):
   b.ensure('guardian',12288)
   during=b.snapshot();self.assertEqual(during['normalCleanupReserve']['guardian'],0);self.assertEqual(sum(x.get('guardian',0)for x in during['inFlight'].values()),65536)
   b.write('guardian',b.evidence/'guardian/guest-sync-h4.json',b'{}',closing=True)
   b.write('guardian',b.evidence/'guardian/power-helper-close.json',b'{}',closing=True)
  after=b.snapshot();self.assertEqual(after['normalCleanupReserve']['guardian'],65536);self.assertEqual(after['remaining']['guardian'],0)
  self.assertEqual(after['usedUpperBound']+sum(after['normalReserve'].values())+sum(after['normalCleanupReserve'].values()),conserved)
  self.assertEqual(after['closureRemaining'],mb.CLOSURE)
 def test_normal_cleanup_overbound_foreign_and_overlap_are_refused(self):
  f=Fixture(self);b=f.budget();o=f.owner(b);b.begin_normal_drain(o)
  for claim in ({'guardian':65537},{'monitor':65536}):
   with self.assertRaisesRegex(ValueError,'SOURCE_CLAIM'):
    with b.cleanup_operation(claim):self.fail('illegaldispatch')
  with patch.object(mb.os,'getpid',return_value=2**22+2),patch.object(mb.os,'getppid',return_value=2):
   with self.assertRaisesRegex(ValueError,'UNENROLLED'):
    with b.cleanup_operation({'guardian':65536}):self.fail('foreigndispatch')
  with self.assertRaisesRegex(ValueError,'PROTECTED_CAP'):
   with b.cleanup_operation({'guardian':65536}):
    with b.cleanup_operation({'guardian':1}):self.fail('overlapborrow')
  self.assertEqual(b.metadata_phase(),'FAILURE_DRAIN');self.assertEqual(b.snapshot()['normalCleanupReserve']['guardian'],65536);self.assertEqual(b.snapshot()['closureRemaining'],mb.CLOSURE)
class PhaseSafety(unittest.TestCase):
 def test_pending_ingress_and_wrong_root_source_rejected(self):
  for fault in ('pending','ingress','source'):
   f=Fixture(self);b=f.budget();o=f.owner(b)
   if fault=='pending':o.case['writer'].active_data_frame=1
   if fault=='ingress':o.case['admissionRevoked']=False
   if fault=='source':o.manifest['sourceSHA256']['aeris_runtime/product_runtime.py']='0'*64
   with self.subTest(fault=fault),self.assertRaises(ValueError):b.begin_normal_drain(o)
   self.assertEqual(b.metadata_phase(),'LIVE')
 def test_enrolled_guardian_and_unenrolled_attached_pid(self):
  f=Fixture(self);b=f.budget();o=f.owner(b);b.begin_normal_drain(o)
  with patch.object(mb.os,'getpid',return_value=o.guardian.process.pid),patch.object(mb.os,'getppid',return_value=b.snapshot()['rootPID']):b.write('guardian',b.evidence/'guardian/closure.json',b'{}',closing=True)
  with patch.object(mb.os,'getpid',return_value=2**22+2):
   with self.assertRaisesRegex(ValueError,'UNENROLLED'):b.write('guardian',b.evidence/'guardian/phase-timing.json',b'{}',closing=True)
   with self.assertRaisesRegex(ValueError,'EXACT_ROOT'):b.begin_normal_drain(o)
  self.assertEqual(b.metadata_phase(),'NORMAL_DRAIN')
 def test_failure_revokes_after_partial_normal_write_and_never_rearms(self):
  f=Fixture(self);b=f.budget();o=f.owner(b);b.begin_normal_drain(o);p=b.evidence/'reports/product-writer-stage15.bin';b.write('closure',p,b'original',closing=True);before=p.read_bytes();normal=b.snapshot()['remaining']['lifecycle']
  b.begin_failure_drain(RuntimeError('after-sdk-exit-zero'))
  with self.assertRaises(ValueError):b.write('lifecycle',b.evidence/'sessions/mock/lifecycle/new.json',b'new')
  with self.assertRaises(ValueError):b.begin_normal_drain(o)
  b.write('closure',b.evidence/'reports/owner-error.txt',b'primary failure',closing=True)
  self.assertEqual(p.read_bytes(),before);self.assertEqual(b.snapshot()['remaining']['lifecycle'],normal);self.assertLess(b.snapshot()['closureRemaining'],mb.CLOSURE)
 def test_normal_io_error_revokes_under_lock_before_return(self):
  f=Fixture(self);b=f.budget();o=f.owner(b);b.begin_normal_drain(o);actual=mb.os.fsync;counter=0
  def fail_once(fd):
   nonlocal counter
   counter+=1
   if counter==3:raise OSError('normal-file-fsync-fault')
   return actual(fd)
  with patch.object(mb.os,'fsync',side_effect=fail_once):
   with self.assertRaisesRegex(OSError,'normal-file-fsync-fault'):b.write('closure',b.evidence/'reports/product-writer-stage15.bin',b'bytes',closing=True)
  self.assertEqual(b.metadata_phase(),'FAILURE_DRAIN');self.assertEqual(b.snapshot()['normalDrain'],None);self.assertEqual(b.snapshot()['closureRemaining'],mb.CLOSURE)
 def test_concurrent_normal_write_and_failure_serialized(self):
  f=Fixture(self);b=f.budget();o=f.owner(b);b.begin_normal_drain(o);done=threading.Event();errors=[]
  def stop():
   try:b.begin_failure_drain(RuntimeError('concurrent-stop'))
   except BaseException as e:errors.append(e)
   finally:done.set()
  t=threading.Thread(target=stop);t.start();t.join(2);self.assertTrue(done.is_set());self.assertFalse(errors)
  with self.assertRaises(ValueError):b.write('guardian',b.evidence/'guardian/closure.json',b'{}')
  self.assertEqual(b.metadata_phase(),'FAILURE_DRAIN')
 def test_closed_escrow_refuses_failed_or_unsealed_local(self):
  f=Fixture(self);b=f.budget();o=f.owner(b);b.begin_normal_drain(o);b.begin_failure_drain(RuntimeError('fault-before-commit'));b.release_lease(o.guardian.lease)
  with self.assertRaisesRegex(ValueError,'NO_LIVE_WRITER'):mc.Escrow(f.release_root,f.h,f.plan).commit_closed(b.evidence.name,b.snapshot(),'b'*64)
  self.assertIsNotNone(mc.Escrow(f.release_root,f.h,f.plan).read()[0]['active'])
 def test_normal_failure_markers_revoke_without_normal_debit(self):
  cases=[('reports/owner-terminal.json',{'status':'FAILED_PHYSICAL_DISPOSAL'}),('guardian/closure.json',{'failure':'late failure'}),('guardian/closure.json',{'exceptionalPhysicalDisposal':True})]
  for name,payload in cases:
   with self.subTest(payload=payload):
    f=Fixture(self);b=f.budget();o=f.owner(b);b.begin_normal_drain(o);before=b.snapshot()['normalReserve']
    with self.assertRaisesRegex(ValueError,'NORMAL_TERMINAL_FAILURE_MARKER'):b.write('closure'if name.startswith('reports/')else'guardian',b.evidence/name,mb.encoded(payload),closing=True)
    self.assertEqual(b.metadata_phase(),'FAILURE_DRAIN');self.assertEqual(b.snapshot()['normalReserve'],before);self.assertFalse((b.evidence/name).exists())
 def test_stale_child_pid_without_parent_identity_denied(self):
  f=Fixture(self);b=f.budget();o=f.owner(b);b.begin_normal_drain(o)
  with patch.object(mb.os,'getpid',return_value=o.guardian.process.pid),patch.object(mb.os,'getppid',return_value=2):
   with self.assertRaisesRegex(ValueError,'UNENROLLED'):b.write('guardian',b.evidence/'guardian/closure.json',b'{}',closing=True)
  self.assertEqual(b.metadata_phase(),'NORMAL_DRAIN')
 def test_sdk_exit_zero_alone_cannot_close_local_or_global(self):
  f=Fixture(self);b=f.budget();o=f.owner(b);b.begin_normal_drain(o);b.release_lease(o.guardian.lease);o.closed=True;o.case['closed']=True;o.guardian_close_result={'physicalClose':{'exit':0}};o.spec={};b.write('closure',b.evidence/'reports/owner-terminal.json',mb.encoded({'candidateSHA256':f.h,'status':'CLOSED_NORMAL'}),closing=True)
  with self.assertRaises(BaseException):mc.finalize(o)
  self.assertEqual(b.metadata_phase(),'FAILURE_DRAIN');self.assertFalse(b.snapshot()['closed']);self.assertTrue(b.snapshot()['normalReserve']);self.assertIsNotNone(mc.Escrow(f.release_root,f.h,f.plan).read()[0]['active'])
 def test_global_commit_failure_preserves_closed_local_and_original_error(self):
  f=Fixture(self);b=f.budget();o=f.owner(b);b.begin_normal_drain(o);b.release_lease(o.guardian.lease);o.closed=True;o.case['closed']=True;o.guardian_close_result={'physicalClose':{'exit':0}};o.spec={};terminal=b.evidence/'reports/owner-terminal.json';b.write('closure',terminal,mb.encoded({'candidateSHA256':f.h,'status':'CLOSED_NORMAL'}),closing=True);before=terminal.read_bytes()
  # SDK verification boundary is mocked only to reach the post-local-close
  # crash point; this explicitly supplies no SDK/Android acceptance evidence.
  with patch('aeris_runtime.sdk_shutdown05.normal_close',return_value={}),patch.object(mc.Escrow,'commit_closed',side_effect=OSError('global-commit-fault')):
   try:mc.finalize(o)
   except OSError as e:self.assertIn('global-commit-fault',str(e));self.assertTrue(any('NO_REOPEN_OR_REFUND'in n for n in e.__notes__))
   else:self.fail('commit failure hidden')
  self.assertEqual(b.metadata_phase(),'CLOSED');self.assertTrue(b.snapshot()['closed']);self.assertEqual(terminal.read_bytes(),before)
  with self.assertRaises(ValueError):b.begin_failure_drain(RuntimeError('must-not-reopen'))
  self.assertIsNotNone(mc.Escrow(f.release_root,f.h,f.plan).read()[0]['active'])
if __name__=='__main__':unittest.main()
