"""Read-only rehash of protected historical bytes, manifests and candidate copies."""
from pathlib import Path
import hashlib
import json
import os
import stat
import sys

ROOT = Path(__file__).resolve().parents[2]


def main():
    cache = {}
    def sha(path):
        before = path.stat()
        key = (before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns,before.st_ctime_ns)
        if key not in cache:
            h=hashlib.sha256()
            with path.open('rb') as f:
                for raw in iter(lambda:f.read(1024*1024),b''): h.update(raw)
            after=path.stat()
            if key != (after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns):
                raise ValueError('PROTECTED_FILE_CHANGED_DURING_READ:'+str(path))
            cache[key]=h.hexdigest()
        return cache[key]
    bases=json.loads((ROOT/'evidence/product-milestones/protected-manifests.json').read_bytes())
    expected={};links={};errors=[]
    for name,digest in bases.items():
        p=ROOT/name
        if not p.is_file() or sha(p)!=digest:
            errors.append(dict(path=name,kind='MANIFEST_MISSING_OR_DRIFT'));continue
        value=json.loads(p.read_bytes())
        for n,h in value.get('files',{}).items():
            h=h if isinstance(h,str) else h['sha256']
            if n in expected and expected[n]!=h:raise ValueError('PROTECTED_CONFLICT:'+n)
            expected[n]=h
        links.update(value.get('symbolicLinkTargets',{}))
    matched=aliases=0;missing=[];different=[]
    for name,h in expected.items():
        p=ROOT/name
        if not p.is_file():missing.append(name)
        elif sha(p)!=h:different.append(dict(path=name,expectedSHA256=h,actualSHA256=sha(p)))
        else:matched+=1;aliases+=p.is_symlink()
    bad_links=[n for n,t in links.items() if not (ROOT/n).is_symlink() or os.readlink(ROOT/n)!=t]
    references=manifests=0;candidate_issues=[]
    os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT)
    sys.path[:0]=[str(ROOT/'planning/betaandroid01/runtime/source'),str(ROOT)]
    from aeris_runtime.candidate import artifact_roots
    guarded_roots=artifact_roots(ROOT/'evidence/nativejournal17/candidates')
    for p in sorted(p for root in guarded_roots for p in root.glob('*/candidate.json')):
        raw=p.read_bytes();m=json.loads(raw);canonical=json.dumps(m,sort_keys=True,separators=(',',':')).encode()
        if hashlib.sha256(canonical).hexdigest()!=p.parent.name:
            candidate_issues.append(str(p.relative_to(ROOT)));continue
        manifests+=1
        checks=[(p.parent/'source'/n,h)for n,h in m['sourceSHA256'].items()]
        checks += [(p.parent/n,h)for n,h in m['retainedObjects'].items()]
        checks += [(ROOT/n,h)for n,h in m.get('externalFrozenSHA256',{}).items()]
        for path,h in checks:
            references+=1
            if not path.is_file() or sha(path)!=h:candidate_issues.append(str(path.relative_to(ROOT)))
    for root in guarded_roots:
        for p in (root/'objects').glob('*'):
            if p.is_file():
                references+=1
                if p.is_symlink() or sha(p)!=p.name:candidate_issues.append(str(p.relative_to(ROOT)))
    # Both were explicitly recorded as existing differences before this task.
    # Still expose their hashes; do not count them as historical matches.
    prior=json.loads((ROOT/'evidence/workspace-review07/restore790-attempt01/protected-integrity.json').read_bytes())
    expected_prior={x['path']:x['actualSHA256'] for x in prior['different']}
    unexpected=[x for x in different if expected_prior.get(x['path'])!=x['actualSHA256']]
    result=dict(format='aeris-betasimrc01-historical-readonly-recheck',
                protectedPaths=len(expected),contentMatched=matched,contentMatchedThroughExistingSymlink=aliases,
                missing=missing,different=different,unexpectedDifferent=unexpected,
                explicitLinkTargets=len(links),wrongLinkTargets=bad_links,manifestErrors=errors,
                candidateManifests=manifests,candidateReferences=references,candidateIssues=candidate_issues,
                candidateScope='EXACT_ELEVEN_CUMULATIVE_GUARDED_POOLS_PLUS_CONTENT_OBJECTS',
                status='PASS_WITH_REPORTED_PREEXISTING_DOCUMENT_DIFFERENCES' if not
                  (missing or unexpected or bad_links or errors or candidate_issues) else 'FAIL',
                protectedTargetWrites=False,candidateWrites=False,ENDUREHistoryRewritten=False,
                continuousPathPresenceClaim=False,AndroidStarted=False)
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
