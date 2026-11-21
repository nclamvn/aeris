"""Real draft source functions, cold originals and finite owner derivation; no actors."""
from pathlib import Path
from contextlib import ExitStack
import json,sys,hashlib
from selected import selection,AREA,REPO,BASE_PATH,SLOTS,ROLES
with selection()as(base,s),ExitStack()as stack:
 from aeris_runtime.failed_owner import fence_contract,handoff_owner,failure_chain
 from aeris_runtime.admission_supervisor import read_predecessor
 from aeris_runtime.fence_component import SupervisorFence
 from aeris_runtime.handoff_registry import REGISTRY_CHARGE
 from aeris_runtime import integrated_release as ir,polygon_admission as pa,release_plan_h13 as rp
 from aeris_runtime import startup_budget as budget
 from aeris_runtime.inventory import release_root_contract,declared_prelude_roots
 from aeris_runtime.history_storage import history_roots
 from aeris_runtime.launch_namespace import retained_campaigns
 cfg=ir.config();rows=ir.roles();assert tuple(rows)==ROLES==pa.ROLES and tuple(v['slot']for v in rows.values())==SLOTS==pa.SLOTS
 assert all(v['seconds']==180 for v in rows.values())
 assert not(REPO/cfg['profileHome']).exists()and all(not(REPO/'evidence/betarc01'/n).exists()for n in SLOTS)
 fcontract=fence_contract();assert len(fcontract['locks'])==6
 fence=SupervisorFence.acquire(*(v['path']for v in fcontract['locks']),expected=fcontract['locks']);stack.callback(fence.close)
 raw,head,pids=read_predecessor(BASE_PATH,base);owner,lineage=handoff_owner(raw,head,REGISTRY_CHARGE)
 assert len(owner['inFlight'])==45 and lineage['quarantineBytes']==6563842 and lineage['refundBytes']==0
 ns=release_root_contract();assert ns['retainedCurrentFailureSlots']==('m6801','m7001')
 history=history_roots(REPO/'evidence/betarc01');roots,ns,names=declared_prelude_roots(REPO/'evidence/betarc01',history)
 assert all(REPO/'evidence/betarc01'/n in roots for n in('m6801','m7001'))
 assert all(REPO/'evidence/betarc01'/n not in history for n in('m6801','m7001'))
 retained=retained_campaigns();r4=next(x for x in retained if x['name']=='native-e2e01r4');assert r4['failedOwnerRefundBytes']==0 and r4['artifactBytes']==20480
 reports=[]
 for name in ROLES:
  v=budget.assess(name,remaining=dict(owner['remaining']),normal_holds=owner['normalReserve'],cleanup_holds=owner['normalCleanupReserve']);reports.append(v)
 report={'status':'DRAFT_CHECKS_PASS_WHOLE_SCOPE_ADMISSION_BLOCKED_NO_ACTORS','roles':list(ROLES),'slots':list(SLOTS),'failureCases':len(failure_chain()),'quarantineCount':45,'quarantineBytes':6563842,'refundBytes':0,'locks':len(fcontract['locks']),'latestFailedLedgerSHA256':lineage['ledgerSHA256'],'latestFailedEscrowSHA256':head,'retainedCurrentMetadataSlots':list(ns['retainedCurrentFailureSlots']),'retainedR4ArtifactBytes':r4['artifactBytes'],'guardianNeededBytes':reports[0]['guardianNetGeneralRequiredBytes'],'guardianAvailableBytes':owner['remaining']['guardian'],'guardianMarginBytes':reports[0]['guardianNetMarginBytes'],'APKActorsStarted':False,'AndroidStarted':False,'sourceOnlyNotSealed':True,'admissionBlockers':{role:v['blockers']for role,v in zip(ROLES,reports)},'admittedAllRoles':all(v['admitted']for v in reports)}
 (AREA/'draft-mock.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(json.dumps(report))
