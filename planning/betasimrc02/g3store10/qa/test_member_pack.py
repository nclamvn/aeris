import importlib.util,random,struct,unittest
from pathlib import Path

SOURCE=Path(__file__).parents[1]/'runtime/source/aeris_runtime/member_pack.py'
spec=importlib.util.spec_from_file_location('store10_member_pack',SOURCE);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
CTX={'profile':m.PROFILE,'role':'integrated','case':'r001','sourceSHA256':'a'*64,'owner':'guardian'}

class MemberPackTests(unittest.TestCase):
 def test_exact_interleaved_dictionary_and_prefixes(self):
  enc=m.Encoder(CTX);refs=[]
  for name,raw,final in [('launch.json',b'{"source":"real fixture"}\n',True),('health-audit.bin',b'abc'*200,False),('console.txt',b'device\n',False),('health-audit.bin',b'abc'*200+b'next',True),('console.txt',b'',True)]:
   token,body=enc.prepare(name,raw,final=final)
   # Pending bytes cannot be certified before the durable publication seam.
   with self.assertRaisesRegex(ValueError,'COMMITTED'):enc.reference(name)
   reference=enc.commit(token);refs.append((bytes(enc.physical),reference))
  for raw,ref in refs:
   decoded=m.verify_reference(raw,ref)
   self.assertEqual(len(decoded),ref['logicalBytes'])
  self.assertEqual(m.verify_reference(*refs[-2],require_sealed=True),b'abc'*400+b'next')
 def test_raw_fallback_bound_and_noncompressible_exactness(self):
  for seed in range(7):
   raw=random.Random(seed).randbytes(8192);e=m.Encoder(CTX);token,body=e.prepare('console.txt',raw,final=True)
   # First frame additionally carries fixed source context, not hidden credit.
   header=m._frame(0,0,m.canonical(CTX),b'')
   self.assertLessEqual(len(body)-len(header),len(raw)+48)
   ref=e.commit(token);self.assertEqual(m.verify_reference(bytes(e.physical),ref,require_sealed=True),raw)
 def test_torn_crc_sha_sequence_dictionary_and_trailing_rejected(self):
  e=m.Encoder(CTX)
  for part in (b'prefix'*1000,b'prefix'*1000+b'tail'):
   t,_=e.prepare('health-audit.bin',part);e.commit(t)
  raw=bytes(e.physical);ref=e.reference('health-audit.bin')
  for cut in (1,20,63,len(raw)-1):
   with self.assertRaises(ValueError):m.decode(raw[:cut])
  for offset in (0,10,len(raw)-1):
   bad=bytearray(raw);bad[offset]^=1
   with self.assertRaises(ValueError):m.decode(bytes(bad))
  with self.assertRaises(ValueError):m.decode(raw+b'garbage')
  bad=dict(ref,logicalSHA256='b'*64)
  with self.assertRaisesRegex(ValueError,'LOGICAL_JOIN'):m.verify_reference(raw,bad)
 def test_singletons_unknown_member_and_uncertain_cannot_retry(self):
  e=m.Encoder(CTX)
  with self.assertRaises(ValueError):e.prepare('arbitrary-path',b'x')
  t,_=e.prepare('launch.json',b'{}',final=True);e.commit(t)
  with self.assertRaises(ValueError):e.prepare('launch.json',b'{}',final=True)
  t,_=e.prepare('console.txt',b'x');e.abandon_uncertain(t)
  with self.assertRaises(ValueError):e.prepare('console.txt',b'x')
  with self.assertRaises(ValueError):e.commit(t)
 def test_context_and_final_seal_no_authority_from_metadata(self):
  e=m.Encoder(CTX);t,_=e.prepare('health-audit.bin',b'pending');ref=e.commit(t)
  with self.assertRaisesRegex(ValueError,'NOT_SEALED'):m.verify_reference(bytes(e.physical),ref,require_sealed=True)
  with self.assertRaises(ValueError):m.decode(bytes(e.physical),expected_context={**CTX,'case':'m3401'})
  self.assertEqual(m.HEADER.size,16)
 def test_large_json_chunked_only_final_footer_seals(self):
  raw=random.Random(77).randbytes(128*1024);e=m.Encoder(CTX)
  t,_=e.prepare('phase-timing.json',raw,final=True);ref=e.commit(t)
  self.assertEqual(ref['throughSequence'],4)
  self.assertEqual(m.verify_reference(bytes(e.physical),ref,require_sealed=True),raw)
  self.assertLessEqual(len(e.physical),len(raw)+4*16+32+4096)
 def test_failure_flag_cannot_be_removed_from_locator(self):
  e=m.Encoder(CTX);t,_=e.prepare('closure.json',b'{"durablyDrained":true}',final=True,failure_only=True);ref=e.commit(t)
  self.assertEqual(m.verify_reference(bytes(e.physical),ref),b'{"durablyDrained":true}')
  with self.assertRaises(ValueError):m.verify_reference(bytes(e.physical),{**ref,'failureOnly':False})
  with self.assertRaises(ValueError):m.verify_reference(bytes(e.physical),ref,require_sealed=True)

if __name__=='__main__':unittest.main()
