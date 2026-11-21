"""Actual selected SDK raw capture + actual mock MetadataBudget + real OS pipe.
Not Android/SDK/SITL. One finite smoke probe; no retry, candidate or live ledger.
"""
from contextlib import ExitStack
import hashlib,json,os,subprocess,sys,tempfile,time,traceback
from pathlib import Path
from unittest.mock import patch
A=Path(__file__).resolve().parent;R=A.parents[1];sys.path[:0]=[str(R/'planning/native-console03'),str(R)]
from selected import selection
report={'scope':'ACTUAL_COMPONENT_WITH_MOCK_BUDGET_AND_SYNTHETIC_OS_PIPE_PRODUCER','Android':False,'SDK':False,'SITL':False,'authority':False}
with selection()as(base,source),ExitStack()as stack:
 from aeris_runtime import metadata_budget as mb,metadata_campaign as mc,sdk_raw_console as raw
 from aeris_runtime.integrated_release import config
 report['sourceSHA256']={n:hashlib.sha256(v).hexdigest()for n,v in source.items()if n in('aeris_runtime/sdk_raw_console.py','aeris_runtime/metadata_budget.py','aeris_runtime/emulator.py')}
 home=Path(stack.enter_context(tempfile.TemporaryDirectory(prefix='.raw-capture-',dir=A)))
 case=home/config()['steps'][0]['slot'];case.mkdir()
 stack.enter_context(patch.object(mb.MetadataBudget,'source_identity',lambda self:'1'*64));stack.enter_context(patch.object(mc,'metadata_root',lambda:home/'release'))
 b=mb.MetadataBudget(case/'metadata-budget',inventory=lambda:{'metadataBytes':0},mock=True);assert b.admit()['admitted']
 argv=[sys.executable,'-B','-c','import os;os.write(1,b"sdk raw original\\n");raise SystemExit(0)']
 process=None;reservation=None;capture=None
 try:
  reservation=raw.reserve_console(b,argv)
  process=subprocess.Popen(argv,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
  b.bind_lease_child(reservation.metadata_lease,process.pid)
  capture=raw.SDKRawConsoleOutput(b,'guardian',process,{'stdout':case/'guardian/console.txt'},maximum_each=500*1024,lease=reservation.metadata_lease,reservation=reservation)
  process.wait(timeout=3);result=capture.close(timeout=3);data=raw.read_console(case,result['stdout'])
  assert data==b'sdk raw original\n'
  report.update(status='PASS_ACTUAL_COMPONENT_SMOKE_NOT_QUALIFICATION',capture=result)
 except BaseException as e:report.update(status='FAILED_ACTUAL_COMPONENT_SMOKE',error=type(e).__name__+':'+str(e),traceback=traceback.format_exc())
 finally:
  if process is not None:
   if process.poll()is None:process.terminate()
   try:process.wait(timeout=3)
   except subprocess.TimeoutExpired:process.kill();process.wait(timeout=3)
  if capture is not None:
   capture.thread.join(3)
   assert not capture.thread.is_alive()
  if reservation is not None and reservation.fd is not None:os.close(reservation.fd);reservation.fd=None
  report['mockState']=b.snapshot()
(A/'actual-capture-probe.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:report[k]for k in('status','error')if k in report}))
