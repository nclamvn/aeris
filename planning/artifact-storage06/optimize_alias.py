"""One closed alias set; transient double allocation fits measured freed space."""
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
 from aeris_runtime.candidate import allocated_artifact_union,load as load_candidate
 assets,_=_asset();locks=[Path(v['path'])for v in assets['locks']]+[REPO/'evidence/betarc01/m5401/metadata-budget/metadata-ledger.lock',REPO/'evidence/betarc01/release-runtime-beta-sim-integrated02-r2/lock']
 ids=[observe_lock(p)for p in locks];assert ids[:4]==assets['locks']and len({(r['dev'],r['ino'])for r in ids})==6
 fence=SupervisorFence.acquire(*locks,expected=ids);stack.callback(fence.close)
 expected,missing,changed=baseline.audit();assert not missing and not changed
 before=allocated_artifact_union(BASE_PATH.parent);assert before==36782080
 census=json.loads((AREA/'compression-census.json').read_text());item=census[60]
 aliases=[REPO/p for p in item['paths']];assert len(aliases)==item['nlink'] and len(aliases)>1
 assert all('/source/aeris_runtime/'in str(p)or (p.parent.name=='objects' and p.name==sha(p))for p in aliases)
 assert json.loads((AREA/'mock-storage.json').read_text())['scenarioCount']==14
 stage=AREA/'stage-alias60-final';row=prepare(aliases[0],stage,charged_bytes,aliases)
 assert all(sha(p)==row['sha256']for p in aliases)
 # Include both inode allocations at the temporary two-inode namespace peak.
 assert row['newChargedBytes']<=32768 and row['stagingPeakBytes']<=STAGE_MAX
 write(AREA/'alias-plan.json',{'transaction':row,'artifactHeadroomBeforeBytes':32768,'temporaryExtraArtifactBytes':row['newChargedBytes'],'reserveNeverBorrowedBytes':5242880,'lockedNoActor':True})
 def postcheck(name):
  if name=='VERIFIED':
   _,missing,changed=baseline.audit();assert not missing and not changed
   # Same retained manifest, same plaintext source; no compression allocation is pinned for this member.
   load_candidate(BASE_PATH,BASE_PATH.name)
 try:result=apply(stage,charged_bytes,postcheck)
 except BaseException:recover(stage);raise
 after=allocated_artifact_union(BASE_PATH.parent);assert before-after==row['chargedBytes']-row['newChargedBytes']
 result.update(status='PASS_STORAGE_COMMITTED',beforeBytes=before,afterBytes=after,savedBytes=before-after,totalSavedBytes=36814848-after,protectedFilesChecked=len(expected),capsRaised=False,actorAuthority=False)
 write(AREA/'alias-result.json',result);print(json.dumps({k:result[k]for k in ('status','savedBytes','totalSavedBytes','newChargedBytes','protectedFilesChecked')}))
