"""Finite typed-state proof, not actor or nominal workload qualification."""
from pathlib import Path
import hashlib,importlib.util,json,sys,unittest,zlib
ROOT=Path(__file__).resolve().parents[4];AREA=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(AREA/'runtime/source'),str(ROOT)]
from aeris_runtime.metadata_budget import OWNERS,CLOSING_OWNERS,CLOSURE
from aeris_runtime.integrated_release import config
from aeris_runtime import escrow_codec as C
def sha(v):return hashlib.sha256(str(v).encode()).hexdigest()
def state(at=21):
 p=config();v=dict(release=sha('release'),planSHA256=sha('plan'),mockOnly=False,sourceIdentity=sha('source'),remaining=dict(OWNERS),closureRemaining=CLOSURE,closingOwners=dict(CLOSING_OWNERS),completed=at,active=None,history=[dict(slot=p['steps'][i]['slot'],terminalSHA256=sha(('terminal',i)),ledgerSHA256=sha(('ledger',i)))for i in range(at)],exportUsedBytes=192*2**20,previousSHA256=sha('previous'),sequence=42)
 return p,v
class CodecTests(unittest.TestCase):
 def test_maximum_all21_history_and_active20_lossless(self):
  for count in range(22):
   p,v=state(count);ctx=C.context(p,OWNERS,CLOSING_OWNERS,CLOSURE)
   if count<21:v['active']={'slot':p['steps'][count]['slot'],'sourceIdentity':v['sourceIdentity'],'entryMetadataBytes':101*2**20,'ownerPID':2**32-1}
   raw=C.canonical(v);wire=C.encode(raw,ctx);self.assertEqual(C.decode(wire,ctx),raw);self.assertLessEqual(len(wire),C.MAX_ENCODED);self.assertLess(C.MAX_ENCODED,4096);self.assertLessEqual(len(raw),8192)
 def test_torn_trailing_corruption_and_wrong_context(self):
  p,v=state();ctx=C.context(p,OWNERS,CLOSING_OWNERS,CLOSURE);raw=C.canonical(v);wire=C.encode(raw,ctx)
  for bad in(wire[:-1],wire+b'x',wire[:100]+bytes([wire[100]^1])+wire[101:]):
   with self.assertRaises(ValueError):C.decode(bad,ctx)
  fields=list(C.HEADER.unpack_from(wire));payload=bytearray(wire[C.HEADER.size:]);payload[0]^=1;fields[5]=0;fields[5]=zlib.crc32(C.HEADER.pack(*fields)+payload)
  with self.assertRaisesRegex(ValueError,'LOGICAL_ORIGINAL_SHA'):C.decode(C.HEADER.pack(*fields)+payload,ctx)
  altered=dict(OWNERS);altered['campaign']+=1;wrong=C.context(p,altered,CLOSING_OWNERS,CLOSURE)
  with self.assertRaisesRegex(ValueError,'SOURCE_CONTEXT'):C.decode(wire,wrong)
 def test_boolean_extra_keys_overflow_and_noncanonical(self):
  p,v=state();ctx=C.context(p,OWNERS,CLOSING_OWNERS,CLOSURE)
  for field,bad in(('sequence',True),('exportUsedBytes',192*2**20+1),('completed',22)):
   copy=dict(v);copy[field]=bad
   with self.assertRaises(ValueError):C.encode(C.canonical(copy),ctx)
  copy=dict(v);copy['foreign']='not dropped'
  with self.assertRaises(ValueError):C.encode(C.canonical(copy),ctx)
  with self.assertRaises(ValueError):C.encode(json.dumps(v).encode(),ctx)
if __name__=='__main__':unittest.main()
