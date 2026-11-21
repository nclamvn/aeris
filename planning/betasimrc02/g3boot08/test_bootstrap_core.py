"""Real namespace and case=None failure pipeline; fake processes use OS pipes.
No source/SDK/emulator/flight acceptance is supplied by these component mocks.
"""
from pathlib import Path
from types import SimpleNamespace
import contextlib,hashlib,json,os,sys,tempfile,threading,time,unittest
from unittest.mock import patch
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT);sys.path[:0]=[str(HERE/'runtime/source'),str(ROOT)];sys.dont_write_bytecode=True
from .test_budget_phase import Fixture
from aeris_runtime import inventory,metadata_budget as mb,metadata_campaign as mc,integrated_release as ir,product_runtime as pr
from aeris_runtime.diagnostic_job import DiagnosticJob
from aeris_runtime.check_metrics import CheckMetrics
class PipeProcess:
 serial=7000000
 def __init__(self,args,**kw):
  type(self).serial+=1;self.pid=type(self).serial;self.args=args;self.returncode=None;self.signals=[];self.writers={}
  for name in ('stdout','stderr'):
   r,w=os.pipe();setattr(self,name,os.fdopen(r,'rb',buffering=0));self.writers[name]=w
 def emit(self,name,raw):os.write(self.writers[name],raw)
 def poll(self):return self.returncode
 def send_signal(self,sig):self.signals.append(sig);self.returncode=1
 def wait(self,timeout=None):
  self.returncode=1
  for name,fd in list(self.writers.items()):os.close(fd);del self.writers[name]
  return self.returncode
 def close_test(self):
  for fd in self.writers.values():os.close(fd)
  self.writers.clear()
  for name in ('stdout','stderr'):
   try:getattr(self,name).close()
   except OSError:pass

def failed_owner(test):
 f=Fixture(test);b=f.budget();o=pr.WorkbenchRuntime.__new__(pr.WorkbenchRuntime);o.root=b.evidence;o.rootPID=os.getpid();o.budget=b;o.digest=f.h;o.case=None;o.closed=False;o.disk_observer=None;o.failure=None;o.primary_failure=None;o.spec={};o.check_metrics=CheckMetrics();o.manifest={'sourceSHA256':{}};o.guardian=DiagnosticJob(b,o.root/'diagnostics/guardian-process',spawn=PipeProcess);o.guardian.start(['mock-python','-m','aeris_runtime.emulator']);test.addCleanup(o.guardian.process.close_test);return f,b,o
class FailedBootstrap(unittest.TestCase):
 def test_actual_case_none_failure_metrics_job_close_terminal_late_stderr(self):
  f,b,o=failed_owner(self);p=o.guardian.process;p.emit('stderr',b'verified normal prefix\n');end=time.monotonic()+1
  while o.guardian.output.captures['stderr'].bytes!=len(b'verified normal prefix\n')and time.monotonic()<end:threading.Event().wait(.001)
  self.assertEqual(o.guardian.output.captures['stderr'].bytes,len(b'verified normal prefix\n'));before=b.snapshot();primary=RuntimeError('PRODUCT_RUNTIME_GUARDIAN_DIED_BEFORE_ENDPOINT')
  o.revoke_failure_ingress(primary);p.emit('stderr',b'original Guardian namespace traceback\n');p.returncode=1
  result=o.fail_case(primary);terminal=json.loads((o.root/'reports/owner-terminal.json').read_bytes());ref=terminal['guardianProcessClosureRef'];close=json.loads((o.root/ref['path']).read_bytes())
  self.assertEqual(terminal['primaryFailure'],str(primary));self.assertEqual(terminal['secondaryErrors'],[]);self.assertTrue(close['failureDrain']);self.assertFalse(close['normalCloseQualified']);self.assertFalse(close['leaseReleased'])
  row=close['capture']['stderr'];self.assertEqual((o.root/row['normalPrefixRef']['path']).read_bytes(),b'verified normal prefix\n');self.assertEqual((o.root/row['emergencySuffixRef']['path']).read_bytes(),b'original Guardian namespace traceback\n');self.assertEqual(row['observedSHA256'],hashlib.sha256(b'verified normal prefix\noriginal Guardian namespace traceback\n').hexdigest());self.assertTrue(row['captureComplete']);self.assertEqual(close['capture']['stdout']['normalPrefixRef']['bytes'],0);self.assertIsNone(close['capture']['stdout']['emergencySuffixRef'])
  self.assertEqual(b.snapshot()['remaining'],before['remaining']);self.assertEqual(b.snapshot()['normalReserve'],before['normalReserve']);self.assertEqual(b.snapshot()['normalCleanupReserve'],before['normalCleanupReserve']);self.assertIn(o.guardian.lease,b.snapshot()['leaseActors']);self.assertIn(o.guardian.lease,b.snapshot()['inFlight'])
  metrics=[json.loads(q.read_bytes())for q in(o.root/'metadata-budget').glob('failure-*.json')];self.assertTrue(any(q.get('detail',{}).get('stage')=='failed-root-check-metrics'for q in metrics));self.assertFalse((o.root/'reports/root-check-diagnostic.json').exists())
  before_again=b.snapshot();self.assertIs(o.guardian.wait(time.monotonic_ns()+10**9),o.guardian.result);self.assertEqual(b.snapshot(),before_again)
  self.assertEqual(terminal['guardianProcessClosurePath'],ref['path']);self.assertEqual(hashlib.sha256((o.root/ref['path']).read_bytes()).hexdigest(),ref['sha256']);self.assertFalse((o.root/'diagnostics/guardian-process/close.json').exists())
 def test_phase_handoff_after_read_before_feed_keeps_original_chunk(self):
  f,b,o=failed_owner(self);capture=o.guardian.output.captures['stderr'];real=capture.feed;once=threading.Event();primary=RuntimeError('phase-race-primary')
  def after_live_check(raw):
   once.set();b.begin_failure_drain(primary);return real(raw)
  with patch.object(capture,'feed',side_effect=after_live_check):
   o.guardian.process.emit('stderr',b'exact just-read bytes');self.assertTrue(once.wait(1));o.guardian.process.returncode=1;receipt=o.guardian.wait(time.monotonic_ns()+2*10**9)
  row=receipt['capture']['stderr'];self.assertTrue(row['captureComplete']);self.assertEqual(row['normalPrefixRef']['bytes'],0);self.assertEqual((o.root/row['emergencySuffixRef']['path']).read_bytes(),b'exact just-read bytes');self.assertEqual(row['observedSHA256'],row['logicalSHA256']);self.assertIn('DRAIN_FAILURE_NO_NORMAL_IO',row['normalWriteRefusal'])
 def test_unsynced_normal_write_preserves_observed_bytes_but_incomplete(self):
  f,b,o=failed_owner(self);path=o.root/'diagnostics/guardian-process/stderr';inode=path.stat().st_ino;real=mb.os.fsync;fired=threading.Event()
  def fsync(fd):
   if os.fstat(fd).st_ino==inode and not fired.is_set():fired.set();raise OSError('injected-uncertain-output-fsync')
   return real(fd)
  with patch.object(mb.os,'fsync',side_effect=fsync):
   o.guardian.process.emit('stderr',b'uncertain normal bytes');self.assertTrue(fired.wait(1));o.guardian.process.returncode=1;receipt=o.guardian.wait(time.monotonic_ns()+2*10**9)
  row=receipt['capture']['stderr'];self.assertTrue(fired.is_set());self.assertFalse(row['captureComplete']);self.assertTrue(row['uncertainNormalIO']);self.assertGreater(row['normalPrefixRef']['uncertainExtraBytes'],0);self.assertEqual((o.root/row['emergencySuffixRef']['path']).read_bytes(),b'uncertain normal bytes');self.assertEqual(row['normalPrefixRef']['bytes'],0)
 def test_cross_pid_and_foreign_failure_scope_rejected(self):
  f,b,o=failed_owner(self);o.revoke_failure_ingress(RuntimeError('primary'));o.guardian.process.pid+=1
  with self.assertRaisesRegex(ValueError,'PID_OR_LEASE_DRIFT'):o.guardian.output._feed_emergency('stderr',b'foreign')
  o.guardian.process.pid-=1;o.guardian.process.wait();o.guardian.output.close_failed()
 def test_failure_total_pipe_limit_and_foreign_path_are_not_broadened(self):
  from aeris_runtime.owned_output import OwnedOutput
  f,b,o=failed_owner(self);prefix=o.root/'diagnostics/foreign-process'
  with self.assertRaisesRegex(ValueError,'FIXED_SOURCE_PATH'):OwnedOutput(b,'external_task',o.guardian.process,{'stdout':prefix/'stdout','stderr':prefix/'stderr'},maximum_each=16384,lease=o.guardian.lease)
  o.revoke_failure_ingress(RuntimeError('primary'));o.guardian.process.emit('stderr',b'x'*16385);o.guardian.process.returncode=1;receipt=o.guardian.wait(time.monotonic_ns()+2*10**9);row=receipt['capture']['stderr']
  self.assertEqual(row['bytes'],16384);self.assertEqual(row['observedBytes'],16385);self.assertFalse(row['captureComplete']);self.assertEqual((o.root/row['emergencySuffixRef']['path']).stat().st_size,16384)
class NamespacePipeline(unittest.TestCase):
 def test_real_escrow_created_root_real_inventory_guardian_inventory_prime(self):
  from aeris_runtime import product_inputs,history_storage,input_roles10,host_health
  f=Fixture(self);selected=f.scope/Path(ir.config()['metadataRoot']).name;f.release_root=selected
  f.stack.enter_context(patch.object(ir,'metadata_root',return_value=selected));f.stack.enter_context(patch.object(mc,'metadata_root',return_value=selected));f.stack.enter_context(patch.object(inventory,'repository',return_value=f.repo))
  for name in ('aeris_runtime','native/mission-runtime','native/betasim-integrated01','native/betasim-application09','planning/betarc01','avd'):(f.repo/name).mkdir(parents=True)
  for name in ('release-g3-meta101','m3201'):(f.scope/name).mkdir();(f.scope/name/'original.json').write_text('{}')
  (f.repo/'selected.txt').write_text('held');contract=f.repo/'contract.json';contract.write_text(json.dumps({'pins':{'selected.txt':'fixture-hash-for-size-only'}}))
  for target,name,value in [(product_inputs,'CONTRACT',contract),(history_storage,'history_roots',lambda scope:[]),(input_roles10,'inputs',lambda **kw:[]),(inventory,'artifact_roots',lambda root:()),(inventory,'allocated_artifact_union',lambda *a,**kw:0)]:f.stack.enter_context(patch.object(target,name,value))
  b=f.budget();self.assertTrue(selected.is_dir());self.assertEqual(mc.Escrow(selected,f.h,f.plan).read()[0]['active']['slot'],b.evidence.name)
  avd=f.repo/'avd';baseline=b.evidence/'baseline.json';baseline.write_text(json.dumps({'format':'aeris-runtime-avd-baseline','version':1,'path':str(avd),'observedHostNs':time.monotonic_ns(),'allocatedBytes':0,'fileAllocations':{},'growthPolicy':'SUM_POSITIVE_PER_PATH_DEVICE_INODE_NO_CONTRACTION_OFFSET'}));inv=inventory.Inventory(b.evidence,f.repo/'planning/betarc01',avd,baseline);b.inventory=inv;(b.evidence/'guardian').mkdir()
  self.assertGreater(inv()['metadataBytes'],0)
  class Once(threading.Event):
   def wait(self,timeout=None):self.set();return True
  h=host_health.HostHealth(b.evidence/'guardian',b,'guardian',inventory=inv,check_inventory=lambda v:host_health._inventory_counters(v,'guardian'));h.inventory_stop=Once();h._inventory_loop();self.assertIsNone(h.failure);self.assertIsNotNone(h.inventory_latest)
  (f.scope/'release-foreign-not-declared').mkdir();h.inventory_stop=Once();h._inventory_loop();self.assertIn('UNDECLARED_PRELUDE_ROOT:release-foreign-not-declared',str(h.failure));self.assertEqual(b.metadata_phase(),'FAILURE_DRAIN')
 def test_cold_originals_verified_without_actors(self):
  q=inventory.verify_retained_startup_failure();self.assertEqual(q['retainedSourceFilesVerified'],182);self.assertEqual(q['retainedProductPinsVerified'],325);self.assertFalse(q['executionAuthority']);self.assertFalse(q['quotaCreditGranted'])
if __name__=='__main__':unittest.main()
