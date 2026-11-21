"""Independent real-filesystem cold-cut tests, not runtime/actor admission.

The callback here is an explicitly synthetic background plus genuine local file
allocation. Actual production Inventory membership/semantic proof is a separate
Entry integration gate; these tests never substitute a positive runtime proof.
"""
from pathlib import Path
from dataclasses import replace
import hashlib,json,os,sys,tempfile,unittest
HERE=Path(__file__).resolve().parent;SOURCE=HERE.parent
sys.path.insert(0,str(SOURCE));sys.dont_write_bytecode=True
import resource_model as M,obligation_reader as R
assert Path(M.__file__).resolve()==SOURCE/'resource_model.py'
assert Path(R.__file__).resolve()==SOURCE/'obligation_reader.py'
def sha(raw):return hashlib.sha256(raw).hexdigest()
def canonical(value):return(json.dumps(value,sort_keys=True,separators=(',',':'))+'\n').encode()
def catalogue():
 roles=tuple(('role-'+str(i),'slot-'+str(i))for i in range(21));items=[]
 for role,slot in roles:
  for kind,maximum in(('host',8192),('authorization',4096),('handoff',4096),('consume',4096)):
   items.append(M.Obligation(role+':'+kind,'metadata',maximum,role+'-'+kind+'.json',kind,role,slot))
 return M.Catalogue('a'*64,roles,tuple(items),'b'*64)

class CutFilesystemQA(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(prefix='cut-independent-',dir=HERE);self.root=Path(self.tmp.name);self.addCleanup(self.tmp.cleanup)
 def publish(self,path,raw):
  with path.open('wb')as f:f.write(raw);f.flush();os.fsync(f.fileno())
  fd=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
  try:os.fsync(fd)
  finally:os.close(fd)
 def physical(self):return sum(p.stat().st_blocks*512 for p in self.root.iterdir()if p.is_file())
 def inventory(self,background=0,epoch=0):
  rows={}
  for p in self.root.iterdir():
   if p.is_file():
    s=p.stat();rows[str(p)]=(s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_size,s.st_blocks,s.st_mtime_ns,s.st_ctime_ns)
  return{'metadataBytes':background+self.physical(),'metadataOriginals':rows,'epoch':epoch}
 def test_every21_role_four_file_prefix_conserves_exact_zero_head_capacity(self):
  c=catalogue();future=sum(o.maximum for o in c.obligations);background=M.CAP-sum(dict(M.OWNER_CAPS).values())-M.CLOSURE-future;expected={};specs=tuple((o,o.maximum)for o in c.obligations)
  self.assertGreater(background,0);self.assertEqual(M.snapshot(c,background).total,M.CAP)
  for o in c.obligations:
   doc={'role':o.role,'slot':o.slot,'candidateSHA256':c.candidate,'sourceSHA256':c.source,'closed':True,'padding':'x'*4200 if o.maximum==8192 else ''};raw=canonical(doc);self.publish(self.root/o.path,raw);expected[o.identity]=(sha(raw),doc)
   self.assertEqual((self.root/o.path).stat().st_blocks*512,o.maximum)
   cut=R.collect_cut(self.root,specs,lambda:self.inventory(background),source=c.source)
   observations=[R.observe_cut_json(cut,item,expected_sha256=expected[item.identity][0],expected_fields=expected[item.identity][1])for item in c.obligations if item.identity in expected]
   projected=M.snapshot(c,cut.metadata_bytes,observations=observations,inventory_cut_id=cut.identity)
   self.assertEqual(projected.total,M.CAP);self.assertTrue(projected.capacity_fits);self.assertFalse(projected.as_dict()['actorAuthorityGranted'])
  self.assertEqual(projected.future,0);self.assertEqual(len(expected),84)
 def test_inventory_race_stale_receipt_and_direct_read_cannot_retire(self):
  c=catalogue();o=c.obligations[0];raw=canonical({'role':o.role,'slot':o.slot,'candidateSHA256':c.candidate,'sourceSHA256':c.source});self.publish(self.root/o.path,raw);specs=((o,o.maximum),)
  def raced():
   self.publish(self.root/o.path,raw);return self.inventory()
  with self.assertRaisesRegex(ValueError,'DRIFTED'):R.collect_cut(self.root,specs,raced,source=c.source)
  with self.assertRaisesRegex(ValueError,'MEMBERSHIP_JOIN'):R.collect_cut(self.root,specs,lambda:{'metadataBytes':2**24,'metadataOriginals':{}},source=c.source)
  one=R.collect_cut(self.root,specs,lambda:self.inventory(epoch=1),source=c.source);two=R.collect_cut(self.root,specs,lambda:self.inventory(epoch=2),source=c.source)
  row=R.observe_cut_json(one,o,expected_sha256=sha(raw),expected_fields=json.loads(raw))
  with self.assertRaisesRegex(ValueError,'INVENTORY_JOIN'):M.snapshot(c,two.metadata_bytes,observations=(row,),inventory_cut_id=two.identity)
  direct=R.observe_bound_json(self.root,o,source=c.source,expected_sha256=sha(raw),expected_fields=json.loads(raw))
  with self.assertRaisesRegex(ValueError,'INVENTORY_JOIN'):M.snapshot(c,two.metadata_bytes,observations=(direct,),inventory_cut_id=two.identity)
 def test_missing_torn_foreign_hardlink_and_symlink_are_not_publications(self):
  c=catalogue();o=c.obligations[0];specs=((o,o.maximum),);raw=canonical({'role':o.role,'slot':o.slot,'candidateSHA256':c.candidate,'sourceSHA256':c.source});cut=R.collect_cut(self.root,specs,self.inventory,source=c.source)
  self.assertEqual(R.observe_cut_json(cut,o,expected_sha256=sha(raw),expected_fields=json.loads(raw)).status,'UNPUBLISHED')
  for body in(raw[:-1]+b'?',canonical({'role':'foreign','slot':o.slot}),raw+b' '):
   self.publish(self.root/o.path,body);cut=R.collect_cut(self.root,specs,self.inventory,source=c.source)
   self.assertEqual(R.observe_cut_json(cut,o,expected_sha256=sha(raw),expected_fields=json.loads(raw)).status,'INVALID')
  self.publish(self.root/o.path,raw);alias=self.root/'alias';os.link(self.root/o.path,alias)
  with self.assertRaisesRegex(ValueError,'SINGLE_LINK'):R.collect_cut(self.root,specs,self.inventory,source=c.source)
  alias.unlink();(self.root/o.path).unlink();(self.root/o.path).symlink_to(self.root/'missing')
  with self.assertRaises(OSError):R.collect_cut(self.root,specs,self.inventory,source=c.source)
 def test_uncertain_same_cut_spend_stays_funded_but_cannot_admit_actors(self):
  c0=catalogue();base=c0.obligations[0];o=replace(base,producer_pid=os.getpid(),reservation_sha256='c'*64,reservation_token='held-original-token');c=M.Catalogue(c0.source,c0.roles,(o,),c0.candidate)
  background=M.CAP-sum(dict(M.OWNER_CAPS).values())-M.CLOSURE-o.maximum;raw=canonical({'role':o.role,'slot':o.slot,'sourceSHA256':c.source});self.publish(self.root/o.path,raw)
  cut=R.collect_cut(self.root,((o,o.maximum),),lambda:self.inventory(background),source=c.source);normal=R.observe_cut_json(cut,o,expected_sha256=sha(raw),expected_fields=json.loads(raw),mutable=True)
  proof=M.HeldReservation(o.identity,c.source,c.candidate,o.role,o.slot,o.path,o.producer_pid,o.maximum,o.reservation_sha256,o.reservation_token,cut.identity);row=replace(normal,status='UNCERTAIN',reason='fsync-unproved',reservation=proof)
  value=M.snapshot(c,cut.metadata_bytes,observations=(row,),inventory_cut_id=cut.identity)
  self.assertEqual(value.total,M.CAP);self.assertTrue(value.capacity_fits);self.assertFalse(value.admitted);self.assertEqual(value.future,o.maximum-normal.physical)
  for bad in(replace(proof,producer_pid=o.producer_pid+1),replace(proof,source='d'*64),replace(proof,candidate='e'*64),replace(proof,path='foreign'),replace(proof,token='copied'),replace(proof,cut_id='f'*64)):
   with self.subTest(proof=bad):
    refused=M.snapshot(c,cut.metadata_bytes,observations=(replace(row,reservation=bad),),inventory_cut_id=cut.identity);self.assertFalse(refused.admitted);self.assertEqual(refused.future,o.maximum)

if __name__=='__main__':unittest.main()
