"""Run the sealed launch transaction with real writes inside a disposable namespace."""

import argparse
import ast
from contextlib import contextmanager, ExitStack
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from namespace import Namespace
A8 = HERE.parent / 'a8'
sys.path.insert(0, str(A8))

from build import BASE_PATH, BUNDLE, initialize
from polygon_capsule import canonical, load, sha, use_selected

REPO = HERE.parents[2]
PIN = '762c57d46eaf15ede9bc6dc1a7da830f08d3b471a91e604a2f736146b27670a6'
CURRENT = 'fresh-install'
NEXT = 'sdk-first'
SCOPE = 'evidence/betarc01'
SCENARIOS = ('valid', 'original-a8', 'bad-auth', 'extra-sibling', 'next-slot-alias',
             'replace-parent', 'parent-alias', 'replace-owned-slot', 'audit-marker-tampered', 'closure-tampered',
             'ledger-tampered', 'pending-ledger', 'producer-exit-before-close')


def require_error(code, fn):
    try:
        fn()
    except (ValueError, RuntimeError) as error:
        if code in str(error):
            return str(error)
        raise
    raise AssertionError('EXPECTED_REFUSAL:' + code)


def sealed_a8_loop(source, require, read_absence):
    """Execute the comparison body from the approved ZIP, without an approximation."""
    tree = ast.parse(source)
    function = next(node for node in ast.walk(tree)
                    if isinstance(node, ast.FunctionDef) and node.name == 'recheck_originals')
    checks = [node for node in function.body if isinstance(node, ast.For)]
    assert len(checks) == 1
    module = ast.Module(body=[ast.parse(
        'def check(home, namespace, allowed_created):\n    pass').body[0]], type_ignores=[])
    module.body[0].body = checks
    bindings = {'scope': SimpleNamespace(require=require), '_absence_original': read_absence}
    exec(compile(ast.fix_missing_locations(module), '<A8 sealed absence loop>', 'exec'), bindings)
    return bindings['check']


def same_process(home, mode):
    from aeris_runtime import (audit_receipt, control_publications as controls, diagnostic_job,
        fence_component, integrated_release, inventory as inventory_mod,
        metadata_budget as budget_mod, metadata_campaign as campaign,
        obligation_reader as reader, paths, pipeline_contract, polygon_admission as scope, rc01,
        release_plan_h13 as plan, resource_model as resources, runtime_zip, sdk_shutdown05,
        history_bridge, selected_history)
    from aeris_runtime.handoff_registry import REGISTRY_CHARGE, _read_registry
    from aeris_runtime.product_runtime import WorkbenchRuntime
    from aeris_runtime.product_writer import ProductWriter

    manifest = initialize()
    seal, selected, _, _ = load(BUNDLE, PIN, BASE_PATH, manifest)
    plan_spec = integrated_release.config()
    roles = integrated_release.roles()
    current_slot, next_slot = roles[CURRENT]['slot'], roles[NEXT]['slot']
    case = home / SCOPE / current_slot
    next_case = home / SCOPE / next_slot
    report_root = home / SCOPE / 'reports'
    report_root.mkdir(parents=True)
    (home / scope.PROFILE).parent.mkdir(parents=True)
    spec_name = plan_spec['profileSpec']
    spec_path = home / spec_name
    spec_path.parent.mkdir(parents=True)
    avd = home / scope.PROFILE / 'avd/aeris-beta-m1.avd'
    spec = json.loads(selected['emulator-spec.json'])
    spec['AVD'] = str(avd)
    spec_path.write_bytes(canonical(spec))
    approval = home / SCOPE / 'fixture-marker.json'
    approval.write_bytes(canonical({'fixtureOnly': True}))
    old = (REPO / SCOPE / 'm4901/metadata-budget/metadata-ledger.json').read_bytes()
    funding, lineage = scope.cold_owner(old, scope.ESCROW_SHA, REGISTRY_CHARGE)
    release = home / scope.ROOT
    lockdir = home / 'fences'
    lockdir.mkdir()
    locks = [lockdir / ('lock-%s' % n) for n in range(6)]
    for lock in locks:
        lock.touch(exist_ok=False)
    source_pins = sha(canonical({**manifest['sourceSHA256'], **seal['resolved']}))
    source_id = sha(canonical({'candidate': PIN, 'pins': source_pins}))
    role_pin = seal['resolved']['aeris_runtime/assets/release-plan-h13.json']
    supervisor_pin = sha(selected['aeris_runtime/admission_supervisor.py'])
    writer_pins = pipeline_contract.require_closed_contract()['sourcePinsSHA256']
    authority_ctx = controls.Context(source_id, PIN, supervisor_pin, role_pin,
                                     tuple((name, row['slot']) for name, row in roles.items()),
                                     writer_pins, seal['resolved']['aeris_runtime/selected_history.py'],
                                     sha(canonical({'fixtureOnly': True})))
    auth_rows = {row.kind: home / row.path for row in controls.authority_obligations(authority_ctx)
                 if row.role == CURRENT}
    host_raw = canonical({'fixtureOnly': True, 'role': CURRENT, 'candidateSHA256': PIN})
    auth_rows['host'].write_bytes(host_raw)
    auth = auth_rows['authorization']
    auth.write_bytes(canonical(controls.authorization_document(PIN, CURRENT, current_slot, role_pin,
                      {'path': str(auth_rows['host']), 'bytes': len(host_raw), 'sha256': sha(host_raw)})))
    auth_sha = sha(auth.read_bytes())

    markers = tuple(str(auth_rows[name].relative_to(home)) for name in ('audit-handoff', 'audit-consumed'))
    observed = Namespace(home, (scope.REGISTRY, scope.PROFILE, scope.ROOT, *markers,
                               *(SCOPE + '/' + row['slot'] for row in roles.values())),
                         inventory_mod._absence_original)
    expected_registry = (scope.REGISTRY,)
    expected_case = (*expected_registry, *markers, scope.PROFILE, SCOPE + '/' + current_slot)
    check_a8 = sealed_a8_loop(selected['aeris_runtime/admission_supervisor.py'],
                              scope.require, inventory_mod._absence_original)
    result = {'scenario': mode, 'slot': current_slot, 'nextSlot': next_slot, 'fixtureOnly': True,
              'checkpoints': [], 'refusals': {}, 'actorStarted': False}

    def check(expected):
        if mode == 'original-a8':
            # A8's frozen namespace enumerates profile, escrow, registry and
            # slots. Our corrected guard additionally tracks the audit files.
            original_a8 = {name: row for name, row in observed.originals.items() if name not in markers}
            check_a8(home, original_a8, expected)
        else:
            observed.check(expected)
        return True

    def after_registry():
        if scope.REGISTRY not in observed.owned:
            observed.adopt(scope.REGISTRY)
        check(expected_registry)

    def scan(_inventory):
        return {'metadataBytes': sum(p.lstat().st_blocks * 512 for p in home.rglob('*')
                                     if p.is_file() and not p.is_symlink()),
                'metadataOriginals': {str(approval): reader._identity(approval.stat())}}

    def cold():
        obligation = resources.Obligation('fixture-marker', 'metadata', 4096,
                                          str(approval.relative_to(home)), 'fixture-marker')
        catalogue = resources.Catalogue(source_id, authority_ctx.roles, (obligation,), PIN)
        filesystem = reader.collect_cut(home, ((obligation, 4096),),
                                         lambda: scan(None), source=source_id)
        row = reader.observe_cut_json(filesystem, obligation,
             expected_sha256=sha(canonical({'fixtureOnly': True})), expected_fields={'fixtureOnly': True})
        observations = (row,)
        cut = reader.snapshot_from_cut(catalogue, filesystem, funding, observations)
        assert cut.admitted
        holds = [[2, 1, 1, 1] for _ in roles]
        obligations = campaign.future_plan(plan_spec, authority_hold_blocks=holds)
        return campaign._issue_cold({
            'completed': 0, 'candidateSHA256': PIN, 'sourceIdentity': source_id,
            'planSHA256': escrow.plan_sha, 'sourceOnly': False, 'fundingOwner': funding,
            'cut': cut, 'filesystemCut': filesystem, 'catalogue': catalogue,
            'observations': observations, 'currentBytes': filesystem.metadata_bytes,
            'state': None, 'snapshots': 0, 'stateSHA256': '0' * 64, 'authorityHoldBlocks': holds,
            'futureBytes': obligations['ledgerVersionBytes'] + obligations['controlBytes'],
            'admitted': cut.admitted,
        }, release, CURRENT, False)

    def scan_cut(inventory, role):
        assert type(inventory) is inventory_mod.Inventory and inventory.evidence == case and role == CURRENT
        assert scope.metadata_writer(case / 'metadata-budget')[1].selection.source == source_id
        return cold()

    escrow = campaign.Escrow(release, PIN, plan_spec)
    original_locked = campaign.Escrow.locked

    @contextmanager
    def lock_escrow(obj):
        assert obj.root == release
        with original_locked(obj):
            if obj.created_root:
                observed.adopt(scope.ROOT)
            yield

    def check_owner():
        expected = expected_case + ((scope.ROOT,) if scope.ROOT in observed.owned else ())
        if mode == 'parent-alias' and not result.get('aliasInjected'):
            parent = (home / scope.PROFILE).parent.parent
            moved = parent.with_name('moved-local')
            parent.rename(moved)
            parent.symlink_to(moved, target_is_directory=True)
            result['aliasInjected'] = True
        check(expected)
        result['checkpoints'].append('owner-revalidation')

    def consume(permit):
        assert scope.require_execution_scope(CURRENT, PIN) is permit
        result['checkpoints'].append('writer-received')
        audit = history_bridge.receive(SimpleNamespace(root=case, budget=None, digest=PIN, manifest=manifest),
                                       CURRENT, permit, {'path': str(auth), 'sha256': auth_sha})
        for marker in markers:
            observed.adopt(marker, regular=True)
        assert audit['rootPID'] == os.getpid() and audit['actorAuthorityGranted'] is False
        result['checkpoints'].append('audit-consumed')
        result['auditConsumedSHA256'] = sha(auth_rows['audit-consumed'].read_bytes())
        original, registry_sha = _read_registry(home / scope.REGISTRY, selected_slots=permit.slots)
        assert original['binding']['candidate'] == PIN and registry_sha == permit.head
        result['registrySHA256'] = registry_sha
        result['refusals']['wrong-writer-role'] = require_error('SAME_SUPERVISOR_WRITER_REQUIRED',
                      lambda: scope.require_execution_scope(NEXT, PIN))
        result['refusals']['wrong-candidate'] = require_error('EXECUTION_CANDIDATE_JOIN',
                      lambda: scope.require_execution_scope(CURRENT, '1' * 64))
        result['refusals']['early-successor'] = require_error('EXACT_NEXT_ROLE',
                      lambda: runtime_zip.verified_next(escrow, NEXT, PIN, source_id))
        result['refusals']['double-consume'] = require_error('CURRENT_SELECTION_AND_ONE_CONSUMER',
                      lambda: permit.transfer.consume(CURRENT, lambda *_: None))
        avd.mkdir(parents=True)
        observed.adopt(scope.PROFILE)
        case.mkdir()
        observed.adopt(SCOPE + '/' + current_slot)
        result['checkpoints'].append('profile-and-slot-created')
        if mode == 'original-a8':
            before = observed.originals[SCOPE + '/' + next_slot][1]
            after = inventory_mod._absence_original(next_case)[1]
            result['linkCounts'] = [before[3], after[3]]
            assert before[:3] == after[:3] and before[3] != after[3]
        elif mode == 'extra-sibling':
            (case.parent / 'undeclared').mkdir()
        elif mode == 'next-slot-alias':
            next_case.symlink_to(case, target_is_directory=True)
        elif mode == 'replace-parent':
            # Keep both live inodes distinct. Swap the parent of the profile,
            # which leaves the registry and the writer's ledger paths intact.
            parent = (home / scope.PROFILE).parent
            parent.rename(parent.with_name('moved-parent'))
            avd.mkdir(parents=True)
        elif mode == 'replace-owned-slot':
            case.rename(case.with_name('moved-case'))
            case.mkdir()
        elif mode == 'audit-marker-tampered':
            marker = auth_rows['audit-consumed']
            marker.write_bytes(marker.read_bytes() + b' ')

        budget = budget_mod.MetadataBudget(case / 'metadata-budget')
        admission = budget.admit_with_baseline(avd, planning=home / 'planning', artifact_root=None)
        assert permit.seeded and admission['admitted'] and admission['baselineBootstrap']['activated']
        assert admission['handoffLineage']['refundBytes'] == 0 and not admission['leaseActors']
        assert admission['handoffLineage']['quarantineBytes'] == 1150976
        assert not admission['mockOnly'] and admission['rootPID'] == os.getpid()
        assert not next_case.exists()
        result['checkpoints'].append('ledger-and-baseline-durable')
        result['refusals']['duplicate-auth'] = require_error('ONE_FRESH_ATTEMPT_NO_RETRY',
                      lambda: plan.read_execution_intent(CURRENT, PIN, str(auth), auth_sha))
        result['refusals']['active-escrow'] = require_error('CHAIN_UNCLEAN_OR_FOREIGN_ESCROW',
                      lambda: runtime_zip.verified_next(escrow, NEXT, PIN, source_id))
        if mode == 'producer-exit-before-close':
            return permit

        budget.tick('cases')
        owner = object.__new__(WorkbenchRuntime)
        owner.root = case
        owner.rootPID = os.getpid()
        owner.digest = PIN
        owner.budget = budget
        owner.failure = None
        owner.spec = spec
        owner.closed = True
        owner.manifest = {'sourceSHA256': {'aeris_runtime/product_runtime.py':
                                          sha(selected['aeris_runtime/product_runtime.py'])}}
        budget.prepare_diagnostic_tail(owner)
        writer_context = {key: 'fixture' for key in ('epoch', 'boot', 'operator', 'generation', 'profileId')}
        writer = ProductWriter(budget, {**writer_context, 'run': roles[CURRENT]['run']})
        writer.ending = True
        owner.case = {'admissionRevoked': True, 'closed': True, 'APStarted': False,
                      'writer': writer, 'resources': SimpleNamespace(children=[]),
                      'device': SimpleNamespace(observer=SimpleNamespace(process=None)),
                      'native': SimpleNamespace(latest=None)}
        owner.guardian_close_result = {'physicalClose': {'fixtureOnly': True, 'exit': 0},
                                       'normalSDKAndGuardianExitZero': True}
        guardian = object.__new__(diagnostic_job.DiagnosticJob)
        guardian.budget = budget
        guardian.lease = budget.reserve_lease({'guardian': 4096})
        owner.guardian = guardian
        source_root = home / 'closure-source'
        source_root.mkdir()
        (source_root / 'product_runtime.py').write_bytes(selected['aeris_runtime/product_runtime.py'])
        with subprocess.Popen([sys.executable, '-I', '-S', '-B', '-c', 'pass']) as process:
            guardian.process = process
            budget.bind_lease_child(guardian.lease, process.pid)
            with patch.object(paths, 'PACKAGE_ROOT', source_root):
                budget.begin_normal_drain(owner)
            assert process.wait(timeout=5) == 0
            budget.release_lease(guardian.lease)
        budget.release_diagnostic_tail(owner)

        terminal = case / 'reports/owner-terminal.json'
        budget.write('closure', terminal, canonical({'fixtureOnly': True, 'candidateSHA256': PIN,
                     'status': 'FIXTURE_CLOSED', 'primaryFailure': None, 'authorityRestored': False,
                     'flightAcceptance': False}), closing=True)

        def fixture_normal_close(root, physical, digest, manifest, *, spec):
            assert root == case and physical == {'fixtureOnly': True, 'exit': 0}
            assert digest == PIN and process.returncode == 0 and owner.case['APStarted'] is False

        with patch.object(sdk_shutdown05, 'normal_close', fixture_normal_close):
            closed = campaign.finalize(owner)
        assert closed['completed'] == 1 and not closed['authorityRestored']
        result['checkpoints'].append('normal-drain-ledger-and-escrow-closed')
        result['refusals']['producer-still-alive'] = require_error('PREDECESSOR_PROCESS_STILL_PRESENT',
                      lambda: runtime_zip.verified_next(escrow, NEXT, PIN, source_id))
        result['ledgerSHA256'] = sha(budget.state_path.read_bytes())
        result['terminalSHA256'] = sha(terminal.read_bytes())
        if mode == 'closure-tampered':
            terminal.write_bytes(terminal.read_bytes() + b' ')
        elif mode == 'ledger-tampered':
            budget.state_path.write_bytes(budget.state_path.read_bytes() + b' ')
        elif mode == 'pending-ledger':
            (budget.root / 'metadata-ledger.pending').write_bytes(budget.state_path.read_bytes())
        return permit

    expectations = {
        'original-a8': 'FRESH_NAMESPACE_DRIFT',
        'bad-auth': 'ROOT_EXECUTION_SHA',
        'extra-sibling': 'NAMESPACE_UNDECLARED_OR_REPLACED_ENTRY',
        'next-slot-alias': 'NAMESPACE_UNDECLARED_OR_REPLACED_ENTRY',
        'replace-parent': 'NAMESPACE_PARENT_REPLACED',
        'parent-alias': 'NAMESPACE_PARENT_ALIAS_OR_MISSING',
        'replace-owned-slot': 'NAMESPACE_UNDECLARED_OR_REPLACED_ENTRY',
        'audit-marker-tampered': 'NAMESPACE_UNDECLARED_OR_REPLACED_ENTRY',
    }
    fence = fence_component.SupervisorFence.acquire(*locks, expected=[fence_component.observe_lock(p) for p in locks])
    try:
        with ExitStack() as stack:
            stack.enter_context(patch.dict(os.environ, {'AERIS_CANDIDATE_SHA256': PIN}))

            def change(obj, key, value):
                stack.enter_context(patch.object(obj, key, value))

            # Audit source and its retained receipt are read from the original
            # checkout. Its mutable authorization and consumption are local.
            def pinned_read(fn):
                def read(*args, **kwargs):
                    with patch.object(paths, 'repository', lambda: REPO):
                        return fn(*args, **kwargs)
                return read

            audit_preview = pinned_read(audit_receipt.preview_selected_runtime_receipt)
            contract = pinned_read(pipeline_contract.require_closed_contract)
            for module in (paths, integrated_release, inventory_mod, plan, rc01):
                change(module, 'repository', lambda: home)
            change(selected_history, 'ROOT', home)
            change(history_bridge, 'repository', lambda: home)
            change(history_bridge, 'preview_selected_runtime_receipt', audit_preview)
            change(audit_receipt, 'preview_selected_runtime_receipt', audit_preview)
            change(history_bridge, 'require_closed_contract', contract)
            change(pipeline_contract, 'require_closed_contract', contract)
            change(campaign, 'metadata_root', lambda: release)
            change(campaign, 'read_cut', scan_cut)
            change(campaign.Escrow, 'locked', lock_escrow)
            change(integrated_release, 'bound_candidate', lambda: (BASE_PATH, PIN, manifest))
            change(inventory_mod.Inventory, '__call__', scan)
            from aeris_runtime import history_storage
            change(history_storage, 'history_roots', lambda parent: ())
            change(budget_mod.MetadataBudget, '_baseline_source_epoch',
                   lambda self: (sha(BUNDLE.read_bytes()), sha(spec_path.read_bytes())))
            selection = scope.Selection(PIN, source_id, spec_name, sha(spec_path.read_bytes()),
                                        role_pin, source_pins, supervisor_pin, authority_ctx.phase_sha,
                                        fence, os.getpid(), writer_pins, 0, str(A8 / 'launcher.py'))
            with scope.select(selection):
                def execute():
                    check(())
                    plan.read_execution_intent(CURRENT, PIN, str(auth),
                                               '0' * 64 if mode == 'bad-auth' else auth_sha)
                    history_bridge.preflight(SimpleNamespace(digest=PIN, manifest=manifest), CURRENT,
                                             {'path': str(auth), 'sha256': auth_sha})
                    result['checkpoints'].append('authorization-validated')
                    proof = inventory_mod.observe_fresh_avd_absence()
                    inventory = inventory_mod.Inventory(case, home / 'planning', avd, proof, preview=True)
                    transfer = scope.AdmissionWriter(CURRENT, inventory, cold(), funding, lineage,
                                                     lambda: check(()), after_registry, check_owner)
                    return transfer.publish_and_consume(CURRENT, home / scope.REGISTRY, old, consume)

                if mode in expectations:
                    result['refusals']['transaction'] = require_error(expectations[mode], execute)
                    assert not release.exists() and not (case / 'metadata-budget/metadata-ledger.json').exists()
                    if mode == 'bad-auth':
                        assert not case.exists() and not (home / scope.REGISTRY).exists()
                    else:
                        assert (home / scope.REGISTRY / 'COMMITTED.json').is_file()
                        assert 'profile-and-slot-created' in result['checkpoints']
                else:
                    permit = execute()
                    assert not next_case.exists()
                    assert (case / 'metadata-budget/metadata-ledger.json').is_file()
                    result['refusals']['no-permit-after-transfer'] = require_error(
                         'SAME_SUPERVISOR_WRITER_REQUIRED', lambda: scope.require_execution_scope(CURRENT, PIN))
            if mode not in expectations:
                result['refusals']['ended-writer'] = require_error('WRITER_EPOCH_ENDED', permit.check)
    finally:
        fence.close()
    result['sourceIdentity'] = source_id
    result['producerPID'] = os.getpid()
    return result


def child(home, mode):
    base = initialize()
    _, selected, _, _ = load(BUNDLE, PIN, BASE_PATH, base)
    with use_selected(BUNDLE, selected):
        return same_process(home, mode)


def cold_observer(home, result):
    base = initialize()
    _, selected, _, _ = load(BUNDLE, PIN, BASE_PATH, base)
    with use_selected(BUNDLE, selected):
        from aeris_runtime import integrated_release, runtime_zip
        from aeris_runtime.metadata_campaign import Escrow
        plan = integrated_release.config()
        escrow = Escrow(home / plan['metadataRoot'], PIN, plan)
        mode = result['scenario']
        if mode in ('valid', 'closure-tampered', 'ledger-tampered', 'pending-ledger',
                    'producer-exit-before-close'):
            assert not (home / SCOPE / result['nextSlot']).exists()
            refusal = {'closure-tampered': 'ESCROW_CLOSED_TERMINAL_SHA',
                       'ledger-tampered': 'ESCROW_CLOSED_LEDGER_SHA',
                       'pending-ledger': 'ESCROW_CLOSED_NO_PENDING_VERSION',
                       'producer-exit-before-close': 'CHAIN_UNCLEAN_OR_FOREIGN_ESCROW'}.get(mode)
            if refusal:
                return {'refused': require_error(refusal,
                        lambda: runtime_zip.verified_next(escrow, NEXT, PIN, result['sourceIdentity']))}
            assert os.getpid() != result['producerPID']
            proof = runtime_zip.verified_next(escrow, NEXT, PIN, result['sourceIdentity'])
            assert proof['completed'] == 1 and proof['role'] == NEXT and not proof['authorityRestorable']
            state, head, versions = escrow.read()
            assert versions == 3 and state['history'][0]['ledgerSHA256'] == result['ledgerSHA256']
            assert state['history'][0]['terminalSHA256'] == result['terminalSHA256']
            assert head == proof['escrowSHA256']
            proof['refusedSkip'] = require_error('EXACT_NEXT_ROLE',
                          lambda: runtime_zip.verified_next(escrow, 'sdk-second', PIN, result['sourceIdentity']))
            proof['refusedForeignSource'] = require_error('CHAIN_UNCLEAN_OR_FOREIGN_ESCROW',
                          lambda: runtime_zip.verified_next(escrow, NEXT, PIN, '0' * 64))
            proof['refusedForeignCandidate'] = require_error('CHAIN_CANDIDATE_ROLE',
                          lambda: runtime_zip.verified_next(escrow, NEXT, '0' * 64, result['sourceIdentity']))
            return proof
        assert not escrow.root.exists()
        return {'refused': require_error('EXACT_NEXT_ROLE',
                lambda: runtime_zip.verified_next(escrow, NEXT, PIN, result['sourceIdentity']))}


def rehearse(mode):
    with TemporaryDirectory(prefix='.fixture-', dir=HERE) as temp:
        command = [sys.executable, '-I', '-S', '-B', str(Path(__file__).resolve()),
                   '--worker', mode, '--root', temp]
        result = json.loads(subprocess.run(command, stdout=subprocess.PIPE,
                                          text=True, check=True, timeout=60).stdout)
        result['coldObserver'] = cold_observer(Path(temp), result)
    assert not Path(temp).exists()
    result['fixtureRemoved'] = True
    return result


class TransactionTests(unittest.TestCase):
    def test_launch_transaction(self):
        for mode in SCENARIOS:
            with self.subTest(mode=mode):
                result = rehearse(mode)
                print(json.dumps(result, sort_keys=True))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--worker', choices=SCENARIOS)
    parser.add_argument('--root', type=Path)
    parser.add_argument('--case', choices=SCENARIOS)
    args = parser.parse_args()
    if args.worker:
        root = args.root
        assert root.parent == HERE and root.name.startswith('.fixture-')
        assert root == root.resolve() and root.is_dir() and not any(root.iterdir())
        print(json.dumps(child(root, args.worker), sort_keys=True))
    elif args.case:
        print(json.dumps(rehearse(args.case), sort_keys=True))
    else:
        unittest.main(argv=[__file__])
