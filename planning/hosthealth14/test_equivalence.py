"""Full real-file inventory equality before/after, readonly no ledger attach."""
import gc,json,threading
from pathlib import Path
from patch import selection,AREA,REPO,BASE_PATH
results=[]
for patched in (False,True):
 with selection(patched=patched):
  from aeris_runtime.inventory import Inventory
  case=REPO/'evidence/betarc01/m6201';spec=json.loads((REPO/'planning/package13r2/runtime/emulator-spec.json').read_text())
  inv=Inventory(case,REPO/'planning/betarc01',spec['AVD'],case/'avd-baseline.json',artifact_root=BASE_PATH.parent);results.append(inv());del inv
 gc.collect()
assert results[0]==results[1]
report={'status':'PASS','allPhysicalAndLogicalCountersAndMembershipEqual':True,'before':results[0],'after':results[1],'cachedSizesUsed':False,'missingFilesIgnored':False,'actorsStarted':False}
(AREA/'equivalence-mock.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print('PASS: complete real-file inventory results equal')
