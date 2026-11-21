"""Actual sealed cold-owner/source budget, no actor or writer creation."""
from contextlib import ExitStack
import json,sys
from pathlib import Path
A=Path(__file__).resolve().parent;R=A.parents[1];sys.path[:0]=[str(R/'planning/native-e2e02'),str(R)]
from sealed_selection import selection,PIN,BASE_PATH
with selection()as(base,source),ExitStack()as stack:
 from aeris_runtime import failed_owner as f
 from aeris_runtime.admission_supervisor import read_predecessor
 from aeris_runtime.fence_component import SupervisorFence
 from aeris_runtime.handoff_registry import REGISTRY_CHARGE
 from aeris_runtime.startup_budget import assess
 rows=f.fence_contract()['locks'];fence=SupervisorFence.acquire(*(r['path']for r in rows),expected=rows);stack.callback(fence.close)
 raw,head,pids=read_predecessor(BASE_PATH,base);owner,line=f.handoff_owner(raw,head,REGISTRY_CHARGE)
 assert len(owner['inFlight'])==45 and line['quarantineBytes']==6563842 and line['refundBytes']==0
 reports=[]
 for name in('fresh-install','sdk-first','sdk-second','native-gate','unused-maintenance','polygon'):
  r=assess(name,remaining=owner['remaining'],normal_holds=owner['normalReserve'],cleanup_holds=owner['normalCleanupReserve']);reports.append({'role':name,'admitted':r['admitted'],'blockers':r['blockers'],'childRequiredBytes':r['knownConcurrentStartupClaimsBytes']['child_output'],'childAvailableBytes':r['perOwnerAvailableBytes']['child_output']})
 assert all(r['admitted']for r in reports[:-1])and not reports[-1]['admitted']and reports[-1]['blockers']==['SOURCE_SIMULTANEOUS_OWNER:child_output']and reports[-1]['childRequiredBytes']-reports[-1]['childAvailableBytes']==528384
 result={'status':'CONFIRMED_SEALED_SIX_ROLE_NOT_ADMITTED','candidateSHA256':PIN,'actualSixLocksHeld':True,'actualPredecessorVerified':True,'quarantineCount':45,'quarantineBytes':6563842,'refundBytes':0,'roles':reports,'wholeScopeAdmitted':False,'deficitBytes':528384,'actorAuthorityGranted':False,'actorsStarted':False,'C0Created':False,'registryPublished':False,'newSlotsCreated':False,'guardChanged':False}
 (A/'sealed-funding-result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
