import json,os,subprocess,sys
from pathlib import Path
A=Path(__file__).resolve().parent;R=A.parents[1];lock=json.loads((A/'release-lock.json').read_text());cases=[]
for role in('corridor','ap-reboot','integrated'):
 for entry in('supervisor','guardian'):
  if entry=='supervisor':argv=[sys.executable,'-I','-S','-B',str(R/lock['supervisor']['path']),'--role',role,'--sha256',lock['candidateSHA256'],'--supervisor-sha',lock['supervisor']['sha256']]
  else:argv=[sys.executable,'-I','-S','-B',str(A/'runtime/launcher.py'),'--candidate',str(A/'runtime/polygon-capsule.zip'),'--sha256',lock['candidateSHA256'],'--guardian-role',role,'--probe']
  p=subprocess.run(argv,cwd=R,capture_output=True,timeout=5,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
  assert p.returncode==2 and b'invalid choice'in p.stderr and not p.stdout
  cases.append({'entry':entry,'role':role,'exit':p.returncode,'refusal':'ARGPARSE_OUTSIDE_SEALED_SCOPE','pass':True})
(A/'cli-denial.json').write_text(json.dumps({'status':'PASS','cases':cases,'actorAuthorityGranted':False},indent=2)+'\n');print('CLI outside-scope denial PASS',len(cases))
