"""Real selected Unix IPC + real readonly inventory, simulated health facts only."""
import argparse,contextlib,gc,json,os,socket,sys,tempfile,threading,time
from pathlib import Path
from types import SimpleNamespace
from collections import deque
from patch import selection,AREA,REPO,BASE_PATH
p=argparse.ArgumentParser();p.add_argument('--patched',action='store_true');args=p.parse_args()
with selection(patched=False):
 from aeris_runtime import host_health as hh,ipc_trace10 as trace
 from aeris_runtime.serving_qos import ServingQoS
 from aeris_runtime.inventory import Inventory
 from aeris_runtime.metadata_budget import MetadataBudget,_Publication
 original=trace.decode((REPO/'evidence/betarc01/m6201/reports/hosthealth-ipc-client.bin').read_bytes())['rows'][0]['responseParsed']
 case=REPO/'evidence/betarc01/m6201';spec=json.loads((REPO/'planning/package13r2/runtime/emulator-spec.json').read_text())
 inv=Inventory(case,REPO/'planning/betarc01',spec['AVD'],case/'avd-baseline.json',artifact_root=BASE_PATH.parent)
 b=object.__new__(MetadataBudget);b.root=case/'metadata-budget';b.evidence=case;b.local=threading.local()
 from guardian_gc import GuardianHeapEpoch
 epoch=GuardianHeapEpoch().enter()if args.patched else None
 done=threading.Event();ready=threading.Event();queries=[];trials=[];collections=[];starts={};scope=None
 def callback(phase,info):
  if phase=='start':starts[info['generation']]=time.monotonic_ns()
  else:collections.append(dict(info,start=starts[info['generation']],end=time.monotonic_ns()))
 gc.callbacks.append(callback)
 try:
  with tempfile.TemporaryDirectory(prefix='.ipc-',dir=AREA)as tmp:
   root=Path(tmp);os.chmod(root,0o700);bind={k:original[k]for k in ('version','instance','pid','processStart','guardianSourceSHA256','healthSourceSHA256','budgetSourceIdentity','budgetRoot','evidenceRoot')};bind.update(pid=os.getpid(),healthSourceSHA256=hh.source_sha())
   def snap(trace=None):
    now=time.monotonic_ns();v=dict(original);v.update(mockOnly=True,hostNs=now,inventoryInFlightStartNs=None)
    v['disk']=dict(original['disk'],hostNs=now,completedHostNs=now)
    v['power']=dict(original['power'],queryStartedHostNs=now,queryCompletedHostNs=now)
    v['inventory']=dict(original['inventory'],startedHostNs=now,completedHostNs=now)
    return {k:v for k,v in v.items()if k not in bind and k not in ('challenge','responseHostNs')}
   health=SimpleNamespace(check=lambda **k:None,snapshot=snap,latch=lambda e:e,budget=SimpleNamespace(publication=contextlib.nullcontext))
   server=hh.HealthServer(root,health,bind);server.serving_policy=ServingQoS();server.socket=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM);server.socket.bind(str(server.path));os.chmod(server.path,0o600);server.inode=server.path.stat().st_ino;identity=(server.path.stat().st_dev,server.inode);server.socket.listen(4);server.socket.settimeout(.1);server.trace=trace.TraceRing('server',bind,server.path,identity,candidate='d'*64);server.thread=threading.Thread(target=server._run,daemon=True)
   def client_loop():
    client=hh.GuardianClient.__new__(hh.GuardianClient);client.root=root;client.path=server.path;client.socket_identity=identity;client.binding=bind;client.allow_mock=True;client.trace=trace.TraceRing('client',bind,server.path,identity,candidate='d'*64);ready.set()
    while not done.is_set():
     start=time.monotonic_ns()
     try:client();queries.append({'start':start,'end':time.monotonic_ns(),'pass':True})
     except BaseException as e:
      queries.append({'start':start,'end':time.monotonic_ns(),'pass':False,'error':type(e).__name__+':'+str(e)})
      # New client ring after a failed synthetic exchange, no actor authority.
      client.trace=trace.TraceRing('client',bind,server.path,identity,candidate='d'*64)
     done.wait(.005)
   thread=threading.Thread(target=client_loop,daemon=True);server.thread.start();server.serving_ready.wait(2);thread.start();ready.wait(2)
   try:
    for n in range(6):
     start=time.monotonic_ns();deadline=start+2_000_000_000;token=_Publication(b,deadline);b.local.publication=token
     try:
      with inv.publication_snapshot(token,deadline):inv()
      trials.append({'n':n,'pass':True,'wallNs':time.monotonic_ns()-start})
     except BaseException as e:trials.append({'n':n,'pass':False,'wallNs':time.monotonic_ns()-start,'error':str(e)})
     finally:token.active=False;b.local.publication=None
    # Real cyclic garbage created during the epoch remains collectable.
    class NewCycle:pass
    import weakref
    x=NewCycle();x.self=x;ref=weakref.ref(x);del x;gc.collect();new_cycle_collected=ref()is None
   finally:done.set();thread.join(2);server.close();assert not thread.is_alive() and not server.thread.is_alive()
   scope=None if epoch is None else epoch.snapshot()
 finally:
  gc.callbacks.remove(callback)
  if epoch is not None:epoch.close()
 result={'status':'PASS'if queries and all(r['pass']for r in queries)and all(r['pass']for r in trials)else'FAIL','patched':args.patched,'scope':'REAL_SELECTED_IPC_AND_REAL_FILES_INVENTORY_MOCK_HEALTH_NOT_ACTOR_ADMISSION','queries':len(queries),'queryFailures':[q for q in queries if not q['pass']],'maxQueryNs':max((r['end']-r['start']for r in queries),default=0),'inventory':trials,'collections':collections,'maxCollectionNs':max((r['end']-r['start']for r in collections),default=0),'heapEpoch':scope,'closedEpoch':None if epoch is None else epoch.snapshot(),'newCycleCollected':new_cycle_collected,'gcEnabledAfter':gc.isenabled(),'frozenAfter':gc.get_freeze_count(),'scratchRemoved':not root.exists(),'deadlineNs':100_000_000,'guardsChanged':False,'actorsStarted':False}
 (AREA/('ipc-gc-after.json'if args.patched else'ipc-gc-before.json')).write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps({k:result[k]for k in('status','patched','queries','queryFailures','maxQueryNs','maxCollectionNs','inventory','newCycleCollected','frozenAfter')}))
