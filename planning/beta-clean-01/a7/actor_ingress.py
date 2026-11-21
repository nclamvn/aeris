"""Selected ZIP ingress for the finite Node and raw runtime children."""

def node_preload(archive, digest, loader_path):
    from base64 import b64encode
    from zlib import compress
    from polygon_capsule import read_regular, sha
    from . import product_runtime
    from .paths import repository
    from .polygon_admission import require

    base, manifest, _ = selected_candidate(archive, digest)
    repo = repository()
    relative = 'planning/betasimrc02/runtime-betasim25-repair02/node/verified-loader.mjs'
    pin = manifest['productInputClosure']['pins'][relative]
    require(Path(loader_path) == repo / relative, 'NODE_EXACT_ALIAS_LOADER')
    original, _ = read_regular(loader_path, 131072, immutable=False)
    require(sha(original) == pin, 'NODE_ALIAS_LOADER_SHA')
    sources = product_runtime.__loader__.source
    raw = sources['node/zip-ingress.mjs']
    token = b'__AERIS_BINDING__'
    require(raw.count(token) == 1, 'NODE_FINITE_BOOTSTRAP_BINDING')
    cfg = {'zip': str(archive), 'digest': digest, 'base': base.name,
           'manifest': str(base / 'candidate.json'), 'loader': str(loader_path),
           'loaderSHA': pin, 'fenceSHA': sha(sources['node/node-fence.mjs']),
           'companionSHA': sha(sources['node/companion.mjs'])}
    source = raw.replace(token, json.dumps(cfg, sort_keys=True, separators=(',', ':')).encode())
    body = b64encode(compress(source, 9)).decode()
    boot = ("import{inflateSync}from'node:zlib';const s=inflateSync(Buffer.from("
            + json.dumps(body) + ",'base64'),{maxOutputLength:16384});"
            "await import('data:text/javascript;base64,'+s.toString('base64'));")
    from urllib.parse import quote
    return 'data:text/javascript,' + quote(boot, safe=";,=()'")


def raw_argv(archive, digest, actor, config_path, config_sha, *, container=False):
    from .paths import repository
    from .polygon_admission import require

    require(actor in ('backend', 'ap_supervisor') and container == (actor == 'ap_supervisor'),
            'RAW_FINITE_ACTOR')
    if container:
        selected_candidate(archive, digest)  # full APFS/candidate checks immediately before Docker
    repo = repository()
    root = Path('/src') if container else repo
    relative = Path(archive).relative_to(repo)
    launcher = root / relative.with_name('launcher.py')
    return ['python3' if container else sys.executable, '-I', '-S', '-B', str(launcher),
            '--candidate', str(root / relative), '--sha256', digest, '--raw-role', actor,
            '--raw-config', str(config_path), '--raw-config-sha', config_sha]


def raw_actor(archive, digest, actor, config_path, config_sha, *, probe=False):
    from polygon_capsule import read_regular, sha
    from . import identity
    from .paths import repository
    from .polygon_admission import require
    from pilot.betaintegrated01.runtime.ap_stage import canonical

    require(actor in ('backend', 'ap_supervisor'), 'RAW_FINITE_ACTOR')
    base, manifest, _ = selected_candidate(archive, digest)
    raw, info = read_regular(config_path, 262144, immutable=False)
    require(info.st_nlink == 1 and sha(raw) == config_sha, 'RAW_CONFIG_SHA')
    config = json.loads(raw)
    require(canonical(config) + b'\n' == raw, 'RAW_CONFIG_CANONICAL')
    require(config['runtimeCandidateSHA256'] == digest, 'RAW_CONFIG_CANDIDATE')
    if actor == 'backend':
        parent = int(os.environ.get('AERIS_RUNTIME_OWNER_PID', '0'))
        require(parent == os.getppid() and parent > 1
                and Path(config_path) == Path(config['evidence']) / 'run-config.json',
                'RAW_BACKEND_OWNER_AND_CONFIG')
    else:
        require(repository() == Path('/src') and Path(config_path) == Path('/evidence/run-config.json'),
                'RAW_LINUX_MOUNT')
    os.environ.update(AERIS_CANDIDATE_DIR=str(base), AERIS_CANDIDATE_SHA256=digest)
    identity.validate_native_selection(config, base)
    module = import_module('aeris_runtime.' + actor)
    origins = selected_module_origins(archive, digest)
    if probe:
        if actor == 'ap_supervisor':
            module.validate_pre_popen(config)
        return {'actor': actor, 'candidateSHA256': digest, 'configSHA256': config_sha,
                'apkSHA256': manifest['native']['APK_SHA256'], 'sourceOrigin': origins[module.__name__],
                'actorStarted': False}
    module.main(config=config)
    return 0


def provision_selected_profile(archive, digest):
    """Materialize the exact first profile only in its authorized writer."""
    from polygon_capsule import sha
    from . import avd_gate as gate
    from .metadata_campaign import _write_new_checked, disk_guard
    from .monitor import host_power
    from .paths import repository
    from .polygon_admission import require, require_execution_scope
    from .selected_history import require_consumed

    role = 'fresh-install'
    permit = require_execution_scope(role, digest)
    require_consumed(role, digest)
    permit.revalidate_cold()
    _, _, raw = selected_candidate(archive, digest)
    spec = json.loads(raw)
    repo = repository()
    home, avd, _, _ = gate._paths(repo)
    index = avd.parent / (gate.NAME + '.ini')
    expected = {avd / 'config.ini': gate.expected_config(repo), index: gate.expected_index(repo)}
    require(not home.exists() and not any(p.is_symlink() for p in (home, *home.parents)),
            'FRESH_AVD_PROVISION_ONCE')
    require(str(avd) == spec['AVD'] and spec['ANDROID_USER_HOME'] == str(home)
            and sha(expected[avd / 'config.ini']) == spec['AVDConfigSHA256']
            and spec['prerequisites']['avdIndex'] == {'path': str(index), 'sha256': sha(expected[index])},
            'FRESH_AVD_EXACT_PROVISION_BYTES')
    power = host_power()
    require(power['AC'] or power['batteryPercent'] >= 30, 'FRESH_AVD_PROVISION_POWER')
    disk_guard(repo, 32768)
    for directory in (home, avd.parent, avd):
        permit.check()
        directory.mkdir()
        fd = os.open(directory.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    for file, data in expected.items():
        permit.check()
        disk_guard(repo, 32768 + len(data))
        _write_new_checked(file, data, 4096)
        fd = os.open(file.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    return gate.verify_pre_guardian(repo, spec)
