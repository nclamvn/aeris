"""Synthetic original-format reports; these are not Android qualification."""
import copy
import json
from pathlib import Path
import unittest
from . import gate


def fixture():
    value = gate.policy()
    report = json.loads((gate.ROOT/'evidence/betasim-g3-live/recheck-20261108/restore679-post/protected01.stdout').read_bytes())
    runtime = {'candidateManifests':50,'candidateReferences':9875,
      'anchorsVerifiedBeforeAndAfter':True,'targetLexicallyAbsent':True,
      'sourceClosureVerified':True,'runtimeResearchDependencies':[],
      'heldCandidateIdentityVerified':True,
      'capture':{'freshOriginalSubprocess':True,'exit':0,'stderrBytes':0,'complete':True,
        'startedHostNs':1_000_000_000,'finishedHostNs':2_000_000_000,
        'classifiedHostNs':2_100_000_000,
        'originalCheckerSHA256':value['anchors'][value['checker']],
        'stdoutSHA256':'a'*64}}
    return report,value,runtime


class GateTests(unittest.TestCase):
    def setUp(self): self.report,self.value,self.runtime = fixture()
    def reject(self):
        with self.assertRaises((ValueError,KeyError,TypeError)):
            gate.classify(self.report,self.value,self.runtime)
    def test_known_gap_only_is_eligibility_and_never_execution(self):
        v=gate.classify(self.report,self.value,self.runtime)
        self.assertEqual(v['historicalCompleteness'],'INCOMPLETE_KNOWN_GAP')
        self.assertEqual(v['historicalOriginalCheckerStatus'],'FAIL')
        self.assertFalse(v['actorsAuthorized'])
        self.assertEqual(v['selectedNewCandidateQualification'],'NOT_CHECKED')
    def test_second_missing_file(self):
        self.report['missing'].append('any.pyc');self.reject()
    def test_endure_missing(self):
        self.report['missing'].append('evidence/endure20/raw.jsonl');self.reject()
    def test_different_sha_disposition(self):
        self.value['originalSHA256']='f'*64;self.reject()
    def test_wrong_path_disposition(self):
        self.value['target']='research/gcs34/__pycache__/*.pyc';self.reject()
    def test_modified_document_baseline(self):
        self.report['different'][0]['actualSHA256']='f'*64;self.reject()
    def test_manifest_change(self):
        self.report['manifestErrors']=[{'path':'manifest.json','kind':'MANIFEST_MISSING_OR_DRIFT'}];self.reject()
    def test_candidate_issue(self):
        self.report['candidateIssues']=['candidate/source/a.py'];self.reject()
    def test_wrong_link(self):
        self.report['wrongLinkTargets']=['target'];self.reject()
    def test_runtime_dependency(self):
        self.runtime['runtimeResearchDependencies']=[gate.TARGET];self.reject()
    def test_target_directory_or_symlink_not_absent(self):
        self.runtime['targetLexicallyAbsent']=False;self.reject()
    def test_stale_capture(self):
        self.runtime['capture']['classifiedHostNs']=100_000_000_000;self.reject()
    def test_truncated_capture(self):
        self.runtime['capture']['complete']=False;self.reject()
    def test_failed_checker(self):
        self.runtime['capture']['exit']=1;self.reject()
    def test_unknown_fields(self):
        self.report['skipMissing']=True;self.reject()
    def test_lost_fields(self):
        del self.report['candidateScope'];self.reject()
    def test_count_conservation(self):
        self.report['contentMatched']-=1;self.reject()
    def test_boolean_integer(self):
        self.report['candidateManifests']=True;self.reject()
    def test_budget_only_is_not_integrity(self):
        self.runtime['sourceClosureVerified']=False
        self.runtime['diskWholeAdmitted']=True;self.reject()
    def test_original_checker_sha_changed(self):
        self.runtime['capture']['originalCheckerSHA256']='f'*64;self.reject()
    def test_duplicate_json_key(self):
        with self.assertRaises(ValueError):gate.decode(b'{"status":"PASS","status":"FAIL"}')
    def test_policy_original_anchors_still_current(self):
        gate.anchors(self.value)


if __name__=='__main__':unittest.main()
