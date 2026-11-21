"""Prepared receiver repair: resolve DATA paths from verified sealed source.
No writer, actor permit, publication, retry or historical receipt mutation.
"""
import os,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent/'runtime';REPO=HERE.parents[2]
sys.path[:0]=[str(HERE),str(REPO)]
from polygon_capsule import BASE,load,load_base,use_selected,need
BASE_PATH=REPO/'evidence/nativejournal17/candidates'/BASE

def receipt_paths(path,digest,role):
 path=Path(path).absolute();need(path==HERE/'polygon-capsule.zip'and path.resolve()==path,'RECEIVER_EXACT_ARCHIVE')
 os.environ.update(AERIS_REPOSITORY_ROOT=str(REPO),AERIS_CANDIDATE_DIR=str(BASE_PATH),AERIS_CANDIDATE_SHA256=BASE)
 sys.path[:0]=[str(BASE_PATH/'source'),str(REPO)]
 manifest=load_base(BASE_PATH);seal,source,_,_=load(path,digest,BASE_PATH,manifest)
 with use_selected(path,source):
  from aeris_runtime.polygon_admission import require_role
  from aeris_runtime.control_publications import PREFIX
  require_role(role)
  import re
  need(type(PREFIX)is str and re.fullmatch('[a-z0-9-]{1,64}',PREFIX)is not None,'RECEIVER_SOURCE_PREFIX')
  root=REPO/'evidence/betarc01/reports'
  return tuple(root/(PREFIX+'-'+role+'-'+kind+'01.json')for kind in('host','authorization'))
