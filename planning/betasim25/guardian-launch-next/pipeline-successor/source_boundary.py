"""Evaluate the original writer predicates over a sealed ZIP/disk source union."""

from contextlib import contextmanager
import hashlib
import importlib
import json
from pathlib import Path
import sys
from types import CodeType, FunctionType, ModuleType

MODULE = 'aeris_runtime.pipeline_contract'
SOURCE = 'aeris_runtime/pipeline_contract.py'
SOURCE_SUFFIXES = {'.py', '.json', '.txt', '.parm'}
PIN_NAME = 'pipeline-writer-pins.json'
CAP_PREDICATES = {
    'candidate': (('artifact_cap_admitted',),),
    'emulator': (('_caps',),),
    'host_health': (('_inventory_counters',),),
    'lifecycle': (('Lifecycle', '_proof_capacity'),),
    'monitor': (('ResourceMonitor', '_caps'),),
    'preview10': (('preview',), ('_artifact_admitted',)),
}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def adapt(raw):
    """Only the source readers and contract seal change. Keep all predicates."""
    edits = (
        ("PINS=PACKAGE_ROOT/'assets/pipeline-writer-pins.json'", 'PINS=writer_seal'),
        (" for p in sorted(Path(root).rglob('*.py')):\n"
         "  if '__pycache__'in p.parts:continue\n"
         "  raw=p.read_bytes();module='aeris_runtime/'+str(p.relative_to(root));tree=ast.parse(raw)",
         " for module,raw in source_records(root, python_only=True):\n"
         "  tree=ast.parse(raw)"),
        ("  module=importlib.import_module('aeris_runtime.'+name);path=PACKAGE_ROOT/(name+'.py')\n"
         "  if Path(module.__file__).resolve()!=path.resolve()or path.is_symlink():raise ValueError('ARTIFACT_CAP_MODULE_SOURCE_ORIGIN')\n"
         "  raw=path.read_bytes();return module,ast.parse(raw),hashlib.sha256(raw).hexdigest()",
         "  module=importlib.import_module('aeris_runtime.'+name);raw=module_original(module, name)\n"
         "  return module,ast.parse(raw),hashlib.sha256(raw).hexdigest()"),
        ("  module=importlib.import_module('aeris_runtime.'+name);path=PACKAGE_ROOT/(name+'.py');raw=path.read_bytes();tree=ast.parse(raw);fn=",
         "  module=importlib.import_module('aeris_runtime.'+name);raw=module_original(module, name);tree=ast.parse(raw);fn="),
        ("if Path(module.__file__).resolve()!=path.resolve()or path.is_symlink()or len(imports)!=1:",
         "if len(imports)!=1:"),
        (" return {'aeris_runtime/'+str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest()for p in sorted(root.rglob('*'))if p.is_file()and p.suffix in('.py','.json','.txt','.parm')and p.name!='pipeline-writer-pins.json'and '__pycache__'not in p.parts}",
         " return {key:hashlib.sha256(raw).hexdigest() for key,raw in source_records(root)}"),
    )
    for before, after in edits:
        token = before.encode()
        need(raw.count(token) == 1, 'ZIP_PIPELINE_EXACT_ORIGINAL_READER')
        raw = raw.replace(token, after.encode())
    return raw


class Sources:
    def __init__(self, base, base_pins, zip_pins, finder):
        self.root = base / 'source'
        self.finder = finder
        self.disk_pins = dict(base_pins)
        self.zip_pins = {key: digest for key, digest in zip_pins.items() if key.startswith('aeris_runtime/')}
        need(set(self.zip_pins) == set(finder.modules.values()), 'ZIP_PIPELINE_EXACT_ARCHIVE_MAP')
        self.payload = {key: finder.members[key] for key in self.zip_pins}
        self.adapted = adapt(self.disk(SOURCE))

    def disk(self, key):
        from aeris_runtime.handoff_registry import _read

        path = self.root / key
        raw = _read(path, 2 * 1024**2)
        need(sha(raw) == self.disk_pins.get(key) and not path.stat().st_mode & 0o222,
             'ZIP_PIPELINE_FROZEN_SOURCE:' + key)
        return raw

    def zip_bytes(self, key):
        raw = self.payload[key]
        need(sha(raw) == self.zip_pins[key] and self.finder.members[key] == raw,
             'ZIP_PIPELINE_MEMBER_SHA:' + key)
        return raw

    def records(self, root, *, python_only=False):
        need(Path(root) == self.root / 'aeris_runtime', 'ZIP_PIPELINE_EXACT_SOURCE_ROOT')
        suffixes = {'.py'} if python_only else SOURCE_SUFFIXES
        def included(path):
            return path.suffix in suffixes and path.name != PIN_NAME and '__pycache__' not in path.parts
        disk = {p.relative_to(self.root).as_posix() for p in root.rglob('*') if included(p)}
        expected = {key for key in self.disk_pins if key.startswith('aeris_runtime/') and included(Path(key))}
        need(disk == expected, 'ZIP_PIPELINE_FROZEN_CATALOGUE_DRIFT')
        for key in sorted(expected | {key for key in self.zip_pins if included(Path(key))}):
            if key == SOURCE:
                yield key, self.adapted
            elif key in self.zip_pins:
                yield key, self.zip_bytes(key)
            else:
                yield key, self.disk(key)

    def module_original(self, module, name):
        key = 'aeris_runtime/' + name + '.py'
        need(module is sys.modules['aeris_runtime.' + name], 'ZIP_PIPELINE_MODULE_REGISTRATION')
        if key in self.zip_pins:
            need(self.finder.receipt().get(key) == self.zip_pins[key], 'ZIP_PIPELINE_EXECUTED_MEMBER:' + key)
            raw = self.zip_bytes(key)
        else:
            need(module.__file__ == str(self.root / key), 'ZIP_PIPELINE_FROZEN_MODULE_ORIGIN:' + key)
            raw = self.disk(key)
        compiled = compile(raw, module.__file__, 'exec', dont_inherit=True)
        for chain in CAP_PREDICATES[name]:
            body, runtime = compiled, module
            for part in chain:
                candidates = [code for code in body.co_consts if type(code) is CodeType and code.co_name == part]
                need(len(candidates) == 1, 'ZIP_PIPELINE_UNIQUE_CAP_PREDICATE:' + key)
                body, runtime = candidates[0], getattr(runtime, part, None)
            need(type(runtime) is FunctionType and runtime.__code__ == body and runtime.__globals__ is vars(module),
                 'ZIP_PIPELINE_EXECUTED_CAP_PREDICATE:' + key)
        return raw


class WriterSeal:
    def __init__(self, raw, expected):
        need(type(raw) is bytes and sha(raw) == expected, 'ZIP_PIPELINE_SEAL_SHA')
        self.raw = raw

    def read_bytes(self):
        return self.raw


@contextmanager
def installed(sources, seal):
    """Run the adapted contract through unchanged caller imports in one process."""
    parent = importlib.import_module('aeris_runtime')
    need(MODULE not in sys.modules and not hasattr(parent, 'pipeline_contract'),
         'ZIP_PIPELINE_PRELOADED_CONTRACT')
    module = ModuleType(MODULE)
    module.__file__ = str(sources.root / SOURCE)
    module.__package__ = 'aeris_runtime'
    module.writer_seal = seal
    module.source_records = sources.records
    module.module_original = sources.module_original
    sys.modules[MODULE] = module
    parent.pipeline_contract = module
    try:
        exec(compile(sources.adapted, module.__file__, 'exec', dont_inherit=True), vars(module))
        yield module
    finally:
        del parent.pipeline_contract
        del sys.modules[MODULE]
