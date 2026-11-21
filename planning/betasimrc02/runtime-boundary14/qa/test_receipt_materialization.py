"""Actual fixed receipt future/physical conservation; fixture ASOF data only."""
from pathlib import Path
from contextlib import contextmanager,ExitStack
import importlib,json,os,sys,tempfile,unittest
from unittest.mock import patch
HERE=Path(__file__).resolve().parent;BASE=HERE.parent;ROOT=BASE.parents[2]
sys.path[:0]=[str(BASE/'runtime/source'),str(ROOT),str(HERE)];sys.dont_write_bytecode=True
from test_receipt_independent import fixture_receipt
from aeris_runtime import audit_receipt as R,receipt_codec as C
A=importlib.import_module('planning.betasimrc02.runtime-boundary14.administrative')
D=importlib.import_module('planning.betasimrc02.runtime-boundary14.diagnostic_pack');L=importlib.import_module('planning.betasimrc02.runtime-boundary14.lifecycle')
class ReceiptMaterializationQA(unittest.TestCase):
 @contextmanager
 def fixture(self):
  with tempfile.TemporaryDirectory(prefix='receipt-cut-',dir=HERE)as name,ExitStack()as stack:
   root=Path(name);envelope=root/'diagnostics';home=envelope/'run';home.mkdir(parents=True);policy=json.loads((BASE/'runtime/source/aeris_runtime/assets/runtime-boundary.json').read_bytes());policy['offlineReceiptRef']=None;asset=root/'boundary-fixture.json';asset.write_bytes(R.canonical(policy))
   for obj,key,value in((L,'ROOT',root),(L,'ENVELOPE_ROOT',envelope),(L,'EVIDENCE',home),(L,'_POISONED',set()),(A,'PACK',home/'control.pack10'),(A,'RAW',{k:home/('root-'+k+'.raw10')for k in('stdout','stderr')}),(R,'ASSET',asset)):stack.enter_context(patch.object(obj,key,value))
   yield root,home,policy,asset
 def publish(self,home,policy,asset):
  value=fixture_receipt();value.update(producerSHA256=policy['offlineProducerRef']['sha256'],producerRole='OFFLINE_ONLY_NO_ACTORS',decoderSHA256=R.sha(Path(C.__file__).read_bytes()));raw=R.canonical(value);self.assertLessEqual(len(raw),4096);path=home/'offline-audit-receipt.json';ref=L.write_new(path,raw);policy['offlineReceiptRef']=ref;asset.write_bytes(R.canonical(policy));return path,raw
 def test_same_original4k_moves_future_to_actual_exactly_once(self):
  with self.fixture()as(root,home,policy,asset):
   before=L.physical(L.ENVELOPE_ROOT);one=D.offline_receipt_future(allocated=before);self.assertEqual(one['futureBytes'],4096);self.assertEqual(one['materializedBytes'],0)
   path,raw=self.publish(home,policy,asset);actual=L.physical(L.ENVELOPE_ROOT);two=D.offline_receipt_future(allocated=actual)
   self.assertEqual(actual-before,4096);self.assertEqual(two['futureBytes'],0);self.assertEqual(two['materializedBytes'],4096);self.assertEqual(before+one['futureBytes'],actual+two['futureBytes']);self.assertEqual(D.offline_receipt_future(allocated=actual),two);self.assertEqual(path.read_bytes(),raw)
 def test_torn_foreign_unbound_and_mixed_producer_never_credit(self):
  for mode in('torn','foreign','unbound','producer'):
   with self.subTest(mode=mode),self.fixture()as(root,home,policy,asset):
    path,raw=self.publish(home,policy,asset)
    if mode=='torn':path.write_bytes(raw[:-1])
    elif mode=='foreign':policy['offlineReceiptRef']['path']='diagnostics/run/foreign.json';(home/'foreign.json').write_bytes(raw)
    elif mode=='unbound':policy['offlineReceiptRef']=None
    else:policy['offlineProducerRef']['sha256']='0'*64
    asset.write_bytes(R.canonical(policy))
    with self.assertRaises((ValueError,OSError)):D.offline_receipt_future(allocated=L.physical(L.ENVELOPE_ROOT))
 def test_stale_omitted_membership_and_cut_drift_cannot_use_large_aggregate(self):
  with self.fixture()as(root,home,policy,asset):
   self.publish(home,policy,asset);actual=L.physical(L.ENVELOPE_ROOT)
   with self.assertRaisesRegex(ValueError,'SAME_COLD_ALLOCATION_CUT'):D.offline_receipt_future(allocated=actual-4096)
   other=root/'unrelated-envelope';other.mkdir();(other/'unrelated.bin').write_bytes(b'x'*4096)
   with patch.object(L,'ENVELOPE_ROOT',other):
    with self.assertRaisesRegex(ValueError,'STABLE_MEMBERSHIP'):D.offline_receipt_future(allocated=L.physical(other))
   physical=L.physical;calls=[]
   def drift(where):
    calls.append(1)
    if len(calls)==2:(home/'concurrent-added.bin').write_bytes(b'changed cut')
    return physical(where)
   with patch.object(L,'physical',side_effect=drift):
    with self.assertRaises(ValueError):D.offline_receipt_future(allocated=actual)
if __name__=='__main__':unittest.main()
