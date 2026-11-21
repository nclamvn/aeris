"""Independent genuine mock-Budget components. No write/admit PASS stubs/actors."""
from pathlib import Path
from unittest.mock import patch
import hashlib,importlib,json,os,sys,threading,time,types,unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_drain_core as D
import test_tail_core as T
M=D.M;A=D.A;S=D.S

class CoreIndependent(unittest.TestCase):
    def test_broker_spawn_refusal_retains_original_unbound_lease_truthfully(self):
        with D.funded()as(b,device):
            broker=D.B.DeviceIOBroker(device);before=b.snapshot()
            original=OSError('UNSEEN_BROKER_OS_SPAWN_REFUSAL')
            with patch.object(D.B.subprocess,'Popen',side_effect=original)as process:
                with self.assertRaises(OSError)as result:broker.start(time.monotonic_ns()+5_000_000_000)
                self.assertIs(result.exception,original);self.assertEqual(process.call_count,1)
            after=b.snapshot();self.assertIsNone(broker.process);self.assertIs(broker.failure,original)
            self.assertIn(broker.lease,after['inFlight'])
            self.assertIsNone(after['leaseActors'][broker.lease]['childPID'])
            self.assertEqual(after['closureRemaining'],before['closureRemaining'])
            self.assertEqual(after['closingOwners'],before['closingOwners'])
            receipt=device.store.receipts('diagnostic')[0]
            self.assertFalse(receipt['ready']);self.assertIsNone(receipt['pid'])
            self.assertTrue(receipt['noAuthority']);self.assertIn('SPAWN_REFUSAL',receipt['failure'])
            self.assertEqual(after['counters']['diagnosticChildren'],before['counters']['diagnosticChildren']+1)

    def test_dto_predispatch_counter_once_thread_and_replay_refusal(self):
        with D.funded()as(b,device):
            initial=b.snapshot();raw=bytes(range(256))*64
            with b.operation({'commands':200000,'command_receipts':16384,'dto':32768})as token,device.store.capture(device,dto=True)as capture:
                self.assertEqual(b.snapshot()['counters']['dtoSnapshots'],initial['counters']['dtoSnapshots']+1)
                errors=[]
                def foreign():
                    try:
                        with device.store.use_capture(capture):device.store.blob(raw)
                    except BaseException as error:errors.append(error)
                thread=threading.Thread(target=foreign);thread.start();thread.join(2)
                self.assertFalse(thread.is_alive());self.assertEqual(len(errors),1)
                self.assertIn('THREAD_LEASE_SCOPE',str(errors[0]))
                device.store.observe_original(raw);before=b.snapshot()
                b.begin_failure_drain(RuntimeError('UNSEEN_DTO_PUBLICATION_FAILURE'))
                ref=device.store.blob(raw)
                self.assertEqual((device.store.root/ref['path']).read_bytes(),raw)
                self.assertEqual(ref['sha256'],hashlib.sha256(raw).hexdigest())
                after=b.snapshot();self.assertEqual(after['closureRemaining'],before['closureRemaining'])
                self.assertEqual(after['counters']['dtoSnapshots'],initial['counters']['dtoSnapshots']+1)
                with self.assertRaisesRegex(ValueError,'EXACT_RESERVED_COUNTER'):device.store.blob(raw)
                with self.assertRaisesRegex(ValueError,'FAILED_LEASE_NO_REFUND'):b.release_lease(token)
                self.assertIn(token,b.snapshot()['inFlight'])
            with self.assertRaisesRegex(ValueError,'THREAD_LEASE_SCOPE'):
                with device.store.use_capture(capture):pass

    def test_capture_nonce_quarantine_and_source_drift_cannot_spend(self):
        with D.funded()as(b,device):
            with b.operation({'commands':200000,'command_receipts':16384})as token,device.store.capture(device)as capture:
                old_nonce=capture.source_nonce;capture.source_nonce='f'*32
                with self.assertRaisesRegex(ValueError,'OBSERVED_SOURCE_BOUND'):device.store.observe_original(b'NOT_OBSERVED')
                capture.source_nonce=old_nonce
                original_lease=capture.lease;capture.lease='c58b80177da3481e'
                with self.assertRaisesRegex(ValueError,'THREAD_LEASE_SCOPE'):device.store.observe_original(b'NO_OLD_Q_REUSE')
                capture.lease=original_lease
                raw=bytes(range(256))*512+b'\xff';device.store.observe_original(raw)
                b.begin_failure_drain(RuntimeError('UNSEEN_SOURCE_DRIFT'))
                with b._locked():
                    state=b._state();state['sourceIdentity']='f'*64;b._save(state)
                before=b.snapshot()
                with self.assertRaisesRegex(ValueError,'SCOPE_OR_LEASE_DRIFT'):device.store.command_bytes(raw)
                self.assertFalse((device.store.root/'command-stream.raw').exists())
                after=b.snapshot()
                self.assertEqual(after['inFlight'],before['inFlight'])
                self.assertEqual(after['closureRemaining'],before['closureRemaining'])
                self.assertEqual(after['remaining'],before['remaining'])
                with self.assertRaisesRegex(ValueError,'NOT_OBSERVED_OR_REPLAYED|NOT_ENROLLED_OR_UNCERTAIN'):device.store.command_bytes(raw)

    def test_actual_status_partial_request_binary_prefix_is_nonaccepting(self):
        with D.funded()as(b,device):
            observed=bytes(range(256))*70+b'\x00\xffEND'
            def exchange(request,end,timing):
                from drain_component_runtime.status15_wire import request_bytes
                channel.sent_prefix=bytearray(request_bytes(request)[:7]);channel.last_prefix=observed
                raise OSError('UNSEEN_PARTIAL_REQUEST_SOCKET_CLOSED')
            channel=types.SimpleNamespace(active=True,closed=False,failure=None,sent_prefix=bytearray(),last_prefix=b'',sequence=9,
                open_ref={'scope':'OWNED_SOCKET_CAPTURE_DATA'},exchange=exchange)
            device.status_socket=channel;device.observer=types.SimpleNamespace(busy=threading.Lock(),expect_native_marker=lambda nonce:{'nonce':nonce})
            bridge=D.N.NativeBridge(device,'f'*64);before=b.snapshot()
            with patch.object(A.subprocess,'Popen',D.PipeProcess):
                with self.assertRaisesRegex(OSError,'PARTIAL_REQUEST_SOCKET_CLOSED'):
                    bridge.request('STATUS',deadline_ns=time.monotonic_ns()+5_000_000_000)
            receipt=device.store.receipts('diagnostic')[0]
            self.assertFalse(receipt['requestWasFullySent']);self.assertFalse(receipt['acceptanceEvidence'])
            self.assertEqual(receipt['requestWireRef']['bytes'],7)
            ref=receipt['prefixRef'];data=(device.store.root/ref['path']).read_bytes()[ref['offset']:ref['offset']+ref['bytes']]
            self.assertEqual(data,observed);self.assertEqual(ref['sha256'],hashlib.sha256(observed).hexdigest())
            after=b.snapshot();self.assertEqual(before['closureRemaining']-after['closureRemaining'],4096)
            self.assertEqual(bridge.requests,0);self.assertEqual(list(bridge.trace),[])
            self.assertEqual(after['counters']['dtoSnapshots'],before['counters']['dtoSnapshots']+1)
            for owner in('commands','command_receipts','requests'):
                self.assertEqual(after['closingOwners'].get(owner),before['closingOwners'].get(owner))
            self.assertTrue(after['inFlight']);self.assertFalse(device.observer.busy.locked())

    def test_real_headroom_refuses_before_dispatch_and_accounts_attempt_counter(self):
        with D.funded()as(b,device):
            with b._locked():
                state=b._state();state['fixturePadding']='x'*(65536-M.FAILURE_ENTRY_BYTES-M.FAILURE_STATE_GROWTH_BYTES-len(M.encoded(state))-40);b._save(state)
            old=b.state_path.read_bytes();counter=b.snapshot()['counters'].copy()
            with patch.object(A.subprocess,'Popen',side_effect=AssertionError('NO_OS_AFTER_REFUSAL'))as process:
                with self.assertRaisesRegex(ValueError,'PRE_DISPATCH_FAILURE_HEADROOM_INCOMPLETE'):
                    device.command(['exec-out','uiautomator','dump','/dev/tty'],deadline_ns=time.monotonic_ns()+5_000_000_000)
                self.assertEqual(process.call_count,0)
            after=b.snapshot();expected={**counter,'preparationCommands':counter['preparationCommands']+1}
            self.assertEqual(after['counters'],expected)
            self.assertEqual(after['remaining'],json.loads(old)['remaining'])
            self.assertEqual(after['inFlight'],json.loads(old)['inFlight'])
            self.assertEqual(after['closureRemaining'],json.loads(old)['closureRemaining'])

    def test_tail_inflight_seal_and_late_finalize_preserve_original(self):
        with D.funded()as(b,device):
            owner=T.owner_for(b);b.prepare_directory('external_task',b.evidence/'reports')
            ring=T.T.TraceRing('client',T.binding(b),b.evidence/'guardian/health.sock',(3,4),candidate=D.CID,budget=b)
            active=ring.begin('c'*32,'UNSEEN_ACTIVE_READ');active.mark('begin');b.begin_failure_drain(RuntimeError('UNSEEN_TAIL_FAILURE'))
            path=b.evidence/'reports/hosthealth-ipc-client.bin';before=b.snapshot()
            with self.assertRaisesRegex(RuntimeError,'INFLIGHT_MUST_JOIN'):ring.flush(b,path)
            self.assertFalse(path.exists());self.assertEqual(b.snapshot()['inFlight'],before['inFlight'])
            active.mark('exchange_end');ring.finish(active,RuntimeError('ORIGINAL_READ_NOW_JOINED'))
            ring.flush(b,path);original=path.read_bytes();after=b.snapshot()
            self.assertEqual(after['closureRemaining'],before['closureRemaining'])
            with self.assertRaisesRegex(RuntimeError,'DRAIN_SEALED'):ring.begin('d'*32,'NO_NEW_CAPTURE')
            with self.assertRaisesRegex(RuntimeError,'NO_SECOND_FLUSH'):ring.flush(b,path)
            self.assertEqual(path.read_bytes(),original)
        with D.funded()as(b,device):
            owner=T.owner_for(b);owner.closed=True;owner.guardian_close_result={'normalSDKAndGuardianExitZero':True}
            # Explicit already-stopped producer DATA, not normal flight proof.
            with b._locked():
                state=b._state();state['phase']='NORMAL_DRAIN';state['normalDrain']={'rootPID':os.getpid(),'slot':b.evidence.name,'release':D.CID,'sourceIdentity':state['sourceIdentity'],'grantedHostNs':time.monotonic_ns(),'enrolled':{},'chargedBytesByOwner':{},'logicalBytesByOwner':{}};b._save(state)
            terminal=b.evidence/'reports/owner-terminal.json';raw=M.encoded({'status':'IMMUTABLE_NORMAL_LOOKING_COMPONENT_DATA','flightAcceptance':False,'normalCompletedClosureClaimed':True})
            b.write('closure',terminal,raw,closing=True);before=b.snapshot();token=before['diagnosticTail']['lease']
            primary=OSError('UNSEEN_LATE_FSYNC_OR_ESCROW_FAILURE')
            with patch.object(T.MC,'finalize',side_effect=primary):
                with self.assertRaises(OSError)as result:owner._finalize_after_tail()
            self.assertIs(result.exception,primary);self.assertEqual(terminal.read_bytes(),raw)
            after=b.snapshot();self.assertEqual(after['phase'],'FAILURE_DRAIN')
            self.assertNotIn(token,after['inFlight']);self.assertTrue(after['diagnosticTail']['released'])
            self.assertEqual(after['remaining']['lifecycle']-before['remaining']['lifecycle'],M.DIAGNOSTIC_TAIL_BYTES)
            self.assertEqual(before['closureRemaining']-after['closureRemaining'],4096)
            with self.assertRaises(ValueError):b.release_diagnostic_tail(owner)

if __name__=='__main__':unittest.main()
