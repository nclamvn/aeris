import base64,zlib,types,ctypes,struct,plistlib,subprocess
from functools import cache

@cache
def host_receipt():
 raw=zlib.decompress(base64.b85decode(HOST_RECEIPT))
 need(sha(raw)==HOST_RECEIPT_SHA,'HOST_RECEIPT_SHA')
 value=json.loads(raw);root=REPO
 need(value['status']=='COLD_OBSERVED_NOT_EXECUTION_AUTHORITY'and value['writerAuthorityGranted']is False,'HOST_RECEIPT_SCOPE')
 p=subprocess.run(['/usr/sbin/diskutil','info','-plist','/System/Volumes/Data'],capture_output=True,timeout=5,check=True)
 volume=plistlib.loads(p.stdout);boot=subprocess.check_output(['/usr/sbin/sysctl','-n','kern.bootsessionuuid'],timeout=2).decode().strip();h=value['host']
 need(volume['VolumeUUID']==h['volumeUUID']and boot==h['bootUUID']and root.stat().st_dev==h['device']==Path(volume['MountPoint']).stat().st_dev,'HOST_CURRENT_VOLUME_BOOT')
 for n,row in value['legacyCompressedCurrentObservations'].items():
  p=root/n;data,s=read_regular(p,2*2**20,immutable=True)
  need(sha(data)==row['sha256']and host_file_identity(s)==row['currentIdentity'],'HOST_ORIGINAL_REENROLLED_BYTES')
 return value

def host_file_identity(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_size,s.st_blocks,s.st_mtime_ns,s.st_ctime_ns,getattr(s,'st_flags',0)]

def current_locks(original):
 receipt=host_receipt();rows={r['path']:r for r in receipt['locks']};out=[]
 for expected in original:
  need(expected['path']in rows,'HOST_LOCK_FINITE_PATH')
  actual=rows[expected['path']]
  need(expected['dev']in(receipt['historicalDevice'],receipt['host']['device'])and {k:v for k,v in expected.items()if k!='dev'}=={k:v for k,v in actual.items()if k!='dev'},'HOST_LOCK_ORIGINAL_BINDING')
  from aeris_runtime.fence_component import observe_lock
  need(observe_lock(actual['path'])==actual,'HOST_LOCK_CURRENT_FULL_IDENTITY');out.append(dict(actual))
 return out

def current_charge(path,value):
 from aeris_runtime.artifact_storage import artifact_charged_bytes,_darwin,_AttrList,_checked
 if not getattr(value,'st_flags',0)&32:return value.st_blocks*512
 row=host_receipt()['legacyCompressedCurrentObservations'].get(str(Path(path).absolute().relative_to(REPO)))
 if row is None:return artifact_charged_bytes(path,value)
 need(host_file_identity(value)==row['currentIdentity'],'HOST_COMPRESSED_CURRENT_IDENTITY')
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
 try:
  need(host_file_identity(os.fstat(fd))==row['currentIdentity'],'HOST_COMPRESSED_FD_IDENTITY')
  lib=_darwin();head=ctypes.create_string_buffer(16);need(_checked(lib.fgetxattr(fd,b'com.apple.decmpfs',head,16,0,0x20))==16 and struct.unpack('<4sIQ',head.raw)==(b'fpmc',8,value.st_size),'HOST_CURRENT_COMPRESSION_HEADER')
  out=ctypes.create_string_buffer(12);attrs=_AttrList(bitmapcount=5,file=4);_checked(lib.fgetattrlist(fd,ctypes.byref(attrs),out,12,0));length,amount=struct.unpack('=Iq',out.raw)
  need(length==12 and amount==row['currentAllForkBytes']and value.st_blocks*512<=amount<=2*2**20,'HOST_CURRENT_ALL_FORK_CHARGE')
  need(host_file_identity(os.fstat(fd))==row['currentIdentity']==host_file_identity(Path(path).lstat()),'HOST_CHARGE_RECHECK');return amount
 finally:os.close(fd)

def current_artifact_union(root,*,deadline_check=None,allocation_observer=None):
 from aeris_runtime import candidate as c
 namespace=dict(vars(c),artifact_charged_bytes=current_charge);fn=types.FunctionType(c.allocated_artifact_union.__code__,namespace);fn.__kwdefaults__=dict(c.allocated_artifact_union.__kwdefaults__)
 return fn(root,deadline_check=deadline_check,allocation_observer=allocation_observer)

def current_product_validate(value=None):
 global HOST_INPUT_ORIGINAL
 if 'HOST_INPUT_ORIGINAL'not in globals():
  from aeris_runtime import product_inputs as HOST_INPUT_ORIGINAL
 p=HOST_INPUT_ORIGINAL
 text=Path(p.__file__).read_text();anchor=' from .candidate import allocated_artifact_union\n';need(text.count(anchor)==1,'HOST_GRAPH_PHYSICAL_ANCHOR')
 text=text.replace(anchor,' allocated_artifact_union=current_artifact_union\n');namespace=dict(vars(p),current_artifact_union=current_artifact_union)
 code=next(c for c in compile(text,str(p.__file__),'exec',dont_inherit=True).co_consts if isinstance(c,types.CodeType)and c.co_name=='charged_artifacts')
 namespace['charged_artifacts']=types.FunctionType(code,namespace)
 namespace['discover']=types.FunctionType(p.discover.__code__,namespace);fn=types.FunctionType(p.validate.__code__,namespace)
 return fn(value)

def current_base(path):
 from aeris_runtime import candidate as c
 host_receipt();raw=Path(c.__file__).read_bytes();need(sha(raw)=='aeaf619cf172cfecf3e887ac7717985220d1d7a2f93e80dcc22a44fbea7a4777','HOST_FROZEN_BASE_VALIDATOR')
 raw=b'def load(path,expected_sha):\n'+raw.split(b'def load(path,expected_sha):\n',1)[1]
 anchor=b'  from .product_inputs import validate\n';need(raw.count(anchor)==1,'HOST_BASE_GRAPH_CALL_ANCHOR')
 raw=raw.replace(anchor,b'  validate=current_product_validate\n');namespace=dict(vars(c),current_product_validate=current_product_validate)
 code=next(x for x in compile(raw,str(c.__file__),'exec',dont_inherit=True).co_consts if isinstance(x,types.CodeType)and x.co_name=='load')
 return types.FunctionType(code,namespace)(path,BASE)
