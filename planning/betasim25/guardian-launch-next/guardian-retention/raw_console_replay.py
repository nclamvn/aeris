"""Replay the prior low-repetition holdout against the raw publication boundary."""

from contextlib import ExitStack
from dataclasses import replace
import fcntl
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import raw_console as writer
from cohort_pack import Original
from cohort_replay import C0_SHA, KIB, LIMIT, mostly_console_pack, require, selected

CASE_DRIVERS = {'native', 'owner', 'observe'}


class Interrupted(Exception):
    pass


def reject(action, error, reason=None):
    try:
        action()
    except error as exc:
        require(reason is None or str(exc) == reason, 'RAW_CONSOLE_WRONG_REFUSAL:' + str(exc))
    else:
        raise AssertionError('RAW_CONSOLE_ACCEPTED_INVALID_CUT')


def replay():
    with selected() as (_, _, candidate, _, _, _, pipeline):
        from aeris_runtime import campaign, integrated_release, member_pack, storage_profile
        from aeris_runtime.candidate import walk_allocations
        from aeris_runtime.inventory import Inventory
        from aeris_runtime.policy import case_budget

        pipeline.require_closed_contract()
        roles = integrated_release.roles()
        holdout = json.loads((HERE / 'console-mock.json').read_bytes())
        scope = [(role, candidate['roleSlots'][role], storage_profile.GUARDIAN_NORMAL_KIB[role] * KIB)
                 for role in roles if role != 'integrated']
        packs = tuple(mostly_console_pack(member_pack, *row, index) for index, row in enumerate(scope))
        refs = tuple(Original(role, slot, C0_SHA, writer.sha(data))
                     for (role, slot, _), data in zip(scope, packs, strict=True))
        require(all(ref.pack_sha256 == holdout['roles'][ref.role]['packSHA256'] for ref in refs),
                'RAW_CONSOLE_PRIOR_HOLDOUT_IDENTITY')
        roles = {ref.role: {**roles[ref.role], 'slot': ref.slot} for ref in refs}

        def domains(slot):
            inventory = type('Scan', (), {'_check_scan_deadline': lambda self: None})()
            return Inventory._registered_domains(inventory, slot)[0]

        with TemporaryDirectory(prefix='codex-tmp-guardian-raw-', dir=HERE) as temp:
            root = Path(temp)
            ledger = root / writer.LEDGER
            initial = writer.encoded({'generation': 0})
            ledger.write_bytes(initial)
            (root / 'ledger.lock').touch(mode=0o600)
            cases = {}
            closed_originals = {}
            for ref in refs:
                role = roles[ref.role]
                if role['driver'] not in CASE_DRIVERS:
                    continue
                slot = root / ref.slot
                run = role['run']
                session = slot / 'sessions' / run
                for domain in (session / 'raw', session / 'simulation' / 'AP-state'):
                    domain.mkdir(parents=True)
                    (domain / 'existing.bin').write_bytes(b'a' * writer.BLOCK)
                closed_originals[ref.role] = tuple(
                    (domain / 'existing.bin', writer.sha(b'a' * writer.BLOCK))
                    for domain in (session / 'raw', session / 'simulation' / 'AP-state'))
                attempt = slot / 'campaign-attempt-01.json'
                attempt.write_bytes(writer.encoded({'candidateSHA256': C0_SHA, 'ordinal': 1,
                                                     'originalCampaignStartedNs': 1, 'originalDeadlineNs': 9}))
                capture = SimpleNamespace(budget=None, check=lambda: None, path=slot / 'campaign-clock.json',
                                          receipt={'startedHostNs': 1}, deadline_ns=9, now=lambda: 2,
                                          _put=lambda path, value: path.write_bytes(writer.encoded(value)))
                campaign.Campaign.case(capture, attempt, C0_SHA, {'run': run})
                receipt = slot / 'campaign-attempt-01-case-01.json'
                cases[ref.role] = writer.ClosedCase(run, receipt, writer.sha(receipt.read_bytes()), 0)
                require(not domains(slot), 'RAW_CONSOLE_FROZEN_INVENTORY_ALREADY_CHANGED')

            guard_checks = []

            def check_write(charge):
                guard_checks.append(charge)
                # Controlled allowance for this replay. No runtime authority.
                require(charge <= 2 * 2**20, 'RAW_CONSOLE_REPLAY_DISK_GUARD')

            def verify_case_close(case, ref):
                require(case == cases[ref.role], 'REPLAY_CASE_CLOSE_NOT_BOUND')
                for path, digest in closed_originals[ref.role]:
                    writer.read_exact(path, writer.BLOCK, digest)

            def transaction(cut=None, fault=lambda _: None, guard=check_write, guardian_cap=LIMIT):
                return writer.publish(root, packs, refs, member_pack, cases if cut is None else cut, roles,
                                      raw_domains=domains, walk_allocations=walk_allocations,
                                      case_budget=case_budget, guardian_cap_bytes=guardian_cap,
                                      verify_case_close=verify_case_close,
                                      check_write=guard, before_commit=fault)

            role_name, first = next(iter(cases.items()))
            denied = []
            slot = root / roles[role_name]['slot']
            wrong_receipt = slot / 'unregistered.json'
            wrong_receipt.write_bytes(first.receipt.read_bytes())
            reject(lambda: transaction({**cases, role_name: replace(first, receipt=wrong_receipt)}), ValueError,
                   'RAW_CONSOLE_CASE_UNREGISTERED')
            denied.append('unregistered-receipt-path')

            cap = case_budget(maximum_seconds=180)['categories']['APRaw']
            for reservation, reason in ((cap, 'RAW_CONSOLE_AP_CAP'), (1, 'RAW_CONSOLE_AP_NOT_CLOSED')):
                reject(lambda: transaction({**cases, role_name: replace(first, ap_remaining_bytes=reservation)}),
                       ValueError, reason)
                denied.append(reason)
            reject(lambda: transaction({**cases, role_name: replace(first, receipt_sha256='0' * 64)}),
                   ValueError, 'RAW_CONSOLE_SHA_MISMATCH')
            denied.append('wrong-case-receipt-sha')
            with (root / 'ledger.lock').open('rb') as other:
                fcntl.flock(other, fcntl.LOCK_EX | fcntl.LOCK_NB)
                reject(transaction, BlockingIOError)
                denied.append('competing-writer')
            reject(lambda: transaction(guard=lambda _: writer.require(False, 'REPLAY_GUARD_REFUSAL')),
                   ValueError, 'REPLAY_GUARD_REFUSAL')
            denied.append('disk-guard')
            reject(lambda: transaction(guardian_cap=writer.BLOCK),
                   ValueError, 'RAW_CONSOLE_GUARDIAN_CAP')
            denied.append('guardian-cap')
            require(ledger.read_bytes() == initial and not list(root.rglob(writer.CONSOLE))
                    and not (root / writer.METADATA).exists(), 'RAW_CONSOLE_REFUSAL_WROTE_DATA')

            existing, _ = closed_originals[role_name][0]
            existing.write_bytes(b'z' * writer.BLOCK)
            reject(transaction, ValueError, 'RAW_CONSOLE_SHA_MISMATCH')
            existing.write_bytes(b'a' * writer.BLOCK)
            denied.append('changed-closed-ap-raw')

            def power_loss(_):
                raise Interrupted('after raw fsync and before ledger')

            reject(lambda: transaction(fault=power_loss), Interrupted)
            denied.append('interrupted-before-ledger')
            fragments = sorted(root.rglob(writer.CONSOLE))
            require(ledger.read_bytes() == initial and len(fragments) == len(cases),
                    'RAW_CONSOLE_CRASH_CHANGED_LEDGER')
            fragment = fragments[0]
            original = fragment.read_bytes()
            bad = bytes([original[0] ^ 1]) + original[1:]
            # Test-only tamper before the final SHA replay.
            fragment.chmod(0o600)
            reject(lambda: transaction(fault=lambda _: fragment.write_bytes(bad)),
                   ValueError, 'RAW_CONSOLE_SHA_MISMATCH')
            denied.append('changed-raw-after-fsync')
            require(ledger.read_bytes() == initial and fragment.read_bytes() == bad,
                    'RAW_CONSOLE_TAMPER_CHANGED_LEDGER')
            fragment.write_bytes(original)
            fragment.chmod(0o400)
            observed_inodes = [path.stat().st_ino for path in fragments]
            result = transaction()
            require(result == transaction() and ledger.read_bytes() == writer.encoded(result)
                    and observed_inodes == [path.stat().st_ino for path in fragments],
                    'RAW_CONSOLE_RECOVERY_DUPLICATED_OR_REWROTE')
            rows = result['roles']
            raw_charge = sum(row.get('consoleAllocatedBytes', 0) for row in rows.values())
            raw_total = sum(row.get('rawTotalAllocatedBytes', 0) for row in rows.values())
            metadata_charge = (result['metadataAllocatedBytes'] + ledger.stat().st_blocks * 512
                               + max(writer.BLOCK, root.stat().st_blocks * 512)
                               + (root / 'ledger.lock').stat().st_blocks * 512)
            metadata_peak = metadata_charge + writer.allocated_size(len(initial))
            require(metadata_peak <= LIMIT and raw_charge > 0, 'RAW_CONSOLE_CONSERVATIVE_MOCK_BOUND')
            return {'status': 'PASS_MOCK', 'fixtureRoles': len(refs), 'rawRoles': list(cases),
                    'inlineRoles': [role for role in rows if role not in cases],
                    'candidateC0SHA256': C0_SHA, 'rawConsoleAllocatedBytes': raw_charge,
                    'rawCaseTotalAllocatedBytes': raw_total, 'guardianMeasuredBytes': metadata_charge,
                    'guardianAtomicCommitPeakBytes': metadata_peak, 'guardianCapBytes': LIMIT,
                    'totalMeasuredRawAndGuardianBytes': raw_total + metadata_charge,
                    'maxSingleWriteReservationBytes': max(guard_checks), 'rejections': denied,
                    'campaignReceiptBridgeRoles': len(cases),
                    'frozenInventoryRecognizedCampaignReceiptRoles': 0,
                    'ledgerSHA256': writer.sha(ledger.read_bytes()), 'ledger': result,
                    'productionBudgetCreditBytes': 0, 'actorAuthorityGranted': False,
                    'sourceSHA256': {name: writer.sha((HERE / name).read_bytes())
                                     for name in ('raw_console.py', 'raw_console_replay.py', 'console_cohort.py',
                                                  'cohort_pack.py', 'closed_pack.py')}}


if __name__ == '__main__':
    print(json.dumps(replay(), indent=2, sort_keys=True))
