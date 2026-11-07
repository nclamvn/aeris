"""Host socketpair experiment, not Guardian qualification or aircraft control."""
from pathlib import Path
import json,sys,os,socket,time,threading,statistics,hashlib
R=Path(__file__).resolve().parents[2];C=R/'evidence/nativejournal17/candidates/f25421039bbc61698b22e426ba1b88d6d47f820776adcce5ac9f479633826cb8';sys.path[:0]=[str(C/'source'),str(R)];os.environ.update(AERIS_REPOSITORY_ROOT=str(R),AERIS_CANDIDATE_DIR=str(C),AERIS_CANDIDATE_SHA256=C.name)
from aeris_runtime.health_stage_h12 import observe_peer
from aeris_runtime.host_health import peer_pid
from aeris_runtime.ipc_trace10 import TraceRing

def main():
 a,b=socket.socketpair();prior=sys.getprofile();rows=[];stop=threading.Event();workers=[]
 def work():
  while not stop.is_set():
   # Deterministic Python activity to expose instrumentation interaction, not a
   # claim to reproduce another process's scheduler/GIL state.
   sum(i*i for i in range(300));time.sleep(.001)
 try:
  for load in (0,2):
   for _ in range(load):
    t=threading.Thread(target=work);t.start();workers.append(t)
   for i in range(100):
    for kind in(('profile','direct')if i%2==0 else('direct','profile')):
     ring=TraceRing('client',{'pid':os.getpid()},'SOCKETPAIR_MOCK',(0,0),candidate=C.name);rec=ring.begin('a'*32,'mock');rec.mark('begin');segments=[];real=sys.setprofile
     def setprofile(fn):
      start=time.monotonic_ns();cpu=time.thread_time_ns()
      try:return real(fn)
      finally:segments.append({'action':'install'if fn is not prior else'restore','wallNs':time.monotonic_ns()-start,'threadCPUNs':time.thread_time_ns()-cpu})
     # Only observer variant invokes this measuring wrapper. Same peer syscall
     # and independent outer timer for both variants.
     sys.setprofile=setprofile;start=time.monotonic_ns();cpu=time.thread_time_ns()
     try:pid=observe_peer(peer_pid,a,rec)if kind=='profile'else peer_pid(a)
     finally:elapsed=time.monotonic_ns()-start;cost=time.thread_time_ns()-cpu;sys.setprofile=real
     assert pid==os.getpid()and sys.getprofile()is prior
     rows.append({'loadThreads':load,'iteration':i,'variant':kind,'wallNs':elapsed,'threadCPUNs':cost,'profileTransitions':segments})
   stop.set()
   for t in workers:t.join()
   workers=[];stop.clear()
 finally:
  stop.set()
  for t in workers:t.join()
  sys.setprofile(prior);a.close();b.close()
 def stats(xs):
  xs=sorted(xs);return{'count':len(xs),'medianNs':int(statistics.median(xs)),'p95Ns':xs[int(.95*(len(xs)-1))],'maxNs':max(xs),'exceeds100ms':sum(x>100_000_000 for x in xs)}
 summary={str(load):{kind:stats([x['wallNs']for x in rows if x['loadThreads']==load and x['variant']==kind])for kind in('profile','direct')}for load in(0,2)}
 out={'format':'aeris-ipc-observer-alternating-host-experiment','hostPython':sys.version,'sourceCandidate':C.name,'sourceSHA256':{n:hashlib.sha256((C/'source/aeris_runtime'/n).read_bytes()).hexdigest()for n in('health_stage_h12.py','host_health.py')},'sameKernelPIDCheck':True,'externalLoadControlled':False,'mockOnlyNotQualification':True,'summary':summary,'observations':rows};p=R/'evidence/betaandroid03/observer-experiment01.json';p.open('x').write(json.dumps(out,indent=2)+'\n');print(json.dumps(summary))
if __name__=='__main__':main()
