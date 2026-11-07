"""One original SDK cold boot, two fixed samples and cold private replay."""
from pathlib import Path
import argparse,hashlib,json,os,signal,sys,time,traceback
R=Path(__file__).resolve().parents[3]
def main():
 p=argparse.ArgumentParser(allow_abbrev=False)
 for n in('candidate','candidate-sha','spec','role'):p.add_argument('--'+n,required=True)
 p.add_argument('--execute-authorization');p.add_argument('--execute-authorization-sha');p.add_argument('--inspect',action='store_true');a=p.parse_args();c=Path(a.candidate).resolve();os.environ.update(AERIS_REPOSITORY_ROOT=str(R),AERIS_CANDIDATE_DIR=str(c),AERIS_CANDIDATE_SHA256=a.candidate_sha);sys.path[:0]=[str(c/'source'),str(R)]
 from aeris_runtime.candidate import load,sha
 from aeris_runtime.entry import module_origin_receipt
 from aeris_runtime.release_plan_h13 import role,require_execution
 from aeris_runtime.product_runtime import WorkbenchRuntime
 from aeris_runtime.preview10 import preview
 from aeris_runtime.fresh_qualification import anchor,need,verify_sdk,require_sdk_pair
 from aeris_runtime.status15_reader import command
 from aeris_runtime.once_reader import read_ref
 from planning.betarc01.diagnostics.package_device01 import ReadOnlyPackageDevice
 from planning.betaandroid01.fresh import runner as proto
 from planning.betaandroid01.fresh.replay import replay_private_tar
 need(a.role in('sdk-first','sdk-second'),'EXACT_SDK_ROLE');m=load(c,a.candidate_sha);module_origin_receipt(c);planned=role(a.role);scope=R/'evidence/betarc01'/planned['slot'];held=m['productInputClosure']['pins'];need(held.get(str(Path(__file__).resolve().relative_to(R)))==sha(Path(__file__)),'HELD_ENTRY')
 genesis=anchor();need(m['native']['APK_SHA256']==genesis['APK_SHA256'],'SELECTED_FRESH_APK');spec=Path(a.spec).resolve();need(held.get(str(spec.relative_to(R)))==sha(spec),'HELD_SPEC');forecast=preview(c,a.candidate_sha,scope,R/'planning/betarc01',spec,seconds=180);need(all(forecast[k]for k in('metadataAdmitted','artifactAdmitted','diskAdmitted')),'ADMISSION')
 if a.inspect:print(json.dumps({'status':'FRESH_SDK_INSPECTED_NO_ACTORS','forecast':forecast}));return
 require_execution(a.role,a.candidate_sha,a.execute_authorization,a.execute_authorization_sha)
 class Device(ReadOnlyPackageDevice):
  def _command_bound(self,args):
   if tuple(args)==proto.TAR:return 32768
   if tuple(args)in(proto.BOOT,proto.PROFILE,proto.PM_PATH,proto.DUMP_PACKAGE)or args==['shell','sha256sum',genesis['baseAPK']]or args==['shell','sh','-c',proto.PRIVATE_STAT]:return 65536 if tuple(args)==proto.DUMP_PACKAGE else 4096
   return super()._command_bound(args)
 owner=WorkbenchRuntime(c,a.candidate_sha,evidence=scope,planning=R/'planning/betarc01',spec=spec,seconds=180);scope.mkdir(exist_ok=False);d=None;stopped=False
 def stop(sig,frame):
  nonlocal stopped
  stopped=True
 def check():need(not stopped,'TERMINATED');owner.check()
 signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGINT,stop)
 try:
  owner.bootstrap();case=owner.create_case(planned['run'],seconds=180);owner.start_writer();d=Device(case['device'].adb,'emulator-5582',case['device'].root,budget=owner.budget,observer_tag='AERIS_PRODUCT_STATUS');d.live_check=check
  d.wait_owned_ready(deadline_ns=time.monotonic_ns()+60_000_000_000);d.prepare_content_reader(deadline_ns=time.monotonic_ns()+30_000_000_000)
  def read(args):
   limit=15_000_000_000 if tuple(args)==proto.TAR else 10_000_000_000
   raw=d.command(list(args),deadline_ns=time.monotonic_ns()+limit,maximum_bytes=d._command_bound(list(args)));ref=d.last_command_ref;row,argv,remote,out=command(d.root,ref);need(row['exit']==0 and row['captureComplete']and read_ref(d.root,row['stderrRef'])==b''and out==raw,'COMPLETE_ORIGINAL_READ');return ref,raw
  targets=time.monotonic_ns();samples=[];boot=None
  for offset in(0,30):
   target=targets+offset*1_000_000_000
   while time.monotonic_ns()<target:check();time.sleep(min(.1,max(0,target-time.monotonic_ns())/1e9))
   refs={}
   for name,args in [('boot',proto.BOOT),('cold',('shell','sh','-c',proto.COLD)),('user',('shell','am','get-current-user')),('profile',proto.PROFILE),('path',proto.PM_PATH),('apk',('shell','sha256sum',genesis['baseAPK'])),('stat',('shell','sh','-c',proto.PRIVATE_STAT))]:
    refs[name],raw=read(args)
    if name=='boot':boot=raw.decode().strip()
   samples.append({'offsetSeconds':offset,'targetHostNs':target,'refs':refs})
  tarref,raw=read(proto.TAR);replay=replay_private_tar(raw,hashlib.sha256(raw).hexdigest(),genesis['authorizationSHA256'],genesis['registryHead']);coldref,_=read(('shell','sh','-c',proto.COLD))
  value={'format':'aeris-fresh-sdk-cold-observation','candidateSHA256':a.candidate_sha,'APK_SHA256':m['native']['APK_SHA256'],'nativeSourceSHA256':m['native']['sourceSHA256'],'role':a.role,'kernelBootUUID':boot,'samples':samples,'privateTARRef':tarref,'coldAfterRef':coldref,'replay':replay,'adb':d.adb,'activityStarted':False,'APStarted':False,'authorityRestorable':False}
  verify_sdk(owner,{'freshSDK':value});owner.write('fresh-sdk.json',value);d.close_observer();case['maintenanceRC01']={'freshSDK':value};owner.close_sdk_only();owner.close_guardian(failed=False);owner.write('owner-terminal.json',{'status':'FRESH_SDK_COLD_CLOSED_NOT_FLIGHT','candidateSHA256':a.candidate_sha,'kernelBootUUID':boot,'flightAcceptance':False,'authorityRestorable':False},closing=True);print(json.dumps({'status':'FRESH_SDK_COLD_CLOSED_NOT_FLIGHT','role':a.role,'boot':boot}))
 except BaseException as primary:
  if d is not None:
   try:d.close_observer()
   except BaseException as x:primary.add_note('SDK_DEVICE_CLOSE:'+str(x))
  if owner.budget is not None:
   try:owner.persist_owner_error(traceback.format_exc());owner.fail_case(primary)
   except BaseException as x:primary.add_note('SDK_DISPOSAL:'+str(x))
  try:
   if not owner.closed:owner.close_guardian(failed=True)
  except BaseException as x:primary.add_note('SDK_GUARDIAN_CLOSE:'+str(x))
  raise
if __name__=='__main__':main()
