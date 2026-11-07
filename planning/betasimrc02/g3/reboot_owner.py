"""Fresh G3 read-only observation owner, never a flight actor."""
from pathlib import Path
import argparse,hashlib,json,os,sys,time,traceback
ROOT=Path(__file__).resolve().parents[3]
def main():
 p=argparse.ArgumentParser(allow_abbrev=False)
 for k in ('candidate','candidate-sha','spec','image','old-fault','old-fault-sha','storage-anchor','storage-anchor-sha'):p.add_argument('--'+k,required=True)
 p.add_argument('--inspect',action='store_true');a=p.parse_args();candidate=Path(a.candidate).resolve()
 os.environ.update(AERIS_REPOSITORY_ROOT=str(ROOT),AERIS_CANDIDATE_DIR=str(candidate),AERIS_CANDIDATE_SHA256=a.candidate_sha,PYTHONDONTWRITEBYTECODE='1');sys.path[:0]=[str(candidate/'source'),str(ROOT)]
 from aeris_runtime.candidate import load
 from aeris_runtime.entry import module_origin_receipt
 from aeris_runtime.product_inputs import validate
 from aeris_runtime.release_plan_h13 import role,require_execution
 from aeris_runtime.product_runtime import WorkbenchRuntime
 from aeris_runtime.preview10 import preview
 from aeris_runtime.g3_reboot import old_fault,start,observe,close,terminal
 m=load(candidate,a.candidate_sha);module_origin_receipt(candidate);g=validate(m['productInputClosure']);entry=Path(__file__).resolve();assert g['pins'][str(entry.relative_to(ROOT))]==hashlib.sha256(entry.read_bytes()).hexdigest()
 r=role('ap-observation');scope=ROOT/'evidence/betarc01'/r['slot'];forecast=preview(candidate,a.candidate_sha,scope,ROOT/'planning/betarc01',Path(a.spec),seconds=r['seconds'])
 if a.inspect:print(json.dumps({'status':'G3_READONLY_INSPECTION_NO_ACTORS','forecast':forecast}));return
 require_execution('ap-observation',a.candidate_sha,os.environ.get('AERIS_H13_EXECUTION_AUTH'),os.environ.get('AERIS_H13_EXECUTION_SHA'))
 if not all(forecast[k]for k in('metadataAdmitted','artifactAdmitted','diskAdmitted')):raise ValueError('G3_READONLY_ADMISSION_REFUSED_NO_SLOT')
 prior=old_fault(a.old_fault,a.old_fault_sha,m,a.candidate_sha)
 owner=WorkbenchRuntime(candidate,a.candidate_sha,evidence=scope,planning=ROOT/'planning/betarc01',spec=a.spec,seconds=r['seconds']);scope.mkdir(exist_ok=False)
 try:
  owner.bootstrap();owner.create_case(r['run'],seconds=r['seconds']);start(owner,a.image,prior,a.old_fault_sha,a.storage_anchor,a.storage_anchor_sha);observation=observe(owner,prior);closed=close(owner,observation);owner.close_guardian();print(json.dumps(terminal(owner,closed)))
 except BaseException as primary:
  if owner.budget is not None:
   try:
    owner.persist_owner_error(traceback.format_exc())
    if owner.closed and owner.case is not None and owner.case.get('closed')is True and getattr(owner,'guardian_close_result',{}).get('normalSDKAndGuardianExitZero')is True:
     from aeris_runtime.g3_lifecycle import record_cold_failure
     record_cold_failure(owner,primary)
    else:owner.fail_case(primary)
   except BaseException as secondary:primary.add_note('G3_READONLY_DISPOSAL:'+str(secondary))
  if not owner.closed:owner.close_guardian(failed=True)
  raise
if __name__=='__main__':main()
