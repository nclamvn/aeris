"""Independent component QA, not admission or native/SDK qualification.

Uses actual mock-admitted MetadataBudget/MemberStage/pack and reader. The fixture
then explicitly seeds ALREADY_FUNDED_LEDGER_DATA. No real OS process may start.
The old candidate, failed ledger and evidence are only read.
"""
from pathlib import Path
from unittest.mock import patch
import copy, hashlib, json, sys, unittest

HERE=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(HERE))
import funded_fixture as X
E=X.overlay('emulator');P=X.overlay('product_runtime')
from aeris_runtime import member_pack as MP


def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()


class IndependentRepairTests(unittest.TestCase):
    @staticmethod
    def owner(w):
        owner=P.WorkbenchRuntime.__new__(P.WorkbenchRuntime)
        owner.root=w['case'];owner.budget=w['budget'];owner.closed=False
        owner.guardian_close_result={};owner.digest=X.CID
        return owner

    def test_unfunded_mock_cannot_reach_os_and_repaired_next_step_holds_original(self):
        with X.funded(seed=False)as w:
            with patch.object(X.MB,'capture_command',side_effect=AssertionError('NO_OS_FOR_MOCK'))as capture:
                spec=json.loads((X.ROOT/'planning/betasimrc02/runtime-betasim25/fresh-emulator-spec.json').read_bytes())
                with self.assertRaisesRegex(ValueError,'REAL_ACTOR_REQUIRES'):
                    E.run(spec,w['case']/'guardian',w['clock'].path,w['inventory'],seconds=180,budget=w['budget'])
                self.assertEqual(capture.call_count,0)
        with X.funded()as w:
            r=X.run_startup(E,w,cold=True)
            self.assertEqual(r['realOSProcessCalls'],0)
            self.assertEqual(len(r['calls']),2)
            self.assertEqual(r['calls'][1][-1],'devices')
            self.assertEqual(len(r['returned']),1)
            ref=r['returned'][0]
            self.assertEqual(ref['byteDomain'],'EXACT_LOGICAL_MEMBER_ORIGINAL')
            self.assertEqual(ref['logicalReference']['member'],'adb-server-setup.json')
            self.assertTrue(ref['logicalReference']['memberSealed'])
            self.assertFalse(ref['logicalReference']['failureOnly'])
            self.assertFalse(Path(ref['logicalPath']).exists())
            raw=X.read_reference(Path(ref['path']),ref['logicalReference'],require_sealed=True)
            self.assertEqual(len(raw),ref['bytes'])
            self.assertEqual(hashlib.sha256(raw).hexdigest(),ref['sha256'])
            self.assertTrue(json.loads(raw)['acceptedStartupBanner'])
            self.assertFalse(json.loads(raw)['APStarted'])
            self.assertTrue(r['failure']['failure'].startswith('BoundaryStop:'))

    def test_mutated_publication_result_is_refused_before_next_os_step(self):
        for mutation in ('context','physicalPath','logicalPath','memberSealed'):
            with self.subTest(mutation=mutation),X.funded()as w:
                actual=w['budget'].write_member_value
                def changed(name,value,**kw):
                    result=actual(name,value,**kw)
                    if name=='adb-server-setup.json':
                        result=copy.deepcopy(result)
                        if mutation=='context':result['logicalReference']['context']['case']='m9999'
                        elif mutation=='memberSealed':result['logicalReference']['memberSealed']=False
                        else:result[mutation]='/UNRELATED/normal-evidence.pack'
                    return result
                with patch.object(w['budget'],'write_member_value',side_effect=changed):
                    r=X.run_startup(E,w)
                self.assertFalse(r['returned'])
                self.assertEqual(len(r['calls']),1)
                self.assertIn('ADB_SETUP_COMMITTED_ORIGINAL_MEMBER_JOIN',r['failure']['failure'])
                self.assertFalse(r['failure']['APStarted'])
                self.assertEqual(w['budget'].metadata_phase(),'FAILURE_DRAIN')

    def test_failure_terminal_keeps_raw_failure_identity_and_cannot_finalize(self):
        with X.funded()as w:
            X.run_startup(E,w)
            pack=w['case']/'guardian/normal-evidence.pack';before=digest(pack)
            owner=self.owner(w);owner.closed=True
            owner.guardian_close_result={'normalSDKAndGuardianExitZero':True}
            old=w['budget'].snapshot()
            with patch.object(X.MC,'finalize',side_effect=AssertionError('NO_FAILURE_FINALIZE'))as finalize:
                owner.write('owner-terminal.json',{'primaryFailure':'ORIGINAL_PRIMARY',
                    'flightAcceptance':True,'normalCompletedClosureClaimed':True},closing=True)
                self.assertEqual(finalize.call_count,0)
            terminal=json.loads((w['case']/'reports/owner-terminal.json').read_bytes())
            self.assertFalse(terminal['flightAcceptance'])
            self.assertFalse(terminal['normalCompletedClosureClaimed'])
            self.assertEqual(terminal['primaryFailure'],'ORIGINAL_PRIMARY')
            self.assertIsNone(terminal['guardianClosureLogicalReference'])
            ref,raw=P.resolve_guardian_failure_locator(w['case'],terminal['guardianFailureClosureLocator'],
                expected_source=old['sourceIdentity'],expected_candidate=X.CID)
            self.assertEqual(ref['member'],'closure.json')
            self.assertTrue(ref['memberSealed']);self.assertTrue(ref['failureOnly'])
            self.assertIsNotNone(json.loads(raw)['failure'])
            with self.assertRaises(ValueError):X.read_reference(pack,ref,require_sealed=True)
            self.assertEqual(digest(pack),before)
            now=w['budget'].snapshot()
            for k in ('remaining','inFlight','leaseActors'):
                self.assertEqual(now[k],old[k])
            self.assertFalse(now['closed']);self.assertEqual(now['phase'],'FAILURE_DRAIN')

    def test_wrong_seal_failure_bit_or_member_never_becomes_verified_failure(self):
        for key,value in [('memberSealed',False),('failureOnly',False),('member','phase-timing.json')]:
            with self.subTest(key=key),X.funded()as w:
                X.run_startup(E,w);owner=self.owner(w)
                original=w['budget'].member_reference('closure.json')
                bad={**original,key:value}
                pack=w['case']/'guardian/normal-evidence.pack';before=digest(pack)
                with patch.object(w['budget'],'member_reference',return_value=bad):
                    owner.write('owner-terminal.json',{'primaryFailure':'ORIGINAL',
                        'flightAcceptance':False,'normalCompletedClosureClaimed':False},closing=True)
                terminal=json.loads((w['case']/'reports/owner-terminal.json').read_bytes())
                self.assertIsNone(terminal['guardianFailureClosureLocator'])
                self.assertIsNone(terminal['guardianClosureLogicalReference'])
                self.assertIsNotNone(terminal['guardianFailureClosureReferenceError'])
                self.assertEqual(terminal['guardianClosureOriginalDisposition'],'NOT_AVAILABLE_NO_NORMAL_CLOSURE_CLAIM')
                self.assertEqual(digest(pack),before)

    def test_strict_independent_owner_lower_bound_exceeds_cap_without_refund(self):
        ledger=X.ROOT/'evidence/betarc01/m4701/metadata-budget/metadata-ledger.json'
        before=digest(ledger);state=json.loads(ledger.read_bytes())
        self.assertEqual(state['phase'],'FAILURE_DRAIN')
        self.assertFalse(state['closed'])
        remaining=sum(state['remaining'].values())
        distinct=sum(state['normalReserve'].values())+sum(state['normalCleanupReserve'].values())+sum(sum(v.values())for v in state['inFlight'].values())
        old=remaining+distinct+state['closureRemaining']
        fresh=sum(X.MB.OWNERS.values())+X.MB.CLOSURE
        self.assertEqual((remaining,distinct,old,fresh),(58339328,1126400,60461056,60555264))
        self.assertEqual(old+fresh,121016320)
        self.assertGreater(old+fresh,X.MB.CAP)
        self.assertEqual(old+fresh-X.MB.CAP,15110144)
        self.assertEqual(sum(sum(v.values())for v in state['inFlight'].values()),36864)
        self.assertEqual(digest(ledger),before)

    def test_valid_normal_marked_pack_cannot_be_labelled_failure_only(self):
        with X.funded()as w:
            X.run_startup(E,w);owner=self.owner(w)
            pack=w['case']/'guardian/normal-evidence.pack'
            original=w['budget'].member_reference('closure.json')
            raw=X.read_reference(pack,original,require_sealed=False)
            # Adversarial storage DATA: real codec/reader make a valid normal
            # prefix containing failure-shaped JSON. It is not writer authority.
            encoder=MP.Encoder(original['context'])
            token,wire=encoder.prepare('closure.json',raw,final=True,failure_only=False)
            ref=encoder.commit(token);pack.write_bytes(wire)
            self.assertEqual(X.read_reference(pack,ref,require_sealed=True),raw)
            with w['budget']._locked():
                state=w['budget']._state();state['logicalMemberRefs']['closure.json']=ref
                w['budget']._save(state)
            owner.write('owner-terminal.json',{'primaryFailure':'ORIGINAL',
                'flightAcceptance':False,'normalCompletedClosureClaimed':False},closing=True)
            terminal=json.loads((w['case']/'reports/owner-terminal.json').read_bytes())
            self.assertIsNone(terminal['guardianFailureClosureLocator'])
            self.assertIsNotNone(terminal['guardianFailureClosureReferenceError'])
            self.assertIsNone(terminal['guardianClosureLogicalReference'])

    def test_locator_survives_ledger_update_but_refuses_entry_case_source_or_prefix_drift(self):
        with X.funded()as w:
            X.run_startup(E,w);owner=self.owner(w);source=w['budget'].snapshot()['sourceIdentity']
            ref=w['budget'].member_reference('closure.json')
            locator=P.guardian_failure_locator(w['case'],ref)
            ledger=w['case']/'metadata-budget/metadata-ledger.json';before=digest(ledger)
            owner.write('owner-terminal.json',{'primaryFailure':'ORIGINAL','flightAcceptance':False,
                'normalCompletedClosureClaimed':False},closing=True)
            self.assertNotEqual(digest(ledger),before)
            observed,raw=P.resolve_guardian_failure_locator(w['case'],locator,
                expected_source=source,expected_candidate=X.CID)
            self.assertEqual(observed,ref);self.assertIsNotNone(json.loads(raw)['failure'])
            original=ledger.read_bytes();base=json.loads(original)
            for key in ('source','candidate','case','reference'):
                bad=copy.deepcopy(base)
                if key=='source':bad['sourceIdentity']='b'*64
                elif key=='candidate':bad['releaseEscrow']['release']='b'*64
                elif key=='case':bad['evidenceRoot']=str(w['home']/'FOREIGN')
                else:bad['logicalMemberRefs']['closure.json']['logicalSHA256']='b'*64
                ledger.write_bytes(X.MB.encoded(bad))
                with self.subTest(key=key),self.assertRaises((ValueError,RuntimeError)):
                    P.resolve_guardian_failure_locator(w['case'],locator,
                        expected_source=source,expected_candidate=X.CID)
                ledger.write_bytes(original)
            for key,value in [('ledger','../metadata-ledger.json'),('member','phase-timing.json'),
                              ('referenceSHA256','0'*64),('version',True)]:
                with self.subTest(key=key),self.assertRaises((ValueError,RuntimeError)):
                    P.resolve_guardian_failure_locator(w['case'],{**locator,key:value},
                        expected_source=source,expected_candidate=X.CID)
            pack=w['case']/'guardian/normal-evidence.pack';wire=pack.read_bytes()
            pack.write_bytes(bytes([wire[0]^1])+wire[1:])
            with self.assertRaises((ValueError,RuntimeError)):
                P.resolve_guardian_failure_locator(w['case'],locator,
                    expected_source=source,expected_candidate=X.CID)
            pack.write_bytes(wire)

    def test_five_error_field_bound_terminal_preserves_fields_under4k(self):
        from terminal_data import late_terminal_fields
        with X.funded()as w:
            X.run_startup(E,w);owner=self.owner(w);value=late_terminal_fields(5)
            self.assertEqual(len(P.encoded(value)),3640)
            owner.write('owner-terminal.json',value,closing=True)
            path=w['case']/'reports/owner-terminal.json';self.assertLessEqual(path.stat().st_size,4096)
            final=json.loads(path.read_bytes())
            for key,expected in value.items():self.assertEqual(final[key],expected)
            ref,raw=P.resolve_guardian_failure_locator(w['case'],final['guardianFailureClosureLocator'],
                expected_source=w['budget'].snapshot()['sourceIdentity'],expected_candidate=X.CID)
            self.assertTrue(ref['failureOnly']);self.assertIsNotNone(json.loads(raw)['failure'])


if __name__=='__main__':unittest.main()
