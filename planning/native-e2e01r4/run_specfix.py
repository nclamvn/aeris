"""One explicitly chosen role execution, no automatic retry or role advancement."""
from pathlib import Path
import hashlib,json,os,subprocess,sys,time
A=Path(__file__).resolve().parent;R=A.parents[1];lock=json.loads((A/'release-lock-specfix.json').read_text());role=sys.argv[1]
assert role in [r[0]for r in lock['roles']]
assert json.loads((A/'sealed-mock.json').read_text())['status']=='PASS'and json.loads((A/'scope-mock.json').read_text())['status']=='MOCK_SCOPE_AND_BUDGET_PASS_NO_AUTHORITY'and json.loads((A/'sealed-cold-reader-mock.json').read_text())['status']=='PASS_SOURCE_MOCK_NO_AUTHORITY'
screen=json.loads((A/'admission-specfix.stdout').read_text());assert screen['candidateSHA256']==lock['candidateSHA256']and screen['actorStarted']is False and screen['registryPublished']is False and all(screen['host']['admission'].values())
assert json.loads((A/'receiver-transaction-mock.json').read_text())['status']=='PASS_RECEIVER_TRANSACTION_MOCK_NO_AUTHORITY'
assert not(A/(role+'-execute.json')).exists()
argv=[sys.executable,'-I','-S','-B',str(R/lock['supervisor']['path']),'--role',role,'--sha256',lock['candidateSHA256'],'--supervisor-sha',lock['supervisor']['sha256'],'--execute',*sys.argv[2:]]
(A/(role+'-execute.json')).write_text(json.dumps({'status':'STARTED_NOT_ACCEPTANCE','argv':argv,'startedHostNs':time.monotonic_ns(),'automaticRetry':False},indent=2)+'\n')
with(A/(role+'-controller.stdout')).open('xb')as out,(A/(role+'-controller.stderr')).open('xb')as err:
 p=subprocess.run(argv,cwd=R,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'},stdout=out,stderr=err)
(A/(role+'-execute-result.json')).write_text(json.dumps({'processExit':p.returncode,'finishedHostNs':time.monotonic_ns(),'normalRoleQualification':'REQUIRES_TYPED_SOURCE_GATE_NOT_EXIT_ONLY','automaticRetry':False},indent=2)+'\n')
print('role controller exit',p.returncode,flush=True)
