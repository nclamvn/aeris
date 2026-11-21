"""Verify only a sealed SDK-console successor; never grants actor admission."""
from contextlib import ExitStack
import ctypes
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import stat
import struct
import sys

AREA = Path(__file__).resolve().parent
REPO = AREA.parents[1]
SUCCESSOR = REPO / 'planning/native-console03'
sys.path.insert(0, str(SUCCESSOR))


def main():
    # A missing seal is an explicit stop. Never fall back to selected.py draft.
    from sealed_selection import selection, BASE_PATH, HERE, PIN
    release = json.loads((SUCCESSOR / 'release-lock.json').read_text())
    assert not release['actorsStarted'] and not release['slotsCreated'] and not release['AVDCreated']
    with selection() as (base, source), ExitStack() as stack:
        from aeris_runtime import artifact_storage as storage
        from aeris_runtime.candidate import load
        from aeris_runtime.failed_owner import fence_contract, handoff_owner
        from aeris_runtime.fence_component import SupervisorFence
        from aeris_runtime.admission_supervisor import read_predecessor
        from aeris_runtime.handoff_registry import REGISTRY_CHARGE
        from aeris_runtime.launch_namespace import retained_campaigns
        from aeris_runtime.sdk_raw_console import plan as raw_plan, META, CLAIM, LIMIT
        from aeris_runtime.storage_profile import CONSOLE_METADATA_WINDOW, guardian_obligation, profile_contract, GUARDIAN_NORMAL_KIB
        from aeris_runtime.startup_budget import assess
        from aeris_runtime.integrated_release import roles, config
        from aeris_runtime.metadata_budget import LIMITS, LEDGER
        from aeris_runtime.resource_model import campaign_file_future
        from launcher import current_artifact_union, current_base
        contract = fence_contract()
        fence = SupervisorFence.acquire(*(x['path'] for x in contract['locks']), expected=contract['locks'])
        stack.callback(fence.close)
        assert current_base(BASE_PATH) == base
        assert hashlib.sha256((HERE / 'polygon-capsule.zip').read_bytes()).hexdigest() == PIN == release['candidateSHA256']
        retained = retained_campaigns()
        native02 = [r for r in retained if r['name'] == 'native-e2e02']
        assert len(native02) == 1 and native02[0]['artifactBytes'] == 28672
        assert len([r for r in retained if r['name'] == 'native-e2e01r4']) == 1
        assert all(r['failedOwnerRefundBytes'] == 0 for r in retained)

        def physical(path):
            value = path.lstat()
            assert stat.S_ISREG(value.st_mode) and not value.st_mode & 0o222
            charge = storage.charged_bytes(path, value)
            fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
            try:
                lib = storage._darwin()
                attrs = storage._AttrList(bitmapcount=5, file=4)
                allocation = ctypes.create_string_buffer(12)
                assert lib.fgetattrlist(fd, ctypes.byref(attrs), allocation, 12, 0) == 0
                returned, all_forks = struct.unpack('=Iq', allocation.raw)
                assert returned == 12 and 0 <= all_forks <= charge
                size = lib.flistxattr(fd, None, 0, 0x20)
                assert 0 <= size <= 4096
                names = ctypes.create_string_buffer(size)
                assert lib.flistxattr(fd, names, size, 0x20) == size
                xattrs = {n.decode(): lib.fgetxattr(fd, n, None, 0, 0, 0x20) for n in names.raw.split(b'\0') if n}
                assert all(0 <= n <= 131072 for n in xattrs.values())
            finally:
                os.close(fd)
            return value, {'path': str(path.relative_to(REPO)), 'logicalBytes': value.st_size,
                           'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
                           'policyChargedBytes': charge, 'actualAllForksAllocationBytes': all_forks,
                           'xattrLogicalSizes': xattrs, 'mode': stat.S_IMODE(value.st_mode),
                           'nlink': value.st_nlink, 'inode': value.st_ino}

        seen = set()
        own = 0
        files = []
        for name in ('polygon-capsule.zip', 'launcher.py', 'polygon_capsule.py', 'emulator-spec.json'):
            value, row = physical(HERE / name)
            if name == 'emulator-spec.json':
                assert value.st_nlink == 1
            key = value.st_dev, value.st_ino
            row['countedBytes'] = 0 if key in seen else row['policyChargedBytes']
            seen.add(key)
            own += row['countedBytes']
            files.append(row)
        apk = HERE / PIN / 'native.apk'
        value = apk.lstat()
        old = (BASE_PATH / 'native.apk').lstat()
        assert (value.st_dev, value.st_ino) == (old.st_dev, old.st_ino)
        assert hashlib.sha256(apk.read_bytes()).hexdigest() == base['native']['APK_SHA256']
        assert {p.name for p in apk.parent.iterdir()} == {'native.apk'}
        directory_bytes = apk.parent.lstat().st_blocks * 512
        own += directory_bytes
        assert own <= 65536
        base_bytes = current_artifact_union(BASE_PATH.parent)
        retained_bytes = sum(r['artifactBytes'] for r in retained)
        reserve = 5 * 2**20
        surcharge = 4096  # Unchanged conservative inherited policy literal.
        total = base_bytes + retained_bytes + own + reserve + surcharge
        cap = 42356736
        assert total <= cap

        declared = roles()
        raw = raw_plan()
        assert LIMITS['cases'] == raw['APCases'] == 2
        assert META == CONSOLE_METADATA_WINDOW == raw['metadataPerRoleBytes'] == 8192
        assert CLAIM == raw['SDKClaimBytes'] == 528384 and LIMIT == 512000
        assert raw['rawAllowanceBytes'] == 829443840
        assert raw['requiredBytes'] == 2 * 138240640 + 6 * CLAIM == 279651584
        assert raw['repairLanesUntouched'] == 2 and set(raw['roles']) == set(declared)
        assert profile_contract()['otherOwnerSourceHoldsBytes']['child_output'] == 0
        assert LEDGER == 131072
        ledger_future = campaign_file_future(role_count=6, completed=0, snapshots=1,
                                             lock_present=True, state_encoding='AERIS_ESCROW_TYPED20')
        assert ledger_future['ledgerVersionBytes'] == 7 * (LEDGER // 2)
        assert ledger_future['maximumActivePendingVersions'] == 1
        assert ledger_future['ledgerHardGuardBytes'] == LEDGER
        metadata_source = source.get('aeris_runtime/metadata_budget.py')
        assert metadata_source is not None
        text = metadata_source.decode()
        saver = text[text.index(' def _save(self,v):'):text.index(' @staticmethod', text.index(' def _save(self,v):'))]
        assert "len(raw)>LEDGER//2" in saver and "'metadata-ledger.pending'" in saver
        assert "os.fstat(fd).st_blocks*512>LEDGER//2" in saver
        assert "os.replace('metadata-ledger.pending','metadata-ledger.json'" in saver
        ledger, head, pids = read_predecessor(BASE_PATH, base)
        owner, lineage = handoff_owner(ledger, head, REGISTRY_CHARGE)
        assert len(owner['inFlight']) == 45 and lineage['quarantineBytes'] == 6563842 and lineage['refundBytes'] == 0
        models = {}
        order = list(declared)
        for i, role in enumerate(order):
            obligation = guardian_obligation(role)
            remaining = order[i:]
            source_normal = sum(GUARDIAN_NORMAL_KIB[r] * 1024 for r in remaining) + len(remaining) * META
            assert obligation['normalRemainingAllocatedBytes'] == source_normal
            actual = assess(role, remaining=dict(owner['remaining']), normal_holds=owner['normalReserve'], cleanup_holds=owner['normalCleanupReserve'])
            assert actual['capacityAdmitted'] and actual['blockers'] == []
            models[role] = {'guardianNormalRemainingBytes': source_normal,
                            'SDKMetadataLifetimeIncludedBytes': len(remaining) * META,
                            'guardianGrossRequiredBytes': actual['guardianGrossRequiredBytes'],
                            'guardianNetRequiredBytes': actual['guardianNetGeneralRequiredBytes'],
                            'guardianAvailableBytes': owner['remaining']['guardian'],
                            'guardianMarginBytes': actual['guardianNetMarginBytes'],
                            'childOutputPeakBytes': actual['knownConcurrentStartupClaimsBytes']['child_output'],
                            'childOutputAvailableBytes': owner['remaining']['child_output'],
                            'capacityAdmittedNotActorAuthority': True}
            assert not (REPO / 'evidence/betarc01' / declared[role]['slot']).exists()
        assert not (REPO / config()['profileHome']).exists()
        measured = []
        raw_source_sha = hashlib.sha256(source['aeris_runtime/sdk_raw_console.py']).hexdigest()
        for path in sorted((REPO / 'planning/native-console03-qa').glob('fault-*.json')):
            doc = json.loads(path.read_text())
            worker = doc.get('worker', {})
            facts = worker.get('metadataFacts')
            if doc.get('status') == 'PASS_ACTUAL_ENROLLED_SMOKE' and isinstance(facts, dict):
                measured.append({'path': str(path.relative_to(REPO)), 'facts': facts,
                                 'measuredSourceSHA256': worker.get('sourceSHA256'),
                                 'matchesCurrentSDKRawSource': worker.get('sourceSHA256') == raw_source_sha,
                                 'scope': doc.get('scope')})
        report = {'status': 'PASS_SEALED_ARTIFACT_AND_SIX_ROLE_SOURCE_BUDGET_NO_ACTOR_AUTHORITY',
                  'candidateSHA256': PIN, 'baseBytes': base_bytes, 'retainedBytes': retained_bytes,
                  'retainedNative02ExactlyOnceBytes': native02[0]['artifactBytes'],
                  'currentOwnBytes': own, 'ownWholeMilestoneBoundBytes': 65536,
                  'ownFiles': files, 'nativeAliasAdditionalBytes': 0, 'nativeAliasDirectoryBytes': directory_bytes,
                  'conservativeInheritedSurchargeBytes': surcharge, 'reserveBytes': reserve,
                  'totalBytes': total, 'capBytes': cap, 'guardedMarginBytes': cap-total,
                  'rawAllocationFromActualSelectedSource': raw, 'sixRoleMetadataModelsFromActualSelectedSource': models,
                  'ledgerEnvelopeFromActualSelectedSource': {
                      'perVersionLogicalAndPhysicalHardCapBytes': LEDGER // 2,
                      'activeOriginalAndOnePendingHardBoundBytes': LEDGER,
                      'wholeSixRoleFinalVersionsPlusOnePendingFutureBytes': ledger_future['ledgerVersionBytes'],
                      'futureSourceProof': ledger_future,
                      'saveFunctionSHA256': hashlib.sha256(saver.encode()).hexdigest(),
                      'pendingPeakDirectlyMeasured': False,
                      'evidenceScope': 'Unchanged hard source envelope, funded by original ledger future allocation; not inferred from observed small ledgers or charged to the 8 KiB SDK reference lease'},
                  'separateMeasuredMockMetadataSamples': measured,
                  'measuredMockEvidenceLimit': 'Mock MetadataBudget with synthetic OS children, not Android SDK or SITL; sample source hashes are disclosed and no source-version equivalence is assumed; pending two-version peak is not directly measured',
                  'retainedFailedLeases': 45, 'retainedFailedLeaseBytes': 6563842, 'failedLeaseRefundBytes': 0,
                  'capsRaised': False, 'actorsStarted': False, 'actorAdmission': False,
                  'evidenceScope': 'Cold source/arithmetic/actual artifact physical proof, not Android/SITL timing or flight acceptance'}
        path = AREA / 'final-sealed-budget.json'
        with path.open('w') as output:
            output.write(json.dumps(report, sort_keys=True, indent=2) + '\n')
            output.flush()
            os.fsync(output.fileno())
        print(json.dumps({k: report[k] for k in ('status', 'currentOwnBytes', 'totalBytes', 'guardedMarginBytes', 'reserveBytes', 'actorAdmission')}))


if __name__ == '__main__':
    main()
