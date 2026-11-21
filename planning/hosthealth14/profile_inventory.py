"""Readonly original inventory with C-call/serving-lag diagnostics, no actors."""
import sys,json,time,threading
from pathlib import Path
AREA=Path(__file__).resolve().parent;REPO=AREA.parents[1]
sys.path.insert(0,str(REPO/'planning/package13r2'))
from sealed_selection import selection,BASE_PATH
with selection():
 from aeris_runtime.inventory import Inventory
 from aeris_runtime.metadata_budget import MetadataBudget,_Publication
 case=REPO/'evidence/betarc01/m6201'
 spec=json.loads((REPO/'planning/package13r2/runtime/emulator-spec.json').read_text())
 inv=Inventory(case,REPO/'planning/betarc01',spec['AVD'],case/'avd-baseline.json',artifact_root=BASE_PATH.parent)
 budget=object.__new__(MetadataBudget);budget.root=case/'metadata-budget';budget.evidence=case;budget.local=threading.local()
 slow=[];active=[];lags=[];done=threading.Event();ready=threading.Event()
 def tick():
  previous=time.monotonic_ns();ready.set()
  while not done.wait(.002):
   now=time.monotonic_ns();lag=now-previous
   if lag>10_000_000:lags.append({'start':previous,'end':now,'lagNs':lag})
   previous=now
 def profile(frame,event,arg):
  if event=='c_call':active.append((arg,time.monotonic_ns(),time.thread_time_ns(),frame.f_code.co_filename,frame.f_lineno))
  elif event in ('c_return','c_exception')and active:
   f,wall,cpu,file,line=active.pop();elapsed=time.monotonic_ns()-wall
   if elapsed>2_000_000:slow.append({'function':str(f),'file':file,'line':line,'start':wall,'wallNs':elapsed,'cpuNs':time.thread_time_ns()-cpu})
 t=threading.Thread(target=tick);t.start();ready.wait();trials=[]
 try:
  for n in range(3):
   start=time.monotonic_ns();deadline=start+2_000_000_000;token=_Publication(budget,deadline);budget.local.publication=token
   if n==2:sys.setprofile(profile)
   try:
    with inv.publication_snapshot(token,deadline):v=inv()
    trials.append({'trial':n,'instrumented':n==2,'wallNs':time.monotonic_ns()-start,'pass':True})
   except Exception as e:trials.append({'trial':n,'instrumented':n==2,'wallNs':time.monotonic_ns()-start,'pass':False,'error':str(e)})
   finally:sys.setprofile(None);token.active=False;budget.local.publication=None
 finally:done.set();t.join(2);assert not t.is_alive()
 result={'scope':'READONLY_REAL_INVENTORY_NO_WRITER_NO_ACTORS','trials':trials,'tickLags':lags,'slowCCalls':slow,'causality':'Concurrent lag and overlapping calls are diagnostic, not proof of historical GIL ownership'}
 (AREA/'inventory-profile.json').write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps({'trials':trials,'maxTickLagNs':max((r['lagNs']for r in lags),default=0),'topC':sorted(slow,key=lambda r:r['wallNs'],reverse=True)[:8]}))
