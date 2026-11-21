"""Isolated source transform, never edits a retained candidate."""
from pathlib import Path
import sys
from contextlib import contextmanager
AREA=Path(__file__).resolve().parent;REPO=AREA.parents[1]
sys.path.insert(0,str(REPO/'planning/package13r2'))
from sealed_selection import selection as previous,BASE_PATH

@contextmanager
def selection(*,patched=True):
 with previous()as(base,original):
  from polygon_capsule import use_selected
  source=dict(original)
  if patched:
   core=(BASE_PATH/'source/aeris_runtime/candidate.py').read_text()
   raw=core
   begin=raw.index(' check();value=os.stat(base,follow_symlinks=False)\n',raw.index('def walk_allocations('))
   end=raw.index('\ndef allocated_unique(',begin);body=raw[begin:end]
   # The recursive local's closure points back to itself and to visit, which
   # owns a whole inventory cut. Break that cycle on ALL exits after fd cleanup.
   replacement=' try:\n'+''.join(' '+line+'\n'for line in body.splitlines())+' finally:\n  descend=None\n'
   raw=raw[:begin]+replacement+raw[end:]
   # The historical candidate validator remains sealed and preloaded. Put its
   # finite allocation walker + exact union checks in the already selected
   # inventory module; do not monkeypatch the historical validator's globals.
   import ast
   tree=ast.parse(raw);definitions={x.name:ast.get_source_segment(raw,x)for x in tree.body if isinstance(x,ast.FunctionDef)}
   helpers='\n# HOSTHEALTH14: source-pinned scan implementation with deterministic release.\nfrom .candidate import artifact_charged_bytes,old15_members,OLD15_ARTIFACTS,canonical\n'+definitions['walk_allocations']+'\n'+definitions['allocated_artifact_union']+'\n'
   n='aeris_runtime/inventory.py';raw=source[n].decode()+helpers
   compile(raw,n,'exec',dont_inherit=True);source[n]=raw.encode()
  with use_selected(AREA/'unsealed-preview.zip',source):yield base,source
