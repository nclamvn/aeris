"""Host-side qualification and one-use dispatch for the immutable A7 ZIP."""

import argparse
import fcntl
import hashlib
import importlib
import json
import os
from pathlib import Path
import re
import selectors
import shutil
import signal
import socket
import stat
import subprocess
import sys
import time
from types import ModuleType

REPO = Path(__file__).resolve().parents[2]
A7 = REPO / 'planning/native-e2e01r4/runtime'
SELECTED = 'e23325f97829dc4905fce3f7f60d4a6b20fcb32083ea1b9e0367f3e3afa85e69'
ORIGINAL = 'planning.betasimrc02.runtime-betasim25-repair02'
DRIVERS = {'forensic': 'planning/betasimrc02/runtime-betasim25-repair02/fresh.py',
           'sdk': 'planning/betaandroid02/runtime/sdk.py',
           'native': 'planning/betaandroid02/runtime/native.py',
           'maintenance': 'planning/betasimrc02/runtime/archive.py',
           'owner': 'planning/betasimrc02/g3live/owner.py',
           'observe': 'planning/betasimrc02/g3live/reboot_owner.py'}
RAW_LIMIT, CONTROL_LIMIT, TERMINAL_LIMIT = 128 * 1024, 16 * 1024, 4 * 1024
sys.path.insert(0, str(A7))
import launcher
from polygon_capsule import FIRST, SLOTS, canonical, need, read_regular, sha, use_selected


class Screened(Exception):
    """Leave the source-owned preflight without publishing a registry."""


def driver_args(role, row, spec, inputs, authorization=None):
    from aeris_runtime.release_plan_h13 import plan

    kind = row['driver']
    argv = [str(REPO / DRIVERS[kind]), '--candidate', str(launcher.BUNDLE),
            '--candidate-sha', SELECTED, '--spec', str(spec)]
    if kind == 'sdk':
        argv += ['--role', role]
    if kind in ('native', 'maintenance', 'owner'):
        argv += ['--node', inputs['node'], '--slot' if kind == 'native' else '--campaign-slot',
                 row['slot'], '--run', row['run']]
    if kind in ('maintenance', 'owner'):
        path, digest = inputs['storage']
        argv += ['--storage-anchor', path, '--storage-anchor-sha', digest]
    if kind == 'owner':
        argv += ['--image', inputs['image'], '--seconds', str(row['seconds']),
                 '--remaining-generations', str(row['remainingGenerations']),
                 '--scenario', str(REPO / plan()['sourceScenario'])]
        for ref in inputs['gates']:
            argv += ['--gate-proof', ref]
    if kind == 'observe':
        path, digest = inputs['oldFault']
        storage, storage_sha = inputs['storage']
        argv += ['--image', inputs['image'], '--old-fault', path, '--old-fault-sha', digest,
                 '--storage-anchor', storage, '--storage-anchor-sha', storage_sha]
    if kind == 'owner' and role == 'integrated':
        path, digest = inputs['acceptedShort']
        argv += ['--accepted-short', path, '--accepted-short-sha', digest]
    if authorization is not None and kind in ('forensic', 'sdk'):
        argv += ['--execute-authorization', authorization['path'],
                 '--execute-authorization-sha', authorization['sha256']]
    return argv


def role_inputs(role, manifest, args, *, dispatchable):
    node = shutil.which('node')
    if role in FIRST[3:]:
        need(node and Path(node).is_absolute() and Path(node).is_file(), 'A9_EXACT_NODE')
    storage = None
    if role in FIRST[4:]:
        origin = SLOTS[FIRST.index(role) - 1]
        p = REPO / 'evidence/betarc01' / origin / 'reports/native-storage-anchor-rc02.json'
        if dispatchable:
            from aeris_runtime.integrated_release import genesis_anchor

            raw, info = read_regular(p, 32768, immutable=False)
            checkpoint = json.loads(raw)
            need(info.st_nlink == 1
                 and checkpoint['format'] == 'aeris-fresh-release-storage-anchor'
                 and checkpoint['version'] == 1 and checkpoint['candidateSHA256'] == SELECTED
                 and checkpoint['APK_SHA256'] == manifest['native']['APK_SHA256']
                 and checkpoint['nativeSourceSHA256'] == manifest['native']['sourceSHA256']
                 and checkpoint['genesisAuthorizationSHA256'] == genesis_anchor()['authorizationSHA256']
                 and checkpoint['authorityRestorable'] is False, 'A9_ORIGINAL_STORAGE_ANCHOR')
            storage = str(p), sha(raw)
        else:
            storage = str(p), '0' * 64
    from aeris_runtime.integrated_release import roles
    selected_row = roles()[role]
    if selected_row['driver'] in ('owner', 'observe') and dispatchable:
        from aeris_runtime.acceptance_rc01 import require_prerequisites
        need(args.image and re.fullmatch(r'sha256:[a-f0-9]{64}', args.image), 'A9_EXACT_IMAGE')
        image = subprocess.run(['docker', 'image', 'inspect', args.image, '--format', '{{.Id}}'],
                               capture_output=True, text=True, timeout=5, check=True).stdout.strip()
        need(image == args.image, 'A9_EXACT_LOCAL_IMAGE')
        if selected_row['driver'] == 'owner':
            require_prerequisites(selected_row['kind'], args.gate_proof, manifest, SELECTED)
    old_fault = None
    if selected_row['driver'] == 'observe':
        prior = REPO / 'evidence/betarc01' / roles()['ap-reboot']['slot'] / 'reports/owner-terminal.json'
        if dispatchable:
            original, info = read_regular(prior, 32768, immutable=False)
            need(info.st_nlink == 1, 'INTEGRATED02_FAULT_ORIGINAL')
            old_fault = str(prior), sha(original)
        else:
            old_fault = str(prior), '0' * 64
    accepted_short = None
    if role == 'integrated':
        if dispatchable:
            from aeris_runtime.mission16 import verify_short
            path = REPO / 'evidence/betarc01/reports/native-e2e01r4-short-acceptance.json'
            original, info = read_regular(path, 32768, immutable=False)
            need(info.st_nlink == 1, 'INTEGRATED02_ORIGINAL_SHORT_RECEIPT')
            accepted_short = str(path), sha(original)
            verify_short(*accepted_short, manifest, SELECTED, REPO)
        else:
            accepted_short = str(REPO / 'evidence/betarc01/reports/native-e2e01r4-short-acceptance.json'), '0' * 64
    return {'node': node, 'storage': storage, 'image': args.image or ('sha256:' + '0' * 64),
            'gates': args.gate_proof, 'oldFault': old_fault, 'acceptedShort': accepted_short}


def installed_sdk(spec, *, first):
    proofs = {}
    for name, row in spec['prerequisites'].items():
        if name == 'avdIndex':
            continue
        path = Path(row['path'])
        need(path.is_absolute() and path.resolve() == path, 'A9_SDK_EXACT_PATH:' + name)
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, 'rb') as stream:
            before = os.fstat(stream.fileno())
            need(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and before.st_size > 0,
                 'A9_SDK_ORIGINAL:' + name)
            digest = hashlib.file_digest(stream, 'sha256').hexdigest()
            after = os.fstat(stream.fileno())
        identity = lambda info: (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)
        need(digest == row['sha256'] and identity(before) == identity(after) == identity(path.lstat()),
             'A9_SDK_SHA:' + name)
        proofs[name] = digest
    if first:
        with socket.socket() as console, socket.socket() as transport:
            console.bind(('127.0.0.1', 5582))
            transport.bind(('127.0.0.1', 5583))
    return proofs


def process_identity():
    result = subprocess.run(['/bin/ps', '-p', str(os.getpid()), '-o', 'lstart='],
                            stdin=subprocess.DEVNULL, capture_output=True, check=True, timeout=1)
    started = result.stdout.decode('ascii', 'strict').strip()
    need(0 < len(started) <= 64, 'A9_CURRENT_PROCESS_START')
    return {'pid': os.getpid(), 'start': started}


def report_original(path, value, limit):
    from aeris_runtime.metadata_campaign import _write_new_checked, disk_guard

    raw = canonical(value)
    need(path.parent == REPO / 'evidence/betarc01/reports' and not path.exists()
         and not any(p.is_symlink() for p in (path, *path.parents))
         and 0 < len(raw) <= limit, 'A9_AUTHORITY_PUBLICATION_SCOPE')
    disk_guard(REPO, limit)
    need(_write_new_checked(path, raw, limit) == raw, 'A9_AUTHORITY_READBACK')
    fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
    return {'path': str(path), 'bytes': len(raw), 'sha256': sha(raw)}


def authority_paths(role):
    from aeris_runtime.control_publications import PREFIX

    root = REPO / 'evidence/betarc01/reports'
    stem = root / (PREFIX + '-' + role)
    return {kind: Path(str(stem) + '-' + suffix + '.json') for kind, suffix in
            (('host', 'host01'), ('authorization', 'authorization01'),
             ('audit-handoff', 'audit-handoff'), ('audit-consumed', 'audit-consumed'))}


def build_publication(role, selected, previous, proofs, inputs, code_sha):
    from aeris_runtime.control_publications import authorization_document, authority_obligations
    from aeris_runtime.monitor import host_power
    from aeris_runtime.polygon_admission import control_context, exact_next

    exact_next(role, previous['completed'])
    ctx = control_context(role)
    rows = [o for o in authority_obligations(ctx) if o.role == role]
    paths = authority_paths(role)
    need({o.kind: REPO / o.path for o in rows} == paths, 'A9_SOURCE_AUTHORITY_PATHS')
    need(not any(p.exists() or p.is_symlink() for p in paths.values()), 'A9_ROLE_ORIGINALS_REQUIRE_ABSENCE')
    slot = dict(ctx.roles)[role]
    power = host_power()
    selected.fence.check_ingress()
    need(power['AC'] or power['batteryPercent'] >= 30, 'A9_POWER_RECHECK')
    document = {'format': 'aeris-betasim25-root-host-qualification', 'version': 1,
                'status': 'SOURCE_AND_HOST_SCREEN_ONLY_RUNTIME_GATES_STILL_REQUIRED',
                'candidateSHA256': SELECTED, 'role': role, 'slot': slot,
                'adminSourceSHA256': ctx.entry_sha, 'supervisorSHA256': code_sha,
                'producer': process_identity(), 'rolePlanSHA256': ctx.role_plan_sha,
                'selectedModuleOriginVerified': True, 'sourceIdentity': selected.source,
                'authorityRestorable': False, 'automaticRetry': False, 'flightAcceptance': False,
                'admission': {'diskWholeAdmitted': True, 'artifactWholeAdmitted': True,
                              'metadataSourceInventoryAdmitted': True,
                              'actualFreeBytes': shutil.disk_usage(REPO).free,
                              'scope': 'SOURCE_VERIFIED_FIFTEEN_ROLE_MILESTONE'},
                'hostPower': power, 'originalClosedPrefix': previous, 'proofs': proofs,
                'dispatchInputs': inputs}
    bounds = {o.kind: o.maximum for o in rows}
    raw = canonical(document)
    href = {'path': str(paths['host']), 'bytes': len(raw), 'sha256': sha(raw)}
    auth = authorization_document(SELECTED, role, slot, ctx.role_plan_sha, href)
    need(0 < len(raw) <= bounds['host'] and 0 < len(canonical(auth)) <= bounds['authorization'],
         'A9_AUTHORITY_DOCUMENT_BOUNDS')
    return paths, bounds, document, href, auth


def prepare(args, code_sha):
    from polygon_capsule import load, load_base

    os.environ.update(AERIS_REPOSITORY_ROOT=str(REPO), AERIS_CANDIDATE_DIR=str(launcher.BASE_PATH),
                      AERIS_CANDIDATE_SHA256=launcher.BASE)
    sys.path[:0] = [str(launcher.BASE_PATH / 'source'), str(REPO)]
    manifest = load_base(launcher.BASE_PATH)
    original = load(launcher.BUNDLE, SELECTED, launcher.BASE_PATH, manifest)
    seal, sources, policy_bytes, zip_allocated = original
    policy = ModuleType('zip_admission_policy')
    exec(compile(policy_bytes, str(launcher.BUNDLE) + '!/policy.py', 'exec', dont_inherit=True), vars(policy))
    need((A7/'emulator-spec.json').read_bytes()==(REPO/'planning/native-e2e01r3/runtime/emulator-spec.json').read_bytes()and (A7/'emulator-spec.json').stat().st_ino==(REPO/'planning/native-e2e01r3/runtime/emulator-spec.json').stat().st_ino and (A7/'emulator-spec.json').stat().st_dev==(REPO/'planning/native-e2e01r3/runtime/emulator-spec.json').stat().st_dev,'SHARED_UNUSED_PROFILE_SPEC_INODE')
    allocated = zip_allocated + launcher._engine_bootstrap_charge()
    result = {}

    def on_screen(role):
        from aeris_runtime.audit_receipt import preview_selected_runtime_receipt
        from aeris_runtime.avd_gate import rehearse, verify_selected_spec
        from aeris_runtime.integrated_release import config, roles
        from aeris_runtime.pipeline_contract import require_closed_contract
        from aeris_runtime.polygon_admission import current
        from aeris_runtime.product_runtime import WorkbenchRuntime
        from aeris_runtime.runtime_zip import current_predecessor, driver_ingress, inspect_driver

        selected = current()
        previous = current_predecessor(role)
        spec = REPO / config()['profileSpec']
        rows = roles()
        plan = [(name, rows[name]['slot']) for name in FIRST]
        need(plan == list(zip(FIRST, SLOTS, strict=True)), 'A9_EXACT_FIFTEEN_ROLE_PLAN')
        runtime = WorkbenchRuntime(launcher.BUNDLE, SELECTED,
            evidence=REPO / 'evidence/betarc01' / rows[role]['slot'],
            planning=REPO / 'planning/betarc01', spec=spec, seconds=rows[role]['seconds'])
        contract = require_closed_contract()
        audit = preview_selected_runtime_receipt(SELECTED)
        phase = importlib.import_module(ORIGINAL + '.history_phase').support_contract(
            runtime.manifest['productInputClosure'])
        need(phase['supported'] and phase['fixedAdministrativeAllocationProfile148KiB'],
             'A9_RETAINED_DIAGNOSTIC_CONTRACT')
        profile = rehearse(runtime) if role == FIRST[0] else verify_selected_spec(runtime)
        sdk = installed_sdk(runtime.spec, first=role == FIRST[0])
        drivers = {}
        for name in FIRST:
            inputs = role_inputs(name, runtime.manifest, args, dispatchable=name == role)
            argv = driver_args(name, rows[name], spec, inputs)
            if role == FIRST[0] or name == role:
                from contextlib import redirect_stdout
                from io import StringIO
                with redirect_stdout(StringIO()) as captured:
                    row = inspect_driver(name, launcher.BUNDLE, SELECTED, argv)
                checked = json.loads(captured.getvalue())
                need(checked['status'] == 'DRIVER_ARTIFACT_PATHS_VERIFIED'
                     and checked['candidateSHA256'] == SELECTED and checked['slot'] == rows[name]['slot']
                     and checked['candidateZIP'] == str(launcher.BUNDLE)
                     and checked['artifactCandidateDirectory'] == str(launcher.BASE_PATH)
                     and not checked['actorsStarted'] and not checked['slotCreated'],
                     'A9_DRIVER_READONLY_PREFLIGHT')
            else:
                row = driver_ingress(name, launcher.BUNDLE, SELECTED, argv)
            drivers[name] = row['programSHA256']
        dispatch = role_inputs(role, runtime.manifest, args, dispatchable=True)
        proofs = {'rolePrograms': drivers, 'auditSHA256': sha(canonical(audit)), 'SDK': sdk,
                  'profileSHA256': sha(canonical(profile)), 'contractSHA256': sha(canonical(contract)),
                  'diagnosticSHA256': sha(canonical(phase)), 'sixLocksVerified': True}
        path, bounds, host, href, auth = build_publication(role, selected, previous, proofs, dispatch, code_sha)
        result.update(host=host, authorizationSHA256=sha(canonical(auth)), registryPublished=False,
                      actorStarted=False, candidateSHA256=SELECTED)
        if args.execute:
            need(report_original(path['host'], host, bounds['host']) == href, 'A9_HOST_REF_CHANGED')
            ref = report_original(path['authorization'], auth, bounds['authorization'])
            need(ref['sha256'] == result['authorizationSHA256'], 'A9_AUTH_REF_CHANGED')
        raise Screened

    def no_writer(_):
        raise RuntimeError('A9_PUBLICATION_CANNOT_ACQUIRE_WRITER')

    with use_selected(launcher.BUNDLE, sources):
        from aeris_runtime.admission_supervisor import inspect
        from aeris_runtime.launch_namespace import retained_campaigns
        allocated += sum(row['artifactBytes'] for row in retained_campaigns())
        need(policy.ARTIFACT_CAP == 40 * 2**20 + 404 * 1024
             and policy.DIAGNOSTIC_AUTHORIZED is True
             and seal['diagnostic'] == {'additionalBytes': 148 * 1024, 'attempts': 1, 'slot': SLOTS[0]}
             and policy.RESERVE == 5 * 2**20 and policy.DIAGNOSTIC_GRANT == 148 * 1024
             and RAW_LIMIT + CONTROL_LIMIT + TERMINAL_LIMIT == policy.DIAGNOSTIC_GRANT,
             'A9_AUTHORIZED_BUDGET')
        try:
            refused = inspect(SELECTED, launcher.BASE_PATH, manifest, seal, sources, allocated, policy,
                              lambda: load(launcher.BUNDLE, SELECTED, launcher.BASE_PATH, manifest) == original,
                              writer_consumer=no_writer, writer_preflight=on_screen,
                              launcher=A7 / 'launcher.py', requested_role=args.role)
        except Screened:
            return result
    raise RuntimeError('A9_SOURCE_ADMISSION_REFUSED:' + json.dumps(refused, sort_keys=True))


def receive(role, host_sha, auth_sha, code_sha):
    """Consume only the documents published by the same supervisor PID."""
    path = REPO / 'evidence/betarc01/reports' / ('native-e2e01r4-' + role)
    host_path, auth_path = (Path(str(path) + '-' + n + '01.json') for n in ('host', 'authorization'))
    host_raw, host_info = read_regular(host_path, 8192, immutable=False)
    auth_raw, auth_info = read_regular(auth_path, 4096, immutable=False)
    host = json.loads(host_raw)
    need(host_info.st_nlink == auth_info.st_nlink == 1 and sha(host_raw) == host_sha
         and sha(auth_raw) == auth_sha and host['role'] == role
         and host['producer'] == process_identity() and host['candidateSHA256'] == SELECTED
         and host['supervisorSHA256'] == code_sha, 'A9_SUPERVISOR_PROCESS_AND_ORIGINALS')
    reference = {'path': str(auth_path), 'sha256': auth_sha}

    def dispatch(runtime, permit, audit):
        from aeris_runtime.integrated_release import roles
        from aeris_runtime.polygon_admission import REGISTRY, require_execution_scope
        from aeris_runtime.runtime_zip import dispatch_driver, driver_ingress
        from aeris_runtime.selected_history import require_consumed

        need(permit.registry == REPO / REGISTRY and permit.check() is permit
             and permit is require_execution_scope(role, SELECTED)
             and permit.selection.source == host['sourceIdentity'] and audit == require_consumed(role, SELECTED)
             and audit['rootPID'] == os.getpid() and audit['actorAuthorityGranted'] is False
             and not runtime.root.exists() and not runtime.root.is_symlink(), 'A9_LIVE_REGISTRY_AND_WRITER_JOIN')
        argv = driver_args(role, roles()[role], runtime.spec_path, host['dispatchInputs'], reference)
        original = driver_ingress(role, launcher.BUNDLE, SELECTED, argv)
        need(original['programSHA256'] == host['proofs']['rolePrograms'][role], 'A9_DISPATCH_SOURCE_DRIFT')
        os.environ.update(AERIS_H13_EXECUTION_AUTH=reference['path'], AERIS_H13_EXECUTION_SHA=auth_sha)
        dispatch_driver(role, launcher.BUNDLE, SELECTED, argv)

    result = launcher.run(launcher.BUNDLE, SELECTED, writer_authorization=reference,
                          on_received=dispatch, requested_role=role)
    need(result is None, 'A9_WRITER_RECEIVER_NOT_ENTERED:' + str(result))


def capture_paths():
    prefix = REPO / 'evidence/betarc01/reports/native-e2e01r4-supervisor'
    return {name: prefix.with_suffix('.' + name) for name in ('control', 'stdout', 'stderr', 'terminal')}


def capture_append(fd, data, maximum):
    before = os.fstat(fd)
    need(before.st_size + len(data) <= maximum, 'A9_CAPTURE_WRITE_BOUND')
    with memoryview(data) as view:
        offset = 0
        while offset < len(view):
            wrote = os.write(fd, view[offset:])
            need(wrote > 0, 'A9_CAPTURE_SHORT_WRITE')
            offset += wrote
    os.fsync(fd)
    after = os.fstat(fd)
    need(after.st_size == before.st_size + len(data) and after.st_blocks * 512 <= maximum
         and os.pread(fd, len(data), before.st_size) == data, 'A9_CAPTURE_READBACK')


def capture_open(path, *, create):
    need(not any(p.is_symlink() for p in (path, *path.parents)), 'A9_CAPTURE_NO_ALIAS')
    flags = os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_APPEND
    fd = os.open(path, flags | (os.O_CREAT | os.O_EXCL if create else 0), 0o600)
    info = os.fstat(fd)
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        os.close(fd)
        raise ValueError('A9_CAPTURE_REGULAR_SINGLE_LINK')
    return fd


def capture_rows(fd):
    info = os.fstat(fd)
    need(0 < info.st_size <= CONTROL_LIMIT and info.st_blocks * 512 <= CONTROL_LIMIT,
         'A9_CAPTURE_CONTROL_BOUND')
    raw = os.pread(fd, info.st_size, 0)
    rows = [json.loads(line) for line in raw.splitlines()]
    need(b''.join(map(canonical, rows)) == raw and all(r['candidateSHA256'] == SELECTED for r in rows),
         'A9_CAPTURE_CONTROL_ORIGINAL')
    return rows


def capture_prefix(rows, fds, count):
    need(len(rows) == 2 * count, 'A9_CAPTURE_PREVIOUS_EXIT_ZERO')
    offsets = dict(stdout=0, stderr=0)
    for (intent, done), role in zip(zip(rows[::2], rows[1::2]), FIRST[:count], strict=True):
        need((intent['kind'], done['kind'], intent['role'], done['role'], done['status']) ==
             ('intent', 'result', role, role, 'ROOT_EXIT0_TYPED_OUTPUT_NOT_ACCEPTANCE')
             and done['rootExit'] == 0 and done['captureComplete'] is True and intent['rawStart'] == offsets,
             'A9_CAPTURE_PREVIOUS_EXIT_ZERO')
        for label, offset in offsets.items():
            ref = done['raw'][label]
            need(ref['offset'] == offset and type(ref['bytes']) is int and 0 <= ref['bytes'] <= 4096,
                 'A9_CAPTURE_ORIGINAL_RANGE')
            raw = os.pread(fds[label], ref['bytes'], offset)
            need(len(raw) == ref['bytes'] and sha(raw) == ref['sha256'], 'A9_CAPTURE_ORIGINAL_RAW_SHA')
            offsets[label] += len(raw)
    need(all(os.fstat(fds[k]).st_size == size for k, size in offsets.items()), 'A9_CAPTURE_NO_TAIL_DRIFT')
    return offsets


def verify_capture_intent(fd, role, code_sha):
    path = capture_paths()['control']
    info, actual = os.fstat(fd), path.lstat()
    need(stat.S_ISREG(actual.st_mode) and info.st_nlink == actual.st_nlink == 1
         and (actual.st_dev, actual.st_ino) == (info.st_dev, info.st_ino),
         'A9_CAPTURE_INHERITED_ORIGINAL')
    row = capture_rows(fd)[-1]
    need(row['kind'] == 'intent' and row['role'] == role and row['supervisorSHA256'] == code_sha
         and row['controllerPID'] == os.getppid(), 'A9_CAPTURE_CURRENT_PARENT_INTENT')


def run_capture(args, code_sha):
    # The first pass creates no registry or role. The child repeats admission
    # with the original scope after the fixed capture files have been opened.
    ready = prepare(argparse.Namespace(**{**vars(args), 'execute': False}), code_sha)
    paths = capture_paths()
    need(not paths['terminal'].exists() and not paths['terminal'].is_symlink(), 'A9_CAPTURE_TERMINAL')
    first = args.role == FIRST[0]
    fds = {}
    try:
        fds['control'] = capture_open(paths['control'], create=first)
        fcntl.flock(fds['control'], fcntl.LOCK_EX | fcntl.LOCK_NB)
        for label in ('stdout', 'stderr'):
            fds[label] = capture_open(paths[label], create=first)
        fd = os.open(paths['control'].parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
        prior = [] if first else capture_rows(fds['control'])
        start = capture_prefix(prior, fds, FIRST.index(args.role))
        limit_seconds = 1200 if args.role == FIRST[-1] else 600
        command = [sys.executable, '-I', '-S', '-B', __file__, '--role', args.role,
                   '--sha256', SELECTED, '--supervisor-sha', code_sha,
                   '--publish-fd', str(fds['control'])]
        if args.image:
            command += ['--image', args.image]
        for item in args.gate_proof:
            command += ['--gate-proof', item]
        common = {'candidateSHA256': SELECTED, 'role': args.role, 'controllerPID': os.getpid(),
                  'supervisorSHA256': code_sha}
        intent = canonical({**common, 'kind': 'intent', 'rawStart': start, 'maximumSeconds': limit_seconds,
                            'argvSHA256': sha(canonical(command)),
                            'hostSourceScreenSHA256': sha(canonical(ready['host']))})
        capture_append(fds['control'], intent, CONTROL_LIMIT)
        streams = {label: bytearray() for label in start}
        deadline = time.monotonic() + limit_seconds
        failure = None
        eof = set()
        child = None
        try:
            from_context = {k: v for k, v in os.environ.items() if not k.startswith('PYTHON')}
            child = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE, cwd=REPO, env=from_context, pass_fds=(fds['control'],))
            with selectors.DefaultSelector() as sel:
                for label in start:
                    stream = getattr(child, label)
                    os.set_blocking(stream.fileno(), False)
                    sel.register(stream, selectors.EVENT_READ, label)
                while sel.get_map():
                    if time.monotonic() >= deadline:
                        raise TimeoutError('A9_OWNED_ROOT_TIMEOUT')
                    for key, _ in sel.select(.2):
                        label = key.data
                        used_other = sum(os.fstat(fds[k]).st_blocks * 512 for k in start if k != label)
                        room = RAW_LIMIT - used_other - os.fstat(fds[label]).st_size
                        need(room > 0, 'A9_RAW_CAPTURE_QUOTA_EOF_UNPROVED')
                        try:
                            block = os.read(key.fd, min(room, 8192))
                        except BlockingIOError:
                            continue
                        if not block:
                            eof.add(label)
                            sel.unregister(key.fileobj)
                            continue
                        capture_append(fds[label], block, RAW_LIMIT - used_other)
                        streams[label].extend(block)
            child.wait(timeout=5)
        except BaseException as error:
            failure = type(error).__name__ + ':' + str(error)[:256]
            if child is not None and child.poll() is None:
                child.send_signal(signal.SIGTERM)
                try:
                    child.wait(timeout=60)
                except subprocess.TimeoutExpired:
                    pass
        finally:
            if child is not None:
                child.stdout.close()
                child.stderr.close()
        code = None if child is None else child.poll()
        result = {**common, 'kind': 'result', 'rootPID': None if child is None else child.pid,
                  'rootExit': code, 'captureComplete': len(eof) == len(start), 'wrapperFailure': failure,
                  'raw': {k: {'offset': start[k], 'bytes': len(v), 'sha256': sha(v)} for k, v in streams.items()}}
        try:
            value = json.loads(streams['stdout'])
            typed = (type(value) is dict and 0 < len(streams['stdout']) <= 4096
                     and not streams['stderr'] and type(value.get('status')) is str
                     and 'FAIL' not in value['status'])
        except (ValueError, UnicodeError):
            typed = False
        passed = (code == 0 and failure is None and result['captureComplete'] and typed)
        result['status'] = 'ROOT_EXIT0_TYPED_OUTPUT_NOT_ACCEPTANCE' if passed else 'FAILED_STOP_NO_RETRY_NOT_ACCEPTANCE'
        if passed and len(intent) + len(canonical(result)) + len(streams['stdout']) > 2048:
            passed = False
            result.update(status='FAILED_STOP_NO_RETRY_NOT_ACCEPTANCE', wrapperFailure='A9_NORMAL_ADMIN_2K')
        if passed:
            capture_append(fds['control'], canonical(result), CONTROL_LIMIT)
        else:
            fds['terminal'] = capture_open(paths['terminal'], create=True)
            capture_append(fds['terminal'], canonical(result), TERMINAL_LIMIT)
            fd = os.open(paths['terminal'].parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0 if passed else 1
    finally:
        for fd in reversed(tuple(fds.values())):
            os.close(fd)


def main():
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    p.add_argument('--role', choices=FIRST, required=True)
    p.add_argument('--sha256', required=True)
    p.add_argument('--supervisor-sha', required=True)
    p.add_argument('--image')
    p.add_argument('--gate-proof', action='append', default=[])
    mode = p.add_mutually_exclusive_group()
    mode.add_argument('--execute', action='store_true')
    mode.add_argument('--publish-fd', type=int, help=argparse.SUPPRESS)
    mode.add_argument('--receive', nargs=2, metavar=('HOST_SHA', 'AUTH_SHA'), help=argparse.SUPPRESS)
    args = p.parse_args()
    code, info = read_regular(__file__, 32 * 1024, immutable=False)
    need(sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode
         and Path(__file__) == REPO / 'planning/betarc01/native-e2e01r4-supervisor.py'
         and info.st_nlink == 1 and sha(code) == args.supervisor_sha and args.sha256 == SELECTED,
         'A9_PINNED_SUPERVISOR_AND_CANDIDATE')
    need(len(args.gate_proof) <= 7 and all(0 < len(x) <= 4096 for x in args.gate_proof)
         and (args.role in ('polygon','corridor','link-loss','ap-reboot','ap-observation','native-restart','integrated') or (not args.image and not args.gate_proof)), 'A9_FINITE_DISPATCH_INPUTS')
    if args.receive:
        need(all(re.fullmatch(r'[a-f0-9]{64}', x) for x in args.receive), 'A9_AUTHORITY_SHA_SCHEMA')
        receive(args.role, *args.receive, args.supervisor_sha)
        return
    if args.execute:
        return run_capture(args, args.supervisor_sha)
    if args.publish_fd is not None:
        verify_capture_intent(args.publish_fd, args.role, args.supervisor_sha)
        os.close(args.publish_fd)
        args.execute = True
    result = prepare(args, args.supervisor_sha)
    if not args.execute:
        print(json.dumps(result, indent=2, sort_keys=True))
        return
    os.execv(sys.executable, [sys.executable, '-I', '-S', '-B', __file__, '--role', args.role,
            '--sha256', SELECTED, '--supervisor-sha', args.supervisor_sha,
            '--receive', sha(canonical(result['host'])), result['authorizationSHA256']])


if __name__ == '__main__':
    raise SystemExit(main())
