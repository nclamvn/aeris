"""Unsealed source-only overlay, not a runtime selection or actor permit."""
from contextlib import contextmanager
import importlib.util
from pathlib import Path
AREA=Path(__file__).resolve().parent;REPO=AREA.parents[1]
sp=importlib.util.spec_from_file_location('retained_source08',REPO/'planning/source-zip08/sealed_selection.py');old=importlib.util.module_from_spec(sp);sp.loader.exec_module(old)
BASE_PATH=old.BASE_PATH;HERE=old.HERE;PIN=old.PIN
@contextmanager
def selection(*,patched=True):
 with old.selection()as(base,source):
  from polygon_capsule import use_selected
  source=dict(source)
  if patched:
   for p in(AREA/'source').rglob('*'):
    if p.is_file():source['aeris_runtime/'+str(p.relative_to(AREA/'source'))]=p.read_bytes()
  with use_selected(HERE/'polygon-capsule.zip',source):yield base,source
