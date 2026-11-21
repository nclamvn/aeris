"""Build the admission successor without changing any frozen candidate."""

from io import BytesIO
import os
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / 'a0'), str(HERE.parent)]
from polygon_capsule import FIRST, GUARDS, LIMIT, PARENT, SLOTS, canonical, load, need, sha
from build import hunks, overlay, selected

BUNDLE = HERE / 'polygon-capsule.zip'


def changes(base, manifest, parent, finder):
    values = overlay(base, manifest, parent, finder)

    def edit(module, *edits):
        name = f'aeris_runtime/{module}.py'
        if name not in values:
            raw = (base / 'source' / name).read_bytes()
            need(sha(raw) == manifest['sourceSHA256'][name], 'SELECTED_PREIMAGE:' + module)
        else:
            raw = values[name]
        for before, after in edits:
            need(raw.count(before.encode()) == 1, 'EXACT_EDIT:' + module + ':' + before[:80])
            raw = raw.replace(before.encode(), after.encode(), 1)
        values[name] = raw

    edit('inventory',
         ("if os.environ.get('AERIS_CANDIDATE_SHA256')!=self.candidate:",
          "from .polygon_admission import current\n  if current().candidate!=self.candidate:"),
         ("if v['profileHome']!='.local/betaintegrated01/betasim-runtime-betasim25-repair02'or rows['fresh-install']['slot']!=NEW_SLOTS[0]:",
          "from .polygon_admission import current, PROFILE, SLOTS\n selection=current();candidate=selection.candidate\n if v['profileHome']!=PROFILE or rows['fresh-install']['slot']!=SLOTS[0]:"),
         ("_,_,manifest=bound_candidate();pins=manifest['productInputClosure']['pins']\n require_closed_contract()",
          "pins={selection.spec_path:selection.spec_sha}"),
         ("MetadataBudget.source_identity(None),'fresh-install',NEW_SLOTS[0]", "selection.source,'fresh-install',SLOTS[0]"),
         ("if MetadataBudget.source_identity(None)!=self.source:", "if current().source!=self.source:"),
         ("self.evidence.name not in NOMINAL_SLOTS):",
          "self.evidence.name not in __import__('aeris_runtime.polygon_admission',fromlist=['SLOTS']).SLOTS):"),
         ("'release-runtime-betasim25-repair01')", "'release-runtime-betasim25-repair01','release-runtime-betasim25-repair02')"),
         ("or p.name==namespace['retainedSlot']:preludes.append(p)",
          "or p.name in (namespace['retainedSlot'],'m4901'):preludes.append(p)"))

    edit('metadata_campaign',
         ("compiled=compile(source.read_bytes(),str(source),'exec',dont_inherit=True)",
          "compiled=compile(module.__loader__.get_data(str(source)),str(source),'exec',dont_inherit=True)"),
         ("  _, registry_head = _read_registry(home/REGISTRY_REL)",
          "  if registry_permit is not None:\n   REGISTRY_REL=registry_permit.registry.relative_to(home).as_posix()\n   _, registry_head=_read_registry(registry_permit.registry, selected_slots=registry_permit.transfer.slots)\n  else:_, registry_head=_read_registry(home/REGISTRY_REL)"),
         ("extra=registry_obligations();obligations.extend(extra)",
          "extra=registry_obligations(REGISTRY_REL);obligations.extend(extra)"))
    edit('handoff_registry',
         ("def _read_registry(root, *, predecessor=False):",
          "def _read_registry(root, *, predecessor=False, selected_slots=None):"),
         ("slots = FIRST_SLOTS if predecessor else NEW_SLOTS",
          "slots = FIRST_SLOTS if predecessor else (NEW_SLOTS if selected_slots is None else selected_slots)"),
         ("def _publish_registry_files(destination,binding,model,inventory_identity,fence,revalidate,future_avd_observation=None):",
          "def _publish_registry_files(destination,binding,model,inventory_identity,fence,revalidate,future_avd_observation=None,*,selected_slots=None):"),
         ("        _read_registry(destination)","        _read_registry(destination,selected_slots=selected_slots)"),
         ("def registry_obligations():", "def registry_obligations(root=REGISTRY_REL):"),
         ("REGISTRY_REL + '/' + name, 'handoff-registry'", "root + '/' + name, 'handoff-registry'"),
         ("    need(configured(), 'HANDOFF_SOURCE_ASSET_REQUIRED_STOP')",
          "    from .polygon_admission import metadata_writer\n    return metadata_writer(root)\n\ndef _original_attach_handoff_epoch(root):\n    need(configured(), 'HANDOFF_SOURCE_ASSET_REQUIRED_STOP')"),
         ("    need(type(value) is _Permit and value.root == Path(root).absolute(),",
          "    from .polygon_admission import metadata_writer\n    _, expected = metadata_writer(root)\n    need(value is expected and value.root == Path(root).absolute(),"))
    edit('metadata_budget',
         (" def source_identity(self):\n  from .paths import PACKAGE_ROOT",
          " def source_identity(self):\n  from .polygon_admission import current\n  return current().source\n def _original_source_identity(self):\n  from .paths import PACKAGE_ROOT"))
    edit('resource_model',
         ("  if lineage is not None:\n   from .handoff_model",
          "  if type(lineage) is dict and lineage.get('version')==3:\n   from .polygon_admission import selected_quarantine\n   quarantine=selected_quarantine(lineage)\n   need(not set(quarantine).intersection(flights),'CUT_QUARANTINE_COUNTED_ONCE')\n   for claim in quarantine.values():\n    for owner,n in claim.items():held[owner]+=n\n  elif lineage is not None:\n   from .handoff_model"))
    edit('control_publications',
         ("PREFIX='betasim25-repair02'", "PREFIX='betasim25-repair03'"),
         ("def context_from_selected(role):",
          "def context_from_selected(role):\n from .polygon_admission import control_context\n return control_context(role)\n\ndef _original_context_from_selected(role):"))
    edit('release_plan_h13',
         ("if type(name)is not str or name not in FUNDED_EXECUTION_ROLES:",
          "from .polygon_admission import ROLES\n if type(name)is not str or name not in ROLES:"),
         (" from importlib import import_module\n import_module('planning.betasimrc02.runtime-betasim25-repair02.entry').require_whole_objective()",
          " from .polygon_admission import require_execution_scope\n permit=require_execution_scope(name,candidate)"),
         (" from .candidate import load\n # Direct SDK/native/archive/flight entries also use this gate. Read the exact\n # candidate identified by the argument; no CLI label or environment override.\n require_runtime_package(load(repository()/'evidence/nativejournal17/candidates'/candidate,candidate))",
          " # The current permit is issued only by the selected package supervisor."),
         ("role_plan_sha=hashlib.sha256((PACKAGE_ROOT/'assets/release-plan-h13.json').read_bytes()).hexdigest()",
          "role_plan_sha=permit.selection.role_asset_sha"))
    edit('storage_profile',
         (" found=[name for name,row in roles(v).items()if row['slot']==root.name]",
          " from .polygon_admission import ROLES\n found=[name for name,row in roles(v).items()if row['slot']==root.name and name in ROLES]"))
    edit('startup_budget',
         ("future=order[order.index(role_name):];selected=declared[role_name]",
          "from .polygon_admission import ROLES, require_role\n require_role(role_name)\n future=list(ROLES[ROLES.index(role_name):]);selected=declared[role_name]"))
    edit('storage_profile',
         ("remaining=order[order.index(role_name):];contract=profile_contract()",
          "from .polygon_admission import ROLES, require_role\n require_role(role_name)\n remaining=list(ROLES[ROLES.index(role_name):]);contract=profile_contract()"))
    edit('pipeline_contract',
         ("PINS=PACKAGE_ROOT/'assets/pipeline-writer-pins.json'",
          "from .writer_contract_adapter import records, original\nPINS=__loader__.asset('aeris_runtime/assets/pipeline-writer-pins.json')"),
         ("raw = PINS.read_bytes()", "raw = PINS"),
         ("'sourcePinsSHA256':hashlib.sha256(PINS.read_bytes()).hexdigest()",
          "'sourcePinsSHA256':hashlib.sha256(PINS).hexdigest()"),
         (" for p in sorted(Path(root).rglob('*.py')):\n  if '__pycache__'in p.parts:continue\n  raw=p.read_bytes();module='aeris_runtime/'+str(p.relative_to(root));tree=ast.parse(raw)",
          " for module,raw in records(root,python_only=True):\n  tree=ast.parse(raw)"),
         ("  module=importlib.import_module('aeris_runtime.'+name);path=PACKAGE_ROOT/(name+'.py')\n  if Path(module.__file__).resolve()!=path.resolve()or path.is_symlink():raise ValueError('ARTIFACT_CAP_MODULE_SOURCE_ORIGIN')\n  raw=path.read_bytes();return module,ast.parse(raw),hashlib.sha256(raw).hexdigest()",
          "  module=importlib.import_module('aeris_runtime.'+name);raw=original(module,name)\n  return module,ast.parse(raw),hashlib.sha256(raw).hexdigest()"),
         ("module=importlib.import_module('aeris_runtime.'+name);path=PACKAGE_ROOT/(name+'.py');raw=path.read_bytes();tree=ast.parse(raw);fn=",
          "module=importlib.import_module('aeris_runtime.'+name);raw=original(module,name);tree=ast.parse(raw);fn="),
         ("if Path(module.__file__).resolve()!=path.resolve()or path.is_symlink()or len(imports)!=1:",
          "if len(imports)!=1:"),
         ("return {'aeris_runtime/'+str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest()for p in sorted(root.rglob('*'))if p.is_file()and p.suffix in('.py','.json','.txt','.parm')and p.name!='pipeline-writer-pins.json'and '__pycache__'not in p.parts}",
          "return {key:hashlib.sha256(raw).hexdigest()for key,raw in records(root)}"))
    # Guardian obligation is evaluated by the selected source startup budget.
    # The A0 analysis-only allocation module has no runtime callers.
    values.pop('aeris_runtime/guardian_allocation.py')
    for name in ('polygon_admission.py', 'admission_supervisor.py', 'writer_contract_adapter.py'):
        values['aeris_runtime/' + name] = (HERE / name).read_bytes()
    writer_seal = HERE / 'writer-seal.json'
    values['aeris_runtime/assets/pipeline-writer-pins.json'] = (
        writer_seal.read_bytes() if writer_seal.is_file() else b'{"draft":true}\n')
    return values


def build(base, manifest, parent, finder):
    values = changes(base, manifest, parent, finder)
    delta = {}
    for name, raw in values.items():
        old = (base / 'source' / name).read_bytes() if name in manifest['sourceSHA256'] else b''
        if old:
            need(sha(old) == manifest['sourceSHA256'][name], 'ORIGINAL_PIN')
        delta[name] = hunks(old, raw)
    source = HERE.parent / 'a0'
    policy = (source / 'policy.py').read_bytes().split(b'\n\ndef admit_capacity(', 1)[0]
    need(policy.rstrip().endswith(b'lane_long}'), 'A0_DISK_POLICY_BOUNDARY')
    parts = {'changes.json': canonical(delta), 'polygon_capsule.py': (source / 'polygon_capsule.py').read_bytes(),
             'policy.py': policy}
    doc = {'version': 1, 'base': base.name, 'parent': PARENT, 'apk': parent['nativeAPKSHA256'],
           'escrow': parent['predecessorEscrowSHA256'], 'rolePlan': parent['rolePlanSHA256'],
           'scope': 'PREACTOR_FIRST_POLYGON', 'guards': GUARDS,
           'roles': [[r, s, 180] for r, s in zip(FIRST, SLOTS, strict=True)],
           'diagnostic': {'additionalBytes': 148 * 1024, 'attempts': 1, 'slot': SLOTS[0]},
           'members': {k: sha(v) for k, v in parts.items()},
           'resolved': {k: sha(v) for k, v in values.items()}}
    out = BytesIO()
    with ZipFile(out, 'w', allowZip64=False) as bundle:
        for name, raw in sorted({**parts, 'manifest.json': canonical(doc)}.items()):
            bundle.writestr(ZipInfo(name), raw, compress_type=ZIP_DEFLATED, compresslevel=9)
    blob = out.getvalue()
    need(0 < len(blob) <= LIMIT, 'NEW_BUNDLE_BOUND')
    return blob, values


if __name__ == '__main__':
    with selected() as (base, manifest, parent, _, _, finder, pipeline):
        pipeline.require_closed_contract()
        blob, expected = build(base, manifest, parent, finder)
        output = BUNDLE if (HERE / 'writer-seal.json').is_file() else HERE / 'draft-capsule.zip'
        if not output.exists():
            fd = os.open(output, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o444)
            with os.fdopen(fd, 'wb') as stream:
                stream.write(blob)
                stream.flush()
                os.fsync(stream.fileno())
            fd = os.open(HERE, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
        _, resolved, _, allocated = load(output, sha(blob), base, manifest)
        need(resolved == expected, 'NEW_BUNDLE_REPLAY')
        print(sha(blob), len(blob), allocated, len(resolved))
