"""Exactly one actual non-executing admission on the existing sealed candidate."""
import json,os,subprocess,sys,time
from pathlib import Path
AREA=Path(__file__).resolve().parent;REPO=AREA.parents[1]
assert json.loads((AREA/'diagnosis.json').read_text())['status']=='DIAGNOSIS_VERIFIED_NO_SAFE_COMPLETE_OPTIMIZATION_PROVEN'
lock=json.loads((REPO/'planning/capture10/release-lock.json').read_bytes())
argv=[sys.executable,'-I','-S','-B',str(REPO/lock['supervisor']['path']),'--role','fresh-install','--sha256',lock['candidateSHA256'],'--supervisor-sha',lock['supervisor']['sha256']]
assert not(AREA/'admission.stderr').exists();start=time.monotonic_ns()
p=subprocess.run(argv,cwd=REPO,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'},capture_output=True,timeout=90)
(AREA/'admission.stdout').write_bytes(p.stdout);(AREA/'admission.stderr').write_bytes(p.stderr)
needle='A9_SOURCE_ADMISSION_REFUSED:';text=p.stderr.decode();actual=json.loads(text[text.rfind(needle)+len(needle):].strip())
assert p.returncode==1 and actual['blockers']==['SOURCE_PROFILE_REMAINING_GUARDIAN_AND_ACTIVE_PEAK']and actual['actorAuthorityGranted']is False and actual['registryPublished']is False
value={'exit':p.returncode,'argv':argv,'durationNs':time.monotonic_ns()-start,'candidateRebuilt':False,'execute':False,'attempts':1,'actual':actual,'AndroidSITL':'NOT_CHECKED_ADMISSION_REFUSED'}
(AREA/'admission.json').write_text(json.dumps(value,sort_keys=True,indent=2)+'\n');print(json.dumps({'status':actual['status'],'blockers':actual['blockers'],'locks':actual['locksHeld'],'diskFreeBytes':actual['diskFreeBytes'],'diskRequiredBytes':actual['diskRequiredBytes'],'power':actual['power'],'actorsAuthorized':False}))
