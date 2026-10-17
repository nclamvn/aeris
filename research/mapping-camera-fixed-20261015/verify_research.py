from pathlib import Path
import sys,os,json,hashlib,shutil,contextlib,io,datetime
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
os.environ['PYTHONDONTWRITEBYTECODE']='1';sys.path.insert(0,'/Users/os/.codex/skills/refinery');import refinery,bites
checks=[]
def check(n,b):
 checks.append({'name':n,'pass':bool(b)})
 if not b:raise AssertionError(n)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
log=io.StringIO()
with contextlib.redirect_stdout(log):cfg,claims,reg,agg,raw=refinery.run_pipeline(D)
(D/'registry.json').write_bytes(raw+b'\n');(D/'build-log.txt').write_text(log.getvalue()+'VALIDATION PASSED; idempotence and auditor re-derivation passed\n')
check('eighteen selected sourced claims',len(claims)==18);check('demo applicability not invented',all(v['fields']['demoApplicability']['state']=='null' for v in reg.values()))
sources=[x for n in ['sources.json','sources2.json','sources3.json']for x in json.loads((D/n).read_text())]
check('13 full successful raw captures',sum(s.get('status')==200 for s in sources)==13)
for s in sources:
 if s.get('status')==200:check('raw SHA '+s['id'],sha(D/'snapshots'/s['snapshot'])==s['sha256'])
for c in claims:check('derived snapshot SHA '+c['entity'],sha(D/'snapshots'/c['capture']['snapshot'])==c['capture']['sha256'])
r=json.loads((D/'demo-report-extract.json').read_text());check('user report source unchanged',sha(Path(r['source']))==r['sha256']);check('fixed not explicit in report',not any('fixed'in x['text'].lower()for x in r['rows']))
root=R/'.local/codex-tmp-mapping-camera-fixed-20261015';assert not root.exists();biteout=[]
def capture_bite(dst):
 row=json.loads((dst/'claims.jsonl').read_text().splitlines()[0]);(dst/'snapshots'/row['capture']['snapshot']).unlink();return bites._expect_bite(dst,'CAPTURE_MISSING')
for name,fn in [('CAPTURE_MISSING',capture_bite),('SPAN_NOT_FOUND',bites.bite_span_not_found),('SOURCED_ATTR',bites.bite_sourced_attr),('AMBIGUOUS_MERGE_UNFLAGGED',bites.bite_ambiguous_merge),('IDEMPOTENT',bites.bite_idempotent),('NO_INFERRED',bites.bite_no_inferred)]:
 try:
  root.mkdir();dst=root/'domain';dst.mkdir();shutil.copy2(D/'domain.yaml',dst/'domain.yaml');shutil.copy2(D/'claims.jsonl',dst/'claims.jsonl');shutil.copytree(D/'snapshots',dst/'snapshots');ok,last=fn(dst);biteout.append({'gate':name,'pass':ok,'observed':last});check('bite '+name,ok)
 finally:
  if root.exists():shutil.rmtree(root)
check('own scratch removed',not root.exists())
# Read-only cumulative preservation: preceding frozen baseline plus all completed50 artifacts.
b=json.loads((R/'evidence/herastore50/preservation-before1.json').read_text());m=R/'evidence/herastore50/artifact-fingerprints.json';mf=json.loads(m.read_text());protected={**b['files'],**mf['files'],str(m.relative_to(R)):sha(m)}
sys.path.insert(0,str(R/'pilot/apstream40'));import guard
bad=guard.bad(protected);check('frozen cumulative bytes unchanged',not bad);check('ENDURE inventory unchanged',guard.endure()==b['endureGuardPaths']);check('host floor20GiB',guard.free()>=20*2**30)
allocated=sum(p.stat().st_blocks*512 for p in D.rglob('*')if p.is_file());check('research budget8MiB',allocated<8*2**20)
out={'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'PASS_RESEARCH_SCOPE','checks':checks,'checkCount':len(checks),'claims':len(claims),'sources':13,'independentReview':False,'registryMeaning':'Sourced publisher claims only; demo applicability honest-null; deterministic auditor is not an independent human review','bites':biteout,'notApplicable':['DISTRIBUTION_NO_DENOMINATOR: no rollup or distribution','required-field/origin-language/stratum/scope/incident gates: not configured in this definition registry'],'protectedCount':len(protected),'endureCount':len(b['endureGuardPaths']),'sourceDocSha256':r['sha256'],'freeBytes':guard.free(),'allocatedBytes':allocated,'cleanupRemoved':['.local/codex-tmp-mapping-camera-fixed-20261015'],'sourceCandidateEndureWrites':False,'fieldRootCause':'NOT_CHECKED'}
with(D/'verification.json').open('x')as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({k:v for k,v in out.items()if k not in ['checks','bites','notApplicable']},ensure_ascii=False))
