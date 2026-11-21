"""Readonly full-release forecast scoped to the requested unused role; no actors."""
from pathlib import Path
import hashlib,json,os,shutil,sys,time
ROOT=Path(__file__).resolve().parents[3]
os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT)
sys.path[:0]=[str(ROOT/'planning/betasimrc02/g3merge/runtime/source'),str(ROOT)]
from aeris_runtime.integrated_release import config,roles,ASSET
from aeris_runtime.metadata_budget import OWNERS,CLOSURE,LEDGER,CAP
from aeris_runtime.metadata_campaign import CONTROL
from aeris_runtime.candidate import allocated_artifact_union

def _whole_release(role_name='fresh-install'):
 from aeris_runtime.policy import case_budget
 v=config();declared=roles(v)
 if type(role_name)is not str or role_name not in declared:raise ValueError('MERGE_ADMISSION_DECLARED_ROLE')
 row=declared[role_name];slot=row['slot']
 short=case_budget(maximum_seconds=180);long=case_budget(maximum_seconds=760)
 keys=('APRaw','clockJournalQuota','hostMainJournalQuota','transport');lane=lambda b:sum(b['categories'][k]for k in keys)
 n=sum(s['seconds']==180 for s in v['steps']);shared=short['taskHardPeakBytes']-lane(short)
 fresh=(6144+32-512)*2**20
 required=short['floorBytes']+short['reserveBytes']+shared+fresh+(n+2)*lane(short)+lane(long)
 free=shutil.disk_usage(ROOT).free;artifacts=allocated_artifact_union(ROOT/'evidence/nativejournal17/candidates')
 future=sum(OWNERS.values())+CLOSURE+len(v['steps'])*LEDGER+CONTROL
 metadata_current=None;metadata_error=None
 try:
  from aeris_runtime.inventory import Inventory,avd_allocations
  old=json.loads((ROOT/'planning/betaandroid01/runtime/fresh-emulator-spec.json').read_bytes());avd=Path(old['AVD'])
  rows=avd_allocations(avd);baseline={'format':'aeris-runtime-avd-baseline','version':1,'path':str(avd.resolve()),'observedHostNs':time.monotonic_ns(),'allocatedBytes':sum(x['allocatedBytes']for x in rows.values()),'fileAllocations':rows,'growthPolicy':'SUM_POSITIVE_PER_PATH_DEVICE_INODE_NO_CONTRACTION_OFFSET'}
  before=os.environ.get('AERIS_CANDIDATE_DIR');os.environ['AERIS_CANDIDATE_DIR']=before or str(ROOT/'evidence/nativejournal17/candidates'/('0'*64))
  try:metadata_current=Inventory(ROOT/'evidence/betarc01'/slot,ROOT/'planning/betarc01',avd,baseline,artifact_root=ROOT/'evidence/nativejournal17/candidates',preview=True)()['metadataBytes']
  finally:
   if before is None:os.environ.pop('AERIS_CANDIDATE_DIR',None)
 except Exception as error:metadata_error=type(error).__name__+':'+str(error)
 return dict(format='aeris-g3-whole-release-readonly-admission',role=role_name,previewSlot=slot,
  sourceManifestSHA256=hashlib.sha256(ASSET.read_bytes()).hexdigest(),plannedSteps=len(v['steps']),shortOperations=n,diagnosticShortReserves=2,longOperations=1,
  futureSharedMetadataBytes=future,currentHostMetadataBytes=metadata_current,
  metadataSourceInventoryAdmitted=metadata_current is not None and metadata_current+future<=CAP,
  metadataInventoryFailure=metadata_error,metadataMeasurementScope='HOST_METADATA_ONLY_NOT_NEW_PROFILE_QUALIFICATION',
  metadataCapBytes=CAP,metadataPoolChargedOnce=True,perOwnerCountersUnchanged=True,metadataLiveInventoryStillRequired=True,
  actualFreeBytes=free,requiredWholeFreeBytes=required,diskWholeAdmitted=free>=required,remainingDeficitBytes=max(0,required-free),
  artifactCurrentBytes=artifacts,artifactCapBytes=v['artifactCapBytes'],artifactVersionReserveBytes=6*2**20,
  artifactWholeAdmitted=artifacts+6*2**20<=v['artifactCapBytes'],
  sharedMetadataRuntimeWired=True,releaseDerivedGenesisRuntimeWired=True,corpusLaunchRoles=6,
  sourceCandidateSignatureAdmission='REQUIRED_NOT_PROVED_BY_SOURCE_ONLY_AUDIT',profileCreated=False,AndroidStarted=False,SITLStarted=False,
  status='DISK_REFUSED_NO_ACTORS'if free<required else'WHOLE_CAP_FORECAST_ONLY_FRESH_NATIVE_ADMISSION_REQUIRED')

def assess(role_name='fresh-install'):
 from aeris_runtime.candidate import walk_allocations
 import stat
 value=_whole_release(role_name);rows=[]
 for relative,maximum in [('evidence/betasim-g3-gate',2*2**20),('evidence/betasim-g3-reader',1*2**20)]:
  seen=set();physical=0
  def visit(name,info):
   nonlocal physical
   key=(info.st_dev,info.st_ino)
   if key not in seen:
    seen.add(key)
    if stat.S_ISREG(info.st_mode):physical+=info.st_blocks*512
  root=ROOT/relative
  if root.exists()or root.is_symlink():walk_allocations(root,visit,symlink_error='READER_DIAGNOSTIC_ALIAS')
  if not 0<=physical<=maximum:raise ValueError('READER_DIAGNOSTIC_ORIGINAL_BOUNDS:'+relative)
  rows.append({'root':relative,'allocatedBytes':physical,'capBytes':maximum,'remainingReserveBytes':maximum-physical})
 current=value['currentHostMetadataBytes'];future=value['futureSharedMetadataBytes']
 if type(current)is not int or type(future)is not int or current<0 or future<0 or value['metadataCapBytes']!=100*2**20:
  value.update(metadataSourceInventoryAdmitted=False,diagnosticReservations=rows,wholeMetadataWithGateReserveBytes=None);return value
 projected=current+future+sum(x['remainingReserveBytes']for x in rows)
 admitted=value['metadataSourceInventoryAdmitted']is True and projected<=value['metadataCapBytes']
 value.update(originalMetadataInventoryAdmitted=value['metadataSourceInventoryAdmitted'],metadataSourceInventoryAdmitted=admitted,
  diagnosticReservations=rows,wholeMetadataWithGateReserveBytes=projected,preservedFailedSlots=['m2601','m2701'],
  failedSlotsChargedAsCurrentMetadata=True,completedCommandDiagnostics='ACTUAL_CURRENT_ONLY_NO_FUTURE_WRITER',
  finitePreparationAccounting='ALREADY_IN_ACTUAL_FREE_NO_QUOTA_CREDIT_NOT_AN_ACTIVE_WRITER',candidatePayloadStillChargedToArtifact=True,
  artifactCapAuthorizedChange='32_TO_40_MIB_ONLY',guardsChanged=False)
 return value
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--role',default='fresh-install');args=p.parse_args();print(json.dumps(assess(args.role),indent=2))
