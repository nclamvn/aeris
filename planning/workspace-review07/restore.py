"""Authorized Plan02 restoration. Independent copies, atomic no-replace publication."""
from pathlib import Path
from contextlib import contextmanager
import datetime,hashlib,json,os,re,secrets,shutil,stat,subprocess,sys

R=Path(__file__).resolve().parents[2]
PLAN_SHA='e3c554d476ade18d16f700a2724889d6f47de06262bea01052b404bf957ef6e2'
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
def parent_fd(repo,name):
    parts=relative(name);fd=os.open(repo,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        for part in parts[:-1]:
            child=os.open(part,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=fd);os.close(fd);fd=child
        return fd,parts[-1]
    except BaseException:os.close(fd);raise
def existing(parent,name,row):
    try:fd=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=parent)
    except FileNotFoundError:return None
    try:
        st=os.fstat(fd);need(stat.S_ISREG(st.st_mode)and st.st_nlink==1,'EXISTING_TARGET_NOT_REGULAR_SINGLE_LINK');h=hashlib.sha256();count=0
        while True:
            b=os.read(fd,CHUNK)
            if not b:break
            count+=len(b);h.update(b)
        need(count==row['source']['bytes']and h.hexdigest()==row['sha256'],'EXISTING_TARGET_CONFLICT_NO_OVERWRITE');return {'status':'ALREADY_PRESENT_EXACT_NOT_OVERWRITTEN','sha256':h.hexdigest(),'bytes':count}
    finally:os.close(fd)
def space(repo,additional=0):need(shutil.disk_usage(repo).free>=FLOOR+RESERVE+additional,'DISK10GiB_PLUS_CLOSURE_AND_REMAINING_BUDGET')
@contextmanager
def source(row,repo=R):
    s=row['source'];p=None;fd=None;parent=None;before=None;completed=False;read_state={'eof':False}
    try:
        if s['kind']=='FILE':
            path=Path(s['path']);need(path.is_absolute()and path.is_relative_to(repo),'SOURCE_BOUND_TO_REPOSITORY');parent,name=parent_fd(repo,str(path.relative_to(repo)));fd=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=parent);before=os.fstat(fd);need(stat.S_ISREG(before.st_mode)and before.st_size==s['bytes'],'SOURCE_REGULAR_SIZE')
            def read(n):return os.read(fd,n)
        else:
            need(s['kind']=='GIT_OBJECT'and re.fullmatch('[a-f0-9]{40}',s['gitBlobSHA1']),'EXACT_GIT_OBJECT');p=subprocess.Popen(['git','cat-file','blob',s['gitBlobSHA1']],cwd=repo,env=ENV,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
            def read(n):
                b=p.stdout.read(n)
                if not b:read_state['eof']=True
                return b
        yield read
        if fd is not None:
            after=os.fstat(fd);need((before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns,before.st_ctime_ns)==(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns),'SOURCE_IDENTITY_CHANGED_DURING_READ')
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
def publish(repo,row,read,nonce,ordinal,*,fault=lambda stage:None):
    fd,name=parent_fd(repo,row['target']);temp='.codex-restore790-'+nonce+'-'+str(ordinal)+'.tmp';out=None;created=False;published=False;result=None
    try:
        found=existing(fd,name,row)
        if found:return {'target':row['target'],**found}
        directory=os.fstat(fd);out=os.open(temp,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600,dir_fd=fd);created=True
        count,h=stream(row,read,lambda b:os.write(out,b),repo);mode=row.get('mode',row['source'].get('mode',0o644));need(mode in(0o600,0o644,0o755),'DECLARED_MODE_ONLY');os.fchmod(out,mode);os.fsync(out);fact=os.fstat(out);need(fact.st_nlink==1,'INDEPENDENT_NEW_FILE');fault('before-publication')
        # Link only this new independent temporary inode, never the donor inode.
        # link() fails atomically if any target appeared; rename() would overwrite.
        try:os.link(temp,name,src_dir_fd=fd,dst_dir_fd=fd,follow_symlinks=False);published=True
        except FileExistsError:
            found=existing(fd,name,row);need(found is not None,'TARGET_RACE');return {'target':row['target'],**found}
        fault('after-publication');os.unlink(temp,dir_fd=fd);created=False;os.fsync(fd)
        current,leaf=parent_fd(repo,row['target'])
        try:
            live=os.fstat(current);need((live.st_dev,live.st_ino)==(directory.st_dev,directory.st_ino),'TARGET_PARENT_NAMESPACE_CHANGED');saved=os.stat(leaf,dir_fd=current,follow_symlinks=False);need((saved.st_dev,saved.st_ino)==(fact.st_dev,fact.st_ino)and saved.st_nlink==1,'TARGET_IDENTITY_AFTER_PUBLICATION');verified=existing(current,leaf,row);need(verified is not None,'TARGET_READBACK');need(stat.S_IMODE(saved.st_mode)==mode,'TARGET_MODE')
        finally:os.close(current)
        result={'target':row['target'],'status':'RESTORED_EXACT_SHA_NO_OVERWRITE','sha256':h,'bytes':count,'mode':mode,'device':fact.st_dev,'inode':fact.st_ino,'independentCopy':True,'durablyPublished':True};return result
    except BaseException as e:
        e.add_note('RESTORATION_TARGET:'+row['target']+';published='+str(published));raise
    finally:
        if out is not None:os.close(out)
        if created:
            os.unlink(temp,dir_fd=fd);os.fsync(fd)
        os.close(fd)
def put(path,v):
    raw=encode(v);fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    try:
        at=0
        while at<len(raw):n=os.write(fd,raw[at:]);need(n>0,'RECEIPT_WRITE');at+=n
        os.fsync(fd)
    finally:os.close(fd)
    fd=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:os.fsync(fd)
    finally:os.close(fd)
def main():
    E=R/'evidence/workspace-review07';plan_path=E/'restoration-plan02.json';need(sha(plan_path)==PLAN_SHA,'EXACT_AUTHORIZED_PLAN02_SHA');plan=json.loads(plan_path.read_bytes());rows=plan['rows'];need(len(rows)==790 and len({r['target']for r in rows})==790,'EXACT790_UNIQUE_TARGETS');need(git('rev-parse','HEAD').decode().strip()==plan['originalHEAD']and not git('diff','--cached','--name-only').strip(),'HEAD_AND_INDEX_GATE');index_sha=sha(R/'.git/index');total=sum(r['source']['bytes']for r in rows);space(R,total+len(rows)*8192)
    E=E/'restore790-attempt01';E.mkdir(exist_ok=False);put(E/'authorization.json',{'atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'userAuthorization':'Cho phép khôi phục đủ 790 đường dẫn theo Plan02 bằng đúng SHA gốc, không ghi đè file đang có; kiểm lại toàn vẹn, giữ hồ sơ sự cố, source/candidate đóng băng, ENDURE và toàn bộ guard, chưa chạy Android.','planSHA256':PLAN_SHA,'onlyExceptionToFreeze':'RESTORE_ABSENT_EXACT_BYTES_AT_AUTHORIZED790_TARGETS','noOverwrite':True,'AndroidStarted':False,'guardChanged':False,'noHistoricalReceiptRewrite':True})
    verified=set();existing_exact=[];state={'status':'PREFLIGHT','restored':0,'alreadyPresentExact':0,'logicalRestoredBytes':0,'failure':None}
    try:
        for i,row in enumerate(rows):
            relative(row['target']);need(row['restorationReady']and not row['authorityConflict'],'PREPARED_ROW_READY');fd,name=parent_fd(R,row['target'])
            try:
                if existing(fd,name,row):existing_exact.append(row['target'])
            finally:os.close(fd)
            s=row['source'];key=(s['kind'],s.get('gitBlobSHA1',s.get('path')),row['sha256'])
            if key not in verified:
                with source(row)as read:stream(row,read)
                verified.add(key)
            if i%100==0:print(json.dumps({'phase':'preflight','checked':i+1,'total':790}),flush=True)
        put(E/'preflight.json',{'status':'ALL_SOURCES_REVALIDATED','targets':790,'uniqueSources':len(verified),'existingExactPreserved':existing_exact,'diskFreeBytes':shutil.disk_usage(R).free,'logicalUpperBoundBytes':total,'floorBytes':FLOOR,'closureReserveBytes':RESERVE,'HEAD':plan['originalHEAD'],'indexSHA256':index_sha})
        nonce=secrets.token_hex(8);remaining=total
        with(E/'rows.jsonl').open('xb',buffering=0)as journal:
            for i,row in enumerate(rows):
                space(R,remaining+(790-i)*8192)
                with source(row)as read:result=publish(R,row,read,nonce,i)
                raw=encode(result);at=0
                while at<len(raw):n=journal.write(raw[at:]);need(n>0,'ROW_RECEIPT_WRITE');at+=n
                os.fsync(journal.fileno());remaining-=row['source']['bytes']
                if result['status']=='RESTORED_EXACT_SHA_NO_OVERWRITE':state['restored']+=1;state['logicalRestoredBytes']+=result['bytes']
                else:state['alreadyPresentExact']+=1
                if (i+1)%100==0 or i==789:print(json.dumps({'phase':'restore','processed':i+1,**state}),flush=True)
        state['status']='ALL790_PROCESSED_EXACT_READBACK'
    except BaseException as e:
        state['status']='FAILED_PRESERVED_NO_AUTOMATIC_RETRY';state['failure']={'type':type(e).__name__,'message':str(e),'notes':getattr(e,'__notes__',[])};raise
    finally:
        state.update(planSHA256=PLAN_SHA,atUTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),HEADUnchanged=git('rev-parse','HEAD').decode().strip()==plan['originalHEAD'],gitIndexBytesUnchanged=sha(R/'.git/index')==index_sha,AndroidStarted=False,guardChanged=False,historyRewritten=False,continuousPathPresenceClaim=False,sourceDonorsModified=False)
        put(E/'result.json',state);print(json.dumps(state),flush=True)
if __name__=='__main__':main()
