"""Two-process usable cold source evidence, never actor authority."""
import hashlib,json,os,subprocess,sys,time
from pathlib import Path
A=Path(__file__).resolve().parent
if '--child'in sys.argv:
 from sealed_selection import selection,BASE_PATH
 import launcher
 with selection()as(base,s):
  from aeris_runtime.pipeline_contract import require_closed_contract
  from aeris_runtime.launch_namespace import retained_campaigns
  contract=require_closed_contract()
  charge=launcher.current_artifact_union(BASE_PATH.parent)
  retained=retained_campaigns()
  assert sum(r['failedOwnerRefundBytes']for r in retained)==0
  print(json.dumps({'source':{n:hashlib.sha256(v).hexdigest()for n,v in s.items()},'baseBytes':charge,'retained':retained,'contract':contract,'noActor':True},sort_keys=True))
else:
 rows=[]
 for n in range(2):
  p=subprocess.run([sys.executable,'-B',str(__file__),'--child'],cwd=A.parents[1],capture_output=True,timeout=180,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
  (A/('cold-'+str(n)+'.stderr')).write_bytes(p.stderr)
  assert p.returncode==0,p.stderr.decode()[-1800:]
  rows.append(json.loads(p.stdout))
 assert rows[0]==rows[1]
 (A/'cold-process.json').write_text(json.dumps({'status':'PASS_TWO_FRESH_PROCESS_SOURCE_NO_AUTHORITY','observations':rows,'bootIdentityBound':True,'runtimeAdmission':False},indent=2)+'\n')
 print('two cold source processes PASS')
