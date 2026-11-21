"""Verify the real writer callback with a disposable registry and control originals."""

from contextlib import contextmanager
from dataclasses import replace
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import launcher
from polygon_capsule import canonical, sha

REPO = launcher.REPO
REPORTS = REPO / 'evidence/betarc01/reports'


def expect(reason, action):
    try:
        action()
    except (ValueError, RuntimeError) as error:
        if reason in str(error):
            return
        raise
    raise AssertionError('GUARD_DID_NOT_REFUSE:' + reason)


def rehearsal(mode):
    digest = sha(launcher.BUNDLE.read_bytes())
    original_selection = launcher.use_selected
    screen = launcher.run(launcher.BUNDLE, digest)
    assert screen['status'] == 'ADMISSION_SCREEN_PASSED' and screen['locksHeld'] == 6, screen
    binding = {}
    summary = {'scope': 'DISPOSABLE_REGISTRY_REAL_HOST_AND_SIX_LOCKS', 'mode': mode,
               'hostScreen': screen, 'productionSlotOpened': False, 'actorLaunched': False}
    with TemporaryDirectory(prefix='selected-audit-fixture-', dir=REPORTS) as fixture:
        folder = Path(fixture)
        registry_path = folder / 'registry'

        @contextmanager
        def fixture_selection(bundle, sources):
            with original_selection(bundle, sources):
                from aeris_runtime import control_publications as controls
                from aeris_runtime import polygon_admission as scope

                original_obligations = controls.authority_obligations

                def obligations(context):
                    return tuple(replace(row, path=str((folder / Path(row.path).name).relative_to(REPO)))
                                 for row in original_obligations(context))

                role = 'fresh-install'
                original = {'format': 'aeris-betasim25-root-host-qualification', 'version': 1,
                            'role': role, 'slot': 'm5001', 'candidateSHA256': digest,
                            'adminSourceSHA256': sha(sources['aeris_runtime/admission_supervisor.py']),
                            'automaticRetry': False, 'authorityRestorable': False, 'flightAcceptance': False,
                            'selectedModuleOriginVerified': True,
                            'status': 'SOURCE_AND_HOST_SCREEN_ONLY_RUNTIME_GATES_STILL_REQUIRED',
                            'admission': {'diskWholeAdmitted': screen['diskFreeBytes'] >= screen['diskRequiredBytes'],
                                          'artifactWholeAdmitted': screen['artifactProjectedBytes'] <= 40 * 2**20,
                                          'metadataSourceInventoryAdmitted': screen['metadataProjectedBytes'] <= 101 * 2**20}}
                host = folder / f'{controls.PREFIX}-{role}-host01.json'
                auth = folder / f'{controls.PREFIX}-{role}-authorization01.json'
                raw = canonical(original)
                host.write_bytes(raw)
                ref = {'path': str(host), 'bytes': len(raw), 'sha256': sha(raw)}
                raw = canonical(controls.authorization_document(digest, role, 'm5001',
                    sha(sources['aeris_runtime/assets/release-plan-h13.json']), ref))
                auth.write_bytes(raw)
                binding.update(path=str(auth), sha256=sha(raw) if mode != 'bad-authorization' else '0' * 64)
                with patch.object(scope, 'REGISTRY', str(registry_path.relative_to(REPO))), \
                     patch.object(controls, 'authority_obligations', obligations):
                    yield

        def received(runtime, permit, audit):
            from aeris_runtime import control_publications as controls
            from aeris_runtime import handoff_registry as registry
            from aeris_runtime import polygon_admission as scope
            from aeris_runtime import selected_history as history
            from aeris_runtime import release_plan_h13
            assert permit.selection.pid == audit['rootPID'] == os.getpid()
            assert permit.check() is permit
            assert runtime.root.name == audit['slot'] == 'm5001' and not runtime.root.exists()
            assert audit['candidateSHA256'] == digest and audit['actorAuthorityGranted'] is False
            assert not permit.seeded
            assert sys.stdout is history.session().original_out and sys.stderr is history.session().original_err
            original, head = registry._read_registry(registry_path, selected_slots=permit.transfer.slots)
            assert head == permit.head and original['binding']['candidate'] == digest
            assert original['binding']['supervisor']['pid'] == audit['rootPID']
            handoff, consumed = history.session().marker_paths()
            left, right = handoff.read_bytes(), consumed.read_bytes()
            assert sha(left) == audit['handoffRef']['sha256'] and json.loads(right) == audit
            assert history.require_consumed('fresh-install', digest) == audit
            assert json.loads(left)['auditReceiptBinding']['scope'] == 'AS_OF_AUDIT'
            from aeris_runtime.metadata_campaign import read_cut
            cut = read_cut(permit.transfer.inventory, 'fresh-install')
            materialized = [row for row in cut['observations']
                            if row.identity.startswith('control:fresh-install:')]
            assert len(materialized) == 4 and all(row.status == 'MATERIALIZED' for row in materialized)
            assert cut['cut'].admitted and cut['completed'] == 0
            summary['materializedControlOriginals'] = len(materialized)
            rows = dict(controls.context_from_selected('fresh-install').roles)
            assert [rows[role] for role in scope.ROLES] == list(scope.SLOTS)
            for role in scope.ROLES[1:]:
                expect('SAME_SUPERVISOR_WRITER_REQUIRED',
                       lambda: release_plan_h13.require_execution(role, digest, binding['path'], binding['sha256']))
            expect('ROLE_OUTSIDE_FUNDED_PREFIX',
                   lambda: release_plan_h13.require_execution('corridor', digest, binding['path'], binding['sha256']))
            expect('DURABLE_HANDOFF_BEFORE_RUNTIME',
                   lambda: history.require_consumed('fresh-install', '0' * 64))
            expect('ONE_ROOT_SESSION_NO_REENTRY', lambda: history._Session('fresh-install', digest))
            summary.update(phase=history.session().phase, registrySHA256=head, handoffSHA256=sha(left),
                           consumedSHA256=sha(right), authorizedRole='fresh-install',
                           remainingRolesDeniedWithoutClose=list(scope.ROLES[1:]))

            if mode == 'tamper':
                consumed.write_bytes(right + b' ')
                expect('MARKER_CANONICAL_ORIGINAL', lambda: history.require_consumed('fresh-install', digest))
                expect('MARKER_CANONICAL_ORIGINAL',
                       lambda: release_plan_h13.require_execution('fresh-install', digest,
                                                                   binding['path'], binding['sha256']))
                summary['tamperRejected'] = True
            elif mode == 'bootstrap-stop':
                class ReachedBaseline(Exception):
                    pass
                with patch.object(type(runtime), 'claim_baseline', side_effect=ReachedBaseline):
                    try:
                        runtime.bootstrap()
                    except ReachedBaseline:
                        summary['passedRealBootstrapToBaseline'] = True
                    except (ValueError, RuntimeError) as error:
                        summary['bootstrapBlocker'] = str(error)
                    else:
                        raise AssertionError('BOOTSTRAP_UNEXPECTED_RETURN')
            return permit

        with patch.object(launcher, 'use_selected', fixture_selection):
            def execute():
                return launcher.run(launcher.BUNDLE, digest, writer_authorization=binding, on_received=received)
            if mode == 'bad-authorization':
                expect('ROOT_EXECUTION_SHA', execute)
                assert not tuple(folder.glob('*-audit-*.json')) and not registry_path.exists()
                summary['badAuthorizationRejected'] = True
            else:
                permit = execute()
                expect('WRITER_EPOCH_ENDED', permit.check)
    return summary


if __name__ == '__main__':
    print(json.dumps(rehearsal(sys.argv[1]), indent=2, sort_keys=True))
