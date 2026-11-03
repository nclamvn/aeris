#!/usr/bin/env python3
"""Fresh coldboot qualification only; no install, Activity, AP or automatic repair."""
from pathlib import Path
import argparse,hashlib,json,os,signal,sys,time,traceback
P=Path(__file__).resolve();R=P.parents[3]
def terminal_summary(owner):
 def ref(name):
  p=owner.root/name;raw=p.read_bytes()
  return {'path':name,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
 return {'format':'aeris-h12-status-measurement-owner-terminal','version':1,'status':'STATUS_ONLY_MEASUREMENT_CLOSED_AWAITING_ROOT_NOT_QUALIFICATION','candidateSHA256':owner.digest,'originalEvidence':[ref(n)for n in('reports/coldboot-h12.json','reports/native-maintenance-case-closure.json','guardian/closure.json','diagnostics/guardian-process/close.json')],'flightAcceptance':False,'APGroundProven':False,'authorityRestorable':False,'normalFlightClosureClaimed':False,'SDKQualificationClaimed':False,'G1AcceptanceClaimed':False}
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--candidate',required=True);ap.add_argument('--candidate-sha',required=True);ap.add_argument('--spec',required=True);ap.add_argument('--intent',required=True);ap.add_argument('--intent-sha',required=True);ap.add_argument('--install-stage-proof',required=True);ap.add_argument('--install-stage-proof-sha',required=True);ap.add_argument('--slot',choices=('m1001',),required=True);ap.add_argument('--inspect',action='store_true');a=ap.parse_args();candidate=Path(a.candidate).resolve();os.environ.update(AERIS_REPOSITORY_ROOT=str(R),AERIS_CANDIDATE_DIR=str(candidate),AERIS_CANDIDATE_SHA256=a.candidate_sha,PYTHONDONTWRITEBYTECODE='1');sys.path[:0]=[str(candidate/'source'),str(R)]
 from aeris_runtime.candidate import load,sha
 from aeris_runtime.entry import module_origin_receipt
 from aeris_runtime.product_inputs import validate
 from aeris_runtime.product_runtime import WorkbenchRuntime
 from aeris_runtime.preview10 import preview
 from aeris_runtime.once_reader import read_ref
 from aeris_runtime.status15_reader import command
 from aeris_runtime.rc01 import ref_file
 from planning.betarc01.diagnostics.package_device01 import ReadOnlyPackageDevice,PACKAGE,STAT,COLD,private_export_eligible,need
 from aeris_runtime.installclosure_h4 import private_table,original_private_table,safe_code_path,package_state,original_command
 class ColdBootDeviceH4(ReadOnlyPackageDevice):
  def bind(self,path):self.base=safe_code_path(path)
  def _command_bound(self,args):
   need(self.serial=='emulator-5582'and self.observer.tag=='AERIS_PRODUCT_STATUS','H4_COLD_DEVICE')
   if args in(['shell','pm','path',PACKAGE],['shell','sha256sum',self.base]):return 4096
   if args[:1]==['install']or args==['shell','sync']:raise ValueError('H4_BOOT_NO_INSTALL_SYNC')
   return super()._command_bound(args)
 intentpath=Path(a.intent).resolve();need(intentpath.is_relative_to(R/'evidence/betarc01')and intentpath.is_file()and intentpath.stat().st_size<=8192 and not any(p.is_symlink()for p in[intentpath,*intentpath.parents]),'H4_INTENT_SCOPE');raw=intentpath.read_bytes();need(hashlib.sha256(raw).hexdigest()==a.intent_sha,'H4_INTENT_SHA');intent=json.loads(raw);manifest=load(candidate,a.candidate_sha);module_origin_receipt(candidate);graph=validate(manifest['productInputClosure']);need(graph['pins'].get(str(P.relative_to(R)))==sha(P),'H4_SOURCE_HELD_BOOT_ENTRY');proofpath=Path(a.install_stage_proof).absolute();need(proofpath.is_relative_to(R/'evidence/betarc01')and proofpath.is_file()and proofpath.stat().st_size<=32768 and not any(p.is_symlink()for p in[proofpath,*proofpath.parents]),'H4_ROOT_INSTALL_STAGE_PROOF_SCOPE');raw=proofpath.read_bytes();need(hashlib.sha256(raw).hexdigest()==a.install_stage_proof_sha,'H4_ROOT_INSTALL_STAGE_SHA');proof=json.loads(raw)
 from aeris_runtime.measurement_h12 import require_prior
 from aeris_runtime.reconcile_h11 import originals,rich_table,reconcile
 from planning.betarc01.continuation_h11.anchor import source_replay
 prior=require_prior(proof,manifest,a.candidate_sha);priorBoot=prior['lastVerifiedKernelBootUUID'];path=prior['baseAPK'];report=json.loads((R/'evidence/betarc01/m902/reports/coldboot-h11.json').read_bytes())
 spec=Path(a.spec).resolve();run='beta-rc01-health-measure01';need(intent.get('format')=='aeris-h12-root-status-measurement-intent'and intent.get('status')=='ROOT_SOURCE_QUALIFIED_STATUS_ONLY_MEASUREMENT_NOT_QUALIFICATION'and intent.get('candidateSHA256')==a.candidate_sha and intent.get('specSHA256')==sha(spec)and intent.get('entrySHA256')==sha(P)and intent.get('slot')==a.slot and intent.get('run')==run and intent.get('prerequisiteSHA256')==a.install_stage_proof_sha,'EXACT_ROOT_H11_INTENT');scope=R/'evidence/betarc01'/a.slot;need(not scope.exists(),'FRESH_POSITIVE_SLOT');forecast=preview(candidate,a.candidate_sha,scope,R/'planning/betarc01',spec,seconds=180);need(all(forecast[k]for k in('metadataAdmitted','artifactAdmitted','diskAdmitted')),'H11_POSITIVE_ADMISSION')
 if a.inspect:print(json.dumps({'status':'H4_BOOT_PREVIEW_NO_ACTORS','forecast':forecast}));return
 owner=WorkbenchRuntime(candidate,a.candidate_sha,evidence=scope,planning=R/'planning/betarc01',spec=spec,seconds=180);owner.root.mkdir(exist_ok=False);device=None;stopped=False
 def stop(sig,frame):
  nonlocal stopped
  stopped=True
 def check():need(not stopped,'H4_BOOT_TERMINATED');owner.check()
 signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGINT,stop)
 def read(args):
  device.command(args,deadline_ns=time.monotonic_ns()+10_000_000_000,maximum_bytes=device._command_bound(args));ref=device.last_command_ref;row,argv,remote,out=command(device.root,ref);return ref,out
 try:
  owner.bootstrap();case=owner.create_case(run,seconds=180);owner.start_writer();need(case['device'].sequence==0,'UNUSED_DEVICE');device=ColdBootDeviceH4(case['device'].adb,'emulator-5582',case['device'].root,budget=owner.budget,observer_tag='AERIS_PRODUCT_STATUS');device.bind(path);device.live_check=check;ready=device.wait_owned_ready(deadline_ns=time.monotonic_ns()+60_000_000_000);ready_ns=json.loads(read_ref(device.root,ready))['finishedHostNs'];device.prepare_content_reader(deadline_ns=time.monotonic_ns()+30_000_000_000);prep=json.loads(read_ref(device.root,device.content_reader_preparation));samples=[]
  for offset in(0,30):
   target=ready_ns+offset*1_000_000_000
   while time.monotonic_ns()<target:
    check();remaining=target-time.monotonic_ns()
    if remaining>0:time.sleep(min(.1,remaining/1e9))
   check();refs={};refs['boot'],boot=read(['shell','cat','/proc/sys/kernel/random/boot_id']);need(boot.decode().strip()==prep['kernelBootUUID']and boot.decode().strip()!=priorBoot,'NEW_STABLE_ACTUAL_BOOT');refs['user'],user=read(['shell','am','get-current-user']);need(user==b'0\n','USER0');refs['cold'],cold=read(['shell','sh','-c',COLD]);need(cold==b'ABSENT\n','NO_ACTIVITY_COLD');refs['path'],out=read(['shell','pm','path',PACKAGE]);need(out.decode().strip()=='package:'+device.base,'PERSISTED_SELECTED_CODEPATH');refs['sha'],out=read(['shell','sha256sum',device.base]);need(out.decode().split()==[manifest['native']['APK_SHA256'],device.base],'PERSISTED_SELECTED_APK');refs['dump'],out=read(['shell','dumpsys','package',PACKAGE]);need(package_state(out,broken=False)==path,'PERSISTED_PARSED_UID');value={'offsetSeconds':offset,'targetHostNs':target,'finishedHostNs':time.monotonic_ns(),'commandRefs':refs,'authorityRestorable':False};owner.write('coldboot-%02d.json'%offset,value);samples.append(value)
  uidref,uid=read(['shell','id','-u']);need(uid==b'0\n','ACTUAL_ROOT');statref,stat=read(['shell','sh','-c',STAT]);coldref,cold=read(['shell','sh','-c',COLD]);need(stat.startswith(b'directory 10141 10141 ')and cold==b'ABSENT\n'and prep.get('actualUID0')is True and prep.get('confirmation')=='READONLY_UID0_AND_SAME_KERNEL_BOOT_OBSERVED','FRESH_COLD_ROOT_PRIVATE');device.diagnostic_root_cold_private=True;backup=device.export_root_private(deadline_ns=time.monotonic_ns()+60_000_000_000);semantic=reconcile(backup['path'],backup['sha256'],source_candidate=a.candidate_sha,native_apk_sha=manifest['native']['APK_SHA256'],native_source_sha=manifest['native']['sourceSHA256']);need(backup['sha256']==source_replay()['asset']['raw']['sha256']and rich_table(backup['path'])==rich_table(report['rootPrivateBackup']['path']),'H12_CURRENT_EXACT_M801_AND_LAST_VERIFIED_PRIVATE');afterref,after=read(['shell','sh','-c',COLD]);need(after==b'ABSENT\n','COLD_AFTER_TAR');value={'format':'aeris-h12-status-only-observation','version':1,'status':'SDK_ONLY_ORIGINALS_OBSERVED_AWAITING_NORMAL_CLOSE','candidateSHA256':a.candidate_sha,'RootIntentSHA256':a.intent_sha,'priorKernelBootUUID':priorBoot,'priorBootScope':'LAST_VERIFIED_M902_NOT_G106','failedG106BootCaptured':False,'baseAPK':path,'samples':samples,'rootPrivateBackup':backup,'reconciliation':semantic,'tarProfileObservation':{'observation':semantic['tarTransportProfile'],'originalCaptureRef':backup['captureReceiptRef']},'preparationRef':device.content_reader_preparation,'finalUIDRef':uidref,'finalStatRef':statref,'finalColdRef':coldref,'afterBackupColdRef':afterref,'APKInstalled':False,'ActivityStarted':False,'APStarted':False,'authorityRestorable':False,'flightAcceptance':False};owner.write('coldboot-h12.json',value);device.close_observer();case['maintenanceRC01']={'statusOnlyH12':value};closed=owner.close_sdk_only();guardian=owner.close_guardian(failed=False);owner.write('owner-terminal.json',terminal_summary(owner),closing=True);print(json.dumps({'status':'STATUS_ONLY_MEASUREMENT_CLOSED_AWAITING_ROOT_NOT_QUALIFICATION','flightAcceptance':False}))
 except BaseException as primary:
  if device is not None:
   try:device.close_observer()
   except BaseException as secondary:primary.add_note('H4_BOOT_DEVICE_CLOSE:'+str(secondary))
  if owner.budget is not None:
   try:owner.persist_owner_error(traceback.format_exc());owner.fail_case(primary)
   except BaseException as secondary:primary.add_note('H4_BOOT_DISPOSAL:'+str(secondary))
  try:
   if not owner.closed:owner.close_guardian(failed=True)
  except BaseException as secondary:primary.add_note('H4_BOOT_GUARDIAN:'+str(secondary))
  print(json.dumps({'status':'FAILED_STATUS_MEASUREMENT_NO_RETRY_NOT_QUALIFICATION','error':str(primary),'notes':getattr(primary,'__notes__',[]),'flightAcceptance':False}));raise
if __name__=='__main__':main()
