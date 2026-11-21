"""Reproduce the compact selected-audit candidate without modifying A3 or R2."""

from difflib import SequenceMatcher
from importlib.util import module_from_spec, spec_from_file_location
from io import BytesIO
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_BZIP2, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from polygon_capsule import BASE, LIMIT, canonical, load, need, sha, use_selected

REPO = HERE.parents[2]
BASE_PATH = REPO / 'evidence/nativejournal17/candidates' / BASE
PREVIOUS = HERE.parent / 'a3/polygon-capsule.zip'
PREVIOUS_SHA = 'cccfd421d461ac2505ca4e329d0d4d6b7b350c6a24dca519d96b50838e16fdb5'
ORIGINAL_HISTORY = 'planning/betasimrc02/runtime-betasim25-repair02/history_phase.py'
ORIGINAL_HISTORY_SHA = '21f2a891f94016d2cef72666ab94401a2c42e5946d05d25b4ffa912528f53e5b'
HISTORY = 'aeris_runtime/selected_history.py'
PINS = 'aeris_runtime/assets/pipeline-writer-pins.json'
BUNDLE = HERE / 'polygon-capsule.zip'


def replace(raw, before, after):
    need(raw.count(before.encode()) == 1, 'EXACT_SOURCE_PREIMAGE:' + before[:72])
    return raw.replace(before.encode(), after.encode(), 1)


def base_manifest():
    os.environ.update(AERIS_REPOSITORY_ROOT=str(REPO), AERIS_CANDIDATE_DIR=str(BASE_PATH),
                      AERIS_CANDIDATE_SHA256=BASE)
    sys.path[:0] = [str(BASE_PATH / 'source'), str(REPO)]
    from aeris_runtime.candidate import load as directory_candidate
    return directory_candidate(BASE_PATH, BASE)


def history_source():
    """Keep the original session, hooks, marker bounds and readback protocol."""
    original = (REPO / ORIGINAL_HISTORY).read_bytes()
    need(sha(original) == ORIGINAL_HISTORY_SHA, 'ORIGINAL_HISTORY_SHA')
    start, body = original.split(b'def _known_pre_actor_writers(graph):\n', 1)
    _, body = body.split(b'def _read_marker(path):\n', 1)
    body = body.split(b'def run_root(callback):\n', 1)[0]
    raw = start + b'def _read_marker(path):\n' + body
    return edit(raw,
        ('ROOT = Path(__file__).resolve().parents[3]\nHERE = Path(__file__).resolve().parent',
         'from .paths import repository\nfrom .polygon_admission import require_execution_scope\nROOT = repository()'),
        ('_LOADED = Path(__file__).read_bytes()', '_LOADED = __loader__.get_data(__file__)'),
        ("str(HERE/'offline_audit.py')", "str(ROOT/'planning/betasimrc02/runtime-betasim25-repair02/offline_audit.py')"),
        ('    def bind(self, graph):', '    def bind(self, graph, permit):'),
        ("        proof = support_contract(graph)\n        need(proof['supported'], 'SOURCE_PROFILE_UNSUPPORTED_ADDITIVE_FORECAST_REQUIRED')",
         """        need(require_execution_scope(self.role, self.candidate) is permit, 'SAME_SELECTED_WRITER')
        self.permit = permit"""),
        ('from aeris_runtime.audit_receipt import require_runtime_receipt',
         'from aeris_runtime.audit_receipt import require_selected_runtime_receipt'),
        ('binding=require_runtime_receipt();',
         'binding=require_selected_runtime_receipt(self.role, self.candidate);'),
        ("""        stem = 'betasim25-repair02-' + self.role + '-audit-'
        home = ROOT / 'evidence/betarc01/reports'
        return (home / (stem + 'handoff.json'), home / (stem + 'consumed.json'))""",
         """        from .control_publications import authority_obligations
        from .polygon_admission import control_context
        return tuple(ROOT / row.path for row in authority_obligations(control_context(self.role))
                     if row.role == self.role and row.kind in ('audit-handoff', 'audit-consumed'))"""),
        ('        from .early_epoch import check_ingress\n        check_ingress()',
         "        need(require_execution_scope(self.role, self.candidate) is self.permit, 'MARKER_CURRENT_WRITER')"),
        ("'DURABLE_HANDOFF_BEFORE_RUNTIME')\n    handoff, consumed",
         "'DURABLE_HANDOFF_BEFORE_RUNTIME')\n    need(require_execution_scope(role, candidate) is s.permit, 'READBACK_CURRENT_WRITER')\n    handoff, consumed"),
    )


def edit(raw, *edits):
    for before, after in edits:
        raw = replace(raw, before, after)
    return raw


def resolved(base):
    spec = spec_from_file_location('retained_a3_loader', HERE.parent / 'a0/polygon_capsule.py')
    previous = module_from_spec(spec)
    spec.loader.exec_module(previous)
    seal, source, policy, _ = previous.load(PREVIOUS, PREVIOUS_SHA, BASE_PATH, base)

    def patch(module, *edits):
        key = 'aeris_runtime/' + module + '.py'
        raw = source.get(key)
        if raw is None:
            raw = (BASE_PATH / 'source' / key).read_bytes()
            need(sha(raw) == base['sourceSHA256'][key], 'EXACT_BASE_MODULE:' + module)
        source[key] = edit(raw, *edits)

    source[HISTORY] = history_source()
    need(base['productInputClosure']['pins'][ORIGINAL_HISTORY] == ORIGINAL_HISTORY_SHA, 'HISTORY_IN_PRODUCT_GRAPH')
    source['aeris_runtime/history_bridge.py'] = (HERE / 'history_bridge.py').read_bytes()
    patch('admission_supervisor',
          ('        selected = scope.Selection(',
           """        from .pipeline_contract import require_closed_contract
        writer_pins = require_closed_contract()['sourcePinsSHA256']
        selected = scope.Selection("""),
          ('*, writer_consumer=None):', '*, writer_consumer=None, writer_preflight=None):'),
          ('                    return writer.publish_and_consume(role, home / scope.REGISTRY, ledger_raw, writer_consumer)',
           '''                    scope.require(callable(writer_preflight), 'WRITER_PREFLIGHT_REQUIRED')
                    writer_preflight(role)
                    return writer.publish_and_consume(role, home / scope.REGISTRY, ledger_raw, writer_consumer)'''),
          ("seal['resolved']['aeris_runtime/admission_supervisor.py'], asset_sha, fence, os.getpid())",
           """seal['resolved']['aeris_runtime/admission_supervisor.py'],
                seal['resolved']['aeris_runtime/selected_history.py'], fence, os.getpid(),
                writer_pins)"""))
    patch('polygon_admission',
          ('    pid: int\n', '    pid: int\n    writer_pins: str\n'),
          ('rows, selected.source_pins, selected.phase_sha',
           'rows, selected.writer_pins, selected.phase_sha'))
    patch('audit_receipt',
          ("""def require_runtime_receipt():
 \"\"\"Current genuine gates are checked independently of a good old receipt.\"\"\"
 from .integrated_release import bound_candidate""",
           """def require_runtime_receipt():
 from .integrated_release import bound_candidate
 _, candidate, manifest = bound_candidate()
 return _require_receipt(candidate, manifest)

def require_selected_runtime_receipt(role, candidate):
 from .polygon_admission import require_execution_scope
 require_execution_scope(role, candidate)
 return preview_selected_runtime_receipt(candidate)

def preview_selected_runtime_receipt(candidate):
 from .polygon_admission import current
 from .runtime_zip import runtime_candidate
 from . import product_runtime
 selection = current()
 need(selection.candidate == candidate, 'SELECTED_CAPSULE_IDENTITY')
 loader = product_runtime.__loader__
 path = loader.path.removesuffix('!/aeris_runtime/product_runtime.py')
 _, manifest, _ = runtime_candidate(path, candidate, loader)
 return _require_receipt(candidate, manifest)

def _require_receipt(candidate, manifest):
 \"\"\"Current genuine gates are checked independently of a good old receipt.\"\"\""""),
          ('selected,candidate,manifest=bound_candidate();graph=', 'graph='))
    patch('release_plan_h13',
          (""" permit=require_execution_scope(name,candidate)
 \"\"\"Future Root authorization only. This code/mock task creates no capsule.\"\"\"
 require_funded_execution_role(name)""",
           """ require_execution_scope(name,candidate)
 from .selected_history import require_consumed
 require_consumed(name,candidate)
 return read_execution_intent(name,candidate,path,digest)

def read_execution_intent(name,candidate,path,digest):
 \"\"\"Validate the selected original intent. A successful read grants no writer.\"\"\"
 from .polygon_admission import current,control_context
 from .control_publications import authority_obligations
 selected=current()
 need(candidate==selected.candidate,'EXECUTION_CANDIDATE_JOIN')
 require_funded_execution_role(name)
 originals={row.kind:repository()/row.path for row in authority_obligations(control_context(name)) if row.role==name}
 need(path and Path(path).absolute()==originals['authorization'],'EXACT_SELECTED_AUTHORIZATION_PATH')"""),
          ('role_plan_sha=permit.selection.role_asset_sha', 'role_plan_sha=selected.role_asset_sha'),
          (" ref_file(ref);need(not case_root(name).exists(),'ONE_FRESH_ATTEMPT_NO_RETRY');return v",
           """ original,_=ref_file(ref)
 need(original==originals['host'],'EXACT_SELECTED_HOST_PATH')
 need(not case_root(name).exists(),'ONE_FRESH_ATTEMPT_NO_RETRY');return v"""))
    patch('product_runtime',
          ("""  require_consumed=import_module('planning.betasimrc02.runtime-betasim25-repair02.history_phase').require_consumed
  require_consumed(role_name,self.digest)""",
           """  if self.candidate_archive is not None:
   from .selected_history import require_consumed
  else:
   require_consumed=import_module('planning.betasimrc02.runtime-betasim25-repair02.history_phase').require_consumed
  require_consumed(role_name,self.digest)"""))
    return seal, source, policy


def bundle_bytes(base, seal, source, policy):
    delta = {}
    for name, raw in source.items():
        old = (BASE_PATH / 'source' / name).read_bytes() if name in base['sourceSHA256'] else b''
        if old:
            need(sha(old) == base['sourceSHA256'][name], 'ORIGINAL_PIN:' + name)
        if old == raw:
            continue
        a, b = old.splitlines(keepends=True), raw.splitlines(keepends=True)
        delta[name] = [[i, j, b''.join(b[k:l]).decode('utf-8')]
                       for tag, i, j, k, l in SequenceMatcher(None, a, b, autojunk=False).get_opcodes()
                       if tag != 'equal']
    parts = {'polygon_capsule.py': (HERE / 'polygon_capsule.py').read_bytes(),
             'policy.py': policy, 'changes.json': canonical(delta)}
    seal['members'] = {name: sha(raw) for name, raw in parts.items()}
    seal['resolved'] = {name: sha(source[name]) for name in delta}
    out = BytesIO()
    with ZipFile(out, 'w', allowZip64=False) as archive:
        for name, raw in sorted({**parts, 'manifest.json': canonical(seal)}.items()):
            archive.writestr(ZipInfo(name), raw, compress_type=ZIP_BZIP2, compresslevel=9)
    blob = out.getvalue()
    need(len(blob) <= LIMIT, 'ZIP_BOUND')
    return blob


def put(path, raw):
    if path.exists():
        need(path.read_bytes() == raw, 'IMMUTABLE_OUTPUT_MISMATCH')
        return
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o444)
    with os.fdopen(fd, 'wb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


if __name__ == '__main__':
    base = base_manifest()
    seal, source, policy = resolved(base)
    source[PINS] = b'{"draft":true}\n'
    draft = bundle_bytes(base, seal, source, policy)
    with TemporaryDirectory(prefix='seal-', dir=HERE) as scratch:
        path = Path(scratch) / 'draft.zip'
        put(path, draft)
        _, draft_source, _, _ = load(path, sha(draft), BASE_PATH, base)
        with use_selected(path, draft_source):
            from aeris_runtime.pipeline_contract import compact_writer_pins
            source[PINS] = compact_writer_pins()
    blob = bundle_bytes(base, seal, source, policy)
    need(((len(blob) + 4095) // 4096) * 4096 + 8192 + 4096 <= LIMIT,
         'ZIP_LOADER_LAUNCHER_PHYSICAL_BUDGET:' + str(len(blob)))
    put(BUNDLE, blob)
    _, checked, _, allocated = load(BUNDLE, sha(blob), BASE_PATH, base)
    print(sha(blob), len(blob), allocated, len(checked))
