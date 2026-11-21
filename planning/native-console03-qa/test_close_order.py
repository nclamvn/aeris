"""Actual WorkbenchRuntime close_guardian and new raw-retention branch ordering.
Physical Guardian, old closure/IPC IO and raw payload proof boundaries are mocked.
This does not qualify real SDK closure, bytes, IPC, Android or SITL.
"""
import hashlib,json,sys,types
from pathlib import Path
from contextlib import ExitStack
from unittest.mock import patch
A=Path(__file__).resolve().parent;R=A.parents[1];sys.path[:0]=[str(R/'planning/native-console03'),str(R)]
from sealed_selection import selection,HERE,PIN
with selection()as(_,source):
 from aeris_runtime.product_runtime import WorkbenchRuntime
 from aeris_runtime import sdk_shutdown05,ipc_trace10,raw_retention,sdk_raw_console,member_pack
 cases=[]
 for fail in(False,True):
  events=[];published=False;owner=WorkbenchRuntime(HERE/'polygon-capsule.zip',PIN,evidence=R/'evidence/betarc01/m7201',planning=R/'planning/betarc01',spec=HERE/'emulator-spec.json',seconds=180)
  class PhysicalBoundary:
   pid=777
   def poll(self):return 0
  class GuardianBoundary:
   process=PhysicalBoundary()
   def wait(self,deadline):events.append('physical-wait');return {'exit':0,'pid':777}
  class BudgetBoundary:
   def snapshot(self):return {'sdkRawConsole':True}
   def begin_failure_drain(self,e):events.append('failure-disposition')
  owner.guardian=GuardianBoundary();owner.budget=BudgetBoundary();owner.health=lambda:events.append('health');owner.persist_check_metrics=lambda:events.append('metrics')
  def normal(*a,**kw):
   nonlocal_marker[0]=True;events.append('normal-sdk-closure-proof')
   if fail:raise ValueError('INJECTED_NORMAL_CLOSURE_FAILURE')
  nonlocal_marker=[False]
  def logical(path,*args,**kw):
   assert nonlocal_marker[0]and not fail and 'physical-wait'in events
   events.append('read-published-guardian-closure');return json.dumps({'outputCapture':{'stdout':{'path':'raw-proof-boundary'}}}).encode()
  def original_raw(root,cap):events.append('read-verified-raw-original');return b'original'
  with ExitStack()as stack:
   stack.enter_context(patch.object(sdk_shutdown05,'normal_close',normal));stack.enter_context(patch.object(ipc_trace10,'flush_clients',lambda *a,**k:events.append('flush-original-ipc')));stack.enter_context(patch.object(member_pack,'logical_original',logical));stack.enter_context(patch.object(sdk_raw_console,'read_console',original_raw))
   try:value=owner.close_guardian()
   except ValueError as e:assert fail and str(e)=='INJECTED_NORMAL_CLOSURE_FAILURE'
   else:assert not fail and value['guardianRawConsole']['status']=='CANONICAL_LIVE_RAW_ORIGINAL_RETAINED_NO_SECOND_COPY'and value['guardianRawConsole']['guardianCreditBytes']==0
  if fail:assert 'read-published-guardian-closure'not in events and 'read-verified-raw-original'not in events
  else:assert events.index('physical-wait')<events.index('normal-sdk-closure-proof')<events.index('flush-original-ipc')<events.index('read-published-guardian-closure')<events.index('read-verified-raw-original')
  cases.append({'normalClosureFailureInjected':fail,'events':events,'readRawEarly':False})
 result={'status':'PASS_ACTUAL_OWNER_AND_RETENTION_ORDER_WITH_EXPLICIT_IO_BOUNDARIES','candidateSHA256':PIN,'cases':cases,'sourceSHA256':{n:hashlib.sha256(source[n]).hexdigest()for n in('aeris_runtime/product_runtime.py','aeris_runtime/raw_retention.py')},'mockedBoundaries':['Guardian process wait/poll','normal SDK closure verification','IPC persistence','closure file read','raw original byte verification'],'actualBodies':['WorkbenchRuntime.close_guardian','raw_retention.retain canonical branch'],'actorStarted':False,'realSDKClosureQualification':False}
 (A/'close-order-result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
