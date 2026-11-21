"""Mock namespace loads the sealed ZIP; never creates actor authority."""
from pathlib import Path
from contextlib import contextmanager
import os,sys
AREA=Path(__file__).resolve().parent;REPO=AREA.parents[1];HERE=AREA/'runtime'
sys.path[:0]=[str(HERE),str(REPO)]
from polygon_capsule import BASE,load_base,load,use_selected
BASE_PATH=REPO/'evidence/nativejournal17/candidates'/BASE
PIN='088065d8fc71caf9340a91031318475323e81f657eba38cb83933b874bbc0a0b'
@contextmanager
def selection(*,patched=False):
 os.environ.update(AERIS_REPOSITORY_ROOT=str(REPO),AERIS_CANDIDATE_DIR=str(BASE_PATH),AERIS_CANDIDATE_SHA256=BASE,PYTHONDONTWRITEBYTECODE='1')
 sys.path[:0]=[str(BASE_PATH/'source'),str(REPO)]
 base=load_base(BASE_PATH);_,source,_,_=load(HERE/'polygon-capsule.zip',PIN,BASE_PATH,base)
 with use_selected(HERE/'polygon-capsule.zip',source):yield base,source
