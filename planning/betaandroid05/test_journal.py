from pathlib import Path
from unittest.mock import patch
import sys,os,unittest
R=Path(__file__).resolve().parents[2];sys.path[:0]=[str(R/'planning/betaandroid01/runtime/source'),str(R)];os.environ['AERIS_REPOSITORY_ROOT']=str(R)
from aeris_runtime import domain_forensic as F
from planning.betaandroid02.test_index import fixture,AUTH,G,ZERO,MAGIC,sha
class Journal(unittest.TestCase):
 def check(self,events):
  scan,head=fixture(events);_,genesis=fixture([('FRESH_INIT',[AUTH])])
  with patch.object(F,'native_tar',return_value=scan),patch.object(F,'anchor',return_value={'registryHead':genesis,'authorizationSHA256':AUTH}):return F.inspect('/mock','f'*64,'c'*64)
 def events(self):return[('FRESH_INIT',[AUTH]),('GEN_BEGIN',[G]),('GEN_COMMIT',['@previous',G,str(len(MAGIC)),ZERO,'0','1'])]
 def test_empty_open_never_inferred_closed(self):
  v=self.check(self.events());self.assertFalse(v['allObservedJournalsClosed']);self.assertEqual(v['journalStates'][0]['disposition'],'OPEN');self.assertFalse(v['G1Acceptance'])
 def test_original_close_is_reported_not_fabricated(self):
  v=self.check(self.events()+[('CLOSE',[G,'0',str(len(MAGIC)),ZERO,'UNUSED',sha(MAGIC),'d'*64])]);self.assertTrue(v['allObservedJournalsClosed']);self.assertFalse(v['archiveDispatched']);self.assertFalse(v['resetDispatched'])
 def test_pending_registry_refused(self):
  with self.assertRaises(ValueError):self.check([('FRESH_INIT',[AUTH]),('GEN_BEGIN',[G])])
 def test_unknown_row_refused(self):
  with self.assertRaises(ValueError):self.check([('FRESH_INIT',[AUTH]),('UNRECOGNIZED',['x'])])
 def test_failure_anchor_retained_originals(self):self.assertEqual(F.failure_anchor()['expectedGeneration'],'bdee3859dfc841aaaa1e5e92e918e06d')
if __name__=='__main__':unittest.main()
