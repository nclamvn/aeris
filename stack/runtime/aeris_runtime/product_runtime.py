"""One Root-owned Workbench simulator DAG and bounded physical failure closure.
The product UI/client supplies intents; this owner creates no flight messages.
"""
from pathlib import Path
import hashlib,json,os,secrets,signal,sys,time,threading
from .candidate import load,sha
from .campaign import Campaign
from .inventory import Inventory,capture_avd_baseline
from .metadata_budget import MetadataBudget,encoded
from .diagnostic_job import DiagnosticJob
from .identity import build_config
from .lifecycle import Context
from .monitor import ResourceMonitor,host_power
from .commands import HostCommands
from .resources import OwnedResources,OwnedChild
from .launch import SimulationLauncher
from .android import AndroidDevice
from .product_writer import ProductWriter
from .telemetry import CommittedTransportReader
from .paths import repository
from .policy import case_budget
from .disposal import dispose_resources,stop_owned

def bounded_text(value,maximum):return str(value).encode('utf-8',errors='replace')[:maximum].decode('utf-8',errors='ignore')

def need(v,name):
 if not v:raise RuntimeError('PRODUCT_RUNTIME_'+name)

def strict_canonical_ledger(raw):
 def unique(pairs):
  value={}
  for key,item in pairs:
   need(key not in value,'FAILURE_LEDGER_DUPLICATE_FIELD');value[key]=item
  return value
 def constant(value):raise ValueError('PRODUCT_RUNTIME_FAILURE_LEDGER_NONFINITE:'+value)
 value=json.loads(raw,object_pairs_hook=unique,parse_constant=constant)
 need(type(value)is dict and encoded(value)==raw,'FAILURE_LEDGER_CANONICAL_ORIGINAL_BYTES')
 return value

def guardian_failure_locator(root,reference):
 return {'format':'aeris-guardian-failure-ledger-locator','version':1,'ledger':'metadata-budget/metadata-ledger.json','member':'closure.json','referenceSHA256':hashlib.sha256(encoded(reference)).hexdigest()}

def resolve_guardian_failure_locator(root,locator,*,expected_source,expected_candidate):
 """Resolve a same-case original entry, not the mutable ledger file's whole SHA."""
 root=Path(root).absolute()
 need(type(locator)is dict and set(locator)=={'format','version','ledger','member','referenceSHA256'}and locator['format']=='aeris-guardian-failure-ledger-locator'and type(locator['version'])is int and locator['version']==1 and locator['ledger']=='metadata-budget/metadata-ledger.json'and locator['member']=='closure.json','FAILURE_CLOSURE_LOCATOR_SCHEMA')
 path=root/locator['ledger'];need(not any(p.is_symlink()for p in(path,*path.parents))and path.is_file()and path.stat().st_nlink==1 and path.stat().st_size<=131072,'FAILURE_CLOSURE_LEDGER_ORIGINAL')
 before=path.stat();raw=path.read_bytes();after=path.stat()
 key=lambda s:(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
 need(key(before)==key(after),'FAILURE_CLOSURE_LEDGER_STABLE_READ')
 state=strict_canonical_ledger(raw);reference=state.get('logicalMemberRefs',{}).get('closure.json')
 need(state.get('sourceIdentity')==expected_source and state.get('evidenceRoot')==str(root)and state.get('releaseEscrow',{}).get('release')==expected_candidate,'FAILURE_CLOSURE_LEDGER_CASE_SOURCE_CANDIDATE')
 need(type(reference)is dict and hashlib.sha256(encoded(reference)).hexdigest()==locator['referenceSHA256'],'FAILURE_CLOSURE_ENTRY_HASH')
 context=reference.get('context');profile=state.get('storageProfile')or{}
 need(reference.get('member')=='closure.json'and reference.get('memberSealed')is True and reference.get('failureOnly')is True,'FAILURE_GUARDIAN_EXACT_SEALED_MEMBER')
 need(context=={'profile':profile.get('id'),'role':profile.get('role'),'case':root.name,'sourceSHA256':expected_source,'owner':'guardian'},'FAILURE_GUARDIAN_CLOSURE_CONTEXT')
 from .member_pack import read_reference
 original=read_reference(root/'guardian/normal-evidence.pack',reference,require_sealed=False);value=json.loads(original)
 need(type(value)is dict and value.get('flightAcceptance')is False and value.get('durablyDrained')is False and value.get('failure')is not None,'FAILURE_GUARDIAN_CLOSURE_NOT_NORMAL')
 return reference,original

def retain_owner_failure_terminal(budget,root,candidate,value):
 """One immutable logical record inside the already-funded ledger version.
 No fresh owner, file, counter refund, or relaxed64KiB/200ms guard is created.
 """
 root=Path(root).absolute();original=encoded(value);deadline=time.monotonic_ns()+200_000_000
 need(value.get('format')=='aeris-product-owner-terminal'and value.get('version')==2 and value.get('candidateSHA256')==candidate and value.get('flightAcceptance')is False and value.get('normalCompletedClosureClaimed')is False,'OWNER_FAILURE_FULL_ORIGINAL_SCHEMA')
 with budget._locked(deadline):
  state=budget._state();budget._ready(state,closing=True)
  need(state['phase']=='FAILURE_DRAIN'and state['rootPID']==os.getpid()and state['evidenceRoot']==str(root)and state.get('releaseEscrow',{}).get('release')==candidate,'OWNER_FAILURE_LEDGER_CURRENT_SOURCE_CASE_CANDIDATE')
  need('failureTerminalOriginal'not in state,'OWNER_FAILURE_ONE_IMMUTABLE_ORIGINAL_NO_RETRY')
  entry={'format':'aeris-owner-failure-original','version':1,'candidateSHA256':candidate,'sourceIdentity':state['sourceIdentity'],'case':root.name,'originalBytes':len(original),'originalSHA256':hashlib.sha256(original).hexdigest(),'terminal':json.loads(original)}
  state['failureTerminalOriginal']=entry
  # _save enforces the original64KiB ledger and pending-file physical bounds.
  # R1's epoch/fence hook must surround _save as every other ledger writer.
  budget._deadline(deadline);budget._save(state);budget._deadline(deadline)
  saved=budget._state().get('failureTerminalOriginal')
  need(encoded(saved)==encoded(entry),'OWNER_FAILURE_LEDGER_ORIGINAL_READBACK')
  budget._deadline(deadline)
 return {'format':'aeris-owner-failure-ledger-terminal','version':1,'status':'FAILED_REQUIRES_COLD_LEDGER_REPLAY_NOT_NORMAL_CLOSURE','candidateSHA256':candidate,'sourceIdentity':entry['sourceIdentity'],'originalBytes':entry['originalBytes'],'originalSHA256':entry['originalSHA256'],'terminalLocator':{'ledger':'metadata-budget/metadata-ledger.json','entry':'failureTerminalOriginal','entrySHA256':hashlib.sha256(encoded(entry)).hexdigest()},'flightAcceptance':False,'normalCompletedClosureClaimed':False,'authorityRestored':False,'automaticRetry':False}

def resolve_owner_failure_terminal(root,compact,*,expected_source,expected_candidate):
 """Cold lossless expansion; a serialized locator never grants authority."""
 root=Path(root).absolute()
 required={'format','version','status','candidateSHA256','sourceIdentity','originalBytes','originalSHA256','terminalLocator','flightAcceptance','normalCompletedClosureClaimed','authorityRestored','automaticRetry'}
 need(type(compact)is dict and set(compact)==required and compact['format']=='aeris-owner-failure-ledger-terminal'and type(compact['version'])is int and compact['version']==1 and compact['status']=='FAILED_REQUIRES_COLD_LEDGER_REPLAY_NOT_NORMAL_CLOSURE','OWNER_FAILURE_COMPACT_SCHEMA')
 need(type(compact['originalBytes'])is int and 0<compact['originalBytes']<=65536,'OWNER_FAILURE_COMPACT_EXACT_INTEGER_BYTES')
 need(compact['candidateSHA256']==expected_candidate and compact['sourceIdentity']==expected_source and all(compact[k]is False for k in('flightAcceptance','normalCompletedClosureClaimed','authorityRestored','automaticRetry')),'OWNER_FAILURE_COMPACT_IDENTITY_AND_FALSE_FLAGS')
 locator=compact['terminalLocator'];need(type(locator)is dict and set(locator)=={'ledger','entry','entrySHA256'}and locator['ledger']=='metadata-budget/metadata-ledger.json'and locator['entry']=='failureTerminalOriginal','OWNER_FAILURE_COMPACT_FIXED_LOCATOR')
 path=root/locator['ledger'];need(path.is_file()and not any(q.is_symlink()for q in(path,*path.parents))and path.stat().st_nlink==1 and path.stat().st_size<=65536,'OWNER_FAILURE_COMPACT_ORIGINAL_LEDGER')
 before=path.stat();raw=path.read_bytes();after=path.stat();key=lambda s:(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
 need(key(before)==key(after),'OWNER_FAILURE_COMPACT_STABLE_LEDGER_READ')
 state=strict_canonical_ledger(raw);entry=state.get('failureTerminalOriginal')
 need(state.get('phase')=='FAILURE_DRAIN'and state.get('evidenceRoot')==str(root)and state.get('sourceIdentity')==expected_source and state.get('releaseEscrow',{}).get('release')==expected_candidate,'OWNER_FAILURE_COMPACT_LEDGER_CONTEXT')
 need(type(entry)is dict and set(entry)=={'format','version','candidateSHA256','sourceIdentity','case','originalBytes','originalSHA256','terminal'}and hashlib.sha256(encoded(entry)).hexdigest()==locator['entrySHA256'],'OWNER_FAILURE_COMPACT_ENTRY_SCHEMA_HASH')
 need(entry['format']=='aeris-owner-failure-original'and type(entry['version'])is int and entry['version']==1 and entry['candidateSHA256']==expected_candidate and entry['sourceIdentity']==expected_source and entry['case']==root.name,'OWNER_FAILURE_COMPACT_ENTRY_CONTEXT')
 terminal=entry['terminal'];need(type(terminal)is dict and terminal.get('format')=='aeris-product-owner-terminal'and type(terminal.get('version'))is int and terminal['version']==2,'OWNER_FAILURE_EXPANDED_TERMINAL_SCHEMA');original=encoded(terminal)
 need(type(entry['originalBytes'])is int and len(original)==entry['originalBytes']==compact['originalBytes']and hashlib.sha256(original).hexdigest()==entry['originalSHA256']==compact['originalSHA256'],'OWNER_FAILURE_COMPACT_ORIGINAL_BYTES_SHA')
 need(terminal.get('candidateSHA256')==expected_candidate and terminal.get('flightAcceptance')is False and terminal.get('normalCompletedClosureClaimed')is False,'OWNER_FAILURE_EXPANDED_FALSE_FLAGS')
 if terminal.get('guardianFailureClosureLocator')is not None:resolve_guardian_failure_locator(root,terminal['guardianFailureClosureLocator'],expected_source=expected_source,expected_candidate=expected_candidate)
 return terminal

def require_normal_writer_close(writer,receipt):
 need(type(receipt)is dict and receipt.get('closed')is True and receipt.get('failure')is None and receipt.get('observerFailure')is None and receipt.get('allRoleThreadsStopped')is True and receipt.get('threadStopped')is True and writer.failure is None and writer.observer_failure is None,'NORMAL_WRITER_DRAIN_AND_NO_HIDDEN_FAILURE')

def maintenance_role(slot):
 """Administrative role from the held release plan, never a name-prefix grant."""
 from .release_plan_h13 import role_for_slot
 name,row=role_for_slot(slot)
 sdk=row['driver']=='sdk'and row['kind']=='sdk'and name in('sdk-first','sdk-second')
 forensic=row['driver']=='forensic'and row['kind']=='forensic'and name in('forensic','fresh-install')
 archive=row['driver']=='maintenance'and row['kind']in('unused','used')and row['newGenerations']==0
 need(sdk or forensic or archive,'MAINTENANCE_EXACT_SOURCE_HELD_ROLE')
 return name

def event_original_files(root,candidate_sha,*,budget=None):
 """Version3 exact ranges; each physical original stream is exported once."""
 from .obligation_reader import read_original
 root=Path(root);journal=root/'reports/runtime-events.jsonl';details=root/'reports/runtime-event-details.jsonl'
 raw=read_original(root,'reports/runtime-events.jsonl',maximum_logical=128*8192,maximum_physical=2**20).raw
 detail_raw=read_original(root,'reports/runtime-event-details.jsonl',maximum_logical=64*1024,maximum_physical=64*1024).raw
 need(raw and raw.endswith(b'\n')and detail_raw.endswith(b'\n'),'EVENT_ORIGINAL_PREFIX_BOUND')
 files=[journal,details];offset=0;last_host=0;last_write=0;runs=set()
 for ordinal,line in enumerate(raw.splitlines(),1):
  row=json.loads(line)
  need(encoded(row)==line+b'\n'and set(row)=={'format','version','sequence','hostNs','kind','detailRef','context','candidateSHA256','flightAcceptance'}and row['format']=='aeris-product-runtime-event'and type(row['version'])is int and row['version']==3 and type(row['sequence'])is int and row['sequence']==ordinal and ordinal<=128 and type(row['hostNs'])is int and row['hostNs']>=last_host and type(row['kind'])is str and 0<len(row['kind'])<=64 and row['candidateSHA256']==candidate_sha and row['flightAcceptance']is False,'EVENT_ORIGINAL_ROW_SOURCE')
  last_host=row['hostNs'];context=row['context']
  need(context is None or(type(context)is dict and Context(**context).value()==context),'EVENT_ORIGINAL_CONTEXT')
  if context is not None:runs.add(context['run'])
  ref=row['detailRef']
  need(type(ref)is dict and set(ref)=={'format','version','path','offset','bytes','sha256','writeSequence'}and ref['format']=='aeris-runtime-event-detail-range'and type(ref['version'])is int and ref['version']==1 and ref['path']=='reports/runtime-event-details.jsonl'and type(ref['offset'])is int and ref['offset']==offset and type(ref['bytes'])is int and 0<ref['bytes']<=32768 and type(ref['writeSequence'])is int and ref['writeSequence']>last_write,'EVENT_ORIGINAL_EXACT_DETAIL_REF')
  body=detail_raw[offset:offset+ref['bytes']];offset+=ref['bytes'];last_write=ref['writeSequence']
  need(len(body)==ref['bytes']and hashlib.sha256(body).hexdigest()==ref['sha256']and offset<=64*1024,'EVENT_ORIGINAL_DETAIL_SHA_OR_AGGREGATE')
  payload=json.loads(body)
  need(encoded(payload)==body and set(payload)=={'format','version','sequence','kind','hostNs','context','candidateSHA256','detail'}and payload['format']=='aeris-product-runtime-event-detail'and type(payload['version'])is int and payload['version']==1 and type(payload['sequence'])is int and type(payload['hostNs'])is int and all(payload[k]==row[k]for k in('sequence','kind','hostNs','context','candidateSHA256')),'EVENT_ORIGINAL_DETAIL_IDENTITY')
 need(offset==len(detail_raw)and not list((root/'reports').glob('runtime-event-*-detail.json')),'EVENT_ORIGINAL_UNREFERENCED_DETAIL')
 if budget is None:
  local=json.loads(read_original(root,'metadata-budget/metadata-ledger.json',maximum_logical=65536,maximum_physical=65536).raw)
 else:
  need(type(budget)is MetadataBudget and budget.evidence==root.resolve(),'EVENT_ORIGINAL_EXACT_BUDGET_ROOT')
  local=budget.snapshot()
 need(local.get('format')=='aeris-metadata-budget'and local.get('version')==3 and local.get('evidenceRoot')==str(root.resolve())and local.get('releaseEscrow',{}).get('release')==candidate_sha,'EVENT_ORIGINAL_LEDGER_CONTEXT')
 ui_count=local.get('uiWorkloadCount',0)
 need(type(ui_count)is int and 0<=ui_count<=128,'UI_EVENT_ORIGINAL_SOURCE_COUNT')
 ui=root/'reports/ui-workload.jsonl'
 if ui.exists()or ui.is_symlink():
  observed=read_original(root,'reports/ui-workload.jsonl',maximum_logical=128*32768,maximum_physical=2**20).raw
  need(observed and observed.endswith(b'\n'),'UI_EVENT_ORIGINAL_COMPLETE_PREFIX');last_host=0;count=0
  for ordinal,line in enumerate(observed.splitlines(),1):
   value=json.loads(line)
   need(encoded(value)==line+b'\n'and len(line)+1<=32768 and set(value)in({'format','version','sequence','kind','rootHostNs','run','data','flightAcceptance'},{'format','version','sequence','kind','rootHostNs','run','data','flightAcceptance','navigationDiagnostic'})and value['format']=='aeris-public-android-ui-observation'and type(value['version'])is int and value['version']==1 and type(value['sequence'])is int and value['sequence']==ordinal and ordinal<=128 and type(value['rootHostNs'])is int and value['rootHostNs']>=last_host and type(value['kind'])is str and 0<len(value['kind'])<=64 and value['run']in runs and value['flightAcceptance']is False,'UI_EVENT_ORIGINAL_SOURCE_CONTEXT')
   last_host=value['rootHostNs'];count=ordinal
  need(count==ui_count,'UI_EVENT_ORIGINAL_LEDGER_COUNT_JOIN')
  files.append(ui)
 else:need(ui_count==0,'UI_EVENT_ORIGINAL_COMMITTED_STREAM_MISSING')
 need(not list((root/'reports').glob('ui-workload-*.json')),'UI_EVENT_ORIGINAL_NO_MIXED_LEGACY_LAYOUT')
 return files

class WorkbenchRuntime:
 def __init__(self,candidate,digest,*,evidence,planning,spec,seconds=180):
  self.repo=repository();self.digest=digest;path=Path(candidate)
  self.candidate_archive=path.absolute() if path.suffix=='.zip' else None
  self._zip_spec=None
  if self.candidate_archive is not None:
   from .runtime_zip import runtime_candidate
   self.candidate,self.manifest,self._zip_spec=runtime_candidate(self.candidate_archive,digest,__loader__)
  else:
   need('!/' not in __file__,'ZIP_SELECTED_RUNTIME_REQUIRES_ARCHIVE')
   self.candidate=path.resolve();self.manifest=load(self.candidate,digest)
  need(self.manifest['native'].get('productKind')=='BETASIM_INTEGRATED','SELECTED_NEW_PRODUCT_NOT_LEGACY_M1')
  self.root=Path(evidence).resolve();self.planning=Path(planning).resolve();self.artifacts=self.candidate.parent
  need(self.root.parent==self.repo/'evidence/betarc01'and self.root.name in __import__('aeris_runtime.mission16',fromlist=['SLOTS']).SLOTS and self.planning==self.repo/'planning/betarc01'and self.artifacts==self.repo/'evidence/nativejournal17/candidates','EXPLICIT_SCOPE')
  from .mission16 import nominal_duration
  self.planned_seconds=nominal_duration(self.root.name,seconds)
  self.spec_path=Path(spec).resolve();self.spec_raw=self.spec_path.read_bytes();self.specSHA256=hashlib.sha256(self.spec_raw).hexdigest();self.spec=json.loads(self.spec_raw);self.budget=None;self.campaign=None;self.guardian=None;self.attempt=None;self.case=None;self.rootPID=os.getpid();self.parent=os.getppid();self.started=time.monotonic_ns();self.owner_deadline=self.started+1800_000_000_000;self.failure=None;self.events=0;self.closed=False;self.disk_observer=None
  if self.candidate_archive is not None:
   from .integrated_release import config
   from .polygon_admission import SLOTS
   need(self.root.name in SLOTS,'ZIP_EXECUTION_SLOT_SCOPE')
   need(self.spec_path==self.repo/config()['profileSpec'] and self.spec_raw==self._zip_spec,'ZIP_SELECTED_SPEC')
  from .check_metrics import CheckMetrics
  self.check_metrics=CheckMetrics()
 def write(self,name,value,*,closing=False):
  if closing and name=='owner-terminal.json'and self.budget is not None:
   failure_reference=None;failure_reference_error=None
   if self.budget.metadata_phase()=='FAILURE_DRAIN':
    reference=None
    try:
     candidate=self.budget.member_reference('closure.json');state=self.budget.snapshot()
     locator=guardian_failure_locator(self.root,candidate)
     verified,_=resolve_guardian_failure_locator(self.root,locator,expected_source=state['sourceIdentity'],expected_candidate=self.digest)
     need(verified==candidate,'FAILURE_CLOSURE_CURRENT_BUDGET_ENTRY')
     failure_reference=locator
    except (ValueError,RuntimeError,OSError,KeyError,TypeError)as error:
     failure_reference_error=type(error).__name__+':'+bounded_text(error,96)
    value={**value,'flightAcceptance':False,'normalCompletedClosureClaimed':False,
     'guardianClosurePath':'guardian/closure.json','guardianClosureLogicalReference':None,
     'guardianClosureOriginalDisposition':'VERIFIED_FAILURE_ONLY_VIA_SAME_CASE_LEDGER'if failure_reference is not None else'NOT_AVAILABLE_NO_NORMAL_CLOSURE_CLAIM',
     'guardianFailureClosureLocator':failure_reference}
    if failure_reference_error is not None:value['guardianFailureClosureReferenceError']=failure_reference_error
   else:
    try:
     reference=self.budget.member_reference('closure.json')
     need(reference.get('memberSealed')is True and reference.get('failureOnly',False)is False,'NORMAL_GUARDIAN_CLOSURE_MEMBER')
     from .member_pack import logical_original,read_reference
     original=logical_original(self.root/'guardian/closure.json',maximum=131072)
     need(read_reference(self.root/'guardian/normal-evidence.pack',reference,require_sealed=True)==original,'GUARDIAN_CLOSURE_EXACT_PREFIX_REFERENCE')
    except ValueError:
     if self.closed and getattr(self,'guardian_close_result',{}).get('normalSDKAndGuardianExitZero')is True:raise
     reference=None
    value={**value,'guardianClosurePath':'guardian/closure.json','guardianClosurePathIsLogical':True,
     'guardianClosurePhysicalPath':'guardian/normal-evidence.pack',
     'guardianClosureLogicalReference':reference,
     'guardianClosureOriginalDisposition':'SEALED_SOURCE_SELECTED_LOGICAL_ORIGINAL'if reference is not None else'NOT_AVAILABLE_NO_NORMAL_CLOSURE_CLAIM'}
  raw=encoded(value)
  if closing and name=='owner-terminal.json'and self.budget.metadata_phase()=='FAILURE_DRAIN'and len(raw)>4096:
   value=retain_owner_failure_terminal(self.budget,self.root,self.digest,value);raw=encoded(value)
  need(len(raw)<=(4096 if closing else 32768),'REPORT_SOURCE_BOUND');need(not closing or name=='owner-terminal.json','ONLY_OWNER_TERMINAL_CLOSURE_REPORT');
  result=self._closure_original(self.root/'reports'/name,raw)if closing else self.budget.write('external_task',self.root/'reports'/name,raw)
  if closing and self.closed and self.budget.metadata_phase()!='FAILURE_DRAIN'and getattr(self,'guardian_close_result',{}).get('normalSDKAndGuardianExitZero')is True:
   self._finalize_after_tail()
  return result
 def _finalize_after_tail(self):
  from .metadata_campaign import finalize
  try:
   self.budget.release_diagnostic_tail(self)
   return finalize(self)
  except BaseException as primary:
   # A prior normal-looking file is immutable evidence, never a reason to mark
   # the role complete after escrow/finalization failed. All rich producers have
   # already stopped. Use only the existing minimal failure reserve; no refill.
   try:
    if self.budget.metadata_phase()=='CLOSED':self.preserve_post_closed_failure(primary)
    else:
     self.budget.begin_failure_drain(primary)
     terminal=self.root/'reports/owner-terminal.json'
     self.budget.failure(primary,detail={'stage':'AFTER_TAIL_RELEASE_FINALIZATION_FAILED','diagnosticTailRefilled':False,'normalTerminalOverwritten':False,'normalTerminalSHA256':hashlib.sha256(terminal.read_bytes()).hexdigest()if terminal.is_file()else None,'normalAcceptanceClaimed':False})
   except BaseException as secondary:primary.add_note('POST_TAIL_FINALIZATION_DIAGNOSTIC_INCOMPLETE:'+type(secondary).__name__+':'+bounded_text(secondary,128))
   raise
 def _closure_original(self,path,raw):
  if self.budget.metadata_phase()=='FAILURE_DRAIN'and (self.budget.snapshot().get('diagnosticTail')or{}).get('released')is False:
   return self.budget.write_owner_diagnostic(self,path,raw)
  return self.budget.write('closure',path,raw,closing=True)
 def event(self,kind,detail=None):
  self.events+=1;need(self.events<=128,'EVENT128_BOUND');host_ns=time.monotonic_ns();context=None if getattr(self,'case',None)is None else dict(self.case['context'])
  payload={'format':'aeris-product-runtime-event-detail','version':1,'sequence':self.events,'kind':kind,'hostNs':host_ns,'context':context,'candidateSHA256':self.digest,'detail':detail}
  body=encoded(payload);need(len(body)<=32768,'EVENT_DETAIL_SOURCE32K')
  committed=self.budget.write('external_task',self.root/'reports/runtime-event-details.jsonl',body,append=True)
  ref={'format':'aeris-runtime-event-detail-range','version':1,'path':'reports/runtime-event-details.jsonl','offset':committed['offset'],'bytes':committed['bytes'],'sha256':committed['sha256'],'writeSequence':committed['writeSequence']}
  row={'format':'aeris-product-runtime-event','version':3,'sequence':self.events,'hostNs':host_ns,'kind':kind,'detailRef':ref,'context':context,'candidateSHA256':self.digest,'flightAcceptance':False}
  return self.budget.append_json('external_task',self.root/'reports/runtime-events.jsonl',row,maximum=8192)
 def check_deadline(self):
  need(os.getppid()==self.parent,'ROOT_PARENT_DIED_REVOKE_ADMISSION');need(time.monotonic_ns()<self.owner_deadline,'AUTONOMOUS_OWNER1800S_CLOSE_BEFORE_ROW_EXHAUSTION')
  if self.campaign:self.campaign.check()
 def claim_baseline(self,*,mock=False):
  """Actual bootstrap's metadata seam. Mock cannot obtain any child authority."""
  need(self.budget is None,'BASELINE_ONE_RUNTIME_LEDGER')
  self.budget=MetadataBudget(self.root/'metadata-budget',mock=mock)
  result=self.budget.admit_with_baseline(self.spec['AVD'],planning=self.planning,artifact_root=self.artifacts)
  self.budget.prepare_diagnostic_tail(self)
  return result
 def bootstrap(self):
  from .release_plan_h13 import require_runtime_package
  require_runtime_package(self.manifest)
  from .pipeline_contract import require_closed_contract,artifact_cap_contract
  need(self.budget is None and not(self.root/'campaign-clock.json').exists(),'ONE_CAMPAIGN_NO_RESET');self.check_deadline();require_closed_contract();artifact_cap_contract(self.manifest)
  from .release_plan_h13 import role_for_slot
  from .startup_budget import require_budget,require_budget_after_baseline
  role_name,_=role_for_slot(self.root.name)
  from .storage_profile import selected_profile
  self.storage_profile=selected_profile(self.root)
  need(self.storage_profile['role']==role_name,'EXACT_SOURCE_STORAGE_ROLE')
  from importlib import import_module
  if self.candidate_archive is not None:
   from .selected_history import require_consumed
  else:
   require_consumed=import_module('planning.betasimrc02.runtime-betasim25-repair02.history_phase').require_consumed
  require_consumed(role_name,self.digest)
  require_budget(role_name) # No AVD baseline, ledger, profile or child before this proof.
  need(case_budget(__import__('shutil').disk_usage(self.repo).free,self.planned_seconds)['admitted']is True,'LIVE_SHORT_ADMISSION')
  from .input_roles10 import inputs
  inputs(verify_hashes=True)
  if self.candidate_archive is not None and role_name=='fresh-install':
   from .avd_gate import verify_selected_pre_guardian
   verify_selected_pre_guardian(self)
  admission=self.claim_baseline()
  require_budget_after_baseline(role_name,self.budget)
  self.campaign=Campaign.create(self.root/'campaign-clock.json',self.budget)
  self.attempt=self.campaign.attempt(self.candidate_archive or self.candidate,self.digest)
  from .darwin_disk11 import HostDiskObserver,fixed_paths
  self.disk_observer=HostDiskObserver(self.repo,fixed_paths(self.spec),candidate=self.digest,source=self.manifest['sourceSHA256']['aeris_runtime/darwin_disk11.py'],budget=self.budget);self.disk_observer.start()
  os.environ.update(AERIS_METADATA_BUDGET=str(self.budget.root),AERIS_RUNTIME_OWNER_PID=str(os.getpid()),AERIS_CANDIDATE_DIR=str(self.candidate),AERIS_CANDIDATE_SHA256=self.digest,AERIS_REPOSITORY_ROOT=str(self.repo),PYTHONPATH=str(self.candidate/'source')+os.pathsep+str(self.repo))
  need(hashlib.sha256(self.spec_path.read_bytes()).hexdigest()==self.specSHA256,'DECLARED_SPEC_BYTES_DRIFT_BEFORE_GUARDIAN')
  self.guardian=DiagnosticJob(self.budget,self.root/'diagnostics/guardian-process');argv=[sys.executable,'-P','-B','-m','aeris_runtime.emulator','--spec',str(self.spec_path),'--root',str(self.root/'guardian'),'--campaign',str(self.root/'campaign-clock.json'),'--evidence',str(self.root),'--planning',str(self.planning),'--avd-baseline',str(self.root/'avd-baseline.json'),'--artifact-root',str(self.artifacts),'--seconds',str(self.planned_seconds)]
  if self.candidate_archive is not None:
   from .runtime_zip import guardian_args
   argv=guardian_args(self)
  if __import__('aeris_runtime.release_plan_h13',fromlist=['is_role']).is_role(self.root.name,'fresh-install'):
   from importlib import import_module
   if self.candidate_archive is not None:
    from .fresh_transport import start_guardian
   else:
    start_guardian=import_module('planning.betasimrc02.runtime-betasim25-repair02.bootstrap.guarded_transport').start_guardian
   start_guardian(self,argv)
  else:self.guardian.start(argv)
  end=time.monotonic_ns()+60_000_000_000
  while not(self.root/'guardian/health.sock').exists():
   self.check_deadline();need(self.guardian.process.poll()is None,'GUARDIAN_DIED_BEFORE_ENDPOINT');need(time.monotonic_ns()<end,'GUARDIAN_START60S');time.sleep(.05)
  self.health();self.event('GUARDIAN_READY',{'PID':self.guardian.process.pid,'admission':admission});return admission
 def health(self):
  from .emulator import observe_guardian
  return observe_guardian(self.root/'guardian',self.manifest['sourceSHA256']['aeris_runtime/emulator.py'],budget=self.budget)
 def create_case(self,run,*,seconds):
  self.check_deadline();need(self.case is None,'HOSTISOLATE14_ONE_CASE_DIAGNOSTIC_CHILDREN4');need(type(seconds)is int and seconds==self.planned_seconds,'MISSION16_EXACT_ADMITTED_DURATION');need(case_budget(__import__('shutil').disk_usage(self.repo).free,seconds)['admitted']is True,'LIVE_WHOLE_CASE_ADMISSION')
  context=Context(run,secrets.token_hex(16),secrets.token_hex(16),'ROOT-LAB',secrets.token_hex(16),'WORKBENCH_SIM_V1').value();self.campaign.case(self.attempt['path'],self.digest,context);root=self.root/'sessions'/run
  cfg=build_config(self.candidate_archive or self.candidate,'workbench',run,context['epoch'],context['boot'],root/'raw','nominal',seconds,**({'digest':self.digest} if self.candidate_archive is not None else {}))
  from .release_plan_h13 import role_for_slot
  if role_for_slot(self.root.name)[1]['kind']in('link-loss','ap-reboot','native-restart','ap-observation'):
   cfg['g3ControlRelativeRoot']=str((root/'product/reports').relative_to(self.repo))
  from .product_types import selected_types
  Device,Probe=selected_types(self.manifest)
  device=Device(self.spec['ADB'],'emulator-5582',root/'android-api',budget=self.budget,observer_tag='AERIS_PRODUCT_STATUS');probe=Probe(device,self.manifest)
  resources=OwnedResources(self.candidate_archive or self.candidate,self.digest,root/'processes',budget=self.budget);inventory=Inventory(self.root,self.planning,self.spec['AVD'],self.root/'avd-baseline.json',native=probe,artifact_root=self.artifacts)
  from .host_health import GuardianClient
  guardian=GuardianClient(self.root/'guardian',self.manifest['sourceSHA256']['aeris_runtime/emulator.py'],budget=self.budget);queries=HostCommands(root/'host-queries',self.campaign,budget=self.budget);device.host_query=queries
  monitor=ResourceMonitor(root/'resources',seconds,self.campaign,inventory=inventory,power=host_power,guardian=guardian,budget=self.budget);writer=ProductWriter(self.budget,context);scene=resources.enable_scene(context,root/'raw',self.scene_binding(cfg));writer.scene_source=scene
  self.case={'context':context,'root':root,'config':cfg,'plannedSeconds':seconds,'device':device,'native':probe,'resources':resources,'monitor':monitor,'writer':writer,'companion':None,'launcher':None,'scene':scene,'closed':False,'admissionRevoked':False,'APStarted':False,'monitorClosed':False,'deliveryStartedNs':None,'deliveryDeadlineNs':None,'phase':'CREATED'}
  self.event('CASE_CREATED',{'context':context,'maximumSeconds':seconds});return self.case
 def scene_binding(self,cfg):
  return {'backendSourceSHA256':self.manifest['sourceSHA256']['aeris_runtime/backend.py'],'modelSourceSHA256':cfg['modelSHA256'],'profileSHA256':cfg['expectedConfigSHA256'],'journalPolicySHA256':cfg['externalRecordingPolicy']['amendmentSHA256']}
 def descriptor(self):
  c=self.case;context=c['context'];from_profile=__import__('aeris_runtime.tar_profile_h7',fromlist=['profile']).profile();value= {'format':'aeris-root-workbench-provider','version':1,'context':{k:context[k]for k in('run','epoch','boot','operator','generation')},'runtimeContext':context,'profileId':'WORKBENCH_SIM_V1','nativeTarTransportProfile':from_profile,'candidateSHA256':self.digest,'evidenceRoot':str(self.root),'native':self.manifest['native'],'nativeOnlyScope17':{'format':'aeris-native17-unused-lifecycle-scope','version':1,'APStarted':False,'flightAcceptance':False,'expectedGenerations':2,'expectedInputRecords':0},'journalLifecycle17':{'archiveVerifierSHA256':self.manifest['productInputClosure']['pins']['planning/betaandroid02/archive_index.py'],'tarVerifierSHA256':self.manifest['productInputClosure']['pins']['planning/betarc01/tar_profile_h7/reader.py']},'APSHA256':c['config']['APSHA256'],'modelSHA256':c['config']['modelSHA256'],'configSHA256':c['config']['expectedConfigSHA256'],'endpoint':{'host':'127.0.0.1','port':5961},'rawRoot':str(c['root']/'raw'),'writer':c['writer'].descriptor(),'soleMAVLinkWriter':'WORKBENCH_SIM_SINGLE_FLIGHT_OWNER','rootProxyCreatesMAVLinkMessages':False,'fsyncBeforeForward':True,'rootTransportRelativePath':str((c['root']/'raw/transport-journal').relative_to(self.root)),'sourceContractRef':{'candidateSHA256':self.digest,'sourcePath':'aeris_runtime/foundation/transport.py','sourceSHA256':self.manifest['sourceSHA256']['aeris_runtime/foundation/transport.py'],'proofKind':'SOURCE_FSYNC_BEFORE_FORWARD_COLD_RAW_JOIN_REQUIRED'},'typedParameters':json.loads((self.candidate/'source/aeris_runtime/assets/workbench-profiles/nominal/typed-profile.json').read_bytes())['parameters'],'sceneSourceBinding':self.scene_binding(c['config']),'sceneEnabled':True,'engineeringSelection':c['engineeringSelection'],'inputFreshnessNs':250000000,'inputLeaseNs':200000000,'simulationOnly':True,'authorityRestorable':False}
  if not __import__('aeris_runtime.release_plan_h13',fromlist=['is_role']).is_role(self.root.name,'native-gate'):
   value.pop('nativeOnlyScope17');value['journalLifecycle17']['archiveVerifierSHA256']=self.manifest['productInputClosure']['pins']['planning/betarc01/archive/archive_rc01.py']
  from .release_plan_h13 import is_role,role_for_slot,ASSET
  value['releasePlanH13']={'assetSourcePath':ASSET,'assetSHA256':self.manifest['sourceSHA256'][ASSET],'role':role_for_slot(self.root.name)[0]}
  if is_role(self.root.name,'native-gate'):
   from .fresh_qualification import state_descriptor
   value['continuationH11']=state_descriptor()
  from .integrated_release import enabled,step
  if enabled():
   verifier='planning/betaandroid02/archive_index.py'if is_role(self.root.name,'native-gate')else'planning/betasimrc02/archive_index.py'
   value['journalLifecycle17']['archiveVerifierSHA256']=self.manifest['productInputClosure']['pins'][verifier]
   selected=step(self.root.name).get('corpus')
   if selected:value['releaseCorpus']={'path':selected,'sha256':self.manifest['productInputClosure']['pins'][selected],'kind':step(self.root.name)['kind']}
  return value
 def start_writer(self):
  c=self.case;policy_path=self.candidate/'source/aeris_runtime/assets/media-engineering-selection.json';media_policy=json.loads(policy_path.read_bytes());need(media_policy=={'format':'aeris-explicit-media-profile-policy','version':1,'profileId':'VP8-720P30-V1','decision':'ROOT_L2_ENGINEERING_PROFILE_EXPLICIT_NOT_FALLBACK','requiredVideoForArm':True,'noAutomaticFallback':True},'SOURCE_EXPLICIT_MEDIA_ENGINEERING_POLICY')
  selected={**media_policy,'format':'aeris-explicit-media-profile-selection','context':dict(c['context']),'candidateSHA256':self.digest,'policySHA256':self.manifest['sourceSHA256']['aeris_runtime/assets/media-engineering-selection.json']};name='media-engineering-selection-%02d.json'%self.budget.snapshot()['counters']['cases'];committed=self.write(name,selected);c['engineeringSelection']={k:v for k,v in selected.items()if k not in('candidateSHA256','policySHA256')};c['engineeringSelection']['decisionRef']={'path':'reports/'+name,'sha256':committed['sha256']};c['writer'].start();value=self.descriptor();self.write('product-descriptor-%02d.json'%self.budget.snapshot()['counters']['cases'],value);return value
 def command_progress(self,row,raw):
  from .command_results_h10 import read_command_progress
  return read_command_progress(self,row,raw)
 def start_companion(self,argv):
  from .node_alias_h9 import companion_argv
  argv=companion_argv(self,argv)
  if self.candidate_archive is not None:
   from .runtime_zip import node_preload
   argv[2]=node_preload(self.candidate_archive,self.digest,argv[2])
  c=self.case;need(c['companion']is None,'ONE_COMPANION_PER_CASE');job=DiagnosticJob(self.budget,self.root/'diagnostics'/('product-'+c['context']['run']));c['companion']=job;job.start(argv);self.event('COMPANION_STARTED',{'pid':job.process.pid});return job
 def planned_native_rollover(self,*,deadline_ns):
  """After scenario's public force-stop, enroll once; never restore any grant."""
  self.check();c=self.case;need(c['phase']in('NATIVE_UI_READY','ROOT_AP_READY')and not c['admissionRevoked'],'ACTIVE_CASE_PLANNED_NATIVE_RESTART');transition=c['native'].prepare_rollover(deadline_ns=deadline_ns);snapshot=c['native'].start(deadline_ns=deadline_ns);registration=c['writer'].register_native_probe(c['native']);self.event('NATIVE_PLANNED_NEW_GENERATION_OBSERVED',{'processEpoch':snapshot['processEpoch'],'keyId':snapshot['input']['producerKeyId'],'rolloverSourceRef':transition['sourceReceiptRef'],'authorityRestored':False});return {'transition':transition,'registration':registration,'requiresPrivateCompanionCommand':'NATIVE_ROLLOVER','authorityRestored':False}
 def start_resources(self,image):
  need(not __import__('aeris_runtime.release_plan_h13',fromlist=['is_role']).is_role(self.root.name,'native-gate'),'RC01_NATIVE_GATE_NO_AP')
  c=self.case;need(c['native'].latest is not None and c['native'].latest['sourceSHA256']==self.manifest['native']['sourceSHA256'],'SOURCE_NATIVE_OBSERVATION_BEFORE_ADMISSION');self.check_deadline();c['monitor'].start()
  launcher=SimulationLauncher(c['config'],c['root']/'simulation',image=image,query=c['device'].host_query,check_live=self.check, budget=self.budget);c['launcher']=launcher;receipt=launcher(c['resources'],self.campaign.deadline_ns);c['APStarted']=True;c['phase']='ROOT_AP_READY';
  from .flight_interval import FlightIntervalTracker
  c['flightInterval']=FlightIntervalTracker(c['context']);c['reader']=CommittedTransportReader(c['root']/'raw/transport-journal',c['context'],event_observer=c['flightInterval'].event);c['intervalJob']=None;c['intervalProof']=None;c['intervalError']=None
  def interval_ready(mission):
   need(c['intervalError']is None,'SOURCE_INTERVAL_COLD_JOIN_FAILED:'+str(c['intervalError']));need(c['intervalProof']is not None and c['intervalProof']['missionSHA256']==mission,'SOURCE_INTERVAL_NOT_READY_NO_RETRY');return dict(c['intervalProof'])
  c['writer'].flight_interval_source=interval_ready;
  self.event('ROOT_AP_READY',receipt);return receipt
 def check(self):
  m=self.check_metrics
  with m.span('deadline'):self.check_deadline()
  c=self.case
  if c is None:return
  need(not c['admissionRevoked'],'COMMAND_ADMISSION_REVOKED')
  with m.span('writer'):c['writer'].check()
  with m.span('companion'):
   if c['companion']is not None:
    need(c['companion'].process.poll()is None,'PRODUCT_COMPANION_EXIT');c['companion'].output.check()
  with m.span('health'):
   if c['monitor']._never_started():self.budget.require_real_actor();self.health();need(self.guardian.process.poll()is None,'GUARDIAN_PREPARATION_EXIT');self.guardian.output.check()
   elif not c['monitorClosed']:c['monitor'].check()
  if c['phase']=='RAW_DRAINED_EXPORT_ALLOWED':
   with m.span('delivery'):self.delivery_check()
  if c['APStarted']and c['phase']!='RAW_DRAINED_EXPORT_ALLOWED':
   with m.span('transport'):
    state=c['root']/'raw/transport-state.json'
    if state.exists():
     raw=state.read_bytes();need(len(raw)<=65536,'TRANSPORT_PROJECTION64K');projection=json.loads(raw);before=c['reader'].seq;c['reader'].advance(projection);m.transport(before,c['reader'].seq,projection['rawJournalCommittedSequence'],c['reader'].head)
   with m.span('interval'):
    if not(c.get('faultRC01')or{}).get('dispatched'):self.prepare_interval()
  if c['phase']!='RAW_DRAINED_EXPORT_ALLOWED':
   with m.span('resources'):
    for name in c['resources'].children:
     child=c['resources'].children[name]
     if child.process.poll()is not None and c.get('g3RetirementRequest')is not None:
      from .g3_lifecycle import verify_retired_child
      verify_retired_child(self,c,name)
     else:c['resources'].require_alive(name)
 def persist_check_metrics(self):
  if self.budget is None:return None
  if self.budget.metadata_phase()=='FAILURE_DRAIN':
   original=getattr(self,'primary_failure',None)or sys.exception()
   need(isinstance(original,BaseException),'FAILED_METRICS_ORIGINAL_PRIMARY')
   snapshot=self.check_metrics.snapshot();need(len(encoded(snapshot))<=2048,'FAILED_METRICS_SOURCE2KiB')
   return self.budget.failure(original,detail={'stage':'failed-root-check-metrics','checkMetrics':snapshot,'normalIO':False})
  return self.write('root-check-diagnostic.json',self.check_metrics.snapshot())
 def begin_expected_fault(self):
  from .g3_lifecycle import begin
  return begin(self,self.case)
 def close_expected_interruption(self,scenario):
  from .g3_lifecycle import complete
  return complete(self,self.case,scenario)
 def finish_expected_interruption(self,closure):
  from .g3_lifecycle import terminal
  return terminal(self,closure)
 def prepare_interval(self):
  c=self.case
  if c.get('intervalJob')is not None or c['flightInterval'].end is None:return
  if c['reader'].witness.prefix!={'sequence':c['reader'].seq,'sha256':c['reader'].head}:return
  path=c['root']/'product/journal/workspace.jsonl'
  if not path.exists()or path.stat().st_size>8*2**20:return
  # Immutable accepted review appears only after the Node flight capture closed.
  # Read-only cold join is off the actor/control thread and never in 200ms RPC.
  from .product_seal import original_rows
  committed=c['writer'].committed_prefix('journal/workspace.jsonl')
  if committed is None:return
  workspace_original,workspace_commit=committed
  _,rows,_=original_rows(workspace_original,'hash','previousHash','seq');reviews=[r['data']for r in rows if r['kind']=='BETA_FLIGHT_REVIEW'and r['data'].get('accepted')is True]
  if not reviews:return
  mission=reviews[-1]['missionSHA256'];prefix=dict(c['reader'].witness.prefix)
  from types import SimpleNamespace
  frozen=SimpleNamespace(root=c['reader'].root,seq=prefix['sequence'],head=prefix['sha256'],witness=SimpleNamespace(prefix=prefix))
  def cold():
   try:c['intervalProof']=c['flightInterval'].proof(frozen,c['root']/'product',mission,workspace_original=workspace_original)
   except BaseException as error:c['intervalError']=type(error).__name__+':'+str(error)[:512]
  c['intervalJob']=threading.Thread(target=cold,name='aeris-cold-flight-interval',daemon=True);c['intervalJob'].start()
 def close_interval(self):
  job=self.case.get('intervalJob')if self.case else None
  if job is not None:job.join(timeout=2);need(not job.is_alive(),'COLD_INTERVAL_THREAD_STILL_ALIVE')
 def await_ground(self,*,seconds=20):
  c=self.case;reader=c['reader'];reader.witness.begin_landing(time.monotonic_ns());end=min(time.monotonic_ns()+int(seconds*1e9),self.campaign.deadline_ns)
  while time.monotonic_ns()<end:
   self.check();raw=(c['root']/'raw/transport-state.json').read_bytes();need(len(raw)<=65536,'TRANSPORT_PROJECTION64K');complete=reader.advance(json.loads(raw))
   if complete and len(reader.witness.groups)==2:return reader.witness.proof(time.monotonic_ns())
   time.sleep(.05)
  raise TimeoutError('ROOT_TWO_FRESH_CRC_GROUND_GROUPS_REQUIRED')
 def drain_flight(self,product_seal):
  c=self.case;need(c['phase']=='ROOT_AP_READY','ONE_DRAIN_AFTER_PRODUCT_SEAL');ground=self.await_ground();normal=c['resources'].drain_workbench(ground,product_seal,deadline_ns=time.monotonic_ns()+60_000_000_000);c['managedDrain']=normal;c['nativeExport']=c['native'].closed_export or c['native'].export_closed(c['resources'],deadline_ns=time.monotonic_ns()+60_000_000_000)
  inp=c['native'].latest['input'];need(inp['closed']is True and inp['configured']is False and inp['pending']is False and inp['journal']['durablyDrained']is True,'SOURCE_NATIVE_NO_INPUT_BEFORE_FLIGHT_MONITOR_CLOSE');monitor=c['monitor'].close();need(monitor.get('durablyDrained')is True,'GENUINE_FLIGHT_MONITOR_DRAIN');c['monitorClosed']=True;c['flightMonitorClosure']=monitor;c['deliveryStartedNs']=time.monotonic_ns();c['deliveryDeadlineNs']=min(self.owner_deadline,self.campaign.deadline_ns,c['deliveryStartedNs']+300_000_000_000);c['phase']='RAW_DRAINED_EXPORT_ALLOWED';c['writer'].delivery_check=self.delivery_check;self.event('FLIGHT_DRAINED_DELIVERY_PHASE_STARTED',{'startedHostNs':c['deliveryStartedNs'],'deadlineHostNs':c['deliveryDeadlineNs'],'originalFlightSeconds':c['plannedSeconds'],'monitorDurablyDrained':True,'deliveryIsNotFlightDuration':True});c['rawExport']=c['writer'].register_closed_raw(c['resources'],c['native']);c['native'].raw_export_reference=c['rawExport'];self.event('SOURCE_RAW_DRAINED_EXPORT_ALLOWED',c['rawExport']);return c['rawExport']
 def delivery_check(self):
  c=self.case;self.check_deadline();need(c is not None and c['phase']=='RAW_DRAINED_EXPORT_ALLOWED'and c['monitorClosed']and c['managedDrain']and c['deliveryDeadlineNs']is not None and time.monotonic_ns()<c['deliveryDeadlineNs'],'SOURCE_BOUNDED_DELIVERY_PHASE300S');self.budget.require_real_actor();self.health();inp=c['native'].latest['input'];need(inp['closed']is True and inp['configured']is False and inp['pending']is False,'SOURCE_DELIVERY_NATIVE_INPUT_REMAINS_CLOSED');need(c['companion']is not None and c['companion'].process.poll()is None,'DELIVERY_COMPANION_ALIVE');c['companion'].output.check();return {'phase':'CLOSED_FLIGHT_BOUNDED_DELIVERY','flightAcceptance':False,'originalFlightGuardUnchanged':True}

 def close_case(self,product_seal):
  c=self.case
  if c['phase']!='RAW_DRAINED_EXPORT_ALLOWED':self.drain_flight(product_seal)
  normal=c['managedDrain'];c['admissionRevoked']=True;boundary=c['writer'].begin_managed_close();need(boundary.get('originalDataFrameDrained')is True,'CASE_MANAGED_CLOSE_ORIGINAL_DATA_DRAIN');c['normalDrainBoundary']=boundary;c['nativeDrainClosure']=c['native'].close();self.budget.begin_normal_drain(self)
  if c['companion']is not None:
   job=c['companion'];child=OwnedChild('product',job.process,list(job.process.args),job.started,'','');stop_owned(child,deadline_ns=time.monotonic_ns()+25_000_000_000);job.wait(time.monotonic_ns()+5_000_000_000)
  self.close_interval();writer=c['writer'].close();require_normal_writer_close(c['writer'],writer);native=c['nativeDrainClosure'];monitor=c.get('flightMonitorClosure')or c['monitor'].close();c['closed']=True;c['phase']='DRAINED';result={'status':'CASE_MANAGED_CLOSED_AWAITING_INDEPENDENT_ACCEPTANCE','resources':normal,'writer':writer,'native':native,'monitor':monitor,'flightAcceptance':False};self.write('case-'+c['context']['run']+'-closure.json',result);return result
 def close_native_only(self):
  """No AP exists: positive native/source closure, never a flight drain."""
  c=self.case;need(c is not None and not c['APStarted']and not c['resources'].children and c['phase']=='NATIVE_UI_READY','NATIVE_ONLY_NO_AP_DAG')
  need(c.get('archiveProofRef17')is not None and c.get('nativeCryptoProof')is not None,'FULL_NATIVE_COLD_PROOFS_BEFORE_CLOSE')
  inp=c['native'].latest['input'];need(inp['closed']is True and inp['configured']is False and inp['pending']is False and inp['failed']is False and inp['workerTerminated']is True and inp['journal']['durablyDrained']is True,'ORIGINAL_UNUSED_ACTOR_CLOSED')
  job=c['companion'];need(job is not None,'OWNED_NATIVE_UI_HOST')
  c['admissionRevoked']=True;boundary=c['writer'].begin_managed_close();need(boundary.get('commandAdmissionClosed')is True and boundary.get('originalDataFrameDrained')is True and boundary.get('inflight')is None,'NATIVE_MANAGED_CLOSE_NO_PENDING_WRITER_COMMIT');c['normalDrainBoundary']=boundary;native=c['native'].close();self.budget.begin_normal_drain(self)
  physical=stop_owned(OwnedChild('product',job.process,list(job.process.args),job.started,'',''),deadline_ns=time.monotonic_ns()+25_000_000_000);job.wait(time.monotonic_ns()+5_000_000_000)
  c['companion']=None;writer=c['writer'].close();require_normal_writer_close(c['writer'],writer);scene=c['resources'].close_scene();monitor=c['monitor'].close();c['monitorClosed']=True
  need(monitor.get('durablyDrained')is True,'NATIVE_MONITOR_NORMAL_DRAIN');c['closed']=True;c['phase']='NATIVE_MANAGED_CLOSED';c['admissionRevoked']=True
  result={'status':'NATIVE_ONLY_MANAGED_CLOSED_AWAITING_INDEPENDENT_ACCEPTANCE','companion':physical,'writer':writer,'scene':scene,'native':native,'monitor':monitor,'APStarted':False,'APGroundProven':False,'flightAcceptance':False,'authorityRestored':False}
  from .navigation08 import export_into
  result=export_into(result,c['device'])
  self.write('native17-case-closure.json',result);return result
 def close_maintenance(self):
  """Cold administration accepts positive no-monitor-actor closure only.
  This is not a normal monitor drain, AP ground proof or flight acceptance.
  """
  role_name=maintenance_role(self.root.name)
  c=self.case;need(c is not None and not c['APStarted']and not c['resources'].children and c['companion']is None,'MAINTENANCE_EXACT_OWNED_COLD_SCOPE')
  proof=c.get('maintenanceRC01')
  if role_name=='fresh-install':
   from .fresh_contract import verify_fresh_cold_close
   verify_fresh_cold_close(self,proof)
  elif role_name=='forensic':
   if type(proof)is dict and set(proof)=={'g110Recovery06'}:
    from .recovery06 import verify_capture
   elif type(proof)is dict and set(proof)=={'domainColdForensic'}:
    from .domain_forensic import verify_capture
   else:from .forensic_h13 import verify_capture
   verify_capture(self,proof)
  elif role_name in('sdk-first','sdk-second'):
   from .fresh_qualification import verify_sdk
   verify_sdk(self,proof)
  else:need(type(proof)is dict and proof.get('originalPrivateBytesConserved')is True and proof.get('pendingTransactions')==0 and proof.get('activityStarted')is False,'MAINTENANCE_COLD_ORIGINAL_PROOF')
  need(c['device'].observer.process is None or c['device'].observer.process.poll()is not None,'MAINTENANCE_NO_LIVE_NATIVE_OBSERVER')
  c['admissionRevoked']=True;boundary=c['writer'].begin_managed_close();c['normalDrainBoundary']=boundary;native=c['native'].close();self.budget.begin_normal_drain(self)
  writer=c['writer'].close();scene=c['resources'].close_scene();monitor=c['monitor'].close();m=c['monitor'];p=monitor.get('noActorProof');state=self.budget.snapshot()
  need(monitor.get('format')=='aeris-resource-monitor-closure'and type(monitor.get('version'))is int and monitor['version']==2 and monitor.get('status')=='CLOSED_NO_ACTOR_NOT_ACCEPTANCE'and monitor.get('disposition')=='NOT_STARTED_NO_ACTOR'and monitor.get('failure')is None and monitor.get('durablyDrained')is False and monitor.get('health')is None and monitor.get('guardianOriginalPrefix')is None and monitor.get('APGroundProven')is False and monitor.get('flightAcceptance')is False and monitor.get('authorityRestored')is False,'MAINTENANCE_EXACT_NO_ACTOR_DISPOSITION')
  need(type(p)is dict and p.get('startAttempted')is False and type(p.get('startAttempts'))is int and p['startAttempts']==0 and p.get('startPhase')=='NEVER_ATTEMPTED'and all(p.get(k)is True for k in('healthObjectAbsent','threadObjectAbsent','entryAbsent'))and type(p.get('monitorLeaseClaims'))is int and p['monitorLeaseClaims']==0,'MAINTENANCE_POSITIVE_NO_ACTOR_FIELDS')
  need(m._start_attempted is False and type(m._start_attempts)is int and m._start_attempts==0 and m._start_phase=='NEVER_ATTEMPTED'and m.health is None and m.thread is None and m.entry is None and m.failure is None and m.close_failure is None and m.failure_closure is None and m.done.is_set()and m.closure==monitor,'MAINTENANCE_ORIGINAL_MONITOR_NEVER_STARTED_CLOSED')
  need(p.get('originalBudgetRoot')==str(self.budget.root)and p.get('originalLedgerSourceIdentity')==state['sourceIdentity']and p.get('monitorSourceSHA256')==self.manifest['sourceSHA256']['aeris_runtime/monitor.py']and type(p.get('originalLedgerWrites'))is int and p['originalLedgerWrites']>=0 and type(state.get('writes'))is int and state['writes']>=p['originalLedgerWrites']+1 and type(p.get('constructedHostNs'))is int and type(p.get('observedHostNs'))is int and 0<=p['constructedHostNs']<=p['observedHostNs']<=time.monotonic_ns(),'MAINTENANCE_ORIGINAL_NO_ACTOR_LEDGER_SOURCE_BINDING')
  c['monitorClosed']=True;c['closed']=True;c['phase']='NATIVE_MAINTENANCE_CLOSED';c['admissionRevoked']=True
  result={'status':'SDK_ONLY_ADMINISTRATIVE_CLOSED_AWAITING_ROOT_ACCEPTANCE'if role_name in('sdk-first','sdk-second')else'NATIVE_MAINTENANCE_CLOSED_AWAITING_INDEPENDENT_ACCEPTANCE','writer':writer,'scene':scene,'native':native,'monitor':monitor,'monitorStarted':False,'monitorDurableDrainClaimed':False,'monitorDisposition':'NOT_STARTED_NO_ACTOR','activityStarted':False,'APStarted':False,'originalPrivateBytesConserved':True,'flightAcceptance':False,'authorityRestored':False};
  if role_name in('sdk-first','sdk-second'):result.update(pendingTransactions='NOT_CLAIMED_SDK_ONLY',noTransactionsCreatedByThisSDKDiagnostic=True)
  if role_name=='forensic':
   result.pop('originalPrivateBytesConserved');result.update(status='FORENSIC_COLD_CAPTURE_MANAGED_CLOSED_NOT_QUALIFICATION_NOT_G1',disposition='FORENSIC_NOT_QUALIFICATION_NOT_G1',registrySemanticsChecked=False,SDKQualificationClaimed=False,G1AcceptanceClaimed=False);c['phase']='FORENSIC_CAPTURE_MANAGED_CLOSED'
  self.write('native-maintenance-case-closure.json',result);return result
 def close_sdk_only(self):
  from .release_plan_h13 import role_for_slot
  need(role_for_slot(self.root.name)[0]in('sdk-first','sdk-second'),'SDK_ONLY_POSITIVE_CLOSE_SCOPE')
  return self.close_maintenance()
 def close_forensic_only(self):
  from .release_plan_h13 import is_role
  need(is_role(self.root.name,'forensic'),'FORENSIC_ONLY_SCOPE')
  return self.close_maintenance()
 def preserve_post_closed_failure(self,primary,trace=''):
  need(isinstance(primary,BaseException)and self.budget.metadata_phase()=='CLOSED','POST_CLOSED_ORIGINAL_PRIMARY_REQUIRED')
  existing=getattr(self,'post_closed_failure_ref',None)
  if existing is not None:
   path=self.repo/existing['path'];need(path.is_file()and not path.is_symlink()and hashlib.sha256(path.read_bytes()).hexdigest()==existing['sha256'],'POST_CLOSED_PRIOR_DIAGNOSTIC_SHA');return existing
  from importlib import import_module
  final_publisher=import_module('planning.betasimrc02.runtime-betasim25-repair02.administrative')
  ledger=self.budget.state_path;terminal=self.root/'reports/owner-terminal.json'
  need(ledger.is_file()and terminal.is_file()and not any(p.is_symlink()for p in[ledger,terminal,*ledger.parents,*terminal.parents]),'POST_CLOSED_ORIGINAL_ROOT_FILES')
  disposition='UNVERIFIED_OR_UNCERTAIN';escrow_error=None
  try:
   from .metadata_campaign import Escrow
   from .integrated_release import metadata_root,config,canonical
   local=json.loads(ledger.read_bytes());global_state,_,_=Escrow(metadata_root(),self.digest,config()).read()
   need(global_state is not None and global_state['sourceIdentity']==local['sourceIdentity'],'POST_CLOSED_GLOBAL_SOURCE_JOIN')
   terminal_sha=hashlib.sha256(terminal.read_bytes()).hexdigest();ledger_sha=hashlib.sha256(canonical(local)).hexdigest()
   committed=[row for row in global_state['history']if row['slot']==self.root.name and row['terminalSHA256']==terminal_sha and row['ledgerSHA256']==ledger_sha]
   if len(committed)==1:disposition='SOURCE_VERIFIED_COMMITTED'
   elif global_state.get('active',{}).get('slot')==self.root.name:disposition='SOURCE_VERIFIED_ACTIVE'
  except BaseException as evidence_error:escrow_error=bounded_text(type(evidence_error).__name__+':'+str(evidence_error),512)
  raw_trace=trace.encode('utf-8',errors='replace')
  value={'format':'aeris-post-local-closed-primary-failure','version':2,'candidateSHA256':self.digest,'slot':self.root.name,'rootPID':self.rootPID,'failure':final_publisher.source_failure(primary),'tracePrefix':raw_trace[:1024].decode('utf-8',errors='replace'),'traceOriginalBytes':len(raw_trace),'traceOriginalSHA256':hashlib.sha256(raw_trace).hexdigest(),'tracePrefixComplete':len(raw_trace)<=1024,'originalTraceAuthority':'SUPERVISOR_ROOT_RAW_NOT_CERTIFIED_BY_THIS_SUMMARY','localLedgerSHA256':hashlib.sha256(ledger.read_bytes()).hexdigest(),'normalTerminalSHA256':hashlib.sha256(terminal.read_bytes()).hexdigest(),'localClosedRetained':True,'escrowCommitDisposition':disposition,'escrowEvidenceError':escrow_error,'retroactiveRevocationClaimed':False,'normalAcceptanceClaimed':False,'authorityRestored':False,'automaticRetry':False,'flightAcceptance':False}
  self.post_closed_failure_ref=final_publisher.final_record_once(value);return self.post_closed_failure_ref
 def persist_ui_failure(self,value):
  if self.budget.metadata_phase()=='CLOSED':return self.preserve_post_closed_failure(sys.exception())
  self.revoke_failure_ingress(sys.exception())
  raw=encoded(value);need(len(raw)<=32768,'FINAL_UI_FAILURE32KiB');path=self.root/'reports/ui-failure-final.json';receipt=self._closure_original(path,raw);self.ui_failure_ref={'path':'reports/ui-failure-final.json','bytes':len(raw),'sha256':receipt['sha256']};return self.ui_failure_ref
 def persist_owner_error(self,trace):
  if self.budget.metadata_phase()=='CLOSED':return self.preserve_post_closed_failure(sys.exception(),trace)
  self.revoke_failure_ingress(sys.exception())
  raw=trace.encode('utf-8');prefix=raw[:16384];path=self.root/'reports/owner-error.txt';ref=self._closure_original(path,prefix);self.owner_error_ref={'path':'reports/owner-error.txt','bytes':len(prefix),'sha256':ref['sha256'],'captureComplete':len(raw)<=16384,'originalBytes':len(raw),'truncatedPrefixNotFullTrace':len(raw)>16384};return self.owner_error_ref
 def revoke_failure_ingress(self,primary=None):
  original=primary if isinstance(primary,BaseException)else sys.exception()
  if isinstance(original,BaseException)and getattr(self,'primary_failure',None)is None:self.primary_failure=original
  if self.budget is not None and self.budget.metadata_phase()!='FAILURE_DRAIN':
   need(isinstance(original,BaseException),'FAILURE_DRAIN_ORIGINAL_EXCEPTION_REQUIRED');self.budget.begin_failure_drain(original)
  if getattr(self,'disk_observer',None)is not None:self.disk_observer.retire()
  c=self.case
  if c is not None:
   c['admissionRevoked']=True;c['phase']='FAILED';c['writer'].begin_close()
  return {'admissionRevoked':True,'persistentIO':False,'flightAcceptance':False}
 def original_guardian_failure(self):
  """Read only the exact original failure file; never infer a cause from stderr."""
  path=self.root/'guardian/failure.json'
  if not path.exists()and not path.is_symlink():return None
  need(not any(p.is_symlink()for p in[path,*path.parents])and path.is_file()and path.stat().st_nlink==1 and 0<path.stat().st_size<=8192,'ORIGINAL_GUARDIAN_FAILURE_REF')
  before=path.stat();raw=path.read_bytes();after=path.stat()
  need((before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns,before.st_ctime_ns)==(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns),'ORIGINAL_GUARDIAN_FAILURE_STABLE')
  from .host_health import _strict
  value=_strict(raw);need(type(value)is dict,'ORIGINAL_GUARDIAN_FAILURE_TYPED_JOIN');failure=value.get('failure');startup=value.get('startupCaseBudget',{})
  need(type(value)is dict and type(failure)is str and 0<len(failure.encode())<=2048 and type(value.get('hostNs'))is int and value.get('APStarted')is False and type(startup)is dict and startup.get('candidateSHA256')==self.digest,'ORIGINAL_GUARDIAN_FAILURE_TYPED_JOIN')
  return {'scope':'ORIGINAL_GUARDIAN_FAILURE_FILE_NOT_NORMAL_CLOSE_OR_FLIGHT_ACCEPTANCE','ref':{'path':'guardian/failure.json','bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()},'failurePrefix':bounded_text(failure,256),'failurePrefixIsComplete':len(failure.encode())<=256,'candidateSHA256':self.digest,'originalHostNs':value['hostNs'],'flightAcceptance':False}
 def fail_case(self,primary):
  """Never blocks waiting for a person after failure. No flight command is sent."""
  if self.budget is not None and self.budget.metadata_phase()=='CLOSED':return self.preserve_post_closed_failure(primary)
  self.revoke_failure_ingress(primary);self.failure=str(primary)[:2048];c=self.case;errors=[];results={}
  def step(name,fn):
   try:results[name]=fn()
   except BaseException as error:errors.append({'step':name,'error':type(error).__name__+':'+str(error)[:512]})
  if c is not None:
   c['admissionRevoked']=True;c['phase']='FAILED';step('writer-revoke-ingress',c['writer'].begin_close)
   if c.get('uiDriver')is not None:step('preserve-final-original-ui',lambda:c['uiDriver'].persist_failure(primary))
   if c['companion']is not None and c['companion'].process is not None:
    job=c['companion'];step('stop-command-producer',lambda:stop_owned(OwnedChild('product',job.process,list(job.process.args),job.started,'',''),deadline_ns=time.monotonic_ns()+25_000_000_000));step('command-producer-EOF',lambda:job.wait(time.monotonic_ns()+5_000_000_000))
   step('interval-close',self.close_interval);step('writer-close',lambda:c['writer'].verified_closed_receipt()if c['writer'].closed and c['writer'].stage_trace.flushed else c['writer'].close())
   step('simulator-physical-disposal',lambda:dispose_resources(c['resources'],primary_failure=self.failure,admission_revoked=True,deadline_ns=time.monotonic_ns()+30_000_000_000))
   step('native-observer-close',c['native'].close);step('resource-monitor-close',lambda:c['monitor'].close_failed(primary))
  step('check-stage-diagnostic',self.persist_check_metrics)
  step('guardian-exceptional-disposal',lambda:self.close_guardian(failed=True))
  from .ipc_trace10 import flush_clients
  step('preserve-hosthealth-ipc-client',lambda:flush_clients(self.budget,self.root/'reports/hosthealth-ipc-client.bin',verify_already=True))
  if getattr(self,'disk_observer',None)is not None:
   step('host-disk-observer-stop',self.disk_observer.stop);step('preserve-host-disk-attribution',lambda:self.disk_observer.verified_flush(self.budget,self.root/'reports/host-disk-attribution.bin')if self.disk_observer.flushed else self.disk_observer.flush(self.budget,self.root/'reports/host-disk-attribution.bin'))
  from .guardian_cause11 import diagnostic
  guardian_cause=diagnostic(primary)
  if guardian_cause is None:
   try:guardian_cause=self.original_guardian_failure()
   except BaseException as error:errors.append({'step':'read-original-guardian-failure','error':type(error).__name__+':'+str(error)[:160]})
  result={'status':'FAILED_PHYSICAL_DISPOSAL_RECORDED_NOT_ACCEPTANCE','primaryFailure':self.failure,'results':results,'secondaryErrors':errors,'APGroundProven':False,'flightAcceptance':False,'normalCompletedClosureClaimed':False,'automaticRetry':False}
  terminal={'format':'aeris-product-owner-terminal','version':2,'status':result['status'],'candidateSHA256':self.digest,'primaryFailure':bounded_text(self.failure,768),'guardianCause':guardian_cause,'secondaryErrors':[{'step':e['step'],'error':bounded_text(e['error'],160)}for e in errors[:8]],'APGroundProven':False,'APStarted':False if c is None else c['APStarted'],'normalCompletedClosureClaimed':False,'flightAcceptance':False,'automaticRetry':False,'writerTraceRef':results.get('writer-close',{}).get('traceRef'),'ownerErrorRef':getattr(self,'owner_error_ref',None),'finalOriginalUIRef':getattr(self,'ui_failure_ref',None),'lastCommandRef':None if c is None else c['device'].last_command_ref,'commandRoot':None if c is None else str(c['device'].root.relative_to(self.root)),'guardianClosurePath':'guardian/closure.json','guardianProcessClosureRef':getattr(self.guardian,'failure_receipt_ref',None)if self.guardian is not None else None,'guardianProcessClosurePath':getattr(self.guardian,'failure_receipt_ref',{}).get('path','diagnostics/guardian-process/close.json')if self.guardian is not None else'diagnostics/guardian-process/close.json','cleanupSteps':[{'name':name,'returned':True}for name in results]}
  try:self.write('owner-terminal.json',terminal,closing=True)
  except BaseException as storage:primary.add_note('OWNER_TERMINAL_UNDURABLE:'+type(storage).__name__+':'+str(storage)[:256])
  try:self.budget.failure(primary,detail={'workbenchFailure':result['status'],'secondaryErrors':errors,'APGroundProven':False})
  except BaseException:pass
  return result
 def close_guardian(self,*,failed=False):
  if failed:self.revoke_failure_ingress(sys.exception())
  if self.guardian is None:return None
  cached=getattr(self,'guardian_close_result',None)
  if cached is not None:
   if not failed:
    if getattr(self,'guardian_close_failure',None)is not None:raise self.guardian_close_failure
    need(cached.get('normalSDKAndGuardianExitZero')is True and cached.get('exceptional')is False,'ALREADY_PHYSICALLY_CLOSED_NOT_NORMAL')
   return cached
  p=self.guardian.process;need(p is not None,'GUARDIAN_START_UNKNOWN')
  if getattr(self,'disk_observer',None)is not None:self.disk_observer.retire()
  if not failed:
   need(self.case is None or self.case['closed']is True,'CASE_MUST_MANAGED_CLOSE');self.health()
  if p.poll()is None:p.send_signal(signal.SIGUSR1 if failed else signal.SIGTERM)
  try:result=self.guardian.wait(time.monotonic_ns()+55_000_000_000)
  except BaseException as primary:
   if p.poll()is not None:
    self.closed=True;self.guardian_close_failure=primary;self.guardian_close_result={'physicalClose':{'pid':p.pid,'exit':p.poll(),'captureComplete':False},'physicalClosedButCaptureIncomplete':True,'exceptional':True,'flightAcceptance':False}
   raise
  self.closed=True;self.guardian_close_result={'physicalClose':result,'exceptional':failed,'flightAcceptance':False};primary=None
  if not failed:
   from .cleanup import cleanup
   from .sdk_shutdown05 import normal_close
   from .ipc_trace10 import flush_clients
   if type(result.get('exit'))is not int or result['exit']!=0:primary=RuntimeError('PRODUCT_RUNTIME_GUARDIAN_EXIT_NONZERO_NOT_NORMAL_CLOSURE:'+str(result.get('exit')))
   ops=[('normal-guardian-sdk-closure',lambda:normal_close(self.root,result,self.digest,self.manifest,spec=self.spec)),('check-metrics',self.persist_check_metrics),('preserve-hosthealth-ipc-client',lambda:flush_clients(self.budget,self.root/'reports/hosthealth-ipc-client.bin',verify_already=True))]
   if getattr(self,'disk_observer',None)is not None:ops.extend([('host-disk-stop',self.disk_observer.stop),('preserve-host-disk-attribution',lambda:self.disk_observer.verified_flush(self.budget,self.root/'reports/host-disk-attribution.bin')if self.disk_observer.flushed else self.disk_observer.flush(self.budget,self.root/'reports/host-disk-attribution.bin'))])
   primary=cleanup(primary,ops)
   if primary is None:
    from .raw_retention import retain
    def retain_guardian_console():
     proof=retain(self)
     if proof is not None:self.guardian_close_result['guardianRawConsole']=proof
    primary=cleanup(None,[('retain-raw-guardian-console',retain_guardian_console)])
  if primary is not None:self.budget.begin_failure_drain(primary);self.guardian_close_failure=primary;raise primary
  self.guardian_close_result['normalSDKAndGuardianExitZero']=not failed
  return self.guardian_close_result
