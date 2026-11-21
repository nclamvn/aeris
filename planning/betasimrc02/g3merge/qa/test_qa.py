"""Independent new-derivation checks. No APK, emulator, profile or real Popen.

Fixture seams: OS child/pipe surface, mock-only ledger paths, synthetic source
owner for cold real-reader rehearsal, metadata temporary repository only. All
source_pin/read_index, Android command core, OnceStore and escrow code are real.
"""
from pathlib import Path
from types import SimpleNamespace
from contextlib import ExitStack
from unittest.mock import patch
import ast,copy,hashlib,importlib,json,os,shlex,sys,tempfile,threading,time,unittest

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
STAGE=HERE.parent/'runtime/source'
sys.path[:0]=[str(STAGE),str(ROOT)]
sys.dont_write_bytecode=True
os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT)
from planning.betasimrc02.g3merge import reader_contract as reader,root
from aeris_runtime import android as A
from aeris_runtime.metadata_budget import MetadataBudget
from aeris_runtime.once_reader import read_ref,read_receipts
from aeris_runtime.native17 import AndroidDomain17,ADMIN_ACTION,ADMIN_COMPONENT
from aeris_runtime.g3_device import G3NativeDevice
from planning.betarc01.diagnostics.package_device01 import ReadOnlyPackageDevice

def sha(raw):return hashlib.sha256(raw).hexdigest()
def owner():
    graph=json.loads((STAGE/'aeris_runtime/assets/product-input-closure.json').read_bytes())
    native=json.loads((ROOT/'evidence/betaandroid01/fresh-native-build01.json').read_bytes())
    path=ROOT/reader.SPEC;raw=path.read_bytes()
    return SimpleNamespace(repo=ROOT,manifest={'label':'independent-source-only',
        'productSourceSHA256':graph['pins'],'productInputClosure':graph,
        'native':{'sourcePins':native['sourcePins']}},spec_path=path,
        specSHA256=sha(raw),spec=json.loads(raw))

def fresh_class():
    adapter=importlib.import_module('planning.betasimrc02.g3merge.bootstrap.guarded_transport')
    tree=ast.parse(Path(adapter.__file__).read_bytes())
    run=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='run_owned')
    cls=next(n for n in run.body if isinstance(n,ast.ClassDef)and n.name=='Device')
    ns=dict(vars(adapter));ns['ReadOnlyPackageDevice']=ReadOnlyPackageDevice
    exec(compile(ast.Module(body=[cls],type_ignores=[]),adapter.__file__,'exec'),ns)
    return ns['Device']

class Peer:
    def __init__(self,replies):self.replies=list(replies);self.argv=[];self.children=[]
    def __call__(self,argv,**kwargs):
        self.argv.append(argv)
        if not self.replies:raise AssertionError('UNEXPECTED_OS_DISPATCH')
        out,err,code=self.replies.pop(0);streams=[]
        for raw in (out,err):
            if len(raw)>4096:raise AssertionError('FIXTURE_PIPE_ATOMIC_SIZE')
            r,w=os.pipe();os.write(w,raw);os.close(w);streams.append(os.fdopen(r,'rb',buffering=0))
        child=SimpleNamespace(stdout=streams[0],stderr=streams[1],returncode=code,
            poll=lambda:code,wait=lambda **kw:code,terminate=lambda:None,kill=lambda:None)
        self.children.append(child);return child
    def closed(self):return all(p.stdout.closed and p.stderr.closed for p in self.children)

class NewSource(unittest.TestCase):
    def test_exact_three_token_fix_and_all_inherited_selected_command_cores(self):
        old=ROOT/'evidence/nativejournal17/candidates/535ff2a631b20d4c6c0943da6513961a17579bfc0791a9b38dab988c1a6b73da/source/aeris_runtime/android.py'
        before=old.read_bytes();after=(STAGE/'aeris_runtime/android.py').read_bytes()
        self.assertEqual(before.count(b'__name__in('),3)
        self.assertEqual(after,before.replace(b'__name__in(',b'__name__ in ('))
        self.assertEqual(sha(after),'7b03ee78af2dca044b9f63c6f5b9fcaeda7d82283ab4bbdc9c0a8e23d15f60df')
        for cls in (AndroidDomain17,G3NativeDevice,ReadOnlyPackageDevice,fresh_class()):
            self.assertIn(A.AndroidDevice,cls.__mro__)
            self.assertIs(cls.command,A.AndroidDevice.command);self.assertIs(cls._command,A.AndroidDevice._command)
        for name,m in sys.modules.items():
            if name.startswith('aeris_runtime.')and getattr(m,'__file__',None):
                self.assertTrue(Path(m.__file__).is_relative_to(STAGE),name)

    def test_all_active_caps_and_exact_boundaries(self):
        from aeris_runtime import candidate,host_health,monitor,emulator,preview10,integrated_release,policy,pipeline_contract
        cap=40*2**20
        self.assertEqual(candidate.CAP,cap)
        for module in (host_health,monitor,emulator,preview10):self.assertEqual(module.ARTIFACT_CAP,cap)
        self.assertTrue(candidate.artifact_cap_admitted(32*2**20+1))
        self.assertTrue(candidate.artifact_cap_admitted(cap));self.assertFalse(candidate.artifact_cap_admitted(cap+1))
        self.assertFalse(candidate.artifact_cap_admitted(True));self.assertFalse(candidate.artifact_cap_admitted(-1))
        self.assertEqual(integrated_release.config()['artifactCapBytes'],cap)
        for seconds in (180,760,1960):
            self.assertEqual(policy.case_budget(64*2**30,seconds)['categories']['newIsolatedAPKAndArchiveReserve'],cap)
        self.assertTrue(pipeline_contract.require_closed_contract()['allOtherRuntimeGatesStillRequired'])
        pipeline_contract.artifact_cap_contract()

    def test_plan_identity_only_changed_and_failed_membership_originals(self):
        from aeris_runtime.integrated_release import config
        new=config();old=json.loads((ROOT/'planning/betasimrc02/g3reader/runtime/source/aeris_runtime/assets/integrated-release.json').read_bytes())
        for key in ('guards','metadataCapBytes','repairReserve','automaticRetries','automaticArchive','authorityRestorable','format','version'):
            self.assertEqual(new[key],old[key],key)
        self.assertEqual(new['metadataRoot'],'evidence/betarc01/release-g3-merge')
        self.assertEqual(new['profileHome'],'.local/betaintegrated01/betasim-g3-merge')
        self.assertEqual(len(new['steps']),21)
        for before,after in zip(old['steps'],new['steps']):
            for key in before.keys()-{'slot','run'}:self.assertEqual(before[key],after[key],key)
            self.assertTrue(after['slot'].startswith(('m28','g7')));self.assertIn('-mrg-',after['run'])
        p=ROOT/'evidence/betasim-g3-reader/merge04/failed-slots-baseline01.json'
        proof=root.preserved_failed_slot({'pins':{str(p.relative_to(ROOT)):sha(p.read_bytes())}})
        self.assertEqual(proof['slots'],{'m2601':38,'m2701':38});self.assertEqual(proof['files'],76)
        self.assertFalse(proof['archiveAuthorized']);self.assertFalse(proof['retryAuthorized'])

    def test_bootstrap_accepts_40_not_32_and_keeps_all_original_guards(self):
        from planning.betasimrc02.g3merge.bootstrap import admission
        from aeris_runtime.policy import case_budget
        short=case_budget(64*2**30,180)
        proof=admission.assess_resources(short,40*2**20,{'AC':True,'batteryPercent':100})
        self.assertEqual(proof['blockers'],[])
        self.assertIn('FRESH_ARTIFACT_POOL_OVER_40_MIB',admission.assess_resources(short,40*2**20+1,{'AC':True,'batteryPercent':100})['blockers'])
        self.assertEqual((admission.SLOT,admission.FRESH_METADATA_CAP,short['floorBytes']),('m2801',100*2**20,10*2**30))
        bad=copy.deepcopy(short);bad['floorBytes']-=1
        with self.assertRaisesRegex(ValueError,'ORIGINAL_GUARDS'):admission.assess_resources(bad,0,{'AC':True,'batteryPercent':100})

    def test_real_helper_pins_and_cumulative_pool_above32_boundary(self):
        from aeris_runtime import product_inputs,candidate
        graph=owner().manifest['productInputClosure']
        with patch.object(candidate,'allocated_artifact_union',return_value=40*2**20):
            result=product_inputs.charged_artifacts(ROOT,graph['readInputs'],graph['pins'])
        self.assertEqual(len(result),2)
        # Historical helper-build classification remains original pinned text;
        # cumulative enforcement is tested at the actual current40MiB boundary.
        for row in result.values():self.assertIn('ALREADY_CHARGED_NOT_READONLY_EXEMPTION',row['classification'])
        with patch.object(candidate,'allocated_artifact_union',return_value=40*2**20+1):
            with self.assertRaisesRegex(ValueError,'CUMULATIVE_ARTIFACT40M'):
                product_inputs.charged_artifacts(ROOT,graph['readInputs'],graph['pins'])

class AccountingAndRole(unittest.TestCase):
    def test_inventory_actual_failed76_escrows_diagnostics_and_next_slot(self):
        from aeris_runtime import inventory,product_inputs,history_storage,input_roles10,integrated_release
        # Synthetic filesystem only: constructor, registry, role lookup, fd walk,
        # inode allocation, aggregation and refusal logic are genuine new code.
        with tempfile.TemporaryDirectory(prefix='codex-tmp-merge-inventory-20261109-',dir=HERE)as d,ExitStack()as s:
            repo=Path(d);scope=repo/'evidence/betarc01';scope.mkdir(parents=True)
            planning=repo/'planning/betarc01';planning.mkdir(parents=True)
            avd=repo/'avd';avd.mkdir()
            for n in ('aeris_runtime','native/mission-runtime','native/betasim-integrated01','native/betasim-application09'):(repo/n).mkdir(parents=True)
            contract=repo/'closure.json';contract.write_text(json.dumps({'pins':{'selected.txt':'fixture-size-only'}}))
            (repo/'selected.txt').write_bytes(b'bound source')
            for slot in ('m2601','m2701'):
                p=scope/slot;p.mkdir()
                for n in range(38):(p/f'original-{n:02}.json').write_bytes(f'{slot}-{n}'.encode())
            # Closed install storage is a mock-only metadata fixture, not install
            # acceptance or execution credit. Its current bytes must be counted.
            for slot in ('m2801','release-g3-live','release-g3-reader','release-g3-merge'):
                p=scope/slot;p.mkdir();(p/'retained.json').write_bytes(slot.encode())
            for n in ('betasim-g3-gate','betasim-g3-reader','betasim-g3-command'):
                p=repo/'evidence'/n;p.mkdir();(p/'old-proof').write_bytes(n.encode())
            p=repo/'evidence/betasim-g3-reader/merge04/qa';p.mkdir(parents=True);(p/'current-proof').write_bytes(b'current')
            baseline={'format':'aeris-runtime-avd-baseline','version':1,'path':str(avd),'observedHostNs':time.monotonic_ns(),'allocatedBytes':0,'fileAllocations':{},'growthPolicy':'SUM_POSITIVE_PER_PATH_DEVICE_INODE_NO_CONTRACTION_OFFSET'}
            for target,name,value in [(inventory,'repository',lambda:repo),(history_storage,'history_roots',lambda *_:()),(input_roles10,'inputs',lambda **_:[]),(inventory,'artifact_roots',lambda *_:()),(inventory,'allocated_artifact_union',lambda *_:0)]:s.enter_context(patch.object(target,name,value))
            s.enter_context(patch.object(product_inputs,'CONTRACT',contract))
            next_slot=integrated_release.roles()['sdk-first']['slot'];self.assertEqual(next_slot,'m2802')
            q=inventory.Inventory(scope/next_slot,planning,avd,baseline,preview=True)()
            expected=sum(p.stat().st_blocks*512 for p in repo.rglob('*')if p.is_file()and p!=contract)
            self.assertEqual(q['metadataBytes'],expected);self.assertEqual(q['historicalMetadataBytesDisclosedNotCurrentQuota'],0)
            with self.assertRaisesRegex(ValueError,'PREVIEW_NO_EXISTING_SLOT'):inventory.Inventory(scope/'m2801',planning,avd,baseline,preview=True)
            (scope/'release-arbitrary').mkdir()
            with self.assertRaisesRegex(ValueError,'UNDECLARED_PRELUDE_ROOT'):inventory.Inventory(scope/next_slot,planning,avd,baseline,preview=True)()

    def test_role_admission_all21_forward_exact_unused_slot_and_original_reserve(self):
        from planning.betasimrc02.g3merge import admission
        from aeris_runtime import inventory,integrated_release
        for name,row in integrated_release.roles().items():
            seen=[]
            class Record(inventory.Inventory):
                def __init__(self,evidence,*args,**kwargs):seen.append(Path(evidence).name);raise ValueError('QA_STOP_NO_ACTOR')
            with self.subTest(role=name),patch.object(inventory,'Inventory',Record),patch.object(admission,'allocated_artifact_union',return_value=34*2**20):
                q=admission._whole_release(name)
            self.assertEqual(seen,[row['slot']]);self.assertEqual(q['previewSlot'],row['slot']);self.assertEqual(q['artifactVersionReserveBytes'],6*2**20)
            self.assertTrue(q['artifactWholeAdmitted']);self.assertFalse(q['metadataSourceInventoryAdmitted'])
        for name in (None,'m2801','bad-role'):
            with self.assertRaisesRegex(ValueError,'DECLARED_ROLE'):admission._whole_release(name)

    def test_old_apk_receipt_and_current_spec_are_pinned_and_no_implicit_genesis(self):
        from aeris_runtime import integrated_release
        native=ROOT/'evidence/betaandroid01/fresh-native-build01.json'
        self.assertEqual(sha(native.read_bytes()),'6be6215e2af4c6da1211bd26c9e8f6005493094792000d6451e8f194bf2b1971')
        # Source-only current namespace has no original install result. Reading
        # genesis must fail instead of inheriting old install/candidate credit.
        with patch.object(integrated_release,'bound_candidate',return_value=(ROOT/'none','a'*64,{})):
            with self.assertRaisesRegex(ValueError,'ACTUAL_INSTALL_ORIGINALS_REQUIRED'):integrated_release.genesis_anchor()

class RealReaders(unittest.TestCase):
    def test_actual_eight_reads_and_dynamic_replay_before_any_actor(self):
        q=reader.rehearse(owner())
        self.assertEqual(q['status'],'PASS_REAL_READERS_NOT_ANDROID_QUALIFICATION')
        self.assertEqual(len(q['inputs']),8);self.assertTrue(q['actualSourcePinAndReadIndex'])
        self.assertTrue(q['runnerDynamicReplaySourceRead']);self.assertFalse(q['actorStarted']);self.assertFalse(q['executionAuthorized'])
    def test_loaded_origin_replaced_function_and_literal_drift_rejected(self):
        with patch.object(reader.protocol,'__file__',str(ROOT/'foreign.py')):
            with self.assertRaisesRegex(ValueError,'MODULE_ORIGIN'):reader.rehearse(owner())
        with patch.object(reader.adapter,'source_pin',lambda *_:b'not-original'):
            with self.assertRaises(ValueError):reader.rehearse(owner())
        with patch.object(reader.admission,'SLOT','m2601'):
            with self.assertRaisesRegex(ValueError,'LITERAL_DRIFT|UNCHANGED_SOURCE_GUARDS_NEW_SLOT'):reader.rehearse(owner())
    def test_omitted_registry_and_wrong_native_or_spec_pins_rejected(self):
        with patch.object(reader,'MODULES',reader.MODULES[:-1]):
            with self.assertRaises(ValueError):reader.rehearse(owner())
        obj=owner();obj.manifest=copy.deepcopy(obj.manifest);obj.manifest['native']['sourcePins'][reader.RECEIVER]='f'*64
        with self.assertRaisesRegex(ValueError,'NATIVE|RECEIVER'):reader.rehearse(obj)
        obj=owner();obj.specSHA256='f'*64
        with self.assertRaisesRegex(ValueError,'SPEC'):reader.rehearse(obj)
    def test_guardian_before_start_real_reader_rejection(self):
        obj=owner();obj.guardian=SimpleNamespace(start=lambda *_:None)
        with patch.object(obj.guardian,'start')as actor,patch.object(reader.protocol,'__file__',str(ROOT/'foreign.py')):
            with self.assertRaisesRegex(ValueError,'MODULE_ORIGIN'):reader.adapter.start_guardian(obj,[])
            actor.assert_not_called()
    def test_root_rejects_real_reader_origin_before_history_profile_or_execution(self):
        from aeris_runtime import candidate,entry,release_plan_h13
        from planning.betasimrc02.g3merge import profile
        obj=owner();selected=ROOT/'evidence/nativejournal17/candidates'/('a'*64)
        args=[str(HERE.parent/'root.py'),'--candidate',str(selected),'--candidate-sha','a'*64,'--role','fresh-install']
        # Candidate-load and module-root seams describe source-only proposal.
        # All selected graph validation, contract and eight real readers remain.
        with patch.object(sys,'argv',args),patch.object(candidate,'load',return_value=obj.manifest),patch.object(entry,'module_origin_receipt',return_value={}),patch.object(reader.protocol,'__file__',str(ROOT/'foreign.py')),patch.object(root,'historical_gate')as history,patch.object(profile,'provision')as provision,patch.object(root.runpy,'run_path')as dispatch,patch.object(release_plan_h13,'require_execution')as authority,patch.object(root.subprocess,'Popen')as process:
            with self.assertRaisesRegex(ValueError,'MODULE_ORIGIN'):root.main()
            for actor in (history,provision,dispatch,authority,process):actor.assert_not_called()
    def test_old_candidate_cannot_satisfy_new_reader_or_actor_scope(self):
        from aeris_runtime import candidate,entry
        old=ROOT/'evidence/nativejournal17/candidates/535ff2a631b20d4c6c0943da6513961a17579bfc0791a9b38dab988c1a6b73da'
        # Readonly historical load is allowed; activation requires exact loaded
        # runtime origin and the selected new reader graph, which both reject.
        manifest=candidate.load(old,old.name)
        with self.assertRaisesRegex(RuntimeError,'RUNTIME_ORIGIN'):entry.module_origin_receipt(old)
        obj=owner();obj.manifest=manifest
        with self.assertRaises(ValueError):reader.rehearse(obj)

class CommandCore(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory(prefix='codex-tmp-mergeqa-20261109-',dir=HERE)
        self.addCleanup(temp.cleanup);self.tmp=Path(temp.name)
    def make(self,name='case',cls=None,now=time.monotonic_ns):
        p=self.tmp/name/'evidence/betarc01/m2801';p.mkdir(parents=True)
        b=MetadataBudget(p/'metadata-budget',lambda:{'metadataBytes':0},mock=True,free=lambda:64*2**30)
        from aeris_runtime import metadata_campaign as campaign,integrated_release
        original=campaign.Escrow;shared=p.parent/'release-g3-merge'
        with ExitStack()as s:
            s.enter_context(patch.object(campaign,'Escrow',side_effect=lambda root,release,plan:original(root,release,plan,mock=True)))
            s.enter_context(patch.object(campaign,'metadata_root',return_value=shared))
            s.enter_context(patch.object(integrated_release,'metadata_root',return_value=shared))
            s.enter_context(patch.object(integrated_release,'bound_candidate',return_value=(None,'a'*64,None)))
            b.admit()
        adb=json.loads((ROOT/reader.SPEC).read_bytes())['ADB']
        return b,(cls or A.AndroidDevice)(adb,'emulator-5582',p/'sessions/qa/android-api',budget=b,observer_tag='AERIS_PRODUCT_STATUS',now=now)
    def receipt(self,d):
        row=json.loads(read_ref(d.root,d.last_command_ref));self.assertEqual(row,d.last_command)
        self.assertEqual(read_receipts(d.root,'command')[-1],row);return row
    def test_all_three_repaired_sites_actual_spec_path_and_original_receipts(self):
        _,d=self.make();peer=Peer([(b'0\n',b'',0)]);seen=set();filename=str(STAGE/'aeris_runtime/android.py')
        def trace(frame,event,arg):
            if event=='line'and frame.f_code.co_filename==filename:seen.add(frame.f_lineno)
            return trace
        prev=sys.gettrace()
        try:
            sys.settrace(trace)
            with patch.object(A.subprocess,'Popen',peer):out=d.command(['shell','id','-u'],deadline_ns=time.monotonic_ns()+10**9)
        finally:sys.settrace(prev)
        self.assertTrue({81,87,102}.issubset(seen));r=self.receipt(d)
        self.assertEqual(json.loads(read_ref(d.root,r['argvRef'])),[d.adb,'-s','emulator-5582','shell','id -u'])
        self.assertEqual(read_ref(d.root,r['stdoutRef']),out);self.assertTrue(r['captureComplete']);self.assertIsNone(r['failure']);self.assertTrue(peer.closed())
    def test_real_private_core(self):
        b,d=self.make();peer=Peer([(b'',b'',0)])
        with patch.object(A.subprocess,'Popen',peer),b.operation({'commands':32768,'command_receipts':16384}):
            self.assertEqual(d._command(['wait-for-device'],deadline_ns=time.monotonic_ns()+10**9,maximum_bytes=64),b'')
        self.assertEqual(d.sequence,1);self.assertTrue(self.receipt(d)['captureComplete']);self.assertTrue(peer.closed())
    def test_fresh_readiness_root2000_root_wait_uid0_uses_real_command_core(self):
        _,d=self.make(cls=fresh_class());boot=b'11111111-2222-3333-4444-555555555555\n'
        replies=[(b'',b'',0),(b'BOOT:0\nBOOT:1\nPM:package:/system/a\nANDROID_READY\n',b'',0),(boot,b'',0),(b'2000\n',b'',0),(b'restarting adbd as root\n',b'',0),(b'',b'',0),(b'0\n',b'',0),(boot,b'',0)]
        peer=Peer(replies)
        with patch.object(A.subprocess,'Popen',peer):
            ready=d.wait_owned_ready(deadline_ns=time.monotonic_ns()+60*10**9)
            d.prepare_content_reader(deadline_ns=time.monotonic_ns()+30*10**9)
        q=json.loads(read_ref(d.root,ready));self.assertFalse(q['flightAcceptance']);self.assertFalse(q['APKInstalled'])
        rows=read_receipts(d.root,'command');self.assertEqual(len(rows),8);self.assertEqual(d.sequence,8)
        self.assertTrue(json.loads(read_ref(d.root,d.content_reader_preparation))['actualUID0']);self.assertTrue(peer.closed())
        for actual,row in zip(peer.argv,rows):
            self.assertEqual(json.loads(read_ref(d.root,row['argvRef'])),actual)
            self.assertTrue(row['captureComplete']);self.assertIsNone(row['failure'])
            self.assertLessEqual(len(json.dumps(actual,sort_keys=True,separators=(',',':')).encode()),512)
    def test_nonzero_stderr_oversize_never_promote_to_success(self):
        for name,out,err,code in [('exit',b'prefix',b'bad',7),('stderr',b'prefix',b'warning',0),('size',b'x'*66,b'',0)]:
            _,d=self.make(name);peer=Peer([(out,err,code)])
            with patch.object(A.subprocess,'Popen',peer):
                with self.assertRaises((RuntimeError,ValueError)):d.command(['wait-for-device'],deadline_ns=time.monotonic_ns()+10**9,maximum_bytes=64)
            r=self.receipt(d);self.assertIsNotNone(r['failure']);self.assertEqual(r['captureComplete'],name!='size');self.assertTrue(peer.closed())
    def test_unauthorized_install_lifecycle_and_mock_real_actor_refused(self):
        for cls in (AndroidDomain17,G3NativeDevice):
            _,d=self.make(cls.__name__,cls);peer=Peer([])
            with patch.object(A.subprocess,'Popen',peer):
                with self.assertRaisesRegex(ValueError,'INSTALL17_'):d.command(['install','-r','/mock/unauthorized.apk'],deadline_ns=time.monotonic_ns()+10**9)
            self.assertFalse(peer.argv);self.assertEqual(d.sequence,0)
        _,d=self.make('noactor')
        with self.assertRaisesRegex(ValueError,'MOCK_LEDGER_FORBIDS_REAL_ANDROID_ACTOR'):d.command(['wait-for-device'],deadline_ns=time.monotonic_ns()+10**9)
        self.assertEqual(d.sequence,0)

    def test_actual_spec_adb_source_shaped_read_and_broadcast_vectors(self):
        p=reader.protocol;_,d=self.make(cls=fresh_class());args=[('wait',['wait-for-device'],b''),('ready',['shell','sh','-c',A.ANDROID_READY_SCRIPT],b'ANDROID_READY\n'),('uid',['shell','id','-u'],b'0\n'),('pm',list(p.PM_PATH),b'package:/data/app/code/base.apk\n'),('stat',['shell','sh','-c',p.PRIVATE_STAT],b'ABSENT\n'),('fresh-broadcast',list(p._broadcast_args('a'*64,'b'*32)),b'fixture-transport-only\n')]
        peer=Peer([(out,b'',0)for _,_,out in args])
        # Real transport capture supplies its declared temporary output bound.
        # This is transport-shape replay only; no FreshInstallRunner authority.
        capture=reader.adapter.GuardedTransport(SimpleNamespace(check=lambda:None),d)
        with patch.object(A.subprocess,'Popen',peer):
            for _,argv,_ in args:capture._capture(tuple(argv),2048,1000)
        rows=read_receipts(d.root,'command');self.assertEqual(len(rows),len(args))
        for (label,argv,_),actual,row in zip(args,peer.argv,rows):
            bound=1024 if argv[:3]==['shell','am','broadcast'] else 512
            self.assertLessEqual(len(json.dumps(actual,sort_keys=True,separators=(',',':')).encode()),bound,label)
            self.assertEqual(json.loads(read_ref(d.root,row['argvRef'])),actual)
            self.assertTrue(row['captureComplete']);self.assertIsNone(row['failure'])
        self.assertTrue(peer.closed())

if __name__=='__main__':unittest.main()
