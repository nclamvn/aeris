"""Fault tests of genuine local readers; never launch Android or subprocesses."""
import copy
import hashlib
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from . import reader_contract as contract
from .bootstrap import guarded_transport as adapter

ROOT = Path(__file__).resolve().parents[3]
BASE = ROOT / ('evidence/nativejournal17/candidates/'
    'ea5e3b3c3859ff56097b53e605940b6eb608e5b9578eeef2cc4f1e1c15776ce8/candidate.json')


def owner():
    # Builder fixture expectations are source-backed, not a runtime approval.
    # Independent QA separately uses the held finalized derivation manifest.
    manifest = json.loads(BASE.read_bytes())
    pins = dict(manifest['productSourceSHA256'])
    for name in [relative for _, relative in contract.MODULES] + [contract.SPEC]:
        pins[name] = hashlib.sha256((ROOT/name).read_bytes()).hexdigest()
    manifest['productSourceSHA256'] = pins
    manifest['productInputClosure']['pins'] = dict(pins)
    path = ROOT/contract.SPEC
    return SimpleNamespace(repo=ROOT, manifest=manifest, spec_path=path,
        specSHA256=pins[contract.SPEC], spec=json.loads(path.read_bytes()))


def foreign_reader(*args, **kwargs):
    raise AssertionError('Foreign reader must not execute')


class GenuineReaderContract(unittest.TestCase):
    def test_actual_readers_and_actual_dynamic_replay_source(self):
        result = contract.rehearse(owner())
        self.assertTrue(result['actualSourcePinAndReadIndex'])
        self.assertTrue(result['loadedReaderSourceVerifiedBeforeUse'])
        self.assertFalse(result['actorStarted'])
        self.assertFalse(result['executionAuthorized'])
        self.assertEqual(len(result['inputs']), 8)
        names = [r['path'] for r in result['inputs']]
        self.assertIn('planning/betaandroid01/fresh/runner.py', names)
        self.assertIn('planning/betaandroid01/fresh/replay.py', names)
        self.assertNotIn('planning/betasimrc02/g3reader/bootstrap/runner.py', names)

    def test_wrong_held_source_hash_rejected(self):
        o = owner()
        name = contract.MODULES[0][1]
        for table in (o.manifest['productSourceSHA256'], o.manifest['productInputClosure']['pins']):
            table[name] = 'f'*64
        with self.assertRaisesRegex(ValueError, 'SOURCE_DRIFT'):
            contract.rehearse(o)

    def test_unheld_module_rejected(self):
        o = owner()
        name = contract.MODULES[0][1]
        del o.manifest['productSourceSHA256'][name]
        del o.manifest['productInputClosure']['pins'][name]
        with self.assertRaisesRegex(ValueError, 'NOT_HELD'):
            contract.rehearse(o)

    def test_module_metadata_wrong_origin_rejected(self):
        with patch.object(contract.protocol, '__file__', str(ROOT/'wrong-runner.py')):
            with self.assertRaisesRegex(ValueError, 'MODULE_ORIGIN'):
                contract.rehearse(owner())

    def test_foreign_source_pin_replacement_not_called(self):
        with patch.object(adapter, 'source_pin', foreign_reader):
            with self.assertRaisesRegex(ValueError, 'DECLARED_FUNCTION'):
                contract.rehearse(owner())

    def test_foreign_shared_read_index_replacement_not_called(self):
        with patch.object(adapter, 'read_index', foreign_reader), \
             patch.object(contract.replay, 'read_index', foreign_reader):
            with self.assertRaisesRegex(ValueError, 'DECLARED_FUNCTION'):
                contract.rehearse(owner())

    def test_wrong_spec_identity_rejected(self):
        o = owner()
        o.spec_path = ROOT/'planning/betasimrc02/g3live/fresh-emulator-spec.json'
        with self.assertRaisesRegex(ValueError, 'SPEC_PATH'):
            contract.rehearse(o)

    def test_wrong_receiver_native_source_pin_rejected(self):
        o = owner()
        o.manifest['native']['sourcePins'][contract.RECEIVER] = 'e'*64
        with self.assertRaisesRegex(ValueError, 'FRESH_RECEIVER'):
            contract.rehearse(o)

    def test_literal_guard_drift_rejected(self):
        with patch.object(contract.admission, 'SLOT', 'm2601'):
            with self.assertRaisesRegex(ValueError, 'GUARDS_NEW_SLOT'):
                contract.rehearse(owner())

    def test_start_guardian_rejects_bad_reader_before_any_start(self):
        o = owner()
        o.guardian = SimpleNamespace(start=Mock())
        name = contract.MODULES[0][1]
        o.manifest['productSourceSHA256'][name] = 'f'*64
        o.manifest['productInputClosure']['pins'][name] = 'f'*64
        with self.assertRaisesRegex(ValueError, 'SOURCE_DRIFT'):
            adapter.start_guardian(o, [])
        o.guardian.start.assert_not_called()

    def test_run_owned_rejects_bad_reader_before_device_context(self):
        o = owner()
        name = contract.MODULES[0][1]
        o.manifest['productSourceSHA256'][name] = 'f'*64
        o.manifest['productInputClosure']['pins'][name] = 'f'*64
        with self.assertRaisesRegex(ValueError, 'SOURCE_DRIFT'):
            adapter.run_owned(o, '0'*32)


class RealBoundedReadFaults(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(prefix='codex-tmp-readers-20261108-',
                                                     dir=ROOT/'planning/betasimrc02/g3reader')
        self.addCleanup(self.directory.cleanup)
        self.repo = Path(self.directory.name)
        self.path = self.repo/'source.py'
        self.path.write_bytes(b'real bytes\n')
        h = hashlib.sha256(self.path.read_bytes()).hexdigest()
        self.o = SimpleNamespace(repo=self.repo,
             manifest={'productSourceSHA256': {'source.py': h}})

    def test_real_positive_read(self):
        self.assertEqual(contract.held_read(self.o, self.path), b'real bytes\n')

    def test_missing_declared_file_rejected(self):
        self.path.unlink()
        with self.assertRaises(FileNotFoundError):
            contract.held_read(self.o, self.path)

    def test_wrong_file_bytes_rejected(self):
        self.path.write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError, 'INPUT_PIN'):
            contract.held_read(self.o, self.path)

    def test_unheld_file_rejected_before_read(self):
        self.o.manifest['productSourceSHA256'] = {}
        with self.assertRaisesRegex(ValueError, 'UNDECLARED_READ'):
            contract.held_read(self.o, self.path)

    def test_symlink_rejected(self):
        other = self.repo/'other.py'
        self.path.rename(other)
        self.path.symlink_to(other)
        with self.assertRaisesRegex(ValueError, 'NO_SOURCE_ALIAS'):
            contract.held_read(self.o, self.path)

    def test_hardlink_rejected_by_actual_read_index(self):
        import os
        os.link(self.path, self.repo/'alias.py')
        with self.assertRaisesRegex(ValueError, 'FILE_SCOPE'):
            contract.held_read(self.o, self.path)

    def test_outside_repository_rejected(self):
        with self.assertRaisesRegex(ValueError, 'OUTSIDE_REPOSITORY'):
            contract.held_read(self.o, ROOT/'AGENTS.md')


if __name__ == '__main__':
    unittest.main()
