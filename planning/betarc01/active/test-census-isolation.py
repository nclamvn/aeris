"""Mock monitor census and real ProductWriter/MetadataBudget, no runtime actors."""
from pathlib import Path
import argparse
import base64
import json
import os
import signal
import select
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from types import SimpleNamespace
from unittest.mock import patch

ACTIVE = Path(__file__).resolve().parent
REPO = ACTIVE.parents[2]
sys.path[:0] = [str(ACTIVE / 'source'), str(REPO)]
os.environ['AERIS_REPOSITORY_ROOT'] = str(REPO)
from aeris_runtime import history_storage, host_health, input_roles10, inventory, metadata_budget, product_inputs, product_writer
from aeris_runtime.stage_trace import StageTrace


class CensusWriter(unittest.TestCase):
    def fixture(self, temporary):
        repository = Path(temporary)
        evidence = repository / 'evidence' / 'g201'
        planning = repository / 'planning'
        avd = repository / 'avd'
        for path in (evidence, planning, avd, repository / 'aeris_runtime', repository / 'native/mission-runtime', repository / 'native/betasim-integrated01', repository / 'native/betasim-application09'):
            path.mkdir(parents=True)
        source = repository / 'aeris_runtime/reference.py'
        source.write_bytes(b'# pinned fixture\n')
        contract = planning / 'contract.json'
        contract.write_text(json.dumps({'pins': {str(source.relative_to(repository)): 'fixture'}}))
        patches = (
            patch.object(inventory, 'repository', return_value=repository),
            patch.object(product_inputs, 'CONTRACT', contract),
            patch.object(history_storage, 'history_roots', return_value=()),
            patch.object(input_roles10, 'inputs', return_value=[]),
        )
        for override in patches:
            override.start()
            self.addCleanup(override.stop)
        baseline = {'format':'aeris-runtime-avd-baseline','version':1,'path':str(avd),'allocatedBytes':0,'observedHostNs':time.monotonic_ns(),'growthPolicy':'SUM_POSITIVE_PER_PATH_DEVICE_INODE_NO_CONTRACTION_OFFSET','fileAllocations':{}}
        original = inventory.Inventory(evidence, planning, avd, baseline)
        budget = metadata_budget.MetadataBudget(evidence / 'metadata-budget', original, mock=True, free=lambda: 100 * 2**30)
        budget.admit()
        budget.tick('cases')
        writer = product_writer.ProductWriter(budget, {'run':'one','epoch':'epoch','boot':'boot','operator':'pilot','generation':'1','profileId':'WORKBENCH_SIM_V1'})
        return original, budget, writer, source

    def exercise_monitor(self, *, expected_contention, attached=False):
        with tempfile.TemporaryDirectory(prefix='census-isolation-owned-', dir=ACTIVE) as temporary:
            original, budget, writer, source = self.fixture(temporary)
            scan_entered = threading.Event()
            release_scan = threading.Event()
            writer_done = threading.Event()
            monitor_stop = threading.Event()
            outcome = {}
            events = {}
            if attached:
                child_budget = metadata_budget.MetadataBudget.attach(budget.root, allow_mock=True)
                child_budget.free = budget.free
                writer = product_writer.ProductWriter(child_budget, writer.context)
                self.assertIsNot(child_budget.thread_lock, budget.thread_lock)
            if expected_contention:
                budget.live_inventory = lambda target, trace=None: budget.snapshot_inventory(target)
            real_walk = inventory.walk_allocations
            stalled_once = False

            def delayed_walk(root, *args, **kwargs):
                nonlocal stalled_once
                if Path(root) == source.parent and threading.current_thread().name == 'fixture-monitor-census' and not stalled_once:
                    stalled_once = True
                    events['censusOwnsBudgetRLock'] = budget.thread_lock._is_owned()
                    events['censusEnteredHostNs'] = time.monotonic_ns()
                    scan_entered.set()
                    if not release_scan.wait(1):
                        raise TimeoutError('FIXTURE_RELEASE_SCAN')
                    events['censusReleasedHostNs'] = time.monotonic_ns()
                return real_walk(root, *args, **kwargs)

            def submit(kind, payload):
                outcome['audit'] = json.loads(payload)
                monitor_stop.set()
                return 1

            def latch(error):
                outcome['censusFailure'] = error
                monitor_stop.set()

            health = SimpleNamespace(stop_event=monitor_stop, inventory_stop=monitor_stop, inventory_rows=0, owner='monitor', state_lock=threading.Lock(), power_trace=StageTrace(), budget=budget, inventory=original, check_inventory=lambda _: None, audit=SimpleNamespace(submit=submit), latch=latch)

            def commit():
                payload = b'{"fixture":"census-writer"}\n'
                request = {'version':1,'token':writer.token,'sequence':1,'context':writer.context,'op':'append','path':'journal/workspace.jsonl','payloadBase64':base64.b64encode(payload).decode(),'expectedOffset':0}
                events['writerStartedHostNs'] = time.monotonic_ns()
                try:
                    outcome['writer'] = writer.dispatch(request)
                except BaseException as error:
                    outcome['writerFailure'] = error
                finally:
                    events['writerEndedHostNs'] = time.monotonic_ns()
                    writer_done.set()

            monitor = threading.Thread(target=host_health.HostHealth._inventory_loop, args=(health,), name='fixture-monitor-census')
            worker = threading.Thread(target=commit, name='fixture-product-writer')
            with patch.object(inventory, 'walk_allocations', delayed_walk):
                monitor.start()
                try:
                    self.assertTrue(scan_entered.wait(1))
                    worker.start()
                    self.assertEqual(writer_done.wait(.250), not expected_contention)
                finally:
                    release_scan.set()
                    worker.join(1)
                    monitor.join(2)
            self.assertFalse(worker.is_alive() or monitor.is_alive())
            self.assertNotIn('writerFailure', outcome)
            self.assertNotIn('censusFailure', outcome)
            self.assertIs(outcome['writer']['committed'], True)
            self.assertIs(outcome['writer']['ok'], not expected_contention)
            self.assertIs(events['censusOwnsBudgetRLock'], expected_contention)
            self.assertEqual(outcome['audit']['counters']['metadataAccountingWriteSequenceAtScan'], 0)
            self.assertEqual(budget.snapshot()['writes'], 1)
            self.assertEqual((writer.root / 'journal/workspace.jsonl').read_bytes(), b'{"fixture":"census-writer"}\n')
            print(json.dumps({'scope':'MOCK_ORIGINAL_MONITOR_AND_PRODUCT_WRITER','events':events,'writer':{k:outcome['writer'][k] for k in ('committed','ok','error')},'censusAudit':outcome['audit'],'actorsStarted':False}, sort_keys=True))

    def test_monitor_scan_and_writer(self):
        self.exercise_monitor(expected_contention=ORIGINAL_REPRODUCTION)

    def test_attached_writer_uses_same_campaign_flock_and_can_commit_during_external_walk(self):
        if not ORIGINAL_REPRODUCTION:
            self.exercise_monitor(expected_contention=False, attached=True)

    def test_actual_subprocess_publication_waits_for_current_cut_but_not_external_scan(self):
        if ORIGINAL_REPRODUCTION:
            return
        with tempfile.TemporaryDirectory(prefix='census-isolation-owned-', dir=ACTIVE) as temporary:
            original, budget, writer, source = self.fixture(temporary)
            in_current = threading.Event()
            in_external = threading.Event()
            release_current = threading.Event()
            release_external = threading.Event()
            real_walk = inventory.walk_allocations
            outcome = {}

            def delayed(root, *args, **kwargs):
                if Path(root) == original.evidence:
                    self.assertTrue(budget.thread_lock._is_owned())
                    in_current.set()
                    self.assertTrue(release_current.wait(1))
                elif Path(root) == source.parent:
                    self.assertFalse(budget.thread_lock._is_owned())
                    in_external.set()
                    self.assertTrue(release_external.wait(1))
                return real_walk(root, *args, **kwargs)

            def scan():
                try:
                    outcome['census'] = budget.live_inventory(original)
                except BaseException as error:
                    outcome['failure'] = error

            child = None
            thread = threading.Thread(target=scan)
            child_source = r"""import sys
from pathlib import Path
sys.path.insert(0, sys.argv[2])
from aeris_runtime.metadata_budget import MetadataBudget
print('READY', flush=True)
b=MetadataBudget.attach(Path(sys.argv[1]),allow_mock=True)
b.free=lambda:100*2**30
b.write('external_task',b.evidence/'reports/owned-child.json',b'child original\n')
"""
            env = {**os.environ,'PYTHONPATH':str(ACTIVE/'source')+os.pathsep+str(REPO),'PYTHONDONTWRITEBYTECODE':'1'}
            with patch.object(inventory, 'walk_allocations', delayed):
                thread.start()
                try:
                    self.assertTrue(in_current.wait(1))
                    child = subprocess.Popen([sys.executable,'-B','-c',child_source,str(budget.root),str(ACTIVE/'source')], env=env, stdout=subprocess.PIPE,stderr=subprocess.PIPE)
                    self.assertTrue(select.select([child.stdout],[],[],.6)[0])
                    self.assertEqual(child.stdout.readline(),b'READY\n')
                    with self.assertRaises(subprocess.TimeoutExpired):
                        child.wait(.12)
                    release_current.set()
                    self.assertTrue(in_external.wait(1))
                    output, errors = child.communicate(timeout=.6)
                    self.assertEqual((child.returncode, output, errors), (0,b'',b''))
                    self.assertEqual((budget.evidence/'reports/owned-child.json').read_bytes(), b'child original\n')
                finally:
                    release_current.set()
                    release_external.set()
                    if child is not None:
                        if child.poll() is None:child.kill()
                        child.communicate(timeout=1)
                        child.stdout.close();child.stderr.close()
                    thread.join(2)
            self.assertFalse(thread.is_alive())
            self.assertNotIn('failure', outcome)
            self.assertEqual(outcome['census']['metadataAccountingWriteSequenceAtScan'], 0)
            self.assertEqual(budget.snapshot()['writes'], 1)

    def test_no_concurrency_preserves_original_actual_accounting_and_deadline(self):
        if ORIGINAL_REPRODUCTION:
            return
        with tempfile.TemporaryDirectory(prefix='census-isolation-owned-', dir=ACTIVE) as temporary:
            original, budget, writer, source = self.fixture(temporary)
            self.assertEqual(budget.snapshot_inventory(original), budget.live_inventory(original))
            with budget.publication(), self.assertRaisesRegex(ValueError,'EXACT_LIVE_CENSUS_ROOT'):
                budget.live_inventory(original)
            with patch.object(input_roles10,'inputs',side_effect=ValueError('EXACT_SOURCE_FINGERPRINT_DRIFT')):
                with self.assertRaisesRegex(ValueError,'SOURCE_FINGERPRINT_DRIFT'):
                    budget.live_inventory(original)
                self.assertIn('SOURCE_FINGERPRINT_DRIFT', budget.inventory_fault['reason'])

    def test_invalid_census_alias_and_missing_are_never_suppressed(self):
        if ORIGINAL_REPRODUCTION:
            return
        with tempfile.TemporaryDirectory(prefix='census-isolation-owned-', dir=ACTIVE) as temporary:
            original, budget, writer, source = self.fixture(temporary)
            alias = original.evidence/'bad-alias'
            alias.symlink_to(source)
            with self.assertRaisesRegex(ValueError,'ALLOCATION_LEDGER_SYMLINK'):
                budget.live_inventory(original)
            self.assertTrue(budget.inventory_fault['noMissingFileSkipped'])
            alias.unlink()
            source.unlink()
            with self.assertRaises(FileNotFoundError):
                budget.live_inventory(original)
            self.assertTrue(budget.inventory_fault['noMissingFileSkipped'])

    def test_current_cut_budget_failure_preserves_primary(self):
        if ORIGINAL_REPRODUCTION:
            return
        with tempfile.TemporaryDirectory(prefix='census-isolation-owned-', dir=ACTIVE) as temporary:
            original, budget, writer, source = self.fixture(temporary)
            foreign = original.evidence/'not-in-budget.bin'
            with foreign.open('wb') as stream:
                stream.write(b'X'*(metadata_budget.LEDGER+32768))
                stream.flush()
                os.fsync(stream.fileno())
            with self.assertRaisesRegex(ValueError,'UNACCOUNTED_OUT_OF_DOMAIN_METADATA_WRITER'):
                budget.live_inventory(original)
            self.assertIn('UNACCOUNTED',budget.inventory_fault['reason'])

    def test_concurrent_preleased_commit_keeps_exact_cut_and_final_poison_refuses(self):
        if ORIGINAL_REPRODUCTION:
            return
        with tempfile.TemporaryDirectory(prefix='census-isolation-owned-', dir=ACTIVE) as temporary:
            original, budget, writer, source = self.fixture(temporary)
            lease = budget.reserve_lease({'external_task':65536})
            real_walk = inventory.walk_allocations
            original_cut = budget.snapshot_inventory(original)
            committed = False

            def external(root,*args,**kwargs):
                nonlocal committed
                if Path(root)==source.parent and not committed:
                    self.assertFalse(budget.thread_lock._is_owned())
                    committed = True
                    with budget.use_lease(lease):
                        budget.write('external_task',budget.evidence/'reports/after-cut.json',b'new charged bytes')
                return real_walk(root,*args,**kwargs)

            with patch.object(inventory,'walk_allocations',external):
                observed = budget.live_inventory(original)
            self.assertTrue(committed)
            self.assertEqual(observed,original_cut)
            budget.release_lease(lease)
            self.assertEqual(budget.snapshot()['writes'],1)

            def poison(root,*args,**kwargs):
                if Path(root)==source.parent:
                    budget.poison(RuntimeError('DURING_EXTERNAL_SCAN'))
                return real_walk(root,*args,**kwargs)

            with patch.object(inventory,'walk_allocations',poison),self.assertRaisesRegex(ValueError,'METADATA_REFUSED_OR_POISONED'):
                budget.live_inventory(original)
            self.assertIn('DURING_EXTERNAL_SCAN',budget.snapshot()['failed'])

    def test_post_cut_ledger_only_and_raw_namespace_publication_do_not_invent_fence(self):
        if ORIGINAL_REPRODUCTION:
            return
        with tempfile.TemporaryDirectory(prefix='census-isolation-owned-', dir=ACTIVE) as temporary:
            original, budget, writer, source = self.fixture(temporary)
            budget.write('campaign',budget.evidence/'attempts/attempt-1-cases/case-1.json',b'{"context":{"run":"one"}}')
            raw = budget.evidence/'sessions/one/raw'
            raw.mkdir(parents=True)
            pending = raw/'transport-state.tmp'
            pending.write_bytes(b'projection')
            real_walk = inventory.walk_allocations
            changed = False
            original_writes = budget.snapshot()['writes']

            def delayed(root,*args,**kwargs):
                nonlocal changed
                if Path(root)==source.parent and not changed:
                    changed = True
                    with budget.publication():
                        os.replace(pending,raw/'transport-state.json')
                    budget.tick('commands')
                return real_walk(root,*args,**kwargs)

            with patch.object(inventory,'walk_allocations',delayed):
                census = budget.live_inventory(original)
            self.assertTrue(changed)
            self.assertEqual(census['explicitRawExclusionCount'],1)
            self.assertEqual(census['metadataAccountingWriteSequenceAtScan'],original_writes)
            self.assertEqual(budget.snapshot()['writes'],original_writes)
            self.assertEqual(budget.snapshot()['counters']['commands'],1)
            self.assertEqual((raw/'transport-state.json').read_bytes(),b'projection')

    def test_original_two_second_deadline_covers_external_scan_and_publication(self):
        if ORIGINAL_REPRODUCTION:
            return
        with tempfile.TemporaryDirectory(prefix='census-isolation-owned-', dir=ACTIVE) as temporary:
            original, budget, writer, source = self.fixture(temporary)
            real_walk = inventory.walk_allocations
            real_clock = time.monotonic_ns
            advanced = False

            def external(root,*args,**kwargs):
                nonlocal advanced
                if Path(root)==source.parent:
                    self.assertFalse(budget.thread_lock._is_owned())
                    advanced = True
                return real_walk(root,*args,**kwargs)

            with patch.object(inventory,'walk_allocations',external),patch.object(time,'monotonic_ns',lambda:real_clock()+(2_000_000_000 if advanced else 0)),self.assertRaisesRegex(TimeoutError,'PUBLICATION_TOTAL_DEADLINE'):
                budget.live_inventory(original)
            self.assertTrue(advanced)
            self.assertIn('PUBLICATION_TOTAL_DEADLINE',budget.inventory_fault['reason'])


if __name__ == '__main__':
    arguments = argparse.ArgumentParser()
    arguments.add_argument('--reproduce-original', action='store_true')
    ORIGINAL_REPRODUCTION = arguments.parse_args().reproduce_original
    signal.alarm(20)
    unittest.main(argv=[sys.argv[0]], verbosity=2)
