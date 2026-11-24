"""One original campaign clock across at most three immutable integration attempts."""
from pathlib import Path
import json,time
from .candidate import put,load
from pilot.betaintegrated01.runtime.ap_stage import canonical

ATTEMPT_RECORD_LIMIT = 8192
ATTEMPT_TIME_MAX = (1 << 64) - 1


def attempt_fields(candidate, digest, ordinal, started, original_start, deadline):
 return {'format': 'aeris-mission-attempt', 'version': 1, 'candidateSHA256': digest,
         'candidatePath': str(candidate), 'ordinal': ordinal, 'startedHostNs': started,
         'originalCampaignStartedNs': original_start, 'originalDeadlineNs': deadline,
         'oldIntervalsCredited': False}


def selected_attempt_allocation(candidate=None):
 """Prove the maximum wire size of the exact product path and fixed fields."""
 from .paths import repository
 digest = 'f' * 64
 path = repository() / 'evidence/nativejournal17/candidates' / digest if candidate is None else Path(candidate)
 maximum = attempt_fields(path, digest, 3, ATTEMPT_TIME_MAX, ATTEMPT_TIME_MAX, ATTEMPT_TIME_MAX)
 return 4096 if len(canonical(maximum)) + 1 <= 4096 else ATTEMPT_RECORD_LIMIT


class Campaign:
 def __init__(self,path,*,now=time.monotonic_ns,budget=None):
  self.path=Path(path);self.now=now;self.budget=budget;self.receipt=json.loads(self.path.read_bytes())
  if set(self.receipt)!={'format','version','startedHostNs','maximumSeconds','maximumAttempts'} or self.receipt['format']!='aeris-mission-campaign' or type(self.receipt['version']) is not int or self.receipt['version']!=1 or type(self.receipt['startedHostNs']) is not int or self.receipt['startedHostNs']<0 or type(self.receipt['maximumSeconds']) is not int or self.receipt['maximumSeconds']!=5400 or type(self.receipt['maximumAttempts']) is not int or self.receipt['maximumAttempts']!=3:raise ValueError('ORIGINAL_CAMPAIGN_CLOCK')
  self.deadline_ns=self.receipt['startedHostNs']+5400_000_000_000
 @classmethod
 def create(cls,path,budget,*,now=time.monotonic_ns):
  from .metadata_budget import MetadataBudget
  if type(budget)is not MetadataBudget:raise ValueError('CAMPAIGN_EXACT_METADATA_BUDGET')
  if budget.mock:
   with budget._locked():
    state=budget._state();budget._ready(state)
    if state['mockOnly']is not True:raise ValueError('CAMPAIGN_MOCK_METADATA_ONLY')
  else:budget.require_real_actor()
  value={'format':'aeris-mission-campaign','version':1,'startedHostNs':now(),'maximumSeconds':5400,'maximumAttempts':3};budget.tick('campaignRecords');raw=canonical(value)+b'\n';
  if len(raw)>4096:raise ValueError('CAMPAIGN_CLOCK_SOURCE4K')
  budget.write('campaign',path,raw);return cls(path,now=now,budget=budget)
 def _put(self,path,value,*,allocation=ATTEMPT_RECORD_LIMIT):
  raw=canonical(value)+b'\n'
  if len(raw)>ATTEMPT_RECORD_LIMIT:raise ValueError('CAMPAIGN_RECORD8KiB')
  if len(raw)>allocation:raise ValueError('CAMPAIGN_ATTEMPT_SOURCE_ALLOCATION')
  if self.budget is not None:self.budget.tick('campaignRecords')
  return put(path,raw,budget=self.budget,owner='campaign')
 def check(self):
  n=self.now()
  if not self.receipt['startedHostNs']<=n<=self.deadline_ns:raise TimeoutError('ORIGINAL_5400S_CAMPAIGN_DEADLINE')
 def attempt(self,candidate,digest):
  self.check()
  if self.budget is not None and self.budget.mock:
   with self.budget._locked():
    state=self.budget._state();self.budget._ready(state)
    if state['mockOnly']is not True or digest!='0'*64 or Path(candidate).name!=digest:raise ValueError('CAMPAIGN_MOCK_DATA_CANDIDATE_ONLY')
  elif Path(candidate).suffix=='.zip':
   from .runtime_zip import selected_candidate
   selected_candidate(candidate,digest)
  else:load(candidate,digest)
  if self.budget is not None:
   state=self.budget.snapshot();selected=state.get('releaseEscrow',{}).get('release')
   if selected is not None and digest!=selected:raise ValueError('CAMPAIGN_SELECTED_IMMUTABLE_CANDIDATE_ONLY')
  root=self.path.parent
  if self.budget is not None and not root.is_dir():raise ValueError('CAMPAIGN_EXISTING_FLAT_OWNER_ROOT')
  present=list(root.glob('campaign-attempt-[0-9][0-9].json'))
  if len(present)>=3:raise RuntimeError('MAXIMUM3_IMMUTABLE_ATTEMPTS')
  if any(json.loads(p.read_bytes()).get('candidateSHA256')==digest for p in present):raise ValueError('SAME_CANDIDATE_ALREADY_DISPATCHED_NO_RETRY_ATTEMPT')
  n=len(present)+1
  resolved=Path(candidate).resolve()
  receipt=attempt_fields(resolved,digest,n,self.now(),self.receipt['startedHostNs'],self.deadline_ns)
  allocation=ATTEMPT_RECORD_LIMIT
  if self.budget is not None and selected is not None and not self.budget.mock:
   from .paths import repository
   if resolved.suffix=='.zip':
    from .runtime_zip import archive_identity,selected_candidate
    expected=archive_identity();selected_candidate(resolved,digest)
   else:expected=repository()/'evidence/nativejournal17/candidates'/digest
   if resolved!=expected or any(type(receipt[k]) is not int or not 0<=receipt[k]<=ATTEMPT_TIME_MAX
                                for k in ('startedHostNs','originalCampaignStartedNs','originalDeadlineNs')):
    raise ValueError('CAMPAIGN_SELECTED_ATTEMPT_SOURCE_BOUND')
   allocation=selected_attempt_allocation(resolved)
  path=root/('campaign-attempt-%02d.json'%n)
  self._put(path,receipt,allocation=allocation)
  return {**receipt,'path':str(path)}

 def case(self,attempt_path,candidate_digest,context):
  if self.budget is not None:self.budget.tick('cases')
  self.check();path=Path(attempt_path).resolve();root=self.path.parent.resolve()
  if path.parent!=root or not path.is_file():raise ValueError('ACTUAL_CANDIDATE_ATTEMPT_RECEIPT')
  attempt=json.loads(path.read_bytes())
  if attempt.get('candidateSHA256')!=candidate_digest or attempt.get('originalCampaignStartedNs')!=self.receipt['startedHostNs'] or attempt.get('originalDeadlineNs')!=self.deadline_ns:raise ValueError('CASE_ORIGINAL_CANDIDATE_ATTEMPT_CLOCK')
  if path.name!='campaign-attempt-01.json':raise ValueError('CAMPAIGN_SELECTED_NORMAL_ATTEMPT_PATH')
  cases=root;existing=list(root.glob(path.stem+'-case-[0-9][0-9].json'))
  if len(existing)>=4:raise RuntimeError('NOMINAL_SHORT_LONG_AND_TWO_SEPARATE_FAULT_CASES_BOUND')
  if any(json.loads(p.read_bytes()).get('context')==context for p in existing):raise ValueError('EXACT_CASE_NO_AUTOMATIC_RESTART')
  value={'format':'aeris-product-case','version':1,'context':context,'candidateSHA256':candidate_digest,'attemptOrdinal':attempt['ordinal'],'startedHostNs':self.now(),'originalDeadlineNs':self.deadline_ns,'repairAttemptIncremented':False};self._put(cases/(path.stem+'-case-%02d.json'%(len(existing)+1)),value);return value
