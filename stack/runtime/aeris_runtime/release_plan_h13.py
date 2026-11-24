"""One finite source-owned progression. A role is never permission to launch."""
from pathlib import Path
import hashlib,json,re
from types import MappingProxyType
from .paths import PACKAGE_ROOT,repository
ASSET='aeris_runtime/assets/release-plan-h13.json'
ROLE_NAMES=('fresh-install','sdk-first','sdk-second','native-gate','unused-maintenance','used-maintenance','forensic','polygon','polygon-repair','corridor','corridor-repair','link-loss','ap-reboot','native-restart','native-restart-repair','integrated','integrated-repair','ap-observation','ap-observation-repair')
def need(v,n):
 if not v:raise ValueError('H13_PLAN_'+n)
def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':')).encode()+b'\n'
def validate(v):
 need(type(v)is dict and set(v)=={'format','version','roles','repairReserve','maximumAttemptsPerSlot','actualExecutionPermission','automaticRetries','automaticArchive','authorityRestorable','historicalMeasurement','sourceScenario'}and v['format']=='aeris-h13-qualified-release-role-plan'and type(v['version'])is int and v['version']==1,'SCHEMA')
 need(type(v['roles'])is dict and set(v['roles'])==set(ROLE_NAMES)and type(v['repairReserve'])is int and v['repairReserve']==2 and type(v['maximumAttemptsPerSlot'])is int and v['maximumAttemptsPerSlot']==1 and all(v[k]is False for k in('automaticRetries','automaticArchive','authorityRestorable'))and v['actualExecutionPermission']=='ROOT_EXPLICIT_HOST_QUALIFIED_CAPSULE_REQUIRED_NOT_GRANTED_BY_PLAN','FINITE_NO_AUTHORITY')
 slots=[]
 for name,r in v['roles'].items():
  need(type(r)is dict and set(r)=={'slot','run','kind','driver','seconds','remainingGenerations','newGenerations','archiveBoundary','repairOf'}and r['driver']in('sdk','native','maintenance','forensic','owner','observe')and r['kind']in('sdk','native','unused','used','forensic','polygon','corridor','link-loss','ap-reboot','native-restart','integrated','ap-observation'),'ROLE_SCHEMA')
  expected_kind='sdk'if name.startswith('sdk-')else'native'if name=='native-gate'else'unused'if name=='unused-maintenance'else'used'if name=='used-maintenance'else'forensic'if name in('forensic','fresh-install')else name.removesuffix('-repair')
  expected_driver='sdk'if expected_kind=='sdk'else'native'if expected_kind=='native'else'maintenance'if expected_kind in('unused','used')else'forensic'if expected_kind=='forensic'else'observe'if expected_kind=='ap-observation'else'owner';need(r['kind']==expected_kind and r['driver']==expected_driver,'ROLE_KIND_DRIVER')
  need(type(r['slot'])is str and re.fullmatch(r'(m[0-9]{4}|[gr][0-9]{3})',r['slot'])and type(r['run'])is str and re.fullmatch(r'beta-rc01-[a-z0-9-]{1,72}',r['run'])and type(r['seconds'])is int and r['seconds']==(760 if r['kind']=='integrated'else 180)and type(r['remainingGenerations'])is int and 0<=r['remainingGenerations']<=5,'ROLE_TYPES')
  expected=2 if r['kind']in('native','polygon','corridor','native-restart','integrated')else 1 if r['kind']in('link-loss','ap-reboot')else 0
  need(type(r['newGenerations'])is int and r['newGenerations']==expected and r['repairOf']in(None,*ROLE_NAMES),'GENERATION_COUNT')
  need(r['archiveBoundary']in('G1_ALL_PROVEN_UNUSED_BEFORE_G2','G2_CLOSED_BEFORE_FAULTS','NO_ARCHIVE_AFTER_POSSIBLY_UNRESOLVED_NATIVE_FAULT'),'ARCHIVE_GATE');slots.append(r['slot'])
 need(len(set(slots))==len(slots),'DUPLICATE_SLOT')
 h=v['historicalMeasurement'];need(type(h)is dict and set(h)=={'slot','candidateSHA256','report','run','bootUUID','qualification'}and h['slot']=='m1001'and h['candidateSHA256']=='8fbcd6d9d33d5891725f03a48416cc440e4e80c69bb0b25bc084be3a0facb8bf'and h['report']=='reports/coldboot-h12.json'and h['run']=='beta-rc01-health-measure01'and h['bootUUID']=='fe4c97a1-63fe-49bc-9fee-66d107c01374'and h['qualification']is False,'MEASUREMENT_NOT_QUALIFICATION')
 need(v['sourceScenario']=='planning/betarc01/active/scenario.py','SCENARIO');return v
_CACHE=None
def plan():
 global _CACHE
 if _CACHE is None:
  from .integrated_release import enabled,compatible_plan
  value=compatible_plan()if enabled()else validate(json.loads((PACKAGE_ROOT/'assets/release-plan-h13.json').read_bytes()))
  if enabled():need(json.loads(__loader__.asset('aeris_runtime/assets/release-plan-h13.json'))==value,'INTEGRATED_NODE_PYTHON_ROLE_PROJECTION_DRIFT')
  value['roles']=MappingProxyType({n:MappingProxyType(r)for n,r in value['roles'].items()});value['historicalMeasurement']=MappingProxyType(value.get('historicalMeasurement',{}));_CACHE=MappingProxyType(value)
 return _CACHE
def role(name):
 p=plan();need(name in p['roles'],'UNKNOWN_ROLE');return dict(p['roles'][name])
def role_for_slot(slot):
 found=[(n,r)for n,r in plan()['roles'].items()if r['slot']==slot];need(len(found)==1,'FOREIGN_SLOT');return found[0][0],dict(found[0][1])
def slot(name):return role(name)['slot']
def case_root(name):return repository()/'evidence/betarc01'/slot(name)
def sdk_slots():return(slot('sdk-first'),slot('sdk-second'))
def kinds():return{r['slot']:r['kind']for r in plan()['roles'].values()if r['driver']in('native','owner')}
def durations():return{r['slot']:r['seconds']for r in plan()['roles'].values()}
def is_role(slot_name,name):return name in plan()['roles']and slot_name==slot(name)
def require_runtime_package(manifest):
 """Engineering code/mock packages cannot acquire actor execution permission."""
 need(manifest.get('label')!='betasim-rc02-code-mock-hold','CODE_MOCK_PACKAGE_NOT_RUNTIME_QUALIFIED_NO_ACTORS')
FUNDED_EXECUTION_ROLES=('fresh-install', 'sdk-first', 'sdk-second', 'native-gate', 'unused-maintenance', 'polygon', 'corridor', 'polygon-1', 'archive-auto-first', 'polygon-2', 'polygon-3', 'corridor-1', 'archive-auto-second', 'corridor-2', 'corridor-3', 'archive-auto-third', 'link-loss', 'ap-reboot', 'ap-observation', 'native-restart', 'integrated')
class UnfundedExecutionRole(ValueError):pass
def require_funded_execution_role(name):
 from .polygon_admission import ROLES
 if type(name)is not str or name not in ROLES:raise UnfundedExecutionRole('EXECUTION_ROLE_OUTSIDE_FUNDED_COLD_CHAIN_SCOPE')
 return name

def require_execution(name,candidate,path,digest):
 from .polygon_admission import require_execution_scope
 require_execution_scope(name,candidate)
 from .selected_history import require_consumed
 require_consumed(name,candidate)
 return read_execution_intent(name,candidate,path,digest)

def read_execution_intent(name,candidate,path,digest):
 """Validate the selected original intent. A successful read grants no writer."""
 from .polygon_admission import current,control_context
 from .control_publications import authority_obligations
 selected=current()
 need(candidate==selected.candidate,'EXECUTION_CANDIDATE_JOIN')
 require_funded_execution_role(name)
 originals={row.kind:repository()/row.path for row in authority_obligations(control_context(name)) if row.role==name}
 need(path and Path(path).absolute()==originals['authorization'],'EXACT_SELECTED_AUTHORIZATION_PATH')
 # The current permit is issued only by the selected package supervisor.
 r=role(name);repo=repository();p=Path(path or'').absolute();need(path and digest and p.is_relative_to(repo/'evidence/betarc01')and p.is_file()and p.stat().st_size<=8192 and not any(q.is_symlink()for q in[p,*p.parents]),'ACTUAL_EXECUTION_NOT_AUTHORIZED_CODE_MOCK_ONLY')
 raw=p.read_bytes();need(hashlib.sha256(raw).hexdigest()==digest,'ROOT_EXECUTION_SHA');v=json.loads(raw)
 from .control_publications import validate_authorization
 validate_authorization(v,candidate=candidate,role=name,slot=r['slot'],role_plan_sha=selected.role_asset_sha)
 ref=v['hostQualificationRef'];need(type(ref)is dict and set(ref)=={'path','bytes','sha256'},'HOST_QUALIFICATION_ORIGINAL_REF')
 from .rc01 import ref_file
 original,_=ref_file(ref)
 need(original==originals['host'],'EXACT_SELECTED_HOST_PATH')
 need(not case_root(name).exists(),'ONE_FRESH_ATTEMPT_NO_RETRY');return v
