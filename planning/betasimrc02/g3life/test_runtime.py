"""Focused cold lifecycle and real escrow/diagnostic accounting checks; no actors."""
from pathlib import Path
import contextlib,hashlib,json,os,sys,tempfile,unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT);sys.dont_write_bytecode=True
sys.path[:0]=[str(HERE/'runtime/source'),str(ROOT)]
from planning.betasimrc02.g3life import derive,admission,lifecycle,history
class Source(unittest.TestCase):
 def test_exact182_eight_changes_and_immutable_base(self):
  d=json.loads((HERE/'derivation01.json').read_bytes());self.assertEqual(d['sourceFiles'],182);self.assertEqual(set(d['changedFiles']),derive.CHANGED)
  for name,h in d['baseSourceSHA256'].items():self.assertEqual(hashlib.sha256((derive.BASE/Path(*Path(name).parts[1:])).read_bytes()).hexdigest(),h)
  for name,h in d['sourceSHA256'].items():self.assertEqual(hashlib.sha256((HERE/'runtime/source'/name).read_bytes()).hexdigest(),h)
 def test_cap_and_all21_shapes_safety_unchanged(self):
  from aeris_runtime.integrated_release import config
  from aeris_runtime.pipeline_contract import artifact_cap_contract,metadata_cap_contract,require_closed_contract
  old=json.loads((derive.BASE/'assets/integrated-release.json').read_bytes());new=config()
  for k in ('guards','artifactCapBytes','metadataCapBytes','repairReserve','automaticRetries','automaticArchive','authorityRestorable'):self.assertEqual(new[k],old[k])
  for a,b in zip(old['steps'],new['steps']):
   for k in set(a)-{'slot','run'}:self.assertEqual(a[k],b[k])
   self.assertTrue(b['slot'].startswith(('m30','g9')))
  self.assertEqual(artifact_cap_contract()['capBytes'],40*2**20);self.assertEqual(metadata_cap_contract()['capBytes'],100*2**20);self.assertEqual(require_closed_contract()['sourceFiles'],182)
 def test_exact_cold_terminal_shape_rejects_without_raw_replay(self):
  from aeris_runtime import fresh_contract,release_plan_h13
  from types import SimpleNamespace
  owner=SimpleNamespace(root=ROOT/'evidence/betarc01/m3001')
  valid={'initial':{},'coldGenesisVerified':True,'activityReady':False,'activityStarted':False,'activityPermitCreated':False,'authorityRestorable':False,'flightAcceptance':False}
  for changed in ({**valid,'activityReady':True},{**valid,'activityPermitCreated':True},{**valid,'authorityRestorable':True},{**valid,'extra':'permit'}):
   with self.subTest(proof=changed),self.assertRaises(ValueError):fresh_contract.verify_fresh_cold_close(owner,changed)
 def test_old_actual_roots_seal_verified_no_credit(self):
  value=lifecycle.closed_writers();self.assertEqual(value['futureBytes'],0);self.assertFalse(value['oldEscrowCredit'])
  self.assertEqual({x['root']for x in value['roots']},set(lifecycle.CLOSED));self.assertTrue(all(x['allocatedBytes']>0 and x['remainingReserveBytes']==0 for x in value['roots']))
 def test_history_actual_positive_path_has_no_old_writer(self):
  raw=(HERE/'history.py').read_text();self.assertIn("g['capture_checker'](value)",raw);self.assertIn("g['classify'](report,value,runtime)",raw)
  import ast
  calls=[n for n in ast.walk(ast.parse(raw))if isinstance(n,ast.Call)]
  self.assertFalse(any(isinstance(n.func,ast.Subscript)and isinstance(n.func.slice,ast.Constant)and n.func.slice.value in ('inspect','write_new')for n in calls))
class Diagnostics(unittest.TestCase):
 def test_exclusive_append_actual_physical_cap_and_no_overwrite(self):
  with tempfile.TemporaryDirectory(prefix='mock-diagnostic-',dir=HERE)as tmp:
   root=Path(tmp);e=root/'evidence';e.mkdir()
   with patch.object(lifecycle,'ROOT',root),patch.object(lifecycle,'EVIDENCE',e):
    p=e/'first.log';lifecycle.write_new(p,b'original');lifecycle.write_new(p,b'next',append=True);self.assertEqual(p.read_bytes(),b'originalnext')
    with self.assertRaisesRegex(ValueError,'NO_RETRY'):lifecycle.write_new(p,b'replace')
    before=p.read_bytes()
    with self.assertRaisesRegex(ValueError,'CUMULATIVE'):lifecycle.write_new(e/'oversize',b'x'*lifecycle.LIMIT)
    self.assertEqual(p.read_bytes(),before);self.assertFalse((e/'oversize').exists())
 def test_failure_prefix_keeps_primary_and_quota_secondary(self):
  def fail(graph,trace):
   raw=b'x'*(2**20+10);trace.update(buffers={'stdout':raw,'stderr':b'e'*9000},observed={'stdout':len(raw),'stderr':9000},digests={'stdout':hashlib.sha256(raw),'stderr':hashlib.sha256(b'e'*9000)});raise RuntimeError('original-oversize')
  with patch.object(history,'_run',side_effect=fail),patch.object(lifecycle,'publish')as pub:
   with self.assertRaisesRegex(RuntimeError,'original-oversize'):history.run({})
   files=pub.call_args.args[1];self.assertEqual(len(files['stdout.prefix']),16384);self.assertEqual(len(files['stderr.prefix']),4096);self.assertLess(len(files['failure.json']),4096)
   self.assertFalse(json.loads(files['failure.json'])['captureComplete'])
  with patch.object(history,'_run',side_effect=fail),patch.object(lifecycle,'publish',side_effect=ValueError('quota-full')):
   try:history.run({})
   except RuntimeError as e:self.assertTrue(any('quota-full'in n for n in e.__notes__))
   else:self.fail('primary swallowed')
class RemainingEscrow(unittest.TestCase):
 def fixture(self,tmp):
  from aeris_runtime import integrated_release,metadata_campaign,metadata_budget
  root=Path(tmp);scope=root/'evidence/betarc01';scope.mkdir(parents=True);release_root=scope/'release-g3-life';v=integrated_release.config();h='a'*64
  identity=metadata_budget.MetadataBudget.source_identity(None);esc=metadata_campaign.Escrow(release_root,h,v)
  slot=v['steps'][0]['slot'];owner=scope/slot;(owner/'reports').mkdir(parents=True);(owner/'metadata-budget').mkdir()
  claim=esc.claim(slot,0,identity)
  local={'closed':True,'failed':None,'inFlight':{},'leaseActors':{},'sourceIdentity':identity,'remaining':dict(claim['remaining']),'closureRemaining':claim['closureRemaining'],'closingOwners':claim['closingOwners'],'releaseEscrow':{'release':h,'slot':slot,'root':str(release_root),'planSHA256':claim['planSHA256']},'exports':{}}
  return root,scope,release_root,v,h,esc,owner,local
 def test_genuine_committed_remaining_and_active_refusal_no_old_refund(self):
  from aeris_runtime import integrated_release,metadata_campaign,metadata_budget
  with tempfile.TemporaryDirectory(prefix='mock-escrow-',dir=HERE)as tmp:
   root,scope,r,v,h,esc,owner,local=self.fixture(tmp)
   with patch.object(admission,'ROOT',root),patch.object(integrated_release,'metadata_root',return_value=r),patch.object(metadata_campaign,'metadata_root',return_value=r),patch.object(integrated_release,'bound_candidate',return_value=(root/h,h,{})):
    with self.assertRaisesRegex(ValueError,'ACTIVE_FAILED_OR_UNCERTAIN'):admission._remaining_future('sdk-first',0,999)
    local['remaining']['dto']-=65536;terminal=json.dumps({'candidateSHA256':h,'primaryFailure':None,'status':'NORMALLY_CLOSED','authorityRestored':False}).encode();(owner/'reports/owner-terminal.json').write_bytes(terminal)
    (owner/'metadata-budget/metadata-ledger.json').write_bytes(metadata_budget.encoded(local))
    esc.commit_closed(owner.name,local,hashlib.sha256(terminal).hexdigest())
    initial=sum(metadata_budget.OWNERS.values())+metadata_budget.CLOSURE+21*metadata_budget.LEDGER+metadata_campaign.CONTROL
    future,why=admission._remaining_future('sdk-first',0,initial);self.assertLess(future,initial);self.assertEqual(why,'CURRENT_RELEASE_COMMITTED_CLOSED_LEDGER_AND_ESCROW_ONLY')
    with self.assertRaisesRegex(ValueError,'ROLE_ORDER'):admission._remaining_future('sdk-second',0,initial)
    local['failed']='cannot-refund';(owner/'metadata-budget/metadata-ledger.json').write_bytes(metadata_budget.encoded(local))
    with self.assertRaisesRegex(ValueError,'CLOSED_ORIGINAL_SHA'):admission._remaining_future('sdk-first',0,initial)
if __name__=='__main__':unittest.main()
