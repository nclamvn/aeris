"""One actual source/host admission screen; no execute flag, registry or actors."""
from pathlib import Path
import os,sys,json,subprocess,time
A=Path(__file__).resolve().parent;R=A.parents[1]
lock=json.loads((A/'release-lock.json').read_text());qa=json.loads((A/'SOURCE-QUALIFICATION.json').read_text())
assert qa['candidateSHA256']==lock['candidateSHA256']and qa['readyForAdmission']is True and qa['actorsStarted']is False
prefix=A/'admission-r1';assert not prefix.with_suffix('.stdout').exists()
argv=[sys.executable,'-I','-S','-B',str(R/lock['supervisor']['path']),'--role','fresh-install','--sha256',lock['candidateSHA256'],'--supervisor-sha',lock['supervisor']['sha256']]
started=time.monotonic_ns()
try:p=subprocess.run(argv,cwd=R,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'},capture_output=True,timeout=90)
except subprocess.TimeoutExpired as e:
 prefix.with_suffix('.stdout').write_bytes(e.stdout or b'');prefix.with_suffix('.stderr').write_bytes(e.stderr or b'');prefix.with_suffix('.process.json').write_text(json.dumps({'status':'TIMEOUT_NO_EXECUTE_NO_RETRY','durationNs':time.monotonic_ns()-started,'argv':argv},indent=2)+'\n');raise SystemExit('SOURCE_HOST_ADMISSION_TIMEOUT')
prefix.with_suffix('.stdout').write_bytes(p.stdout);prefix.with_suffix('.stderr').write_bytes(p.stderr);prefix.with_suffix('.process.json').write_text(json.dumps({'argv':argv,'exit':p.returncode,'durationNs':time.monotonic_ns()-started,'execute':False},indent=2)+'\n');print('admission exit',p.returncode);print(p.stdout.decode()[-4000:]);print(p.stderr.decode()[-4000:]);raise SystemExit(p.returncode)
