import json,os,subprocess,sys,time
from pathlib import Path
A=Path(__file__).resolve().parent;R=A.parents[1];lock=json.loads((A/'release-lock.json').read_text())
assert json.loads((A/'scope-mock.json').read_text())['status']=='MOCK_SCOPE_AND_BUDGET_PASS_NO_AUTHORITY'and json.loads((A/'sealed-mock.json').read_text())['status']=='PASS'
assert not(A/'admission.stdout').exists();start=time.monotonic_ns()
argv=[sys.executable,'-I','-S','-B',str(R/lock['supervisor']['path']),'--role','fresh-install','--sha256',lock['candidateSHA256'],'--supervisor-sha',lock['supervisor']['sha256']]
p=subprocess.run(argv,cwd=R,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'},capture_output=True,timeout=90)
(A/'admission.stdout').write_bytes(p.stdout);(A/'admission.stderr').write_bytes(p.stderr);(A/'admission-process.json').write_text(json.dumps({'argv':argv,'exit':p.returncode,'durationNs':time.monotonic_ns()-start,'execute':False},indent=2)+'\n')
print('admission exit',p.returncode);print(p.stdout.decode()[-1600:]);print(p.stderr.decode()[-2000:])
