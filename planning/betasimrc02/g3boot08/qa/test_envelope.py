"""Exact authorized administrative envelope amendment; no actors/old writes."""
from pathlib import Path
from unittest.mock import patch
import hashlib,json,sys,tempfile,unittest
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
sys.path.insert(0,str(ROOT));sys.dont_write_bytecode=True
from planning.betasimrc02.g3boot08 import lifecycle as L,run_role as R
AUTH='evidence/betasim-g3-life/boot08/diagnostic1152-authorization01.json'
AUTH_SHA='7f14da2e66e0d81c707f11c57f96a62af0d5ce2c11ef2d297a00c9fe9969098a'

class EnvelopeAmendment(unittest.TestCase):
 def test_exact_user_authorization_and_unchanged_actor_limits(self):
  raw=(ROOT/AUTH).read_bytes();v=json.loads(raw);self.assertEqual(hashlib.sha256(raw).hexdigest(),AUTH_SHA)
  self.assertEqual((v['oldDiagnosticEnvelopeBytes'],v['diagnosticEnvelopeBytes']),(2**20,1152*1024));self.assertEqual(L.LIMIT,1152*1024)
  self.assertEqual((v['metadataCapBytes'],v['emergencyClosureBytes'],v['artifactCapBytes'],v['artifactVersionReserveBytes']),(101*2**20,2**20,40*2**20,6*2**20))
  self.assertEqual((v['hostHealthMs'],v['writerMs'],v['inputFreshnessMs']),(100,200,250));self.assertFalse(v['oldSlotArchiveResetRefundAuthorized']);self.assertFalse(v['oldSourceCandidateENDUREMutationAuthorized'])
  self.assertEqual((R.NORMAL_ROLE_BYTES,R.FAILURE_ROLE_BYTES,R.RAW_CAPTURE_BYTES,R.SUCCESS_STDOUT_BYTES),(2048,160*1024,131072,4096))
 def test_same_prefix_allocation_equations_new_cap_exact_edge(self):
  order=['fresh-install','sdk-first','sdk-second','native-gate','polygon','corridor'];base=R.prefix_budget(order,'corridor',allocated=0,journal_bytes=0)
  needed=base['futurePhysicalUpperBoundBytes'];self.assertEqual(base['hardEnvelopeBytes'],1152*1024)
  self.assertEqual(base['normalRoleCompressedBytes'],2048);self.assertEqual(base['oneFailureRoleBytes'],160*1024);self.assertEqual(base['oneHistoryFailureAllowanceBytes'],32768)
  exact=R.prefix_budget(order,'corridor',allocated=L.LIMIT-needed,journal_bytes=0);self.assertTrue(exact['admitted']);self.assertEqual(exact['projectedPhysicalBytes'],L.LIMIT)
  above=R.prefix_budget(order,'corridor',allocated=L.LIMIT-needed+1,journal_bytes=0);self.assertFalse(above['admitted'])
 def test_real_publisher_accepts_only_new_cumulative_boundary(self):
  temp=tempfile.TemporaryDirectory(prefix='fixture-envelope-',dir=HERE);self.addCleanup(temp.cleanup)
  repo=Path(temp.name);envelope=repo/'evidence/betasim-g3-life';evidence=envelope/'boot08';evidence.mkdir(parents=True)
  with patch.object(L,'ROOT',repo),patch.object(L,'ENVELOPE_ROOT',envelope),patch.object(L,'EVIDENCE',evidence):
   first=evidence/'bounded-original.bin';raw=b'x'*(L.LIMIT-4096);L.write_new(first,raw)
   self.assertEqual(first.read_bytes(),raw);self.assertGreater(L.physical(envelope),2**20)
   L.write_new(evidence/'at-edge.bin',b'1');self.assertEqual(L.physical(envelope),L.LIMIT)
   with self.assertRaisesRegex(ValueError,'CUMULATIVE_DIAGNOSTIC_CAP'):L.write_new(evidence/'refused.bin',b'1')
   self.assertFalse((evidence/'refused.bin').exists());self.assertEqual(first.read_bytes(),raw)

if __name__=='__main__':unittest.main()
