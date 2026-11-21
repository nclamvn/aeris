"""Independent AD10 originals/physical-bound tests, not actor qualification."""
from pathlib import Path
import copy,gzip,hashlib,importlib.util,json,os,random,sys,tempfile,unittest
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
def load(name,path):
 spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
P=load('qualify12_diagnostic_codec',HERE.parent/'diagnostic_pack.py');D=load('qualify12_independent_diagnostic',HERE/'diagnostic_decoder.py')
ROLES=list(json.loads((HERE.parent/'runtime/source/aeris_runtime/assets/integrated-release.json').read_bytes())['steps'])
ALIASES={'install':'fresh-install','cold-first':'sdk-first','cold-second':'sdk-second','native-journey':'native-gate','archive-native':'unused-maintenance','short-polygon':'polygon','short-corridor':'corridor','app-restart':'native-restart','integrated-600':'integrated','ap-reboot-observation':'ap-observation'}
ORDER=[ALIASES.get(r['id'],r['id'])for r in ROLES]
CONTEXT={'format':'aeris-qualify12-diagnostic-context','version':1,'candidateSHA256':'a'*64,'profileSHA256':'b'*64,'roles':ORDER}

class DiagnosticQA(unittest.TestCase):
 def fixture(self,publish=None):
  tmp=tempfile.TemporaryDirectory(prefix='fixture-diagnostic-',dir=HERE);self.addCleanup(tmp.cleanup);path=Path(tmp.name)/'diagnostic.ad10'
  def write(target,raw,*,append):
   self.assertEqual(target,path);fd=os.open(target,os.O_WRONLY|os.O_CREAT,0o600)
   try:
    old=os.fstat(fd).st_size if append else 0;os.ftruncate(fd,old+len(raw));os.lseek(fd,old,os.SEEK_SET);self.assertEqual(os.write(fd,raw),len(raw));os.fsync(fd)
   finally:os.close(fd)
  return P.Journal(path,CONTEXT,publish=publish or write),path
 def test_all21_unseen_clock_history_originals_and_real_physical_envelope(self):
  journal,path=self.fixture();sample=json.loads(gzip.decompress((ROOT/'evidence/betasim-g3-life/boot08/history-442122615119791/result.bundle.gz').read_bytes()));rng=random.Random(10_910_2026);prior=0;originals=[]
  for i,role in enumerate(ORDER):
   value=copy.deepcopy(sample);capture=value['result']['runtime']['capture'];start=910000000000000+i*100000000000+rng.randrange(10**9)
   finished=start+59900000000+rng.randrange(10**9);capture.update(startedHostNs=start,finishedHostNs=finished,classifiedHostNs=finished+1000000000+rng.randrange(10**9))
   raw=P.canonical(value);ref=journal.append('history',raw,role=role,encoded_limit=4160 if not i else 128);originals.append(raw)
   self.assertEqual(D.verify(path.read_bytes(),ref,CONTEXT),raw)
   growth=len(journal.original)-prior;self.assertLessEqual(growth,8192 if not i else 128);prior=len(journal.original)
  rows=D.decode(path.read_bytes(),CONTEXT);self.assertEqual([r['raw']for r in rows[1:]],originals)
  rounded=path.stat().st_blocks*512;self.assertLessEqual(rounded,8192+20*128+4096)
  budget=P.full_campaign_budget(allocated=937984,cap=1152*1024);self.assertTrue(budget['admitted']);self.assertEqual(budget['futurePhysicalBoundBytes'],241664);self.assertEqual(budget['projectedBytes'],1152*1024)
  # Unknown source keeps the original additive236KiB above. The selected
  #204KiB proof comes only from actual held helper/source eligibility.
  from planning.betasimrc02.g0qualify12.history_phase import support_contract
  from aeris_runtime.product_inputs import CONTRACT
  proof=support_contract(json.loads(CONTRACT.read_bytes()));self.assertTrue(proof['supported'])
  selected=P.full_campaign_budget(allocated=1152*1024-204*1024,cap=1152*1024,source_eligibility=proof)
  self.assertTrue(selected['admitted']);self.assertEqual(selected['futurePhysicalBoundBytes'],204*1024);self.assertEqual(selected['projectedBytes'],1152*1024)
  self.assertFalse(P.full_campaign_budget(allocated=1152*1024-204*1024+4096,cap=1152*1024,source_eligibility=proof)['admitted'])
 def test_maximum_incompressible_original_and_failure_bit_are_lossless(self):
  journal,path=self.fixture();rng=random.Random(10109);raw=rng.randbytes(131072);ref=journal.append('result',raw,role=ORDER[0],failure=True)
  self.assertEqual(D.verify(path.read_bytes(),ref,CONTEXT),raw);self.assertTrue(D.decode(path.read_bytes(),CONTEXT)[-1]['failure']);self.assertLessEqual(path.stat().st_blocks*512,160*1024)
  with self.assertRaises(ValueError):journal.append('result',raw+b'x',role=ORDER[0],failure=True)
 def test_oversized_normal_refuses_before_publish_and_partial_io_poisoned(self):
  journal,path=self.fixture();raw=random.Random(3).randbytes(8192)
  with self.assertRaisesRegex(ValueError,'NORMAL_SOURCE_PROFILE_BOUND'):journal.append('result',raw,role=ORDER[0],encoded_limit=512)
  self.assertFalse(path.exists())
  calls=[]
  def partial(target,body,*,append):
   calls.append(body);target.write_bytes(body[:79]);raise OSError('fixture fsync uncertainty')
  journal,path=self.fixture(partial)
  with self.assertRaisesRegex(OSError,'fsync uncertainty'):journal.append('intent',b'whole original intent',role=ORDER[0])
  self.assertEqual(path.read_bytes(),calls[0][:79]);self.assertTrue(journal.poisoned)
  with self.assertRaisesRegex(ValueError,'UNCERTAIN_NO_RETRY'):journal.append('intent',b'retry',role=ORDER[0])
  self.assertEqual(len(calls),1)
 def test_torn_hash_role_context_and_reference_types_refuse(self):
  journal,path=self.fixture();ref=journal.append('intent',b'x',role=ORDER[0]);raw=path.read_bytes()
  for offset in (0,4,8,24,28,61,len(raw)-1):
   altered=bytearray(raw);altered[offset]^=0x55
   with self.subTest(offset=offset):
    with self.assertRaises((ValueError,TypeError)):D.decode(bytes(altered),CONTEXT)
    with self.assertRaises((ValueError,TypeError)):P.decode(bytes(altered),expected_context=CONTEXT)
  for key in ('version','logicalBytes','sequence'):
   altered={**ref,key:True}
   with self.subTest(key=key):
    with self.assertRaises(ValueError):P.read_reference(altered,expected_path=path,expected_context=CONTEXT)
  with self.assertRaises(ValueError):P.read_reference(ref,expected_path=path,expected_context={**CONTEXT,'candidateSHA256':'c'*64})
  alias=path.parent/'alias';os.link(path,alias)
  with self.assertRaises(ValueError):P.read_reference(ref,expected_path=path,expected_context=CONTEXT)
 def test_budget_invalid_or_one_extra_block_cannot_be_green(self):
  self.assertFalse(P.full_campaign_budget(allocated=937984+4096,cap=1152*1024)['admitted'])
  for allocated,cap in ((True,1152*1024),(-1,1152*1024),(0,True),(0,1152*1024+1)):
   with self.assertRaises(ValueError):P.full_campaign_budget(allocated=allocated,cap=cap)
 def test_history_clock_codec_cannot_reuse_changed_proof_or_forged_clock_crc(self):
  import zlib
  journal,path=self.fixture();sample=json.loads(gzip.decompress((ROOT/'evidence/betasim-g3-life/boot08/history-442122615119791/result.bundle.gz').read_bytes()));first=P.canonical(sample)
  journal.append('history',first,role=ORDER[0]);value=copy.deepcopy(sample);capture=value['result']['runtime']['capture'];capture.update(startedHostNs=100,finishedHostNs=200,classifiedHostNs=300);current=P.canonical(value)
  self.assertEqual(len(P.history_clock_delta(current,first)),24);ref=journal.append('history',current,role=ORDER[1],encoded_limit=128);blob=path.read_bytes();self.assertEqual(D.verify(blob,ref,CONTEXT),current)
  changed=copy.deepcopy(value);changed['result']['actorsAuthorized']=True;self.assertIsNone(P.history_clock_delta(P.canonical(changed),first))
  for invalid in(True,-1,2**64):
   changed=copy.deepcopy(value);changed['result']['runtime']['capture']['startedHostNs']=invalid;self.assertIsNone(P.history_clock_delta(P.canonical(changed),first))
  self.assertIsNone(P.history_clock_delta(current+b' ',first));self.assertIsNone(P.history_clock_delta(current,b'unknown base'))
  frame=journal.state['rows'][-1]['offset'];altered=bytearray(blob);altered[frame+64]^=1;body=altered[frame+64:];altered[frame+24:frame+28]=zlib.crc32(body).to_bytes(4,'little')
  for decoder in(lambda raw:D.decode(raw,CONTEXT),lambda raw:P.decode(raw,expected_context=CONTEXT)):
   with self.assertRaises(ValueError):decoder(bytes(altered))

if __name__=='__main__':unittest.main()
