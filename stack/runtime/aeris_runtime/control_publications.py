"""Source-selected control obligations, never an execution permission.

The same exact original bytes are observed at a genuine Inventory cut. Before a
closed role is independently proved they remain MATERIALIZED: actual bytes
replace only the same allocation hold, never produce a failed-owner refund.
"""
from dataclasses import dataclass
from pathlib import Path
import hashlib,json,re
from .resource_model import Obligation,Catalogue,Observation,need
from .obligation_reader import FilesystemCut,exact_json
HEX=re.compile('[a-f0-9]{64}')
PREFIX='native-console03'
BOUNDS=(('host',8192),('authorization',4096),('audit-handoff',4096),('audit-consumed',4096))
@dataclass(frozen=True)
class Context:
 source:str
 candidate:str
 entry_sha:str
 role_plan_sha:str
 roles:tuple
 source_pins:str
 phase_sha:str
 profile_sha:str
 source_only:bool=False
 required_masks:tuple=()
 def __post_init__(self):
  need(type(self.source_only)is bool and (self.candidate=='0'*64)==self.source_only,'PUBLICATION_PREVIEW_SENTINEL_ONLY')
  need(all(type(s)is str and HEX.fullmatch(s)for s in(self.source,self.candidate,self.entry_sha,self.role_plan_sha,self.source_pins,self.phase_sha,self.profile_sha)),'PUBLICATION_CONTEXT_SHA')
  need(type(self.required_masks)is tuple and (not self.required_masks or(len(self.required_masks)==len(self.roles) and all(type(x)is int and 0<=x<=15 for x in self.required_masks))),'PUBLICATION_MONOTONIC_MASK')
  need(tuple(self.roles)==(('fresh-install','m7201'),('sdk-first','m7202'),('sdk-second','m7203'),('native-gate','r995'),('unused-maintenance','m7204'),('polygon','r996')),'PUBLICATION_21_ROLES')
  need(all(type(r)is str and re.fullmatch('[a-z][a-z0-9-]{0,63}',r)and type(s)is str and re.fullmatch('[mgr][0-9]{3,4}',s)for r,s in self.roles),'PUBLICATION_ROLE_SLOT')
def canonical(v):return(json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
def authority_obligations(context):
 need(type(context)is Context,'PUBLICATION_SOURCE_CONTEXT')
 result=[]
 for role,slot in context.roles:
  for kind,bound in BOUNDS:
   suffix=kind+'01.json'if kind in('host','authorization')else kind+'.json'
   path='evidence/betarc01/reports/'+PREFIX+'-'+role+'-'+suffix
   result.append(Obligation('control:'+role+':'+kind,'metadata',bound,path,kind,role,slot))
 return tuple(result)
def _typed(v,key,value):need(key in v and type(v[key])is type(value)and v[key]==value,'PUBLICATION_TYPED_'+key)
def _ref(v,original,relative,root):
 need(type(v)is dict and set(v)=={'path','bytes','sha256'},'PUBLICATION_REFERENCE_SCHEMA')
 need(v['path']in(relative,str(Path(root)/relative))and type(v['bytes'])is int and v['bytes']==len(original.raw)and v['sha256']==original.sha256,'PUBLICATION_REFERENCE_ORIGINAL')
def _base(v,c,role,slot,fmt):
 _typed(v,'format',fmt);_typed(v,'version',1);_typed(v,'role',role);_typed(v,'candidateSHA256',c.candidate)
 if'slot'in v:_typed(v,'slot',slot)
def authorization_document(candidate,role,slot,role_plan_sha,host_ref):
 """Exact source-owned capsule DATA. File/phase/authority gates are separate."""
 for value in(candidate,role_plan_sha):need(type(value)is str and HEX.fullmatch(value),'AUTHORIZATION_CONTEXT_SHA')
 need(type(role)is str and re.fullmatch('[a-z][a-z0-9-]{0,63}',role)and type(slot)is str and re.fullmatch('(m[0-9]{4}|[gr][0-9]{3})',slot),'AUTHORIZATION_ROLE_SLOT')
 need(type(host_ref)is dict and set(host_ref)=={'path','bytes','sha256'},'AUTHORIZATION_HOST_REF_SCHEMA')
 need(type(host_ref['path'])is str and bool(host_ref['path'])and type(host_ref['bytes'])is int and 0<host_ref['bytes']<=8192 and type(host_ref['sha256'])is str and HEX.fullmatch(host_ref['sha256']),'AUTHORIZATION_HOST_REF_TYPES')
 return {'format':'aeris-h13-root-role-execution-authorization','version':1,
  'status':'ROOT_USER_RESUMED_ACTUAL_EXECUTION_SELECTED_COLD_CHAIN_ROLE',
  'candidateSHA256':candidate,'role':role,'slot':slot,'rolePlanSHA256':role_plan_sha,
  'userResumedActualExecution':True,'automaticRetry':False,'authorityRestorable':False,
  'hostQualificationRef':dict(host_ref)}

def validate_authorization(value,*,candidate,role,slot,role_plan_sha,host_ref=None):
 """Typed exact schema, not a status alias or a native execution permission."""
 need(type(value)is dict,'AUTHORIZATION_OBJECT')
 supplied=value.get('hostQualificationRef')
 expected=authorization_document(candidate,role,slot,role_plan_sha,supplied)
 need(set(value)==set(expected),'AUTHORIZATION_EXACT_FIELDS')
 for key,wanted in expected.items():
  need(type(value[key])is type(wanted)and value[key]==wanted,'AUTHORIZATION_TYPED_'+key)
 if host_ref is not None:need(supplied==host_ref,'AUTHORIZATION_EXACT_HOST_REF')
 return value

def observe_authority(cut,context,*,root,completed=0):
 """No caller Boolean can mark a file complete or restore authority.

Missing originals hold their whole bounds. Existing originals must satisfy the
original H13 and one-use handoff schemas and all linked bytes. They stay
MATERIALIZED until the separate original closed-role proof is available.
"""
 need(type(cut)is FilesystemCut and type(context)is Context and cut.source==context.source,'PUBLICATION_INVENTORY_CUT')
 need(type(completed)is int and 0<=completed<=15,'PUBLICATION_COMPLETED_PREFIX')
 obligations=authority_obligations(context);rows=[]
 for role,slot in context.roles:
  selected=[o for o in obligations if o.role==role];originals={o.kind:cut.original(o.path)for o in selected};docs={}
  for kind,original in originals.items():
   if original is not None:docs[kind]=exact_json(original)
  try:
   required=15 if context.roles.index((role,slot))<completed else(context.required_masks[context.roles.index((role,slot))]if context.required_masks else 0)
   for bit,(kind,_)in enumerate(BOUNDS):need(not(required&(1<<bit))or kind in docs,'PUBLICATION_REQUIRED_ORIGINAL_MISSING:'+kind)
   if'host'in docs:
    h=docs['host'];_base(h,context,role,slot,'aeris-betasim25-root-host-qualification');_typed(h,'slot',slot)
    _typed(h,'adminSourceSHA256',context.entry_sha);_typed(h,'automaticRetry',False);_typed(h,'authorityRestorable',False);_typed(h,'flightAcceptance',False)
    _typed(h,'selectedModuleOriginVerified',True);_typed(h,'status','SOURCE_AND_HOST_SCREEN_ONLY_RUNTIME_GATES_STILL_REQUIRED')
    for key in('diskWholeAdmitted','artifactWholeAdmitted','metadataSourceInventoryAdmitted'):_typed(h['admission'],key,True)
   if'authorization'in docs:
    a=docs['authorization'];validate_authorization(a,candidate=context.candidate,role=role,slot=slot,role_plan_sha=context.role_plan_sha)
    need('host'in docs,'AUTHORIZATION_WITHOUT_ORIGINAL_HOST');host=next(o for o in selected if o.kind=='host');_ref(a['hostQualificationRef'],originals['host'],host.path,root)
   if'audit-handoff'in docs:
    h=docs['audit-handoff'];_base(h,context,role,slot,'aeris-betasim25-audit-handoff');_typed(h,'slot',slot);_typed(h,'sourcePinsSHA256',context.source_pins);_typed(h,'helperSHA256',context.phase_sha);_typed(h,'actorAuthorityGranted',False)
    need(type(h['rootPID'])is int and h['rootPID']>1 and type(h['rootStartedHostNs'])is int and 0<h['rootStartedHostNs']<2**64,'HANDOFF_ORIGINAL_PRODUCER')
    t=h['auditReceiptBinding'];need(type(t)is dict,'AUDIT_RECEIPT_BINDING_SCHEMA')
    for key,value in(('candidateSHA256',context.candidate),('sourcePinsSHA256',context.source_pins),('scope','AS_OF_AUDIT'),('currentSourceGatesVerified',True),('currentArchiveIntegrityClaim',False),('actorsAuthorized',False)):_typed(t,key,value)
    need(t.get('receiptRef')==h.get('auditReceiptRef')and type(h.get('auditReceiptRef'))is dict,'AUDIT_ORIGINAL_RECEIPT_REF')
    need('authorization'in docs,'HANDOFF_WITHOUT_ORIGINAL_AUTHORIZATION')
   if'audit-consumed'in docs:
    c=docs['audit-consumed'];_base(c,context,role,slot,'aeris-betasim25-audit-consumed');_typed(c,'slot',slot);_typed(c,'sourcePinsSHA256',context.source_pins);_typed(c,'actorAuthorityGranted',False)
    need('audit-handoff'in docs,'CONSUMED_WITHOUT_ORIGINAL_HANDOFF');h=docs['audit-handoff']
    for key in('rootPID','rootStartedHostNs'):_typed(c,key,h[key])
    handoff=next(o for o in selected if o.kind=='audit-handoff');_ref(c['handoffRef'],originals['audit-handoff'],handoff.path,root)
  except (KeyError,TypeError,ValueError)as error:
   for o in selected:
    original=originals[o.kind]
    rows.append(Observation(o.identity,'INVALID',0,0,'',reason=type(error).__name__+':'+str(error)[:160])if original is None else Observation(o.identity,'INVALID',original.physical,len(original.raw),original.sha256,reason=type(error).__name__+':'+str(error)[:160]))
   continue
  for o in selected:
   original=originals[o.kind]
   rows.append(Observation(o.identity,'UNPUBLISHED')if original is None else Observation(o.identity,'PUBLISHED'if context.roles.index((role,slot))<completed else'MATERIALIZED',original.physical,len(original.raw),original.sha256,source=context.source,role=role,slot=slot,cut_id=cut.identity))
 return tuple(rows)

def context_from_selected(role):
 from .polygon_admission import control_context
 return control_context(role)

def _original_context_from_selected(role):
 from .integrated_release import config,roles,bound_candidate
 from .pipeline_contract import require_closed_contract
 from .metadata_budget import MetadataBudget
 from .storage_profile import profile_contract
 from .paths import repository,PACKAGE_ROOT
 root=repository();selected,candidate,manifest=bound_candidate();plan=roles();need(role in plan,'PUBLICATION_SELECTED_ROLE')
 area=Path(config()['profileSpec']).parent;entry=str(area/'entry.py');phase=str(area/'history_phase.py');pins=manifest['productSourceSHA256']
 for n in(entry,phase):need(n in pins and hashlib.sha256((root/n).read_bytes()).hexdigest()==pins[n],'PUBLICATION_SELECTED_ENTRY_SOURCE')
 need(pins==manifest['productInputClosure']['pins'],'PUBLICATION_SELECTED_INPUT_GRAPH')
 import sys
 masks=[0]*15;module=sys.modules.get('planning.betasimrc02.runtime-betasim25-repair02.history_phase')
 if module is not None and getattr(module,'_ACTIVE',None)is not None:
  need(module.support_contract(manifest['productInputClosure'])['supported'],'PUBLICATION_CURRENT_PHASE_SOURCE')
  session=module.session();need(session.role==role and session.candidate==candidate,'PUBLICATION_CURRENT_PHASE_ROLE')
  need(session.phase in('PRE_AUDIT','AUDIT_VALIDATED','CONSUMED'),'PUBLICATION_UNCERTAIN_SOURCE_PHASE')
  masks[list(plan).index(role)]=15 if session.phase=='CONSUMED'else 3
 return Context(MetadataBudget.source_identity(None),candidate,pins[entry],hashlib.sha256((PACKAGE_ROOT/'assets/release-plan-h13.json').read_bytes()).hexdigest(),tuple((name,row['slot'])for name,row in plan.items()),require_closed_contract()['sourcePinsSHA256'],pins[phase],hashlib.sha256(canonical(profile_contract())).hexdigest(),False,tuple(masks))

def context_from_source_preview(role,inventory):
 """A full-hold source forecast, never fallback after a failed candidate load."""
 import os
 from .inventory import Inventory
 from .integrated_release import config,roles
 from .pipeline_contract import require_closed_contract
 from .product_inputs import validate
 from .metadata_budget import MetadataBudget
 from .storage_profile import profile_contract
 from .paths import repository,PACKAGE_ROOT
 root=repository();v=config();plan=roles();need(type(inventory)is Inventory and inventory.preview is True and role in plan,'PUBLICATION_GENUINE_SOURCE_PREVIEW')
 need(os.environ.get('AERIS_CANDIDATE_SHA256')=='0'*64 and os.environ.get('AERIS_CANDIDATE_DIR')==str(root/'evidence/nativejournal17/candidates'/('0'*64)),'PUBLICATION_EXPLICIT_NO_CANDIDATE_SENTINEL')
 need(not(root/'evidence/nativejournal17/candidates'/('0'*64)).exists(),'PUBLICATION_NO_SENTINEL_CANDIDATE')
 for row in plan.values():
  path=root/'evidence/betarc01'/row['slot'];need(not path.exists()and not path.is_symlink(),'PUBLICATION_PREVIEW_ALL21_UNUSED')
 for name in(v['profileHome'],v['metadataRoot']):
  path=root/name;need(not path.exists()and not path.is_symlink(),'PUBLICATION_PREVIEW_NO_PROFILE_ESCROW')
 graph=validate();contract=require_closed_contract();area=Path(v['profileSpec']).parent;entry=str(area/'entry.py');phase=str(area/'history_phase.py')
 for name in(entry,phase):need(graph['pins'].get(name)==hashlib.sha256((root/name).read_bytes()).hexdigest(),'PUBLICATION_PREVIEW_HELD_CANONICAL_SOURCE')
 ctx=Context(MetadataBudget.source_identity(None),'0'*64,graph['pins'][entry],hashlib.sha256((PACKAGE_ROOT/'assets/release-plan-h13.json').read_bytes()).hexdigest(),tuple((name,row['slot'])for name,row in plan.items()),contract['sourcePinsSHA256'],graph['pins'][phase],hashlib.sha256(canonical(profile_contract())).hexdigest(),True)
 for obligation in authority_obligations(ctx):
  path=root/obligation.path;need(not path.exists()and not path.is_symlink(),'PUBLICATION_PREVIEW_NO_PRIOR_CONTROL')
 return ctx
