from pathlib import Path
import sys,json
from tempfile import TemporaryDirectory
from unittest.mock import patch
from selected import AREA,selection
with TemporaryDirectory(prefix='.probe-',dir=AREA)as temp:
 home=Path(temp);case=home/'m5401';case.mkdir()
 with selection()as(base,s):
  from aeris_runtime import metadata_budget as mb,metadata_campaign as mc
  with patch.object(mb.MetadataBudget,'source_identity',lambda self:'1'*64),patch.object(mc,'metadata_root',lambda:home/'release'):
   budget=mb.MetadataBudget(case/'metadata-budget',inventory=lambda:{'metadataBytes':0},mock=True)
   print(json.dumps(budget.admit(),sort_keys=True)[:2500])
   print('state keys',list(budget.snapshot()))
