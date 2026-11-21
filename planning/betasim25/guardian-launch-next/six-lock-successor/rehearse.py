"""Verify and exercise the successor from a sealed bundle, without dispatch."""

import argparse
from contextlib import ExitStack
import fcntl
import importlib
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
PRIOR = HERE.parent / 'capacity-revision'
MAX_PACKAGE = 52 * 1024
FENCE = 'source/aeris_runtime/fence_component.py'
NODE = 'source/node/node-fence.mjs'
DELTA = 'successor-source.delta.zlib'
REVISION = 'source-revision.json'
PREVIEW = 'admission-projection.json'
LIMITS = {FENCE: 32768, NODE: 32768, DELTA: 16384, REVISION: 8192, PREVIEW: 8192}
sys.path.insert(0, str(PRIOR))

from verify_capacity import load_inputs, load_overlay, retained_owner
from capsule import encode_json, require, sha, unpack


def package(base, revision):
    payload = {name: ((HERE if name.startswith('source/') else PRIOR) / name).read_bytes()
               for name in LIMITS}
    manifest = {'format': 'aeris-successor-preflight-package', 'version': 1,
                'baseCandidateSHA256': base.name, 'guardPlanSHA256': revision['baseGuardPlanSHA256'],
                'members': {name: sha(raw) for name, raw in payload.items()}}
    stream = BytesIO()
    with ZipFile(stream, 'w', allowZip64=False) as archive:
        for name, raw in sorted({**payload, 'manifest.json': encode_json(manifest)}.items()):
            info = ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            archive.writestr(info, raw, compress_type=ZIP_DEFLATED, compresslevel=9)
    return stream.getvalue()


def read_package(blob, expected_sha, base, revision):
    require(0 < len(blob) <= MAX_PACKAGE and sha(blob) == expected_sha, 'PREFLIGHT_PACKAGE_SHA_OR_SIZE')
    with ZipFile(BytesIO(blob), 'r') as archive:
        bounds = {**LIMITS, 'manifest.json': 4096}
        items = archive.infolist()
        require(len(items) == len(bounds) and {entry.filename for entry in items} == set(bounds)
                and all(0 < entry.file_size <= bounds[entry.filename] and entry.compress_type == ZIP_DEFLATED
                        and not entry.flag_bits & 1 for entry in items), 'PREFLIGHT_PACKAGE_MEMBER_SET')
        payload = {entry.filename: archive.read(entry) for entry in items}
    manifest = json.loads(payload.pop('manifest.json'))
    require(manifest == {'format': 'aeris-successor-preflight-package', 'version': 1,
                         'baseCandidateSHA256': base.name, 'guardPlanSHA256': revision['baseGuardPlanSHA256'],
                         'members': {name: sha(raw) for name, raw in payload.items()}}, 'PREFLIGHT_PACKAGE_PINS')
    require(sha(payload[REVISION]) == sha((PRIOR / REVISION).read_bytes()), 'PREFLIGHT_EXACT_REVISION')
    modules = unpack(payload[DELTA], base / 'source', payload[REVISION])
    modules['aeris_runtime/fence_component.py'] = payload[FENCE]
    return payload, modules


def original_paths():
    from aeris_runtime.handoff_registry import _asset

    asset, _ = _asset()
    last = (ROOT / 'evidence/betarc01/m4901/metadata-budget/metadata-ledger.lock',
            ROOT / 'evidence/betarc01/release-runtime-betasim25-repair02/lock')
    return [Path(row['path']) for row in asset['locks']] + list(last)


def check_original_lock_identities(paths, observe):
    from aeris_runtime.handoff_registry import _asset

    asset, _ = _asset()
    rows = [observe(path) for path in paths]
    require(len(rows) == 6 and len({(row['dev'], row['ino']) for row in rows}) == 6
            and rows[:4] == asset['locks'], 'M4901_ORIGINAL_LOCK_IDENTITIES')
    return rows


PYTHON_CHILD = """
import sys
sys.path[:0] = sys.argv[1:]
from aeris_runtime.fence_component import InheritedFence, FenceError
fence = InheritedFence.from_environment()
assert len(fence.descriptor['lockFDs']) == 6
fence.check_ingress()
print('READY', flush=True)
assert sys.stdin.readline() == 'EOF\\n'
try:
    fence.check_ingress()
except FenceError as error:
    assert str(error) == 'FENCE_SUPERVISOR_EOF'
else:
    raise AssertionError('Fence allowed ingress after EOF')
fence.check_drain()
fence.close()
print('REVOKED_DRAIN_HELD', flush=True)
"""

NODE_CHILD = """
import {pathToFileURL} from 'node:url';
const {inheritedNodeFenceFromEnvironment} = await import(pathToFileURL(process.argv[1]));
const fence = inheritedNodeFenceFromEnvironment();
fence.checkIngress();
console.log('READY');
for await (const chunk of process.stdin) {
  if (chunk.toString() !== 'EOF\\n') throw Error('INVALID_TRIGGER');
}
try { fence.checkIngress(); throw Error('INGRESS_ALLOWED_AFTER_EOF'); }
catch (error) { if (error.message !== 'NODE_FENCE_SUPERVISOR_EOF') throw error; }
fence.checkDrain();
fence.close();
console.log('REVOKED_DRAIN_HELD');
"""


def await_ready(child):
    import selectors
    with selectors.DefaultSelector() as selector:
        selector.register(child.stdout, selectors.EVENT_READ)
        require(bool(selector.select(timeout=10)), 'FIXTURE_CHILD_READY_TIMEOUT')
    require(child.stdout.readline() == b'READY\n', 'FIXTURE_CHILD_READY')


def exercise_fence(paths, fence_module, node, base, work):
    rows = [fence_module.observe_lock(path) for path in paths]
    with ExitStack() as stack:
        fence = fence_module.SupervisorFence.acquire(*paths, expected=rows)
        stack.callback(fence.close)
        kwargs = fence.spawn_kwargs()
        require(len(kwargs['pass_fds']) == 7, 'FIXTURE_INHERITS_SIX_LOCKS_AND_ONE_PIPE')
        # The Python fixture imports the extracted fence via a namespace overlay.
        py = "import aeris_runtime; aeris_runtime.__path__.insert(0, sys.argv[1] + '/aeris_runtime');"
        python_child = PYTHON_CHILD.replace('from aeris_runtime.fence_component', py + '\nfrom aeris_runtime.fence_component')
        commands = [
            [sys.executable, '-I', '-S', '-B', '-c', python_child, str(work / 'source'), str(base / 'source')],
            ['node', '--input-type=module', '-e', NODE_CHILD, str(node)],
        ]
        children = []
        for command in commands:
            child = stack.enter_context(subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                                          stderr=subprocess.PIPE, **kwargs))
            def stop(process=child):
                if process.poll() is None:
                    process.kill()
                    process.wait(timeout=5)
            stack.callback(stop)
            children.append(child)
            await_ready(child)
        for path in paths:
            with path.open('r+b') as other:
                try:
                    fcntl.flock(other, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    continue
                raise AssertionError('FIXTURE_LOCK_NOT_HELD: ' + str(path))
        fence.close_signal()
        for child in children:
            out, err = child.communicate(input=b'EOF\n', timeout=10)
            require((child.returncode, out, err) == (0, b'REVOKED_DRAIN_HELD\n', b''), 'FIXTURE_CHILD_EOF_DRAIN')
    return {'singleSupervisor': True, 'kernelFixtureLocks': 6, 'pythonNodeInherited': True,
            'ingressRevokedAfterEOF': True, 'actorAuthorityGranted': False}


def measured_source_minimum(paths, scratch):
    """Measure eligible compressed objects; retain ordinary charge as fallback."""
    from aeris_runtime.artifact_storage import charged_bytes, is_compressed, MINIMUM_FREE
    import shutil

    require(shutil.disk_usage(scratch).free >= MINIMUM_FREE + 2**20, 'PACKAGE_PROBE_DISK_FLOOR')
    rows = {}
    for original in paths:
        normal = original.stat().st_blocks * 512
        compressed_charge = None
        if sys.platform == 'darwin' and 16384 <= original.stat().st_size <= 128 * 1024:
            target = scratch / (original.name + '.compression-probe')
            subprocess.run(['/usr/bin/ditto', '--hfsCompression', '--noclone', '--noextattr', '--noqtn',
                            str(original), str(target)], check=True, capture_output=True, timeout=5)
            try:
                target.chmod(0o444)
                require(sha(target.read_bytes()) == sha(original.read_bytes()), 'PACKAGE_PROBE_LOGICAL_SHA')
                st = target.lstat()
                if is_compressed(st):
                    compressed_charge = charged_bytes(target, st)
            finally:
                target.unlink()
        rows[original.name] = {'ordinaryBytes': normal, 'compressedBytes': compressed_charge,
                               'chosenBytes': min(normal, compressed_charge) if compressed_charge is not None else normal}
    return rows


def assess(blob, digest, base, revision):
    from aeris_runtime import candidate, handoff_registry, metadata_budget, startup_budget
    from aeris_runtime.fence_component import observe_lock
    from aeris_runtime.artifact_storage import aligned

    payload, modules = read_package(blob, digest, base, revision)
    paths = original_paths()
    original_rows = check_original_lock_identities(paths, observe_lock)
    ledger, escrow, pids = retained_owner(base, lambda _: 'ABSENT')
    quarantine = {**ledger['handoffLineage']['quarantine'], **ledger['inFlight']}
    original_artifacts = candidate.allocated_artifact_union(base.parent)
    reserve = candidate.r2_artifact_policy()['minimumRemainingReserveBytes']
    r2_entry = importlib.import_module('planning.betasimrc02.runtime-betasim25-repair02.entry')
    original_gate = r2_entry.admission__whole_release('fresh-install')
    with tempfile.TemporaryDirectory(prefix='codex-tmp-successor-preflight-', dir=HERE) as temp:
        work = Path(temp)
        files = {**{'source/' + k: v for k, v in modules.items()}, NODE: payload[NODE]}
        for name, raw in files.items():
            target = work / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
            require(sha(target.read_bytes()) == sha(raw), 'PREFLIGHT_STAGED_SOURCE_SHA')
        load_overlay(work / 'source', ('campaign', 'resource_model', 'storage_profile', 'fence_component'))
        from aeris_runtime import fence_component

        fixtures = [work / ('fixture-lock-' + str(i)) for i in range(6)]
        for path in fixtures:
            path.touch(mode=0o600)
        handoff = exercise_fence(fixtures, fence_component, work / NODE, base, work)
        remaining = dict(ledger['remaining'])
        remaining['campaign'] -= handoff_registry.REGISTRY_CHARGE
        costs = startup_budget.assess('fresh-install', remaining=remaining, normal_holds=ledger['normalReserve'],
                                     cleanup_holds=ledger['normalCleanupReserve'])
        staging_bytes = candidate.allocated_unique(work)
        compression = measured_source_minimum([work / name for name in files], work)
    require(check_original_lock_identities(paths, observe_lock) == original_rows
            and retained_owner(base, lambda _: 'ABSENT')[1] == escrow
            and candidate.allocated_artifact_union(base.parent) == original_artifacts, 'PREFLIGHT_ORIGINAL_DRIFT')
    from aeris_runtime.storage_profile import CONSOLE_WINDOW, KIB
    protected = ledger['normalReserve']['guardian'] + ledger['normalCleanupReserve']['guardian']
    obligation = costs['guardianObligation']
    # This is a subset of the unchanged admission equation, not a new capacity credit.
    normal_console = obligation['normalRemainingAllocatedBytes'] + CONSOLE_WINDOW
    return {
        'status': 'REFUSED',
        'packageSHA256': digest, 'packageBytes': len(blob), 'packageAlignedBytes': aligned(len(blob)),
        'artifactAvailableBytes': candidate.CAP - reserve - original_artifacts,
        'packageProbeStagingBytes': staging_bytes, 'runtimePublication': 'UNQUALIFIED',
        'measuredSourceObjects': compression,
        'measuredSourceObjectsBytes': sum(row['chosenBytes'] for row in compression.values()),
        'guardian': {'requiredGeneralBytes': costs['guardianNetGeneralRequiredBytes'],
                     'availableGeneralBytes': remaining['guardian'],
                     'deficitBytes': -costs['guardianNetMarginBytes'],
                     'normalRoleBudgetBytes': obligation['normalRemainingAllocatedBytes'],
                     'activePeakBytes': obligation['activePeakBytes'],
                     'consoleLeaseBytes': CONSOLE_WINDOW,
                     'normalPlusConsoleSubsetGapWithProtectedCreditBytes':
                         max(0, normal_console - protected - remaining['guardian']),
                     'preservedCaptureLimitBytes': 500 * KIB,
                     'ownerCapBytes': metadata_budget.OWNERS['guardian']},
        'campaignRequiredBeforeRegistryBytes': costs['campaignRemainingRequiredBytes'],
        'campaignAvailableAfterRegistryBytes': remaining['campaign'],
        'r2ReadOnlyAdmission': {key: original_gate[key] for key in (
            'metadataSourceInventoryAdmitted', 'metadataInventoryFailure', 'diskWholeAdmitted',
            'actualFreeBytes', 'requiredWholeFreeBytes')},
        'handoff': {**handoff, 'sourceEscrowSHA256': escrow, 'originalLockPathsCheckedReadOnly': 6,
                    'producerObservation': 'MOCK_ABSENT', 'mockedPIDs': sorted(pids),
                    'quarantinedBytes': sum(sum(row.values()) for row in quarantine.values()),
                    'quarantinedLeases': len(quarantine), 'refundBytes': 0},
        'blockers': [*costs['blockers'], 'SUCCESSOR_LIVE_HANDOFF_NOT_QUALIFIED',
                     'SUCCESSOR_RUNTIME_LAYOUT_NOT_ADMITTED'],
        'androidSITLStarted': False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('package', type=Path)
    parser.add_argument('--sha256', required=True)
    args = parser.parse_args()
    _, revision, base, _ = load_inputs()
    with args.package.open('rb') as handle:
        blob = handle.read(MAX_PACKAGE + 1)
    result = assess(blob, args.sha256, base, revision)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 2  # Evidence generation succeeded; operational admission was refused.


if __name__ == '__main__':
    raise SystemExit(main())
