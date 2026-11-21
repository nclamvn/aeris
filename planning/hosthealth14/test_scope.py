"""Scope, authority refusal and lifetime capacity through selected runtime functions."""
from contextlib import ExitStack
from unittest.mock import patch
from pathlib import Path
import copy,json,sys
from sealed_selection import AREA,REPO,BASE_PATH,selection
ROLES=('fresh-install','sdk-first','sdk-second','native-gate','unused-maintenance','polygon')
SLOTS=('m6301','m6302','m6303','r977','m6304','r978')
with selection()as(base,s),ExitStack()as stack:
 from aeris_runtime import integrated_release as ir,polygon_admission as p,release_plan_h13 as plan
 from aeris_runtime.failed_owner import fence_contract,handoff_owner
 from aeris_runtime.admission_supervisor import read_predecessor
 from aeris_runtime.handoff_registry import REGISTRY_CHARGE
 from aeris_runtime.fence_component import SupervisorFence
 from aeris_runtime import startup_budget as b
 from aeris_runtime.metadata_budget import OWNERS,CLOSING_OWNERS,CLOSURE
 from aeris_runtime.metadata_campaign import future_plan
 from aeris_runtime.escrow_codec import context,encode,decode,canonical
 cfg=ir.config();rows=ir.roles();assert tuple(rows)==ROLES==p.ROLES and tuple(v['slot']for v in rows.values())==SLOTS==p.SLOTS
 fcontract=fence_contract();f=SupervisorFence.acquire(*(v['path']for v in fcontract['locks']),expected=fcontract['locks']);stack.callback(f.close)
 raw,head,pids=read_predecessor(BASE_PATH,base);owner,lineage=handoff_owner(raw,head,REGISTRY_CHARGE);assert len(owner['inFlight'])==35 and lineage['refundBytes']==0
 checks=[]
 def denied(fn):
  try:fn()
  except(ValueError,KeyError)as error:return type(error).__name__+':'+str(error)
  raise AssertionError('UNAUTHORIZED_CALL_ACCEPTED')
 for name in ('corridor','link-loss','ap-reboot','ap-observation','native-restart','integrated','polygon-repair','forensic',''):
  failures=[denied(lambda:p.require_role(name)),denied(lambda:plan.require_funded_execution_role(name)),denied(lambda:p.require_execution_scope(name,'0'*64))]
  checks.append({'kind':'outside-scope','role':name,'failures':failures,'pass':True})
 for name in ROLES:
  assert p.require_role(name)==name
  denied(lambda:p.require_execution_scope(name,'0'*64))
 checks.append({'kind':'in-scope-without-permit-no-actor','pass':True,'roles':len(ROLES)})
 for i,name in enumerate(ROLES):
  assert p.exact_next(name,i)==name
  if i:denied(lambda:p.exact_next(name,i-1))
 checks.append({'kind':'exact-order','pass':True})
 bad=copy.deepcopy(cfg);bad['steps'].append(copy.deepcopy(bad['steps'][-1]));denied(lambda:ir.validate(bad))
 bad=copy.deepcopy(cfg);bad['qualificationScope']='BETA_READY';denied(lambda:ir.validate(bad))
 bad=copy.deepcopy(cfg);bad['guards']['inputFreshnessMs']=251;denied(lambda:ir.validate(bad))
 checks.append({'kind':'scope-mutation-or-guard-drift','pass':True})
 ctx=context(cfg,OWNERS,CLOSING_OWNERS,CLOSURE);snapshots=[]
 for completed in range(7):
  history=[{'slot':slot,'terminalSHA256':'4'*64,'ledgerSHA256':'5'*64}for slot in ctx.slots[:completed]]
  st=dict(release='1'*64,planSHA256='2'*64,mockOnly=True,sourceIdentity='3'*64,remaining=dict(OWNERS),closureRemaining=CLOSURE,closingOwners=dict(CLOSING_OWNERS),completed=completed,active=None,history=history,exportUsedBytes=0,previousSHA256='6'*64,sequence=2*completed)
  original=canonical(st);wire=encode(original,ctx);assert decode(wire,ctx)==original
  snapshots.append({'completed':completed,'closedBytes':len(wire)})
  if completed<6:
   st.update(sequence=2*completed+1,active={'slot':ctx.slots[completed],'sourceIdentity':'3'*64,'entryMetadataBytes':100,'ownerPID':1234});assert decode(encode(canonical(st),ctx),ctx)==canonical(st)
 checks.append({'kind':'escrow-active-and-closed-states','pass':True,'roundTrips':13})
 from aeris_runtime.control_publications import Context,authority_obligations
 from aeris_runtime.resource_model import Catalogue,campaign_file_future
 rolepairs=tuple(zip(ROLES,SLOTS));context_value=Context(*(['1'*64]*4),rolepairs,*(['2'*64]*3))
 obs=authority_obligations(context_value);assert len(obs)==24 and set(o.role for o in obs)==set(ROLES)
 catalogue=Catalogue('1'*64,rolepairs,obs,'3'*64);assert catalogue.roles==rolepairs
 denied(lambda:Context(*(['1'*64]*4),rolepairs+(('corridor','r977'),),*(['2'*64]*3)))
 denied(lambda:campaign_file_future(role_count=7))
 checks.append({'kind':'control-catalogue-and-future-files-bound-to-six','pass':True,'finiteControlObligations':24})

 budgets=[]
 # Pure preflight calculation only. Authority is separately proven to refuse.
 original_require=p.require_role
 with patch.object(p,'require_role',lambda n:original_require(n)):
  for name in ROLES:
   report=b.assess(name,remaining=dict(owner['remaining']),normal_holds=owner['normalReserve'],cleanup_holds=owner['normalCleanupReserve']);assert report['admitted'],report['blockers']
   budgets.append({'role':name,'rolesRemaining':report['remainingRoleNames'],'guardianGrossBytes':report['guardianGrossRequiredBytes'],'guardianGeneralBytes':report['guardianNetGeneralRequiredBytes'],'guardianAvailableBytes':owner['remaining']['guardian'],'guardianMarginBytes':report['guardianNetMarginBytes'],'blockers':report['blockers']})
 assert budgets[0]['guardianMarginBytes']>0 and budgets[0]['rolesRemaining']==list(ROLES)
 checks.append({'kind':'unchanged-owner-vector-short-scope-budget','pass':True})
 result={'status':'MOCK_SCOPE_AND_BUDGET_PASS_NO_AUTHORITY','roles':list(ROLES),'slots':list(SLOTS),'checks':checks,'budgets':budgets,'escrowStates':snapshots,'guardianWholeNeedBytes':budgets[0]['guardianGeneralBytes'],'guardianAvailableBytes':owner['remaining']['guardian'],'failedLeaseCount':len(owner['inFlight']),'failedLeaseBytes':lineage['quarantineBytes'],'refundBytes':0,'capsRaised':False,'fullBetaClaim':False,'actorAuthorityGranted':False,'sourceSHA':b.assess.__module__}
 (AREA/'scope-mock.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');print(json.dumps({k:result[k]for k in('status','roles','guardianWholeNeedBytes','guardianAvailableBytes','failedLeaseCount')}))
