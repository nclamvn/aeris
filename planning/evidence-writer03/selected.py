"""Read the frozen release and load isolated, unsealed test source overlays."""
from contextlib import contextmanager
import hashlib,json,os,sys
from pathlib import Path
AREA=Path(__file__).resolve().parent;REPO=AREA.parents[1]
RUNTIME=REPO/'planning/beta-sim-integrated02/runtime-r2'
sys.path.insert(0,str(RUNTIME))
from polygon_capsule import BASE,load,load_base,sha,use_selected
BASE_PATH=REPO/'evidence/nativejournal17/candidates'/BASE
BUNDLE=RUNTIME/'polygon-capsule.zip'
DIGEST='a83f7c6983f7cf53bc44d9f5d7505489464458a968e8ee4066ea5c6e2c9c6cf2'

def originals():
 os.environ.update(AERIS_REPOSITORY_ROOT=str(REPO),AERIS_CANDIDATE_DIR=str(BASE_PATH),AERIS_CANDIDATE_SHA256=BASE,PYTHONDONTWRITEBYTECODE='1')
 sys.path[:0]=[str(BASE_PATH/'source'),str(REPO)]
 base=load_base(BASE_PATH);_,source,_,_=load(BUNDLE,DIGEST,BASE_PATH,base)
 return base,source

def read(name,source):
 return source[name]if name in source else(BASE_PATH/'source'/name).read_bytes()

@contextmanager
def selection(*,patched=False):
 base,source=originals()
 if patched:
  for p in(AREA/'source').glob('*.py'):source['aeris_runtime/'+p.name]=p.read_bytes()
 with use_selected(BUNDLE,source):yield base,source
