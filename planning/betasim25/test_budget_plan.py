"""Pure planner QA; never executes runtime imports, publishers, or actors."""
from pathlib import Path
import copy
import importlib.util
import json
import unittest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('betasim25_budget_plan', HERE/'budget_plan.py')
P = importlib.util.module_from_spec(spec)
spec.loader.exec_module(P)


class PlannerTests(unittest.TestCase):
    def inputs(self):
        read = lambda p: (P.ROOT/p).read_bytes()
        return (json.loads(read(P.AUDIT)),
                json.loads(read(P.RUNTIME/'assets/integrated-release.json')),
                json.loads(read(P.RUNTIME/'assets/release-plan-h13.json')),
                P.literal_return(read(P.STAGE/'funding_scope.py'), 'funded_roles'))

    def test_actual_fullpool_is_never_admitted(self):
        q = P.propose(*self.inputs())
        self.assertFalse(q['wholeCampaignAdmitted'])
        self.assertFalse(q['actorsAuthorized'])
        self.assertEqual(q['status'], 'POLICY_APPROVED_RUNTIME_NOT_QUALIFIED')
        d = q['scopeAmendment']
        self.assertEqual(d['oldPhysicalBytes'], 1191936)
        self.assertEqual(d['futurePhysicalBytes'], 454656)
        self.assertEqual(d['proposedCombinedDiagnosticCapBytes'], 1646592)
        self.assertEqual(d['oldEvidenceCreditBytes'], 0)
        self.assertEqual(q['metadataSameCutProjection']['headroomBytes'], 860160)

    def test_21_roles_are_not_7_funded_roles(self):
        q = P.propose(*self.inputs())
        self.assertEqual(len(q['roleMatrix']), 21)
        self.assertEqual(sum(r['currentlyFunded'] for r in q['roleMatrix']), 7)
        self.assertEqual(len(q['unfundedRoles']), 14)
        self.assertEqual(sum(r['newGenerations'] for r in q['roleMatrix']), 24)

    def test_bound_and_role_clock_mismatch(self):
        q = P.propose(*self.inputs())
        self.assertEqual(P.control_bound(7)['maximumControlBytes'], 7680)
        b = P.control_bound(21)
        self.assertEqual(b['maximumControlBytes'], 12832)
        self.assertEqual(b['controlPhysicalBytes'], 16384)
        self.assertEqual(b['cohortPhysicalBytes'], 151552)
        self.assertFalse(b['roundtripFor21RolesProved'])
        self.assertEqual(q['integratedClockContract']['physicsSeconds'], 760)
        self.assertEqual(q['integratedClockContract']['actualSupervisorMaximumSeconds'], 1200)
        self.assertFalse(q['integratedClockContract']['compatible'])

    def test_repair_reservations_zero_one_two_only(self):
        for repairs in (0, 1, 2):
            d = P.diagnostic_proposal(repairs)
            self.assertEqual(d['futurePhysicalBytes'], (repairs+1)*151552)
            self.assertEqual(d['maximumCohorts'], repairs+1)
            self.assertFalse(d['automaticRetry'])
            self.assertFalse(d['actorAuthorityGranted'])
            self.assertEqual(d['repairRuntimeOwnerBudget'], 'NOT_PROVED_BY_DIAGNOSTIC_RESERVATION')
        for bad in (True, -1, 3, 2.0, '2'):
            with self.assertRaises(ValueError):
                P.diagnostic_proposal(bad)

    def test_old_proof_is_data_not_authority(self):
        q = P.historical_evidence([{'path':'evidence/old.json', 'sha256':'a'*64}])
        self.assertFalse(q['oldProofRestoresAuthority'])
        self.assertFalse(q['actorAuthorityGranted'])
        self.assertTrue(q['newGenesisRequired'])
        self.assertTrue(q['newColdBootsRequired'])

    def test_global_raw_failure_honesty(self):
        q = P.raw_failure_bound()
        self.assertEqual(q['requestedWorstCaseBytes'], 212992)
        self.assertFalse(q['allFailureBytesGuaranteed'])
        self.assertEqual(q['quotaExhaustionOutcome'], 'INCOMPLETE_STOP_PRESERVE_CAPTURED_BYTES_NO_RETRY')
        self.assertTrue(P.raw_failure_bound(0)['allFailureBytesGuaranteed'])

    def test_no_silent_cap_refund_or_artifact_three_versions(self):
        args = self.inputs()
        q = P.propose(*args)
        self.assertEqual(q['artifactSnapshot']['headroomAfterOriginalReserveBytes'], 1499136)
        self.assertTrue(q['artifactSnapshot']['onePreviewExampleFitsSnapshot'])
        self.assertFalse(q['artifactSnapshot']['threePreviewExampleFitsSnapshot'])
        for key, replacement in [('currentBytes', 0), ('capBytes', 1646592)]:
            bad = copy.deepcopy(args[0]); bad['diagnostic'][key] = replacement
            with self.assertRaises(ValueError):
                P.propose(bad, *args[1:])


if __name__ == '__main__':
    unittest.main()
