"""Explicit product-owned allocation ledger; no arbitrary path exclusion from metadata."""
from pathlib import Path
import json,time,stat,threading,os,hashlib,base64,zlib
from dataclasses import dataclass
import weakref
from contextlib import contextmanager,nullcontext
from .candidate import allocated_unique,walk_allocations,allocated_artifact_union,artifact_roots
from launcher import current_artifact_union as allocated_artifact_union
from . import policy
from .mission16 import SLOTS as NOMINAL_SLOTS
from .paths import repository,PACKAGE_ROOT
MIB=2**20
# Retired execution roles remain finite retained storage, never new launch roles.
RETAINED_ROLE_SLOTS=tuple(sorted(set(NOMINAL_SLOTS)|set(('g111', 'g201', 'g202', 'g203', 'g204', 'g301', 'g302', 'g303', 'g304', 'g401', 'g402', 'm1103', 'm1104', 'm1905', 'm2301', 'm2302', 'm2505', 'r301', 'r302'))|{'m1701','m1702','m1705','g109','m2001','m2002','m2101','m2102','m2201','m2202','m2301','m2302','g110','m2405','m3301','m3302','m3303','m5101','m5201','m5301','m5401','m5601','m5701','m5801','m5901'}))
HISTORICAL_RELEASE_NAMES=('release-rc02','release-g3-live','release-g3-reader','release-g3-merge','release-g3-life','release-g3-boot08','release-runtime-betasim25','release-runtime-betasim25-repair01','release-runtime-betasim25-repair02','release-runtime-betasim25-repair03','release-runtime-betasim25-repair04','release-runtime-betasim25-repair05','release-runtime-beta-sim-integrated02','release-runtime-beta-sim-integrated02-r2','release-runtime-artifact-storage06','release-runtime-lock-contract07','release-runtime-source-zip08','release-runtime-inventory09')
HISTORICAL_RELEASE_NAMES=(*HISTORICAL_RELEASE_NAMES,'release-runtime-native-e2e01r4')

HISTORICAL_RELEASE_NAMES=(*HISTORICAL_RELEASE_NAMES,'release-runtime-native-e2e01r2')


_FRESH_ABSENCE={}

def _absence_original(path):
 """Nearest existing directory identity plus exact absent tail, NOFOLLOW."""
 path=Path(path)
 if not path.is_absolute()or'..'in path.parts:raise ValueError('FRESH_AVD_EXACT_ABSOLUTE_PATH')
 opened=[os.open('/',os.O_RDONLY|os.O_DIRECTORY)];at=Path('/')
 try:
  for index,part in enumerate(path.parts[1:],1):
   try:fd=os.open(part,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=opened[-1])
   except FileNotFoundError:
    s=os.fstat(opened[-1]);identity=(s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_mtime_ns,s.st_ctime_ns)
    return(str(at),identity,tuple(path.parts[index:]))
   opened.append(fd);at=at/part
  raise ValueError('FRESH_AVD_ALREADY_PRESENT_NOT_ABSENCE')
 finally:
  for fd in reversed(opened):os.close(fd)

@dataclass(frozen=True)
class FreshAVDAbsenceProof:
 """Source-selected current absence DATA, never a baseline or actor permit."""
 pid:int
 root:str
 path:str
 spec_path:str
 spec_sha256:str
 candidate:str
 source:str
 role:str
 slot:str
 observed_ns:int
 original:tuple
 source_only:bool
 def check(self):
  row=_FRESH_ABSENCE.get(id(self))
  if row is None or row()is not self or self.pid!=os.getpid()or self.root!=str(repository()):raise ValueError('FRESH_AVD_GENUINE_PROCESS_PROOF')
  from .polygon_admission import current
  if current().candidate!=self.candidate:raise ValueError('FRESH_AVD_CURRENT_C0')
  from .handoff_registry import _read
  if hashlib.sha256(_read(Path(self.root)/self.spec_path,65536)).hexdigest()!=self.spec_sha256:raise ValueError('FRESH_AVD_CURRENT_SOURCE_SPEC')
  from .metadata_budget import MetadataBudget
  if current().source!=self.source:raise ValueError('FRESH_AVD_CURRENT_SOURCE')
  if _absence_original(self.path)!=self.original:raise ValueError('FRESH_AVD_ANCESTOR_OR_ABSENCE_DRIFT')
  return self
 def as_dict(self):
  return {'format':'aeris-source-selected-future-avd-absence','version':1,'path':self.path,
   'sourceIdentity':self.source,'candidateSHA256':self.candidate,'sourceSpecPath':self.spec_path,
   'sourceSpecSHA256':self.spec_sha256,'role':self.role,'slot':self.slot,
   'observedHostNs':self.observed_ns,'nearestExistingAncestor':self.original[0],
   'ancestorIdentity':list(self.original[1]),'absentComponents':list(self.original[2]),
   'currentAllocatedBytes':0,'futureGrowthOrDiskHoldDiscountBytes':0,
   'sourceOnly':self.source_only,'actorAuthorityGranted':False}

def observe_fresh_avd_absence(*, observation_role=None):
 """Exact selected new-profile absence before profile creation, read-only."""
 from .integrated_release import config,roles,bound_candidate
 from .metadata_budget import MetadataBudget
 from .pipeline_contract import require_closed_contract
 from .handoff_registry import _read,NEW_SLOTS
 v=config();rows=roles();home=repository();candidate=os.environ.get('AERIS_CANDIDATE_SHA256')
 from .polygon_admission import current, PROFILE, SLOTS
 selection=current();candidate=selection.candidate
 if v['profileHome']!=PROFILE or rows['fresh-install']['slot']!=SLOTS[0]:raise ValueError('FRESH_AVD_EXACT_NEW_PROFILE_ROLE')
 source_only=candidate=='0'*64
 if source_only:
  from .product_inputs import validate
  graph=validate()
  if os.environ.get('AERIS_CANDIDATE_DIR')!=str(home/'evidence/nativejournal17/candidates'/candidate)or(home/'evidence/nativejournal17/candidates'/candidate).exists():raise ValueError('FRESH_AVD_SOURCE_SENTINEL_ONLY')
  pins=graph['pins']
 else:
  pins={selection.spec_path:selection.spec_sha}
 spec_path=v['profileSpec'];raw=_read(home/spec_path,65536);spec_sha=hashlib.sha256(raw).hexdigest()
 if pins.get(spec_path)!=spec_sha:raise ValueError('FRESH_AVD_SELECTED_SOURCE_SPEC_PIN')
 spec=json.loads(raw);avd=Path(spec['AVD']).absolute();profile=home/v['profileHome']
 if avd!=profile/'avd/aeris-beta-m1.avd':raise ValueError('FRESH_AVD_EXACT_SELECTED_PATH')
 role=observation_role or 'fresh-install'
 if role not in tuple(rows):raise ValueError('FRESH_AVD_READONLY_ROLE')
 value=FreshAVDAbsenceProof(os.getpid(),str(home),str(avd),spec_path,spec_sha,candidate,
  selection.source,role,rows[role]['slot'],time.monotonic_ns(),_absence_original(avd),source_only or observation_role is not None)
 identity=id(value);_FRESH_ABSENCE[identity]=weakref.ref(value,lambda ref:_FRESH_ABSENCE.pop(identity,None))
 return value.check()

def audit_storage_observation(records,*,repo,active_paths,active_inodes=(),allocation_observer=None,deadline_check=None):
 """Current physical stats for exact audit-only data, never a fresh audit PASS.

The membership is source-held; actor code never imports/executes these files.
Active input overlap has priority and refuses exclusive audit classification.
"""
 if type(records)is not dict or len(records)!=33:raise ValueError('AUDIT_BOUNDARY_EXACT33')
 root=Path(repo).absolute();active=set(active_paths);active_keys=set(active_inodes)
 inodes=set();physical=logical=asof_logical=0;shapes=[]
 for name,row in sorted(records.items()):
  if deadline_check is not None:deadline_check()
  relative=Path(name)
  if type(name)is not str or relative.is_absolute()or'..'in relative.parts or type(row)is not dict:raise ValueError('AUDIT_BOUNDARY_SOURCE_PATH')
  if name in active:raise ValueError('AUDIT_BOUNDARY_ACTIVE_INPUT_OVERLAP:'+name)
  path=root/relative
  if any(q.is_symlink()for q in[path,*path.parents]):raise ValueError('AUDIT_BOUNDARY_ALIAS')
  value=path.lstat()
  if not stat.S_ISREG(value.st_mode)or value.st_nlink!=1:raise ValueError('AUDIT_BOUNDARY_REGULAR_SINGLE_LINK')
  key=(value.st_dev,value.st_ino)
  if key in active_keys or key in inodes:raise ValueError('AUDIT_BOUNDARY_ACTIVE_OR_DUPLICATE_INODE')
  inodes.add(key);physical+=value.st_blocks*512;logical+=value.st_size
  expected=row.get('logicalBytes')
  if type(expected)is not int or expected<0:raise ValueError('AUDIT_BOUNDARY_ASOF_SIZE_TYPE')
  asof_logical+=expected
  shapes.append({'path':name,'logicalBytes':value.st_size,'allocatedBytes':value.st_blocks*512,'sizeMatchesAsOf':value.st_size==expected})
  if allocation_observer is not None:allocation_observer(str(path),value)
 return {'format':'aeris-offline-audit-storage-observation','version':1,'listedFiles':33,
  'allocatedUniqueBytes':physical,'logicalBytes':logical,'asOfLogicalBytes':asof_logical,
  'hashFreshness':'AS_OF_OFFLINE_AUDIT_RECEIPT_NOT_CURRENT_TARGET_HASH_VERIFICATION',
  'physicalScope':'CURRENT_STAT_OF_EXACT33_NOT_ALL_HISTORICAL_RESEARCH',
  'activeInputsExcluded':False,'executionAuthority':False,'files':shapes}

def artifact_read_owner(path,value,*,registered,roots):
 """Charge an input to its already counted artifact inode."""
 path=Path(path).absolute()
 if not any(path.is_relative_to(root)for root in roots):return False
 identity=lambda v:(v.st_dev,v.st_ino,v.st_mode,v.st_nlink,v.st_size,v.st_blocks,v.st_mtime_ns,v.st_ctime_ns)
 if path not in registered:raise ValueError('ARTIFACT_READ_NOT_REGISTERED_IN_SAME_CUT')
 if not stat.S_ISREG(value.st_mode) or any(q.is_symlink() for q in (path,*path.parents)):
  raise ValueError('ARTIFACT_READ_ORIGINAL_NO_ALIAS_OR_HARDLINK')
 if value.st_nlink!=1:
  from .product_inputs import R1_GRAPH, R1_GRAPH_SHA
  repo=repository()
  cas=repo/'evidence/nativejournal17/candidates/objects'/R1_GRAPH_SHA
  if path!=repo/R1_GRAPH or value.st_mode&0o222 or registered.get(cas)!=identity(value):
   raise ValueError('ARTIFACT_READ_ORIGINAL_NO_ALIAS_OR_HARDLINK')
  if identity(cas.lstat())!=identity(value):
   raise ValueError('R2_BASE_GRAPH_CAS_DRIFT')
 if identity(value)!=registered[path]or identity(path.lstat())!=registered[path]:raise ValueError('ARTIFACT_READ_ORIGINAL_CHANGED_SINCE_UNION')
 return True


def release_root_contract(*,deep=False):
 """One finite source-held namespace; deep originals checked only before actors.
 Hot Inventory does not read Escrow or take its global lock.
 """
 from .integrated_release import config
 repo=repository();v=config();scope=repo/'evidence/betarc01';selected=repo/v['metadataRoot'];held=v['retainedStartupFailure']
 def need(ok,name):
  if not ok:raise ValueError('BOOT08_NAMESPACE_'+name)
 need(type(held)is dict and set(held)=={'releaseRoot','slot','candidateSHA256','candidateManifest','finalReport','releaseFiles'},'RETAINED_SCHEMA')
 need(held['releaseRoot']=='evidence/betarc01/release-g3-meta101'and held['slot']=='m3201'and held['candidateSHA256']=='e5f114f0379935dd4828e94425cd60bf2a4fd8749f6778d67015730272f2b2b2','EXACT_RETAINED_SOURCE')
 retained=repo/held['releaseRoot'];need(selected.parent==scope and retained.parent==scope and selected.name!=retained.name and selected.name not in HISTORICAL_RELEASE_NAMES,'EXACT_SELECTED_ROOT')
 from .failed_owner import proof as failed_proof
 from .failed_owner import failure_chain
 failures=[r['proof']for r in failure_chain()];failed_slots=tuple(p['slot']for p in failures);need(failed_slots==('m6801','m7001')and all(p['ledgerPath']=='evidence/betarc01/'+p['slot']+'/metadata-budget/metadata-ledger.json'and p['refundBytes']==0 for p in failures),'DECLARED_RETAINED_CURRENT_FAILURE')
 result={'selected':selected.name,'retained':retained.name,'retainedSlot':held['slot'],'retainedCurrentFailureSlots':failed_slots,'allowedReleaseNames':[*HISTORICAL_RELEASE_NAMES,retained.name,selected.name],'actualBytesRemainCurrentMetadata':True,'executionAuthority':False}
 if not deep:return result
 def read(path,maximum):
  need(not any(q.is_symlink()for q in[path,*path.parents])and path.is_file()and path.stat().st_size<=maximum,'ORIGINAL_REGULAR_BOUND');return path.read_bytes()
 def ref(row,maximum):
  need(type(row)is dict and set(row)=={'path','sha256'}and type(row['path'])is str and not Path(row['path']).is_absolute()and'..'not in Path(row['path']).parts,'SOURCE_REF');raw=read(repo/row['path'],maximum);need(hashlib.sha256(raw).hexdigest()==row['sha256'],'SOURCE_REF_SHA');return raw
 manifest=json.loads(ref(held['candidateManifest'],2*2**20));need((repo/held['candidateManifest']['path']).parent.name==held['candidateSHA256'],'C0_CANDIDATE_PATH')
 canonical=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode()
 need(hashlib.sha256(canonical(manifest)).hexdigest()==held['candidateSHA256'],'C0_CANDIDATE_IDENTITY')
 candidate=(repo/held['candidateManifest']['path']).parent
 need(len(manifest['sourceSHA256'])==182 and len(manifest['productInputClosure']['pins'])==325,'C0_EXACT_SOURCE_PIN_COUNTS')
 need(manifest['productSourceSHA256']==manifest['productInputClosure']['pins'],'C0_PRODUCT_GRAPH_EQUALITY')
 # Historical source/body completeness belongs to the separate offline audit.
 # The immutable manifest is enough to derive the original failed identity;
 # current failed ownership and every retained slot byte are still checked.
 old_plan_sha=manifest['sourceSHA256']['aeris_runtime/assets/integrated-release.json']
 for q in retained.rglob('*'):need(not q.is_symlink(),'RETAINED_RELEASE_ALIAS')
 expected=held['releaseFiles'];actual={str(q.relative_to(repo)):hashlib.sha256(read(q,16384)).hexdigest()for q in retained.rglob('*')if q.is_file()}
 need(actual==expected and all(n.startswith(held['releaseRoot']+'/')for n in expected),'RETAINED_RELEASE_MEMBERSHIP_SHA')
 state_names=sorted(n for n in expected if Path(n).name.startswith('state-'))
 need(len(state_names)==2,'RETAINED_FAILED_EXACT_TWO_STATES')
 previous='0'*64;old=None
 for index,name in enumerate(state_names):
  raw=read(repo/name,16384);value=json.loads(raw);marker=json.loads(read(retained/f'committed-{index:04d}.json',4096))
  need(Path(name).name==f'state-{index:04d}.json'and value['sequence']==index and value['previousSHA256']==previous,'RETAINED_FAILED_ORIGINAL_CHAIN')
  previous=hashlib.sha256(raw).hexdigest()
  need(marker=={'sequence':index,'snapshotSHA256':previous}and value['release']==held['candidateSHA256']and value['planSHA256']==old_plan_sha,'RETAINED_FAILED_ORIGINAL_MANIFEST_JOIN')
  old=value
 rows={str(Path(*Path(n).parts[1:])):h for n,h in manifest['sourceSHA256'].items()if Path(n).suffix in ('.py','.json','.txt')}
 old_source=hashlib.sha256((json.dumps(rows,sort_keys=True,separators=(',',':'),ensure_ascii=False)+'\n').encode()).hexdigest()
 need(old is not None and old['sourceIdentity']==old_source and old['active']['sourceIdentity']==old_source and old['completed']==0 and old['active']['slot']==held['slot']and old['history']==[],'RETAINED_FAILED_ESCROW_NOT_CREDIT')
 report=json.loads(ref(held['finalReport'],65536))
 for pid,disposition in report['ownedPIDsAfter'].items():
  need(disposition=='ABSENT'and pid.isdecimal(),'OLD_PRODUCER_OBSERVATION')
  if prior_boot_source(int(pid),repo/held['finalReport']['path'],held['finalReport']['sha256']):continue
  try:os.kill(int(pid),0)
  except ProcessLookupError:pass
  else:raise ValueError('BOOT08_NAMESPACE_OLD_PRODUCER_PRESENT')
 fp=report['failedSlotFingerprint'];need(fp['codec']=='GZIP_BASE64_EXACT_PATH_SHA_MAP'and fp['files']==22,'RETAINED_SLOT_FINGERPRINT')
 decoder=zlib.decompressobj(16+zlib.MAX_WBITS);raw=decoder.decompress(base64.b64decode(fp['gzipBase64'],validate=True),65537)
 need(len(raw)<=65536 and decoder.eof and not decoder.unused_data and hashlib.sha256(raw).hexdigest()==fp['mapSHA256'],'RETAINED_SLOT_MAP_BOUND_SHA');mapping=json.loads(raw)
 need(len(mapping)==22 and all(n.startswith('evidence/betarc01/m3201/')for n in mapping),'RETAINED_SLOT_MAP_SCOPE')
 for name,h in mapping.items():need(hashlib.sha256(read(repo/name,2**20)).hexdigest()==h,'RETAINED_SLOT_SHA')
 slotroot=scope/held['slot'];names=set();directories=set();expected_dirs=set()
 for name in mapping:
  for parent in(repo/name).parents:
   if parent==slotroot:break
   need(parent.is_relative_to(slotroot),'RETAINED_SLOT_PARENT');expected_dirs.add(str(parent.relative_to(repo)))
 for q in slotroot.rglob('*'):
  need(not q.is_symlink(),'RETAINED_SLOT_ALIAS')
  if q.is_file():names.add(str(q.relative_to(repo)))
  elif q.is_dir():directories.add(str(q.relative_to(repo)))
  else:raise ValueError('BOOT08_NAMESPACE_RETAINED_SLOT_MEMBER_TYPE')
 need(names==set(mapping)and directories==expected_dirs,'RETAINED_SLOT_MEMBERSHIP')
 if selected.exists():
  from .metadata_campaign import Escrow
  from .integrated_release import bound_candidate
  from .metadata_budget import MetadataBudget
  _,digest,_=bound_candidate();current,_,_=Escrow(selected,digest,v).read()
  need(current is not None and current['sourceIdentity']==MetadataBudget.source_identity(None),'SELECTED_ESCROW_CURRENT_SOURCE')
 return {**result,'retainedSourceManifestEntries':182,'retainedProductManifestEntries':325,
  'historicalSourceFreshness':'AS_OF_OFFLINE_AUDIT_RECEIPT_NOT_CURRENT_TARGET_VERIFICATION',
  'currentRetainedOwnershipAndSlotBytesVerified':True,'historicalFailureStillUnresolved':True,'quotaCreditGranted':False}

def verify_retained_startup_failure():return release_root_contract(deep=True)

class Inventory:
 def __init__(self,evidence,planning,avd,avd_baseline,*,native=None,artifact_root=None,preview=False):
  self.freshAVDAbsence=avd_baseline if type(avd_baseline)is FreshAVDAbsenceProof else None
  if self.freshAVDAbsence is not None:
   proof=self.freshAVDAbsence.check()
   if not preview or Path(avd).absolute()!=Path(proof.path)or Path(evidence).absolute()!=repository()/'evidence/betarc01'/proof.slot:raise ValueError('FRESH_AVD_EXACT_INITIAL_PREACTOR_INVENTORY')
   # Internal zero counters describe proved absence of future storage only.
   # No original baseline is asserted or persisted, and no hold is lowered.
   avd_baseline={'format':'aeris-runtime-avd-baseline','version':1,'path':proof.path,'allocatedBytes':0,'observedHostNs':proof.observed_ns,'growthPolicy':'SUM_POSITIVE_PER_PATH_DEVICE_INODE_NO_CONTRACTION_OFFSET','fileAllocations':{}}
  self._scan_local=threading.local();self.evidence=Path(evidence).resolve();self.planning=Path(planning).resolve();self.avd=Path(avd).resolve();self.native=native;self.baselinePersisted=not isinstance(avd_baseline,dict);self.baseline=dict(avd_baseline)if isinstance(avd_baseline,dict)else json.loads(Path(avd_baseline).read_bytes())
  from .history_storage import history_roots
  self.history=history_roots(self.evidence.parent)
  self.preview=preview
  if preview and(not isinstance(avd_baseline,dict)or self.evidence.exists()or self.evidence.parent!=repository()/'evidence/betarc01'or self.evidence.name not in __import__('aeris_runtime.polygon_admission',fromlist=['SLOTS']).SLOTS):raise ValueError('IPC10_PREVIEW_NO_EXISTING_SLOT')
  from .product_inputs import CONTRACT,safe
  selected=json.loads(CONTRACT.read_bytes());self.selected_input_names=tuple(safe(x)for x in selected['pins']);
  if not 0<len(self.selected_input_names)<=1024:raise ValueError('RC01_FINITE_SELECTED_INPUT_GRAPH')
  self.artifact_root=self.evidence/'candidates'if artifact_root is None else Path(artifact_root).resolve()
  if artifact_root is not None:
   selected=Path(os.environ.get('AERIS_CANDIDATE_DIR','')).resolve()
   archive=os.environ.get('AERIS_CANDIDATE_ARCHIVE')
   if archive:
    from .runtime_zip import archive_identity
    from polygon_capsule import BASE
    if Path(archive)!=archive_identity() or selected.name!=BASE:raise ValueError('EXACT_ARCHIVE_AND_ARTIFACT_PATHS')
   if not os.environ.get('AERIS_CANDIDATE_DIR')or self.artifact_root!=selected.parent or self.artifact_root!=repository()/'evidence/nativejournal17/candidates':raise ValueError('EXACT_SELECTED_PARENT_ARTIFACT_SCOPE')
  if self.baseline.get('format')!='aeris-runtime-avd-baseline' or type(self.baseline.get('version'))is not int or self.baseline['version']!=1 or self.baseline.get('path')!=str(self.avd) or type(self.baseline.get('allocatedBytes'))is not int or self.baseline['allocatedBytes']<0 or type(self.baseline.get('observedHostNs'))is not int or not 0<=self.baseline['observedHostNs']<=time.monotonic_ns() or self.baseline.get('growthPolicy')!='SUM_POSITIVE_PER_PATH_DEVICE_INODE_NO_CONTRACTION_OFFSET' or type(self.baseline.get('fileAllocations'))is not dict:raise ValueError('FRESH_ACTUAL_AVD_BASELINE')
  for name,row in self.baseline['fileAllocations'].items():
   if Path(name).is_absolute() or '..'in Path(name).parts or set(row)!={'device','inode','allocatedBytes'} or any(type(v)is not int or v<0 for v in row.values()):raise ValueError('AVD_PER_PATH_BASELINE_TYPE')
  if sum(x['allocatedBytes']for x in self.baseline['fileAllocations'].values())!=self.baseline['allocatedBytes']:raise ValueError('AVD_BASELINE_TOTAL')
 @contextmanager
 def publication_snapshot(self,token,deadline):
  from .metadata_budget import _Publication
  if type(token)is not _Publication or type(deadline)is not int:raise ValueError('EXACT_INVENTORY_PUBLICATION_CAPABILITY')
  token.check(self,deadline);previous=getattr(self._scan_local,'context',None);self._scan_local.context=(token,deadline)
  primary=None
  try:yield
  except BaseException as error:primary=error;raise
  finally:
   try:token.check(self,deadline)
   except BaseException as secondary:
    if primary is None:raise
    primary.add_note('INVENTORY_EXIT_SECONDARY:'+type(secondary).__name__+':'+str(secondary)[:192])
   finally:self._scan_local.context=previous
 @contextmanager
 def live_snapshot(self,budget,deadline,current_publication):
  from .metadata_budget import MetadataBudget
  if type(budget)is not MetadataBudget or budget.evidence!=self.evidence or self.preview or type(deadline)is not int or getattr(self._scan_local,'context',None)is not None:raise ValueError('EXACT_LIVE_CENSUS_SCOPE')
  self._scan_local.context=(None,deadline)
  self._scan_local.current_publication=current_publication
  try:yield
  finally:
   self._scan_local.context=None
   self._scan_local.current_publication=None
 def _check_scan_deadline(self):
  context=getattr(self._scan_local,'context',None)
  if context is None:return
  token,deadline=context
  if token is not None:token.fast_check(deadline)
  elif time.monotonic_ns()>=deadline:raise TimeoutError('PUBLICATION_TOTAL_DEADLINE')
 def _registered_domains(self,tree):
  raw_roots=set();export_candidates=set()
  registered=set()
  receipts=tree.glob('campaign-attempt-01-case-0[12].json')if tree.name in NOMINAL_SLOTS else(tree/'attempts').glob('attempt-*-cases/case-*.json')
  from .raw_retention import case_receipts,validate_case_receipt
  for receipt in case_receipts(tree,receipts):
   self._check_scan_deadline()
   if receipt.is_symlink()or not receipt.is_file()or receipt.stat().st_size>32768:raise ValueError('STORAGE_CASE_RECEIPT_BOUND')
   value=json.loads(receipt.read_bytes());validate_case_receipt(tree,receipt,value);run=value['context']['run']
   if type(run)is not str or Path(run).name!=run or run in ('.','..'):raise ValueError('STORAGE_REGISTERED_RUN')
   registered.add(run)
  cases=tree/'sessions'
  if cases.exists():
   for case in cases.iterdir():
    self._check_scan_deadline()
    if case.is_symlink()or not case.is_dir():raise ValueError('OWNED_SESSION_ROOT_TYPE')
    if case.name not in registered:continue
    for directory in(case/'raw',case/'simulation/AP-state'):
     if directory.is_symlink()or directory.parent.is_symlink():raise ValueError('REGISTERED_RAW_ROOT_SYMLINK')
     raw_roots.add(directory)
    for filename in ('native-closed.tar','native-restart-metadata.tar','native-original-before-quarantine.tar','product-full-raw.tar.gz','native-journal17-after-migration.tar','native-journal17-after-first-close.tar'):
     export_candidates.add(case/filename)
  return raw_roots,export_candidates
 def cold_control_snapshot(self,paths):
  if getattr(self._scan_local,'context',None)is not None or getattr(self._scan_local,'cold_paths',None)is not None:raise ValueError('COLD_CONTROL_NO_LIVE_OR_REENTRY')
  if type(paths)is not tuple or not 0<len(paths)<=256 or len(set(paths))!=len(paths)or any(type(x)is not str or not Path(x).is_absolute()for x in paths):raise ValueError('COLD_CONTROL_EXACT_PATHS')
  self._scan_local.cold_paths=frozenset(paths);self._scan_local.cold_members={}
  try:
   result=self();return {**result,'metadataOriginals':dict(self._scan_local.cold_members)}
  finally:self._scan_local.cold_paths=None;self._scan_local.cold_members=None
 def __call__(self):
  self._check_scan_deadline()
  if self.freshAVDAbsence is not None:self.freshAVDAbsence.check()
  for root in self.history:
   if root.is_symlink()or not root.is_dir():raise ValueError('HISTORY_MISSING_OR_ALIAS')
  retained_roots=tuple(self.history)+tuple(self.evidence.parent/n for n in RETAINED_ROLE_SLOTS if n!=self.evidence.name and ((self.evidence.parent/n).exists()or(self.evidence.parent/n).is_symlink()))
  if any(q.is_symlink()or not q.is_dir()for q in retained_roots):raise ValueError('FINITE_RETAINED_STORAGE_ROOT_TYPE')
  owned=(self.evidence,*retained_roots)
  raw=set();exports=set()
  # Exact original domains and independent inode sets, one fd-relative walk.
  metadata=0;seen=set();artifact_registered={};selected_artifact_bytes=0;selected_artifact_seen=set();physical_seen=set();task_seen=set();all_storage_physical=0;task_tree_bytes=0;artifact=0;artifact_seen=set();export_sizes={};history_metadata=0;history_physical=0;raw_physical=0;history_raw_physical=0;history_export_sizes={};history_metadata_seen=set();history_physical_seen=set();history_raw_seen=set();candidate_root=str(self.artifact_root);candidate_prefix=candidate_root+os.sep
  # Finite task prelude inputs (passive probe, gates and Root receipts) are
  # actual metadata, even though they are outside the current case's s01 tree.
  prelude=self.evidence.parent
  preludes,namespace,release_names=declared_prelude_roots(prelude,self.history)
  from .integrated_release import enabled,config
  shared_names=({s['slot']for s in config()['steps']}|{'m3301','m3302','m3303'})if enabled()else set()
  shared_roots={self.evidence.parent/n for n in shared_names}
  current_publication=getattr(self._scan_local,'current_publication',None)
  # The exact companion-gate diagnostic tree is current metadata, never
  # a historical-storage discount or an uncharged external evidence pool.
  gate_metadata=repository()/'evidence/betasim-g3-gate'
  gate_roots=()
  if gate_metadata.exists()or gate_metadata.is_symlink():
   if any(q.is_symlink()for q in[gate_metadata,*gate_metadata.parents])or not gate_metadata.is_dir():raise ValueError('G3_GATE_METADATA_ROOT_TYPE')
   gate_roots=(gate_metadata,)
  reader_metadata=repository()/'evidence/betasim-g3-reader'
  if reader_metadata.exists()or reader_metadata.is_symlink():
   if any(q.is_symlink()for q in[reader_metadata,*reader_metadata.parents])or not reader_metadata.is_dir():raise ValueError('READER_METADATA_ROOT_TYPE')
   gate_roots=(*gate_roots,reader_metadata)
  command_metadata=repository()/'evidence/betasim-g3-command'
  if command_metadata.exists()or command_metadata.is_symlink():
   if any(q.is_symlink()for q in[command_metadata,*command_metadata.parents])or not command_metadata.is_dir():raise ValueError('COMMAND_METADATA_ROOT_TYPE')
   gate_roots=(*gate_roots,command_metadata)
  life_metadata=repository()/'evidence/betasim-g3-life'
  if life_metadata.exists()or life_metadata.is_symlink():
   if any(q.is_symlink()for q in[life_metadata,*life_metadata.parents])or not life_metadata.is_dir():raise ValueError('LIFE_METADATA_ROOT_TYPE')
   gate_roots=(*gate_roots,life_metadata)
  for root in(self.evidence,*retained_roots,self.planning,*preludes,*gate_roots):
   if root==self.evidence and self.preview and not root.exists():continue
   publication=current_publication() if root==self.evidence and current_publication is not None else nullcontext()
   with publication:
    raw_roots,export_candidates=self._registered_domains(root) if root in owned else ((),())
    from .sdk_raw_console import registered_file
    sdk_raw=registered_file(root)if root in owned else None
    sdk_raw_exact=set()if sdk_raw is None else{str(sdk_raw),str(sdk_raw.parent)}
    raw_prefixes=tuple(str(path)+os.sep for path in raw_roots);export_names={str(path)for path in export_candidates}
    root_name=str(root);evidence_tree=root==self.evidence;historical=root in retained_roots;separate_history=historical and root not in shared_roots
    def visit(name,value):
     nonlocal metadata,task_tree_bytes,artifact,history_metadata,history_physical,raw_physical,history_raw_physical,all_storage_physical
     key=(value.st_dev,value.st_ino);physical=value.st_blocks*512
     if key not in physical_seen:physical_seen.add(key);all_storage_physical+=physical
     if historical:
      if key not in history_physical_seen:history_physical_seen.add(key);history_physical+=physical
     elif key not in task_seen:task_seen.add(key);task_tree_bytes+=physical
     is_candidate=name==candidate_root or name.startswith(candidate_prefix)
     if evidence_tree and is_candidate and key not in artifact_seen:artifact_seen.add(key);artifact+=physical
     if(name==root_name and stat.S_ISDIR(value.st_mode))or not stat.S_ISREG(value.st_mode):return
     if name in sdk_raw_exact or raw_prefixes and name.startswith(raw_prefixes):
      if historical:
       if key not in history_raw_seen:history_raw_seen.add(key);history_raw_physical+=physical
      else:
       if name not in raw:raw_physical+=physical
       raw.add(name)
      return
     if name in export_names:
      if historical:history_export_sizes[name]=value.st_size
      else:exports.add(name);export_sizes[name]=value.st_size
      return
     if separate_history:
      if key not in history_metadata_seen:history_metadata_seen.add(key);history_metadata+=physical
      return
     if is_candidate:return
     if key not in seen:
      seen.add(key);metadata+=physical
     if name in(getattr(self._scan_local,'cold_paths',None)or()):
      self._scan_local.cold_members[name]=(value.st_dev,value.st_ino,value.st_mode,value.st_nlink,value.st_size,value.st_blocks,value.st_mtime_ns,value.st_ctime_ns)
    walk_allocations(root_name,visit,deadline_check=self._check_scan_deadline,symlink_error='ALLOCATION_LEDGER_SYMLINK')
  def artifact_physical_visit(name,value):
   nonlocal task_tree_bytes,all_storage_physical
   if stat.S_ISREG(value.st_mode):artifact_registered[Path(name)]=(value.st_dev,value.st_ino,value.st_mode,value.st_nlink,value.st_size,value.st_blocks,value.st_mtime_ns,value.st_ctime_ns)
   key=(value.st_dev,value.st_ino)
   if key not in physical_seen:physical_seen.add(key);all_storage_physical+=value.st_blocks*512
   if key not in task_seen:task_seen.add(key);task_tree_bytes+=value.st_blocks*512
  if not self.artifact_root.is_relative_to(self.evidence)or len(artifact_roots(self.artifact_root))>1:
   artifact=allocated_artifact_union(self.artifact_root,deadline_check=self._check_scan_deadline,allocation_observer=artifact_physical_visit)
  source_roots=('aeris_runtime','native/mission-runtime','native/betasim-integrated01','native/betasim-application09')
  source_bytes=0;external_bytes=0;active_input_names=set(self.selected_input_names)
  def source_visit(name,value):
   nonlocal source_bytes,metadata,task_tree_bytes,all_storage_physical
   key=(value.st_dev,value.st_ino)
   if stat.S_ISREG(value.st_mode):
    active_input_names.add(str(Path(name).relative_to(repository())))
    if key not in physical_seen:physical_seen.add(key);all_storage_physical+=value.st_blocks*512
    if key not in task_seen:task_seen.add(key);task_tree_bytes+=value.st_blocks*512
    if key not in seen:seen.add(key);source_bytes+=value.st_blocks*512;metadata+=value.st_blocks*512
  for name in source_roots:
   walk_allocations(repository()/name,source_visit,deadline_check=self._check_scan_deadline,symlink_error='IPC10_SOURCE_ALIAS')
  from .input_roles10 import inputs
  for row in inputs(verify_hashes=True,deadline_check=self._check_scan_deadline):
   active_input_names.add(row['path'])
   path=repository()/row['path'];value=path.lstat();key=(value.st_dev,value.st_ino)
   if key not in physical_seen:physical_seen.add(key);all_storage_physical+=value.st_blocks*512
   if key not in task_seen:task_seen.add(key);task_tree_bytes+=value.st_blocks*512
   if key in seen:continue
   seen.add(key)
   if row['role']=='METADATA_SOURCE_TEXT':source_bytes+=value.st_blocks*512;metadata+=value.st_blocks*512
   else:external_bytes+=value.st_blocks*512
  # Every additional selected read-only input remains in the actual metadata
  # domain unless its exact existing152 role already classified it. Merely
  # moving active planning cannot hide selected old helper/source bytes.
  selected_extra_bytes=0;registered_roots=tuple(Path(r).absolute()for r in artifact_roots(self.artifact_root))
  for name in self.selected_input_names:
   self._check_scan_deadline();path=repository()/name;value=path.lstat();key=(value.st_dev,value.st_ino)
   if not stat.S_ISREG(value.st_mode)or path.is_symlink():raise ValueError('RC01_SELECTED_INPUT_REGULAR_NO_SYMLINK')
   if artifact_read_owner(path,value,registered=artifact_registered,roots=registered_roots):
    if key not in selected_artifact_seen:selected_artifact_seen.add(key);selected_artifact_bytes+=value.st_blocks*512
    continue
   if key not in physical_seen:physical_seen.add(key);all_storage_physical+=value.st_blocks*512
   if key not in task_seen:task_seen.add(key);task_tree_bytes+=value.st_blocks*512
   if key in seen:continue
   seen.add(key);physical=value.st_blocks*512;metadata+=physical;source_bytes+=physical;selected_extra_bytes+=physical
  # This exact list ceased being executable/decision inputs. Merely renaming
  # an active path or matching its digest cannot remove it from runtime cost.
  from .audit_receipt import boundary_contract
  boundary=boundary_contract()
  def audit_physical_visit(name,value):
   nonlocal task_tree_bytes,all_storage_physical
   key=(value.st_dev,value.st_ino)
   if key not in physical_seen:physical_seen.add(key);all_storage_physical+=value.st_blocks*512
   if key not in task_seen:task_seen.add(key);task_tree_bytes+=value.st_blocks*512
  audit_storage=audit_storage_observation(boundary['auditOnlyInputs'],repo=repository(),active_paths=active_input_names,
   active_inodes=seen,allocation_observer=audit_physical_visit,deadline_check=self._check_scan_deadline)
  current={}if self.freshAVDAbsence is not None else avd_allocations(self.avd,deadline_check=self._check_scan_deadline);growth=sum(max(0,row['allocatedBytes']-self.baseline['fileAllocations'][name]['allocatedBytes'])if name in self.baseline['fileAllocations']and all(row[k]==self.baseline['fileAllocations'][name][k]for k in('device','inode'))else row['allocatedBytes']for name,row in current.items())
  latest=self.native.latest if self.native is not None else None;state={}if latest is None else latest.get('state',{});j=state.get('native',{}).get('journal',{});workspace=state.get('checkpoint',{})
  product=latest is not None and latest.get('format')=='aeris-betasim-native-status'
  product_inventory={}if not product else latest.get('inventory',{})
  complete_product=product and product_inventory.get('scope')=='PRIVATE_FILES_ONLY_NOT_WHOLE_APP_DATA_DIR'
  physical=j.get('physicalSegmentBytes');logical=j.get('logicalBytes');archives=None;archive_count=None
  if product:
   # The new provider has no legacy M1 quota writer. Only genuinely observed
   # managed-files superset is a quota fact. It never represents whole-app data.
   physical=product_inventory.get('allocatedBytes')+32768 if complete_product and type(product_inventory.get('allocatedBytes'))is int else None
   logical=product_inventory.get('logicalBytes')+16384 if complete_product and type(product_inventory.get('logicalBytes'))is int else None
   archives=product_inventory.get('checkpointArchiveBytes')if complete_product else None
   archive_count=product_inventory.get('checkpointArchiveCount')if complete_product else None
   retained_application_inventory=getattr(self.native,'retained_inventory',None)
   if retained_application_inventory is not None:
    if retained_application_inventory.get('format')!='aeris-retained-old-application-private-inventory'or retained_application_inventory.get('package')!='vn.rtr.aeris.mission'or any(type(retained_application_inventory.get(k))is not int or retained_application_inventory[k]<0 for k in('allocatedBytes','plaintextFileLengthBytes')):raise ValueError('RETAINED_OLD_APPLICATION_INVENTORY_UNKNOWN')
    physical=None if physical is None else physical+retained_application_inventory['allocatedBytes'];logical=None if logical is None else logical+retained_application_inventory['plaintextFileLengthBytes']
  self._check_scan_deadline()
  if self.freshAVDAbsence is not None:self.freshAVDAbsence.check()
  result={'offlineAuditStorage':audit_storage,'metadataBytes':metadata,'exportBytes':sum(export_sizes.values()),'AVDPositiveGrowthBytes':growth,'artifactBytes':artifact,'nativePhysicalBytes':physical,'nativeLogicalBytes':logical,'checkpointArchiveBytes':archives,'checkpointArchiveCount':archive_count,'additionalSelectedInputMetadataBytes':selected_extra_bytes,'selectedArtifactReadBytes':selected_artifact_bytes,'sourceEnforcedNativeQuotas':{}if product else{'APKSourceSHA256':None if self.native is None else self.native.source,'nativePhysicalBytes':160*MIB,'nativeLogicalBytes':512*MIB,'checkpointArchiveBytes':512*1024,'checkpointArchiveCount':8},'nativeQuotaObservation':'PRODUCT_PRIVATE_FILES_SUPERSET_OF_NATIVE_JOURNALS_NOT_WHOLE_APP_WITH_OWN_SNAPSHOT_RESERVE'if complete_product else'PRODUCT_PARTIAL_COUNTERS_NOT_FULL_QUOTA_FACTS'if product else'SOURCE_ENFORCED_UNMEASURED_ARCHIVES_NOT_HOST_PRIVATE_INVENTORY','taskAllocatedBytes':task_tree_bytes+growth,'historyStorageRoots':[q.name for q in retained_roots],'historicalMetadataBytesDisclosedNotCurrentQuota':history_metadata,'historicalUniquePhysicalBytes':history_physical,'registeredRawAllocatedBytes':raw_physical,'retainedHistoryExportLogicalBytes':sum(history_export_sizes.values()),'retainedHistoryRawAllocatedBytes':history_raw_physical,'allDeclaredStorageUniquePhysicalBytes':all_storage_physical,'retainedHistoryExportPaths':sorted(history_export_sizes),'historyCoverage':'FINITE_STORAGE_OWNERSHIP_NOT_EXECUTION_OR_CURRENT_WRITER_QUOTA','accountingScopeDecision':'planning/betarc01/ACTIVE-ACCOUNTING-SCOPE-DECISION.json','externalReadOnlyInputAllocatedBytes':external_bytes,'externalInputRoleTable':'SOURCE_HELD_EXACT152_ORIGINAL_INPUTS_IPC10','historicalBetasimPlanningNotActiveWriter':True,'nativeQuotaEnforcement':'NEW_PLAINTEXT_PROVIDER_OBSERVED_PRIVATE_FILES_UPPER_BOUND_AND_STRICT_EXPORT'if product else'PACKAGED_LOCAL_NATIVE_WRITER_AND_FINAL_STRICT_EXPORT_AUDIT','nativePhysicalDomain':'PRIVATE_FILES_ALLOCATED_SUPERSET_NOT_WHOLE_APP'if product else'CURRENT_NATIVE_JOURNAL_SEGMENTS','nativeLogicalDomain':'ACTIVE_NEW_PROVIDER_PLAINTEXT_LOGICAL_UPPER_BOUND_NOT_LEGACY_DECODED'if product else'CURRENT_NATIVE_JOURNAL_DECODED_LOGICAL','historicalCompact10Logical':'NOT_REMEASURED_UNCHANGED_HISTORICAL_EVIDENCE'if product else'CURRENT_JOURNAL_ONLY','cachedNativeCountersAreNotFullPrivateInventory':True,'artifactScope':str(self.artifact_root),'allCurrentInputArtifactsCounted':True,'explicitRawExclusionCount':len(raw),'explicitExportPaths':[str(x)for x in sorted(exports)]}
  if self.freshAVDAbsence is not None:result['preActorFutureAVDObservation']=self.freshAVDAbsence.as_dict()
  return result



def avd_allocations(root,*,deadline_check=None):
 root=str(Path(root).resolve());prefix=root+os.sep;rows={}
 def visit(name,value):
  if name!=root and stat.S_ISREG(value.st_mode):rows[name[len(prefix):]]={'device':value.st_dev,'inode':value.st_ino,'allocatedBytes':value.st_blocks*512}
 walk_allocations(root,visit,deadline_check=deadline_check,symlink_error='AVD_SYMLINK_BASELINE_OR_CURRENT')
 return rows

def observe_avd_baseline(avd):
 """Bounded original DATA only; neither persisted state nor actor authority."""
 from pilot.betaintegrated01.runtime.ap_stage import canonical
 rows=avd_allocations(avd);value={'format':'aeris-runtime-avd-baseline','version':1,'path':str(Path(avd).resolve()),'observedHostNs':time.monotonic_ns(),'allocatedBytes':sum(x['allocatedBytes']for x in rows.values()),'fileAllocations':rows,'growthPolicy':'SUM_POSITIVE_PER_PATH_DEVICE_INODE_NO_CONTRACTION_OFFSET'}
 raw=canonical(value)+b'\n'
 if len(raw)>131072:raise ValueError('BOOTSTRAP_AVD_BASELINE128KiB')
 return value,raw

def capture_avd_baseline(avd,output,*,budget=None,evidence=None,planning=None,artifact_root=None):
 from .candidate import put
 from pilot.betaintegrated01.runtime.ap_stage import canonical
 rows=avd_allocations(avd);v={'format':'aeris-runtime-avd-baseline','version':1,'path':str(Path(avd).resolve()),'observedHostNs':time.monotonic_ns(),'allocatedBytes':sum(x['allocatedBytes']for x in rows.values()),'fileAllocations':rows,'growthPolicy':'SUM_POSITIVE_PER_PATH_DEVICE_INODE_NO_CONTRACTION_OFFSET'};raw=canonical(v)+b'\n'
 if len(raw)>131072:raise ValueError('BOOTSTRAP_AVD_BASELINE128KiB')
 if budget is not None:budget.write('campaign',output,raw)
 else:
  import shutil
  from .metadata_budget import CAP,LEDGER
  output=Path(output).absolute()
  if evidence is None or planning is None or output!=Path(evidence).absolute()/'avd-baseline.json'or not Path(evidence).is_dir()or any(p.is_symlink()for p in[output,*output.parents]):raise ValueError('FIXED_BOOTSTRAP_BASELINE_PATH')
  current=Inventory(evidence,planning,avd,v,artifact_root=artifact_root)();charge=((len(raw)+4095)//4096)*4096+8192
  if current['metadataBytes']+charge+LEDGER>CAP or shutil.disk_usage(evidence).free-charge<10*2**30+256*MIB:raise ValueError('BOUNDED_BOOTSTRAP_BASELINE_ADMISSION')
  put(output,raw)
 return v

# HOSTHEALTH14: source-pinned scan implementation with deterministic release.
from .candidate import artifact_charged_bytes,old15_members,OLD15_ARTIFACTS,canonical
def walk_allocations(root,visit,*,deadline_check=None,symlink_error='CANDIDATE_SYMLINK'):
 """One actual nofollow stat per entry; fd-relative traversal and strict errors.

 A directory identity is additionally fstat-checked before descent. Every fd
 closes even when a visitor/deadline/stat fails. No missing-file exception is
 suppressed, no cached physical sizes or caller capacity estimates are used.
 """
 import stat
 from .cleanup import cleanup
 base=os.fspath(root)
 def check():
  if deadline_check is not None:deadline_check()
 def descend(fd,name):
  failure=None;entries=None
  try:
   entries=os.scandir(fd)
   for entry in entries:
    check();value=entry.stat(follow_symlinks=False);path=name+os.sep+entry.name
    if stat.S_ISLNK(value.st_mode):raise ValueError(symlink_error)
    visit(path,value)
    if stat.S_ISDIR(value.st_mode):
     child=os.open(entry.name,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=fd)
     try:
      actual=os.fstat(child)
      if(actual.st_dev,actual.st_ino)!=(value.st_dev,value.st_ino):raise RuntimeError('ALLOCATION_DIRECTORY_CHANGED')
     except BaseException as error:
      cleanup(error,[('allocation-child-fd-close',lambda:os.close(child))]);raise
     descend(child,path)
  except BaseException as error:failure=error;raise
  finally:
   operations=[]if entries is None else[('allocation-scandir-close',entries.close)]
   operations.append(('allocation-directory-fd-close',lambda:os.close(fd)))
   final=cleanup(failure,operations)
   if failure is None and final is not None:raise final
 try:
  check();value=os.stat(base,follow_symlinks=False)
  if stat.S_ISLNK(value.st_mode):raise ValueError(symlink_error)
  visit(base,value)
  if stat.S_ISDIR(value.st_mode):
   fd=os.open(base,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
   try:
    actual=os.fstat(fd)
    if(actual.st_dev,actual.st_ino)!=(value.st_dev,value.st_ino):raise RuntimeError('ALLOCATION_DIRECTORY_CHANGED')
   except BaseException as error:
    cleanup(error,[('allocation-root-fd-close',lambda:os.close(fd))]);raise
   descend(fd,base)
  check()
 finally:
  descend=None
def allocated_artifact_union(root,*,deadline_check=None,allocation_observer=None):
 seen=set();total=0
 for directory in artifact_roots(root):
  if directory==repository()/'evidence/hostdiag11/candidates'and not directory.exists():continue
  members=set();base=str(directory)
  def visit(path,value):
   nonlocal total
   key=(value.st_dev,value.st_ino)
   if key not in seen:seen.add(key);total+=artifact_charged_bytes(path,value)
   if allocation_observer is not None:allocation_observer(path,value)
   if path!=base:members.add(path[len(base)+1:])
  walk_allocations(directory,visit,deadline_check=deadline_check)
  if directory==repository()/OLD15_ARTIFACTS and not old15_members(directory).issubset(members):raise ValueError('CUMULATIVE_OLD15_ARTIFACT_PATH_MISSING')
  if directory==repository()/'evidence/hosthealth-ipc10/candidates':
   fixed='8e6b9a467f97776247b45e6cfaf88357e566c17b079416921aff19d0ee49e9ef';original=directory/fixed/'candidate.json';raw=original.read_bytes();v=json.loads(raw)
   if raw!=canonical(v)+b'\n'or hashlib.sha256(canonical(v)).hexdigest()!=fixed:raise ValueError('CUMULATIVE_IPC10_ORIGINAL_MANIFEST')
   expected={fixed,fixed+'/candidate.json',fixed+'/candidate.sha256',fixed+'/source','objects'}
   for name,h in v['sourceSHA256'].items():
    expected.add(fixed+'/source/'+name);expected.add('objects/'+h)
    parent=Path(fixed+'/source/'+name).parent
    while parent!=Path('.'):expected.add(parent.as_posix());parent=parent.parent
   for name,h in v['retainedObjects'].items():expected.add(fixed+'/'+name);expected.add('objects/'+h)
   if not expected.issubset(members):raise ValueError('CUMULATIVE_IPC10_ARTIFACT_PATH_MISSING')
 return total

RETAINED_ROLE_SLOTS=tuple(sorted(set(RETAINED_ROLE_SLOTS)|{'m6201'}))
HISTORICAL_RELEASE_NAMES=tuple(dict.fromkeys((*HISTORICAL_RELEASE_NAMES,'release-runtime-shortqual12r2')))

from launcher import current_charge as artifact_charged_bytes

from polygon_capsule import prior_boot_source

def declared_prelude_roots(prelude,history):
 preludes=[];namespace=release_root_contract();release_names=set(namespace['allowedReleaseNames'])
 for p in prelude.iterdir()if prelude.exists()else[]:
  if p.name=='candidates'or p.name in RETAINED_ROLE_SLOTS or p in history:continue
  if p.is_symlink():raise ValueError('HOSTDIAG11_PRELUDE_SYMLINK')
  if p.is_file()or p.name in('passive','qa','reports','before-hold02','m2601','m2701','m2801','m3001','m3002','m4701','m4801')or p.name in release_names or p.name in (namespace['retainedSlot'],'m4901',*namespace['retainedCurrentFailureSlots']):preludes.append(p)
  else:raise ValueError('HOSTDIAG11_UNDECLARED_PRELUDE_ROOT:'+p.name)
 return preludes,namespace,release_names
