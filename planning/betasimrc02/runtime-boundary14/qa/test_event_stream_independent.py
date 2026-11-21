"""Independent append conservation; actor-disabled ownership seed, not mission qualification."""
from pathlib import Path
import hashlib,importlib.util,json,os,random,sys,tempfile,unittest
from types import SimpleNamespace
from unittest.mock import patch
HERE=Path(__file__).resolve().parent;BASE=HERE.parent
sys.path[:0]=[str(BASE/'runtime/source'),str(BASE.parents[2])]
sys.dont_write_bytecode=True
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

def digest(raw):return hashlib.sha256(raw).hexdigest()
class EventIndependentQA(unittest.TestCase):
 def test_360_payloads_exact_original_offsets_sha_counts_and_shared_charge(self):
  with tempfile.TemporaryDirectory(prefix='event-proof-',dir=HERE)as name:
   home=Path(name);remaining=OWNERS['external_task'];rng=random.Random(1360);total=0
   for number in range(3):
    owner=owner_fixture(home,number,remaining);driver=PublicUIDriver(owner,{'device':SimpleNamespace(),'native':None,'context':owner.case['context']},lambda:None);path=owner.root/'reports/ui-workload.jsonl';expected=[];offset=0
    for index in range(120):
     data={'index':index,'mission':'polygon'if number%2==0 else'corridor','observationSHA256':digest(rng.randbytes(32)),'caption':'Điều khiển khảo sát','sourceOriginal':rng.randbytes(640).hex(),'control':{'x':100,'y':250,'visible':True,'enabled':True}}
     ref=driver.event('UI_OBSERVATION_SOURCE_FIXTURE',data);body=path.read_bytes()[ref['offset']:ref['offset']+ref['bytes']]
     self.assertEqual(ref['offset'],offset);self.assertEqual(ref['sha256'],digest(body));self.assertEqual(encoded(json.loads(body)),body);self.assertEqual(json.loads(body)['data'],data);self.assertEqual(json.loads(body)['sequence'],index+1);expected.append(body);offset+=len(body);total+=1
    self.assertEqual(path.read_bytes(),b''.join(expected));self.assertEqual(owner.budget.snapshot()['uiWorkloadCount'],120)
    originals=event_original_files(owner.root,owner.digest,budget=owner.budget);self.assertEqual(originals.count(path),1);self.assertEqual(len(originals),len(set(originals)))
    spent=remaining-owner.budget.snapshot()['remaining']['external_task'];self.assertGreaterEqual(spent,path.stat().st_blocks*512);remaining-=spent
    for i in range(8):driver.event('FILL_TO_ORIGINAL_BOUND',{'index':120+i})
    before=owner.budget.snapshot();old=path.read_bytes()
    with self.assertRaisesRegex(RuntimeError,'EVENT128_BOUND'):driver.event('FORBIDDEN129',{})
    self.assertEqual(owner.budget.snapshot(),before);self.assertEqual(path.read_bytes(),old)
    remaining=owner.budget.snapshot()['remaining']['external_task']
   self.assertEqual(total,360);self.assertGreater(360*4096,OWNERS['external_task']);self.assertGreater(remaining,0)
 def test_partial_ui_append_no_refund_normal_acceptance_or_prefix_loss(self):
  with tempfile.TemporaryDirectory(prefix='event-fault-',dir=HERE)as name:
   owner=owner_fixture(Path(name),0,OWNERS['external_task']);driver=PublicUIDriver(owner,{'device':SimpleNamespace(),'native':None,'context':owner.case['context']},lambda:None);driver.event('ORIGINAL',{'keep':'all original bytes'});path=owner.root/'reports/ui-workload.jsonl';prefix=path.read_bytes();before=owner.budget.snapshot();write=os.write;hits=[];primary=OSError('QA partial original UI payload')
   def broken(fd,body):
    if os.fstat(fd).st_ino==path.stat().st_ino:
     if hits:raise primary
     hits.append(1);return write(fd,body[:7])
    return write(fd,body)
   with patch('aeris_runtime.metadata_budget.os.write',side_effect=broken):
    with self.assertRaises(OSError)as got:driver.event('TORN',{'observed':'complete original supplied to producer'})
   self.assertIs(got.exception,primary);self.assertTrue(path.read_bytes().startswith(prefix));self.assertEqual(len(path.read_bytes()),len(prefix)+7);after=owner.budget.snapshot();self.assertEqual(after['phase'],'FAILURE_DRAIN');self.assertLessEqual(after['remaining']['external_task'],before['remaining']['external_task']);self.assertEqual(after['remaining']['dto'],before['remaining']['dto']);self.assertEqual(after['uiWorkloadCount'],2)
   with self.assertRaises((RuntimeError,ValueError)):event_original_files(owner.root,owner.digest,budget=owner.budget)
   saved=path.read_bytes()
   with self.assertRaises((RuntimeError,ValueError)):driver.event('NO_NORMAL_AFTER_FAILURE',{})
   self.assertEqual(path.read_bytes(),saved)
if __name__=='__main__':unittest.main()
