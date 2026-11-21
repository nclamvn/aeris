"""Genuine Budget/event writers, seeded actor-disabled ownership only."""
from pathlib import Path
from types import SimpleNamespace
import json,sys,tempfile,unittest
from unittest.mock import patch
HERE=Path(__file__).parent
sys.path.insert(0,str(HERE.parents[2]))
sys.path.insert(0,str(HERE/'runtime/source'))
from aeris_runtime.metadata_budget import MetadataBudget,OWNERS,encoded
from aeris_runtime.product_runtime import WorkbenchRuntime,event_original_files
from aeris_runtime.public_ui_workload import PublicUIDriver
from aeris_runtime.lifecycle import Context

def owner_fixture(home,number,remaining):
 root=home/('case'+str(number));root.mkdir()
 inventory=lambda:{'metadataBytes':40*2**20+sum(p.stat().st_blocks*512 for p in home.rglob('*')if p.is_file())}
 budget=MetadataBudget(root/'metadata-budget',inventory,mock=True,free=lambda:100*2**30)
 with patch('aeris_runtime.integrated_release.enabled',return_value=False):budget.admit()
 with budget._locked():
  state=budget._state();state['remaining']['external_task']=remaining;state['releaseEscrow']={'release':'c'*64};budget._save(state)
 owner=WorkbenchRuntime.__new__(WorkbenchRuntime);owner.root=root;owner.budget=budget;owner.events=0;owner.digest='c'*64
 owner.case={'context':Context('run'+str(number),'epoch','boot','operator','generation','profile').value()}
 owner.event('UI_WORKLOAD_CONTEXT',{'source':'MOCK_COMPONENT_NOT_ANDROID'})
 return owner

class EventTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(prefix='unit-events-',dir=HERE);self.home=Path(self.tmp.name)
 def tearDown(self):self.tmp.cleanup()
 def test_360_original_ui_payloads_shared_owner_pool(self):
  remaining=OWNERS['external_task'];count=0
  for number in range(3):
   owner=owner_fixture(self.home,number,remaining)
   driver=PublicUIDriver(owner,{'device':SimpleNamespace(),'native':None,'context':owner.case['context']},lambda:None)
   for index in range(120):
    ref=driver.event('GENUINE_WRITER_MOCK_UI',{'index':index,'role':number,'caption':'Điều khiển','control':{'x':10+index,'y':200,'w':40,'h':40,'visible':True,'enabled':True}})
    raw=(owner.root/'reports/ui-workload.jsonl').read_bytes()[ref['offset']:ref['offset']+ref['bytes']]
    self.assertEqual(json.loads(raw)['data']['index'],index);count+=1
   files=event_original_files(owner.root,owner.digest,budget=owner.budget)
   self.assertEqual(len(files),len(set(files)))
   self.assertEqual({p.name for p in files},{'runtime-events.jsonl','runtime-event-details.jsonl','ui-workload.jsonl'})
   self.assertEqual(len((owner.root/'reports/ui-workload.jsonl').read_bytes().splitlines()),120)
   remaining=owner.budget.snapshot()['remaining']['external_task']
  self.assertEqual(count,360)
  self.assertLess(OWNERS['external_task']-remaining,OWNERS['external_task'])
  self.assertGreater(360*4096,OWNERS['external_task'])
 def test_cold_ranges_and_original_missing_torn_duplicate_refuse(self):
  owner=owner_fixture(self.home,0,OWNERS['external_task'])
  owner.event('SECOND',{'unmodified':'original-detail'})
  driver=PublicUIDriver(owner,{'device':SimpleNamespace(),'native':None,'context':owner.case['context']},lambda:None)
  driver.event('TEST',{'original':'kept'})
  self.assertEqual(len(event_original_files(owner.root,owner.digest,budget=owner.budget)),3)
  ui=owner.root/'reports/ui-workload.jsonl';original=ui.read_bytes();ui.unlink()
  with self.assertRaisesRegex(RuntimeError,'COMMITTED_STREAM_MISSING'):event_original_files(owner.root,owner.digest,budget=owner.budget)
  ui.write_bytes(original+b'{"torn":')
  with self.assertRaisesRegex(RuntimeError,'COMPLETE_PREFIX'):event_original_files(owner.root,owner.digest,budget=owner.budget)
  ui.write_bytes(original+original)
  with self.assertRaisesRegex(RuntimeError,'SOURCE_CONTEXT'):event_original_files(owner.root,owner.digest,budget=owner.budget)
  ui.write_bytes(original)
  path=owner.root/'reports/runtime-events.jsonl';rows=[json.loads(x)for x in path.read_bytes().splitlines()];rows[1]['detailRef']['offset']+=1;path.write_bytes(b''.join(encoded(x)for x in rows))
  with self.assertRaisesRegex(RuntimeError,'EXACT_DETAIL_REF'):event_original_files(owner.root,owner.digest,budget=owner.budget)

if __name__=='__main__':unittest.main()
