"""Exercise the same-process handoff with real locks and disposable output."""

import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import ModuleType
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'a0')]
from polygon_capsule import load, sha, use_selected
from run import BASE_PATH, REPO, base_manifest, launcher_allocated

BUNDLE = HERE / 'polygon-capsule.zip'


class SupervisorTests(unittest.TestCase):
    def test_real_inventory_registry_and_scoped_handoff(self):
        digest = sha(BUNDLE.read_bytes())
        manifest = base_manifest()
        selected = load(BUNDLE, digest, BASE_PATH, manifest)
        seal, sources, raw, allocated = selected
        policy = ModuleType('selected_policy')
        exec(compile(raw, str(BUNDLE) + '!/policy.py', 'exec'), vars(policy))

        reports = REPO / 'evidence/betarc01/reports'
        with TemporaryDirectory(prefix='polygon-writer-fixture-', dir=reports) as fixture:
            destination = Path(fixture) / 'registry'
            with use_selected(BUNDLE, sources):
                from aeris_runtime import polygon_admission as scope
                from aeris_runtime import admission_supervisor as supervisor
                from aeris_runtime import handoff_registry as registry
                from aeris_runtime import release_plan_h13 as roles
                from aeris_runtime import startup_budget
                from aeris_runtime.metadata_budget import MetadataBudget
                from aeris_runtime.metadata_campaign import read_cut
                from aeris_runtime.pipeline_contract import require_closed_contract
                self.assertTrue(require_closed_contract()['metadataBoundaryClosed'])

                for pos, name in enumerate(scope.ROLES):
                    self.assertEqual(scope.exact_next(name, pos), name)
                    self.assertEqual(roles.require_funded_execution_role(name), name)
                with self.assertRaisesRegex(ValueError, 'EXACT_NEXT_ROLE'):
                    scope.exact_next('polygon', 0)
                with self.assertRaises(ValueError):
                    roles.require_funded_execution_role('corridor')
                with self.assertRaisesRegex(ValueError, 'ROLE_OUTSIDE'):
                    startup_budget.assess('corridor')
                with self.assertRaisesRegex(ValueError, 'CURRENT_SELECTION_REQUIRED'):
                    roles.require_execution('fresh-install', digest, None, None)

                def writer(permit):
                    self.assertEqual(scope.require_execution_scope('fresh-install', digest), permit)
                    with self.assertRaisesRegex(ValueError, 'SAME_SUPERVISOR_WRITER_REQUIRED'):
                        scope.require_execution_scope('sdk-first', digest)
                    with self.assertRaisesRegex(ValueError, 'EXECUTION_CANDIDATE_JOIN'):
                        scope.require_execution_scope('fresh-install', '0' * 64)
                    self.assertEqual(MetadataBudget.source_identity(None), permit.selection.source)
                    self.assertIs(registry.attach_handoff_epoch(permit.root)[1], permit)
                    self.assertEqual(len(permit.owner_state()['inFlight']), 7)
                    self.assertEqual(sum(sum(v.values()) for v in permit.model['quarantine'].values()), 1150976)
                    self.assertFalse(permit.seeded)
                    writer_cut = read_cut(permit.transfer.inventory, 'fresh-install')
                    self.assertEqual(writer_cut['candidateSHA256'], digest)
                    self.assertEqual(writer_cut['sourceIdentity'], permit.selection.source)
                    self.assertTrue(writer_cut['cut'].admitted)
                    permit.revalidate_cold()
                    # Exercise the actual bounded ledger seed without creating
                    # a runtime case or consuming the production slot.
                    local_budget = object.__new__(MetadataBudget)
                    local_budget.root = permit.root
                    local_budget.handoff = permit
                    ledger = {'sourceIdentity': permit.selection.source,
                              'campaignPriorExportBytes': permit.old.get('campaignPriorExportBytes', 0)}
                    self.assertTrue(permit.seed_ledger(local_budget, ledger, {'release': digest}))
                    self.assertEqual(ledger['inFlight'], {})
                    self.assertEqual(ledger['leaseActors'], {})
                    self.assertEqual(ledger['writes'], permit.old['writes'])
                    self.assertEqual(ledger['failureRecords'], permit.old['failureRecords'])
                    self.assertEqual(scope.selected_quarantine(ledger['handoffLineage']),
                                     permit.model['quarantine'])
                    with self.assertRaisesRegex(ValueError, 'EXACT_LEDGER_WRITER'):
                        permit.seed_ledger(local_budget, ledger, {'release': digest})
                    with self.assertRaisesRegex(ValueError, 'CURRENT_SELECTION_AND_ONE_CONSUMER'):
                        permit.transfer.consume('fresh-install', lambda *_: None)
                    prepared, head = registry._read_registry(destination, selected_slots=permit.transfer.slots)
                    self.assertEqual(head, permit.head)
                    self.assertEqual(prepared['binding']['candidate'], digest)
                    self.assertEqual(prepared['preActorFutureAVDObservation']['candidateSHA256'], digest)
                    self.assertEqual(prepared['binding']['supervisor']['pid'], permit.selection.pid)
                    return permit

                def unchanged():
                    return load(BUNDLE, digest, BASE_PATH, manifest) == selected

                # Stub only host readings so the fixture can exercise successful
                # admission even when the machine is running on low battery.
                # Registry destination is private to the test.
                fake_disk = type('Disk', (), {'free': 40 * 2**30})()
                with patch.object(scope, 'REGISTRY', destination.relative_to(REPO).as_posix()), \
                     patch('aeris_runtime.monitor.host_power', return_value={'AC': True, 'batteryPercent': 100}), \
                     patch.object(supervisor.shutil, 'disk_usage', return_value=fake_disk):
                    permit = supervisor.inspect(digest, BASE_PATH, manifest, seal, sources,
                                                allocated + launcher_allocated(), policy, unchanged, writer_consumer=writer)
                with self.assertRaisesRegex(ValueError, 'WRITER_EPOCH_ENDED'):
                    permit.check()
                self.assertEqual({p.name for p in destination.iterdir()},
                                 {'PREPARED.json', 'SEALED.json', 'COMMITTED.json', 'lock'})


if __name__ == '__main__':
    unittest.main()
