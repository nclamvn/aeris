"""Raw replay plus candidate-gate negative checks; no actor or stored mutation."""
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ACTIVE = Path(__file__).resolve().parent
ROOT = ACTIVE.parents[2]
os.environ['AERIS_REPOSITORY_ROOT'] = str(ROOT)
sys.path[:0] = [str(ACTIVE/'source'), str(ROOT)]
from aeris_runtime import current_state10 as current
from aeris_runtime import product_native09 as status
from aeris_runtime.rc01 import generation_forecast
from aeris_runtime.release_plan_h13 import role_for_slot, sdk_slots, slot


class Continuation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(status, 'verify_application_original', wraps=status.verify_application_original) as verify:
            cls.replay = current.source_replay()
        g108 = ROOT/current.G108_SESSION/'android-api'
        cls.g108_application_checks = [entry for entry in verify.call_args_list if entry.args[0] == g108]

    def test_actual_post_disposal_raw_not_qualified_and_open_unchanged(self):
        state = self.replay['asset']['state']
        self.assertEqual(self.replay['forensicPrior']['kernelBootUUID'], '925b8b64-f285-48b1-a7f2-75dc9b752a8a')
        self.assertFalse(self.replay['forensicPrior']['qualification'])
        self.assertEqual(len(self.replay['table']['files']), 90)
        self.assertEqual(self.replay['registryProof']['activeJournals'], 4)
        self.assertEqual(self.replay['registryProof']['archivedJournals'], 8)
        self.assertEqual(state['lifetimeGenerations'], 12)
        self.assertFalse(self.replay['quarantine']['closeProven'])
        self.assertEqual(len(self.g108_application_checks), 1)

    def test_new_roles_preserve_old_quota_and_reject_consumed_slots(self):
        self.assertEqual(sdk_slots(), ('m1701','m1702'))
        self.assertEqual(slot('native-gate'), 'g109')
        self.assertEqual(generation_forecast(4,'g109',remaining_generations=0)['projectedMaximumActive'], 8)
        for consumed in ('m1601','m1602','g108','m1605'):
            with self.assertRaisesRegex(ValueError, 'FOREIGN_SLOT'):
                role_for_slot(consumed)
        with self.assertRaisesRegex(ValueError, 'ACTIVE8'):
            generation_forecast(6,slot('polygon'),remaining_generations=2)

    def test_cold_gate_rejects_exact_predecessor_even_with_matching_selected_apk(self):
        state = self.replay['asset']
        old = current.previous.asset()
        with patch.object(current,'source_replay',return_value=self.replay):
            with self.assertRaisesRegex(ValueError,'EXACT90'):
                current.reconcile(ROOT/old['raw']['path'],old['raw']['sha256'],
                                  source_candidate='a'*64,native_apk_sha=state['APKSHA256'],
                                  native_source_sha=state['nativeSourceSHA256'])
            with self.assertRaisesRegex(ValueError,'CANDIDATE_APK_SOURCE'):
                current.reconcile(ROOT/current.FORENSIC_TAR,current.RAW_SHA,
                                  source_candidate='a'*64,native_apk_sha='b'*64,
                                  native_source_sha=state['nativeSourceSHA256'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
