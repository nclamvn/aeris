"""Independent failed-bootstrap caller tests; no real SDK/Android actors.

Real Budget/Escrow, Workbench failure orchestration, DiagnosticJob, OwnedOutput,
pipe capture and emergency writes execute. Only OS process facts are fixtures.
"""
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
import hashlib,json,os,sys,time,unittest
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
sys.path[:0]=[str(HERE.parent/'runtime/source'),str(ROOT)];sys.dont_write_bytecode=True
os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT)
from planning.betasimrc02.g3boot08 import test_callers as F
from aeris_runtime import metadata_budget as MB,metadata_campaign as MC,product_runtime as PR,ipc_trace10,sdk_shutdown05
from aeris_runtime.diagnostic_job import DiagnosticJob
from aeris_runtime.check_metrics import CheckMetrics

class HeldPeer:
 def __init__(self):
  self.pid=2**22+92;self.returncode=None;self.signals=[];self.writers={};self.args=['fixture-guardian']
  for name in ('stdout','stderr'):
   rd,wr=os.pipe();setattr(self,name,os.fdopen(rd,'rb',buffering=0));self.writers[name]=wr
 def finish(self,stderr=b''):
  if stderr:os.write(self.writers['stderr'],stderr)
  for name,fd in list(self.writers.items()):os.close(fd);del self.writers[name]
  self.returncode=1
 def poll(self):return self.returncode
 def wait(self,timeout=None):
  if self.returncode is None:raise AssertionError('fixture must reach EOF before wait')
  return self.returncode
 def send_signal(self,sig):self.signals.append(sig);self.finish()

class FailedBootstrap(unittest.TestCase):
 def fixture(self):
  f,b,o=F.caller_fixture(self);b.release_lease(o.guardian.lease);peer=HeldPeer()
  self.addCleanup(lambda:[os.close(fd)for fd in list(peer.writers.values())]if peer.writers else None)
  job=DiagnosticJob(b,o.root/'diagnostics/guardian-process',spawn=lambda *a,**k:peer);job.start(peer.args)
  o.guardian=job;o.case=None;o.check_metrics=CheckMetrics();o.disk_observer=None
  return f,b,o,job,peer
 def run_failure(self,late):
  f,b,o,job,peer=self.fixture();before=b.snapshot();writes=[];real_write=b.write
  def record(owner,path,raw,*args,**kwargs):
   writes.append((owner,str(path),kwargs.get('closing',False)));return real_write(owner,path,raw,*args,**kwargs)
  primary=RuntimeError('PRODUCT_RUNTIME_GUARDIAN_DIED_BEFORE_ENDPOINT')
  with patch.object(b,'write',side_effect=record),patch.object(b,'begin_normal_drain',side_effect=AssertionError('normal regrant forbidden')),patch.object(sdk_shutdown05,'normal_close',side_effect=AssertionError('failed bootstrap cannot qualify SDK')),patch.dict(ipc_trace10._rings,{},clear=True):
   try:raise primary
   except RuntimeError:o.persist_owner_error('original guarded startup trace')
   peer.finish(late);self.assertTrue(job.output.done.wait(2))
   result=o.fail_case(primary)
  after=b.snapshot();terminal=json.loads((o.root/'reports/owner-terminal.json').read_bytes())
  self.assertEqual(result['primaryFailure'],str(primary));self.assertEqual(terminal['primaryFailure'],str(primary))
  self.assertEqual(result['secondaryErrors'],[]);self.assertEqual(after['phase'],'FAILURE_DRAIN');self.assertFalse(after['closed'])
  self.assertEqual(after['normalReserve'],before['normalReserve']);self.assertEqual(after['normalCleanupReserve'],before['normalCleanupReserve'])
  self.assertLess(after['closureRemaining'],before['closureRemaining']);self.assertTrue(writes);self.assertTrue(all(x[2]for x in writes),writes)
  self.assertFalse(terminal['normalCompletedClosureClaimed']);self.assertFalse(terminal['APStarted']);self.assertFalse(terminal['flightAcceptance']);self.assertFalse(terminal['automaticRetry'])
  self.assertTrue(o.closed);self.assertTrue(peer.stdout.closed and peer.stderr.closed);self.assertEqual(peer.signals,[])
  escrow=MC.Escrow(f.release_root,f.h,f.plan).read()[0];self.assertEqual(escrow['completed'],0);self.assertEqual(escrow['active']['slot'],o.root.name)
  return f,b,o,job,peer,result,before,after
 def test_real_case_none_failed_bootstrap_closes_empty_guardian_pipes_emergency_only(self):
  f,b,o,job,peer,result,before,after=self.run_failure(b'')
  rows=[json.loads(p.read_bytes())for p in b.root.glob('failure-*.json')]
  self.assertTrue(any(isinstance(v.get('detail'),dict)and v['detail'].get('stage')=='failed-root-check-metrics'and v['detail']['normalIO']is False for v in rows));self.assertIsNotNone(job.result)
 def test_real_case_none_late_stderr_is_lossless_and_not_refunded(self):
  raw=b'late original Guardian failure after root revocation\n'
  f,b,o,job,peer,result,before,after=self.run_failure(raw)
  # Exact source-specific failed capture schema is checked independently once
  # Builder freezes it; the complete retained suffix must contain these bytes.
  paths=list(o.root.rglob('*.raw'));self.assertTrue(any(p.read_bytes()==raw for p in paths),[str(p)for p in paths])
  self.assertTrue(after['inFlight']);self.assertTrue(after['leaseActors'])
  state=b.state_path.read_bytes();cached=job.wait(time.monotonic_ns()+10**9)
  self.assertEqual(cached,job.result);self.assertEqual(b.state_path.read_bytes(),state)

if __name__=='__main__':unittest.main()
