"""One fixed-source component matrix, bounded once per case, no retries/actors."""
import hashlib,json,os,subprocess,sys,time
from pathlib import Path
A=Path(__file__).resolve().parent;R=A.parents[1];source=R/'planning/native-console03/sdk_raw_console.py';pin=hashlib.sha256(source.read_bytes()).hexdigest();rows=[]
for name in('empty','exact','overflow','exit7','short','zero','fsync','late','reference','inode'):
 assert hashlib.sha256(source.read_bytes()).hexdigest()==pin,'DRAFT_SOURCE_CHANGED_DURING_MATRIX'
 started=time.monotonic();run=subprocess.run([sys.executable,'-B',str(A/'fault_enrolled_capture.py'),'--fault',name],cwd=R,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'},capture_output=True,text=True,timeout=60)
 report=json.loads((A/('fault-'+name+'.json')).read_text());worker=report.get('worker',{});ok=run.returncode==0 and report.get('status')=='PASS_ACTUAL_ENROLLED_SMOKE'and worker.get('sourceSHA256')==pin and worker.get('status','').startswith('PASS')
 rows.append({'case':name,'pass':ok,'moduleSHA256':worker.get('sourceSHA256'),'componentDisposition':worker.get('status'),'heldMockLeases':report.get('remainingMockLeases'),'durationSeconds':round(time.monotonic()-started,3),'exit':run.returncode,'stderr':run.stderr[-2048:]})
 if not ok:break
out={'status':'PASS_FIXED_SOURCE_COMPONENT_FAULT_MATRIX'if len(rows)==10 and all(r['pass']for r in rows)else'FAIL_COMPONENT_MATRIX_STOPPED','sourceSHA256':pin,'cases':rows,'attemptsPerCase':1,'scope':'ACTUAL_MOCK_BUDGET_ROOT_CHILD_GRANDCHILD_ENROLLMENT_REAL_OS_PIPES_AND_FILES','mockSeams':['source_identity','metadata_root','DiagnosticJob synthetic spawn wrapper'],'SDK':False,'Android':False,'SITL':False,'runtimeWriterPermission':False,'guardChanged':False,'allTemporaryFixturesRemoved':not list(A.glob('.enrolled-*'))}
(A/'fixed-source-fault-matrix.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps({'status':out['status'],'sourceSHA256':pin,'completedCases':len(rows)}));raise SystemExit(0 if out['status'].startswith('PASS')else 1)
