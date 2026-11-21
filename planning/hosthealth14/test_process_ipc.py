"""Separate OS requester; actual IPC and full readonly inventory, mock health."""
import argparse,contextlib,gc,json,os,socket,subprocess,sys,tempfile,threading,time
from pathlib import Path
from types import SimpleNamespace
from patch import selection,AREA,REPO,BASE_PATH

def client(home):
 with selection(patched=False):
  from aeris_runtime import host_health as hh,ipc_trace10 as trace
  row=json.loads((home/'binding.json').read_text());bind=row['binding'];identity=tuple(row['identity']);client=hh.GuardianClient.__new__(hh.GuardianClient);client.root=home;client.path=home/'health.sock';client.socket_identity=identity;client.binding=bind;client.allow_mock=True
  def ring():return trace.TraceRing('client',bind,client.path,identity,candidate='d'*64)
  client.trace=ring();gc.collect();print('READY',flush=True);rows=[];collections=[];starts={}
  def callback(phase,info):
   if phase=='start':starts[info['generation']]=time.monotonic_ns()
   else:collections.append(dict(info,start=starts[info['generation']],end=time.monotonic_ns()))
  gc.callbacks.append(callback)
  while not(home/'done').exists():
   start=time.monotonic_ns();cpu=time.thread_time_ns()
   try:client();rows.append({'start':start,'end':time.monotonic_ns(),'cpuNs':time.thread_time_ns()-cpu,'pass':True})
   except BaseException as e:
    rows.append({'start':start,'end':time.monotonic_ns(),'cpuNs':time.thread_time_ns()-cpu,'pass':False,'error':type(e).__name__+':'+str(e)});client.trace=ring()
   time.sleep(.005)
  gc.callbacks.remove(callback)
  print(json.dumps({'queries':len(rows),'failures':[r for r in rows if not r['pass']],'maxNs':max((r['end']-r['start']for r in rows),default=0),'gcEvents':collections}),flush=True)

def run(patched,tag=''):
 with selection(patched=patched):
  from aeris_runtime import host_health as hh,ipc_trace10 as trace
  from aeris_runtime.serving_qos import ServingQoS
  from aeris_runtime.inventory import Inventory
  from aeris_runtime.metadata_budget import MetadataBudget,_Publication
  original=trace.decode((REPO/'evidence/betarc01/m6201/reports/hosthealth-ipc-client.bin').read_bytes())['rows'][0]['responseParsed']
  case=REPO/'evidence/betarc01/m6201';spec=json.loads((REPO/'planning/package13r2/runtime/emulator-spec.json').read_text());inv=Inventory(case,REPO/'planning/betarc01',spec['AVD'],case/'avd-baseline.json',artifact_root=BASE_PATH.parent)
  budget=object.__new__(MetadataBudget);budget.root=case/'metadata-budget';budget.evidence=case;budget.local=threading.local()
  trials=[];collections=[];starts={};loadStart=os.getloadavg()
  def callback(phase,info):
   if phase=='start':starts[info['generation']]=time.monotonic_ns()
   else:collections.append(dict(info,start=starts[info['generation']],end=time.monotonic_ns()))
  with tempfile.TemporaryDirectory(prefix='.proc-',dir=AREA)as tmp:
   home=Path(tmp);os.chmod(home,0o700);bind={k:original[k]for k in ('version','instance','pid','processStart','guardianSourceSHA256','healthSourceSHA256','budgetSourceIdentity','budgetRoot','evidenceRoot')};bind.update(pid=os.getpid(),healthSourceSHA256=hh.source_sha())
   def snap(trace=None):
    now=time.monotonic_ns();v=dict(original);v.update(mockOnly=True,hostNs=now,inventoryInFlightStartNs=None);v['disk']=dict(original['disk'],hostNs=now,completedHostNs=now);v['power']=dict(original['power'],queryStartedHostNs=now,queryCompletedHostNs=now);v['inventory']=dict(original['inventory'],startedHostNs=now,completedHostNs=now)
    return {k:x for k,x in v.items()if k not in bind and k not in ('challenge','responseHostNs')}
   health=SimpleNamespace(check=lambda **k:None,snapshot=snap,latch=lambda e:e,budget=SimpleNamespace(publication=contextlib.nullcontext))
   server=hh.HealthServer(home,health,bind);server.serving_policy=ServingQoS();server.socket=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM);server.socket.bind(str(server.path));os.chmod(server.path,0o600);server.inode=server.path.stat().st_ino;identity=(server.path.stat().st_dev,server.inode);server.socket.listen(4);server.socket.settimeout(.1);server.trace=trace.TraceRing('server',bind,server.path,identity,candidate='d'*64);server.thread=threading.Thread(target=server._run,daemon=True);server.thread.start();assert server.serving_ready.wait(2)
   (home/'binding.json').write_text(json.dumps({'binding':bind,'identity':identity}));child=subprocess.Popen([sys.executable,'-B',__file__,'--client',str(home)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
   try:
    assert child.stdout.readline().strip()=='READY'
    gc.collect();gc.callbacks.append(callback)
    try:
     for n in range(6):
      start=time.monotonic_ns();deadline=start+2_000_000_000;token=_Publication(budget,deadline);budget.local.publication=token
      try:
       with inv.publication_snapshot(token,deadline):value=inv()
       trials.append({'n':n,'pass':True,'wallNs':time.monotonic_ns()-start,'metadataBytes':value['metadataBytes'],'artifactBytes':value['artifactBytes']})
      except BaseException as e:trials.append({'n':n,'pass':False,'wallNs':time.monotonic_ns()-start,'error':type(e).__name__+':'+str(e)})
      finally:token.active=False;budget.local.publication=None
    finally:gc.callbacks.remove(callback)
   finally:
    (home/'done').touch();out,err=child.communicate(timeout=15);server.close()
    assert child.returncode==0,(child.returncode,err);assert not server.thread.is_alive()
   received=json.loads(out.strip());serverRows=trace.decode(server.trace.export());failedServer=[{'sequence':r['metadata']['s'],'error':r['metadata']['e']}for r in serverRows['rows']if r['flags']['exception']]
  result={'status':'PASS'if not received['failures']and all(t['pass']for t in trials)else'FAIL','patched':patched,'scope':'TWO_REAL_OS_PROCESSES_SELECTED_IPC_FULL_REAL_READONLY_INVENTORY_SYNTHETIC_HEALTH','client':received,'inventory':trials,'collections':collections,'maxCollectionNs':max((r['end']-r['start']for r in collections),default=0),'failedServerRows':failedServer,'automaticGCEnabled':gc.isenabled(),'GCThresholds':gc.get_threshold(),'GCPolicyChanged':False,'scratchRemoved':not home.exists(),'actorsStarted':False,'deadlineNs':100_000_000,'loadBefore':loadStart,'loadAfter':os.getloadavg(),'causalityLimit':'Controls reproduce the retention mechanism; historical m6201 lacked GC events'}
  out=AREA/(('process-after'if patched else'process-before')+tag+'.json');assert not out.exists();out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'status':result['status'],'queries':received['queries'],'failures':received['failures'],'maxCollectionNs':result['maxCollectionNs'],'inventoryPassed':sum(r['pass']for r in trials),'loadBefore':loadStart,'loadAfter':result['loadAfter']}))

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--client',type=Path);p.add_argument('--patched',action='store_true');p.add_argument('--tag',default='');a=p.parse_args()
 if a.client:client(a.client)
 else:run(a.patched,a.tag)
