"""Real mock-budget Root -> enrolled diagnostic child -> synthetic console pipe.
No emulator/SDK/Android/SITL is launched. No live source/ledger/authority is used.
"""
from contextlib import ExitStack
import hashlib,json,os,subprocess,sys,tempfile,time,traceback
from pathlib import Path
from unittest.mock import patch
A=Path(__file__).resolve().parent;R=A.parents[1];sys.path[:0]=[str(R/'planning/native-console03'),str(R)]
from selected import selection
worker='--worker'in sys.argv
with selection()as(base,source),ExitStack()as stack:
 from aeris_runtime import metadata_budget as mb,metadata_campaign as mc
 stack.enter_context(patch.object(mb.MetadataBudget,'source_identity',lambda self:'1'*64))
 if worker:
  home=Path(sys.argv[sys.argv.index('--worker')+1]);stack.enter_context(patch.object(mc,'metadata_root',lambda:home/'release'))
  root=Path(sys.argv[sys.argv.index('--budget')+1]);process=reservation=capture=None
  result={'scope':'ACTUAL_ENROLLED_MOCK_COMPONENT_SYNTHETIC_CONSOLE_ONLY'}
  try:
   from aeris_runtime import sdk_raw_console as raw
   b=mb.MetadataBudget.attach(root,allow_mock=True);pack=b.claim_guardian_pack();assert pack['pid']==os.getpid()and pack['parentPID']==os.getppid()
   argv=[sys.executable,'-B','-c','import os;os.write(1,b"sdk raw original\\n");raise SystemExit(0)'];reservation=raw.reserve_console(b,argv)
   process=subprocess.Popen(argv,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);b.bind_lease_child(reservation.metadata_lease,process.pid)
   capture=raw.SDKRawConsoleOutput(b,'guardian',process,{'stdout':b.evidence/'guardian/console.txt'},maximum_each=500*1024,lease=reservation.metadata_lease,reservation=reservation)
   process.wait(timeout=3);cap=capture.close(timeout=3);data=raw.read_console(b.evidence,cap['stdout']);assert data==b'sdk raw original\n'
   result.update(status='PASS_ENROLLED_ACTUAL_CAPTURE_SMOKE',capture=cap,guardianPackWriter=pack,sourceSHA256=hashlib.sha256(source['aeris_runtime/sdk_raw_console.py']).hexdigest())
  except BaseException as e:result.update(status='FAILED_ENROLLED_ACTUAL_CAPTURE_SMOKE',error=type(e).__name__+':'+str(e),traceback=traceback.format_exc())
  finally:
   if process is not None:
    if process.poll()is None:process.terminate()
    try:process.wait(timeout=3)
    except subprocess.TimeoutExpired:process.kill();process.wait(timeout=3)
   if capture is not None:capture.thread.join(3)
   if reservation is not None and reservation.fd is not None:os.close(reservation.fd);reservation.fd=None
  print(json.dumps(result));raise SystemExit(0 if result['status'].startswith('PASS') else 2)
 from aeris_runtime.integrated_release import config
 from aeris_runtime.diagnostic_job import DiagnosticJob
 home=Path(stack.enter_context(tempfile.TemporaryDirectory(prefix='.enrolled-',dir=A)));stack.enter_context(patch.object(mc,'metadata_root',lambda:home/'release'))
 case=home/config()['steps'][0]['slot'];case.mkdir();b=mb.MetadataBudget(case/'metadata-budget',inventory=lambda:{'metadataBytes':0},mock=True);assert b.admit()['admitted']
 def synthetic_spawn(argv,**kw):return subprocess.Popen(argv,**kw)
 job=DiagnosticJob(b,case/'diagnostics/guardian-process',spawn=synthetic_spawn)
 result={'scope':'ACTUAL_DIAGNOSTIC_ENROLLMENT_WITH_MOCK_BUDGET_AND_SYNTHETIC_OS_CHILDREN','Android':False,'SDK':False,'SITL':False,'authority':False,'mockOnly':True}
 try:
  job.start([sys.executable,'-B',str(Path(__file__).resolve()),'--worker',str(home),'--budget',str(b.root)])
  closed=job.wait(time.monotonic_ns()+45_000_000_000)
  stdout=(case/'diagnostics/guardian-process/stdout').read_bytes();result['worker']=json.loads(stdout)
  result.update(status='PASS_ACTUAL_ENROLLED_SMOKE'if closed['exit']==0 and result['worker']['status'].startswith('PASS')else'FAILED_ACTUAL_ENROLLED_SMOKE',diagnosticClosure=closed)
 except BaseException as e:
  result.update(status='FAILED_ACTUAL_ENROLLED_SMOKE',error=type(e).__name__+':'+str(e),traceback=traceback.format_exc())
  for n in('stdout','stderr'):
   p=case/'diagnostics/guardian-process'/n
   if p.exists():result[n]=p.read_text()
 finally:
  if job.process is not None:
   if job.process.poll()is None:job.process.terminate()
   try:job.process.wait(timeout=3)
   except subprocess.TimeoutExpired:job.process.kill();job.process.wait(timeout=3)
  if job.output is not None:job.output.thread.join(3)
 result['remainingMockLeases']=len(b.snapshot()['inFlight'])
(A/'enrolled-capture-probe.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:result[k]for k in('status','error')if k in result}))
