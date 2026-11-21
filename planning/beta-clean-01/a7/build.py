"""Compose the next sealed capsule against authenticated local preimages."""

from difflib import SequenceMatcher
from importlib.util import module_from_spec, spec_from_file_location
from io import BytesIO
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_BZIP2, ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE))
from polygon_capsule import BASE, LIMIT, PREIMAGES, canonical, load, need, sha, use_selected

BASE_PATH = REPO / 'evidence/nativejournal17/candidates' / BASE
PRIOR = HERE.parent / 'a6/polygon-capsule.zip'
PRIOR_SHA = '4f32ab8c97b57f2d8e8bc50a4e2bf103fa9ab8df7613c214066b1cd8cdd0e7a5'
BUNDLE = HERE / 'polygon-capsule.zip'
PINS = 'aeris_runtime/assets/pipeline-writer-pins.json'


def initialize():
    os.environ.update(AERIS_REPOSITORY_ROOT=str(REPO), AERIS_CANDIDATE_DIR=str(BASE_PATH),
                      AERIS_CANDIDATE_SHA256=BASE)
    sys.path[:0] = [str(BASE_PATH / 'source'), str(REPO)]
    from aeris_runtime.candidate import load as directory
    return directory(BASE_PATH, BASE)


def prior(base):
    spec = spec_from_file_location('retained_a6_loader', HERE.parent / 'a6/polygon_capsule.py')
    old = module_from_spec(spec)
    spec.loader.exec_module(old)
    return old.load(PRIOR, PRIOR_SHA, BASE_PATH, base)[:3]


def replace(raw, old, new):
    old = old.encode()
    need(raw.count(old) == 1, 'EXACT_PREIMAGE:' + old[:72].decode())
    return raw.replace(old, new.encode(), 1)


def bundle(base, manifest, source, policy):
    changes = {}
    for name, after in source.items():
        old = b''
        if name in base['sourceSHA256']:
            old = (BASE_PATH / 'source' / name).read_bytes()
            need(sha(old) == base['sourceSHA256'][name], 'HELD_SOURCE:' + name)
        elif name in PREIMAGES:
            ref = PREIMAGES[name]
            old = (REPO / ref).read_bytes()
            need(sha(old) == base['productInputClosure']['pins'][ref], 'HELD_EXTERNAL_SOURCE:' + name)
        a, b = old.splitlines(keepends=True), after.splitlines(keepends=True)
        changes[name] = [[i, j, b''.join(b[k:l]).decode()]
                         for tag, i, j, k, l in SequenceMatcher(None, a, b, autojunk=False).get_opcodes()
                         if tag != 'equal']
        need(bool(changes[name]), 'EMPTY_OVERLAY:' + name)
    parts = {'policy.py': policy, 'changes.json': canonical(changes)}
    manifest = {**manifest, 'bootstrap': {name: sha((HERE / name).read_bytes())
                                          for name in ('polygon_capsule.py','launcher.py')}, 'members': {name: sha(raw) for name, raw in parts.items()},
                'resolved': {name: sha(raw) for name, raw in source.items()}}
    output = BytesIO()
    with ZipFile(output, 'w', allowZip64=False) as z:
        z.writestr(ZipInfo('manifest.json'), canonical(manifest), compress_type=ZIP_DEFLATED, compresslevel=9)
        for name, raw in sorted(parts.items()):
            z.writestr(ZipInfo(name), raw, compress_type=ZIP_BZIP2, compresslevel=9)
    return output.getvalue()


def publish(path, raw):
    if path.exists():
        need(path.read_bytes() == raw, 'NO_REPLACEMENT_OF_SEALED_OUTPUT')
        return
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o444)
    with os.fdopen(fd, 'wb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


def compose(base, source):
    def patch(name, *edits):
        key = 'aeris_runtime/' + name + '.py'
        if key not in source:
            source[key] = (BASE_PATH / 'source' / key).read_bytes()
            need(sha(source[key]) == base['sourceSHA256'][key], 'HELD_ACTOR_SOURCE:' + name)
        for before, after in edits:
            source[key] = replace(source[key], before, after)

    key = 'aeris_runtime/runtime_zip.py'
    source[key] += b'\n' + (HERE / 'actor_ingress.py').read_bytes()
    source['node/zip-ingress.mjs'] = (HERE / 'node_ingress.mjs').read_bytes()
    companion = 'node/companion.mjs'
    path = PREIMAGES[companion]
    raw = (REPO / path).read_bytes()
    need(sha(raw) == base['productInputClosure']['pins'][path], 'HELD_COMPANION_SOURCE')
    source[companion] = replace(raw, "if(descriptor.profileId!==",
        "if(descriptor.candidateSHA256!==arg('--candidate-sha'))throw Error('COMPANION_EXACT_CANDIDATE_ZIP');\nif(descriptor.profileId!==")
    patch('runtime_zip',
        ('    from .candidate import load as load_directory', '    from polygon_capsule import load_base'),
        ('    frozen = load_directory(base, BASE)', "    import sys\n    frozen = load_base(base, linux_ap=sys.platform == 'linux')"),
        ('    from . import product_runtime\n    from .dependencies import loaded_leaf_origins\n    from .polygon_admission import current, require\n\n    selection = current()\n    base, manifest, _ = selected_candidate(archive, selection.candidate)',
         '''    from .polygon_admission import current

    return selected_module_origins(archive, current().candidate)


def selected_module_origins(archive, digest):
    from . import product_runtime
    from .dependencies import loaded_leaf_origins
    from .polygon_admission import require

    base, manifest, _ = selected_candidate(archive, digest)'''),
        ('    permit.driverDispatched = True\n    original_argv',
         """    permit.driverDispatched = True
    if role == 'fresh-install':
        provision_selected_profile(archive, digest)
    original_argv"""),
        ("    if driver == 'sdk':\n        edit(\"need(held.get", """    if driver in ('native', 'owner'):
        edit("str(CANDIDATE/'candidate.json')", "str(owner.candidate/'candidate.json')")
    if driver == 'sdk':
        edit("need(held.get"""))
    patch('identity',
        (' return candidate.load(path,config.get(\'runtimeCandidateSHA256\'))', ''' digest=config.get('runtimeCandidateSHA256')
 if '!/' in __file__:
  from .runtime_zip import archive_identity,selected_candidate
  archive=archive_identity();base,manifest,_=selected_candidate(archive,digest)
  if path.absolute() not in (archive,base):raise ValueError('EXACT_RAW_ARCHIVE_OR_BASE')
  return manifest
 return candidate.load(path,digest)'''),
        ('''def build_config(candidate_dir,variant,run,epoch,boot,evidence,case_id,maximum_seconds):
 manifest=candidate.read_manifest(candidate_dir);digest=hashlib.sha256(canonical(manifest)).hexdigest();manifest=candidate.load(candidate_dir,digest)''',
         '''def build_config(candidate_dir,variant,run,epoch,boot,evidence,case_id,maximum_seconds,*,digest=None):
 if digest is None:
  manifest=candidate.read_manifest(candidate_dir);digest=hashlib.sha256(canonical(manifest)).hexdigest();manifest=candidate.load(candidate_dir,digest)
 else:
  manifest=selected({'runtimeCandidateSHA256':digest},candidate_dir)'''))
    patch('sdk_shutdown05',
        ("""  need(selected.name==candidate,'FRESH_SELECTED_SOURCE')
  manifest=decode(original(selected/'candidate.json',2*2**20))""",
         """  if '!/' in __file__:
   from .runtime_zip import archive_identity, selected_candidate
   base,manifest,_=selected_candidate(archive_identity(),candidate)
   need(selected==base,'FRESH_SELECTED_SOURCE')
  else:
   need(selected.name==candidate,'FRESH_SELECTED_SOURCE')
   manifest=decode(original(selected/'candidate.json',2*2**20))"""))
    for actor in ('backend', 'ap_supervisor'):
        patch(actor, ("""def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--config', required=True)
    args = parser.parse_args()
    config = json.loads(Path(args.config).read_text())""",
                      """def main(*, config=None):
    if config is None:
        parser = argparse.ArgumentParser()
        parser.add_argument('--config', required=True)
        args = parser.parse_args()
        config = json.loads(Path(args.config).read_text())"""))
    patch('resources',
        ('  self.candidate=Path(candidate_dir).resolve();self.manifest=load(self.candidate,digest);self.digest=digest;',
         '''  path=Path(candidate_dir).absolute()
  self.archive=path if path.suffix=='.zip' else None
  if self.archive is not None:
   from .runtime_zip import selected_candidate
   self.candidate,self.manifest,_=selected_candidate(path,digest)
  else:
   self.candidate=path.resolve();self.manifest=load(self.candidate,digest)
  self.digest=digest;'''))
    patch('product_runtime',
        ("  cfg=build_config(self.candidate,'workbench',run,context['epoch'],context['boot'],root/'raw','nominal',seconds)",
         """  cfg=build_config(self.candidate_archive or self.candidate,'workbench',run,context['epoch'],context['boot'],root/'raw','nominal',seconds,**({'digest':self.digest} if self.candidate_archive is not None else {}))"""),
        ("resources=OwnedResources(self.candidate,self.digest,root/'processes'", "resources=OwnedResources(self.candidate_archive or self.candidate,self.digest,root/'processes'"),
        ('  argv=companion_argv(self,argv)', '''  argv=companion_argv(self,argv)
  if self.candidate_archive is not None:
   from .runtime_zip import node_preload
   argv[2]=node_preload(self.candidate_archive,self.digest,argv[2])'''))
    patch('launch',
        ("  out=Path(cfg['evidence']);out.mkdir(parents=True,exist_ok=True);put(out/'run-config.json',canonical(cfg)+b'\\n')",
         """  out=Path(cfg['evidence']);out.mkdir(parents=True,exist_ok=True)
  config_path=out/'run-config.json';config_raw=canonical(cfg)+b'\\n';put(config_path,config_raw)
  if resources.archive is not None:
   from .runtime_zip import raw_argv,sha_source
   config_sha=sha_source(config_raw)"""),
        ("  self.check();need_budget(cfg);resources.start('backend',argv,deadline_ns=campaign_deadline,candidate_python=True)",
         """  if resources.archive is not None:
   argv=raw_argv(resources.archive,resources.digest,'backend',config_path,config_sha)
  self.check();need_budget(cfg);resources.start('backend',argv,deadline_ns=campaign_deadline,candidate_python=True)"""),
        ("  self.check();need_budget(cfg);resources.start('ap',docker,deadline_ns=campaign_deadline)",
         """  if resources.archive is not None:
   docker[-7:]=raw_argv(resources.archive,resources.digest,'ap_supervisor','/evidence/run-config.json',config_sha,container=True)
  self.check();need_budget(cfg);resources.start('ap',docker,deadline_ns=campaign_deadline)"""))


def main():
    base = initialize()
    manifest, source, policy = prior(base)
    compose(base, source)
    source[PINS] = b'{"draft":true}\n'
    with TemporaryDirectory(prefix='seal-', dir=HERE) as temp:
        path = Path(temp) / 'draft.zip'
        raw = bundle(base, manifest, source, policy)
        publish(path, raw)
        _, payload, _, _ = load(path, sha(raw), BASE_PATH, base)
        with use_selected(path, payload):
            from aeris_runtime.pipeline_contract import compact_writer_pins
            source[PINS] = compact_writer_pins()
    raw = bundle(base, manifest, source, policy)
    wrapper = sum(p.stat().st_blocks * 512 for p in (HERE / 'launcher.py', HERE / 'polygon_capsule.py'))
    need((len(raw) + 4095) // 4096 * 4096 + wrapper <= LIMIT, 'ARTIFACT_WITH_RESERVE:' + str(len(raw)))
    publish(BUNDLE, raw)
    fd = os.open(HERE, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
    _, _, _, allocated = load(BUNDLE, sha(raw), BASE_PATH, base)
    print(sha(raw), len(raw), allocated, wrapper)


if __name__ == '__main__':
    main()
