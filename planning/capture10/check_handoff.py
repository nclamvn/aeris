"""Six-lock readonly predecessor validation; no registry or lease publication."""
import json
from contextlib import ExitStack
from selected import AREA,REPO,BASE_PATH,selection
with selection()as(base,s),ExitStack()as stack:
 from aeris_runtime.failed_owner import fence_contract,predecessor,handoff_owner,proof
 from aeris_runtime.fence_component import SupervisorFence
 from aeris_runtime.handoff_registry import REGISTRY_CHARGE
 from aeris_runtime.admission_supervisor import read_predecessor
 contract=fence_contract();f=SupervisorFence.acquire(*(r['path']for r in contract['locks']),expected=contract['locks']);stack.callback(f.close)
 raw,head,pids=read_predecessor(BASE_PATH,base);owner,lineage=handoff_owner(raw,head,REGISTRY_CHARGE)
 assert len(owner['inFlight'])==29 and lineage['refundBytes']==0 and lineage['quarantineBytes']==4079872
 (AREA/'handoff-readonly.json').write_text(json.dumps({'status':'PASS_READONLY_NO_NEW_AUTHORITY','locks':len(contract['locks']),'heldLeases':len(owner['inFlight']),'heldBytes':4079872,'refundBytes':0,'PIDsAbsent':pids,'lineage':lineage,'planEmbeddedExact':proof()['currentPlan']==json.loads(s['aeris_runtime/assets/integrated-release.json'])},sort_keys=True,indent=2)+'\n')
 print('Six-lock predecessor validation PASS; 29 leases retained')
