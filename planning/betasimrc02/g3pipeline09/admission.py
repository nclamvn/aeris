"""Read-only source preparation budget. Not a candidate/profile qualification.
The same startup model is enforced by Workbench bootstrap and Escrow boundaries.
"""
from pathlib import Path
import hashlib,json,os,shutil,sys,time
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
BASE='b9a8bc16477948e9b4f7480ffa092a42b57c6f8f07116c79c52ce5266a16cb56'
os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT)
sys.path[:0]=[str(HERE/'runtime/source'),str(ROOT)]
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def observe_resources():
 from aeris_runtime.inventory import Inventory
 from aeris_runtime.metadata_budget import OWNERS,CLOSURE,LEDGER,CAP
 from aeris_runtime.metadata_campaign import CONTROL
 from aeris_runtime.integrated_release import config,roles
 from planning.betasimrc02.g3boot08 import lifecycle as diagnostic,run_role as admin
 v=config();declared=roles();candidate=ROOT/'evidence/nativejournal17/candidates'/BASE
 previous={k:os.environ.get(k)for k in('AERIS_CANDIDATE_DIR','AERIS_CANDIDATE_SHA256')};os.environ.update(AERIS_CANDIDATE_DIR=str(candidate),AERIS_CANDIDATE_SHA256=BASE)
 try:
  spec=ROOT/'planning/betasimrc02/g3boot08/fresh-emulator-spec.json';avd=json.loads(spec.read_bytes())['AVD'];scope=ROOT/'evidence/betarc01/m3303';baseline=scope/'avd-baseline.json'
  started=time.monotonic_ns();current=Inventory(scope,ROOT/'planning/betarc01',Path(avd),baseline,artifact_root=ROOT/'evidence/nativejournal17/candidates')();elapsed=time.monotonic_ns()-started
 finally:
  for key,value in previous.items():
   if value is None:os.environ.pop(key,None)
   else:os.environ[key]=value
 future=sum(OWNERS.values())+CLOSURE+len(v['steps'])*LEDGER+CONTROL
 actual_diagnostic=diagnostic.physical(diagnostic.ENVELOPE_ROOT);remaining_diagnostic=diagnostic.LIMIT-actual_diagnostic
 projected=current['metadataBytes']+future+remaining_diagnostic
 short=__import__('aeris_runtime.policy',fromlist=['case_budget']).case_budget(maximum_seconds=180)
 long=__import__('aeris_runtime.policy',fromlist=['case_budget']).case_budget(maximum_seconds=760)
 lane=lambda b:sum(b['categories'][k]for k in('APRaw','clockJournalQuota','hostMainJournalQuota','transport'))
 short_count=sum(s['seconds']==180 for s in v['steps'])
 whole_disk=short['floorBytes']+short['reserveBytes']+(short['taskHardPeakBytes']-lane(short))+(6144+32-512)*2**20+(short_count+2)*lane(short)+lane(long)
 free=shutil.disk_usage(ROOT).free;order=list(declared)
 return {'scope':'CURRENT_RETAINED_BOOT08_STORAGE_PLUS_NEW_SOURCE_INSPECTION_NOT_A_NEW_PROFILE_OR_CANDIDATE_ADMISSION',
  'observationCase':'m3303','observationCandidate':BASE,'elapsedObservationNs':elapsed,'actualFreeBytes':free,'requiredWholeFreeBytes':whole_disk,'diskAdmitted':free>=whole_disk,
  'metadataCurrentBytes':current['metadataBytes'],'futureWholeSourceEnvelopesBytes':future,'remainingSharedDiagnosticReservationBytes':remaining_diagnostic,'metadataProjectedBytes':projected,'metadataCapBytes':CAP,'metadataAdmitted':projected<=CAP,'metadataDeficitBytes':max(0,projected-CAP),
  'artifactCurrentBytes':current['artifactBytes'],'artifactCapBytes':v['artifactCapBytes'],'artifactVersionReserveBytes':6*2**20,'artifactAdmitted':current['artifactBytes']+6*2**20<=v['artifactCapBytes'],
  'diagnosticPrefix':admin.prefix_budget(order,order[-1],allocated=actual_diagnostic,journal_bytes=0),
  'baselineRef':{'path':str(baseline.relative_to(ROOT)),'sha256':sha(baseline)},'selectedRuntimeSourceRoot':str(HERE/'runtime/source/aeris_runtime'),
  'allOldActualBytesPreserved':True,'oldFailedEscrowCreditGranted':False,'newSourceInputGrowthNotYetMeasuredAsCandidate':True,'retainedB9ObservationIsNotNewSourceQualification':True,'newNamespaceAllocated':False,'actorsStarted':False,'writesPerformed':False}
def assess(role_name='fresh-install'):
 from aeris_runtime import startup_budget
 from aeris_runtime.pipeline_contract import require_closed_contract
 from aeris_runtime.integrated_release import roles
 if Path(startup_budget.__file__).resolve()!=HERE/'runtime/source/aeris_runtime/startup_budget.py':raise ValueError('PIPELINE09_BUDGET_SOURCE_ORIGIN')
 contract=require_closed_contract()
 if role_name not in roles():raise ValueError('PIPELINE09_UNDECLARED_ROLE')
 budget=startup_budget.assess(role_name)
 resources=observe_resources()
 admitted=budget['admitted']is True and all(resources[k]is True for k in('diskAdmitted','metadataAdmitted','artifactAdmitted'))and resources['diagnosticPrefix']['admitted']is True
 return {'format':'aeris-pipeline09-source-preparation-admission','version':1,'role':role_name,'status':'SOURCE_MODEL_FEASIBLE_ALL_ACTOR_GATES_STILL_REQUIRED'if admitted else'PIPELINE_INFEASIBLE_NO_ACTORS',
  'admitted':admitted,'sourceContract':contract,'pipelineBudget':budget,'resources':resources,'noCandidateOrProfileCreated':True,'executionAuthorized':False,'flightAcceptance':False,'oldSourceCandidateENDUREChanged':False}
