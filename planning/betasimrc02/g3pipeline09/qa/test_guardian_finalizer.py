"""Genuine Guardian finalizer with real funded health/audit and OS-only actors.
These fixtures do not start an SDK or acquisition helper and cannot qualify a
normal close. The asynchronous fault wraps the genuine managed-close method.
"""
from types import SimpleNamespace
from unittest.mock import patch
import json,threading,unittest
from . import test_failure_drain as D
from aeris_runtime import emulator as E,host_health as H,sdk_shutdown05,guest_sync_h4,cleanup as C

class GuardianFinalizer(D.FailureDrain):
 # Avoid inheriting the component test methods in this separate suite.
 test_pending_audit_exceeds_emergency_subcap_without_borrow_or_refund=None
 test_maximum_queue_and_three_rejected_producers_keep_every_frame=None
 test_forged_identity_wrong_thread_and_failed_refund_cannot_grant_writes=None
 test_targeted_payload_fsync_failure_preserves_prefix_and_is_incomplete=None
 test_real_hosthealth_failure_drain_max_queue_remains_failure_only=None
 def finalize(self,b,h,primary,*,child=None):
  return E.finalize_guardian({'ADB':'/fixture/no-real-adb'},h.root,b,primary=primary,child=child,output=None,health=h,server=None,guard=None,timing=E.PhaseTiming(),startup_budget_capture=lambda:{'status':'FIXTURE_NOT_PHYSICAL_STARTUP'},sdk_process_start='fixture-process-start')
 def test_actual_guardian_failure_finalizer_drains_prefix_skips_normal_census(self):
  b,q,release,before,raw,primary=self.prepare(overflow=True,health=True);h=q.qa_health;release.set()
  with patch.object(h,'final_managed_census',side_effect=AssertionError('normal census forbidden'))as census,patch.object(h,'close',side_effect=AssertionError('normal health close forbidden'))as normal,patch.object(sdk_shutdown05,'request_stop',side_effect=AssertionError('normal SDK request forbidden'))as sdk:
   result=self.finalize(b,h,primary)
   census.assert_not_called();normal.assert_not_called();sdk.assert_not_called()
  self.assertIs(result['primary'],primary);self.assertEqual(result['exitCode'],1);self.assertEqual(q.path.read_bytes(),raw)
  self.assertEqual(result['receipts']['managedAfter']['status'],'NOT_RUN_FAILURE_NO_NORMAL_CENSUS');self.assertEqual(result['receipts']['health']['committedAuditBytes'],len(raw))
  closure=json.loads((h.root/'closure.json').read_bytes());self.assertFalse(closure['durablyDrained']);self.assertFalse(closure['flightAcceptance']);self.assertTrue(closure['exceptionalPhysicalDisposal'])
  self.assertFalse(any('DRAIN_FAILURE_NO_NORMAL_IO'in n for n in closure['cleanupNotes']));self.assertTrue((h.root/'phase-timing.json').is_file());self.assertIn(q.lease,b.snapshot()['inFlight'])
 def test_async_failure_after_genuine_managed_close_preserves_original_object(self):
  b=self.funded_component();h=H.HostHealth(b.evidence/'guardian',b,'guardian');h.audit.start();self.addCleanup(lambda:(h.audit.done.set(),h.audit.thread.join(8)))
  ready=threading.Event()
  def wait(event):ready.set();event.wait(3)
  h.threads=[threading.Thread(target=wait,args=(h.stop_event,),name='fixture-power'),threading.Thread(target=wait,args=(h.stop_event,),name='fixture-disk'),threading.Thread(target=wait,args=(h.inventory_stop,),name='fixture-inventory')]
  for t in h.threads:t.start()
  self.addCleanup(lambda:(h.stop_event.set(),h.inventory_stop.set(),[t.join(3)for t in h.threads]));self.assertTrue(ready.wait(1))
  original=RuntimeError('original-async-observation-failure');real=h.begin_managed_close
  def inject_after_real_close():
   result=real();h.latch(original);self.assertTrue(h.stop_event.is_set()and h.inventory_stop.is_set());return result
  # OS child has already exited; this still must not issue a normal stop after
  # acquisition changes the phase during genuine managed-close preparation.
  child=SimpleNamespace(pid=2**22+94,args=['fixture-owned-sdk'],returncode=0,poll=lambda:0,wait=lambda **kw:0)
  with patch.object(h,'begin_managed_close',side_effect=inject_after_real_close),patch.object(h,'final_managed_census',side_effect=AssertionError('normal census forbidden'))as census,patch.object(h,'close',side_effect=AssertionError('normal health close forbidden'))as normal,patch.object(sdk_shutdown05,'request_stop',side_effect=AssertionError('normal SDK request forbidden'))as sdk:
   result=self.finalize(b,h,None,child=child)
   census.assert_not_called();normal.assert_not_called();sdk.assert_not_called()
  self.assertIs(result['primary'],original);self.assertEqual(result['failure'],'RuntimeError:'+str(original));self.assertEqual(result['exitCode'],1)
  self.assertTrue(all(not t.is_alive()for t in h.threads));self.assertEqual(b.metadata_phase(),'FAILURE_DRAIN');self.assertFalse(b.snapshot()['closed']);self.assertIn(h.audit.lease,b.snapshot()['inFlight'])
 def test_async_fence_after_ops_built_before_guest_sync_keeps_original(self):
  b=self.funded_component();h=H.HostHealth(b.evidence/'guardian',b,'guardian');h.audit.start();self.addCleanup(lambda:(h.audit.done.set(),h.audit.thread.join(8)))
  original=RuntimeError('original-before-guest-sync-callback');real=C.cleanup;injected=[]
  child=SimpleNamespace(pid=2**22+95,args=['fixture-owned-sdk'],returncode=None);child.poll=lambda:child.returncode;child.wait=lambda **kw:child.returncode
  def schedule(primary,operations):
   if not injected and any(label=='guarded-guest-sync-before-sdk-stop'for label,_ in operations):injected.append(True);h.latch(original)
   return real(primary,operations)
  def kill(pid,sig):self.assertEqual(pid,child.pid);child.returncode=-int(sig)
  with patch.object(C,'cleanup',side_effect=schedule),patch.object(E.os,'killpg',side_effect=kill),patch.object(guest_sync_h4,'capture_command',side_effect=AssertionError('new guest RPC forbidden'))as rpc,patch.object(sdk_shutdown05,'request_stop',side_effect=AssertionError('new SDK request forbidden'))as sdk:
   result=self.finalize(b,h,None,child=child);rpc.assert_not_called();sdk.assert_not_called()
  self.assertTrue(injected);self.assertIs(result['primary'],original);self.assertEqual(result['exitCode'],1);self.assertEqual(b.metadata_phase(),'FAILURE_DRAIN')

if __name__=='__main__':unittest.main()
