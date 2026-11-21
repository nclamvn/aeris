"""Independent actual-method QA with explicit fake Budget/OS boundaries.

These tests grant no runtime authority. Only fresh fixture lock/pipe FDs exist.
"""
from pathlib import Path
import os,sys,time,unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_propagation as T

class IndependentPropagation(unittest.TestCase):
    setUp=T.PropagationTests.setUp
    tearDown=T.PropagationTests.tearDown
    load=T.PropagationTests.load
    budget=T.PropagationTests.budget
    spawn=T.PropagationTests.spawn
    resource=T.PropagationTests.resource

    def bind_with_eof_guard(self,b):
        actual=b.bind_lease_child
        def bind(lease,pid):
            b.fence.check_ingress()  # Explicit model of the pending Budget guard.
            return actual(lease,pid)
        b.bind_lease_child=bind

    def test_postspawn_eof_diagnostic_never_masks_primary_with_missing_capture(self):
        m=self.load('diagnostic_job');b=self.budget();self.bind_with_eof_guard(b)
        def spawned(argv,**kw):
            p=self.spawn(argv,**kw);self.supervisor.close_signal();return p
        job=m.DiagnosticJob(b,self.root/'diagnostics/guardian-process',spawn=spawned)
        with self.assertRaises(T.F.FenceError)as primary:
            job.start(['EXPLICIT_FAKE_GUARDIAN_NOT_EXECUTED'])
        self.assertIsNotNone(job.process);self.assertIsNotNone(job.lease)
        self.assertNotIn(('release',job.lease),b.events)
        # A typed incomplete disposition is honest; a secondary AttributeError
        # loses the source failure and leaves no usable owned-close result.
        try:
            result=job.wait(time.monotonic_ns()+1_000_000_000)
        except AttributeError as error:
            self.fail('POSTSPAWN_PRIMARY_MASKED_BY_CAPTURE_NONE:'+str(error))
        except BaseException as error:
            self.assertIsNotNone(job.process)
            self.assertNotIsInstance(error,AttributeError)
        else:
            self.assertTrue(result['failureDrain']);self.assertFalse(result['leaseReleased'])
            self.assertFalse(result['normalCloseQualified'])
            self.assertFalse(result['capture']['captureComplete'])
            self.assertTrue(result['capture']['IOOutcomeUnknown'])
            self.assertFalse(result['capture']['originalPipeBytesKnown'])
            for pipe in('stdout','stderr'):
                self.assertIsNone(result['capture'][pipe]['bytesRetained'])
                self.assertIsNone(result['capture'][pipe]['sha256'])
                self.assertFalse(result['capture'][pipe]['EOFProven'])
            self.assertFalse(result['ownedProcessDisposition']['allDescendantsGone'])
            self.assertTrue(result['ownedProcessDisposition']['exitObserved'])
            self.assertIs(job.start_failure,primary.exception)

    def failed_postspawn(self):
        m=self.load('diagnostic_job');b=self.budget();self.bind_with_eof_guard(b)
        def spawned(argv,**kw):
            p=self.spawn(argv,**kw);self.supervisor.close_signal();return p
        job=m.DiagnosticJob(b,self.root/'diagnostics/guardian-process',spawn=spawned)
        with self.assertRaises(T.F.FenceError)as original:
            job.start(['EXPLICIT_FAKE_GUARDIAN_NOT_EXECUTED'])
        return job,b,original.exception

    def test_postspawn_wait_failure_keeps_original_identity_and_pending_lease(self):
        job,b,original=self.failed_postspawn();calls=[]
        def wait(**kw):calls.append(kw);raise TimeoutError('UNSEEN_WAIT_FAILURE')
        job.process.wait=wait
        for attempt in range(2):
            with self.subTest(attempt=attempt),self.assertRaises(T.F.FenceError)as error:
                job.wait(time.monotonic_ns()+1_000_000_000)
            self.assertIs(error.exception,original)
        self.assertEqual(len(calls),1);self.assertIs(job.wait_failure,original)
        self.assertIsNotNone(job.process);self.assertIsNotNone(job.lease)
        self.assertIsNone(job.result);self.assertNotIn(('release',job.lease),b.events)
        self.assertIn('UNSEEN_WAIT_FAILURE',str(original.__notes__))

    def test_postspawn_receipt_failure_is_sticky_and_preserves_original(self):
        job,b,original=self.failed_postspawn();calls=[]
        def append(*args,**kw):calls.append((args,kw));raise OSError('UNSEEN_DURABLE_RECEIPT_REFUSAL')
        b.append_json=append
        for attempt in range(2):
            with self.subTest(attempt=attempt),self.assertRaises(T.F.FenceError)as error:
                job.wait(time.monotonic_ns()+1_000_000_000)
            self.assertIs(error.exception,original)
        self.assertEqual(len(calls),1);self.assertIs(job.wait_failure,original)
        self.assertIsNone(job.result);self.assertIsNotNone(job.lease)
        self.assertNotIn(('release',job.lease),b.events)
        self.assertIn('UNSEEN_DURABLE_RECEIPT_REFUSAL',str(original.__notes__))

    def test_postspawn_eof_resources_retains_child_and_closes_scene_fd(self):
        obj,b=self.resource(scene=True);self.bind_with_eof_guard(b)
        scene=obj.scene_pipe['writeFD']
        def spawned(argv,**kw):
            p=self.spawn(argv,**kw);self.supervisor.close_signal();return p
        obj.spawn=spawned
        with self.assertRaises(T.F.FenceError):
            obj.start('backend',['RAW_FAKE_NOT_EXECUTED'],deadline_ns=time.monotonic_ns()+1_000_000_000)
        self.assertIn('backend',obj.children);self.assertIn('backend',obj.output_leases)
        self.assertNotIn('backend',obj.outputs)
        self.assertIsNone(obj.scene_pipe['writeFD'])
        self.extra_fds.remove(scene)
        with self.assertRaises(OSError):os.fstat(scene)
        self.assertIsNone(obj.closure);self.assertIsNone(obj._completed_closure)
        self.assertNotIn(('release',obj.output_leases['backend']),b.events)

    def test_prespawn_eof_scene_remains_owned_until_explicit_failed_scene_close(self):
        obj,b=self.resource(scene=True);scene=obj.scene_pipe['writeFD']
        closed=[];obj.scene_pipe['reader'].close=lambda:closed.append(True)or{'closed':True,'authority':False}
        b.on_reserve=self.supervisor.close_signal
        with self.assertRaises(T.F.FenceError):
            obj.start('backend',['RAW_FAKE_NOT_EXECUTED'],deadline_ns=time.monotonic_ns()+1_000_000_000)
        self.assertEqual(self.calls,[]);self.assertEqual(obj.children,{})
        self.assertEqual(obj.scene_pipe['writeFD'],scene);os.fstat(scene)
        result=obj.close_scene();self.extra_fds.remove(scene)
        self.assertEqual(closed,[True]);self.assertTrue(result['closed']);self.assertFalse(result['authority'])
        self.assertIsNone(obj.scene_pipe['writeFD'])
        with self.assertRaises(OSError):os.fstat(scene)
        self.assertEqual(b.phase,'FAILURE_DRAIN');self.assertIsNone(obj.closure)

if __name__=='__main__':unittest.main()
