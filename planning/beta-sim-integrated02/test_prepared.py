"""Regression checks for the prepared commit's fail-closed filesystem boundary."""

from contextlib import contextmanager
from dataclasses import replace
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import threading
import time
import unittest

AREA = Path(__file__).resolve().parent
sys.path.insert(0, str(AREA))
import prepared_admission as admission


class PreparedTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory(prefix='.epoch-', dir=AREA)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.data = self.root / 'source'
        self.data.mkdir()
        self.file = self.data / 'input.json'
        self.file.write_bytes(b'{"input":1}\n')
        self.source = ('source-version-1',)

    def epoch(self, roots=None):
        return admission.filesystem_epoch(roots or [self.data], deadline_ns=time.monotonic_ns()+2_000_000_000)

    def make(self):
        class TestBudget:
            def _baseline_source_epoch(inner):
                return self.source

            def _deadline(inner, deadline):
                if time.monotonic_ns() >= deadline:
                    raise TimeoutError('PUBLICATION_TOTAL_DEADLINE')
        import weakref
        budget = TestBudget()
        cold = {'filesystemCut': type('Cut', (), {'inventory_json': b'{"metadataBytes":4096,"metadataOriginals":{}}\n'})(),
                'currentBytes':4096}
        prepared = admission.PreparedAdmission(weakref.ref(budget), os.getpid(), threading.get_ident(),
                  (self.data,), self.epoch(), cold, self.source, time.monotonic_ns())
        # Fixture issuance exercises consume's post-issuance invariants. The
        # production prepare and original Inventory are measured separately.
        admission._ISSUED[budget] = prepared
        return budget, prepared

    def consume(self, budget, prepared):
        return admission.consume(budget, prepared, deadline_ns=time.monotonic_ns()+2_000_000_000)

    def test_unchanged_namespace_and_one_consumption(self):
        budget, prepared = self.make()
        self.assertEqual(self.consume(budget,prepared), {'metadataBytes':4096})
        with self.assertRaisesRegex(ValueError,'SINGLE_CONSUMPTION'):
            self.consume(budget,prepared)

    def test_changed_file_cannot_reuse_after_refusal(self):
        budget, prepared = self.make()
        self.file.write_bytes(b'{"input":2}\n')
        with self.assertRaisesRegex(ValueError,'NAMESPACE_CHANGED'):
            self.consume(budget,prepared)
        self.file.write_bytes(b'{"input":1}\n')
        with self.assertRaisesRegex(ValueError,'SINGLE_CONSUMPTION'):
            self.consume(budget,prepared)

    def test_new_file_refused(self):
        budget, prepared = self.make()
        (self.data/'extra').touch()
        with self.assertRaisesRegex(ValueError,'NAMESPACE_CHANGED'):
            self.consume(budget,prepared)

    def test_missing_file_refused(self):
        budget, prepared = self.make()
        self.file.unlink()
        with self.assertRaisesRegex(ValueError,'NAMESPACE_CHANGED'):
            self.consume(budget,prepared)

    def test_same_bytes_replaced_inode_refused(self):
        budget, prepared = self.make()
        moved=self.root/'moved'
        self.file.rename(moved)
        self.file.write_bytes(moved.read_bytes())
        with self.assertRaisesRegex(ValueError,'NAMESPACE_CHANGED'):
            self.consume(budget,prepared)

    def test_ancestor_alias_refused(self):
        budget, prepared = self.make()
        self.data.rename(self.root/'moved')
        self.data.symlink_to(self.root/'moved', target_is_directory=True)
        with self.assertRaises((ValueError,OSError)):
            self.consume(budget,prepared)

    def test_leaf_alias_refused(self):
        budget, prepared = self.make()
        self.file.rename(self.root/'moved')
        self.file.symlink_to(self.root/'moved')
        with self.assertRaisesRegex(ValueError,'ALIAS_OR_SPECIAL'):
            self.consume(budget,prepared)

    def test_source_drift_refused(self):
        budget, prepared = self.make()
        self.source=('source-version-2',)
        with self.assertRaisesRegex(ValueError,'SOURCE_CHANGED'):
            self.consume(budget,prepared)

    def test_clone_is_not_issued(self):
        budget, prepared = self.make()
        with self.assertRaisesRegex(ValueError,'GENUINE_SINGLE_CONSUMPTION'):
            self.consume(budget,replace(prepared))
        self.assertEqual(self.consume(budget,prepared),{'metadataBytes':4096})

    def test_other_budget_cannot_consume(self):
        budget, prepared = self.make()
        other,_=self.make()
        with self.assertRaisesRegex(ValueError,'GENUINE_SINGLE_CONSUMPTION'):
            self.consume(other,prepared)

    def test_cross_thread_refused(self):
        budget, prepared = self.make()
        errors=[]
        def other():
            try:self.consume(budget,prepared)
            except ValueError as error:errors.append(str(error))
        thread=threading.Thread(target=other);thread.start();thread.join(timeout=2)
        self.assertEqual(len(errors),1)
        self.assertIn('GENUINE_SINGLE_CONSUMPTION',errors[0])
        self.assertEqual(self.consume(budget,prepared),{'metadataBytes':4096})

    def test_deadline_refusal(self):
        budget, prepared = self.make()
        with self.assertRaisesRegex(TimeoutError,'PUBLICATION_TOTAL_DEADLINE'):
            admission.consume(budget,prepared,deadline_ns=time.monotonic_ns()-1)

    def test_absent_tail_bound_to_original_parent(self):
        target=self.data/'new'/'child'
        before=self.epoch([target])
        (self.data/'new').mkdir()
        self.assertNotEqual(before,self.epoch([target]))

    def test_overlapping_roots_counted_once(self):
        self.assertEqual(self.epoch([self.data]), self.epoch([self.data,self.file]))

    def test_fifo_is_refused(self):
        os.mkfifo(self.data/'pipe')
        with self.assertRaisesRegex(ValueError,'ALIAS_OR_SPECIAL'):
            self.epoch()


if __name__=='__main__':
    unittest.main()
