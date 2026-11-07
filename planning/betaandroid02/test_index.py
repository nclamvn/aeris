"""Mock index semantics; real TAR/UID replay is a separate runtime gate."""
from pathlib import Path
import base64,copy,hashlib,json,sys,unittest
R=Path(__file__).resolve().parents[2];sys.path[:0]=[str(R),str(R/'planning/nativejournal17')]
from planning.betaandroid02.archive_index import verify_archive_index,INDEX_MAGIC,ZERO
from receiver17 import MAGIC
sha=lambda b:hashlib.sha256(b).hexdigest()
AUTH='a'*64;G='b'*32
def fixture(events):
 head=ZERO;rows=[]
 for i,(kind,fields)in enumerate(events,1):
  fields=[head if v=='@previous'else v for v in fields];payload=base64.b64encode('\t'.join(fields).encode()).decode();body=f'{i}\t{head}\t{kind}\t{payload}'.encode();head=sha(body);rows.append(body+b'\t'+head.encode()+b'\n')
 index=INDEX_MAGIC+b''.join(rows);originals={'files/product-input-registry17/highwater.aj17':index}
 if any(k=='GEN_COMMIT'for k,f in events):originals['files/product-input01/'+G+'.aj02']=MAGIC
 scan={'inputOriginals':originals,'files':{n:{'bytes':len(b),'sha256':sha(b)}for n,b in originals.items()},'inputBytes':sum(map(len,originals.values())),'tarSHA256':'f'*64}
 return scan,head
class Index(unittest.TestCase):
 def verify(self,events,**kw):
  scan,head=fixture(events);return verify_archive_index(scan,head,source_candidate='c'*64,archive_receivers={},fresh_authorization=AUTH,**kw)
 def test_genesis(self):self.assertEqual(self.verify([('FRESH_INIT',[AUTH])])['counters']['committedGenerations'],0)
 def test_zero_input_closed_generation(self):
  events=[('FRESH_INIT',[AUTH]),('GEN_BEGIN',[G]),('GEN_COMMIT',['@previous',G,str(len(MAGIC)),ZERO,'0','1']),('CLOSE',[G,'0',str(len(MAGIC)),ZERO,'UNUSED',sha(MAGIC),'d'*64])]
  q=self.verify(events,require_selected_closed=[G]);self.assertEqual(q['activeJournals'],1);self.assertEqual(q['counters']['committedRecords'],0)
 def test_wrong_authorization(self):
  with self.assertRaises(ValueError):self.verify([('FRESH_INIT',['b'*64])])
 def test_duplicate_genesis(self):
  with self.assertRaises(ValueError):self.verify([('FRESH_INIT',[AUTH]),('FRESH_INIT',[AUTH])])
 def test_unknown_kind(self):
  with self.assertRaises(ValueError):self.verify([('FRESH_INIT',[AUTH]),('HACK',[])])
 def test_pending_generation(self):
  with self.assertRaises(ValueError):self.verify([('FRESH_INIT',[AUTH]),('GEN_BEGIN',[G])])
 def test_missing_selected(self):
  with self.assertRaises(ValueError):self.verify([('FRESH_INIT',[AUTH])],require_selected_closed=[G])
 def test_not_closed(self):
  e=[('FRESH_INIT',[AUTH]),('GEN_BEGIN',[G]),('GEN_COMMIT',['@previous',G,str(len(MAGIC)),ZERO,'0','1'])]
  with self.assertRaises(ValueError):self.verify(e,require_selected_closed=[G])
 def test_tamper(self):
  scan,h=fixture([('FRESH_INIT',[AUTH])]);n='files/product-input-registry17/highwater.aj17';scan['inputOriginals'][n]=scan['inputOriginals'][n].replace(b'FRESH_INIT',b'FRESH_INIX')
  with self.assertRaises(ValueError):verify_archive_index(scan,h,source_candidate='c'*64,archive_receivers={},fresh_authorization=AUTH)
 def test_unbound_cannot_accept_fresh(self):
  scan,h=fixture([('FRESH_INIT',[AUTH])])
  with self.assertRaises(ValueError):verify_archive_index(scan,h,source_candidate='c'*64,archive_receivers={})
if __name__=='__main__':unittest.main()
