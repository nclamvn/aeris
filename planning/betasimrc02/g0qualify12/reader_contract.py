"""Cold genuine reader rehearsal. No subprocess, actor, profile or evidence writes.

One positive path registry is shared by the pre-owner and pre-Guardian/install
checks. Imported runner/replay origins are explicit, never guessed neighbours.
This proves source readers, not Android execution or successful installation.
"""
import ast
import hashlib
import inspect
import json
import os
import stat
from pathlib import Path
import sys
import types

from planning.betaandroid01.fresh import runner as protocol
from planning.betaandroid01.fresh import replay
from .bootstrap import admission, avd_gate, guarded_transport as adapter

ROOT = Path(__file__).resolve().parents[3]
SPEC = 'planning/betasimrc02/g0qualify12/fresh-emulator-spec.json'
RECEIVER = 'planning/betaandroid01/native/src/vn/rtr/aeris/mission/FreshRegistryReceiver17.java'
MODULES = (
    ('planning.betaandroid01.fresh.runner', 'planning/betaandroid01/fresh/runner.py'),
    ('planning.betaandroid01.fresh.replay', 'planning/betaandroid01/fresh/replay.py'),
    ('planning.betasimrc02.g0qualify12.bootstrap.admission',
     'planning/betasimrc02/g0qualify12/bootstrap/admission.py'),
    ('planning.betasimrc02.g0qualify12.bootstrap.avd_gate',
     'planning/betasimrc02/g0qualify12/bootstrap/avd_gate.py'),
    ('planning.betasimrc02.g0qualify12.bootstrap.guarded_transport',
     'planning/betasimrc02/g0qualify12/bootstrap/guarded_transport.py'),
    ('planning.betasimrc02.g0qualify12.reader_contract',
     'planning/betasimrc02/g0qualify12/reader_contract.py'),
)


def need(value, reason):
    if not value:
        raise ValueError('G3_READER_' + reason)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _path(repo, relative):
    need(type(relative) is str and not Path(relative).is_absolute()
         and '..' not in Path(relative).parts, 'RELATIVE_PATH')
    path = repo / relative
    need(not any(p.is_symlink() for p in [path, *path.parents]), 'NO_SOURCE_ALIAS')
    return path


def held_read(owner, path, maximum=131072):
    """Actual existing source_pin -> read_index, with no reader replacement.

    Kept as a small fault-test seam using real bounded files. Rehearsal supplies
    only the positive registry below, never a caller-provided extra read list.
    """
    repo = Path(owner.repo).absolute()
    path = Path(path).absolute()
    need(path.is_relative_to(repo), 'READ_OUTSIDE_REPOSITORY')
    relative = str(path.relative_to(repo))
    need(path == _path(repo, relative), 'READ_PATH')
    need(type(maximum) is int and 0 < maximum <= 131072, 'READ_BOUND')
    pins = owner.manifest['productSourceSHA256']
    need(relative in pins, 'UNDECLARED_READ:' + relative)
    raw = adapter.source_pin(owner, path)
    need(0 < len(raw) <= maximum, 'SOURCE_BOUND:' + relative)
    return raw


def _code_map(code):
    result = {}
    for child in code.co_consts:
        if isinstance(child, types.CodeType):
            result[(child.co_qualname, child.co_firstlineno)] = child
            result.update(_code_map(child))
    return result


def _authored_functions(module, tree):
    """Resolve every source-declared symbol; never omit foreign replacements.

    Dataclass generated methods are not source declarations. A contextmanager
    wrapper must retain the genuine standard-library wrapper code and exact
    original source body; arbitrary decorated replacements are not admitted.
    """
    import contextlib
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            entries = [(node, vars(module).get(node.name))]
        elif isinstance(node, ast.ClassDef):
            cls = vars(module).get(node.name)
            need(inspect.isclass(cls) and cls.__module__ == module.__name__,
                 'DECLARED_CLASS:' + node.name)
            entries = [(member, vars(cls).get(member.name)) for member in node.body
                       if isinstance(member, (ast.FunctionDef, ast.AsyncFunctionDef))]
        else:
            continue
        for declaration, function in entries:
            if isinstance(function, (classmethod, staticmethod)):
                function = function.__func__
            need(inspect.isfunction(function) and function.__module__ == module.__name__,
                 'DECLARED_FUNCTION:' + declaration.name)
            decorators = declaration.decorator_list
            if any(isinstance(d, ast.Name) and d.id == 'contextmanager' for d in decorators):
                original = getattr(function, '__wrapped__', None)
                expected_wrapper = contextlib.contextmanager(original) if inspect.isfunction(original) else None
                need(inspect.isfunction(original) and original.__module__ == module.__name__
                     and function.__code__ == expected_wrapper.__code__
                     and function.__code__.co_freevars == expected_wrapper.__code__.co_freevars
                     and function.__closure__ is not None
                     and len(function.__closure__) == len(expected_wrapper.__closure__)
                     and all(a.cell_contents is b.cell_contents for a, b in
                             zip(function.__closure__, expected_wrapper.__closure__)),
                     'GENUINE_CONTEXTMANAGER:' + declaration.name)
                function = original
            yield function


def _verify_loaded(module, name, path, raw):
    need(module is sys.modules.get(name) and module.__name__ == name,
         'EXACT_IMPORTED_MODULE:' + name)
    need(Path(module.__file__).absolute() == path
         and not any(p.is_symlink() for p in [path, *path.parents]),
         'MODULE_ORIGIN:' + name)
    filenames = {}
    checked = 0
    tree = ast.parse(raw)
    for function in _authored_functions(module, tree):
        code = function.__code__
        need(Path(code.co_filename).absolute() == path,
             'FUNCTION_ORIGIN:' + function.__qualname__)
        if code.co_filename not in filenames:
            filenames[code.co_filename] = _code_map(
                compile(raw, code.co_filename, 'exec', dont_inherit=True))
        expected = filenames[code.co_filename].get((code.co_qualname, code.co_firstlineno))
        need(expected == code, 'LOADED_CODE_SOURCE:' + function.__qualname__)
        checked += 1
    need(checked > 0, 'MODULE_NO_AUTHORED_READER_CODE:' + name)
    # Literal constants can otherwise diverge even while functions retain their
    # original code object. Expressions/calls are guarded by exact source and
    # explicit cross-module identities below, not claimed as fully evaluated.
    for statement in tree.body:
        if not isinstance(statement, ast.Assign) or len(statement.targets) != 1:
            continue
        target = statement.targets[0]
        if not isinstance(target, ast.Name):
            continue
        try:
            literal = ast.literal_eval(statement.value)
        except (ValueError, TypeError, SyntaxError):
            continue
        actual = vars(module).get(target.id)
        need(type(actual) is type(literal) and actual == literal,
             'MODULE_LITERAL_DRIFT:' + name + ':' + target.id)
    return checked



def _bootstrap_module_bytes(owner, path):
    """Bind loaded reader code before invoking that code to read any inputs.

    This minimal OS read is a trust bootstrap, followed by the actual
    source_pin/read_index rehearsal. It does not replace or mock those readers.
    """
    path = _path(Path(owner.repo), str(path.relative_to(owner.repo)))
    expected = owner.manifest['productSourceSHA256'].get(str(path.relative_to(owner.repo)))
    need(type(expected) is str, 'BOOTSTRAP_MODULE_NOT_HELD')
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, 'rb') as stream:
        before = os.fstat(stream.fileno())
        need(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
             and 0 < before.st_size <= 131072, 'BOOTSTRAP_MODULE_FILE_SCOPE')
        raw = stream.read(131073)
        after = os.fstat(stream.fileno())
    identity = lambda st: (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns)
    need(len(raw) == before.st_size and identity(before) == identity(after)
         == identity(path.lstat()) and sha(raw) == expected, 'BOOTSTRAP_MODULE_SOURCE_DRIFT')
    return raw

def rehearse(owner):
    """Read every selected source path before any owner/bootstrap/Guardian.

    Caller must already have validated the selected candidate. No new AVD
    config/index is required: the source-held spec is checked here, and the
    existing pre-Guardian verifier later checks the generated profile itself.
    """
    repo = Path(owner.repo).absolute()
    need(repo == ROOT and not any(p.is_symlink() for p in [repo, *repo.parents]),
         'EXACT_REPOSITORY')
    manifest = owner.manifest
    need(type(manifest) is dict and type(manifest.get('productSourceSHA256')) is dict
         and manifest['productSourceSHA256'] == manifest['productInputClosure']['pins'],
         'EXACT_SELECTED_INPUT_GRAPH')
    self_name = 'planning.betasimrc02.g0qualify12.reader_contract'
    self_path = _path(repo, 'planning/betasimrc02/g0qualify12/reader_contract.py')
    self_raw = _bootstrap_module_bytes(owner, self_path)
    _verify_loaded(sys.modules.get(self_name), self_name, self_path, self_raw)
    need(adapter.protocol is protocol and adapter.Contract is protocol.Contract
         and adapter.FreshInstallRunner is protocol.FreshInstallRunner
         and adapter.Original is protocol.Original and adapter.read_index is replay.read_index,
         'EXACT_READER_OBJECT_IDENTITIES')
    need(admission.SLOT == 'm3501' and admission.SECONDS == 180
         and admission.FRESH_ARTIFACT_CAP == 40 * 2**20
         and admission.FRESH_METADATA_CAP == 101 * 2**20,
         'UNCHANGED_SOURCE_GUARDS_NEW_SLOT')
    verified = {}
    for name, relative in MODULES:
        path = _path(repo, relative)
        raw = _bootstrap_module_bytes(owner, path)
        module = sys.modules.get(name)
        need(module is not None, 'MODULE_NOT_LOADED:' + name)
        verified[relative] = (raw, _verify_loaded(module, name, path, raw))
    rows = []
    for name, relative in MODULES:
        path = _path(repo, relative)
        raw = held_read(owner, path)
        original, count = verified[relative]
        need(raw == original, 'MODULE_CHANGED_BEFORE_REAL_READ:' + relative)
        rows.append({'path': relative, 'sha256': sha(raw), 'bytes': len(raw),
                     'verifiedAuthoredFunctions': count})
    # Runner's genuine dynamic TAR replay uses its own sibling. Validate that
    # exact path through the same real reader, not a fake local helper copy.
    dynamic = Path(protocol.__file__).absolute().with_name('replay.py')
    need(dynamic == _path(repo, 'planning/betaandroid01/fresh/replay.py'),
         'RUNNER_DYNAMIC_REPLAY_ORIGIN')
    need(sha(held_read(owner, dynamic)) == rows[1]['sha256'], 'RUNNER_REPLAY_SOURCE_JOIN')
    receiver = _path(repo, RECEIVER)
    receiver_raw = held_read(owner, receiver, 16384)
    adapter.verify_selected_receiver(owner)  # original native source reader
    need(manifest['native']['sourcePins'].get(RECEIVER) == sha(receiver_raw),
         'SELECTED_NATIVE_RECEIVER_SHA')
    spec_path = _path(repo, SPEC)
    need(Path(owner.spec_path).absolute() == spec_path, 'EXACT_NEW_SPEC_PATH')
    spec_raw = held_read(owner, spec_path)
    need(sha(spec_raw) == owner.specSHA256 and json.loads(spec_raw) == owner.spec,
         'EXACT_SELECTED_SPEC_BYTES')
    spec = owner.spec
    home = repo / '.local/betaintegrated01/betasim-g0-qualify12'
    need(spec['ANDROID_USER_HOME'] == str(home)
         and spec['AVD'] == str(home / 'avd/aeris-beta-m1.avd')
         and spec['argv'] == avd_gate.expected_argv(repo), 'NEW_PROFILE_SOURCE_IDENTITY')
    rows += [{'path': RECEIVER, 'sha256': sha(receiver_raw), 'bytes': len(receiver_raw)},
             {'path': SPEC, 'sha256': sha(spec_raw), 'bytes': len(spec_raw)}]
    return {'format': 'aeris-g3-genuine-source-reader-rehearsal', 'version': 1,
            'status': 'PASS_REAL_READERS_NOT_ANDROID_QUALIFICATION',
            'inputs': rows, 'actualSourcePinAndReadIndex': True,
            'loadedReaderSourceVerifiedBeforeUse': True,
            'moduleRegistrySelfBound': True,
            'runnerDynamicReplaySourceRead': True, 'selectedNativeReceiverRead': True,
            'profileSourceRead': True, 'profileFilesystemRequired': False,
            'actorStarted': False, 'executionAuthorized': False,
            'guardsChanged': False}
