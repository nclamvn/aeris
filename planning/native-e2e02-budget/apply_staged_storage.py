"""One prefunded QA-receipt storage transaction; dry-run unless --apply.

Run with PYTHONDONTWRITEBYTECODE=1 python3 -B. Never starts an actor.
"""
import argparse
from contextlib import ExitStack
import importlib.util
import json
from pathlib import Path
import sys

AREA = Path(__file__).resolve().parent
REPO = AREA.parents[1]
sys.path.insert(0, str(REPO / 'planning/native-e2e01r4'))
from sealed_selection import BASE_PATH, selection


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--apply', action='store_true')
    parser.add_argument('--plan', default='staged-plan-r1.json')
    args = parser.parse_args()
    storage = module('storage06', REPO / 'planning/artifact-storage06/storage.py')
    baseline = module('protected_baseline', REPO / 'planning/beta-sim-integrated02/baseline.py')
    plan = json.loads((AREA / args.plan).read_text())
    stage = Path(plan.get('stagePath', AREA / 'qa-gate-stage'))
    assert stage.parent == AREA and stage.name in ('qa-gate-stage', 'qa-gate-stage-r1')
    row = json.loads((stage / 'transaction.json').read_text())
    assert row == plan['transaction'] and row['state'] == 'PREPARED'
    target = Path(row['target'])
    with selection(), ExitStack() as stack:
        # Same sealed R4 runtime namespace and exact reader used during staging.
        from aeris_runtime.artifact_storage import charged_bytes
        from aeris_runtime.candidate import artifact_roots, load, read_manifest
        from aeris_runtime.failed_owner import fence_contract
        from aeris_runtime.fence_component import SupervisorFence
        from aeris_runtime.launch_namespace import retained_campaigns
        from launcher import current_artifact_union, current_base

        contract = fence_contract()
        fence = SupervisorFence.acquire(*(x['path'] for x in contract['locks']), expected=contract['locks'])
        stack.callback(fence.close)

        def target_reader():
            try:
                return {'status': 'PASS', 'result': load(target.parent, target.parent.name)}
            except ValueError as error:
                return {'status': 'PREEXISTING_NOT_QUALIFIED', 'error': str(error)}

        protected, missing, changed = baseline.audit()
        assert not missing and not changed
        original_base = current_base(BASE_PATH)
        original_manifest = read_manifest(target.parent)
        original_reader = target_reader()
        assert original_reader == plan['candidateValidationBefore']
        fixed = sum(x['artifactBytes'] for x in retained_campaigns()) + plan['reserveBytes'] + plan['ownBytes']
        before_union = current_artifact_union(BASE_PATH.parent)
        before = before_union + fixed
        assert before == plan['actualBeforeBytes'] == plan['artifactCapBytes']
        assert charged_bytes(stage / 'compressed', (stage / 'compressed').lstat()) == row['newChargedBytes']
        staged_info = (stage / 'compressed').lstat()
        staged_key = (staged_info.st_dev, staged_info.st_ino)
        original_key = (row['dev'], row['inode'])
        for alias in map(Path, row['aliases']):
            storage.matches(alias, row, original=True)
        assert plan['afterCommitAndSuccessorBoundBytes'] <= plan['artifactCapBytes']
        trace = []

        def checkpoint(phase):
            total = current_artifact_union(BASE_PATH.parent) + fixed
            # During replacement of two aliases the original inode and new inode
            # coexist. That temporary copy is charged to the already approved
            # storage staging guard, never treated as permanent-cap headroom.
            alias_keys = {(p.lstat().st_dev, p.lstat().st_ino) for p in map(Path, row['aliases'])}
            assert alias_keys <= {original_key, staged_key}
            expected_union = before
            if original_key not in alias_keys:
                expected_union -= row['chargedBytes']
            if staged_key in alias_keys:
                expected_union += row['newChargedBytes']
            assert total == expected_union
            root_keys = set()
            for root in artifact_roots(BASE_PATH.parent):
                for path in root.rglob('*'):
                    info = path.lstat()
                    root_keys.add((info.st_dev, info.st_ino))
            stage_payload = {}
            for name in ('original', 'compressed'):
                path = stage / name
                if path.exists():
                    info = path.lstat()
                    key = (info.st_dev, info.st_ino)
                    assert key in (original_key, staged_key)
                    stage_payload[key] = charged_bytes(path, info)
            extra_staging = sum(cost for key, cost in stage_payload.items() if key not in root_keys)
            combined = total + extra_staging
            staging_cap = 2 * 2**20
            assert row['stagingPeakBytes'] <= staging_cap
            assert sum(stage_payload.values()) <= row['stagingPeakBytes']
            assert combined <= before + row['newChargedBytes']
            assert max(0, combined - before) <= staging_cap
            projected_permanent = before - row['chargedBytes'] + row['newChargedBytes']
            assert projected_permanent + plan['successorOwnBoundBytes'] <= plan['artifactCapBytes']
            trace.append({'phase': phase, 'actualArtifactBytes': total,
                          'extraUniqueStagingBytes': extra_staging,
                          'combinedArtifactAndStagingBytes': combined,
                          'transientBytesAboveOriginalArtifactCut': max(0, combined - before),
                          'stagingCapBytes': staging_cap,
                          'projectedPermanentArtifactBytes': projected_permanent,
                          'persistentCapBytes': plan['artifactCapBytes']})
            if phase == 'VERIFIED':
                _, missing, changed = baseline.audit()
                assert not missing and not changed
                assert read_manifest(target.parent) == original_manifest
                assert target_reader() == original_reader
                assert current_base(BASE_PATH) == original_base

        if not args.apply:
            print(json.dumps({'status': 'DRY_RUN_PREFLIGHT_PASS', 'actualBeforeBytes': before,
                              'savedBytesIfCommitted': plan['savedBytesIfCommitted'],
                              'successorOwnBoundBytes': plan['successorOwnBoundBytes'],
                              'reserveBytes': plan['reserveBytes'], 'actorAuthority': False}))
            return
        try:
            committed = storage.apply(stage, charged_bytes, checkpoint)
        except BaseException:
            storage.recover(stage)
            raise
        after = current_artifact_union(BASE_PATH.parent) + fixed
        assert before - after == plan['savedBytesIfCommitted']
        assert after + plan['successorOwnBoundBytes'] <= plan['artifactCapBytes']
        assert not (stage / 'original').exists() and not (stage / 'compressed').exists()
        report = {'status': 'COMMITTED_EXACT_LOGICAL_BYTES', 'transaction': committed,
                  'actualBeforeBytes': before, 'actualAfterBytes': after, 'checkpoints': trace,
                  'protectedFilesChecked': len(protected), 'targetReaderAfter': target_reader(),
                  'historicalFailureUnchanged': target_reader() == original_reader,
                  'baseReaderUnchanged': current_base(BASE_PATH) == original_base,
                  'reserveBytes': plan['reserveBytes'], 'actorAuthority': False}
        storage.write(AREA / 'committed-storage.json', report)
        print(json.dumps({k: report[k] for k in ('status', 'actualBeforeBytes', 'actualAfterBytes',
                                                'historicalFailureUnchanged', 'baseReaderUnchanged')}))


if __name__ == '__main__':
    main()
