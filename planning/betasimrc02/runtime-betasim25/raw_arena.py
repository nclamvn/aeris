"""One source-bound sparse arena; stream order survives arbitrary interleaving.

EOF/sparse length never means observed data. Only verified cursor/range facts
identify originals. ACTIVE, pending or torn producer state grants no restart.
"""
from pathlib import Path
from dataclasses import dataclass
import hashlib,os,stat,threading
from . import lifecycle as L
from .factored_control import RAW_BYTES,canonical,sha,range_ref
STREAMS=('stdout','stderr')

def need(ok,code):
 if not ok:raise ValueError('LIFECYCLE23_ARENA_'+code)
def identity(st):return(st.st_dev,st.st_ino,st.st_mode,st.st_nlink,st.st_size)

def _open(path,expected=None,flags=os.O_RDONLY):
 path=Path(path);need(path==L.EVIDENCE/'raw-arena.bin'and not any(p.is_symlink()for p in[path,*path.parents]),'FIXED_ORIGINAL_PATH')
 fd=os.open(path,flags|os.O_NOFOLLOW)
 try:
  st=os.fstat(fd);current=path.lstat();need(identity(st)==identity(current)and stat.S_ISREG(st.st_mode)and st.st_nlink==1 and st.st_size==RAW_BYTES and st.st_blocks*512<=RAW_BYTES,'ORIGINAL_ARENA_GEOMETRY')
  if expected is not None:need((st.st_dev,st.st_ino)==tuple(expected),'ORIGINAL_ARENA_INODE')
  return fd,st
 except BaseException:os.close(fd);raise

def read_range(ref,*,path,context,counts,arena_identity):
 need(type(ref)is dict and set(ref)=={'format','version','path','stream','offset','bytes','sha256','sourceContextSHA256'},'RANGE_SCHEMA')
 need(ref['format']=='aeris-raw-arena-range'and type(ref['version'])is int and ref['version']==1 and ref['path']==str(path)and ref['stream']in STREAMS and ref['sourceContextSHA256']==sha(canonical(context)),'VERSIONED_RANGE_CONTEXT')
 for k in('offset','bytes'):need(type(ref[k])is int and 0<=ref[k]<=RAW_BYTES,'RANGE_INTEGER')
 need(type(counts)is dict and set(counts)==set(STREAMS)and all(type(x)is int and 0<=x<=RAW_BYTES for x in counts.values())and sum(counts.values())<=RAW_BYTES,'COMMITTED_COUNTS_NOT_SPARSE_EOF')
 need(ref['offset']+ref['bytes']<=counts[ref['stream']],'RANGE_WITHIN_COMMITTED_BYTES')
 offset=ref['offset']if ref['stream']=='stdout'else RAW_BYTES-ref['offset']-ref['bytes']
 with L.envelope_locked():
  fd,before=_open(path,arena_identity)
  try:
   raw=os.pread(fd,ref['bytes'],offset);after=os.fstat(fd)
   need(identity(before)==identity(after)and before.st_mtime_ns==after.st_mtime_ns and before.st_ctime_ns==after.st_ctime_ns,'RANGE_CHANGED_DURING_READ')
  finally:os.close(fd)
 if ref['stream']=='stderr':raw=raw[::-1]
 need(len(raw)==ref['bytes']and sha(raw)==ref['sha256'],'EXACT_ORIGINAL_RANGE_SHA')
 return raw

@dataclass(frozen=True)
class ReadTicket:
 pid:int
 thread:int
 role:str
 sequence:int
 stream:str
 maximum:int
 start:tuple

class Arena:
 def __init__(self,journal):
  self.journal=journal;self.path=L.EVIDENCE/'raw-arena.bin';self.ticket=None;self.failed=False;self.durable_counts=None
 def ensure(self):
  with L.locked():
   state=self.journal.cursor;need(state['phase']=='ACTIVE','DURABLE_INTENT_BEFORE_ARENA_OR_PRODUCER')
   if self.path.exists():
    fd,st=_open(self.path,(state['device'],state['inode']));os.close(fd);return
   need(not self.path.is_symlink()and state['device']==state['inode']==0 and state['stdout']==state['stderr']==0,'NEW_ARENA_ONLY')
   need(L.physical(L.ENVELOPE_ROOT)+RAW_BYTES+4096<=L.LIMIT,'ARENA_WHOLE_RESERVATION')
   fd=os.open(self.path,os.O_RDWR|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
   try:
    os.ftruncate(fd,RAW_BYTES);os.fsync(fd);st=os.fstat(fd);need(st.st_size==RAW_BYTES and st.st_blocks*512<=RAW_BYTES,'SPARSE_ALLOCATION_IS_NOT_OBSERVATION')
   finally:os.close(fd)
   directory=os.open(self.path.parent,os.O_RDONLY|os.O_DIRECTORY)
   try:os.fsync(directory)
   finally:os.close(directory)
   self.journal.bind_arena(st.st_dev,st.st_ino)
 def capacity(self):
  s=self.journal.cursor;need(s['phase']=='ACTIVE'and not self.failed,'LIVE_ROLE')
  global_remaining=RAW_BYTES-s['stdout']-s['stderr'];role_remaining=RAW_BYTES-(s['stdout']-s['start_stdout'])-(s['stderr']-s['start_stderr'])
  return min(global_remaining,role_remaining)
 def reserve_read(self,stream,maximum=8192):
  need(stream in STREAMS and type(maximum)is int and 0<maximum<=8192,'READ_REQUEST')
  with L.locked():
   need(self.ticket is None and not self.failed,'ONE_USE_READ_RESERVATION');s=self.journal.cursor
   available=self.capacity();need(available>0,'RAW_QUOTA_EXHAUSTED_BEFORE_READ_INCOMPLETE')
   allowed=min(maximum,available);self.journal.reserve_read(stream,allowed)
   s=self.journal.cursor;t=ReadTicket(os.getpid(),threading.get_ident(),s['role'],s['generation'],stream,allowed,(s['stdout'],s['stderr']));self.ticket=t;return t
 def accept(self,ticket,raw):
  need(type(ticket)is ReadTicket and ticket is self.ticket and ticket.pid==os.getpid()and ticket.thread==threading.get_ident()and type(raw)is bytes and len(raw)<=ticket.maximum,'EXACT_ADMITTED_OS_READ')
  self.ticket=None
  with L.locked():
   s=self.journal.cursor;need(s['phase']=='ACTIVE'and s['role']==ticket.role and s['generation']==ticket.sequence and(s['stdout'],s['stderr'])==ticket.start,'READ_RESERVATION_CURRENT_CURSOR')
   if not raw:self.journal.cancel_read();return
   need(sum(ticket.start)+len(raw)<=RAW_BYTES,'UNCHANGED_GLOBAL128K')
   role_used=(s['stdout']-s['start_stdout'])+(s['stderr']-s['start_stderr']);need(role_used+len(raw)<=RAW_BYTES,'UNCHANGED_ROLE128K')
   intent=next(r for r in reversed(self.journal.state['rows'])if r['kind']=='intent'and r['role']==s['role'])
   need(intent['encodedBytes']+role_used+len(raw)+8192<=160*1024,'ORIGINAL_FAILURE_CONTAINER160K')
   offset=s['stdout']if ticket.stream=='stdout'else RAW_BYTES-s['stderr']-len(raw);body=raw if ticket.stream=='stdout'else raw[::-1]
   # Writes only touch the source-owned unobserved interval between both ends.
   need(s['stdout']<=offset and offset+len(raw)<=RAW_BYTES-s['stderr'],'NO_STREAM_OVERLAP_OR_ORIGINAL_OVERWRITE')
   fd=None
   try:
    fd,st=_open(self.path,(s['device'],s['inode']),os.O_RDWR);before=identity(st)
    view=memoryview(body);at=offset
    while view:
     n=os.pwrite(fd,view,at);need(type(n)is int and 0<n<=len(view),'PARTIAL_PWRITE');at+=n;view=view[n:]
    os.fsync(fd);after=os.fstat(fd);need(identity(after)==before and after.st_blocks*512<=RAW_BYTES and os.pread(fd,len(body),offset)==body,'DURABLE_ORIGINAL_RAW_READBACK')
    counts={'stdout':s['stdout'],'stderr':s['stderr']};counts[ticket.stream]+=len(raw);self.durable_counts=counts
    self.journal.commit_read(ticket.stream,len(raw))
   except BaseException:
    self.failed=True;raise
   finally:
    if fd is not None:os.close(fd)
 def references(self,start,output):
  s=self.journal.cursor;counts=self.durable_counts or{'stdout':s['stdout'],'stderr':s['stderr']};refs={}
  for stream in STREAMS:
   raw=bytes(output[stream]);ref=range_ref(self.path,self.journal.context,stream,start[stream],len(raw),sha(raw))
   need(read_range(ref,path=self.path,context=self.journal.context,counts=counts,arena_identity=(s['device'],s['inode']))==raw,'DURABLE_ROLE_ORIGINAL_BYTES');refs[stream]=ref
  return refs
