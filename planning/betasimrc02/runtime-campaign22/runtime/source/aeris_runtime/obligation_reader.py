"""Bounded filesystem reads for the unified cold resource model.

No ledger construction, locks, writes or processes. Full original semantic
validators remain source-owned adapters; a digest alone is not publication proof.
"""
from dataclasses import dataclass
from pathlib import Path
import hashlib,json,os,stat
from .resource_model import Observation,need,uint

@dataclass(frozen=True)
class Original:
 path:str
 raw:bytes
 sha256:str
 physical:int
 inode:tuple
 identity:tuple=()

@dataclass(frozen=True)
class FilesystemCut:
 source:str
 identity:str
 metadata_bytes:int
 originals:tuple
 inventory_json:bytes

 def original(self,path):
  for key,original in self.originals:
   if key==path:return original
  raise ValueError('CUT_UNDECLARED_ORIGINAL')

def _identity(s):
 return(s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_size,s.st_blocks,s.st_mtime_ns,s.st_ctime_ns)

def read_original(root,relative,*,maximum_logical,maximum_physical):
 """Open every path component relative to the prior NOFOLLOW directory fd."""
 root=Path(root).absolute();relative=Path(relative)
 uint(maximum_logical,'ORIGINAL_LOGICAL_BOUND');uint(maximum_physical,'ORIGINAL_PHYSICAL_BOUND')
 need(not relative.is_absolute()and relative.parts and all(x not in ('..','.')for x in relative.parts),'ORIGINAL_RELATIVE_PATH')
 fd=os.open('/',os.O_RDONLY|os.O_DIRECTORY);opened=[fd]
 try:
  for part in root.parts[1:]:
   fd=os.open(part,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=fd);opened.append(fd)
  for part in relative.parts[:-1]:
   fd=os.open(part,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=fd);opened.append(fd)
  file_fd=os.open(relative.name,os.O_RDONLY|os.O_NOFOLLOW,dir_fd=fd);opened.append(file_fd)
  before=os.fstat(file_fd)
  need(stat.S_ISREG(before.st_mode)and before.st_nlink==1,'ORIGINAL_REGULAR_SINGLE_LINK')
  need(before.st_size<=maximum_logical and before.st_blocks*512<=maximum_physical,'ORIGINAL_BOUNDED_BYTES')
  chunks=[];left=maximum_logical+1
  while left:
   raw=os.read(file_fd,min(left,65536))
   if not raw:break
   chunks.append(raw);left-=len(raw)
  raw=b''.join(chunks);after=os.fstat(file_fd)
  need(_identity(before)==_identity(after)and len(raw)==before.st_size,'ORIGINAL_CHANGED_DURING_READ')
  # Reopen the directory entry: replacement after open is not an original join.
  entry=os.stat(relative.name,dir_fd=fd,follow_symlinks=False)
  need(_identity(entry)==_identity(after),'ORIGINAL_REPLACED_DURING_READ')
  return Original(str(root/relative),raw,hashlib.sha256(raw).hexdigest(),before.st_blocks*512,(before.st_dev,before.st_ino),_identity(before))
 finally:
  for opened_fd in reversed(opened):os.close(opened_fd)

def exact_json(original):
 value=json.loads(original.raw)
 raw=(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
 need(raw==original.raw,'ORIGINAL_CANONICAL_JSON')
 need(type(value)is dict,'ORIGINAL_JSON_OBJECT')
 return value

def observe_bound_json(root,obligation,*,expected_sha256,expected_fields,source,maximum_logical=None,mutable=False):
 """Read a declared immutable original with exact digest AND typed joins.

Source-owned adapters must supply the already verified original reference and
all required schema joins (including role/slot/candidate/source). This helper
never infers publication from a filename, existence, status PASS or caller bool.
"""
 need(type(expected_sha256)is str and len(expected_sha256)==64 and all(x in '0123456789abcdef'for x in expected_sha256),'ORIGINAL_EXPECTED_SHA')
 need(type(expected_fields)is dict and expected_fields,'ORIGINAL_REQUIRED_JOINS')
 need(type(source)is str and len(source)==64 and all(x in '0123456789abcdef'for x in source),'ORIGINAL_SOURCE_BINDING')
 try:
  original=read_original(root,obligation.path,maximum_logical=obligation.maximum if maximum_logical is None else maximum_logical,maximum_physical=obligation.maximum)
 except FileNotFoundError:
  return Observation(obligation.identity,'UNPUBLISHED')
 except (OSError,ValueError)as error:
  return Observation(obligation.identity,'INVALID',reason=type(error).__name__+':'+str(error)[:160])
 try:
  need(original.sha256==expected_sha256,'ORIGINAL_REFERENCE_SHA')
  value=exact_json(original)
  for key,expected in expected_fields.items():
   need(key in value and type(value[key])is type(expected)and value[key]==expected,'ORIGINAL_TYPED_JOIN:'+key)
  status='MATERIALIZED'if mutable else'PUBLISHED'
  # Direct reads intentionally carry no Inventory-cut credit. Admission uses
  # observe_cut_json only after collect_cut and full source semantic adapters.
  return Observation(obligation.identity,status,original.physical,len(original.raw),original.sha256,source=source,role=obligation.role,slot=obligation.slot)
 except (ValueError,KeyError,TypeError)as error:
  return Observation(obligation.identity,'INVALID',original.physical,len(original.raw),original.sha256,str(error)[:160])

def read_set(root,specs):
 """The exact declared paths only; reject inode aliasing across obligations."""
 originals={};inodes=set()
 for obligation,logical in specs:
  row=read_original(root,obligation.path,maximum_logical=logical,maximum_physical=obligation.maximum)
  need(row.inode not in inodes,'ORIGINAL_OBLIGATION_ALIAS')
  inodes.add(row.inode);originals[obligation.identity]=row
 return originals

def collect_cut(root,specs,inventory,*,source):
 """One cold scan bracketed by stable reads; no locks/files are created.

The selected entry binds `inventory` to its genuine source-owned Inventory and
holds the original cold ownership fences. This generic helper is no authority.
"""
 need(type(source)is str and len(source)==64 and all(x in '0123456789abcdef'for x in source),'CUT_SOURCE')
 specs=tuple(specs)
 need(0<len(specs)<=256 and len({o.identity for o,_ in specs})==len(specs)and len({o.path for o,_ in specs})==len(specs),'CUT_FINITE_EXACT_SPECS')
 def read_all():
  rows={};inodes=set()
  for obligation,logical in specs:
   try:original=read_original(root,obligation.path,maximum_logical=logical,maximum_physical=obligation.maximum)
   except FileNotFoundError:original=None
   if original is not None:
    need(original.inode not in inodes,'CUT_ORIGINAL_ALIAS');inodes.add(original.inode)
   rows[obligation.path]=original
  return rows
 before=read_all();actual=inventory();after=read_all()
 need(type(actual)is dict and type(actual.get('metadataBytes'))is int and actual['metadataBytes']>=0,'CUT_GENUINE_INVENTORY_SHAPE')
 need(before==after,'CUT_ORIGINALS_DRIFTED_ACROSS_INVENTORY')
 membership=actual.get('metadataOriginals')
 need(type(membership)is dict,'CUT_INVENTORY_MEMBERSHIP_REQUIRED')
 requested={str(Path(root).absolute()/o.path)for o,_ in specs}
 need(set(membership)<=requested,'CUT_INVENTORY_UNREQUESTED_MEMBERSHIP')
 for relative,original in after.items():
  absolute=str(Path(root).absolute()/relative)
  if original is None:need(absolute not in membership,'CUT_INVENTORY_ABSENT_ORIGINAL_JOIN')
  else:need(absolute in membership and type(membership[absolute])in(tuple,list)and tuple(membership[absolute])==original.identity,'CUT_INVENTORY_ORIGINAL_MEMBERSHIP_JOIN')
 need(actual['metadataBytes']>=sum(x.physical for x in after.values()if x is not None),'CUT_INVENTORY_OMITS_ORIGINAL')
 raw=(json.dumps(actual,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
 proof={'source':source,'inventorySHA256':hashlib.sha256(raw).hexdigest(),'originals':{key:None if value is None else {'path':value.path,'identity':value.identity,'sha256':value.sha256,'physical':value.physical}for key,value in sorted(after.items())}}
 digest=hashlib.sha256((json.dumps(proof,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()).hexdigest()
 return FilesystemCut(source,digest,actual['metadataBytes'],tuple(sorted(after.items())),raw)

def observe_cut_json(cut,obligation,*,expected_sha256,expected_fields,mutable=False):
 need(type(cut)is FilesystemCut,'CUT_ORIGINAL_READER')
 original=cut.original(obligation.path)
 if original is None:return Observation(obligation.identity,'UNPUBLISHED')
 try:
  need(type(expected_sha256)is str and len(expected_sha256)==64 and original.sha256==expected_sha256,'ORIGINAL_REFERENCE_SHA')
  need(type(expected_fields)is dict and expected_fields,'ORIGINAL_REQUIRED_JOINS')
  value=exact_json(original)
  for key,expected in expected_fields.items():
   need(key in value and type(value[key])is type(expected)and value[key]==expected,'ORIGINAL_TYPED_JOIN:'+key)
  return Observation(obligation.identity,'MATERIALIZED'if mutable else'PUBLISHED',original.physical,len(original.raw),original.sha256,source=cut.source,role=obligation.role,slot=obligation.slot,cut_id=cut.identity)
 except (ValueError,KeyError,TypeError)as error:
  return Observation(obligation.identity,'INVALID',original.physical,len(original.raw),original.sha256,str(error)[:160])

def snapshot_from_cut(catalogue,cut,owner_state=None,observations=(),*,expected_current=None):
 """Use inseparable actual/cut ID; an old or lowered numeric scan is refusal."""
 from .resource_model import snapshot
 need(type(cut)is FilesystemCut and cut.source==catalogue.source,'CUT_SOURCE_OWNED_SNAPSHOT')
 if expected_current is not None:
  need(type(expected_current)is int and expected_current==cut.metadata_bytes,'CUT_STALE_OR_MIXED_ACTUAL')
 return snapshot(catalogue,cut.metadata_bytes,owner_state,observations,inventory_cut_id=cut.identity)

def recheck_cut_originals(root,catalogue,cut):
 """Claim's bounded pre-mutation check, not a second Inventory scan."""
 need(type(cut)is FilesystemCut and cut.source==catalogue.source,'CUT_SOURCE_OWNED_RECHECK')
 for obligation in catalogue.obligations:
  expected=cut.original(obligation.path)
  try:actual=read_original(root,obligation.path,maximum_logical=obligation.maximum,maximum_physical=obligation.maximum)
  except FileNotFoundError:actual=None
  need(actual==expected,'CUT_ORIGINAL_CHANGED_BEFORE_CLAIM:'+obligation.identity)
 return True
