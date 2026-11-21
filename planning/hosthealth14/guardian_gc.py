"""Owned Guardian heap epoch. Automatic GC stays enabled for new objects."""
import gc,os,threading,time

class GuardianHeapEpoch:
 def __init__(self):
  self.pid=os.getpid();self.thread=threading.get_ident();self.state='NEW';self.record={}
 def enter(self):
  if self.state!='NEW' or self.pid!=os.getpid() or self.thread!=threading.get_ident():raise RuntimeError('GUARDIAN_HEAP_ONE_OWNED_ENTRY')
  if not gc.isenabled() or gc.get_freeze_count()!=0:raise RuntimeError('GUARDIAN_HEAP_REQUIRES_DEFAULT_GC_NO_FOREIGN_FREEZE')
  self.thresholds=gc.get_threshold();started=time.monotonic_ns()
  # No host observation, endpoint or SDK may be running at this boundary.
  collected=gc.collect();prepared=time.monotonic_ns();gc.freeze()
  self.state='ACTIVE';self.record={'format':'aeris-guardian-heap-epoch','version':1,'pid':self.pid,'preparedHostNs':prepared,'preObservationCollectionNs':prepared-started,'collectedBeforeObservations':collected,'frozenStartupObjects':gc.get_freeze_count(),'automaticGCEnabled':gc.isenabled(),'thresholdsUnchanged':gc.get_threshold()==self.thresholds,'liveGCPolicy':'NEW_OBJECTS_COLLECT_NORMALLY_STARTUP_GRAPH_UNFREEZES_AFTER_ALL_PRODUCERS_STOP','authority':False}
  return self
 def close(self):
  if self.state=='CLOSED':return
  if self.state!='ACTIVE' or self.pid!=os.getpid() or self.thread!=threading.get_ident():raise RuntimeError('GUARDIAN_HEAP_EXACT_CLOSE_OWNER')
  gc.unfreeze();self.state='CLOSED';self.record['unfrozenHostNs']=time.monotonic_ns()
  if not gc.isenabled() or gc.get_threshold()!=self.thresholds:raise RuntimeError('GUARDIAN_HEAP_GLOBAL_GC_POLICY_CHANGED')
 def snapshot(self):return dict(self.record,state=self.state)
