"""Bounded verify run; each case uses fresh real processes and private mock ledger."""
import hashlib,json,os,subprocess,sys,time
from pathlib import Path
AREA=Path(__file__).resolve().parent
CASES=['baseline','happy','failed-close','root-logical','root-physical','duplicate-instance','query-failed','unknown-io','underfunded','capture-init-failed','producer-killed','concurrent','foreign-companion','early-claim','two-clients']
rows=[]
for case in CASES:
 start=time.monotonic_ns();p=subprocess.run([sys.executable,str(AREA/'test_real_processes.py'),case],capture_output=True,timeout=25,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
 (AREA/(case+'.stdout')).write_bytes(p.stdout);(AREA/(case+'.stderr')).write_bytes(p.stderr)
 try:value=json.loads(p.stdout)
 except Exception:value={'pass':False,'failure':p.stderr.decode()[-5000:]}
 rows.append({'case':case,'processExit':p.returncode,'durationNs':time.monotonic_ns()-start,'stdoutSHA256':hashlib.sha256(p.stdout).hexdigest(),'stderrSHA256':hashlib.sha256(p.stderr).hexdigest(),**value})
 print(case,'PASS'if p.returncode==0 and value.get('pass')else'FAIL',flush=True)
result={'format':'aeris-evidence-writer03-verify','version':1,'scope':'REAL_PYTHON_PIDS_PIPES_PS_LEDGER_PACK_WITH_EXPLICIT_MOCK_ACTOR_BOUNDARY','android':'NOT_CHECKED','SITL':'NOT_CHECKED','candidateCreated':False,'cases':rows,'pass':all(r.get('pass')and r['processExit']==0 for r in rows)}
(AREA/'verify.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
sys.exit(0 if result['pass']else 1)
