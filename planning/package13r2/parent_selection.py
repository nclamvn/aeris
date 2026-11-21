"""Mock namespace loads the sealed ZIP; never creates actor authority."""
from pathlib import Path
from contextlib import contextmanager
import os,sys
AREA=Path(__file__).resolve().parent;REPO=AREA.parents[1];HERE=REPO/'planning/package13r1/runtime'
sys.path[:0]=[str(HERE),str(REPO)]
from polygon_capsule import BASE,load_base,load,use_selected
BASE_PATH=REPO/'evidence/nativejournal17/candidates'/BASE
PIN='e1bc634004553431d7e5d45a5ebfde53669cc16838ecd23eb167ef40156cab43'
@contextmanager
def selection(*,patched=False):
 os.environ.update(AERIS_REPOSITORY_ROOT=str(REPO),AERIS_CANDIDATE_DIR=str(BASE_PATH),AERIS_CANDIDATE_SHA256=BASE,PYTHONDONTWRITEBYTECODE='1')
 sys.path[:0]=[str(BASE_PATH/'source'),str(REPO)]
 base=load_base(BASE_PATH);_,source,_,_=load(HERE/'polygon-capsule.zip',PIN,BASE_PATH,base)
 with use_selected(HERE/'polygon-capsule.zip',source):yield base,source
