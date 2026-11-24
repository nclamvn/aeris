"""One source-fixed, prefunded JSON publication, never process authority."""
import os,threading
from .member_pack import MEMBERS,APPEND_MEMBERS
from .storage_profile import encode_member_value

class MemberStage:
 def __init__(self,budget,name):
  if name not in MEMBERS or name in APPEND_MEMBERS:raise ValueError('MEMBER_STAGE_FINITE_JSON_ONLY')
  self.budget=budget;self.name=name;self.owner='guardian';self.path=budget.evidence/'guardian'/name
  self.parent=os.getpid();self.thread_id=threading.get_ident();self.raw=None;self.attempted=False;self.failure_reserved_io=None
  self.maximum=128*1024 if name in('admission.json','closure.json','phase-timing.json')else 4096
  self.funding=132*1024 if self.maximum>4096 else 8*1024
  with budget._locked():
   state=budget._state();budget._ready(state,state['phase']=='NORMAL_DRAIN')
   if state['phase']not in('LIVE','NORMAL_DRAIN')or not state.get('storageProfile'):raise ValueError('MEMBER_STAGE_BEFORE_FAILURE_ONLY')
   if state.get('memberStageActive')is not None:raise ValueError('MEMBER_STAGE_ONE_CAMPAIGN_SERIALIZER')
   members={}if budget._member_encoder is None else budget._member_encoder.members
   if self.maximum>4096:
    if name=='admission.json':
     if 'console.txt'in members:raise ValueError('MEMBER_STAGE_ADMISSION_BEFORE_CONSOLE')
    elif not all(members.get(n,{}).get('sealed')is True for n in('console.txt','health-audit.bin')):
     raise ValueError('MEMBER_STAGE_LARGE_AFTER_PRODUCER_EOF_ONLY')
   self.lease=budget.reserve_lease({'guardian':self.funding})
   state=budget._state();state['memberStageActive']={'lease':self.lease,'member':name,'PID':self.parent,'thread':self.thread_id};budget._save(state)
   budget.register_failure_producer(self)
 def produce(self,value):
  if self.raw is not None or self.attempted or os.getpid()!=self.parent or threading.get_ident()!=self.thread_id:raise ValueError('MEMBER_STAGE_ONE_SOURCE_THREAD')
  if self.budget.metadata_phase()=='FAILURE_DRAIN':raise ValueError('MEMBER_STAGE_FENCED_BEFORE_MATERIALIZATION')
  self.raw=encode_member_value(self.name,value)
  if len(self.raw)>self.maximum:raise ValueError('MEMBER_STAGE_FIXED_LOGICAL_BOUND')
  return self.raw
 def failure_reserved_request(self,raw):
  if self.budget.metadata_phase()!='FAILURE_DRAIN'or os.getpid()!=self.parent or threading.get_ident()!=self.thread_id or raw is not self.raw or self.raw is None:raise ValueError('MEMBER_STAGE_EXACT_ORIGINAL_PENDING_RECORD')
  return {'offset':0,'ticket':1}
