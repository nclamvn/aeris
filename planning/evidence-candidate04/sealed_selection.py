"""Mock namespace loads the sealed ZIP; never creates actor authority."""
from pathlib import Path
from contextlib import contextmanager
import os,sys
AREA=Path(__file__).resolve().parent;REPO=AREA.parents[1];HERE=AREA/'runtime'
sys.path[:0]=[str(HERE),str(REPO)]
from polygon_capsule import BASE,load_base,load,use_selected
BASE_PATH=REPO/'evidence/nativejournal17/candidates'/BASE
PIN='016f9e9f9d5afde7efda8501631c421cd46a5ec7578649439c48bba4e3308fdf'
@contextmanager
def selection(*,patched=False):
 os.environ.update(AERIS_REPOSITORY_ROOT=str(REPO),AERIS_CANDIDATE_DIR=str(BASE_PATH),AERIS_CANDIDATE_SHA256=BASE,PYTHONDONTWRITEBYTECODE='1')
 sys.path[:0]=[str(BASE_PATH/'source'),str(REPO)]
 base=load_base(BASE_PATH);_,source,_,_=load(HERE/'polygon-capsule.zip',PIN,BASE_PATH,base)
 with use_selected(HERE/'polygon-capsule.zip',source):yield base,source
