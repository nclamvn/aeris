"""Complete adapter mock at the OS boundary, not Android qualification.

Genuine adapter, source readers, command readers, install runner and TAR replay
execute. Real source rehearsal precedes fixture injection; its run_owned call is
then cached because source attestation correctly rejects patched profile/resource
functions. Candidate/resource/profile admission is a declared fixture; no process,
AVD, Android install or executable is launched. All fixture bytes are removed.
"""
from pathlib import Path
import base64,contextlib,hashlib,io,json,os,shlex,sys,tarfile,tempfile,unittest
from types import SimpleNamespace
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
STAGE=HERE/'runtime/source'
if not STAGE.exists():STAGE=HERE.parent/'g3merge/runtime/source'
sys.path[:0]=[str(STAGE),str(ROOT)];sys.dont_write_bytecode=True
from planning.betasimrc02.g3meta101.bootstrap import guarded_transport as adapter
from planning.betasimrc02.g3meta101 import reader_contract
from planning.betaandroid01.fresh import runner as protocol,replay
from aeris_runtime import candidate,once_reader
from planning.betarc01.diagnostics import package_device01
PKG=protocol.PACKAGE;BASE='/data/app/~~abcdef/'+PKG+'-hijklmn'
BOOT='5a4f9893-e61c-4b4b-b489-f7c803e89743';NONCE='1'*32;UID=10141
DIRECTORIES,INDEX,LOCK,MAGIC,ZERO=replay.DIRECTORIES,replay.INDEX,replay.LOCK,replay.MAGIC,replay.ZERO
DELAY_NS=328_329_541

def sha(raw):return hashlib.sha256(raw).hexdigest()

def canonical(value):return (json.dumps(value,sort_keys=True,separators=(',',':'))+'\n').encode()

def mock_tar(index, extra=None):
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w", format=tarfile.USTAR_FORMAT) as archive:
        for name in sorted(DIRECTORIES):
            member = tarfile.TarInfo(name)
            member.type = tarfile.DIRTYPE
            member.mode = 0o771 if name == "files" else 0o700
            member.uid = member.gid = UID
            archive.addfile(member)
        for name, data in [(INDEX, index), (LOCK, b"")] + ([(extra, b"unexpected")] if extra else []):
            member = tarfile.TarInfo(name)
            member.uid = member.gid = UID
            member.mode = 0o600
            member.size = len(data)
            archive.addfile(member, io.BytesIO(data))
    return out.getvalue()

class FakeOSDevice:
    """Only the guest OS is simulated; originals use actual bounded files."""
    current=None
    fault=None
    fixture_spec=None
    def __init__(self,adb,serial,root,*,budget,observer_tag):
        FakeOSDevice.current=self
        self.adb,self.serial,self.root=adb,serial,Path(root)
        self.root.mkdir(parents=True,exist_ok=True)
        (self.root/'receipts').mkdir()
        self.budget=budget;self.observer_tag=observer_tag
        self.spec=type(self).fixture_spec;self.fault=type(self).fault
        self.clock=100_000_000;self.installs=self.broadcasts=self.tars=self.activities=0
        self.sequence=0;self.events=[];self.closed=False;self.content_reader_preparation=None
    def now(self):return self.clock
    def wait_owned_ready(self,*,deadline_ns):assert self.now()<deadline_ns
    def prepare_content_reader(self,*,deadline_ns):
        assert self.now()<deadline_ns
        self.content_reader_preparation=self.record('diagnostic',{
            'actualUID0':True,'serial':self.serial,'kernelBootUUID':BOOT})
    def append(self,name,raw):
        path=self.root/name;offset=path.stat().st_size if path.exists()else 0
        with path.open('ab')as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
        return {'format':'aeris-original-byte-ref','version':3,'path':name,'offset':offset,'bytes':len(raw),'sha256':sha(raw)}
    def record(self,kind,value):return self.append('receipts/'+kind+'.jsonl',canonical(value))
    def command(self,args,*,deadline_ns,maximum_bytes):
        args=tuple(args);self.events.append(args)
        assert self.fresh_command==(args,maximum_bytes)
        raw=self.output(args);assert len(raw)<=maximum_bytes
        started=self.now();self.clock+=1_000_000
        if self.fault=='post_tar_delay'and self.tars and args==protocol.BOOT:self.clock+=DELAY_NS
        if self.fault=='activity_guard_delay'and args==adapter.ACTIVITY_ARGS:self.clock+=DELAY_NS
        if self.now()>deadline_ns:raise TimeoutError('MOCK_OS_ABSOLUTE_DISPATCH_DEADLINE')
        packed=('shell',shlex.join(args[1:]))if args[0]=='shell'else args
        argv=[self.adb,'-s',self.serial,*packed]
        self.sequence+=1
        row={'version':3,'captureComplete':True,'failure':None,'exit':0,
             'argvRef':self.append('command-stream.raw',canonical(argv)),
             'stderrRef':self.append('command-stream.raw',b''),
             'stdoutRef':self.append('command-stream.raw',raw),
             'startedHostNs':started,'endedHostNs':self.now()}
        self.last_command_ref=self.record('command',row)
        return raw
    def close_observer(self):self.closed=True
    def output(self, args):
        runner = protocol

        if args == adapter.ACTIVITY_ARGS:
            self.activities += 1
            return ("Status: ok\nActivity: " + adapter.ACTIVITY + "\n").encode()
        if args[0] == "install":
            self.installs += 1
            assert args == ("install", "--streaming", "-R", "--user", "0", str(self.spec.apk))
            return b"Performing Streamed Install\nSuccess\n"
        if args[0] == "exec-out":
            self.tars += 1
            if self.fault == "extra_tar_member":
                return mock_tar(self.index, "files/old.aj02")
            if self.fault == "nonzero_tar_padding":
                raw = bytearray(self.tar)
                raw[raw.index(self.index) + len(self.index)] = 1
                return bytes(raw)
            if self.fault == "changed_second_tar" and self.tars == 2:
                return self.tar + bytes(512)
            return self.tar
        if args[:3] == ("shell", "am", "broadcast"):
            self.broadcasts += 1
            auth = args[args.index("authorizationSHA256") + 1]
            nonce = args[args.index("requestNonce") + 1]
            prefix = b"\t".join((b"1", ZERO, b"FRESH_INIT", base64.b64encode(auth.encode())))
            self.head = sha(prefix)
            self.index = MAGIC + prefix + b"\t" + self.head.encode() + b"\n"
            self.tar = mock_tar(self.index)
            echo = "2" * 32 if self.fault == "wrong_nonce" else nonce
            head = "b" * 64 if self.fault == "wrong_head" else self.head
            assert "--include-stopped-packages" in args
            return (f'Broadcasting: Intent {{ act={runner.ACTION} flg=0x400020 cmp={runner.COMPONENT} (has extras) }}\n'
                    f'Broadcast completed: result=-1, data="FRESH_INIT_OK {echo} {head}"\n').encode()
        if args[:3] == ("shell", "am", "force-stop"):
            return b""
        if args[-1] == "/proc/sys/kernel/random/boot_id":
            boot = "1" * 36 if self.fault == "late_boot" and self.tars else BOOT
            return (boot + "\n").encode()
        if args[:2] == ("shell", "getprop"):
            if args[-1] == "sys.boot_completed":
                return b"1\n"
            return b"wrong-avd\n" if self.fault == "wrong_avd" else b"aeris-beta-m1\n"
        if args in (("shell", "id", "-u"), ("shell", "am", "get-current-user")):
            return b"0\n"
        if args[:4] == ("shell", "run-as", PKG, "id"):
            return f"{UID if self.fault != 'wrong_uid' else UID + 1}\n".encode()
        if args[:3] == ("shell", "sh", "-c"):
            script = args[-1]
            if script == runner.PRIVATE_ABSENT:
                return b"ABSENT\n"
            if script == runner.PRIVATE_STAT:
                return f"directory {UID} {UID} 11\n".encode()
            if script == runner.FILES_EMPTY:
                return b"CONTENTS\nABSENT\n" if self.fault == "sentinel_file" else b"CONTENTS\n"
            if script == runner.COLD:
                return b"ABSENT\n"
        if "list" in args and "packages" in args:
            return f"package:{PKG}\n".encode() if self.fault == "package_present" or self.installs else b""
        if args[:3] == ("shell", "pm", "path"):
            return f"package:{BASE}/base.apk\n".encode()
        if args[:3] == ("shell", "dumpsys", "package"):
            return (f"Packages:\n  Package [{PKG}] (111):\n    userId={UID}\n"
                    f"    codePath={BASE}\n    pkg=Package{{111}}\n    versionCode=13017 minSdk=26 targetSdk=33\n"
                    "    User 0: installed=true hidden=false suspended=false stopped=true\n").encode()
        if args[:2] == ("shell", "sha256sum"):
            digest = "b" * 64 if self.fault == "wrong_installed_apk" else self.spec.apk_sha
            return f"{digest}  {BASE}/base.apk\n".encode()
        raise AssertionError(args)

class FixtureBudget:
    mock=False
    def write(self,category,path,raw):
        assert category=='external_task';path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('xb')as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())

class CompleteAdapterCold(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='codex-tmp-g3meta101-cold-20261109-',dir=HERE)
        self.addCleanup(self.temp.cleanup);self.temp_root=Path(self.temp.name).absolute()
        apk=self.temp_root/('a'*64)/'native.apk';apk.parent.mkdir();apk.write_bytes(b'mock APK');apk.chmod(0o444)
        spec_path=ROOT/reader_contract.SPEC;raw=spec_path.read_bytes()
        pins={name:sha((ROOT/name).read_bytes())for _,name in reader_contract.MODULES}
        pins.update({reader_contract.SPEC:sha(raw),reader_contract.RECEIVER:sha((ROOT/reader_contract.RECEIVER).read_bytes())})
        native={'APK_SHA256':sha(b'mock APK'),'sourceSHA256':'c'*64,
                'sourcePins':{reader_contract.RECEIVER:pins[reader_contract.RECEIVER]}}
        self.owner=SimpleNamespace(repo=ROOT,root=self.temp_root/'m3201',candidate=apk.parent,digest='a'*64,
            manifest={'native':native,'productSourceSHA256':pins,'productInputClosure':{'pins':pins}},
            budget=FixtureBudget(),guardian=object(),spec_path=spec_path,specSHA256=sha(raw),spec=json.loads(raw),check=lambda:None)
        self.owner.root.mkdir();self.owner.case={'phase':'CREATED','APStarted':False,'companion':None,
            'device':SimpleNamespace(sequence=0,root=self.owner.root/'android-api')}
        FakeOSDevice.fixture_spec=SimpleNamespace(apk=apk,apk_sha=native['APK_SHA256'],adb=self.owner.spec['ADB'],serial='emulator-5582')
        FakeOSDevice.fault=None;FakeOSDevice.current=None
    def invoke(self,*,opened=False,fault=None):
        FakeOSDevice.fault=fault
        source_proof=reader_contract.rehearse(self.owner)
        with patch.object(reader_contract,'rehearse',return_value=source_proof),\
             patch.object(package_device01,'ReadOnlyPackageDevice',FakeOSDevice),\
             patch.object(candidate,'load',return_value=self.owner.manifest),\
             patch.object(adapter,'require_fresh_capacity',return_value={}),\
             patch.object(adapter,'verify_owned_profile',return_value=('d'*64,'e'*64,'f'*64)):
            return adapter.run_owned(self.owner,NONCE,code_uid=UID,open_activity=opened)
    def assert_cold(self,result):
        self.assertEqual(set(result),{'initial','coldGenesisVerified','activityReady','activityStarted','activityPermitCreated','authorityRestorable','flightAcceptance'})
        self.assertIs(result['coldGenesisVerified'],True)
        for key in set(result)-{'initial','coldGenesisVerified'}:self.assertIs(result[key],False)
        device=FakeOSDevice.current;self.assertTrue(device.closed)
        self.assertEqual((device.installs,device.broadcasts,device.tars,device.activities),(1,1,1,0))
        self.assertFalse((self.owner.root/'reports/fresh-install-pre-activity.json').exists())
        report=json.loads((self.owner.root/'reports'/result['initial']['name']).read_bytes())
        self.assertEqual(report['format'],'aeris-fresh-install-cold-verification')
        self.assertEqual(report['coldReplay']['status'],'VERIFIED_FRESH_INIT_INDEX')
        self.assertFalse(report['activityStarted']);self.assertFalse(report['authorityRestorable'])
        self.assertEqual(len(report['originals']),32)
        tarrow=next(r for r in report['originals']if r['name']=='initial-private-tar')
        from aeris_runtime.status15_reader import command
        row,argv,remote,raw=command(device.root,tarrow['ref'])
        self.assertEqual(tuple(remote),protocol.TAR)
        self.assertEqual(sha(raw),report['coldReplay']['privateTARSHA256'])
        self.assertEqual(protocol._replay_tar(raw,UID,report['authorizationSHA256'],report['registryHead']),report['coldReplay'])
        return device
    def test_complete_cold_adapter_genuine_runner_and_raw_readers(self):self.assert_cold(self.invoke())
    def test_328ms_post_tar_delay_is_cold_only_no_permit(self):
        device=self.assert_cold(self.invoke(fault='post_tar_delay'))
        self.assertGreater(device.clock,DELAY_NS)
    def test_activity_path_still_refuses_post_tar_328ms(self):
        with self.assertRaisesRegex(ValueError,'PRE_ACTIVITY_FRESHNESS_250MS'):self.invoke(opened=True,fault='post_tar_delay')
        device=FakeOSDevice.current;self.assertTrue(device.closed);self.assertEqual(device.tars,2);self.assertEqual(device.activities,0)
    def test_activity_path_exact_one_use_permit_success(self):
        result=self.invoke(opened=True);device=FakeOSDevice.current
        self.assertEqual(set(result),{'initial','activityCommandRef'})
        self.assertEqual((device.tars,device.activities),(2,1));self.assertTrue(device.closed)
    def test_activity_dispatch_never_extends_absolute_250ms(self):
        with self.assertRaisesRegex(TimeoutError,'ABSOLUTE_DISPATCH_DEADLINE'):self.invoke(opened=True,fault='activity_guard_delay')
        self.assertTrue(FakeOSDevice.current.closed)
    def test_wrong_boot_fails_cold_without_terminal(self):
        with self.assertRaisesRegex(ValueError,'EXACT_EXPECTED_KERNEL_BOOT'):self.invoke(fault='late_boot')
        self.assertTrue(FakeOSDevice.current.closed)
        self.assertFalse((self.owner.root/'reports/fresh-install-cold-verification.json').exists())
    def test_corrupt_tar_fails_cold_without_terminal(self):
        with self.assertRaises(ValueError):self.invoke(fault='extra_tar_member')
        self.assertTrue(FakeOSDevice.current.closed)
        self.assertFalse((self.owner.root/'reports/fresh-install-cold-verification.json').exists())
    def test_wrong_receiver_refused_before_os_device(self):
        self.owner.manifest['native']['sourcePins'][reader_contract.RECEIVER]='f'*64
        with self.assertRaisesRegex(ValueError,'FRESH_RECEIVER'):self.invoke()
        self.assertIsNone(FakeOSDevice.current)
    def test_unheld_loaded_source_refused_before_os_device(self):
        name=reader_contract.MODULES[2][1];self.owner.manifest['productSourceSHA256'][name]='f'*64
        with self.assertRaisesRegex(ValueError,'BOOTSTRAP_MODULE_SOURCE_DRIFT'):self.invoke()
        self.assertIsNone(FakeOSDevice.current)

if __name__=='__main__':unittest.main()
