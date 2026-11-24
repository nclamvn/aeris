"""Read-only G110 recovery contract and full-original receiver. No device calls."""
from pathlib import Path
import base64,hashlib,json,re,sys,tarfile,os
R=Path(__file__).resolve().parents[2]
os.environ.setdefault('AERIS_REPOSITORY_ROOT',str(R))
sys.path[:0]=[str(Path(os.environ['AERIS_CANDIDATE_DIR'])/'source')if os.environ.get('AERIS_CANDIDATE_DIR')else str(R/'planning/betaandroid01/runtime/source'),str(R)]
from planning.betarc01.tar_profile_h7.reader import native_tar
from aeris_runtime.domain_forensic import inspect, failure_anchor
from aeris_runtime.fresh_qualification import anchor
from aeris_runtime.status15_reader import command
from aeris_runtime.paths import PACKAGE_ROOT

GEN='bdee3859dfc841aaaa1e5e92e918e06d';INDEX='files/product-input-registry17/highwater.aj17'
AJ_PATH='files/product-input01/'+GEN+'.aj02';PROOF='files/recovery06/'+GEN+'.record'
AJ=b'AERIS_INPUT_JOURNAL_V2\n';ZERO='0'*64
KEYS=set('attempt candidate apk nativeSource tar table registrySHA registryHead generation producerBoot producerPID producerEpoch producerKey snapshot genesisAuthorization genesisHead privateUID helperSHA'.split())
HASH_FIELDS=set('candidate apk nativeSource tar table registrySHA registryHead producerKey snapshot genesisAuthorization genesisHead helperSHA'.split())
PROOF_EXTRA=set('planSHA currentBoot recoveryPID recoveryStartTicks guardDev guardIno acquireStartedNs acquiredNs firstReadNs doubleReadFinishedNs deathBasis disposition collisionStartedNs collisionFinishedNs collisionPid collisionExit'.split())
def need(v,n):
    if not v:raise ValueError('RECOVERY06_'+n)
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(v):return(json.dumps(v,sort_keys=True,separators=(',',':'))+'\n').encode()
def encode(magic,v):return(magic+'\n'+''.join(k+'\t'+v[k]+'\n'for k in sorted(v))).encode('ascii')
def parse(raw,magic,keys):
    need(type(raw)is bytes and len(raw)<=8192 and raw.startswith((magic+'\n').encode())and raw.endswith(b'\n'),'RECORD_FRAME');rows=raw.decode('ascii').splitlines();v={}
    for row in rows[1:]:
        f=row.split('\t');need(len(f)==2 and f[0]not in v,'RECORD_FIELDS');v[f[0]]=f[1]
    need(set(v)==keys and encode(magic,v)==raw,'RECORD_CANONICAL');return v
def number(x):
    need(type(x)is str and re.fullmatch('0|[1-9][0-9]{0,18}',x)and int(x)<2**63,'INTEGER');return int(x)
def plan(raw):
    v=parse(raw,'AERIS_RECOVERY06_PLAN_V1',KEYS)
    need(all(re.fullmatch('[a-f0-9]{64}',v[k])for k in HASH_FIELDS)and v['generation']==GEN and re.fullmatch('[a-f0-9]{32}',v['attempt'])and re.fullmatch('[a-f0-9]{32}',v['producerEpoch']),'PLAN_HASH_OR_GENERATION')
    need(re.fullmatch('[a-f0-9]{8}(-[a-f0-9]{4}){3}-[a-f0-9]{12}',v['producerBoot'])and 10000<=number(v['privateUID'])<=19999 and number(v['producerPID'])>0,'PLAN_PRODUCER');return v
def row(index,p,proof_sha):
    need(sha(index)==p['registrySHA']and index.endswith(b'\n')and len(index.splitlines())==4,'THREE_ORIGINAL_ROWS')
    need(index.splitlines()[-1].split(b'\t')[-1].decode()==p['registryHead'],'ORIGINAL_HEAD')
    payload='\t'.join((GEN,'0',str(len(AJ)),ZERO,'UNUSED',sha(AJ),proof_sha))
    prefix='4\t'+p['registryHead']+'\tCLOSE\t'+base64.b64encode(payload.encode()).decode()
    return(prefix+'\t'+sha(prefix.encode())+'\n').encode()
def verify_proof(raw,plan_raw):
    p=plan(plan_raw);v=parse(raw,'AERIS_RECOVERY06_PREPARED_V1',KEYS|PROOF_EXTRA)
    need(all(v[k]==value for k,value in p.items())and v['planSHA']==sha(plan_raw),'EXACT_PREPARED_PLAN')
    need(re.fullmatch('[a-f0-9]{8}(-[a-f0-9]{4}){3}-[a-f0-9]{12}',v['currentBoot'])and v['currentBoot']!=v['producerBoot']and v['deathBasis']=='NEW_KERNEL_NOT_PID_ABSENCE','INDEPENDENT_KERNEL_DEATH')
    need(v['disposition']=='UNUSED_EXTERNALLY_RECOVERED_NOT_SUCCESS'and v['collisionExit']=='3'and number(v['collisionPid'])>0 and v['collisionPid']!=v['recoveryPID']and number(v['recoveryPID'])>0 and number(v['recoveryStartTicks'])>0 and number(v['guardIno'])>0,'RECOVERY_IDENTITY')
    t={k:number(v[k])for k in ['acquireStartedNs','acquiredNs','collisionStartedNs','collisionFinishedNs','firstReadNs','doubleReadFinishedNs','guardDev']}
    need(t['acquireStartedNs']<=t['acquiredNs']<t['acquireStartedNs']+100_000_000 and t['acquiredNs']<=t['collisionStartedNs']<=t['collisionFinishedNs']<=t['doubleReadFinishedNs']<t['acquiredNs']+2_000_000_000,'FENCE_TIMING');need(t['collisionFinishedNs']<=t['firstReadNs']<=t['doubleReadFinishedNs']<t['firstReadNs']+250_000_000,'DOUBLE_READ_FRESHNESS');return v
def originals():
    """Replay source receipts, never promote the authored diagnosis to sole proof."""
    held=json.loads((PACKAGE_ROOT/'assets/recovery06-anchor.json').read_bytes())
    for name,h in held['sourcePins'].items():
        f=R/name;need(f.is_file()and not f.is_symlink()and sha(f.read_bytes())==h,'HELD_COLD_ORIGINAL:'+name)
    a=failure_anchor();fresh=anchor();scope=R/'evidence/betarc01/m2405';observed=json.loads((scope/'reports/domain-cold-forensic.json').read_bytes());ref=observed['captures'][0]
    need(observed['captures'][1]['sha256']==ref['sha256'],'TWO_CAPTURE_ORIGINALS');scan=native_tar(Path(ref['path']),ref['sha256'],allow_empty_active=True);r=inspect(Path(ref['path']),ref['sha256'],'857da3743b79556e67cd56856c777bb14086206e03432884574e23f6354e266b')
    diag=json.loads((R/'evidence/betaandroid04/g1-failure-diagnosis01.json').read_bytes());_,argv,remote,raw=command(R/'evidence/betarc01/g110/sessions/beta-rc01-fresh-native-g1/android-api',diag['originalLastCommandRef']);s=json.loads(raw);i=s['input'];j=i['journal']
    need(argv[1:3]==['-s','emulator-5582']and remote[:3]==['run-as','vn.rtr.aeris.betasim09','cat']and sha(raw)==diag['snapshotSHA256'],'G110_ORIGINAL_STATUS')
    need(s['pid']==2058 and s['processEpoch']==i['processEpoch']=='0af5c498234b44a68bdc6e6d816d90e8'and sha(base64.b64decode(i['producerPublicKeyX509Base64'],validate=True))==i['producerKeyId'],'G110_PID_EPOCH_KEY')
    need(s['package']=='vn.rtr.aeris.betasim09'and s['sourceSHA256']==fresh['nativeSourceSHA256']and s['authorityRestorable']is False and i['authorityRestorable']is False and i['configured']is False and i['pending']is False and j['generation']==GEN and j['sequence']==0 and j['bytes']==len(AJ)and j['head']==ZERO and j['pendingOutcome']is False and j['closed']is False,'G110_UNUSED_NOT_CLOSED')
    counters=r['registryProof']['counters'];need(r['journalStates']==[{'generation':GEN,'closed':False,'disposition':'OPEN'}]and counters==dict(reservedGenerations=1,committedGenerations=1,reservedRecords=0,committedRecords=0,reservedArchives=0,committedArchives=0,reservedRequests=0,committedReceipts=0)and scan['inputOriginals'][AJ_PATH]==AJ,'EXACT_COLD_UNUSED_SINGLE_GENERATION')
    return {'coldTARRef':ref,'scan':scan,'registryProof':r['registryProof'],'snapshotSHA256':sha(raw),'producer':{'boot':a['priorKernelBootUUID'],'pid':s['pid'],'epoch':i['processEpoch'],'key':i['producerKeyId']},'fresh':fresh}
def make_plan(candidate_sha,helper_sha,attempt):
    o=originals();s=o['scan'];f=o['fresh'];p=o['producer'];v={'attempt':attempt,'candidate':candidate_sha,'apk':f['APK_SHA256'],'nativeSource':f['nativeSourceSHA256'],'tar':s['tarSHA256'],'table':sha(canonical(s['files'])),'registrySHA':sha(s['inputOriginals'][INDEX]),'registryHead':o['registryProof']['registryHead'],'generation':GEN,'producerBoot':p['boot'],'producerPID':str(p['pid']),'producerEpoch':p['epoch'],'producerKey':p['key'],'snapshot':o['snapshotSHA256'],'genesisAuthorization':f['authorizationSHA256'],'genesisHead':f['registryHead'],'privateUID':str(f['privateUID']),'helperSHA':helper_sha};raw=encode('AERIS_RECOVERY06_PLAN_V1',v);plan(raw);return raw
def state(index,proof_raw,plan_raw):
    """Crash classification only. No retries, truncation or lifecycle actions."""
    p=plan(plan_raw)
    if sha(index)==p['registrySHA']:
        if proof_raw is None:return 'OPEN_ORIGINAL_PRESERVED'
        verify_proof(proof_raw,plan_raw);return 'PREPARED_OPEN_NOT_COMMITTED'
    need(proof_raw is not None,'CLOSE_WITHOUT_RECOVERY_PROOF');verify_proof(proof_raw,plan_raw)
    lines=index.splitlines(keepends=True);need(len(lines)==5 and b''.join(lines[:4]).endswith(b'\n'),'TORN_OR_EXTRA_ROW_NO_REPAIR');old=b''.join(lines[:4]);need(sha(old)==p['registrySHA']and lines[4]==row(old,p,sha(proof_raw)),'EXACT_APPEND_ONLY_RECOVERY_CLOSE');return 'RECOVERY_COMMITTED_NOT_FLIGHT'
def receive(before_path,before_sha,after_path,after_sha,plan_raw):
    from aeris_runtime.domain_forensic import verify_archive_index
    p=plan(plan_raw);before=native_tar(before_path,before_sha,allow_empty_active=True);after=native_tar(after_path,after_sha,allow_empty_active=True)
    need(before['tarSHA256']==p['tar']and sha(canonical(before['files']))==p['table']and sha(before['inputOriginals'][INDEX])==p['registrySHA']and before['inputOriginals'][AJ_PATH]==AJ,'SOURCE_TAR_PLAN')
    need(set(after['files'])==set(before['files'])|{PROOF},'EXACT_AFTER_FILE_SET')
    for name,f in before['files'].items():
        if name!=INDEX:need(after['files'][name]==f,'ORIGINAL_FILE_CHANGED:'+name)
    with tarfile.open(after_path,'r:')as t:proof=t.extractfile(PROOF).read(8193)
    need(state(after['inputOriginals'][INDEX],proof,plan_raw)=='RECOVERY_COMMITTED_NOT_FLIGHT','COMMITTED_REQUIRED');detail=verify_proof(proof,plan_raw)
    old_proof=verify_archive_index(before,p['genesisHead'],source_candidate=p['candidate'],archive_receivers={},fresh_authorization=p['genesisAuthorization']);new_proof=verify_archive_index(after,p['genesisHead'],source_candidate=p['candidate'],archive_receivers={},fresh_authorization=p['genesisAuthorization'],require_selected_closed=[GEN]);need(old_proof['counters']==new_proof['counters'],'NO_COUNTER_REFUND_OR_NEW_GENERATION')
    return {'format':'aeris-recovery06-full-original-receiver','status':'RECOVERY_CLOSE_VERIFIED_NOT_G1_NOT_FLIGHT','generation':GEN,'disposition':'UNUSED_EXTERNALLY_RECOVERED_NOT_SUCCESS','proofSHA256':sha(proof),'wholePrivateBeforeSHA256':before_sha,'wholePrivateAfterSHA256':after_sha,'registryProof':new_proof,'recoveryProof':detail,'allPriorFilesConserved':True,'allPriorRegistryBytesPreserved':True,'authorityRestorable':False,'archiveDispatched':False,'G1Acceptance':False,'flightAcceptance':False}
