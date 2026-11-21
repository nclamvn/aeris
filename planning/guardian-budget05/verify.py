import json,os,subprocess,sys,time,hashlib
from pathlib import Path
AREA=Path(__file__).resolve().parent
cases=('console-normal','console-failure','audit-normal','audit-full-failure','stage','stage-normal-drain','foreign','foreign-after-eof','console-underfunded')
rows=[]
for name in cases:
 start=time.monotonic_ns();p=subprocess.run([sys.executable,str(AREA/'test_producers.py'),name],capture_output=True,timeout=30,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
 (AREA/(name+'-final.stdout')).write_bytes(p.stdout);(AREA/(name+'-final.stderr')).write_bytes(p.stderr)
 try:value=json.loads(p.stdout)
 except Exception:value={'case':name,'pass':False,'failure':p.stderr.decode()[-5000:]}
 value.update(processExit=p.returncode,wallNs=time.monotonic_ns()-start,stdoutSHA256=hashlib.sha256(p.stdout).hexdigest(),stderrSHA256=hashlib.sha256(p.stderr).hexdigest());rows.append(value)
 print(name,'PASS'if p.returncode==0 and value.get('pass')else'FAIL',flush=True)
result={'status':'PASS_SOURCE_PRODUCER_MOCK'if all(r.get('pass')and r['processExit']==0 for r in rows)else'FAIL','provenance':'REAL_PYTHON_PIDS_FSYNC_BUDGET_LOCKS_CODEC_WITH_MOCK_INVENTORY_IDENTITY','cases':rows,'AndroidSITL':'NOT_CHECKED','candidateProduced':False,'independentReview':False}
(AREA/'verify.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
sys.exit(0 if result['status'].startswith('PASS')else 1)
