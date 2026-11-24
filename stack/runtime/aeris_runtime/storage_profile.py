"""Source-selected normal simulation obligations and finite evidence members.

These are enforced workload limits, not measured compression predictions. The
outer owner/counter/timing guards remain independently applicable.
"""
import hashlib,json
from pathlib import Path
from .member_pack import PROFILE,MEMBERS

KIB=1024
GUARDIAN_NORMAL_KIB={'fresh-install': 64, 'sdk-first': 64, 'sdk-second': 64, 'native-gate': 128, 'unused-maintenance': 48, 'polygon': 120, 'corridor': 120, 'archive-auto-first': 48, 'link-loss': 96, 'ap-reboot': 96, 'ap-observation': 48, 'archive-auto-second': 48, 'native-restart': 96, 'archive-auto-third': 48, 'integrated': 384}
PHASES_KIB={
 'preparation':{'normalClose':136,'cleanup':64,'query':32},
 'primed-admission':{'normalClose':136,'cleanup':64,'power':16,'recordStaging':12},
 'launch-query':{'normalClose':136,'cleanup':64,'power':16,'query':20},
 'launch-record':{'normalClose':136,'cleanup':64,'power':16,'recordStaging':8},
 'live':{'normalClose':136,'cleanup':64,'power':16,'query':20},
 'final-records-after-producers-closed':{'normalClose':136,'cleanup':64}}
MEMBER_LOGICAL_CAP={name:(2*2**20-16384 if name=='health-audit.bin'else
 500*KIB if name=='console.txt'else 128*KIB if name in('phase-timing.json','closure.json')else
 64*KIB if name=='query-output.raw'else 8*KIB)for name in MEMBERS}
MEMBER_LOGICAL_CAP['adb-server-setup.json']=2048
MEMBER_LOGICAL_CAP['launch.json']=4096
AUDIT_PERMITS=64;AUDIT_WINDOW=96*KIB;CONSOLE_WINDOW=0;CONSOLE_METADATA_WINDOW=8*KIB
MAX_BATCH_ROWS=8;COALESCE_NS=250_000_000

def _need(ok,code):
 if not ok:raise ValueError('STORAGE_PROFILE_'+code)
def profile_contract():
 _need(len(GUARDIAN_NORMAL_KIB)==15 and sum(GUARDIAN_NORMAL_KIB.values())==1472,'ROLE_TABLE')
 peak=max(sum(v.values())for v in PHASES_KIB.values())*KIB
 _need(peak==236*KIB and sum(GUARDIAN_NORMAL_KIB.values())*KIB+peak<=3*2**20,'GUARDIAN_CAPACITY')
 return {'format':'aeris-enforced-normal-storage-profile','version':1,'id':PROFILE,
  'guardianRoleAllocatedBytes':{k:v*KIB for k,v in GUARDIAN_NORMAL_KIB.items()},
  'guardianPhaseReservedBytes':{k:{a:b*KIB for a,b in v.items()}for k,v in PHASES_KIB.items()},
  'guardianActivePeakBytes':peak,'fundingPurposeByMember':{'console.txt':'guardian','health-audit.bin':'monitor','closure.json':'lifecycle','phase-timing.json':'lifecycle'},'otherOwnerSourceHoldsBytes':{'child_output':CONSOLE_WINDOW,'monitor':AUDIT_WINDOW,'lifecycle':132*KIB},'memberLogicalBytes':dict(MEMBER_LOGICAL_CAP),
  'auditAcquisitionPermits':AUDIT_PERMITS,'auditWindowBytes':AUDIT_WINDOW,
  'originalOuterAuditRows':512,'originalLogicalAuditBytes':2*2**20,
  'maxBatchRows':MAX_BATCH_ROWS,'coalesceMaximumNs':COALESCE_NS,
  'encodedBudgetImpliesMissionAcceptance':False,'rawFallbackNotCompressionCredit':True,
  'sourceSHA256':hashlib.sha256(__loader__.get_data(__file__)).hexdigest()}
def selected_profile(root,*,mock_budget=None):
 from .integrated_release import config,roles
 from .paths import repository
 root=Path(root).absolute();v=config()
 _need(v.get('storageProfile')==PROFILE,'EXPLICIT_SELECTED_SOURCE_REQUIRED')
 expected_parent=repository()/'evidence/betarc01'
 if mock_budget is not None:
  from .metadata_budget import MetadataBudget
  _need(type(mock_budget)is MetadataBudget and mock_budget.mock is True and mock_budget.evidence==root,'EXPLICIT_MOCK_METADATA_ROOT_MAPPING')
  expected_parent=mock_budget.evidence.parent
 _need(root.parent==expected_parent and root.resolve()==root and not any(p.is_symlink()for p in(root,*root.parents)),'EXACT_CASE_ROOT')
 from .polygon_admission import ROLES
 found=[name for name,row in roles(v).items()if row['slot']==root.name and name in ROLES]
 _need(len(found)==1 and found[0]in GUARDIAN_NORMAL_KIB,'EXACT_ROLE')
 return {**profile_contract(),'role':found[0],'case':root.name,'normalAllocatedBytes':GUARDIAN_NORMAL_KIB[found[0]]*KIB}
def guardian_obligation(role_name):
 from .integrated_release import roles
 order=list(roles());_need(tuple(order)==('fresh-install','sdk-first','sdk-second','native-gate','unused-maintenance','polygon') and set(order)<=set(GUARDIAN_NORMAL_KIB),'EXACT_SHORT_ROLE_MEMBERSHIP')
 _need(role_name in order,'ROLE')
 from .polygon_admission import ROLES, require_role
 require_role(role_name)
 remaining=list(ROLES[ROLES.index(role_name):]);contract=profile_contract()
 normal=sum(GUARDIAN_NORMAL_KIB[k]*KIB for k in remaining)+len(remaining)*CONSOLE_METADATA_WINDOW
 return {'profile':PROFILE,'role':role_name,'remainingRoles':remaining,
  'normalRemainingAllocatedBytes':normal,'activePeakBytes':contract['guardianActivePeakBytes'],
  'requiredGuardianBytes':normal+contract['guardianActivePeakBytes'],
  'recordStagingPhaseBound':True,'normalEncodedAcceptanceUnproven':True}
def check_member_shape(name,raw):
 _need(name in MEMBER_LOGICAL_CAP and type(raw)is bytes,'MEMBER_SOURCE_TYPE')
 _need(len(raw)<=min(MEMBER_LOGICAL_CAP[name],128*KIB),'MEMBER_RECORD_BOUND')
 if name not in('health-audit.bin','console.txt','query-output.raw','queries.jsonl'):
  try:value=json.loads(raw)
  except (UnicodeError,json.JSONDecodeError)as error:raise ValueError('STORAGE_PROFILE_MEMBER_JSON')from error
  _need(type(value)is dict,'MEMBER_JSON_OBJECT')
 return raw

def encode_member_value(name,value):
 """Freeze a finite source shape and count before making the logical record."""
 _need(name in MEMBERS and name not in('health-audit.bin','console.txt','query-output.raw','queries.jsonl'),'JSON_MEMBER')
 count=0
 def copy(v,depth=0):
  nonlocal count
  count+=1;_need(count<=12000 and depth<=16,'JSON_NODE_DEPTH_BOUND')
  if v is None or type(v)is bool:return v
  if type(v)is int:_need(-2**64<v<2**64,'JSON_INTEGER_BOUND');return v
  if type(v)is float:
   import math
   _need(math.isfinite(v),'JSON_FINITE');return v
  if type(v)is str:_need(len(v)<=4096,'JSON_STRING_BOUND');return v
  if type(v)is list or type(v)is tuple:
   _need(len(v)<=192,'JSON_LIST_BOUND');return[copy(x,depth+1)for x in v]
  _need(type(v)is dict and len(v)<=128,'JSON_MAPPING_BOUND')
  _need(all(type(k)is str and len(k)<=128 for k in v),'JSON_KEY_BOUND')
  return{k:copy(x,depth+1)for k,x in v.items()}
 frozen=copy(value);_need(type(frozen)is dict,'JSON_TOP_OBJECT')
 cap=MEMBER_LOGICAL_CAP[name]
 encoder=json.JSONEncoder(sort_keys=True,separators=(',',':'),allow_nan=False)
 length=1
 for part in encoder.iterencode(frozen):
  length+=len(part.encode());_need(length<=cap,'JSON_BEFORE_PRODUCTION_BOUND')
 return encoder.encode(frozen).encode()+b'\n'
