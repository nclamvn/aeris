"""Readonly full-release forecast scoped to the requested unused role; no actors."""
from pathlib import Path
import hashlib,json,os,shutil,sys,time
ROOT=Path(__file__).resolve().parents[3]
os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT)
sys.path[:0]=[str(ROOT/'planning/betasimrc02/g0qualify12/runtime/source'),str(ROOT)]
from aeris_runtime.integrated_release import config,roles,ASSET
from aeris_runtime.metadata_budget import OWNERS,CLOSURE,LEDGER,CAP
from aeris_runtime.metadata_campaign import CONTROL,future_plan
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
 obligation=future_plan(v);future=sum(OWNERS.values())+CLOSURE+obligation['ledgerVersionBytes']+obligation['controlBytes']
 metadata_current=None;metadata_error=None;future_proof='INITIAL_FULL_SOURCE_ENVELOPES'
 try:
  from aeris_runtime.inventory import Inventory,avd_allocations
  old=json.loads((ROOT/'planning/betaandroid01/runtime/fresh-emulator-spec.json').read_bytes());avd=Path(old['AVD'])
  rows=avd_allocations(avd);baseline={'format':'aeris-runtime-avd-baseline','version':1,'path':str(avd.resolve()),'observedHostNs':time.monotonic_ns(),'allocatedBytes':sum(x['allocatedBytes']for x in rows.values()),'fileAllocations':rows,'growthPolicy':'SUM_POSITIVE_PER_PATH_DEVICE_INODE_NO_CONTRACTION_OFFSET'}
  before=os.environ.get('AERIS_CANDIDATE_DIR');os.environ['AERIS_CANDIDATE_DIR']=before or str(ROOT/'evidence/nativejournal17/candidates'/('0'*64))
  try:
   metadata_current=Inventory(ROOT/'evidence/betarc01'/slot,ROOT/'planning/betarc01',avd,baseline,artifact_root=ROOT/'evidence/nativejournal17/candidates',preview=True)()['metadataBytes']
   future,future_proof=_remaining_future(role_name,metadata_current,future)
   # Current authority/handoff publication may overlap its full future reserve.
   future+=20*1024
  finally:
   if before is None:os.environ.pop('AERIS_CANDIDATE_DIR',None)
 except Exception as error:metadata_current=None;metadata_error=type(error).__name__+':'+str(error)
 return dict(format='aeris-g3-whole-release-readonly-admission',role=role_name,previewSlot=slot,
  sourceManifestSHA256=hashlib.sha256(ASSET.read_bytes()).hexdigest(),plannedSteps=len(v['steps']),shortOperations=n,diagnosticShortReserves=2,longOperations=1,
  futureSharedMetadataBytes=future,futureMetadataProof=future_proof,currentHostMetadataBytes=metadata_current,
  metadataSourceInventoryAdmitted=metadata_current is not None and metadata_current+future<=CAP,
  metadataInventoryFailure=metadata_error,metadataMeasurementScope='HOST_METADATA_ONLY_NOT_NEW_PROFILE_QUALIFICATION',
  metadataCapBytes=CAP,metadataPoolChargedOnce=True,perOwnerCountersUnchanged=True,metadataLiveInventoryStillRequired=True,ledgerControlObligations=obligation,
  authorityPairsFundedInControlBytes=len(v['steps'])*12*1024,
  durableHistoryHandoffPairsFundedBytes=len(v['steps'])*8*1024,
  conservativeCurrentAuthorityPublicationOverlapBytes=20*1024,
  actualFreeBytes=free,requiredWholeFreeBytes=required,diskWholeAdmitted=free>=required,remainingDeficitBytes=max(0,required-free),
  artifactCurrentBytes=artifacts,artifactCapBytes=v['artifactCapBytes'],artifactVersionReserveBytes=6*2**20,
  artifactWholeAdmitted=artifacts+6*2**20<=v['artifactCapBytes'],
  sharedMetadataRuntimeWired=True,releaseDerivedGenesisRuntimeWired=True,corpusLaunchRoles=6,
  sourceCandidateSignatureAdmission='REQUIRED_NOT_PROVED_BY_SOURCE_ONLY_AUDIT',profileCreated=False,AndroidStarted=False,SITLStarted=False,
  status='DISK_REFUSED_NO_ACTORS'if free<required else'WHOLE_CAP_FORECAST_ONLY_FRESH_NATIVE_ADMISSION_REQUIRED')

def _remaining_future(role_name,current,initial):
 from aeris_runtime.integrated_release import metadata_root,bound_candidate,canonical
 from aeris_runtime.metadata_campaign import Escrow,future_preview
 from aeris_runtime.metadata_budget import MetadataBudget,encoded
 v=config();slot=roles(v)[role_name]['slot'];root=metadata_root()
 if not root.exists():
  if slot!=v['steps'][0]['slot']:raise ValueError('LIFE_ADMISSION_INSTALL_MUST_BE_FIRST')
  return initial,'INITIAL_FULL_SOURCE_ENVELOPES_NO_OLD_ESCROW_CREDIT'
 _,release,_=bound_candidate();state,_,_=Escrow(root,release,v).read()
 if state is None or state.get('mockOnly')is not False or state.get('active')is not None:raise ValueError('LIFE_ADMISSION_ACTIVE_FAILED_OR_UNCERTAIN_ESCROW')
 if state.get('sourceIdentity')!=MetadataBudget.source_identity(None):raise ValueError('LIFE_ADMISSION_CURRENT_SOURCE_IDENTITY')
 completed=state.get('completed')
 if type(completed)is not int or not 0<=completed<len(v['steps'])or v['steps'][completed]['slot']!=slot or len(state.get('history',[]))!=completed:raise ValueError('LIFE_ADMISSION_ROLE_ORDER')
 for i,row in enumerate(state['history']):
  if row['slot']!=v['steps'][i]['slot']:raise ValueError('LIFE_ADMISSION_CLOSED_HISTORY_ORDER')
  scope=ROOT/'evidence/betarc01'/row['slot'];terminal=scope/'reports/owner-terminal.json';ledger=scope/'metadata-budget/metadata-ledger.json'
  for path in (terminal,ledger):
   if path.is_symlink()or not path.is_file()or path.stat().st_size>65536:raise ValueError('LIFE_ADMISSION_CLOSED_ORIGINAL_BOUND')
  raw=terminal.read_bytes();local=json.loads(ledger.read_bytes());doc=json.loads(raw)
  if hashlib.sha256(raw).hexdigest()!=row['terminalSHA256']or hashlib.sha256(canonical(local)).hexdigest()!=row['ledgerSHA256']:raise ValueError('LIFE_ADMISSION_CLOSED_ORIGINAL_SHA')
  if (scope/'metadata-budget/metadata-ledger.pending').exists()or (scope/'metadata-budget/metadata-ledger.pending').is_symlink():raise ValueError('STORE10_CLOSED_NO_PENDING')
  if local.get('closed')is not True or local.get('failed')or local.get('inFlight')or local.get('leaseActors')or local.get('sourceIdentity')!=state['sourceIdentity']:raise ValueError('LIFE_ADMISSION_CLOSED_LOCAL_WRITERS')
  escrow=local.get('releaseEscrow',{})
  if escrow.get('release')!=release or escrow.get('root')!=str(root)or escrow.get('slot')!=row['slot']or escrow.get('planSHA256')!=state['planSHA256']:raise ValueError('LIFE_ADMISSION_CLOSED_RELEASE_JOIN')
  if doc.get('candidateSHA256')!=release or doc.get('primaryFailure')is not None or 'FAILED'in doc.get('status','')or doc.get('authorityRestored',False)is not False:raise ValueError('LIFE_ADMISSION_NORMAL_CLOSED_TERMINAL')
 proof=future_preview(slot,current)
 if proof['globalCapBytes']!=101*2**20 or type(proof['futureBytes'])is not int or proof['futureBytes']<0:raise ValueError('LIFE_ADMISSION_SOURCE_REMAINING_FUTURE')
 return proof['futureBytes'],'CURRENT_RELEASE_COMMITTED_CLOSED_LEDGER_AND_ESCROW_ONLY'

def assess(role_name='fresh-install'):
 from planning.betasimrc02.g0qualify12 import lifecycle
 closed=lifecycle.closed_writers();value=_whole_release(role_name)
 from aeris_runtime.startup_budget import assess as startup_assess
 startup=startup_assess(role_name)
 value['sourceEnforcedStorageProfile']=startup
 value['metadataSourceInventoryAdmitted']=value['metadataSourceInventoryAdmitted']is True and startup['admitted']is True
 actual=lifecycle.physical(lifecycle.ENVELOPE_ROOT)
 if actual>lifecycle.LIMIT:raise ValueError('LIFE_DIAGNOSTIC_CAP')
 from planning.betasimrc02.g0qualify12.history_phase import support_contract
 from planning.betasimrc02.g0qualify12.diagnostic_pack import full_campaign_budget
 graph=json.loads((Path(__file__).parent/'runtime/source/aeris_runtime/assets/product-input-closure.json').read_bytes())
 phase=support_contract(graph)
 diagnostic=full_campaign_budget(allocated=actual,cap=lifecycle.LIMIT,source_eligibility=phase)
 value.update(diagnosticNextDispatchBudget=diagnostic,diagnosticBudgetScope='PRE_DISPATCH_FULL_CAMPAIGN_RESERVATION_CURRENT_ROOT_USES_ORIGINAL_CLAIM')
 row={'root':'evidence/betasim-g3-life','allocatedBytes':actual,'capBytes':lifecycle.LIMIT,'remainingReserveBytes':lifecycle.LIMIT-actual}
 current=value['currentHostMetadataBytes'];future=value['futureSharedMetadataBytes']
 if type(current)is not int or type(future)is not int or current<0 or future<0 or value['metadataCapBytes']!=101*2**20:
  value.update(metadataSourceInventoryAdmitted=False,diagnosticReservations=[row],completedDiagnosticWriters=closed,wholeMetadataWithGateReserveBytes=None);return value
 projected=current+future+row['remainingReserveBytes'];admitted=value['metadataSourceInventoryAdmitted']is True and projected<=value['metadataCapBytes']
 value.update(originalMetadataInventoryAdmitted=value['metadataSourceInventoryAdmitted'],metadataSourceInventoryAdmitted=admitted,
  diagnosticReservations=[row],completedDiagnosticWriters=closed,wholeMetadataWithGateReserveBytes=projected,
  preservedRetainedSlots=['m2601','m2701','m2801','m3001','m3002'],historicalQualifiedColdInstallSlot='m3001',retainedSlotsChargedAsCurrentMetadata=True,
  completedCommandDiagnostics='ACTUAL_CURRENT_ONLY_NO_FUTURE_WRITER',
  finitePreparationAccounting='ALREADY_IN_ACTUAL_FREE_NO_QUOTA_CREDIT_NOT_AN_ACTIVE_WRITER',candidatePayloadStillChargedToArtifact=True,
  runtimeSafetyGuardsUnchanged=True,authorizedDiagnosticEnvelopeAmendment={'oldBytes':2**20,'newBytes':lifecycle.LIMIT,'authorizationRef':{'path':'evidence/betasim-g3-life/boot08/diagnostic1152-authorization01.json','sha256':'7f14da2e66e0d81c707f11c57f96a62af0d5ce2c11ef2d297a00c9fe9969098a'}})
 return value
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--role',default='fresh-install');args=p.parse_args();print(json.dumps(assess(args.role),indent=2))
