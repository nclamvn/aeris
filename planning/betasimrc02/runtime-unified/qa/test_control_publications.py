"""Real bounded file schemas at a joined cut; fixture source is not authority."""
from pathlib import Path
import hashlib,json,os,sys,tempfile,unittest
ROOT=Path(__file__).resolve().parents[4];HERE=Path(__file__).resolve().parents[1]
os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT);sys.path[:0]=[str(HERE/'runtime/source'),str(ROOT)]
from aeris_runtime.control_publications import Context,authority_obligations,observe_authority,canonical
from aeris_runtime.obligation_reader import collect_cut
from aeris_runtime.resource_model import Catalogue,snapshot
class OriginalPublicationSchemas(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(prefix='test-control-',dir=HERE);self.root=Path(self.tmp.name)
  self.roles=tuple(('fresh-install'if i==0 else'role-'+str(i),'m'+str(3601+i))for i in range(21));self.ctx=Context('a'*64,'b'*64,'c'*64,'d'*64,self.roles,'e'*64,'f'*64,'1'*64)
  self.obs=authority_obligations(self.ctx);self.current=self.obs[:4];self.catalogue=Catalogue(self.ctx.source,self.ctx.roles,self.obs)
 def tearDown(self):self.tmp.cleanup()
 def put(self,o,value):
  p=self.root/o.path;p.parent.mkdir(parents=True,exist_ok=True);raw=canonical(value)
  with p.open('xb')as f:f.write(raw);f.flush();os.fsync(f.fileno())
  return {'path':str(p),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
 def cut(self):
  def inventory():
   rows={};size=0
   for p in self.root.rglob('*'):
    if p.is_file():
     s=p.stat();size+=s.st_blocks*512;rows[str(p)]=(s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_size,s.st_blocks,s.st_mtime_ns,s.st_ctime_ns)
   return{'metadataBytes':40*2**20+size,'metadataOriginals':rows}
  return collect_cut(self.root,tuple((o,o.maximum)for o in self.obs),inventory,source=self.ctx.source)
 def result(self,ctx=None):
  cut=self.cut();return cut,observe_authority(cut,ctx or self.ctx,root=self.root)
 def test_each_materialization_replaces_same_physical_hold_once(self):
  cut,rows=self.result();a=snapshot(self.catalogue,cut.metadata_bytes,observations=rows,inventory_cut_id=cut.identity)
  h={'format':'aeris-unified13-root-host-qualification','version':1,'candidateSHA256':self.ctx.candidate,'role':'fresh-install','slot':'m3601','adminSourceSHA256':self.ctx.entry_sha,'automaticRetry':False,'authorityRestorable':False,'flightAcceptance':False,'selectedModuleOriginVerified':True,'status':'SOURCE_AND_HOST_SCREEN_ONLY_RUNTIME_GATES_STILL_REQUIRED','admission':{k:True for k in('diskWholeAdmitted','artifactWholeAdmitted','metadataSourceInventoryAdmitted')}}
  ref=self.put(self.current[0],h);cut,rows=self.result();b=snapshot(self.catalogue,cut.metadata_bytes,observations=rows,inventory_cut_id=cut.identity);self.assertEqual(a.total,b.total)
  auth={'format':'aeris-h13-root-role-execution-authorization','version':1,'status':'ROOT_USER_RESUMED_ACTUAL_EXECUTION_HOST_QUALIFIED_ONE_FRESH_CASE','candidateSHA256':self.ctx.candidate,'role':'fresh-install','slot':'m3601','rolePlanSHA256':self.ctx.role_plan_sha,'userResumedActualExecution':True,'automaticRetry':False,'authorityRestorable':False,'hostQualificationRef':ref};self.put(self.current[1],auth)
  handoff={'format':'aeris-unified13-history-handoff','version':1,'candidateSHA256':self.ctx.candidate,'role':'fresh-install','slot':'m3601','sourcePinsSHA256':self.ctx.source_pins,'helperSHA256':self.ctx.phase_sha,'actorAuthorityGranted':False,'rootPID':100,'rootStartedHostNs':1000,'historyRetirement':{'pid':101,'exit':0,'streamsEOF':True,'pipesClosed':True,'selectorClosed':True,'originalReplayVerified':True}}
  ref=self.put(self.current[2],handoff);self.put(self.current[3],{'format':'aeris-unified13-history-consumed','version':1,'candidateSHA256':self.ctx.candidate,'role':'fresh-install','slot':'m3601','sourcePinsSHA256':self.ctx.source_pins,'actorAuthorityGranted':False,'rootPID':100,'rootStartedHostNs':1000,'handoffRef':ref})
  cut,rows=self.result();c=snapshot(self.catalogue,cut.metadata_bytes,observations=rows,inventory_cut_id=cut.identity);self.assertEqual(a.total,c.total);self.assertEqual(cut.metadata_bytes-40*2**20,16384)
 def test_owned_expected_original_disappearance_blocks_even_huge_aggregate(self):
  ctx=Context(self.ctx.source,self.ctx.candidate,self.ctx.entry_sha,self.ctx.role_plan_sha,self.ctx.roles,self.ctx.source_pins,self.ctx.phase_sha,self.ctx.profile_sha,False,(3,)+20*(0,))
  cut,rows=self.result(ctx);value=snapshot(self.catalogue,cut.metadata_bytes,observations=rows,inventory_cut_id=cut.identity)
  self.assertFalse(value.admitted);self.assertTrue(any('REQUIRED_ORIGINAL_MISSING'in s for s in value.blockers))
 def test_orphan_or_foreign_original_never_counts_as_good_publication(self):
  self.put(self.current[1],{'format':'aeris-h13-root-role-execution-authorization','version':True,'candidateSHA256':'0'*64})
  cut,rows=self.result();value=snapshot(self.catalogue,cut.metadata_bytes,observations=rows,inventory_cut_id=cut.identity);self.assertFalse(value.admitted)
if __name__=='__main__':unittest.main()
