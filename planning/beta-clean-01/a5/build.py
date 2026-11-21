"""Derive a ZIP successor with one selected identity across profile and campaign."""

from pathlib import Path
import os
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parent / 'a4'
sys.path.insert(0, str(PRIOR))
from importlib.util import module_from_spec, spec_from_file_location

spec = spec_from_file_location('retained_a4_build', PRIOR / 'build.py')
a4 = module_from_spec(spec)
spec.loader.exec_module(a4)
from polygon_capsule import LIMIT, load, need, sha, use_selected

REPO = a4.REPO
BASE_PATH = a4.BASE_PATH
BUNDLE = HERE / 'polygon-capsule.zip'
PREVIOUS_SHA = '642738f493399857c0af7dfac051f6f91c86cf5d8e4c03fe707e9bfe1ed45f54'
ORIGINAL = 'planning/betasimrc02/runtime-betasim25-repair02/'


def source_bytes(base, graph, name):
    raw = (REPO / ORIGINAL / name).read_bytes()
    need(sha(raw) == graph['pins'][ORIGINAL + name]
         and graph == base['productInputClosure'], 'HELD_PROFILE_PREIMAGE:' + name)
    return raw


def resolved(base):
    seal, sources, policy, _ = load(PRIOR / 'polygon-capsule.zip', PREVIOUS_SHA, BASE_PATH, base)
    graph = base['productInputClosure']

    def patch(module, *edits):
        key = 'aeris_runtime/' + module + '.py'
        raw = sources.get(key)
        if raw is None:
            raw = (BASE_PATH / 'source' / key).read_bytes()
            need(sha(raw) == base['sourceSHA256'][key], 'HELD_BASE_MODULE:' + module)
        sources[key] = a4.edit(raw, *edits)

    gate = source_bytes(base, graph, 'bootstrap/avd_gate.py')
    gate = a4.edit(gate,
        ("    home = repo / '.local/betaintegrated01/betasim-runtime-betasim25-repair02'",
         """    from .integrated_release import config
    from .paths import repository
    from .polygon_admission import PROFILE
    _need(repo == repository() and config()['profileHome'] == PROFILE, 'SELECTED_PROFILE_NAMESPACE')
    home = repo / PROFILE"""),
        ("""    home, avd, sdk, image = _paths(repo)
    avd_index = avd.parent / (NAME + '.ini')""",
         """    return _verify_profile_files(repo, spec, _paths(repo))


def _verify_profile_files(repo, spec, paths):
    home, avd, sdk, image = paths
    avd_index = avd.parent / (NAME + '.ini')"""),
        ("        _need(index == expected_index(repo) and actual_index == index_sha, 'EXACT_FRESH_AVD_INDEX')",
         r"""        want_index = f'avd.ini.encoding=UTF-8\npath={avd}\ntarget=android-33\n'.encode('utf-8')
        _need(index == want_index and actual_index == index_sha, 'EXACT_FRESH_AVD_INDEX')"""),
    )
    sources['aeris_runtime/avd_gate.py'] = gate + b'\n' + (HERE / 'profile_ingress.py').read_bytes()

    transport = source_bytes(base, graph, 'bootstrap/guarded_transport.py')
    transport = a4.edit(transport,
        ('from .admission import FRESH_ARTIFACT_CAP, FRESH_METADATA_CAP, SECONDS, assess_resources, selected_fresh_case',
         """from importlib import import_module
from .avd_gate import selected_fresh_case, selected_spec_raw, verify_selected_pre_guardian, rehearse
_admission = import_module('planning.betasimrc02.runtime-betasim25-repair02.bootstrap.admission')
FRESH_ARTIFACT_CAP = _admission.FRESH_ARTIFACT_CAP
FRESH_METADATA_CAP = _admission.FRESH_METADATA_CAP
SECONDS = _admission.SECONDS
assess_resources = _admission.assess_resources"""),
        ('    relative = str(path.relative_to(owner.repo))\n    data = read_index(path, 131072)',
         """    if path == owner.spec_path:
        return selected_spec_raw(owner)
    relative = str(path.relative_to(owner.repo))
    data = read_index(path, 131072)"""),
        ('    from ..reader_contract import rehearse\n    rehearse(owner)\n    capacity',
         '    rehearse(owner)\n    capacity'),
        ("    gate = import_module('.avd_gate', __package__) if __package__ else import_module('avd_gate')\n    preboot = gate.verify_pre_guardian(owner.repo, owner.spec)",
         '    preboot = verify_selected_pre_guardian(owner)'),
        ('    latest = gate.verify_pre_guardian(owner.repo, owner.spec)',
         '    latest = verify_selected_pre_guardian(owner)'),
        ('    artifact_bytes = allocated_artifact_union(owner.candidate.parent)',
         """    from .polygon_admission import current
    artifact_bytes = allocated_artifact_union(owner.candidate.parent) + current().artifactAllocation"""),
        ("    avd_home = owner.repo / '.local/betaintegrated01/betasim-runtime-betasim25-repair02'",
         "    avd_home = Path(spec['ANDROID_USER_HOME'])"),
        ('    from ..reader_contract import rehearse\n    rehearse(owner)\n    from aeris_runtime.candidate import CERT, load',
         '    rehearse(owner)\n    from aeris_runtime.candidate import CERT\n    from .runtime_zip import selected_candidate'),
        ("    require(load(owner.candidate, owner.digest) == owner.manifest, 'SELECTED_CANDIDATE')",
         """    base, manifest, _ = selected_candidate(owner.candidate_archive, owner.digest)
    require(base == owner.candidate and manifest == owner.manifest, 'SELECTED_CANDIDATE')"""),
    )
    sources['aeris_runtime/fresh_transport.py'] = transport

    patch('runtime_zip',
        ("""def runtime_candidate(path, digest, loader):""",
         """def selected_candidate(path, digest):
    from . import product_runtime
    return runtime_candidate(path, digest, product_runtime.__loader__)


def archive_identity():
    from polygon_capsule import need
    from . import product_runtime
    loader = product_runtime.__loader__
    suffix = '!/aeris_runtime/product_runtime.py'
    origin = getattr(loader, 'path', '')
    need(origin.endswith(suffix), 'SELECTED_RUNTIME_ARCHIVE_ORIGIN')
    return Path(origin.removesuffix(suffix))


def runtime_candidate(path, digest, loader):"""))
    patch('polygon_admission', ('    writer_pins: str\n', '    writer_pins: str\n    artifactAllocation: int\n'))
    patch('admission_supervisor', ('                writer_pins)', '                writer_pins, allocation + policy.RESERVE)'))
    patch('integrated_release',
        ("""def bound_candidate():
 p=Path(os.environ.get('AERIS_CANDIDATE_DIR','')).absolute();h=os.environ.get('AERIS_CANDIDATE_SHA256','')
 need(re.fullmatch('[a-f0-9]{64}',h)and p.name==h and p.parent==repository()/'evidence/nativejournal17/candidates','CANDIDATE_CONTEXT')
 from .candidate import load
 return p,h,load(p,h)""",
         """def bound_candidate():
 from .runtime_zip import archive_identity,selected_candidate
 from .polygon_admission import current
 selection=current()
 base,manifest,_=selected_candidate(archive_identity(),selection.candidate)
 return base,selection.candidate,manifest""")
    )
    patch('campaign',
        ("  else:load(candidate,digest)",
         """  elif Path(candidate).suffix=='.zip':
   from .runtime_zip import selected_candidate
   selected_candidate(candidate,digest)
  else:load(candidate,digest)"""),
    )
    patch('product_runtime',
        ("""   import_module('planning.betasimrc02.runtime-betasim25-repair02.bootstrap.guarded_transport').start_guardian(self,argv)""",
         """   if self.candidate_archive is not None:
    from .fresh_transport import start_guardian
   else:
    start_guardian=import_module('planning.betasimrc02.runtime-betasim25-repair02.bootstrap.guarded_transport').start_guardian
   start_guardian(self,argv)"""),
        ("  self.attempt=self.campaign.attempt(self.candidate,self.digest)",
         """  self.attempt=self.campaign.attempt(self.candidate_archive or self.candidate,self.digest)"""),
        ("  inputs(verify_hashes=True)\n  admission=self.claim_baseline()",
         """  inputs(verify_hashes=True)
  if self.candidate_archive is not None and role_name=='fresh-install':
   from .avd_gate import verify_selected_pre_guardian
   verify_selected_pre_guardian(self)
  admission=self.claim_baseline()"""),
    )
    return seal, sources, policy


def main():
    base = a4.base_manifest()
    seal, sources, policy = resolved(base)
    sources[a4.PINS] = b'{"draft":true}\n'
    with TemporaryDirectory(prefix='seal-', dir=HERE) as scratch:
        draft = a4.bundle_bytes(base, seal, sources, policy)
        path = Path(scratch) / 'draft.zip'
        a4.put(path, draft)
        _, selected, _, _ = load(path, sha(draft), BASE_PATH, base)
        with use_selected(path, selected):
            from aeris_runtime.pipeline_contract import compact_writer_pins
            sources[a4.PINS] = compact_writer_pins()
    blob = a4.bundle_bytes(base, seal, sources, policy)
    wrapper = sum(p.stat().st_blocks * 512 for p in (HERE / 'launcher.py', PRIOR / 'polygon_capsule.py'))
    need((len(blob) + 4095) // 4096 * 4096 + wrapper <= LIMIT, 'EXACT_ARTIFACT_RESERVE')
    a4.put(BUNDLE, blob)
    fd = os.open(HERE, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
    _, selected, _, allocated = load(BUNDLE, sha(blob), BASE_PATH, base)
    print(sha(blob), len(blob), allocated, len(selected))


if __name__ == '__main__':
    main()
