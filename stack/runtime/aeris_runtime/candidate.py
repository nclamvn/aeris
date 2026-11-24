"""Immutable selected source/native archives; active implementation stays repairable."""
from pathlib import Path
from .cleanup import close_fd,finish_cleanup
from .artifact_storage import artifact_charged_bytes, charged_bytes, is_compressed, stage_objects
import fcntl,gzip,hashlib,io,json,os,re,shutil,tarfile,tempfile,zipfile,stat
from contextlib import contextmanager
from itertools import chain
from .paths import PACKAGE_ROOT,repository
from .dependencies import LEAVES
from pilot.betaintegrated01.runtime.ap_stage import canonical
MIB=2**20;CAP=40*MIB;CERT='3b3652341ec954f4640892e73df124f41cbb0efc81ace1d6ba83cfdddd319800'
def artifact_cap_admitted(value):
 return type(value)is int and 0<=value<=CAP
R1_RESERVE_DECISION='planning/betasim25/repair01/ARTIFACT-RESERVE-DECISION.json'
R1_RESERVE_SHA256='50c53a958d487a396aca841d9716e6efb59d30038062acc24ee9472a8de5c402'
R2_LABEL = 'betasim25-repair02'
R2_RESERVE_DECISION = 'planning/betasim25/repair02/ARTIFACT-RESERVE-DECISION.json'
R2_RESERVE_SHA256 = '5ce5bf08c3636fc2ec049252c02841bce9bc8826178205c9c6e6cac8d472df0f'
PRODUCT_GRAPH_SOURCE = 'aeris_runtime/assets/product-input-closure.json'
GRAPH_DIGEST = 'compactProductInputClosureSHA256'
PRODUCT_PINS_DIGEST = 'compactProductSourceSHA256'
SOURCE_PINS_DIGEST = 'compactSourceSHA256'
SOURCE_PINS_DELTA = 'sourcePinsDelta'
R2_BASE_CANDIDATE = 'bf9139b37d36a773cf4403f6f392b4035a5554a37a615e541d354042629ea9f3'
R2_BASE_MANIFEST_SHA256 = '4fb12300a2b7a8da9ad196d95142cbba307e5cf5e62fe6b938d926c89562521c'


def _canonical_sha(value):
    return hashlib.sha256(canonical(value)).hexdigest()

def _base_source_pins():
    predecessor = repository() / 'evidence/nativejournal17/candidates' / R2_BASE_CANDIDATE
    raw = _manifest_original(predecessor)
    if hashlib.sha256(raw).hexdigest() != R2_BASE_MANIFEST_SHA256:
        raise ValueError('R2_BASE_MANIFEST_DRIFT')
    return json.loads(raw)['sourceSHA256']


def _source_pins_delta(base, current):
    return {'set': {name: digest for name, digest in current.items() if base.get(name) != digest},
            'remove': sorted(base.keys() - current.keys())}


def compact_manifest(manifest):
    graph = manifest['productInputClosure']
    if manifest.get('label') != R2_LABEL or manifest['productSourceSHA256'] != graph['pins']:
        raise ValueError('R2_MANIFEST_GRAPH_JOIN')
    storage = dict(manifest)
    del storage['productInputClosure'], storage['productSourceSHA256']
    storage[GRAPH_DIGEST] = _canonical_sha(graph)
    storage[PRODUCT_PINS_DIGEST] = _canonical_sha(graph['pins'])
    source_pins = storage.pop('sourceSHA256')
    storage[SOURCE_PINS_DIGEST] = _canonical_sha(source_pins)
    storage[SOURCE_PINS_DELTA] = _source_pins_delta(_base_source_pins(), source_pins)
    return storage


def _manifest_original(path):
    original = path / 'candidate.json'
    if any(node.is_symlink() for node in (original, path, *path.parents)):
        raise ValueError('CANDIDATE_MANIFEST_NO_SYMLINK')
    fd = os.open(original, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        before = os.fstat(fd)
        maximum = 256 * 1024
        if not stat.S_ISREG(before.st_mode) or not 0 < before.st_size <= maximum:
            raise ValueError('CANDIDATE_MANIFEST_REGULAR_256K')
        with os.fdopen(fd, 'rb', closefd=False) as stream:
            raw = stream.read(maximum + 1)
        after = os.fstat(fd)
        identity = lambda value: (value.st_dev, value.st_ino, value.st_mode, value.st_size,
                                  value.st_mtime_ns, value.st_ctime_ns)
        if len(raw) != before.st_size or identity(before) != identity(after) or identity(after) != identity(original.lstat()):
            raise ValueError('CANDIDATE_MANIFEST_CHANGED_DURING_READ')
    finally:
        close_fd(fd)
    return raw


def read_manifest(path):
    """Read the original JSON or resolve the R2 references into the logical manifest."""
    path = Path(path).absolute()
    raw = _manifest_original(path)
    value = json.loads(raw)
    if not isinstance(value, dict) or raw != canonical(value) + b'\n':
        raise ValueError('EXACT_CANONICAL_MANIFEST_BYTES')
    if value.get('label') != R2_LABEL:
        if {GRAPH_DIGEST, PRODUCT_PINS_DIGEST, SOURCE_PINS_DIGEST, SOURCE_PINS_DELTA} & value.keys():
            raise ValueError('R2_COMPACT_MANIFEST_SCOPE')
        return value
    if ({'productInputClosure', 'productSourceSHA256', 'sourceSHA256'} & value.keys() or
            not {GRAPH_DIGEST, PRODUCT_PINS_DIGEST, SOURCE_PINS_DIGEST, SOURCE_PINS_DELTA} <= value.keys()):
        raise ValueError('R2_EXACT_COMPACT_MANIFEST_FIELDS')
    delta = value.pop(SOURCE_PINS_DELTA)
    if (not isinstance(delta, dict) or set(delta) != {'set', 'remove'} or
            not isinstance(delta['set'], dict) or not isinstance(delta['remove'], list) or
            not all(isinstance(name, str) for name in delta['remove'])):
        raise ValueError('R2_SOURCE_PINS_DELTA_SCHEMA')
    base = _base_source_pins()
    removed = set(delta['remove'])
    source_pins = {name: digest for name, digest in base.items() if name not in removed} | delta['set']
    if (len(source_pins) > 1024 or delta != _source_pins_delta(base, source_pins) or
            value.pop(SOURCE_PINS_DIGEST) != _canonical_sha(source_pins)):
        raise ValueError('R2_SOURCE_PINS_DELTA_DIGEST')
    value['sourceSHA256'] = source_pins
    from .product_inputs import read_graph
    source_digest = value.get('sourceSHA256', {}).get(PRODUCT_GRAPH_SOURCE)
    if not isinstance(source_digest, str) or not re.fullmatch('[a-f0-9]{64}', source_digest):
        raise ValueError('R2_GRAPH_SOURCE_DIGEST')
    graph = read_graph(path / 'source' / PRODUCT_GRAPH_SOURCE, expected_raw_sha256=source_digest)
    if value.pop(GRAPH_DIGEST) != _canonical_sha(graph) or value.pop(PRODUCT_PINS_DIGEST) != _canonical_sha(graph['pins']):
        raise ValueError('R2_COMPACT_MANIFEST_GRAPH_DIGEST')
    value['productInputClosure'] = graph
    value['productSourceSHA256'] = graph['pins']
    return value


def compact_qa_gate(gate, original_raw):
    compact = dict(gate)
    digest_fields = ('sourceSHA256Digest', 'productSourceSHA256Digest', 'originalQAReceiptSHA256')
    if any(name in compact for name in digest_fields):
        raise ValueError('R2_QA_GATE_DUPLICATE_FIELD')
    compact[digest_fields[0]] = _canonical_sha(compact.pop('sourceSHA256'))
    compact[digest_fields[1]] = _canonical_sha(compact.pop('productSourceSHA256'))
    compact[digest_fields[2]] = hashlib.sha256(original_raw).hexdigest()
    return canonical(compact) + b'\n'


def _verify_r2_qa(path, manifest):
    raw = (path / 'qa-gate.json').read_bytes()
    gate = json.loads(raw)
    if (not isinstance(gate, dict) or raw != canonical(gate) + b'\n' or
            hashlib.sha256(raw).hexdigest() != manifest['qaGateSHA256'] or
            gate.get('status') != 'PASS' or
            'sourceSHA256' in gate or 'productSourceSHA256' in gate or
            gate.get('sourceSHA256Digest') != _canonical_sha(manifest['sourceSHA256']) or
            gate.get('productSourceSHA256Digest') != _canonical_sha(manifest['productSourceSHA256']) or
            gate.get('nativeBuildReceiptSHA256') != manifest['native']['buildReceiptSHA256'] or
            not re.fullmatch('[a-f0-9]{64}', str(gate.get('originalQAReceiptSHA256', '')))):
        raise ValueError('R2_COMPACT_QA_GATE_JOIN')


def r2_artifact_policy():
    path = repository() / R2_RESERVE_DECISION
    if any(p.is_symlink() for p in (path, *path.parents)) or not path.is_file():
        raise ValueError('R2_RESERVE_DECISION_PATH')
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != R2_RESERVE_SHA256:
        raise ValueError('R2_RESERVE_DECISION_SHA')
    policy = json.loads(raw)
    if (policy['artifactCapBytes'], policy['minimumRemainingReserveBytes'],
            policy['maximumCandidatePublications'], policy['candidateLabel']) != (CAP, 5 * MIB, 1, R2_LABEL):
        raise ValueError('R2_RESERVE_DECISION_LIMITS')
    return policy


def r2_publication_projection(before, additional, label):
    policy = r2_artifact_policy()
    if label != R2_LABEL or type(before) is not int or before != policy['baselineArtifactBytes']:
        raise ValueError('R2_RESERVE_ONE_PUBLICATION_BASELINE')
    if type(additional) is not int or additional <= 0:
        raise ValueError('R2_RESERVE_POSITIVE_ADDITIONAL')
    remaining = CAP - before - additional
    return {'decisionSHA256': R2_RESERVE_SHA256, 'remainingReserveBytes': remaining,
            'admitted': remaining >= policy['minimumRemainingReserveBytes']}


def r2_verify_artifact_namespace(root, selected=None):
    policy = r2_artifact_policy()
    names = sorted(p.name for p in root.iterdir())
    if selected is not None:
        if selected not in names or selected == policy['predecessorCandidateSHA256']:
            raise ValueError('R2_SELECTED_ARTIFACT_MISSING')
        names.remove(selected)
    if (policy['predecessorCandidateSHA256'] not in names or
            _canonical_sha(names) != policy['baselineArtifactRootNamesSHA256']):
        raise ValueError('R2_RESERVE_ONE_PUBLICATION_NAMESPACE')

def r1_artifact_policy():
 path=repository()/R1_RESERVE_DECISION
 if any(p.is_symlink()for p in(path,*path.parents))or not path.is_file():raise ValueError('R1_RESERVE_DECISION_PATH')
 raw=path.read_bytes()
 if hashlib.sha256(raw).hexdigest()!=R1_RESERVE_SHA256:raise ValueError('R1_RESERVE_DECISION_SHA')
 policy=json.loads(raw)
 if (policy['artifactCapBytes'],policy['initialReserveBytes'],policy['maximumReserveUseBytes'],
     policy['minimumRemainingReserveBytes'],policy['maximumCandidatePublications'])!=(CAP,6*MIB,MIB,5*MIB,1):
  raise ValueError('R1_RESERVE_DECISION_LIMITS')
 return policy

def r1_publication_projection(before,additional,label):
 policy=r1_artifact_policy()
 if label!=policy['candidateLabel']:raise ValueError('R1_RESERVE_CANDIDATE_LABEL')
 if type(before)is not int or before!=policy['baselineArtifactBytes']:raise ValueError('R1_RESERVE_ONE_PUBLICATION_BASELINE')
 if type(additional)is not int or additional<=0:raise ValueError('R1_RESERVE_POSITIVE_ADDITIONAL')
 remaining=CAP-before-additional
 used=max(0,policy['initialReserveBytes']-remaining)
 return {'decisionSHA256':R1_RESERVE_SHA256,'remainingReserveBytes':remaining,'reserveUseBytes':used,
         'admitted':remaining>=policy['minimumRemainingReserveBytes'] and used<=policy['maximumReserveUseBytes']}

def r1_verify_artifact_namespace(root,selected=None):
 names=sorted(p.name for p in root.iterdir())
 if selected is not None:
  if selected not in names:raise ValueError('R1_SELECTED_ARTIFACT_MISSING')
  names.remove(selected)
 if hashlib.sha256(canonical(names)).hexdigest()!=r1_artifact_policy()['baselineArtifactRootNamesSHA256']:
  raise ValueError('R1_RESERVE_ONE_PUBLICATION_NAMESPACE')

@contextmanager
def _r1_publication_lock(root):
 fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
 try:
  fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
  opened=os.fstat(fd);named=root.stat(follow_symlinks=False)
  if (opened.st_dev,opened.st_ino)!=(named.st_dev,named.st_ino):raise ValueError('R1_ARTIFACT_ROOT_REPLACED')
  yield fd
 finally:close_fd(fd)

def artifact_reserve_cut(current,manifest=None):
 policy=r1_artifact_policy()
 if type(current)is not int or current<0:raise ValueError('R1_ARTIFACT_CURRENT_BYTES')
 reserve=policy['initialReserveBytes']
 if manifest is not None and manifest.get('label') == R2_LABEL:
  successor = r2_artifact_policy()
  if (manifest.get('artifactReserveDecisionSHA256') != R2_RESERVE_SHA256 or
      manifest['externalFrozenSHA256'].get(R2_RESERVE_DECISION) != R2_RESERVE_SHA256):
   raise ValueError('R2_SELECTED_ARTIFACT_DECISION')
  if current <= successor['baselineArtifactBytes']:
   raise ValueError('R2_SELECTED_ARTIFACT_BASELINE')
  r2_verify_artifact_namespace(repository() / 'evidence/nativejournal17/candidates', _canonical_sha(manifest))
  reserve = successor['minimumRemainingReserveBytes']
  return {'artifactVersionReserveBytes': reserve, 'artifactWholeAdmitted': artifact_cap_admitted(current + reserve),
          'artifactReserveDecisionSHA256': R2_RESERVE_SHA256, 'artifactReserveBoundToR1': False,
          'artifactReserveBoundToR2': True}
 if manifest is not None and manifest.get('label')==policy['candidateLabel']:
  if manifest.get('artifactReserveDecisionSHA256')!=R1_RESERVE_SHA256 or manifest['externalFrozenSHA256'].get(R1_RESERVE_DECISION)!=R1_RESERVE_SHA256:raise ValueError('R1_SELECTED_ARTIFACT_DECISION')
  if type(current)is not int or current<=policy['baselineArtifactBytes']:raise ValueError('R1_SELECTED_ARTIFACT_BASELINE')
  r1_verify_artifact_namespace(repository()/'evidence/nativejournal17/candidates',hashlib.sha256(canonical(manifest)).hexdigest())
  reserve=policy['minimumRemainingReserveBytes']
 return {'artifactVersionReserveBytes':reserve,'artifactWholeAdmitted':artifact_cap_admitted(current+reserve),
         'artifactReserveDecisionSHA256':R1_RESERVE_SHA256,'artifactReserveBoundToR1':reserve!=policy['initialReserveBytes']}

def sha(path):
 h=hashlib.sha256()
 with Path(path).open('rb')as f:
  for block in iter(lambda:f.read(MIB),b''):h.update(block)
 return h.hexdigest()
def safe_relative(name,prefix=None):
 if type(name)is not str or Path(name).is_absolute() or '..' in Path(name).parts or '\\' in name or (prefix and not name.startswith(prefix)):raise ValueError('CANDIDATE_RELATIVE_PATH')
 return name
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
def allocated_unique(root,*,deadline_check=None):
 seen=set();n=0
 def visit(path,value):
  nonlocal n
  key=(value.st_dev,value.st_ino)
  if key not in seen:seen.add(key);n+=value.st_blocks*512
 walk_allocations(root,visit,deadline_check=deadline_check)
 return n
# Fixed cumulative artifact domain for the one corrected TRANSPORT15 campaign.
# Historical unselected native build1 is deliberately still charged. Paths are
# an original sealed membership set; disappearance is failure, never free space.
ATOMIC_EVIDENCE='evidence/runtime-transport15-atomic-prep'
OLD15_ARTIFACTS='evidence/runtime-transport15/candidates'
OLD15_CANDIDATE = 'c26586cc36f2a540a001fb616460aad90255cb936b92cc4f76311609acc9ed4b'
OLD15_MANIFEST_SHA256 = '47dbc79c0d119309c21b12e3fdf078b57fcd64444e054e34b223023e24974429'
OLD15_STANDALONE = (
    '43a694e73a077eb2ea06481aa68e010021e23e5bb3cf8b27b70bd0ae1814b5a7-inputs.tar.gz',
    'd82d689b4743aa40305c1b3c61be9d56947be1249bca1868f28182247a28d6e6.apk',
    'e6d63f71a0f89f7b53e54b7231b45ea275ebbe16299c1d6fde82b97734c18ddd-inputs.tar.gz',
    'f459c7a90d714afc653985607df0c29587ae1cdc57a97359787b131ad6e31425.apk',
)
 
def old15_members(root):
    # This immutable manifest already commits the historical members and CAS names.
    original = root / OLD15_CANDIDATE / 'candidate.json'
    if original.is_symlink() or not original.is_file() or original.stat().st_size > 32768:
        raise ValueError('CUMULATIVE_OLD15_MANIFEST_ORIGINAL')
    raw = original.read_bytes()
    if hashlib.sha256(raw).hexdigest() != OLD15_MANIFEST_SHA256:
        raise ValueError('CUMULATIVE_OLD15_MANIFEST_DRIFT')
    manifest = json.loads(raw)
    expected = {*OLD15_STANDALONE, 'objects', OLD15_CANDIDATE,
                f'{OLD15_CANDIDATE}/candidate.json', f'{OLD15_CANDIDATE}/candidate.sha256'}
    source = {f'source/{name}': digest for name, digest in manifest['sourceSHA256'].items()}
    for name, digest in (source | manifest['retainedObjects']).items():
        member = Path(OLD15_CANDIDATE) / name
        expected.add(member.as_posix())
        expected.add(f'objects/{digest}')
        expected.update(parent.as_posix() for parent in member.parents if parent != Path('.'))
    return expected
def artifact_roots(root):
 root=Path(root).absolute();repo=repository()
 if any(p.is_symlink()for p in[root,*root.parents]):raise ValueError('ARTIFACT_ROOT_SYMLINK')
 root=root.resolve()
 if root==repo/'evidence/nativejournal17/candidates':return(*artifact_roots(repo/'evidence/missionintegrated16/candidates'),root)
 if root==repo/'evidence/missionintegrated16/candidates':return(*artifact_roots(repo/'evidence/writerstage15/candidates'),root)
 if root==repo/'evidence/writerstage15/candidates':return(*artifact_roots(repo/'evidence/hostisolate14/candidates'),root)
 if root==repo/'evidence/hostisolate14/candidates':return(*artifact_roots(repo/'evidence/navfix13/candidates'),root)
 if root==repo/'evidence/navfix13/candidates':return(*artifact_roots(repo/'evidence/vidlife12/candidates'),root)
 if root==repo/'evidence/vidlife12/candidates':return(*artifact_roots(repo/'evidence/hostdiag11/candidates'),root)
 if root==repo/'evidence/hostdiag11/candidates':return(repo/OLD15_ARTIFACTS,repo/ATOMIC_EVIDENCE/'candidates',repo/'evidence/betasim-integrated01/candidates',repo/'evidence/hosthealth-ipc10/candidates',root)
 if root==repo/'evidence/hosthealth-ipc10/candidates':return(repo/OLD15_ARTIFACTS,repo/ATOMIC_EVIDENCE/'candidates',repo/'evidence/betasim-integrated01/candidates',root)
 if root==repo/'evidence/betasim-integrated01/candidates':return(repo/OLD15_ARTIFACTS,repo/ATOMIC_EVIDENCE/'candidates',root)
 return (repo/OLD15_ARTIFACTS,root)if root==repo/ATOMIC_EVIDENCE/'candidates'else(root,)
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
def put(path,raw,*,budget=None,owner=None,closing=False):
 if budget is not None:
  if owner is None:raise ValueError('EXPLICIT_METADATA_OWNER_REQUIRED')
  return budget.write(owner,path,raw,closing=closing)
 path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
 f=path.open('xb')
 try:f.write(raw);f.flush();os.fsync(f.fileno())
 finally:finish_cleanup([('artifact-file-close',f.close)])
 fd=os.open(path.parent,os.O_RDONLY)
 try:os.fsync(fd)
 finally:close_fd(fd)
def _readonly_content_origin(path,digest,raw):
 path=Path(path)
 if not path.exists():return None
 st=path.lstat()
 if any(p.is_symlink()for p in[path,*path.parents])or not stat.S_ISREG(st.st_mode)or st.st_mode&0o222 or st.st_size!=len(raw)or sha(path)!=digest:raise ValueError('IMMUTABLE_REUSE_ORIGIN_NOT_READONLY_EXACT')
 return path

def immutable_object_plan(root,values,held_native=()):
 """No mutation: only exact existing readonly object pools can supply links."""
 root=Path(root);repo=repository();pool_roots=[repo/OLD15_ARTIFACTS/'objects',repo/ATOMIC_EVIDENCE/'candidates/objects'];pool_roots+=([repo/'evidence/betasim-integrated01/candidates/objects']if root in(repo/'evidence/hosthealth-ipc10/candidates',repo/'evidence/hostdiag11/candidates',repo/'evidence/vidlife12/candidates',repo/'evidence/navfix13/candidates',repo/'evidence/hostisolate14/candidates',repo/'evidence/writerstage15/candidates',repo/'evidence/missionintegrated16/candidates',repo/'evidence/nativejournal17/candidates')else[]);pool_roots+=([repo/'evidence/hosthealth-ipc10/candidates/objects']if root in(repo/'evidence/hostdiag11/candidates',repo/'evidence/vidlife12/candidates',repo/'evidence/navfix13/candidates',repo/'evidence/hostisolate14/candidates',repo/'evidence/writerstage15/candidates',repo/'evidence/missionintegrated16/candidates',repo/'evidence/nativejournal17/candidates')else[]);pool_roots+=([repo/'evidence/hostdiag11/candidates/objects']if root in(repo/'evidence/vidlife12/candidates',repo/'evidence/navfix13/candidates',repo/'evidence/hostisolate14/candidates',repo/'evidence/writerstage15/candidates',repo/'evidence/missionintegrated16/candidates',repo/'evidence/nativejournal17/candidates')else[]);pool_roots+=([repo/'evidence/vidlife12/candidates/objects']if root in(repo/'evidence/navfix13/candidates',repo/'evidence/hostisolate14/candidates',repo/'evidence/writerstage15/candidates',repo/'evidence/missionintegrated16/candidates',repo/'evidence/nativejournal17/candidates')else[]);pool_roots+=([repo/'evidence/navfix13/candidates/objects']if root in(repo/'evidence/hostisolate14/candidates',repo/'evidence/writerstage15/candidates',repo/'evidence/missionintegrated16/candidates',repo/'evidence/nativejournal17/candidates')else[]);pool_roots+=([repo/'evidence/hostisolate14/candidates/objects']if root in(repo/'evidence/writerstage15/candidates',repo/'evidence/missionintegrated16/candidates',repo/'evidence/nativejournal17/candidates')else[]);pool_roots+=([repo/'evidence/writerstage15/candidates/objects']if root in(repo/'evidence/missionintegrated16/candidates',repo/'evidence/nativejournal17/candidates')else[]);pool_roots+=([repo/'evidence/missionintegrated16/candidates/objects']if root==repo/'evidence/nativejournal17/candidates'else[]);origins={};declared={};held={hashlib.sha256(raw).hexdigest():(Path(path),raw)for path,raw in held_native}
 for h,raw in values.items():
  target=root/'objects'/h
  if target.exists():origins[h]=_readonly_content_origin(target,h,raw);continue
  for index,pool in enumerate(pool_roots):
   source=_readonly_content_origin(pool/h,h,raw)
   if source is not None:origins[h]=source;declared[h]={'pool':index,'bytes':len(raw),'mode':stat.S_IMODE(source.stat().st_mode)};break
  if h not in origins and h in held:
   source,heldraw=held[h]
   expected_parent=root if root==repo/'evidence/nativejournal17/candidates'else repo/'evidence/betasim-integrated01/candidates'if root in(repo/'evidence/hosthealth-ipc10/candidates',repo/'evidence/hostdiag11/candidates',repo/'evidence/vidlife12/candidates',repo/'evidence/navfix13/candidates',repo/'evidence/hostisolate14/candidates',repo/'evidence/writerstage15/candidates',repo/'evidence/missionintegrated16/candidates',repo/'evidence/nativejournal17/candidates')else root
   if source.parent!=expected_parent or _readonly_content_origin(source,h,raw)is None:raise ValueError('RETAINED_HELD_NATIVE_ORIGIN_SCOPE')
   origins[h]=source;declared[h]={'heldNative':str(source.relative_to(repo)),'bytes':len(raw),'mode':stat.S_IMODE(source.stat().st_mode)}
 return origins,{'version':1,'poolRoots':[str(p.relative_to(repo))for p in pool_roots],'objects':declared,'writablePlanningSourceLinked':False,'oldOriginModeOrBytesChanged':False}

def _object(store,raw,origin=None):
 h=hashlib.sha256(raw).hexdigest();target=store/h
 if target.exists():
  if _readonly_content_origin(target,h,raw)is None:raise ValueError('IMMUTABLE_OBJECT_CONFLICT')
 elif origin is not None:
  _readonly_content_origin(origin,h,raw);os.link(origin,target)
 else:put(target,raw);target.chmod(0o444)
 return h,target

def _product_native_verify(receipt,archive,apk):
 if receipt.get('format')!='aeris-development-build'or receipt.get('version')!=2 or receipt.get('productionSigning')is not False or receipt.get('certificateSHA256')!=CERT:raise ValueError('PRODUCT_DEVELOPMENT_RECEIPT')
 pins=receipt.get('sourcePins');count=receipt.get('sourceCount');application=receipt.get('package','vn.rtr.aeris.mission')
 if application not in('vn.rtr.aeris.mission','vn.rtr.aeris.betasim09'):raise ValueError('EXACT_PRODUCT_APPLICATION_DOMAIN')
 if application=='vn.rtr.aeris.betasim09':
  fresh=receipt.get('freshRegistry17Authorized')is True
  new='planning/betaandroid01/native/'if fresh else'native/nativejournal17/';expected={new+'src/vn/rtr/aeris/mission/'+n+'.java'for n in('ExportBudget','InputJournal','FlightPads','NativeInputBridge','ProductActivity','OperationGate','WorkspaceStore','ProductStatusReceiver','JournalLifecycle17','JournalLifecycleReceiver17','JournalGuard17','JournalAndroidBoundary17','JournalRegistry17')}|{new+n for n in('AndroidManifest.xml','build.py','protocols/product-protocol.json','protocols/journal-lifecycle17.json')}
  if fresh:expected.add(new+'src/vn/rtr/aeris/mission/FreshRegistryReceiver17.java')
  if type(pins)is not dict or set(pins)!=expected:raise ValueError('EXACT_NEW_APPLICATION11_SELECTED_INPUTS')
 if receipt.get('freshRegistry17Authorized')is True:
  from .fresh_contract import verify_fresh_native
  verify_fresh_native(receipt,archive,apk)
 if type(pins)is dict and any(Path(name).name in('Compact10.java','NativeSegments.java','ControlOwner.java','ControlSession.java')for name in pins):raise ValueError('PRODUCT_LEGACY_COMPACT_OR_CONTROL_WRITER_NOT_SELECTED')
 if type(pins)is not dict or type(count)is not int or not 1<=count<=256 or len(pins)!=count:raise ValueError('PRODUCT_EXACT_SOURCE_COUNT')
 if hashlib.sha256(apk).hexdigest()!=receipt['sha256']or len(apk)!=receipt['bytes']:raise ValueError('PRODUCT_APK_HASH_SIZE')
 if hashlib.sha256(json.dumps(pins,sort_keys=True).encode()).hexdigest()!=receipt['sourceSHA256']:raise ValueError('PRODUCT_SOURCE_IDENTITY')
 with tarfile.open(fileobj=io.BytesIO(archive),mode='r:gz')as t:
  members=t.getmembers();names=[v.name for v in members]
  if set(names)!=set(pins)or len(names)!=count or any(not v.isfile()or v.size>2*MIB for v in members):raise ValueError('PRODUCT_FULL_SOURCE_ARCHIVE')
  for member in members:
   safe_relative(member.name,'planning/betaandroid01/native/'if receipt.get('freshRegistry17Authorized')is True else'native/nativejournal17/')
   if hashlib.sha256(t.extractfile(member).read()).hexdigest()!=pins[member.name]:raise ValueError('PRODUCT_ARCHIVED_INPUT_SHA')
 with zipfile.ZipFile(io.BytesIO(apk))as z:
  identity=json.loads(z.read('assets/source-identity.json'))
  if identity.get('format')!='aeris-betasim-product-source-identity'or identity.get('version')!=1 or identity.get('sourceSHA256')!=receipt['sourceSHA256']or identity.get('package')!=application or identity.get('production')is not False:raise ValueError('PRODUCT_PACKAGED_SOURCE_IDENTITY')
  raw=z.read('assets/product-protocol.json');h=hashlib.sha256(raw).hexdigest()
  if h!=receipt['productProtocolSHA256']or h!=identity.get('productProtocolSHA256'):raise ValueError('PRODUCT_PACKAGED_PROTOCOL_SHA')
  lifecycle=z.read('assets/journal-lifecycle17.json');lh=hashlib.sha256(lifecycle).hexdigest()
  if lh!=receipt.get('journalLifecycleProtocolSHA256')or lh!=identity.get('journalLifecycleProtocolSHA256'):raise ValueError('PRODUCT_NATIVE17_LIFECYCLE_PROTOCOL_SHA')
 return receipt

def _native_verify(receipt,archive,apk):
 if receipt.get('productKind')=='BETASIM_INTEGRATED':return _product_native_verify(receipt,archive,apk)
 if receipt.get('productionSigning') is not False or receipt.get('certificateSHA256')!=CERT or receipt.get('sourceCount')!=51 or type(receipt.get('sourceCount')) is not int or type(receipt.get('sourcePins')) is not dict or len(receipt['sourcePins'])!=51:raise ValueError('DEVELOPMENT_NATIVE51_RECEIPT')
 if hashlib.sha256(apk).hexdigest()!=receipt['sha256'] or len(apk)!=receipt['bytes']:raise ValueError('NATIVE_APK_HASH_SIZE')
 if hashlib.sha256(json.dumps(receipt['sourcePins'],sort_keys=True).encode()).hexdigest()!=receipt['sourceSHA256']:raise ValueError('NATIVE_SOURCE_IDENTITY')
 with tarfile.open(fileobj=io.BytesIO(archive),mode='r:gz') as t:
  members=t.getmembers();names=[x.name for x in members]
  if set(names)!=set(receipt['sourcePins']) or len(names)!=51 or any(not x.isfile() or x.size>2*MIB for x in members):raise ValueError('NATIVE51_INPUT_ARCHIVE')
  for x in members:
   safe_relative(x.name,'native/mission-runtime/')
   if hashlib.sha256(t.extractfile(x).read()).hexdigest()!=receipt['sourcePins'][x.name]:raise ValueError('NATIVE_RETAINED_INPUT_SHA')
 with zipfile.ZipFile(io.BytesIO(apk)) as z:
  identity=json.loads(z.read('assets/source-identity.json'))
  if identity.get('sourceSHA256')!=receipt['sourceSHA256'] or identity.get('package')!='vn.rtr.aeris.mission' or identity.get('production') is not False:raise ValueError('NATIVE_APK_PACKAGED_IDENTITY')
  for key,field in [('release','releaseProtocolSHA256'),('ioadmit','ioadmitProtocolSHA256'),('terminal','terminalProtocolSHA256'),('mission-bootstrap','missionProtocolSHA256')]:
   h=hashlib.sha256(z.read('assets/'+key+'-protocol.json')).hexdigest()
   if h!=receipt[field] or identity[field]!=h:raise ValueError('NATIVE_PACKAGED_PROTOCOL')
 return receipt

def freeze(root,native_receipt,qa_gate,*,label,_reuse_from=None,_reuse15_from=None,preview_only=False):
 if type(preview_only)is not bool:raise ValueError('CANDIDATE_PREVIEW_BOOLEAN')
 raw_root=Path(root).absolute()
 if any(p.is_symlink()for p in[raw_root,*raw_root.parents]):raise ValueError('CANDIDATE_ROOT_NO_SYMLINK')
 root=raw_root.resolve();repo=repository()
 def invoke(fd=None):
  if label==R2_LABEL and root==repo/'evidence/nativejournal17/candidates':
   scratch_parent=repo/'planning/betasim25/repair02'
   if any(path.is_symlink()for path in(scratch_parent,*scratch_parent.parents)):raise ValueError('R2_STAGING_PARENT_NO_SYMLINK')
   with tempfile.TemporaryDirectory(prefix='codex-tmp-r2-package-',suffix='-20261111',dir=scratch_parent)as staging:
    return _freeze(root,native_receipt,qa_gate,label,_reuse_from,_reuse15_from,preview_only,fd,Path(staging))
  return _freeze(root,native_receipt,qa_gate,label,_reuse_from,_reuse15_from,preview_only,fd)
 if not preview_only and root==repo/'evidence/nativejournal17/candidates':
  with _r1_publication_lock(root) as fd:return invoke(fd)
 return invoke()

def _freeze(root,native_receipt,qa_gate,label,_reuse_from,_reuse15_from,preview_only,publication_fd=None,staging=None):
 repo=repository();receipt_raw=Path(native_receipt).read_bytes();native=json.loads(receipt_raw);gate_raw=Path(qa_gate).read_bytes();gate=json.loads(gate_raw)
 campaign_root=root==repo/'evidence/nativejournal17/candidates'
 r1=campaign_root and label==r1_artifact_policy()['candidateLabel']
 r2=campaign_root and label==R2_LABEL
 if campaign_root and (native.get('productKind')!='BETASIM_INTEGRATED' or not (r1 or r2)):raise ValueError('RESERVE_EXACT_INTEGRATED_SCOPE')
 if label==R2_LABEL and not r2:raise ValueError('R2_RESERVE_EXACT_ARTIFACT_ROOT')
 if type(label)is not str or re.fullmatch('[a-z0-9-]{1,64}',label)is None or gate.get('status')!='PASS':raise ValueError('INDEPENDENT_CHANGED_CLOSURE_GATE_REQUIRED')
 payload={str(Path('aeris_runtime')/p.relative_to(PACKAGE_ROOT)):p.read_bytes() for p in sorted(PACKAGE_ROOT.rglob('*')) if p.is_file() and '__pycache__' not in p.parts and p.suffix in ('.py','.json','.txt','.parm')}
 source_pins={n:hashlib.sha256(raw).hexdigest() for n,raw in payload.items()}
 if gate.get('sourceSHA256')!=source_pins or gate.get('nativeBuildReceiptSHA256')!=hashlib.sha256(receipt_raw).hexdigest():raise ValueError('INDEPENDENT_GATE_EXACT_CHANGED_CLOSURE')
 if native.get('productKind')=='BETASIM_INTEGRATED'and root!=repo/'evidence/nativejournal17/candidates':raise ValueError('EXACT_NEW_PRODUCT_ARTIFACT_ROOT')
 product=None
 if native.get('productKind')=='BETASIM_INTEGRATED':
  from .product_inputs import validate
  product=validate()
  if gate.get('productSourceSHA256')!=product['pins']:raise ValueError('INDEPENDENT_PRODUCT_READONLY_GRAPH_GATE')
 if r2:
  from .product_inputs import read_graph
  if read_graph(PACKAGE_ROOT/'assets/product-input-closure.json',expected_raw_sha256=source_pins[PRODUCT_GRAPH_SOURCE])!=product:raise ValueError('R2_SOURCE_AND_GRAPH_JOIN')
  gate_raw=compact_qa_gate(gate,gate_raw)
 apk_path=(repo/native['apk']).resolve();archive_path=(repo/native['inputArchive']).resolve()
 if _reuse15_from is not None:
  predecessor=repo/OLD15_ARTIFACTS/'c26586cc36f2a540a001fb616460aad90255cb936b92cc4f76311609acc9ed4b'
  if root!=repo/ATOMIC_EVIDENCE/'candidates'or Path(_reuse15_from).resolve()!=predecessor.resolve()or Path(native_receipt).resolve()!=predecessor/'native-build-receipt.json'or _reuse_from is not None:raise ValueError('EXACT_NATIVE15_FRESH_ATOMIC_SCOPE_REUSE')
  inherited=load(predecessor,predecessor.name)
  if inherited['native']['APK_SHA256']!='f459c7a90d714afc653985607df0c29587ae1cdc57a97359787b131ad6e31425'or inherited['native']['sourceSHA256']!='43a694e73a077eb2ea06481aa68e010021e23e5bb3cf8b27b70bd0ae1814b5a7'or sha(native_receipt)!='f7edb0f26931d0f12a24b30577e863e76c006fe7941130ea53ef97b77d2918cb':raise ValueError('EXACT_INSTALLED_NATIVE15_ORIGINAL_RECEIPT')
  apk=(predecessor/'native.apk').read_bytes();original=(predecessor/'native-inputs.tar.gz').read_bytes()
  if hashlib.sha256(original).hexdigest()!='500ceb18a23c23e5e6bd43fcfbcd3af15822960a497584c4756a2e6602028118':raise ValueError('EXACT_NATIVE15_GZIP_BYTES')
 elif _reuse_from is None:
  if root!=repo/'evidence/nativejournal17/candidates'or apk_path.parent!=root or archive_path.parent!=root or native.get('journalLifecycleProtocolSHA256')is None:raise ValueError('EXACT_NEW_NATIVE17_BUILD_SOURCE_ROOT')
  apk=apk_path.read_bytes();original=archive_path.read_bytes()
 else:
  fixed='13255030352488d60e805b108939725f1e438b93551cdb9adcc4bb46784e46f9'
  predecessor=repo/'evidence/runtime-navigation12/candidates'/fixed
  if Path(_reuse_from).resolve()!=predecessor.resolve()or Path(native_receipt).resolve()!=predecessor/'native-build-receipt.json':raise ValueError('EXACT_UNCHANGED_NAVIGATION12_NATIVE_REUSE')
  inherited=load(predecessor,fixed)
  if inherited['native']['APK_SHA256']!='eb83d04026cc4b5da6962d7efb6578542b573758c4269969fc87dc53087fd9f1'or sha(native_receipt)!=inherited['native']['buildReceiptSHA256']:raise ValueError('UNCHANGED_NATIVE12_ORIGINAL_RECEIPT')
  apk=(predecessor/'native.apk').read_bytes();original=(predecessor/'native-inputs.tar.gz').read_bytes()

 if hashlib.sha256(original).hexdigest()!=native['inputArchiveSHA256']:raise ValueError('NATIVE_BUILD_INPUT_ARCHIVE_SHA')
 archive=original if original[:2]==b'\x1f\x8b' else gzip.compress(original,mtime=0);_native_verify(native,archive,apk)
 extras={'native.apk':apk,'native-inputs.tar.gz':archive,'native-build-receipt.json':receipt_raw,'qa-gate.json':gate_raw}
 # Build the exact immutable manifest and allocation plan BEFORE any write.
 store=root/'objects';unique={hashlib.sha256(v).hexdigest():v for v in[*payload.values(),*extras.values()]};held_native=[(apk_path,apk),(archive_path,archive)]if native.get('productKind')=='BETASIM_INTEGRATED'and _reuse_from is None and _reuse15_from is None else[]
 origins,reuse=immutable_object_plan(root,unique,held_native);objects={name:(hashlib.sha256(raw).hexdigest(),store/hashlib.sha256(raw).hexdigest())for name,raw in payload.items()};extra_objects={name:(hashlib.sha256(raw).hexdigest(),store/hashlib.sha256(raw).hexdigest())for name,raw in extras.items()}
 compressed,staging_cut=stage_objects(root,staging,PACKAGE_ROOT,payload,origins)if r2 else ({},{})
 external={name:sha(repo/name) for name in LEAVES}
 for variant in ('nominal','loss'):
  for name in ('run-profile02.json','control.parm','typed-profile.json'):
   rel='pilot/betaintegrated01/cockpit04/profiles/'+variant+'/'+name;external[rel]=sha(repo/rel)
 for rel in ('runtime/betaintegrated01/dist/arducopter-m1-stagepipe-03','runtime/betaintegrated01/dist/clockprobe','runtime/betaintegrated01/dist/copter.parm'):external[rel]=sha(repo/rel)
 manifest={'format':'aeris-runtime-candidate','version':1,'label':label,'sourceSHA256':source_pins,'externalFrozenSHA256':external,'native':{'package':'vn.rtr.aeris.mission','APK_SHA256':native['sha256'],'sourceSHA256':native['sourceSHA256'],'buildReceiptSHA256':hashlib.sha256(receipt_raw).hexdigest(),'sourcePins':native['sourcePins'],'developmentOnly':True},'retainedObjects':{n:h for n,(h,p) in extra_objects.items()},'qaGateSHA256':hashlib.sha256(gate_raw).hexdigest(),'activeSourceMayChangeAfterAttempt':True,'artifactCapBytes':CAP,'simulationOnly':True}
 if product is not None:
  manifest['productSourceSHA256']=product['pins'];manifest['productInputClosure']=product;manifest['native'].update(productKind='BETASIM_INTEGRATED',productProtocolSHA256=native['productProtocolSHA256'],journalLifecycleProtocolSHA256=native['journalLifecycleProtocolSHA256'],package=native.get('package','vn.rtr.aeris.mission'),activity='vn.rtr.aeris.mission.ProductActivity'if native.get('package')=='vn.rtr.aeris.betasim09'else'.ProductActivity')
 if native.get('productKind')=='BETASIM_INTEGRATED':manifest['immutableObjectReuse']=reuse
 if r1:
  manifest['artifactReserveDecisionSHA256']=R1_RESERVE_SHA256
  manifest['externalFrozenSHA256'][R1_RESERVE_DECISION]=R1_RESERVE_SHA256
 if r2:
  manifest['artifactReserveDecisionSHA256']=R2_RESERVE_SHA256
  manifest['externalFrozenSHA256'][R2_RESERVE_DECISION]=R2_RESERVE_SHA256
  manifest['compressedSourceObjects']={name:{'sha256':h,'chargedBytes':compressed[h].bytes}for name,(h,_)in objects.items()if h in compressed}
 digest=hashlib.sha256(canonical(manifest)).hexdigest();target=root/digest
 if target.exists():raise ValueError('CANDIDATE_EXISTS_NO_REWRITE')
 destinations=[target/'candidate.json',target/'candidate.sha256',*[target/'source'/n for n in payload],*[target/n for n in extras],*[store/h for h in unique]];directories=set()
 for destination in destinations:
  parent=destination.parent
  while parent.is_relative_to(root):
   if not parent.exists():directories.add(parent)
   if parent==root:break
   parent=parent.parent
 round4=lambda n:((n+4095)//4096)*4096
 new_objects=sum(compressed[h].bytes if h in compressed else round4(len(raw))for h,raw in unique.items()if h not in origins);manifest_bytes=canonical(compact_manifest(manifest) if r2 else manifest)+b'\n';namespace_bytes=round4(len(manifest_bytes))+round4(65)+len(directories)*4096;additional=new_objects+namespace_bytes;before=allocated_artifact_union(root)
 if r1:r1_verify_artifact_namespace(root)
 if r2:r2_verify_artifact_namespace(root)
 reserve_projection=r1_publication_projection(before,additional,label) if r1 else r2_publication_projection(before,additional,label) if r2 else None
 if (reserve_projection is not None and reserve_projection['admitted'] is not True) or not artifact_cap_admitted(before+additional)or shutil.disk_usage(repo).free-additional<10*2**30+256*MIB:raise ValueError('CANDIDATE_PREFLIGHT_ARTIFACT20MiB_DISK10GiB:'+str({'current':before,'newObjects':new_objects,'manifestAndDirectoryBound':namespace_bytes,'newDirectoryCount':len(directories),'projected':before+additional,'cap':CAP,'artifactReserve':reserve_projection}))
 reuse_before={h:{'origin':str(path.relative_to(repo)),'mode':stat.S_IMODE(path.stat().st_mode),'linkCount':path.stat().st_nlink,'sha256':sha(path)}for h,path in origins.items()}
 # IPC10 reuses the selected APK/archive as already immutable inputs. Never
 # chmod old artifacts, mutate their bytes or reset native lifetime state.
 for path,raw in held_native:
  if path.parent!=repo/'evidence/nativejournal17/candidates'or _readonly_content_origin(path,hashlib.sha256(raw).hexdigest(),raw)is None:raise ValueError('RETAINED_NATIVE_HOLD_DRIFT')
 if preview_only:
  result={'status':'PURE_FREEZE_ALLOCATION_PREVIEW_NO_MUTATION','path':str(target),'sha256':digest,'sourceFiles':len(payload),'nativeAPKSHA256':native['sha256'],'allocationPreflight':{'beforeBytes':before,'newObjectBoundBytes':new_objects,'manifestAndDirectoryBoundBytes':namespace_bytes,'projectedBytes':before+additional,'cap':CAP,'artifactReserve':reserve_projection},'sourceAndGateValidated':True,'candidateCreated':False,'oldNativeModeOrBytesChanged':False,'immutableOrigins':reuse_before}
  if r2:
   result.update(status='R2_ALLOCATION_PREVIEW_NO_ARTIFACT_MUTATION',compressedSourceObjects=manifest['compressedSourceObjects'],compressionStaging=staging_cut)
  return result
 if campaign_root:
  if publication_fd is None:raise ValueError('CAMPAIGN_PUBLICATION_FENCE_REQUIRED')
  # The candidate directory is the first durable publication. Even an empty
  # failed prefix changes the pinned namespace and forbids another attempt.
  target.mkdir()
  os.fsync(publication_fd)
 root.mkdir(parents=True,exist_ok=True);store.mkdir(exist_ok=True)
 for h,item in compressed.items():
  source=item.path;info=source.lstat()
  if charged_bytes(source,info)!=item.bytes or not is_compressed(info):raise ValueError('R2_STAGED_ALLOCATION_CHANGED')
  _,object_path=_object(store,unique[h],source)
  destination=object_path.lstat()
  if (destination.st_dev,destination.st_ino)!=(info.st_dev,info.st_ino)or charged_bytes(object_path,destination)!=item.bytes:raise ValueError('R2_STAGED_HARDLINK_JOIN')
 objects={name:_object(store,raw,origins.get(hashlib.sha256(raw).hexdigest()))for name,raw in payload.items()};extra_objects={name:_object(store,raw,origins.get(hashlib.sha256(raw).hexdigest()))for name,raw in extras.items()}
 if not campaign_root:target.mkdir()
 (target/'source').mkdir()
 for name,(h,obj) in objects.items():dest=target/'source'/name;dest.parent.mkdir(parents=True,exist_ok=True);os.link(obj,dest)
 for name,(h,obj) in extra_objects.items():os.link(obj,target/name)
 for directory in sorted([p for p in target.rglob('*') if p.is_dir()],key=lambda p:len(p.parts),reverse=True):
  fd=os.open(directory,os.O_RDONLY)
  try:os.fsync(fd)
  finally:close_fd(fd)
 put(target/'candidate.json',manifest_bytes);put(target/'candidate.sha256',(digest+'\n').encode());(target/'candidate.json').chmod(0o444);(target/'candidate.sha256').chmod(0o444)
 after=allocated_artifact_union(root)
 if not artifact_cap_admitted(after):raise ValueError('ARTIFACT20MiB_FAILED_PREFIX_RETAINED')
 if r1:
  r1_verify_artifact_namespace(root,digest)
  if r1_publication_projection(before,after-before,label)['admitted'] is not True:raise ValueError('R1_RESERVE_FAILED_PREFIX_RETAINED')
 if r2:
  r2_verify_artifact_namespace(root,digest)
  if r2_publication_projection(before,after-before,label)['admitted'] is not True:raise ValueError('R2_RESERVE_FAILED_PREFIX_RETAINED')
 return {'path':str(target),'sha256':digest,'allocatedUniqueBytes':after,'sourceFiles':len(payload),'nativeAPKSHA256':native['sha256'],'allocationPreflight':{'beforeBytes':before,'newObjectBoundBytes':new_objects,'manifestAndDirectoryBoundBytes':namespace_bytes,'projectedBytes':before+additional,'artifactReserve':reserve_projection},'immutableReuseLinks':[{'sha256':h,**row,'linkCountAfter':origins[h].stat().st_nlink,'modeAfter':stat.S_IMODE(origins[h].stat().st_mode),'bytesUnchanged':sha(origins[h])==h}for h,row in reuse_before.items()]}
def freeze_reusing_native(root,predecessor,qa_gate,*,label):
 """Package exact N12 development bytes; no new build/sign receipt is issued."""
 predecessor=Path(predecessor).resolve()
 return freeze(root,predecessor/'native-build-receipt.json',qa_gate,label=label,_reuse_from=predecessor)

def freeze_reusing_native15(root,predecessor,qa_gate,*,label):
 """One fresh atomic scope, exact installed f459 bytes; no build or install."""
 predecessor=Path(predecessor).resolve()
 return freeze(root,predecessor/'native-build-receipt.json',qa_gate,label=label,_reuse15_from=predecessor)

def load(path,expected_sha):
 path=Path(path).absolute();v=read_manifest(path);path=path.resolve()
 if type(expected_sha)is not str or re.fullmatch('[a-f0-9]{64}',expected_sha)is None or hashlib.sha256(canonical(v)).hexdigest()!=expected_sha or v.get('format')!='aeris-runtime-candidate' or type(v.get('version'))is not int or v['version']!=1 or v.get('simulationOnly')is not True:raise ValueError('CANDIDATE_DIGEST_SCHEMA')
 if v.get('label')==R2_LABEL and (v.get('artifactReserveDecisionSHA256')!=R2_RESERVE_SHA256 or v['externalFrozenSHA256'].get(R2_RESERVE_DECISION)!=R2_RESERVE_SHA256 or v['native'].get('productKind')!='BETASIM_INTEGRATED' or path.parent!=repository()/'evidence/nativejournal17/candidates' or path.name!=expected_sha):raise ValueError('R2_MANIFEST_EXACT_PUBLICATION_SCOPE')
 for name,h in v['sourceSHA256'].items():
  safe_relative(name,'aeris_runtime/');p=path/'source'/name
  if p.is_symlink() or sha(p)!=h:raise ValueError('CANDIDATE_CODE_DRIFT:'+name)
  if v['native'].get('productKind')=='BETASIM_INTEGRATED'and(any(q.is_symlink()for q in[p,*p.parents])or not stat.S_ISREG(p.stat().st_mode)or p.stat().st_mode&0o222):raise ValueError('PRODUCT_CODE_NOT_IMMUTABLE_REGULAR_SOURCE')
 for name,h in v['externalFrozenSHA256'].items():
  safe_relative(name)
  if sha(repository()/name)!=h:raise ValueError('FROZEN_LEAF_DRIFT:'+name)
 if v['native'].get('productKind')=='BETASIM_INTEGRATED':
  from .product_inputs import validate
  product=validate(v.get('productInputClosure'))
  if v.get('productSourceSHA256')!=product['pins']:raise ValueError('PRODUCT_TRANSITIVE_READONLY_SOURCE_DRIFT')
 reuse=v.get('immutableObjectReuse')
 if reuse is not None:
  if reuse.get('version')!=1 or reuse.get('writablePlanningSourceLinked')is not False or reuse.get('oldOriginModeOrBytesChanged')is not False:raise ValueError('IMMUTABLE_REUSE_SCHEMA')
  pools=reuse['poolRoots'];expected=[str(Path(OLD15_ARTIFACTS)/'objects'),str(Path(ATOMIC_EVIDENCE)/'candidates/objects')]
  if path.parent in(repository()/'evidence/hosthealth-ipc10/candidates',repository()/'evidence/hostdiag11/candidates',repository()/'evidence/vidlife12/candidates',repository()/'evidence/navfix13/candidates',repository()/'evidence/hostisolate14/candidates',repository()/'evidence/writerstage15/candidates',repository()/'evidence/missionintegrated16/candidates',repository()/'evidence/nativejournal17/candidates'):expected+=[str(Path('evidence/betasim-integrated01/candidates/objects'))]
  if path.parent in(repository()/'evidence/hostdiag11/candidates',repository()/'evidence/vidlife12/candidates',repository()/'evidence/navfix13/candidates',repository()/'evidence/hostisolate14/candidates',repository()/'evidence/writerstage15/candidates',repository()/'evidence/missionintegrated16/candidates',repository()/'evidence/nativejournal17/candidates'):expected+=[str(Path('evidence/hosthealth-ipc10/candidates/objects'))]
  if path.parent in(repository()/'evidence/vidlife12/candidates',repository()/'evidence/navfix13/candidates',repository()/'evidence/hostisolate14/candidates',repository()/'evidence/writerstage15/candidates',repository()/'evidence/missionintegrated16/candidates',repository()/'evidence/nativejournal17/candidates'):expected+=['evidence/hostdiag11/candidates/objects']
  if path.parent in(repository()/'evidence/navfix13/candidates',repository()/'evidence/hostisolate14/candidates',repository()/'evidence/writerstage15/candidates',repository()/'evidence/missionintegrated16/candidates',repository()/'evidence/nativejournal17/candidates'):expected+=['evidence/vidlife12/candidates/objects']
  if path.parent in(repository()/'evidence/hostisolate14/candidates',repository()/'evidence/writerstage15/candidates',repository()/'evidence/missionintegrated16/candidates',repository()/'evidence/nativejournal17/candidates'):expected+=['evidence/navfix13/candidates/objects']
  if path.parent in(repository()/'evidence/writerstage15/candidates',repository()/'evidence/missionintegrated16/candidates',repository()/'evidence/nativejournal17/candidates'):expected+=['evidence/hostisolate14/candidates/objects']
  if path.parent in(repository()/'evidence/missionintegrated16/candidates',repository()/'evidence/nativejournal17/candidates'):expected+=['evidence/writerstage15/candidates/objects']
  if path.parent==repository()/'evidence/nativejournal17/candidates':expected+=['evidence/missionintegrated16/candidates/objects']
  if pools!=expected:raise ValueError('IMMUTABLE_REUSE_DECLARED_POOLS')
  for h,row in reuse['objects'].items():
   if re.fullmatch('[a-f0-9]{64}',h)is None or type(row.get('bytes'))is not int or row['bytes']<0 or type(row.get('mode'))is not int or row['mode']&0o222:raise ValueError('IMMUTABLE_REUSE_VALUE_SCHEMA')
   if'heldNative'in row:
    if set(row)!={'heldNative','bytes','mode'}:raise ValueError('IMMUTABLE_HELD_NATIVE_SCHEMA')
    safe_relative(row['heldNative']);origin=repository()/row['heldNative']
    if origin.parent!=(path.parent if path.parent==repository()/'evidence/nativejournal17/candidates'else repository()/'evidence/betasim-integrated01/candidates'if path.parent in(repository()/'evidence/hosthealth-ipc10/candidates',repository()/'evidence/hostdiag11/candidates',repository()/'evidence/vidlife12/candidates',repository()/'evidence/navfix13/candidates',repository()/'evidence/hostisolate14/candidates',repository()/'evidence/writerstage15/candidates',repository()/'evidence/missionintegrated16/candidates',repository()/'evidence/nativejournal17/candidates')else path.parent)or h not in(v['retainedObjects']['native.apk'],v['retainedObjects']['native-inputs.tar.gz']):raise ValueError('IMMUTABLE_HELD_NATIVE_SELECTED_SCOPE')
   else:
    if set(row)!={'pool','bytes','mode'}or type(row['pool'])is not int or not 0<=row['pool']<len(pools):raise ValueError('IMMUTABLE_OLD_POOL_SCHEMA')
    origin=repository()/pools[row['pool']]/h
   if any(p.is_symlink()for p in[origin,*origin.parents])or not origin.is_file()or stat.S_IMODE(origin.stat().st_mode)!=row['mode']or origin.stat().st_size!=row['bytes']or sha(origin)!=h:raise ValueError('IMMUTABLE_REUSE_ORIGIN_DRIFT')
 for name,h in v['retainedObjects'].items():
  safe_relative(name)
  if sha(path/name)!=h:raise ValueError('RETAINED_CANDIDATE_OBJECT_DRIFT')
 if v.get('label')==R2_LABEL:
  _verify_r2_qa(path,v)
  recorded=v.get('compressedSourceObjects')
  if not isinstance(recorded,dict)or not set(recorded)<=v['sourceSHA256'].keys():raise ValueError('R2_COMPRESSED_SOURCE_MANIFEST')
  for name,row in recorded.items():
   original=path/'source'/name
   value=original.lstat()
   if not is_compressed(value)or row!={'sha256':v['sourceSHA256'][name],'chargedBytes':charged_bytes(original,value)}:raise ValueError('R2_COMPRESSED_SOURCE_ALLOCATION_DRIFT')
 receipt=json.loads((path/'native-build-receipt.json').read_bytes());_native_verify(receipt,(path/'native-inputs.tar.gz').read_bytes(),(path/'native.apk').read_bytes())
 if sha(path/'native-build-receipt.json')!=v['native']['buildReceiptSHA256'] or receipt['sourcePins']!=v['native']['sourcePins'] or receipt['sourceSHA256']!=v['native']['sourceSHA256'] or receipt['sha256']!=v['native']['APK_SHA256']:raise ValueError('RETAINED_NATIVE_MANIFEST_BINDING')
 return v
