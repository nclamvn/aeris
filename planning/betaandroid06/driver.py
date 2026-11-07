"""One G110 recovery under the original writer fence; no Activity/AP/archive."""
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
 from aeris_runtime.domain_forensic import NAMES,MAXIMUM,failure_anchor
 from aeris_runtime.recovery06 import verify_capture
 from planning.betaandroid06.replay import make_plan,originals,sha as sha_bytes
 from planning.betarc01.diagnostics.package_device01 import ReadOnlyPackageDevice
 from planning.betaandroid01.fresh import runner as proto
 m=load(c,a.candidate_sha);module_origin_receipt(c);planned=role('forensic');scope=R/'evidence/betarc01'/planned['slot'];need(m['productInputClosure']['pins'].get(str(Path(__file__).relative_to(R)))==sha(Path(__file__)),'HELD_FORENSIC_ENTRY');genesis=anchor();prior=failure_anchor();baseline=originals();spec=Path(a.spec).resolve();need(m['productInputClosure']['pins'].get(str(spec.relative_to(R)))==sha(spec),'HELD_FORENSIC_SPEC');f=preview(c,a.candidate_sha,scope,R/'planning/betarc01',spec,seconds=180);need(all(f[k]for k in('metadataAdmitted','artifactAdmitted','diskAdmitted')),'FORENSIC_ADMISSION')
 if a.inspect:print(json.dumps({'status':'RECOVERY06_INSPECTED_NO_ACTORS','forecast':f}));return
 require_execution('forensic',a.candidate_sha,os.environ.get('AERIS_H13_EXECUTION_AUTH'),os.environ.get('AERIS_H13_EXECUTION_SHA'))
 fixed=[]
 class Device(ReadOnlyPackageDevice):
  def _command_bound(self,args):
   for expected,maximum in fixed:
    if args==expected:return maximum
   if tuple(args)in(proto.BOOT,proto.PROFILE,proto.PM_PATH)or args==['shell','sha256sum',genesis['baseAPK']]or args==['shell','sh','-c',proto.PRIVATE_STAT]:return 4096
   return super()._command_bound(args)
  def export_cold(self,index,deadline):
   need(index in(0,1)and self.cold_checked and index==len(self.captures_attempted),'FINITE_COLD_EXPORT_ORDER');self.captures_attempted.append(index);self._check_budget_actor();target=self.root.parent/NAMES[index];need(not target.exists(),'EXCLUSIVE_COLD_EXPORT')
   with self.budget.operation({'commands':16385+16384,'command_receipts':4096+8192}):return self._root_tar(target,planned['run'],MAXIMUM,True,False,True,deadline)
 staged=False;guest=None
 def read(args,seconds=10,maximum=4096):
  raw=d.command(args,deadline_ns=time.monotonic_ns()+seconds*1_000_000_000,maximum_bytes=maximum);return d.last_command_ref,raw
 def cleanup():
  nonlocal staged
  if staged:
   read(['shell','rm','-f',guest+'/recovery06.jar',guest+'/plan.record',guest+'/run.sh']);read(['shell','rmdir',guest]);staged=False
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
  first=d.export_cold(0,time.monotonic_ns()+60_000_000_000);need(first['sha256']==baseline['scan']['tarSHA256'],'UNCHANGED_WHOLE_PRIVATE_BEFORE_RECOVERY')
  nonce=__import__('secrets').token_hex(16);guest='/data/local/tmp/aeris-recovery06-'+nonce;plan_raw=make_plan(a.candidate_sha,m['productInputClosure']['pins']['planning/betaandroid06/recovery06.jar'],nonce);plan_path=owner.root/'reports/recovery06-plan.record'
  with owner.budget.operation({'external_task':16384}):owner.budget.write('external_task',plan_path,plan_raw)
  plan_ref={'path':str(plan_path),'bytes':len(plan_raw),'sha256':sha_bytes(plan_raw)}
  guard='/data/user/0/vn.rtr.aeris.betasim09/files/product-input-lifecycle17/guard.lock';stat=['shell','stat','-c','%d %i %u %a %s %h',guard];fixed.append((stat,256));guard_ref,guard_raw=read(stat,maximum=256);match=re.fullmatch(rb'([0-9]+) ([1-9][0-9]*) 10126 600 0 1\n',guard_raw);need(match is not None,'EXACT_ORIGINAL_GUARD');dev,ino=[x.decode()for x in match.groups()]
  helper=R/'planning/betaandroid06/recovery06.jar';wrapper=R/'planning/betaandroid06/run-guest.sh';commands=[(['shell','mkdir','-m','0755',guest],256),(['push',str(helper),guest+'/recovery06.jar'],4096),(['push',str(plan_path),guest+'/plan.record'],4096),(['push',str(wrapper),guest+'/run.sh'],4096),(['shell','chmod','0444',guest+'/recovery06.jar',guest+'/plan.record',guest+'/run.sh'],256),(['shell','rm','-f',guest+'/recovery06.jar',guest+'/plan.record',guest+'/run.sh'],256),(['shell','rmdir',guest],256)];fixed.extend(commands)
  read(commands[0][0],maximum=256);staged=True
  for args,maximum in commands[1:5]:read(args,maximum=maximum)
  remote_refs={}
  for key,h,path in [('helper',m['productInputClosure']['pins']['planning/betaandroid06/recovery06.jar'],guest+'/recovery06.jar'),('wrapper',m['productInputClosure']['pins']['planning/betaandroid06/run-guest.sh'],guest+'/run.sh'),('plan',sha_bytes(plan_raw),guest+'/plan.record')]:
   args=['shell','sha256sum',path];fixed.append((args,256));remote_refs[key],data=read(args,maximum=256);need(data.decode().split()==[h,path],'EXACT_REMOTE_INPUT_SHA')
  helper_command=['shell','sh',guest+'/run.sh',values['boot'].decode().strip(),dev,ino,genesis['baseAPK']];fixed.append((helper_command,8192));helper_ref,result=read(helper_command,seconds=6,maximum=8192)
  second=d.export_cold(1,time.monotonic_ns()+60_000_000_000);exports=[first,second];d.command(['shell','sh','-c',proto.COLD],deadline_ns=time.monotonic_ns()+10_000_000_000,maximum_bytes=256);refs['coldAfter']=d.last_command_ref
  v={'format':'aeris-domain-cold-forensic-observation','candidateSHA256':a.candidate_sha,'APKSHA256':m['native']['APK_SHA256'],'kernelBootUUID':values['boot'].decode().strip(),'refs':refs,'preparationRef':d.content_reader_preparation,'captures':exports,'ActivityStarted':False,'APStarted':False,'APKInstalled':False,'authorityRestorable':False,'archiveDispatched':False,'resetDispatched':False,'G1Acceptance':False};proof={'cold':v,'nonce':nonce,'guest':guest,'guardDev':dev,'guardIno':ino,'planRef':plan_ref,'helperCommandRef':helper_ref,'remoteHashRefs':remote_refs};verified=verify_capture(owner,{'g110Recovery06':proof});owner.write('recovery06-observation.json',proof);owner.write('recovery06-receiver.json',verified);cleanup();d.close_observer();case['maintenanceRC01']={'g110Recovery06':proof};owner.close_forensic_only();owner.close_guardian(failed=False);owner.write('owner-terminal.json',{'status':'RECOVERY06_CLOSED_AWAIT_NEW_BOOT_NOT_G1_NOT_FLIGHT','candidateSHA256':a.candidate_sha,'flightAcceptance':False,'authorityRestorable':False},closing=True);print(json.dumps({'status':'RECOVERY06_CLOSED_AWAIT_NEW_BOOT_NOT_G1_NOT_FLIGHT','slot':scope.name}))
 except BaseException as error:
  if d is not None:
   try:cleanup()
   except BaseException as secondary:error.add_note('RECOVERY_INPUT_SCRATCH_CLOSE:'+str(secondary))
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
