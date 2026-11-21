"""Fund the whole successor within the existing cap; no old plaintext changes."""
import importlib.util,json,sys
from contextlib import ExitStack
from pathlib import Path
from selected import AREA,REPO,BASE_PATH,selection
sp=importlib.util.spec_from_file_location('storage06',REPO/'planning/artifact-storage06/storage.py');st=importlib.util.module_from_spec(sp);sp.loader.exec_module(st)
sp=importlib.util.spec_from_file_location('baseline07',REPO/'planning/beta-sim-integrated02/baseline.py');bl=importlib.util.module_from_spec(sp);sp.loader.exec_module(bl)
with selection(),ExitStack()as stack:
 from aeris_runtime.failed_owner import fence_contract
 from aeris_runtime.fence_component import SupervisorFence
 from aeris_runtime.candidate import allocated_artifact_union
 from aeris_runtime.artifact_storage import charged_bytes
 from polygon_capsule import load_base
 contract=fence_contract();fence=SupervisorFence.acquire(*(r['path']for r in contract['locks']),expected=contract['locks']);stack.callback(fence.close)
 expected,missing,changed=bl.audit();assert not missing and not changed
 before=allocated_artifact_union(BASE_PATH.parent);assert before==36749312
 plan=json.loads((AREA/'storage-plan.json').read_text());head=plan['initialArtifactHeadroomBytes'];rows=[]
 assert json.loads((REPO/'planning/artifact-storage06/mock-storage-recheck.json').read_text())['status']=='PASS'
 for item in plan['transactions']:
  stage=REPO/item['stage'];r=item['row'];assert r['newChargedBytes']<=head
  def checkpoint(name):
   if name=='VERIFIED':
    _,missing,changed=bl.audit();assert not missing and not changed
    load_base(BASE_PATH)
  try:row=st.apply(stage,charged_bytes,checkpoint)
  except BaseException:st.recover(stage);raise
  rows.append(row);head+=row['chargedBytes']-row['newChargedBytes']
 after=allocated_artifact_union(BASE_PATH.parent);assert before-after==sum(r['chargedBytes']-r['newChargedBytes']for r in rows)
 result={'status':'PASS','beforeBytes':before,'afterBytes':after,'savedChargedBytes':before-after,'finalArtifactHeadroomBeforeCandidateBytes':head,'reserveBytes':5242880,'artifactCapBytes':42356736,'protectedFilesChecked':len(expected),'transactions':rows,'capsRaised':False,'oldPlaintextChanged':False,'actorAuthority':False}
 (AREA/'storage-result.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');print(json.dumps({k:result[k]for k in('status','savedChargedBytes','finalArtifactHeadroomBeforeCandidateBytes','protectedFilesChecked')}))
