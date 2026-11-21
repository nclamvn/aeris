"""Build a successor to A1 by replacing only selected overlay members."""

from io import BytesIO
import json
from pathlib import Path
import os
import sys
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / 'a0')]
from polygon_capsule import BASE, LIMIT, canonical, load, need, sha

REPO = HERE.parents[2]
BASE_PATH = REPO / 'evidence/nativejournal17/candidates' / BASE
OLD = HERE.parent / 'a1/polygon-capsule.zip'
OLD_SHA = '3d9c29ade25998d837a22ba918bbc1848a3080232f89df7f6b5da05633beca47'
ZIP = HERE / 'polygon-capsule.zip'
DRAFT = HERE / 'draft-capsule.zip'
SEAL = HERE / 'writer-seal.json'
RUNTIME = 'aeris_runtime/product_runtime.py'
PIN = 'aeris_runtime/assets/pipeline-writer-pins.json'


def base_manifest():
    os.environ.update(AERIS_REPOSITORY_ROOT=str(REPO), AERIS_CANDIDATE_DIR=str(BASE_PATH),
                      AERIS_CANDIDATE_SHA256=BASE)
    sys.path[:0] = [str(BASE_PATH / 'source'), str(REPO)]
    from aeris_runtime.candidate import load as directory_candidate
    return directory_candidate(BASE_PATH, BASE)


def candidate_bytes(base):
    from base64 import b64encode
    from difflib import SequenceMatcher

    seal, previous, _, _ = load(OLD, OLD_SHA, BASE_PATH, base)
    with ZipFile(OLD) as bundle:
        parts = {name: bundle.read(name) for name in ('polygon_capsule.py', 'policy.py', 'changes.json')}
    deltas = json.loads(parts['changes.json'])
    changes = {}
    runtime = previous[RUNTIME]
    for before, after in (
        (b"  self.repo=repository();self.candidate=Path(candidate).resolve();self.digest=digest;self.manifest=load(self.candidate,digest)",
         b"""  self.repo=repository();self.digest=digest;path=Path(candidate)
  self.candidate_archive=path.absolute() if path.suffix=='.zip' else None
  self._zip_spec=None
  if self.candidate_archive is not None:
   from .runtime_zip import runtime_candidate
   self.candidate,self.manifest,self._zip_spec=runtime_candidate(self.candidate_archive,digest,__loader__)
  else:
   need('!/' not in __file__,'ZIP_SELECTED_RUNTIME_REQUIRES_ARCHIVE')
   self.candidate=path.resolve();self.manifest=load(self.candidate,digest)"""),
        (b"  from .check_metrics import CheckMetrics\n  self.check_metrics=CheckMetrics()",
         b"""  if self.candidate_archive is not None:
   from .integrated_release import config
   from .polygon_admission import SLOTS
   need(self.root.name in SLOTS,'ZIP_EXECUTION_SLOT_SCOPE')
   need(self.spec_path==self.repo/config()['profileSpec'] and self.spec_raw==self._zip_spec,'ZIP_SELECTED_SPEC')
  from .check_metrics import CheckMetrics
  self.check_metrics=CheckMetrics()"""),
    ):
        need(runtime.count(before) == 1, 'EXACT_WORKBENCH_PREIMAGE')
        runtime = runtime.replace(before, after, 1)
    changes[RUNTIME] = runtime
    changes['aeris_runtime/runtime_zip.py'] = (HERE / 'runtime_zip.py').read_bytes()
    changes[PIN] = SEAL.read_bytes() if SEAL.exists() else b'{"draft":true}\n'
    for name, raw in changes.items():
        prior = (BASE_PATH / 'source' / name).read_bytes() if name in base['sourceSHA256'] else b''
        if prior:
            need(sha(prior) == base['sourceSHA256'][name], 'BASE_SOURCE_HASH')
        a, b = prior.splitlines(keepends=True), raw.splitlines(keepends=True)
        deltas[name] = [[i, j, b64encode(b''.join(b[k:l])).decode('ascii')]
                        for tag, i, j, k, l in SequenceMatcher(None, a, b, autojunk=False).get_opcodes()
                        if tag != 'equal']
    parts['changes.json'] = canonical(deltas)
    seal['members'] = {name: sha(raw) for name, raw in parts.items()}
    seal['resolved'].update({name: sha(raw) for name, raw in changes.items()})
    stream = BytesIO()
    with ZipFile(stream, 'w', allowZip64=False) as zip_file:
        for name, raw in sorted({**parts, 'manifest.json': canonical(seal)}.items()):
            zip_file.writestr(ZipInfo(name), raw, compress_type=ZIP_DEFLATED, compresslevel=9)
    blob = stream.getvalue()
    need(0 < len(blob) <= LIMIT, 'ZIP_SIZE_BOUND')
    return blob


def publish(path, raw):
    if path.exists():
        need(path.read_bytes() == raw, 'IMMUTABLE_OUTPUT_MISMATCH')
        return
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o444)
    with os.fdopen(fd, 'wb') as f:
        f.write(raw)
        f.flush()
        os.fsync(f.fileno())
    fd = os.open(HERE, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


if __name__ == '__main__':
    from polygon_capsule import use_selected

    base = base_manifest()
    if not SEAL.exists():
        draft = candidate_bytes(base)
        publish(DRAFT, draft)
        _, source, _, _ = load(DRAFT, sha(draft), BASE_PATH, base)
        with use_selected(DRAFT, source):
            from aeris_runtime.pipeline_contract import compact_writer_pins
            publish(SEAL, compact_writer_pins())
    blob = candidate_bytes(base)
    publish(ZIP, blob)
    _, source, _, allocated = load(ZIP, sha(blob), BASE_PATH, base)
    print(sha(blob), len(blob), allocated, len(source))
