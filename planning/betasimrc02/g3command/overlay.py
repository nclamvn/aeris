"""One-file proposed overlay, explicitly NOT an executable sealed candidate.

Every dependency remains in the SHA-checked immutable candidate. This loader is
only for actor-free replay with mock budgets and fake OS pipes.
"""
from pathlib import Path
import ast
import hashlib
import importlib.util
import json
import os
import sys

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
BASE_SHA = '535ff2a631b20d4c6c0943da6513961a17579bfc0791a9b38dab988c1a6b73da'
BASE = ROOT/'evidence/nativejournal17/candidates'/BASE_SHA
BEFORE = '2fa5459562ac3b6613c355544b2a9e6392867fbe9b80c785d95a4de8f3a48197'
AFTER = '7b03ee78af2dca044b9f63c6f5b9fcaeda7d82283ab4bbdc9c0a8e23d15f60df'
DEPENDENT_CLASSES = (
    ('aeris_runtime.application09', 'AndroidDomain09'),
    ('aeris_runtime.native17', 'AndroidDomain17'),
    ('aeris_runtime.g3_device', 'G3NativeDevice'),
    ('planning.betarc01.diagnostics.package_device01', 'ReadOnlyPackageDevice'),
)


def verify_mro(module):
    """Never silently replace modules while leaving cached old subclasses."""
    rows = {}
    for name, symbol in DEPENDENT_CLASSES:
        current = sys.modules.get(name)
        if current is None:
            continue
        cls = getattr(current, symbol)
        if (module.AndroidDevice not in cls.__mro__ or
                cls.command is not module.AndroidDevice.command or
                cls._command is not module.AndroidDevice._command):
            raise ValueError('MIXED_ANDROID_SUBCLASS:' + name + '.' + symbol)
        rows[name+'.'+symbol] = [v.__module__+'.'+v.__name__ for v in cls.__mro__]
    return rows


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def load_overlay():
    source = BASE/'source'
    original = (source/'aeris_runtime/android.py').read_bytes()
    changed = (HERE/'android.py').read_bytes()
    if (sha(original) != BEFORE or original.count(b'__name__in(') != 3 or
            changed != original.replace(b'__name__in(', b'__name__ in (') or
            sha(changed) != AFTER):
        raise ValueError('EXACT_THREE_TOKEN_DERIVATION')
    os.environ['AERIS_REPOSITORY_ROOT'] = str(ROOT)
    sys.dont_write_bytecode = True
    sys.path[:0] = [str(source), str(ROOT)]
    for name, module in tuple(sys.modules.items()):
        if name == 'aeris_runtime' or name.startswith('aeris_runtime.'):
            path = getattr(module, '__file__', None)
            allowed = HERE/'android.py' if name == 'aeris_runtime.android' else source
            if path is not None and not (Path(path).resolve() == allowed or
                                        Path(path).resolve().is_relative_to(allowed)):
                raise ValueError('FOREIGN_RUNTIME_ALREADY_LOADED:' + name)
    import aeris_runtime
    existing = sys.modules.get('aeris_runtime.android')
    if existing is None:
        spec = importlib.util.spec_from_file_location('aeris_runtime.android', HERE/'android.py')
        module = importlib.util.module_from_spec(spec)
        sys.modules['aeris_runtime.android'] = module
        spec.loader.exec_module(module)
        aeris_runtime.android = module
    else:
        module = existing
    if Path(module.__file__).resolve() != HERE/'android.py':
        raise ValueError('PATCH_ORIGIN')
    verify_mro(module)
    from aeris_runtime.candidate import load
    manifest = load(BASE, BASE_SHA)
    return module, manifest


def origin_proof():
    module, manifest = load_overlay()
    result = {}
    for name, value in sorted(sys.modules.items()):
        if name == 'aeris_runtime' or name.startswith('aeris_runtime.'):
            path = getattr(value, '__file__', None)
            if path:
                p = Path(path).resolve()
                expected_root = HERE if name == 'aeris_runtime.android' else BASE/'source'
                if not p.is_relative_to(expected_root):
                    raise ValueError('OVERLAY_DEPENDENCY_ORIGIN:' + name)
                result[name] = {'path': str(p.relative_to(ROOT)), 'sha256': sha(p.read_bytes())}
    return {'scope': 'PROPOSED_ONE_FILE_OVERLAY_NOT_SEALED_CANDIDATE',
            'baseCandidateSHA256': BASE_SHA, 'originalAndroidSHA256': BEFORE,
            'proposedAndroidSHA256': AFTER, 'tokenChanges': 3,
            'runtimeModules': result, 'dependentMRO': verify_mro(module),
            'actorsAuthorized': False}


def fresh_device_class():
    """Compile the selected adapter's exact nested class, not an invented proxy.

    Only class construction is executed. run_owned, its actor guards and any OS
    transport are NOT executed or bypassed by this test-only extraction.
    """
    load_overlay()
    import planning.betasimrc02.g3reader.bootstrap.guarded_transport as adapter
    from planning.betarc01.diagnostics.package_device01 import ReadOnlyPackageDevice
    path = ROOT/'planning/betasimrc02/g3reader/bootstrap/guarded_transport.py'
    manifest = json.loads((BASE/'candidate.json').read_bytes())
    raw = path.read_bytes()
    if sha(raw) != manifest['productInputClosure']['pins'][str(path.relative_to(ROOT))]:
        raise ValueError('SELECTED_FRESH_ADAPTER_SOURCE')
    tree = ast.parse(raw, filename=str(path))
    run = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'run_owned')
    cls = next(n for n in run.body if isinstance(n, ast.ClassDef) and n.name == 'Device')
    scope = dict(vars(adapter))
    scope['ReadOnlyPackageDevice'] = ReadOnlyPackageDevice
    exec(compile(ast.Module(body=[cls], type_ignores=[]), str(path), 'exec'), scope)
    Device = scope['Device']
    if Device.__name__ != 'Device' or Device.command is not sys.modules['aeris_runtime.android'].AndroidDevice.command:
        raise ValueError('GENUINE_FRESH_CLASS_INHERITS_PATCHED_COMMAND')
    return Device
