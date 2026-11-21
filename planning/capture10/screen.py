"""One genuine readonly supervisor admission, without --execute or new actors."""
import json,os,subprocess,sys,time
from pathlib import Path
A=Path(__file__).resolve().parent;R=A.parents[1]
lock=json.loads((A/'release-lock.json').read_bytes());assert json.loads((A/'sealed-mock.json').read_text())['status']=='PASS'
args=[sys.executable,'-I','-S','-B',str(R/lock['supervisor']['path']),'--role','fresh-install','--sha256',lock['candidateSHA256'],'--supervisor-sha',lock['supervisor']['sha256']]
assert not(A/'admission.stdout').exists();start=time.monotonic_ns()
p=subprocess.run(args,cwd=R,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'},capture_output=True,timeout=90)
(A/'admission.stdout').write_bytes(p.stdout);(A/'admission.stderr').write_bytes(p.stderr)
(A/'admission-screen.json').write_text(json.dumps({'exit':p.returncode,'durationNs':time.monotonic_ns()-start,'argv':args,'execute':False,'stdoutBytes':len(p.stdout),'stderrBytes':len(p.stderr)},indent=2)+'\n')
print('Admission exit',p.returncode);print(p.stdout.decode()[-3000:]);print(p.stderr.decode()[-3000:])
