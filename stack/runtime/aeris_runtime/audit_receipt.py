"""Read-only AS_OF audit input. Receipt integrity is never actor authority.
The deployed runtime neither imports nor executes the historical auditor.
"""
from pathlib import Path
import base64,hashlib,json,re,stat
from .paths import PACKAGE_ROOT,repository
HEX=re.compile('[a-f0-9]{64}')
ASSET=PACKAGE_ROOT/'assets/runtime-boundary.json'
RECEIPT_MAX=4096
EXPECTED_POLICY='967a9b88ccd9feb915ae20a6e1ec8082e6dadd9df78664127b5978d6c04bea51'
EXPECTED_GATE='37ad0576cb039478939ec00397e3d1ea4f6454570e49a0e97ec4d24393eab0dc'
KNOWN_GAP='research/gcs34/__pycache__/capture.cpython-314.pyc'
def need(v,n):
 if not v:raise ValueError('RUNTIME_AUDIT_'+n)
def canonical(v):return(json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def boundary_contract():
 raw=ASSET.read_bytes();need(len(raw)<=32768,'BOUNDARY_SOURCE_BOUND');v=json.loads(raw)
 need(canonical(v)==raw and v.get('format')=='aeris-runtime-boundary'and type(v.get('version'))is int and v['version']==1,'BOUNDARY_SCHEMA')
 rows=v.get('auditOnlyInputs');need(type(rows)is dict and len(rows)==33,'EXACT_AUDIT33')
 for name,row in rows.items():
  need(type(name)is str and not Path(name).is_absolute()and'..'not in Path(name).parts and type(row)is dict and set(row)=={'sha256','logicalBytes','allocatedBytes','coldIdentity'},'AUDIT_MEMBER_SCHEMA')
  need(type(row['sha256'])is str and HEX.fullmatch(row['sha256'])and all(type(row[k])is int and row[k]>=0 for k in('logicalBytes','allocatedBytes'))and type(row['coldIdentity'])is list and len(row['coldIdentity'])==8 and all(type(x)is int and x>=0 for x in row['coldIdentity']),'AUDIT_MEMBER_TYPES')
 need(v.get('disposition')=={'noLegacyExecution':True,'failedOwnershipRetained':True},'NO_HISTORICAL_OWNER_REFUND')
 return v

def normal_writer_qualification():
 """Capacity and source-shaped nominal workload qualification are distinct."""
 row=boundary_contract().get('workloadQualificationRef')
 need(type(row)is dict and row.get('status')in('UNPROVED','QUALIFIED_SOURCE_SHAPED_MOCK'),'WORKLOAD_STATUS')
 if row['status']=='UNPROVED':return {**row,'qualified':False,'actorsAuthorized':False,'missionAcceptance':False}
 from .metadata_budget import MetadataBudget
 from .storage_profile import profile_contract
 ref=row.get('ref');need(type(ref)is dict and set(ref)=={'path','bytes','sha256'},'WORKLOAD_EXACT_REF')
 from .obligation_reader import read_original
 original=read_original(repository(),ref['path'],maximum_logical=32768,maximum_physical=32768)
 need(len(original.raw)==ref['bytes']and original.sha256==ref['sha256'],'WORKLOAD_ORIGINAL_SHA')
 proof=json.loads(original.raw);need(proof.get('sourceSHA256')==row['sourceSHA256']==workload_basis()and proof.get('scenarioSHA256')==row['scenarioSHA256']and proof.get('profile')==row['profile']==profile_contract()['id'],'WORKLOAD_SELECTED_SOURCE')
 need(proof.get('complete21Roles')is True and proof.get('all14OwnersSourceEnforced')is True and proof.get('faultsPreserved')is True and proof.get('actorsAuthorized')is False,'WORKLOAD_GENUINE_SOURCE_SHAPED_PROOF')
 return {**row,'qualified':True,'actorsAuthorized':False,'missionAcceptance':False}

from .receipt_codec import decode_receipt

def require_runtime_receipt():
 from .integrated_release import bound_candidate
 _, candidate, manifest = bound_candidate()
 return _require_receipt(candidate, manifest)

def require_selected_runtime_receipt(role, candidate):
 from .polygon_admission import require_execution_scope
 require_execution_scope(role, candidate)
 return preview_selected_runtime_receipt(candidate)

def preview_selected_runtime_receipt(candidate):
 from .polygon_admission import current
 from .runtime_zip import runtime_candidate
 from . import product_runtime
 selection = current()
 need(selection.candidate == candidate, 'SELECTED_CAPSULE_IDENTITY')
 loader = product_runtime.__loader__
 path = loader.path.removesuffix('!/aeris_runtime/product_runtime.py')
 _, manifest, _ = runtime_candidate(path, candidate, loader)
 return _require_receipt(candidate, manifest)

def _require_receipt(candidate, manifest):
 """Current genuine gates are checked independently of a good old receipt."""
 from .product_inputs import validate
 from .pipeline_contract import require_closed_contract
 from .obligation_reader import read_original
 graph=validate(manifest['productInputClosure']);current=require_closed_contract();policy=boundary_contract()
 need(not(set(policy['auditOnlyInputs'])&set(graph['pins'])),'AUDIT_CODE_REENTERED_ACTIVE_GRAPH')
 need(policy.get('activeRuntimeInputSetSHA256')==sha(canonical(sorted(graph['pins']))),'ACTIVE_RUNTIME_INPUT_MEMBERSHIP_IDENTITY')
 import sys
 for module in tuple(sys.modules.values()):
  filename=getattr(module,'__file__',None)
  if filename:
   path=Path(filename).absolute();relative=str(path.relative_to(repository()))if path.is_relative_to(repository())else None
   need(relative not in policy['auditOnlyInputs'],'HISTORICAL_ENGINE_ALREADY_IMPORTED_IN_RUNTIME')
 ref=policy.get('offlineReceiptRef');need(type(ref)is dict and set(ref)=={'path','bytes','sha256'},'OFFLINE_RECEIPT_UNPROVED')
 need(ref['path']in graph['pins']and graph['pins'][ref['path']]==ref['sha256'],'RECEIPT_CANDIDATE_INPUT_PIN')
 original=read_original(repository(),ref['path'],maximum_logical=RECEIPT_MAX,maximum_physical=RECEIPT_MAX)
 need(len(original.raw)==ref['bytes']and original.sha256==ref['sha256'],'RECEIPT_PRESENT_ORIGINAL')
 value=decode_receipt(original.raw)
 producer=policy.get('offlineProducerRef');need(type(producer)is dict and set(producer)=={'path','sha256'}and value.get('producerSHA256')==producer['sha256']and value.get('producerRole')=='OFFLINE_ONLY_NO_ACTORS','OFFLINE_PRODUCER_POLICY_BINDING')
 need(value.get('decoderSHA256')==manifest['sourceSHA256']['aeris_runtime/receipt_codec.py'],'OFFLINE_DECODER_BOUND_TO_CURRENT_SOURCE')
 return {'format':'aeris-current-runtime-offline-audit-binding','version':1,'candidateSHA256':candidate,'sourcePinsSHA256':current['sourcePinsSHA256'],'receiptRef':ref,'historicalCompleteness':value['historicalCompleteness'],'scope':'AS_OF_AUDIT','currentSourceGatesVerified':True,'currentArchiveIntegrityClaim':False,'actorsAuthorized':False}

def workload_scenario_basis():
 from .release_plan_h13 import plan
 name=plan()['sourceScenario'];path=repository()/name
 need(path.is_file()and not any(p.is_symlink()for p in[path,*path.parents]),'DECLARED_SCENARIO_ORIGINAL')
 return {'path':name,'sha256':sha(path.read_bytes())}

def workload_basis():
 """Bind code, real scenario and operational graph; normalize ONLY self links."""
 boundary=boundary_contract();qualification=boundary['workloadQualificationRef'];proof_name=None if qualification.get('ref')is None else qualification['ref']['path']
 repo=repository();proof_suffix=None if proof_name is None else str((repo/proof_name).relative_to(PACKAGE_ROOT));graphs=('assets/product-input-closure.json','assets/pipeline-writer-pins.json');rows={}
 for path in sorted(PACKAGE_ROOT.rglob('*')):
  if not path.is_file()or'__pycache__'in path.parts:continue
  name=str(path.relative_to(PACKAGE_ROOT));global_name=str(path.relative_to(repo))
  if name in graphs or name=='assets/runtime-boundary.json'or global_name==proof_name:continue
  rows[global_name]=sha(path.read_bytes())
 projected_boundary=json.loads(canonical(boundary))
 row=projected_boundary['workloadQualificationRef'];row['status']='SELF_RESULT';row['sourceSHA256']='SELF_BASIS';row['scenarioSHA256']=workload_scenario_basis()['sha256']
 if row.get('ref')is not None:row['ref']['sha256']='SELF_RESULT';row['ref']['bytes']='SELF_RESULT_LENGTH'
 rows['BOUNDARY_POLICY_PROJECTION']=sha(canonical(projected_boundary))
 def graph_projection(value):
  if type(value)is dict:
   out={}
   for key,item in value.items():
    if key in('pins','sourceSHA256')and type(item)is dict:
     mapped={}
     for name,digest in item.items():
      suffix=name.removeprefix('aeris_runtime/')
      self_global={str((PACKAGE_ROOT/g).relative_to(repo))for g in(*graphs,'assets/runtime-boundary.json')}
      if name==proof_name or name in self_global or suffix==proof_suffix or suffix=='assets/runtime-boundary.json'or suffix in graphs:mapped[name]='SELF_DIGEST'
      else:mapped[name]=digest
     out[key]=mapped
    else:out[key]=graph_projection(item)
   return out
  if type(value)is list:return[graph_projection(x)for x in value]
  return value
 from .product_inputs import read_graph
 from .pipeline_contract import materialize_writer_contract
 graph=read_graph()
 writer=json.loads((PACKAGE_ROOT/graphs[1]).read_bytes())
 if writer.get('format')=='aeris-writer-contract-digest':
  writer=materialize_writer_contract()
 for name,value in zip(graphs,(graph,writer),strict=True):
  rows[name+':OPERATIONAL_STRUCTURE']=sha(canonical(graph_projection(value)))
 for name in graph['pins']:
  if name==proof_name or name.endswith('/aeris_runtime/assets/runtime-boundary.json')or any(name.endswith('/aeris_runtime/'+g)for g in graphs):continue
  path=repo/name;need(path.is_file()and not any(p.is_symlink()for p in[path,*path.parents]),'WORKLOAD_ACTIVE_INPUT_ORIGINAL')
  rows['ACTIVE_INPUT:'+name]=sha(path.read_bytes())
 from .integrated_release import config
 spec=repo/config()['profileSpec'];rows['DECLARED_PROFILE_SPEC']=sha(spec.read_bytes());rows['DECLARED_SCENARIO']=workload_scenario_basis()['sha256']
 return sha(canonical(rows))
