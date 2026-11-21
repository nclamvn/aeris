"""Audit data classification/stat disclosure; never a preservation or actor permit."""
from pathlib import Path
import hashlib,json,os,sys,tempfile,unittest
HERE=Path(__file__).resolve().parent;BASE=HERE.parent;ROOT=BASE.parents[2]
sys.path[:0]=[str(BASE/'runtime/source'),str(ROOT)];sys.dont_write_bytecode=True
from aeris_runtime.inventory import audit_storage_observation
class AuditStorageIndependentQA(unittest.TestCase):
 def test_exact_real33_originals_current_physical_asof_hash_scope(self):
  records=json.loads((BASE/'runtime/source/aeris_runtime/assets/runtime-boundary.json').read_bytes())['auditOnlyInputs'];before={n:(ROOT/n).stat()for n in records};seen=[]
  result=audit_storage_observation(records,repo=ROOT,active_paths=(),allocation_observer=lambda n,s:seen.append(n))
  self.assertEqual(result['listedFiles'],33);self.assertEqual(set(seen),{str(ROOT/n)for n in records});self.assertEqual(result['allocatedUniqueBytes'],sum(s.st_blocks*512 for s in before.values()));self.assertEqual(result['logicalBytes'],sum(s.st_size for s in before.values()));self.assertEqual(result['hashFreshness'],'AS_OF_OFFLINE_AUDIT_RECEIPT_NOT_CURRENT_TARGET_HASH_VERIFICATION');self.assertFalse(result['executionAuthority'])
  for n,s in before.items():self.assertEqual((ROOT/n).stat(),s)
 def temporary(self):
  tmp=tempfile.TemporaryDirectory(prefix='audit-data-',dir=HERE);self.addCleanup(tmp.cleanup);root=Path(tmp.name);records={}
  for i in range(33):
   p=root/('original-'+str(i));p.write_bytes(b'exact same bytes, distinct physical originals\n');records[p.name]={'logicalBytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
  return root,records
 def test_same_sha_distinct_inode_no_dedup_and_asof_not_current_hash_claim(self):
  root,records=self.temporary();result=audit_storage_observation(records,repo=root,active_paths=());expected=sum((root/n).stat().st_blocks*512 for n in records);self.assertEqual(result['allocatedUniqueBytes'],expected);self.assertGreater(expected,4096)
  p=root/next(iter(records));p.write_bytes(b'a changed source original since offline audit\n');result=audit_storage_observation(records,repo=root,active_paths=());self.assertIn('AS_OF',result['hashFreshness']);self.assertFalse(result['executionAuthority'])
 def test_active_path_or_inode_always_refuses_historical_classification(self):
  root,records=self.temporary();name=next(iter(records));p=root/name;s=p.stat()
  with self.assertRaisesRegex(ValueError,'ACTIVE_INPUT_OVERLAP'):audit_storage_observation(records,repo=root,active_paths=(name,))
  with self.assertRaisesRegex(ValueError,'ACTIVE_OR_DUPLICATE_INODE'):audit_storage_observation(records,repo=root,active_paths=(),active_inodes=((s.st_dev,s.st_ino),))
 def test_missing_symlink_hardlink_and_extra_member_schema_refuse(self):
  for mode in('missing','symlink','hardlink','extra'):
   with self.subTest(mode=mode):
    root,records=self.temporary();name=next(iter(records));p=root/name
    if mode=='missing':p.unlink()
    elif mode=='symlink':p.unlink();p.symlink_to(root/'original-1')
    elif mode=='hardlink':os.link(p,root/'unexpected-alias')
    else:records['unlisted']=dict(records[name])
    with self.assertRaises((ValueError,OSError)):audit_storage_observation(records,repo=root,active_paths=())
if __name__=='__main__':unittest.main()
