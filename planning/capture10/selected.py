from contextlib import contextmanager
import importlib.util,sys
from pathlib import Path
AREA=Path(__file__).resolve().parent;REPO=AREA.parents[1]
sp=importlib.util.spec_from_file_location('inventory09_base',REPO/'planning/inventory09/sealed_selection.py');old=importlib.util.module_from_spec(sp);sp.loader.exec_module(old)
BASE_PATH=old.BASE_PATH
@contextmanager
def selection(patched=True):
 with old.selection()as(base,source):
  from polygon_capsule import use_selected
  source=dict(source)
  if patched:
   for p in(AREA/'source').rglob('*'):
    if not p.is_file():continue
    source['aeris_runtime/'+str(p.relative_to(AREA/'source'))]=p.read_bytes();sys.modules.pop('aeris_runtime.'+p.stem,None)
   if (AREA/'source/assets/failed-owner-proof.json').exists():source.pop('aeris_runtime/assets/failed-owner-plan.json')
  with use_selected(old.HERE/'polygon-capsule.zip',source):yield base,source
