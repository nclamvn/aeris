"""Independent META10107 caller tests. No SDK/emulator/native/flight actors.

Real Budget/Escrow/Writer/OnceStore/Monitor/caller/trace methods execute.
OS process/pipe/thread facts and prior SDK/native/health qualification lookups
are declared fixtures. They grant no Android or beta acceptance.
"""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import hashlib,json,os,subprocess,sys,time,unittest
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
sys.path[:0]=[str(HERE.parent/'runtime/source'),str(ROOT)]
sys.dont_write_bytecode=True;os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT)
from planning.betasimrc02.g3meta101 import test_callers as F
from aeris_runtime import android as A,metadata_budget as MB,product_runtime as PR
from aeris_runtime import fresh_contract,sdk_shutdown05,ipc_trace10,host_health,monitor
from aeris_runtime.once_reader import read_ref,read_receipts
from aeris_runtime.diagnostic_job import DiagnosticJob
from aeris_runtime.check_metrics import CheckMetrics
from aeris_runtime.darwin_disk11 import HostDiskObserver,decode as decode_disk

class AuthorizedMetadataDelta(unittest.TestCase):
    def test_budget_and_contract_change_only_authorized_metadata_cap(self):
        base=ROOT/'planning/betasimrc02/g3drain/runtime/source/aeris_runtime';stage=HERE.parent/'runtime/source/aeris_runtime'
        before=(base/'metadata_budget.py').read_bytes();after=(stage/'metadata_budget.py').read_bytes()
        self.assertEqual(before.count(b'CAP=100*MIB'),1)
        self.assertEqual(after,before.replace(b'CAP=100*MIB',b'CAP=101*MIB'))
        before=(base/'pipeline_contract.py').read_bytes();after=(stage/'pipeline_contract.py').read_bytes()
        self.assertEqual(after,before.replace(b'cap!=100*2**20',b'cap!=101*2**20'))
        from aeris_runtime import host_health,monitor,pipeline_contract
        self.assertEqual(MB.CAP,101*2**20);self.assertEqual(host_health.METADATA_CAP,MB.CAP);self.assertEqual(monitor.METADATA_CAP,MB.CAP)
        self.assertEqual(pipeline_contract.metadata_cap_contract()['capBytes'],MB.CAP)
    def test_resource_policy_exact_one_mib_delta_and_plan_namespace_only(self):
        import copy
        base=ROOT/'planning/betasimrc02/g3drain/runtime/source/aeris_runtime/assets';stage=HERE.parent/'runtime/source/aeris_runtime/assets'
        old=json.loads((base/'resource-policy.json').read_bytes());new=json.loads((stage/'resource-policy.json').read_bytes());expected=copy.deepcopy(old);mib=2**20
        for row in expected['cases'].values():
            row['budget']['categories']['globalMetadata']+=mib
            row['budget']['taskHardPeakBytes']+=mib;row['budget']['requiredFreeBytes']+=mib
        expected['campaign']['globalMetadataCapBytes']+=mib;expected['campaign']['taskHardPeakBytes']+=mib
        auth='evidence/betasim-g3-life/meta10107/metadata101-authorization01.json';auth_sha=hashlib.sha256((ROOT/auth).read_bytes()).hexdigest()
        self.assertEqual(auth_sha,'e6bd43e9559cb223636e83c03cb2ac149e52be175c05d9a37ccb6b2bc4a9ee8b')
        expected['metadata101Amendment']={'allOtherGuardsUnchanged':True,'allRetainedPoolsAndEvidenceCounted':True,'authorizationPath':auth,'authorizationSHA256':auth_sha,'metadataCapBytes':101*mib,'newDiagnosticQuotaBytes':0,'oldMetadataCapBytes':100*mib}
        self.assertEqual(new,expected)
        old=json.loads((base/'integrated-release.json').read_bytes());new=json.loads((stage/'integrated-release.json').read_bytes());expected=copy.deepcopy(old)
        expected['metadataCapBytes']=101*mib;expected['metadataRoot']='evidence/betarc01/release-g3-meta101';expected['profileHome']='.local/betaintegrated01/betasim-g3-meta101';expected['profileSpec']='planning/betasimrc02/g3meta101/fresh-emulator-spec.json'
        for row in expected['steps']:
            row['run']=row['run'].replace('beta-rc01-drain-','beta-rc01-meta101-')
            row['slot']=row['slot'].replace('m31','m32').replace('r7','r8')
        self.assertEqual(new,expected)

class PipePeer:
    def __init__(self,replies):self.replies=list(replies);self.commands=[];self.children=[]
    def __call__(self,argv,**kwargs):
        self.commands.append(argv);out,err,code=self.replies.pop(0);streams=[]
        for raw in (out,err):
            assert len(raw)<=4096
            r,w=os.pipe();os.write(w,raw);os.close(w);streams.append(os.fdopen(r,'rb',buffering=0))
        p=SimpleNamespace(pid=2**22+len(self.commands),stdout=streams[0],stderr=streams[1],returncode=code,poll=lambda:code,wait=lambda **kw:code,terminate=lambda:None,kill=lambda:None)
        self.children.append(p);return p

class RealReadiness(unittest.TestCase):
    def test_real_command_uncertain_root_one_dispatch_and_live_ledger(self):
        f,b,o=F.caller_fixture(self);d=o.case['device'];boot=b'5a4f9893-e61c-4b4b-b489-f7c803e89743\n'
        d.adb=json.loads((HERE.parent/'fresh-emulator-spec.json').read_bytes())['ADB']
        peer=PipePeer([(b'',b'',0),(b'BOOT:1\nPM:package:/system/framework/framework-res.apk\nANDROID_READY\n',b'',0),(boot,b'',0),(b'2000\n',b'',0),(b'',b'adb: unable to connect for root: closed\n',1),(b'',b'',0),(b'0\n',b'',0),(boot,b'',0)])
        # Genuine command/_command, actual anonymouspipe capture and receipts.
        with patch.object(A.subprocess,'Popen',peer):
            d.wait_owned_ready(deadline_ns=time.monotonic_ns()+60*10**9)
            result=d.prepare_content_reader(deadline_ns=time.monotonic_ns()+30*10**9)
        proof=json.loads(read_ref(d.root,result));rows=read_receipts(d.root,'command')
        self.assertEqual(len(rows),8);self.assertEqual(sum(argv[-1]=='root'for argv in peer.commands),1)
        self.assertTrue(proof['actualUID0']);self.assertTrue(proof['originalRootCommandFailed'])
        self.assertFalse(proof['originalRootCommandAcceptedAsSuccess']);self.assertFalse(proof['rootResent'])
        self.assertEqual(rows[4]['exit'],1);self.assertEqual(read_ref(d.root,rows[4]['stderrRef']),b'adb: unable to connect for root: closed\n')
        for row in rows:
            for key in ('argvRef','stdoutRef','stderrRef'):read_ref(d.root,row[key])
        self.assertEqual(b.metadata_phase(),'LIVE');self.assertIsNone(b.snapshot()['failed'])
        self.assertEqual(b.snapshot()['closureRemaining'],MB.CLOSURE)
        self.assertTrue(all(p.stdout.closed and p.stderr.closed for p in peer.children))

class ReserveSafety(unittest.TestCase):
    def test_failure_payload_cannot_debit_normal_and_failed_reserve_never_refunds(self):
        f,b,o=F.caller_fixture(self)
        with patch.object(fresh_contract,'verify_fresh_cold_close',return_value={'fixturePriorRaw':True}):o.close_maintenance()
        before=b.snapshot();self.assertEqual(before['closingOwners'],MB.CLOSING_OWNERS)
        with self.assertRaisesRegex(ValueError,'FAILURE|NORMAL'):
            b.write('closure',o.root/'reports/owner-terminal.json',b'{"status":"FAILED_FIXTURE","primaryFailure":"original"}',closing=True)
        after=b.snapshot();self.assertEqual(after['phase'],'FAILURE_DRAIN');self.assertIsNone(after['normalDrain'])
        self.assertEqual(before['normalReserve'],after['normalReserve']);self.assertEqual(before['closureRemaining'],after['closureRemaining'])
        b.write('closure',o.root/'reports/owner-error.txt',b'original failure',closing=True)
        last=b.snapshot();self.assertLess(last['closureRemaining'],after['closureRemaining']);self.assertEqual(last['normalReserve'],after['normalReserve'])
        with self.assertRaises(ValueError):b.begin_normal_drain(o)
    def test_normal_source_reserve_is_held_once_not_new_quota(self):
        f,b,o=F.caller_fixture(self);s=b.snapshot()
        self.assertEqual(len(MB.OWNERS),14);self.assertEqual(MB.CAP,101*2**20)
        self.assertEqual(MB.CLOSURE,2**20);self.assertEqual(MB.CLOSING_OWNERS['closure'],224*1024)
        self.assertEqual(s['normalReserve'],MB.normal_reserve_requirements())
        for owner in MB.OWNERS:
            # Guardian has one declared existing external_task lease.
            in_flight=sum(row.get(owner,0)for row in s['inFlight'].values())
            self.assertLessEqual(s['remaining'][owner]+s['normalReserve'].get(owner,0)+s.get('normalCleanupReserve',{}).get(owner,0)+in_flight,MB.OWNERS[owner])
        total=s['usedUpperBound']+sum(s['remaining'].values())+sum(s['normalReserve'].values())+sum(s.get('normalCleanupReserve',{}).values())+sum(sum(r.values())for r in s['inFlight'].values())+s['closureRemaining']+MB.LEDGER+s['campaignFutureOtherBytes']
        self.assertLessEqual(total,MB.CAP)

class SDKStopFlow(unittest.TestCase):
    def run_stop(self,fail=False):
        f,b,o=F.caller_fixture(self)
        with patch.object(fresh_contract,'verify_fresh_cold_close',return_value={'fixturePriorRaw':True}):o.close_maintenance()
        # Quota-edge fixture: regular guardian allowance has been consumed;
        # the independently funded source normal-close reserve still exists.
        with b._locked():
            s=b._state();s['usedUpperBound']+=s['remaining']['guardian'];s['remaining']['guardian']=0;b._save(s)
        before=b.snapshot();spec=json.loads((HERE.parent/'fresh-emulator-spec.json').read_bytes())
        child=SimpleNamespace(pid=2**22+7,args=spec['argv'],poll=lambda:None)
        process_start='fixture-original-process-start';listener=(f'p{child.pid}\ncqemu\nf1\nn127.0.0.1:5582\n').encode()
        replies=[(b'emulator-5582\n',b'',0),(process_start.encode()+b'\n',b'',0),(listener,b'',0),(process_start.encode()+b'\n',b'',0),(sdk_shutdown05.ACKS[0],b'',0)]
        if fail:replies[2]=(b'partial',b'fixture-command-error',7)
        peer=PipePeer(replies);receipt={};original_capture=MB.capture_command
        def capture(*args,**kwargs):return original_capture(*args,spawn=peer,**kwargs)
        with patch.dict(os.environ,{'AERIS_CANDIDATE_SHA256':f.h}),patch.object(sdk_shutdown05,'capture_command',capture):
            if fail:
                with self.assertRaisesRegex(RuntimeError,'BOUNDED_COMMAND_EXIT:7'):
                    sdk_shutdown05.request_stop(child,process_start,spec,b,o.root/'guardian',lambda:None,time.monotonic_ns()+25*10**9,receipt,adb_sha=spec['prerequisites']['adb']['sha256'])
            else:sdk_shutdown05.request_stop(child,process_start,spec,b,o.root/'guardian',lambda:None,time.monotonic_ns()+25*10**9,receipt,adb_sha=spec['prerequisites']['adb']['sha256'])
        self.assertTrue(all(p.stdout.closed and p.stderr.closed for p in peer.children))
        self.assertEqual(b.snapshot()['closureRemaining'],before['closureRemaining'])
        self.assertEqual(b.snapshot()['closingOwners'],before['closingOwners'])
        return b,receipt,peer
    def test_genuine_request_stop_uses_held_normal_reserve_when_regular_zero(self):
        b,receipt,peer=self.run_stop();self.assertEqual(b.metadata_phase(),'NORMAL_DRAIN')
        self.assertEqual(len(peer.commands),5);self.assertEqual(receipt['requestAttempts'],1)
        self.assertEqual(receipt['status'],'ONE_ACK_OBSERVED_NOT_SDK_EXIT_ACCEPTANCE')
        self.assertTrue(all(r['captureComplete']and r['exit']==0 for r in receipt['queries']))
    def test_genuine_request_stop_command_failure_revokes_before_acceptance(self):
        b,receipt,peer=self.run_stop(True);self.assertEqual(b.metadata_phase(),'FAILURE_DRAIN')
        self.assertEqual(receipt['requestAttempts'],0);self.assertEqual(len(peer.commands),3)
        self.assertEqual(receipt['status'],'FAILED_NOT_NORMAL_ACCEPTANCE')
        self.assertEqual(b.snapshot()['normalDrain'],None)

class CallerFlow(unittest.TestCase):
    def native_monitor(self,o,b):
        m=o.case['monitor'];root=o.root/'guardian'
        # Bounded prior captured audit supplies OS fixture values only, not a
        # new liveness observation. Its launch source binding is synthetic for
        # this new-source unit test; the prefix parser remains genuine.
        prior=ROOT/'evidence/betarc01/m3001/guardian'
        for name in ('health-audit.bin','power-helper-launch.json'):
            raw=(prior/name).read_bytes()
            if name=='power-helper-launch.json':
                value=json.loads(raw);value['sourceSHA256']=hashlib.sha256((HERE.parent/'runtime/source/aeris_runtime/power_worker.py').read_bytes()).hexdigest();value['fixtureSyntheticSourceBindingNotQualification']=True
                raw=MB.encoded(value)
            b.write('guardian',root/name,raw)
        raw=(root/'health-audit.bin').read_bytes();old=json.loads((prior/'closure.json').read_bytes())['health']['audit']
        value={'audit':{'producedSeq':old['producedSeq'],'committedSeq':old['committedSeq'],'committedBytes':len(raw),'committedSHA256':hashlib.sha256(raw).hexdigest(),'pendingRows':0},'instance':'fixture','pid':1}
        class Guardian:
            def __init__(self):self.root=root
            def __call__(self):return value
        m.guardian=Guardian();m.health=SimpleNamespace(failure=None,close=lambda:{'durablyDrained':True,'fixturePriorHealthLookup':True})
        m.disk=SimpleNamespace(diagnostic=lambda:{'fixturePriorDiskLookup':True});m._start_attempted=True;m._start_attempts=1;m._start_phase='RUNNING'
        return m
    def test_actual_close_native_only_writer_monitor_oncestore_order(self):
        f,b,o=F.caller_fixture(self);c=o.case;c['phase']='NATIVE_UI_READY';c['archiveProofRef17']={};c['nativeCryptoProof']={}
        c['native'].latest={'input':{'closed':True,'configured':False,'pending':False,'failed':False,'workerTerminated':True,'journal':{'durablyDrained':True}}}
        self.native_monitor(o,b);states=[];actual=c['native'].close
        def nativeclose():states.append(b.metadata_phase());return actual()
        c['native'].close=nativeclose
        proc=SimpleNamespace(args=['fixture-native-host'],pid=2**22+3)
        c['companion']=SimpleNamespace(process=proc,started=time.monotonic_ns(),wait=lambda *_:None)
        with patch('aeris_runtime.release_plan_h13.role_for_slot',return_value=('native-gate',{'driver':'native','kind':'native'})),patch.object(PR,'stop_owned',return_value={'fixtureOSStopped':True}):
            result=o.close_native_only()
        self.assertEqual(states,['LIVE']);self.assertEqual(b.metadata_phase(),'NORMAL_DRAIN')
        self.assertTrue(c['writer'].closed);self.assertTrue(c['monitorClosed']);self.assertTrue(c['closed'])
        self.assertTrue(result['monitor']['durablyDrained']);self.assertEqual(b.snapshot()['closureRemaining'],MB.CLOSURE)
        self.assertTrue((o.root/'reports/product-writer-stage15.bin').is_file())
        self.assertEqual(len(read_receipts(c['device'].root,'close')),1)

    def guardian_owner(self):
        f,b,o=F.caller_fixture(self);b.release_lease(o.guardian.lease)
        class Process:
            pid=2**22+5
            def __init__(self,args):
                self.args=args;self.returncode=None;self.signals=[]
                for name in ('stdout','stderr'):
                    r,w=os.pipe();os.close(w);setattr(self,name,os.fdopen(r,'rb',buffering=0))
            def poll(self):return self.returncode
            def send_signal(self,sig):self.signals.append(sig);self.returncode=0
            def wait(self,timeout=None):
                if self.returncode is None:raise subprocess.TimeoutExpired(self.args,timeout)
                return self.returncode
        job=DiagnosticJob(b,o.root/'diagnostics/guardian-process',spawn=lambda args,**kw:Process(args));job.start(['fixture-guardian'])
        self.addCleanup(lambda:job.output.close()if not job.output.released else None)
        job.output.done.wait(2);o.guardian=job;o.check_metrics=CheckMetrics();o.health=lambda:{'fixtureOriginalHealthLookup':True}
        probe=SimpleNamespace(volume_device=lambda:1,volume_inode=lambda:2)
        source=hashlib.sha256((HERE.parent/'runtime/source/aeris_runtime/darwin_disk11.py').read_bytes()).hexdigest()
        disk=HostDiskObserver(f.repo,[],candidate=f.h,source=source,probe=probe);disk.started=1;disk.total=1
        disk.rows.append(dict(begin=1,end=2,free=2**40,swap=0,enumerated=0,probed=0,errors=0,truncated=0,unreadable=0,first=0,resets=0,skipped=0,allDelta=0,otherDelta=0,sequence=1,flags=0,threadCPU=0,processes=[],physical=[]));o.disk_observer=disk
        with patch.object(fresh_contract,'verify_fresh_cold_close',return_value={'fixturePriorRaw':True}):o.close_maintenance()
        return f,b,o,disk
    def test_actual_close_guardian_diagnostic_job_and_final_writers_normal(self):
        f,b,o,disk=self.guardian_owner();before=b.snapshot()
        ring=ipc_trace10.TraceRing('client',{'instance':'fixture','pid':1},'/fixture/health.sock',('x',),candidate=f.h)
        with patch.object(sdk_shutdown05,'normal_close',return_value={'fixtureOriginalSDKRawProofLookup':True}),patch.dict(ipc_trace10._rings,{'fixture':ring},clear=True):
            result=o.close_guardian(failed=False)
        self.assertTrue(result['normalSDKAndGuardianExitZero']);self.assertTrue(o.closed)
        self.assertIsNone(o.guardian_close_failure if hasattr(o,'guardian_close_failure')else None)
        self.assertEqual(b.snapshot()['closureRemaining'],before['closureRemaining']);self.assertEqual(b.snapshot()['closingOwners'],before['closingOwners'])
        self.assertTrue(disk.flushed);raw=(o.root/'reports/host-disk-attribution.bin').read_bytes();decode_disk(raw,candidate=f.h)
        self.assertTrue(ring.flushed);self.assertTrue((o.root/'reports/hosthealth-ipc-client.bin').is_file())
    def test_error_after_sdk_stop_revokes_normal_without_emergency_acceptance(self):
        f,b,o,disk=self.guardian_owner();disk.failure='fixture-capture-incomplete'
        with patch.object(sdk_shutdown05,'normal_close',return_value={'fixtureOriginalSDKRawProofLookup':True}):
            with self.assertRaisesRegex(RuntimeError,'CAPTURE_INCOMPLETE'):o.close_guardian(failed=False)
        self.assertTrue(o.closed);self.assertEqual(b.metadata_phase(),'FAILURE_DRAIN');self.assertIsNone(b.snapshot()['normalDrain'])
        self.assertFalse(o.guardian_close_result.get('normalSDKAndGuardianExitZero',False));self.assertFalse(b.snapshot()['closed'])
        self.assertTrue((o.root/'reports/host-disk-attribution.bin').is_file())

if __name__=='__main__':unittest.main()
