"""Original-byte native loss/fence/recovery protocol for G3.

This is an interrupted-data proof, never a nominal CLOSED/flight proof.  The IO
seam supplies native command originals and TARs, not trusted summary booleans.
An OPEN used journal remains UNKNOWN and counted.  Only an exact native commit
of a prepared UNUSED recovery may change its registry disposition.
"""
from pathlib import Path
import base64, hashlib, json, os, re, stat, time

from .metadata_budget import encoded
from .once_reader import read_ref, unique
from .status15_reader import command, journal as original_journal
from .product_native09 import decode_aj02,validate as validate_native_dto
from planning.betarc01.tar_profile_h7.reader import native_tar
from planning.betasimrc02.archive_index import _verify_original_index

MAGIC=b'AERIS_INPUT_JOURNAL_V2\n'
INDEX='files/product-input-registry17/highwater.aj17'
ZERO='0'*64
HASH=re.compile('[a-f0-9]{64}')
TOKEN=re.compile('[a-f0-9]{32}')
UUID=re.compile('[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}')
ACQUIRE_NS=100_000_000
COMMIT_NS=200_000_000
FRESH_NS=250_000_000
LEASE_NS=2_000_000_000

def need(value,reason):
    if not value: raise ValueError('G3_NATIVE_'+reason)

def sha(raw): return hashlib.sha256(raw).hexdigest()

def number(v):
    need(type(v)is int and 0<=v<2**63,'INTEGER')
    return v

def file_ref(path,root,maximum=192*2**20):
    p=Path(path).absolute();root=Path(root).absolute()
    need(p.is_relative_to(root) and not any(q.is_symlink()for q in[p,*p.parents]),'REFERENCE_SCOPE')
    s=p.stat();need(stat.S_ISREG(s.st_mode)and s.st_nlink==1 and 0<s.st_size<=maximum,'REFERENCE_REGULAR_BOUND')
    h=hashlib.sha256()
    with p.open('rb')as f:
        for b in iter(lambda:f.read(65536),b''):h.update(b)
    return {'path':str(p),'bytes':s.st_size,'sha256':h.hexdigest()}

def read_file(ref,root,maximum=32768):
    need(type(ref)is dict and set(ref)=={'path','bytes','sha256'},'EXACT_FILE_REFERENCE')
    actual=file_ref(ref['path'],root,maximum)
    need(actual==ref,'ORIGINAL_FILE_SHA')
    return Path(ref['path']).read_bytes()

def record(raw,magic):
    need(type(raw)is bytes and len(raw)<=16384 and raw.startswith((magic+'\n').encode())and raw.endswith(b'\n'),'RECORD_FRAME')
    values={}
    for line in raw.decode('ascii').splitlines()[1:]:
        pair=line.split('\t');need(len(pair)==2 and pair[0]not in values,'RECORD_FIELDS')
        values[pair[0]]=pair[1]
    need(raw==encode_record(magic,values),'CANONICAL_RECORD')
    return values

def encode_record(magic,values):
    return (magic+'\n'+''.join(k+'\t'+str(values[k])+'\n'for k in sorted(values))).encode('ascii')

def registry_rows(raw):
    need(raw.startswith(b'AERIS_JOURNAL_REGISTRY17_V1\n')and raw.endswith(b'\n')and len(raw)<=8*2**20,'REGISTRY_FRAME')
    rows=[];head=ZERO
    for ordinal,line in enumerate(raw.splitlines()[1:],1):
        fields=line.decode('ascii').split('\t')
        need(len(fields)==5 and fields[0]==str(ordinal)and fields[1]==head and len(line)+1<=4096,'REGISTRY_SEQUENCE')
        need(sha('\t'.join(fields[:4]).encode())==fields[4],'REGISTRY_ROW_SHA')
        payload=base64.b64decode(fields[3],validate=True)
        need(base64.b64encode(payload).decode()==fields[3],'REGISTRY_BASE64')
        rows.append((fields[2],payload.decode('ascii').split('\t'),fields[4]));head=fields[4]
    return rows,head

def append_row(raw,kind,payload):
    rows,head=registry_rows(raw)
    prefix=f'{len(rows)+1}\t{head}\t{kind}\t'+base64.b64encode(payload.encode('ascii')).decode()
    return (prefix+'\t'+sha(prefix.encode())+'\n').encode('ascii')

def member_states(raw):
    """Inspection view only; full strict index replay is still mandatory."""
    rows,_=registry_rows(raw);members={}
    for kind,f,_ in rows:
        if kind=='GEN_COMMIT':members[f[1]]={'closed':False,'disposition':'OPEN'}
        elif kind=='CLOSE':members[f[0]]={'closed':True,'disposition':f[4]}
    return members

def verify_kernel_fence(raw,binding):
    q=record(raw,'AERIS_G3_NATIVE_FENCE_V1')
    exact={'candidate':binding['candidateSHA256'],'apk':binding['APKSHA256'],
           'nativeSource':binding['nativeSourceSHA256'],'package':binding['package'],
           'generation':binding['generation'],'producerEpoch':binding['processEpoch'],
           'producerKey':binding['producerKeyId'],'producerBoot':binding['kernelBootUUID'],
           'producerPID':str(binding['pid']),'producerStartTicks':str(binding['startTicks']),
           'privateUID':str(binding['privateUID']),'nonce':binding['nonce']}
    need(all(q.get(k)==v for k,v in exact.items()),'FENCE_EXACT_SOURCE_AND_PRODUCER')
    need(UUID.fullmatch(q.get('currentBoot',''))is not None,'CURRENT_BOOT_UUID')
    numeric=('guardDev','guardIno','helperPID','helperStartTicks','acquireStartedNs','acquiredNs',
             'firstReadNs','secondReadNs','releasedNs','collisionPID','collisionStartTicks',
             'collisionStartedNs','collisionFinishedNs','uidProcessCountBefore','uidProcessCountAfter')
    for k in numeric:
        need(re.fullmatch('0|[1-9][0-9]{0,18}',q.get(k,''))is not None,'FENCE_INTEGER_'+k)
        number(int(q[k]))
    t={k:int(q[k])for k in numeric}
    need(t['guardIno']>0 and t['helperPID']>0 and t['helperStartTicks']>0 and
         t['collisionPID']>0 and t['collisionStartTicks']>0 and
         len({t['helperPID'],t['collisionPID'],binding['pid']})==3,'DISTINCT_FENCE_IDENTITIES')
    need(t['uidProcessCountBefore']==t['uidProcessCountAfter']==0 and
         q.get('oldPIDPresentBefore')==q.get('oldPIDPresentAfter')=='0','NO_LIVE_PRODUCER_OR_PID_REUSE')
    expected_death='NEW_KERNEL'if q['currentBoot']!=binding['kernelBootUUID']else'SAME_KERNEL_START_IDENTITY_AND_EXCLUSIVE_GUARD'
    need(q.get('deathBasis')==expected_death,'NO_PID_ABSENCE_ONLY_DEATH')
    need(q.get('guardUID')==str(binding['privateUID'])and q.get('guardMode')=='600'and
         q.get('guardLinks')=='1'and q.get('guardBytes')=='0'and q.get('lockValidBefore')==q.get('lockValidAfter')=='1','ORIGINAL_LOCK_IDENTITY')
    need(t['guardDev']==binding['guardDev']and t['guardIno']==binding['guardIno'],'EXTERNALLY_OBSERVED_GUARD_INODE')
    need(t['acquireStartedNs']<=t['acquiredNs']<t['acquireStartedNs']+ACQUIRE_NS,'LOCK_100MS')
    need(t['acquiredNs']<=t['collisionStartedNs']<=t['collisionFinishedNs']<=t['firstReadNs']<=t['secondReadNs']<=t['releasedNs']<t['acquiredNs']+LEASE_NS,'CONTINUOUS_LOCK_AND_COLLISION')
    need(q.get('collisionExit')=='3'and t['secondReadNs']<t['firstReadNs']+FRESH_NS,'DOUBLE_READ_250MS')
    need(q.get('registrySHAFirst')==q.get('registrySHASecond')and
         q.get('journalSHAFirst')==q.get('journalSHASecond'),'DOUBLE_ORIGINALS_CHANGED')
    return q

def _strict(scan,checkpoint,candidate,selected=()):
    from .paths import repository
    from planning.betarc01.archive.closed_sources import closed_sources
    receivers={}
    for ref in checkpoint.get('archiveReceivers',[]):
        raw=read_file(ref,repository());need(ref['sha256']not in receivers,'DUPLICATE_ARCHIVE_RECEIVER')
        receivers[ref['sha256']]=raw
    closed=closed_sources(checkpoint.get('approvedSources',[]))
    need(all(q['candidateSHA256']==candidate for q in closed.values()),'SAME_RELEASE_APPROVED_USED_SOURCES')
    return _verify_original_index(scan,checkpoint['registryHead'],source_candidate=candidate,
          archive_receivers=receivers,closed_proofs=closed,require_selected_closed=selected,
          fresh_authorization=checkpoint['genesisAuthorizationSHA256'])

def _native_observation(store,ref,native):
    """Actual one-observation original command/ACK/clock join, bounded DTO only."""
    from .product_native09 import ACTION,RECEIVER
    row=original_journal(store,ref,'request');nonce=row['requestNonce']
    need(row.get('format')=='aeris-product-native-observation'and row.get('version')==1 and
      row['readonly']is True and row['authorityGranted']is False and TOKEN.fullmatch(nonce)and
      row['sourceSHA256']==native['sourceSHA256']and row['APKSHA256']==native['APK_SHA256'],'ORIGINAL_NATIVE_OBSERVATION_SCOPE')
    sent=number(row['hostSentNs']);received=number(row['hostReceivedNs'])
    need(sent<=row['barrierObservedHostNs']<=received<=sent+10_000_000_000,'ORIGINAL_NATIVE_STATUS10S')
    marker=read_ref(store,row['barrierRef']);need(re.fullmatch(rb'AERIS_OBSERVER_READY_[a-f0-9]{32}\n',marker)is not None,'ORIGINAL_NATIVE_STREAM_MARKER')
    broadcast,_,args,_=command(store,row['broadcastCommandRef'])
    need(args==['am','broadcast','-a',ACTION,'-n',RECEIVER,'--es','requestNonce',nonce]and
      sent<=broadcast['startedHostNs']<=broadcast['endedHostNs']<=received,'ORIGINAL_NATIVE_BROADCAST_NONCE')
    pidrow,_,args,data=command(store,row['actualPIDCommandRef'])
    need(args==['pidof',native['package']]and data.strip()==str(row['actualPID']).encode(),'ORIGINAL_NATIVE_ACTUAL_PID')
    snaprow,_,args,raw=command(store,row['snapshotCommandRef'])
    need(args==['run-as',native['package'],'cat','files/product-observations01/status-'+nonce+'.json']and
      snaprow['stdoutRef']==row['snapshotRef']and pidrow['endedHostNs']<=snaprow['startedHostNs']<=snaprow['endedHostNs']<=received,
      'ORIGINAL_NATIVE_IMMUTABLE_DTO_COMMAND')
    need(row['barrierRef']['path']==row['ACKRef']['path']=='ack-stream.raw'and row['barrierRef']['offset']<row['ACKRef']['offset'],'ORIGINAL_NATIVE_ACK_STREAM_CAUSALITY')
    ack=json.loads(read_ref(store,row['ACKRef']),object_pairs_hook=unique);snapshot=json.loads(raw,object_pairs_hook=unique)
    validate_native_dto(snapshot,ack,source=native['sourceSHA256'],pid=row['actualPID'],nonce=nonce,protocol_sha=native.get('productProtocolSHA256'))
    need(ack['sha256']==sha(raw)and ack['bytes']==len(raw),'ORIGINAL_NATIVE_ACK_EXACT_DTO_BYTES')
    return row,snapshot,ack,raw

def _verify_capture_envelope(root,store,capture,*,candidate,native,context,checkpoint,helper_source_sha,helper_build_sha):
    """Bounded original command/source/DTO/fence join, no TAR or index replay."""
    root=Path(root).absolute();store=Path(store).absolute()
    need(type(capture)is dict and capture.get('format')=='aeris-g3-native-interruption-capture'and capture.get('version')==1,'CAPTURE_SCHEMA')
    need(capture['candidateSHA256']==candidate and capture['context']==context and capture['authorityRestorable']is False,'EXACT_CAPTURE_CONTEXT')
    b=capture['binding'];need(b['candidateSHA256']==candidate and b['APKSHA256']==native['APK_SHA256']and b['nativeSourceSHA256']==native['sourceSHA256']and b['package']==native['package'],'SELECTED_NATIVE_SOURCE')
    need(HASH.fullmatch(candidate)and TOKEN.fullmatch(b['generation'])and TOKEN.fullmatch(b['processEpoch'])and TOKEN.fullmatch(b['nonce'])and HASH.fullmatch(b['producerKeyId']),'SOURCE_IDENTIFIERS')
    need(10000<=number(b['privateUID'])<=19999 and number(b['pid'])>0 and number(b['startTicks'])>0,'ORIGINAL_ANDROID_PRODUCER')
    observation,old_snapshot,ack,raw_snapshot=_native_observation(store,capture['oldObservationRef'],native)
    i=old_snapshot['input'];j=i['journal']
    need(observation['format']=='aeris-product-native-observation'and observation['readonly']is True and
         observation['authorityGranted']is False and observation['sourceSHA256']==native['sourceSHA256']and
         observation['APKSHA256']==native['APK_SHA256']and observation['actualPID']==b['pid']and
         observation['snapshotRef']==capture['oldSnapshotRef']and observation['ACKRef']==capture['oldACKRef'],
         'ORIGINAL_PRIVILEGED_OBSERVATION_JOIN')
    need(old_snapshot['sourceSHA256']==native['sourceSHA256']and old_snapshot['package']==native['package']and old_snapshot['pid']==b['pid']and old_snapshot['processEpoch']==b['processEpoch']and i['producerKeyId']==b['producerKeyId']and j['generation']==b['generation'],'OLD_SNAPSHOT_PRODUCER')
    need(ack['pid']==b['pid']and ack['processEpoch']==b['processEpoch']and ack['requestNonce']==old_snapshot['requestNonce']and ack['bytes']==len(raw_snapshot)and ack['sha256']==sha(raw_snapshot),'ORIGINAL_ACK_STATUS_BYTES')
    validate_native_dto(old_snapshot,ack,source=native['sourceSHA256'],pid=b['pid'],nonce=old_snapshot['requestNonce'],protocol_sha=native.get('productProtocolSHA256'))
    need(i['configured']is False and i['pending']is False and i['failed']is False and i['authorityRestorable']is False,'NO_UNREVOKED_OLD_NATIVE_AUTHORITY')
    need(sha(base64.b64decode(i['producerPublicKeyX509Base64'],validate=True))==i['producerKeyId']and
         i['producerSignatureAlgorithm']=='SHA256withECDSA','ORIGINAL_PRODUCER_KEY_BINDING')
    pre,_,remote,pre_raw=command(store,capture['preIdentityCommandRef'])
    need(observation['hostReceivedNs']<=pre['startedHostNs'],'ORIGINAL_STATUS_BEFORE_PREFAULT_IDENTITY')
    installed,_,pm,pm_raw=command(store,capture['installedPathRef'])
    need(pm==['pm','path',native['package']]and pm_raw.decode().strip()=='package:'+capture['installedAPKPath'],'ORIGINAL_INSTALLED_APK_PATH')
    apk_row,_,apk_cmd,apk_raw=command(store,capture['installedSHARef'])
    need(apk_cmd==['sha256sum',capture['installedAPKPath']]and apk_raw.decode().split()==[native['APK_SHA256'],capture['installedAPKPath']]and
         max(installed['endedHostNs'],apk_row['endedHostNs'])<=pre['startedHostNs'],'ORIGINAL_INSTALLED_APK_HASH')
    need(remote==['run-as',native['package'],'sh',capture['guest']+'/identity.sh',str(b['pid']),capture['installedAPKPath'],native['sourceSHA256']],'EXACT_PREIDENTITY_COMMAND')
    identity=record(pre_raw,'AERIS_G3_PRODUCER_IDENTITY_V1')
    need(identity=={k:str(v)for k,v in {'apk':b['APKSHA256'],'nativeSource':b['nativeSourceSHA256'],'package':b['package'],'privateUID':b['privateUID'],'kernelBootUUID':b['kernelBootUUID'],'pid':b['pid'],'startTicks':b['startTicks'],'guardDev':b['guardDev'],'guardIno':b['guardIno']}.items()},'ORIGINAL_PREFAULT_START_UID_BOOT')
    fence_row,_,remote,fence_raw=command(store,capture['fenceCommandRef'])
    need(capture['guest']=='/data/local/tmp/aeris-g3-native-'+b['nonce']and
         remote==['run-as',native['package'],'sh',capture['guest']+'/run.sh',b['nonce'],capture['planSHA256']],'EXACT_FENCE_HELPER_COMMAND')
    need(pre['endedHostNs']<=capture['faultHostNs']<=fence_row['startedHostNs']<=fence_row['endedHostNs'],'ORIGINAL_BEFORE_FAULT_AFTER_LOSS_ORDER')
    helper=read_file(capture['helperSourceRef'],root,65536)
    need(sha(helper)==capture['helperSourceSHA256']==helper_source_sha,'HELD_NATIVE_HELPER_SOURCE')
    build_raw=read_file(capture['helperBuildRef'],root,8192)
    need(sha(build_raw)==helper_build_sha,'HELD_NATIVE_HELPER_BUILD')
    build=json.loads(build_raw,object_pairs_hook=unique)
    need(build['format']=='aeris-g3-native-helper-build-binding'and build['version']==1 and
         build['sourceSHA256']==helper_source_sha and build['developmentOnly']is True and
         HASH.fullmatch(build['binarySHA256'])and set(build['wrapperSHA256'])=={'identity.sh','run.sh'},'SOURCE_TO_EXECUTABLE_BUILD_BINDING')
    for kind,name,expected,last in [('helper','native-g3.jar',build['binarySHA256'],pre['startedHostNs']),
         ('identity-wrapper','identity.sh',build['wrapperSHA256']['identity.sh'],pre['startedHostNs']),
         ('run-wrapper','run.sh',build['wrapperSHA256']['run.sh'],fence_row['startedHostNs']),
         ('plan','plan.json',capture['planSHA256'],fence_row['startedHostNs'])]:
        row,_,args,output=command(store,capture['remoteHashRefs'][kind]);remote_path=capture['guest']+'/'+name
        need(args==['sha256sum',remote_path]and output==f'{expected}  {remote_path}\n'.encode()and
             row['endedHostNs']<=last,'ORIGINAL_EXECUTABLE_HASH_'+kind)
    plan_raw=read_file(capture['planRef'],root,8192);plan=json.loads(plan_raw,object_pairs_hook=unique)
    need(encoded(plan)==plan_raw and sha(plan_raw)==capture['planSHA256'] and
         plan=={'format':'aeris-g3-native-loss-plan','version':1,'binding':b,
                'context':context,'registryHead':checkpoint['registryHead'],
                'disposition':capture['recoveryDisposition'],'helperSourceSHA256':helper_source_sha,
                'helperBinarySHA256':build['binarySHA256'],'installedAPKPath':capture['installedAPKPath'],
                'beforeTARSHA256':capture['before']['sha256'],
                'registrySHA256':plan.get('registrySHA256'),'journalSHA256':plan.get('journalSHA256'),
                'authorityRestorable':False},'EXACT_SOURCE_BOUND_NATIVE_PLAN')
    fence=verify_kernel_fence(fence_raw,b)
    need(fence['planSHA256']==capture['planSHA256']and fence['helperSHA256']==capture['helperSourceSHA256'],'EXECUTED_SOURCE_PROTOCOL')
    return old_snapshot,fence,plan,b

def verify_capture(root,store,capture,*,candidate,native,context,checkpoint,helper_source_sha,helper_build_sha):
    """Replay the full native command/ACK/status/TAR originals, cold only."""
    root=Path(root).absolute();store=Path(store).absolute()
    old_snapshot,fence,plan,b=_verify_capture_envelope(root,store,capture,candidate=candidate,native=native,
      context=context,checkpoint=checkpoint,helper_source_sha=helper_source_sha,helper_build_sha=helper_build_sha)
    j=old_snapshot['input']['journal']
    before_ref=capture['before'];after_ref=capture['after']
    for ref in (before_ref,after_ref):
        need(file_ref(ref['path'],root)==ref,'FULL_NATIVE_TAR_REFERENCE')
    before=native_tar(before_ref['path'],before_ref['sha256'],allow_empty_active=True)
    after=native_tar(after_ref['path'],after_ref['sha256'],allow_empty_active=True)
    current=capture.get('currentGeneration');need(current is None or TOKEN.fullmatch(current),'CURRENT_GENERATION')
    selected=()if current is None else(current,)
    before_proof=_strict(before,checkpoint,candidate,selected)
    generation=b['generation'];journal='files/product-input01/'+generation+'.aj02'
    need(journal in before['inputOriginals']and fence['registrySHAFirst']==sha(before['inputOriginals'][INDEX])and fence['journalSHAFirst']==sha(before['inputOriginals'][journal]),'FENCE_TO_FULL_ORIGINAL_TAR')
    original=before['inputOriginals'][journal]
    need(plan['registrySHA256']==sha(before['inputOriginals'][INDEX])and plan['journalSHA256']==sha(original),'PLAN_TO_BEFORE_ORIGINALS')
    decoded=decode_aj02(original,b['producerKeyId'],snapshot_journal=j,require_closed=False)
    states=member_states(before['inputOriginals'][INDEX]);need(generation in states and states[generation]['disposition']=='OPEN','TARGET_ACTUALLY_OPEN')
    disposition=capture.get('recoveryDisposition','PRESERVE_OPEN')
    unknown=[generation];recovery=None;expected_files=set(before['files'])
    if disposition=='PRESERVE_OPEN':
        need(before['files']==after['files']and before['inputOriginals']==after['inputOriginals'],'PRESERVED_OPEN_ALL_ORIGINALS')
        final=_strict(after,checkpoint,candidate,selected)
    elif disposition=='RECOVER_UNUSED':
        need(original==MAGIC and decoded['sequence']==0 and decoded['unresolvedIntentSequence']is None,'UNUSED_EXACT_MAGIC_ONLY')
        proof_name='files/product-input-lifecycle17/request-'+b['nonce']+'.json'
        need(proof_name in after['inputOriginals'],'NATIVE_PREPARED_RECOVERY_PROOF_REQUIRED')
        prepared=after['inputOriginals'][proof_name];need(0<len(prepared)<=4096,'NATIVE_REQUEST_PROOF4096')
        recovery=json.loads(prepared,object_pairs_hook=unique)
        need(encoded(recovery)==prepared and recovery['format']=='aeris-g3-native-recovery-prepared'and recovery['version']==1 and recovery['candidateSHA256']==candidate and recovery['generation']==generation and recovery['planSHA256']==capture['planSHA256']and recovery['oldRegistrySHA256']==sha(before['inputOriginals'][INDEX])and recovery['oldRegistryHead']==before_proof['registryHead']and recovery['authorityRestorable']is False,'EXACT_NATIVE_PREPARED_RECOVERY')
        need(recovery['nonce']==b['nonce']and recovery['helperPID']==int(fence['helperPID'])and
             recovery['guardDev']==int(fence['guardDev'])and recovery['guardIno']==int(fence['guardIno'])and
             recovery['acquiredNs']==int(fence['acquiredNs'])and recovery['secondReadNs']==int(fence['secondReadNs'])and
             fence['preparedSHA256']==sha(prepared),'NATIVE_PREPARED_FENCE_JOIN')
        start=int(fence['commitStartedNs']);end=int(fence['commitFinishedNs'])
        need(recovery['commitStartedNs']==start,'NATIVE_PREPARE_BEFORE_APPEND')
        need(int(fence['secondReadNs'])<=start<=end<start+COMMIT_NS and end<int(fence['releasedNs']),'NATIVE_COMMIT_200MS_UNDER_HELD_LOCK')
        raw=before['inputOriginals'][INDEX]
        reserve=append_row(raw,'REQUEST_RESERVE',b['nonce']+'\tRECOVER\t0');reserve_head=registry_rows(raw+reserve)[1]
        receipt=append_row(raw+reserve,'REQUEST_RECEIPT','\t'.join((reserve_head,b['nonce'],proof_name[6:],str(len(prepared)),sha(prepared))))
        close=append_row(raw+reserve+receipt,'CLOSE','\t'.join((generation,'0',str(len(MAGIC)),ZERO,'UNUSED',sha(MAGIC),sha(prepared))))
        need(after['inputOriginals'][INDEX]==raw+reserve+receipt+close,'EXACT_NATIVE_APPEND_ONLY_RECOVERY_COMMIT')
        expected_files.add(proof_name);need(set(after['files'])==expected_files,'EXACT_RECOVERY_FILE_SET')
        for n,q in before['files'].items():
            if n!=INDEX:need(after['files'][n]==q,'ORIGINAL_PRIVATE_FILE_CHANGED:'+n)
        final=_strict(after,{**checkpoint,'registryHead':registry_rows(raw+reserve+receipt+close)[1]},candidate,(*selected,generation))
        expected={**before_proof['counters'],'reservedRequests':before_proof['counters']['reservedRequests']+1,'committedReceipts':before_proof['counters']['committedReceipts']+1}
        need(final['counters']==expected,'RECOVERY_COUNTER_NO_REFUND')
        unknown=[]
    else:need(False,'UNKNOWN_RECOVERY_DISPOSITION')
    need(after['logicalBytes']<=512*2**20 and after['inputBytes']<=64*2**20,'NATIVE_AND_INPUT_QUOTA')
    return {'format':'aeris-g3-interrupted-native-originals','version':1,
       'status':'INTERRUPTED_NATIVE_ORIGINALS_VERIFIED_NOT_NORMAL_CLOSE',
       'candidateSHA256':candidate,'context':context,'nativeExport':dict(after_ref),
       'nativeTARRef':dict(after_ref),'registryHead':final['registryHead'],'counters':final['counters'],
       'unknownGenerations':unknown,'closedGenerations':list(selected)+([]if unknown else[generation]),
       'producerLostFencedTrue':True,'oldGenerationDisposition':'UNKNOWN_UNARCHIVABLE'if unknown else'UNUSED_NATIVE_RECOVERED_NOT_SUCCESS',
       'allPrivateBytesConserved':True,'allPriorRegistryBytesPreserved':True,
       'nativeRecoveryCommitted':recovery is not None,'archiveAuthorized':False,
       'completeG3NativeClosure':False,
       'unknownHasPendingIntent':decoded['unresolvedIntentSequence']is not None,
       'sourceClosedStatusInferred':False,'authorityRestorable':False,'flightAcceptance':False}

def capture_interrupted(owner,case,transport=None,*,deadline_ns=None):
    """Execute the declared native IO protocol once; transport owns original IO.

    A live implementation must use its source-held native helper capability.
    The callback may not return a proof directly: replay below consumes captured
    commands, full TARs and the native commit bytes. Mock transports are explicit.
    """
    need(not case.get('g3NativeCaptureAttempted'),'ONE_CAPTURE_NO_RETRY')
    case['g3NativeCaptureAttempted']=True
    deadline_ns=deadline_ns or time.monotonic_ns()+60_000_000_000
    need(time.monotonic_ns()<deadline_ns,'CAPTURE_DEADLINE')
    io=transport or case.get('g3NativeTransport')
    need(io is not None and callable(getattr(io,'capture',None)),'SOURCE_HELD_NATIVE_TRANSPORT_REQUIRED')
    captured=io.capture(owner,case,deadline_ns=deadline_ns)
    need(type(captured)is dict and time.monotonic_ns()<deadline_ns,'BOUNDED_ORIGINAL_CAPTURE')
    owner.write('g3-native-capture.json',captured)
    captured_ref=file_ref(owner.root/'reports/g3-native-capture.json',owner.root)
    case['g3NativeCapture']=captured
    case['g3NativeCaptureRef']=captured_ref
    return captured

def verify_interrupted_capture(owner,case,*,fault_kind):
    need(fault_kind in('native-restart','NATIVE_RESTART'),'NATIVE_RESTART_SCOPE')
    capture=case.get('g3NativeCapture');need(capture is not None,'ACTUAL_CAPTURE_REQUIRED')
    checkpoint=case.get('storageAnchorRC02')or case.get('g3StorageCheckpoint')
    need(checkpoint is not None,'SOURCE_BOUND_STORAGE_CHECKPOINT_REQUIRED')
    held=owner.manifest['productInputClosure']['pins'].get('planning/betasimrc02/g3live/native/AndroidG3Native.java')
    built=owner.manifest['productInputClosure']['pins'].get('planning/betasimrc02/g3live/native/helper-build.json')
    need(held is not None,'PACKAGED_NATIVE_HELPER_SOURCE_REQUIRED')
    need(built is not None,'PACKAGED_NATIVE_HELPER_BUILD_REQUIRED')
    result=verify_capture(case['root'],case['device'].store.root,capture,
          candidate=owner.digest,native=owner.manifest['native'],context=case['context'],checkpoint=checkpoint,
          helper_source_sha=held,helper_build_sha=built)
    scan=native_tar(result['nativeExport']['path'],result['nativeExport']['sha256'],allow_empty_active=True)
    result['unknownOriginals']={g:{'path':'files/product-input01/'+g+'.aj02',
       'bytes':len(scan['inputOriginals']['files/product-input01/'+g+'.aj02']),
       'sha256':sha(scan['inputOriginals']['files/product-input01/'+g+'.aj02']),
       'disposition':'OPEN','archiveAuthorized':False}for g in result['unknownGenerations']}
    result['captureRef']=case['g3NativeCaptureRef']
    result['originalStoreRoot']=str(case['device'].store.root)
    result['originalCaseRoot']=str(case['root'])
    owner.write('g3-native-cold-proof.json',result)
    result['nativeProofRef']=file_ref(owner.root/'reports/g3-native-cold-proof.json',owner.root)
    case['g3NativeProof']=result
    return result

def prime_producer_identity(owner,case,*,deadline_ns=None):
    """Before fault dispatch; captures Linux identity while producer is alive."""
    from .g3_device import AndroidNativeLossTransport
    need(not case.get('g3NativeTransport'),'ONE_PREFAULT_NATIVE_IDENTITY')
    transport=AndroidNativeLossTransport(owner,case)
    transport.prepare(deadline_ns=deadline_ns or time.monotonic_ns()+30_000_000_000)
    case['g3NativeTransport']=transport
    return transport.prepared

prepare_native_loss=prime_producer_identity
capture_lost_producer=capture_interrupted

def _capture_arguments(owner,case):
    checkpoint=case.get('storageAnchorRC02')or case.get('g3StorageCheckpoint')
    need(type(checkpoint)is dict,'SOURCE_BOUND_STORAGE_CHECKPOINT_REQUIRED')
    pins=owner.manifest['productInputClosure']['pins']
    return {'candidate':owner.digest,'native':owner.manifest['native'],'context':case['context'],
      'checkpoint':checkpoint,'helper_source_sha':pins['planning/betasimrc02/g3live/native/AndroidG3Native.java'],
      'helper_build_sha':pins['planning/betasimrc02/g3live/native/helper-build.json']}

def require_lost_capture_boundary(owner,case):
    """Before new Activity: bounded native receipt/fence gate, never acceptance.

    Exact EMPTY native-committed recovery is the only hot continuation currently
    supported. USED/partial/pending data remains preserved and UNKNOWN; its full
    independent pairing replay must happen offline, so it cannot start gen2.
    """
    capture=case.get('g3NativeCapture');need(type(capture)is dict,'ACTUAL_CAPTURE_REQUIRED')
    _,fence,plan,_=_verify_capture_envelope(case['root'],case['device'].store.root,capture,**_capture_arguments(owner,case))
    need(plan['disposition']=='RECOVER_UNUSED'and fence['journalSHAFirst']==sha(MAGIC)and
         fence['journalSHASecond']==sha(MAGIC),'USED_OR_PENDING_OPEN_BLOCKS_NEW_ACTIVITY')
    need(HASH.fullmatch(fence.get('preparedSHA256',''))and fence['preparedSHA256']!=ZERO,'ACTUAL_NATIVE_PREPARED_COMMIT_BOUNDARY')
    start=int(fence['commitStartedNs']);end=int(fence['commitFinishedNs'])
    need(int(fence['secondReadNs'])<=start<=end<start+COMMIT_NS and end<int(fence['releasedNs']),'NATIVE_COMMIT_BOUNDARY200MS')
    boundary={'format':'aeris-g3-native-preactivity-boundary','version':1,'captureRef':case['g3NativeCaptureRef'],
      'planSHA256':capture['planSHA256'],'preparedSHA256':fence['preparedSHA256'],
      'boundary':'NATIVE_EMPTY_RECOVERY_COMMITTED_PENDING_FULL_COLD_REPLAY','acceptance':False,
      'authorityRestorable':False,'archiveAuthorized':False}
    case['g3NativePreActivityBoundary']=boundary
    return boundary

def capture_final_interrupted(owner,case,*,deadline_ns=None):
    """Capture final original status, stop and private TAR; no host cold replay.

    This IO must run before disposal. It publishes an UNVERIFIED capture manifest,
    not a recovery proof. Full archive/P256/index replays run after SDK exit0.
    """
    need(not case.get('g3NativeFinishAttempted'),'ONE_FINAL_NATIVE_CAPTURE_NO_RETRY')
    case['g3NativeFinishAttempted']=True
    need(case.get('g3NativePreActivityBoundary')is not None or getattr(owner.budget,'mock',False),'PREACTIVITY_BOUNDARY_REQUIRED')
    probe=case['native'];device=case['device'];snapshot=probe.latest
    need(probe.probe_generation==2 and snapshot is not None and
         snapshot['input']['closed']is True and snapshot['input']['configured']is False and
         snapshot['input']['pending']is False and snapshot['input']['failed']is False and
         snapshot['input']['workerTerminated']is True and snapshot['input']['journal']['durablyDrained']is True,'NEW_CURRENT_ORIGINAL_CLOSED')
    old=case['g3NativeCapture']['binding']
    need(snapshot['pid']!=old['pid']and snapshot['processEpoch']!=old['processEpoch']and
         snapshot['input']['producerKeyId']!=old['producerKeyId'],'NEW_PRODUCER_NO_OLD_AUTHORITY')
    observation,original_dto,ack,original_snapshot=_native_observation(device.store.root,probe.last_ref,owner.manifest['native'])
    validate_native_dto(snapshot,ack,source=owner.manifest['native']['sourceSHA256'],pid=snapshot['pid'],nonce=snapshot['requestNonce'],protocol_sha=owner.manifest['native'].get('productProtocolSHA256'))
    need(json.loads(original_snapshot,object_pairs_hook=unique)==snapshot and observation['readonly']is True and
         observation['authorityGranted']is False and observation['actualPID']==snapshot['pid']and
         observation['sourceSHA256']==owner.manifest['native']['sourceSHA256']and observation['APKSHA256']==owner.manifest['native']['APK_SHA256']and
         ack['sha256']==sha(original_snapshot)and ack['bytes']==len(original_snapshot)and ack['pid']==snapshot['pid']and
         ack['processEpoch']==snapshot['processEpoch']and ack['requestNonce']==snapshot['requestNonce'],'NEW_CURRENT_ORIGINAL_ACK_STATUS')
    deadline_ns=deadline_ns or time.monotonic_ns()+60_000_000_000
    device.command(['shell','am','force-stop',device.APPLICATION_PACKAGE],deadline_ns=deadline_ns)
    stop_ref=device.last_command_ref;before_cold=device._cold_absence(deadline_ns)
    export=device.export17('after-migration',deadline_ns=deadline_ns);after_cold=device._cold_absence(deadline_ns)
    need(export['captureComplete']is True,'FINAL_PRIVATE_EXPORT_COMPLETE')
    captured={'format':'aeris-g3-native-final-capture-unverified','version':1,
      'nativeExport':dict(export),'nativeTARRef':{k:export[k]for k in('path','bytes','sha256')},
      'currentNativeObservationRef':probe.last_ref,'currentProcessEpoch':snapshot['processEpoch'],
      'finalColdBeforeRef':before_cold,'finalColdAfterRef':after_cold,'finalStopRef':stop_ref,
      'acceptance':False,'authorityRestorable':False}
    owner.write('g3-native-final-capture.json',captured)
    case['g3NativeFinalCapture']=captured
    case['g3NativeFinalCaptureRef']=file_ref(owner.root/'reports/g3-native-final-capture.json',owner.root)
    return captured

def finish_captured_interrupted(owner,case):
    """After every actor and SDK exit0: perform full original-byte proof replay."""
    need(getattr(owner.budget,'mock',False)or(getattr(owner,'closed',False)and
         getattr(owner,'guardian_close_result',{}).get('normalSDKAndGuardianExitZero')is True and
         owner.guardian_close_result.get('exceptional')is False),
         'FULL_COLD_REPLAY_REQUIRES_ALL_ACTORS_AND_SDK_EXIT0')
    final_capture=case.get('g3NativeFinalCapture');need(type(final_capture)is dict,'FINAL_ORIGINAL_CAPTURE_REQUIRED')
    need(json.loads(read_file(case['g3NativeFinalCaptureRef'],owner.root),object_pairs_hook=unique)==final_capture,'FINAL_CAPTURE_MANIFEST_ORIGINAL')
    previous=verify_interrupted_capture(owner,case,fault_kind='native-restart')
    need(previous['unknownHasPendingIntent']is False,'UNRESOLVED_NATIVE_INPUT_REMAINS_BLOCKED')
    from .product_native09 import verify_input_tar
    store=case['device'].store.root
    observation=original_journal(store,final_capture['currentNativeObservationRef'],'request')
    snapshot=json.loads(read_ref(store,observation['snapshotRef']),object_pairs_hook=unique)
    old=json.loads(read_ref(store,case['g3NativeCapture']['oldSnapshotRef']),object_pairs_hook=unique)
    export=final_capture['nativeExport'];journal=verify_input_tar(export,snapshot,[old])
    current=native_tar(export['path'],export['sha256'],allow_empty_active=True)
    checkpoint=case.get('storageAnchorRC02')or case['g3StorageCheckpoint'];generation=snapshot['input']['journal']['generation']
    final=_strict(current,{**checkpoint,'registryHead':previous['registryHead']},owner.digest,(generation,))
    result={**previous,**{k:v for k,v in final_capture.items()if k not in('format','version','acceptance','authorityRestorable')},
      'registryHead':final['registryHead'],'counters':final['counters'],
      'closedGenerations':list(dict.fromkeys([*previous['closedGenerations'],generation])),
      'currentJournalProof':journal,'completeG3NativeClosure':True,'allSelectedGenerationsClosed':journal['allSelectedGenerationsClosed'],
      'finalCaptureRef':case['g3NativeFinalCaptureRef']}
    verify_finished_capture(owner,case,result)
    owner.write('g3-native-final-proof.json',result)
    result['nativeProofRef']=file_ref(owner.root/'reports/g3-native-final-proof.json',owner.root)
    case['g3NativeProof']=result
    return result

def finish_interrupted_capture(owner,case,*,deadline_ns=None):
    """Compatibility mock-only composite. Live owner uses split capture/finalize."""
    need(getattr(owner.budget,'mock',False),'LIVE_USE_SPLIT_CAPTURE_AND_POSTSDK_FINALIZE')
    capture_final_interrupted(owner,case,deadline_ns=deadline_ns)
    return finish_captured_interrupted(owner,case)

def verify_checkpoint_unknown(owner,export,checkpoint):
    """Replay retained loss originals, then rehash still-OPEN current bytes.

    Unknown data cannot be moved, appended, closed or refunded by continuation.
    The caller still performs the complete strict current registry/index replay.
    """
    from .paths import repository
    unknown=checkpoint.get('unknownGenerations',[])
    need(type(unknown)is list and len(unknown)<=8 and len(set(unknown))==len(unknown),'UNKNOWN_GENERATION_SET')
    if not unknown:return {'unknownGenerations':[],'authorityRestorable':False}
    proof_ref=checkpoint.get('g3NativeProofRef');capture_ref=checkpoint.get('g3NativeCaptureRef')
    need(proof_ref is not None and capture_ref is not None,'RETAINED_UNKNOWN_ORIGINAL_REFS')
    proof=json.loads(read_file(proof_ref,repository()),object_pairs_hook=unique)
    capture=json.loads(read_file(capture_ref,repository()),object_pairs_hook=unique)
    need(proof['candidateSHA256']==owner.digest and proof['captureRef']==capture_ref and proof['unknownGenerations']==unknown,'UNKNOWN_CHECKPOINT_LINEAGE')
    old_checkpoint=checkpoint.get('g3NativeOriginalCheckpoint')
    need(type(old_checkpoint)is dict,'ORIGINAL_PRELOSS_CHECKPOINT')
    pins=owner.manifest['productInputClosure']['pins']
    original=verify_capture(proof['originalCaseRoot'],proof['originalStoreRoot'],capture,candidate=owner.digest,
       native=owner.manifest['native'],context=capture['context'],checkpoint=old_checkpoint,
       helper_source_sha=pins['planning/betasimrc02/g3live/native/AndroidG3Native.java'],
       helper_build_sha=pins['planning/betasimrc02/g3live/native/helper-build.json'])
    need(original['unknownGenerations']==unknown,'ORIGINAL_UNKNOWN_SET')
    old=native_tar(original['nativeExport']['path'],original['nativeExport']['sha256'],allow_empty_active=True)
    current=native_tar(export['path'],export['sha256'],allow_empty_active=True)
    states=member_states(current['inputOriginals'][INDEX])
    for generation in unknown:
        name='files/product-input01/'+generation+'.aj02'
        need(name in current['inputOriginals']and current['inputOriginals'][name]==old['inputOriginals'][name]and
             states.get(generation)=={'closed':False,'disposition':'OPEN'},'UNKNOWN_BYTES_OR_LOCATION_CHANGED')
    return {'unknownGenerations':unknown,'unchangedOriginalBytes':True,'stillCountedActive':True,
       'archiveAuthorized':False,'authorityRestorable':False,'flightAcceptance':False}

def verify_finished_capture(owner,case,proof):
    """Independent read-only replay of final closure, no helper or proof writes."""
    from .product_native09 import verify_input_tar
    need(type(proof)is dict and proof.get('format')=='aeris-g3-interrupted-native-originals'and
         proof.get('candidateSHA256')==owner.digest and proof.get('context')==case['context']and
         proof.get('completeG3NativeClosure')is True and proof.get('authorityRestorable')is False and
         proof.get('flightAcceptance')is False and proof.get('archiveAuthorized')is False,'FINAL_NATIVE_PROOF_SCOPE')
    capture=case['g3NativeCapture'];checkpoint=case.get('storageAnchorRC02')or case['g3StorageCheckpoint']
    pins=owner.manifest['productInputClosure']['pins'];store=case['device'].store.root
    previous=verify_capture(case['root'],store,capture,candidate=owner.digest,native=owner.manifest['native'],context=case['context'],
      checkpoint=checkpoint,helper_source_sha=pins['planning/betasimrc02/g3live/native/AndroidG3Native.java'],
      helper_build_sha=pins['planning/betasimrc02/g3live/native/helper-build.json'])
    need(previous['unknownHasPendingIntent']is False and previous['unknownGenerations']==proof['unknownGenerations'],'FINAL_ORIGINAL_UNKNOWN_STATE')
    observation,snapshot,ack,raw=_native_observation(store,proof['currentNativeObservationRef'],owner.manifest['native'])
    validate_native_dto(snapshot,ack,source=owner.manifest['native']['sourceSHA256'],pid=snapshot['pid'],nonce=snapshot['requestNonce'],protocol_sha=owner.manifest['native'].get('productProtocolSHA256'))
    need(observation['readonly']is True and observation['authorityGranted']is False and
         observation['actualPID']==snapshot['pid']and observation['sourceSHA256']==owner.manifest['native']['sourceSHA256']and
         observation['APKSHA256']==owner.manifest['native']['APK_SHA256']and ack['sha256']==sha(raw)and ack['bytes']==len(raw)and
         ack['pid']==snapshot['pid']and ack['processEpoch']==snapshot['processEpoch']and ack['requestNonce']==snapshot['requestNonce'],'FINAL_CURRENT_ORIGINAL_STATUS_ACK')
    old=capture['binding'];need(snapshot['pid']!=old['pid']and snapshot['processEpoch']!=old['processEpoch']and
         snapshot['input']['producerKeyId']!=old['producerKeyId']and snapshot['processEpoch']==proof['currentProcessEpoch'],'FINAL_FRESH_CURRENT_IDENTITY')
    need(snapshot['input']['closed']is True and snapshot['input']['configured']is False and snapshot['input']['pending']is False and
         snapshot['input']['failed']is False and snapshot['input']['workerTerminated']is True,'FINAL_CURRENT_HEALTHY_CLOSED')
    stop,_,args,_=command(store,proof['finalStopRef']);need(args==['am','force-stop',owner.manifest['native']['package']]and observation['hostReceivedNs']<=stop['startedHostNs'],'FINAL_STOP_ORIGINAL')
    from .application09 import COLD_ABSENCE_SCRIPT
    for ref in(proof['finalColdBeforeRef'],proof['finalColdAfterRef']):
        row,_,args,data=command(store,ref)
        need(args==['sh','-c',COLD_ABSENCE_SCRIPT]and data==b'ABSENT\n'and stop['endedHostNs']<=row['startedHostNs'],'FINAL_COLD_ORIGINAL')
    original_old=json.loads(read_ref(store,capture['oldSnapshotRef']),object_pairs_hook=unique)
    export=proof['nativeExport'];tar_ref=file_ref(export['path'],case['root']);need(tar_ref==proof['nativeTARRef'],'FINAL_TAR_REF')
    journal=verify_input_tar(export,snapshot,[original_old])
    current=native_tar(export['path'],export['sha256'],allow_empty_active=True)
    prior=native_tar(previous['nativeExport']['path'],previous['nativeExport']['sha256'],allow_empty_active=True)
    need(current['inputOriginals'][INDEX].startswith(prior['inputOriginals'][INDEX]),'FINAL_PRIOR_REGISTRY_PREFIX')
    for name,data in prior['inputOriginals'].items():
        if name!=INDEX:need(current['inputOriginals'].get(name)==data,'FINAL_PRIOR_NATIVE_BYTES:'+name)
    generation=snapshot['input']['journal']['generation']
    final=_strict(current,{**checkpoint,'registryHead':previous['registryHead']},owner.digest,(generation,))
    expected={**previous['counters'],'reservedGenerations':previous['counters']['reservedGenerations']+1,
      'committedGenerations':previous['counters']['committedGenerations']+1}
    need(final['counters']==expected==proof['counters']and final['registryHead']==proof['registryHead'],'FINAL_COUNTERS_AND_REGISTRY_HEAD')
    states=member_states(current['inputOriginals'][INDEX])
    for g in previous['unknownGenerations']:need(states.get(g)=={'closed':False,'disposition':'OPEN'},'FINAL_UNKNOWN_STAYS_OPEN')
    need(proof['allSelectedGenerationsClosed']==journal['allSelectedGenerationsClosed']and
         proof['closedGenerations']==list(dict.fromkeys([*previous['closedGenerations'],generation])),'FINAL_NO_EXTRA_CLOSED_CREDIT')
    return {'status':'G3_FINAL_NATIVE_ORIGINALS_REPLAYED_NOT_FLIGHT','registryHead':final['registryHead'],
      'counters':final['counters'],'unknownGenerations':previous['unknownGenerations'],
      'nativeTARSHA256':export['sha256'],'authorityRestorable':False,'archiveAuthorized':False,'flightAcceptance':False}
