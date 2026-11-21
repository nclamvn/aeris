"""Independent typed-state reader and actual publication OS faults.
Seeded mock Escrow lifetime only; not candidate/source/actor qualification.
"""
from pathlib import Path
from unittest.mock import patch
import hashlib,importlib,io,json,os,struct,sys,tempfile,unittest,zlib
HERE=Path(__file__).resolve().parent;AREA=HERE.parent;ROOT=AREA.parents[2]
sys.path[:0]=[str(AREA/'runtime/source'),str(ROOT)];sys.dont_write_bytecode=True
M=importlib.import_module('aeris_runtime.metadata_campaign');C=importlib.import_module('aeris_runtime.escrow_codec');B=importlib.import_module('aeris_runtime.metadata_budget');G=importlib.import_module('aeris_runtime.integrated_release')
def sha(value):return hashlib.sha256(str(value).encode()).hexdigest()
def initial(plan):return {'release':sha('release'),'planSHA256':sha('placeholder'),'mockOnly':True,'sourceIdentity':sha('source'),'remaining':dict(B.OWNERS),'closureRemaining':B.CLOSURE,'closingOwners':dict(B.CLOSING_OWNERS),'completed':0,'active':None,'history':[],'exportUsedBytes':192*2**20}
def canonical(value):return(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()

def independent_decode(wire,plan):
 """Independent specification reader, never delegates production decoder."""
 header=struct.Struct('>4sBBHII32s32s');magic,version,flags,size,logical,crc,digest,context=header.unpack_from(wire)
 assert magic==b'ES20'and version==1 and flags==0 and len(wire)==header.size+size
 zeroed=bytearray(wire);zeroed[12:16]=b'\0'*4;assert zlib.crc32(zeroed)==crc
 slots=tuple(row['slot']for row in plan['steps']);owners=tuple(sorted(B.OWNERS.items()));closing=tuple(sorted(B.CLOSING_OWNERS.items()))
 expected=canonical({'slots':slots,'owners':owners,'closing':closing,'closure':B.CLOSURE});assert hashlib.sha256(expected).digest()==context
 at=header.size
 def take(n):
  nonlocal at
  assert at+n<=len(wire);result=wire[at:at+n];at+=n;return result
 def number():return int.from_bytes(take(4),'big')
 def slot():
  index=take(1)[0];assert index<len(slots);return slots[index]
 value={key:take(32).hex()for key in('release','planSHA256','sourceIdentity','previousSHA256')}
 sequence,completed,mock,count,active=take(5);assert mock in(0,1)and active in(0,1)
 value.update(sequence=sequence,completed=completed,mockOnly=bool(mock),closureRemaining=number(),exportUsedBytes=number())
 value['remaining']={key:number()for key,_ in owners};value['closingOwners']={key:number()for key,_ in closing}
 value['active']=None if not active else {'slot':slot(),'sourceIdentity':take(32).hex(),'entryMetadataBytes':number(),'ownerPID':number()}
 value['history']=[{'slot':slot(),'terminalSHA256':take(32).hex(),'ledgerSHA256':take(32).hex()}for _ in range(count)]
 result=canonical(value);assert at==len(wire)and len(result)==logical and hashlib.sha256(result).digest()==digest
 return result

class EscrowIndependentQA(unittest.TestCase):
 def test_all43_actual_writes_independent_reader_and_exact_physical_saving(self):
  plan=G.config();value=initial(plan)
  with tempfile.TemporaryDirectory(prefix='independent-escrow-',dir=HERE)as name:
   e=M.Escrow(Path(name)/'release',value['release'],plan,mock=True);value['planSHA256']=e.plan_sha;previous='0'*64;seen=[]
   with e.locked():
    for sequence in range(43):
     if sequence:
      index=(sequence-1)//2
      if sequence%2:value['active']={'slot':plan['steps'][index]['slot'],'sourceIdentity':value['sourceIdentity'],'entryMetadataBytes':101*2**20,'ownerPID':2**32-1}
      else:
       value['active']=None;value['completed']=index+1;value['history'].append({'slot':plan['steps'][index]['slot'],'terminalSHA256':sha(('terminal',index)),'ledgerSHA256':sha(('ledger',index))})
     saved=e.save(value,previous,sequence);path=e.root/M.state_name(plan,sequence);wire=path.read_bytes();raw=independent_decode(wire,plan)
     self.assertEqual(raw,canonical(saved));self.assertLessEqual(len(raw),8192);self.assertLess(len(wire),2048);self.assertEqual(path.stat().st_blocks*512,4096)
     marker=json.loads((e.root/f'committed-{sequence:04d}.json').read_bytes());previous=hashlib.sha256(raw).hexdigest();self.assertEqual(marker['snapshotSHA256'],previous);self.assertNotEqual(previous,hashlib.sha256(wire).hexdigest());seen.append(path)
    restored,final,count=e.read();self.assertEqual(count,43);self.assertEqual(final,previous);self.assertEqual(restored,saved);self.assertGreater(len(raw),4096)
   self.assertEqual(len(seen),43);self.assertEqual(sum(p.stat().st_blocks*512 for p in e.root.iterdir()),43*2*4096)
   legacy=dict(plan);legacy.pop('escrowStateEncoding');self.assertEqual(M.future_plan(legacy)['controlBytes']-M.future_plan(plan)['controlBytes'],43*4096)
   self.assertEqual(B.CAP,101*2**20);self.assertEqual(M.PROFILE_SNAPSHOT,8192);self.assertEqual(M.CONTROL,1024*1024)
 def test_actual_writer_retries_short_os_writes_and_detects_fsynced_corruption(self):
  plan=G.config()
  for mode in('short-write','corruption'):
   with self.subTest(mode=mode),tempfile.TemporaryDirectory(prefix='escrow-osfault-',dir=HERE)as name:
    e=M.Escrow(Path(name)/'release',sha('release'),plan,mock=True);value=initial(plan);value['planSHA256']=e.plan_sha;target=e.root/M.state_name(plan,0);opened=io.open;real_sync=os.fsync;hits=[]
    class ShortStream:
     def __init__(self,stream):self.stream=stream
     def __getattr__(self,key):return getattr(self.stream,key)
     def __enter__(self):return self
     def __exit__(self,*args):return self.stream.__exit__(*args)
     def write(self,data):hits.append(True);return self.stream.write(data[:7])
    def open_fault(path,*args,**kwargs):
     stream=opened(path,*args,**kwargs)
     return ShortStream(stream)if mode=='short-write'and Path(path)==target and args and args[0]=='x+b'else stream
    def sync(fd):
     result=real_sync(fd)
     if mode=='corruption'and target.exists()and os.fstat(fd).st_ino==target.stat().st_ino:
      hits.append(True);os.pwrite(fd,b'X',0);real_sync(fd)
     return result
    with e.locked(),patch.object(io,'open',side_effect=open_fault),patch.object(M.os,'fsync',side_effect=sync):
     if mode=='short-write':
      saved=e.save(value,'0'*64,0);self.assertGreater(len(hits),1);self.assertEqual(independent_decode(target.read_bytes(),plan),canonical(saved));self.assertEqual(e.read()[2],1)
     else:
      with self.assertRaisesRegex(ValueError,'EXACT_FSYNCED_PUBLICATION'):e.save(value,'0'*64,0)
      self.assertEqual(target.read_bytes()[:1],b'X');self.assertTrue((e.root/'intent-0000.json').exists());self.assertFalse((e.root/'committed-0000.json').exists())
      before={p.name:p.read_bytes()for p in e.root.iterdir()}
      with self.assertRaisesRegex(ValueError,'UNCERTAIN'):e.read()
      with self.assertRaises(FileExistsError):e.save(value,'0'*64,0)
      self.assertEqual({p.name:p.read_bytes()for p in e.root.iterdir()},before)
 def test_marker_and_state_tampering_refuse_before_any_new_claim(self):
  plan=G.config()
  for mode in('marker','trailing','crc'):
   with self.subTest(mode=mode),tempfile.TemporaryDirectory(prefix='escrow-coldfault-',dir=HERE)as name:
    e=M.Escrow(Path(name)/'release',sha('release'),plan,mock=True);value=initial(plan);value['planSHA256']=e.plan_sha
    with e.locked():e.save(value,'0'*64,0)
    state=e.root/M.state_name(plan,0);marker=e.root/'committed-0000.json'
    if mode=='marker':marker.write_bytes(canonical({'sequence':0,'snapshotSHA256':'f'*64}))
    elif mode=='trailing':state.write_bytes(state.read_bytes()+b'x')
    else:
     wire=bytearray(state.read_bytes());wire[-1]^=1;state.write_bytes(wire)
    before={p.name:p.read_bytes()for p in e.root.iterdir()}
    with self.assertRaises(ValueError):e.claim(plan['steps'][0]['slot'],0,sha('source'))
    self.assertEqual({p.name:p.read_bytes()for p in e.root.iterdir()},before)

if __name__=='__main__':unittest.main()
