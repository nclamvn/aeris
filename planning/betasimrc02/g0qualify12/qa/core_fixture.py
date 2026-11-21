"""Actor-disabled, already funded mock producer lifetime for IO fault tests."""
from pathlib import Path
from unittest.mock import patch
import hashlib,json,os,struct,sys,tempfile
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];SOURCE=HERE.parent/'runtime/source'
sys.path[:0]=[str(SOURCE),str(ROOT)];sys.dont_write_bytecode=True
os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT)
from aeris_runtime import metadata_budget as B,metadata_campaign as C,integrated_release as I,inventory as _inventory,host_health as H,member_pack as M,storage_profile as S
if Path(B.__file__).resolve()!=SOURCE/'aeris_runtime/metadata_budget.py':raise ValueError('QUALIFY12_NEW_SOURCE_REQUIRED')

def seed(test,*,normal=384*1024):
 tmp=tempfile.TemporaryDirectory(prefix='qualify12-core-',dir=HERE);test.addCleanup(tmp.cleanup);case=Path(tmp.name)/'m3501';case.mkdir()
 def observed():return {'metadataBytes':40*2**20+sum(p.stat().st_blocks*512 for p in Path(tmp.name).rglob('*')if p.is_file())}
 b=B.MetadataBudget(case/'metadata-budget',observed,free=lambda:2**40,mock=True)
 with patch.object(I,'enabled',return_value=False),patch.object(C,'enabled',return_value=False):b.admit()
 state=b.snapshot();state.update(storageProfile={'id':M.PROFILE,'role':'integrated','case':case.name,'normalAllocatedBytes':normal,'sourceSHA256':S.profile_contract()['sourceSHA256']},normalProfileAllocatedBytes=0,logicalMemberRefs={});b._save(state)
 return b

def queue(test,b,*,count=4):
 q=H.AuditQueue(b,'guardian',b.evidence/'guardian');frames=[]
 for i in range(count):
  payload=H.DISK_ROW.pack(1_000_000_000+i*500_000_000,1_001_000_000+i*500_000_000,35*2**30,1.,34*2**30,i+1,100_000_000,0)
  q.acquire(1);n=q.submit(1,payload);frames.append(H.HEADER.pack(n,1,len(payload))+payload)
 def close():
  q.done.set();q.flush_requested.set()
  if q.thread.ident is not None:q.thread.join(8)
 test.addCleanup(close);return q,b''.join(frames)

def trace_saves(q):return q.trace.stats.get(q.trace_code_ledger_save if hasattr(q,'trace_code_ledger_save')else 5,[0])[0]
