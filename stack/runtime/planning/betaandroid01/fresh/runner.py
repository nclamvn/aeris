"""Owned Android fresh-install sequence. Transport owns ADB, budgets and durable evidence."""
import base64
from dataclasses import dataclass
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import secrets
import shlex
import stat
import tarfile
import threading
from typing import Protocol


PACKAGE = 'vn.rtr.aeris.betasim09'
PRIVATE = '/data/user/0/'+PACKAGE
ACTION = 'vn.rtr.aeris.mission.FRESH_REGISTRY17'
COMPONENT = PACKAGE+'/vn.rtr.aeris.mission.FreshRegistryReceiver17'
ACTIVITY = PACKAGE+'/vn.rtr.aeris.mission.ProductActivity'
SERIAL = 'emulator-5582'
FRESHNESS_NS = 250_000_000
MAX_APK_BYTES = 20*2**20
MAX_TAR_BYTES = 32768
PRIVATE_ABSENT = (
    f'if [ -e {PRIVATE} ] || [ -L {PRIVATE} ]; then echo PRESENT; else echo ABSENT; fi'
)
PRIVATE_STAT = (
    f'if [ -d {PRIVATE} ] && [ ! -L {PRIVATE} ]; then stat -c "%F %u %g %i" {PRIVATE}; '
    'else echo PRIVATE_ABSENT; fi'
)
FILES_EMPTY = (
    f'if [ -L {PRIVATE}/files ]; then echo INVALID; '
    f'elif [ ! -e {PRIVATE}/files ]; then echo ABSENT; '
    f'elif [ -d {PRIVATE}/files ]; then echo CONTENTS; ls -A {PRIVATE}/files; '
    'else echo INVALID; fi'
)
COLD = f'if pidof {PACKAGE} >/dev/null; then echo RUNNING; else echo ABSENT; fi'
TAR = ('exec-out','tar','-C',PRIVATE,'-cf','-','files')
BOOT = ('shell','cat','/proc/sys/kernel/random/boot_id')
PROFILE = ('shell','getprop','ro.boot.qemu.avd_name')
LIST_PACKAGE = ('shell','cmd','package','list','packages','-u','--user','0',PACKAGE)
PM_PATH = ('shell','pm','path','--user','0',PACKAGE)
DUMP_PACKAGE = ('shell','dumpsys','package',PACKAGE)
FORCE_STOP = ('shell','am','force-stop','--user','0',PACKAGE)
ACTIVITY_ARGS = ('shell','am','start','-W','-n',ACTIVITY)
SHA = re.compile(r'[a-f0-9]{64}')
NONCE = re.compile(r'[a-f0-9]{32}')
BOOT_UUID = re.compile(r'[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}')
CODE_PATH = re.compile(r'/data/app/~~[A-Za-z0-9_=-]{1,96}/'+re.escape(PACKAGE)+r'-[A-Za-z0-9_=-]{1,96}')
DUMP_HEADER = re.compile(r'^\s+Package \['+re.escape(PACKAGE)+r'\] \([^\n]+\):$', re.M)


def need(condition, reason):
    if not condition:
        raise ValueError('FRESH_INSTALL_'+reason)


def exact_sha(value):
    return type(value) is str and SHA.fullmatch(value) is not None and value != '0'*64


def hash_bytes(raw):
    return hashlib.sha256(raw).hexdigest()


def install_args(apk):
    # Pin streaming mode and user 0. Android otherwise allows replacement.
    return ('install','--streaming','-R','--user','0',str(apk))


def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=True,
                      allow_nan=False).encode('ascii')+b'\n'


def user_uid(value):
    return type(value) is int and 10000 <= value <= 19999


@dataclass(frozen=True)
class Contract:
    """Only construct from the validated owned profile and signed development build."""
    candidate_sha: str
    apk: Path
    apk_sha: str
    certificate_sha: str
    source_sha: str
    profile_sha: str
    profile_proof_sha: str
    profile_name: str
    code_uid: int | None
    expected_boot: str
    attempt_nonce: str
    adb: str
    serial: str = SERIAL
    version_code: int | None = None

    def __post_init__(self):
        need(all(exact_sha(item) for item in (self.candidate_sha,self.apk_sha,self.certificate_sha,
                                             self.source_sha,self.profile_sha,self.profile_proof_sha)), 'SELECTED_SHA_FIELDS')
        need(isinstance(self.apk,Path) and self.apk.is_absolute() and '..' not in self.apk.parts
             and self.apk.name=='native.apk' and self.apk.parent.name==self.candidate_sha,
             'EXACT_CANDIDATE_APK_PATH')
        need(type(self.adb) is str and Path(self.adb).is_absolute()
             and '..' not in Path(self.adb).parts and self.serial==SERIAL, 'EXACT_OWNED_ADB')
        # Guardian pins the logical name. The owner separately proves the new
        # profile's absolute home, source digest and clean preboot allocation.
        need(self.profile_name=='aeris-beta-m1','EXACT_GUARDIAN_PROFILE_NAME')
        need(type(self.expected_boot) is str and BOOT_UUID.fullmatch(self.expected_boot)
             and self.expected_boot!='00000000-0000-0000-0000-000000000000'
             and type(self.attempt_nonce) is str and NONCE.fullmatch(self.attempt_nonce)
             and self.attempt_nonce!='0'*32, 'ACTUAL_BOOT_AND_ATTEMPT_IDENTITY')
        need(self.code_uid is None or user_uid(self.code_uid),'SELECTED_UID')
        need(self.version_code is None or type(self.version_code) is int
             and 0 < self.version_code < 2**63,'SELECTED_VERSION_CODE')


@dataclass(frozen=True)
class Original:
    """Fields decoded from the owner's persisted original command stream."""
    argv: tuple[str,...]
    stdout: bytes
    stderr: bytes
    exit_code: int
    complete: bool
    started_ns: int
    finished_ns: int


class Transport(Protocol):
    """Same owned live context throughout. Proof writes are exclusive and durable."""
    def execute(self,args:tuple[str,...],*,max_bytes:int,timeout_ms:int) -> tuple[bytes,dict]: ...
    def original(self,ref:dict) -> Original: ...
    def write_proof(self,name:str,raw:bytes) -> dict: ...
    def read_proof(self,ref:dict) -> bytes: ...
    def live_check(self) -> None: ...
    def now_ns(self) -> int: ...


@dataclass(frozen=True)
class ActivityPermit:
    valid_until_ns: int
    proof_ref: dict


@dataclass(frozen=True)
class ActivityDispatch:
    args: tuple[str,...]
    dispatch_deadline_ns: int
    proof_ref: dict


@dataclass(frozen=True)
class _Installed:
    base_apk: str
    uid: int
    version: int
    private_inode: int


def _verify_apk(contract):
    path=contract.apk
    need(not any(p.is_symlink() for p in (path,*path.parents)), 'APK_NO_ALIAS')
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,'rb') as stream:
        before=os.fstat(stream.fileno())
        need(stat.S_ISREG(before.st_mode) and not before.st_mode&0o222
             and 0 < before.st_size <= MAX_APK_BYTES, 'APK_IMMUTABLE_SIZE')
        digest=hashlib.sha256()
        count=0
        while chunk:=stream.read(65536):
            count+=len(chunk)
            need(count<=before.st_size,'APK_GREW')
            digest.update(chunk)
        after=os.fstat(stream.fileno())
        name=path.lstat()
        identity=lambda st:(st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns,st.st_mode)
        need(identity(before)==identity(after)==identity(name) and count==before.st_size
             and digest.hexdigest()==contract.apk_sha,'SELECTED_APK_BYTE_IDENTITY')
        return identity(before)


def _expected_head(authorization_sha):
    payload=base64.b64encode(authorization_sha.encode('ascii'))
    return hash_bytes(b'\t'.join((b'1',b'0'*64,b'FRESH_INIT',payload)))


def _broadcast_args(authorization_sha,nonce):
    return ('shell','am','broadcast','--user','0','--include-stopped-packages','-a',ACTION,'-n',COMPONENT,
            '--es','authorizationSHA256',authorization_sha,'--es','requestNonce',nonce)


def _broadcast_ok(raw,nonce,head):
    prefix=(r'Broadcasting: Intent \{ act='+re.escape(ACTION)+r' flg=0x[0-9a-f]+ cmp='+
            re.escape(COMPONENT)+r' \(has extras\) \}\n')
    reply=f'Broadcast completed: result=-1, data="FRESH_INIT_OK {nonce} {head}"\n'
    need(re.fullmatch(prefix+re.escape(reply),raw.decode('ascii')) is not None,
         'EXACT_NONCE_BOUND_ORDERED_RESULT')


def _package_state(raw,base,contract):
    text=raw.decode('utf-8')
    need(len(DUMP_HEADER.findall(text))==1,'EXACT_DUMP_PACKAGE')
    ids=re.findall(r'^    userId=(\d+)$',text,re.M)
    paths=re.findall(r'^    codePath=(.+)$',text,re.M)
    versions=re.findall(r'^    versionCode=(\d+)(?:\s[^\n]*)?$',text,re.M)
    users=re.findall(r'^    User 0: ([^\n]+)$',text,re.M)
    package_object=re.findall(r'^    pkg=(.+)$',text,re.M)
    need(len(ids)==len(versions)==len(users)==len(package_object)==1
         and paths==[base.removesuffix('/base.apk')] and package_object[0]!='null',
         'EXACT_PARSED_SELECTED_PACKAGE')
    uid=int(ids[0])
    version=int(versions[0])
    user_tokens=users[0].split()
    need(user_uid(uid) and 0<version<2**63 and all(flag in user_tokens
         for flag in ('installed=true','hidden=false','suspended=false')), 'OWNED_USER_ZERO_PACKAGE')
    need((contract.code_uid is None or uid==contract.code_uid)
         and (contract.version_code is None or version==contract.version_code), 'SELECTED_UID_AND_VERSION')
    return uid,version


def _replay_tar(raw,uid,authorization_sha,head):
    path=Path(__file__).resolve().with_name('replay.py')
    spec=importlib.util.spec_from_file_location('_aeris_fresh_registry17_replay',path)
    need(spec is not None and spec.loader is not None,'LOCAL_REPLAY_MODULE')
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    result=module.replay_private_tar(raw,hash_bytes(raw),authorization_sha,head)
    with tarfile.open(fileobj=io.BytesIO(raw),mode='r:') as archive:
        for member in archive:
            need(member.uid==uid and member.gid==uid
                 and (member.name=='files' and member.mode==0o771
                      or member.isdir() and member.name!='files' and member.mode==0o700
                      or member.isfile() and member.mode==0o600), 'EXACT_PRIVATE_TAR_UID_MODE')
    return result


class FreshInstallRunner:
    """One owner/boot/attempt and one Activity permit, with no actor spawning or retries."""

    def __init__(self,contract:Contract,transport:Transport):
        need(type(contract) is Contract,'EXACT_CONTRACT')
        self.contract=contract
        self.transport=transport
        self._lock=threading.Lock()
        self._phase='new'
        self._rows=[]
        self._last_finish=-1
        self._installed=None
        self._authorization_sha=None
        self._head=None
        self._first_tar_sha=None
        self._permit=None
        self._ready_bytes=None

    def _proof(self,name,value):
        raw=canonical(value)
        need(0<len(raw)<=32768,'BOUNDED_DURABLE_PROOF')
        ref=self.transport.write_proof(name,raw)
        need(type(ref) is dict and self.transport.read_proof(ref)==raw,'ORIGINAL_DURABLE_PROOF')
        return ref,raw

    def _call(self,name,args,*,max_bytes=256,timeout_ms=5000):
        t=self.transport
        t.live_check()
        before=t.now_ns()
        stdout,ref=t.execute(args,max_bytes=max_bytes,timeout_ms=timeout_ms)
        original=t.original(ref)
        now=t.now_ns()
        packed=('shell',shlex.join(args[1:])) if args[0]=='shell' else args
        expected=(self.contract.adb,'-s',self.contract.serial,*packed)
        need(type(ref) is dict and type(original) is Original and original.argv==expected
             and type(stdout) is bytes and original.stdout==stdout and len(stdout)<=max_bytes
             and original.stderr==b'' and type(original.exit_code) is int and original.exit_code==0
             and original.complete is True,'EXACT_COMPLETE_ORIGINAL_COMMAND')
        need(all(type(value) is int for value in (before,now,original.started_ns,original.finished_ns))
             and max(before,self._last_finish)<=original.started_ns<=original.finished_ns<=now
             and now-before<=timeout_ms*1_000_000,'ORIGINAL_COMMAND_TIMING')
        self._last_finish=original.finished_ns
        self._rows.append({'name':name,'ref':ref,'stdoutSHA256':hash_bytes(stdout)})
        t.live_check()
        return stdout

    def _boot(self,name):
        need(self._call(name,BOOT)==(self.contract.expected_boot+'\n').encode(),
             'EXACT_EXPECTED_KERNEL_BOOT')
        return self._last_finish

    def _cold(self,name):
        need(self._call(name,('shell','sh','-c',COLD))==b'ABSENT\n','COLD_NO_PACKAGE_PROCESS')

    def _profile(self):
        need(self._call('root-uid',('shell','id','-u'))==b'0\n'
             and self._call('current-user',('shell','am','get-current-user'))==b'0\n'
             and self._call('boot-completed',('shell','getprop','sys.boot_completed'))==b'1\n'
             and self._call('profile',PROFILE)==(self.contract.profile_name+'\n').encode(),
             'EXACT_OWNED_FRESH_PROFILE')
        self._boot('boot')

    def _absence(self):
        need(self._call('package-not-installed',LIST_PACKAGE,max_bytes=4096)==b''
             and self._call('private-domain-absent',('shell','sh','-c',PRIVATE_ABSENT))==b'ABSENT\n',
             'PACKAGE_AND_PRIVATE_DOMAIN_ABSENT')
        self._cold('cold-before-install')

    def _identity(self):
        expected=f'package:{PACKAGE}\n'.encode()
        need(self._call('user-package',LIST_PACKAGE,max_bytes=4096)==expected,'EXACT_USER_PACKAGE')
        path=self._call('installed-path',PM_PATH,max_bytes=4096).decode('ascii')
        need(path.startswith('package:') and path.endswith('/base.apk\n'),
             'EXACT_SINGLE_INSTALLED_APK_PATH')
        base=path[8:-1]
        need(CODE_PATH.fullmatch(base.removesuffix('/base.apk')) is not None,'EXACT_SAFE_APK_PATH')
        raw=self._call('package-dump',DUMP_PACKAGE,max_bytes=65536)
        uid,version=_package_state(raw,base,self.contract)
        apk=self._call('installed-apk-sha',('shell','sha256sum',base),max_bytes=4096)
        need(apk.decode('ascii').split()==[self.contract.apk_sha,base],'EXACT_INSTALLED_APK_BYTES')
        facts=self._call('private-stat',('shell','sh','-c',PRIVATE_STAT))
        match=re.fullmatch(rb'directory ([1-9][0-9]*) ([1-9][0-9]*) ([1-9][0-9]*)\n',facts)
        need(match is not None and tuple(map(int,match.groups()[:2]))==(uid,uid),
             'PRIVATE_DOMAIN_UID_GID')
        own=self._call('run-as-uid',('shell','run-as',PACKAGE,'id','-u'))
        need(own==f'{uid}\n'.encode(),'EXACT_RUN_AS_UID')
        return _Installed(base,uid,version,int(match[3]))

    def _cold_replay(self,stage):
        self._boot(stage+'-boot-before')
        self._cold(stage+'-cold-before')
        need(self._identity()==self._installed,'UNCHANGED_PACKAGE_AND_PRIVATE_INODE')
        raw=self._call(stage+'-private-tar',TAR,max_bytes=MAX_TAR_BYTES,timeout_ms=15000)
        observed_at=self._last_finish
        observed=_replay_tar(raw,self._installed.uid,self._authorization_sha,self._head)
        self._cold(stage+'-cold-after')
        self._boot(stage+'-boot-after')
        return observed,observed_at

    def _binding(self):
        c=self.contract
        return {'candidateSHA256':c.candidate_sha,'APKSHA256':c.apk_sha,'APKCertificateSHA256':c.certificate_sha,
                'APKSourceSHA256':c.source_sha,'profileName':c.profile_name,'profileSHA256':c.profile_sha,
                'ownedProfileProofSHA256':c.profile_proof_sha,
                'kernelBootUUID':c.expected_boot,'attemptNonce':c.attempt_nonce,'serial':c.serial,
                'package':PACKAGE,'authorityRestorable':False,'flightAcceptance':False}

    def initialize(self):
        with self._lock:
            need(self._phase=='new','ONE_INSTALL_ATTEMPT_ONLY')
            self._phase='initializing'
            try:
                return self._initialize()
            except BaseException:
                self._phase='failed'
                raise

    def _initialize(self):
        t=self.transport
        c=self.contract
        apk_identity=_verify_apk(c)
        self._profile()
        self._absence()
        intent,_=self._proof('fresh-install-intent.json',{
            'format':'aeris-fresh-install-intent','version':1,**self._binding(),
            'purpose':'SINGLE_FRESH_INSTALL_ONLY','automaticRetry':False,'originals':list(self._rows),
        })
        need(_verify_apk(c)==apk_identity,'APK_UNCHANGED_BEFORE_INSTALL')
        self._boot('boot-before-install')
        raw=self._call('install',install_args(c.apk),max_bytes=4096,timeout_ms=60000)
        need(raw in (b'Success\n',b'Performing Streamed Install\nSuccess\n'),'EXACT_FRESH_INSTALL_SUCCESS')
        need(_verify_apk(c)==apk_identity,'APK_UNCHANGED_AFTER_INSTALL')
        self._installed=self._identity()
        self._cold('cold-before-bootstrap')
        empty=self._call('files-empty',('shell','sh','-c',FILES_EMPTY),max_bytes=4096)
        need(empty in (b'CONTENTS\n',b'ABSENT\n'),'EMPTY_PRIVATE_FILES_BEFORE_BOOTSTRAP')
        self._boot('boot-before-bootstrap')
        bootstrap_nonce=secrets.token_hex(16)
        need(bootstrap_nonce not in ('0'*32,c.attempt_nonce),'INDEPENDENT_BOOTSTRAP_NONCE')
        authorization={
            'format':'aeris-fresh-registry17-authorization','version':1,**self._binding(),
            'privateUID':self._installed.uid,'privateInode':self._installed.private_inode,
            'baseAPK':self._installed.base_apk,'versionCode':self._installed.version,
            'requestNonce':bootstrap_nonce,'preinstallIntentRef':intent,
            'purpose':'ONE_FRESH_INIT_BEFORE_ACTIVITY','originals':list(self._rows),
        }
        authorization_ref,auth_raw=self._proof('fresh-registry17-authorization.json',authorization)
        self._authorization_sha=hash_bytes(auth_raw)
        self._head=_expected_head(self._authorization_sha)
        ack=self._call('fresh-init',_broadcast_args(self._authorization_sha,bootstrap_nonce),
                       max_bytes=4096,timeout_ms=15000)
        _broadcast_ok(ack,bootstrap_nonce,self._head)
        need(self._call('administrative-cold-stop',FORCE_STOP,max_bytes=1024)==b'',
             'EXACT_COLD_STOP_RESULT')
        observed,_=self._cold_replay('initial')
        self._first_tar_sha=observed['privateTARSHA256']
        value={'format':'aeris-fresh-install-cold-verification','version':1,**self._binding(),
               'authorizationRef':authorization_ref,'authorizationSHA256':self._authorization_sha,
               'registryHead':self._head,'privateUID':self._installed.uid,'coldReplay':observed,
               'originals':list(self._rows),'activityStarted':False}
        ref,_=self._proof('fresh-install-cold-verification.json',value)
        t.live_check()
        self._phase='initialized'
        return ref

    def before_activity(self):
        with self._lock:
            need(self._phase=='initialized','ONE_PRE_ACTIVITY_RECHECK_ONLY')
            self._phase='rechecking'
            try:
                return self._before_activity()
            except BaseException:
                self._phase='failed'
                raise

    def _before_activity(self):
        self._profile()
        observed,finished=self._cold_replay('pre-activity')
        need(observed['privateTARSHA256']==self._first_tar_sha,'EXACT_SAME_COLD_PRIVATE_TAR')
        deadline=finished+FRESHNESS_NS
        value={'format':'aeris-fresh-install-pre-activity','version':1,**self._binding(),
               'authorizationSHA256':self._authorization_sha,'registryHead':self._head,
               'privateUID':self._installed.uid,'coldReplay':observed,'originals':list(self._rows),
               'observedHostNs':finished,'dispatchDeadlineHostNs':deadline,'activityStarted':False}
        ref,self._ready_bytes=self._proof('fresh-install-pre-activity.json',value)
        self.transport.live_check()
        need(self.transport.now_ns()<=deadline,'PRE_ACTIVITY_FRESHNESS_250MS')
        self._permit=ActivityPermit(deadline,ref)
        self._phase='ready'
        return self._permit

    def consume_activity(self,permit):
        with self._lock:
            need(self._phase=='ready','ONE_ACTIVITY_PERMIT_ONLY')
            self._phase='spent'
            need(permit is self._permit,'EXACT_ONE_USE_ACTIVITY_PERMIT')
            t=self.transport
            t.live_check()
            need(t.read_proof(permit.proof_ref)==self._ready_bytes
                 and t.now_ns()<=permit.valid_until_ns,'ORIGINAL_READY_PROOF_AND_250MS')
            return ActivityDispatch(ACTIVITY_ARGS,permit.valid_until_ns,permit.proof_ref)
