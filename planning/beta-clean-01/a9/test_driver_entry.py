"""Exercise all six frozen driver entrypoints in read-only mode on A9."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from build import exact


def original_module(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


if __name__ == '__main__':
    source = (HERE.parent / 'a8/test_driver_entry.py').read_bytes()
    source = exact(source, 'from build import A7, BASE_PATH, BUNDLE, PROFILE, REPO, initialize, original_module',
                   "from build import BASE_PATH, BUNDLE, PROFILE, REPO, initialize\nA7 = HERE.parent / 'a7'")
    source = source.replace(b'betasim25-repair04', b'betasim25-repair05')
    exec(compile(source, __file__, 'exec'), globals())
