"""Diagnostic only, fixed memory ring. No IO/JSON/hash/authority in record().
Thread CPU differs from wall by combined waiting/scheduling, not proof of GIL.
"""
import time
from contextlib import contextmanager
STAGES=('deadline','writer','companion','health','delivery','transport','interval','resources')
class CheckMetrics:
 def __init__(self,clock=time.monotonic_ns,cpu=time.thread_time_ns):
  self.clock=clock;self.cpu=cpu;self.rows=[None]*16;self.count=0;self.totals=[[0,0,0,0,0]for _ in STAGES];self.failed=None;self.backlog=None
 @contextmanager
 def span(self,name):
  try:a=self.clock();c=self.cpu()
  except BaseException as e:self.failed=type(e).__name__;yield;return
  try:yield
  finally:
   try:self.record(STAGES.index(name),a,self.clock(),self.cpu()-c)
   except BaseException as e:self.failed=type(e).__name__
 def record(self,stage,start,end,cpu):
  if any(type(x)is not int for x in(stage,start,end,cpu))or not 0<=stage<len(STAGES)or not 0<=start<=end<2**63 or not 0<=cpu<2**63:raise ValueError('CHECK_DIAGNOSTIC_CLOCK')
  wall=end-start;self.rows[self.count%16]=(stage,start,wall,cpu);self.count+=1;t=self.totals[stage];t[0]+=1;t[1]+=wall;t[2]+=cpu;t[3]=max(t[3],wall);t[4]=max(t[4],cpu)
 def transport(self,before,after,upto,head):
  try:
   if any(type(n)is not int for n in(before,after,upto))or not -1<=before<=after<=upto or type(head)is not str or len(head)!=64:raise ValueError('CHECK_DIAGNOSTIC_BACKLOG')
   self.backlog=(before,after,upto,head)
  except BaseException as e:self.failed=type(e).__name__
 def snapshot(self):
  start=max(0,self.count-16)
  return {'format':'aeris-root-check-diagnostic','version':1,'diagnosticOnly':True,'authority':False,'totalStageObservations':self.count,'stageNames':list(STAGES),'totalsCountWallCpuMaxWallMaxCpu':[list(x)for x in self.totals],'retainedLast16':[self.rows[i%16]for i in range(start,self.count)],'transportBeforeAfterCommittedHead':self.backlog,'recordFailure':self.failed,'coverage':'TOTAL_STAGE_COUNTERS_AND_FINITE_TAIL_NOT_WHOLE_RUN_RAW_TRACE','cpuMeaning':'THREAD_CPU_COMBINED_WAIT_OR_SCHEDULING_DIFFERENCE_NOT_CAUSAL_GIL_PROOF'}
