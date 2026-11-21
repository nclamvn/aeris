"""Root-operated finite batch, dry-run by default; never creates actor authority.

Each storage06 transaction commits exact logical aliases atomically. If a later
transaction fails, the earlier valid storage commit stays recorded; the failed
transaction rolls back. No successor publication is permitted by this script.
"""
import argparse
from contextlib import ExitStack
import importlib.util
import json
from pathlib import Path
import sys

AREA = Path(__file__).resolve().parent
REPO = AREA.parents[1]
sys.path.insert(0, str(REPO / 'planning/native-e2e02'))
from sealed_selection import BASE_PATH, selection


def imported(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    storage = imported('storage06', REPO / 'planning/artifact-storage06/storage.py')
    baseline = imported('protected_baseline', REPO / 'planning/beta-sim-integrated02/baseline.py')
    plan = json.loads((AREA / 'finite-storage-plan.json').read_text())
    stages = [AREA / 'qa-gate-stage', AREA / 'qa-gate-stage-2']
    rows = [json.loads((p / 'transaction.json').read_text()) for p in stages]
    assert rows == plan['transactions'] and all(r['state'] == 'PREPARED' for r in rows)
    with selection() as (base, source), ExitStack() as stack:
        from aeris_runtime.artifact_storage import charged_bytes
        from aeris_runtime.candidate import artifact_roots, load, read_manifest
        from aeris_runtime.failed_owner import fence_contract
        from aeris_runtime.fence_component import SupervisorFence
        from aeris_runtime.launch_namespace import retained_campaigns
        from launcher import current_artifact_union, current_base
        contract = fence_contract()
        fence = SupervisorFence.acquire(*(r['path'] for r in contract['locks']), expected=contract['locks'])
        stack.callback(fence.close)
        targets = [Path(r['target']) for r in rows]

        def reader(target):
            try:
                return {'status': 'PASS', 'result': load(target.parent, target.parent.name)}
            except ValueError as error:
                return {'status': 'PREEXISTING_NOT_QUALIFIED', 'error': str(error)}

        protected, missing, changed = baseline.audit()
        assert not missing and not changed and len(protected) == 13583
        original_base = current_base(BASE_PATH)
        manifests = [read_manifest(t.parent) for t in targets]
        outcomes = [reader(t) for t in targets]
        fixed = sum(r['artifactBytes'] for r in retained_campaigns()) + 28672 + 4096 + plan['reserveBytes']
        before_union = current_artifact_union(BASE_PATH.parent)
        before = before_union + fixed
        assert before == plan['currentGuardedArtifactBytes'] == 42352640
        assert before - plan['allForksMeasuredSavingBytes'] + plan['successorWholeOwnBoundBytes'] <= plan['artifactCapBytes']
        original_keys = [(r['dev'], r['inode']) for r in rows]
        new_keys = []
        for stage, row in zip(stages, rows):
            for alias in map(Path, row['aliases']):
                storage.matches(alias, row, original=True)
                assert alias.lstat().st_nlink == len(row['aliases']) == 2
            value = (stage / 'compressed').lstat()
            assert charged_bytes(stage / 'compressed', value) == row['newChargedBytes']
            storage.matches(stage / 'compressed', row)
            new_keys.append((value.st_dev, value.st_ino))
        assert len(set(original_keys + new_keys)) == 4
        trace = []

        def checkpoint(transaction, phase):
            total = current_artifact_union(BASE_PATH.parent) + fixed
            expected = before
            for row, old_key, new_key in zip(rows, original_keys, new_keys):
                keys = {(p.lstat().st_dev, p.lstat().st_ino) for p in map(Path, row['aliases'])}
                assert keys <= {old_key, new_key}
                if old_key not in keys:
                    expected -= row['chargedBytes']
                if new_key in keys:
                    expected += row['newChargedBytes']
            assert total == expected
            root_keys = set()
            for root in artifact_roots(BASE_PATH.parent):
                for path in root.rglob('*'):
                    value = path.lstat()
                    root_keys.add((value.st_dev, value.st_ino))
            staged_inodes = {}
            for stage in stages:
                for name in ('original', 'compressed'):
                    path = stage / name
                    if path.exists():
                        value = path.lstat()
                        key = (value.st_dev, value.st_ino)
                        assert key in original_keys + new_keys
                        staged_inodes[key] = charged_bytes(path, value)
            extra = sum(cost for key, cost in staged_inodes.items() if key not in root_keys)
            combined = total + extra
            assert sum(staged_inodes.values()) <= plan['combinedStagingPeakBytes'] <= plan['stagingGuardBytes']
            assert combined <= before + sum(r['newChargedBytes'] for r in rows)
            assert max(0, combined - before) <= plan['stagingGuardBytes']
            trace.append({'transaction': transaction, 'phase': phase, 'artifactUnionPlusFixedBytes': total,
                          'extraUniqueStagedPayloadBytes': extra, 'combinedArtifactAndStagedPayloadBytes': combined,
                          'transientBytesAboveOriginalCut': max(0, combined-before),
                          'stagingGuardBytes': plan['stagingGuardBytes']})
            if phase == 'VERIFIED':
                _, missing, changed = baseline.audit()
                assert not missing and not changed
                assert current_base(BASE_PATH) == original_base
                assert [read_manifest(t.parent) for t in targets] == manifests
                assert [reader(t) for t in targets] == outcomes

        checkpoint(0, 'BEFORE_ALL')
        preflight = {'status': 'BATCH_DRY_RUN_PASS', 'beforeBytes': before,
                     'allForkSavingsBytes': plan['allForksMeasuredSavingBytes'],
                     'wholeSuccessorBoundBytes': plan['successorWholeOwnBoundBytes'],
                     'afterSuccessorBoundBytes': plan['afterBothCommitAndWholeSuccessorBoundBytes'],
                     'reserveBytes': plan['reserveBytes'], 'targetReaderBefore': outcomes,
                     'protectedFilesChecked': len(protected), 'trace': trace, 'actorsStarted': False}
        storage.write(AREA / 'batch-preflight.json', preflight)
        if not args.apply:
            print(json.dumps({k: preflight[k] for k in ('status', 'beforeBytes', 'allForkSavingsBytes', 'afterSuccessorBoundBytes')}))
            return
        committed = []
        active_stage = None
        try:
            for i, stage in enumerate(stages):
                active_stage = stage
                committed.append(storage.apply(stage, charged_bytes, lambda phase, n=i+1: checkpoint(n, phase)))
                checkpoint(i+1, 'COMMITTED_CLEANED')
        except BaseException as error:
            assert active_stage is not None
            recovery = storage.recover(active_stage)
            report = {'status': 'BATCH_STOPPED_NO_SUCCESSOR_AUTHORITY', 'committedTransactionCount': len(committed),
                      'error': type(error).__name__ + ':' + str(error), 'trace': trace,
                      'activeStageRecoveryOutcome': recovery,
                      'remainingStagesPreserved': True, 'actorsStarted': False}
            storage.write(AREA / 'batch-failure.json', report)
            raise
        after = current_artifact_union(BASE_PATH.parent) + fixed
        assert after == plan['afterBothCommitBeforeSuccessorBytes']
        assert after + plan['successorWholeOwnBoundBytes'] == plan['afterBothCommitAndWholeSuccessorBoundBytes'] <= plan['artifactCapBytes']
        for row in rows:
            for alias in map(Path, row['aliases']):
                storage.matches(alias, row)
                assert alias.lstat().st_nlink == 2
        assert all(not (s/name).exists() for s in stages for name in ('original', 'compressed'))
        _, missing, changed = baseline.audit()
        assert not missing and not changed
        report = {'status': 'TWO_STORAGE_TRANSACTIONS_COMMITTED_EXACT_BYTES_NO_ACTOR_AUTHORITY',
                  'beforeBytes': before, 'afterBytes': after, 'savedBytes': before-after,
                  'futureWholeSuccessorBoundBytes': plan['successorWholeOwnBoundBytes'],
                  'afterSuccessorBoundBytes': after+plan['successorWholeOwnBoundBytes'],
                  'guardedMarginAfterSuccessorBoundBytes': plan['artifactCapBytes']-after-plan['successorWholeOwnBoundBytes'],
                  'reserveBytes': plan['reserveBytes'], 'transactions': committed, 'trace': trace,
                  'protectedFilesChecked': len(protected), 'missing': 0, 'changed': 0,
                  'targetReaderBefore': outcomes, 'targetReaderAfter': [reader(t) for t in targets],
                  'baseReaderUnchanged': current_base(BASE_PATH) == original_base,
                  'actorsStarted': False, 'capsRaised': False}
        storage.write(AREA / 'batch-committed.json', report)
        print(json.dumps({k: report[k] for k in ('status', 'savedBytes', 'afterBytes', 'afterSuccessorBoundBytes')}))


if __name__ == '__main__':
    main()
