"""One read-only cold private examination on the owned Android profile."""
from pathlib import Path
import argparse,json,hashlib,os,sys,time,signal,traceback,re
R=Path(__file__).resolve().parents[2]
def main():
 p=argparse.ArgumentParser(allow_abbrev=False)
 for n in('candidate','candidate-sha','spec'):p.add_argument('--'+n,required=True)
 p.add_argument('--inspect',action='store_true');a=p.parse_args();c=Path(a.candidate).resolve();os.environ.update(AERIS_REPOSITORY_ROOT=str(R),AERIS_CANDIDATE_DIR=str(c),AERIS_CANDIDATE_SHA256=a.candidate_sha);sys.path[:0]=[str(c/'source'),str(R)]
 from aeris_runtime.candidate import load,sha
 from aeris_runtime.entry import module_origin_receipt
 from aeris_runtime.release_plan_h13 import role,require_execution
 from aeris_runtime.product_runtime import WorkbenchRuntime
 from aeris_runtime.preview10 import preview
 from aeris_runtime.fresh_qualification import anchor,need
 from aeris_runtime.domain_forensic import NAMES,MAXIMUM,verify_capture,inspect as inspect_private,failure_anchor
 from planning.betarc01.diagnostics.package_device01 import ReadOnlyPackageDevice
 from planning.betaandroid01.fresh import runner as proto
 m=load(c,a.candidate_sha);module_origin_receipt(c);planned=role('forensic');scope=R/'evidence/betarc01'/planned['slot'];need(m['productInputClosure']['pins'].get(str(Path(__file__).relative_to(R)))==sha(Path(__file__)),'HELD_FORENSIC_ENTRY');genesis=anchor();prior=failure_anchor();spec=Path(a.spec).resolve();need(m['productInputClosure']['pins'].get(str(spec.relative_to(R)))==sha(spec),'HELD_FORENSIC_SPEC');f=preview(c,a.candidate_sha,scope,R/'planning/betarc01',spec,seconds=180);need(all(f[k]for k in('metadataAdmitted','artifactAdmitted','diskAdmitted')),'FORENSIC_ADMISSION')
 if a.inspect:print(json.dumps({'status':'READONLY_FORENSIC_INSPECTED_NO_ACTORS','forecast':f}));return
 require_execution('forensic',a.candidate_sha,os.environ.get('AERIS_H13_EXECUTION_AUTH'),os.environ.get('AERIS_H13_EXECUTION_SHA'))
 class Device(ReadOnlyPackageDevice):
  def _command_bound(self,args):
   if tuple(args)in(proto.BOOT,proto.PROFILE,proto.PM_PATH)or args==['shell','sha256sum',genesis['baseAPK']]or args==['shell','sh','-c',proto.PRIVATE_STAT]:return 4096
   return super()._command_bound(args)
  def export_cold(self,index,deadline):
   need(index in(0,1)and self.cold_checked and index==len(self.captures_attempted),'FINITE_COLD_EXPORT_ORDER');self.captures_attempted.append(index);self._check_budget_actor();target=self.root.parent/NAMES[index];need(not target.exists(),'EXCLUSIVE_COLD_EXPORT')
   with self.budget.operation({'commands':16385+16384,'command_receipts':4096+8192}):return self._root_tar(target,planned['run'],MAXIMUM,True,False,True,deadline)
 owner=WorkbenchRuntime(c,a.candidate_sha,evidence=scope,planning=R/'planning/betarc01',spec=spec,seconds=180);scope.mkdir(exist_ok=False);d=None;stopped=False
 def stop(*unused):
  nonlocal stopped
  stopped=True
 def check():need(not stopped,'FORENSIC_TERMINATED');owner.check()
 signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGINT,stop)
 try:
  owner.bootstrap();case=owner.create_case(planned['run'],seconds=180);owner.start_writer();d=Device(case['device'].adb,'emulator-5582',case['device'].root,budget=owner.budget,observer_tag='AERIS_PRODUCT_STATUS');d.live_check=check;d.wait_owned_ready(deadline_ns=time.monotonic_ns()+60_000_000_000);d.prepare_content_reader(deadline_ns=time.monotonic_ns()+30_000_000_000);d.captures_attempted=[];refs={};values={}
  for key,args in [('boot',proto.BOOT),('profile',proto.PROFILE),('user',('shell','am','get-current-user')),('path',proto.PM_PATH),('apk',('shell','sha256sum',genesis['baseAPK'])),('stat',('shell','sh','-c',proto.PRIVATE_STAT)),('coldBefore',('shell','sh','-c',proto.COLD))]:
   values[key]=d.command(list(args),deadline_ns=time.monotonic_ns()+10_000_000_000,maximum_bytes=4096);refs[key]=d.last_command_ref
  need(values['coldBefore']==b'ABSENT\n'and re.fullmatch(f'directory {genesis["privateUID"]} {genesis["privateUID"]} [1-9][0-9]*\n'.encode(),values['stat'])and values['boot'].decode().strip()!=prior['priorKernelBootUUID'],'COLD_EXACT_UID_NEW_BOOT_BEFORE_EXPORT');d.cold_checked=True
  exports=[d.export_cold(i,time.monotonic_ns()+60_000_000_000)for i in(0,1)];d.command(['shell','sh','-c',proto.COLD],deadline_ns=time.monotonic_ns()+10_000_000_000,maximum_bytes=256);refs['coldAfter']=d.last_command_ref
  v={'format':'aeris-domain-cold-forensic-observation','candidateSHA256':a.candidate_sha,'APKSHA256':m['native']['APK_SHA256'],'kernelBootUUID':values['boot'].decode().strip(),'refs':refs,'preparationRef':d.content_reader_preparation,'captures':exports,'ActivityStarted':False,'APStarted':False,'APKInstalled':False,'authorityRestorable':False,'archiveDispatched':False,'resetDispatched':False,'G1Acceptance':False};verify_capture(owner,{'domainColdForensic':v});owner.write('domain-cold-forensic.json',v);d.close_observer();case['maintenanceRC01']={'domainColdForensic':v};owner.close_forensic_only();owner.close_guardian(failed=False);owner.write('owner-terminal.json',{'status':'COLD_PRIVATE_CAPTURE_CLOSED_NOT_G1_NOT_FLIGHT','candidateSHA256':a.candidate_sha,'flightAcceptance':False,'authorityRestorable':False},closing=True);print(json.dumps({'status':'COLD_PRIVATE_CAPTURE_CLOSED_NOT_G1_NOT_FLIGHT','slot':scope.name}))
 except BaseException as error:
  if d is not None:
   try:d.close_observer()
   except BaseException as secondary:error.add_note('FORENSIC_OBSERVER_CLOSE:'+str(secondary))
  if owner.budget is not None:
   try:owner.persist_owner_error(traceback.format_exc());owner.fail_case(error)
   except BaseException as secondary:error.add_note('FORENSIC_DISPOSAL:'+str(secondary))
  try:
   if not owner.closed:owner.close_guardian(failed=True)
  except BaseException as secondary:error.add_note('FORENSIC_GUARDIAN_CLOSE:'+str(secondary))
  raise
if __name__=='__main__':main()
