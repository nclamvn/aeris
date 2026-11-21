"""Resolve the six driver entrypoints and prove the preceding normal close."""

from importlib import import_module


def driver_ingress(role, archive, digest, argv, *, require_writer=False):
    return _prepare_driver(role, archive, digest, argv, require_writer)[0]


def _prepare_driver(role, archive, digest, argv, require_writer):
    from .integrated_release import config, roles
    from .paths import repository
    from .polygon_admission import require, require_role

    require_role(role)
    base, manifest, raw_spec = selected_candidate(archive, digest)
    repo = repository()
    chosen = roles()[role]
    loader = import_module('planning.betasimrc02.runtime-betasim25-repair02.driver_loader')
    readers = import_module('planning.betasimrc02.runtime-betasim25-repair02.reader_contract')
    graph = manifest['productInputClosure']
    loader.verify_helpers(graph, repo, Path(loader.__file__).parent.relative_to(repo))
    table = {kind: (module, relative) for kind, module, relative in loader.DRIVERS}
    module, relative = table[chosen['driver']]
    if chosen['driver'] == 'forensic':
        module = readers.__package__ + '.fresh'
        relative = str(Path(readers.__file__).relative_to(repo).with_name('fresh.py'))
    path = repo / relative
    original = loader.original(path, graph, repo)
    spec = loader.namespace_chain(module, repo)
    require(spec.name == module and Path(spec.origin) == path and Path(spec.loader.path) == path,
            'DRIVER_EXACT_SOURCE_ORIGIN')
    program = driver_program(original, chosen['driver'])
    code = compile(program, str(path), 'exec', dont_inherit=True)
    identities = validate_driver_argv({'path': path, 'role': role, 'driver': chosen['driver']},
                                      argv, archive, digest)
    spec_path = repo / config()['profileSpec']
    require(spec_path.read_bytes() == raw_spec and identities['--spec'] == [str(spec_path)],
            'DRIVER_PROFILE_ORIGINAL')
    if require_writer:
        from .release_plan_h13 import require_execution

        authorization = [argv[i + 1] for i, value in enumerate(argv[:-1])
                         if value == '--execute-authorization']
        authorization_sha = [argv[i + 1] for i, value in enumerate(argv[:-1])
                             if value == '--execute-authorization-sha']
        if chosen['driver'] in ('forensic', 'sdk'):
            require(len(authorization) == len(authorization_sha) == 1, 'DRIVER_EXACT_AUTHORIZATION')
            ref, ref_sha = authorization[0], authorization_sha[0]
        else:
            require(not authorization and not authorization_sha, 'DRIVER_AUTHORIZATION_CHANNEL')
            ref, ref_sha = os.environ.get('AERIS_H13_EXECUTION_AUTH'), os.environ.get('AERIS_H13_EXECUTION_SHA')
        require_execution(role, digest, ref, ref_sha)
        current_predecessor(role)
    return {'candidateSHA256': digest, 'apkSHA256': manifest['native']['APK_SHA256'],
            'basePath': str(base), 'role': role, 'slot': chosen['slot'],
            'sourceSHA256': sha_source(original), 'programSHA256': sha_source(program), 'sourcePath': relative,
            'argvSHA256': sha_source(json.dumps(argv, separators=(',', ':')).encode()),
            'actorStarted': False}, code, spec


def sha_source(raw):
    import hashlib

    return hashlib.sha256(raw).hexdigest()


def verified_next(escrow, role, candidate, source):
    """Prove the exact successor using original closed ledgers and exited PIDs."""
    from .metadata_campaign import _read_fixed
    from .metadata_budget import LEDGER
    from .polygon_admission import ROLES, exact_next, require

    require(role in ROLES and escrow.release == candidate, 'CHAIN_CANDIDATE_ROLE')
    if escrow.root.exists():
        state, head, _ = escrow.read()
        require(state is not None and state['active'] is None and state['sourceIdentity'] == source,
                'CHAIN_UNCLEAN_OR_FOREIGN_ESCROW')
        count = escrow.verify_closed_versions(state)
        for row in state['history']:
            path = escrow.root.parent / row['slot'] / 'metadata-budget/metadata-ledger.json'
            closed = json.loads(_read_fixed(path, LEDGER // 2, 'PREFIX_LOCAL'))
            require(closed['mockOnly'] is escrow.mock and type(closed['rootPID']) is int
                    and closed['rootPID'] > 1, 'CHAIN_CLOSED_WRITER_PID')
            try:
                os.kill(closed['rootPID'], 0)
            except ProcessLookupError:
                continue
            raise ValueError('POLYGON_CHAIN_PREDECESSOR_PROCESS_STILL_PRESENT')
    else:
        require(not escrow.root.is_symlink(), 'CHAIN_ESCROW_ALIAS')
        count, head = 0, '0' * 64
    exact_next(role, count)
    return {'role': role, 'completed': count, 'candidateSHA256': candidate, 'sourceIdentity': source,
            'escrowSHA256': head, 'authorityRestorable': False}


def current_predecessor(role):
    from .integrated_release import config, metadata_root
    from .metadata_campaign import Escrow
    from .polygon_admission import current

    selection = current()
    return verified_next(Escrow(metadata_root(), selection.candidate, config()),
                         role, selection.candidate, selection.source)


def driver_manifest(archive, digest):
    return selected_candidate(archive, digest)[1]


def driver_module_origins(archive):
    """Check the executing Python package including the ZIP-selected modules."""
    from . import product_runtime
    from .dependencies import loaded_leaf_origins
    from .polygon_admission import current, require

    selection = current()
    base, manifest, _ = selected_candidate(archive, selection.candidate)
    overlay = product_runtime.__loader__.source
    receipt = {}
    for name, module in tuple(sys.modules.items()):
        if name != 'aeris_runtime' and not name.startswith('aeris_runtime.'):
            continue
        origin = getattr(module, '__file__', None)
        require(type(origin) is str, 'DRIVER_ORIGIN_REQUIRED')
        loader = getattr(module, '__loader__', None)
        if origin.startswith(str(archive) + '!/'):
            relative = origin.split('!/', 1)[1]
            require(getattr(loader, 'source', None) is overlay and loader.get_data(origin) == overlay[relative],
                    'DRIVER_ZIP_MODULE_ORIGIN')
        else:
            path = Path(origin)
            require(path.is_relative_to(base / 'source') and path.resolve() == path, 'DRIVER_BASE_MODULE_ORIGIN')
            relative = path.relative_to(base / 'source').as_posix()
            require(relative not in overlay and sha_source(path.read_bytes()) == manifest['sourceSHA256'][relative],
                    'DRIVER_BASE_MODULE_PIN')
        receipt[name] = relative
    receipt['_explicitPinnedLeafModules'] = loaded_leaf_origins()
    return receipt


def driver_preview(archive, digest, evidence, planning, spec, *, seconds=180):
    from .integrated_release import config
    from .paths import repository
    from .polygon_admission import current, require
    from .preview10 import preview

    base, _, raw_spec = selected_candidate(archive, digest)
    require(digest == current().candidate and Path(spec).absolute() == repository() / config()['profileSpec']
            and Path(spec).read_bytes() == raw_spec, 'DRIVER_PREVIEW_IDENTITY')
    report = preview(base, digest, evidence, planning, spec, validate_candidate=False, seconds=seconds)
    from .candidate import CAP

    report['artifactAdmitted'] = report['artifactAdmitted'] and (
        report['artifactUnionBytes'] + current().artifactAllocation <= CAP)
    return report


def driver_program(raw, driver):
    """Keep each retained driver's checks and bind its input reads to the ZIP."""
    from .polygon_admission import require

    def edit(before, after):
        nonlocal raw
        before = before.encode()
        require(raw.count(before) == 1, 'DRIVER_EXACT_SOURCE_REWRITE:' + before.decode())
        raw = raw.replace(before, after.encode(), 1)

    if driver in ('forensic', 'sdk'):
        edit('from aeris_runtime.candidate import load, sha' if driver == 'forensic' else
             'from aeris_runtime.candidate import load,sha', 'from aeris_runtime.candidate import sha')
        edit('from aeris_runtime.entry import module_origin_receipt',
             'from aeris_runtime.runtime_zip import driver_manifest as load, driver_module_origins as module_origin_receipt')
    else:
        edit('from aeris_runtime.candidate import load',
             'from aeris_runtime.runtime_zip import driver_manifest as load')
        edit('from aeris_runtime.entry import module_origin_receipt',
             'from aeris_runtime.runtime_zip import driver_module_origins as module_origin_receipt')
    edit('from aeris_runtime.preview10 import preview',
         'from aeris_runtime.runtime_zip import driver_preview as preview')
    if driver == 'forensic':
        edit('from .bootstrap.guarded_transport import run_owned, verify_selected_receiver',
             'from aeris_runtime.fresh_transport import run_owned, verify_selected_receiver')
        edit('from .reader_contract import rehearse', 'from aeris_runtime.avd_gate import rehearse')
        # Preview already validates this spec from the active ZIP, before any slot write.
        edit("need(g['pins'].get(str(spec.relative_to(R))) == sha(spec), 'HELD_SPEC')",
             "need(spec.read_bytes()==__import__('aeris_runtime.runtime_zip',fromlist=['selected_candidate']).selected_candidate(c,a.candidate_sha)[2], 'HELD_SPEC')")
        edit('SimpleNamespace(repo=R, manifest=m, spec_path=spec,',
             'SimpleNamespace(repo=R, manifest=m, spec_path=spec, candidate=candidate_base(), candidate_archive=c, digest=a.candidate_sha, root=scope,')
        edit('    spec_raw = spec.read_bytes()', '''    from aeris_runtime.runtime_zip import selected_candidate
    def candidate_base():
        return selected_candidate(c,a.candidate_sha)[0]
    spec_raw = spec.read_bytes()''')
        edit('specSHA256=hashlib.sha256(spec_raw).hexdigest(), spec=json.loads(spec_raw)',
             'specSHA256=hashlib.sha256(spec_raw).hexdigest(), spec=json.loads(spec_raw), spec_raw=spec_raw')
    if driver == 'sdk':
        edit("need(held.get(str(spec.relative_to(R)))==sha(spec),'HELD_SPEC')",
             "need(spec.read_bytes()==__import__('aeris_runtime.runtime_zip',fromlist=['selected_candidate']).selected_candidate(c,a.candidate_sha)[2],'HELD_SPEC')")
    return raw


def dispatch_driver(role, archive, digest, argv):
    from .polygon_admission import require, require_execution_scope

    permit = require_execution_scope(role, digest)
    _, code, spec = _prepare_driver(role, archive, digest, argv, True)
    require(not getattr(permit, 'driverDispatched', False), 'DRIVER_ONE_DISPATCH_PER_PERMIT')
    permit.driverDispatched = True
    original_argv, original_path = sys.argv, sys.path
    saved_argv, saved_path, saved_env = original_argv[:], original_path[:], dict(os.environ)
    saved_signals = {s: signal.getsignal(s) for s in (signal.SIGTERM, signal.SIGINT)}
    main = sys.modules['__main__']
    try:
        sys.argv[:] = argv
        exec(code, {'__name__': '__main__', '__package__': spec.parent,
                    '__file__': spec.origin, '__spec__': spec, '__loader__': spec.loader,
                    '__cached__': None, '__builtins__': __builtins__})
        require(sys.modules['__main__'] is main, 'DRIVER_ROOT_MAIN_REPLACED')
    finally:
        original_argv[:], original_path[:] = saved_argv, saved_path
        sys.argv, sys.path = original_argv, original_path
        sys.modules['__main__'] = main
        os.environ.clear()
        os.environ.update(saved_env)
        for key, handler in saved_signals.items():
            signal.signal(key, handler)
