"""Independent format/corruption checks. No actor or admission qualification."""
from pathlib import Path
import hashlib,importlib.util,os,sys,tempfile,unittest
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
def load(name,path):
 spec=importlib.util.spec_from_file_location(name,path);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value
P=load('qualify12_production_codec',HERE.parent/'runtime/source/aeris_runtime/member_pack.py')
D=load('qualify12_independent_codec',HERE/'independent_decoder.py')
CTX={'profile':'SIM_BETA_STORAGE_V1','role':'integrated','case':'m3501','sourceSHA256':'a'*64,'owner':'guardian'}

class CodecQA(unittest.TestCase):
 def built(self):
  encoder=P.Encoder(CTX);expected={}
  for name,raw,sealed in [('launch.json',b'{"source":"'+b'a'*64+b'"}',True),('health-audit.bin',os.urandom(2048),False),('console.txt',b'exact original stdout\n'*100,False),('health-audit.bin',b'source repeated audit '*200,True),('console.txt',b'closed\n',True)]:
   token,encoded=encoder.prepare(name,raw,final=sealed);self.assertLessEqual(len(encoded),len(raw)+64+(256 if not encoder.physical else 0));encoder.commit(token);expected[name]=expected.get(name,b'')+raw
  return encoder,expected
 def test_independent_interleaved_roundtrip_and_prefix_references(self):
  encoder,expected=self.built();blob=bytes(encoder.physical);parsed=D.decode(blob,CTX)
  self.assertEqual(set(parsed['members']),set(expected))
  for name,raw in expected.items():self.assertEqual(D.verify(blob,encoder.reference(name),sealed=True),raw)
  self.assertEqual(parsed['throughSequence'],5)
 def test_incompressible_raw_fallback_unchanged_and_bounded(self):
  encoder=P.Encoder(CTX);raw=os.urandom(131072);token,out=encoder.prepare('console.txt',raw,final=True);encoder.commit(token)
  self.assertLessEqual(len(out),len(raw)+64+256);self.assertEqual(D.verify(bytes(encoder.physical),encoder.reference('console.txt'),True),raw)
 def test_corruption_torn_unknown_duplicate_and_trailing_refuse(self):
  encoder,_=self.built();blob=bytes(encoder.physical)
  corrupt=[]
  for at in (0,4,6,16,24,28,len(blob)-1):
   value=bytearray(blob);value[at]^=0x7f;corrupt.append(bytes(value))
  corrupt.extend((blob[:63],blob[:-1],blob+b'\0',blob+blob))
  for raw in corrupt:
   with self.subTest(size=len(raw),head=hashlib.sha256(raw).hexdigest()[:8]):
    with self.assertRaises((ValueError,TypeError)):D.decode(raw,CTX)
    with self.assertRaises((ValueError,TypeError)):P.decode(raw,expected_context=CTX)
 def test_unknown_header_bits_and_typed_reference_reject_malleability(self):
  encoder=P.Encoder(CTX);token,_=encoder.prepare('console.txt',b'x',final=True);encoder.commit(token);blob=bytes(encoder.physical);ref=encoder.reference('console.txt')
  bad=bytearray(blob);bad[3]|=128
  with self.assertRaises(ValueError):D.decode(bytes(bad),CTX)
  with self.assertRaises(ValueError):P.decode(bytes(bad),expected_context=CTX)
  for key in ('throughSequence','logicalBytes'):
   altered={**ref,key:True}
   with self.subTest(key=key):
    with self.assertRaises(ValueError):D.verify(blob,altered)
    with self.assertRaises(ValueError):P.verify_reference(blob,altered)
 def test_recomputed_crc_cannot_override_full_member_sha_or_failure_provenance(self):
  import zlib
  encoder=P.Encoder(CTX);token,_=encoder.prepare('console.txt',b'x',final=True);encoder.commit(token);original=bytes(encoder.physical);ref=encoder.reference('console.txt')
  at=16+int.from_bytes(original[10:12],'little');self.assertEqual(original[at+3]&1,0)
  altered=bytearray(original);altered[at+16]^=1;end=at+16+int.from_bytes(altered[at+10:at+12],'little');altered[at+12:at+16]=zlib.crc32(altered[at:at+12]+b'\0'*4+altered[at+16:end]).to_bytes(4,'little')
  for decoder in (lambda raw:D.decode(raw,CTX),lambda raw:P.decode(raw,expected_context=CTX)):
   with self.assertRaises(ValueError):decoder(bytes(altered))
  failed=bytearray(original);failed[at+3]|=4;failed[at+12:at+16]=zlib.crc32(failed[at:at+12]+b'\0'*4+failed[at+16:end]).to_bytes(4,'little')
  changed={**ref,'physicalSHA256':hashlib.sha256(failed).hexdigest(),'failureOnly':True}
  self.assertEqual(D.verify(bytes(failed),changed),b'x')
  with self.assertRaises(ValueError):D.verify(bytes(failed),changed,True)
  with self.assertRaises(ValueError):P.verify_reference(bytes(failed),changed,require_sealed=True)
 def test_uncertain_publication_and_wrong_tokens_never_reuse(self):
  encoder=P.Encoder(CTX);token,_=encoder.prepare('console.txt',b'pending')
  with self.assertRaises(ValueError):encoder.commit(object())
  encoder.abandon_uncertain(token)
  with self.assertRaises(ValueError):encoder.commit(token)
  with self.assertRaises(ValueError):encoder.prepare('console.txt',b'retry')
  with self.assertRaises(ValueError):encoder.reference('console.txt')
 def test_physical_aliases_and_prefix_substitution_refuse(self):
  encoder,_=self.built();blob=bytes(encoder.physical);reference=encoder.reference('console.txt')
  with tempfile.TemporaryDirectory(prefix='fixture-codec-',dir=HERE)as name:
   root=Path(name);path=root/'normal-evidence.pack';path.write_bytes(blob)
   self.assertEqual(P.read_reference(path,reference,require_sealed=True),D.verify(blob,reference,True))
   alias=root/'alias';alias.symlink_to(root,target_is_directory=True)
   with self.assertRaises(ValueError):P.read_reference(alias/'normal-evidence.pack',reference)
   hard=root/'hard';os.link(path,hard)
   with self.assertRaises(ValueError):P.read_reference(path,reference)

if __name__=='__main__':unittest.main()
