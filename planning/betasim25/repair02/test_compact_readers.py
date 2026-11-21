"""Exercise both manifest readers and the actual writer pin check with R2 inputs."""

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
STAGE = ROOT / 'planning/betasimrc02/runtime-betasim25-repair02'
PACKAGE = STAGE / 'runtime/source/aeris_runtime'
LOADER = STAGE / 'node/verified-loader.mjs'
R1 = ROOT / 'evidence/nativejournal17/candidates/bf9139b37d36a773cf4403f6f392b4035a5554a37a615e541d354042629ea9f3'
sys.path[:0] = [str(PACKAGE.parent), str(ROOT)]
os.environ['AERIS_REPOSITORY_ROOT'] = str(ROOT)
from aeris_runtime import candidate, inventory, pipeline_contract, product_inputs


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


class CompactReaders(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory(dir=HERE, prefix='codex-tmp-r2-reader-')
        self.addCleanup(scratch.cleanup)
        self.fixture = Path(scratch.name)
        self.graph = product_inputs.validate()
        source = PACKAGE / 'assets/product-input-closure.json'
        self.graph_file = self.fixture / product_inputs.GRAPH_PATH
        self.graph_file.parent.mkdir(parents=True)
        self.graph_file.write_bytes(source.read_bytes())
        self.graph_file.chmod(0o444)
        self.manifest = candidate.read_manifest(R1)
        self.manifest.update(label=candidate.R2_LABEL, productInputClosure=self.graph,
                             productSourceSHA256=self.graph['pins'])
        self.manifest['sourceSHA256'][candidate.PRODUCT_GRAPH_SOURCE] = sha(source.read_bytes())
        self.digest = sha(candidate.canonical(self.manifest))
        self.wire = candidate.compact_manifest(self.manifest)

    def write_manifest(self):
        target = self.fixture / 'candidate.json'
        target.write_bytes(candidate.canonical(self.wire) + b'\n')
        target.chmod(0o444)

    def node(self):
        environment = {k: v for k, v in os.environ.items() if k not in ('NODE_PATH', 'NODE_OPTIONS')}
        return subprocess.run(
            ['node', '--import', str(LOADER), '--input-type=module',
             '-e', 'process.stdout.write("GRAPH_VERIFIED")', '--',
             '--manifest', str(self.fixture / 'candidate.json'), '--candidate-sha', self.digest],
            env=environment, capture_output=True, text=True, timeout=15,
        )

    def test_python_and_node_join_the_same_logical_manifest(self):
        self.write_manifest()
        self.assertEqual(candidate.read_manifest(self.fixture), self.manifest)
        self.assertNotIn('productSourceSHA256', self.wire)
        self.assertNotIn('productInputClosure', self.wire)
        self.assertNotIn('sourceSHA256', self.wire)
        process = self.node()
        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertEqual(process.stdout, 'GRAPH_VERIFIED')

    def test_both_readers_refuse_a_different_logical_pin(self):
        self.wire['compactProductSourceSHA256'] = '0' * 64
        self.write_manifest()
        with self.assertRaisesRegex(ValueError, 'R2_COMPACT_MANIFEST_GRAPH_DIGEST'):
            candidate.read_manifest(self.fixture)
        process = self.node()
        self.assertNotEqual(process.returncode, 0)
        self.assertIn('R2_GRAPH_SHA', process.stderr)

    def test_writer_digest_binds_recomputed_site_list(self):
        self.assertTrue(pipeline_contract.require_closed_contract()['metadataBoundaryClosed'])
        actual = pipeline_contract.sites(PACKAGE, include_source_sha=False)
        self.assertGreater(len(actual), 300)
        with patch.object(pipeline_contract, 'sites', return_value=actual[:-1]):
            with self.assertRaisesRegex(ValueError, 'COMPACT_WRITER_CONTRACT_DRIFT'):
                pipeline_contract.require_closed_contract()

    def test_existing_graph_is_charged_to_its_same_cut_cas_inode(self):
        path = ROOT / product_inputs.R1_GRAPH
        store = R1.parent / 'objects' / product_inputs.R1_GRAPH_SHA
        def identity(item):
            return (item.st_dev, item.st_ino, item.st_mode, item.st_nlink, item.st_size,
                    item.st_blocks, item.st_mtime_ns, item.st_ctime_ns)
        value = path.lstat()
        self.assertTrue(inventory.artifact_read_owner(
            path, value, registered={path: identity(value), store: identity(store.lstat())},
            roots=(R1.parent,),
        ))
        with self.assertRaisesRegex(ValueError, 'NO_ALIAS_OR_HARDLINK'):
            inventory.artifact_read_owner(path, value, registered={path: identity(value)},
                                          roots=(R1.parent,))


if __name__ == '__main__':
    unittest.main(verbosity=2)
