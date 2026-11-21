"""R2 package round trips, digest joins, and the exact reserve boundary."""

import ast
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SOURCE = ROOT / 'planning/betasimrc02/runtime-betasim25-repair02/runtime/source'
ARTIFACT_ROOT = Path('evidence/nativejournal17/candidates')
R1_SHA = 'bf9139b37d36a773cf4403f6f392b4035a5554a37a615e541d354042629ea9f3'
R1 = ROOT / ARTIFACT_ROOT / R1_SHA
sys.path[:0] = [str(SOURCE), str(ROOT)]
os.environ['AERIS_REPOSITORY_ROOT'] = str(ROOT)

from aeris_runtime import artifact_storage, candidate as C


def file_bytes(value):
    return C.canonical(value) + b'\n'


class CompactCandidate(unittest.TestCase):
    def test_r1_original_and_r2_manifest_storage_round_trip(self):
        old_raw = (R1 / 'candidate.json').read_bytes()
        old = C.read_manifest(R1)
        self.assertEqual(file_bytes(old), old_raw)
        subprocess.run(
            [sys.executable, '-I', '-S', '-B', '-c',
             "import sys; from pathlib import Path; path = Path(sys.argv[1]); "
             "sys.path[:0] = [str(path / 'source'), sys.argv[2]]; "
             "from aeris_runtime.candidate import load; load(path, path.name)",
             str(R1), str(ROOT)],
            cwd=ROOT, check=True, timeout=30,
        )
        logical = {**old, 'label': C.R2_LABEL}
        compact = C.compact_manifest(logical)
        self.assertGreater(len(file_bytes(logical)) - len(file_bytes(compact)), 128 * 1024)
        self.assertNotIn('productInputClosure', compact)
        self.assertNotIn('productSourceSHA256', compact)
        self.assertNotIn('sourceSHA256', compact)

        with tempfile.TemporaryDirectory(prefix='codex-tmp-r2-package-', suffix='-20261111', dir=HERE) as name:
            directory = Path(name)
            stored = directory / 'candidate.json'
            graph = directory / 'source' / C.PRODUCT_GRAPH_SOURCE
            graph.parent.mkdir(parents=True)
            original = (R1 / 'source' / C.PRODUCT_GRAPH_SOURCE).read_bytes()
            graph.write_bytes(original)
            stored.write_bytes(file_bytes(compact))
            self.assertEqual(C.read_manifest(directory), logical)
            for bad in (
                {**compact, C.GRAPH_DIGEST: '0' * 64},
                {**compact, C.PRODUCT_PINS_DIGEST: '0' * 64},
                {**compact, C.SOURCE_PINS_DIGEST: '0' * 64},
                {**compact, C.SOURCE_PINS_DELTA: {'set': {C.PRODUCT_GRAPH_SOURCE: '0' * 64}, 'remove': []}},
                {**compact, 'productInputClosure': old['productInputClosure']},
                {**compact, 'label': 'foreign-repair'},
            ):
                stored.write_bytes(file_bytes(bad))
                with self.assertRaisesRegex(ValueError, 'R2_'):
                    C.read_manifest(directory)
            stored.write_bytes(file_bytes(compact))
            graph.write_bytes(original + b' ')
            with self.assertRaisesRegex(ValueError, 'GRAPH_'):
                C.read_manifest(directory)
            stored.write_bytes(b'x' * (256 * 1024 + 1))
            with self.assertRaisesRegex(ValueError, 'REGULAR_256K'):
                C.read_manifest(directory)
            stored.unlink()
            stored.symlink_to(R1 / 'candidate.json')
            with self.assertRaisesRegex(ValueError, 'MANIFEST_NO_SYMLINK'):
                C.read_manifest(directory)

    def test_compact_qa_retains_evidence_and_verifies_all_pins(self):
        manifest = C.read_manifest(R1)
        gate = {
            'status': 'PASS',
            'sourceSHA256': manifest['sourceSHA256'],
            'productSourceSHA256': manifest['productSourceSHA256'],
            'nativeBuildReceiptSHA256': manifest['native']['buildReceiptSHA256'],
            'resultReference': {'path': 'fixture-proof.json', 'sha256': '1' * 64},
        }
        original = file_bytes(gate)
        raw = C.compact_qa_gate(gate, original)
        self.assertLess(len(raw), 4096)
        self.assertGreater(len(original), 65536)
        compact = json.loads(raw)
        self.assertEqual(compact['originalQAReceiptSHA256'], hashlib.sha256(original).hexdigest())
        self.assertEqual(compact['resultReference'], gate['resultReference'])
        with tempfile.TemporaryDirectory(prefix='codex-tmp-r2-qa-', suffix='-20261111', dir=HERE) as name:
            path = Path(name)
            stored = path / 'qa-gate.json'
            stored.write_bytes(raw)
            manifest['qaGateSHA256'] = hashlib.sha256(raw).hexdigest()
            C._verify_r2_qa(path, manifest)
            for field in ('sourceSHA256Digest', 'productSourceSHA256Digest', 'nativeBuildReceiptSHA256'):
                modified = file_bytes({**compact, field: '0' * 64})
                stored.write_bytes(modified)
                # Even a new outer digest cannot hide an inconsistent reference.
                manifest['qaGateSHA256'] = hashlib.sha256(modified).hexdigest()
                with self.assertRaisesRegex(ValueError, 'R2_COMPACT_QA_GATE_JOIN'):
                    C._verify_r2_qa(path, manifest)

    def test_exact_r2_reserve_boundary_and_failed_prefix(self):
        artifact = ROOT / ARTIFACT_ROOT
        current = C.allocated_artifact_union(artifact)
        policy = C.r2_artifact_policy()
        self.assertEqual(current, policy['baselineArtifactBytes'])
        C.r2_verify_artifact_namespace(artifact)
        ceiling = C.CAP - current - 5 * C.MIB
        self.assertEqual(ceiling, 389120)
        self.assertTrue(C.r2_publication_projection(current, ceiling, C.R2_LABEL)['admitted'])
        self.assertFalse(C.r2_publication_projection(current, ceiling + 1, C.R2_LABEL)['admitted'])
        with self.assertRaisesRegex(ValueError, 'BASELINE'):
            C.r2_publication_projection(current + 4096, 4096, C.R2_LABEL)
        with tempfile.TemporaryDirectory(prefix='codex-tmp-r2-reserve-', suffix='-20261111', dir=HERE) as name:
            repo = Path(name)
            root = repo / ARTIFACT_ROOT
            root.mkdir(parents=True)
            for original in artifact.iterdir():
                (root / original.name).touch()
            for decision in (C.R1_RESERVE_DECISION, C.R2_RESERVE_DECISION):
                path = repo / decision
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes((ROOT / decision).read_bytes())
            manifest = {
                'label': C.R2_LABEL,
                'artifactReserveDecisionSHA256': C.R2_RESERVE_SHA256,
                'externalFrozenSHA256': {C.R2_RESERVE_DECISION: C.R2_RESERVE_SHA256},
            }
            selected = hashlib.sha256(C.canonical(manifest)).hexdigest()
            with patch.object(C, 'repository', return_value=repo):
                C.r2_verify_artifact_namespace(root)
                with self.assertRaisesRegex(ValueError, 'ARTIFACT_MISSING'):
                    C.artifact_reserve_cut(current + 4096, manifest)
                with C._r1_publication_lock(root):
                    with self.assertRaises(BlockingIOError), C._r1_publication_lock(root):
                        self.fail('a second publication lock acquired the directory')
                    (root / selected).mkdir()
                with self.assertRaisesRegex(ValueError, 'ONE_PUBLICATION_NAMESPACE'):
                    C.r2_verify_artifact_namespace(root)
                admitted = C.artifact_reserve_cut(current + ceiling, manifest)
                self.assertTrue(admitted['artifactReserveBoundToR2'])
                self.assertTrue(admitted['artifactWholeAdmitted'])
                self.assertFalse(C.artifact_reserve_cut(current + ceiling + 1, manifest)['artifactWholeAdmitted'])

    def test_historical_catalogue_derives_exact_original_members(self):
        frozen_source = (R1 / 'source/aeris_runtime/candidate.py').read_text()
        assignment = next(node for node in ast.parse(frozen_source).body
                          if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and
                          target.id == 'OLD15_MEMBERS' for target in node.targets))
        self.assertEqual(C.old15_members(ROOT / C.OLD15_ARTIFACTS), set(ast.literal_eval(assignment.value)))

    @unittest.skipUnless(sys.platform == 'darwin', 'APFS staging requires Darwin')
    def test_apfs_staging_counts_all_forks_after_hardlink_and_leaves_original(self):
        name = 'aeris_runtime/product_runtime.py'
        original = SOURCE / name
        raw = original.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        with tempfile.TemporaryDirectory(prefix='codex-tmp-r2-alloc-', suffix='-20261111', dir=HERE) as temp:
            scratch = Path(temp) / 'staging'
            scratch.mkdir()
            objects = Path(temp) / 'objects'
            objects.mkdir()
            compressed, evidence = artifact_storage.stage_objects(objects, scratch, SOURCE / 'aeris_runtime', {name: raw}, {})
            self.assertIn(digest, compressed)
            item = compressed[digest]
            alias = objects / digest
            os.link(item.path, alias)
            os.link(item.path, objects / 'alias')
            self.assertEqual(item.path.stat().st_ino, alias.stat().st_ino)
            self.assertEqual(alias.read_bytes(), raw)
            self.assertLess(item.bytes, artifact_storage.aligned(len(raw)))
            self.assertGreater(item.bytes, alias.stat().st_blocks * 512)
            self.assertEqual(C.allocated_artifact_union(objects), objects.stat().st_blocks * 512 + item.bytes)
            self.assertEqual(evidence['physicalStagingPeakBytes'], item.bytes)
            self.assertEqual(evidence['logicalStagingPeakBytes'], len(raw))
        self.assertEqual(original.read_bytes(), raw)


if __name__ == '__main__':
    unittest.main(verbosity=2)
