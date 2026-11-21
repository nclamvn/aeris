"""Read-only originals + owned OS/data fixtures. Never runtime admission.

No source-contract/admission/claim predicate is stubbed to return PASS. The IO
component accepts deliberately nonauthoritative DATA; production attach must
still refuse the current old C0 and every fabricated/replayed capability.
"""
from pathlib import Path
from contextlib import contextmanager
from unittest.mock import patch
import ast, copy, hashlib, importlib.util, json, os, sys, tempfile, threading, unittest

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
CID='19493346618306db86024d017840d586c92f48fa50a251181bcbf1b4f687a8f3'
SOURCE=ROOT/'evidence/nativejournal17/candidates'/CID/'source'
sys.dont_write_bytecode=True
sys.path[:0]=[str(SOURCE),str(ROOT)]
os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT)


def overlay(name,path=None):
    fullname='aeris_runtime.'+name
    spec=importlib.util.spec_from_file_location(fullname,path or HERE/(name+'.py'))
    module=importlib.util.module_from_spec(spec);sys.modules[fullname]=module
    spec.loader.exec_module(module)
    import aeris_runtime
    setattr(aeris_runtime,name,module)
    return module


F=overlay('fence_component',HERE.parent/'fence_component.py')
M=overlay('handoff_model',HERE.parent/'handoff_model.py')
R=overlay('resource_model')
C=overlay('metadata_campaign')
H=overlay('handoff_registry')


@contextmanager
def fixture():
    with tempfile.TemporaryDirectory(prefix='os-data-',dir=HERE)as name:
        home=Path(name);locks=[home/'old-ledger.lock',home/'old-escrow.lock']
        for p in locks:p.touch(mode=0o600)
        snapshots=[F.observe_lock(str(p))for p in locks]
        fence=F.SupervisorFence.acquire(*map(str,locks),expected=snapshots)
        try:yield home,fence
        finally:fence.close()


def model():
    return M.residual_from_original((ROOT/'evidence/betarc01/m4701/metadata-budget/metadata-ledger.json').read_bytes())


def publish_data(home,fence,*,value=None):
    # Deliberately not a selected Context or actor permit. No production entry
    # point accepts the returned record as an ownership/admission capability.
    proof=home/'fixture-original';raw=b'preserved DATA only\n'
    if not proof.exists():proof.write_bytes(raw)
    def revalidate():
        if proof.read_bytes()!=raw:raise ValueError('FIXTURE_ORIGINAL_DRIFT')
    from types import SimpleNamespace
    binding=H._binding(SimpleNamespace(source='a'*64,candidate='b'*64),'c'*64,
       {'pid':os.getpid(),'start':H.process_start(os.getpid()),'locksSHA256':H._sha(H.canonical(fence.originals))})
    return H._publish_registry_files(home/'registry',binding,
                                    model()if value is None else value,'a'*64,fence,revalidate)


class OwnershipBuilder(unittest.TestCase):
    def test_01_exact445_originals_and_residual_no_mutation(self):
        with patch.object(H,'PACKAGE_ROOT',HERE):
            asset,digest=H._asset();residual,old=H._originals(asset)
            owner=H.source_projection_owner()
        self.assertEqual(len(asset['originals']),445)
        self.assertEqual(digest,H.ASSET_SHA256)
        self.assertEqual(residual['regularInitial'],59506688)
        self.assertEqual(sum(owner['remaining'].values()),58339328-24576)
        self.assertEqual(owner['remaining']['campaign'],1011712)
        self.assertEqual(owner['remaining']['campaign']-978944,32768)
        self.assertEqual(old['phase'],'FAILURE_DRAIN');self.assertFalse(old['closed'])
        self.assertEqual(owner['inFlight'],{'c58b80177da3481e':{'external_task':36864}})
        self.assertEqual(owner['closureRemaining'],995328)

    def test_02_actual_fsync_publication_bound_and_no_replace(self):
        with fixture()as(home,fence):
            value,secret=publish_data(home,fence)
            prepared,head=H._read_registry(home/'registry')
            self.assertEqual(head,value['registrySHA256'])
            self.assertEqual(len(secret),64);self.assertFalse(value['actorAuthorityGranted'])
            self.assertEqual(prepared['residual'],model())
            self.assertLessEqual(sum(p.stat().st_blocks*512 for p in(home/'registry').iterdir()),20480)
            original={p.name:p.read_bytes()for p in(home/'registry').iterdir()}
            with self.assertRaisesRegex(ValueError,'NO_REPLAY_OR_RESTART'):publish_data(home,fence)
            self.assertEqual(original,{p.name:p.read_bytes()for p in(home/'registry').iterdir()})
            self.assertEqual(H._ACTIVATIONS,{})

    def test_03_every_fsync_interruption_never_activates_or_retries(self):
        sync=os.fsync
        for fail_at in range(1,8):
            with self.subTest(barrier=fail_at),fixture()as(home,fence):
                calls=[]
                def interrupted(fd):
                    calls.append(fd)
                    if len(calls)==fail_at:raise OSError('INJECTED_FSYNC')
                    return sync(fd)
                with patch.object(H.os,'fsync',side_effect=interrupted):
                    with self.assertRaisesRegex(OSError,'INJECTED_FSYNC'):publish_data(home,fence)
                self.assertEqual(H._ACTIVATIONS,{})
                before={p.name:p.read_bytes()for p in(home/'registry').iterdir()}
                with self.assertRaisesRegex(ValueError,'NO_REPLAY_OR_RESTART'):publish_data(home,fence)
                self.assertEqual(before,{p.name:p.read_bytes()for p in(home/'registry').iterdir()})

    def test_04_two_os_contenders_exactly_one_publication(self):
        with fixture()as(home,fence):
            (home/'fixture-original').write_bytes(b'preserved DATA only\n')
            barrier=threading.Barrier(2);results=[]
            def run():
                barrier.wait()
                try:publish_data(home,fence);results.append('published-DATA')
                except(ValueError,FileExistsError):results.append('refused')
            workers=[threading.Thread(target=run)for _ in range(2)]
            for w in workers:w.start()
            for w in workers:w.join(5);self.assertFalse(w.is_alive())
            self.assertCountEqual(results,['published-DATA','refused'])
            H._read_registry(home/'registry')

    def test_05_drift_and_replaced_head_refuse(self):
        with fixture()as(home,fence):
            publish_data(home,fence)
            path=home/'registry/SEALED.json';v=json.loads(path.read_bytes());v['epoch']='0'*64
            path.write_bytes(H.canonical(v))
            with self.assertRaisesRegex(ValueError,'EPOCH_BINDING|CHAIN'):H._read_registry(home/'registry')

    def test_06_supervisor_revocation_before_publication(self):
        with fixture()as(home,fence):
            fence.close_signal()
            with self.assertRaises(F.FenceError):publish_data(home,fence)
            self.assertEqual({p.name for p in(home/'registry').iterdir()},{'lock'})
            self.assertEqual(H._ACTIVATIONS,{})

    def test_07_oversized_full_proof_refuses_preserves_partial(self):
        with fixture()as(home,fence):
            value=model();value['unbounded']='x'*8192
            with self.assertRaisesRegex(ValueError,'PHASE_BOUND'):publish_data(home,fence,value=value)
            with self.assertRaisesRegex(ValueError,'PARTIAL'):H._read_registry(home/'registry')

    def test_08_arbitrary_dict_and_wrong_class_are_not_permits(self):
        with self.assertRaisesRegex(ValueError,'GENUINE_ROOT_PERMIT'):
            H.require_permit({'admitted':True},ROOT/'evidence/betarc01/m4801/metadata-budget')
        with self.assertRaisesRegex(ValueError,'PRIVATE_ISSUER'):
            H._Permit(object(),ROOT/'evidence/betarc01/m4801/metadata-budget',None)

    def test_09_missing_selected_new_c0_stops_before_namespace_io(self):
        target=ROOT/'evidence/betarc01/m4801/metadata-budget'
        self.assertFalse(target.exists())
        with patch.object(H,'PACKAGE_ROOT',HERE),patch.dict(os.environ,{},clear=True):
            with self.assertRaises(F.FenceError):H.attach_handoff_epoch(target)
        self.assertFalse(target.exists())

    def test_10_historical_quarantine_counted_once_without_live_actor(self):
        m=model();state={'remaining':dict(m['general']),'normalReserve':m['normalPurposeHolds'],
         'normalCleanupReserve':m['cleanupPurposeHolds'],'closureRemaining':m['emergencyRemaining'],
         'closingOwners':m['closingSubcaps'],'phase':'LIVE','inFlight':{},'leaseActors':{},
         'handoffLineage':{'version':1,'predecessorLedgerSHA256':M.LEDGER_SHA,
          'quarantine':m['quarantine'],'oldSpentRegularBytes':40960,'oldSpentEmergencyBytes':53248,
          'registrySpentCampaignBytes':24576}}
        state['remaining']['campaign']-=24576
        projection=R.project_funding(0,state,0)
        self.assertEqual(projection.owner_held,1024000+65536+36864)
        self.assertEqual(projection.owner_remaining+projection.owner_held+40960+24576,59506688)
        state['inFlight']=m['quarantine']
        with self.assertRaisesRegex(ValueError,'COUNTED_ONCE'):R.project_funding(0,state,0)

    def test_11_readonly_evaluate_has_no_budget_construction(self):
        tree=ast.parse((HERE/'pipeline_contract.py').read_text())
        evaluate=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='evaluate')
        calls=[getattr(n.func,'attr',None)or getattr(n.func,'id','')for n in ast.walk(evaluate)if isinstance(n,ast.Call)]
        self.assertNotIn('MetadataBudget',calls);self.assertNotIn('snapshot_inventory',calls)
        self.assertIn('verify_cold_inventory',calls);self.assertIn('read_cut',calls)

    def test_12_forged_or_mutated_cold_data_is_not_source_issued(self):
        from types import MappingProxyType
        fake=C.ColdCut(MappingProxyType({'admitted':True}),os.getpid(),threading.get_ident(),'/none','fresh-install')
        with self.assertRaisesRegex(ValueError,'SOURCE_ISSUED'):C._require_issued_cold(fake)
        issued=C._issue_cold({'numbers':{'future':4096}},'/none','fresh-install',True)
        self.assertIs(C._require_issued_cold(issued),issued)
        issued.data['numbers']['future']=0
        with self.assertRaisesRegex(ValueError,'SOURCE_ISSUED'):C._require_issued_cold(issued)

    def test_13_wrong_lock_identity_and_old_source_slots_refuse(self):
        with fixture()as(home,fence):
            asset={'locks':copy.deepcopy(fence.originals)}
            binding=H._fence_binding(fence,asset)
            self.assertEqual(binding['pid'],os.getpid());self.assertTrue(binding['start'])
            asset['locks'][0]['ino']+=1
            with self.assertRaisesRegex(ValueError,'EXACT_OLD_LOCKS'):H._fence_binding(fence,asset)
        with self.assertRaisesRegex(ValueError,'EXACT_UNUSED_SLOT_CATALOGUE'):
            H._selected(ROOT/'evidence/betarc01/m4801/metadata-budget')

    def test_14_actual_readonly_inventory_old_c0_has_no_handoff_authority(self):
        from aeris_runtime.inventory import Inventory
        P=overlay('pipeline_contract')
        case=ROOT/'evidence/betarc01/m4701';baseline=case/'avd-baseline.json'
        old=json.loads(baseline.read_bytes())
        names=[case/'metadata-budget/metadata-ledger.json',case/'metadata-budget/metadata-ledger.lock']
        before={str(p):(p.stat().st_mode,p.read_bytes())for p in names}
        environment={'AERIS_REPOSITORY_ROOT':str(ROOT),'AERIS_CANDIDATE_DIR':str(SOURCE.parent),'AERIS_CANDIDATE_SHA256':CID}
        with patch.dict(os.environ,environment,clear=True),patch.object(H,'PACKAGE_ROOT',HERE):
            inventory=Inventory(case,ROOT/'planning/betasimrc02/runtime-betasim25',old['path'],baseline,
                                artifact_root=ROOT/'evidence/nativejournal17/candidates')
            with self.assertRaises(F.FenceError):P.evaluate(inventory)
        self.assertEqual(before,{str(p):(p.stat().st_mode,p.read_bytes())for p in names})
        self.assertFalse((ROOT/'evidence/betarc01/m4801').exists())

    def test_15_typed_sequence_and_flags_refuse_boolean_aliases(self):
        for phase,key,value in [('SEALED.json','sequence',True),('PREPARED.json','actorAuthorityGranted',0)]:
            with self.subTest(field=key),fixture()as(home,fence):
                publish_data(home,fence);path=home/'registry'/phase
                document=json.loads(path.read_bytes());document[key]=value;path.write_bytes(H.canonical(document))
                with self.assertRaisesRegex(ValueError,'TYPED'):H._read_registry(home/'registry')

    def test_16_real_escrow_closed_originals_anchor_first_ledger_and_refuse_new_head(self):
        from types import SimpleNamespace
        from aeris_runtime.metadata_budget import encoded,OWNERS,CLOSURE,CLOSING_OWNERS
        from aeris_runtime.integrated_release import config
        with fixture()as(home,fence):
            receipt,_=publish_data(home,fence);prepared,head=H._read_registry(home/'registry')
            plan=copy.deepcopy(config())
            for row,slot in zip(plan['steps'],H.NEW_SLOTS):row['slot']=slot
            escrow=C.Escrow(home/'escrow','b'*64,plan,mock=True)
            case=home/H.NEW_SLOTS[0];ledger=case/'metadata-budget';reports=case/'reports'
            ledger.mkdir(parents=True);reports.mkdir()
            terminal=b'{"scope":"CLOSED_PREFIX_DATA_NOT_RUNTIME_QUALIFICATION"}\n'
            C._write_new_checked(reports/'owner-terminal.json',terminal,4096)
            C._write_new_checked(ledger/'metadata-ledger.lock',b'',4096)
            local={'format':'aeris-metadata-budget','version':3,'closed':True,'phase':'CLOSED','failed':None,
                'normalDrain':None,'inFlight':{},'leaseActors':{},'normalReserve':{},'normalCleanupReserve':{},
                'sourceIdentity':'a'*64,'rootPID':2147483647,
                'releaseEscrow':{'release':'b'*64,'slot':H.NEW_SLOTS[0],'root':str(escrow.root),'planSHA256':escrow.plan_sha},
                'handoffLineage':{'version':1,'epoch':prepared['epoch'],'registrySHA256':head,
                    'predecessorLedgerSHA256':M.LEDGER_SHA,'quarantine':{M.QUARANTINE:{'external_task':36864}}}}
            raw=encoded(local);C._write_new_checked(ledger/'metadata-ledger.json',raw,65536)
            state={'release':'b'*64,'planSHA256':escrow.plan_sha,'mockOnly':True,'sourceIdentity':'a'*64,
                'remaining':dict(OWNERS),'closureRemaining':CLOSURE,'closingOwners':dict(CLOSING_OWNERS),
                'completed':1,'active':None,'history':[{'slot':H.NEW_SLOTS[0],'terminalSHA256':H._sha(terminal),'ledgerSHA256':H._sha(raw)}],
                'exportUsedBytes':0}
            with escrow.locked():escrow.save(state,'0'*64,0)
            held,_,_=escrow.read();self.assertEqual(escrow.verify_closed_versions(held),1)
            context=SimpleNamespace(source='a'*64,candidate='b'*64)
            H._normal_first_ledger_anchor(ledger/'metadata-ledger.json',context,prepared,head)
            with self.assertRaisesRegex(ValueError,'HEAD_ANCHOR'):
                H._normal_first_ledger_anchor(ledger/'metadata-ledger.json',context,prepared,'d'*64)
            local['closed']=False;local['phase']='FAILURE_DRAIN';(ledger/'metadata-ledger.json').write_bytes(encoded(local))
            with self.assertRaisesRegex(ValueError,'LEDGER_SHA|NO_WRITER'):escrow.verify_closed_versions(held)

    def test_17_absence_os_observation_detects_creation_alias_and_ancestor_drift(self):
        I=overlay('inventory')
        with fixture()as(home,fence):
            future=home/'future-profile/avd/aeris-beta-m1.avd'
            original=I._absence_original(future)
            self.assertEqual(original[0],str(home));self.assertEqual(original[2],('future-profile','avd','aeris-beta-m1.avd'))
            (home/'future-profile').mkdir()
            self.assertNotEqual(original,I._absence_original(future))
            (home/'future-profile/avd').mkdir();future.mkdir()
            with self.assertRaisesRegex(ValueError,'ALREADY_PRESENT'):I._absence_original(future)
            (home/'alias').symlink_to(home/'future-profile',target_is_directory=True)
            with self.assertRaises(OSError):I._absence_original(home/'alias/avd/absent')

    def test_18_unissued_absence_and_wrong_source_profile_are_not_proofs(self):
        I=overlay('inventory')
        fake=I.FreshAVDAbsenceProof(os.getpid(),str(ROOT),str(ROOT/'fake-avd'),'none','a'*64,
             'b'*64,'c'*64,'fresh-install','m4801',1,('/',(1,2),('fake',)),False)
        with self.assertRaisesRegex(ValueError,'GENUINE_PROCESS_PROOF'):fake.check()
        with self.assertRaisesRegex(ValueError,'EXACT_NEW_PROFILE_ROLE'):I.observe_fresh_avd_absence()

    def test_19_arbitrary_missing_avd_remains_strict(self):
        I=overlay('inventory')
        with fixture()as(home,fence):
            with self.assertRaises(FileNotFoundError):I.avd_allocations(home/'unknown-absent-avd')

    def test_20_actual_typed_escrow_roundtrip_residual_tags_and_reduced_emergency(self):
        from aeris_runtime.integrated_release import config
        with fixture()as(home,fence),patch.object(H,'PACKAGE_ROOT',HERE):
            owner=H.source_projection_owner();plan=copy.deepcopy(config())
            for row,slot in zip(plan['steps'],H.NEW_SLOTS):row['slot']=slot
            escrow=C.Escrow(home/'residual-escrow','b'*64,plan,mock=True)
            gross={k:n+owner['normalReserve'].get(k,0)+owner['normalCleanupReserve'].get(k,0)for k,n in owner['remaining'].items()}
            state={'release':'b'*64,'planSHA256':escrow.plan_sha,'mockOnly':True,'sourceIdentity':'a'*64,
                'remaining':gross,'closureRemaining':owner['closureRemaining'],'closingOwners':owner['closingOwners'],
                'completed':0,'active':None,'history':[],'exportUsedBytes':0}
            with escrow.locked():escrow.save(state,'0'*64,0)
            actual,_,count=escrow.read()
            for key,value in state.items():self.assertEqual(actual[key],value)
            self.assertEqual(count,1);self.assertEqual(actual['remaining']['campaign'],1011712)
            self.assertEqual(actual['remaining']['guardian'],3137536)
            self.assertEqual(actual['remaining']['external_task'],991232)
            self.assertEqual(actual['closureRemaining'],995328)


if __name__=='__main__':unittest.main(verbosity=2)
