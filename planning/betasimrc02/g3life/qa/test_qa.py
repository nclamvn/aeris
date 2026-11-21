"""Independent G3LIFE source/lifecycle QA. Fixtures grant no qualification.

Cold fixtures simulate guest OS and preexisting profile/capacity preconditions.
All runner/TAR/command readers/genesis derive/cold consumer remain genuine.
Publisher and failure-capture fixtures use temporary roots and no subprocess.
"""
from pathlib import Path
from types import SimpleNamespace
from contextlib import ExitStack
from unittest.mock import patch
import ast,copy,hashlib,io,json,os,sys,tempfile,unittest
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];STAGE=HERE.parent/'runtime/source'
sys.path[:0]=[str(STAGE),str(ROOT)];sys.dont_write_bytecode=True
os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT)
from planning.betasimrc02.g3life import lifecycle as L,history as H,reader_contract as reader
from planning.betasimrc02.g3life import test_cold_adapter as F
from aeris_runtime import candidate,integrated_release as IR,fresh_contract
def sha(raw):return hashlib.sha256(raw).hexdigest()
def put(path,value):path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes((json.dumps(value,sort_keys=True,separators=(',',':'))+'\n').encode())
def source_owner():
    graph=json.loads((STAGE/'aeris_runtime/assets/product-input-closure.json').read_bytes())
    native=json.loads((ROOT/'evidence/betaandroid01/fresh-native-build01.json').read_bytes())
    p=ROOT/reader.SPEC;raw=p.read_bytes()
    return SimpleNamespace(repo=ROOT,manifest={'productSourceSHA256':graph['pins'],'productInputClosure':graph,'native':{'sourcePins':native['sourcePins']}},spec_path=p,specSHA256=sha(raw),spec=json.loads(raw))

class Source(unittest.TestCase):
    def test_unmocked_eight_real_readers_and_exact_182_origin(self):
        q=reader.rehearse(source_owner());self.assertEqual(len(q['inputs']),8)
        self.assertTrue(q['actualSourcePinAndReadIndex']);self.assertTrue(q['runnerDynamicReplaySourceRead'])
        self.assertFalse(q['actorStarted']);self.assertFalse(q['executionAuthorized'])
        from aeris_runtime.pipeline_contract import require_closed_contract
        p=require_closed_contract();self.assertEqual(p['sourceFiles'],182)
        self.assertTrue(p['allOtherRuntimeGatesStillRequired'])
    def test_cold_guardians_receiver_and_loaded_source_drift_refused(self):
        obj=source_owner();obj.guardian=SimpleNamespace(start=lambda *_:None)
        with patch.object(obj.guardian,'start')as actor,patch.object(reader.protocol,'__file__',str(ROOT/'foreign.py')):
            with self.assertRaisesRegex(ValueError,'MODULE_ORIGIN'):reader.adapter.start_guardian(obj,[])
            actor.assert_not_called()
        obj=source_owner();obj.manifest=copy.deepcopy(obj.manifest);obj.manifest['native']['sourcePins'][reader.RECEIVER]='f'*64
        with self.assertRaises(ValueError):reader.rehearse(obj)
    def test_old_sources_failed122_and_old_escrow_remain_unchanged(self):
        from planning.betasimrc02.g3life import root
        name='evidence/betasim-g3-life/failed-slots-baseline01.json';p=ROOT/name
        q=root.preserved_failed_slot({'pins':{name:sha(p.read_bytes())}})
        self.assertEqual(q['files'],122);self.assertFalse(q['archiveAuthorized']);self.assertFalse(q['retryAuthorized'])
        ledger=json.loads((ROOT/'evidence/betarc01/m2801/metadata-budget/metadata-ledger.json').read_bytes())
        self.assertFalse(ledger['closed']);self.assertEqual(ledger['failureRecords'],1)
        old=sorted((ROOT/'evidence/betarc01/release-g3-merge').glob('state-*.json'))[-1]
        v=json.loads(old.read_bytes());self.assertEqual(v['active']['slot'],'m2801');self.assertEqual(v['completed'],0)
    def test_closed_writers_genuine_memberships_no_future_refund(self):
        v=L.closed_writers();self.assertEqual(v['futureBytes'],0);self.assertTrue(v['actualBytesStillCharged']);self.assertFalse(v['oldEscrowCredit'])
        self.assertEqual({r['root']:r['capBytes']for r in v['roots']},{'evidence/betasim-g3-gate':2*2**20,'evidence/betasim-g3-reader':2**20})
        self.assertTrue(all(r['remainingReserveBytes']==0 for r in v['roots']))
    def test_history_child_uses_original_functions_not_old_writer(self):
        tree=ast.parse(Path(H.__file__).read_bytes());child=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='child')
        # AST-derived callable names, no monkeypatching original gate functions.
        keys={n.func.slice.value for n in ast.walk(child)if isinstance(n,ast.Call)and isinstance(n.func,ast.Subscript)and isinstance(n.func.value,ast.Name)and n.func.value.id=='g'and isinstance(n.func.slice,ast.Constant)}
        self.assertEqual(keys,{'source_identity','policy','require_same_source','anchors','capture_checker','decode','runtime_proof','classify'})
        self.assertNotIn('inspect',keys);self.assertNotIn('write_new',keys)
        source=Path(H.__file__).read_text();self.assertIn('LIFE_HISTORY_LOADED_SOURCE_DRIFT',source);self.assertIn("sys.executable,'-I','-B'",source)
        self.assertIn('OLD_RUNTIME_SOURCE_JOIN',source);self.assertIn('CLEAN_CHILD_RUNTIME',source)

class PhysicalPublisher(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(prefix='codex-tmp-lifeqa-20261109-',dir=HERE);self.addCleanup(t.cleanup);self.tmp=Path(t.name);self.e=self.tmp/'evidence/betasim-g3-life';self.e.mkdir(parents=True)
        self.stack=ExitStack();self.addCleanup(self.stack.close)
        for key,value in [('ROOT',self.tmp),('EVIDENCE',self.e),('LIMIT',65536)]:self.stack.enter_context(patch.object(L,key,value))
    def test_physical_publish_no_overwrite_append_and_all_bytes_charged(self):
        refs=L.publish('one',{'raw.bin':b'raw','result.json':b'{}'})
        self.assertEqual(sha((self.tmp/refs['raw.bin']['path']).read_bytes()),refs['raw.bin']['sha256'])
        before=L.physical(self.e);self.assertGreaterEqual(before,8192)
        with self.assertRaisesRegex(ValueError,'EXCLUSIVE'):L.publish('one',{'raw.bin':b'different'})
        p=self.e/'qa/file';L.write_new(p,b'first');L.write_new(p,b'last',append=True);self.assertEqual(p.read_bytes(),b'firstlast')
        self.assertGreater(L.physical(self.e),before)
        with self.assertRaises(ValueError):L.write_new(p,b'overwrite')
        with patch.object(L,'LIMIT',L.physical(self.e)):
            with self.assertRaisesRegex(ValueError,'CUMULATIVE'):L.publish('blocked',{'raw':b'x'})
        self.assertFalse((self.e/'blocked').exists())
    def test_alias_hardlink_special_path_and_concurrent_writer_refused(self):
        outside=self.tmp/'outside';outside.write_bytes(b'original');(self.e/'alias').symlink_to(outside)
        with self.assertRaisesRegex(ValueError,'ALIAS'):L.physical(self.e)
        (self.e/'alias').unlink();os.link(outside,self.e/'linked')
        with self.assertRaisesRegex(ValueError,'HARDLINK'):L.physical(self.e)
        (self.e/'linked').unlink()
        with L.locked():
            with self.assertRaises(BlockingIOError):L.publish('busy',{'raw':b'x'})
        self.assertFalse((self.e/'busy').exists())
    def test_failure_prefix_honest_primary_survives_capture_quota_failure(self):
        raw=b'x'*(2*2**20);trace={'buffers':{'stdout':raw,'stderr':b'e'*6000},'observed':{'stdout':len(raw),'stderr':6000},'digests':{'stdout':hashlib.sha256(raw),'stderr':hashlib.sha256(b'e'*6000)},'pid':17,'exit':9}
        def fail(graph,observed):observed.update(trace);raise ValueError('PRIMARY_REAL_FAILURE')
        with patch.object(H,'_run',fail):
            with self.assertRaisesRegex(ValueError,'PRIMARY_REAL_FAILURE'):H.run({})
        report=json.loads(next(self.e.rglob('failure.json')).read_bytes());self.assertFalse(report['captureComplete']);self.assertFalse(report['acceptance'])
        self.assertEqual(report['streams']['stdout']['observedBytes'],len(raw));self.assertEqual(report['streams']['stdout']['retainedPrefixBytes'],16384)
        self.assertEqual(report['streams']['stdout']['observedPrefixSHA256'],sha(raw))
        self.assertEqual(report['streams']['stderr']['retainedPrefixBytes'],4096)
        with patch.object(H,'_run',fail),patch.object(L,'publish',side_effect=OSError('QUOTA_FAIL')):
            with self.assertRaisesRegex(ValueError,'PRIMARY_REAL_FAILURE')as ctx:H.run({})
        self.assertTrue(any('FAILURE_CAPTURE_SECONDARY' in n for n in ctx.exception.__notes__))

class ColdConsumer(unittest.TestCase):
    def fixture(self):
        fixture=F.CompleteAdapterCold();fixture.setUp();self.addCleanup(fixture.doCleanups)
        o=fixture.owner;repo=fixture.temp_root;o.root=repo/'evidence/betarc01/m3001';o.root.mkdir(parents=True);o.case['device'].root=o.root/'sessions'/IR.config()['steps'][0]['run']/'android-api'
        baseline={'fixture':'bounded-mock-profile-baseline'};launch={'fixture':'bounded-mock-launch'};pre={'candidateSHA256':o.digest,'specSHA256':o.specSHA256}
        for name,value in [('avd-baseline.json',baseline),('guardian/launch.json',launch),('reports/fresh-pre-guardian.json',pre)]:put(o.root/name,value)
        hashes=tuple(sha((o.root/name).read_bytes())for name in ('avd-baseline.json','guardian/launch.json','reports/fresh-pre-guardian.json'))
        graph=IR.config();spec=repo/graph['profileSpec'];spec.parent.mkdir(parents=True);spec.write_bytes(o.spec_path.read_bytes())
        source_proof=reader.rehearse(o)
        with patch.object(reader,'rehearse',return_value=source_proof),patch.object(F.package_device01,'ReadOnlyPackageDevice',F.FakeOSDevice),patch.object(candidate,'load',return_value=o.manifest),patch.object(F.adapter,'require_fresh_capacity',return_value={}),patch.object(F.adapter,'verify_owned_profile',return_value=hashes):
            result=F.adapter.run_owned(o,F.NONCE,code_uid=F.UID,open_activity=False)
        return fixture,o,repo,result
    def test_actual_genesis_raw_readers_and_cold_consumer_no_flag_only_stub(self):
        fixture,o,repo,result=self.fixture()
        # Genuine genesis_anchor replays all32originals, bootstrapauthorization,
        # TAR andprofile/boot joins. Only source/candidate/namespace lookup is a
        # mockfixture; no precomputedgenesis result is injected.
        with patch.object(IR,'repository',return_value=repo),patch.object(IR,'bound_candidate',return_value=(o.candidate,o.digest,o.manifest)):
            genesis=IR.genesis_anchor();self.assertEqual(genesis['originalCommands'],32)
            checked=fresh_contract.verify_fresh_cold_close(o,result)
        self.assertTrue(checked['coldGenesisVerified']);self.assertFalse(checked['activityReady']);self.assertFalse(checked['activityPermitCreated'])
        F.CompleteAdapterCold.assert_cold(fixture,result)
        for key in ('activityReady','activityPermitCreated','authorityRestorable','flightAcceptance'):
            bad=copy.deepcopy(result);bad[key]=True
            with self.assertRaisesRegex(ValueError,'COLD_NO_ACTIVITY'):fresh_contract.verify_fresh_cold_close(o,bad)
        extra={**result,'activityCommandRef':{}}
        with self.assertRaisesRegex(ValueError,'EXACT_COLD_TERMINAL_SHAPE'):fresh_contract.verify_fresh_cold_close(o,extra)
    def test_328ms_only_cold_permit_path_still_250ms_refuses(self):
        fixture=F.CompleteAdapterCold();fixture.setUp();self.addCleanup(fixture.doCleanups)
        result=fixture.invoke(fault='post_tar_delay');fixture.assert_cold(result)
        fixture=F.CompleteAdapterCold();fixture.setUp();self.addCleanup(fixture.doCleanups)
        with self.assertRaisesRegex(ValueError,'PRE_ACTIVITY_FRESHNESS_250MS'):fixture.invoke(opened=True,fault='post_tar_delay')
        self.assertEqual(F.FakeOSDevice.current.activities,0)

class RemainingEscrow(unittest.TestCase):
    def test_genuine_remaining_accounting_rejects_active_wrong_order_and_tamper(self):
        from planning.betasimrc02.g3life import admission,test_runtime
        from aeris_runtime import metadata_campaign as MC,metadata_budget as MB
        with tempfile.TemporaryDirectory(prefix='codex-tmp-life-escrowqa-20261109-',dir=HERE)as tmp:
            repo,scope,release,v,h,esc,o,local=test_runtime.RemainingEscrow().fixture(tmp)
            initial=sum(MB.OWNERS.values())+MB.CLOSURE+21*MB.LEDGER+MC.CONTROL
            self.assertEqual(len(MB.OWNERS),14)
            with patch.object(admission,'ROOT',repo),patch.object(IR,'metadata_root',return_value=release),patch.object(MC,'metadata_root',return_value=release),patch.object(IR,'bound_candidate',return_value=(repo/h,h,{})):
                with self.assertRaisesRegex(ValueError,'ACTIVE_FAILED_OR_UNCERTAIN'):admission._remaining_future('sdk-first',0,initial)
                # Source-only synthetic normalclosed terminal tests the escrow
                # state machine; it is not proof of actual SDK closure.
                local['remaining']['dto']-=65536
                terminal={'candidateSHA256':h,'primaryFailure':None,'status':'NORMALLY_CLOSED','authorityRestored':False}
                put(o/'reports/owner-terminal.json',terminal);raw=(o/'reports/owner-terminal.json').read_bytes()
                (o/'metadata-budget/metadata-ledger.json').write_bytes(MB.encoded(local))
                esc.commit_closed(o.name,local,sha(raw))
                expected=MC.future_preview(v['steps'][1]['slot'],1234)
                actual,reason=admission._remaining_future('sdk-first',1234,initial)
                self.assertEqual(actual,expected['futureBytes']);self.assertLess(actual,initial)
                self.assertEqual(expected['globalCapBytes'],100*2**20)
                self.assertEqual(reason,'CURRENT_RELEASE_COMMITTED_CLOSED_LEDGER_AND_ESCROW_ONLY')
                for role in ('fresh-install','sdk-second'):
                    with self.assertRaisesRegex(ValueError,'ROLE_ORDER'):admission._remaining_future(role,1234,initial)
                local['failed']='ambiguous';(o/'metadata-budget/metadata-ledger.json').write_bytes(MB.encoded(local))
                with self.assertRaisesRegex(ValueError,'CLOSED_ORIGINAL_SHA'):admission._remaining_future('sdk-first',1234,initial)
                with patch.object(IR,'bound_candidate',return_value=(repo/('b'*64),'b'*64,{})):
                    with self.assertRaises(ValueError):admission._remaining_future('sdk-first',1234,initial)
    def test_closed_seal_drift_refuses_no_diagnostic_future_credit(self):
        with patch.object(L,'SEAL_SHA','f'*64):
            with self.assertRaisesRegex(ValueError,'SOURCE_HELD_CLOSED_SEAL'):L.closed_writers()

if __name__=='__main__':unittest.main()
