"""R1 reserve boundary and fixture-only publication scope checks."""
import hashlib
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
STAGE = ROOT / 'planning/betasimrc02/runtime-betasim25-repair01/runtime/source'
sys.path[:0] = [str(STAGE), str(ROOT)]
os.environ['AERIS_REPOSITORY_ROOT'] = str(ROOT)
from aeris_runtime import candidate as C

ARTIFACT_ROOT = Path('evidence/nativejournal17/candidates')


class ArtifactReserve(unittest.TestCase):
    def test_live_baseline_and_exact_one_mib_boundary(self):
        policy = C.r1_artifact_policy()
        root = ROOT / ARTIFACT_ROOT
        C.r1_verify_artifact_namespace(root)
        before = C.allocated_artifact_union(root)
        self.assertEqual(before, policy['baselineArtifactBytes'])
        ceiling = C.CAP - before - 5 * C.MIB
        self.assertEqual(C.r1_publication_projection(before, ceiling, policy['candidateLabel']), {
            'decisionSHA256': C.R1_RESERVE_SHA256,
            'remainingReserveBytes': 5 * C.MIB,
            'reserveUseBytes': C.MIB,
            'admitted': True,
        })
        self.assertFalse(C.r1_publication_projection(before, ceiling + 1, policy['candidateLabel'])['admitted'])
        for old, additional, label, error in (
            (before + 4096, 4096, policy['candidateLabel'], 'BASELINE'),
            (before, 4096, 'foreign-repair', 'LABEL'),
            (before, 0, policy['candidateLabel'], 'POSITIVE'),
            (before, True, policy['candidateLabel'], 'POSITIVE'),
        ):
            with self.assertRaisesRegex(ValueError, error):
                C.r1_publication_projection(old, additional, label)

    def test_namespace_detects_empty_failed_prefix_and_selected_scope(self):
        real = ROOT / ARTIFACT_ROOT
        policy = C.r1_artifact_policy()
        with tempfile.TemporaryDirectory(prefix='codex-tmp-r1-reserve-', dir=Path(__file__).parent) as name:
            repo = Path(name)
            root = repo / ARTIFACT_ROOT
            root.mkdir(parents=True)
            for item in real.iterdir():
                (root / item.name).touch()
            decision = repo / C.R1_RESERVE_DECISION
            decision.parent.mkdir(parents=True)
            decision.write_bytes((ROOT / C.R1_RESERVE_DECISION).read_bytes())
            current = C.CAP - 5 * C.MIB
            selected = {
                'label': policy['candidateLabel'],
                'artifactReserveDecisionSHA256': C.R1_RESERVE_SHA256,
                'externalFrozenSHA256': {C.R1_RESERVE_DECISION: C.R1_RESERVE_SHA256},
            }
            digest = hashlib.sha256(C.canonical(selected)).hexdigest()
            with patch.object(C, 'repository', return_value=repo):
                C.r1_verify_artifact_namespace(root)
                self.assertFalse(C.artifact_reserve_cut(current)['artifactWholeAdmitted'])
                self.assertFalse(C.artifact_reserve_cut(current, {**selected, 'label': 'other'})['artifactWholeAdmitted'])
                with self.assertRaisesRegex(ValueError, 'ARTIFACT_MISSING'):
                    C.artifact_reserve_cut(current, selected)
                with C._r1_publication_lock(root) as fd:
                    with self.assertRaises(BlockingIOError), C._r1_publication_lock(root):
                        self.fail('a second lock acquired the same directory')
                    (root / digest).mkdir()
                    os.fsync(fd)
                with self.assertRaisesRegex(ValueError, 'ONE_PUBLICATION_NAMESPACE'):
                    C.r1_verify_artifact_namespace(root)
                self.assertTrue(C.artifact_reserve_cut(current, selected)['artifactReserveBoundToR1'])
                self.assertFalse(C.artifact_reserve_cut(current + 1, selected)['artifactWholeAdmitted'])
                with self.assertRaisesRegex(ValueError, 'SELECTED_ARTIFACT_DECISION'):
                    C.artifact_reserve_cut(current, {**selected, 'artifactReserveDecisionSHA256': '0' * 64})
                decision.write_bytes(b'{}\n')
                with self.assertRaisesRegex(ValueError, 'DECISION_SHA'):
                    C.artifact_reserve_cut(current, selected)


if __name__ == '__main__':
    unittest.main(verbosity=2)
