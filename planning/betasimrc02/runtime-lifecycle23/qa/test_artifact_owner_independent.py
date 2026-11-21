"""Actual artifact walker/owner predicate; current retained MF is never edited."""
from pathlib import Path
from unittest.mock import patch
import hashlib,json,os,sys,tempfile,unittest
AREA=Path(__file__).resolve().parents[1];ROOT=AREA.parents[2]
sys.dont_write_bytecode=True;sys.path[:0]=[str(AREA/'runtime/source'),str(ROOT)]
os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT)
from aeris_runtime import inventory as I,candidate as C
from aeris_runtime.integrated_release import config
def identity(s):return(s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_size,s.st_blocks,s.st_mtime_ns,s.st_ctime_ns)

class IndependentArtifactOwnerQA(unittest.TestCase):
 def test_genuine_walk_exact_owner_and_omitted_stale_foreign_alias_twins(self):
  # Tiny explicit OS namespace, using the unmodified genuine artifact walker.
  # This is component classification, not a real11-pool/candidate admission.
  with tempfile.TemporaryDirectory(prefix='artifact-owner23-',dir=AREA/'qa')as name:
   home=Path(name);pool=home/'artifacts';pool.mkdir();p=pool/'candidate.json';p.write_bytes(os.urandom(121930));registered={}
   def observer(path,value):
    if Path(path).is_file():registered[Path(path).absolute()]=identity(value)
   total=C.allocated_artifact_union(pool,allocation_observer=observer);roots=C.artifact_roots(pool);st=p.lstat()
   self.assertGreaterEqual(total,st.st_blocks*512);self.assertTrue(I.artifact_read_owner(p,st,registered=registered,roots=roots))
   self.assertEqual(registered[p],identity(st));before=(p.read_bytes(),identity(st))
   with self.assertRaisesRegex(ValueError,'NOT_REGISTERED_IN_SAME_CUT'):I.artifact_read_owner(p,st,registered={},roots=roots)
   foreign=home/'same-content.json';foreign.write_bytes(before[0]);self.assertFalse(I.artifact_read_owner(foreign,foreign.stat(),registered=registered,roots=roots))
   self.assertNotEqual(foreign.stat().st_ino,p.stat().st_ino)
   # Same bytes and same inode are insufficient after metadata/identity drift.
   os.utime(p,ns=(st.st_atime_ns,st.st_mtime_ns+1000000))
   with self.assertRaisesRegex(ValueError,'CHANGED_SINCE_UNION'):I.artifact_read_owner(p,st,registered=registered,roots=roots)
   self.assertEqual(p.read_bytes(),before[0])
   registered[p]=identity(p.lstat());alias=pool/'alias.json';os.link(p,alias)
   for target in(p,alias):
    registered[target]=identity(target.lstat())
    with self.assertRaisesRegex(ValueError,'NO_ALIAS_OR_HARDLINK'):I.artifact_read_owner(target,target.lstat(),registered=registered,roots=roots)
   alias.unlink();symlink=pool/'alias-link';symlink.symlink_to(p)
   registered[symlink]=identity(symlink.lstat())
   with self.assertRaises(ValueError):I.artifact_read_owner(symlink,symlink.lstat(),registered=registered,roots=roots)
 def test_current_full_manifest_hash_guard_is_not_asof_or_discounted(self):
  held=config()['retainedStartupFailure'];p=ROOT/held['candidateManifest']['path'];raw=p.read_bytes();before=identity(p.lstat())
  self.assertEqual(hashlib.sha256(raw).hexdigest(),held['candidateManifest']['sha256'])
  proof=I.release_root_contract(deep=True);self.assertTrue(proof['currentRetainedOwnershipAndSlotBytesVerified']);self.assertTrue(proof['historicalFailureStillUnresolved']);self.assertFalse(proof['quotaCreditGranted'])
  read=Path.read_bytes;seen=[]
  def corrupted(path):
   if path==p:seen.append(True);return raw+b' '
   return read(path)
  with patch.object(Path,'read_bytes',corrupted):
   with self.assertRaisesRegex(ValueError,'BOOT08_NAMESPACE_SOURCE_REF_SHA'):I.release_root_contract(deep=True)
  self.assertTrue(seen);self.assertEqual(p.read_bytes(),raw);self.assertEqual(identity(p.lstat()),before)

if __name__=='__main__':unittest.main()
