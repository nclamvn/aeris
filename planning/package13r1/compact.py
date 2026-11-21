"""Atomic single-link manifest optimization under the real six source locks."""
import importlib.util,json,os,sys,stat
from pathlib import Path
from contextlib import ExitStack
AREA=Path(__file__).resolve().parent;REPO=AREA.parents[1]
sys.path.insert(0,str(AREA))
from parent_selection import selection,BASE_PATH,HERE
sp=importlib.util.spec_from_file_location('storage06',REPO/'planning/artifact-storage06/storage.py');st=importlib.util.module_from_spec(sp);sp.loader.exec_module(st)
sp=importlib.util.spec_from_file_location('baseline',REPO/'planning/beta-sim-integrated02/baseline.py');bl=importlib.util.module_from_spec(sp);sp.loader.exec_module(bl)
with selection()as(base,s),ExitStack()as stack:
 from aeris_runtime.failed_owner import fence_contract
 from aeris_runtime.fence_component import SupervisorFence
 from aeris_runtime.candidate import artifact_roots,allocated_artifact_union,load,read_manifest
 from aeris_runtime.artifact_storage import charged_bytes
 from aeris_runtime.launch_namespace import retained_campaigns
 assert json.loads((REPO/'planning/package13/storage-mock.json').read_text())['status']=='PASS'
 fc=fence_contract();f=SupervisorFence.acquire(*(r['path']for r in fc['locks']),expected=fc['locks']);stack.callback(f.close)
 expected,missing,changed=bl.audit();assert not missing and not changed
 fixed=sum(r['artifactBytes']for r in retained_campaigns())+sum((HERE/n).stat().st_blocks*512 for n in('launcher.py','polygon_capsule.py','polygon-capsule.zip','emulator-spec.json'))+5*2**20
 before=allocated_artifact_union(BASE_PATH.parent);assert before+fixed==42311680
 options=[]
 for root in artifact_roots(BASE_PATH.parent):
  for p in root.glob('*/candidate.json'):
   q=p.lstat()
   if stat.S_ISREG(q.st_mode)and q.st_nlink==1 and not q.st_mode&0o222 and not q.st_flags and 16384<=q.st_size<=131072:options.append(p)
 options.sort(key=lambda p:p.stat().st_size,reverse=True);results=[];skipped=[]
 for i,p in enumerate(options[:5]):
  original_manifest=read_manifest(p.parent)
  def retained_status():
   try:return {'status':'PASS','value':load(p.parent,p.parent.name)}
   except ValueError as e:return {'status':'PREEXISTING_NOT_QUALIFIED','failure':type(e).__name__+':'+str(e)}
  old_validation=retained_status()
  stage=AREA/('manifest-stage-'+str(i));row=st.prepare(p,stage,charged_bytes)
  assert len(row['aliases'])==1 and row['newChargedBytes']<row['chargedBytes'] and row['stagingPeakBytes']<=2*2**20
  total_before=allocated_artifact_union(BASE_PATH.parent)+fixed
  plan={'status':'PREFUNDED_ATOMIC_SINGLE_LINK','oldArtifactBytes':total_before,'atomicAfterBytes':total_before-row['chargedBytes']+row['newChargedBytes'],'artifactCapBytes':42356736,'reservedBytes':5*2**20,'stagingBytes':row['stagingPeakBytes'],'stagingCapBytes':2*2**20,'transaction':row}
  assert total_before<=42356736 and plan['atomicAfterBytes']<=42356736
  (AREA/('manifest-plan-'+str(i)+'.json')).write_text(json.dumps(plan,sort_keys=True,indent=2)+'\n')
  trace=[]
  def check(name):
   actual=allocated_artifact_union(BASE_PATH.parent)+fixed;assert actual<=42356736
   trace.append({'phase':name,'actualArtifactBytes':actual,'artifactCapBytes':42356736})
   if name=='VERIFIED':
    _,missing,changed=bl.audit();assert not missing and not changed
    assert read_manifest(p.parent)==original_manifest and retained_status()==old_validation;load(BASE_PATH,BASE_PATH.name)
  try:result=st.apply(stage,charged_bytes,check)
  except BaseException:st.recover(stage);raise
  results.append({'transaction':result,'checkpoints':trace,'oldValidationOutcomePreserved':old_validation['status'],'preexistingFailure':old_validation.get('failure')})
  if 42356736-(allocated_artifact_union(BASE_PATH.parent)+fixed)>=100*1024:break
 after=allocated_artifact_union(BASE_PATH.parent);assert before-after==sum(x['transaction']['chargedBytes']-x['transaction']['newChargedBytes']for x in results)
 report={'status':'PASS'if 42356736-after-fixed>=80*1024 else'INSUFFICIENT_STOP','beforeBytes':before,'afterBytes':after,'savedBytes':before-after,'headroomBytes':42356736-after-fixed,'artifactCapBytes':42356736,'reserveBytes':5*2**20,'oldLogicalFilesChanged':False,'oldManifestFlagsAndInodesChanged':bool(results),'failedLeaseRefundBytes':0,'protectedFilesChecked':len(expected),'transactions':results,'skipped':skipped,'capsRaised':False,'actorAuthority':False}
 (AREA/'storage-result.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(json.dumps({k:report[k]for k in('status','savedBytes','headroomBytes')}));assert report['status']=='PASS'
