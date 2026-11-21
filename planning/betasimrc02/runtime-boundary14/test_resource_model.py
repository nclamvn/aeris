"""Cold-cut component mocks, not Android, actor or mission qualification."""
from pathlib import Path
import hashlib,json,os,sys,tempfile,unittest
HERE=Path(__file__).parent
sys.path[:0]=[str(HERE/'runtime/source'),str(HERE.parents[2])] 
from aeris_runtime.resource_model import *
from aeris_runtime.obligation_reader import read_original,observe_bound_json,read_set,collect_cut,observe_cut_json,snapshot_from_cut

def canonical(v):return(json.dumps(v,sort_keys=True,separators=(',',':'))+'\n').encode()
def catalogue():
 roles=tuple(('role-'+str(i),'s'+str(i).zfill(4))for i in range(21))
 obligations=[]
 for role,slot in roles:
  for kind,size in (('host',8192),('authorization',4096),('handoff',4096),('consume',4096)):
   obligations.append(Obligation(role+':'+kind,'metadata',size,role+'-'+kind+'.json',kind,role,slot))
 return Catalogue('a'*64,roles,tuple(obligations))
def live():return {'remaining':dict(OWNER_CAPS),'closureRemaining':CLOSURE,'closingOwners':dict(CLOSING_CAPS),'phase':'LIVE','inFlight':{},'normalReserve':{},'normalCleanupReserve':{}}

class ModelTests(unittest.TestCase):
 def test_all21_four_publications_replace_only_same_future(self):
  c=catalogue();start=snapshot(c,0)
  observations=[];actual=0
  for o in c.obligations:
   actual+=4096
   observations.append(Observation(o.identity,'PUBLISHED',4096,400,'b'*64,source=c.source,role=o.role,slot=o.slot,cut_id='1'*64))
   cut=snapshot(c,actual,observations=observations,inventory_cut_id='1'*64)
   self.assertEqual(cut.total,start.total+actual-sum(x.maximum for x in c.obligations[:len(observations)]))
  self.assertEqual(cut.actual,84*4096)
  self.assertEqual(cut.future,0)
  self.assertEqual(cut.emergency,CLOSURE)
  self.assertFalse(cut.as_dict()['actorAuthorityGranted'])
 def test_all14_lease_transfers_count_once_and_no_failure_refund(self):
  c=catalogue();state=live();base=snapshot(c,0,state)
  state['remaining']['guardian']-=65536
  state['inFlight']['original']={'guardian':65536}
  self.assertEqual(snapshot(c,0,state).total,base.total)
  state['normalReserve']={'monitor':32768};state['remaining']['monitor']-=32768
  self.assertEqual(snapshot(c,0,state).total,base.total)
  state['phase']='FAILURE_DRAIN';state['failed']={'primary':'original'}
  failed=snapshot(c,0,state)
  self.assertEqual(failed.total,base.total)
  self.assertFalse(failed.admitted)
  self.assertIn('FAILED_OWNERSHIP_RETAINED',failed.blockers)
  state['phase']='CLOSED'
  with self.assertRaisesRegex(ValueError,'CLOSED_NO_HELD'):snapshot(c,0,state)
 def test_materialized_pending_pair_not_duplicate_actual(self):
  roles=catalogue().roles
  c=Catalogue('a'*64,roles,(Obligation('ledger','metadata',65536,'ledger.json','ledger'),Obligation('pending','metadata',65536,'pending.json','pending')))
  first=snapshot(c,0)
  middle=snapshot(c,16384,inventory_cut_id='1'*64,observations=(Observation('ledger','MATERIALIZED',16384,12000,'c'*64,source=c.source,cut_id='1'*64),))
  self.assertEqual(middle.total,first.total)
  closed=snapshot(c,16384,inventory_cut_id='1'*64,observations=(Observation('ledger','PUBLISHED',16384,12000,'c'*64,source=c.source,cut_id='1'*64),Observation('pending','PUBLISHED',0,0,'d'*64,source=c.source,cut_id='1'*64)))
  self.assertEqual(closed.future,0)
 def test_invalid_torn_foreign_and_source_ints_refuse(self):
  c=catalogue();o=c.obligations[0]
  cut=snapshot(c,4096,observations=(Observation(o.identity,'UNCERTAIN',4096,100,'e'*64,'fsync-unknown'),))
  self.assertFalse(cut.admitted)
  self.assertEqual(cut.future,sum(x.maximum for x in c.obligations))
  with self.assertRaisesRegex(ValueError,'FOREIGN_OBLIGATION'):snapshot(c,0,observations=(Observation('foreign','PUBLISHED'),))
  with self.assertRaisesRegex(ValueError,'CUT_ACTUAL'):snapshot(c,True)
  s=live();s['remaining']['guardian']+=1
  with self.assertRaisesRegex(ValueError,'NO_OWNER_GROWTH'):snapshot(c,0,s)
 def test_emergency_subcaps_not_added_and_no_pool_alias(self):
  c=catalogue();s=live()
  self.assertEqual(snapshot(c,0,s).total,snapshot(c,0).total)
  s['normalCleanupReserve']={'guardian':65536}
  with self.assertRaisesRegex(ValueError,'NO_OWNER_GROWTH'):snapshot(c,0,s)
 def test_source_role_and_cut_substitution_cannot_retire(self):
  c=catalogue();o=c.obligations[0]
  row=Observation(o.identity,'PUBLISHED',4096,400,'b'*64,source='f'*64,role=o.role,slot=o.slot,cut_id='1'*64)
  with self.assertRaisesRegex(ValueError,'SOURCE_ROLE_JOIN'):snapshot(c,4096,observations=(row,),inventory_cut_id='1'*64)
  row=Observation(o.identity,'PUBLISHED',4096,400,'b'*64,source=c.source,role=o.role,slot=o.slot,cut_id='2'*64)
  with self.assertRaisesRegex(ValueError,'INVENTORY_JOIN'):snapshot(c,4096,observations=(row,),inventory_cut_id='1'*64)
 def test_zero_head_uncertain_spend_preserves_unused_hold(self):
  roles=catalogue().roles;role,slot=roles[0]
  o=Obligation('pending','metadata',8192,'pending.json','pending',role,slot,1234,'9'*64,'original-token')
  c=Catalogue('a'*64,roles,(o,),'c'*64)
  proof=HeldReservation(o.identity,c.source,c.candidate,role,slot,o.path,1234,8192,'9'*64,'original-token','1'*64)
  initial_actual=CAP-sum(dict(OWNER_CAPS).values())-CLOSURE-o.maximum
  start=snapshot(c,initial_actual)
  row=Observation(o.identity,'UNCERTAIN',4096,2000,'b'*64,'fsync-unknown',c.source,role,slot,'1'*64,proof)
  cut=snapshot(c,initial_actual+4096,observations=(row,),inventory_cut_id='1'*64)
  self.assertEqual(cut.total,start.total)
  self.assertTrue(cut.capacity_fits)
  self.assertFalse(cut.admitted)
  self.assertEqual(cut.future,4096)
  self.assertEqual(cut.owner_remaining,start.owner_remaining)
  wrong=HeldReservation(o.identity,c.source,c.candidate,role,slot,o.path,4321,8192,'9'*64,'original-token','1'*64)
  forged=Observation(o.identity,'UNCERTAIN',4096,2000,'b'*64,'fsync-unknown',c.source,role,slot,'1'*64,wrong)
  refused=snapshot(c,initial_actual+4096,observations=(forged,),inventory_cut_id='1'*64)
  self.assertEqual(refused.future,8192)
  self.assertFalse(refused.capacity_fits)
  self.assertFalse(refused.admitted)
 def test_live_projection_exact_original_pool_equation(self):
  state=live();state['usedUpperBound']=40*2**20;state['campaignFutureOtherBytes']=123456
  state['remaining']['guardian']-=65536;state['inFlight']={'lease':{'guardian':65536}}
  state['remaining']['monitor']-=32768;state['normalReserve']={'monitor':32768}
  state['remaining']['guardian']-=65536;state['normalCleanupReserve']={'guardian':65536}
  expected=state['usedUpperBound']+sum(state['remaining'].values())+sum(state['normalReserve'].values())+sum(state['normalCleanupReserve'].values())+sum(sum(x.values())for x in state['inFlight'].values())+state['closureRemaining']+LEDGER+state['campaignFutureOtherBytes']
  self.assertEqual(live_projection(state).total,expected)
  state['phase']='FAILURE_DRAIN';state['failed']={'primary':'retained'}
  self.assertEqual(live_projection(state).total,expected)
  self.assertFalse(live_projection(state).admitted)
 def test_recorded_g0_refusal_and_same_obligation_counterfactual(self):
  # Recorded old cut, not a new project's Inventory or funding approval.
  actual=42741760;diagnostic_unspent=188416
  initial=campaign_file_future()
  old_future=sum(dict(OWNER_CAPS).values())+CLOSURE+initial['ledgerVersionBytes']+initial['controlBytes']+20480
  self.assertEqual(old_future,62980096)
  self.assertEqual(actual+old_future+diagnostic_unspent-CAP,4096)
  holds=[(2,1,1,1)]*21;holds[0]=(1,0,0,0)
  after=campaign_file_future(authority_hold_blocks=holds)
  # The four originals allocated16KiB; the host's unused4KiB remains held.
  self.assertEqual(initial['controlBytes']-after['controlBytes'],16384)
  projected=project_funding(actual,None,after['ledgerVersionBytes']+after['controlBytes']+diagnostic_unspent)
  self.assertEqual(CAP-projected.total,32768)

class ReaderTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(prefix='unit-cut-',dir=HERE)
  self.root=Path(self.tmp.name)
 def tearDown(self):self.tmp.cleanup()
 def test_genuine_filesystem_publication_and_restart_replay(self):
  c=catalogue();o=c.obligations[0]
  absent=observe_bound_json(self.root,o,source=c.source,expected_sha256='f'*64,expected_fields={'role':o.role})
  self.assertEqual(absent.status,'UNPUBLISHED')
  raw=canonical({'role':o.role,'slot':o.slot,'candidateSHA256':'d'*64,'sourcePinsSHA256':c.source})
  p=self.root/o.path;p.write_bytes(raw)
  kwargs=dict(source=c.source,expected_sha256=hashlib.sha256(raw).hexdigest(),expected_fields=json.loads(raw))
  original=read_original(self.root,o.path,maximum_logical=o.maximum,maximum_physical=o.maximum)
  for _ in range(2):
   row=observe_bound_json(self.root,o,**kwargs)
   self.assertEqual(row.status,'PUBLISHED')
   with self.assertRaisesRegex(ValueError,'INVENTORY_JOIN'):snapshot(c,original.physical,observations=(row,))
   joined=collect_cut(self.root,((o,o.maximum),),lambda:{'metadataBytes':original.physical,'metadataOriginals':{original.path:original.identity}},source=c.source)
   row=observe_cut_json(joined,o,expected_sha256=kwargs['expected_sha256'],expected_fields=kwargs['expected_fields'])
   cut=snapshot(c,joined.metadata_bytes,observations=(row,),inventory_cut_id=joined.identity)
   self.assertEqual(cut.future,sum(x.maximum for x in c.obligations)-o.maximum)
   self.assertEqual(snapshot_from_cut(c,joined,observations=(row,)).total,cut.total)
   with self.assertRaisesRegex(ValueError,'STALE_OR_MIXED_ACTUAL'):
    snapshot_from_cut(c,joined,observations=(row,),expected_current=joined.metadata_bytes-1)
  p.write_bytes(raw+b' ')
  self.assertEqual(observe_bound_json(self.root,o,**kwargs).status,'INVALID')
 def test_alias_and_foreign_typed_join_rejected(self):
  c=catalogue();o=c.obligations[0];raw=canonical({'role':o.role,'accepted':1});p=self.root/o.path;p.write_bytes(raw)
  row=observe_bound_json(self.root,o,source=c.source,expected_sha256=hashlib.sha256(raw).hexdigest(),expected_fields={'role':o.role,'accepted':True})
  self.assertEqual(row.status,'INVALID')
  link=self.root/'alias';os.link(p,link)
  with self.assertRaisesRegex(ValueError,'SINGLE_LINK'):read_original(self.root,o.path,maximum_logical=8192,maximum_physical=8192)
  link.unlink();p.unlink();p.symlink_to(self.root/'missing')
  self.assertEqual(observe_bound_json(self.root,o,source=c.source,expected_sha256='f'*64,expected_fields={'role':o.role}).status,'INVALID')
 def test_physical_bound_and_exact_digest(self):
  c=catalogue();o=c.obligations[0];p=self.root/o.path;p.write_bytes(b'x'*9000)
  with self.assertRaisesRegex(ValueError,'BOUNDED_BYTES'):read_original(self.root,o.path,maximum_logical=8192,maximum_physical=8192)
  p.write_bytes(canonical({'role':'foreign'}))
  self.assertEqual(observe_bound_json(self.root,o,source=c.source,expected_sha256='f'*64,expected_fields={'role':o.role}).status,'INVALID')
 def test_same_cut_rejects_mutation_and_omission(self):
  c=catalogue();o=c.obligations[0];p=self.root/o.path
  p.write_bytes(canonical({'role':o.role}))
  def drifting_scan():
   p.write_bytes(canonical({'role':'changed'}))
   return {'metadataBytes':p.stat().st_blocks*512}
  with self.assertRaisesRegex(ValueError,'DRIFTED_ACROSS_INVENTORY'):
   collect_cut(self.root,((o,o.maximum),),drifting_scan,source=c.source)
  with self.assertRaisesRegex(ValueError,'INVENTORY_OMITS_ORIGINAL'):
   collect_cut(self.root,((o,o.maximum),),lambda:{'metadataBytes':0,'metadataOriginals':{str(p):read_original(self.root,o.path,maximum_logical=o.maximum,maximum_physical=o.maximum).identity}},source=c.source)

if __name__=='__main__':unittest.main()
