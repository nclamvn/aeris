"""Read-only artifact proof for the sealed successor; grants no actor admission."""
from contextlib import ExitStack
import hashlib
import json
import os
from pathlib import Path
import stat
import sys

AREA = Path(__file__).resolve().parent
REPO = AREA.parents[1]
SUCCESSOR = REPO / 'planning/native-e2e02'
sys.path.insert(0, str(SUCCESSOR))
from sealed_selection import BASE_PATH, HERE, PIN, selection


def main():
    release = json.loads((SUCCESSOR / 'release-lock.json').read_text())
    assert release['status'] == 'SEALED_NOT_ADMITTED_NO_ACTOR_AUTHORITY'
    assert not any(release[k] for k in ('admitted', 'authorityGranted', 'C0Created',
                                      'slotsCreated', 'AVDCreated', 'actorsStarted', 'capsRaised'))
    storage = json.loads((AREA / 'committed-storage.json').read_text())
    assert storage['status'] == 'COMMITTED_EXACT_LOGICAL_BYTES'
    with selection() as (base, source), ExitStack() as stack:
        from aeris_runtime.artifact_storage import charged_bytes
        from aeris_runtime.failed_owner import fence_contract
        from aeris_runtime.fence_component import SupervisorFence
        from aeris_runtime.launch_namespace import retained_campaigns
        from launcher import current_artifact_union, current_base
        contract = fence_contract()
        fence = SupervisorFence.acquire(*(r['path'] for r in contract['locks']), expected=contract['locks'])
        stack.callback(fence.close)
        assert current_base(BASE_PATH) == base
        assert hashlib.sha256((HERE / 'polygon-capsule.zip').read_bytes()).hexdigest() == PIN == release['candidateSHA256']
        retained = retained_campaigns()
        r4 = [r for r in retained if r['name'] == 'native-e2e01r4']
        assert len(r4) == 1 and r4[0]['artifactBytes'] == 20480
        assert retained == release['artifact']['retained']
        assert all(r['failedOwnerRefundBytes'] == 0 for r in retained)
        seen = set()
        files = []
        own = 0
        for name in ('polygon-capsule.zip', 'launcher.py', 'polygon_capsule.py', 'emulator-spec.json'):
            path = HERE / name
            value = path.lstat()
            assert stat.S_ISREG(value.st_mode) and not value.st_mode & 0o222
            if name == 'emulator-spec.json':
                assert value.st_nlink == 1
            key = (value.st_dev, value.st_ino)
            allocation = charged_bytes(path, value)
            charged = 0 if key in seen else allocation
            seen.add(key)
            own += charged
            files.append({'path': str(path.relative_to(REPO)), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
                          'logicalBytes': value.st_size, 'allForksChargedBytes': allocation,
                          'countedBytes': charged, 'inode': value.st_ino, 'nlink': value.st_nlink})
        original = (BASE_PATH / 'native.apk').lstat()
        alias = HERE / PIN / 'native.apk'
        value = alias.lstat()
        assert (value.st_dev, value.st_ino) == (original.st_dev, original.st_ino)
        assert hashlib.sha256(alias.read_bytes()).hexdigest() == base['native']['APK_SHA256']
        assert {p.name for p in alias.parent.iterdir()} == {'native.apk'}
        alias_directory_charge = alias.parent.lstat().st_blocks * 512
        own += alias_directory_charge
        base_bytes = current_artifact_union(BASE_PATH.parent)
        retained_bytes = sum(r['artifactBytes'] for r in retained)
        reserve = 5 * 2**20
        inherited_surcharge = 4096  # Inherited conservative guard literal, not an attributed physical file.
        cap = 42356736
        physical_plus_reserve = base_bytes + retained_bytes + own + reserve
        total = physical_plus_reserve + inherited_surcharge
        assert own == 28672 == release['artifact']['currentOwnBytes']
        assert base_bytes == 35840000 == release['artifact']['baseBytes']
        assert total == 42352640 == release['artifact']['projectedBytes'] <= cap
        assert reserve == release['artifact']['reserveBytes']
        assert cap - total == 4096 == release['artifact']['marginBytes']
        for role, slot, duration in release['roles']:
            assert not (REPO / 'evidence/betarc01' / slot).exists()
        config = json.loads(source['aeris_runtime/assets/integrated-release.json'])
        assert not (REPO / config['profileHome']).exists()
        report = {'status': 'PASS_SEALED_ARTIFACT_BUDGET_NOT_ACTOR_ADMISSION', 'candidateSHA256': PIN,
                  'baseBytes': base_bytes, 'retainedBytes': retained_bytes, 'r4RetainedExactlyOnceBytes': r4[0]['artifactBytes'],
                  'ownBytes': own, 'conservativeInheritedArtifactSurchargeBytes': inherited_surcharge,
                  'actualAllForksPlusReserveBytes': physical_plus_reserve,
                  'actualAllForksMarginBytes': cap - physical_plus_reserve,
                  'reserveBytes': reserve, 'totalBytes': total, 'capBytes': cap, 'marginBytes': cap-total,
                  'ownFiles': files, 'nativeAliasAdditionalChargeBytes': 0,
                  'nativeAliasDirectoryBytes': alias_directory_charge,
                  'allForkChargeFunction': 'aeris_runtime.artifact_storage.charged_bytes',
                  'failedOwnerRefundBytes': 0, 'capsRaised': False, 'reserveConsumed': False,
                  'actorsStarted': False, 'actorAdmission': False,
                  'remainingRuntimeBlocker': 'SOURCE_SIMULTANEOUS_OWNER:child_output',
                  'childOutputRequiredBytes': release['childOutputRequiredBytes'],
                  'childOutputAvailableBytes': release['childOutputAvailableBytes'],
                  'childOutputDeficitBytes': release['childOutputDeficitBytes'],
                  'note': 'Physical accounting leaves 8 KiB; the inherited conservative 4 KiB surcharge is kept in full, so guarded margin is 4 KiB. The surcharge is not attributed to an invented file or ledger path.'}
        path = AREA / 'final-sealed-budget.json'
        with path.open('w') as output:
            output.write(json.dumps(report, sort_keys=True, indent=2) + '\n')
            output.flush()
            os.fsync(output.fileno())
        print(json.dumps({k: report[k] for k in ('status', 'totalBytes', 'capBytes', 'marginBytes',
                                                'reserveBytes', 'actorAdmission', 'childOutputDeficitBytes')}))


if __name__ == '__main__':
    main()
