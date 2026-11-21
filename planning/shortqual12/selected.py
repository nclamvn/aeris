from contextlib import contextmanager
from pathlib import Path
import importlib.util,sys
AREA=Path(__file__).resolve().parent;REPO=AREA.parents[1]
sp=importlib.util.spec_from_file_location('capture10_base',REPO/'planning/capture10/sealed_selection.py');old=importlib.util.module_from_spec(sp);sp.loader.exec_module(old)
BASE_PATH=old.BASE_PATH
@contextmanager
def selection():
 with old.selection()as(base,s):
  from polygon_capsule import use_selected
  s=dict(s)
  for p in(AREA/'source').rglob('*'):
   if p.is_file():s['aeris_runtime/'+str(p.relative_to(AREA/'source'))]=p.read_bytes();sys.modules.pop('aeris_runtime.'+p.stem,None)
  with use_selected(old.HERE/'polygon-capsule.zip',s):yield base,s
