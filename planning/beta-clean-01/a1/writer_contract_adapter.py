"""Verified byte access for the existing source-closed writer contract."""

from pathlib import Path
import sys
from types import CodeType

from .paths import PACKAGE_ROOT


def records(root, *, python_only=False):
    from . import pipeline_contract as contract

    if Path(root) != PACKAGE_ROOT:
        raise ValueError('POLYGON_EXACT_WRITER_SOURCE_ROOT')
    overlay = contract.__loader__.source
    suffixes = {'.py'} if python_only else {'.py', '.json', '.txt', '.parm'}
    def included(path):
        return (path.suffix in suffixes and path.name != 'pipeline-writer-pins.json'
                and '__pycache__' not in path.parts)
    paths = {p.relative_to(PACKAGE_ROOT).as_posix() for p in PACKAGE_ROOT.rglob('*')
             if p.is_file() and included(p)}
    paths.update(k.removeprefix('aeris_runtime/') for k in overlay
                 if k.startswith('aeris_runtime/') and included(Path(k)))
    for name in sorted(paths):
        key = 'aeris_runtime/' + name
        raw = overlay[key] if key in overlay else (PACKAGE_ROOT / name).read_bytes()
        yield key, raw


def original(module, name):
    from . import pipeline_contract as contract

    path = PACKAGE_ROOT / (name + '.py')
    key = 'aeris_runtime/' + name + '.py'
    overlay = contract.__loader__.source
    if key in overlay:
        if (module.__loader__.source is not overlay
                or module.__loader__.get_data(module.__file__) != overlay[key]):
            raise ValueError('POLYGON_EXECUTED_MODULE_ORIGIN:' + name)
        raw = overlay[key]
    else:
        if Path(module.__file__) != path or path.is_symlink():
            raise ValueError('POLYGON_FROZEN_MODULE_ORIGIN:' + name)
        raw = path.read_bytes()
    predicates = {'candidate': ('artifact_cap_admitted',), 'host_health': ('_inventory_counters',),
                  'monitor': ('ResourceMonitor', '_caps'), 'emulator': ('_caps',),
                  'lifecycle': ('Lifecycle', '_proof_capacity')}
    chains = (predicates[name],) if name in predicates else (('preview',), ('_artifact_admitted',))
    for chain in chains:
        code = compile(raw, module.__file__, 'exec', dont_inherit=True)
        fn = module
        for part in chain:
            [code] = [c for c in code.co_consts if type(c) is CodeType and c.co_name == part]
            fn = getattr(fn, part)
        if fn.__code__ != code or fn.__globals__ is not vars(module) or sys.modules[module.__name__] is not module:
            raise ValueError('POLYGON_EXECUTED_WRITER_PREDICATE:' + name)
    return raw
