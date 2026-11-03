"""Bounded in-memory adverse replay of actual originals, no actors or scratch."""
import copy,importlib.util,json,unittest
from pathlib import Path
from unittest.mock import patch
spec=importlib.util.spec_from_file_location('h12diagnose',Path(__file__).with_name('analyze.py'))
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class ActualOriginalTests(unittest.TestCase):
 def test_originals(self):
  d=m.analyze();self.assertEqual(d['failure']['clientSequence'],285)
  self.assertEqual(d['failure']['responseBytesReceived'],0)
  self.assertFalse(d['classification']['retryJustified'])
  self.assertEqual(d['writerTrace']['total'],0)
 def reject_json_mutation(self,path,mutate):
  original=m.raw
  def altered(p):
   b=original(p)
   if p==path:
    d=json.loads(b);mutate(d);return json.dumps(d).encode()
   return b
  with patch.object(m,'raw',altered),self.assertRaises(ValueError):m.analyze()
 def test_foreign_owner_pid(self):
  self.reject_json_mutation('evidence/betarc01/ROOT-LAUNCH-G106.json',lambda d:d.update(pid=1))
 def test_foreign_guardian_binding(self):
  self.reject_json_mutation('evidence/betarc01/g106/guardian/launch.json',lambda d:d['healthBinding'].update(instance='0'*32))
 def test_wrong_original_trace_reference(self):
  self.reject_json_mutation('evidence/betarc01/g106/guardian/closure.json',lambda d:d['ipcTraceRef'].update(sha256='0'*64))
 def test_corrupt_original_frame(self):
  original=m.raw
  def altered(p):
   b=original(p)
   if p=='evidence/betarc01/g106/reports/hosthealth-ipc-client.bin':b=b[:-1]+bytes([b[-1]^1])
   return b
  with patch.object(m,'raw',altered),self.assertRaises(ValueError):m.analyze()
 def test_cross_raw_endpoint_mismatch(self):
  original=m.decode
  def altered(b,**kw):
   d=original(b,**kw)
   if d['header']['role']=='client'and d['header']['pid']==43273:
    d=copy.deepcopy(d);d['header']['endpointIdentity'][0]+=1
   return d
  with patch.object(m,'decode',altered),self.assertRaises(ValueError):m.analyze()

if __name__=='__main__':unittest.main()
