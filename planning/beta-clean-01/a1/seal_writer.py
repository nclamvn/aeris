"""Generate the original writer-contract digest from the selected staged bytes."""

from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'a0')]
from run import BASE_PATH, base_manifest
from polygon_capsule import load, sha, use_selected

if __name__ == '__main__':
    draft = HERE / 'draft-capsule.zip'
    manifest = base_manifest()
    _, source, _, _ = load(draft, sha(draft.read_bytes()), BASE_PATH, manifest)
    with use_selected(draft, source):
        from aeris_runtime.pipeline_contract import compact_writer_pins
        raw = compact_writer_pins()
    path = HERE / 'writer-seal.json'
    if not path.exists():
        with path.open('xb') as stream:
            stream.write(raw)
    elif path.read_bytes() != raw:
        raise ValueError('WRITER_SEAL_EXISTS_DIFFERENT')
    print(sha(raw))
