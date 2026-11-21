"""One read-only whole-objective audit; no writer, actor or permit API.

The fresh-only source profile is not a proof for the user's six/seven-role
objective. Necessary lower bounds are explicitly not sufficient upper bounds.
"""
from pathlib import Path
import argparse,ast,hashlib,importlib,json,os,sys,time
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
CAP=101*2**20
DIAGNOSTIC_CAP=1164*1024
ARTIFACT_CAP=40*2**20
RESERVE=6*2**20
BLOCK=4096
PREFIX=('fresh-install','sdk-first','sdk-second','native-gate','unused-maintenance','polygon','corridor')
SOURCE_IDS=('install','cold-first','cold-second','native-journey','archive-native','short-polygon','short-corridor')
PLAN=(
 'Unify the actual per-role publication/failure model for this complete six/seven-role objective; preserve each role raw128KiB and all earlier normal output.',
 'Fund baseline publications before their writes by an explicit catalogue or real owner debit; prove retained files plus one active hold and physical upper bounds.',
 'Qualify one source-bound multi-role container/reader across every normal prefix, one failure and independent cleanup, within the authorized existing domains.',
 'Freeze one complete capable APK-host-profile candidate, then follow fresh, cold pair, native G1, explicit archive and requested short route without replacing its fresh anchor.'
)

def need(ok,code):
 if not ok:raise ValueError('CAMPAIGN22_AUDIT_'+code)
def canonical(value):return(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
def uint(value,code):need(type(value)is int and value>=0,code);return value

def _goal(goal):
 need(type(goal)is str and goal in('polygon','corridor'),'GOAL_MUST_BE_DECLARED_POLYGON_OR_CORRIDOR')
 return PREFIX[:6 if goal=='polygon'else 7]

def _source_raw_contract(lifecycle,administrative,typed):
 """Report actual selected source comparisons, not a caller-supplied proof."""
 def functions(module):
  raw=Path(module.__file__).read_bytes();tree=ast.parse(raw)
  return raw,{n.name:n for n in tree.body if isinstance(n,ast.FunctionDef)}
 lr,lf=functions(lifecycle);ar,af=functions(administrative);tr,tf=functions(typed)
 def expressions(node):return{ast.unparse(n)for n in ast.walk(node)}
 live=expressions(lf['_write_exact']);capture=expressions(af['append_raw']);typed_source=ast.unparse(tf['validate_record'])
 return {'perRoleRawHardBytes':131072,'rawFileCounterScope':'COHORT_CUMULATIVE_WITH_FRESH_ONLY_SOURCE',
  'actualGlobalRaw128KiBComparison':'final_size + other <= 131072'in live,
  'actualPerRoleOffset128KiBComparison':'total + len(raw) <= 131072'in capture,
  'actualTypedFreshRoleOnly':"value['role'] == 'fresh-install'"in typed_source,
  'actualTypedFreshZeroRawStart':"FRESH_ZERO_START"in typed_source,
  'sourceSHA256':{str(Path(m.__file__).relative_to(ROOT)):hashlib.sha256(r).hexdigest()for m,r in((lifecycle,lr),(administrative,ar),(typed,tr))},
  'multiRoleRawScopeProved':False,'normalPrefixUpperBoundBytes':None,'wholePhysicalSafeUpperBytes':None}

def _baseline_contract(runtime_module):
 raw=Path(runtime_module.__file__).read_bytes();tree=ast.parse(raw)
 cls=next(n for n in tree.body if isinstance(n,ast.ClassDef)and n.name=='WorkbenchRuntime')
 method=next(n for n in cls.body if isinstance(n,ast.FunctionDef)and n.name=='bootstrap')
 captures=[n for n in ast.walk(method)if isinstance(n,ast.Call)and isinstance(n.func,ast.Name)and n.func.id=='capture_avd_baseline']
 admits=[n for n in ast.walk(method)if isinstance(n,ast.Call)and isinstance(n.func,ast.Attribute)and n.func.attr=='admit']
 outside=(len(captures)==1 and bool(admits)and not any(k.arg=='budget'for k in captures[0].keywords)and captures[0].lineno<min(n.lineno for n in admits))
 return {'preBudgetWithoutOwnerDebit':outside,'prewriteOwnerDebitProved':False,
  'sourceSHA256':hashlib.sha256(raw).hexdigest(),'baselineLogicalHardBytes':131072,'physicalSafeUpperBytes':None}

def _evaluate(goal,roles,step_ids,funded,package_funded,profile,facts,raw,permission):
 """Pure DATA arithmetic for focused tests; never consumed as an actor permit."""
 required=_goal(goal);n=len(required)
 need(type(roles)in(tuple,list)and tuple(roles[:n])==required and len(roles)==21,'EXACT_FULL_ROLE_ORDER')
 need(type(step_ids)in(tuple,list)and tuple(step_ids[:n])==SOURCE_IDS[:n],'EXACT_SOURCE_STEP_PREFIX')
 need(type(funded)in(tuple,list)and type(package_funded)in(tuple,list)and all(type(x)is str for x in(*funded,*package_funded)),'SOURCE_FUNDED_ROLES')
 need(type(facts)is dict and not any(k in facts for k in('wholeAdmitted','admitted','freshCapacity','authorizationRestored')),'NO_REUSED_ADMISSION_PROOF')
 for k in('metadataCurrent','metadataFuture','metadataCap','diagnosticActual','diagnosticCap','artifactCurrent','artifactReserve','artifactCap','diskFree','diskRequired','baselineCatalogueCount'):uint(facts[k],k)
 need(facts['metadataCap']==CAP and facts['diagnosticCap']==DIAGNOSTIC_CAP and facts['artifactCap']==ARTIFACT_CAP and facts['artifactReserve']==RESERVE,'UNCHANGED_EXACT_CAPS')
 need(type(facts['metadataModelAdmitted'])is bool and type(facts['diagnosticStable'])is bool and type(facts['sourceOnly'])is bool,'TYPED_COLD_STATUS')
 need(facts['diagnosticActual']<=DIAGNOSTIC_CAP and 0<=facts['baselineCatalogueCount']<=n,'TYPED_ACTUAL_AND_CATALOGUE')
 need(type(profile)is dict and profile['rawCaptureHardBytes']==131072 and profile['originalFinalLogicalHardBytes']==8192 and profile['futurePhysicalBytes']==140*1024,'ORIGINAL_FRESH_PROFILE')
 need(type(permission)is dict and permission['oldBytes']==1152*1024 and permission['additionalBytes']==12288 and permission['newBytes']==DIAGNOSTIC_CAP,'EXACT_SCOPED_GRANT')
 ref=permission.get('authorizationRef');need(type(ref)is dict and ref.get('path')=='delivery/TIP-RUNTIME-CAMPAIGN22.md'and type(ref.get('sha256'))is str and len(ref['sha256'])==64 and all(c in'0123456789abcdef'for c in ref['sha256'])and ref['sha256']!='7f14da2e66e0d81c707f11c57f96a62af0d5ce2c11ef2d297a00c9fe9969098a','NEW_GRANT_NOT_HISTORICAL_RECEIPT_REUSE')
 allowed=set(funded)&set(package_funded);missing=[r for r in required if r not in allowed]
 available=DIAGNOSTIC_CAP-facts['diagnosticActual'];fresh_peak=profile['futurePhysicalBytes']
 fresh_capacity=facts['diagnosticStable']and available>=fresh_peak
 # A valid successful typed Root stdout is at least {"status":"x"}:14 bytes.
 # For any prior S in[14,4096], choose next failed stdout=4097-S and
 # stderr=126975+S. That role retains its full128KiB allowance. The two raw
 # files then occupy8KiB+128KiB, before nonempty control4KiB/final4KiB.
 raw_lower=136*1024;whole_lower=raw_lower+2*BLOCK
 baseline_missing=n-facts['baselineCatalogueCount'];baseline_lower=baseline_missing*BLOCK+(8192 if baseline_missing else 0)
 remaining=available
 metadata_base=facts['metadataCurrent']+facts['metadataFuture']+remaining
 metadata_lower=metadata_base+baseline_lower
 blockers=[]
 if missing:blockers.append('REQUESTED_ROLES_NOT_FUNDED_BY_ACTUAL_SOURCE')
 if tuple(funded)!=tuple(package_funded):blockers.append('SOURCE_SCOPE_AND_SHARED_AUTHORITY_SCOPE_DISAGREE')
 if not raw.get('multiRoleRawScopeProved'):blockers.append('PER_ROLE_RAW_AND_NORMAL_PREFIX_MODEL_UNPROVED')
 if not raw.get('actualGlobalRaw128KiBComparison')or not raw.get('actualPerRoleOffset128KiBComparison'):blockers.append('ACTUAL_RAW_GUARD_SOURCE_NOT_RECOGNIZED')
 if available<whole_lower:blockers.append('DIAGNOSTIC_NECESSARY_PREFIX_LOWER_BOUND_EXCEEDS_AVAILABLE')
 if baseline_missing:blockers.append('RETAINED_BASELINES_MISSING_FROM_ACTUAL_COLD_CATALOGUE')
 if metadata_lower>CAP:blockers.append('METADATA_BASELINE_NECESSARY_LOWER_BOUND_EXCEEDS_CAP')
 if not facts['metadataModelAdmitted']or metadata_base>CAP:blockers.append('CURRENT_METADATA_MODEL_REFUSED')
 if not facts['diagnosticStable']:blockers.append('DIAGNOSTIC_ALLOCATION_CHANGED_DURING_COLD_CUT')
 if facts['artifactCurrent']+RESERVE>ARTIFACT_CAP:blockers.append('ARTIFACT_PLUS_ORIGINAL_RESERVE_REFUSED')
 if facts['diskFree']<facts['diskRequired']:blockers.append('ORIGINAL_WHOLE_DISK_BUDGET_REFUSED')
 # Current source offers no measured safe upper for multi-role capture or for
 # future AVD file-count/physical allocation. Unknown is not a zero obligation.
 if raw.get('wholePhysicalSafeUpperBytes')is None:blockers.append('WHOLE_DIAGNOSTIC_SAFE_UPPER_BOUND_UNKNOWN')
 if baseline_missing or not facts.get('baselinePrewriteDebitProved',False):blockers.append('WHOLE_BASELINE_PHYSICAL_UPPER_AND_PREWRITE_DEBIT_UNPROVED')
 return {'format':'aeris-campaign22-whole-objective-audit','version':1,'goal':goal,'requiredRoles':list(required),'requiredRoleCount':n,
  'actualFundedRoles':list(funded),'actualSharedExecutionRoles':list(package_funded),'missingRoles':missing,
  'freshCapacity':fresh_capacity,'freshCapacityScope':'DIAGNOSTIC_FRESH1_PROFILE_ONLY_NOT_WHOLE_PATH_OR_ACTOR_PERMISSION',
  'wholeAdmitted':not blockers,'blockers':blockers,'permission':permission,
  'diagnostic':{'actualBytes':facts['diagnosticActual'],'capBytes':DIAGNOSTIC_CAP,'availableBytes':available,'freshMaximumBytes':fresh_peak,
   'prefixNecessaryLowerBytes':whole_lower,'prefixNecessaryDeficitBytes':max(0,whole_lower-available),'safeWholeUpperBytes':None,'counterexample':{'scope':'HYPOTHETICAL_REQUIRED_PER_ROLE_COVERAGE_NOT_ACCEPTED_BY_CURRENT_GLOBAL_COHORT','priorSuccessfulStdoutBytes':14,'newFailureStdoutBytes':4083,'newFailureStderrBytes':126989,'newFailureLogicalBytes':131072,'retainedStdoutPhysicalBytes':8192,'retainedStderrPhysicalBytes':131072,'nonemptyControlMinimumBytes':4096,'independentTerminalMinimumBytes':4096},'sourceContract':raw},
  'metadata':{'currentBytes':facts['metadataCurrent'],'alreadyFundedFutureBytes':facts['metadataFuture'],'sharedDiagnosticRemainingBytes':remaining,'currentProjectionBytes':metadata_base,'capBytes':CAP,'headBeforeMissingBaselineAndNewInputsBytes':CAP-metadata_base,
   'cataloguedBaselineCount':facts['baselineCatalogueCount'],'missingBaselineCount':baseline_missing,'retainedBaselineMinimumBytes':baseline_missing*BLOCK,'oneActiveBootstrapHoldBytes':8192 if baseline_missing else 0,'baselineNecessaryLowerBytes':baseline_lower,'projectionWithNecessaryBaselineLowerBytes':metadata_lower,'necessaryDeficitBytes':max(0,metadata_lower-CAP),
   'logicalPerBaselineHardBytes':131072,'safePhysicalUpperBytes':None,'ownerDebit':'NONE_BEFORE_BUDGET_ADMIT','nextOnlyPreviewMinimumBytes':12288,'transientHoldMultipliedByRoles':False},
  'artifact':{'actualBytes':facts['artifactCurrent'],'reserveBytes':RESERVE,'capBytes':ARTIFACT_CAP},'disk':{'freeBytes':facts['diskFree'],'requiredBytes':facts['diskRequired']},
  'sourceOnly':facts['sourceOnly'],'sourceIdentity':facts.get('sourceIdentity'),'inventoryCutSHA256':facts.get('inventoryCutSHA256'),'baselineSourceContract':facts.get('baselineSourceContract'),
  'nativeAndRuntimeAuthority':'ORIGINAL_GATES_STILL_REQUIRED_NO_OLD_CANDIDATE_OR_GENESIS_REUSE','milestonePrerequisites':list(PLAN),'additionalCapProposalBytes':None,
  'actorsStarted':False,'candidateCreated':False,'profileCreated':False,'authorityGranted':False,'evidenceDeletedOrRefunded':False}

def _collect(goal):
 from . import funding_scope as S,lifecycle as L,administrative as A,typed_diagnostic as T
 from aeris_runtime.integrated_release import config,roles
 from aeris_runtime.paths import repository
 from aeris_runtime.inventory import Inventory,avd_allocations
 from aeris_runtime.metadata_campaign import read_cut
 from aeris_runtime.release_plan_h13 import FUNDED_EXECUTION_ROLES
 from aeris_runtime.pipeline_contract import require_closed_contract
 from aeris_runtime.product_inputs import validate
 from aeris_runtime.candidate import allocated_artifact_union
 from aeris_runtime.policy import case_budget
 from aeris_runtime import product_runtime as runtime_module
 import shutil
 need(repository()==ROOT,'EXACT_REPOSITORY');require_closed_contract();validate()
 permission=S.permission_provenance();ref=permission['authorizationRef'];auth=ROOT/ref['path']
 need(hashlib.sha256(auth.read_bytes()).hexdigest()==ref['sha256'],'CURRENT_GRANT_SOURCE_REFERENCE')
 need(permission['historical1152AuthorizationRef']['sha256']=='7f14da2e66e0d81c707f11c57f96a62af0d5ce2c11ef2d297a00c9fe9969098a','HISTORICAL_PERMISSION_NOT_RELABELED')
 v=config();declared=roles(v);actual_before=L.physical(L.ENVELOPE_ROOT)
 # Existing baseline AVD is read-only OS observation for the Inventory cut.
 # It does not create/qualify the newly selected profile or its native state.
 old=json.loads((ROOT/'planning/betaandroid01/runtime/fresh-emulator-spec.json').read_bytes());avd=Path(old['AVD']);rows=avd_allocations(avd)
 baseline={'format':'aeris-runtime-avd-baseline','version':1,'path':str(avd.resolve()),'observedHostNs':time.monotonic_ns(),'allocatedBytes':sum(x['allocatedBytes']for x in rows.values()),'fileAllocations':rows,'growthPolicy':'SUM_POSITIVE_PER_PATH_DEVICE_INODE_NO_CONTRACTION_OFFSET'}
 before={k:os.environ.get(k)for k in('AERIS_CANDIDATE_SHA256','AERIS_CANDIDATE_DIR')}
 try:
  if all(x is None for x in before.values()):
   zero='0'*64;sentinel=ROOT/'evidence/nativejournal17/candidates'/zero;need(not sentinel.exists()and not sentinel.is_symlink(),'SOURCE_ONLY_SENTINEL_ABSENT')
   os.environ.update(AERIS_CANDIDATE_SHA256=zero,AERIS_CANDIDATE_DIR=str(sentinel))
  else:need(all(x is not None for x in before.values()),'PAIRED_ORIGINAL_CANDIDATE_CONTEXT')
  inventory=Inventory(ROOT/'evidence/betarc01'/declared['fresh-install']['slot'],ROOT/'planning/betarc01',avd,baseline,artifact_root=ROOT/'evidence/nativejournal17/candidates',preview=True)
  cold=read_cut(inventory,'fresh-install')
 finally:
  for key,value in before.items():
   if value is None:os.environ.pop(key,None)
   else:os.environ[key]=value
 actual_after=L.physical(L.ENVELOPE_ROOT);need(L.LIMIT==DIAGNOSTIC_CAP and S.DIAGNOSTIC_CAP==DIAGNOSTIC_CAP,'ONLY_AUTHORIZED_NEW_ACTIVE_DIAGNOSTIC_CAP')
 # Use the existing Root's exact disk formula, without a second cold scan.
 short=case_budget(maximum_seconds=180);long=case_budget(maximum_seconds=760);keys=('APRaw','clockJournalQuota','hostMainJournalQuota','transport');lane=lambda x:sum(x['categories'][k]for k in keys)
 count=sum(s['seconds']==180 for s in v['steps']);shared=short['taskHardPeakBytes']-lane(short)
 required=short['floorBytes']+short['reserveBytes']+shared+(6144+32-512)*2**20+(count+2)*lane(short)+lane(long)
 baseline_paths={f"evidence/betarc01/{declared[name]['slot']}/avd-baseline.json"for name in _goal(goal)}
 observed=sum(o.path in baseline_paths for o in cold['catalogue'].obligations)
 baseline_contract=_baseline_contract(runtime_module)
 facts={'metadataCurrent':cold['currentBytes'],'metadataFuture':cold['futureBytes'],'metadataCap':CAP,'metadataModelAdmitted':cold['admitted'],
  'diagnosticActual':actual_after,'diagnosticCap':L.LIMIT,'diagnosticStable':actual_before==actual_after,'artifactCurrent':allocated_artifact_union(ROOT/'evidence/nativejournal17/candidates'),
  'artifactReserve':RESERVE,'artifactCap':v['artifactCapBytes'],'diskFree':shutil.disk_usage(ROOT).free,'diskRequired':required,'baselineCatalogueCount':observed,
  'sourceOnly':cold['sourceOnly'],'sourceIdentity':cold['sourceIdentity'],'inventoryCutSHA256':cold['filesystemCut'].identity,
  'baselinePrewriteDebitProved':baseline_contract['prewriteOwnerDebitProved'],'baselineSourceContract':baseline_contract}
 return tuple(declared),tuple(s['id']for s in v['steps']),S.funded_roles(),FUNDED_EXECUTION_ROLES,S.scope_profile(),facts,_source_raw_contract(L,A,T),permission

def assess(goal='polygon'):
 _goal(goal)
 return _evaluate(goal,*_collect(goal))

class WholeCampaignRefused(ValueError):
 def __init__(self,report):
  self.report=report
  super().__init__('WHOLE_CAMPAIGN_NOT_ADMITTED:'+','.join(report['blockers']))

def require_whole(goal='polygon'):
 report=assess(goal)
 if not report['wholeAdmitted']:raise WholeCampaignRefused(report)
 return report

def main():
 p=argparse.ArgumentParser(allow_abbrev=False);p.add_argument('--goal',choices=('polygon','corridor'),default='polygon');args=p.parse_args()
 sys.path[:0]=[str(HERE/'runtime/source'),str(ROOT)];os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT)
 report=assess(args.goal);print(json.dumps(report,sort_keys=True));return 0 if report['wholeAdmitted']else 2

if __name__=='__main__':
 if not __package__:sys.path.insert(0,str(ROOT));__package__='planning.betasimrc02.runtime-campaign22'
 raise SystemExit(main())
