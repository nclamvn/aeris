"""Post-close Guardian console retention in the case's existing raw quota."""

import json
import os
import re
import stat
import time

from .raw_console_io import allocated_size, publish_file, read_exact, sha

CONSOLE = 'guardian-console.raw'
LIMIT = 500 * 1024
FIELD = 'guardianRawConsole'


def need(condition, reason):
    if not condition:
        raise ValueError('RAW_RETENTION_' + reason)


def case_receipts(slot, legacy):
    """The selected successor's Campaign.case emits receipts at the slot root."""
    receipts = list(legacy)
    if slot.name in ROLE_RUNS:
        receipts.extend(slot.glob('campaign-attempt-01-case-0[1-4].json'))
    return tuple(sorted(set(receipts)))


def validate_case_receipt(slot, receipt, value):
    if slot.name in ROLE_RUNS and receipt.parent == slot:
        need(value.get('format') == 'aeris-product-case' and value.get('version') == 1
             and value.get('context', {}).get('run') == ROLE_RUNS[slot.name]
             and re.fullmatch('[0-9a-f]{64}', value.get('candidateSHA256', '')),
             'SELECTED_RECEIPT_IDENTITY')


def raw_used(roots, walk, check):
    total = 0

    def charge(_, info):
        nonlocal total
        directory = stat.S_ISDIR(info.st_mode)
        need(directory or (stat.S_ISREG(info.st_mode) and info.st_nlink == 1), 'ALLOCATION_ALIAS')
        actual = info.st_blocks * 512
        total += max(4096, actual) if directory else actual

    for root in roots:
        walk(root, charge, deadline_check=check, symlink_error='RAW_RETENTION_ALLOCATION_SYMLINK')
    return total


def receipt_bytes(path):
    info = path.lstat()
    need(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and 0 < info.st_size <= 32768, 'RECEIPT_SHAPE')
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW), 'rb') as source:
        value = source.read(32769)
    return read_exact(path, len(value), sha(value))[0]


def original_console(slot, guardian):
    from .member_pack import read_reference

    source = slot / 'guardian' / 'normal-evidence.pack'
    cap = guardian['outputCapture']['stdout']
    need(cap.get('storageLayout') == 'LOGICAL_MEMBER_PACK_V2'
         and cap.get('path') == str(source) and cap.get('logicalPath') == str(source.parent / 'console.txt')
         and cap.get('captureComplete') is True and cap.get('failure') is None
         and type(cap.get('bytes')) is int and 0 <= cap['bytes'] <= LIMIT, 'ORIGINAL_CONSOLE_RECEIPT')
    reference = cap['logicalReference']
    data = read_reference(source, reference, require_sealed=True)
    need(len(data) == cap['bytes'] and reference.get('member') == 'console.txt'
         and reference.get('failureOnly') is False, 'ORIGINAL_CONSOLE_MEMBER')
    return data, reference


def retain(owner):
    """Only a positively managed AP drain may use the raw lane."""
    from .candidate import walk_allocations
    from .metadata_budget import LEDGER
    from .metadata_campaign import disk_guard
    from .member_pack import read_reference
    from .policy import case_budget
    from .resources import OwnedResources

    slot, case = owner.root, owner.case
    if owner.budget.snapshot().get('sdkRawConsole') is not None:
        from .sdk_raw_console import read_console
        from .member_pack import logical_original
        guardian=json.loads(logical_original(slot/'guardian/closure.json'));cap=guardian['outputCapture']['stdout'];data=read_console(slot,cap)
        return {'status':'CANONICAL_LIVE_RAW_ORIGINAL_RETAINED_NO_SECOND_COPY','path':cap['path'],'bytes':len(data),'sha256':sha(data),'guardianCreditBytes':0}
    if slot.name not in ROLE_RUNS or case is None or case.get('phase') != 'DRAINED':
        return None
    run = case['context']['run']
    session = slot / 'sessions' / run
    need(run == ROLE_RUNS[slot.name] and case['root'] == session and case.get('closed') is True,
         'SAME_MANAGED_CASE')
    resources = case['resources']
    budget = owner.budget
    need(budget.mock or type(resources) is OwnedResources, 'EXACT_RESOURCE_OWNER')
    closure = resources.completed_closure()
    need(closure is case.get('managedDrain') and resources.root == session / 'processes'
         and set(closure['children']) == {'ap', 'backend'} and 'workbenchSealProof' in closure,
         'ORIGINAL_AP_AND_BACKEND_DRAIN')
    receipt = slot / 'campaign-attempt-01-case-01.json'
    need(not any(p.is_symlink() for p in (slot, session.parent, session, session / 'simulation')),
         'CASE_ANCESTOR_ALIAS')
    original_receipt = receipt_bytes(receipt)
    identity = json.loads(original_receipt)
    validate_case_receipt(slot, receipt, identity)
    need(identity['context'] == case['context'] and identity['candidateSHA256'] == owner.digest,
         'ORIGINAL_CASE_RECEIPT_CONTEXT')
    roots = (session / 'raw', session / 'simulation' / 'AP-state')
    target = roots[0] / CONSOLE
    limit = case_budget(maximum_seconds=case['plannedSeconds'])['categories']['APRaw']
    deadline = time.monotonic_ns() + 200_000_000
    check = lambda: budget._deadline(deadline)
    with budget._locked(deadline):
        state = budget._state()
        budget._ready(state, closing=True)
        need(state['rootPID'] == os.getpid() and state['phase'] == 'NORMAL_DRAIN'
             and not state.get('failed') and state['normalDrain']['release'] == owner.digest,
             'ROOT_NORMAL_DRAIN_ONLY')
        source = slot / 'guardian' / 'normal-evidence.pack'
        members = state['logicalMemberRefs']
        closed = members['closure.json']
        need(closed['member'] == 'closure.json' and closed['context']['case'] == slot.name,
             'CLOSURE_MEMBER_CONTEXT')
        normal_guardian = json.loads(read_reference(source, closed, require_sealed=True))
        need(normal_guardian.get('failure') is None and type(normal_guardian.get('exit')) is int
             and normal_guardian['exit'] == 0 and normal_guardian.get('durablyDrained') is True,
             'GUARDIAN_DURABLE_NORMAL_CLOSE')
        data, member = original_console(slot, normal_guardian)
        need(member == members['console.txt'] and member['context'] == closed['context'],
             'ORIGINAL_CONSOLE_LEDGER_JOIN')
        digest = sha(data)
        used = raw_used(roots, walk_allocations, check)
        try:
            _, prior_charge = read_exact(target, len(data), digest)
            predicted = 0
        except FileNotFoundError:
            prior_charge, predicted = 0, allocated_size(len(data))
        prior = state.get(FIELD)
        if used + predicted > limit and prior is None and predicted:
            return {'status': 'GUARDIAN_ORIGINAL_RETAINED_RAW_QUOTA', 'rawCapBytes': limit,
                    'rawAllocatedBytes': used, 'additionalConsoleBytes': predicted}
        need(used + predicted <= limit, 'AP_RAW_CAP')
        disk_guard(slot, predicted + (LEDGER // 2 if prior is None else 0))
        check()
        _, charge = publish_file(target, data)
        actual = raw_used(roots, walk_allocations, check)
        need(actual == used - prior_charge + charge and actual <= limit, 'ACTUAL_AP_RAW_CAP')
        need(receipt_bytes(receipt) == original_receipt and resources.completed_closure() is closure,
             'CLOSE_OR_RECEIPT_DRIFT')
        proof = {'format': 'aeris-guardian-raw-console', 'version': 1, 'candidateSHA256': owner.digest,
                 'path': target.relative_to(slot).as_posix(), 'caseReceiptSHA256': sha(original_receipt),
                 'sha256': digest, 'bytes': len(data), 'allocatedBytes': charge,
                 'rawAllocatedBytes': actual, 'rawCapBytes': limit, 'originalMember': member,
                 'postExport': True, 'guardianCreditBytes': 0}
        if prior is not None:
            need(proof == prior, 'LEDGER_REPLAY_DIFFERENT_CUT')
            return proof
        check()
        state[FIELD] = proof
        budget._save(state)
        check()
        need(budget._state().get(FIELD) == proof, 'LEDGER_READBACK')
        return proof

ROLE_RUNS = {'m7201': 'beta-rc01-native-console03-install', 'm7202': 'beta-rc01-native-console03-cold-first', 'm7203': 'beta-rc01-native-console03-cold-second', 'r995': 'beta-rc01-native-console03-native-journey', 'm7204': 'beta-rc01-native-console03-archive-native', 'r996': 'beta-rc01-native-console03-short-polygon'}
