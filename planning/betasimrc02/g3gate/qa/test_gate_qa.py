"""Independent adversarial tests. Synthetic fresh-capture data is not live credit."""
from pathlib import Path
import copy
import hashlib
import json
import tempfile
import unittest
from unittest.mock import patch

from planning.betasimrc02.g3gate import gate

ROOT=Path(__file__).resolve().parents[4]
FIXTURE=ROOT/'evidence/betasim-g3-live/recheck-20261108/restore679-post/protected01.stdout'


class IndependentGateQA(unittest.TestCase):
    def setUp(self):
        self.report=json.loads(FIXTURE.read_bytes())
        self.value={'target':gate.TARGET,'originalSHA256':gate.ORIGINAL,
          'allowedPreexistingDifferences':copy.deepcopy(self.report['different']),
          'protectedPaths':68626,'explicitLinkTargets':82,'matchedSymlinkCount':30,
          'baselineCandidateManifests':50,'baselineCandidateReferences':9875,
          'checker':'planning/betasimrc01/protect.py',
          'anchors':{'planning/betasimrc01/protect.py':'1'*64}}
        self.runtime={'candidateManifests':50,'candidateReferences':9875,
          'anchorsVerifiedBeforeAndAfter':True,'targetLexicallyAbsent':True,
          'sourceClosureVerified':True,'runtimeResearchDependencies':[],
          'heldCandidateIdentityVerified':True,
          'capture':{'freshOriginalSubprocess':True,'exit':0,'stderrBytes':0,
            'complete':True,'startedHostNs':1,'finishedHostNs':2,'classifiedHostNs':3,
            'originalCheckerSHA256':'1'*64,'stdoutSHA256':'2'*64}}

    def classify(self):
        return gate.classify(self.report,self.value,self.runtime)

    def reject(self):
        with self.assertRaises((ValueError,KeyError,TypeError)):
            self.classify()

    def test_exact_gap_keeps_history_fail_and_never_grants_execution(self):
        before=copy.deepcopy((self.report,self.value,self.runtime))
        result=self.classify()
        self.assertEqual(result['historicalCompleteness'],'INCOMPLETE_KNOWN_GAP')
        self.assertEqual(result['historicalOriginalCheckerStatus'],'FAIL')
        self.assertFalse(result['actorsAuthorized'])
        self.assertEqual(result['nativeProfileQualification'],'NOT_CHECKED')
        self.assertEqual(result['executionAdmission'],'NOT_GRANTED_ALL_EXISTING_GATES_STILL_REQUIRED')
        self.assertEqual((self.report,self.value,self.runtime),before)

    def test_new_missing_endure_or_other_file_rejected(self):
        for name in ['evidence/endure20/raw.jsonl','research/new.pyc','native.apk']:
            with self.subTest(name=name):
                self.report['missing']=[gate.TARGET,name];self.reject()

    def test_wrong_target_and_sha_are_not_disposition(self):
        for key,value in [('target','research/other.pyc'),('originalSHA256','f'*64)]:
            original=self.value[key];self.value[key]=value;self.reject();self.value[key]=original

    def test_no_omitted_extra_or_duplicate_report_fields(self):
        for key in list(self.report):
            original=self.report.pop(key);self.reject();self.report[key]=original
        self.report['skip']=True;self.reject()
        with self.assertRaises(ValueError):gate.decode(b'{"status":"FAIL","status":"PASS"}')

    def test_arbitrary_pyc_and_false_history_pass_rejected(self):
        self.report['missing']=['research/other/__pycache__/other.cpython-314.pyc'];self.reject()
        self.report['missing']=[gate.TARGET];self.report['status']='PASS';self.reject()

    def test_corruption_links_manifests_candidates_block(self):
        for key in ['unexpectedDifferent','wrongLinkTargets','manifestErrors','candidateIssues']:
            self.report[key]=['changed'];self.reject();self.report[key]=[]

    def test_preexisting_difference_hash_cannot_expand(self):
        self.report['different'][0]['actualSHA256']='f'*64;self.reject()

    def test_counts_typed_and_conserved(self):
        for key in ['protectedPaths','contentMatched','contentMatchedThroughExistingSymlink','explicitLinkTargets','candidateManifests','candidateReferences']:
            original=self.report[key]
            for value in [True,-1,str(original)]:
                with self.subTest(key=key,value=value):self.report[key]=value;self.reject()
            self.report[key]=original
        self.report['contentMatched']-=1;self.reject()

    def test_candidate_scope_and_low_membership_rejected(self):
        self.report['candidateManifests']=self.runtime['candidateManifests']=49;self.reject()
        self.report['candidateManifests']=self.runtime['candidateManifests']=50
        self.report['candidateReferences']=self.runtime['candidateReferences']=9874;self.reject()

    def test_new_candidate_requires_both_actual_audits_agree(self):
        self.runtime['candidateManifests']=51;self.reject()
        self.report['candidateManifests']=51
        self.runtime['candidateReferences']=self.report['candidateReferences']=10000
        self.assertFalse(self.classify()['actorsAuthorized'])

    def test_source_identity_anchors_and_lexical_absence_required(self):
        for key in ['anchorsVerifiedBeforeAndAfter','targetLexicallyAbsent','sourceClosureVerified','heldCandidateIdentityVerified']:
            self.runtime[key]=False;self.reject();self.runtime[key]=True
        self.runtime['runtimeResearchDependencies']=[gate.TARGET];self.reject()

    def test_capture_stale_partial_error_and_replay_rejected(self):
        cap=self.runtime['capture']
        for key,value in [('freshOriginalSubprocess',False),('complete',False),('exit',-6),('stderrBytes',1),('originalCheckerSHA256','f'*64),('startedHostNs',False),('finishedHostNs',0),('classifiedHostNs',30000000003)]:
            original=cap[key];cap[key]=value;self.reject();cap[key]=original
        cap['finishedHostNs']=300000000002;cap['classifiedHostNs']=300000000003;self.reject()

    def test_capture_schema_does_not_accept_false_count_or_nonhex_digest(self):
        cap=self.runtime['capture'];cap['stderrBytes']=False;self.reject()
        cap['stderrBytes']=0;cap['stdoutSHA256']='z'*64;self.reject()

    def test_report_cannot_claim_writes_or_execution(self):
        for key in ['protectedTargetWrites','candidateWrites','ENDUREHistoryRewritten','continuousPathPresenceClaim','AndroidStarted']:
            self.report[key]=True;self.reject();self.report[key]=False

    def test_source_identity_rejects_loaded_gate_drift_and_changed_policy(self):
        original={'gateSHA256':'a'*64,'policySHA256':'b'*64}
        with patch.object(gate,'source_identity',return_value=original):
            gate.require_same_source(original)
            with self.assertRaises(ValueError):gate.require_same_source({**original,'policySHA256':'c'*64})
        with patch.object(gate,'digest',return_value='f'*64):
            with self.assertRaisesRegex(ValueError,'LOADED_GATE_SOURCE_DRIFT'):gate.source_identity()

    def test_inspect_refuses_source_change_during_capture_proof_or_publication(self):
        for boundary in ['capture','runtime','publication']:
            with self.subTest(boundary=boundary), tempfile.TemporaryDirectory(prefix='codex-tmp-g3-gate-qa-20261108-',dir=Path(__file__).parent) as name:
                root=Path(name).resolve();evidence=root/'evidence';state={'changed':False}
                identity={'gateSHA256':'a'*64,'policySHA256':'b'*64}
                def source_identity():return {**identity,'policySHA256':'c'*64} if state['changed'] else dict(identity)
                def capture(value):
                    if boundary=='capture':state['changed']=True
                    cap=copy.deepcopy(self.runtime['capture']);cap.update(startedHostNs=gate.time.monotonic_ns(),finishedHostNs=gate.time.monotonic_ns())
                    return ['mock-original-checker'],{'stdout':json.dumps(self.report).encode(),'stderr':b''},cap
                def runtime(value):
                    if boundary=='runtime':state['changed']=True
                    return copy.deepcopy(self.runtime)
                original_write=gate.write_new
                def publish(path,raw):
                    original_write(path,raw)
                    if boundary=='publication' and path.name=='result.json':state['changed']=True
                with patch.object(gate,'ROOT',root),patch.object(gate,'EVIDENCE',evidence),patch.object(gate,'source_identity',side_effect=source_identity),patch.object(gate,'policy',return_value=self.value),patch.object(gate,'anchors'),patch.object(gate,'capture_checker',side_effect=capture),patch.object(gate,'runtime_proof',side_effect=runtime),patch.object(gate,'write_new',side_effect=publish):
                    with self.assertRaisesRegex(ValueError,'GATE_OR_POLICY_CHANGED_DURING_CHECK'):gate.inspect()
                failures=list(evidence.glob('check-*/failure.json'));self.assertEqual(len(failures),1)
                self.assertFalse(json.loads(failures[0].read_bytes())['actorsAuthorized'])
                self.assertEqual(len(list(evidence.glob('check-*/result.json'))),1 if boundary=='publication' else 0)

    def test_anchors_reject_directory_symlink_or_wrong_file_at_missing_target(self):
        # Only a disposable small fixture inside the QA folder, never real target.
        with tempfile.TemporaryDirectory(prefix='codex-tmp-g3-gate-qa-20261108-',dir=Path(__file__).parent) as name:
            root=Path(name).resolve();manifest=root/'manifest.json'
            manifest.write_text(json.dumps({'files':{gate.TARGET:gate.ORIGINAL}}))
            registry=root/'registry.json';registry.write_text(json.dumps({'manifest.json':hashlib.sha256(manifest.read_bytes()).hexdigest()}))
            value={**copy.deepcopy(self.value),'anchors':{},'frozenMaps':[],'registry':'registry.json','protectedManifestSHA256':json.loads(registry.read_bytes()),'protectedPaths':1}
            prior=root/FIXTURE.relative_to(ROOT);prior.parent.mkdir(parents=True)
            fixture_report={**copy.deepcopy(self.report),'protectedPaths':1}
            prior.write_text(json.dumps(fixture_report))
            target=root/gate.TARGET;target.parent.mkdir(parents=True)
            with patch.object(gate,'ROOT',root):
                gate.anchors(value)
                value['matchedSymlinkCount']=29
                with self.assertRaises(ValueError):gate.anchors(value)
                value['matchedSymlinkCount']=30
                target.mkdir()
                with self.assertRaises(ValueError):gate.anchors(value)
                target.rmdir();target.symlink_to('absent')
                with self.assertRaises(ValueError):gate.anchors(value)
                target.unlink();target.write_bytes(b'wrong-original')
                with self.assertRaises(ValueError):gate.anchors(value)


if __name__=='__main__':unittest.main(verbosity=2)
