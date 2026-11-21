"""Real Escrow methods, isolated file IO only; no actor, APK or original writes."""
from pathlib import Path
import hashlib,json,os,sys,tempfile,unittest
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT)
sys.path.insert(0,str(HERE/'runtime/source'))
from aeris_runtime import metadata_campaign as C
from aeris_runtime.metadata_budget import LEDGER

class LedgerProfile(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(prefix='store10-ledger-',dir=HERE)
  self.base=Path(self.tmp.name);self.plan={'steps':[{'slot':f'm{3401+i:04d}'}for i in range(21)]}
  self.e=C.Escrow(self.base/'release','a'*64,self.plan,mock=True)
 def tearDown(self):self.tmp.cleanup()
 def closed(self,slot):
  case=self.base/slot;case.mkdir();(case/'reports').mkdir();(case/'metadata-budget').mkdir();(case/'metadata-budget/metadata-ledger.lock').touch()
  local=dict(sourceIdentity='source',closed=True,phase='CLOSED',failed=False,normalDrain=None,inFlight={},leaseActors={},normalReserve={},normalCleanupReserve={},releaseEscrow=dict(release='a'*64,slot=slot,root=str(self.e.root),planSHA256=self.e.plan_sha))
  raw=C.canonical(local);(case/'metadata-budget/metadata-ledger.json').write_bytes(raw);terminal=b'{}\n';(case/'reports/owner-terminal.json').write_bytes(terminal)
  return {'slot':slot,'ledgerSHA256':hashlib.sha256(raw).hexdigest(),'terminalSHA256':hashlib.sha256(terminal).hexdigest()}
 def test_full_funding_conservation(self):
  v=C.future_plan(self.plan);self.assertEqual(v['ledgerVersionBytes'],22*65536);self.assertEqual(v['controlBytes'],772*1024)
  self.assertEqual(21*LEDGER+C.CONTROL-v['ledgerVersionBytes']-v['controlBytes'],1568768)
  for completed in range(21):
   # Every remaining local keeps full128KiB active allowance; future finals64K.
   x=C.future_plan(self.plan,completed=completed,snapshots=1+2*completed,lock_present=True)
   self.assertEqual(x['ledgerVersionBytes'],LEDGER+(20-completed)*65536)
   self.assertGreaterEqual(x['controlBytes'],(21-completed)*C.AUTHORITY_PER_ROLE)
 def test_closed_originals_authorize_only_version_obligation(self):
  row=self.closed('m3401');self.assertEqual(self.e.verify_closed_versions({'sourceIdentity':'source','completed':1,'history':[row]}),1)
 def test_pending_stops_even_if_old_ledger_closed(self):
  row=self.closed('m3401');(self.base/'m3401/metadata-budget/metadata-ledger.pending').write_bytes(b'')
  with self.assertRaisesRegex(ValueError,'NO_PENDING'):self.e.verify_closed_versions({'sourceIdentity':'source','completed':1,'history':[row]})
 def test_uncommitted_or_modified_ledger_never_credits(self):
  row=self.closed('m3401');q=self.base/'m3401/metadata-budget/metadata-ledger.json';q.write_bytes(q.read_bytes().replace(b'CLOSED',b'FAILED'))
  with self.assertRaisesRegex(ValueError,'LEDGER_SHA'):self.e.verify_closed_versions({'sourceIdentity':'source','completed':1,'history':[row]})
 def test_forged_empty_history_is_refused(self):
  with self.assertRaisesRegex(ValueError,'HISTORY_SHAPE'):self.e.verify_closed_versions({'sourceIdentity':'source','completed':1,'history':[]})
 def test_real_state_marker_writer_and_reader(self):
  with self.e.locked():
   value=self.e.save({'release':'a'*64,'planSHA256':self.e.plan_sha,'mockOnly':True},'0'*64,0)
   observed,_,count=self.e.read();self.assertEqual(observed,value);self.assertEqual(count,1)
   self.assertLessEqual(sum(p.stat().st_blocks*512 for p in self.e.root.iterdir()),C.PROFILE_SNAPSHOT+C.BLOCK)
 def test_enforced_normal_state_profile(self):
  with self.e.locked():
   with self.assertRaisesRegex(ValueError,'CONTROL_RESERVE'):self.e.save({'large':'x'*8192},'0'*64,0)
   self.assertFalse((self.e.root/'intent-0000.json').exists())
 def test_full_state_lifetime_shape_under_normal_bound(self):
  # Real writer enforces actual shape, not this fixture's estimate. Max source
  # history+fixed14owner vector is independently bounded here for regression.
  from aeris_runtime.metadata_budget import OWNERS,CLOSING_OWNERS,CLOSURE
  state=dict(release='a'*64,planSHA256=self.e.plan_sha,mockOnly=False,sourceIdentity='b'*64,remaining={k:v for k,v in OWNERS.items()},closureRemaining=CLOSURE,closingOwners=CLOSING_OWNERS,completed=21,active=None,history=[dict(slot=x['slot'],terminalSHA256='c'*64,ledgerSHA256='d'*64)for x in self.plan['steps']],exportUsedBytes=192*2**20)
  with self.e.locked():
   self.e.save(state,'e'*64,42)
   self.assertLessEqual((self.e.root/'state-0042.json').stat().st_blocks*512,8192)

if __name__=='__main__':unittest.main()
