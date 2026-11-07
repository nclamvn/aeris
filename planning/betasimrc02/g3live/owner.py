#!/usr/bin/env python3
"""Autonomous short-only180s product workload owner. Source-held driver only.
Root invokes after independent source/native gates. No interactive wait or retry.
The scenario drives public Android UI; private control only enrolls/seals evidence.
"""
from pathlib import Path
import argparse,hashlib,importlib.util,json,os,shutil,signal,sys,time,traceback
P=argparse.ArgumentParser(allow_abbrev=False);P.add_argument('--candidate',required=True);P.add_argument('--candidate-sha',required=True);P.add_argument('--spec',required=True);P.add_argument('--image',required=True);P.add_argument('--node',required=True);P.add_argument('--scenario',required=True);P.add_argument('--seconds',type=int,choices=(180,760),default=180);P.add_argument('--run',required=True);P.add_argument('--campaign-slot',required=True,choices=None);P.add_argument('--accepted-short');P.add_argument('--accepted-short-sha');P.add_argument('--gate-proof',action='append',default=[]);P.add_argument('--storage-anchor',required=True);P.add_argument('--storage-anchor-sha',required=True);P.add_argument('--remaining-generations',required=True,type=int);P.add_argument('--inspect',action='store_true');args=P.parse_args()
REPO=Path(__file__).resolve().parents[3];CANDIDATE=Path(args.candidate).resolve();os.environ.update(AERIS_REPOSITORY_ROOT=str(REPO),AERIS_CANDIDATE_DIR=str(CANDIDATE),AERIS_CANDIDATE_SHA256=args.candidate_sha,PYTHONDONTWRITEBYTECODE='1');sys.path[:0]=[str(CANDIDATE/'source'),str(REPO)]
from aeris_runtime.product_runtime import WorkbenchRuntime
from aeris_runtime.product_inputs import validate
from aeris_runtime.candidate import load
from aeris_runtime.metadata_budget import encoded
from aeris_runtime.product_seal import verify_product_seal

def need(v,n):
 if not v:raise RuntimeError('ROOT_OWNER_'+n)
from aeris_runtime.entry import module_origin_receipt
manifest=load(CANDIDATE,args.candidate_sha);module_origin_receipt(CANDIDATE);graph=validate(manifest['productInputClosure']);entry=Path(__file__).resolve();need(graph['pins'].get(str(entry.relative_to(REPO)))==hashlib.sha256(entry.read_bytes()).hexdigest(),'EXACT_SOURCE_HELD_OWNER_ENTRY');scenario=Path(args.scenario).resolve();need(scenario.is_relative_to(REPO),'SCENARIO_INSIDE_SOURCE_GRAPH');relative=str(scenario.relative_to(REPO));need(graph['pins'].get(relative)==hashlib.sha256(scenario.read_bytes()).hexdigest(),'EXACT_SOURCE_HELD_PUBLIC_UI_SCENARIO');need(Path(args.node).is_absolute()and Path(args.node).is_file(),'EXACT_NODE_EXECUTABLE')
from aeris_runtime.mission16 import nominal_duration,verify_short
from aeris_runtime.rc01 import qualify_existing,qualify_closed,KINDS
from aeris_runtime.acceptance_rc01 import require_prerequisites
from aeris_runtime.release_plan_h13 import role_for_slot,plan,require_execution
role_name,planned=role_for_slot(args.campaign_slot);need(planned['driver']=='owner'and args.run==planned['run']and args.seconds==planned['seconds']and args.remaining_generations==planned['remainingGenerations']and relative==plan()['sourceScenario'],'H13_FINITE_OWNER_ROLE_NO_CALLER_DISCOUNT')
if not args.inspect:require_execution(role_name,args.candidate_sha,os.environ.get('AERIS_H13_EXECUTION_AUTH'),os.environ.get('AERIS_H13_EXECUTION_SHA'))
nominal_duration(args.campaign_slot,args.seconds)
if not args.inspect:require_prerequisites(KINDS[args.campaign_slot],args.gate_proof,manifest,args.candidate_sha)
if args.seconds==760:verify_short(args.accepted_short,args.accepted_short_sha,manifest,args.candidate_sha,REPO)
if args.inspect:
 print(json.dumps({'status':'SOURCE_GRAPH_VALIDATED_NO_ACTORS','candidateSHA256':args.candidate_sha,'scenario':relative,'provider':'WORKBENCH_SIM_V1','sourceGateStillRequired':True}));raise SystemExit(0)
owner=WorkbenchRuntime(CANDIDATE,args.candidate_sha,evidence=REPO/'evidence/betarc01'/args.campaign_slot,planning=REPO/'planning/betarc01',spec=args.spec,seconds=args.seconds);
from aeris_runtime.preview10 import preview
preflight=preview(CANDIDATE,args.candidate_sha,owner.root,owner.planning,Path(args.spec),seconds=args.seconds)
need(preflight['metadataAdmitted']and preflight['artifactAdmitted']and preflight['diskAdmitted'],'PURE_ADMISSION_PREVIEW_REFUSED_NO_SLOT_CREATED')
owner.root.mkdir(exist_ok=False);stopped=False

def stop(sig,frame):
 global stopped
 stopped=True
signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGINT,stop)
def check():
 need(not stopped,'TERMINATION_REQUEST');owner.check()
def command(action):
 need(action in('NATIVE_READY','NATIVE_ROLLOVER','SEAL_PRODUCT','VERIFY_NATIVE_INPUTS','PREPARE_RAW_EXPORT','STATUS'),'PRIVATE_MANAGEMENT_ALLOWLIST');c=owner.case;c.setdefault('managementSequence',0);c['managementSequence']+=1;n=c['managementSequence'];row={'sequence':n,'ownerPID':os.getpid(),'run':c['context']['run'],'candidateSHA256':args.candidate_sha,'action':action};path=owner.root/'reports'/('companion-control-'+c['context']['run']+'.jsonl');owner.budget.append_json('external_task',path,row,maximum=2048)
 return wait_progress('COMMAND_COMPLETE',lambda v:v.get('sequence')==n,timeout=20)
def wait_progress(kind,predicate=lambda v:True,*,timeout=30):
 end=time.monotonic()+timeout;path=owner.case['root']/'product/reports/companion-progress.jsonl'
 while time.monotonic()<end:
  check()
  if path.exists():
   raw=path.read_bytes();need(len(raw)<=1024*1024 and raw.endswith(b'\n'),'COMPANION_PROGRESS_ORIGINAL_BOUND')
   for line in raw.splitlines():
    row=json.loads(line);need(row['pid']==owner.case['companion'].process.pid and row['run']==owner.case['context']['run'],'GENUINE_OWNED_COMPANION_PROGRESS')
    if row['kind']=='FAILED':raise RuntimeError('COMPANION_FAILED:'+str(row['data']))
    if row['kind']==kind and predicate(row['data']):return owner.command_progress(row,raw)if kind=='COMMAND_COMPLETE'else row
  time.sleep(.05)
 raise TimeoutError('ROOT_OWNER_FINITE_WAIT_'+kind)
try:
 owner.bootstrap();case=owner.create_case(args.run,seconds=args.seconds);case['missionKindRC01']='corridor'if KINDS[args.campaign_slot]=='corridor'else'polygon';case['faultKindRC01']=KINDS[args.campaign_slot]if KINDS[args.campaign_slot]in('link-loss','ap-reboot','native-restart')else None;descriptor=owner.start_writer();descriptor_path=owner.root/'reports/product-descriptor-01.json';case['device'].live_check=check;ready=case['device'].wait_owned_ready(deadline_ns=time.monotonic_ns()+60_000_000_000);owner.event('ANDROID_OS_READY',{'readinessRef':ready,'APStarted':False});case['device'].prepare_content_reader(deadline_ns=time.monotonic_ns()+30_000_000_000);qualify_existing(owner,case,args.storage_anchor,args.storage_anchor_sha,args.node,remaining_generations=args.remaining_generations)
 argv=[args.node,'--import',str(REPO/'planning/nativejournal17/runtime/verified-loader.mjs'),str(REPO/'planning/betarc01/runtime/product-companion-rc01.mjs'),'--manifest',str(CANDIDATE/'candidate.json'),'--candidate-sha',args.candidate_sha,'--descriptor',str(descriptor_path),'--owner-pid',str(os.getpid()),'--maximum-seconds',str(min(1800,args.seconds+360))];owner.start_companion(argv);wait_progress('READY',timeout=45)
 device=case['device'];case['createdReverses']=[];current=device.command(['reverse','--list'],deadline_ns=time.monotonic_ns()+10_000_000_000,maximum_bytes=4096).decode().splitlines()
 for port in(8895,8896):
  expected='tcp:'+str(port);matches=[r.split()for r in current if expected in r.split()]
  if matches:need(all(r[-2:]==[expected,expected]for r in matches),'EXISTING_REVERSE_WRONG_TARGET')
  else:device.command(['reverse','--no-rebind',expected,expected],deadline_ns=time.monotonic_ns()+10_000_000_000,maximum_bytes=4096);case['createdReverses'].append(port)
 case['native'].start(deadline_ns=time.monotonic_ns()+20_000_000_000);case['writer'].register_native_probe(case['native']);command('NATIVE_READY');owner.start_resources(args.image);owner.event('ANDROID_UI_WORKLOAD_READY',{'URL':'http://127.0.0.1:8896','scenario':relative,'readOnlyRootManagementNoFlightCommands':True})
 case['managementCommand']=command
 spec=importlib.util.spec_from_file_location('source_held_public_ui_scenario',scenario);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);result=module.run(owner,case,check)
 if result.get('status')=='PUBLIC_ANDROID_EXPECTED_INTERRUPTION_OBSERVED':
  closure=owner.close_expected_interruption(result);owner.close_guardian();print(json.dumps(owner.finish_expected_interruption(closure)))
 else:
  need(type(result)is dict and result.get('status')=='PUBLIC_ANDROID_UI_WORKLOAD_COMPLETED'and result.get('manualIntervention')is False,'SCENARIO_COMPLETE_NOT_SUMMARY_PASS');case['productSourceSeal']=command('SEAL_PRODUCT')['data']['result'];case['native'].status(deadline_ns=time.monotonic_ns()+15_000_000_000);case['native'].export_closed(case['resources'],deadline_ns=time.monotonic_ns()+60_000_000_000);qualify_closed(owner,case,args.node);case['nativeClosedDescriptor']=case['writer'].register_closed_native(case['native']);case['writer'].native_closed_inputs['archiveProofRef']=case['archiveProofRef17'];case['nativeCryptoProof']=command('VERIFY_NATIVE_INPUTS')['data']['result'];seal=verify_product_seal(owner,case,result);raw=owner.drain_flight(seal);command('PREPARE_RAW_EXPORT')
  # Public Android UI driver performs genuine SAF pickers and independent import.
  need(callable(getattr(module,'handoff',None)),'FULL_RAW_SAF_DRIVER_REQUIRED');handoff=module.handoff(owner,case,raw,check);need(handoff.get('status')=='SAF_FULL_RAW_BYTES_EXPORTED_RECEIVER_VERIFIED','FULL_RAW_NATIVE_SAF_NOT_MANIFEST_ONLY');from_checkpoint=__import__('aeris_runtime.journey',fromlist=['checkpoint']).checkpoint(owner,case,'SAF_RECEIVED',{'receiverStatus':handoff['status'],'fullGateIndependentAcceptanceRequired':True});closure=owner.close_case(seal);guardian=owner.close_guardian()
  owner.write('owner-terminal.json',{'format':'aeris-product-owner-terminal','version':2,'status':'UI_WORKLOAD_CLOSED_AWAITING_INDEPENDENT_BETA_ACCEPTANCE','candidateSHA256':args.candidate_sha,'scenarioStatus':result['status'],'handoffStatus':handoff['status'],'caseClosurePath':'reports/case-'+args.run+'-closure.json','guardianClosurePath':'guardian/closure.json','normalCompletedClosureClaimed':True,'flightAcceptance':False},closing=True);print(json.dumps({'status':'CLOSED_AWAITING_INDEPENDENT_ACCEPTANCE','evidence':str(owner.root)}))
except BaseException as primary:
 try:owner.revoke_failure_ingress()
 except BaseException as secondary:primary.add_note('INGRESS_REVOKE_SECONDARY:'+type(secondary).__name__+':'+str(secondary)[:160])
 if owner.budget is not None:
  try:owner.persist_owner_error(traceback.format_exc())
  except BaseException as storage:primary.add_note('OWNER_TRACE_UNDURABLE:'+type(storage).__name__+':'+str(storage)[:256])
  try:
   if owner.closed and owner.case is not None and owner.case.get('closed')is True and getattr(owner,'guardian_close_result',{}).get('normalSDKAndGuardianExitZero')is True:
    from aeris_runtime.g3_lifecycle import record_cold_failure
    record_cold_failure(owner,primary)
   else:owner.fail_case(primary)
  except BaseException as cleanup:primary.add_note('FAILURE_DISPOSAL_SECONDARY:'+str(cleanup))
 try:
  if not owner.closed:owner.close_guardian(failed=True)
 except BaseException as cleanup:primary.add_note('GUARDIAN_DISPOSAL_SECONDARY:'+str(cleanup))
 from aeris_runtime.guardian_cause11 import diagnostic
 print(json.dumps({'status':'FAILED_PRESERVED_NOT_ACCEPTANCE','guardianCause':diagnostic(primary),'error':type(primary).__name__+':'+str(primary),'notes':getattr(primary,'__notes__',[])}));raise
