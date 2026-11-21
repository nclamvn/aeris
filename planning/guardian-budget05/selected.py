"""Frozen C4 input plus explicit UNSEALED source overlay for controlled tests."""
from pathlib import Path
from contextlib import contextmanager
import os,sys
AREA=Path(__file__).resolve().parent;REPO=AREA.parents[1];HERE=REPO/'planning/evidence-candidate04/runtime'
sys.path[:0]=[str(HERE),str(REPO)]
from polygon_capsule import BASE,load_base,load,use_selected,sha
BASE_PATH=REPO/'evidence/nativejournal17/candidates'/BASE
PIN='016f9e9f9d5afde7efda8501631c421cd46a5ec7578649439c48bba4e3308fdf'
def original():
 os.environ.update(AERIS_REPOSITORY_ROOT=str(REPO),AERIS_CANDIDATE_DIR=str(BASE_PATH),AERIS_CANDIDATE_SHA256=BASE,PYTHONDONTWRITEBYTECODE='1');sys.path[:0]=[str(BASE_PATH/'source'),str(REPO)]
 base=load_base(BASE_PATH);seal,source,policy,held=load(HERE/'polygon-capsule.zip',PIN,BASE_PATH,base)
 return base,source
@contextmanager
def selection(*,patched=True):
 base,source=original()
 if patched:
  for path in (AREA/'source').glob('*.py'):source['aeris_runtime/'+path.name]=path.read_bytes()
 with use_selected(HERE/'polygon-capsule.zip',source):yield base,source

def read(name,source):return source.get(name)if name in source else(BASE_PATH/'source'/name).read_bytes()
