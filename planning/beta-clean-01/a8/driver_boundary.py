"""Shared ingress for the five source drivers and both SDK roles."""

def bind_driver_paths(archive, digest):
    from .polygon_admission import current, require

    archive = Path(archive).absolute()
    require(archive == archive_identity() and current().candidate == digest, 'EXACT_DRIVER_ARCHIVE')
    base, _, _ = selected_candidate(archive, digest)
    os.environ.update(AERIS_CANDIDATE_ARCHIVE=str(archive), AERIS_CANDIDATE_DIR=str(base),
                      AERIS_CANDIDATE_SHA256=digest)
    return base


def retained_a7_campaign():
    from polygon_capsule import PARENT, read_regular, sha
    from .paths import repository
    from .polygon_admission import require

    repo = repository()
    area = repo / 'planning/beta-clean-01/a7'
    parent = area / 'polygon-capsule.zip'
    raw, info = read_regular(parent, 52 * 1024, immutable=True)
    require(sha(raw) == PARENT, 'EXACT_RETAINED_A7_ZIP')
    from io import BytesIO
    from zipfile import ZipFile

    with ZipFile(BytesIO(raw)) as package:
        bootstrap = json.loads(package.read('manifest.json'))['bootstrap']
    held = info.st_blocks * 512
    for name in ('launcher.py', 'polygon_capsule.py'):
        wrapper, item = read_regular(area / name, 16 * 1024, immutable=False)
        require(sha(wrapper) == bootstrap[name], 'EXACT_RETAINED_A7_WRAPPER')
        held += item.st_blocks * 512
    prefix = repo / 'evidence/betarc01/reports/betasim25-repair03-supervisor'
    terminal, _ = read_regular(prefix.with_suffix('.terminal'), 4096, immutable=False)
    require(sha(terminal) == 'c2d123f26e3862134cd70efcd2970caf4dc517766620fff376c397664c091d1f',
            'EXACT_RETAINED_A7_TERMINAL')
    result = json.loads(terminal)
    require(result['candidateSHA256'] == PARENT and result['rootExit'] == 1
            and result['captureComplete'] is True, 'RETAINED_A7_FAILED_CLOSED_ATTEMPT')
    evidence = sum(prefix.with_suffix('.' + ext).stat().st_blocks * 512
                   for ext in ('control', 'stdout', 'stderr', 'terminal'))
    return {'sha256': PARENT, 'artifactBytes': held, 'diagnosticActualBytes': evidence,
            'spentAttempts': 1, 'authorizedAttempts': 1, 'failedOwnerRefundBytes': 0}


def execute_driver_program(code, spec, argv):
    from .polygon_admission import require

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


def inspect_driver(role, archive, digest, argv):
    from .polygon_admission import require

    require(not any(x == '--inspect' or x.startswith('--execute-authorization') for x in argv),
            'READONLY_INSPECT_EXCLUDES_AUTHORIZATION')
    command = [*argv, '--inspect']
    receipt, code, spec = _prepare_driver(role, archive, digest, command, False)
    try:
        execute_driver_program(code, spec, command)
    except SystemExit as error:
        if error.code != 0:
            raise
    return receipt


def source_driver_edits(edit, driver):
    if driver == 'forensic':
        edit("    os.environ.update(AERIS_REPOSITORY_ROOT=str(R), AERIS_CANDIDATE_DIR=str(c), AERIS_CANDIDATE_SHA256=a.candidate_sha, PYTHONDONTWRITEBYTECODE='1')\n    sys.path[:0] = [str(c / 'source'), str(R)]",
             "    from aeris_runtime.runtime_zip import bind_driver_paths\n    bind_driver_paths(c, a.candidate_sha)")
        edit("""    v = preview(c, a.candidate_sha, scope, R / 'planning/betarc01', spec, seconds=180)
    need(all((v[k] for k in ('metadataAdmitted', 'artifactAdmitted', 'diskAdmitted'))), 'ADMISSION_REFUSED_NO_SLOT_CREATED')
    if a.inspect:
        print(json.dumps({'status': 'FRESH_PREVIEW_NO_ACTORS', 'forecast': v}))
        return""",
             """    v = preview(c, a.candidate_sha, scope, R / 'planning/betarc01', spec, seconds=180, path_only=a.inspect)
    if a.inspect:
        print(json.dumps(v))
        return
    need(all((v[k] for k in ('metadataAdmitted', 'artifactAdmitted', 'diskAdmitted'))), 'ADMISSION_REFUSED_NO_SLOT_CREATED')""")
    elif driver == 'sdk':
        edit("c=Path(a.candidate).resolve();os.environ.update(AERIS_REPOSITORY_ROOT=str(R),AERIS_CANDIDATE_DIR=str(c),AERIS_CANDIDATE_SHA256=a.candidate_sha);sys.path[:0]=[str(c/'source'),str(R)]",
             "c=Path(a.candidate).resolve()\n from aeris_runtime.runtime_zip import bind_driver_paths\n bind_driver_paths(c, a.candidate_sha)")
        edit(" genesis=anchor();need(m['native']['APK_SHA256']==genesis['APK_SHA256'],'SELECTED_FRESH_APK');spec=", " spec=")
        edit("seconds=180);need(all(forecast[k]for k in('metadataAdmitted','artifactAdmitted','diskAdmitted')),'ADMISSION')\n if a.inspect:print(json.dumps({'status':'FRESH_SDK_INSPECTED_NO_ACTORS','forecast':forecast}));return",
             """seconds=180,path_only=a.inspect)
 if a.inspect:print(json.dumps(forecast));return
 need(all(forecast[k]for k in('metadataAdmitted','artifactAdmitted','diskAdmitted')),'ADMISSION')
 genesis=anchor();need(m['native']['APK_SHA256']==genesis['APK_SHA256'],'SELECTED_FRESH_APK')""")
    elif driver in ('native', 'owner'):
        edit("CANDIDATE=Path(args.candidate).resolve();os.environ.update(AERIS_REPOSITORY_ROOT=str(REPO),AERIS_CANDIDATE_DIR=str(CANDIDATE),AERIS_CANDIDATE_SHA256=args.candidate_sha,PYTHONDONTWRITEBYTECODE='1');sys.path[:0]=[str(CANDIDATE/'source'),str(REPO)]",
             "CANDIDATE=Path(args.candidate).resolve()\nfrom aeris_runtime.runtime_zip import bind_driver_paths\nbind_driver_paths(CANDIDATE, args.candidate_sha)")
        if driver == 'native':
            edit("COLD_ANCHOR_SHA=anchor()['privateTARSHA256']\n", "")
            edit("qualification=require_sdk_pair(manifest,args.candidate_sha)\n", "")
            edit("""Path(args.spec),seconds=180)
need(all(forecast[k]for k in('metadataAdmitted','artifactAdmitted','diskAdmitted')),'PURE_ADMISSION_REFUSED_NO_SLOT')
if args.inspect:print(json.dumps({'status':'SOURCE_NATIVE_ONLY_INSPECTED_NO_ACTORS','forecast':forecast}));raise SystemExit(0)""",
                 """Path(args.spec),seconds=180,path_only=args.inspect)
if args.inspect:print(json.dumps(forecast));raise SystemExit(0)
need(all(forecast[k]for k in('metadataAdmitted','artifactAdmitted','diskAdmitted')),'PURE_ADMISSION_REFUSED_NO_SLOT')
COLD_ANCHOR_SHA=anchor()['privateTARSHA256']
qualification=require_sdk_pair(manifest,args.candidate_sha)""")
        else:
            edit("""if args.inspect:
 print(json.dumps({'status':'SOURCE_GRAPH_VALIDATED_NO_ACTORS','candidateSHA256':args.candidate_sha,'scenario':relative,'provider':'WORKBENCH_SIM_V1','sourceGateStillRequired':True}));raise SystemExit(0)
""", "")
            edit("Path(args.spec),seconds=args.seconds)\nneed(preflight[",
                 "Path(args.spec),seconds=args.seconds,path_only=args.inspect)\nif args.inspect:print(json.dumps(preflight));raise SystemExit(0)\nneed(preflight[")
    else:
        edit(" os.environ.update(AERIS_REPOSITORY_ROOT=str(ROOT),AERIS_CANDIDATE_DIR=str(selected),AERIS_CANDIDATE_SHA256=a.candidate_sha,PYTHONDONTWRITEBYTECODE='1')\n sys.path[:0]=[str(selected/'source'),str(ROOT)]",
             " from aeris_runtime.runtime_zip import bind_driver_paths\n bind_driver_paths(selected, a.candidate_sha)")
        edit("""Path(a.spec),seconds=180)
 need(all(forecast[k]for k in('metadataAdmitted','artifactAdmitted','diskAdmitted')),'ARCHIVE_ADMISSION_NO_SLOT')
 if a.inspect:print(json.dumps({'status':'ARCHIVE_PREVIEW_ONLY_NO_ACTORS','forecast':forecast}));return""",
             """Path(a.spec),seconds=180,path_only=a.inspect)
 if a.inspect:print(json.dumps(forecast));return
 need(all(forecast[k]for k in('metadataAdmitted','artifactAdmitted','diskAdmitted')),'ARCHIVE_ADMISSION_NO_SLOT')""")
