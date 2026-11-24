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
sha=lambda b:hashlib.sha256(b).hexdigest()
def py_closure():
    return json.loads((R/'stack/tools/closure.json').read_text())['pythonClosure']
def build(out):
    out=Path(out);rt=out/'runtime';files={}
    tmp=Path(tempfile.mkdtemp())
    subprocess.run([sys.executable,'-B',str(R/'stack/tools/_resolve_chain.py'),str(R),str(tmp)],check=True,capture_output=True)
    flat=json.loads((tmp/'FLAT-MANIFEST.json').read_text())
    for n,h in flat['files'].items():
        b=(tmp/n).read_bytes();assert sha(b)==h;(rt/n).parent.mkdir(parents=True,exist_ok=True);(rt/n).write_bytes(b)
        files['runtime/'+n]={'sha256':h,'origin':'capsule-chain:'+flat['selectedCapsuleSHA256'][:12] if n in flat['overriddenFromBase']+flat['addedOverBase'] else 'base:99a987c3'}
    pol=(tmp/'capsule-policy.py').read_bytes();(rt/'capsule-policy.py').write_bytes(pol)
    files['runtime/capsule-policy.py']={'sha256':sha(pol),'origin':'capsule-chain:'+flat['selectedCapsuleSHA256'][:12]}
    for p in sorted(set(CLOSURE)|set(py_closure())):
        b=(R/p).read_bytes();(rt/p).parent.mkdir(parents=True,exist_ok=True);(rt/p).write_bytes(b);files['runtime/'+p]={'sha256':sha(b),'origin':p}
    rec=json.loads((BASE/'native-build-receipt.json').read_text());t=tarfile.open(BASE/'native-inputs.tar.gz')
    for p,h in rec['sourcePins'].items():
        b=t.extractfile(p).read();assert sha(b)==h;q=out/'android'/p.split('planning/betaandroid01/native/',1)[1]
        q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(b);files[str(q.relative_to(out))]={'sha256':h,'origin':p+' (APK 6ead6b3d input archive)'}
    for d,s in SIM_SOURCES.items():
        b=(R/s).read_bytes();(out/d).parent.mkdir(parents=True,exist_ok=True);(out/d).write_bytes(b);files[d]={'sha256':sha(b),'origin':s}
    shutil.rmtree(tmp)
    man={'format':'aeris-stack-manifest','version':1,'baseSHA256':BASE.name,'selectedCapsuleSHA256':flat['selectedCapsuleSHA256'],
         'chain':flat['chain'],'apkSHA256':rec['sha256'],'apkSourceSHA256':rec['sourceSHA256'],'counts':{'files':len(files),'runtime':sum(k.startswith('runtime/') for k in files),'android':sum(k.startswith('android/') for k in files)},
         'files':dict(sorted(files.items()))}
    (out/'MANIFEST.json').write_text(json.dumps(man,indent=1)+'\n');return man
if __name__=='__main__':
    if '--check' in sys.argv:
        d=Path(tempfile.mkdtemp());m=build(d);cur=json.loads((R/'stack/MANIFEST.json').read_text())
        drift=[k for k in set(m['files'])|set(cur['files']) if m['files'].get(k,{}).get('sha256')!=cur['files'].get(k,{}).get('sha256')]
        disk=[k for k,v in cur['files'].items() if not (R/'stack'/k).is_file() or sha((R/'stack'/k).read_bytes())!=v['sha256']]
        shutil.rmtree(d);print(json.dumps({'rebuildDrift':len(drift),'onDiskDrift':len(disk),'files':len(cur['files'])}));sys.exit(1 if drift or disk else 0)
    for sub in ('runtime','android','sim'):
        if (R/'stack'/sub).exists():shutil.rmtree(R/'stack'/sub)
    print(json.dumps(build(R/'stack')['counts']))
