"""Reviewed restore679 only. Strict absence, durable copies and typed immutable aliases."""
from pathlib import Path
from contextlib import contextmanager
import datetime,hashlib,json,os,re,secrets,shutil,stat,subprocess,sys

R=Path(__file__).resolve().parents[3]
PLAN_SHA='673efe4735890f77ed92c9ee031ea621f174ffd0e6bee3557cf9deefa9ae6b0d'
POLICY_SHA='c4db7fdba286208054da3baa2b5be50ec2e98331b21668ac3d8fc9182f9f875c'
E=R/'evidence/betasim-g3-live/recheck-20261108/restore679-prep'
PLAN=E.parent/'restoration-plan02.json';POLICY=E/'mode-topology-budget01.json'
AUTH=E/'authorization01.json';AUTH_SHA='07b8982e13de2ef4696d41c8f25ceb9d91e9b9f3f103ab024c63493878b02e04'
CAP=32*2**20;AUDIT_RESERVE=16*2**20
POOL_ROOTS=('evidence/runtime-transport15/candidates','evidence/runtime-transport15-atomic-prep/candidates','evidence/betasim-integrated01/candidates','evidence/hosthealth-ipc10/candidates','evidence/hostdiag11/candidates','evidence/vidlife12/candidates','evidence/navfix13/candidates','evidence/hostisolate14/candidates','evidence/writerstage15/candidates','evidence/missionintegrated16/candidates','evidence/nativejournal17/candidates')
FLOOR=10*2**30;RESERVE=256*2**20;CHUNK=1024*1024
ENV=dict(os.environ,GIT_OPTIONAL_LOCKS='0',PYTHONDONTWRITEBYTECODE='1')
def need(v,n):
    if not v:raise ValueError(n)
def encode(v):return(json.dumps(v,sort_keys=True,ensure_ascii=False,separators=(',',':'))+'\n').encode()
def sha(p):
    h=hashlib.sha256()
    with p.open('rb')as f:
        for b in iter(lambda:f.read(CHUNK),b''):h.update(b)
    return h.hexdigest()
def git(*a):return subprocess.check_output(['git',*a],cwd=R,env=ENV)
def relative(name):
    need(type(name)is str and name and not Path(name).is_absolute()and all(p not in('','.','..')for p in name.split('/'))and '\\'not in name,'SAFE_RELATIVE_TARGET');return name.split('/')
def open_directory(path):
    path=Path(path);need(path.is_absolute()and'..'not in path.parts,'ABSOLUTE_DIRECTORY')
    fd=os.open('/',os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        for part in path.parts[1:]:
            child=os.open(part,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=fd);os.close(fd);fd=child
        return fd
    except BaseException:os.close(fd);raise
def parent_fd(repo,name):
    parts=relative(name);fd=open_directory(repo)
    try:
        for part in parts[:-1]:
            child=os.open(part,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=fd);os.close(fd);fd=child
        return fd,parts[-1]
    except BaseException:os.close(fd);raise
def absent(fd,name):
    try:os.stat(name,dir_fd=fd,follow_symlinks=False)
    except FileNotFoundError:return
    raise ValueError('LEXICAL_TARGET_EXISTS_NO_ADOPTION:'+name)
def identity(s):
    return dict(device=s.st_dev,inode=s.st_ino,bytes=s.st_size,mode=stat.S_IMODE(s.st_mode),uid=s.st_uid,mtimeNs=s.st_mtime_ns,ctimeNs=s.st_ctime_ns,links=s.st_nlink)
def payload_identity(a,b):
    return all(getattr(a,k)==getattr(b,k)for k in('st_dev','st_ino','st_size','st_uid','st_mode','st_mtime_ns'))
def live_parent(repo,target,expected):
    fd,name=parent_fd(repo,target)
    try:need((os.fstat(fd).st_dev,os.fstat(fd).st_ino)==(expected.st_dev,expected.st_ino),'LIVE_PARENT_NAMESPACE_CHANGED')
    finally:os.close(fd)
def exact_fd(fd,row):
    os.lseek(fd,0,os.SEEK_SET);h=hashlib.sha256();count=0
    while True:
        b=os.read(fd,CHUNK)
        if not b:break
        count+=len(b);h.update(b)
    need(count==row['source']['bytes']and h.hexdigest()==row['sha256'],'READBACK_EXACT_SHA_AND_SIZE')
    return count,h.hexdigest()
def space(repo,additional=0):need(shutil.disk_usage(repo).free>=FLOOR+RESERVE+additional,'DISK10GiB_PLUS_CLOSURE_AND_REMAINING_BUDGET')
@contextmanager
def source(row,repo=R):
    s=row['source'];p=None;fd=None;parent=None;before=None;completed=False;read_state={'eof':False}
    try:
        if s['kind']=='FILE':
            path=Path(s['path']);need(path.is_absolute()and path.is_relative_to(repo),'SOURCE_BOUND_TO_REPOSITORY');parent,name=parent_fd(repo,str(path.relative_to(repo)));fd=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=parent);before=os.fstat(fd);need(stat.S_ISREG(before.st_mode)and before.st_size==s['bytes'],'SOURCE_REGULAR_SIZE');need(before.st_dev==s['device']and before.st_ino==s['inode']and stat.S_IMODE(before.st_mode)==s['mode'],'SOURCE_PLAN_DEVICE_INODE_MODE')
            def read(n):return os.read(fd,n)
            source_parent=os.fstat(parent)
            def verify_namespace():
                live_parent(repo,str(path.relative_to(repo)),source_parent);leaf=os.stat(name,dir_fd=parent,follow_symlinks=False)
                need(payload_identity(before,leaf),'LIVE_SOURCE_NAMESPACE_CHANGED')
            read.verify_namespace=verify_namespace
        else:
            need(s['kind']=='GIT_OBJECT'and re.fullmatch('[a-f0-9]{40}',s['gitBlobSHA1']),'EXACT_GIT_OBJECT');p=subprocess.Popen(['git','cat-file','blob',s['gitBlobSHA1']],cwd=repo,env=ENV,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
            def read(n):
                b=p.stdout.read(n)
                if not b:read_state['eof']=True
                return b
        read.fd=fd;read.before=before;read.ownLinkDelta=0
        yield read
        if fd is not None:
            read.verify_namespace()
            after=os.fstat(fd);need(payload_identity(before,after)and after.st_nlink==before.st_nlink+read.ownLinkDelta and(read.ownLinkDelta>0 or before.st_ctime_ns==after.st_ctime_ns),'SOURCE_IDENTITY_CHANGED_DURING_READ')
        if p is not None:
            if not read_state['eof']:
                # A no-overwrite race may preserve an already-exact target
                # without consuming this owned Git reader. It is not a copy.
                if p.poll()is None:p.kill()
                p.wait()
            else:need(p.wait(timeout=10)==0 and not p.stderr.read(),'GIT_SOURCE_EXIT0_EMPTY_STDERR')
        completed=True
    finally:
        if fd is not None:os.close(fd)
        if parent is not None:os.close(parent)
        if p is not None:
            if not completed and p.poll()is None:p.kill();p.wait()
            p.stdout.close();p.stderr.close()
def stream(row,read,write=None,repo=R):
    size=row['source']['bytes'];count=0;h=hashlib.sha256();g=hashlib.sha1(('blob '+str(size)+'\0').encode())
    while True:
        b=read(min(CHUNK,size+1-count));need(type(b)is bytes,'SOURCE_BYTES')
        if not b:break
        space(repo);count+=len(b);need(count<=size,'SOURCE_GREW');h.update(b);g.update(b)
        if write is not None:
            view=memoryview(b)
            while view:
                n=write(view);need(type(n)is int and 0<n<=len(view),'POSITIVE_BOUNDED_WRITE');view=view[n:]
    need(count==size and h.hexdigest()==row['sha256']==row['source']['sha256'],'SOURCE_EXACT_SHA256_AND_SIZE')
    if row['source']['kind']=='GIT_OBJECT':need(g.hexdigest()==row['source']['gitBlobSHA1'],'SOURCE_GIT_BLOB_ID')
    return count,h.hexdigest()
def publish(repo,row,read,nonce,ordinal,*,fault=lambda stage:None,before_write=lambda:None):
    fd,name=parent_fd(repo,row['target']);temp='.codex-restore679-'+nonce+'-'+str(ordinal)+'.tmp';out=None;published=False
    try:
        absent(fd,name);directory=os.fstat(fd);before_write()
        out=os.open(temp,os.O_RDWR|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600,dir_fd=fd)
        count,h=stream(row,read,lambda b:os.write(out,b),repo);mode=row['mode'];need(type(mode)is int and mode in(0o600,0o644,0o755),'COPY_DECLARED_NONARTIFACT_MODE_ONLY')
        os.fchmod(out,mode);os.fsync(out);fact=os.fstat(out);need(fact.st_nlink==1 and fact.st_uid==os.getuid(),'NEW_INDEPENDENT_INODE');fault('before-publication')
        before_write();getattr(read,'verify_namespace',lambda:None)();live_parent(repo,row['target'],directory);stage=os.stat(temp,dir_fd=fd,follow_symlinks=False)
        need(stat.S_ISREG(stage.st_mode)and(stage.st_dev,stage.st_ino)==(fact.st_dev,fact.st_ino)and stage.st_nlink==1,'OWNED_STAGE_IDENTITY');exact_fd(out,row);absent(fd,name)
        os.link(temp,name,src_dir_fd=fd,dst_dir_fd=fd,follow_symlinks=False);published=True;os.fsync(fd);fault('after-publication')
        getattr(read,'verify_namespace',lambda:None)();live_parent(repo,row['target'],directory);saved=os.stat(name,dir_fd=fd,follow_symlinks=False)
        need((saved.st_dev,saved.st_ino)==(fact.st_dev,fact.st_ino)and saved.st_nlink==2 and stat.S_IMODE(saved.st_mode)==mode,'TARGET_COPY_IDENTITY_MODE')
        stage=os.stat(temp,dir_fd=fd,follow_symlinks=False);need((stage.st_dev,stage.st_ino)==(fact.st_dev,fact.st_ino),'OWNED_STAGE_BEFORE_UNLINK')
        os.unlink(temp,dir_fd=fd);os.fsync(fd);need(os.fstat(out).st_nlink==1,'FINAL_INDEPENDENT_COPY');exact_fd(out,row)
        return {'target':row['target'],'status':'RESTORED_EXACT_SHA_NO_OVERWRITE','method':'INDEPENDENT_COPY','sha256':h,'bytes':count,'mode':mode,'targetAfter':identity(os.fstat(out)),'independentCopy':True,'durablyPublished':True}
    except BaseException as e:e.add_note('RESTORATION_TARGET:'+row['target']+';published='+str(published)+';retainedOwnedOrConflictingStage='+temp);raise
    finally:
        if out is not None:os.close(out)
        os.close(fd)
def publish_link(repo,row,read,nonce,ordinal,*,fault=lambda stage:None,before_write=lambda:None):
    need(row['method']=='IMMUTABLE_CAS_HARDLINK'and row['artifactTyped']is True and row['mode']==0o444 and row['source']['kind']=='FILE','TYPED_IMMUTABLE_ARTIFACT_ONLY')
    need(row['donorPath']==str(Path(row['source']['path']).relative_to(repo)),'EXACT_APPROVED_DONOR')
    src,name_source=parent_fd(repo,row['donorPath']);fd,name=parent_fd(repo,row['target']);temp='.codex-restore679-'+nonce+'-'+str(ordinal)+'.link';published=False
    try:
        absent(fd,name);directory=os.fstat(fd);original=os.fstat(read.fd);need(stat.S_IMODE(original.st_mode)==0o444,'IMMUTABLE_DONOR_MODE');exact_fd(read.fd,row)
        before_write();getattr(read,'verify_namespace',lambda:None)();live_parent(repo,row['donorPath'],os.fstat(src));live_parent(repo,row['target'],directory);os.link(name_source,temp,src_dir_fd=src,dst_dir_fd=fd,follow_symlinks=False);read.ownLinkDelta+=1;os.fsync(fd);fault('after-stage')
        stage=os.stat(temp,dir_fd=fd,follow_symlinks=False);current=os.fstat(read.fd)
        need(stat.S_ISREG(stage.st_mode)and(stage.st_dev,stage.st_ino)==(original.st_dev,original.st_ino)and payload_identity(original,current)and current.st_nlink==original.st_nlink+1,'STAGED_DONOR_FD_IDENTITY')
        fault('before-publication');before_write();getattr(read,'verify_namespace',lambda:None)();live_parent(repo,row['donorPath'],os.fstat(src));live_parent(repo,row['target'],directory)
        live_source=os.stat(name_source,dir_fd=src,follow_symlinks=False);stage=os.stat(temp,dir_fd=fd,follow_symlinks=False)
        need(payload_identity(original,live_source)and payload_identity(original,stage)and stage.st_nlink==original.st_nlink+1,'SOURCE_AND_STAGE_UNCHANGED_BEFORE_PUBLICATION');exact_fd(read.fd,row);absent(fd,name)
        os.link(temp,name,src_dir_fd=fd,dst_dir_fd=fd,follow_symlinks=False);read.ownLinkDelta+=1;os.fsync(fd);fault('after-publication')
        getattr(read,'verify_namespace',lambda:None)();live_parent(repo,row['target'],directory);saved=os.stat(name,dir_fd=fd,follow_symlinks=False);stage=os.stat(temp,dir_fd=fd,follow_symlinks=False)
        need(payload_identity(original,saved)and payload_identity(original,stage)and saved.st_nlink==original.st_nlink+2,'PUBLISHED_IMMUTABLE_ALIAS_IDENTITY')
        os.unlink(temp,dir_fd=fd);read.ownLinkDelta-=1;os.fsync(fd);current=os.fstat(read.fd);need(payload_identity(original,current)and current.st_nlink==original.st_nlink+1,'DONOR_ONLY_PLANNED_LINK_DELTA');exact_fd(read.fd,row)
        return {'target':row['target'],'status':'RESTORED_EXACT_SHA_NO_OVERWRITE','method':'IMMUTABLE_CAS_HARDLINK','sha256':row['sha256'],'bytes':original.st_size,'mode':0o444,'donor':row['donorPath'],'donorBefore':identity(original),'donorAfter':identity(current),'sourceContentModeUnchanged':True,'sourceNlinkCtimeChangedByOwnLink':True,'newArtifactDataAllocated':False,'durablyPublished':True}
    except BaseException as e:e.add_note('RESTORATION_TARGET:'+row['target']+';published='+str(published)+';retainedStage='+temp+';ownDonorLinkDelta='+str(read.ownLinkDelta));raise
    finally:os.close(src);os.close(fd)
def sync_dir(path):
    fd=open_directory(path)
    try:os.fsync(fd)
    finally:os.close(fd)
def put(path,v):
    raw=encode(v);parent=open_directory(path.parent);fd=os.open(path.name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600,dir_fd=parent)
    try:
        at=0
        while at<len(raw):n=os.write(fd,raw[at:]);need(n>0,'RECEIPT_WRITE');at+=n
        os.fsync(fd);os.fsync(parent)
    finally:os.close(fd);os.close(parent)
def verified_ref(repo,ref,cache):
    key=(ref['path'],ref['sha256'],ref['bytes'])
    if key in cache:return cache[key]
    fd,name=parent_fd(repo,ref['path'])
    try:
        f=os.open(name,os.O_RDONLY|os.O_NOFOLLOW,dir_fd=fd)
        try:
            st=os.fstat(f);need(stat.S_ISREG(st.st_mode)and st.st_size==ref['bytes']and st.st_size<=2**20,'PROOF_REF_REGULAR_SIZE');raw=b''
            while True:
                b=os.read(f,CHUNK)
                if not b:break
                raw+=b
            need(hashlib.sha256(raw).hexdigest()==ref['sha256'],'PROOF_REFERENCE_SHA');v=json.loads(raw)if Path(ref['path']).suffix=='.json'else raw
        finally:os.close(f)
    finally:os.close(fd)
    cache[key]=v;return v

def load_rows(repo,plan,policy):
    need(policy['planSHA256']==PLAN_SHA and policy.get('guardChanged')is False,'EXACT_TYPED_POLICY')
    ready=[r for r in plan['rows']if r['restorationReady']];excluded=[r for r in plan['rows']if not r['restorationReady']]
    need(len(ready)==679 and len(excluded)==1 and excluded[0]['target']=='research/gcs34/__pycache__/capture.cpython-314.pyc'and excluded[0]['source']is None,'EXACT679_AND_UNRESOLVED_PYC')
    typed={r['target']:r for r in policy['rows']};need(len(typed)==679 and set(typed)=={r['target']for r in ready},'EXACT_POLICY_SCOPE')
    result=[];cache={};heads=set()
    for row in ready:
        relative(row['target']);t=typed[row['target']];s=row['source'];need(row.get('authorityConflict')is False and row.get('overwriteAllowed')is False and t['overwriteAllowed']is False and t['sha256']==row['sha256']==s['sha256'],'NO_AUTHORITY_OR_HASH_CONFLICT')
        need(type(t['mode'])is int and t['mode']in(0o600,0o644,0o755,0o444),'TYPED_ALLOWED_MODE')
        if row.get('mode')is not None:need(row['mode']==t['mode'],'EXPLICIT_TARGET_MODE_CONFLICT')
        mode_proven=False;retained=False
        for proof in t['provenance']:
            v=verified_ref(repo,proof['ref'],cache)
            if 'recordedMode'in proof and proof['ref']['path'].endswith('targets-verification.json'):
                matches=[x for x in v['rows']if x['target']==row['target']and x['actualSHA256']==row['sha256']and x['expectedSHA256']==row['sha256']and x['matched']is True and x['mode']==t['mode']]
                need(len(matches)==1,'EXACT_PREVIOUS_MODE_RECEIPT');mode_proven=True
            if 'retainedName'in proof:
                need(v['retainedObjects'][proof['retainedName']]==row['sha256']==proof['retainedSHA256'],'ACTUAL_CANDIDATE_MEMBER_SHA');raw=encode(v);candidate_id=Path(proof['ref']['path']).parent.name
                need(hashlib.sha256(raw.rstrip(b'\n')).hexdigest()==candidate_id,'ORIGINAL_CANDIDATE_MANIFEST_HASH');retained=True
        if row.get('mode')is None and s.get('mode')is None:need(mode_proven,'UNDECLARED_MODE_REQUIRES_ACTUAL_PRIOR_RECEIPT')
        if t['method']=='IMMUTABLE_CAS_HARDLINK':
            need(t['artifactTyped']is True and t['mode']==0o444 and tuple(t['poolRoots'])==POOL_ROOTS and retained and s['kind']=='FILE','EXACT_TYPED36_IMMUTABLE_POLICY')
            need(any(row['target'].startswith(x+'/')for x in POOL_ROOTS)and any(t['donorPath'].startswith(x+'/')for x in POOL_ROOTS),'BOTH_NAMES_IN_CHARGED_POOLS')
            need(str(Path(s['path']).relative_to(repo))==t['donorPath'],'ONLY_APPROVED_SOURCE_DONOR')
            if '/objects/'in row['target']:need(Path(row['target']).name==row['sha256'],'CAS_OBJECT_NAME_SHA')
        else:need(t['method']=='INDEPENDENT_COPY'and t['artifactTyped']is False and t['mode']!=0o444,'INDEPENDENT_COPY_ONLY_OUTSIDE_ARTIFACT_POOLS')
        if s['kind']=='GIT_OBJECT':heads.add(s['sourceHEAD'])
        result.append({**row,**t,'source':s})
    need(len(heads)==1 and sum(r['method']=='IMMUTABLE_CAS_HARDLINK'for r in result)==36,'EXACT_HEAD_AND36_LINKS')
    return sorted(result,key=lambda r:(0 if'/objects/'in r['target']and r['method']=='IMMUTABLE_CAS_HARDLINK'else 1,r['target'])),next(iter(heads)),excluded[0]

def artifact_bytes(repo):
    sys.dont_write_bytecode=True;sys.path[:0]=[str(repo/'planning/betasimrc02/g3live/runtime/source'),str(repo)];os.environ['AERIS_REPOSITORY_ROOT']=str(repo)
    from aeris_runtime.candidate import walk_allocations
    seen=set();total=0
    for name in POOL_ROOTS:
        def visit(path,st):
            nonlocal total
            key=(st.st_dev,st.st_ino)
            if key not in seen:seen.add(key);total+=st.st_blocks*512
        walk_allocations(repo/name,visit)
    need(total<=CAP,'UNCHANGED_CUMULATIVE_ARTIFACT32M');return total

def fingerprint(path):
    fd,name=parent_fd(R,str(path.relative_to(R)))
    try:
        f=os.open(name,os.O_RDONLY|os.O_NOFOLLOW,dir_fd=fd)
        try:
            st=os.fstat(f);need(stat.S_ISREG(st.st_mode),'GATE_REGULAR_FILE');h=hashlib.sha256()
            while True:
                b=os.read(f,CHUNK)
                if not b:break
                h.update(b)
            return {'sha256':h.hexdigest(),'identity':identity(st)}
        finally:os.close(f)
    finally:os.close(fd)

def gates(expected=None):
    need(sha(PLAN)==PLAN_SHA and sha(POLICY)==POLICY_SHA and sha(AUTH)==AUTH_SHA,'PLAN_POLICY_AUTHORIZATION_BYTE_HASH');head=git('rev-parse','HEAD').decode().strip();need(not git('diff','--cached','--name-only').strip(),'INDEX_STAGED_CHANGES_REFUSED')
    value={'HEAD':head,'index':fingerprint(R/'.git/index'),'toolSHA256':sha(Path(__file__)),'repoIdentity':identity(os.stat(R,follow_symlinks=False))}
    if expected is not None:
        need(value['HEAD']==expected['HEAD']and value['index']==expected['index']and value['toolSHA256']==expected['toolSHA256']and all(value['repoIdentity'][k]==expected['repoIdentity'][k]for k in('device','inode','uid','mode')),'HEAD_INDEX_TOOL_OR_ROOT_DRIFT')
    return value

def preflight():
    plan=json.loads(PLAN.read_bytes());policy=json.loads(POLICY.read_bytes());rows,head,excluded=load_rows(R,plan,policy);bound=gates();auth=json.loads(AUTH.read_bytes());need(auth['planSHA256']==PLAN_SHA and auth['authorizedTargets']=={r['target']:r['sha256']for r in rows}and auth['unresolvedExcluded']==[excluded['target']]and auth['guardChangesAllowed']is False and auth['historicalReceiptRewriteAllowed']is False and auth['cacheRegenerationAllowed']is False,'EXACT_USER_AUTHORIZED679_SCOPE');need(bound['HEAD']==head==auth['HEAD']and bound['index']['sha256']==auth['gitIndexSHA256'],'PLAN_AUTHORIZED_HEAD_INDEX_MATCH')
    total=sum(r['source']['bytes']for r in rows if r['method']=='INDEPENDENT_COPY');space(R,total+AUDIT_RESERVE+len(rows)*8192)
    count=artifact_bytes(R);need(count+policy['artifactForecast']['directoryReserveBytes']<=CAP,'WHOLE_RESTORE_ARTIFACT_FORECAST32M')
    sources={};verified=set()
    for ordinal,row in enumerate(rows):
        fd,name=parent_fd(R,row['target'])
        try:absent(fd,name)
        finally:os.close(fd)
        s=row['source'];key=(s['kind'],s.get('path',s.get('gitBlobSHA1')),row['sha256'])
        if key not in verified:
            with source(row,R)as read:
                stream(row,read,repo=R)
                if s['kind']=='FILE':sources[s['path']]=identity(read.before)
            verified.add(key)
        if ordinal%100==0:print(json.dumps({'phase':'READONLY_SOURCE_PREFLIGHT','verifiedTargets':ordinal+1,'targets':679}),flush=True)
    for row in rows:
        fd,name=parent_fd(R,row['target'])
        try:absent(fd,name)
        finally:os.close(fd)
    gates(bound)
    return rows,policy,{'format':'aeris-restore679-reviewed-execution-plan','version':1,'status':'READY_FOR_ROOT_QA_REVIEW_NOT_EXECUTED','planSHA256':PLAN_SHA,'modeTopologySHA256':POLICY_SHA,'authorizationSHA256':AUTH_SHA,'gates':bound,'readyTargets':679,'independentCopies':643,'immutableLinks':36,'independentLogicalBytes':total,'excludedUnresolved':excluded['target'],'sourceSnapshots':sources,'artifactCurrentBytes':count,'artifactForecastUpperBytes':count+policy['artifactForecast']['directoryReserveBytes'],'floorBytes':FLOOR,'reserveBytes':RESERVE,'auditReserveBytes':AUDIT_RESERVE,'freeBytes':shutil.disk_usage(R).free,'rowPolicySHA256':hashlib.sha256(encode(rows)).hexdigest(),'noOverwriteNoExistingAdoption':True,'AndroidStarted':False,'restorePerformed':False}

def execute(approved):
    rows,policy,fresh=preflight()
    need(fresh['gates']==approved['gates']and fresh['sourceSnapshots']==approved['sourceSnapshots']and fresh['rowPolicySHA256']==approved['rowPolicySHA256']and approved['planSHA256']==PLAN_SHA and approved['modeTopologySHA256']==POLICY_SHA,'REVIEWED_PREFLIGHT_BINDINGS_DRIFT')
    attempt=E/'restore679-attempt01';attempt.mkdir(exist_ok=False);sync_dir(E);put(attempt/'authorization.json',{'planSHA256':PLAN_SHA,'modeTopologySHA256':POLICY_SHA,'approvedExecutionPlanSHA256':hashlib.sha256(encode(approved)).hexdigest(),'userAuthorization':'Restore only679ready targets exact SHA, no overwrite or history rewrite. One unresolved historicalpyc is excluded and never compiled. Root reviewed this tool and execution plan before explicit execution.','AndroidStarted':False})
    put(attempt/'preflight.json',fresh);nonce=secrets.token_hex(16);remaining=fresh['independentLogicalBytes'];state={'status':'RESTORING','restored':0,'failure':None};donors={k:dict(v['identityBefore'])for k,v in policy['immutableDonors'].items()}
    try:
        with(attempt/'rows.jsonl').open('xb',buffering=0)as journal:
            sync_dir(attempt)
            for i,row in enumerate(rows):
                def before_write():
                    gates(approved['gates']);space(R,remaining+AUDIT_RESERVE+(679-i)*8192);artifact_bytes(R)
                s=row['source']
                if row['method']=='IMMUTABLE_CAS_HARDLINK':
                    current=identity(os.stat(R/row['donorPath'],follow_symlinks=False));expected=donors[row['donorPath']]
                    need(all(current[k]==expected[k]for k in expected if k!='allocatedBytes'),'DONOR_CHANGED_OUTSIDE_OWN_LINKS')
                intent=encode({'event':'ROW_INTENT','ordinal':i+1,'target':row['target'],'sha256':row['sha256'],'mode':row['mode'],'method':row['method'],'targetBefore':'LEXICALLY_ABSENT_REQUIRED','planSHA256':PLAN_SHA});need(len(intent)<=4096,'INTENT4K_BOUND');at=0
                while at<len(intent):n=journal.write(intent[at:]);need(n>0,'INTENT_WRITE');at+=n
                os.fsync(journal.fileno())
                with source(row,R)as read:
                    if row['method']=='IMMUTABLE_CAS_HARDLINK':result=publish_link(R,row,read,nonce,i,before_write=before_write);donors[row['donorPath']]=result['donorAfter']
                    else:result=publish(R,row,read,nonce,i,before_write=before_write)
                state['lastPublishedRow']=result
                raw=encode({'event':'ROW_COMMITTED',**result,'ordinal':i+1,'planSHA256':PLAN_SHA,'HEAD':approved['gates']['HEAD']});need(len(raw)<=4096,'ROW_RECEIPT4K_BOUND');at=0
                while at<len(raw):n=journal.write(raw[at:]);need(n>0,'ROW_RECEIPT_WRITE');at+=n
                os.fsync(journal.fileno());state['restored']+=1
                if row['method']=='INDEPENDENT_COPY':remaining-=s['bytes']
                artifact_bytes(R)
                if(i+1)%50==0:print(json.dumps({'processed':i+1,'total':679}),flush=True)
        state['status']='ALL679_RESTORED_EXACT_BYTE_AND_MODE_READBACK';state['artifactAfterBytes']=artifact_bytes(R);gates(approved['gates'])
    except BaseException as error:
        state['status']='FAILED_PRESERVED_NO_AUTOMATIC_RETRY';state['failure']={'type':type(error).__name__,'message':str(error),'notes':getattr(error,'__notes__',[])};raise
    finally:
        try:state['artifactFinalObservedBytes']=artifact_bytes(R)
        except BaseException as cap_error:state['artifactFinalObservationFailure']=str(cap_error)
        state.update(planSHA256=PLAN_SHA,modeTopologySHA256=POLICY_SHA,atUTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),excludedUnresolved=approved['excludedUnresolved'],sourceDonorContentOrModeWritten=False,immutableDonorLinkMetadataExpectedToChange=True,AndroidStarted=False,AVDCreated=False,candidatePackaged=False,historyRewritten=False,automaticRetry=False,automaticRollback=False)
        put(attempt/'result.json',state);print(json.dumps(state),flush=True)

def main():
    import argparse
    p=argparse.ArgumentParser(allow_abbrev=False);p.add_argument('--prepare',action='store_true');p.add_argument('--execute',action='store_true');p.add_argument('--approved-execution-plan');p.add_argument('--approved-execution-sha');args=p.parse_args()
    need(args.prepare != args.execute,'ONE_EXPLICIT_PREPARE_OR_ROOT_REVIEWED_EXECUTE')
    if args.prepare:
        _,_,value=preflight();ordinal=1
        while(E/f'execution-plan{ordinal:02d}.json').exists():ordinal+=1
        need(ordinal<=99,'FINITE_PREPARATION_RECEIPTS');dest=E/f'execution-plan{ordinal:02d}.json';put(dest,value);print(json.dumps({'executionPlan':str(dest.relative_to(R)),'sha256':sha(dest),'restorePerformed':False}))
    else:
        need(args.approved_execution_plan and args.approved_execution_sha,'EXPLICIT_REVIEWED_EXECUTION_PLAN_REQUIRED');path=Path(args.approved_execution_plan).absolute();need(path.parent==E and re.fullmatch(r'execution-plan[0-9]{2}[.]json',path.name)is not None and sha(path)==args.approved_execution_sha and not path.is_symlink(),'EXACT_APPROVED_EXECUTION_PLAN_PATH_SHA');execute(verified_ref(R,{'path':str(path.relative_to(R)),'bytes':path.stat().st_size,'sha256':args.approved_execution_sha},{}))
if __name__=='__main__':main()
