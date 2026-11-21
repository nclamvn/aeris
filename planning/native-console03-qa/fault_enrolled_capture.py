"""Real mock-budget Root -> enrolled diagnostic child -> synthetic console pipe.
No emulator/SDK/Android/SITL is launched. No live source/ledger/authority is used.
"""
from contextlib import ExitStack
import hashlib,json,os,random,subprocess,sys,tempfile,time,traceback
from pathlib import Path
from unittest.mock import patch
A=Path(__file__).resolve().parent;R=A.parents[1];sys.path[:0]=[str(R/'planning/native-console03'),str(R)]
from selected import selection
worker='--worker'in sys.argv
fault=sys.argv[sys.argv.index('--fault')+1] if '--fault'in sys.argv else'empty'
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
   size=0 if fault=='empty'else 512000 if fault in('exact','overflow')else 8192
   if fault=='overflow':size+=1
   code=7 if fault=='exit7'else 0
   argv=[sys.executable,'-B','-c',f'import os,random;os.write(1,random.Random(123).randbytes({size}));raise SystemExit({code})'];reservation=raw.reserve_console(b,argv)
   if fault=='duplicate':
    before=b.snapshot()
    try:raw.reserve_console(b,argv)
    except ValueError:pass
    else:raise AssertionError('duplicate reservation accepted')
    after=b.snapshot();assert before['inFlight']==after['inFlight']and before['sdkRawConsole']==after['sdkRawConsole']
   fd=reservation.fd;realwrite=os.write;realsync=os.fsync
   if fault=='short':stack.enter_context(patch.object(os,'write',lambda out,data:realwrite(out,data[:31])if out==fd else realwrite(out,data)))
   if fault=='zero':stack.enter_context(patch.object(os,'write',lambda out,data:0 if out==fd else realwrite(out,data)))
   if fault in('fsync','late'):
    def sync(out):
     if out==fd:
      if fault=='fsync':raise OSError('INJECTED_RAW_FSYNC')
      time.sleep(.22)
     return realsync(out)
    stack.enter_context(patch.object(os,'fsync',sync))
   process=subprocess.Popen(argv,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);b.bind_lease_child(reservation.metadata_lease,process.pid)
   capture=raw.SDKRawConsoleOutput(b,'guardian',process,{'stdout':b.evidence/'guardian/console.txt'},maximum_each=500*1024,lease=reservation.metadata_lease,reservation=reservation)
   process.wait(timeout=3)
   if fault=='reference':
    real_budget_write=b.write
    def write(owner,path,data,**kw):
     if owner=='guardian'and path==b.evidence/'guardian/console.txt':raise OSError('INJECTED_REFERENCE_PUBLICATION')
     return real_budget_write(owner,path,data,**kw)
    stack.enter_context(patch.object(b,'write',write))
   try:cap=capture.close(timeout=3)
   except BaseException as close_error:
    if fault not in('zero','fsync','late','exit7'):raise
    assert b.snapshot()['sdkRawConsole']['state']not in('SEALED',)
    result.update(status='PASS_EXPECTED_FAILURE_REFUSAL',fault=fault,error=type(close_error).__name__+':'+str(close_error),heldReservation=reservation.metadata_lease in b.snapshot()['inFlight'])
   else:
    if fault in('zero','fsync','late','overflow','exit7','reference'):
     assert cap['stdout']['captureComplete']is False and cap['stdout']['normalCloseQualified']is False
     assert reservation.metadata_lease in b.snapshot()['inFlight']
     result.update(status='PASS_EXPECTED_INCOMPLETE_CAPTURE',fault=fault,capture=cap)
    else:
     data=raw.read_console(b.evidence,cap['stdout']);assert data==random.Random(123).randbytes(size)
     if fault=='reader':
      from aeris_runtime import sdk_shutdown05 as stop
      def exercise(wrong):
       guardian_pid=os.getpid()+(1 if wrong=='guardian'else 0);launch={'pid':process.pid+(1 if wrong=='sdk'else 0),'guardianPID':guardian_pid,'guardianSourceSHA256':hashlib.sha256(source['aeris_runtime/emulator.py']).hexdigest()}
       physical={'exit':0,'pid':guardian_pid,'capture':{n:{'path':str(b.evidence/'diagnostics/guardian-process'/n),'bytes':0,'captureComplete':True,'failure':None}for n in('stdout','stderr')}}
       closure={'exit':0,'failure':None,'exceptionalPhysicalDisposal':False,'cleanupNotes':[],'durablyDrained':True,'APStarted':False,'flightAcceptance':False,'flightCommands':0,'outputCapture':cap}
       originals={b.evidence/'diagnostics/guardian-process/close.json':raw.canonical(physical),b.evidence/'diagnostics/guardian-process/launch.json':raw.canonical({'pid':guardian_pid}),b.evidence/'guardian/closure.json':raw.canonical(closure),b.evidence/'guardian/launch.json':raw.canonical(launch)}
       for n in('stdout','stderr'):originals[b.evidence/'diagnostics/guardian-process'/n]=b''
       with patch.object(stop,'original',lambda path,maximum=131072:originals[Path(path)]):
        try:stop.normal_close(b.evidence,physical,'0'*64,{'sourceSHA256':{'aeris_runtime/emulator.py':launch['guardianSourceSHA256']}},spec={'ADB':'/mock/adb'})
        except RuntimeError as e:
         assert ('RAW_CONSOLE_ORIGINAL_PROCESS'if wrong else'GENUINE_GUEST_SYNC')in str(e),str(e)
        else:raise AssertionError('incomplete cold fixture accepted')
      for wrong in('', 'guardian','sdk'):exercise(wrong)
      result['SDKReaderBoundary']='REAL_RAW_READER_AND_REAL_NORMAL_CLOSE_PID_GATES_OLD_ORIGINAL_RECEIPTS_MOCKED_POSITIVE_REACHES_GUEST_SYNC_SENTINEL_NOT_FULL_SDK_QUALIFICATION'
     if fault=='inode':
      path=reservation.path;copy=path.with_name('replacement');copy.write_bytes(path.read_bytes());copy.chmod(0o400);os.replace(copy,path)
      try:raw.read_console(b.evidence,cap['stdout'])
      except ValueError:pass
      else:raise AssertionError('replacement accepted')
     result.update(status='PASS_ENROLLED_ACTUAL_CAPTURE_SMOKE',fault=fault,capture=cap)
   result.update(guardianPackWriter=pack,sourceSHA256=hashlib.sha256(source['aeris_runtime/sdk_raw_console.py']).hexdigest())
  except BaseException as e:result.update(status='FAILED_ENROLLED_ACTUAL_CAPTURE_SMOKE',error=type(e).__name__+':'+str(e),traceback=traceback.format_exc())
  finally:
   if process is not None:
    if process.poll()is None:process.terminate()
    try:process.wait(timeout=3)
    except subprocess.TimeoutExpired:process.kill();process.wait(timeout=3)
   if capture is not None:capture.thread.join(3)
   if reservation is not None and reservation.fd is not None:os.close(reservation.fd);reservation.fd=None
  if 'b'in locals():
   snapshot=b.snapshot();binding=snapshot.get('sdkRawConsole',{});ledger=b.state_path.lstat()
   result['metadataFacts']={'bindingLogicalBytes':len(raw.canonical(binding))if binding else 0,'ledgerLogicalBytes':len(mb.encoded(snapshot)),'ledgerPhysicalBytes':ledger.st_blocks*512,'ledgerEachHardCapBytes':mb.LEDGER//2,'originalAndPendingSourceEnvelopeBytes':mb.LEDGER,'pendingPeak':'NOT_MEASURED;unchanged_save_enforces_each64KiB','consoleFundingDebits':snapshot.get('memberFundingDebits',{}).get('console.txt',{}),'SDKRawMetadataLeaseClaimBytes':8192,'SDKRawMetadataLeaseStillHeld':reservation is not None and reservation.metadata_lease in snapshot['inFlight']}
  print(json.dumps(result));raise SystemExit(0 if result['status'].startswith('PASS') else 2)
 from aeris_runtime.integrated_release import config
 from aeris_runtime.diagnostic_job import DiagnosticJob
 home=Path(stack.enter_context(tempfile.TemporaryDirectory(prefix='.enrolled-',dir=A)));stack.enter_context(patch.object(mc,'metadata_root',lambda:home/'release'))
 case=home/config()['steps'][0]['slot'];case.mkdir();b=mb.MetadataBudget(case/'metadata-budget',inventory=lambda:{'metadataBytes':0},mock=True);assert b.admit()['admitted']
 def synthetic_spawn(argv,**kw):return subprocess.Popen(argv,**kw)
 job=DiagnosticJob(b,case/'diagnostics/guardian-process',spawn=synthetic_spawn)
 result={'scope':'ACTUAL_DIAGNOSTIC_ENROLLMENT_WITH_MOCK_BUDGET_AND_SYNTHETIC_OS_CHILDREN','Android':False,'SDK':False,'SITL':False,'authority':False,'mockOnly':True}
 try:
  job.start([sys.executable,'-B',str(Path(__file__).resolve()),'--worker',str(home),'--budget',str(b.root),'--fault',fault])
  closed=job.wait(time.monotonic_ns()+45_000_000_000)
  stdout=(case/'diagnostics/guardian-process/stdout').read_bytes()
  suffix=case/'observer'/('diagnostic-'+str(job.process.pid))/'stdout.raw'
  if suffix.exists():stdout+=suffix.read_bytes()
  result['worker']=json.loads(stdout)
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
(A/('fault-'+fault+'.json')).write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:result[k]for k in('status','error')if k in result}))
