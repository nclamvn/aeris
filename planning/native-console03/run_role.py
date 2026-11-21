"""One source-qualified role, explicitly chosen; original supervisor repeats all real guards."""
from pathlib import Path
import json,os,sys,subprocess,time
A=Path(__file__).resolve().parent;R=A.parents[1];lock=json.loads((A/'release-lock.json').read_text());qa=json.loads((A/'SOURCE-QUALIFICATION.json').read_text());role=sys.argv[1]
assert qa['candidateSHA256']==lock['candidateSHA256']and qa['readyForAdmission']is True
assert role in[r[0]for r in lock['roles']]
screen=json.loads((A/'admission-r1.stdout').read_text());assert screen['candidateSHA256']==lock['candidateSHA256']and screen['actorStarted']is False and screen['registryPublished']is False and all(screen['host']['admission'].values())
assert not(A/(role+'-execute.json')).exists()
argv=[sys.executable,'-I','-S','-B',str(R/lock['supervisor']['path']),'--role',role,'--sha256',lock['candidateSHA256'],'--supervisor-sha',lock['supervisor']['sha256'],'--execute',*sys.argv[2:]]
(A/(role+'-execute.json')).write_text(json.dumps({'status':'STARTED_NOT_ACCEPTANCE','argv':argv,'startedHostNs':time.monotonic_ns(),'automaticRetry':False},indent=2)+'\n')
with(A/(role+'-controller.stdout')).open('xb')as out,(A/(role+'-controller.stderr')).open('xb')as err:p=subprocess.run(argv,cwd=R,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'},stdout=out,stderr=err)
(A/(role+'-execute-result.json')).write_text(json.dumps({'processExit':p.returncode,'finishedHostNs':time.monotonic_ns(),'automaticRetry':False,'acceptance':'REQUIRES_TYPED_ORIGINAL_SOURCE_GATE_NOT_EXIT_ALONE'},indent=2)+'\n');raise SystemExit(p.returncode)
