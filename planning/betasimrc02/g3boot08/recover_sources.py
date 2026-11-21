"""Read-only exact-SHA source discovery for the existing preservation incident.
No restore, chmod, archive extraction, actor, signing or evidence publication API.
The caller owns explicit no-overwrite recovery and independent post-verification.
"""
from pathlib import Path
import hashlib,json,os,re,stat,subprocess,sys
ROOT=Path(__file__).resolve().parents[3]
BASE='evidence/betasim-g3-live/recheck-20261108/'
PLAN=BASE+'restoration-plan02.json';PLAN_SHA='673efe4735890f77ed92c9ee031ea621f174ffd0e6bee3557cf9deefa9ae6b0d'
AUTH=BASE+'restore679-prep/authorization01.json';AUTH_SHA='07b8982e13de2ef4696d41c8f25ceb9d91e9b9f3f103ab024c63493878b02e04'
TOPOLOGY=BASE+'restore679-prep/mode-topology-budget01.json';TOPOLOGY_SHA='c4db7fdba286208054da3baa2b5be50ec2e98331b21668ac3d8fc9182f9f875c'
LEGACY='evidence/workspace-review07/restoration-plan02.json';LEGACY_SHA='e3c554d476ade18d16f700a2724889d6f47de06262bea01052b404bf957ef6e2'
KNOWN_CACHE='research/gcs34/__pycache__/capture.cpython-314.pyc'
MAX_PATHS=100000;MAX_HASH_BYTES=4*2**30

def need(v,n):
 if not v:raise ValueError('BOOT08_SOURCE_AVAILABILITY_'+n)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def identity(st):return(st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns,stat.S_IMODE(st.st_mode),st.st_nlink)
def safe(name):
 need(type(name)is str and name and not Path(name).is_absolute()and '..'not in Path(name).parts,'RELATIVE_PATH');return ROOT/name
def document(name,expected=None):
 p=safe(name);need(p.is_file()and not any(q.is_symlink()for q in[p,*p.parents]),'ORIGINAL_DOCUMENT')
 raw=p.read_bytes();need(len(raw)<=32*2**20 and(expected is None or sha(raw)==expected),'ORIGINAL_DOCUMENT_SHA_BOUND');return json.loads(raw)
def validate_source(source):
 """Re-read exact source before any separately authorized caller action."""
 if source['kind']=='GIT_OBJECT':
  q=subprocess.run(['git','cat-file','blob',source['gitBlobSHA1']],cwd=ROOT,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
  need(q.returncode==0 and not q.stderr and len(q.stdout)==source['bytes']and sha(q.stdout)==source['sha256'],'GIT_SOURCE_SHA');return q.stdout
 p=Path(source['path']);need(p.is_absolute()and p.is_file()and not any(q.is_symlink()for q in[p,*p.parents]),'FILE_SOURCE_NO_ALIAS')
 before=p.stat();need((before.st_dev,before.st_ino,before.st_size,stat.S_IMODE(before.st_mode))==(source['device'],source['inode'],source['bytes'],source['mode']),'FILE_SOURCE_DISCOVERED_IDENTITY_MODE');raw=p.read_bytes();need(identity(before)==identity(p.stat())and len(raw)==source['bytes']and sha(raw)==source['sha256'],'FILE_SOURCE_STABLE_SHA')
 return raw

def discover():
 """Return finite expected maps, recovery rows and unavailable originals in RAM.
 New source modes are disclosed separately from original target-mode provenance.
 """
 policy=document('planning/betasimrc02/g3gate/policy.json');plan=document(PLAN,PLAN_SHA);auth=document(AUTH,AUTH_SHA);topology=document(TOPOLOGY,TOPOLOGY_SHA);legacy=document(LEGACY,LEGACY_SHA)
 need(len(auth['authorizedTargets'])==679 and auth['planSHA256']==PLAN_SHA and topology['planSHA256']==PLAN_SHA,'AUTHORIZED_679_JOIN')
 old_modes={r['target']:r for r in topology['rows']};legacy_rows={r['target']:r for r in legacy['rows']};plan_rows={r['target']:r for r in plan['rows']}
 expected={};canonical={};candidate={};groups={};modes={};manifest_count=0
 def add(name,h,scope,mode=None):
  safe(name);need(type(h)is str and re.fullmatch('[0-9a-f]{64}',h),'EXPECTED_SHA');need(name not in expected or expected[name]==h,'EXPECTED_SHA_CONFLICT:'+name)
  expected[name]=h;groups.setdefault(h,set()).add(name);scope[name]=h
  if type(mode)is int:modes.setdefault(name,mode)
 for name,h in policy['protectedManifestSHA256'].items():
  value=document(name,h)
  for path,row in value.get('files',{}).items():add(path,row if type(row)is str else row['sha256'],canonical,None if type(row)is str else row.get('mode'))
 need(len(canonical)==68626,'CANONICAL68626')
 # Same eleven cumulative guarded pools and canonical manifest join as protect.py.
 os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT)
 sys.path[:0]=[str(ROOT/'planning/betasimrc02/g3boot08/runtime/source'),str(ROOT)]
 from aeris_runtime.candidate import artifact_roots,OLD15_ARTIFACTS,OLD15_MEMBERS
 roots=artifact_roots(ROOT/'evidence/nativejournal17/candidates')
 for p in sorted(p for root in roots for p in root.glob('*/candidate.json')):
  need(not any(q.is_symlink()for q in[p,*p.parents]),'CANDIDATE_MANIFEST_ALIAS');m=json.loads(p.read_bytes());need(sha(json.dumps(m,sort_keys=True,separators=(',',':')).encode())==p.parent.name,'CANDIDATE_CANONICAL_SHA')
  manifest_count+=1
  for n,h in m['sourceSHA256'].items():add(str((p.parent/'source'/n).relative_to(ROOT)),h,candidate,0o444)
  for n,h in m['retainedObjects'].items():add(str((p.parent/n).relative_to(ROOT)),h,candidate,0o444)
  for n,h in m.get('externalFrozenSHA256',{}).items():add(n,h,candidate)
 # Only prior explicit original CAS-members, never invent new objects aliases.
 for member in OLD15_MEMBERS:
  if member.startswith('objects/')and re.fullmatch('[0-9a-f]{64}',Path(member).name):add(str(Path(OLD15_ARTIFACTS)/member),Path(member).name,candidate,0o444)
 for n,h in auth['authorizedTargets'].items():add(n,h,{})
 need(len(expected)<=MAX_PATHS,'FINITE_EXPECTED_BOUND')
 missing={n:h for n,h in expected.items()if not safe(n).exists()};wanted=set(missing.values());donors={};cache={};hashed=0
 # Add existing explicit plan donors to their expectedSHA group, not arbitrary scan.
 for row in plan['rows']+legacy['rows']:
  source=row.get('source')or{}
  if source.get('kind')=='FILE'and row.get('sha256')in wanted:
   p=Path(source['path'])
   if p.is_absolute()and p.is_relative_to(ROOT):groups.setdefault(row['sha256'],set()).add(str(p.relative_to(ROOT)))
 def candidate_paths(h):
  paths=[safe(n)for n in sorted(groups.get(h,()))if safe(n).is_file()and not safe(n).is_symlink()]
  # Prefer existing immutable origins when artifact alias topology must survive.
  return sorted(paths,key=lambda p:(stat.S_IMODE(p.stat().st_mode)!=0o444,str(p)))
 for h in sorted(wanted):
  for p in candidate_paths(h):
   need(not any(q.is_symlink()for q in[p,*p.parents]),'SOURCE_PARENT_ALIAS');before=p.stat();key=identity(before)
   if key not in cache:
    x=hashlib.sha256()
    with p.open('rb')as f:
     for raw in iter(lambda:f.read(1024**2),b''):
      hashed+=len(raw);need(hashed<=MAX_HASH_BYTES,'HASH_WORK_BOUND');x.update(raw)
    need(identity(p.stat())==key,'SOURCE_CHANGED_DURING_HASH');cache[key]=x.hexdigest()
   if cache[key]==h:
    donors[h]={'kind':'FILE','path':str(p),'sha256':h,'bytes':before.st_size,'mode':stat.S_IMODE(before.st_mode),'device':before.st_dev,'inode':before.st_ino,'links':before.st_nlink};break
 for row in plan['rows']+legacy['rows']:
  source=row.get('source')or{};h=row.get('sha256')
  if h not in wanted or h in donors or source.get('kind')!='GIT_OBJECT':continue
  q=subprocess.run(['git','cat-file','blob',source['gitBlobSHA1']],cwd=ROOT,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
  if q.returncode==0 and not q.stderr and sha(q.stdout)==h:donors[h]={'kind':'GIT_OBJECT','gitBlobSHA1':source['gitBlobSHA1'],'sha256':h,'bytes':len(q.stdout)}
 recovery={};unavailable={}
 for n,h in missing.items():
  if h not in donors:unavailable[n]={'sha256':h,'knownHistoricalCache':n==KNOWN_CACHE};continue
  topo=old_modes.get(n);prior=legacy_rows.get(n);mode=None;basis=None
  if topo is not None:mode=topo['mode'];basis='EXISTING_AUTHORIZED_679_TOPOLOGY'
  elif n in modes:mode=modes[n];basis='ORIGINAL_MANIFEST_OR_IMMUTABLE_CANDIDATE_REFERENCE'
  elif prior is not None and type(prior.get('mode'))is int:mode=prior['mode'];basis='PRIOR790_EXPLICIT_TARGET_MODE'
  elif prior is not None and type((prior.get('source')or{}).get('mode'))is int:mode=prior['source']['mode'];basis='PRIOR790_RECORDED_DONOR_MODE_NOT_ORIGINAL_TARGET_MODE'
  artifact=n in candidate and any(safe(n).is_relative_to(root)for root in roots)
  if artifact:mode=0o444;basis='CANONICAL_IMMUTABLE_ARTIFACT_ALIAS'
  donor=donors[h];method='HARDLINK_EXISTING_IMMUTABLE_ORIGIN'if artifact and donor['kind']=='FILE'and donor['mode']==0o444 else'COPY_NEW_INODE_NO_OVERWRITE'
  recovery[n]={'target':n,'sha256':h,'source':donor,'targetMode':mode,'targetModeBasis':basis,'method':method,'canonicalProtected':n in canonical,'candidateOriginal':n in candidate,'previous679Authorized':auth['authorizedTargets'].get(n)==h,'prior790ExactPathSHA':prior is not None and prior.get('sha256')==h,'overwriteAllowed':False,'sourceMustBeRevalidated':True}
 summary={'canonicalProtected':len(canonical),'candidateManifests':manifest_count,'expectedUnion':len(expected),'canonicalMissing':sum(n in canonical for n in missing),'candidateOriginalMissing':sum(n in candidate for n in missing),'authorized679Missing':sum(n in auth['authorizedTargets']for n in missing),'missingUnion':len(missing),'verifiedRecoveryTargets':len(recovery),'verifiedUniqueSources':len(donors),'unavailableTargets':len(unavailable),'unknownTargetModes':sum(r['targetMode']is None for r in recovery.values()),'hashedBytes':hashed,'restorePerformed':False,'historicalCacheRegenerated':False,'actorsStarted':False}
 return {'summary':summary,'recovery':recovery,'unavailable':unavailable,'canonicalExpected':canonical,'candidateExpected':candidate,'sourcePolicy':{'plan':PLAN,'planSHA256':PLAN_SHA,'authorization':AUTH,'authorizationSHA256':AUTH_SHA,'modeTopology':TOPOLOGY,'prior790':LEGACY,'currentSourcesAreNotOriginalContinuousPresenceProof':True}}
if __name__=='__main__':
 value=discover();print(json.dumps({'summary':value['summary'],'unavailable':value['unavailable']}))
