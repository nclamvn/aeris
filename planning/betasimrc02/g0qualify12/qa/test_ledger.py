"""Independent Escrow storage joins using genuine Budget-created paths.

The explicit CLOSED seed is a cold-reader fixture, not normal SDK acceptance.
No filesystem or source-identity guard is replaced inside the reader under test.
"""
from pathlib import Path
from unittest.mock import patch
import hashlib,os,sys,tempfile,unittest
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
sys.path[:0]=[str(HERE.parent/'runtime/source'),str(ROOT)];sys.dont_write_bytecode=True
os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT)
from aeris_runtime import metadata_budget as B,metadata_campaign as C,integrated_release as I,inventory as _inventory

class LedgerQA(unittest.TestCase):
 def seed(self):
  tmp=tempfile.TemporaryDirectory(prefix='fixture-ledger-',dir=HERE);self.addCleanup(tmp.cleanup);base=Path(tmp.name);case=base/'m3501';case.mkdir()
  def observed():return {'metadataBytes':sum(p.stat().st_blocks*512 for p in base.rglob('*')if p.is_file())}
  budget=B.MetadataBudget(case/'metadata-budget',observed,free=lambda:2**40,mock=True)
  with patch.object(I,'enabled',return_value=False),patch.object(C,'enabled',return_value=False):budget.admit()
  plan={'steps':[{'slot':f'm{3501+i:04d}'}for i in range(21)]};escrow=C.Escrow(base/'release','a'*64,plan,mock=True)
  local=budget.snapshot();local.update(closed=True,phase='CLOSED',normalDrain=None,inFlight={},leaseActors={},normalReserve={},normalCleanupReserve={},failed=None)
  local['releaseEscrow']={'release':'a'*64,'slot':case.name,'root':str(escrow.root),'planSHA256':escrow.plan_sha}
  # No authority granted by this seed: only original cold layout/SHA checked.
  budget._save(local);reports=case/'reports';reports.mkdir();terminal=reports/'owner-terminal.json';terminal.write_bytes(b'{"fixture":"cold-reader-not-runtime-acceptance"}\n')
  row={'slot':case.name,'ledgerSHA256':hashlib.sha256(budget.state_path.read_bytes()).hexdigest(),'terminalSHA256':hashlib.sha256(terminal.read_bytes()).hexdigest()}
  state={'sourceIdentity':local['sourceIdentity'],'completed':1,'history':[row]}
  return base,case,budget,escrow,state
 def test_real_budget_namespace_positive_no_flat_fallback(self):
  base,case,b,e,state=self.seed();self.assertEqual(b.state_path,case/'metadata-budget/metadata-ledger.json');self.assertEqual(e.verify_closed_versions(state),1)
  target=case/'metadata-ledger.json';target.write_bytes(b.state_path.read_bytes());b.state_path.unlink()
  with self.assertRaises((ValueError,OSError)):e.verify_closed_versions(state)
 def test_genuine_pending_and_alias_fence_before_version_reuse(self):
  base,case,b,e,state=self.seed();pending=b.root/'metadata-ledger.pending';pending.write_bytes(b'uncertain')
  with self.assertRaisesRegex(ValueError,'NO_PENDING'):e.verify_closed_versions(state)
  pending.unlink();alias=b.root/'metadata-ledger.external';alias.write_bytes(b'unknown');b.state_path.unlink();b.state_path.symlink_to(alias)
  with self.assertRaisesRegex(ValueError,'NO_ALIAS'):e.verify_closed_versions(state)
 def test_closed_source_hash_and_writer_lease_remain_authoritative(self):
  base,case,b,e,state=self.seed();raw=b.state_path.read_bytes();b.state_path.write_bytes(raw.replace(b'"CLOSED"',b'"FAILED"'))
  with self.assertRaisesRegex(ValueError,'LEDGER_SHA'):e.verify_closed_versions(state)
  b.state_path.write_bytes(raw);value=b.snapshot();value['inFlight']={'unreleased':{'guardian':1}};b._save(value);state['history'][0]['ledgerSHA256']=hashlib.sha256(b.state_path.read_bytes()).hexdigest()
  with self.assertRaisesRegex(ValueError,'NO_WRITER'):e.verify_closed_versions(state)
 def test_future_obligations_exact_multiplicity_and_no_negative_credit(self):
  plan={'steps':[{'slot':f'm{3501+i:04d}'}for i in range(21)]}
  initial=C.future_plan(plan);self.assertEqual(initial['ledgerVersionBytes'],22*65536);self.assertEqual(initial['controlBytes'],43*12288+4096+21*(12288+8192));self.assertEqual(initial['controlBytes'],940*1024);self.assertEqual(initial['eligibilityHandoffPerRoleBytes'],8192)
  # Execute the genuine exclusive4KiB marker publisher for42 finite files.
  # This is a physical bound fixture, not a history/candidate/actor PASS.
  from planning.betasimrc02.g0qualify12 import history_phase as HP
  tmp=tempfile.TemporaryDirectory(prefix='fixture-markers-',dir=HERE);self.addCleanup(tmp.cleanup);home=Path(tmp.name);old=HP._OWNER_PID;HP._OWNER_PID=None
  try:
   session=HP._Session('fresh-install','a'*64)
   for i in range(21):
    for kind in('handoff','consumed'):session._publish(home/f'm{3501+i:04d}-{kind}.json',{'fixturePhysicalBoundOnly':True,'slot':f'm{3501+i:04d}','kind':kind,'actorAuthorityGranted':False})
   self.assertEqual(len(list(home.iterdir())),42);self.assertEqual(sum(p.stat().st_blocks*512 for p in home.iterdir()),21*8192)
  finally:HP._OWNER_PID=old
  for completed in range(21):
   n=1+2*completed;value=C.future_plan(plan,completed=completed,snapshots=n,lock_present=True)
   self.assertEqual(value['ledgerVersionBytes'],(22-completed)*65536)
   self.assertEqual(value['controlBytes'],(43-n)*12288+(21-completed)*(12288+8192))
  for kwargs in ({'completed':True},{'completed':-1},{'snapshots':44},{'lock_present':1}):
   with self.assertRaises(ValueError):C.future_plan(plan,**kwargs)

if __name__=='__main__':unittest.main()
