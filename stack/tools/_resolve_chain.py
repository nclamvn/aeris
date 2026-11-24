"""Rebuild the sealed AERIS runtime from base + capsule chain; every byte checked against capsule SHAs."""
import sys,json,hashlib,zipfile,ast,glob
from pathlib import Path
R=Path(sys.argv[1]);OUT=Path(sys.argv[2])
BASE=R/'evidence/nativejournal17/candidates/99a987c3efafb146bdd3c241787602e4b4d305ead11ce1e6a21164b9f735656d'
CHAIN=['planning/beta-clean-01/a7','planning/beta-clean-01/a8','planning/beta-clean-01/a9','planning/native-e2e01/runtime','planning/native-e2e01r1/runtime','planning/native-e2e01r2/runtime','planning/native-e2e01r3/runtime','planning/native-e2e01r4/runtime','planning/native-e2e02/runtime','planning/native-console03/runtime']
sha=lambda b:hashlib.sha256(b).hexdigest()
sys.path[:0]=[str(BASE/'source'),str(R)]
import os;os.environ.update(AERIS_REPOSITORY_ROOT=str(R),AERIS_CANDIDATE_DIR=str(BASE),AERIS_CANDIDATE_SHA256=BASE.name)
from aeris_runtime import candidate
bm=candidate.read_manifest(BASE);pins=bm['sourceSHA256'];cpins=bm['productInputClosure']['pins']
pre={}
for f in glob.glob(str(R/'planning/**/polygon_capsule.py'),recursive=True):
    try:t=ast.parse(open(f,'rb').read())
    except SyntaxError:continue
    for n in t.body:
        if isinstance(n,ast.Assign) and getattr(n.targets[0],'id','')=='PREIMAGES':
            try:
                env={};src=ast.get_source_segment(open(f).read(),n)
                areas=[x for x in t.body if isinstance(x,ast.Assign) and getattr(x.targets[0],'id','')=='AREA']
                if areas:exec(ast.get_source_segment(open(f).read(),areas[0]),env)
                exec(src,env);pre.update({k:v for k,v in env['PREIMAGES'].items()})
            except Exception:pass
def restore(rec,before):
    lines=before.splitlines(keepends=True);cur=0;out=bytearray()
    for a,b,p in rec:
        assert cur<=a<=b<=len(lines),'DELTA_RANGE';out+=b''.join(lines[cur:a]);out+=p.encode();cur=b
    out+=b''.join(lines[cur:]);return bytes(out)
parent={};log=[]
for i,d in enumerate(CHAIN):
    zp=R/d/'polygon-capsule.zip';raw=zp.read_bytes();z=zipfile.ZipFile(zp)
    m=json.loads(z.read('manifest.json'));delta=json.loads(z.read('changes.json'))
    assert m['base']==BASE.name
    if i>0:assert m['parent']==sha((R/CHAIN[i-1]/'polygon-capsule.zip').read_bytes()),'CHAIN_LINK:'+d
    standalone=set(delta)==set(m['resolved'])
    res={} if standalone else dict(parent)
    for name,edits in delta.items():
        if not standalone and name in parent:old=parent[name]
        elif name in pins:
            old=(BASE/'source'/name).read_bytes();assert sha(old)==pins[name],'BASE_DRIFT:'+name
        elif name in pre:
            old=(R/pre[name]).read_bytes();assert sha(old)==cpins[pre[name]],'PREIMAGE_DRIFT:'+name
        else:old=b''
        data=restore(edits,old);assert sha(data)==m['resolved'][name],'RESOLVED_DRIFT:%s:%s'%(d,name)
        res[name]=data
    assert {k:sha(v) for k,v in res.items()}==m['resolved'],'COMPLETE_JOIN:'+d
    log.append({'level':i,'dir':d,'mode':'standalone' if standalone else 'inherit','capsuleSHA256':sha(raw),'delta':len(delta),'resolved':len(res)});parent=res
src={n:(BASE/'source'/n).read_bytes() for n in pins}
for n,h in pins.items():assert sha(src[n])==h
over=sorted(set(parent)&set(src));added=sorted(set(parent)-set(src));src.update(parent)
for n,v in src.items():q=OUT/n;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(v)
pol=zipfile.ZipFile(R/CHAIN[-1]/'polygon-capsule.zip').read('policy.py')
man={'format':'aeris-flat-runtime','version':1,'baseSHA256':BASE.name,'selectedCapsuleSHA256':log[-1]['capsuleSHA256'],'chain':log,
 'method':'base source verified against base sourceSHA256; each capsule delta replayed in chain order; every resolved file equals that capsule manifest resolved SHA; chain links verified by parent SHA',
 'counts':{'files':len(src),'baseOnly':len(src)-len(parent),'overriddenFromBase':len(over),'addedOverBase':len(added)},
 'overriddenFromBase':over,'addedOverBase':added,'capsulePolicySHA256':sha(pol),'files':{n:sha(v) for n,v in sorted(src.items())}}
(OUT/'FLAT-MANIFEST.json').write_text(json.dumps(man,indent=1))
(OUT/'capsule-policy.py').write_bytes(pol)
print(json.dumps(man['counts']));[print(l) for l in log]
