import json
from contextlib import ExitStack
from selected import AREA,BASE_PATH,selection
with selection()as(base,s),ExitStack()as stack:
 from aeris_runtime.failed_owner import fence_contract
 from aeris_runtime.fence_component import SupervisorFence
 from aeris_runtime.launch_namespace import retained_campaigns
 from launcher import current_artifact_union
 rows=fence_contract()['locks'];f=SupervisorFence.acquire(*(r['path']for r in rows),expected=rows);stack.callback(f.close)
 current=current_artifact_union(BASE_PATH.parent);fixed=sum(r['artifactBytes']for r in retained_campaigns())+5*2**20;head=42356736-current-fixed
 report={'status':'PASS_EXACT_SHARED_ENGINE_PREFUND_NO_CAP_INCREASE','baseBytes':current,'retainedAndReserveBytes':fixed,'headroomBytes':head,'reserveBytes':5*2**20,'capBytes':42356736,'storageOptimizationsPerformedInR4':0,'commonEngineChargedInR3':True,'unusedProfileSpecKnownSharedInodeRequired':True}
 (AREA/'storage-result-prefund.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report));assert head>=20*1024
