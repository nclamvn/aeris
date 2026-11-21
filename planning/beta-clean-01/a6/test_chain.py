"""Verify six source-bound routes and a complete sequence of cold closures."""

import json
import os
import shutil
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from build import BASE_PATH, BUNDLE, REPO, initialize
from polygon_capsule import FIRST, load, sha, use_selected


def refuse(reason, call):
    try:
        call()
    except (KeyError, OSError, RuntimeError, ValueError) as error:
        if reason in str(error):
            return reason
        raise
    raise AssertionError('EXPECTED_REFUSAL:' + reason)


def argv_for(role, digest):
    from aeris_runtime.integrated_release import config, roles
    from aeris_runtime.release_plan_h13 import plan

    row = roles()[role]
    paths = {
        'forensic': 'planning/betasimrc02/runtime-betasim25-repair02/fresh.py',
        'sdk': 'planning/betaandroid02/runtime/sdk.py',
        'native': 'planning/betaandroid02/runtime/native.py',
        'maintenance': 'planning/betasimrc02/runtime/archive.py',
        'owner': 'planning/betasimrc02/g3live/owner.py',
    }
    driver = row['driver']
    argv = [str(REPO / paths[driver]), '--candidate', str(BUNDLE), '--candidate-sha', digest,
            '--spec', str(REPO / config()['profileSpec'])]
    if driver == 'sdk':
        argv += ['--role', role]
    if driver in ('native', 'maintenance', 'owner'):
        argv += ['--slot' if driver == 'native' else '--campaign-slot', row['slot'], '--run', row['run']]
    if driver == 'owner':
        argv += ['--seconds', str(row['seconds']), '--remaining-generations', str(row['remainingGenerations']),
                 '--scenario', str(REPO / plan()['sourceScenario'])]
    return argv


def review_guardians(fence, digest):
    argv = [sys.executable, '-I', '-S', '-B', str(HERE / 'launcher.py'), '--candidate',
            str(BUNDLE), '--sha256', digest, '--probe', '--guardian-role']
    values = []
    for role in FIRST:
        completed = subprocess.run([*argv, role], **fence.spawn_kwargs(os.environ),
                                   capture_output=True, timeout=20)
        assert completed.returncode == 0, completed.stderr.decode()
        receipt = json.loads(completed.stdout)
        assert receipt['parentPID'] == os.getpid() and receipt['locksHeld'] == 6
        assert receipt['candidateSHA256'] == digest and receipt['role'] == role
        assert receipt['actorStarted'] is False
        values.append(receipt)
    env = dict(os.environ)
    env.pop('AERIS_INHERITED_FENCE_V1', None)
    bad = subprocess.run([*argv, FIRST[0]], env=env, capture_output=True, timeout=20)
    assert bad.returncode and b'FENCE_ENVIRONMENT_BOUND' in bad.stderr
    full = [x for x in argv if x != '--probe']
    missing_ledger = subprocess.run([*full, FIRST[0]], **fence.spawn_kwargs(os.environ),
                                    capture_output=True, timeout=20)
    assert missing_ledger.returncode and b'HANDOFF_REGISTRY_REQUIRED_STOP' in missing_ledger.stderr, missing_ledger.stderr.decode()
    return values


def review_prefix(digest, source):
    from aeris_runtime.integrated_release import config, roles
    from aeris_runtime.metadata_budget import CLOSURE, CLOSING_OWNERS, OWNERS, encoded
    from aeris_runtime.metadata_campaign import Escrow
    from aeris_runtime.runtime_zip import verified_next

    # A real, already reaped PID and real filesystem commits in a mock namespace.
    old = subprocess.Popen([sys.executable, '-I', '-S', '-B', '-c', 'pass'])
    assert old.wait(timeout=10) == 0
    result = []
    with TemporaryDirectory(prefix='a6-chain-', dir=HERE) as scratch:
        work = Path(scratch)
        escrow = Escrow(work / 'escrow', digest, config(), mock=True)
        history = []
        for index, role in enumerate(FIRST):
            result.append(verified_next(escrow, role, digest, source))
            if index + 1 < len(FIRST):
                refuse('EXACT_NEXT_ROLE', lambda: verified_next(escrow, FIRST[index + 1], digest, source))
            slot = roles()[role]['slot']
            case = work / slot
            (case / 'metadata-budget').mkdir(parents=True)
            (case / 'reports').mkdir()
            (case / 'metadata-budget/metadata-ledger.lock').touch()
            ledger = {'closed': True, 'phase': 'CLOSED', 'failed': None, 'normalDrain': None,
                      'inFlight': {}, 'leaseActors': {}, 'normalReserve': {}, 'normalCleanupReserve': {},
                      'sourceIdentity': source, 'rootPID': old.pid, 'mockOnly': True,
                      'releaseEscrow': {'release': digest, 'slot': slot, 'root': str(escrow.root),
                                        'planSHA256': escrow.plan_sha}}
            ledger_raw = encoded(ledger)
            (case / 'metadata-budget/metadata-ledger.json').write_bytes(ledger_raw)
            terminal = encoded({'slot': slot, 'role': role, 'mockOnly': True})
            terminal_path = case / 'reports/owner-terminal.json'
            terminal_path.write_bytes(terminal)
            history.append({'slot': slot, 'terminalSHA256': sha(terminal), 'ledgerSHA256': sha(ledger_raw)})
            state = {'release': digest, 'planSHA256': escrow.plan_sha, 'mockOnly': True,
                     'sourceIdentity': source, 'remaining': dict(OWNERS), 'closureRemaining': CLOSURE,
                     'closingOwners': dict(CLOSING_OWNERS), 'completed': len(history),
                     'active': None, 'history': history, 'exportUsedBytes': 0}
            with escrow.locked():
                _, previous, n = escrow.read()
                escrow.save(state, previous, n)
            if index == 0:
                terminal_path.write_bytes(terminal + b' ')
                refuse('ESCROW_CLOSED_TERMINAL_SHA', lambda: verified_next(escrow, FIRST[1], digest, source))
                terminal_path.write_bytes(terminal)
        assert escrow.verify_closed_versions(escrow.read()[0]) == 6
        refuse('EXACT_NEXT_ROLE', lambda: verified_next(escrow, FIRST[-1], digest, source))
    return result


def node_boundary(digest):
    """Check the actual alias-selected Node preload without starting a companion."""
    node = shutil.which('node')
    assert node is not None
    source = REPO / 'planning/betasimrc02/runtime-betasim25-repair02/node/verified-loader.mjs'
    argv = [node, '--import', str(source), '--eval', '', '--', '--manifest',
            str(BASE_PATH / 'candidate.json'), '--candidate-sha']
    old = subprocess.run([*argv, BASE_PATH.name], capture_output=True, timeout=20)
    assert old.returncode == 0, old.stderr.decode()
    selected = subprocess.run([*argv, digest], capture_output=True, timeout=20)
    assert selected.returncode and b'PRODUCT_LOADER_H9_R2_LOGICAL_MANIFEST_SHA' in selected.stderr
    return {'legacyDirectoryExit': old.returncode, 'selectedZIPExit': selected.returncode,
            'selectedZIPRefusal': 'PRODUCT_LOADER_H9_R2_LOGICAL_MANIFEST_SHA', 'companionStarted': False}


def main():
    manifest = initialize()
    digest = sha(BUNDLE.read_bytes())
    seal, source, _, _ = load(BUNDLE, digest, BASE_PATH, manifest)
    with use_selected(BUNDLE, source):
        from aeris_runtime.fence_component import SupervisorFence, observe_lock
        from aeris_runtime.handoff_registry import _asset
        from aeris_runtime.runtime_zip import dispatch_driver, driver_ingress
        from aeris_runtime.resources import OwnedResources
        from aeris_runtime.integrated_release import canonical
        pins = sha(canonical({**manifest['sourceSHA256'], **seal['resolved']}))
        source_digest = sha(canonical({'candidate': digest, 'pins': pins}))
        assets, _ = _asset()
        locks = [Path(r['path']) for r in assets['locks']]
        locks += [REPO / 'evidence/betarc01/m4901/metadata-budget/metadata-ledger.lock',
                  REPO / 'evidence/betarc01/release-runtime-betasim25-repair02/lock']
        held = SupervisorFence.acquire(*locks, expected=[observe_lock(p) for p in locks])
        try:
            guards = review_guardians(held, digest)
            drivers = []
            for role in FIRST:
                argv = argv_for(role, digest)
                drivers.append(driver_ingress(role, BUNDLE, digest, argv))
                refuse('CURRENT_SELECTION_REQUIRED', lambda: dispatch_driver(role, BUNDLE, digest, argv))
                bad = argv[:]
                bad[bad.index('--candidate') + 1] = str(BASE_PATH)
                refuse('EXACT_CANDIDATE_ARGV_SCOPE', lambda: driver_ingress(role, BUNDLE, digest, bad))
            proof = review_prefix(digest, source_digest)
            resources = refuse('CANDIDATE_DIGEST_SCHEMA',
                               lambda: OwnedResources(BASE_PATH, digest, HERE / 'unused-resource-probe'))
        finally:
            held.close()
    print(json.dumps({'candidateSHA256': digest, 'guardians': guards, 'drivers': drivers,
                      'mockClosedPrefix': proof, 'nodeBoundary': node_boundary(digest), 'rawResourceBoundary': resources, 'runtimeAuthorityGranted': False}, indent=2))


if __name__ == '__main__':
    main()
