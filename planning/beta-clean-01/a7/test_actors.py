"""Run the selected process entrypoints without starting a flight actor."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from build import BASE_PATH, BUNDLE, REPO, initialize
from polygon_capsule import load, sha, use_selected

IMAGE = 'sha256:e27f0236daf88218a8a76a2c58c4c185e36fbc0c67e05d12ca5af9292f442f84'


def observed(args, *, reason=None, timeout=30, **kwargs):
    done = subprocess.run(args, capture_output=True, timeout=timeout, **kwargs)
    if reason is not None:
        assert done.returncode and reason in done.stderr.decode(), done.stderr.decode()
        return reason
    assert done.returncode == 0, done.stderr.decode()
    return json.loads(done.stdout)


def node_boundary(digest, held=None):
    from aeris_runtime.metadata_budget import encoded
    from aeris_runtime.node_alias_h9 import ENTRY, LOADER
    from aeris_runtime import product_runtime
    from aeris_runtime.runtime_zip import selected_candidate

    node = shutil.which('node')
    assert node
    runtime = SimpleNamespace(candidate=BASE_PATH, candidate_archive=BUNDLE, digest=digest,
                              root=REPO / 'evidence/betarc01/r900', event=lambda *_: None,
                              budget=SimpleNamespace(snapshot=lambda: {'counters': {'cases': 1}}),
                              manifest=selected_candidate(BUNDLE, digest)[1],
                              case={'companion': None, 'context': {'run': 'a7-probe'}})
    argv = [node, '--import', str(REPO / LOADER), str(REPO / ENTRY), '--manifest',
            str(BASE_PATH / 'candidate.json'), '--candidate-sha', digest,
            '--descriptor', str(runtime.root / 'reports/product-descriptor-01.json'),
            '--owner-pid', str(os.getpid()), '--maximum-seconds', '540']
    with patch.object(product_runtime, 'DiagnosticJob') as job:
        product_runtime.WorkbenchRuntime.start_companion(runtime, argv)
        production, = job.return_value.start.call_args.args
    assert production[:2] == argv[:2] and production[3:] == argv[3:]
    preload = production[2]
    assert len(encoded(production)) <= 4096, len(encoded(production))
    fence = (REPO / Path(LOADER).with_name('node-fence.mjs')).as_uri()
    check = ('const f=m.inheritedNodeFenceFromEnvironment();const pipe=f.checkIngress();f.close();'
             if held else 'const pipe=null;')
    program = ('const m=await import(' + json.dumps(fence) + ');' + check +
               'console.log(JSON.stringify({digest:process.argv[process.argv.indexOf("--candidate-sha")+1],'
               'pipe,actorStarted:false}));')
    argv = [node, '--import', preload, '--input-type=module', '--eval', program, '--',
            '--manifest', str(BASE_PATH / 'candidate.json'), '--candidate-sha']
    kwargs = held.spawn_kwargs(os.environ) if held else {}
    result = observed([*argv, digest], **kwargs)
    assert result == {'digest': digest, 'actorStarted': False, 'pipe': {
        'supervisorPipeAlive': True, 'actorAuthorityGranted': False} if held else None}
    if held:
        result['missingFence'] = observed([*argv, digest], reason='ENV_REQUIRED_OR_OVERBOUND',
                                          env={k:v for k,v in os.environ.items() if k != 'AERIS_NODE_FENCE_V1'})
        with TemporaryDirectory(prefix='a7-node-', dir=HERE) as scratch:
            descriptor = Path(scratch) / 'descriptor.json'
            original = {'evidenceRoot': scratch, 'context': {'run': 'probe'}, 'candidateSHA256': '0' * 64}
            descriptor.write_text(json.dumps(original))
            cmd = production[:]
            cmd[9] = str(descriptor)
            result['foreignDescriptor'] = observed(cmd, reason='COMPANION_EXACT_CANDIDATE_ZIP', **kwargs)
            original['candidateSHA256'] = digest
            descriptor.write_text(json.dumps(original))
            result['nextOriginalGuard'] = observed(cmd, reason='COMPANION_EXACT_OWNER_DESCRIPTOR', **kwargs)
    return {**result, 'argvBytes': len(encoded(production)),
            'foreignSHA': observed([*argv, '0' * 64], reason='AERIS_ZIP_NODE_ARGV_IDENTITY')}


def launch_argv(resources, cfg, state, image):
    from aeris_runtime import launch
    from aeris_runtime.metadata_budget import MetadataBudget

    commands = {}
    def start(name, argv, **kwargs):
        commands[name] = argv
        if name == 'ap':
            raise StopIteration('AP_ARGV_OBSERVED_BEFORE_SPAWN')

    resources.start = start
    launcher = launch.SimulationLauncher(cfg, state.parent, image=image,
        query=lambda args: image if args[1:3] == ['image', 'inspect'] else '',
        check_live=lambda: None, budget=object.__new__(MetadataBudget))
    priming = {'elapsedRealMonotonicNs': 15_000_000_000}
    backend = dict.fromkeys(('guardPrimed', 'transportReady', 'clockOwnerReady'), True)
    backend.update(dict.fromkeys(('guardPriming', 'transportGuardPriming', 'clockGuardPriming'), priming))
    with patch.object(MetadataBudget, 'require_real_actor'), patch.object(launcher, '_wait', return_value=(backend, {})), \
         patch.object(launch.socket, 'socket'), patch.object(launch, 'prepare_fresh_case_state'):
        try:
            launcher(resources, sys.maxsize)
        except StopIteration as exc:
            assert str(exc) == 'AP_ARGV_OBSERVED_BEFORE_SPAWN'
    assert set(commands) == {'backend', 'ap'}
    return commands


def raw_boundaries(digest, base, folder):
    from aeris_runtime.identity import build_config
    from aeris_runtime.resources import OwnedResources
    from aeris_runtime.runtime_zip import raw_argv
    from aeris_runtime.state_binding import prepare_fresh_case_state
    from pilot.betaintegrated01.runtime.ap_stage import canonical

    profile = 'a7-ingress-probe'
    resources = OwnedResources(BUNDLE, digest, folder / 'unused-resources')
    assert resources.candidate == BASE_PATH and resources.archive == BUNDLE
    assert resources.manifest['native'] == base['native'] and not resources.root.exists()
    evidence = folder / 'raw'
    evidence.mkdir()
    state = folder / 'state'
    cfg = build_config(BUNDLE, 'workbench', profile, '1' * 32, '2' * 32,
                       evidence, 'nominal', 180, digest=digest)
    prepare_fresh_case_state(state, cfg['caseID'])
    path = evidence / 'run-config.json'
    wire = canonical(cfg) + b'\n'
    commands = launch_argv(resources, cfg, state, IMAGE)
    assert path.read_bytes() == wire
    env = dict(os.environ, AERIS_RUNTIME_OWNER_PID=str(os.getpid()))
    backend = raw_argv(BUNDLE, digest, 'backend', path, sha(wire))
    assert commands['backend'] == backend
    host = observed([*backend, '--probe'], env=env)
    host['badConfigSHA'] = observed([*backend[:-1], '0' * 64, '--probe'], reason='RAW_CONFIG_SHA', env=env)
    host['wrongOwner'] = observed([*backend, '--probe'], reason='RAW_BACKEND_OWNER_AND_CONFIG',
                                  env=dict(env, AERIS_RUNTIME_OWNER_PID='1'))
    docker = ['docker', 'run', '--rm', '--pull=never', '--network', 'none', '--read-only',
              '--tmpfs', '/tmp:size=16m', '--cpus', '4', '--memory', '2g', '--pids-limit', '128',
              '-v', f'{REPO}:/src:ro', '-v', f'{evidence}:/evidence:ro', '-v', f'{state}:/state:ro',
              '-v', f'{REPO}/runtime/betaintegrated01/dist:/candidate:ro',
              '-v', f'{BASE_PATH}/source/aeris_runtime/assets/workbench-profiles:/control:ro', IMAGE]
    ap = raw_argv(BUNDLE, digest, 'ap_supervisor', '/evidence/run-config.json', sha(wire), container=True)
    assert commands['ap'][-len(ap):] == ap
    linux = observed([*docker, *ap, '--probe'], timeout=60)
    assert all(x['candidateSHA256'] == digest and x['configSHA256'] == sha(wire)
               and x['apkSHA256'] == base['native']['APK_SHA256'] and not x['actorStarted'] for x in (host, linux))
    assert set(p.name for p in evidence.iterdir()) == {'run-config.json'}
    return {'host': host, 'linux': linux, 'image': IMAGE, 'productLaunchArgvVerified': True}


if __name__ == '__main__':
    base = initialize()
    digest = sha(BUNDLE.read_bytes())
    _, sources, _, _ = load(BUNDLE, digest, BASE_PATH, base)
    with use_selected(BUNDLE, sources), TemporaryDirectory(prefix='a7-actors-', dir=HERE) as fixture:
        result = {'candidateSHA256': digest, 'node': node_boundary(digest),
                  'raw': raw_boundaries(digest, base, Path(fixture)), 'productionSlotOpened': False}
    print(json.dumps(result, indent=2, sort_keys=True))
