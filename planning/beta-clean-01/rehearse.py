"""Replay the clean case selector and Guardian launch with the C0 runtime bytes."""

from contextlib import ExitStack
import importlib
import importlib.util
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread
import time
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from identity import HERE, REPO, C0_SHA, PACKAGE_ROOT, ROLE_ASSET, c0, derive, need, selected


def rejects(call, reason):
    try:
        call()
    except (ValueError, RuntimeError) as error:
        need(reason in str(error), 'UNEXPECTED_REFUSAL:' + str(error))
    else:
        raise AssertionError('CLEAN01_ACCEPTED_INVALID:' + reason)


def fixture_health(request, binding):
    now = time.monotonic_ns()
    raw_digest = c0.sha(b'')
    space = 30 * 2**30
    counters = {name: 0 for name in ('metadataBytes', 'metadataAccountingUpperBoundAtScan',
                'metadataAccountingWriteSequenceAtScan', 'exportBytes', 'AVDPositiveGrowthBytes',
                'artifactBytes', 'taskAllocatedBytes')}
    return {**binding, 'challenge': request['challenge'], 'hostNs': now, 'responseHostNs': now,
            'owner': 'guardian', 'failure': None, 'primed': True, 'closed': False,
            'samplerAlive': True, 'mockOnly': True, 'inventoryAlive': True,
            'inventoryInFlightStartNs': None,
            'disk': {'primed': True, 'hostNs': now, 'completedHostNs': now,
                     'freeBytes': space, 'forecastFreeBytes': space, 'checks': 1,
                     'maximumActualGapNs': 0, 'wallMonoDriftNs': 0, 'declineBytesPerSecond': 0},
            'power': {'AC': True, 'batteryPercent': 100, 'queryStartedHostNs': now,
                      'queryCompletedHostNs': now, 'auditSeq': 1, 'stdoutSHA256': raw_digest,
                      'stderrSHA256': raw_digest},
            'audit': {'failure': None, 'writerAlive': True, 'closed': False, 'producedSeq': 2,
                      'committedSeq': 2, 'pendingRows': 0, 'committedBytes': 0,
                      'committedSHA256': raw_digest},
            'rowCredits': {'reservation': {'kind': 'guardianRows', 'reservedCredits': 4200,
                                          'globalCeiling': 4200, 'refunded': False,
                                          'reservedNotProduced': True},
                           'guardRowsProduced': 1, 'powerRowsProduced': 1, 'inventoryRowsProduced': 1,
                           'reservedNotProduced': True},
            'inventory': {'startedHostNs': now, 'completedHostNs': now, 'auditSeq': 2,
                          'counters': counters}}


def exchange(sock, binding, call):
    errors = []
    def reply():
        try:
            connection, _ = sock.accept()
            with connection, connection.makefile('rb') as stream:
                request = json.loads(stream.readline(4096))
                need(request['instance'] == binding['instance'], 'FIXTURE_IPC_INSTANCE')
                connection.sendall(c0.canonical(fixture_health(request, binding)))
        except (OSError, ValueError) as error:
            errors.append(str(error))
    worker = Thread(target=reply, daemon=True)
    worker.start()
    try:
        return call()
    finally:
        worker.join(timeout=2)
        need(not worker.is_alive() and not errors, 'FIXTURE_IPC_SERVER:' + repr(errors))


def launch_contract(base, manifest, parent, finder, pipeline):
    # Validate the frozen runtime before composing a source-only draft.
    original_writer_seal = pipeline.require_closed_contract()['sourcePinsSHA256']
    files = derive(base, manifest, parent)
    need(all(path.read_bytes() == raw for path, raw in files.items()), 'SOURCE_DRAFT_DRIFT')

    from aeris_runtime import member_pack, paths, release_plan_h13
    from aeris_runtime import emulator, host_health, ipc_trace10, product_runtime
    from aeris_runtime.metadata_budget import MetadataBudget
    import aeris_runtime
    admission = importlib.import_module('planning.betasimrc02.runtime-betasim25-repair02.bootstrap.admission')
    source = PACKAGE_ROOT / 'integrated_release.py'
    spec = importlib.util.spec_from_file_location('aeris_runtime.integrated_release', source)
    draft = importlib.util.module_from_spec(spec)
    # Compile the exact derived bytes. No cache or filesystem origin fallback.
    exec(compile(files[source], str(source), 'exec'), vars(draft))
    draft.ASSET = PACKAGE_ROOT / 'assets/integrated-release.json'
    historical = REPO / 'evidence/betarc01/m4901'
    original_ledger = (historical / 'metadata-budget/metadata-ledger.json').read_bytes()
    original_pack = historical / 'guardian/normal-evidence.pack'
    pack_sha = c0.sha(original_pack.read_bytes())
    old_ref = json.loads(original_ledger)['logicalMemberRefs']['launch.json']
    launch_history = member_pack.read_reference(original_pack, old_ref, require_sealed=True)
    original_receipt = json.loads((REPO / 'planning/betasim25/repair02/r2-compact-runtime-verification.json').read_bytes())
    need(c0.sha(original_ledger) == original_receipt['ledgerSHA256']
         and old_ref == original_receipt['launchReference'], 'EXACT_R2_ORIGINAL_LAUNCH')
    tests = []
    with ExitStack() as stack:
        stack.enter_context(patch.dict(sys.modules, {'aeris_runtime.integrated_release': draft}))
        stack.enter_context(patch.object(aeris_runtime, 'integrated_release', draft))
        stack.enter_context(patch.object(release_plan_h13, 'PACKAGE_ROOT', PACKAGE_ROOT))
        stack.enter_context(patch.object(release_plan_h13, '_CACHE', None))
        plan = draft.compatible_plan()
        need(plan == json.loads((PACKAGE_ROOT / 'assets/release-plan-h13.json').read_bytes())
             and c0.sha(c0.canonical(plan['roles'])) == parent['rolePlanSHA256'],
             'ONE_PYTHON_AND_NODE_ROLE_PLAN')
        need(release_plan_h13.slot('fresh-install') == parent['firstSlot'], 'ROLE_RESOLUTION')
        rejects(lambda: release_plan_h13.role_for_slot('m4901'), 'FOREIGN_SLOT')
        rejects(lambda: release_plan_h13.role_for_slot('m5999'), 'FOREIGN_SLOT')
        tests.append('one-plan-21-roles-rejects-prior-and-foreign-slots')

        # Only the OS boundaries use a fixture. The real writer, reader,
        # profile lookup, role selector, and durable files run unchanged.
        fixture = Path(stack.enter_context(TemporaryDirectory(prefix='bc01-', dir=REPO)))
        stack.enter_context(patch.object(paths, 'repository', return_value=fixture))
        stack.enter_context(patch.object(release_plan_h13, 'repository', return_value=fixture))
        stack.enter_context(patch.object(paths, 'PACKAGE_ROOT', PACKAGE_ROOT))
        held = SimpleNamespace(repo=fixture, manifest={'sourceSHA256': {
            ROLE_ASSET: c0.sha((PACKAGE_ROOT / 'assets/release-plan-h13.json').read_bytes())}})
        root = admission.selected_fresh_case(held)
        need(root == fixture / 'evidence/betarc01/m5001' and not root.exists(), 'SELECTED_FRESH_SLOT')
        wrong = SimpleNamespace(repo=fixture, manifest={'sourceSHA256': {ROLE_ASSET: '0' * 64}})
        rejects(lambda: admission.selected_fresh_case(wrong), 'FRESH_ADMISSION_HELD_ROLE_PLAN')
        tests.append('actual-fresh-slot-selector-and-source-pin')

        guardian = root / 'guardian'
        guardian.mkdir(mode=0o700, parents=True)
        budget = MetadataBudget(root / 'metadata-budget', inventory=lambda: {'metadataBytes': 0},
                                free=lambda: 100 * 2**30, mock=True)
        # Escrow release is a separate real admission gate. This fixture is
        # explicitly mock-only and cannot grant actor authority.
        with patch.object(draft, 'enabled', return_value=False):
            budget.admit()
        rejects(budget.require_real_actor, 'REAL_ACTOR_REQUIRES_SOURCE_BOUND_NONMOCK_LEDGER')
        state = budget.snapshot()
        need(state['storageProfile']['case'] == root.name
             and state['storageProfile']['role'] == 'fresh-install'
             and member_pack.selected_logical_path(guardian / 'launch.json'), 'EXACT_SELECTED_PACK_LAYOUT')
        need(not member_pack.selected_logical_path(fixture / 'evidence/betarc01/m4901/guardian/launch.json'),
             'HISTORICAL_SLOT_NOT_ADOPTED')
        tests.append('storage-profile-and-reader-agree-on-c0-layout')

        sock = stack.enter_context(socket.socket(socket.AF_UNIX, socket.SOCK_STREAM))
        # Bind relatively to accommodate the Unix pathname limit while using
        # an actual socket inode in the constructor.
        cwd = Path.cwd()
        try:
            os.chdir(guardian)
            sock.bind('health.sock')
        finally:
            os.chdir(cwd)
        (guardian / 'health.sock').chmod(0o600)
        sock.settimeout(1)
        sock.listen(1)
        start = subprocess.check_output(['ps', '-p', str(os.getpid()), '-o', 'lstart='],
                                        text=True, timeout=2).strip()
        expected_emulator = manifest['sourceSHA256']['aeris_runtime/emulator.py']
        binding = {'version': 1, 'instance': 'a' * 32, 'pid': os.getpid(), 'processStart': start,
                   'guardianSourceSHA256': expected_emulator, 'healthSourceSHA256': host_health.source_sha(),
                   **host_health.budget_binding(budget)}
        launch = {'guardianPID': os.getpid(), 'guardianProcessStart': start, 'healthBinding': binding}
        budget.write_member_value('launch.json', launch)
        ref = budget.snapshot()['logicalMemberRefs']['launch.json']
        pack = guardian / 'normal-evidence.pack'
        original = pack.read_bytes()
        need(not (guardian / 'launch.json').exists()
             and json.loads(member_pack.read_reference(pack, ref, require_sealed=True)) == launch,
             'ACTUAL_WRITER_DURABLE_PACK')

        def os_query(argv, seen_budget, path, *, maximum):
            need(seen_budget is budget and path == guardian and maximum == 128, 'MOCK_QUERY_BOUNDARY')
            return subprocess.check_output(argv, text=True, timeout=2)
        query = stack.enter_context(patch.object(emulator, '_query', side_effect=os_query))
        stack.enter_context(patch.object(ipc_trace10, 'client_ring', side_effect=lambda b, p, i, **_:
                                        ipc_trace10.TraceRing('client', b, p, i)))
        client = host_health.GuardianClient(guardian, expected_emulator, budget=budget, allow_mock=True)
        socket_info = (guardian / 'health.sock').lstat()
        need(client.binding == binding and client.socket_identity == (socket_info.st_dev, socket_info.st_ino)
             and query.call_count == 1, 'ACTUAL_CONSTRUCTOR_PUBLISHER_JOIN')
        tests.append('sealed-c0-writer-to-guardianclient-and-real-socket-inode')
        observed = exchange(sock, binding, client)
        need(observed['alive'] and observed['mockOnly'] and observed['sourceVerified']
             and client.trace.total == 1, 'ACTUAL_UNIX_HEALTH_EXCHANGE')
        tests.append('real-unix-health-exchange-with-mock-only-peer')

        owner = SimpleNamespace(root=root, manifest=manifest, budget=budget)
        rejects(lambda: exchange(sock, binding, lambda: product_runtime.WorkbenchRuntime.health(owner)),
                'MOCK_CANNOT_ADMIT_ACTORS')
        tests.append('runtime-health-caller-refuses-mock-peer')

        (guardian / 'launch.json').write_bytes(b'{}')
        rejects(lambda: host_health.GuardianClient(guardian, expected_emulator, budget=budget),
                'PACKED_LAUNCH_STANDALONE_CONFLICT')
        (guardian / 'launch.json').unlink()
        pack.write_bytes(original[:-1] + bytes([original[-1] ^ 1]))
        rejects(lambda: host_health.GuardianClient(guardian, expected_emulator, budget=budget),
                'MEMBER_PACK_PHYSICAL_PREFIX_SHA')
        need(query.call_count == 2, 'INVALID_LAUNCH_NEVER_REACHES_PID_QUERY')
        tests.extend(['standalone-conflict-refused', 'corrupt-prefix-refused-before-pid-query'])

    need(c0.sha(original_pack.read_bytes()) == pack_sha
         and (historical / 'metadata-budget/metadata-ledger.json').read_bytes() == original_ledger,
         'HISTORICAL_ORIGINALS_DRIFT')
    return {'status': 'PASS_SOURCE_FIXTURE', 'parentC0SHA256': C0_SHA, 'firstSlot': parent['firstSlot'],
            'rolePlanSHA256': parent['rolePlanSHA256'], 'baseWriterSealSHA256': original_writer_seal,
            'draftFilesSHA256': {str(p.relative_to(REPO)): c0.sha(raw) for p, raw in files.items()},
            'loadedGuardianClientSHA256': finder.receipt()['aeris_runtime/host_health.py'],
            'launchMemberSHA256': ref['logicalSHA256'], 'r2LaunchMemberSHA256': c0.sha(launch_history),
            'r2PackSHA256': pack_sha, 'tests': tests, 'healthRPCChecked': True,
            'healthScope': 'REAL_LOCAL_SOCKET_WITH_MOCK_ONLY_RESPONSE_AND_NO_ACTOR_AUTHORITY',
            'actorAuthorityGranted': False, 'APKInstalled': False, 'SITLStarted': False}


if __name__ == '__main__':
    with selected() as (base, manifest, value, _, _, finder, pipeline):
        print(json.dumps(launch_contract(base, manifest, value, finder, pipeline), sort_keys=True, indent=2))
