"""Read-only inventory and exact-byte restoration planning. Never restores files."""
from pathlib import Path
from collections import defaultdict,Counter
import datetime,hashlib,json,os,stat,subprocess,sys,time

R=Path(__file__).resolve().parents[2];E=R/'evidence/workspace-review07'
def enc(v):return(json.dumps(v,indent=2,ensure_ascii=False)+'\n').encode()
def digest(p):
    h=hashlib.sha256()
    with p.open('rb')as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
def git(*args):return subprocess.check_output(['git',*args],cwd=R)
def run():
    E.mkdir(exist_ok=True);need=lambda v,n:None if v else (_ for _ in()).throw(ValueError(n))
    head=git('rev-parse','HEAD').decode().strip();index_before=hashlib.sha256((R/'.git/index').read_bytes()).hexdigest();status_raw=git('status','--porcelain=v1','-z','--untracked-files=all');status=[{'status':s[:2].decode(),'path':s[3:].decode()}for s in status_raw.split(b'\0')if s]
    missing_git=[v['path']for v in status if v['status']==' D'];modified=[v['path']for v in status if v['status']==' M'];untracked=[v['path']for v in status if v['status']=='??'];tracked={}
    for item in git('ls-tree','-rz','--full-tree','HEAD').split(b'\0'):
        if not item:continue
        left,name=item.split(b'\t',1);mode,kind,oid=left.decode().split();tracked[name.decode()]={'mode':mode,'kind':kind,'oid':oid}
    claims=defaultdict(dict);manifest_checks=[];links={}
    bases=json.loads((R/'evidence/product-milestones/protected-manifests.json').read_bytes())
    for name,h in bases.items():
        p=R/name;valid=p.is_file()and not p.is_symlink()and digest(p)==h;manifest_checks.append({'path':name,'sha256':h,'matched':valid});need(valid,'PINNED_MANIFEST_CHANGED:'+name);v=json.loads(p.read_bytes())
        for n,value in v.get('files',{}).items():
            value=value if isinstance(value,str)else value.get('sha256')
            if isinstance(value,str)and len(value)==64:claims[n].setdefault(value,[]).append(name)
        for n,t in v.get('symbolicLinkTargets',{}).items():links[n]=t
    expected={n:next(iter(v))for n,v in claims.items()if len(v)==1};conflicts={n:v for n,v in claims.items()if len(v)>1};missing_protected=[];alias=[]
    for n,h in expected.items():
        p=R/n
        if p.is_symlink():alias.append(n)
        elif not p.is_file():missing_protected.append(n)
    print(json.dumps({'phase':'inventory','gitMissing':len(missing_git),'protectedMissing':len(missing_protected),'protectedPaths':len(expected)}),flush=True)
    cache={};source_by_sha={};head_objects={};target_rows={};object_reads=0
    proc=subprocess.Popen(['git','cat-file','--batch'],cwd=R,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    def blob(oid):
        nonlocal object_reads
        if oid in head_objects:return head_objects[oid]
        proc.stdin.write((oid+'\n').encode());proc.stdin.flush();line=proc.stdout.readline().decode().strip().split();need(len(line)==3 and line[0]==oid and line[1]=='blob','EXACT_GIT_BLOB:'+oid);size=int(line[2]);h=hashlib.sha256();bhash=hashlib.sha1(('blob '+str(size)+'\0').encode());remaining=size
        while remaining:
            raw=proc.stdout.read(min(1024*1024,remaining));need(bool(raw),'TRUNCATED_GIT_BLOB');h.update(raw);bhash.update(raw);remaining-=len(raw)
        need(proc.stdout.read(1)==b'\n'and bhash.hexdigest()==oid,'GIT_BLOB_OBJECT_ID');row={'kind':'GIT_OBJECT','gitBlobSHA1':oid,'sha256':h.hexdigest(),'bytes':size,'sourceHEAD':head};head_objects[oid]=row;object_reads+=1;source_by_sha.setdefault(h.hexdigest(),row);return row
    try:
        for name in missing_git:
            t=tracked[name];need(t['kind']=='blob'and t['mode']in('100644','100755'),'REGULAR_TRACKED_TARGET');b=blob(t['oid']);h=expected.get(name);conflict=h is not None and h!=b['sha256'];target_rows[name]={'target':name,'trackedMissing':True,'mode':int(t['mode'],8)&0o777,'sha256':h or b['sha256'],'gitExpectedSHA256':b['sha256'],'authorityConflict':conflict,'protectedManifests':claims.get(name,{}),'source':None if conflict else b,'restorationPerformed':False}
        for name in missing_protected:
            target_rows.setdefault(name,{'target':name,'trackedMissing':False,'sha256':expected[name],'protectedManifests':claims[name],'authorityConflict':False,'source':source_by_sha.get(expected[name]),'restorationPerformed':False})
        need_sha={r['sha256']for r in target_rows.values()if r['source']is None and not r['authorityConflict']};by_sha=defaultdict(list)
        for n,h in expected.items():
            if h in need_sha and n not in target_rows:by_sha[h].append(n)
        read_bytes=0
        for h,names in by_sha.items():
            for name in sorted(names,key=lambda n:(n.startswith('.local/'),len(n))):
                p=R/name
                if not p.is_file()or p.is_symlink():continue
                s=p.stat();key=(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns)
                if key not in cache:cache[key]=digest(p);read_bytes+=s.st_size
                if cache[key]==h:
                    source_by_sha[h]={'kind':'FILE','path':str(p.absolute()),'sha256':h,'bytes':s.st_size,'device':s.st_dev,'inode':s.st_ino,'mode':stat.S_IMODE(s.st_mode)};break
        for r in target_rows.values():
            if r['source']is None and not r['authorityConflict']:r['source']=source_by_sha.get(r['sha256'])
        print(json.dumps({'phase':'direct_sources','targets':len(target_rows),'resolved':sum(r['source']is not None for r in target_rows.values()),'missingSHAs':len({r['sha256']for r in target_rows.values()if r['source']is None})}),flush=True)
        # Read exact same-basename Git objects from HEAD, without writing a checkout.
        unresolved={r['sha256']for r in target_rows.values()if r['source']is None};names={Path(r['target']).name for r in target_rows.values()if r['source']is None}
        for name,t in tracked.items():
            if t['kind']=='blob'and Path(name).name in names:blob(t['oid'])
        for r in target_rows.values():
            if r['source']is None and not r['authorityConflict']:r['source']=source_by_sha.get(r['sha256'])
    finally:
        proc.stdin.close();need(proc.wait()==0,'GIT_BATCH_EXIT');err=proc.stderr.read();need(not err,'GIT_BATCH_STDERR');proc.stdout.close();proc.stderr.close()
    for r in target_rows.values():
        r['restorationReady']=r['source']is not None and not r['authorityConflict']and not(R/r['target']).exists()and not(R/r['target']).is_symlink()
    mods=[]
    stage=R/'planning/betaandroid01/runtime/source/aeris_runtime'
    for n in modified:
        raw=(R/n).read_bytes();peer=stage/Path(n).relative_to('planning/betarc01/active/source/aeris_runtime')if n.startswith('planning/betarc01/active/source/aeris_runtime/')else None
        mods.append({'path':n,'currentSHA256':hashlib.sha256(raw).hexdigest(),'HEADGitBlobSHA1':tracked[n]['oid'],'bytes':len(raw),'sameAsCommittedIsolatedRuntime':peer.is_file()and peer.read_bytes()==raw if peer else None,'classification':'ROADMAP_LINK'if n=='docs/ROADMAP.md'else'HISTORICAL_ACTIVE_RUNTIME_WORKSPACE_NOT_CURRENT_CANDIDATE','autoCommitOrRevert':False})
    untracked_rows=[{'path':n,'bytes':(R/n).stat().st_size,'sha256':digest(R/n),'classification':'AUTO_SURVEY'if n.startswith('pilot/autosurvey01/')else'COMPLETION_REPORT'if n.startswith('delivery/')else'HISTORICAL_RESEARCH_AND_RUNTIME_PREPARATION','autoDeleteOrCommit':False}for n in untracked if(R/n).is_file()and not(R/n).is_symlink()]
    rows=sorted(target_rows.values(),key=lambda r:r['target']);snapshot={'format':'aeris-workspace-review07-readonly','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'HEAD':head,'status':status,'manifestChecks':manifest_checks,'protectedExpectedPathCount':len(expected),'protectedMissingCount':len(missing_protected),'protectedSHAConflicts':conflicts,'unexpectedAliases':alias,'symlinkChecks':[{'path':n,'expectedTarget':t,'matches':(R/n).is_symlink()and os.readlink(R/n)==t}for n,t in links.items()],'missingTrackedCount':len(missing_git),'modified':mods,'untracked':untracked_rows,'uniqueGitBlobsRead':object_reads,'directFileBytesRead':read_bytes,'scope':'PRESENCE_ALL_PINNED_PATHS_CONTENT_VERIFICATION_OF_DONORS_NOT_HASH_REPLAY_OF_EVERY_EXISTING_PROTECTED_FILE','AndroidStarted':False,'ENDUREWrites':[],'restorationPerformed':False,'gitIndexUnchanged':hashlib.sha256((R/'.git/index').read_bytes()).hexdigest()==index_before}
    (E/'inventory01.json').open('xb').write(enc(snapshot));plan={'format':'aeris-exact-byte-restoration-plan','version':1,'originalHEAD':head,'preparedNotAuthorizedForExecution':True,'restorationPerformed':False,'rows':rows,'summary':{'targets':len(rows),'ready':sum(r['restorationReady']for r in rows),'unresolved':sum(r['source']is None for r in rows),'authorityConflicts':sum(r['authorityConflict']for r in rows),'logicalReadyBytes':sum(r['source']['bytes']for r in rows if r['restorationReady'])},'executionRequirements':['Explicit target-list restoration authorization','Revalidate source bytes, target absence, HEAD/index and disk floor immediately before writing','Exclusive no-overwrite creation; verify SHA256, Git blob when applicable, mode and durable publication','Keep original receipts and all old files; no deletion commit or continuity claim']};(E/'restoration-plan01.json').open('xb').write(enc(plan));print(json.dumps(plan['summary']),flush=True)
if __name__=='__main__':run()
