"""Authorized storage-only optimization; no actor/slot/writer authority."""
import importlib.util,json,sys
from pathlib import Path
from contextlib import ExitStack
from storage import prepare,apply,recover,write,sha
AREA=Path(__file__).resolve().parent;REPO=AREA.parents[1]
sys.path.insert(0,str(REPO/'planning/guardian-budget05'))
from selected import selection,BASE_PATH,PIN,HERE
sp=importlib.util.spec_from_file_location('storage_baseline',REPO/'planning/beta-sim-integrated02/baseline.py');baseline=importlib.util.module_from_spec(sp);sp.loader.exec_module(baseline)
with selection(patched=False),ExitStack()as stack:
 from aeris_runtime.handoff_registry import _asset
 from aeris_runtime.fence_component import SupervisorFence,observe_lock
 from aeris_runtime.artifact_storage import charged_bytes,STAGE_MAX
 from aeris_runtime.candidate import allocated_artifact_union
 assets,_=_asset();locks=[Path(v['path'])for v in assets['locks']]+[REPO/'evidence/betarc01/m5401/metadata-budget/metadata-ledger.lock',REPO/'evidence/betarc01/release-runtime-beta-sim-integrated02-r2/lock']
 ids=[observe_lock(p)for p in locks];assert ids[:4]==assets['locks']and len({(r['dev'],r['ino'])for r in ids})==6
 fence=SupervisorFence.acquire(*locks,expected=ids);stack.callback(fence.close)
 expected,missing,changed=baseline.audit();assert not missing and not changed,(len(missing),changed)
 before=allocated_artifact_union(BASE_PATH.parent);assert before==36814848
 assert json.loads((AREA/'mock-storage.json').read_text())['status']=='PASS'
 census=json.loads((AREA/'compression-census.json').read_text());targets=[r for r in census if r['nlink']==1]
 assert len(targets)==2
 rows=[]
 for item in targets:
  target=REPO/item['paths'][0];assert target.parent==BASE_PATH.parent/'objects'and sha(target)==target.name
  row=prepare(target,AREA/('stage-'+target.name[:12]),charged_bytes);rows.append(row)
 assert sum(r['stagingPeakBytes']for r in rows)<=STAGE_MAX
 write(AREA/'storage-plan.json',{'beforeBytes':before,'transactions':rows,'stageBoundBytes':STAGE_MAX,'allLogAndLedgerPathsExcluded':True,'actorAuthority':False})
 committed=[]
 for row in rows:
  stage=AREA/('stage-'+row['sha256'][:12])
  def postcheck(name):
   if name=='VERIFIED':
    _,absent,drift=baseline.audit();assert not absent and not drift
  try:committed.append(apply(stage,charged_bytes,postcheck))
  except BaseException:recover(stage);raise
 after=allocated_artifact_union(BASE_PATH.parent)
 assert before-after==sum(r['chargedBytes']-r['newChargedBytes']for r in rows)
 _,missing,changed=baseline.audit();assert not missing and not changed
 # Full retained C4/base read through existing source SHA, CAS and allocation guards.
 from polygon_capsule import load,load_base
 base=load_base(BASE_PATH);load(HERE/'polygon-capsule.zip',PIN,BASE_PATH,base)
 result={'status':'PASS_STORAGE_COMMITTED','scope':'TWO_SINGLE_LINK_READONLY_CAS_OBJECTS_TRANSPARENT_APFS_COMPRESSION','beforeBytes':before,'afterBytes':after,'savedBytes':before-after,'protectedFilesChecked':len(expected),'missing':0,'changedLogicalFiles':0,'locksHeld':6,'transactionRows':committed,'candidateSHA256':PIN,'candidateBytesUnchanged':True,'capsRaised':False,'reserveBytes':5242880,'originalLogLeaseOrLedgerChanged':False,'stagingPeakBoundedBytes':sum(r['stagingPeakBytes']for r in rows),'actorAuthority':False}
 write(AREA/'storage-result.json',result)
 print(json.dumps({k:result[k]for k in ('status','beforeBytes','afterBytes','savedBytes','protectedFilesChecked','stagingPeakBoundedBytes')}))
