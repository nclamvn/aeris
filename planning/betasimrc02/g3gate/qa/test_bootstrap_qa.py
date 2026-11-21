"""Independent cold-gate wrapper fault tests; fake pipes, no process launch."""
from pathlib import Path
import hashlib
import json
import os
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from planning.betasimrc02.g3gate import root

HERE=Path(__file__).parent

def sha(b):return hashlib.sha256(b).hexdigest()

class ColdGateWrapperQA(unittest.TestCase):
    def invoke(self,mutate=lambda doc,summary,options:None):
        with tempfile.TemporaryDirectory(prefix='codex-tmp-g3-wrapper-qa-20261108-',dir=HERE) as name:
            repo=Path(name).resolve()
            names=('planning/betasimrc02/g3gate/gate.py','planning/betasimrc02/g3gate/policy.json')
            for n in names:
                p=repo/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(n.encode())
            graph={'pins':{n:sha((repo/n).read_bytes())for n in names}}
            relative='evidence/betasim-g3-gate/check-20261108T144000000000Z/result.json'
            doc={'format':'aeris-g3-separated-history-runtime-check','version':1,
              'historicalCompleteness':'INCOMPLETE_KNOWN_GAP',
              'historicalPreservationDelta':'STABLE_KNOWN_GAP_ONLY',
              'currentRuntimeSourceIntegrity':'PASS','historicalEligibilityOnly':True,
              'actorsAuthorized':False,'historicalOriginalCheckerStatus':'FAIL',
              'executionAdmission':'NOT_GRANTED_ALL_EXISTING_GATES_STILL_REQUIRED',
              'targetRestored':False,'guardsChanged':False,'ENDUREHistoryRewritten':False,
              'gateSourceSHA256':graph['pins'][names[0]],'policySHA256':graph['pins'][names[1]],
              'runtime':{'capture':{'startedHostNs':15,'finishedHostNs':16,'classifiedHostNs':17}}}
            summary={'report':relative};options={'exit':0,'stderr':b'','changeCode':False,'wrongSHA':False,'duplicateSummary':False}
            mutate(doc,summary,options)
            raw=json.dumps(doc).encode();p=repo/relative;p.parent.mkdir(parents=True);p.write_bytes(raw)
            summary['reportSHA256']='f'*64 if options['wrongSHA']else sha(raw)
            stdout=json.dumps(summary).encode()
            if options['duplicateSummary']:stdout=stdout[:-1]+b',"report":"different"}'
            def popen(*args,**kwargs):
                if options['changeCode']:(repo/names[0]).write_bytes(b'changed-during-gate')
                streams=[]
                for data in [stdout,options['stderr']]:
                    r,w=os.pipe();os.write(w,data);os.close(w);streams.append(os.fdopen(r,'rb',buffering=0))
                return SimpleNamespace(stdout=streams[0],stderr=streams[1],wait=lambda timeout:options['exit'],poll=lambda:options['exit'],kill=lambda:None)
            ticks=iter([10,11,12,30,31,32])
            with patch.object(root,'ROOT',repo),patch.object(root.subprocess,'Popen',side_effect=popen) as process,patch.object(root.time,'monotonic_ns',side_effect=lambda:next(ticks)):
                error=None;result=None
                try:result=root.historical_gate(graph)
                except BaseException as e:error=e
            return error,result,process.call_count

    def test_current_digest_bound_eligibility_is_still_not_authority(self):
        error,result,calls=self.invoke()
        self.assertIsNone(error);self.assertEqual(calls,1)
        self.assertTrue(result['historicalEligibilityOnly']);self.assertFalse(result['actorsAuthorized'])

    def test_replayed_old_capture_rejected(self):
        error,_,_=self.invoke(lambda d,s,o:d['runtime']['capture'].update(startedHostNs=1,finishedHostNs=2,classifiedHostNs=3))
        self.assertIn('HISTORY_REPORT_FRESH_CURRENT_PROCESS',str(error))

    def test_missing_failure_or_authority_result_rejected(self):
        for key,value in [('actorsAuthorized',True),('actorsAuthorized',0),('historicalOriginalCheckerStatus','PASS'),('historicalCompleteness','COMPLETE'),('guardsChanged',True)]:
            with self.subTest(key=key,value=value):
                error,_,_=self.invoke(lambda d,s,o:d.update({key:value}))
                self.assertIsNotNone(error)

    def test_unbound_result_or_changed_policy_rejected(self):
        error,_,_=self.invoke(lambda d,s,o:o.update(wrongSHA=True))
        self.assertIn('HISTORY_REPORT_SHA',str(error))
        error,_,_=self.invoke(lambda d,s,o:d.update(policySHA256='f'*64))
        self.assertIn('HISTORY_REPORT_HELD_CODE',str(error))

    def test_gate_source_changed_during_run_rejected(self):
        error,_,_=self.invoke(lambda d,s,o:o.update(changeCode=True))
        self.assertIn('HISTORY_GATE_CHANGED_DURING_RUN',str(error))

    def test_subprocess_error_or_stderr_cannot_use_published_result(self):
        for option,value in [('exit',1),('stderr',b'traceback')]:
            error,_,_=self.invoke(lambda d,s,o:o.update({option:value}))
            self.assertIn('HISTORY_GATE_COMPLETE_EXIT',str(error))

    def test_report_path_escape_and_duplicate_summary_rejected(self):
        error,_,_=self.invoke(lambda d,s,o:s.update(report='../old/result.json'))
        self.assertIn('HISTORY_REPORT_SCOPE',str(error))
        error,_,_=self.invoke(lambda d,s,o:o.update(duplicateSummary=True))
        self.assertIn('DUPLICATE_JSON_KEY',str(error))


class SourceAndReserveQA(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import sys
        repo=Path(__file__).resolve().parents[4]
        sys.path[:0]=[str(repo/'planning/betasimrc02/g3gate/runtime/source'),str(repo)]

    def test_candidate_origin_guard_rejects_preparation_runtime(self):
        import aeris_runtime
        from aeris_runtime.entry import module_origin_receipt
        repo=Path(__file__).resolve().parents[4]
        self.assertTrue(Path(aeris_runtime.__file__).resolve().is_relative_to(repo/'planning/betasimrc02/g3gate/runtime/source'))
        with self.assertRaisesRegex(RuntimeError,'ACTIVE_OR_CACHED_RUNTIME_ORIGIN'):
            module_origin_receipt(repo/'evidence/nativejournal17/candidates'/('a'*64))

    def test_derived_source_exact_three_changes_and_no_staging_external_import(self):
        repo=Path(__file__).resolve().parents[4];here=repo/'planning/betasimrc02/g3gate'
        record=json.loads((here/'derivation02.json').read_bytes())
        self.assertEqual(record['baseFiles'],182);self.assertEqual(record['derivedFiles'],182)
        self.assertEqual(set(record['changedFiles']),{'aeris_runtime/inventory.py','aeris_runtime/assets/product-input-closure.json','aeris_runtime/assets/pipeline-writer-pins.json'})
        self.assertEqual(len(record['newEntryPoints']),8)
        for logical,h in record['sourceSHA256'].items():
            p=here/'runtime/source'/logical
            self.assertEqual(sha(p.read_bytes()),h)
        for logical,h in record['baseSourceSHA256'].items():
            self.assertEqual(sha((repo/'planning/betasimrc02/g3live/runtime/source'/logical).read_bytes()),h)
        self.assertFalse(any('/g3gate/runtime/source/' in n for n in record['productSourceSHA256']))
        self.assertEqual(record['nativeBuildReceiptSHA256'],sha((repo/'evidence/betaandroid01/fresh-native-build01.json').read_bytes()))
        self.assertFalse(record['independentQAGate'])

    def test_reserve_deduplicates_current_diagnostic_allocation_and_never_adds_credit(self):
        import stat
        from aeris_runtime import candidate
        from planning.betasimrc02.g3live import admission
        base={'diskWholeAdmitted':True,'artifactWholeAdmitted':True,'metadataSourceInventoryAdmitted':True,'currentHostMetadataBytes':99*2**20,'futureSharedMetadataBytes':0,'metadataCapBytes':100*2**20}
        def walk(path,visit,**kwargs):
            v=SimpleNamespace(st_dev=1,st_ino=2,st_mode=stat.S_IFREG,st_blocks=2048)
            visit('same-a',v);visit('same-b',v)
            visit('directory',SimpleNamespace(st_dev=1,st_ino=3,st_mode=stat.S_IFDIR,st_blocks=4096))
        with patch.object(admission,'assess',return_value=base),patch.object(candidate,'walk_allocations',side_effect=walk):
            value=root.resource_admission()
            self.assertEqual(value['gateDiagnosticActualAllocatedBytes'],2**20)
            self.assertEqual(value['gateDiagnosticRemainingReserveBytes'],2**20)
            self.assertEqual(value['wholeMetadataWithGateReserveBytes'],100*2**20)
            self.assertTrue(value['metadataSourceInventoryAdmitted'])
            base['metadataSourceInventoryAdmitted']=False
            self.assertFalse(root.resource_admission()['metadataSourceInventoryAdmitted'])
            base['metadataSourceInventoryAdmitted']=True;base['currentHostMetadataBytes']+=1
            self.assertFalse(root.resource_admission()['metadataSourceInventoryAdmitted'])

    def test_reserve_rejects_foreign_cap_invalid_types_or_overfilled_diagnostics(self):
        import stat
        from aeris_runtime import candidate
        from planning.betasimrc02.g3live import admission
        base={'diskWholeAdmitted':True,'artifactWholeAdmitted':True,'metadataSourceInventoryAdmitted':True,'currentHostMetadataBytes':True,'futureSharedMetadataBytes':0,'metadataCapBytes':100*2**20}
        with patch.object(admission,'assess',return_value=base),patch.object(candidate,'walk_allocations'):
            with self.assertRaisesRegex(ValueError,'GATE_METADATA_ORIGINAL_DOMAIN'):root.resource_admission()
            base['currentHostMetadataBytes']=0;base['metadataCapBytes']=101*2**20
            with self.assertRaisesRegex(ValueError,'GATE_METADATA_ORIGINAL_DOMAIN'):root.resource_admission()
        def walk(path,visit,**kwargs):visit('large',SimpleNamespace(st_dev=1,st_ino=2,st_mode=stat.S_IFREG,st_blocks=4097))
        with patch.object(admission,'assess',return_value=base),patch.object(candidate,'walk_allocations',side_effect=walk):
            with self.assertRaisesRegex(ValueError,'GATE_DIAGNOSTIC_CAP'):root.resource_admission()

if __name__=='__main__':unittest.main(verbosity=2)
