"""One source-held manifest for RC roles, profile, genesis and metadata handoff."""
from pathlib import Path
import hashlib,json,os,re
from .paths import PACKAGE_ROOT,repository

ASSET=PACKAGE_ROOT/'assets/integrated-release.json'
ALIASES={'install':'fresh-install','cold-first':'sdk-first','cold-second':'sdk-second',
 'native-journey':'native-gate','archive-native':'unused-maintenance',
 'short-polygon':'polygon','short-corridor':'corridor','app-restart':'native-restart',
 'integrated-600':'integrated','ap-reboot-observation':'ap-observation'}

def need(v,n):
 if not v:raise ValueError('INTEGRATED_RELEASE_'+n)
def enabled():
 # Earlier immutable candidates carry their own earlier modules. In this source
 # version, deletion of the integrated manifest is failure, never legacy mode.
 need(ASSET.is_file()and not ASSET.is_symlink(),'INTEGRATED_MANIFEST_REQUIRED_NO_LEGACY_FALLBACK')
 return True
def canonical(v):return (json.dumps(v,sort_keys=True,separators=(',',':'))+'\n').encode()
def validate(v):
 need(v['format']=='aeris-integrated-runtime-release'and type(v['version'])is int and v['version']==3,'SCHEMA')
 need(v['metadataRoot']=='evidence/betarc01/release-runtime-betasim25-repair03'and v['profileHome']=='.local/betaintegrated01/betasim-runtime-betasim25-repair03','OWNED_ROOTS')
 need(canonical(v['guards'])==canonical({'hostHealthMs':100,'writerMs':200,'inputFreshnessMs':250,'speedup':1,'catchupCapMs':500,'diskFloorBytes':10*2**30,'dropFrames':False,'fsyncBeforeSensor':True}),'GUARDS')
 need(v.get('storageProfile')=='SIM_BETA_STORAGE_V1','SOURCE_STORAGE_PROFILE')
 need(v.get('escrowStateEncoding')=='AERIS_ESCROW_TYPED20','SOURCE_ESCROW_ENCODING')
 need(v['artifactCapBytes']==40*2**20 and v['metadataCapBytes']==101*2**20 and v['repairReserve']==2,'CAPS')
 need(all(v[k]is False for k in('automaticRetries','automaticArchive','authorityRestorable')),'NO_AUTHORITY')
 steps=v['steps'];need(type(steps)is list and len(steps)==21,'FULL_SEQUENCE')
 expected=['install','cold-first','cold-second','native-journey','archive-native',
  'short-polygon','short-corridor','polygon-1','archive-auto-first','polygon-2','polygon-3',
  'corridor-1','archive-auto-second','corridor-2','corridor-3','archive-auto-third',
  'link-loss','ap-reboot','ap-reboot-observation','app-restart','integrated-600']
 need([s['id']for s in steps]==expected,'COMPLETE_CORPUS_AND_ORDER')
 slots=[];active=0
 for i,s in enumerate(steps):
  need(re.fullmatch(r'(m[0-9]{4}|[gr][0-9]{3})',s['slot'])and re.fullmatch('beta-rc01-[a-z0-9-]{1,72}',s['run']),'ROLE_ID')
  slots.append(s['slot']);kind=s['kind'];n=2 if kind in('native','polygon','corridor','native-restart','integrated')else 1 if kind in('link-loss','ap-reboot')else 0
  need(type(s['generations'])is int and s['generations']==n and type(s['seconds'])is int and s['seconds']==(760 if kind=='integrated'else 180),'ROLE_SHAPE')
  if kind=='archive-unused':need(s['selectedCount']==active and active<=6,'PLANNED_UNUSED_ARCHIVE');active=0
  else:
   active+=n;need(active+v['repairReserve']<=8,'EIGHT_INCLUDING_TWO_REPAIR')
 need(len(set(slots))==len(slots)and active==6,'EXACT_SLOTS_AND_FINAL_JOURNALS')
 return v
def config():return validate(json.loads(ASSET.read_bytes()))
def roles(v=None):
 v=config()if v is None else validate(v);result={}
 for i,s in enumerate(v['steps']):
  kind=s['kind'];k='forensic'if kind=='install'else'unused'if kind=='archive-unused'else kind
  driver='forensic'if k=='forensic'else'maintenance'if k=='unused'else'sdk'if k=='sdk'else'native'if k=='native'else'observe'if k=='ap-observation'else'owner'
  remaining=0
  for later in v['steps'][i+1:]:
   if later['kind']=='archive-unused':break
   remaining+=later['generations']
  # Non-flight installation/qualification operations allocate no journal runway.
  if k in('sdk','forensic','unused','native','ap-observation'):remaining=0
  result[ALIASES.get(s['id'],s['id'])]={'slot':s['slot'],'run':s['run'],'kind':k,'driver':driver,
   'seconds':s['seconds'],'remainingGenerations':remaining,'newGenerations':s['generations'],
   'archiveBoundary':'PLANNED_COLD_UNUSED_MAX6_ELSE_STOP','repairOf':None,'stepId':s['id']}
 return result
def compatible_plan():
 v=config();return dict(format='aeris-h13-qualified-release-role-plan',version=1,roles=roles(v),
  repairReserve=2,maximumAttemptsPerSlot=1,automaticRetries=False,automaticArchive=False,
  authorityRestorable=False,historicalMeasurement={},sourceScenario='planning/betasimrc02/g3live/scenario.py',
  actualExecutionPermission='ROOT_EXPLICIT_HOST_QUALIFIED_CAPSULE_REQUIRED_NOT_GRANTED_BY_PLAN')
def step(slot):
 found=[s for s in config()['steps']if s['slot']==slot];need(len(found)==1,'FOREIGN_SLOT');return found[0]
def metadata_root():return repository()/config()['metadataRoot']
def profile_home():return repository()/config()['profileHome']
def bound_candidate():
 p=Path(os.environ.get('AERIS_CANDIDATE_DIR','')).absolute();h=os.environ.get('AERIS_CANDIDATE_SHA256','')
 need(re.fullmatch('[a-f0-9]{64}',h)and p.name==h and p.parent==repository()/'evidence/nativejournal17/candidates','CANDIDATE_CONTEXT')
 from .candidate import load
 return p,h,load(p,h)
def genesis_anchor():
 """Replays the selected release's actual install output; no previous attempt pins."""
 from .status15_reader import command
 from planning.betasimrc01.genesis import derive
 p,h,m=bound_candidate();row=next(s for s in config()['steps']if s['id']=='install')
 root=repository()/'evidence/betarc01'/row['slot'];reports=root/'reports'
 doc_path=reports/'fresh-install-cold-verification.json'
 need(doc_path.is_file()and not doc_path.is_symlink()and doc_path.stat().st_size<=32768,'ACTUAL_INSTALL_ORIGINALS_REQUIRED')
 raw=doc_path.read_bytes();doc=json.loads(raw);store=root/'sessions'/row['run']/'android-api'
 def proof(ref):
  need(ref['name']in('fresh-install-intent.json','fresh-registry17-authorization.json'),'FIXED_INSTALL_PROOF_NAME')
  q=reports/ref['name'];need(not any(x.is_symlink()for x in[q,*q.parents])and q.stat().st_size<=32768,'ORIGINAL_INSTALL_PROOF')
  b=q.read_bytes();need(hashlib.sha256(b).hexdigest()==ref['sha256'],'ORIGINAL_INSTALL_PROOF_SHA');return b
 from .candidate import CERT
 spec_path=repository()/config()['profileSpec'];spec_raw=spec_path.read_bytes()
 pre=root/'reports/fresh-pre-guardian.json';pre_raw=pre.read_bytes();pre_doc=json.loads(pre_raw)
 need(pre_doc['candidateSHA256']==h and pre_doc['specSHA256']==hashlib.sha256(spec_raw).hexdigest(),'SOURCE_PROFILE_PREBOOT_BINDING')
 expected_profile=hashlib.sha256(spec_raw).hexdigest()
 need(doc['profileSHA256']==expected_profile,'SOURCE_PROFILE_SHA')
 result=derive(doc,m,candidate=h,candidate_path=p,certificate_sha=CERT,
  profile_sha=expected_profile,profile_proof_sha=doc['ownedProfileProofSHA256'],
  adb=json.loads(spec_raw)['ADB'],read_command=lambda ref:command(store,ref),read_proof=proof)
 # Profile proof must also equal the actual held preboot/launch/baseline join.
 from .member_pack import logical_original
 baseline=(root/'avd-baseline.json').read_bytes();launch=logical_original(root/'guardian/launch.json',maximum=131072)
 profile_file=reports/'fresh-owned-profile.json';profile_raw=profile_file.read_bytes();profile=json.loads(profile_raw)
 need(len(profile_raw)<=16384 and hashlib.sha256(profile_raw).hexdigest()==doc['ownedProfileProofSHA256']and
  profile['slot']==root.name and profile['candidateSHA256']==h and profile['specSHA256']==expected_profile and
  profile['prebootAVDBaselineSHA256']==hashlib.sha256(baseline).hexdigest()and
  profile['guardianLaunchSHA256']==hashlib.sha256(launch).hexdigest()and
  profile['preGuardianProofSHA256']==hashlib.sha256(pre_raw).hexdigest()and
  profile['bootUUID']==doc['kernelBootUUID']and profile['attemptNonce']==doc['attemptNonce'],'OWNED_PROFILE_PROOF_REPLAY')
 from .once_reader import read_ref,read_receipts
 prep=json.loads(read_ref(store,profile['contentReaderRef']))
 need(prep in read_receipts(store,'diagnostic')and prep['actualUID0']is True and prep['kernelBootUUID']==doc['kernelBootUUID'],'ORIGINAL_ROOT_CONTENT_READER')
 result.update(store=str(store.relative_to(repository())),coldReport=str(doc_path.relative_to(repository())),
  candidateSHA256=h,privateTARBytes=doc['coldReplay']['privateTARBytes'])
 return result
