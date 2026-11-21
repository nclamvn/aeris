"""Run the ZIP-selected close path and a separate six-lock preactor check."""

from contextlib import ExitStack
import json
import os
from pathlib import Path
import random
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate_raw import HERE, PACKAGE, C0_SHA, c0, execute, prior, read_overlay, selected


def require_failure(operation, expected):
    try:
        operation()
    except (ValueError, OSError, RuntimeError) as error:
        c0.need(expected in str(error), 'RAW_VERIFY_WRONG_FAILURE:' + str(error))
    else:
        raise AssertionError('RAW_VERIFY_UNEXPECTED_SUCCESS:' + expected)


def fixture(root, digest, role, slot_name, data):
    from aeris_runtime import campaign, integrated_release, member_pack, raw_retention
    from aeris_runtime.metadata_budget import MetadataBudget

    slot = root / slot_name
    slot.mkdir()
    run = raw_retention.ROLE_RUNS[slot_name]
    context = {'run': run, 'epoch': '11111111', 'boot': '22222222'}
    session = slot / 'sessions' / run
    for directory in (session / 'raw', session / 'simulation/AP-state', slot / 'guardian'):
        directory.mkdir(parents=True)
    (session / 'simulation/AP-state/sitl.bin').write_bytes(b'P' * 4096)
    attempt = slot / 'campaign-attempt-01.json'
    attempt.write_bytes(c0.canonical({'candidateSHA256': digest, 'ordinal': 1,
                                      'originalCampaignStartedNs': 1, 'originalDeadlineNs': 9}))
    case_writer = SimpleNamespace(budget=None, check=lambda: None, path=slot / 'campaign-clock.json',
                                  receipt={'startedHostNs': 1}, deadline_ns=9, now=lambda: 2,
                                  _put=lambda path, value: path.write_bytes(c0.canonical(value)))
    campaign.Campaign.case(case_writer, attempt, digest, context)
    encoder = member_pack.Encoder({'profile': member_pack.PROFILE, 'role': role, 'case': slot_name,
                                   'sourceSHA256': '2' * 64, 'owner': 'guardian'})
    for offset in range(0, len(data), member_pack.MAX_RECORD):
        piece = data[offset:offset + member_pack.MAX_RECORD]
        token, _ = encoder.prepare('console.txt', piece, final=offset + len(piece) == len(data))
        encoder.commit(token)
    console_ref = encoder.reference('console.txt')
    original = slot / 'guardian/normal-evidence.pack'
    closed = {'exit': 0, 'failure': None, 'durablyDrained': True, 'outputCapture': {
        'stdout': {'storageLayout': 'LOGICAL_MEMBER_PACK_V2', 'path': str(original),
                   'logicalPath': str(original.parent / 'console.txt'), 'logicalReference': console_ref,
                   'bytes': len(data), 'captureComplete': True, 'failure': None}}}
    token, _ = encoder.prepare('closure.json', c0.canonical(closed), final=True)
    encoder.commit(token)
    original.write_bytes(encoder.physical)
    budget = MetadataBudget(slot / 'metadata-budget', inventory=lambda: {'metadataBytes': 0},
                            free=lambda: 100 * 2**30, mock=True)
    # Construct a local mock ledger. The preactor candidate has no live escrow.
    projected_roles = integrated_release.roles()
    projected_roles[role] = {**projected_roles[role], 'slot': slot_name}
    with patch.object(integrated_release, 'enabled', return_value=False), \
            patch.object(integrated_release, 'roles', return_value=projected_roles):
        budget.admit()
    with budget._locked():
        state = budget._state()
        state['phase'] = 'NORMAL_DRAIN'
        state['releaseEscrow'] = {'release': digest}
        state['normalDrain'] = {'release': digest, 'rootPID': os.getpid(),
                                'sourceIdentity': state['sourceIdentity'], 'slot': slot_name}
        state['logicalMemberRefs'] = {'console.txt': console_ref, 'closure.json': encoder.reference('closure.json')}
        budget._save(state)
    closure = {'children': {'ap': {'exit': 0}, 'backend': {'exit': 0}}, 'workbenchSealProof': {}}
    resources = SimpleNamespace(root=session / 'processes', completed_closure=lambda: closure)
    case = {'context': context, 'root': session, 'resources': resources, 'managedDrain': closure,
            'closed': True, 'phase': 'DRAINED', 'plannedSeconds': 180}
    process = SimpleNamespace(poll=lambda: 0, pid=123)
    owner = SimpleNamespace(budget=budget, root=slot, case=case, digest=digest, manifest={}, spec={},
                            guardian=SimpleNamespace(process=process, wait=lambda _: {'exit': 0, 'pid': process.pid}),
                            health=lambda: None, persist_check_metrics=lambda: None,
                            revoke_failure_ingress=lambda _: None)
    return owner, original, session / 'raw' / raw_retention.CONSOLE


def exercise(digest, value):
    from aeris_runtime import ipc_trace10, metadata_campaign, policy, product_runtime, raw_retention, sdk_shutdown05
    from aeris_runtime.inventory import Inventory

    data = random.Random(725401).randbytes(500 * 1024)
    tests = []
    with TemporaryDirectory(prefix='codex-tmp-raw-overlay-', dir=HERE) as temp, ExitStack() as stack:
        folder = Path(temp)
        def create(role, label):
            parent = folder / label
            parent.mkdir()
            return fixture(parent, digest, role, value['roleSlots'][role], data)

        calls = []
        stack.enter_context(patch.object(sdk_shutdown05, 'normal_close', lambda *_, **__: calls.append('validated')))
        stack.enter_context(patch.object(ipc_trace10, 'flush_clients', lambda *_, **__: None))
        close = product_runtime.WorkbenchRuntime.close_guardian
        owner, original, target = create('polygon', 'normal')
        initial_pack = original.read_bytes()
        initial = owner.budget._state()
        scan = SimpleNamespace(_check_scan_deadline=lambda: None)
        raw_domains, exports = Inventory._registered_domains(scan, owner.root)
        c0.need(target.parent in raw_domains and owner.case['root'] / 'simulation/AP-state' in raw_domains
                and owner.case['root'] / 'product-full-raw.tar.gz' in exports, 'RAW_VERIFY_REGISTERED_DOMAINS')
        tests.append('inventory-recognizes-campaign-case')
        reservation = owner.budget.reserve_export(owner.case['root'] / 'product-full-raw.tar.gz', 4096)
        c0.need(reservation['reservedBytes'] == 4096, 'RAW_VERIFY_EXPORT_REGISTERED')
        tests.append('export-reservation-recognizes-same-case')
        result = close(owner)
        proof = result['guardianRawConsole']
        c0.need(calls == ['validated'] and proof == owner.budget._state()['guardianRawConsole']
                and result['normalSDKAndGuardianExitZero'] and target.read_bytes() == data
                and proof['sha256'] == c0.sha(data) and original.read_bytes() == initial_pack,
                'RAW_VERIFY_ACTUAL_CLOSE_PATH')
        for key in ('remaining', 'inFlight', 'normalReserve'):
            c0.need(owner.budget._state()[key] == initial[key], 'RAW_VERIFY_NO_QUOTA_REFUND')
        tests.append('actual-close-500-kib-opaque-console-and-ledger')
        inode = target.stat().st_ino
        c0.need(raw_retention.retain(owner) == proof and target.stat().st_ino == inode,
                'RAW_VERIFY_IDEMPOTENT')
        tests.append('same-inode-idempotent')

        owner, original, target = create('corridor', 'interrupt')
        write = owner.budget._save
        class SimulatedLoss(BaseException):
            pass
        def interrupt(state):
            if 'guardianRawConsole' in state:
                c0.need(target.read_bytes() == data, 'RAW_VERIFY_RAW_MUST_PRECEDE_LEDGER')
                raise SimulatedLoss()
            return write(state)
        # Simulate producer loss before commit without letting exception cleanup
        # create a second synthetic failure record in the same process.
        with patch.object(owner.budget, '_save', interrupt), patch.object(owner.budget, '_normal_error_locked'):
            try:
                raw_retention.retain(owner)
            except SimulatedLoss:
                pass
            else:
                raise AssertionError('RAW_VERIFY_EXPECTED_INTERRUPTION')
        c0.need('guardianRawConsole' not in owner.budget._state() and target.read_bytes() == data,
                'RAW_VERIFY_INTERRUPTED_UNCOMMITTED')
        inode = target.stat().st_ino
        c0.need(raw_retention.retain(owner)['sha256'] == c0.sha(data) and target.stat().st_ino == inode,
                'RAW_VERIFY_ORPHAN_ADOPTED')
        tests.append('pre-ledger-interruption-and-exact-adoption')

        owner, original, target = create('polygon-1', 'bad-replay')
        target.write_bytes(bytes([data[0] ^ 1]) + data[1:])
        require_failure(lambda: raw_retention.retain(owner), 'RAW_CONSOLE_SHA_MISMATCH')
        c0.need('guardianRawConsole' not in owner.budget._state(), 'RAW_VERIFY_WRONG_SHA_NOT_PUBLISHED')
        tests.append('wrong-sha-refused-without-proof')

        owner, original, target = create('corridor-1', 'capacity')
        cap = policy.case_budget(maximum_seconds=180)['categories']['APRaw']
        with patch.object(raw_retention, 'raw_used', return_value=cap):
            denied = close(owner)['guardianRawConsole']
        c0.need(denied['status'] == 'GUARDIAN_ORIGINAL_RETAINED_RAW_QUOTA'
                and not target.exists() and 'guardianRawConsole' not in owner.budget._state(),
                'RAW_VERIFY_QUOTA_REFUSAL')
        tests.append('full-ap-raw-quota-keeps-pack')

        owner, original, target = create('polygon-2', 'disk')
        with patch.object(metadata_campaign, 'disk_guard', side_effect=ValueError('ESCROW_PER_WRITE_DISK_FLOOR')):
            require_failure(lambda: close(owner), 'ESCROW_PER_WRITE_DISK_FLOOR')
        c0.need(not target.exists() and 'guardianRawConsole' not in owner.budget._state(), 'RAW_VERIFY_DISK_REFUSAL')
        tests.append('disk-floor-refusal')

        owner, original, target = create('corridor-2', 'failed')
        c0.need('guardianRawConsole' not in close(owner, failed=True) and not target.exists(),
                'RAW_VERIFY_NO_FAILED_RECLASSIFICATION')
        tests.append('failure-drain-original-path')

        owner, original, target = create('polygon-3', 'receipt')
        receipt = owner.root / 'campaign-attempt-01-case-01.json'
        value_bad = json.loads(receipt.read_bytes())
        value_bad['context']['run'] = 'beta-rc01-wrong'
        receipt.write_bytes(c0.canonical(value_bad))
        require_failure(lambda: Inventory._registered_domains(scan, owner.root), 'SELECTED_RECEIPT_IDENTITY')
        require_failure(lambda: raw_retention.retain(owner), 'SELECTED_RECEIPT_IDENTITY')
        c0.need(not target.exists(), 'RAW_VERIFY_BAD_RECEIPT_NO_WRITE')
        tests.append('wrong-case-receipt-refused-in-reader-and-writer')
    return {'tests': tests, 'originalConsoleBytes': len(data), 'proof': proof,
            'guardTimingsMocked': True, 'productionGuardianCreditBytes': 0}


def mock(digest):
    with selected() as (base, manifest, value, _, _, old, pipeline):
        original_contract = pipeline.require_closed_contract()
        sources, seal, binding, allocated = read_overlay(PACKAGE, digest, base, manifest, value)
        require_failure(lambda: read_overlay(PACKAGE, '0' * 64, base, manifest, value), 'EXPECTED_SHA')
        with execute(PACKAGE, sources, old, base, manifest, seal) as (new, finder):
            contract = new.require_closed_contract()
            result = exercise(digest, value)
            c0.need(finder.receipt() == binding['modulesSHA256'], 'RAW_VERIFY_ALL_OVERLAY_MODULE_ORIGINS')
        return {**result, 'status': 'PASS_MOCK', 'candidateOverlaySHA256': digest,
                'candidateOverlayAllocatedBytes': allocated, 'loadedSourceSHA256': binding['modulesSHA256'],
                'parentWriterSealSHA256': original_contract['sourcePinsSHA256'],
                'overlayWriterSealSHA256': contract['sourcePinsSHA256'], 'registryPublished': False}


if __name__ == '__main__':
    c0.need(len(sys.argv) == 3 and sys.argv[1] == 'mock', 'RAW_VERIFY_COMMAND')
    print(json.dumps(mock(sys.argv[2]), indent=2, sort_keys=True))
