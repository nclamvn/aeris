"""Explicit cold host re-enrollment. Readonly; no writer/actor authority."""
import ctypes,hashlib,json,os,plistlib,stat,struct,subprocess,sys,types,fcntl
from pathlib import Path
R=Path(__file__).resolve().parents[2];A=Path(__file__).resolve().parent
B=R/'evidence/nativejournal17/candidates/99a987c3efafb146bdd3c241787602e4b4d305ead11ce1e6a21164b9f735656d'
sys.path[:0]=[str(B/'source'),str(R)]
os.environ['AERIS_REPOSITORY_ROOT']=str(R)
sha=lambda raw:hashlib.sha256(raw).hexdigest()

def require(ok,code):
 if not ok:raise ValueError('HOST_REENROLL_'+code)

def read(path,maximum=2*2**20,immutable=False):
 path=Path(path).absolute();require(not any(p.is_symlink()for p in(path,*path.parents)),'NO_ALIAS')
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
 try:
  before=os.fstat(fd);require(stat.S_ISREG(before.st_mode)and before.st_size<=maximum and(not immutable or not before.st_mode&0o222),'REGULAR_BOUND_MODE')
  with os.fdopen(fd,'rb',closefd=False)as f:raw=f.read(maximum+1)
  require(identity(before)==identity(os.fstat(fd))==identity(path.lstat())and len(raw)==before.st_size,'READ_DRIFT')
  return raw,before
 finally:os.close(fd)

def identity(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_size,s.st_blocks,s.st_mtime_ns,s.st_ctime_ns,getattr(s,'st_flags',0)]

def host():
 raw=subprocess.check_output(['/usr/sbin/diskutil','info','-plist','/System/Volumes/Data'],timeout=5);volume=plistlib.loads(raw)
 boot=subprocess.check_output(['/usr/sbin/sysctl','-n','kern.bootsessionuuid'],text=True,timeout=2).strip()
 require(volume.get('FilesystemType')=='apfs'and volume.get('Internal')is True and volume.get('VolumeUUID')and boot,'APFS_BOOT_IDENTITY')
 require(Path(volume['MountPoint']).stat().st_dev==R.stat().st_dev,'REPOSITORY_ON_OBSERVED_VOLUME')
 return {'volumeUUID':volume['VolumeUUID'],'mount':volume['MountPoint'],'bootUUID':boot,'device':R.stat().st_dev}

def all_forks(path,value):
 # Manifest metadata has an existing2MiB read bound. This is a current readonly
 # observation, never an increase to the128KiB source-object compression scope.
 from aeris_runtime.artifact_storage import _darwin,_AttrList,_checked
 require(sys.platform=='darwin'and stat.S_ISREG(value.st_mode)and not value.st_mode&0o222 and 0<value.st_size<=2*2**20,'LEGACY_MANIFEST_BOUND')
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
 try:
  require(identity(value)==identity(os.fstat(fd)),'CURRENT_INODE')
  lib=_darwin();header=ctypes.create_string_buffer(16)
  require(_checked(lib.fgetxattr(fd,b'com.apple.decmpfs',header,16,0,0x20))==16 and struct.unpack('<4sIQ',header.raw)==(b'fpmc',8,value.st_size),'COMPRESSION_HEADER')
  out=ctypes.create_string_buffer(12);attrs=_AttrList(bitmapcount=5,file=4);_checked(lib.fgetattrlist(fd,ctypes.byref(attrs),out,12,0));length,amount=struct.unpack('=Iq',out.raw)
  require(length==12 and value.st_blocks*512<=amount<=2*2**20,'ACTUAL_ALL_FORK_ALLOCATION')
  require(identity(value)==identity(os.fstat(fd))==identity(Path(path).lstat()),'ALLOCATION_DRIFT')
  return amount
 finally:os.close(fd)

def rebind(expected,current,old_device,new_device):
 require(type(expected)is dict and type(current)is dict and set(expected)==set(current),'LOCK_SHAPE')
 require(expected['dev']==old_device and current['dev']==new_device and {k:v for k,v in expected.items()if k!='dev'}=={k:v for k,v in current.items()if k!='dev'},'LOCK_EXACT_ORIGINAL_FIELDS')
 require(current['size']==current['blocks']==0 and current['nlink']==1 and stat.S_ISREG(current['mode']),'LOCK_ZERO_REGULAR_SINGLE')
 return dict(current)

def prepare():
 import importlib.util
 from aeris_runtime import candidate as c
 from aeris_runtime.artifact_storage import artifact_charged_bytes,_legacy_cut
 from aeris_runtime.fence_component import observe_lock,SupervisorFence
 sp=importlib.util.spec_from_file_location('e2e_original_baseline',R/'planning/beta-sim-integrated02/baseline.py');baseline=importlib.util.module_from_spec(sp);sp.loader.exec_module(baseline)
 expected,missing,changed=baseline.audit();require(not missing and not changed,'PROTECTED_ORIGINALS')
 source=c.read_manifest(B);pins=source['sourceSHA256'];checked=0
 for n,h in pins.items():raw,_=read(B/'source'/n,128*1024,True);require(sha(raw)==h,'FROZEN_SOURCE_SHA:'+n);checked+=1
 for n,h in source['productInputClosure']['pins'].items():raw,_=read(R/n,64*2**20);require(sha(raw)==h,'PRODUCT_INPUT_SHA:'+n);checked+=1
 current=host();cut=_legacy_cut();rows={};roots=c.artifact_roots(B.parent)
 def charge(path,value):
  if not getattr(value,'st_flags',0)&32:return value.st_blocks*512
  oldkey=[value.st_dev,value.st_ino,value.st_mode,value.st_size,value.st_blocks,value.st_mtime_ns]
  match=[list(v)for v in cut if list(v)[1:]==oldkey[1:]]
  if len(match)==1 and match[0][0]!=value.st_dev:
   raw,actual=read(path,2*2**20,True);amount=all_forks(path,actual);n=str(Path(path).relative_to(R))
   rows[n]={'sha256':sha(raw),'historicalPhysicalKey':match[0],'currentIdentity':identity(actual),'currentAllForkBytes':amount,'observedHistoricalDeviceOnlyDifference':True}
   return amount
  return artifact_charged_bytes(path,value)
 # A new diagnostic function namespace, no mutation of the historical module.
 namespace=dict(vars(c),artifact_charged_bytes=charge);scan=types.FunctionType(c.allocated_artifact_union.__code__,namespace);scan.__kwdefaults__=dict(c.allocated_artifact_union.__kwdefaults__)
 whole=scan(B.parent)
 oldasset=json.loads((B/'source/aeris_runtime/assets/owner-handoff.json').read_bytes());locks=[];olddev=oldasset['locks'][0]['dev']
 for old in oldasset['locks']:
  actual=observe_lock(old['path']);locks.append(rebind(old,actual,olddev,current['device']))
 for n in ('evidence/betarc01/m6201/metadata-budget/metadata-ledger.lock','evidence/betarc01/release-runtime-shortqual12r2/lock'):locks.append(observe_lock(R/n))
 require(len({(v['dev'],v['ino'])for v in locks})==6,'SIX_DISTINCT_LOCKS')
 fds=[]
 try:
  for row in locks:
   fd=os.open(row['path'],os.O_RDWR|os.O_NOFOLLOW);fds.append(fd);fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
   s=os.fstat(fd);require(s.st_dev==row['dev']and s.st_ino==row['ino'],'ACQUIRED_EXACT_LOCK')
  require([observe_lock(r['path'])for r in locks]==locks,'LOCK_RECHECK')
 finally:
  for fd in reversed(fds):os.close(fd)
 return {'format':'aeris-host-reenrollment-proposal-observation','version':1,'status':'COLD_OBSERVED_NOT_EXECUTION_AUTHORITY','host':current,'historicalDevice':olddev,'protectedFilesVerified':len(expected),'sourceAndProductInputsVerified':checked,'legacyCompressedCurrentObservations':rows,'currentAllArtifactBytes':whole,'locks':locks,'sourceCandidateSHA256':B.name,'allHistoricalBytesChanged':False,'failedLeaseRefundBytes':0,'writerAuthorityGranted':False,'actorsStarted':False,'historicalVolumeUUIDWasRecorded':False}

if __name__=='__main__':
 result=prepare();(A/'host-observation.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');print(json.dumps({k:result[k]for k in('status','protectedFilesVerified','sourceAndProductInputsVerified','currentAllArtifactBytes')}))
