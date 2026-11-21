"""Independent planner checks. No actor, candidate, or admission is constructed."""
from pathlib import Path
import copy
import importlib.util
import json
import unittest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('independent_betasim25_plan', HERE/'budget_plan.py')
P = importlib.util.module_from_spec(spec)
spec.loader.exec_module(P)


class IndependentPlannerTests(unittest.TestCase):
    def inputs(self):
        read = lambda p: (P.ROOT/p).read_bytes()
        return [json.loads(read(P.AUDIT)),
                json.loads(read(P.RUNTIME/'assets/integrated-release.json')),
                json.loads(read(P.RUNTIME/'assets/release-plan-h13.json')),
                P.literal_return(read(P.STAGE/'funding_scope.py'), 'funded_roles')]

    def test_every_failure_position_is_conservatively_funded(self):
        for count in range(1, 22):
            b = P.control_bound(count)
            for failed in range(count):
                # Intent/result frames for completed predecessors, then one
                # intent and one uncompressed failure. Cursor/context charged.
                exact_bound = 1024 + (2*failed+2)*64 + (failed+1)*160 + failed*80 + 4096
                self.assertLessEqual(exact_bound, b['maximumControlBytes'])
                self.assertLessEqual(exact_bound, b['controlPhysicalBytes'])
            self.assertEqual(b['cohortPhysicalBytes'], b['controlPhysicalBytes']+131072+4096)
        self.assertEqual(P.control_bound(21)['controlPhysicalBytes'], 16384)
        for invalid in (True, False, 0, 22, 21.0, '21', None):
            with self.assertRaises(ValueError):
                P.control_bound(invalid)

    def test_full21_original_plan_join_and_deadlines_are_data(self):
        q = P.propose(*self.inputs())
        roles = q['roleMatrix']
        self.assertEqual(len(roles), 21)
        self.assertEqual(len({r['slot'] for r in roles}), 21)
        self.assertEqual([r['index'] for r in roles], list(range(21)))
        self.assertEqual([r['role'] for r in roles[-5:]],
                         ['link-loss','ap-reboot','ap-observation','native-restart','integrated'])
        for r in roles:
            self.assertEqual(r['supervisorMaximumSeconds'],1200 if r['role']=='integrated' else 600)
        self.assertFalse(q['wholeCampaignAdmitted'])
        self.assertFalse(q['actorsAuthorized'])
        self.assertFalse(q['runtimeAssemblyCreated'])
        self.assertFalse(q['integratedClockContract']['compatible'])
        self.assertEqual(q['currentlyFundedRoleCount'], 7)
        self.assertEqual(len(q['unfundedRoles']), 14)

    def test_exact_total_and_reserves_are_not_automatic_retries(self):
        for repairs in range(3):
            q=P.diagnostic_proposal(repairs)
            self.assertEqual(q['proposedCombinedDiagnosticCapBytes'],1191936+(repairs+1)*151552)
            self.assertEqual(q['futurePhysicalBytes'],(repairs+1)*151552)
            self.assertFalse(q['automaticRetry'])
            self.assertFalse(q['actorAuthorityGranted'])
            self.assertFalse(q['deleteOldBytes'])
            self.assertFalse(q['moveOldBytes'])
            self.assertEqual(q['oldEvidenceCreditBytes'],0)
            self.assertEqual(q['failedOwnerRefundBytes'],0)
            self.assertTrue(q['oldAndNewBothChargedToGlobalMetadataAndDisk'])
        self.assertEqual(P.diagnostic_proposal()['proposedCombinedDiagnosticCapBytes'],1646592)

    def test_saved_cut_provenance_and_all_budget_domains_are_explicit(self):
        q=P.propose(*self.inputs())
        m=q['metadataSameCutProjection']
        self.assertEqual(m['projectedBytes'],104591360+454656)
        self.assertEqual(m['capBytes']-m['projectedBytes'],m['headroomBytes'])
        self.assertEqual(m['headroomBytes'],860160)
        self.assertTrue(m['snapshotOnlyNotNewAdmission'])
        self.assertEqual(m['initialAndRepairAdditionalOwnerMetadata'],'NOT_PROVED_NOT_CREDITED')
        a=q['artifactSnapshot']
        self.assertEqual(a['artifactCurrentBytes']+a['artifactVersionReserveBytes']+
                         a['headroomAfterOriginalReserveBytes'],41943040)
        self.assertFalse(a['threePreviewExampleFitsSnapshot'])
        self.assertFalse(a['previewExampleIsNewCandidateProof'])
        self.assertTrue(q['diskSnapshot']['snapshotOnlyNotAdmission'])

    def test_altered_saved_cut_or_role_join_cannot_masquerade_as_current_evidence(self):
        for domain,key in [('metadata','metadataCapBytes'),('artifact','artifactCapBytes'),
                           ('artifact','artifactVersionReserveBytes'),('diagnostic','currentBytes')]:
            args=self.inputs();args[0][domain][key]+=4096
            with self.assertRaises(ValueError):P.propose(*args)
        for mutation in ('role','duration','slotcount','activeaudit'):
            args=self.inputs()
            if mutation=='role':args[2]['roles']['integrated']['stepId']='polygon-3'
            elif mutation=='duration':args[2]['roles']['integrated']['seconds']=600
            elif mutation=='slotcount':args[1]['steps'].pop()
            else:args[0]['actorsStarted']=True
            with self.assertRaises(ValueError):P.propose(*args)

    def test_raw_exhaustion_never_claims_full_error_retention(self):
        for prefix in range(21):
            q=P.raw_failure_bound(prefix,131072)
            self.assertEqual(q['requestedWorstCaseBytes'],prefix*4096+131072)
            self.assertEqual(q['allFailureBytesGuaranteed'],prefix==0)
            self.assertEqual(q['quotaExhaustionOutcome'],
                             'INCOMPLETE_STOP_PRESERVE_CAPTURED_BYTES_NO_RETRY')
        q=P.historical_evidence([{'path':'history/original','sha256':'0'*64}])
        self.assertFalse(q['actorAuthorityGranted'])
        self.assertFalse(q['oldProofRestoresAuthority'])
        self.assertTrue(q['newGenesisRequired'])
        self.assertTrue(q['newColdBootsRequired'])


if __name__=='__main__':
    unittest.main()
