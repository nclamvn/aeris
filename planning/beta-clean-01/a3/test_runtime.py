"""Regression checks for the sealed WorkbenchRuntime input boundary."""

from pathlib import Path
import subprocess
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'a0')]
from build import BASE, BASE_PATH, REPO, ZIP, base_manifest
from polygon_capsule import load, sha, use_selected


class WorkbenchCandidateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = base_manifest()
        cls.digest = sha(ZIP.read_bytes())
        _, cls.source, _, _ = load(ZIP, cls.digest, BASE_PATH, cls.base)

    def arguments(self, slot='m5001'):
        return dict(evidence=REPO / 'evidence/betarc01' / slot, planning=REPO / 'planning/betarc01',
                    spec=REPO / 'planning/beta-clean-01/draft/emulator-spec.json')

    def test_original_directory_dispatch(self):
        subprocess.run([sys.executable, '-I', '-S', '-B', str(Path(__file__)), 'legacy'],
                       check=True, timeout=20)

    def test_zip_binds_runtime_spec_role_and_base(self):
        with use_selected(ZIP, self.source):
            from aeris_runtime.product_runtime import WorkbenchRuntime
            v = WorkbenchRuntime(ZIP, self.digest, **self.arguments())
            self.assertEqual(v.manifest['candidateCapsule']['sha256'], self.digest)
            self.assertEqual(v.manifest['sourceSHA256']['aeris_runtime/product_runtime.py'],
                             sha(self.source['aeris_runtime/product_runtime.py']))
            self.assertEqual(v.manifest['native'], self.base['native'])
            self.assertEqual(v.candidate, BASE_PATH)
            self.assertEqual(v.spec_raw, self.source['emulator-spec.json'])
            self.assertIsNone(v.budget)

            with self.assertRaisesRegex(ValueError, 'CAPSULE_EXACT_SHA'):
                WorkbenchRuntime(ZIP, '0' * 64, **self.arguments())
            with self.assertRaisesRegex(RuntimeError, 'ZIP_SELECTED_RUNTIME_REQUIRES_ARCHIVE'):
                WorkbenchRuntime(BASE_PATH, BASE, **self.arguments())
            with self.assertRaisesRegex(RuntimeError, 'ZIP_EXECUTION_SLOT_SCOPE'):
                WorkbenchRuntime(ZIP, self.digest, **self.arguments('r902'))
            with self.assertRaisesRegex(RuntimeError, 'ZIP_SELECTED_SPEC'):
                args = self.arguments()
                args['spec'] = REPO / 'planning/betasimrc02/runtime-betasim25-repair02/fresh-emulator-spec.json'
                WorkbenchRuntime(ZIP, self.digest, **args)


if __name__ == '__main__':
    if sys.argv[1:] == ['legacy']:
        base = base_manifest()
        from aeris_runtime.product_runtime import WorkbenchRuntime
        args = WorkbenchCandidateTests().arguments('m4901')
        args['spec'] = REPO / 'planning/betasimrc02/runtime-betasim25-repair02/fresh-emulator-spec.json'
        v = WorkbenchRuntime(BASE_PATH, BASE, **args)
        assert v.manifest == base and v.candidate == BASE_PATH
    else:
        unittest.main()
