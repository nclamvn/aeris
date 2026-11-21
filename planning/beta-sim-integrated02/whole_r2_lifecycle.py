"""Verify all finite sequence states and the authorized complete milestone budget."""
import json,hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
from seal_r2 import draft,publish,load,sha,BASE_PATH,AREA,use_selected,HERE

def main():
 base,_,source,_,raw=draft()
 with TemporaryDirectory(prefix='.lifecycle-',dir=AREA)as temp:
  archive=Path(temp)/'draft.zip';publish(archive,raw);_,source,_,_=load(archive,sha(raw),BASE_PATH,base)
  with use_selected(archive,source):
   from aeris_runtime.integrated_release import config,roles
   from aeris_runtime.storage_profile import profile_contract
   from aeris_runtime.resource_model import campaign_producer_obligation
   from aeris_runtime.metadata_campaign import future_plan
   from aeris_runtime.escrow_codec import context,encode,decode,canonical
   from aeris_runtime.metadata_budget import OWNERS,CLOSING_OWNERS,CLOSURE
   from aeris_runtime.polygon_admission import cold_owner,ESCROW_SHA
   from aeris_runtime.handoff_registry import REGISTRY_CHARGE
   cfg=config();rows=roles();profile=profile_contract()
   assert len(rows)==15
   from aeris_runtime.failed_owner import proof
   owner,_=cold_owner((AREA.parents[1]/'evidence/betarc01/m5301/metadata-budget/metadata-ledger.json').read_bytes(),proof()['escrowSHA256'],REGISTRY_CHARGE)
   ctx=context(cfg,OWNERS,CLOSING_OWNERS,CLOSURE)
   generations=0;states=[]
   for completed in range(16):
    history=[{'slot':slot,'terminalSHA256':'4'*64,'ledgerSHA256':'5'*64}for slot in ctx.slots[:completed]]
    state=dict(release='1'*64,planSHA256='2'*64,mockOnly=True,sourceIdentity='3'*64,remaining=dict(OWNERS),closureRemaining=CLOSURE,closingOwners=dict(CLOSING_OWNERS),completed=completed,active=None,history=history,exportUsedBytes=0,previousSHA256='6'*64,sequence=2*completed)
    original=canonical(state);wire=encode(original,ctx);assert decode(wire,ctx)==original and len(wire)<=4096
    if completed<15:
     active={**state,'sequence':2*completed+1,'active':{'slot':ctx.slots[completed],'sourceIdentity':'3'*64,'entryMetadataBytes':100,'ownerPID':1234}}
     assert decode(encode(canonical(active),ctx),ctx)==canonical(active)
     step=cfg['steps'][completed]
     if step['kind']=='archive-unused':assert step['selectedCount']==generations;generations=0
     else:generations+=step['generations']
     assert generations+2<=8
    states.append({'completed':completed,'closedWireBytes':len(wire),'activeAfterStep':generations})
   total=sum(profile['guardianRoleAllocatedBytes'].values())+profile['guardianActivePeakBytes']
   held=owner['normalReserve'].get('guardian',0)+owner['normalCleanupReserve'].get('guardian',0)
   general=max(0,total-held);assert general<=owner['remaining']['guardian']
   campaign=campaign_producer_obligation(remaining_roles=15);assert campaign['requiredCampaignBytes']<=owner['remaining']['campaign']
   # Bound original control bytes, including long role names and ten-digit PIDs.
   common={'candidateSHA256':'1'*64,'controllerPID':2147483647,'supervisorSHA256':'2'*64}
   control=0;rowsizes=[]
   for name in rows:
    intent={**common,'role':name,'kind':'intent','rawStart':{'stdout':131072,'stderr':131072},'maximumSeconds':1200,'argvSHA256':'3'*64,'hostSourceScreenSHA256':'4'*64}
    result={**common,'role':name,'kind':'result','rootPID':2147483647,'rootExit':0,'captureComplete':True,'wrapperFailure':None,'raw':{k:{'offset':131072,'bytes':4096,'sha256':'5'*64}for k in('stdout','stderr')},'status':'ROOT_EXIT0_TYPED_OUTPUT_NOT_ACCEPTANCE'}
    charged=len(canonical(intent))+len(canonical(result));control+=charged;rowsizes.append(charged)
   assert control<=16*1024,(control,rowsizes)
  report={'status':'FINITE_LIFECYCLE_MODEL_PASSED_NOT_RUNTIME_ACCEPTANCE','candidateDraftSHA256':sha(raw),'states':states,'roundTripCases':31,'journalLimitWithRepairReserve':8,'finalActiveJournals':generations,'guardianGeneralNeedBytes':general,'guardianGeneralRemainingBytes':owner['remaining']['guardian'],'guardianCapBytes':3*2**20,'campaignNeedBytes':campaign['requiredCampaignBytes'],'campaignRemainingBytes':owner['remaining']['campaign'],'maximumNormalSupervisorControlLogicalBytes':control,'supervisorControlCapBytes':16*1024,'actorsStarted':False,'encodedBudgetImpliesMissionAcceptance':False}
  (AREA/'r2-lifecycle-proof.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(json.dumps(report,sort_keys=True))
if __name__=='__main__':main()
