"""Test the exact source counter function; storage/authority are fixture boundaries."""
from contextlib import nullcontext
from pathlib import Path
from tempfile import TemporaryDirectory
import json
from seal_r2 import draft,publish,load,sha,BASE_PATH,AREA,use_selected

class StateFixture:
 def __init__(self,value):self.value={'counters':{'guardianRows':value}};self.saves=0
 def _locked(self):return nullcontext()
 def _state(self):return self.value
 def _ready(self,state):assert state is self.value
 def _save(self,state):assert state is self.value;self.saves+=1

def main():
 base,_,_,_,raw=draft()
 with TemporaryDirectory(prefix='.r2-counter-',dir=AREA)as temp:
  path=Path(temp)/'draft.zip';publish(path,raw);_,source,_,_=load(path,sha(raw),BASE_PATH,base)
  with use_selected(path,source):
   from aeris_runtime.metadata_budget import MetadataBudget,LIMITS
   assert LIMITS['guardianRows']==4200
   original=StateFixture(4200)
   try:MetadataBudget.tick(original,'guardianRows')
   except ValueError as e:assert str(e)=='METADATA_SOURCE_COUNTER:guardianRows'
   else:raise AssertionError('ORIGINAL_EXHAUSTION_NOT_REPRODUCED')
   active=StateFixture(0)
   for i in range(4200):assert MetadataBudget.tick(active,'guardianRows')==i+1
   try:MetadataBudget.tick(active,'guardianRows')
   except ValueError as e:assert str(e)=='METADATA_SOURCE_COUNTER:guardianRows'
   else:raise AssertionError('GUARD_4201_WAS_RELAXED')
   assert active.value['counters']['guardianRows']==original.value['counters']['guardianRows']==4200
   report={'status':'PASS','candidateDraftSHA256':sha(raw),'checks':['original-first-tick-refused-at4200','new-declared-role0-to4200','new-role4201-refused','original-counter-not-mutated'],'sourceCounterCeiling':4200,'counterImplementation':'ACTUAL_ZIP_MetadataBudget.tick','storageAndAuthority':'FIXTURE','actorStarted':False}
  (AREA/'r2-counter-proof.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(json.dumps(report,sort_keys=True))
if __name__=='__main__':main()
