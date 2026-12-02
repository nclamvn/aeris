"""Build stack/ (the AERIS trunk) from sealed sources, byte-identical, with a SHA manifest.

Runtime: frozen base 99a987c3 + 10-level capsule chain replayed and checked against
every capsule's resolved SHA (stack/tools/_resolve_chain.py), plus the transitive
Python closure the runtime imports from pilot/ and planning/, copied unchanged with
their module paths. Android: the 18 inputs pinned by the APK 6ead6b3d build receipt.

Usage (repo root):  python3 -B stack/tools/build_stack.py [--check]
--check rebuilds into a temp dir and compares with the committed stack/ (exit 1 on drift).
"""
import sys,os,json,hashlib,shutil,subprocess,tarfile,tempfile
from pathlib import Path
R=Path(__file__).resolve().parents[2]
BASE=R/'evidence/nativejournal17/candidates/99a987c3efafb146bdd3c241787602e4b4d305ead11ce1e6a21164b9f735656d'
CLOSURE=[  # transitive import closure of the flat runtime outside aeris_runtime/ (computed 2026-11-24)
'pilot/betaintegrated01/clock/correlation.py','pilot/betaintegrated01/control01/mavlink.py','pilot/betaintegrated01/control01/dialect.json',
'pilot/betaintegrated01/control05/bootstrap.py','pilot/betaintegrated01/runtime/ap_stage.py','pilot/betaintegrated01/runtime/physics.py',
'pilot/betaintegrated01/runtime/physics_reference.py','pilot/betaintegrated01/runtime/_sim32_kernel.cpython-314-darwin.so',
*['pilot/mission55/vendor/geographiclib/%s.py'%n for n in ('__init__','accumulator','constants','geodesic','geodesiccapability','geodesicline','geomath','polygonarea')],
]
SIM_SOURCES={'sim/kernel/kernel.c':'pilot/sim32/kernel.c'}
NODE_HOME='planning/betasimrc02/runtime-betasim25-repair02/node/'  # sealed verified-loader resolves node/* here
NODE_CAPSULE=('node/companion.mjs','node/node-fence.mjs','node/zip-ingress.mjs')
def node_closure():
    import re
    seen=set();todo=[NODE_HOME+'companion.mjs'];missing=set()
    while todo:
        f=todo.pop()
        if f in seen:continue
        seen.add(f)
        if not (R/f).is_file():missing.add(f);continue
        for m in re.findall(r"""(?:from\s*|import\s*\(\s*)['"](\.{1,2}/[^'"]+)['"]""",(R/f).read_text(errors='replace')):
            todo.append(os.path.normpath(os.path.join(os.path.dirname(f),m)))
    return sorted(seen-missing-{NODE_HOME+n.split('/',1)[1] for n in NODE_CAPSULE}),sorted(missing)
sha=lambda b:hashlib.sha256(b).hexdigest()
def py_closure():
    return json.loads((R/'stack/tools/closure.json').read_text())['pythonClosure']
def build(out):
    out=Path(out);rt=out/'runtime';files={}
    tmp=Path(tempfile.mkdtemp())
    subprocess.run([sys.executable,'-B',str(R/'stack/tools/_resolve_chain.py'),str(R),str(tmp)],check=True,capture_output=True)
    flat=json.loads((tmp/'FLAT-MANIFEST.json').read_text())
    for n,h in flat['files'].items():
        b=(tmp/n).read_bytes();assert sha(b)==h
        n2=NODE_HOME+n.split('/',1)[1] if n in NODE_CAPSULE else n
        (rt/n2).parent.mkdir(parents=True,exist_ok=True);(rt/n2).write_bytes(b);n_out=n2
        files['runtime/'+n_out]={'sha256':h,'origin':'capsule-chain:'+flat['selectedCapsuleSHA256'][:12] if n in flat['overriddenFromBase']+flat['addedOverBase'] else 'base:99a987c3'}
    pol=(tmp/'capsule-policy.py').read_bytes();(rt/'capsule-policy.py').write_bytes(pol)
    files['runtime/capsule-policy.py']={'sha256':sha(pol),'origin':'capsule-chain:'+flat['selectedCapsuleSHA256'][:12]}
    for p in sorted(set(CLOSURE)|set(py_closure())):
        b=(R/p).read_bytes();(rt/p).parent.mkdir(parents=True,exist_ok=True);(rt/p).write_bytes(b);files['runtime/'+p]={'sha256':sha(b),'origin':p}
    nodes,node_missing=node_closure()
    for p in nodes:
        b=(R/p).read_bytes();(rt/p).parent.mkdir(parents=True,exist_ok=True);(rt/p).write_bytes(b);files['runtime/'+p]={'sha256':sha(b),'origin':p+' (node companion closure)'}
    rec=json.loads((BASE/'native-build-receipt.json').read_text());t=tarfile.open(BASE/'native-inputs.tar.gz')
    for p,h in rec['sourcePins'].items():
        b=t.extractfile(p).read();assert sha(b)==h;q=out/'android'/p.split('planning/betaandroid01/native/',1)[1]
        q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(b);files[str(q.relative_to(out))]={'sha256':h,'origin':p+' (APK 6ead6b3d input archive)'}
    for d,s in SIM_SOURCES.items():
        b=(R/s).read_bytes();(out/d).parent.mkdir(parents=True,exist_ok=True);(out/d).write_bytes(b);files[d]={'sha256':sha(b),'origin':s}
    shutil.rmtree(tmp)
    man={'format':'aeris-stack-manifest','version':1,'baseSHA256':BASE.name,'selectedCapsuleSHA256':flat['selectedCapsuleSHA256'],
         'chain':flat['chain'],'apkSHA256':rec['sha256'],'apkSourceSHA256':rec['sourceSHA256'],'nodeClosureMissing':node_missing,'counts':{'files':len(files),'runtime':sum(k.startswith('runtime/') for k in files),'android':sum(k.startswith('android/') for k in files)},
         'files':dict(sorted(files.items()))}
    (out/'MANIFEST.json').write_text(json.dumps(man,indent=1)+'\n');return man
if __name__=='__main__':
    if '--check' in sys.argv:
        cur=json.loads((R/'stack/MANIFEST.json').read_text())
        sealed_sources=(BASE/'native-build-receipt.json').is_file() and (R/'planning/native-console03/runtime/polygon-capsule.zip').is_file()
        if sealed_sources:
            d=Path(tempfile.mkdtemp());m=build(d)
            drift=[k for k in set(m['files'])|set(cur['files']) if m['files'].get(k,{}).get('sha256')!=cur['files'].get(k,{}).get('sha256')]
        else:
            d=Path(tempfile.mkdtemp());drift=[]  # fresh clone: sealed sources live on the evidence host and in tag archive/pre-takeover
        led=json.loads((R/'stack/CHANGES.json').read_text()) if (R/'stack/CHANGES.json').is_file() else {'changes':{}}
        ch=led['changes'];disk=[];bad_ledger=[]
        for k,v in cur['files'].items():
            on=(R/'stack'/k).read_bytes() if (R/'stack'/k).is_file() else None
            if on is not None and sha(on)==v['sha256']:
                if k in ch:bad_ledger.append(k+':LEDGER_BUT_UNCHANGED')
                continue
            c=ch.get(k)
            if c and c.get('sealedSHA256')==v['sha256'] and on is not None and c.get('currentSHA256')==sha(on) and c.get('adr'):continue
            disk.append(k)
        for k,c in ch.items():
            if k in cur['files']:continue
            on=(R/'stack'/k).read_bytes() if (R/'stack'/k).is_file() else None
            if c.get('sealedSHA256') is not None or on is None or c.get('currentSHA256')!=sha(on) or not c.get('adr'):bad_ledger.append(k)
        shutil.rmtree(d);res={'mode':'REBUILD_FROM_SEALED_SOURCES' if sealed_sources else 'VERIFY_ONLY_SEALED_SOURCES_ABSENT','rebuildDrift':len(drift),'unrecordedChanges':disk,'ledgerErrors':bad_ledger,'sealedFiles':len(cur['files']),'recordedChanges':len(ch)}
        print(json.dumps(res));sys.exit(1 if drift or disk or bad_ledger else 0)
    if (R/'stack/CHANGES.json').is_file() and '--force' not in sys.argv:sys.exit('stack/ has recorded changes (CHANGES.json); rebuilding would overwrite them. Use --check, or --force to rebuild the sealed baseline.')
    for sub in ('runtime','android','sim'):
        if (R/'stack'/sub).exists():shutil.rmtree(R/'stack'/sub)
    print(json.dumps(build(R/'stack')['counts']))
