"""New maintenance refuses absent/foreign/fabricated source acceptance. No actor."""
from pathlib import Path
import hashlib,json,os,sys,tempfile,types,unittest
B=Path(__file__).resolve().parent;R=B.parents[2];os.environ['AERIS_REPOSITORY_ROOT']=str(R);sys.path[:0]=[str(B/'source'),str(R)]
from planning.betarc01.continuation_h13.unused_guard import verify,ref_read
class UnusedGuardH11(unittest.TestCase):
 def test_no_automatic_or_wrong_slot_or_missing_capsule(self):
  for slot,case in [('m1103',{}),('g107',{'unusedCapsuleH11':('unused','a'*64)}),('m1104',{'unusedCapsuleH11':('unused','a'*64)})]:
   owner=types.SimpleNamespace(root=R/'evidence/betarc01'/slot,repo=R,digest='a'*64)
   with self.subTest(slot=slot),self.assertRaisesRegex(ValueError,'EXPLICIT_UNUSED_MAINTENANCE_SLOT'):verify(owner,case,{}, {})
 def test_forged_root_metadata_and_old_failed_case_never_authorize_archival(self):
  owner=types.SimpleNamespace(root=R/'evidence/betarc01/m1103',repo=R,digest='a'*64)
  cap={'format':'aeris-h13-root-unused-maintenance-acceptance','version':1,'status':'ROOT_VERIFIED_ALL_CURRENT_DIRECT_CLOSED_UNUSED_NOT_FLIGHT','candidateSHA256':owner.digest,'sourceG1Slot':'g107','authorityRestorable':False,'historicalG105Accepted':False}
  with tempfile.TemporaryDirectory(prefix='h11-unused-',dir=R/'evidence/betarc01')as d:
   p=Path(d)/'fake-capsule.json'
   for field,value in [('format','old75'),('candidateSHA256','b'*64),('sourceG1Slot','g105'),('authorityRestorable',True),('historicalG105Accepted',True),('originalEvidence',{})]:
    q=dict(cap);q[field]=value;raw=(json.dumps(q)+'\n').encode();p.write_bytes(raw);case={'unusedCapsuleH11':(p,hashlib.sha256(raw).hexdigest())}
    with self.subTest(field=field),self.assertRaises(ValueError):verify(owner,case,{}, {})
   case={'unusedCapsuleH11':(p,'0'*64)}
   with self.assertRaisesRegex(ValueError,'ROOT_EXACT_UNUSED_CAPSULE_DIGEST'):verify(owner,case,{}, {})
 def test_external_or_symlink_reference_refused_before_reading_payload(self):
  with tempfile.TemporaryDirectory(prefix='h11-unused-',dir=B)as d:
   p=Path(d)/'payload';p.write_text('private')
   with self.assertRaises(ValueError):ref_read({'path':str(p),'bytes':7,'sha256':hashlib.sha256(b'private').hexdigest()},R)
if __name__=='__main__':unittest.main(verbosity=2)
