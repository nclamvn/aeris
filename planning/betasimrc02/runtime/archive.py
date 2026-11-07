"""Source-held explicit fresh archive role. No Activity, AP or implicit retry."""
from pathlib import Path
import argparse,hashlib,json,os,signal,sys,time,traceback
P=Path(__file__).resolve();ROOT=P.parents[3]
def main():
 p=argparse.ArgumentParser(allow_abbrev=False)
 for k in('candidate','candidate-sha','spec','node','run','campaign-slot','storage-anchor','storage-anchor-sha'):p.add_argument('--'+k,required=True)
 p.add_argument('--approved-source',action='append',default=[]);p.add_argument('--inspect',action='store_true');a=p.parse_args()
 selected=Path(a.candidate).resolve()
 os.environ.update(AERIS_REPOSITORY_ROOT=str(ROOT),AERIS_CANDIDATE_DIR=str(selected),AERIS_CANDIDATE_SHA256=a.candidate_sha,PYTHONDONTWRITEBYTECODE='1')
 sys.path[:0]=[str(selected/'source'),str(ROOT)]
 from aeris_runtime.candidate import load
 from aeris_runtime.entry import module_origin_receipt
 from aeris_runtime.product_inputs import validate
 from aeris_runtime.release_plan_h13 import role_for_slot,require_execution
 from aeris_runtime.integrated_release import need
 from aeris_runtime.product_runtime import WorkbenchRuntime
 from aeris_runtime.preview10 import preview
 from planning.betasimrc02.archive import perform
 m=load(selected,a.candidate_sha);module_origin_receipt(selected);graph=validate(m['productInputClosure'])
 need(graph['pins'].get(str(P.relative_to(ROOT)))==hashlib.sha256(P.read_bytes()).hexdigest(),'SOURCE_HELD_ARCHIVE_DRIVER')
 name,row=role_for_slot(a.campaign_slot)
 need(row['driver']=='maintenance'and row['kind']=='unused'and row['run']==a.run,'EXACT_EXPLICIT_ARCHIVE_ROLE')
 need(Path(a.node).is_absolute()and Path(a.node).is_file(),'EXPLICIT_NODE')
 root=ROOT/'evidence/betarc01'/a.campaign_slot
 forecast=preview(selected,a.candidate_sha,root,ROOT/'planning/betarc01',Path(a.spec),seconds=180)
 need(all(forecast[k]for k in('metadataAdmitted','artifactAdmitted','diskAdmitted')),'ARCHIVE_ADMISSION_NO_SLOT')
 if a.inspect:print(json.dumps({'status':'ARCHIVE_PREVIEW_ONLY_NO_ACTORS','forecast':forecast}));return
 require_execution(name,a.candidate_sha,os.environ.get('AERIS_H13_EXECUTION_AUTH'),os.environ.get('AERIS_H13_EXECUTION_SHA'))
 owner=WorkbenchRuntime(selected,a.candidate_sha,evidence=root,planning=ROOT/'planning/betarc01',spec=a.spec,seconds=180)
 root.mkdir(exist_ok=False);stopped=False
 def stop(sig,frame):
  nonlocal stopped
  stopped=True
 signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGINT,stop)
 def check():need(not stopped,'ARCHIVE_TERMINATION');owner.check()
 try:
  owner.bootstrap();case=owner.create_case(a.run,seconds=180);owner.start_writer();d=case['device'];d.live_check=check
  d.wait_owned_ready(deadline_ns=time.monotonic_ns()+60_000_000_000)
  d.prepare_content_reader(deadline_ns=time.monotonic_ns()+30_000_000_000)
  result=perform(owner,case,a.storage_anchor,a.storage_anchor_sha,a.node,[json.loads(x)for x in a.approved_source],deadline_ns=time.monotonic_ns()+150_000_000_000)
  owner.close_maintenance();owner.close_guardian()
  terminal={'format':'aeris-fresh-archive-owner-terminal','version':1,
   'status':'NATIVE_MAINTENANCE_CLOSED_AWAITING_ROOT_REVIEW','candidateSHA256':a.candidate_sha,
   'primaryFailure':None,'normalCompletedClosureClaimed':False,'maintenanceClosed':True,
   'originalPrivateBytesConserved':result['originalPrivateBytesConserved'],
   'activityStarted':False,'APStarted':False,'flightAcceptance':False,'authorityRestorable':False}
  owner.write('owner-terminal.json',terminal,closing=True);print(json.dumps(terminal))
 except BaseException as primary:
  try:owner.revoke_failure_ingress()
  except BaseException as error:primary.add_note('ARCHIVE_INGRESS:'+str(error))
  if owner.budget is not None:
   try:owner.persist_owner_error(traceback.format_exc());owner.fail_case(primary)
   except BaseException as error:primary.add_note('ARCHIVE_DISPOSAL:'+str(error))
  try:
   if not owner.closed:owner.close_guardian(failed=True)
  except BaseException as error:primary.add_note('ARCHIVE_GUARDIAN:'+str(error))
  raise
if __name__=='__main__':main()
