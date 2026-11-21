"""Exact authorized58-path restoration. Reuses reviewed no-replace publishers.

--prepare is read-only with respect to protected originals. --execute requires
the Contractor-reviewed preflight SHA and creates one non-retryable attempt.
"""
from pathlib import Path
import argparse,datetime,hashlib,importlib.util,json,os,secrets,shutil,stat,subprocess,sys

AREA=Path(__file__).resolve().parent
ROOT=AREA.parents[2]
PLAN=AREA/'restoration-plan.json'
PLAN_SHA='e37663910c6727421daa6b2a7d1fc48ce643dcb56edf99d1f37f433a53f346d8'
BASE_PATH=ROOT/'planning/betasimrc02/g3restore/restore.py'
BASE_SHA='a9358e5970ab52249719a899a333ca637fcefaa85d55d51675f3d70c84a29786'
SEAL='planning/betasimrc02/runtime-lifecycle23/source-manifest.json'
SEAL_SHA='e4ce9099b033aa9c57e86d6cf1f4780a4155f3d7e8cfee025b6264059a100904'
FLOOR=10*2**30
RESERVE=256*2**20
CAP=40*2**20
ARTIFACT_RESERVE=6*2**20
AUDIT_RESERVE=2**20

def need(ok,code):
    if not ok:raise ValueError('RESTORE58_'+code)
def encoded(value):return(json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False)+'\n').encode()
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
need(sha(BASE_PATH)==BASE_SHA,'REVIEWED_PRIMITIVES_SHA')
spec=importlib.util.spec_from_file_location('restore58_reviewed_base',BASE_PATH)
B=importlib.util.module_from_spec(spec);spec.loader.exec_module(B)

def full_identity(st):
    return {k:getattr(st,'st_'+k)for k in('dev','ino','mode','nlink','size','blocks','mtime_ns','ctime_ns')}
def git(repo,*args):
    return subprocess.check_output(['git',*args],cwd=repo,env=dict(os.environ,GIT_OPTIONAL_LOCKS='0',PYTHONDONTWRITEBYTECODE='1')).decode().strip()
def host_space(repo,additional=0):
    need(shutil.disk_usage(repo).free>=FLOOR+RESERVE+AUDIT_RESERVE+additional,'DISK_FLOOR_PLUS_RESERVES')
def artifact_bytes(repo):
    seen=set();total=0
    def walk(fd):
        nonlocal total
        for entry in os.scandir(fd):
            s=entry.stat(follow_symlinks=False)
            need(not stat.S_ISLNK(s.st_mode),'ARTIFACT_SYMLINK')
            need(stat.S_ISREG(s.st_mode)or stat.S_ISDIR(s.st_mode),'ARTIFACT_MEMBER_TYPE')
            key=(s.st_dev,s.st_ino)
            if key not in seen:seen.add(key);total+=s.st_blocks*512
            if stat.S_ISDIR(s.st_mode):
                child=os.open(entry.name,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=fd)
                try:
                    ss=os.fstat(child);need((ss.st_dev,ss.st_ino)==key,'ARTIFACT_DIRECTORY_RACE');walk(child)
                finally:os.close(child)
    for name in B.POOL_ROOTS:
        fd=B.open_directory(repo/name)
        try:
            s=os.fstat(fd);key=(s.st_dev,s.st_ino)
            if key not in seen:seen.add(key);total+=s.st_blocks*512
            walk(fd)
        finally:os.close(fd)
    need(total+ARTIFACT_RESERVE<=CAP,'ARTIFACT40MiB_PLUS_ORIGINAL6MiB_RESERVE')
    return total

def transformed_rows(plan,repo):
    rows=[]
    for original in plan['rows']:
        source=original['source'];n=source['path'];B.relative(n);B.relative(original['target'])
        need(source['kind']=='FILE'and original['overwriteAllowed']is False,'FILE_ONLY_NO_OVERWRITE')
        link=original['method']=='TYPED_IMMUTABLE_ARTIFACT_ALIAS'
        need((link and original['mode']==0o444 and original['target'].startswith('evidence/'))or(not link and original['method']=='INDEPENDENT_COPY'and original['mode']==0o644),'EXACT_PUBLICATION_POLICY')
        if link:
            need(any(n.startswith(p+'/')and original['target'].startswith(q+'/')for p in B.POOL_ROOTS for q in B.POOL_ROOTS),'ALREADY_CHARGED_REGISTERED_ARTIFACT_ONLY')
        rows.append({**original,'method':'IMMUTABLE_CAS_HARDLINK'if link else'INDEPENDENT_COPY','artifactTyped':link,'donorPath':n,
                     'source':{'kind':'FILE','path':str(repo/n),'bytes':source['bytes'],'sha256':original['sha256'],
                               'device':original['sourceIdentity']['dev'],'inode':original['sourceIdentity']['ino'],'mode':source['mode']}})
    return rows

def inspect_source(repo,row,expected,*,own_extra_links=0):
    parent,name=B.parent_fd(repo,row['donorPath'])
    try:
        fd=os.open(name,os.O_RDONLY|os.O_NOFOLLOW,dir_fd=parent)
        try:
            s=os.fstat(fd);actual=full_identity(s)
            need(stat.S_ISREG(s.st_mode),'DONOR_REGULAR')
            fields=('dev','ino','mode','size','blocks','mtime_ns')
            need(all(actual[k]==expected[k]for k in fields),'DONOR_PAYLOAD_IDENTITY')
            need(actual['nlink']==expected['nlink']+own_extra_links,'DONOR_ONLY_OWN_LINK_DELTA')
            need(own_extra_links>0 or actual['ctime_ns']==expected['ctime_ns'],'DONOR_EXTERNAL_CTIME_CHANGE')
            B.exact_fd(fd,row)
            need(full_identity(os.fstat(fd))==actual and full_identity(os.stat(name,dir_fd=parent,follow_symlinks=False))==actual,'DONOR_STABLE_FD_AND_LEAF')
            return actual
        finally:os.close(fd)
    finally:os.close(parent)

def source_seal(repo,allowed_missing):
    need(sha(repo/SEAL)==SEAL_SHA,'ORIGINAL_SOURCE_SEAL')
    v=json.loads((repo/SEAL).read_bytes());area=repo/'planning/betasimrc02/runtime-lifecycle23'
    refs={str((area/'runtime/source'/n).relative_to(repo)):h for n,h in v['sourceSHA256'].items()}
    refs.update(v['helpers']);refs.update(v['documentationReferences'])
    refs.update(json.loads((area/'runtime/source/aeris_runtime/assets/product-input-closure.json').read_bytes())['pins'])
    for n,h in refs.items():
        p=repo/n
        if n in allowed_missing and not p.exists():continue
        need(p.is_file()and not p.is_symlink()and sha(p)==h,'SOURCE_INPUT_SHA:'+n)
    return {'paths':len(refs),'manifestSHA256':SEAL_SHA}

def cheap_gates(repo,expected=None):
    need(sha(PLAN)==PLAN_SHA and sha(BASE_PATH)==BASE_SHA and sha(repo/SEAL)==SEAL_SHA,'PLAN_TOOL_SOURCE_BINDING')
    value={'HEAD':git(repo,'rev-parse','HEAD'),'indexSHA256':sha(repo/'.git/index'),'toolSHA256':sha(Path(__file__)),'repoIdentity':full_identity(repo.stat())}
    need(not git(repo,'diff','--cached','--name-only'),'NO_STAGED_CHANGES')
    if expected is not None:
        need(all(value[k]==expected[k]for k in('HEAD','indexSHA256','toolSHA256'))and all(value['repoIdentity'][k]==expected['repoIdentity'][k]for k in('dev','ino','mode')),'HEAD_INDEX_TOOL_ROOT_DRIFT')
    return value

def preflight():
    repo=ROOT;need(sha(PLAN)==PLAN_SHA,'EXACT_AUTHORIZED_PLAN')
    plan=json.loads(PLAN.read_bytes());rows=transformed_rows(plan,repo)
    need(len(rows)==58 and len({x['target']for x in rows})==58 and sum(x['artifactTyped']for x in rows)==52,'EXACT58_WITH52_ARTIFACTS')
    need(not(AREA/'restore58-attempt01').exists(),'ATTEMPT_ALREADY_EXISTS_NO_RETRY')
    snapshots={};parents={};bound=cheap_gates(repo);copy_bytes=sum(x['source']['bytes']for x in rows if not x['artifactTyped'])
    host_space(repo,copy_bytes+len(rows)*8192)
    for row in rows:
        fd,name=B.parent_fd(repo,row['target'])
        try:B.absent(fd,name);parents[row['target']]=full_identity(os.fstat(fd))
        finally:os.close(fd)
        expected=row['sourceIdentity'];actual=inspect_source(repo,row,expected)
        if row['donorPath']in snapshots:need(snapshots[row['donorPath']]==actual,'SHARED_SOURCE_CONSISTENCY')
        snapshots[row['donorPath']]=actual
    count=artifact_bytes(repo);need(count+len(rows)*8192+ARTIFACT_RESERVE<=CAP,'FULL_RESTORATION_DIRECTORY_FORECAST')
    source=source_seal(repo,{x['target']for x in rows});cheap_gates(repo,bound)
    result={'format':'aeris-restore58-reviewed-preflight','version':1,'status':'PREPARED_NOT_EXECUTED','planSHA256':PLAN_SHA,'baseToolSHA256':BASE_SHA,'gates':bound,'sourceSnapshots':snapshots,'targetParentSnapshots':parents,'sourceSeal':source,'rowSHA256':hashlib.sha256(encoded(rows)).hexdigest(),'rows':58,'copies':6,'typedLinks':52,'copyBytes':copy_bytes,'artifactBeforeBytes':count,'artifactForecastUpperBytes':count+len(rows)*8192,'artifactCapBytes':CAP,'originalArtifactReserveBytes':ARTIFACT_RESERVE,'freeBytes':shutil.disk_usage(repo).free,'AndroidStarted':False,'restorationPerformed':False}
    return rows,result

def append_event(stream,value):
    raw=encoded(value);need(len(raw)<=8192,'AUDIT_ROW8KiB')
    view=memoryview(raw)
    while view:
        n=stream.write(view);need(type(n)is int and n>0,'AUDIT_SHORT_WRITE');view=view[n:]
    os.fsync(stream.fileno())

def execute(preflight_sha):
    approved=AREA/'preflight.json';need(sha(approved)==preflight_sha,'REVIEWED_PREFLIGHT_SHA')
    old=json.loads(approved.read_bytes());rows,fresh=preflight()
    for k in('planSHA256','baseToolSHA256','gates','sourceSnapshots','targetParentSnapshots','rowSHA256','artifactBeforeBytes'):
        need(old[k]==fresh[k],'REVIEWED_PREFLIGHT_DRIFT:'+k)
    attempt=AREA/'restore58-attempt01';attempt.mkdir(exist_ok=False);B.sync_dir(AREA)
    B.put(attempt/'authorization.json',{'format':'aeris-restore58-explicit-user-authorization','version':1,'planSHA256':PLAN_SHA,'approvedPreflightSHA256':preflight_sha,'userDecision':'Cho phép khôi phục 58 đường dẫn đúng SHA','scope':'ONLY58_ORIGINAL_SHA_NO_OVERWRITE_TYPED_ARTIFACT_ALIAS','newGuardOrCapAllowed':False,'historyRewriteAllowed':False,'authorizationKind':'CHAT_PERMISSION_RECORDED_NOT_CRYPTOGRAPHIC_RUNTIME_AUTHORITY','atUTC':now()})
    B.put(attempt/'preflight.json',fresh)
    snapshots=dict(fresh['sourceSnapshots']);state={'status':'IN_PROGRESS','restored':0,'lastPublishedRow':None,'planSHA256':PLAN_SHA,'sourceDonorPayloadWritten':False,'ownDonorLinkMetadataChangeExpected':True,'AndroidStarted':False,'candidateCreated':False,'guardsChanged':False,'automaticRetry':False,'atUTC':now()}
    nonce=secrets.token_hex(12);journal_path=attempt/'rows.jsonl';primary=None
    try:
        with journal_path.open('xb',buffering=0)as journal:
            os.fsync(journal.fileno());B.sync_dir(attempt)
            for i,row in enumerate(rows,1):
                cheap_gates(ROOT,fresh['gates']);host_space(ROOT);expected=snapshots[row['donorPath']];inspect_source(ROOT,row,expected)
                append_event(journal,{'event':'ROW_INTENT','ordinal':i,'target':row['target'],'sha256':row['sha256'],'method':row['method']})
                with B.source(row,ROOT)as read:
                    def before_write():
                        cheap_gates(ROOT,fresh['gates']);host_space(ROOT)
                        inspect_source(ROOT,row,expected,own_extra_links=read.ownLinkDelta)
                        B.live_parent(ROOT,row['target'],type('Parent',(),{'st_dev':fresh['targetParentSnapshots'][row['target']]['dev'],'st_ino':fresh['targetParentSnapshots'][row['target']]['ino']})())
                    if row['artifactTyped']:result=B.publish_link(ROOT,row,read,nonce,i,before_write=before_write)
                    else:result=B.publish(ROOT,row,read,nonce,i,before_write=before_write)
                state['lastPublishedRow']=result
                if row['artifactTyped']:
                    actual=inspect_source(ROOT,row,expected,own_extra_links=1);snapshots[row['donorPath']]=actual
                append_event(journal,{'event':'ROW_COMMITTED','ordinal':i,**result});state['restored']+=1
                artifact_bytes(ROOT)
        source_seal(ROOT,set());cheap_gates(ROOT,fresh['gates'])
        state.update(status='ALL58_RESTORED_EXACT_SHA_NO_OVERWRITE',artifactAfterBytes=artifact_bytes(ROOT),donorsAfter=snapshots)
    except BaseException as error:
        primary=error;state.update(status='FAILED_PRESERVED_NO_RETRY',failure={'type':type(error).__name__,'message':str(error),'notes':getattr(error,'__notes__',[])})
        raise
    finally:
        state['finishedAtUTC']=now()
        try:B.put(attempt/'result.json',state)
        except BaseException as secondary:
            if primary is not None:primary.add_note('RESTORE58_RESULT_PUBLISH_FAILED:'+repr(secondary))
            else:raise
        print(json.dumps(state,sort_keys=True),flush=True)

def main():
    p=argparse.ArgumentParser(allow_abbrev=False);p.add_argument('--prepare',action='store_true');p.add_argument('--execute',action='store_true');p.add_argument('--approved-preflight-sha');a=p.parse_args()
    need(a.prepare!=a.execute,'ONE_PREPARE_OR_REVIEWED_EXECUTE')
    if a.prepare:
        _,value=preflight();dest=AREA/'preflight.json';B.put(dest,value);print(json.dumps({'preflight':str(dest.relative_to(ROOT)),'sha256':sha(dest),'restorationPerformed':False}))
    else:need(a.approved_preflight_sha is not None,'CONTRACTOR_REVIEWED_PREFLIGHT_REQUIRED');execute(a.approved_preflight_sha)
if __name__=='__main__':main()
