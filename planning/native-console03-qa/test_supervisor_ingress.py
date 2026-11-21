"""Actual isolated CLI main self-pin checks, deliberately denied pre-authority.
No prepare, receive, admission, registry, C0 or runtime actor call is reached.
"""
import hashlib,json,os,subprocess,sys
from pathlib import Path
A=Path(__file__).resolve().parent;R=A.parents[1];C=R/'planning/native-console03';lock=json.loads((C/'release-lock.json').read_text());pin=lock['candidateSHA256'];sha=lock['supervisor']['sha256'];correct=R/lock['supervisor']['path'];wrong=R/'planning/betarc01/native-console03-supervisor.py'
assert correct==R/'planning/betarc01/native-console03-specfix-supervisor.py'and correct.read_bytes()==wrong.read_bytes()and correct.lstat().st_nlink==wrong.lstat().st_nlink==1 and correct.lstat().st_ino!=wrong.lstat().st_ino and hashlib.sha256(correct.read_bytes()).hexdigest()==sha
slots=('m7201','m7202','m7203','r995','m7204','r996');roots=[R/'evidence/betarc01'/s for s in slots]+[R/'evidence/betarc01/release-runtime-native-console03',R/'evidence/betarc01/reports/native-console03-ownership',R/'.local/betaintegrated01/betasim-runtime-native-console03'];assert not any(p.exists()for p in roots)
originals={str(p):hashlib.sha256(p.read_bytes()).hexdigest()for p in C.glob('admission.*')if p.is_file()};rows=[]
for label,path,candidate,code,expected in [('correct-main-selfcheck-passed-to-denial',correct,pin,sha,'A9_AUTHORITY_SHA_SCHEMA'),('wrong-original-path-refused',wrong,pin,sha,'A9_PINNED_SUPERVISOR_AND_CANDIDATE'),('wrong-candidate-sha-refused',correct,'0'*64,sha,'A9_PINNED_SUPERVISOR_AND_CANDIDATE'),('wrong-supervisor-sha-refused',correct,pin,'0'*64,'A9_PINNED_SUPERVISOR_AND_CANDIDATE')]:
 argv=[sys.executable,'-I','-S','-B',str(path),'--role','fresh-install','--sha256',candidate,'--supervisor-sha',code,'--receive','INVALID','INVALID']
 p=subprocess.run(argv,cwd=R,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'},capture_output=True,text=True,timeout=5)
 assert p.returncode!=0 and expected in p.stderr,(label,p.returncode,p.stderr)
 rows.append({'case':label,'expectedDenial':expected,'exit':p.returncode,'stderr':p.stderr,'argv':argv,'execute':False})
assert not any(p.exists()for p in roots)and originals=={str(p):hashlib.sha256(p.read_bytes()).hexdigest()for p in C.glob('admission.*')if p.is_file()}
r={'status':'PASS_ACTUAL_ISOLATED_SUPERVISOR_MAIN_SELF_PIN_AND_DENIALS','candidateSHA256':pin,'supervisorSHA256':sha,'exactSupervisorPath':str(correct.relative_to(R)),'sameBytesAsPreservedWrongPath':True,'distinctInodeNlinkOne':True,'cases':rows,'fullAdmissionExecuted':False,'prepareEntered':False,'receiveEntered':False,'C0Created':False,'registryCreated':False,'slotsCreated':False,'actorsStarted':False,'originalAdmissionBytesChanged':False}
(A/'supervisor-ingress-result.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps({k:r[k]for k in('status','candidateSHA256','supervisorSHA256','actorsStarted')}))
