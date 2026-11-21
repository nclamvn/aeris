"""Independent failure-original QA, component DATA only, no actor admission."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import copy, hashlib, json, sys, unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
import funded_fixture as X
E=X.overlay('emulator');P=X.overlay('product_runtime')
import test_repair_independent as Q


class FailureColdIndependent(unittest.TestCase):
    def actual_failure(self,w):
        """Actual fail_case; only external cleanup endpoints are injected faults."""
        from aeris_runtime import ipc_trace10
        X.run_startup(E,w,cold=True,boundary_reason='\t警報\u0000\r\n'*180)
        owner=Q.IndependentRepairTests.owner(w);owner.guardian=None
        def fault(*a,**k):raise RuntimeError('Δ\t⚠\u0000\r\n'*160)
        writer=SimpleNamespace(begin_close=lambda:None,closed=False,
            stage_trace=SimpleNamespace(flushed=False),close=fault)
        resources=SimpleNamespace(manifest={'simulationOnly':True},children={},outputs={},
            closure=None,_completed_closure=None,budget=w['budget'],scene_pipe=None)
        owner.case={'writer':writer,'uiDriver':None,'companion':None,'resources':resources,
            'native':SimpleNamespace(close=fault),'monitor':SimpleNamespace(close_failed=fault),
            'device':SimpleNamespace(last_command_ref=None,root=w['case']/'sessions/independent/android-api'),
            'APStarted':False}
        owner.disk_observer=SimpleNamespace(retire=lambda:None,stop=fault,flushed=False,flush=fault)
        owner.close_interval=lambda:{'scope':'COMPONENT_DATA_NO_PROCESS'}
        owner.persist_check_metrics=fault;owner.close_guardian=fault
        owner.persist_owner_error('UNSEEN\u0000é'*1500)
        owner.persist_ui_failure({'scope':'INDEPENDENT_UTF8_CONTROL_DATA','flightAcceptance':False})
        inputs=[];real=P.WorkbenchRuntime.write
        def observe(name,value,**kw):
            if name=='owner-terminal.json':inputs.append(json.loads(P.encoded(value)))
            return real(owner,name,value,**kw)
        owner.write=observe
        with patch.object(ipc_trace10,'flush_clients',side_effect=fault):
            result=owner.fail_case(RuntimeError('é\u0000🚁\n'*200))
        self.assertEqual(len(inputs),1);self.assertEqual(len(result['secondaryErrors']),8)
        compact=json.loads((w['case']/'reports/owner-terminal.json').read_bytes())
        source=w['budget'].snapshot()['sourceIdentity']
        expanded=P.resolve_owner_failure_terminal(w['case'],compact,expected_source=source,expected_candidate=X.CID)
        return owner,inputs[0],compact,expanded,source

    def test_actual_eight_fault_roundtrip_retry_context_and_tamper(self):
        with X.funded()as w:
            owner,original,compact,expanded,source=self.actual_failure(w)
            self.assertEqual(compact['format'],'aeris-owner-failure-ledger-terminal')
            self.assertLessEqual(len(P.encoded(compact)),4096)
            self.assertGreater(len(P.encoded(expanded)),4096)
            for key,value in original.items():self.assertEqual(expanded[key],value,key)
            self.assertEqual(len(expanded['primaryFailure'].encode()),768)
            self.assertFalse(expanded['flightAcceptance']);self.assertFalse(expanded['normalCompletedClosureClaimed'])
            ledger=w['budget'].state_path;entry=P.encoded(w['budget'].snapshot()['failureTerminalOriginal'])
            w['budget'].failure(RuntimeError('INDEPENDENT_LATER_UPDATE'),detail={'scope':'DATA'})
            self.assertEqual(entry,P.encoded(w['budget'].snapshot()['failureTerminalOriginal']))
            self.assertEqual(expanded,P.resolve_owner_failure_terminal(w['case'],compact,expected_source=source,expected_candidate=X.CID))
            before=ledger.read_bytes()
            with self.assertRaisesRegex(RuntimeError,'NO_RETRY'):
                P.retain_owner_failure_terminal(w['budget'],w['case'],X.CID,expanded)
            self.assertEqual(before,ledger.read_bytes())
            for field,value in [('candidateSHA256','f'*64),('sourceIdentity','f'*64),
                                ('flightAcceptance',True),('authorityRestored',True),('originalSHA256','f'*64)]:
                with self.subTest(field=field),self.assertRaises((ValueError,RuntimeError)):
                    P.resolve_owner_failure_terminal(w['case'],{**compact,field:value},expected_source=source,expected_candidate=X.CID)
            state=json.loads(before)
            for field in ('case','sourceIdentity','originalSHA256','terminal'):
                bad=copy.deepcopy(state)
                if field=='terminal':bad['failureTerminalOriginal']['terminal']['primaryFailure']='REPLACED'
                else:bad['failureTerminalOriginal'][field]='FOREIGN'
                ledger.write_bytes(P.encoded(bad))
                with self.subTest(entry=field),self.assertRaises((ValueError,RuntimeError)):
                    P.resolve_owner_failure_terminal(w['case'],compact,expected_source=source,expected_candidate=X.CID)
                ledger.write_bytes(before)
            foreign=w['home']/'foreign';(foreign/'metadata-budget').mkdir(parents=True)
            (foreign/'metadata-budget/metadata-ledger.json').write_bytes(before)
            with self.assertRaises((ValueError,RuntimeError)):
                P.resolve_owner_failure_terminal(foreign,compact,expected_source=source,expected_candidate=X.CID)

    def test_cold_reader_refuses_ambiguous_json_and_nonexact_scalar(self):
        from terminal_data import late_terminal_fields
        with X.funded()as w:
            X.run_startup(E,w);owner=Q.IndependentRepairTests.owner(w)
            owner.write('owner-terminal.json',late_terminal_fields(8),closing=True)
            compact=json.loads((w['case']/'reports/owner-terminal.json').read_bytes())
            source=w['budget'].snapshot()['sourceIdentity'];ledger=w['budget'].state_path;original=ledger.read_bytes()
            # Both byte variants parse to the same selected semantic ledger today.
            duplicate=b'{"phase":"NORMAL",'+original.lstrip()[1:]
            pretty=json.dumps(json.loads(original),indent=1,ensure_ascii=False).encode()
            guardian=P.guardian_failure_locator(w['case'],w['budget'].member_reference('closure.json'))
            for label,raw in [('duplicate-key',duplicate),('noncanonical',pretty),
                              ('nonfinite',b'{"untrusted":NaN,'+original.lstrip()[1:])]:
                ledger.write_bytes(raw)
                with self.subTest(label=label),self.assertRaises((ValueError,RuntimeError)):
                    P.resolve_owner_failure_terminal(w['case'],compact,expected_source=source,expected_candidate=X.CID)
                with self.subTest(guardian=label),self.assertRaises((ValueError,RuntimeError)):
                    P.resolve_guardian_failure_locator(w['case'],guardian,expected_source=source,expected_candidate=X.CID)
                ledger.write_bytes(original)
            for n in(float(compact['originalBytes']),True,0,-1,65537):
                with self.subTest(length=n),self.assertRaises((ValueError,RuntimeError)):
                    P.resolve_owner_failure_terminal(w['case'],{**compact,'originalBytes':n},expected_source=source,expected_candidate=X.CID)
            # Rebind all content hashes deliberately: the semantic schema itself
            # must refuse, not merely a coincidental stale digest.
            for field,value in [('version',2.0),('version',True),('format','FOREIGN')]:
                state=json.loads(original);entry=state['failureTerminalOriginal']
                entry['terminal'][field]=value;body=P.encoded(entry['terminal'])
                entry['originalBytes']=len(body);entry['originalSHA256']=hashlib.sha256(body).hexdigest()
                changed=copy.deepcopy(compact);changed['originalBytes']=len(body);changed['originalSHA256']=entry['originalSHA256']
                changed['terminalLocator']['entrySHA256']=hashlib.sha256(P.encoded(entry)).hexdigest()
                ledger.write_bytes(P.encoded(state))
                with self.subTest(terminal=(field,value)),self.assertRaises((ValueError,RuntimeError)):
                    P.resolve_owner_failure_terminal(w['case'],changed,expected_source=source,expected_candidate=X.CID)
                ledger.write_bytes(original)

    def test_ledger_overflow_no_false_terminal_and_no_ledger_mutation(self):
        from terminal_data import late_terminal_fields
        with X.funded()as w:
            X.run_startup(E,w);owner=Q.IndependentRepairTests.owner(w)
            with w['budget']._locked():
                state=w['budget']._state();state['fixturePadding']='x'*(65536-len(P.encoded(state))-1024)
                w['budget']._save(state)
            original=w['budget'].state_path.read_bytes()
            with self.assertRaisesRegex(ValueError,'METADATA_LEDGER_BOUND'):
                owner.write('owner-terminal.json',late_terminal_fields(8),closing=True)
            self.assertEqual(w['budget'].state_path.read_bytes(),original)
            self.assertFalse((w['case']/'reports/owner-terminal.json').exists())
            self.assertNotIn('failureTerminalOriginal',w['budget'].snapshot())
            self.assertEqual(w['budget'].metadata_phase(),'FAILURE_DRAIN')


if __name__=='__main__':unittest.main()
