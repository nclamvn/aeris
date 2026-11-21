"""Receipt DATA fixtures from retained original bytes; not a fresh offline audit."""
from pathlib import Path
from copy import deepcopy
import base64,gzip,hashlib,json,os,sys,tempfile,unittest
HERE=Path(__file__).resolve().parent;BASE=HERE.parent;ROOT=BASE.parents[2]
sys.path[:0]=[str(BASE/'runtime/source'),str(ROOT)];sys.dont_write_bytecode=True
from aeris_runtime import receipt_codec as C
from aeris_runtime.obligation_reader import read_original

def fixture_receipt():
 old=json.loads(gzip.decompress((ROOT/'evidence/betasim-g3-life/boot08/history-442122615119791/result.bundle.gz').read_bytes()))
 streams={k:dict(old[k])for k in('stdout','stderr')}
 return {'format':'aeris-offline-historical-audit-receipt','version':1,'scope':'AS_OF_AUDIT','actorsAuthorized':False,'currentArchiveIntegrityClaim':False,'currentCandidateQualification':'NOT_CHECKED','archiveBaselineSHA256':C.EXPECTED_ARCHIVE_BASELINES,'policySHA256':C.EXPECTED_POLICY,'gateSourceSHA256':C.EXPECTED_GATE,'historicalCompleteness':'INCOMPLETE_KNOWN_GAP','knownHistoricalGap':C.KNOWN_GAP,'original':{**streams,'exit':0,'startedHostNs':1,'finishedHostNs':2,'checkerSHA256':C.EXPECTED_CHECKER}}
def replace_report(value,change):
 report=json.loads(base64.b64decode(value['original']['stdout']['base64']));change(report);raw=C.canonical(report);value['original']['stdout']={'base64':base64.b64encode(raw).decode(),'bytes':len(raw),'sha256':C.sha(raw)}
class ReceiptIndependentQA(unittest.TestCase):
 def test_exact_old_original_bytes_remain_incomplete_asof_no_actor_authority(self):
  value=fixture_receipt();raw=C.canonical(value);self.assertLessEqual(len(raw),4096);decoded=C.decode_receipt(raw)
  self.assertEqual(decoded['historicalCompleteness'],'INCOMPLETE_KNOWN_GAP');self.assertEqual(decoded['scope'],'AS_OF_AUDIT');self.assertFalse(decoded['actorsAuthorized']);self.assertFalse(decoded['currentArchiveIntegrityClaim']);self.assertEqual(decoded['currentCandidateQualification'],'NOT_CHECKED')
  # Old/legacy PASS is retained as inert fixture DATA, never current proof.
  value['legacyRuntimeProof']={'currentRuntimeSourceIntegrity':'PASS','candidateSHA256':'a'*64}
  try:decoded=C.decode_receipt(C.canonical(value))
  except ValueError:return # Strict rejection of unknown legacy proof is also safe.
  self.assertEqual(decoded['currentCandidateQualification'],'NOT_CHECKED');self.assertFalse(decoded['actorsAuthorized'])
 def test_foreign_tool_baseline_authority_clocks_hashes_and_types_refuse(self):
  changes=[lambda v:v.update(actorsAuthorized=True),lambda v:v.update(scope='CURRENT_RUNTIME'),lambda v:v.update(currentArchiveIntegrityClaim=True),lambda v:v.update(currentCandidateQualification='PASS'),lambda v:v.update(policySHA256='0'*64),lambda v:v.update(gateSourceSHA256='0'*64),lambda v:v.update(archiveBaselineSHA256='0'*64),lambda v:v['original'].update(checkerSHA256='0'*64),lambda v:v['original'].update(exit=True),lambda v:v['original'].update(startedHostNs=4),lambda v:v['original']['stdout'].update(sha256='0'*64),lambda v:v['original']['stdout'].update(bytes=True)]
  for change in changes:
   with self.subTest(change=change):
    value=fixture_receipt();change(value)
    with self.assertRaises((ValueError,TypeError)):C.decode_receipt(C.canonical(value))
  raw=C.canonical(fixture_receipt())
  for bad in(raw[:-2],raw+b' ',b'x'*4097):
   with self.assertRaises(ValueError):C.decode_receipt(bad)
 def test_known_gap_or_unexpected_history_failure_cannot_become_complete(self):
  for change in(lambda v:v.update(historicalCompleteness='COMPLETE_AS_OF_AUDIT'),lambda v:replace_report(v,lambda r:r.update(missing=['foreign-missing'])),lambda v:replace_report(v,lambda r:r.update(unexpectedDifferent=['extra-corruption'])),lambda v:replace_report(v,lambda r:r.update(ENDUREHistoryRewritten=True))):
   value=fixture_receipt();change(value)
   with self.assertRaises(ValueError):C.decode_receipt(C.canonical(value))
 def test_missing_schema_wrong_counts_bool_and_continuous_claim_refuse(self):
  original=json.loads(base64.b64decode(fixture_receipt()['original']['stdout']['base64']))
  for key in original:
   with self.subTest(missing=key):
    value=fixture_receipt();replace_report(value,lambda r,k=key:r.pop(k))
    with self.assertRaises((ValueError,KeyError,TypeError)):C.decode_receipt(C.canonical(value))
  cases=[('protectedPaths',True),('protectedPaths',68625),('contentMatched',68622),('contentMatched',True),('contentMatchedThroughExistingSymlink',True),('contentMatchedThroughExistingSymlink',29),('explicitLinkTargets',81),('explicitLinkTargets',True),('candidateManifests',49),('candidateManifests',True),('candidateReferences',9874),('candidateReferences',True),('continuousPathPresenceClaim',True)]
  for key,bad in cases:
   with self.subTest(field=key,bad=bad):
    value=fixture_receipt();replace_report(value,lambda r,k=key,b=bad:r.update({k:b}))
    with self.assertRaises(ValueError):C.decode_receipt(C.canonical(value))
 def test_receipt_original_reader_refuses_aliases_and_keeps_actual_original(self):
  with tempfile.TemporaryDirectory(prefix='receipt-original-',dir=HERE)as name:
   root=Path(name);raw=C.canonical(fixture_receipt());p=root/'receipt.json';p.write_bytes(raw);original=read_original(root,p.name,maximum_logical=4096,maximum_physical=4096);self.assertEqual(original.raw,raw);self.assertEqual(original.sha256,C.sha(raw))
   alias=root/'alias.json';os.link(p,alias)
   with self.assertRaisesRegex(ValueError,'SINGLE_LINK'):read_original(root,p.name,maximum_logical=4096,maximum_physical=4096)
   alias.unlink();alias.symlink_to(p)
   with self.assertRaises(OSError):read_original(root,alias.name,maximum_logical=4096,maximum_physical=4096)
   self.assertEqual(p.read_bytes(),raw)
if __name__=='__main__':unittest.main()
