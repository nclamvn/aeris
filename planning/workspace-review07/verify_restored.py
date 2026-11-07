"""Independent readback after Plan02 restoration; no runtime or target writes."""
from pathlib import Path
from collections import defaultdict
import datetime,hashlib,json,os,stat,subprocess,sys,shutil
R=Path(__file__).resolve().parents[2];E=R/'evidence/workspace-review07/restore790-attempt01';P=E.parent
ENV=dict(os.environ,GIT_OPTIONAL_LOCKS='0',PYTHONDONTWRITEBYTECODE='1')
def put(name,v):(E/name).open('x').write(json.dumps(v,indent=2,ensure_ascii=False)+'\n')
def git(*a):return subprocess.check_output(['git',*a],cwd=R,env=ENV)
def main():
    cache={};read_bytes=0
    def digest(p):
        nonlocal read_bytes
        s=p.stat();key=(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
        if key not in cache:
            h=hashlib.sha256()
            with p.open('rb')as f:
                for raw in iter(lambda:f.read(1024*1024),b''):h.update(raw);read_bytes+=len(raw)
            after=p.stat()
            if(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)!=(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns):raise ValueError('FILE_CHANGED_WHILE_HASHING:'+str(p))
            cache[key]=h.hexdigest()
        return cache[key]
    plan=json.loads((P/'restoration-plan02.json').read_bytes());result=json.loads((E/'result.json').read_bytes());receipts=[json.loads(x)for x in(E/'rows.jsonl').read_bytes().splitlines()];assert len(receipts)==790 and len({r['target']for r in receipts})==790
    restored=[]
    for row in plan['rows']:
        p=R/row['target'];s=p.lstat();mode=row.get('mode',row['source'].get('mode',0o644));ok=stat.S_ISREG(s.st_mode)and not p.is_symlink()and s.st_nlink==1 and s.st_size==row['source']['bytes']and digest(p)==row['sha256']and stat.S_IMODE(s.st_mode)==mode
        donor_independent=True
        if row['source']['kind']=='FILE':
            ds=Path(row['source']['path']).stat();donor_independent=(s.st_dev,s.st_ino)!=(ds.st_dev,ds.st_ino)
        restored.append({'target':row['target'],'matched':ok,'expectedSHA256':row['sha256'],'actualSHA256':digest(p),'bytes':s.st_size,'mode':stat.S_IMODE(s.st_mode),'independentFromDonor':donor_independent})
    put('targets-verification.json',{'targets':790,'allMatched':all(x['matched']and x['independentFromDonor']for x in restored),'restoredCountInReceipt':result['restored'],'rows':restored});print(json.dumps({'phase':'restored_targets','matched':sum(x['matched']for x in restored),'total':790}),flush=True)
    bases=json.loads((R/'evidence/product-milestones/protected-manifests.json').read_bytes());expected={};manifest_errors=[];links={}
    for name,h in bases.items():
        p=R/name
        if not p.is_file()or digest(p)!=h:manifest_errors.append(name);continue
        v=json.loads(p.read_bytes())
        for n,h in v.get('files',{}).items():
            h=h if isinstance(h,str)else h['sha256']
            if n in expected and expected[n]!=h:raise ValueError('PROTECTED_CONFLICT:'+n)
            expected[n]=h
        links.update(v.get('symbolicLinkTargets',{}))
    missing=[];different=[];matched=0;aliases=[]
    for i,(n,h)in enumerate(expected.items()):
        p=R/n
        if not p.is_file():missing.append(n)
        elif p.is_symlink():aliases.append(n)
        else:
            actual=digest(p)
            if actual!=h:different.append({'path':n,'expectedSHA256':h,'actualSHA256':actual,'authorizedRestorationTarget':n in{r['target']for r in plan['rows']}})
            else:matched+=1
        if(i+1)%5000==0:print(json.dumps({'phase':'protected_hashes','checked':i+1,'total':len(expected),'missing':len(missing),'different':len(different),'physicalContentBytesRead':read_bytes}),flush=True)
    symlink_bad=[n for n,t in links.items()if not(R/n).is_symlink()or os.readlink(R/n)!=t]
    protected={'format':'aeris-workspace07-protected-original-sha-replay','manifestCount':len(bases),'manifestSHAErrors':manifest_errors,'expectedPaths':len(expected),'matched':matched,'missing':missing,'different':different,'unexpectedFileAliases':aliases,'symlinkMismatches':symlink_bad,'allProtectedOriginalHashesMatch':not(manifest_errors or missing or different or aliases or symlink_bad),'allMissingAuthorizedTargetsRestored':not missing};put('protected-integrity.json',protected)
    inv=json.loads((P/'inventory01.json').read_bytes());changed=[]
    for row in inv['modified']+inv['untracked']:
        p=R/row['path'];h=row.get('currentSHA256',row.get('sha256'))
        if not p.is_file()or digest(p)!=h:changed.append(row['path'])
    deleted=[n for n in git('diff','--name-only','--diff-filter=D','-z').decode().split('\0')if n];state={'HEAD':git('rev-parse','HEAD').decode().strip(),'HEADUnchanged':git('rev-parse','HEAD').decode().strip()==plan['originalHEAD'],'stagedChanges':git('diff','--cached','--name-only').decode().splitlines(),'trackedMissingPaths':deleted,'priorModifiedAndUntrackedByteChanges':changed};put('git-and-workspace.json',state)
    sys.path[:0]=[str(R/'planning/betaandroid01/runtime/source'),str(R)];os.environ['AERIS_REPOSITORY_ROOT']=str(R)
    from aeris_runtime.candidate import artifact_roots,canonical,allocated_artifact_union
    refs=0;manifests=0;bad=[]
    for root in artifact_roots(R/'evidence/nativejournal17/candidates'):
        for p in root.glob('*/candidate.json'):
            v=json.loads(p.read_bytes());manifests+=1
            if hashlib.sha256(canonical(v)).hexdigest()!=p.parent.name:bad.append({'path':str(p.relative_to(R)),'reason':'MANIFEST_HASH'})
            for field,base in [('sourceSHA256',p.parent/'source'),('retainedObjects',p.parent),('externalFrozenSHA256',R)]:
                for n,h in v.get(field,{}).items():
                    q=base/n;refs+=1
                    if not q.is_file()or q.is_symlink()or digest(q)!=h:bad.append({'path':str(q.relative_to(R)),'reason':'SOURCE_OBJECT_OR_FROZEN_INPUT_HASH'})
        for p in(root/'objects').glob('*'):
            if p.is_file():
                refs+=1
                if p.is_symlink()or digest(p)!=p.name:bad.append({'path':str(p.relative_to(R)),'reason':'CONTENT_OBJECT_HASH'})
    gate=json.loads((R/'evidence/betaandroid06/source-gate01.json').read_bytes());stage_bad=[n for n,h in gate['sourceSHA256'].items()if digest(R/'planning/betaandroid01/runtime/source'/n)!=h];candidate={'manifests':manifests,'referenceAndObjectChecks':refs,'issues':bad,'stagingRuntimeFiles':len(gate['sourceSHA256']),'stagingIssues':stage_bad,'artifactBytes':allocated_artifact_union(R/'evidence/nativejournal17/candidates'),'artifactCapBytes':24*2**20};put('candidate-integrity.json',candidate)
    endure_sets={n:json.loads((R/n).read_bytes())['files']for n in['evidence/endure20/source-manifest.json','evidence/endure20/controller-pins.json','evidence/endure27/controller-pins.json']};endure_sets['ENDURE27_HISTORICAL_STABLE_914']=json.loads((R/'evidence/endure27/preservation-before.json').read_bytes())['stable'];er={}
    for label,table in endure_sets.items():
        miss=[];diff=[];ok=0
        for n,h in table.items():
            h=h if isinstance(h,str)else h['sha256'];q=R/n
            if not q.is_file()or q.is_symlink():miss.append(n)
            elif digest(q)!=h:diff.append({'path':n,'expectedSHA256':h,'actualSHA256':digest(q)})
            else:ok+=1
        er[label]={'references':len(table),'matched':ok,'missing':miss,'different':diff}
    put('endure-integrity.json',{'sets':er,'historyRewritten':False,'campaignStarted':False,'continuousPathPresenceClaim':False,'claim':'HISTORICAL_ORIGINAL_COMPARISON_NOT_SOAK_ACCEPTANCE'})
    temps=[]
    for parent in{(R/r['target']).parent for r in plan['rows']}:temps +=[str(p.relative_to(R))for p in parent.glob('.codex-restore790-*')]
    r={'format':'aeris-restore790-final-independent-readback','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'restored':result['restored'],'targetsVerified':len(restored),'all790SHAAndModeMatched':all(x['matched']and x['independentFromDonor']for x in restored),'protectedExpectedPaths':len(expected),'protectedMatched':matched,'protectedMissing':len(missing),'protectedDifferent':len(different),'candidateManifests':manifests,'candidateReferences':refs,'candidateIssues':len(bad),'stagingRuntimeIssues':len(stage_bad),'remainingTrackedMissing':len(deleted),'priorWorkspaceChangesModifiedByRestoration':changed,'HEADUnchanged':state['HEADUnchanged'],'indexHasNoStagedChanges':not state['stagedChanges'],'temporaryFilesRemaining':temps,'diskFreeBytes':shutil.disk_usage(R).free,'physicalContentBytesRead':read_bytes,'uniqueContentIdentitiesHashed':len(cache),'AndroidStarted':False,'newSignature':False,'guardChanged':False,'historyRewritten':False,'continuousPathPresenceClaim':False};put('final-verification.json',r);print(json.dumps(r),flush=True)
if __name__=='__main__':main()
