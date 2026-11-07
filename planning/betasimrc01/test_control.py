import copy
import json
from pathlib import Path
import unittest

from planning.betasimrc01.control import ReleaseSequence, forecast, schedule, validate, MIB

ROOT = Path(__file__).resolve().parents[2]


class CampaignContract(unittest.TestCase):
    def setUp(self):
        self.plan = json.loads(Path(__file__).with_name('campaign.json').read_bytes())
        self.policy = json.loads((ROOT/'planning/betaandroid01/runtime/source/aeris_runtime/assets/resource-policy.json').read_bytes())
        self.policy['campaign']['newIsolatedAPKAndArchiveReserve'] = 32*MIB
        for c in self.policy['cases'].values():
            b = c['budget']
            difference = 32*MIB - b['categories']['newIsolatedAPKAndArchiveReserve']
            b['categories']['newIsolatedAPKAndArchiveReserve'] = 32*MIB
            b['taskHardPeakBytes'] += difference
            b['requiredFreeBytes'] += difference
        self.release = dict(candidate='a'*64, apk='b'*64, profile='c'*64,
                            firmware='d'*64, policy='e'*64, corpus='f'*64)

    def test_full_journal_schedule_fits_without_used_archive(self):
        result = schedule(self.plan)
        self.assertEqual((result['finalDirect'], result['finalArchived'], result['finalBatches']), (6, 18, 3))
        self.assertEqual(max(r['directReserved'] for r in result['rows']), 8)

    def test_no_corpus_case_can_disappear(self):
        self.plan['steps'].pop(6)
        with self.assertRaises(ValueError): validate(self.plan)

    def test_no_archive_boundary_change(self):
        self.plan['steps'][9]['selectedCount'] = 4
        with self.assertRaises(ValueError): schedule(self.plan)

    def test_no_timing_relaxation(self):
        for name in ('hostHealthMs', 'writerMs', 'inputFreshnessMs', 'catchupCapMs'):
            plan = copy.deepcopy(self.plan)
            plan['guards'][name] += 1
            with self.assertRaises(ValueError): validate(plan)

    def test_bool_not_valid_integer_cap(self):
        self.plan['repairVersionReservations'] = True
        with self.assertRaises(ValueError): validate(self.plan)

    def test_no_auto_archive_or_retry(self):
        for name in ('automaticArchive', 'automaticRetries', 'authorityRestorable'):
            plan = copy.deepcopy(self.plan)
            plan[name] = True
            with self.assertRaises(ValueError): validate(plan)

    def test_whole_budget_exact_boundary_and_old_pool_charge(self):
        r = forecast(self.plan, self.policy, artifact_current=25124864, free_bytes=0)
        self.assertFalse(r['diskWholeMilestoneFits'])
        self.assertTrue(r['artifactWholeMilestoneFits'])
        self.assertEqual((r['shortCases'], r['shortDiagnosticReservations'], r['longCases']), (18, 2, 1))
        for free, admitted in ((r['requiredFreeBytes']-1, False), (r['requiredFreeBytes'], True)):
            result = forecast(self.plan, self.policy, artifact_current=25124864, free_bytes=free)
            self.assertEqual(result['diskWholeMilestoneFits'], admitted)
        result = forecast(self.plan, self.policy, artifact_current=32*MIB, free_bytes=2**50)
        self.assertFalse(result['artifactWholeMilestoneFits'])

    def test_policy_cannot_silently_reduce_recording_budget(self):
        self.policy['cases']['180']['budget']['taskHardPeakBytes'] -= 1
        with self.assertRaises(ValueError): forecast(self.plan, self.policy, artifact_current=0, free_bytes=2**50)

    def test_single_release_and_order(self):
        s = ReleaseSequence(self.plan, self.release)
        with self.assertRaises(ValueError): s.reserve('cold-first', self.release)
        changed = {**self.release, 'apk': '0'*64}
        with self.assertRaises(ValueError): s.reserve('install', changed)
        s.reserve('install', self.release)
        with self.assertRaises(ValueError): s.reserve('install', self.release)
        s.complete_verified_step('install')
        s.reserve('cold-first', self.release)

    def test_restart_latches_unknown_and_never_restores_authority(self):
        s = ReleaseSequence(self.plan, self.release)
        s.reserve('install', self.release)
        result = s.restart()
        self.assertFalse(result['authorityRestored'])
        self.assertFalse(result['runtimeAcceptance'])
        with self.assertRaises(ValueError): s.complete_verified_step('install')
        with self.assertRaises(ValueError): s.reserve('install', self.release)

    def test_completion_is_not_exposed_as_a_pass_summary_api(self):
        s = ReleaseSequence(self.plan, self.release)
        with self.assertRaises(ValueError): s.complete_verified_step('install')
        self.assertFalse(s.restart()['runtimeAcceptance'])


if __name__ == '__main__': unittest.main()
