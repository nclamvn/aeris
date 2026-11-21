"""Two-file component proof, not new nonmock admission or SDK qualification."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import builtins, copy, hashlib, json, symtable, sys, unittest
sys.path[:0]=[str(Path(__file__).resolve().parent)]
import funded_fixture as X
E=X.overlay('emulator');P=X.overlay('product_runtime')


class RepairBuilder(unittest.TestCase):
    def test_00_two_file_contract_and_limited_static_global_check(self):
        contract=json.loads((X.HERE/'source-contract.json').read_bytes())
        self.assertFalse(contract['actorsAuthorized'])
        def unknown(path):
            tree=symtable.symtable(path.read_text(),str(path),'exec')
            bound={s.get_name()for s in tree.get_symbols()if s.is_assigned()or s.is_imported()}|{'__file__','__name__','__package__','__spec__','__loader__','__cached__','__builtins__'}
            found=[]
            def walk(scope):
                for symbol in scope.get_symbols():
                    name=symbol.get_name()
                    if symbol.is_global()and symbol.is_referenced()and name not in bound and name not in dir(builtins)and name!='__conditional_annotations__':
                        found.append((scope.get_name(),name))
                for child in scope.get_children():walk(child)
            for child in tree.get_children():walk(child)
            return found
        for name,row in contract['files'].items():
            original=X.ROOT/row['originalPath'];patched=X.HERE/name
            self.assertEqual(hashlib.sha256(original.read_bytes()).hexdigest(),row['originalSHA256'])
            self.assertEqual(hashlib.sha256(patched.read_bytes()).hexdigest(),row['patchedSHA256'])
            self.assertEqual(unknown(patched),[])
        self.assertIn(('prepare_adb_server','body'),unknown(X.CANDIDATE/'source/aeris_runtime/emulator.py'))
    def test_01_original_selected_startup_reproduces_nameerror_warm_and_cold(self):
        for cold in(False,True):
            with self.subTest(cold=cold),X.funded()as w:
                result=X.run_startup(X.ORIGINAL,w,cold=cold)
                self.assertEqual(result['failure']['failure'],"NameError:name 'body' is not defined")
                self.assertEqual(len(result['calls']),1)
                self.assertFalse(result['returned'])
                ref=w['budget'].member_reference('adb-server-setup.json')
                raw=X.read_reference(w['case']/'guardian/normal-evidence.pack',ref,require_sealed=True)
                self.assertTrue(json.loads(raw)['serverPreparationComplete'])
                self.assertFalse(result['failure']['APStarted'])

    def test_02_mock_budget_cannot_enter_startup(self):
        with X.funded(seed=False)as w:
            with patch.object(E.subprocess,'Popen',side_effect=AssertionError('OS_PROCESS_FORBIDDEN'))as process:
                spec=json.loads((X.ROOT/'planning/betasimrc02/runtime-betasim25/fresh-emulator-spec.json').read_bytes())
                with self.assertRaisesRegex(ValueError,'REAL_ACTOR_REQUIRES'):
                    E.run(spec,w['case']/'guardian',w['clock'].path,w['inventory'],seconds=180,budget=w['budget'])
                self.assertEqual(process.call_count,0)

    def test_03_repaired_actual_startup_returns_committed_pack_reference(self):
        for cold in(False,True):
            with self.subTest(cold=cold),X.funded()as w:
                result=X.run_startup(E,w,cold=cold)
                self.assertTrue(result['failure']['failure'].startswith('BoundaryStop:'))
                self.assertEqual(len(result['returned']),1)
                ref=result['returned'][0];physical=Path(ref['path'])
                self.assertTrue(physical.is_file());self.assertEqual(physical.name,'normal-evidence.pack')
                self.assertFalse(Path(ref['logicalPath']).exists())
                raw=X.read_reference(physical,ref['logicalReference'],require_sealed=True)
                self.assertEqual(len(raw),ref['bytes'])
                self.assertEqual(hashlib.sha256(raw).hexdigest(),ref['sha256'])
                self.assertTrue(json.loads(raw)['serverPreparationComplete'])
                self.assertEqual(json.loads(raw)['warmObserved'],not cold)
                self.assertEqual(json.loads(raw)['acceptedStartupBanner'],cold)

    def test_04_receipt_storage_fault_and_capture_error_preserve_failure(self):
        for kwargs,expected in [({'receipt_fsync_fault':True},'SYNTHETIC_ADB_RECEIPT_FSYNC_FAILURE'),
                                ({'capture_failure':True},'SYNTHETIC_ADB_OS_CAPTURE_FAILURE')]:
            with self.subTest(kwargs=kwargs),X.funded()as w:
                result=X.run_startup(E,w,**kwargs)
                self.assertIn(expected,result['failure']['failure'])
                self.assertFalse(result['returned'])
                self.assertEqual(w['budget'].metadata_phase(),'FAILURE_DRAIN')
                self.assertFalse(w['budget'].snapshot()['closed'])
                self.assertFalse(result['failure']['APStarted'])

    def owner(self,w):
        # Owner lifecycle DATA, real write() and actual Budget execute unchanged.
        owner=P.WorkbenchRuntime.__new__(P.WorkbenchRuntime)
        owner.root=w['case'];owner.budget=w['budget'];owner.closed=False;owner.guardian_close_result={};owner.digest=X.CID
        return owner

    def test_05_failure_closure_reference_retained_without_normal_promotion(self):
        with X.funded()as w:
            X.run_startup(E,w)
            old=w['budget'].snapshot();owner=self.owner(w)
            owner.closed=True;owner.guardian_close_result={'normalSDKAndGuardianExitZero':True}
            terminal={'primaryFailure':'ORIGINAL_PRIMARY','flightAcceptance':True,'normalCompletedClosureClaimed':True}
            owner.write('owner-terminal.json',terminal,closing=True)
            doc=json.loads((w['case']/'reports/owner-terminal.json').read_bytes())
            self.assertIsNone(doc['guardianClosureLogicalReference'])
            reference,_=P.resolve_guardian_failure_locator(w['case'],doc['guardianFailureClosureLocator'],expected_source=w['budget'].snapshot()['sourceIdentity'],expected_candidate=X.CID)
            self.assertTrue(reference['failureOnly'])
            self.assertEqual(doc['primaryFailure'],'ORIGINAL_PRIMARY')
            self.assertFalse(doc['normalCompletedClosureClaimed'])
            self.assertFalse(doc['flightAcceptance'])
            self.assertEqual(w['budget'].metadata_phase(),'FAILURE_DRAIN')
            self.assertFalse(w['budget'].snapshot()['closed'])
            self.assertEqual(old['remaining'],w['budget'].snapshot()['remaining'])
            self.assertEqual(old['inFlight'],w['budget'].snapshot()['inFlight'])

    def test_06_bad_failure_reference_unavailable_and_normal_validation_unchanged(self):
        for mutation in('case','owner','sourceSHA256','torn','member','memberSealed','failureOnly'):
            with self.subTest(mutation=mutation),X.funded()as w:
                X.run_startup(E,w);owner=self.owner(w);ref=w['budget'].member_reference('closure.json')
                bad=copy.deepcopy(ref)
                if mutation=='torn':bad['physicalSHA256']='f'*64
                elif mutation=='member':bad['member']='adb-server-setup.json'
                elif mutation in('memberSealed','failureOnly'):bad[mutation]=False
                else:bad['context'][mutation]='wrong'
                with patch.object(w['budget'],'member_reference',return_value=bad):
                    owner.write('owner-terminal.json',{'primaryFailure':'ORIGINAL','flightAcceptance':False,'normalCompletedClosureClaimed':False},closing=True)
                doc=json.loads((w['case']/'reports/owner-terminal.json').read_bytes())
                self.assertIsNone(doc['guardianFailureClosureLocator'])
                self.assertIsNotNone(doc['guardianFailureClosureReferenceError'])
                self.assertFalse(doc['flightAcceptance'])
        with X.funded()as w:
            owner=self.owner(w)
            # Negative normal contract: never accept an unsealed/failure-only ref.
            with patch.object(w['budget'],'member_reference',return_value={'memberSealed':True,'failureOnly':True}):
                with self.assertRaisesRegex(RuntimeError,'NORMAL_GUARDIAN_CLOSURE_MEMBER'):
                    owner.write('owner-terminal.json',{'flightAcceptance':False},closing=True)

    def test_07_actual_fail_case_eight_faults_lossless_ledger_roundtrip(self):
        from aeris_runtime import ipc_trace10
        for control_text in(False,True):
            with self.subTest(control_text=control_text),X.funded()as w:
                X.run_startup(E,w,boundary_reason=('\x00Ω'*512 if control_text else'g'*512))
                owner=self.owner(w);owner.guardian=None;owner.disk_observer=None
                def fail(*args,**kwargs):
                    raise RuntimeError('\x00Ω'*512 if control_text else'e'*512)
                writer=SimpleNamespace(begin_close=lambda:None,closed=False,
                    stage_trace=SimpleNamespace(flushed=False),close=fail)
                resources=SimpleNamespace(manifest={'simulationOnly':True},children={},
                    outputs={},closure=None,_completed_closure=None,budget=w['budget'],scene_pipe=None)
                device=SimpleNamespace(last_command_ref=None,
                    root=w['case']/'sessions/beta-rc01-runtimebetasim25-corridor-3/android-api')
                owner.case={'writer':writer,'uiDriver':None,'companion':None,
                    'resources':resources,'native':SimpleNamespace(close=fail),
                    'monitor':SimpleNamespace(close_failed=fail),'device':device,'APStarted':False}
                owner.persist_owner_error('t'*16384)
                owner.persist_ui_failure({'scope':'SYNTHETIC_SOURCE_SIZE_DATA','flightAcceptance':False})
                owner.disk_observer=SimpleNamespace(retire=lambda:None,stop=fail,flushed=False,flush=fail)
                owner.close_interval=lambda:{'scope':'EMPTY_RESOURCE_COMPONENT_DATA_NOT_FLIGHT'}
                owner.persist_check_metrics=fail;owner.close_guardian=fail
                originals=[];write=P.WorkbenchRuntime.write
                def spy(name,value,**kwargs):
                    if name=='owner-terminal.json':originals.append(json.loads(P.encoded(value)))
                    return write(owner,name,value,**kwargs)
                owner.write=spy
                with patch.object(ipc_trace10,'flush_clients',side_effect=fail):
                    result=owner.fail_case(RuntimeError('\x00Ω'*512 if control_text else'p'*768))
                self.assertEqual(len(result['secondaryErrors']),8)
                self.assertEqual(len(originals),1)
                compact_path=w['case']/'reports/owner-terminal.json'
                self.assertTrue(compact_path.is_file())
                self.assertLessEqual(compact_path.stat().st_size,4096)
                compact=json.loads(compact_path.read_bytes())
                state=w['budget'].snapshot();source=state['sourceIdentity']
                expanded=P.resolve_owner_failure_terminal(w['case'],compact,
                    expected_source=source,expected_candidate=X.CID)
                for key,value in originals[0].items():self.assertEqual(expanded[key],value,key)
                self.assertEqual(len(expanded['primaryFailure'].encode()),768)
                self.assertEqual(len(expanded['secondaryErrors']),8)
                before=P.encoded(state['failureTerminalOriginal'])
                w['budget'].failure(RuntimeError('LATER_DIAGNOSTIC'),detail={'synthetic':True})
                self.assertEqual(before,P.encoded(w['budget'].snapshot()['failureTerminalOriginal']))
                self.assertEqual(expanded,P.resolve_owner_failure_terminal(w['case'],compact,
                    expected_source=source,expected_candidate=X.CID))
                with self.assertRaisesRegex(RuntimeError,'NO_RETRY'):
                    P.retain_owner_failure_terminal(w['budget'],w['case'],X.CID,expanded)
                self.assertLessEqual(w['budget'].state_path.stat().st_size,65536)
                self.assertEqual(w['budget'].metadata_phase(),'FAILURE_DRAIN')

    def test_08_ledger_overflow_remains_explicit_without_false_terminal(self):
        from terminal_data import late_terminal_fields
        with X.funded()as w:
            X.run_startup(E,w);owner=self.owner(w)
            with w['budget']._locked():
                state=w['budget']._state()
                state['fixturePadding']='x'*(65536-len(P.encoded(state))-1200)
                w['budget']._save(state)
            original=w['budget'].state_path.read_bytes()
            with self.assertRaisesRegex(ValueError,'METADATA_LEDGER_BOUND'):
                owner.write('owner-terminal.json',late_terminal_fields(8),closing=True)
            self.assertEqual(original,w['budget'].state_path.read_bytes())
            self.assertFalse((w['case']/'reports/owner-terminal.json').exists())
            self.assertNotIn('failureTerminalOriginal',w['budget'].snapshot())
            self.assertEqual(w['budget'].metadata_phase(),'FAILURE_DRAIN')


if __name__=='__main__':unittest.main()
