"""Finite port of original three publication regressions. ASOF marker DATA
uses exact current consume schemas; consume itself requires a real bound C0 and
is not executed or faked into PASS by this actor-disabled schema fixture.
"""
from pathlib import Path
import ast,hashlib,json,os,sys,tempfile,unittest
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[4];HERE=Path(__file__).resolve().parents[1]
os.environ['AERIS_REPOSITORY_ROOT']=str(ROOT);sys.path[:0]=[str(HERE/'runtime/source'),str(ROOT)]
from aeris_runtime.control_publications import Context,authority_obligations,observe_authority,canonical
from aeris_runtime.obligation_reader import collect_cut
from aeris_runtime.resource_model import Catalogue,snapshot
class OriginalPublicationSchemas(unittest.TestCase):
 def setUp(self):
  import aeris_runtime.control_publications as current
  self.assertEqual(Path(current.__file__).resolve(),HERE/'runtime/source/aeris_runtime/control_publications.py')
  self.tmp=tempfile.TemporaryDirectory(prefix='test-control-',dir=HERE);self.root=Path(self.tmp.name)
  self.roles=tuple(('fresh-install'if i==0 else'role-'+str(i),'m'+str(3701+i))for i in range(21));self.ctx=Context('a'*64,'b'*64,'c'*64,'d'*64,self.roles,'e'*64,hashlib.sha256((HERE/'history_phase.py').read_bytes()).hexdigest(),'1'*64)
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
 def source_marker(test,name,**local):
  # Evaluate ONLY the production literal payload expression, not consume's
  # current-C0 gate, grants or IO. Fixture schemas never become actor proof.
  path=HERE/'history_phase.py';raw=path.read_bytes();tree=ast.parse(raw);cls=next(n for n in tree.body if isinstance(n,ast.ClassDef)and n.name=='_Session');fn=next(n for n in cls.body if isinstance(n,ast.FunctionDef)and n.name=='consume')
  expr=next(n.value for n in fn.body if isinstance(n,ast.Assign)and len(n.targets)==1 and isinstance(n.targets[0],ast.Name)and n.targets[0].id==name)
  return eval(compile(ast.Expression(expr),str(path),'eval'),{'sha':lambda b:hashlib.sha256(b).hexdigest(),'_LOADED':raw},local)
 def test_each_materialization_replaces_same_physical_hold_once(self):
  cut,rows=self.result();a=snapshot(self.catalogue,cut.metadata_bytes,observations=rows,inventory_cut_id=cut.identity)
  h={'format':'aeris-boundary14-root-host-qualification','version':1,'candidateSHA256':self.ctx.candidate,'role':'fresh-install','slot':'m3701','adminSourceSHA256':self.ctx.entry_sha,'automaticRetry':False,'authorityRestorable':False,'flightAcceptance':False,'selectedModuleOriginVerified':True,'status':'SOURCE_AND_HOST_SCREEN_ONLY_RUNTIME_GATES_STILL_REQUIRED','admission':{k:True for k in('diskWholeAdmitted','artifactWholeAdmitted','metadataSourceInventoryAdmitted')}}
  ref=self.put(self.current[0],h);cut,rows=self.result();b=snapshot(self.catalogue,cut.metadata_bytes,observations=rows,inventory_cut_id=cut.identity);self.assertEqual(a.total,b.total)
  auth={'format':'aeris-h13-root-role-execution-authorization','version':1,'status':'ROOT_USER_RESUMED_ACTUAL_EXECUTION_HOST_QUALIFIED_ONE_FRESH_CASE','candidateSHA256':self.ctx.candidate,'role':'fresh-install','slot':'m3701','rolePlanSHA256':self.ctx.role_plan_sha,'userResumedActualExecution':True,'automaticRetry':False,'authorityRestorable':False,'hostQualificationRef':ref};self.put(self.current[1],auth)
  receipt={'path':'evidence/betasim-g3-life/boundary14/offline-audit-receipt.json','bytes':3000,'sha256':'2'*64}
  binding={'format':'aeris-current-runtime-offline-audit-binding','version':1,'candidateSHA256':self.ctx.candidate,'sourcePinsSHA256':self.ctx.source_pins,'scope':'AS_OF_AUDIT','currentSourceGatesVerified':True,'currentArchiveIntegrityClaim':False,'actorsAuthorized':False,'receiptRef':receipt}
  fixture=SimpleNamespace(role='fresh-install',candidate=self.ctx.candidate,root_pid=100,root_start=1000,history_ref=receipt,audit_binding=binding)
  handoff=self.source_marker('doc',self=fixture,slot='m3701',source=self.ctx.source_pins)
  ref=self.put(self.current[2],handoff);marker=self.source_marker('marker',self=fixture,slot='m3701',source=self.ctx.source_pins,ref=ref);self.put(self.current[3],marker)
  cut,rows=self.result();c=snapshot(self.catalogue,cut.metadata_bytes,observations=rows,inventory_cut_id=cut.identity);self.assertEqual(a.total,c.total);self.assertEqual(cut.metadata_bytes-40*2**20,16384)
 def test_owned_expected_original_disappearance_blocks_even_huge_aggregate(self):
  ctx=Context(self.ctx.source,self.ctx.candidate,self.ctx.entry_sha,self.ctx.role_plan_sha,self.ctx.roles,self.ctx.source_pins,self.ctx.phase_sha,self.ctx.profile_sha,False,(3,)+20*(0,))
  cut,rows=self.result(ctx);value=snapshot(self.catalogue,cut.metadata_bytes,observations=rows,inventory_cut_id=cut.identity)
  self.assertFalse(value.admitted);self.assertTrue(any('REQUIRED_ORIGINAL_MISSING'in s for s in value.blockers))
 def test_orphan_or_foreign_original_never_counts_as_good_publication(self):
  self.put(self.current[1],{'format':'aeris-h13-root-role-execution-authorization','version':True,'candidateSHA256':'0'*64})
  cut,rows=self.result();value=snapshot(self.catalogue,cut.metadata_bytes,observations=rows,inventory_cut_id=cut.identity);self.assertFalse(value.admitted)
if __name__=='__main__':unittest.main()
