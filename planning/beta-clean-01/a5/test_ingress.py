"""Exercise the selected readers against the sealed ZIP and disposable files."""

from copy import deepcopy
from hashlib import sha256
from importlib import import_module
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from build import a4, BASE_PATH, BUNDLE, REPO
from polygon_capsule import load, sha, use_selected


def refuse(reason, call):
    try:
        call()
    except (OSError, RuntimeError, ValueError) as error:
        if reason in str(error):
            return reason
        raise
    raise AssertionError('EXPECTED_REFUSAL:' + reason)


def check():
    frozen = a4.base_manifest()
    digest = sha(BUNDLE.read_bytes())
    _, sources, _, _ = load(BUNDLE, digest, BASE_PATH, frozen)
    with use_selected(BUNDLE, sources):
        from aeris_runtime import avd_gate as gate
        from aeris_runtime import fresh_transport
        from aeris_runtime.campaign import Campaign
        from aeris_runtime.integrated_release import config, roles
        from aeris_runtime.product_runtime import WorkbenchRuntime
        from aeris_runtime.runtime_zip import selected_candidate

        spec_path = REPO / config()['profileSpec']
        role = roles()['fresh-install']
        runtime = WorkbenchRuntime(BUNDLE, digest, evidence=REPO / 'evidence/betarc01' / role['slot'],
                                   planning=REPO / 'planning/betarc01', spec=spec_path)
        derived = gate.rehearse(runtime)
        assert fresh_transport.source_pin(runtime, spec_path) == sources['emulator-spec.json']
        assert gate.selected_fresh_case(runtime) == runtime.root
        assert not runtime.root.exists()
        report = {'candidateSHA256': digest, 'slot': role['slot'], 'selectedProfile': runtime.spec['AVD'],
                  'profileSourceChecked': derived, 'productionSlotOpened': False, 'actorLaunched': False}
        assert selected_candidate(BUNDLE, digest)[0] == BASE_PATH
        drivers = import_module('planning.betasimrc02.runtime-betasim25-repair02.driver_loader')
        paths = {kind: relative for kind, _, relative in drivers.DRIVERS}
        from aeris_runtime.release_plan_h13 import plan
        from polygon_capsule import FIRST
        blockers = {}
        for name in FIRST:
            row = roles()[name]
            driver = row['driver']
            relative = paths[driver] or 'planning/betasimrc02/runtime-betasim25-repair02/fresh.py'
            path = REPO / relative
            drivers.original(path, runtime.manifest['productInputClosure'], REPO)
            argv = [str(path), '--candidate', str(BUNDLE), '--candidate-sha', digest, '--spec', str(spec_path)]
            if driver == 'sdk':
                argv += ['--role', name]
            if driver in ('native', 'maintenance', 'owner'):
                argv += ['--slot' if driver == 'native' else '--campaign-slot', row['slot'], '--run', row['run']]
            if driver == 'owner':
                argv += ['--seconds', str(row['seconds']), '--remaining-generations',
                         str(row['remainingGenerations']), '--scenario', str(REPO / plan()['sourceScenario'])]
            blockers[name] = refuse('DRIVER_LOADER_EXACT_CANDIDATE_ARGV_SCOPE',
                                    lambda: drivers.validate_argv({'path': path, 'driver': driver, 'role': name}, argv))
        report['retainedDriverIngress'] = blockers
        with TemporaryDirectory(prefix='a5-ingress-', dir=HERE) as scratch:
            work = Path(scratch)
            home = work / 'profile'
            avd = home / 'avd' / 'aeris-beta-m1.avd'
            avd.mkdir(parents=True)
            _, _, sdk, image = gate._paths(REPO)
            profile = deepcopy(runtime.spec)
            index = avd.parent / 'aeris-beta-m1.ini'
            index_raw = f'avd.ini.encoding=UTF-8\npath={avd}\ntarget=android-33\n'.encode()
            profile.update(AVD=str(avd), ANDROID_USER_HOME=str(home))
            profile['prerequisites']['avdIndex'] = {'path': str(index), 'sha256': sha(index_raw)}
            index.write_bytes(index_raw)
            (avd / 'config.ini').write_bytes(gate.expected_config(REPO))
            paths = home, avd, sdk, image
            physical = gate._verify_profile_files(REPO, profile, paths)
            assert physical['path'] == str(avd) and physical['actorStarted'] is False
            report['fixturePhysicalConfigSHA256'] = physical['AVDConfigSHA256']
            report['fixturePhysicalIndexSHA256'] = physical['AVDIndexSHA256']

            wrong_argv = deepcopy(profile)
            wrong_argv['argv'].append('-wipe-data')
            report['argvTamper'] = refuse('FRESH_AVD_EXACT_ISOLATED_SPEC',
                                        lambda: gate._verify_profile_files(REPO, wrong_argv, paths))
            index.write_bytes(index_raw.replace(b'target=android-33', b'target=android-34'))
            report['indexTamper'] = refuse('FRESH_AVD_EXACT_FRESH_AVD_INDEX',
                                          lambda: gate._verify_profile_files(REPO, profile, paths))
            index.write_bytes(index_raw)
            (avd / 'userdata-qemu.img').touch()
            report['nonFreshDirectory'] = refuse('FRESH_AVD_UNEXPECTED_PREBOOT_ENTRY',
                                                 lambda: gate._verify_profile_files(REPO, profile, paths))

            clock = work / 'campaign-clock.json'
            clock.write_text(json.dumps({'format': 'aeris-mission-campaign', 'version': 1,
                'startedHostNs': time.monotonic_ns(), 'maximumSeconds': 5400, 'maximumAttempts': 3}))
            campaign = Campaign(clock)
            report['foreignSHA'] = refuse('CAPSULE_EXACT_SHA_AND_BOUND',
                                          lambda: campaign.attempt(BUNDLE, '0' * 64))
            report['basePathWrongSHA'] = refuse('CANDIDATE_DIGEST_SCHEMA',
                                                lambda: campaign.attempt(BASE_PATH, digest))
            alternate = work / 'same.zip'
            alternate.write_bytes(BUNDLE.read_bytes())
            report['alternateZIPPath'] = refuse('WORKBENCH_EXECUTED_ARCHIVE_ORIGIN',
                                                lambda: campaign.attempt(alternate, digest))
            attempt = campaign.attempt(runtime.candidate_archive, runtime.digest)
            stored = json.loads(Path(attempt['path']).read_bytes())
            assert stored['candidateSHA256'] == digest and stored['candidatePath'] == str(BUNDLE)
            report['attemptSHA256'] = sha256(Path(attempt['path']).read_bytes()).hexdigest()
            report['attemptCandidatePath'] = stored['candidatePath']
            report['duplicateAttempt'] = refuse('SAME_CANDIDATE_ALREADY_DISPATCHED_NO_RETRY_ATTEMPT',
                                                  lambda: campaign.attempt(BUNDLE, digest))
            assert len(list(work.glob('campaign-attempt-*.json'))) == 1
    return report


def child_boundary(digest):
    """Invoke the exact legacy Guardian ingress through its help branch."""
    env = dict(os.environ, AERIS_CANDIDATE_DIR=str(BASE_PATH), AERIS_CANDIDATE_SHA256=digest,
               AERIS_REPOSITORY_ROOT=str(REPO),
               PYTHONPATH=os.pathsep.join((str(BASE_PATH / 'source'), str(REPO))))
    result = subprocess.run([sys.executable, '-P', '-B', '-m', 'aeris_runtime.emulator', '--help'],
                            env=env, cwd=REPO, capture_output=True, timeout=15, check=False)
    assert result.returncode != 0 and b'CANDIDATE_DIGEST_SCHEMA' in result.stderr
    return {'status': 'LEGACY_CHILD_DOES_NOT_CONSUME_SELECTED_ZIP', 'exitCode': result.returncode,
            'stderr': result.stderr.decode(), 'emulatorStarted': False}


if __name__ == '__main__':
    value = check()
    value['guardianIngress'] = child_boundary(value['candidateSHA256'])
    print(json.dumps(value, indent=2, sort_keys=True))
