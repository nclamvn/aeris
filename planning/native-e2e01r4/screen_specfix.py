import json,os,subprocess,sys,time
from pathlib import Path
A=Path(__file__).resolve().parent;R=A.parents[1];lock=json.loads((A/'release-lock-specfix.json').read_text())
assert json.loads((A/'scope-mock.json').read_text())['status']=='MOCK_SCOPE_AND_BUDGET_PASS_NO_AUTHORITY'and json.loads((A/'sealed-mock.json').read_text())['status']=='PASS'
assert not(A/'admission-specfix.stdout').exists();start=time.monotonic_ns()
argv=[sys.executable,'-I','-S','-B',str(R/lock['supervisor']['path']),'--role','fresh-install','--sha256',lock['candidateSHA256'],'--supervisor-sha',lock['supervisor']['sha256']]
try:
 p=subprocess.run(argv,cwd=R,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'},capture_output=True,timeout=90)
except subprocess.TimeoutExpired as failure:
 (A/'admission-specfix.stdout').write_bytes(failure.stdout or b'')
 (A/'admission-specfix.stderr').write_bytes(failure.stderr or b'')
 (A/'admission-specfix-process.json').write_text(json.dumps({'argv':argv,'status':'TIMEOUT_NOT_ADMISSION','limitSeconds':90,'durationNs':time.monotonic_ns()-start,'execute':False},indent=2)+'\n')
 raise SystemExit('SOURCE_ADMISSION_TIMEOUT_NO_ACTOR_RETRY')
(A/'admission-specfix.stdout').write_bytes(p.stdout);(A/'admission-specfix.stderr').write_bytes(p.stderr);(A/'admission-specfix-process.json').write_text(json.dumps({'argv':argv,'exit':p.returncode,'durationNs':time.monotonic_ns()-start,'execute':False},indent=2)+'\n')
print('admission exit',p.returncode);print(p.stdout.decode()[-1600:]);print(p.stderr.decode()[-2000:])

raise SystemExit(p.returncode)
