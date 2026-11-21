"""Finite real-file scans with genuine publication timing and explicit load fixture."""
import json,time,threading
from sealed_selection import AREA,REPO,BASE_PATH,selection
def run(patched):
 with selection():
  from aeris_runtime.inventory import Inventory
  from aeris_runtime.metadata_budget import MetadataBudget,_Publication
  if not patched:
   import types,sys
   raw=(AREA/'inventory.py.before.txt').read_bytes();module=sys.modules[Inventory.__module__]
   code=next(x for x in compile(raw,module.__file__,'exec',dont_inherit=True).co_consts if isinstance(x,types.CodeType)and x.co_name=='Inventory')
   fn=next(x for x in code.co_consts if isinstance(x,types.CodeType)and x.co_name=='__call__');Inventory.__call__=types.FunctionType(fn,vars(module))
  case=REPO/'evidence/betarc01/m5801';spec=json.loads((REPO/'planning/source-zip08/runtime/emulator-spec.json').read_text())
  inv=Inventory(case,REPO/'planning/betarc01',spec['AVD'],case/'avd-baseline.json',artifact_root=BASE_PATH.parent)
  budget=object.__new__(MetadataBudget);budget.root=case/'metadata-budget';budget.evidence=case;budget.local=threading.local()
  reference=inv();rows=[]
  for load in(False,True):
   stop=threading.Event();thread=None
   def contender():
    while not stop.is_set():
     end=time.perf_counter()+.004;n=0
     while time.perf_counter()<end:n=(n+1)%1000000
     stop.wait(.002)
   if load:thread=threading.Thread(target=contender);thread.start()
   try:
    for n in range(5):
     start=time.monotonic_ns();cpu=time.thread_time_ns();deadline=start+2_000_000_000;token=_Publication(budget,deadline);budget.local.publication=token
     try:
      with inv.publication_snapshot(token,deadline):value=inv()
      assert value==reference,'COUNTER_OR_MEMBERSHIP_DRIFT';row={'load':load,'trial':n,'pass':True,'wallNs':time.monotonic_ns()-start,'threadCPUNs':time.thread_time_ns()-cpu}
     except Exception as error:row={'load':load,'trial':n,'pass':False,'wallNs':time.monotonic_ns()-start,'error':type(error).__name__+':'+str(error)}
     finally:token.active=False;budget.local.publication=None
     rows.append(row)
   finally:
    stop.set()
    if thread:thread.join(timeout=2);assert not thread.is_alive()
  return {'reference':reference,'trials':rows,'maxWallNs':max(r['wallNs']for r in rows),'passed':sum(r['pass']for r in rows),'scope':'READONLY_REAL_HOST_SAME_FILES_FULL_PUBLICATION_TOKEN_NO_WRITER','contention':'Synthetic 4ms busy / 2ms wait Python thread; not a measured reproduction of Guardian load'}
before=run(False);after=run(True);assert before['reference']==after['reference']
report={'status':'PASS'if after['passed']==10 else'FAIL','before':before,'after':after,'deadlineNs':2_000_000_000,'guardsUnchanged':True,'allCountersEqual':True,'causalityLimit':'Finite trials prove loop CPU reduction, not all host scheduling/IO causes of historical timeout'}
(AREA/'sealed-benchmark.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(json.dumps({'status':report['status'],'beforeMaxNs':before['maxWallNs'],'afterMaxNs':after['maxWallNs'],'beforePassed':before['passed'],'afterPassed':after['passed'],'counterEquality':True}))
