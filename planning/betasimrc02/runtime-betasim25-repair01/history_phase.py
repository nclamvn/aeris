"""Additional eligibility, not execution authority: one cold-history handoff.

Only the original finite Root source may move from cold checking to actors.
Preactor Python output is held before OS output; OS-derived child originals
remain in the original bounded history capture. Runtime stdio/caps are restored.
"""
from pathlib import Path
import argparse, ast, base64, hashlib, importlib, io, json, os, re, signal, stat, sys, threading, time, warnings
ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
PREACTOR_PYTHON_BYTES = 4096
PREACTOR_EMITTED_BYTES = 8192
MARKER_BYTES = 4096
PREACTOR_CONTAINER_BYTES = 32768
_ACTIVE: object = None
_OWNER_PID: int | None = None
_LOADED = Path(__file__).read_bytes()
if compile(_LOADED, __file__, 'exec', dont_inherit=True, optimize=sys.flags.optimize) != sys._getframe().f_code:
    raise RuntimeError('QUALIFY12_PHASE_LOADED_SOURCE_DRIFT')
BAD_ENV = ('PYTHONPROFILEIMPORTTIME', 'PYTHONVERBOSE', 'PYTHONWARNINGS', 'PYTHONSTARTUP', 'PYTHONINSPECT', 'PYTHONTRACEMALLOC', 'PYTHONFAULTHANDLER', 'PYTHONDEVMODE', 'PYTHONDEBUG', 'PYTHONIOENCODING')

def need(ok, name):
    if not ok:
        raise ValueError('QUALIFY12_PHASE_' + name)

def canonical(v):
    return (json.dumps(v, sort_keys=True, separators=(',', ':'), allow_nan=False) + '\n').encode()

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def _ambient():
    owned = _ACTIVE is not None and _ACTIVE.phase not in ('CONSUMED', 'RETIRED')
    out = _ACTIVE.original_out if owned else sys.stdout
    err = _ACTIVE.original_err if owned else sys.stderr
    reasons = []
    if any((os.environ.get(k) for k in BAD_ENV)):
        reasons.append('UNSUPPORTED_PYTHON_ENVIRONMENT')
    if sys.flags.verbose or sys.flags.inspect or sys.flags.dev_mode:
        reasons.append('UNSUPPORTED_PYTHON_FLAGS')
    if not sys.flags.isolated or not sys.flags.no_site:
        reasons.append('ROOT_AND_ADMIN_REQUIRE_ISOLATED_NO_SITE_STARTUP')
    if sys.gettrace() is not None or sys.getprofile() is not None:
        reasons.append('UNSUPPORTED_TRACE_OR_PROFILE_HOOK')
    if type(out) is not io.TextIOWrapper or type(err) is not io.TextIOWrapper:
        reasons.append('UNSUPPORTED_STDIO_WRITER')
    if owned:
        if sys.excepthook is not _ACTIVE.hooks['exception'] or threading.excepthook is not _ACTIVE.hooks['thread'] or sys.unraisablehook is not _ACTIVE.hooks['unraisable']:
            reasons.append('PREACTOR_EXCEPTION_HOOK_CHANGED')
    elif sys.excepthook is not sys.__excepthook__ or type(sys.__excepthook__).__name__ != 'builtin_function_or_method' or getattr(sys.__excepthook__, '__name__', None) != 'excepthook':
        reasons.append('UNSUPPORTED_EXCEPTION_HOOK')
    if warnings.showwarning is not warnings._showwarning_orig:
        reasons.append('UNSUPPORTED_WARNING_HOOK')
    if not owned and (threading.excepthook is not threading.__excepthook__ or sys.unraisablehook is not sys.__unraisablehook__):
        reasons.append('UNSUPPORTED_ASYNC_EXCEPTION_HOOK')
    if 'sitecustomize' in sys.modules or 'usercustomize' in sys.modules:
        reasons.append('UNSUPPORTED_STARTUP_CUSTOMIZATION')
    if owned and (sys.stdout is not _ACTIVE.out or sys.stderr is not _ACTIVE.err):
        reasons.append('PREACTOR_OUTPUT_SINK_CHANGED')
    return reasons

def _state_valid():
    if _ACTIVE is None:
        return _OWNER_PID is None
    if type(_ACTIVE) is not _Session or type(_OWNER_PID) is not int:
        return False
    s = _ACTIVE
    return s.root_pid == _OWNER_PID == os.getpid() and type(s.root_start) is int and (0 < s.root_start <= time.monotonic_ns()) and (s.thread == threading.get_ident()) and (s.phase in ('PRE_AUDIT', 'AUDIT_VALIDATED', 'AUDIT_VALIDATED', 'PUBLISHING_HANDOFF', 'CONSUMED', 'FAILED_PREACTOR', 'RETIRED')) and (type(s.original_out) is io.TextIOWrapper) and (type(s.original_err) is io.TextIOWrapper) and (type(s.out) is _Capture) and (type(s.err) is _Capture) and (s.out.session is s) and (s.err.session is s) and (s.out.label == 'stdout') and (s.err.label == 'stderr') and (type(s.output) is bytearray) and (len(s.output) <= PREACTOR_PYTHON_BYTES) and (type(s.output_seen) is int) and (len(s.output) <= s.output_seen < 2 ** 64)

def _known_pre_actor_writers(graph):
    names = ('entry.py', 'lifecycle.py', 'administrative.py', 'reader_contract.py')
    for name in names:
        path = HERE / name
        if graph.get('pins', {}).get(str(path.relative_to(ROOT))) != sha(path.read_bytes()):
            return False
        for node in ast.walk(ast.parse(path.read_bytes())):
            if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
                if node.value.id == 'sys' and node.attr in ('__stdout__', '__stderr__'):
                    return False
                if node.value.id == 'os' and node.attr in ('write', 'dup', 'dup2', 'system', 'execv', 'execve', 'posix_spawn'):
                    return False
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and (node.func.id in ('open', 'eval', 'exec')):
                if node.func.id in ('eval', 'exec'):
                    return False
                if node.args and isinstance(node.args[0], ast.Constant) and (node.args[0].value in (1, 2)):
                    return False
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name) and (node.func.value.id == 'subprocess') and (node.func.attr in ('Popen', 'run', 'check_output', 'check_call')):
                keywords = {x.arg: x.value for x in node.keywords}
                if not all((isinstance(keywords.get(k), ast.Attribute) and isinstance(keywords[k].value, ast.Name) and (keywords[k].value.id == 'subprocess') and (keywords[k].attr == 'PIPE') for k in ('stdout', 'stderr'))):
                    return False
    return True

def support_contract(graph):
    try:
        reasons = _ambient()
    except BaseException:
        reasons = ['UNSUPPORTED_MUTABLE_STATE_OR_SINK']
    if not _state_valid():
        reasons.append('OWNED_MUTABLE_STATE_IDENTITY')
    names = ('history_phase.py', 'entry.py', 'lifecycle.py', 'administrative.py', 'reader_contract.py','diagnostic_pack.py','typed_diagnostic.py','funding_scope.py','raw_arena.py','factored_control.py')
    for name in names:
        path = HERE / name
        relative = str(path.relative_to(ROOT))
        if not path.is_file() or path.is_symlink() or graph.get('pins', {}).get(relative) != sha(path.read_bytes()):
            reasons.append('UNHELD_PREACTOR_SOURCE:' + name)
    try:
        from .reader_contract import _verify_loaded
        _verify_loaded(sys.modules[__name__], __name__, Path(__file__), Path(__file__).read_bytes())
        executing=sys.modules.get('__main__')
        actual_file=getattr(executing,'__file__',None)
        root_module=executing if actual_file and Path(actual_file).resolve()==(HERE/'entry.py').resolve() else importlib.import_module(__package__+'.entry')
        _verify_loaded(root_module, root_module.__name__, HERE / 'entry.py', (HERE / 'entry.py').read_bytes())
        for node in ast.parse((HERE/'entry.py').read_bytes()).body:
            if isinstance(node,ast.FunctionDef):need(vars(root_module)[node.name].__globals__ is vars(root_module),'EXECUTING_ENTRY_GLOBALS_IDENTITY')
        for helper in ('lifecycle','administrative','reader_contract','diagnostic_pack','typed_diagnostic','funding_scope','raw_arena','factored_control'):
            module=importlib.import_module(__package__+'.'+helper)
            _verify_loaded(module,module.__name__,HERE/(helper+'.py'),(HERE/(helper+'.py')).read_bytes())
        if not _known_pre_actor_writers(graph):
            reasons.append('UNKNOWN_PREACTOR_OS_WRITER_OR_SUBPROCESS')
    except BaseException:
        reasons.append('LOADED_PREACTOR_FUNCTION_DRIFT')
    physical_profile=False
    if not reasons:
        try:
            from . import lifecycle,administrative
            storage=lifecycle.administrative_writer_profile()
            physical_profile=(storage['fixedOffset']is True and storage['singleWriterLock']is True and storage['filesystemBlockBytes']==4096 and storage['physicalBlockBytes']==4096 and storage['poisoned']is False and administrative.FAILURE_RESULT_PROFILE_BYTES==4096 and administrative.ORIGINAL_RESULT_HARD_BYTES==8192 and administrative.FAILURE_PROFILE_ALLOCATED_BYTES==144*1024)
        except BaseException:physical_profile=False
    typed_proof=None
    try:
        from .diagnostic_pack import typed_strings
        from .typed_diagnostic import lifecycle_terminal_profile_proof
        from .factored_control import bounds as control_bounds
        from . import administrative
        strings=typed_strings();bounds=control_bounds();terminal=lifecycle_terminal_profile_proof(strings,str(administrative.ARENA))
        need(bounds['wholeControlMaximumBytes']<=16384 and bounds['wholePhysicalMaximumBytes']==148*1024 and terminal['maximumWireBytes']<=4096,'TYPED_SCHEMA_WORST_PROFILE')
        typed_proof={'schema':bounds,'terminal':terminal}
    except BaseException:
        reasons.append('UNPROVED_TYPED_DIAGNOSTIC_PROFILE')
    return {'wholeControlPhysicalBytes':16384,'globalAndRoleRaw128KiB':True,'typedDiagnostic4KiBProfile':typed_proof is not None,'typedDiagnosticProfileSHA256':sha(canonical(typed_proof)),'format': 'aeris-betasim25-preactor-source-eligibility', 'version': 1, 'supported': not reasons, 'fixedAdministrativeAllocationProfile148KiB':physical_profile, 'reasons': reasons, 'sourceSHA256': sha(_LOADED), 'requiredRootAndAdminFlags': ['-I', '-S', '-B'], 'offlineAuditExecutedByRuntime':False, 'preactorEmittedBytes': PREACTOR_EMITTED_BYTES, 'preactorContainerBytes': PREACTOR_CONTAINER_BYTES, 'runtimeRawBytes': 131072, 'runtimeFailureBytes': 163840, 'historyFailureBytes': 32768, 'knownOSWritersSourceChecked': not any(('WRITER' in x for x in reasons)), 'originalAuthorizationSchemaUnchanged': True, 'actorAuthorityGranted': False}

def _read_marker(path):
    need(not any((q.is_symlink() for q in [path, *path.parents])), 'MARKER_NO_ALIAS')
    fd = os.open(path, os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0))
    with os.fdopen(fd, 'rb') as stream:
        before = os.fstat(stream.fileno())
        need(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and (0 < before.st_size <= MARKER_BYTES) and (before.st_blocks * 512 <= MARKER_BYTES), 'MARKER_REGULAR4K')
        raw = stream.read(MARKER_BYTES + 1)
        after = os.fstat(stream.fileno())
    key = lambda x: (x.st_dev, x.st_ino, x.st_mode, x.st_nlink, x.st_size, x.st_mtime_ns, x.st_ctime_ns)
    need(key(before) == key(after) and len(raw) == before.st_size, 'MARKER_STABLE_ORIGINAL')
    value = json.loads(raw)
    need(canonical(value) == raw, 'MARKER_CANONICAL_ORIGINAL')
    return (raw, value)

def child_environment():
    return {**{k: v for k, v in os.environ.items() if not k.startswith('PYTHON')}, 'PYTHONDONTWRITEBYTECODE': '1'}

class _Capture:

    def __init__(self, session, label, original):
        self.session = session
        self.label = label
        self.original = original
        self.encoding = original.encoding
        self.errors = original.errors
        self.buffer = self

    def write(self, value):
        need(type(value) in (str, bytes), 'UNKNOWN_PYTHON_OUTPUT_TYPE')
        raw = value.encode(self.encoding, self.errors) if type(value) is str else value
        s = self.session
        s.output_seen += len(raw)
        s.output_sha.update(raw)
        left = max(0, PREACTOR_PYTHON_BYTES - len(s.output))
        s.output.extend(raw[:left])
        s.stream_seen[self.label] += len(raw)
        s.stream_sha[self.label].update(raw)
        s.stream_output[self.label].extend(raw[:left])
        if len(raw) > left:
            s.output_complete = False
            raise ValueError('QUALIFY12_PHASE_PREACTOR_OUTPUT_UNSUPPORTED_BEFORE_OS_WRITE')
        return len(value)

    def flush(self):
        return None

    def isatty(self):
        return False

    def fileno(self):
        raise ValueError('QUALIFY12_PHASE_UNDECLARED_PREACTOR_FD_WRITER')

class _Session:

    def __init__(self, role, candidate):
        global _OWNER_PID
        need(_OWNER_PID != os.getpid(), 'ONE_ROOT_SESSION_NO_REENTRY')
        need(threading.current_thread() is threading.main_thread(), 'ROOT_MAIN_THREAD')
        need(type(role) is str and re.fullmatch('[a-z][a-z0-9-]{0,63}', role) and (type(candidate) is str) and re.fullmatch('[a-f0-9]{64}', candidate), 'PRIMITIVE_IDENTITY')
        need(not _ambient(), 'UNSUPPORTED_ROOT_ENVIRONMENT')
        _OWNER_PID = os.getpid()
        self.role = role
        self.candidate = candidate
        self.root_pid = os.getpid()
        self.root_start = time.monotonic_ns()
        self.thread = threading.get_ident()
        self.phase = 'PRE_AUDIT'
        self.graph = None
        self.child = None
        self.retirement = None
        self.history_ref = None
        self.output = bytearray()
        self.output_seen = 0
        self.output_sha = hashlib.sha256()
        self.output_complete = True
        self.stream_output = {k: bytearray() for k in ('stdout', 'stderr')}
        self.stream_seen = {k: 0 for k in self.stream_output}
        self.stream_sha = {k: hashlib.sha256() for k in self.stream_output}
        from aeris_runtime.audit_receipt import boundary_contract
        self.audit_code_paths={str(ROOT/name)for name in boundary_contract()['auditOnlyInputs']}|{str(ROOT/'planning/betasimrc02/g3gate/gate.py'),str(HERE/'offline_audit.py')}
        self.original_out = sys.stdout
        self.original_err = sys.stderr
        self.out = _Capture(self, 'stdout', self.original_out)
        self.err = _Capture(self, 'stderr', self.original_err)
        self.signals = {}
        self.audit_active = True
        self.async_failure = False
        self.consumption_published = False
        self.original_hooks = (sys.excepthook, threading.excepthook, sys.unraisablehook)
        self.hooks = {'exception': self._exception, 'thread': self._thread_exception, 'unraisable': self._unraisable}

    def enter(self):
        global _ACTIVE
        need(_ACTIVE is None, 'ONE_ACTIVE_ROOT')
        _ACTIVE = self
        sys.stdout = self.out
        sys.stderr = self.err
        sys.excepthook = self.hooks['exception']
        threading.excepthook = self.hooks['thread']
        sys.unraisablehook = self.hooks['unraisable']
        for sig in (signal.SIGTERM, signal.SIGINT):
            self.signals[sig] = signal.getsignal(sig)
            signal.signal(sig, self._cancel)
        sys.addaudithook(self._audit)
        return self

    def _exception(self, kind, value, tb):
        self.async_failure = True

    def _thread_exception(self, args):
        self.async_failure = True

    def _unraisable(self, args):
        self.async_failure = True

    def _cancel(self, sig, frame):
        raise InterruptedError('QUALIFY12_PREACTOR_TERMINATED:' + str(sig))

    def check(self):
        need(os.getpid() == self.root_pid and threading.get_ident() == self.thread, 'ROOT_PID_THREAD')
        need(not _ambient() and (not self.async_failure), 'OUTPUT_WRITER_OR_HOOK_CHANGED')

    def _audit(self, event, args):
        if not self.audit_active:
            return
        if event=='exec'and args and hasattr(args[0],'co_filename'):
            need(str(Path(args[0].co_filename).absolute())not in self.audit_code_paths,'AUDIT_IMPLEMENTATION_CANNOT_EXECUTE_IN_RUNTIME')
        if event == 'subprocess.Popen':
            argv = args[1]
            argv = list(argv) if type(argv) in (tuple, list) else [argv]
            need(not any(type(x)is str and str(Path(x).absolute())in self.audit_code_paths for x in argv),'AUDIT_SUBPROCESS_FORBIDDEN_IN_RUNTIME')
            if self.phase=='CONSUMED':return
            readonly = argv in (['/bin/ps', '-axo', 'pid=,ppid=,command='], ['/bin/ps', '-axo', 'pid=,command=']) or (len(argv) == 2 and argv[1] == '--version' and (Path(str(argv[0])).name in ('node', 'python3', 'python3.14')))
            need(readonly, 'PREACTOR_RUNTIME_PROCESS_FORBIDDEN')
        elif event in ('socket.connect', 'socket.bind', 'socket.sendto') and self.phase != 'CONSUMED':
            need(False, 'PREACTOR_NETWORK_ACTOR_FORBIDDEN')
        elif event in ('os.system', 'os.exec', 'os.posix_spawn') and self.phase != 'CONSUMED':
            need(False, 'PREACTOR_UNDECLARED_EXECUTION')
        elif event == 'os.mkdir' and self.phase != 'CONSUMED':
            p = Path(args[0]).absolute()
            need(not p.is_relative_to(ROOT / '.local'), 'PROFILE_CREATION_BEFORE_HANDOFF')
            if self.graph is not None:
                from aeris_runtime.integrated_release import roles
                case = ROOT / 'evidence/betarc01' / roles()[self.role]['slot']
                need(not p.is_relative_to(case), 'CASE_CREATION_BEFORE_HANDOFF')

    def bind(self, graph):
        self.check()
        need(self.phase == 'PRE_AUDIT' and self.graph is None, 'SOURCE_BIND_ONCE')
        proof = support_contract(graph)
        need(proof['supported'], 'SOURCE_PROFILE_UNSUPPORTED_ADDITIVE_FORECAST_REQUIRED')
        from aeris_runtime.integrated_release import roles
        need(self.role in roles(), 'DECLARED_ROLE')
        self.graph = graph

    def verify_audit(self):
        self.check();need(self.phase=='PRE_AUDIT','ONE_AUDIT_RECEIPT_BINDING')
        from aeris_runtime.audit_receipt import require_runtime_receipt
        binding=require_runtime_receipt();need(binding['candidateSHA256']==self.candidate and binding['scope']=='AS_OF_AUDIT'and binding['actorsAuthorized']is False,'CURRENT_RECEIPT_BINDING_NOT_AUTHORITY')
        self.audit_binding=binding;self.history_ref=binding['receiptRef'];self.phase='AUDIT_VALIDATED';return binding

    def child_started(self,pid):
        raise ValueError('NO_HISTORICAL_CHILD_IN_DEPLOYED_RUNTIME')

    def history_success(self,*args):
        raise ValueError('NO_NESTED_HISTORY_PASS_IN_DEPLOYED_RUNTIME')

    def history_failed(self):
        need(self.phase in ('PRE_AUDIT', 'AUDIT_VALIDATED', 'AUDIT_VALIDATED'), 'HISTORY_FAILURE_PHASE')
        self.phase = 'FAILED_PREACTOR'

    def marker_paths(self):
        stem = 'betasim25-repair01-' + self.role + '-audit-'
        home = ROOT / 'evidence/betarc01/reports'
        return (home / (stem + 'handoff.json'), home / (stem + 'consumed.json'))

    def _publish(self, path, value):
        from .early_epoch import check_ingress
        check_ingress()
        raw = canonical(value)
        need(len(raw) <= MARKER_BYTES and (not any((p.is_symlink() for p in [path, *path.parents]))) and (not path.exists()), 'EXCLUSIVE_MARKER4K_NO_RETRY')
        from aeris_runtime.metadata_campaign import disk_guard
        disk_guard(ROOT, MARKER_BYTES)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
            need(os.fstat(stream.fileno()).st_blocks * 512 <= MARKER_BYTES, 'MARKER_PHYSICAL4K')
        fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
        return {'path': str(path.relative_to(ROOT)), 'bytes': len(raw), 'sha256': sha(raw)}

    def consume(self):
        self.check()
        need(self.phase == 'AUDIT_VALIDATED' and self.output_seen == 0 and getattr(self,'audit_binding',None)is not None, 'VALID_RECEIPT_BEFORE_PROVISION')
        from aeris_runtime.pipeline_contract import require_closed_contract
        from aeris_runtime.integrated_release import roles
        source = require_closed_contract()['sourcePinsSHA256']
        slot = roles()[self.role]['slot']
        handoff, consumed = self.marker_paths()
        doc = {'format': 'aeris-betasim25-audit-handoff', 'version': 1, 'role': self.role, 'slot': slot, 'candidateSHA256': self.candidate, 'sourcePinsSHA256': source, 'rootPID': self.root_pid, 'rootStartedHostNs': self.root_start, 'auditReceiptRef':self.history_ref,'auditReceiptBinding':self.audit_binding, 'helperSHA256': sha(_LOADED), 'actorAuthorityGranted': False}
        self.phase = 'PUBLISHING_HANDOFF'
        self.handoff_raw = canonical(doc)
        ref = self._publish(handoff, doc)
        need(_read_marker(handoff)[0] == self.handoff_raw and sha(self.handoff_raw) == ref['sha256'], 'HANDOFF_ORIGINAL_READBACK')
        marker = {'format': 'aeris-betasim25-audit-consumed', 'version': 1, 'role': self.role, 'slot': slot, 'candidateSHA256': self.candidate, 'sourcePinsSHA256': source, 'rootPID': self.root_pid, 'rootStartedHostNs': self.root_start, 'handoffRef': ref, 'actorAuthorityGranted': False}
        self.consumed_raw = canonical(marker)
        self._publish(consumed, marker)
        self.consumption_published = True
        need(_read_marker(consumed)[0] == self.consumed_raw, 'CONSUMPTION_ORIGINAL_READBACK')
        self.check()
        self.phase = 'CONSUMED'
        self.restore()
        return marker

    def restore(self):
        if sys.stdout is self.out:
            sys.stdout = self.original_out
        if sys.stderr is self.err:
            sys.stderr = self.original_err
        for sig, handler in self.signals.items():
            signal.signal(sig, handler)
        sys.excepthook, threading.excepthook, sys.unraisablehook = self.original_hooks

    def fail(self, error):
        self.phase = 'FAILED_PREACTOR'
        frames = []
        tb = error.__traceback__
        count = 0
        while tb is not None and count < 64:
            if len(frames) < 4:
                frames.append({'codeSHA256': sha(tb.tb_frame.f_code.co_code), 'line': tb.tb_lineno})
            count += 1
            tb = tb.tb_next
        cls = type(error).__name__
        cls = cls if type(cls) is str and re.fullmatch('[A-Za-z_][A-Za-z0-9_]{0,63}', cls) else 'UNCLASSIFIED'
        args = BaseException.args.__get__(error)
        message = args[0] if type(args) is tuple and len(args) == 1 and (type(args[0]) is str) else None
        message_raw = None if message is None else message.encode('utf-8', 'surrogatepass')
        cause = None if message_raw is None else {'prefixBase64': base64.b64encode(message_raw[:128]).decode(), 'originalBytes': len(message_raw), 'sha256': sha(message_raw), 'prefixIsComplete': len(message_raw) <= 128}
        value = {'format': 'aeris-betasim25-preactor-failure', 'version': 1, 'role': self.role, 'candidateSHA256': self.candidate, 'rootPID': self.root_pid, 'rootStartedHostNs': self.root_start, 'helperSHA256': sha(_LOADED), 'exceptionClass': cls, 'cause': cause, 'sourceFrames': frames, 'sourceFramesComplete': tb is None and count <= 4, 'capturedPythonOutput': {'observedBytes': self.output_seen, 'observedSHA256': self.output_sha.hexdigest(), 'prefixComplete': self.output_complete, 'streams': {k: {'base64': base64.b64encode(v).decode(), 'observedBytes': self.stream_seen[k], 'observedSHA256': self.stream_sha[k].hexdigest()} for k, v in self.stream_output.items()}}, 'offlineAuditExecutedByRuntime':False,'auditReceiptValidated':getattr(self,'audit_binding',None)is not None, 'consumptionMarkerCreated': self.consumption_published, 'actorsAuthorized': False, 'runtimeHandoffReached': False}
        raw = canonical(value)
        need(len(raw) <= PREACTOR_EMITTED_BYTES, 'PRE_OS_FORMATTED_ERROR_BOUND')
        self.original_err.buffer.write(raw)
        self.original_err.buffer.flush()
        return 70

def _fallback(s):
    streams = []
    for key in ('stdout', 'stderr'):
        item = b'"' + key.encode() + b'":{"base64":"' + base64.b64encode(s.stream_output[key]) + b'","observedBytes":' + str(s.stream_seen[key]).encode() + b',"observedSHA256":"' + s.stream_sha[key].hexdigest().encode() + b'"}'
        streams.append(item)
    raw = b'{"format":"aeris-betasim25-preactor-handler-uncertain","version":1,"role":"' + s.role.encode('ascii') + b'","candidateSHA256":"' + s.candidate.encode('ascii') + b'","rootPID":' + str(s.root_pid).encode() + b',"rootStartedHostNs":' + str(s.root_start).encode() + b',"helperSHA256":"' + sha(_LOADED).encode() + b'","capturedPythonOutput":{"observedBytes":' + str(s.output_seen).encode() + b',"observedSHA256":"' + s.output_sha.hexdigest().encode() + b'","prefixComplete":' + (b'true' if s.output_complete else b'false') + b',"streams":{' + b','.join(streams) + b'}},"actorsAuthorized":false,"runtimeHandoffReached":false}\n'
    need(len(raw) <= PREACTOR_EMITTED_BYTES, 'FALLBACK_PRE_OS_BOUND')
    return raw

def session():
    need(_ACTIVE is not None, 'ROOT_PRIVATE_SESSION_REQUIRED')
    return _ACTIVE

def require_consumed(role, candidate):
    s = session()
    need(s.phase == 'CONSUMED' and s.role == role and (s.candidate == candidate) and (s.root_pid == os.getpid()), 'DURABLE_HANDOFF_BEFORE_RUNTIME')
    handoff, consumed = s.marker_paths()
    h_raw, h = _read_marker(handoff)
    c_raw, c = _read_marker(consumed)
    need(h_raw == s.handoff_raw and c_raw == s.consumed_raw, 'EXACT_ORIGINAL_HANDOFF_CONSUMPTION')
    need(h['rootPID'] == c['rootPID'] == os.getpid() and h['rootStartedHostNs'] == c['rootStartedHostNs'] == s.root_start and (c['handoffRef']['sha256'] == sha(h_raw)) and (h['role'] == c['role'] == role) and (h['candidateSHA256'] == c['candidateSHA256'] == candidate) and (h['helperSHA256'] == sha(_LOADED)), 'ROOT_PROCESS_MARKER_JOIN')
    return c

def run_root(callback):
    p = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    p.add_argument('--role', required=True)
    p.add_argument('--candidate-sha', required=True)
    a, _ = p.parse_known_args()
    s = _Session(a.role, a.candidate_sha).enter()
    try:
        import types
        path = HERE / 'entry.py'
        compiled = compile(path.read_bytes(), str(path), 'exec', dont_inherit=True, optimize=sys.flags.optimize)
        expected = next((x for x in compiled.co_consts if isinstance(x, types.CodeType) and x.co_name == 'owned__main'))
        executing=sys.modules.get('__main__');actual_file=getattr(executing,'__file__',None)
        owner=executing if actual_file and Path(actual_file).resolve()==path.resolve() else importlib.import_module(__package__+'.entry')
        need(callback is vars(owner).get('owned__main')and callback.__globals__ is vars(owner),'EXECUTING_ROOT_CALLBACK_GLOBALS')
        need(callback.__code__ == expected and callback.__defaults__ is None and (callback.__closure__ is None), 'LOADED_ROOT_CALLBACK_SOURCE')
        callback()
        need(s.phase == 'CONSUMED', 'NO_RUNTIME_WITHOUT_HANDOFF')
        return 0
    except BaseException as error:
        if s.phase == 'CONSUMED':
            s.restore()
            raise
        try:
            return s.fail(error)
        except BaseException:
            try:
                s.original_err.buffer.write(_fallback(s))
                s.original_err.buffer.flush()
            except BaseException:
                pass
            return 71
    finally:
        if s.phase != 'CONSUMED':
            s.restore()
            s.audit_active = False
